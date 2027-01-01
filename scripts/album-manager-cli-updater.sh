#!/usr/bin/env bash
set -Eeuo pipefail

REPO="${ALBUM_MANAGER_REPO:-Sousa99/album-manager-cli}"
APP_NAME="${ALBUM_MANAGER_APP_NAME:-album-manager-cli}"
KEEP_VERSIONS="${ALBUM_MANAGER_KEEP_VERSIONS:-3}"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
INSTALL_ROOT="${ALBUM_MANAGER_INSTALL_ROOT:-$SCRIPT_DIR}"

if [ -z "${ALBUM_MANAGER_UV_HOME:-}" ]; then
  if [ -x "/var/services/homes/agent-access/.local/bin/uv" ]; then
    UV_HOME="/var/services/homes/agent-access"
  else
    UV_HOME="${HOME}"
  fi
else
  UV_HOME="${ALBUM_MANAGER_UV_HOME}"
fi

UV_BIN="${UV_BIN:-$UV_HOME/.local/bin/uv}"
STATE_FILE="$INSTALL_ROOT/.${APP_NAME}.installed-release"
CURRENT_LINK="$INSTALL_ROOT/${APP_NAME}-current"
LOCK_DIR="$INSTALL_ROOT/.${APP_NAME}.updater.lock"
RELEASE_API_URL="${ALBUM_MANAGER_RELEASE_API_URL:-https://api.github.com/repos/$REPO/releases/latest}"

export HOME="$UV_HOME"
export PATH="$UV_HOME/.local/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"

log() {
  printf '[%s] %s\n' "$(date '+%Y-%m-%d %H:%M:%S')" "$*"
}

fail() {
  log "ERROR: $*"
  exit 1
}

TMP_DIR=""
STAGE_DIR=""
LOCKED=0

cleanup() {
  status=$?
  [ -n "${TMP_DIR:-}" ] && rm -rf "$TMP_DIR"
  [ -n "${STAGE_DIR:-}" ] && rm -rf "$STAGE_DIR"
  if [ "$LOCKED" -eq 1 ]; then
    rmdir "$LOCK_DIR" 2>/dev/null || true
  fi
  if [ "$status" -ne 0 ]; then
    log "Update failed with exit code $status"
  fi
}
trap cleanup EXIT
trap 'log "ERROR: command failed at line $LINENO: $BASH_COMMAND"' ERR

[ -x "$UV_BIN" ] || fail "uv not found at $UV_BIN"
command -v curl >/dev/null 2>&1 || fail "curl not found"
command -v jq >/dev/null 2>&1 || fail "jq not found"
command -v tar >/dev/null 2>&1 || fail "tar not found"
command -v sha256sum >/dev/null 2>&1 || fail "sha256sum not found"

mkdir -p "$INSTALL_ROOT"
cd "$INSTALL_ROOT"

if ! mkdir "$LOCK_DIR" 2>/dev/null; then
  fail "Another updater run is already in progress"
fi
LOCKED=1

TMP_DIR=$(mktemp -d "${TMPDIR:-/tmp}/${APP_NAME}.updater.XXXXXX")
RELEASE_JSON="$TMP_DIR/release.json"

log "Checking latest release for $REPO"
curl -fsSL --retry 3 --connect-timeout 10 --max-time 60 \
  -H 'Accept: application/vnd.github+json' \
  -H "User-Agent: $APP_NAME-updater" \
  "$RELEASE_API_URL" -o "$RELEASE_JSON" \
  || fail "Could not fetch latest release metadata"

TAG=$(jq -r '.tag_name // empty' "$RELEASE_JSON")
[ -n "$TAG" ] || fail "Latest release has no tag_name"
VERSION="${TAG#v}"

if [ -f "$STATE_FILE" ] && [ "$(cat "$STATE_FILE")" = "$TAG" ]; then
  TARGET_DIR="$INSTALL_ROOT/${APP_NAME}-${VERSION}"
  if [ -d "$TARGET_DIR" ]; then
    ln -sfn "${APP_NAME}-${VERSION}" "$CURRENT_LINK"
    log "Already up to date at $TAG"
    exit 0
  fi
fi

ASSET_NAME=$(jq -r --arg ver "$VERSION" \
  '[.assets[] | select(.name == "album_manager_cli-\($ver).tar.gz")][0].name
   // ([.assets[] | select(.name | endswith(".tar.gz"))][0].name // empty)' \
  "$RELEASE_JSON")
[ -n "$ASSET_NAME" ] || fail "No .tar.gz release asset found for $TAG"

ASSET_URL=$(jq -r --arg name "$ASSET_NAME" \
  '.assets[] | select(.name == $name) | .browser_download_url' "$RELEASE_JSON")
CHECKSUM_URL=$(jq -r \
  '.assets[] | select(.name == "checksums.txt") | .browser_download_url' "$RELEASE_JSON")

[ -n "$ASSET_URL" ] || fail "Could not find download URL for $ASSET_NAME"
[ -n "$CHECKSUM_URL" ] || fail "Release $TAG is missing checksums.txt; refusing unverified update"

log "Downloading $ASSET_NAME from $TAG"
curl -fsSL --retry 3 --connect-timeout 10 --max-time 600 \
  "$ASSET_URL" -o "$TMP_DIR/$ASSET_NAME" \
  || fail "Could not download $ASSET_NAME"
curl -fsSL --retry 3 --connect-timeout 10 --max-time 60 \
  "$CHECKSUM_URL" -o "$TMP_DIR/checksums.txt" \
  || fail "Could not download checksums.txt"

CHECK_LINE=$(awk -v asset="$ASSET_NAME" '
  {
    name = $2
    sub(/^\*/, "", name)
    sub(/^\.\//, "", name)
    if (name == asset) {
      print
      exit
    }
  }
' "$TMP_DIR/checksums.txt")
[ -n "$CHECK_LINE" ] || fail "No checksum entry found for $ASSET_NAME"

printf '%s\n' "$CHECK_LINE" | (cd "$TMP_DIR" && sha256sum -c -) \
  || fail "Checksum verification failed for $ASSET_NAME"

EXTRACT_DIR="$TMP_DIR/extracted"
mkdir -p "$EXTRACT_DIR"
tar -xzf "$TMP_DIR/$ASSET_NAME" -C "$EXTRACT_DIR" \
  || fail "Could not extract $ASSET_NAME"

SOURCE_DIR=$(find "$EXTRACT_DIR" -mindepth 1 -maxdepth 1 -type d | head -n 1)
[ -n "$SOURCE_DIR" ] && [ -f "$SOURCE_DIR/pyproject.toml" ] \
  || fail "Unexpected archive layout in $ASSET_NAME"
[ -f "$SOURCE_DIR/uv.lock" ] || fail "Release archive is missing uv.lock"

TARGET_DIR="$INSTALL_ROOT/${APP_NAME}-${VERSION}"
STAGE_DIR="$INSTALL_ROOT/.${APP_NAME}-${VERSION}.staging.$$"
rm -rf "$STAGE_DIR"
mkdir -p "$STAGE_DIR"
cp -a "$SOURCE_DIR"/. "$STAGE_DIR"/

log "Installing dependencies with uv"
(
  cd "$STAGE_DIR"
  "$UV_BIN" sync --frozen --no-dev --no-editable
) || fail "uv sync failed"

log "Running smoke checks"
for module in \
  group_assets_non_interactive \
  organize_assets_non_interactive \
  backfill_ledger_non_interactive \
  analyze_manifest_non_interactive; do
  (
    cd "$STAGE_DIR"
    "$STAGE_DIR/.venv/bin/python" -m "src.entrypoints.${module}" --help >/dev/null
  ) || fail "Smoke check failed for $module"
done

if [ -d "$TARGET_DIR" ]; then
  rm -rf "$TARGET_DIR"
fi
mv "$STAGE_DIR" "$TARGET_DIR"
STAGE_DIR=""
ln -sfn "${APP_NAME}-${VERSION}" "$CURRENT_LINK"
printf '%s\n' "$TAG" > "$STATE_FILE.tmp"
mv "$STATE_FILE.tmp" "$STATE_FILE"

log "Updated $APP_NAME to $TAG"
log "Current version is available at $CURRENT_LINK"

if [ "$KEEP_VERSIONS" -gt 0 ] 2>/dev/null; then
  count=0
  while IFS= read -r old_dir; do
    [ -d "$old_dir" ] || continue
    old_name=$(basename "$old_dir")
    [[ "$old_name" =~ ^${APP_NAME}-[0-9] ]] || continue
    count=$((count + 1))
    if [ "$count" -gt "$KEEP_VERSIONS" ] && [ "$old_name" != "${APP_NAME}-${VERSION}" ]; then
      log "Removing old version $old_name"
      rm -rf "$old_dir"
    fi
  done < <(ls -1dt "$INSTALL_ROOT/${APP_NAME}-"* 2>/dev/null || true)
fi
