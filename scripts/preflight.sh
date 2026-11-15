#!/usr/bin/env bash
#
# preflight.sh — pre-upload checks for a wordpress.org plugin package.
#
# Catches the things that fail the automated scan or look sloppy to a reviewer,
# BEFORE you upload: hidden files, version drift, header/readme requires mismatch,
# dev deps leaking into vendor/, PHPCS errors (if a ruleset is present), and a
# grep-level scan for unprefixed globals, raw <script>/<style>, missing nonce
# checks and forbidden functions (eval & co). The code scans are heuristics: the
# real gate is Plugin Check (PCP); see references/plugin-check.md.
#
# Usage:
#   scripts/preflight.sh <plugin-dir>            # check an unzipped plugin dir
#   scripts/preflight.sh <built.zip>             # check a built zip (extracts to temp)
#   scripts/preflight.sh                         # default: current dir
#
# Optional environment:
#   WPORG_PREFIX=abcd,Abcd   plugin prefix(es) for check [7]; default = the most
#                            common first word of the plugin's own global names
#
#   WPORG_PREFLIGHT_BASH=1   use the bash checks below even when Python is available
#
# Exit code 0 = all pass, 1 = at least one FAIL, 2 = bad target.
# With Python 3.8+ on PATH this hands over to scripts/preflight.py (same checks,
# same output, much faster on Windows). Otherwise the bash version below runs;
# it requires grep, find, awk, unzip (for zips). Rule sources: data/rules.csv.
set -uo pipefail

if [ -z "${WPORG_PREFLIGHT_BASH:-}" ]; then
  for py in python3 python; do
    if command -v "$py" >/dev/null 2>&1 && "$py" -c 'import sys; sys.exit(sys.version_info < (3, 8))' >/dev/null 2>&1; then
      exec "$py" "$(dirname "$0")/preflight.py" "$@"
    fi
  done
fi

TARGET="${1:-$(pwd)}"
FAILS=0
pass(){ echo "  ✓ $1"; }
fail(){ echo "  ✗ FAIL: $1"; FAILS=$((FAILS+1)); }
warn(){ echo "  ! warn: $1"; }
indent(){ sed 's/^/        /'; }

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

# Plugin-owned PHP files (vendor/ and node_modules/ are third-party code).
PHP_FILES="$(find "$DIR" -name '*.php' -not -path '*/vendor/*' -not -path '*/node_modules/*' 2>/dev/null | sort)"
# grep over plugin-owned PHP, skipping comment-only lines. Prints file:line:text.
php_grep(){ [ -n "$PHP_FILES" ] || return 0; echo "$PHP_FILES" | tr '\n' '\0' | xargs -0 grep -nHE "$@" 2>/dev/null | grep -vE '^[^:]+:[0-9]+:[[:space:]]*(\*|//|#|/\*)' || true; }
rel(){ sed "s#^$DIR/##"; }

MAIN_FILE="$(grep -lE '^\s*\*?\s*Plugin Name:' "$DIR"/*.php 2>/dev/null | head -1 || true)"
[ -n "$MAIN_FILE" ] || MAIN_FILE="$(grep -rlE '^\s*\*?\s*Plugin Name:' --include='*.php' "$DIR" 2>/dev/null | grep -v '/vendor/' | head -1 || true)"
README="$(find "$DIR" -maxdepth 2 -iname 'readme.txt' | head -1 || true)"

# --- 1. hidden files (automated-scan hard block) ------------------------------
echo "[1] hidden files"
HIDDEN="$(find "$DIR" -name '.*' -not -name '.' -not -name '..' 2>/dev/null || true)"
if [ -z "$HIDDEN" ]; then pass "no hidden files"; else fail "hidden files present:"; echo "$HIDDEN" | indent; fi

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
# Version constant: `const X_VERSION = '1.2.3';` or `define( 'X_VERSION', '1.2.3' );`
# (single or double quotes), main file first, then the plugin's other PHP files.
const_ver_in(){
  grep -hoE "(VERSION|_VER)[[:space:]]*=[[:space:]]*['\"][0-9][^'\"]*['\"]" "$@" 2>/dev/null | head -1 | grep -oE "['\"][0-9][^'\"]*['\"]" | tr -d "'\""
  grep -hoE "define[[:space:]]*\([[:space:]]*['\"][A-Za-z0-9_]*(VERSION|_VER)['\"][[:space:]]*,[[:space:]]*['\"][0-9][^'\"]*['\"]" "$@" 2>/dev/null | head -1 | sed -E "s/.*,[[:space:]]*['\"]//; s/['\"]$//"
}
if [ -n "$MAIN_FILE" ]; then
  HDR_VER="$(grep -m1 -E '^\s*\*?\s*Version:' "$MAIN_FILE" | sed -E 's/.*Version:\s*//; s/\s*$//')"
  CONST_VER="$(const_ver_in "$MAIN_FILE" | head -1)"
  if [ -z "$CONST_VER" ] && [ -n "$PHP_FILES" ]; then
    CONST_VER="$(echo "$PHP_FILES" | tr '\n' '\0' | xargs -0 cat 2>/dev/null | const_ver_in - | head -1)"
  fi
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
  for pair in "Requires at least|^[[:space:]*]*Requires at least" "Requires PHP|^[[:space:]*]*Requires PHP" "WC requires at least|^[[:space:]*]*WC requires at least"; do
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
  # Whole plugin, not just src/: reviewers sample every file.
  if phpcs --standard="$RULESET" -q --report=summary --extensions=php --ignore='*/vendor/*,*/node_modules/*' "$DIR" >/dev/null 2>&1; then pass "PHPCS clean"; else fail "PHPCS reported issues (run phpcs to see)"; fi
else warn "phpcs not run (no phpcs binary or ruleset; package ships without ruleset by design)"; fi

# --- 7. prefixes (WPCS PrefixAllGlobals, min 4 chars; reserved wp_ __ _) ------
echo "[7] prefixes"
# kind<TAB>name<TAB>file for every global the plugin declares outside a namespace.
DECLS="$(printf '%s\n' "$PHP_FILES" | while IFS= read -r f; do
  [ -n "$f" ] || continue
  grep -qE '^[[:space:]]*namespace[[:space:]]+[A-Za-z]' "$f" && ns=1 || ns=0
  # File name via ENVIRON, not -v: -v would treat the backslashes of a Windows path as escapes.
  WPORG_F="$f" awk -v ns="$ns" -v q="'" '
    BEGIN { f = ENVIRON["WPORG_F"]; Q = "[\"" q "]"
            DEF = "define[ \t]*[(][ \t]*" Q "[A-Za-z_][A-Za-z0-9_]*" Q
            OPT = "add_option[ \t]*[(][ \t]*" Q "[A-Za-z_][A-Za-z0-9_-]*" Q }
    function name_of(s) { sub("^[^(]*[(][ \t]*" Q, "", s); sub(Q "$", "", s); return s }
    ns==0 && match($0, /^function[ \t]+&?[A-Za-z_][A-Za-z0-9_]*/) { s=substr($0,RSTART,RLENGTH); sub(/^function[ \t]+&?/,"",s); print "function\t" s "\t" f }
    ns==0 && match($0, /^((abstract|final|readonly)[ \t]+)*(class|interface|trait|enum)[ \t]+[A-Za-z_][A-Za-z0-9_]*/) { s=substr($0,RSTART,RLENGTH); sub(/.*(class|interface|trait|enum)[ \t]+/,"",s); print "class\t" s "\t" f }
    match($0, DEF) { print "constant\t" name_of(substr($0,RSTART,RLENGTH)) "\t" f }
    match($0, OPT) { print "option\t" name_of(substr($0,RSTART,RLENGTH)) "\t" f }
  ' "$f"
done)"
if [ -z "$DECLS" ]; then
  pass "no global functions/classes/constants/options declared"
else
  if [ -n "${WPORG_PREFIX:-}" ]; then PREFIXES="$(echo "$WPORG_PREFIX" | tr 'A-Z,' 'a-z ')"
  else
    # Most common first word (up to the first _ or lower→Upper boundary), lowercased.
    PREFIXES="$(echo "$DECLS" | cut -f2 | sed -E 's/^_+//; s/([a-z0-9])([A-Z]).*/\1/; s/_.*//' | tr 'A-Z' 'a-z' | sort | uniq -c | sort -rn | awk 'NR==1{print $2}')"
  fi
  echo "      prefix: $PREFIXES"
  BAD="$(echo "$DECLS" | awk -F'\t' -v pre="$PREFIXES" '
    BEGIN { n=split(pre, P, " ") }
    { name=$2; low=tolower(name); why="" }
    low ~ /^wp_/ || name ~ /^_/ { why="reserved prefix (wp_ / __ / _)" }
    why=="" { ok=0; for (i=1;i<=n;i++) if (index(low, P[i])==1) ok=1; if (!ok) why="not prefixed with " pre }
    why!="" { print $1 " " name " — " why "  (" $3 ")" }')"
  SHORT=""
  for p in $PREFIXES; do [ "${#p}" -lt 4 ] && SHORT="$SHORT $p"; done
  [ -n "$SHORT" ] && fail "prefix shorter than 4 characters:$SHORT (WPCS MIN_PREFIX_LENGTH = 4)"
  if [ -n "$BAD" ]; then fail "unprefixed or reserved global names:"; echo "$BAD" | rel | indent; fi
  [ -z "$SHORT" ] && [ -z "$BAD" ] && pass "all $(echo "$DECLS" | wc -l | tr -d ' ') global names use '$PREFIXES'"
fi

# --- 8. enqueue: no raw <script>/<style>/<link rel=stylesheet> ----------------
echo "[8] enqueue (no raw script/style tags)"
RAW="$(php_grep -i "<script|<style|<link[^>]*stylesheet" | grep -viE "type=[\\\\\"']*text/(template|x-template|html)" || true)"
if [ -z "$RAW" ]; then pass "no raw <script>/<style> in PHP"
else fail "raw tags (use wp_enqueue_* / wp_add_inline_script|style):"; echo "$RAW" | rel | cut -c1-160 | indent; fi

# --- 9. nonce + capability on request handlers --------------------------------
echo "[9] nonce + capability"
NONCE_RX='check_ajax_referer|check_admin_referer|wp_verify_nonce'
IGNORE_RX='phpcs:(ignore|disable).*WordPress\.Security\.NonceVerification'
NO_NONCE=""; NO_CAP=""
while IFS= read -r f; do
  [ -n "$f" ] || continue
  grep -qE '\$_(POST|REQUEST)\[' "$f" || continue
  if ! grep -qE "$NONCE_RX" "$f" && ! grep -qE "$IGNORE_RX" "$f"; then NO_NONCE="$NO_NONCE$f"$'\n'
  elif grep -qE "$NONCE_RX" "$f" && ! grep -qE 'current_user_can' "$f"; then NO_CAP="$NO_CAP$f"$'\n'; fi
done <<< "$PHP_FILES"
HANDLERS="$(php_grep "add_action[[:space:]]*\([[:space:]]*['\"](wp_ajax_|admin_post_)" | head -1)"
if [ -n "$HANDLERS" ] && [ -z "$(php_grep "$NONCE_RX" | head -1)" ]; then
  fail "wp_ajax_/admin_post_ handlers registered but no nonce check anywhere"
fi
if [ -n "$NO_NONCE" ]; then fail "reads \$_POST/\$_REQUEST with no nonce check (or documented phpcs:ignore) in the file:"; printf '%s' "$NO_NONCE" | rel | indent; fi
if [ -n "$NO_CAP" ]; then warn "nonce checked but no current_user_can() in:"; printf '%s' "$NO_CAP" | rel | indent; fi
[ -z "$NO_NONCE" ] && { [ -z "$HANDLERS" ] || [ -n "$(php_grep "$NONCE_RX" | head -1)" ]; } && pass "every file reading \$_POST/\$_REQUEST verifies a nonce"

# --- 10. forbidden functions (PCP ruleset Generic.PHP.ForbiddenFunctions) ------
echo "[10] eval & forbidden functions"
FORBID="$(php_grep "(^|[^A-Za-z0-9_>:\$])(eval|create_function|passthru|proc_open|str_rot13|move_uploaded_file)[[:space:]]*\(" || true)"
if [ -z "$FORBID" ]; then pass "no eval/create_function/passthru/proc_open/str_rot13/move_uploaded_file"
else fail "forbidden functions (PCP error):"; echo "$FORBID" | rel | cut -c1-160 | indent; fi
B64="$(php_grep "(^|[^A-Za-z0-9_>:\$])base64_decode[[:space:]]*\(" | head -3)"
[ -n "$B64" ] && { warn "base64_decode() — reviewers check it is not hiding code:"; echo "$B64" | rel | cut -c1-160 | indent; }

[ -n "$CLEANUP" ] && rm -rf "$CLEANUP"
echo ""
if [ "$FAILS" -eq 0 ]; then echo "✓ PREFLIGHT PASS — safe to upload"; exit 0
else echo "✗ PREFLIGHT: $FAILS check(s) failed — fix before uploading"; exit 1; fi
