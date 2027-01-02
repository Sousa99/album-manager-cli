from pathlib import Path

from src.entrypoints.backfill_ledger_non_interactive import backfill_ledger
from src.models.ledger import Ledger


def test_backfill_excludes_configured_directories(tmp_path: Path) -> None:
    archive = tmp_path / "Photo Album"
    day = archive / "2024" / "2024.12.15"
    day.mkdir(parents=True)
    (day / "kept.jpg").write_bytes(b"kept")

    others = archive / "Others" / "Camera Roll"
    others.mkdir(parents=True)
    (others / "excluded.jpg").write_bytes(b"excluded")

    ledger_path = archive / "ledger.json"
    stats = backfill_ledger(
        archive,
        ledger_path,
        excluded_directories=["Others"],
        checkpoint_every=1,
    )

    assert stats.assets_processed == 1
    ledger = Ledger.load(ledger_path)
    paths = [Path(entry.destination) for entry in ledger.entries.values()]
    assert paths == [day / "kept.jpg"]
