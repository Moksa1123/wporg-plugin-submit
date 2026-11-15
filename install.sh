#!/usr/bin/env bash
# Install the wporg-plugin-submit skill into a Claude skills directory.
#
# Usage:
#   bash install.sh                 # → ~/.claude/skills/wporg-plugin-submit
#   bash install.sh /path/to/skills # → /path/to/skills/wporg-plugin-submit
#   CLAUDE_SKILLS_DIR=... bash install.sh
set -euo pipefail

SKILL_NAME="wporg-plugin-submit"
SRC_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DEST_ROOT="${1:-${CLAUDE_SKILLS_DIR:-$HOME/.claude/skills}}"
DEST="$DEST_ROOT/$SKILL_NAME"

mkdir -p "$DEST"
for item in SKILL.md EXAMPLES.md README.md LICENSE references scripts data examples evals; do
  [ -e "$SRC_DIR/$item" ] && cp -R "$SRC_DIR/$item" "$DEST/"
done
chmod +x "$DEST/scripts/"*.sh 2>/dev/null || true

echo "✓ installed $SKILL_NAME → $DEST"
echo "  Claude Code: invoke with /$SKILL_NAME"
