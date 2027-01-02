import mimetypes
from datetime import datetime
from pathlib import Path
from typing import Any, cast

import ffmpeg
from tqdm import tqdm

from src.constants.file_constants import UNCATEGORIZED_ALBUM


def is_video(directory: Path, file: str) -> bool:
    full_path = directory.joinpath(file)

    # If not a file, immediately return
    if not full_path.is_file():
        return False

    mimetypes_guess = mimetypes.guess_type(full_path)
    first_guess = mimetypes_guess[0]
    if not first_guess:
        return False

    return first_guess.startswith("video")


def get_video_info(video: str) -> dict[str, Any]:
    return cast(dict[str, Any], ffmpeg.probe(video))


def group_videos(videos: list[str]) -> dict[str, list[str]]:
    videos_grouped: dict[str, list[str]] = {}

    progress_bar_videos = tqdm(videos, desc="Processing images", leave=False)
    for video_filepath in progress_bar_videos:
        try:
            video_info = get_video_info(video_filepath)
        except Exception:
            video_info = {}

        video_key = UNCATEGORIZED_ALBUM
        video_creation_time = (
            video_info.get("format", {}).get("tags", {}).get("creation_time", None)
        )
        if isinstance(video_creation_time, str):
            try:
                video_datetime = datetime.fromisoformat(video_creation_time.replace("Z", "+00:00"))
            except ValueError:
                video_datetime = None
            if video_datetime is not None:
                video_key = datetime.strftime(video_datetime, "%Y.%m.%d")

        if video_key not in videos_grouped:
            videos_grouped[video_key] = []
        videos_grouped[video_key].append(video_filepath)

    return videos_grouped
