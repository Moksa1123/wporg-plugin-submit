#!/usr/bin/env bash
#
# preflight.sh — pre-upload checks for a wordpress.org plugin package.
#
# Catches the things that fail the automated scan or look sloppy to a reviewer,
# BEFORE you upload: hidden files, version drift, header/readme requires mismatch,
# dev deps leaking into vendor/, and PHPCS errors (if a ruleset is present).
#
# Usage:
#   scripts/preflight.sh <plugin-dir>            # check an unzipped plugin dir
#   scripts/preflight.sh <built.zip>             # check a built zip (extracts to temp)
#   scripts/preflight.sh                         # default: current dir
#
# Exit code 0 = all pass, 1 = at least one FAIL. Requires: grep, find, unzip (for zips).
set -uo pipefail

TARGET="${1:-$(pwd)}"
FAILS=0
pass(){ echo "  ✓ $1"; }
fail(){ echo "  ✗ FAIL: $1"; FAILS=$((FAILS+1)); }
warn(){ echo "  ! warn: $1"; }

# --- resolve target to a directory --------------------------------------------
CLEANUP=""
if [ -f "$TARGET" ] && echo "$TARGET" | grep -qiE '\.zip$'; then
  TMP="$(mktemp -d)"; CLEANUP="$TMP"
  unzip -q "$TARGET" -d "$TMP"
  DIR="$(find "$TMP" -mindepth 1 -maxdepth 1 -type d | head -1)"
  [ -n "$DIR" ] || DIR="$TMP"
else
  DIR="$TARGET"
fi
[ -d "$DIR" ] || { echo "ERROR: not a dir or zip: $TARGET" >&2; exit 2; }
echo "→ preflight: $DIR"

MAIN_FILE="$(grep -rlE '^\s*\*?\s*Plugin Name:' --include='*.php' "$DIR" 2>/dev/null | head -1 || true)"
README="$(find "$DIR" -maxdepth 2 -iname 'readme.txt' | head -1 || true)"

# --- 1. hidden files (automated-scan hard block) ------------------------------
echo "[1] hidden files"
HIDDEN="$(find "$DIR" -name '.*' -not -name '.' -not -name '..' 2>/dev/null || true)"
if [ -z "$HIDDEN" ]; then pass "no hidden files"; else fail "hidden files present:"; echo "$HIDDEN" | sed 's/^/        /'; fi

# --- 2. no dev/junk dirs ------------------------------------------------------
echo "[2] dev/junk in package"
for j in node_modules tests .git phpcs.xml webpack.config.js package.json; do
  if find "$DIR" -name "$j" -print -quit 2>/dev/null | grep -q .; then fail "ships '$j'"; else pass "no $j"; fi
done

# --- 3. vendor is --no-dev ----------------------------------------------------
echo "[3] vendor --no-dev"
if [ -d "$DIR/vendor" ]; then
  if find "$DIR/vendor" -maxdepth 2 -type d \( -iname 'squizlabs' -o -iname 'phpunit' -o -iname 'phpcompatibility*' -o -iname 'phpcsstandards' \) -print -quit | grep -q .; then
    fail "vendor/ contains dev deps (run composer install --no-dev)"
  else pass "vendor/ looks --no-dev"; fi
else warn "no vendor/ (ok only if plugin doesn't require composer autoload)"; fi

# --- 4. version sync ----------------------------------------------------------
echo "[4] version sync"
if [ -n "$MAIN_FILE" ]; then
  HDR_VER="$(grep -m1 -E '^\s*\*?\s*Version:' "$MAIN_FILE" | sed -E 's/.*Version:\s*//; s/\s*$//')"
  CONST_VER="$(grep -m1 -oE "(VERSION|_VER)\s*=\s*'[0-9][^']*'" "$MAIN_FILE" | grep -oE "'[0-9][^']*'" | tr -d "'" || true)"
  TAG_VER="$( [ -n "$README" ] && grep -m1 -iE 'Stable tag:' "$README" | sed -E 's/.*[Ss]table tag:\s*//; s/\s*$//' || true)"
  echo "      header=$HDR_VER constant=${CONST_VER:-?} stable_tag=${TAG_VER:-?}"
  ok=1
  [ -n "$CONST_VER" ] && [ "$CONST_VER" != "$HDR_VER" ] && { fail "version constant ($CONST_VER) != header ($HDR_VER)"; ok=0; }
  [ -n "$TAG_VER" ] && [ "$TAG_VER" != "$HDR_VER" ] && { fail "readme Stable tag ($TAG_VER) != header ($HDR_VER)"; ok=0; }
  [ "$ok" = 1 ] && pass "versions agree ($HDR_VER)"
else warn "no main plugin file found"; fi

# --- 5. requires headers: main file vs readme ---------------------------------
echo "[5] requires headers (main file vs readme)"
req_of(){ grep -m1 -iE "$2" "$1" 2>/dev/null | grep -oE '[0-9]+(\.[0-9]+)*' | head -1; }
if [ -n "$MAIN_FILE" ] && [ -n "$README" ]; then
  for pair in "Requires at least|Requires at least" "Requires PHP|Requires PHP" "WC requires at least|WC requires at least"; do
    label="${pair%%|*}"; pat="${pair##*|}"
    m="$(req_of "$MAIN_FILE" "$pat")"; r="$(req_of "$README" "$pat")"
    if [ -n "$m" ] || [ -n "$r" ]; then
      if [ "$m" = "$r" ]; then pass "$label = ${m:-unset} (matches)";
      else fail "$label mismatch: main=${m:-unset} readme=${r:-unset}"; fi
    fi
  done
  # remind about runtime MIN_* gate constants
  if grep -qE "MIN_(WC|PHP|WP)" "$MAIN_FILE" 2>/dev/null; then
    warn "main file has MIN_* gate constant(s) — confirm they match the headers above"
  fi
else warn "need both main file and readme.txt to compare requires"; fi

# --- 6. PHPCS (if ruleset present + phpcs available) --------------------------
echo "[6] PHPCS"
RULESET="$(find "$DIR" -maxdepth 1 \( -name 'phpcs.xml' -o -name 'phpcs.xml.dist' \) | head -1 || true)"
if command -v phpcs >/dev/null 2>&1 && [ -n "$RULESET" ]; then
  if phpcs --standard="$RULESET" -q --report=summary "$DIR/src" >/dev/null 2>&1; then pass "PHPCS clean"; else fail "PHPCS reported issues (run phpcs to see)"; fi
else warn "phpcs not run (no phpcs binary or ruleset; package ships without ruleset by design)"; fi

[ -n "$CLEANUP" ] && rm -rf "$CLEANUP"
echo ""
if [ "$FAILS" -eq 0 ]; then echo "✓ PREFLIGHT PASS — safe to upload"; exit 0
else echo "✗ PREFLIGHT: $FAILS check(s) failed — fix before uploading"; exit 1; fi
