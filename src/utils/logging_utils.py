from typing import Any

from loguru import logger
from tqdm import tqdm

LOGGER_FORMAT = (
    "<green>{time:YYYY-MM-DD HH:mm:ss.SSS}</green> "
    "[<level>{level: ^12}</level>] <level>{message}</level>"
)


def configure_logger() -> None:
    logger.remove()

    def tqdm_sink(message: Any) -> None:
        tqdm.write(str(message), end="")

    logger.add(tqdm_sink, format=LOGGER_FORMAT, colorize=True)
