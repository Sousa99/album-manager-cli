import sys
from pathlib import Path

from src.entrypoints import group_assets_non_interactive as group_cli
from src.entrypoints.group_assets_non_interactive import report_dry_run
from src.models.album import Album
from src.models.ledger import Ledger
from src.utils.file_utils import hash_file


def test_report_dry_run_metadata_only(tmp_path: Path) -> None:
    read = tmp_path / "read"
    nested = read / "nested"
    nested.mkdir(parents=True)
    media = nested / "photo.jpg"
    media.write_bytes(b"abc")
    album = Album("2024.12.15", None, [str(media)])

    stats = report_dry_run(read, [album], tmp_path / "out" / "ledger.json", False)

    assert stats.assets_scanned == 1
    assert stats.assets_planned == 1
    assert stats.bytes_planned == 3
    assert not (tmp_path / "out").exists()


def test_report_dry_run_duplicate_check(tmp_path: Path) -> None:
    read = tmp_path / "read"
    read.mkdir()
    media = read / "photo.jpg"
    media.write_bytes(b"abc")
    ledger_path = tmp_path / "ledger.json"
    ledger = Ledger()
    ledger.add_existing_entry(hash_file(media), media)
    ledger.save(ledger_path)
    album = Album("2024.12.15", None, [str(media)])

    stats = report_dry_run(read, [album], ledger_path, True)

    assert stats.assets_scanned == 1
    assert stats.assets_processed == 0
    assert stats.assets_planned == 0
    assert stats.assets_skipped == 1
    assert stats.bytes_hashed == 3


def test_group_main_dry_run_does_not_write(tmp_path: Path, monkeypatch: object) -> None:
    read = tmp_path / "read"
    read.mkdir()
    (read / "photo.jpg").write_bytes(b"not-a-real-image")
    excluded = read / "Others"
    excluded.mkdir()
    (excluded / "skip.jpg").write_bytes(b"skip-me")
    write = tmp_path / "out"

    monkeypatch.setattr(  # type: ignore[attr-defined]
        sys,
        "argv",
        ["group", str(read), str(write), "--dry-run", "--exclude", "Others"],
    )
    group_cli.main()

    assert not write.exists()
