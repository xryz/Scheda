#!/bin/sh
# ClearText release installer (Linux/macOS).
# Downloads a wheel and SHA256SUMS.txt from a GitHub release (or takes a local wheel),
# verifies the hash fail-closed, then installs the wheel into an isolated venv and
# links `cleartext` into the user's bin directory.
set -eu

say() { printf '%s\n' "$*"; }
die() { printf 'cleartext-install: %s\n' "$*" >&2; exit 1; }

usage() {
  cat <<'EOF'
usage: install.sh [options]
  --version VER      Version to install (default: 0.7.0b1 or CLEARTEXT_VERSION)
  --repo OWNER/REPO  GitHub repository for release downloads (or CLEARTEXT_RELEASE_REPO)
  --archive FILE     Install a local wheel instead of downloading
  --checksums FILE   SHA256SUMS.txt for --archive (required with --archive)
  --root DIR         Install root (default: ~/.cleartext)
  --bin-dir DIR      Directory for the cleartext symlink (default: ~/.local/bin)
  --python PATH      Python >= 3.12 interpreter (default: python3.12 or python3)
  -h, --help         Show this help
EOF
}

VERSION="${CLEARTEXT_VERSION:-0.7.0b1}"
REPO="${CLEARTEXT_RELEASE_REPO:-}"
ROOT="${CLEARTEXT_HOME:-$HOME/.cleartext}"
BIN_DIR="${CLEARTEXT_BIN_DIR:-$HOME/.local/bin}"
PYTHON="${CLEARTEXT_PYTHON:-}"
ARCHIVE=""
CHECKSUMS=""

while [ $# -gt 0 ]; do
  case "$1" in
    --version) VERSION="${2:?missing value for --version}"; shift 2 ;;
    --repo) REPO="${2:?missing value for --repo}"; shift 2 ;;
    --archive) ARCHIVE="${2:?missing value for --archive}"; shift 2 ;;
    --checksums) CHECKSUMS="${2:?missing value for --checksums}"; shift 2 ;;
    --root) ROOT="${2:?missing value for --root}"; shift 2 ;;
    --bin-dir) BIN_DIR="${2:?missing value for --bin-dir}"; shift 2 ;;
    --python) PYTHON="${2:?missing value for --python}"; shift 2 ;;
    -h|--help) usage; exit 0 ;;
    *) die "unknown option: $1 (try --help)" ;;
  esac
done

if [ -z "$PYTHON" ]; then
  for candidate in python3.12 python3; do
    if command -v "$candidate" >/dev/null 2>&1; then
      if "$candidate" -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 12) else 1)' 2>/dev/null; then
        PYTHON="$candidate"
        break
      fi
    fi
  done
fi
if [ -z "$PYTHON" ] && command -v uv >/dev/null 2>&1; then
  UV_PYTHON="$(uv python find 3.12 2>/dev/null || true)"
  if [ -n "$UV_PYTHON" ] && [ -x "$UV_PYTHON" ]; then
    PYTHON="$UV_PYTHON"
  fi
fi
[ -n "$PYTHON" ] || die "Python >= 3.12 is required (not found)"
"$PYTHON" -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 12) else 1)' \
  || die "$PYTHON is older than 3.12"

WORK="$(mktemp -d "${TMPDIR:-/tmp}/cleartext-install.XXXXXX")"
trap 'rm -rf "$WORK"' EXIT INT TERM

if [ -z "$ARCHIVE" ]; then
  [ -n "$REPO" ] || die "--repo OWNER/REPO is required when downloading (or set CLEARTEXT_RELEASE_REPO)"
  command -v curl >/dev/null 2>&1 || die "curl is required when downloading"
  WHEEL="cleartext-${VERSION}-py3-none-any.whl"
  BASE="https://github.com/${REPO}/releases/download/v${VERSION}"
  say "Downloading ${BASE}/${WHEEL}"
  curl -fsSL "${BASE}/${WHEEL}" -o "${WORK}/${WHEEL}" || die "download failed: ${WHEEL}"
  curl -fsSL "${BASE}/SHA256SUMS.txt" -o "${WORK}/SHA256SUMS.txt" || die "download failed: SHA256SUMS.txt"
  ARCHIVE="${WORK}/${WHEEL}"
  CHECKSUMS="${WORK}/SHA256SUMS.txt"
fi

[ -f "$ARCHIVE" ] || die "archive not found: $ARCHIVE"
[ -n "$CHECKSUMS" ] || die "--checksums FILE is required with --archive"
[ -f "$CHECKSUMS" ] || die "checksums file not found: $CHECKSUMS"

FILENAME="$(basename "$ARCHIVE")"
EXPECTED="$(grep -E "^[0-9a-fA-F]{64}[[:space:]]+\*?${FILENAME}$" "$CHECKSUMS" \
  | awk '{print tolower($1)}' | head -n 1 || true)"
[ -n "$EXPECTED" ] || die "no checksum found for ${FILENAME} in ${CHECKSUMS}"

if command -v sha256sum >/dev/null 2>&1; then
  ACTUAL="$(sha256sum "$ARCHIVE" | awk '{print tolower($1)}')"
elif command -v shasum >/dev/null 2>&1; then
  ACTUAL="$(shasum -a 256 "$ARCHIVE" | awk '{print tolower($1)}')"
else
  die "neither sha256sum nor shasum is available"
fi
[ "$ACTUAL" = "$EXPECTED" ] || die "SHA-256 mismatch for ${FILENAME}: expected ${EXPECTED}, got ${ACTUAL}"
say "SHA-256 verified: ${FILENAME}"

VENV="${ROOT}/venvs/${VERSION}"
mkdir -p "$ROOT/venvs" "$BIN_DIR"
if [ ! -x "$VENV/bin/python" ]; then
  "$PYTHON" -m venv "$VENV" || die "could not create venv at ${VENV}"
fi
"$VENV/bin/python" -m pip install --quiet --no-deps --disable-pip-version-check \
  --force-reinstall "$ARCHIVE" || die "pip install failed"

link_bin() {
  name="$1"
  source="$2"
  [ -x "$source" ] || return 0
  if [ -e "${BIN_DIR}/${name}" ] && [ ! -L "${BIN_DIR}/${name}" ]; then
    die "refusing to overwrite non-symlink ${BIN_DIR}/${name}"
  fi
  ln -sfn "$source" "${BIN_DIR}/${name}"
}
link_bin cleartext "$VENV/bin/cleartext"
link_bin cleartext-coverage "$VENV/bin/cleartext-coverage"

INSTALLED="$("${BIN_DIR}/cleartext" --version 2>/dev/null || true)"
say "Installed ${INSTALLED:-cleartext} at ${VENV}"
say "Binary: ${BIN_DIR}/cleartext"
if ! printf '%s' ":${PATH}:" | grep -q ":${BIN_DIR}:"; then
  say "Add ${BIN_DIR} to PATH to use \`cleartext\` directly."
fi
