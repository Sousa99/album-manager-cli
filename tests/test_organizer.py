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


def test_organize_dry_run_reports_plan_without_writing(tmp_path: Path) -> None:
    from src.entrypoints.organize_assets_non_interactive import organize_assets

    stage = tmp_path / "stage"
    day = stage / "2024.12.15"
    day.mkdir(parents=True)
    media = day / "IMG_1_AM_0001.jpg"
    media.write_bytes(b"new-content")
    destination = tmp_path / "out"

    stats = organize_assets(stage, destination, destination / "ledger.json", dry_run=True)

    assert stats.assets_planned == 1
    assert stats.assets_processed == 0
    assert stats.bytes_planned == len(b"new-content")
    assert not destination.exists()


def test_organize_dry_run_reports_version_conflicts(tmp_path: Path) -> None:
    from src.entrypoints.organize_assets_non_interactive import organize_assets

    stage = tmp_path / "stage"
    day = stage / "2024.12.15"
    day.mkdir(parents=True)
    media = day / "IMG_1_AM_0001.jpg"
    media.write_bytes(b"new-content")

    destination = tmp_path / "out"
    existing_dir = destination / "2024" / "2024.12.15"
    existing_dir.mkdir(parents=True)
    existing = existing_dir / "IMG_1_AM_0001.jpg"
    existing.write_bytes(b"old-content")

    stats = organize_assets(stage, destination, destination / "ledger.json", dry_run=True)

    assert stats.assets_planned == 1
    assert stats.version_conflicts == 1
    assert existing.read_bytes() == b"old-content"
    assert not (destination / "ledger.json").exists()


def test_organize_places_undated_assets_flat_in_unknown_root(tmp_path: Path) -> None:
    from src.entrypoints.organize_assets_non_interactive import organize_assets

    stage = tmp_path / "stage"
    unknown = stage / "UNKNOWN"
    unknown.mkdir(parents=True)
    (unknown / "photo.jpg").write_bytes(b"invalid-image-metadata")

    destination = tmp_path / "out"
    stats = organize_assets(stage, destination, destination / "ledger.json")

    assert stats.uncategorized_assets == 1
    assert stats.assets_processed == 1
    assert (destination / "UNKNOWN" / "photo_AM_0001.jpg").is_file()
    assert not (destination / "UNKNOWN" / "UNKNOWN").exists()
