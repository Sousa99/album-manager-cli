import argparse
import copy
import re
import shutil
from collections.abc import Collection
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
from src.utils.lock_utils import DEFAULT_LOCK_FILENAME, RunLock
from src.utils.logging_utils import configure_logger
from src.utils.stats import RunStats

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
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Report what would happen without copying files or writing metadata",
    )
    parser.add_argument(
        "--exclude",
        action="append",
        default=[],
        metavar="DIR",
        help="Source directory name or relative path to exclude (repeatable)",
    )
    parser.add_argument(
        "--checkpoint-every",
        type=int,
        default=500,
        metavar="N",
        help="Save ledger progress every N processed files (default: 500)",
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
    excluded_directories: Collection[str] = (),
) -> dict[str, list[Path]]:
    grouped: dict[str, list[Path]] = {}
    unmatched: list[Path] = []

    for media_path in iter_media_files(read_directory, excluded_directories):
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


def organize_assets(
    read_directory: Path,
    write_directory: Path,
    ledger_path: Path,
    *,
    dry_run: bool = False,
    excluded_directories: Collection[str] = (),
    checkpoint_every: int = 500,
) -> RunStats:
    if not dry_run:
        write_directory.mkdir(parents=True, exist_ok=True)

    ledger_existed = ledger_path.exists()
    ledger = Ledger.load(ledger_path)
    if not ledger_existed:
        logger.warning(f"Ledger not found at '{ledger_path}', starting with an empty ledger")
        logger.warning(
            "Run the backfill entrypoint on the destination first if it already contains media"
        )

    grouped_assets = group_by_date_folders(read_directory, excluded_directories)
    logger.info(f"Script generated '#{len(grouped_assets)}' date groups")

    manifest = Manifest(str(read_directory), str(write_directory))
    stats = RunStats(
        albums=len(grouped_assets),
        assets_scanned=sum(len(assets) for assets in grouped_assets.values()),
    )
    working_ledger = copy.deepcopy(ledger) if dry_run else ledger
    since_checkpoint = 0

    def postfix() -> dict[str, int]:
        values = {"skipped": stats.assets_skipped}
        if dry_run:
            values["planned"] = stats.assets_planned
        else:
            values["copied"] = stats.assets_processed
        return values

    with logging_redirect_tqdm():
        progress_bar_albums = tqdm(
            sorted(grouped_assets.items()),
            desc="Processing albums",
            unit="album",
            leave=False,
            position=0,
            dynamic_ncols=True,
        )
        for album_date, assets in progress_bar_albums:
            if FULL_DATE_RE.fullmatch(album_date):
                year = album_date.split(".")[0]
                album_path = write_directory.joinpath(year, album_date)
                logger.debug(f"Preparing to save album '{album_date}' in '{year}'")
            else:
                stats.uncategorized_assets += len(assets)
                album_path = write_directory.joinpath(album_date)
                logger.debug(f"Preparing to save undated assets at '{album_path}'")

            progress_bar_assets = tqdm(
                sorted(assets),
                desc="Processing assets",
                unit="file",
                leave=False,
                position=1,
                dynamic_ncols=True,
            )
            for asset in progress_bar_assets:
                asset_size = asset.stat().st_size
                asset_hash = hash_file(asset)
                stats.add_hashed(asset_size)
                repeated_entry = working_ledger.get_entry(asset_hash)
                if repeated_entry is not None:
                    logger.debug(f"Asset '{asset}' is a repeat of a previous asset, skipping copy")
                    manifest.add_repeat_entry(
                        ManifestEntry(
                            source=str(asset),
                            filename=asset.name,
                            filename_version=repeated_entry.version,
                            destination=str(repeated_entry.destination),
                        )
                    )
                    stats.assets_skipped += 1
                    progress_bar_assets.set_postfix(postfix())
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
                    else working_ledger.next_version_number(album_date, base_filename)
                )

                skipped = False
                version_conflict = False
                while True:
                    version = format_version(version_number)
                    if working_ledger.has_version(album_date, base_filename, version):
                        version_conflict = True
                        version_number += 1
                        continue

                    destination = album_path.joinpath(f"{base_stem}_{version}{base_suffix}")
                    if destination.exists():
                        if hash_file(destination) == asset_hash:
                            ledger_entry = working_ledger.add_entry(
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
                            stats.assets_skipped += 1
                            skipped = True
                            break
                        version_conflict = True
                        version_number += 1
                        continue
                    break

                if version_conflict:
                    stats.version_conflicts += 1

                if skipped:
                    progress_bar_assets.set_postfix(postfix())
                    continue

                if not dry_run:
                    album_path.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(asset, destination)

                ledger_entry = working_ledger.add_entry(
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

                if dry_run:
                    stats.assets_planned += 1
                    stats.add_planned(asset_size)
                else:
                    stats.assets_processed += 1
                    stats.add_copied(asset_size)
                    since_checkpoint += 1
                    if since_checkpoint >= checkpoint_every:
                        working_ledger.save(ledger_path)
                        logger.debug(f"Checkpoint saved to '{ledger_path}'")
                        since_checkpoint = 0

                progress_bar_assets.set_postfix(postfix())

    if dry_run:
        logger.info("Dry run completed: no files copied and no ledger or manifest written")
        stats.log_summary("Organize dry-run summary")
        return stats

    working_ledger.save(ledger_path)
    logger.info(f"Ledger saved to '{ledger_path}' ({len(working_ledger.entries)} entries)")

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    manifest_path = write_directory.joinpath(f"manifest_{timestamp}.json")
    manifest.save(manifest_path)
    stats.log_summary("Organize assets summary")
    return stats


def main() -> None:
    parser = build_parser()

    configure_logger()
    logger.info("Application starting up 🚀")

    args = parser.parse_args()
    read_directory = Path(args.read).absolute()
    write_directory = Path(args.write).absolute()
    if args.checkpoint_every < 1:
        parser.error("--checkpoint-every must be a positive integer")
    ledger_path = (
        Path(args.ledger).absolute() if args.ledger else write_directory.joinpath("ledger.json")
    )

    logger.debug("The following parameters are being used:")
    logger.debug(f"\tRead Directory: {read_directory}")
    logger.debug(f"\tWrite Directory: {write_directory}")
    logger.debug(f"\tLedger: {ledger_path}")
    logger.debug(f"\tDry Run: {args.dry_run}")
    if args.exclude:
        logger.debug(f"\tExcluded Directories: {args.exclude}")

    if not read_directory.is_dir():
        logger.error("Read directory does not exist or can't be accessed")
        raise FileNotFoundError(
            f"Read directory '{read_directory}' does not exist or can't be accessed"
        )

    if args.dry_run:
        organize_assets(
            read_directory,
            write_directory,
            ledger_path,
            dry_run=True,
            excluded_directories=args.exclude,
            checkpoint_every=args.checkpoint_every,
        )
        return

    write_directory.mkdir(parents=True, exist_ok=True)
    with RunLock(write_directory.joinpath(DEFAULT_LOCK_FILENAME)):
        organize_assets(
            read_directory,
            write_directory,
            ledger_path,
            excluded_directories=args.exclude,
            checkpoint_every=args.checkpoint_every,
        )


if __name__ == "__main__":
    main()
