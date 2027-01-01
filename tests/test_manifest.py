from pathlib import Path

from src.models.manifest import Manifest, ManifestEntry


def test_manifest_saves_and_loads(tmp_path: Path) -> None:
    manifest = Manifest(read="/source", write="/destination")
    entry = ManifestEntry(
        source="/source/IMG_1.jpg",
        filename="IMG_1.jpg",
        filename_version="AM_0001",
        destination="/destination/2024.12.15/IMG_1_AM_0001.jpg",
    )
    repeat = ManifestEntry(
        source="/source/IMG_1_duplicate.jpg",
        filename="IMG_1_duplicate.jpg",
        filename_version="AM_0001",
        destination="/destination/2024.12.15/IMG_1_AM_0001.jpg",
    )
    manifest.add_album_entry("2024.12.15", entry)
    manifest.add_repeat_entry(repeat)

    manifest_path = tmp_path / "manifest.json"
    manifest.save(manifest_path)
    loaded = Manifest.load(manifest_path)

    assert loaded == manifest
