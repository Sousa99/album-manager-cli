import argparse
import re
import shutil
from datetime import datetime
from pathlib import Path

from loguru import logger
from tqdm import tqdm
from tqdm.contrib.logging import logging_redirect_tqdm

from src.models.ledger import (
    Ledger,
    format_version,
    parse_version_number,
    split_versioned_filename,
)
from src.models.manifest import Manifest, ManifestEntry
from src.utils.file_utils import (
    hash_file,
    is_image_file,
    is_video_file,
    iter_media_files,
)

logger_format = (
    "<green>{time:YYYY-MM-DD HH:mm:ss.SSS}</green> "
    "[<level>{level: ^12}</level>] <level>{message}</level>"
)

DATE_PREFIX_RE = re.compile(r"^(\d{4}\.\d{2}\.\d{2})(?:\D|$)")
FULL_DATE_RE = re.compile(r"^\d{4}\.\d{2}\.\d{2}$")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="Organize Assets By Year - Non Interactive",
        description=(
            "Merges day-grouped albums into a year hierarchy using "
            "destination/YYYY/YYYY.MM.DD folders"
        ),
        epilog=(
            "Existing destination files are never overwritten. "
            "Repeated asset content is skipped using the persistent ledger."
        ),
    )
    parser.add_argument("read")
    parser.add_argument("write")
    parser.add_argument(
        "--ledger",
        default=None,
        help="Path to the persistent ledger (defaults to <write>/ledger.json)",
    )
    return parser


def extract_album_date(file_path: Path, read_directory: Path) -> str | None:
    current = file_path.parent
    while True:
        match = DATE_PREFIX_RE.match(current.name)
        if match:
            return match.group(1)
        if current == read_directory or current.parent == current:
            return None
        current = current.parent


def group_by_date_folders(
    read_directory: Path,
) -> dict[str, list[Path]]:
    grouped: dict[str, list[Path]] = {}
    unmatched: list[Path] = []

    for media_path in iter_media_files(read_directory):
        album_date = extract_album_date(media_path, read_directory)
        if album_date is None:
            unmatched.append(media_path)
        else:
            grouped.setdefault(album_date, []).append(media_path)

    if unmatched:
        logger.warning(
            f"Found '#{len(unmatched)}' files outside date folders; "
            "grouping them from metadata instead"
        )
        from src.utils.image_non_graphic_utils import group_images
        from src.utils.video_non_graphic_utils import group_videos

        unmatched_images = [str(p) for p in unmatched if is_image_file(p)]
        unmatched_videos = [str(p) for p in unmatched if is_video_file(p)]
        fallback_groups: dict[str, list[str]] = {}
        if unmatched_images:
            for album_date, assets in group_images(unmatched_images).items():
                fallback_groups.setdefault(album_date, []).extend(assets)
        if unmatched_videos:
            for album_date, assets in group_videos(unmatched_videos).items():
                fallback_groups.setdefault(album_date, []).extend(assets)

        for album_date, assets in fallback_groups.items():
            grouped.setdefault(album_date, []).extend(Path(p) for p in assets)

    return grouped


def main() -> None:
    parser = build_parser()

    logger.remove()
    logger.add(
        lambda msg: tqdm.write(msg, end=""),
        format=logger_format,
        colorize=True,
    )
    logger.info("Application starting up 🚀")

    args = parser.parse_args()
    read_directory = Path(args.read).absolute()
    write_directory = Path(args.write).absolute()
    ledger_path = (
        Path(args.ledger).absolute()
        if args.ledger
        else write_directory.joinpath("ledger.json")
    )

    logger.debug("The following parameters are being used:")
    logger.debug(f"\tRead Directory: {read_directory}")
    logger.debug(f"\tWrite Directory: {write_directory}")
    logger.debug(f"\tLedger: {ledger_path}")

    if not read_directory.is_dir():
        logger.error("Read directory does not exist or can't be accessed")
        raise FileNotFoundError(
            f"Read directory '{read_directory}' does not exist or can't be accessed"
        )

    write_directory.mkdir(parents=True, exist_ok=True)

    ledger_existed = ledger_path.exists()
    ledger = Ledger.load(ledger_path)
    if not ledger_existed:
        logger.warning(
            f"Ledger not found at '{ledger_path}', starting with an empty ledger"
        )
        logger.warning(
            "Run the backfill entrypoint on the destination first if it already contains media"
        )

    grouped_assets = group_by_date_folders(read_directory)
    logger.info(f"Script generated '#{len(grouped_assets)}' date groups")

    manifest = Manifest(str(read_directory), str(write_directory))
    copied_assets = 0
    repeated_assets = 0

    with logging_redirect_tqdm():
        progress_bar_albums = tqdm(
            sorted(grouped_assets.items()), desc="Processing albums", leave=False
        )
        for album_date, assets in progress_bar_albums:
            year = (
                album_date.split(".")[0]
                if FULL_DATE_RE.fullmatch(album_date)
                else "UNKNOWN"
            )
            album_path = write_directory.joinpath(year, album_date)
            logger.debug(f"Preparing to save album '{album_date}' in '{year}'")

            progress_bar_assets = tqdm(
                sorted(assets), desc="Processing assets", leave=False
            )
            for asset in progress_bar_assets:
                asset_hash = hash_file(asset)
                repeated_entry = ledger.get_entry(asset_hash)
                if repeated_entry is not None:
                    logger.debug(
                        f"Asset '{asset}' is a repeat of a previous asset, skipping copy"
                    )
                    manifest.add_repeat_entry(
                        ManifestEntry(
                            source=str(asset),
                            filename=asset.name,
                            filename_version=repeated_entry.version,
                            destination=str(repeated_entry.destination),
                        )
                    )
                    repeated_assets += 1
                    continue

                base_filename, preferred_version = split_versioned_filename(asset.name)
                base_path = Path(base_filename)
                base_stem = base_path.stem
                base_suffix = base_path.suffix

                preferred_number = (
                    parse_version_number(preferred_version)
                    if preferred_version is not None
                    else None
                )
                version_number = (
                    preferred_number
                    if preferred_number is not None
                    else ledger.next_version_number(album_date, base_filename)
                )

                skipped = False
                while True:
                    version = format_version(version_number)
                    if ledger.has_version(album_date, base_filename, version):
                        version_number += 1
                        continue

                    destination = album_path.joinpath(
                        f"{base_stem}_{version}{base_suffix}"
                    )
                    if destination.exists():
                        if hash_file(destination) == asset_hash:
                            ledger_entry = ledger.add_entry(
                                album_name=album_date,
                                asset_filename=base_filename,
                                asset_version=version,
                                source=destination,
                                destination=destination,
                                asset_hash=asset_hash,
                            )
                            manifest.add_repeat_entry(
                                ManifestEntry(
                                    source=str(asset),
                                    filename=base_filename,
                                    filename_version=ledger_entry.version,
                                    destination=str(ledger_entry.destination),
                                )
                            )
                            repeated_assets += 1
                            skipped = True
                            break
                        version_number += 1
                        continue
                    break

                if skipped:
                    continue

                album_path.mkdir(parents=True, exist_ok=True)
                shutil.copy2(asset, destination)
                ledger_entry = ledger.add_entry(
                    album_name=album_date,
                    asset_filename=base_filename,
                    asset_version=version,
                    source=asset,
                    destination=destination,
                    asset_hash=asset_hash,
                )
                manifest.add_album_entry(
                    album_date,
                    ManifestEntry(
                        source=str(asset),
                        filename=base_filename,
                        filename_version=ledger_entry.version,
                        destination=str(ledger_entry.destination),
                    ),
                )
                copied_assets += 1

    logger.info(f"Script saved '#{len(grouped_assets)}' albums")
    logger.info(f"Copied '#{copied_assets}' assets")
    logger.info(f"Skipped '#{repeated_assets}' repeated assets")

    ledger.save(ledger_path)
    logger.info(f"Ledger saved to '{ledger_path}'")

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    manifest_path = write_directory.joinpath(f"manifest_{timestamp}.json")
    manifest.save(manifest_path)


if __name__ == "__main__":
    main()
