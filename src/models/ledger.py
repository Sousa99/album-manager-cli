import json
import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import TypeAlias

from src.constants.file_constants import UNCATEGORIZED_ALBUM
from src.utils.file_utils import hash_file

LedgerEntryHash: TypeAlias = str
AssetFilename: TypeAlias = str
AlbumName: TypeAlias = str
VersionKey: TypeAlias = tuple[AlbumName, AssetFilename]

LEDGER_FORMAT_VERSION = 1

_VERSION_RE = re.compile(r"^AM_(\d+)$")
_VERSIONED_STEM_RE = re.compile(r"^(?P<base>.+)_(?P<version>AM_\d+)$")


@dataclass
class LedgerEntry:
    version: str
    album: str
    filename: str
    source: str
    destination: str


def parse_version_number(version: str) -> int | None:
    match = _VERSION_RE.fullmatch(version)
    if not match:
        return None
    return int(match.group(1))


def format_version(number: int) -> str:
    return f"AM_{number:04d}"


def split_versioned_filename(filename: str) -> tuple[str, str | None]:
    path = Path(filename)
    match = _VERSIONED_STEM_RE.fullmatch(path.stem)
    if not match:
        return filename, None
    return f"{match.group('base')}{path.suffix}", match.group("version")


@dataclass
class Ledger:
    """
    Persistent hash-based ledger used to avoid copying the same asset twice across runs.

    Entries are keyed by the asset content hash. Each entry also remembers its album,
    filename and generated version so new conflicting filenames can receive the next
    available `AM_000N` version.
    """

    entries: dict[LedgerEntryHash, LedgerEntry] = field(default_factory=dict)
    _versions: dict[VersionKey, dict[str, int]] = field(
        default_factory=dict, init=False, repr=False, compare=False
    )

    def __post_init__(self) -> None:
        self._rebuild_versions()

    def _rebuild_versions(self) -> None:
        self._versions = {}
        for entry in self.entries.values():
            self._index_version(entry)

    def _index_version(self, entry: LedgerEntry) -> None:
        number = parse_version_number(entry.version)
        if number is None:
            return
        key = (entry.album, entry.filename)
        self._versions.setdefault(key, {})[entry.version] = number

    def get_entry(self, asset_hash: str) -> LedgerEntry | None:
        return self.entries.get(asset_hash)

    def check_matching_entry(
        self,
        album_name: AlbumName,
        source: Path,
        asset_hash: str | None = None,
    ) -> LedgerEntry | None:
        """Check if the asset content was already registered in the ledger."""

        computed_hash = asset_hash if asset_hash is not None else hash_file(source)
        return self.get_entry(computed_hash)

    def has_version(
        self, album_name: AlbumName, asset_filename: AssetFilename, version: str
    ) -> bool:
        return version in self._versions.get((album_name, asset_filename), {})

    def next_version_number(
        self, album_name: AlbumName, asset_filename: AssetFilename
    ) -> int:
        versions = self._versions.get((album_name, asset_filename), {})
        if not versions:
            return 1
        return max(versions.values()) + 1

    def get_number_file_version(
        self, album_name: AlbumName, asset_filename: AssetFilename
    ) -> int:
        versions = self._versions.get((album_name, asset_filename), {})
        return len(versions)

    def compute_version(
        self, album_name: AlbumName, source: Path, read_directory: Path
    ) -> str:
        """Compute the next version string for a given asset file in a specific album."""

        if album_name == UNCATEGORIZED_ALBUM:
            relative_read_path = source.relative_to(read_directory)
            directory_parts = relative_read_path.parent.parts
            key = "_".join(directory_parts)
            return f"AM_{key}"

        return format_version(self.next_version_number(album_name, source.name))

    def add_entry(
        self,
        album_name: AlbumName,
        asset_filename: AssetFilename,
        asset_version: str,
        source: Path,
        destination: Path,
        asset_hash: str | None = None,
    ) -> LedgerEntry:
        """Add a new entry to the ledger."""

        computed_hash = asset_hash if asset_hash is not None else hash_file(source)
        if computed_hash in self.entries:
            raise ValueError("Entry already exists in the ledger.")

        new_entry = LedgerEntry(
            version=asset_version,
            album=album_name,
            filename=asset_filename,
            source=str(source),
            destination=str(destination),
        )
        self.entries[computed_hash] = new_entry
        self._index_version(new_entry)
        return new_entry

    def add_existing_entry(
        self,
        asset_hash: str,
        path: Path,
        album_name: str | None = None,
        filename: str | None = None,
        version: str | None = None,
    ) -> LedgerEntry | None:
        """Register an asset that already exists on disk, indexing its path/version."""

        if asset_hash in self.entries:
            return None

        if filename is None:
            filename, parsed_version = split_versioned_filename(path.name)
            if version is None:
                version = parsed_version or ""
        if version is None:
            version = ""
        if album_name is None:
            album_name = path.parent.name

        entry = LedgerEntry(
            version=version,
            album=album_name,
            filename=filename,
            source=str(path),
            destination=str(path),
        )
        self.entries[asset_hash] = entry
        self._index_version(entry)
        return entry

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "version": LEDGER_FORMAT_VERSION,
            "entries": {
                asset_hash: {
                    "version": entry.version,
                    "album": entry.album,
                    "filename": entry.filename,
                    "source": entry.source,
                    "destination": entry.destination,
                }
                for asset_hash, entry in self.entries.items()
            },
        }
        temp_path = path.with_name(f"{path.name}.tmp")
        with temp_path.open("w", encoding="utf-8") as file:
            json.dump(payload, file, indent=2, ensure_ascii=False)
        os.replace(temp_path, path)

    @classmethod
    def load(cls, path: Path) -> "Ledger":
        if not path.exists():
            return cls()
        with path.open("r", encoding="utf-8") as file:
            raw_data = json.load(file)
        raw_entries = raw_data.get("entries", {})
        entries: dict[LedgerEntryHash, LedgerEntry] = {
            asset_hash: LedgerEntry(
                version=entry["version"],
                album=entry["album"],
                filename=entry["filename"],
                source=entry["source"],
                destination=entry["destination"],
            )
            for asset_hash, entry in raw_entries.items()
        }
        return cls(entries=entries)
