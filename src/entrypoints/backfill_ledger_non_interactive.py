import argparse
from pathlib import Path

from loguru import logger
from tqdm import tqdm
from tqdm.contrib.logging import logging_redirect_tqdm

from src.models.ledger import Ledger
from src.utils.file_utils import hash_file, iter_media_files
from src.utils.logging_utils import configure_logger
from src.utils.stats import RunStats


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="Backfill Ledger - Non Interactive",
        description="Indexes existing media files by content hash into a persistent ledger",
    )
    parser.add_argument("root")
    parser.add_argument(
        "--ledger",
        default=None,
        help="Path to the ledger (defaults to <root>/ledger.json)",
    )
    return parser


def backfill_ledger(root: Path, ledger_path: Path) -> RunStats:
    ledger = Ledger.load(ledger_path)
    media_files = list(iter_media_files(root))
    stats = RunStats(assets_scanned=len(media_files))
    logger.info(f"Found '#{len(media_files)}' media files under '{root}'")

    with logging_redirect_tqdm():
        progress_bar = tqdm(
            media_files,
            desc="Hashing media files",
            unit="file",
            leave=False,
            position=0,
            dynamic_ncols=True,
        )
        for media_path in progress_bar:
            asset_size = media_path.stat().st_size
            asset_hash = hash_file(media_path)
            stats.add_hashed(asset_size)
            if ledger.get_entry(asset_hash) is not None:
                stats.assets_skipped += 1
                progress_bar.set_postfix(
                    indexed=stats.assets_processed,
                    known=stats.assets_skipped,
                )
                continue
            entry = ledger.add_existing_entry(asset_hash, media_path)
            if entry is None:
                stats.assets_skipped += 1
            else:
                stats.assets_processed += 1
            progress_bar.set_postfix(
                indexed=stats.assets_processed,
                known=stats.assets_skipped,
            )

    ledger.save(ledger_path)
    logger.info(f"Ledger saved to '{ledger_path}' ({len(ledger.entries)} entries)")
    return stats


def main() -> None:
    parser = build_parser()

    configure_logger()
    logger.info("Application starting up 🚀")

    args = parser.parse_args()
    root = Path(args.root).absolute()
    ledger_path = (
        Path(args.ledger).absolute()
        if args.ledger
        else root.joinpath("ledger.json")
    )

    logger.debug("The following parameters are being used:")
    logger.debug(f"\tRoot Directory: {root}")
    logger.debug(f"\tLedger: {ledger_path}")

    if not root.is_dir():
        logger.error("Root directory does not exist or can't be accessed")
        raise FileNotFoundError(
            f"Root directory '{root}' does not exist or can't be accessed"
        )

    stats = backfill_ledger(root, ledger_path)
    stats.log_summary("Backfill ledger summary")


if __name__ == "__main__":
    main()
