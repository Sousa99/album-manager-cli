import json
from pathlib import Path

from src.entrypoints.backfill_ledger_non_interactive import backfill_ledger
from src.models.ledger import (
    Ledger,
    format_version,
    parse_version_number,
    split_versioned_filename,
)


def test_version_parsing_helpers() -> None:
    assert parse_version_number("AM_0001") == 1
    assert parse_version_number("not-a-version") is None
    assert format_version(12) == "AM_0012"
    assert split_versioned_filename("IMG_6457 copy_AM_0001.HEIC") == (
        "IMG_6457 copy.HEIC",
        "AM_0001",
    )
    assert split_versioned_filename("plain.jpg") == ("plain.jpg", None)


def test_ledger_saves_and_loads(tmp_path: Path) -> None:
    ledger_path = tmp_path / "ledger.json"
    ledger = Ledger()
    ledger.add_existing_entry(
        "hash-1",
        Path("/albums/2024.12.15/IMG_1_AM_0001.jpg"),
    )
    ledger.save(ledger_path)

    raw = json.loads(ledger_path.read_text(encoding="utf-8"))
    assert raw["version"] == 1
    assert "hash-1" in raw["entries"]

    loaded = Ledger.load(ledger_path)
    entry = loaded.get_entry("hash-1")
    assert entry is not None
    assert entry.album == "2024.12.15"
    assert entry.filename == "IMG_1.jpg"
    assert entry.version == "AM_0001"


def test_ledger_version_numbering_uses_max_seen(tmp_path: Path) -> None:
    ledger = Ledger()
    ledger.add_existing_entry(
        "hash-1",
        tmp_path / "2024.12.15" / "IMG_1_AM_0002.jpg",
    )
    ledger.add_existing_entry(
        "hash-2",
        tmp_path / "2024.12.15" / "IMG_1_AM_0004.jpg",
    )

    assert ledger.has_version("2024.12.15", "IMG_1.jpg", "AM_0004")
    assert ledger.next_version_number("2024.12.15", "IMG_1.jpg") == 5


def test_backfill_indexes_existing_media_only(tmp_path: Path) -> None:
    root = tmp_path / "Photo Album"
    day = root / "2024" / "2024.12.15"
    day.mkdir(parents=True)
    (day / "IMG_1_AM_0001.jpg").write_bytes(b"photo-one")
    (day / "notes.txt").write_text("ignored", encoding="utf-8")

    excluded = root / "_to_be_treated2"
    excluded.mkdir()
    (excluded / "repeat.jpg").write_bytes(b"photo-one")

    system = root / "@eaDir"
    system.mkdir()
    (system / "thumb.jpg").write_bytes(b"thumbnail")

    ledger_path = root / "ledger.json"
    stats = backfill_ledger(root, ledger_path)

    assert stats.assets_processed == 1
    assert stats.assets_skipped == 0

    second_stats = backfill_ledger(root, ledger_path)
    assert second_stats.assets_processed == 0
    assert second_stats.assets_skipped == 1
    ledger = Ledger.load(ledger_path)
    entries = list(ledger.entries.values())
    assert len(entries) == 1
    assert entries[0].album == "2024.12.15"
    assert entries[0].filename == "IMG_1.jpg"
    assert entries[0].version == "AM_0001"
