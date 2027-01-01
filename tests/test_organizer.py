from pathlib import Path

from src.entrypoints.organize_assets_non_interactive import (
    extract_album_date,
    group_by_date_folders,
)


def test_extract_album_date_from_nested_folder(tmp_path: Path) -> None:
    day = tmp_path / "stage" / "2024" / "2024.03.04 - Trip"
    day.mkdir(parents=True)
    media = day / "IMG_1.jpg"
    media.write_bytes(b"image")

    assert extract_album_date(media, tmp_path / "stage") == "2024.03.04"


def test_group_by_date_folders_ignores_excluded_folders(tmp_path: Path) -> None:
    stage = tmp_path / "stage"
    day = stage / "2024.12.15"
    day.mkdir(parents=True)
    first = day / "IMG_1.jpg"
    first.write_bytes(b"one")

    staging = stage / "_to_be_treated2"
    staging.mkdir()
    (staging / "repeat.jpg").write_bytes(b"two")

    screenshot = stage / "2024" / "2024.12.16 - Random"
    screenshot.mkdir(parents=True)
    second = screenshot / "IMG_2.jpg"
    second.write_bytes(b"three")

    grouped = group_by_date_folders(stage)

    assert grouped == {
        "2024.12.15": [first],
        "2024.12.16": [second],
    }
