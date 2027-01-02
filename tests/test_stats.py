from src.utils.stats import RunStats, format_bytes, format_duration


def test_format_bytes() -> None:
    assert format_bytes(512) == "512 B"
    assert format_bytes(1024) == "1.00 KiB"
    assert format_bytes(1536 * 1024) == "1.50 MiB"


def test_format_duration() -> None:
    assert format_duration(12.34) == "12.3s"
    assert format_duration(65) == "1m 5s"
    assert format_duration(3660) == "1h 1m"


def test_run_stats_summary_lines_include_non_zero_values() -> None:
    stats = RunStats()
    stats.albums = 2
    stats.assets_scanned = 5
    stats.assets_processed = 3
    stats.assets_planned = 2
    stats.assets_skipped = 2
    stats.version_conflicts = 1
    stats.uncategorized_assets = 1
    stats.add_hashed(1024)
    stats.add_copied(512)
    stats.add_planned(256)
    stats.mismatches = 1
    stats.errors = 1

    lines = stats.summary_lines()

    assert "Albums: 2" in lines
    assert "Assets scanned: 5" in lines
    assert "Assets processed: 3" in lines
    assert "Assets to copy: 2" in lines
    assert "Assets skipped: 2" in lines
    assert "Version conflicts: 1" in lines
    assert "Unknown-date assets: 1" in lines
    assert "Bytes hashed: 1.00 KiB" in lines
    assert "Bytes copied: 512 B" in lines
    assert "Bytes to copy: 256 B" in lines
    assert "Mismatches: 1" in lines
    assert "Errors: 1" in lines
    assert any(line.startswith("Elapsed: ") for line in lines)
