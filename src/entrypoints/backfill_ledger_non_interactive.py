import argparse
from pathlib import Path

from loguru import logger
from tqdm import tqdm
from tqdm.contrib.logging import logging_redirect_tqdm

from src.models.ledger import Ledger
from src.utils.file_utils import hash_file, iter_media_files

logger_format = (
    "<green>{time:YYYY-MM-DD HH:mm:ss.SSS}</green> "
    "[<level>{level: ^12}</level>] <level>{message}</level>"
)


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


def backfill_ledger(root: Path, ledger_path: Path) -> tuple[int, int]:
    ledger = Ledger.load(ledger_path)
    media_files = list(iter_media_files(root))
    logger.info(f"Found '#{len(media_files)}' media files under '{root}'")

    indexed = 0
    already_known = 0

    with logging_redirect_tqdm():
        progress_bar = tqdm(media_files, desc="Hashing media files", leave=False)
        for media_path in progress_bar:
            asset_hash = hash_file(media_path)
            if ledger.get_entry(asset_hash) is not None:
                already_known += 1
                continue
            entry = ledger.add_existing_entry(asset_hash, media_path)
            if entry is None:
                already_known += 1
            else:
                indexed += 1

    ledger.save(ledger_path)
    logger.info(f"Ledger saved to '{ledger_path}'")
    logger.info(f"Indexed '#{indexed}' new assets")
    logger.info(f"Already known '#{already_known}' assets")
    return indexed, already_known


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

    backfill_ledger(root, ledger_path)


if __name__ == "__main__":
    main()
