import argparse
import os
import shutil
from datetime import datetime
from pathlib import Path

from loguru import logger
from tqdm import tqdm
from tqdm.contrib.logging import logging_redirect_tqdm

from src.models.album import Album
from src.models.ledger import Ledger, format_version, parse_version_number
from src.models.manifest import Manifest, ManifestEntry
from src.utils.file_utils import hash_file
from src.utils.image_non_graphic_utils import group_images, is_image
from src.utils.video_non_graphic_utils import group_videos, is_video

logger_format = (
    "<green>{time:YYYY-MM-DD HH:mm:ss.SSS}</green> "
    "[<level>{level: ^12}</level>] <level>{message}</level>"
)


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


def main() -> None:
    parser = build_parser()

    # Logger configurations
    logger.remove()
    logger.add(
        lambda msg: tqdm.write(msg, end=""),
        format=logger_format,
        colorize=True,
    )
    logger.info("Application starting up 🚀")

    # Retrieving parameters
    args = parser.parse_args()
    read_directory = Path(args.read).absolute()
    write_directory = Path(args.write).absolute()
    ledger_path = (
        Path(args.ledger).absolute()
        if args.ledger
        else write_directory.joinpath("ledger.json")
    )
    logger.trace("Some parameters were retrieved!")

    # Write out parameters
    logger.debug("The following parameters are being used:")
    logger.debug(f"\tRead Directory: {read_directory}")
    logger.debug(f"\tWrite Directory: {write_directory}")
    logger.debug(f"\tLedger: {ledger_path}")

    # Checking if directory exists
    logger.info("Checking if read directory exists")
    if not read_directory.is_dir():
        logger.error("Read directory does not exist or can't be accessed")
        raise FileNotFoundError(
            f"Read directory '{read_directory}' does not exist or can't be accessed"
        )

    # Getting all images within directory
    logger.info("Retrieving all images within read directory")
    directory_entries = [
        os.path.join(dirpath, filename)
        for dirpath, _, filenames in os.walk(read_directory)
        for filename in filenames
    ]
    directory_images = list(
        filter(lambda x: is_image(read_directory, x), directory_entries)
    )
    directory_videos = list(
        filter(lambda x: is_video(read_directory, x), directory_entries)
    )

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

    manifest = Manifest(str(read_directory), str(write_directory))
    ledger = Ledger.load(ledger_path)

    copied_assets = 0
    repeated_assets = 0

    # For each album save in the appropriate folder the images
    with logging_redirect_tqdm():
        progress_bar_albums = tqdm(albums, desc="Processing albums", leave=False)
        for album in progress_bar_albums:
            album_name = album.get_qualified_name()
            fully_qualified_album = album_name
            logger.debug(f"Preparing to save album '{fully_qualified_album}'")

            album_path = write_directory.joinpath(fully_qualified_album)

            progress_bar_assets = tqdm(
                album.asset_fullpaths, desc="Processing assets", leave=False
            )
            for asset_fullpath_str in progress_bar_assets:
                asset_fullpath = Path(asset_fullpath_str)
                asset_filename = asset_fullpath.name
                asset_filename_stem = asset_fullpath.stem
                asset_filename_suffix = asset_fullpath.suffix
                asset_hash = hash_file(asset_fullpath)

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
                    repeated_assets += 1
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
                            repeated_assets += 1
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
                copied_assets += 1

            logger.debug("Album fully generated")

    logger.info(f"Script saved '#{len(albums)}' albums")
    logger.info(f"Copied '#{copied_assets}' assets")
    logger.info(f"Skipped '#{repeated_assets}' repeated assets")

    ledger.save(ledger_path)
    logger.info(f"Ledger saved to '{ledger_path}'")

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    manifest_file = f"manifest_{timestamp}.json"
    manifest_path = write_directory.joinpath(manifest_file)
    manifest.save(manifest_path)


if __name__ == "__main__":
    main()
