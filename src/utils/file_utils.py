import hashlib
import mimetypes
import os
from collections.abc import Collection, Iterator
from pathlib import Path

mimetypes.add_type("image/heic", ".heic")
mimetypes.add_type("image/heif", ".heif")

EXCLUDED_DIRECTORY_NAMES = {"@eaDir", "#recycle", "#snapshot"}
EXCLUDED_FILENAMES = {".DS_Store", "Thumbs.db"}


def hash_file(path: Path, algorithm: str = "sha256") -> str:
    hasher = hashlib.new(algorithm)
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            hasher.update(chunk)

    return hasher.hexdigest()


def files_are_identical(path1: Path, path2: Path) -> bool:
    return hash_file(path1) == hash_file(path2)


def _guess_media_type(path: Path) -> str:
    guessed, _ = mimetypes.guess_type(path.name)
    return guessed or ""


def is_image_file(path: Path) -> bool:
    return path.is_file() and _guess_media_type(path).startswith("image/")


def is_video_file(path: Path) -> bool:
    return path.is_file() and _guess_media_type(path).startswith("video/")


def is_media_file(path: Path) -> bool:
    return is_image_file(path) or is_video_file(path)


def is_excluded_directory(name: str) -> bool:
    return name in EXCLUDED_DIRECTORY_NAMES or name.startswith(("_", "."))


def iter_media_files(
    root: Path,
    excluded_directories: Collection[str] = (),
) -> Iterator[Path]:
    """Yield media files under root, skipping staging/recycle/system folders."""

    normalized_excluded = {
        Path(item.strip("/")).as_posix() for item in excluded_directories if item.strip("/")
    }

    for dirpath, dirnames, filenames in os.walk(root):
        current = Path(dirpath)
        kept_directories: list[str] = []
        for dirname in sorted(dirnames):
            if is_excluded_directory(dirname):
                continue
            relative = (current / dirname).relative_to(root).as_posix()
            if dirname in normalized_excluded or relative in normalized_excluded:
                continue
            kept_directories.append(dirname)
        dirnames[:] = kept_directories

        for filename in sorted(filenames):
            if filename in EXCLUDED_FILENAMES:
                continue
            candidate = current / filename
            if is_media_file(candidate):
                yield candidate
