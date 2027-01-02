# NAS Image Processing Runbook

This is the operational playbook for processing photo/video collections on the
Synology NAS (`homesweethome.home`, IP `192.168.1.76`). It intentionally contains
no credentials, passwords, tokens, or private keys. Obtain SSH access from the
operator separately and never commit secrets or write them into logs.

## Environment layout

- Archive share: `/volume1/Photo Album`
- Out-of-scope folder convention: `/volume1/Photo Album/Others/`
- Dated output layout: `/volume1/Photo Album/YYYY/YYYY.MM.DD/`
- Undated output layout: `/volume1/Photo Album/UNKNOWN/` (flat files, no nested `UNKNOWN`)
- Scripts and updater:
  - `/volume1/homes/docinho.framboesa/Scripts/album-manager-cli-current`
  - `/volume1/homes/docinho.framboesa/Scripts/album-manager-cli-updater.sh`
  - log: `/volume1/homes/docinho.framboesa/Scripts/album-manager-cli-updater.log`
  - state: `/volume1/homes/docinho.framboesa/Scripts/.album-manager-cli.installed-release`
- Operation backup/report directories:
  - Use a new timestamped folder under
    `/volume1/homes/docinho.framboesa/Scripts/album-manager-backups/`
- Runtime user: `agent-access` (SSH shell user with write access to the archive
  share via group/ACL permissions). Use `sudo` only where explicitly needed
  (e.g. editing Synology Task Scheduler files).
- NAS Python/uv for scripts:
  - `UV_HOME=/var/services/homes/agent-access`
  - uv binary: `/var/services/homes/agent-access/.local/bin/uv`
  - script interpreter: `album-manager-cli-current/.venv/bin/python`
- `ffprobe` for video metadata is at `/usr/local/bin/ffprobe`; non-interactive
  shells may need `PATH="/usr/local/bin:$PATH"` when running video scans.

Always run large jobs **on the NAS over SSH**, not over SMB. SSH sessions start
detached jobs with `nohup` and logs/redirects; the job continues if SSH drops.

## GitHub release/updater task

The Windows/Linux updater is a Synology Task Scheduler task:

- Task ID: `3` — `Update album-manager-cli from GitHub`
- Schedule: daily at `03:30`
- Task file: `/usr/syno/etc/synoschedule.d/root/3.task`
- Enabled backup copy: `/volume1/homes/agent-access/album-manager-task-3.enabled.task`

For a migration window, disable it by changing `state=enabled` to
`state=disabled` in the task file and running `/usr/syno/bin/synoschedtask --sync`.
Restore it afterwards from the backup (or set `state=enabled`) and sync again.

Manual update on the NAS (as `agent-access`):

```bash
/bin/bash /volume1/homes/docinho.framboesa/Scripts/album-manager-cli-updater.sh
```

Check installed version and current symlink:

```bash
readlink /volume1/homes/docinho.framboesa/Scripts/album-manager-cli-current
cat /volume1/homes/docinho.framboesa/Scripts/.album-manager-cli.installed-release
```

## Standard processing workflow

Use new staging and backup folders per migration. Example variables:

```bash
ARCHIVE="/volume1/Photo Album"
SCRIPTS="/volume1/homes/docinho.framboesa/Scripts/album-manager-cli-current"
BACKUP="/volume1/homes/docinho.framboesa/Scripts/album-manager-backups/$(date -u +%Y%m%d_%H%M%S)_migration"
PY="$SCRIPTS/.venv/bin/python"
```

### 0. Preflight and maintenance window

1. Verify version/symlink and no conflicting process:
   ```bash
   ps w | grep -E 'group_assets|organize_assets|backfill_ledger|analyze_manifest' | grep -v grep
   ```
2. Pause updater Task Scheduler task `3` (see above).
3. Record baseline media counts/sizes and free space (`df -h /volume1`).
4. Check write permission in the target share with a temporary file/dir.
5. Move out-of-scope folders into `Others/` and exclude them with `--exclude Others`.
6. Decide whether Synology Photos indexing should be paused/started; do not change
   its package state unexpectedly.
7. Back up existing metadata (any `ledger.json`, manifests, baseline list) into
   the new `BACKUP` directory. Always keep the source staging directory untouched
   until verification and the agreed grace period pass.

### 1. Build/refresh the archive ledger

Run backfill against the real archive root, excluding out-of-scope folders:

```bash
cd "$SCRIPTS"
PYTHONPATH=. "$PY" -m src.entrypoints.backfill_ledger_non_interactive \
  "$ARCHIVE" --exclude Others \
  > "$BACKUP/backfill.log" 2>&1
```

- This hashes existing media and creates/updates `$ARCHIVE/ledger.json`.
- Use `--checkpoint-every 500` (default) so interruptions do not lose progress.
- Re-running is safe: known hashes are skipped.
- Keep a backup copy of `ledger.json` before any migration, e.g.
  `cp "$ARCHIVE/ledger.json" "$BACKUP/ledger.before-migration.json"`.

### 2. Identify dates for a new input (`Group Assets` dry-run)

Do this before copying; it writes nothing and reports per-date/per-source-folder
counts/bytes and `UNKNOWN` assets.

```bash
cd "$SCRIPTS"
PATH="/usr/local/bin:$PATH" PYTHONPATH=. "$PY" \
  -m src.entrypoints.group_assets_non_interactive \
  "/path/to/new-input" "/path/to/staging" --dry-run \
  > "$BACKUP/group-dryrun.log" 2>&1
```

Useful options:
- `--exclude DIR` (repeatable) to skip source folders.
- `--check-duplicates --ledger "$ARCHIVE/ledger.json"` to hash source files and
  report duplicates against the archive ledger plus duplicates within source.
  This is expensive for large collections; run it separately when acceptable.
- The safe scanner skips `@eaDir`, hidden/system folders, and non-media files.

Check whether the input and output fit in free space before any real copy. If the
dataset is larger than free space, first report dates/duplicates and plan batches
or storage expansion; do not start a copy that will fill the volume.

### 3. Split input into day folders (`Group Assets`, real run)

```bash
cd "$SCRIPTS"
PATH="/usr/local/bin:$PATH" PYTHONPATH=. "$PY" \
  -m src.entrypoints.group_assets_non_interactive \
  "/path/to/new-input" "/path/to/staging" \
  > "$BACKUP/group-run.log" 2>&1
```

- Staging should have its **own** `ledger.json` (`<staging>/ledger.json`), not the
  archive ledger. Sharing the archive ledger here would record staging paths and
  make organize skip the archive copy.
- Output is `<staging>/YYYY.MM.DD/<filename>_AM_000N.<ext>` plus manifest/ledger.
- Same-content assets are skipped; filename conflicts bump `_AM_000N`.

### 4. Review full organize plan (`Organize Assets` dry-run)

```bash
cd "$SCRIPTS"
PATH="/usr/local/bin:$PATH" PYTHONPATH=. "$PY" \
  -m src.entrypoints.organize_assets_non_interactive \
  "/path/to/staging" "$ARCHIVE" \
  --ledger "$ARCHIVE/ledger.json" --dry-run \
  > "$BACKUP/organize-dryrun.log" 2>&1
```

Review:
- planned copies vs duplicate skips,
- version conflicts,
- `UNKNOWN` date assets (they will go flat to `$ARCHIVE/UNKNOWN/`),
- bytes to copy vs free space.

Exit criteria: accept exceptions or exclude them with `--exclude` on staging
scan; do not proceed on unexplained conflicts.

### 5. Pilot and recovery check

Before a full migration:
- Run organize on a small subset into a temporary destination; verify dated and
  `UNKNOWN` output, duplicate skip, conflict versioning (`AM_0001` kept,
  `AM_0002` created), manifest analysis, and permissions.
- Test lock contention: second run against same destination must fail with
  `Another operation is already running`.
- Optionally interrupt a small run and restart; confirm checkpoint/resume leaves
  no duplicate `AM_0002` versions and lock releases.
- Test `rollback_migration.py` (kept in the migration backup dir) in dry-run mode
  against the pilot manifest.

### 6. Full migration (run on NAS, detached)

Use `nohup` with output redirected to a backup log; save PID for monitoring.
Run only one heavy NAS job at a time (avoid concurrent analyze/backfill — disk
contention makes both much slower).

```bash
cd "$SCRIPTS"
nohup env PATH="/usr/local/bin:$PATH" PYTHONPATH=. "$PY" \
  -m src.entrypoints.organize_assets_non_interactive \
  "/path/to/staging" "$ARCHIVE" \
  --ledger "$ARCHIVE/ledger.json" \
  --checkpoint-every 500 \
  > "$BACKUP/organize-full.log" 2>&1 < /dev/null &
echo $! > "$BACKUP/organize-full.pid"
```

Monitoring from short SSH sessions:
```bash
ps -p "$(cat $BACKUP/organize-full.pid)" -o pid=,etime=,comm=
tr '\r' '\n' < "$BACKUP/organize-full.log" | tail -2
df -h /volume1 | tail -1
```
The organizer keeps `.album-manager-cli.lock` in the destination while running,
never overwrites existing files, skips known content hashes, versions filename
conflicts, and writes a timestamped `manifest_YYYYMMDD_HHMMSS.json`.

### 7. Verification and acceptance

1. **Manifest integrity** (hashes source+destination pairs; can take hours):
   ```bash
   cd "$SCRIPTS"
   PATH="/usr/local/bin:$PATH" PYTHONPATH=. "$PY" \
     -m src.entrypoints.analyze_manifest_non_interactive \
     "$ARCHIVE/manifest_YYYYMMDD_HHMMSS.json" \
     > "$BACKUP/analyze.log" 2>&1
   ```
   Expect 0 mismatches/errors.
2. **Count reconciliation**: scanned = copied + skipped; manifest album entries
   have unique destinations; repeats exist.
3. **Pre-migration snapshot compare**: compare before-migration file list to
   current paths; expect 0 missing/0 changed.
4. **Ledger coverage**: all manifest destinations are in `ledger.json`, all ledger
   destinations exist, no paths under staging/system dirs; rerun backfill with
   `--exclude Others` and expect `processed=0` / all scanned known.
5. **Layout/permissions**: dated files under `YYYY/YYYY.MM.DD/`, undated flat in
   `UNKNOWN/`, no `UNKNOWN/UNKNOWN`; new entries inherit `777`/`agent-access:users`
   or expected ACL; `#recycle` has no new files.
6. **Rollback dry-run**: run `rollback_migration.py` on the new manifest with
   `--ledger-backup "$BACKUP/ledger.before-migration.json"` (dry-run by default)
   and confirm only copied album entries are listed.
7. Keep staging source untouched until acceptance and agreed grace period.

### 8. Finalization

- Save final `ledger.json` and migration manifest copies + SHA-256 checksums in
  `BACKUP`.
- Re-enable updater Task Scheduler task `3` and verify `/etc/crontab` line and
  next trigger.
- Back up/snapshot the archive ledger after any metadata move; keep staging source
  until retention date, then remove/archive it.
- If requested, start Synology Photos and verify it indexes the new layout.

## Long-running task pattern on the NAS

```bash
# start detached
nohup env PATH="/usr/local/bin:$PATH" PYTHONPATH=. "$PY" -m ... \
  > "$BACKUP/job.log" 2>&1 < /dev/null &
echo $! > "$BACKUP/job.pid"

# monitor from a separate short SSH command
ps -p "$(cat $BACKUP/job.pid)" -o pid=,etime=,comm=
tr '\r' '\n' < "$BACKUP/job.log" | tail -2
```

- Prefix commands with `PATH="/usr/local/bin:$PATH"` when videos are involved so
  `ffprobe` resolves.
- Checkpointed ledgers save periodically (default every 500 new entries); an
  interrupted run can be restarted safely.
- `nohup` keeps jobs alive if SSH disconnects. Do not run concurrent heavy hash
  jobs on the same volume.

## Rollback pattern

Keep `rollback_migration.py` from the migration backup directory. It is dry-run
by default and requires `--apply` to delete files listed under manifest `albums`
(never manifest `repeats` or existing files), refuses paths outside the archive
root, and can restore the ledger backup:

```bash
ROLLBACK="/volume1/homes/docinho.framboesa/Scripts/album-manager-backups/<run>/rollback_migration.py"
"$ROLLBACK" "$ARCHIVE/manifest_YYYYMMDD_HHMMSS.json" \
  --ledger-backup "/volume1/homes/docinho.framboesa/Scripts/album-manager-backups/<run>/ledger.before-migration.json"
# then repeat with --apply only after reviewing dry-run output
```

## Safety checklist

- No credentials in repository, docs, logs, or command history.
- Source is never modified or deleted until verification + grace period.
- Staging ledger and archive ledger are separate files; organize uses archive ledger.
- Back up `ledger.json` before migration; keep ledger/manifest hashes.
- Never overwrite existing destination files; organizer handles conflicts safely.
- Pause updater task during migration; restore afterwards.
- Do not mix heavy jobs concurrently; monitor disk space and locks.
- Current NAS paths use `/volume1/Photo Album`; Synology Photos may be stopped by
  the operator — respect its state unless asked.
