import argparse
import shutil
from datetime import datetime
from pathlib import Path

from loguru import logger
from tqdm import tqdm
from tqdm.contrib.logging import logging_redirect_tqdm

from src.constants.file_constants import UNCATEGORIZED_ALBUM
from src.models.album import Album
from src.models.ledger import Ledger, format_version, parse_version_number
from src.models.manifest import Manifest, ManifestEntry
from src.utils.file_utils import (
    hash_file,
    is_image_file,
    is_video_file,
    iter_media_files,
)
from src.utils.image_non_graphic_utils import group_images
from src.utils.logging_utils import configure_logger
from src.utils.stats import RunStats, format_bytes
from src.utils.video_non_graphic_utils import group_videos


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="Group Photos - Non Interactive",
        description="This program splits a directory, searching recursively, images into their corresponding dates",
        epilog="Please mindful that although this program does not remove the original date it should be used with cautions",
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
        help="Report identified dates and source stats without copying files",
    )
    parser.add_argument(
        "--check-duplicates",
        action="store_true",
        help="With --dry-run, hash assets to report duplicates against the ledger (slow)",
    )
    parser.add_argument(
        "--exclude",
        action="append",
        default=[],
        metavar="DIR",
        help="Source directory name or relative path to exclude (repeatable)",
    )
    return parser


def bump_version(
    current_version: str,
    ledger: Ledger,
    album_name: str,
    asset_filename: str,
) -> str:
    version_number = parse_version_number(current_version)
    if version_number is None:
        return format_version(ledger.next_version_number(album_name, asset_filename))
    return format_version(version_number + 1)


def report_dry_run(
    read_directory: Path,
    albums: list[Album],
    ledger_path: Path,
    check_duplicates: bool,
) -> RunStats:
    stats = RunStats(albums=len(albums))
    date_stats: dict[str, tuple[int, int]] = {}
    source_stats: dict[str, tuple[int, int]] = {}
    total_bytes = 0

    seen_hashes: set[str] = set()
    if check_duplicates:
        ledger = Ledger.load(ledger_path)
        if not ledger_path.exists():
            logger.warning(
                f"Ledger not found at '{ledger_path}', duplicate check against empty ledger"
            )
        seen_hashes = set(ledger.entries)

    for album in sorted(albums, key=lambda item: item.date):
        album_count = 0
        album_bytes = 0
        for asset_str in album.asset_fullpaths:
            asset = Path(asset_str)
            asset_size = asset.stat().st_size
            total_bytes += asset_size
            album_count += 1
            album_bytes += asset_size
            stats.assets_scanned += 1

            relative = asset.relative_to(read_directory)
            top_level = relative.parts[0] if len(relative.parts) > 1 else "."
            count, byte_total = source_stats.get(top_level, (0, 0))
            source_stats[top_level] = (count + 1, byte_total + asset_size)

            if check_duplicates:
                asset_hash = hash_file(asset)
                stats.add_hashed(asset_size)
                if asset_hash in seen_hashes:
                    stats.assets_skipped += 1
                else:
                    seen_hashes.add(asset_hash)
                    stats.assets_planned += 1
                    stats.add_planned(asset_size)

        date_stats[album.date] = (album_count, album_bytes)
        if album.date == UNCATEGORIZED_ALBUM:
            stats.uncategorized_assets += album_count
        category = "DRY-RUN UNKNOWN" if album.date == UNCATEGORIZED_ALBUM else "DRY-RUN DATE"
        logger.info(
            f"{category}\t{album.date}\t{album_count}\t{album_bytes}\t{format_bytes(album_bytes)}"
        )

    for top_level, (count, byte_total) in sorted(source_stats.items()):
        logger.info(
            f"DRY-RUN SOURCE\t{top_level}\t{count}\t{byte_total}\t{format_bytes(byte_total)}"
        )

    if not check_duplicates:
        stats.assets_planned = stats.assets_scanned
        stats.bytes_planned = total_bytes
        logger.info("DRY-RUN duplicate check skipped (use --check-duplicates to hash assets)")
    else:
        logger.info(f"DRY-RUN duplicate check against ledger: {ledger_path}")

    logger.info(
        f"DRY-RUN total: {stats.assets_scanned} media files, {format_bytes(total_bytes)}; "
        "no files copied and no destination/ledger/manifest written"
    )
    stats.log_summary("Group dry-run summary")
    return stats


def main() -> None:
    parser = build_parser()

    configure_logger()
    logger.info("Application starting up 🚀")

    # Retrieving parameters
    args = parser.parse_args()
    read_directory = Path(args.read).absolute()
    write_directory = Path(args.write).absolute()
    ledger_path = (
        Path(args.ledger).absolute() if args.ledger else write_directory.joinpath("ledger.json")
    )
    logger.trace("Some parameters were retrieved!")

    # Write out parameters
    logger.debug("The following parameters are being used:")
    logger.debug(f"\tRead Directory: {read_directory}")
    logger.debug(f"\tWrite Directory: {write_directory}")
    logger.debug(f"\tLedger: {ledger_path}")
    logger.debug(f"\tDry Run: {args.dry_run}")
    if args.exclude:
        logger.debug(f"\tExcluded Directories: {args.exclude}")

    # Checking if directory exists
    logger.info("Checking if read directory exists")
    if not read_directory.is_dir():
        logger.error("Read directory does not exist or can't be accessed")
        raise FileNotFoundError(
            f"Read directory '{read_directory}' does not exist or can't be accessed"
        )

    # Getting all images within directory
    logger.info("Retrieving all images within read directory")
    media_files = list(iter_media_files(read_directory, args.exclude))
    directory_images = [str(path) for path in media_files if is_image_file(path)]
    directory_videos = [str(path) for path in media_files if is_video_file(path)]

    logger.info(f"From directory '#{len(directory_images)}' images were found")
    logger.info(f"From directory '#{len(directory_videos)}' videos were found")

    # Group images and videos accordingly
    grouped_images = group_images(directory_images)
    grouped_videos = group_videos(directory_videos)

    logger.info(f"Script generated '#{len(grouped_images.keys())}' groups of images")
    logger.info(f"Script generated '#{len(grouped_videos.keys())}' groups of videos")

    grouped_assets: dict[str, list[str]] = {}
    for d in (
        grouped_images,
        grouped_videos,
    ):
        for key, value in d.items():
            if key not in grouped_assets:
                grouped_assets[key] = []

            grouped_assets[key].extend(value)

    # For each group associate the correct information
    albums: list[Album] = []
    for album_date, assets in grouped_assets.items():
        album = Album(album_date, None, assets)

        logger.debug("A new album has been generated:")
        logger.debug(f"\tDate: {album.date}")
        logger.debug(f"\tAssets: #{len(album.asset_fullpaths)}")

        albums.append(album)

    logger.info(f"Script generated '#{len(albums)}' albums")

    if args.dry_run:
        report_dry_run(
            read_directory=read_directory,
            albums=albums,
            ledger_path=ledger_path,
            check_duplicates=args.check_duplicates,
        )
        return

    manifest = Manifest(str(read_directory), str(write_directory))
    ledger = Ledger.load(ledger_path)
    stats = RunStats(albums=len(albums))

    # For each album save in the appropriate folder the images
    with logging_redirect_tqdm():
        progress_bar_albums = tqdm(
            albums,
            desc="Processing albums",
            unit="album",
            leave=False,
            position=0,
            dynamic_ncols=True,
        )
        for album in progress_bar_albums:
            album_name = album.get_qualified_name()
            fully_qualified_album = album_name
            logger.debug(f"Preparing to save album '{fully_qualified_album}'")

            album_path = write_directory.joinpath(fully_qualified_album)

            progress_bar_assets = tqdm(
                album.asset_fullpaths,
                desc="Processing assets",
                unit="file",
                leave=False,
                position=1,
                dynamic_ncols=True,
            )
            for asset_fullpath_str in progress_bar_assets:
                asset_fullpath = Path(asset_fullpath_str)
                asset_filename = asset_fullpath.name
                asset_filename_stem = asset_fullpath.stem
                asset_filename_suffix = asset_fullpath.suffix
                asset_size = asset_fullpath.stat().st_size
                stats.assets_scanned += 1
                asset_hash = hash_file(asset_fullpath)
                stats.add_hashed(asset_size)

                repeated_entry = ledger.get_entry(asset_hash)
                if repeated_entry:
                    logger.debug(
                        f"Asset '{asset_fullpath}' is a repeat of a previous asset, skipping copy"
                    )

                    manifest_entry = ManifestEntry(
                        source=str(asset_fullpath),
                        filename=asset_filename,
                        filename_version=repeated_entry.version,
                        destination=str(repeated_entry.destination),
                    )

                    manifest.add_repeat_entry(manifest_entry)
                    stats.assets_skipped += 1
                    progress_bar_assets.set_postfix(
                        copied=stats.assets_processed,
                        skipped=stats.assets_skipped,
                    )
                    continue

                logger.debug(f"Processing asset '{asset_fullpath}'")
                asset_version = ledger.compute_version(
                    album_name=album_name,
                    source=asset_fullpath,
                    read_directory=read_directory,
                )

                skipped = False
                asset_destination = album_path.joinpath(
                    f"{asset_filename_stem}_{asset_version}{asset_filename_suffix}"
                )
                while True:
                    if ledger.has_version(album_name, asset_filename, asset_version):
                        asset_version = bump_version(
                            asset_version, ledger, album_name, asset_filename
                        )
                        asset_destination = album_path.joinpath(
                            f"{asset_filename_stem}_{asset_version}{asset_filename_suffix}"
                        )
                        continue

                    if asset_destination.exists():
                        if hash_file(asset_destination) == asset_hash:
                            ledger_entry = ledger.add_entry(
                                album_name=album_name,
                                asset_filename=asset_filename,
                                asset_version=asset_version,
                                source=asset_destination,
                                destination=asset_destination,
                                asset_hash=asset_hash,
                            )
                            manifest_entry = ManifestEntry(
                                source=str(asset_fullpath),
                                filename=asset_filename,
                                filename_version=ledger_entry.version,
                                destination=str(ledger_entry.destination),
                            )
                            manifest.add_repeat_entry(manifest_entry)
                            stats.assets_skipped += 1
                            skipped = True
                            break
                        asset_version = bump_version(
                            asset_version, ledger, album_name, asset_filename
                        )
                        asset_destination = album_path.joinpath(
                            f"{asset_filename_stem}_{asset_version}{asset_filename_suffix}"
                        )
                        continue
                    break

                if skipped:
                    continue

                album_path.mkdir(parents=True, exist_ok=True)
                logger.debug("Album folder created")

                shutil.copy2(asset_fullpath, asset_destination)
                stats.assets_processed += 1
                stats.add_copied(asset_size)
                progress_bar_assets.set_postfix(
                    copied=stats.assets_processed,
                    skipped=stats.assets_skipped,
                )
                ledger_entry = ledger.add_entry(
                    album_name=album_name,
                    asset_filename=asset_filename,
                    asset_version=asset_version,
                    source=asset_fullpath,
                    destination=asset_destination,
                    asset_hash=asset_hash,
                )
                manifest_entry = ManifestEntry(
                    source=str(asset_fullpath),
                    filename=asset_filename,
                    filename_version=ledger_entry.version,
                    destination=str(ledger_entry.destination),
                )

                manifest.add_album_entry(album_name, manifest_entry)

            logger.debug("Album fully generated")

    ledger.save(ledger_path)
    logger.info(f"Ledger saved to '{ledger_path}' ({len(ledger.entries)} entries)")
    stats.log_summary("Group assets summary")

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    manifest_file = f"manifest_{timestamp}.json"
    manifest_path = write_directory.joinpath(manifest_file)
    manifest.save(manifest_path)


if __name__ == "__main__":
    main()
