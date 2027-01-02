# Album Manager CLI

[![CI](https://github.com/Sousa99/album-manager-cli/actions/workflows/push_main.workflow.yml/badge.svg?branch=main)](https://github.com/Sousa99/album-manager-cli/actions/workflows/push_main.workflow.yml)
[![Release](https://img.shields.io/github/v/release/Sousa99/album-manager-cli)](https://github.com/Sousa99/album-manager-cli/releases)
[![Python](https://img.shields.io/badge/python-3.13+-blue)](https://www.python.org/)
[![uv](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/uv/main/assets/badge/v0.json)](https://github.com/astral-sh/uv)
[![License](https://img.shields.io/github/license/Sousa99/album-manager-cli)](LICENSE)

Command-line tools to organize photo and video collections by date, merge them into a
year-based archive, and avoid duplicate copies using a persistent content-hash ledger.

## Contents

- [How it works](#how-it-works)
- [Requirements](#requirements)
- [Setup](#setup)
- [Recommended workflow](#recommended-workflow)
- [Commands](#commands)
  - [Group assets](#group-assets)
  - [Backfill ledger](#backfill-ledger)
  - [Organize assets by year](#organize-assets-by-year)
  - [Analyze manifest](#analyze-manifest)
- [Safety and output](#safety-and-output)
- [Development](#development)
- [CI, releases and automation](#ci-releases-and-automation)

## How it works

The CLI is intentionally split into small non-interactive steps:

1. **Group assets** reads a messy source folder and copies media into day folders named
   `YYYY.MM.DD`, based on photo EXIF data or video metadata.
2. **Organize assets by year** takes an already grouped folder and merges it into a
   configurable year hierarchy: `<destination>/YYYY/YYYY.MM.DD/`.
3. **Backfill ledger** computes hashes for media that already exists, so future runs
   know what is already in an archive.
4. **Analyze manifest** verifies that a previous copy operation completed correctly by
   comparing each source/destination pair.

All copy operations are non-destructive: source files are never moved or deleted.

## Requirements

- Python 3.13+
- [uv](https://docs.astral.sh/uv/)
- `ffmpeg` and `ffprobe` available on `PATH` for video metadata inspection

## Setup

```bash
git clone https://github.com/Sousa99/album-manager-cli.git
cd album-manager-cli
uv sync
```

Run commands inside the managed environment with `uv run`:

```bash
uv run python -m src.entrypoints.group_assets_non_interactive --help
```

## Recommended workflow

Out-of-scope folders can be moved under `Others/` and excluded from archive indexing.

```bash
# 1. One-time: index the archive that already exists
uv run python -m src.entrypoints.backfill_ledger_non_interactive \
  /path/to/archive --exclude Others

# 2. Optionally inspect date grouping without copying
uv run python -m src.entrypoints.group_assets_non_interactive \
  /path/to/new-dump /path/to/staging --dry-run

# 3. Split the new dump into day folders in a staging location
uv run python -m src.entrypoints.group_assets_non_interactive \
  /path/to/new-dump /path/to/staging

# 4. Review the full merge plan without writing anything
uv run python -m src.entrypoints.organize_assets_non_interactive \
  /path/to/staging /path/to/Photo\ Album --dry-run

# 5. Optional: pilot a handful of folders into a temporary safeguard root
uv run python -m src.entrypoints.organize_assets_non_interactive \
  /path/to/staging /path/to/safeguard

# 6. Once satisfied, organize into the real archive
uv run python -m src.entrypoints.organize_assets_non_interactive \
  /path/to/staging /path/to/Photo\ Album
```

The destination is configurable, and each destination keeps its own `ledger.json`
unless `--ledger` is provided. A safeguard folder has its own ledger; use `--dry-run`
against the real archive to preview deduplication against the archive ledger without
modifying it.

## Commands

### Group assets

Recursively scans a source directory and copies images and videos into date folders.

```bash
uv run python -m src.entrypoints.group_assets_non_interactive <read> <write>
```

Options:

- `--ledger PATH` — persistent ledger path (default: `<write>/ledger.json`)
- `--dry-run` — identify dates and report counts/bytes without copying or writing metadata
- `--check-duplicates` — with `--dry-run`, hash assets to report duplicates against the ledger (slow)
- `--exclude DIR` — source directory name or relative path to skip (repeatable)

Dry runs log per-date and per-source-folder media counts/bytes, including undated assets,
and never create the destination, ledger, or manifest.

Output layout:

```text
<write>/
  2023.08.14/
    IMG_001_AM_0001.jpg
    VID_001_AM_0001.mp4
  2023.08.15/
    IMG_002_AM_0001.jpg
  ledger.json
  manifest_20250818_143012.json
```

- Repeated content is detected by SHA-256 hash across all albums and skipped.
- Same filename with different content receives the next version suffix, e.g. `_AM_0002`.
- A timestamped manifest records copied assets and repeats for auditing.

### Backfill ledger

Indexes existing media files by content hash into a ledger.

```bash
uv run python -m src.entrypoints.backfill_ledger_non_interactive <root>
```

Options:

- `--ledger PATH` — ledger path (default: `<root>/ledger.json`)
- `--exclude DIR` — directory name or relative path to skip (repeatable, e.g. `Others`)
- `--checkpoint-every N` — save ledger progress every N newly indexed files (default: 500)

By default, staging/system directories (`_*`, `#recycle`, `@eaDir`, hidden folders) and
non-media files are skipped. Re-running is safe and reports already-known assets. The
run holds `.album-manager-cli.lock` in the root to prevent overlapping operations.

### Organize assets by year

Reads day-grouped media from a staged folder and writes plain year/date folders into a
configurable destination root:

```text
<write>/YYYY/YYYY.MM.DD/<original-name>_AM_000N.<ext>
```

```bash
uv run python -m src.entrypoints.organize_assets_non_interactive <read> <write>
```

Options:

- `--ledger PATH` — ledger path (default: `<write>/ledger.json`)
- `--dry-run` — report planned copies, duplicates, conflicts and bytes without writing
- `--exclude DIR` — source directory name or relative path to skip (repeatable)
- `--checkpoint-every N` — save ledger progress every N processed files (default: 500)

Behavior:

- Existing destination files are never overwritten.
- Identical content already present in the destination is skipped.
- Conflicting filenames get the next free `_AM_000N` version.
- Files not under a date-named folder fall back to metadata-based date grouping; assets
  that still have no parseable date are written flat under `<write>/UNKNOWN/`.
- Real runs hold `.album-manager-cli.lock` in the destination root; dry runs are read-only
  and write neither files nor metadata.
- Dry-run summaries report assets to copy, duplicates skipped, version conflicts,
  unknown-date assets and bytes needed.

### Analyze manifest

Verifies that every copy recorded in a manifest matches bit-for-bit.

```bash
uv run python -m src.entrypoints.analyze_manifest_non_interactive <manifest>
```

The command logs discrepancies and unmatched errors, then prints a summary with counts
and elapsed time.

## Safety and output

- All commands are non-destructive and only copy files.
- Destination files are never overwritten; path collisions are checked against both the
  ledger and the filesystem.
- Progress bars include live copied/skipped/known counters.
- Every run finishes with a summary showing counts, bytes processed and elapsed time.
- Long backfill/organize runs checkpoint ledger progress; `--dry-run` previews organize
  plans without touching the destination.
- Real backfill/organize runs use `.album-manager-cli.lock` to prevent concurrent runs.
- Generated metadata files: `ledger.json` and `manifest_yyyyMMdd_HHmmss.json`.

## Development

```bash
uv sync
uv run pre-commit install
```

Quality commands:

```bash
uv run ruff check .
uv run ruff format --check .
uv run mypy .
uv run pytest
```

See [CONTRIBUTING.md](CONTRIBUTING.md) for commit conventions, pull request expectations
and release process details. For NAS operations, see
[docs/NAS_IMAGE_PROCESSING.md](docs/NAS_IMAGE_PROCESSING.md).

## CI, releases and automation

- **Pull requests** run Ruff lint/format, strict mypy and pytest with coverage.
- **Pushes to `main`** run the same quality gates, then trigger the release workflow.
- **Releases** use Python Semantic Release with Conventional Commits. The workflow
  updates `pyproject.toml`, `uv.lock` and `CHANGELOG.md`, creates the version tag and
  GitHub release, builds the distribution, generates checksums, and uploads artifacts.
  Automated release commits push to protected `main` using a repository deploy key.
- **Dependabot** opens grouped updates for uv dependencies and GitHub Actions. Non-major
  updates auto-merge once required branch checks pass.
- **pre-commit** mirrors the local Ruff and mypy checks and runs pytest on pre-push.

### NAS auto-update

`scripts/album-manager-cli-updater.sh` pulls the latest GitHub release onto a Synology
NAS. Release builds include a `checksums.txt`; the updater verifies the `.tar.gz`,
installs runtime dependencies with uv into a versioned directory, smoke-tests all
entrypoints, and atomically switches `album-manager-cli-current` to the new version.
The last 3 versions are kept for rollback.

The NAS setup uses `uv` in the updater user's home and a daily Synology Task Scheduler
job running:

```bash
/bin/bash /volume1/homes/docinho.framboesa/Scripts/album-manager-cli-updater.sh
```

Logs are written next to the script in `album-manager-cli-updater.log`, and the
installed release is recorded in `.album-manager-cli.installed-release`.
