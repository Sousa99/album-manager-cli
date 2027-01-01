import argparse
from pathlib import Path

from loguru import logger
from tqdm import tqdm
from tqdm.contrib.logging import logging_redirect_tqdm

from src.models.manifest import Manifest
from src.utils.file_utils import files_are_identical
from src.utils.logging_utils import configure_logger
from src.utils.stats import RunStats


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="Analyze - Non Interactive",
        description="This program takes in a manifest file and analyzes wether the operation carried out was succesfull or not",
    )
    parser.add_argument("manifest")
    return parser


def main() -> None:
    parser = build_parser()

    configure_logger()
    logger.info("Application starting up 🚀")

    # Retrieving parameters
    args = parser.parse_args()
    manifest_path = Path(args.manifest).absolute()
    logger.trace("Some parameters were retrieved!")

    # Write out parameters
    logger.debug("The following parameters are being used:")
    logger.debug(f"\tManifest Path: {manifest_path}")

    # The manifest file will be read from the path
    manifest = Manifest.load(manifest_path)
    stats = RunStats(
        albums=len(manifest.albums),
        assets_scanned=sum(len(assets) for assets in manifest.albums.values()),
    )

    # Iterate the album in manifest
    with logging_redirect_tqdm():
        progress_bar_albums = tqdm(
            manifest.albums,
            desc="Processing albums",
            unit="album",
            leave=False,
            position=0,
            dynamic_ncols=True,
        )

        for album in progress_bar_albums:
            logger.debug(f"Processing album '{album}'")
            assets = manifest.albums[album]

            progress_bar_assets = tqdm(
                assets,
                desc="Processing assets",
                unit="file",
                leave=False,
                position=1,
                dynamic_ncols=True,
            )
            for asset in progress_bar_assets:
                file_source_path = Path(asset.source)
                file_destination_path = Path(asset.destination)

                try:
                    identical = files_are_identical(
                        file_source_path, file_destination_path
                    )
                except OSError as error:
                    stats.errors += 1
                    logger.error("\tFile could not be compared:")
                    logger.error(f"\t- source: {asset.source}")
                    logger.error(f"\t- destination: {asset.destination}")
                    logger.error(f"\t- error: {error}")
                    continue

                stats.assets_processed += 1
                progress_bar_assets.set_postfix(
                    verified=stats.assets_processed,
                    mismatches=stats.mismatches,
                )

                if not identical:
                    stats.mismatches += 1
                    logger.error("\tFile with discrepancies found:")
                    logger.error(f"\t- source: {asset.source}")
                    logger.error(f"\t- destination: {asset.destination}")

    stats.log_summary("Manifest analysis summary")


if __name__ == "__main__":
    main()
