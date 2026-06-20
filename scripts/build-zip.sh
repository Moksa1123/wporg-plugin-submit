#!/usr/bin/env bash
#
# build-zip.sh — build a clean wordpress.org install zip from a git plugin repo.
#
# Produces <slug>/<...> at the zip root, containing ONLY shippable files:
# main file, src/assets/templates/languages, built assets, vendor (--no-dev),
# readme.txt, LICENSE, composer.json, uninstall.php. Strips ALL dev files and
# EVERY dotfile (.gitkeep etc.) so the automated scan's hidden_files check passes.
#
# Usage:
#   scripts/build-zip.sh [--dir <plugin-root>] [--slug <slug>] [--out <dir>] \
#                        [--vendor <prebuilt-no-dev-vendor-dir>]
#
# Run from the plugin git root, or pass --dir. Requires: git, tar.
# vendor/: uses `composer install --no-dev` if composer is on PATH; otherwise pass
# --vendor pointing at a prebuilt --no-dev vendor/ (e.g. extracted from a prior zip).
set -euo pipefail

PLUGIN_DIR="$(pwd)"
SLUG=""
OUT_DIR="$(pwd)"
VENDOR_SRC=""

while [ $# -gt 0 ]; do
  case "$1" in
    --dir)    PLUGIN_DIR="$2"; shift 2 ;;
    --slug)   SLUG="$2"; shift 2 ;;
    --out)    OUT_DIR="$2"; shift 2 ;;
    --vendor) VENDOR_SRC="$2"; shift 2 ;;
    *) echo "unknown arg: $1" >&2; exit 2 ;;
  esac
done

cd "$PLUGIN_DIR"
[ -d .git ] || { echo "ERROR: $PLUGIN_DIR is not a git repo (build from tracked HEAD)." >&2; exit 1; }

# --- detect main plugin file + slug + version ---------------------------------
MAIN_FILE="$(grep -rlE '^\s*\*?\s*Plugin Name:' --include='*.php' --max-count=1 . 2>/dev/null | head -1 || true)"
[ -n "$MAIN_FILE" ] || { echo "ERROR: no plugin main file (Plugin Name: header) found." >&2; exit 1; }
MAIN_FILE="${MAIN_FILE#./}"

if [ -z "$SLUG" ]; then
  SLUG="$(grep -m1 -E 'Text Domain:' "$MAIN_FILE" | sed -E 's/.*Text Domain:\s*//; s/\s*$//' || true)"
  [ -n "$SLUG" ] || SLUG="$(basename "$(pwd)")"
fi
VERSION="$(grep -m1 -E '^\s*\*?\s*Version:' "$MAIN_FILE" | sed -E 's/.*Version:\s*//; s/\s*$//' || echo '0.0.0')"

echo "→ plugin: $MAIN_FILE   slug: $SLUG   version: $VERSION"

# --- stage from clean tracked HEAD --------------------------------------------
STAGE="$(mktemp -d)"
DEST="$STAGE/$SLUG"
mkdir -p "$DEST"
git archive HEAD | tar -x -C "$DEST"

# --- strip dev files ----------------------------------------------------------
( cd "$DEST" && rm -rf \
    scripts phpcs.xml phpcs.xml.dist .phpcs.xml.dist tests phpunit.xml phpunit.xml.dist \
    package.json package-lock.json yarn.lock composer.lock webpack.config.js \
    .gitignore .gitattributes .editorconfig .github .wordpress-org bin Makefile \
    node_modules .git 2>/dev/null || true )

# --- strip EVERY dotfile (hidden_files hard-block) ----------------------------
find "$DEST" -name '.*' -not -name '.' -not -name '..' -exec rm -rf {} + 2>/dev/null || true

# --- vendor (--no-dev) --------------------------------------------------------
if [ -f "$DEST/composer.json" ] && grep -q "vendor/autoload" "$DEST/$MAIN_FILE" 2>/dev/null; then
  if [ -n "$VENDOR_SRC" ]; then
    echo "→ using prebuilt vendor: $VENDOR_SRC"
    rm -rf "$DEST/vendor"; cp -r "$VENDOR_SRC" "$DEST/vendor"
  elif command -v composer >/dev/null 2>&1; then
    echo "→ composer install --no-dev"
    ( cd "$DEST" && composer install --no-dev --no-interaction --optimize-autoloader --quiet )
    rm -f "$DEST/composer.lock"
  else
    echo "WARNING: main file requires vendor/autoload but composer is not on PATH and" >&2
    echo "         --vendor was not given. Zip will MISSING vendor/ → fatal on activation." >&2
    echo "         Re-run with --vendor <prebuilt-no-dev-vendor-dir>." >&2
  fi
  # vendor may ship its own dotfiles — strip again
  find "$DEST" -name '.*' -not -name '.' -not -name '..' -exec rm -rf {} + 2>/dev/null || true
fi

# --- zip (root folder == slug) ------------------------------------------------
ZIP="$OUT_DIR/$SLUG-$VERSION.zip"
rm -f "$ZIP"
if command -v zip >/dev/null 2>&1; then
  ( cd "$STAGE" && zip -rq "$ZIP" "$SLUG" )
elif command -v powershell >/dev/null 2>&1; then
  powershell -NoProfile -Command "Compress-Archive -Path '$(cygpath -w "$DEST" 2>/dev/null || echo "$DEST")' -DestinationPath '$(cygpath -w "$ZIP" 2>/dev/null || echo "$ZIP")' -Force" >/dev/null
else
  echo "ERROR: neither zip nor powershell available to compress." >&2; exit 1
fi

HIDDEN="$(cd "$DEST" && find . -name '.*' -not -name '.' -not -name '..' | wc -l)"
echo "✓ built: $ZIP"
echo "  hidden files in package: $HIDDEN (must be 0)"
rm -rf "$STAGE"
