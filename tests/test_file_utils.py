from pathlib import Path

from src.utils.file_utils import (
    files_are_identical,
    hash_file,
    is_excluded_directory,
    is_media_file,
    iter_media_files,
)


def test_hash_file_matches_known_digest(tmp_path: Path) -> None:
    file_path = tmp_path / "sample.bin"
    file_path.write_bytes(b"abc")
    assert (
        hash_file(file_path) == "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
    )


def test_files_are_identical(tmp_path: Path) -> None:
    first = tmp_path / "first.jpg"
    second = tmp_path / "second.jpg"
    different = tmp_path / "different.jpg"
    first.write_bytes(b"same")
    second.write_bytes(b"same")
    different.write_bytes(b"other")

    assert files_are_identical(first, second)
    assert not files_are_identical(first, different)


def test_is_media_file(tmp_path: Path) -> None:
    image = tmp_path / "photo.JPG"
    video = tmp_path / "clip.mp4"
    text = tmp_path / "notes.txt"
    image.write_bytes(b"image")
    video.write_bytes(b"video")
    text.write_text("text", encoding="utf-8")

    assert is_media_file(image)
    assert is_media_file(video)
    assert not is_media_file(text)
    assert not is_media_file(tmp_path / "missing.jpg")


def test_is_excluded_directory() -> None:
    assert is_excluded_directory("_treated_")
    assert is_excluded_directory("#recycle")
    assert is_excluded_directory("@eaDir")
    assert is_excluded_directory(".git")
    assert not is_excluded_directory("2024")


def test_iter_media_files_skips_excluded_and_non_media(tmp_path: Path) -> None:
    day = tmp_path / "2024.12.15"
    day.mkdir()
    media = day / "IMG_1.jpg"
    media.write_bytes(b"image")
    (day / "notes.txt").write_text("ignored", encoding="utf-8")
    (day / ".DS_Store").write_bytes(b"ignored")

    staging = tmp_path / "_to_be_treated"
    staging.mkdir()
    (staging / "repeat.jpg").write_bytes(b"ignored")

    system = tmp_path / "@eaDir"
    system.mkdir()
    (system / "thumb.jpg").write_bytes(b"ignored")

    assert list(iter_media_files(tmp_path)) == [media]


def test_iter_media_files_respects_extra_excluded_directories(tmp_path: Path) -> None:
    day = tmp_path / "2024.12.15"
    day.mkdir()
    kept = day / "IMG_1.jpg"
    kept.write_bytes(b"keep")

    others = tmp_path / "Others" / "Camera Roll"
    others.mkdir(parents=True)
    (others / "IMG_2.jpg").write_bytes(b"skip")

    excluded = list(iter_media_files(tmp_path, ["Others"]))
    assert excluded == [kept]

    excluded_path = list(iter_media_files(tmp_path, ["Others/Camera Roll"]))
    assert excluded_path == [kept]
