# wporg-plugin-submit

A portable [Agent Skill](https://www.anthropic.com/news/skills) for getting **any** WordPress
plugin through the wordpress.org **automated scan** and **manual review** without re-uploading
five times. Battle-tested against real multi-round reviews — it encodes the exact things that
get a plugin rejected (enqueue, nonces, sanitize/escape, prefixes, hidden files, readme/header
drift, policy guidelines, AI/Abilities/MCP rules) and the discipline that ends the loop
(*the examples are a sample — sweep the whole tree*).

Ships runnable scripts: a clean-zip builder and a pre-upload preflight.

## Install

This repo **is** the skill — a single self-contained folder with `SKILL.md` at its root, the
[Agent Skills](https://docs.anthropic.com/en/docs/agents-and-tools/agent-skills) standard. That
one folder installs anywhere a Claude skill is consumed.

### One-liner (Claude Code, personal skills)

```bash
git clone https://github.com/Moksa1123/wporg-plugin-submit \
  ~/.claude/skills/wporg-plugin-submit
```

…or clone anywhere and run the installer (copies into `~/.claude/skills/`, override the target
with an argument or `CLAUDE_SKILLS_DIR`):

```bash
git clone https://github.com/Moksa1123/wporg-plugin-submit && cd wporg-plugin-submit
bash install.sh                      # → ~/.claude/skills/wporg-plugin-submit
# Windows PowerShell:  ./install.ps1
```

Then invoke it in Claude Code with `/wporg-plugin-submit`.

### Per-platform paths

| Platform | Where the folder goes |
|---|---|
| **Claude Code** (personal) | `~/.claude/skills/wporg-plugin-submit/` |
| **Claude Code** (per-project) | `<project>/.claude/skills/wporg-plugin-submit/` |
| **Claude.ai / Claude Desktop** | Settings → **Capabilities → Skills** → upload the folder (zip it first) |
| **Claude Agent SDK** | place the folder in your agent's skills directory (or point the SDK's skill loader at it) |
| **Claude API** (code execution / Skills) | upload the folder via the Skills API / include it in the container's skills path |
| **Manual / any tool** | copy the folder so `SKILL.md` sits at `…/skills/wporg-plugin-submit/SKILL.md` |

The skill loader only needs `SKILL.md`'s YAML frontmatter (`name`, `description`); the bundled
`README.md`, `LICENSE`, and `install.*` files are inert payload and safe to ship alongside.

## Use

Once installed, just describe the task ("package this plugin for wp.org", "the reviewer flagged
nonces", "the upload scan rejected hidden files") — or call `/wporg-plugin-submit`. The skill
routes you to the right reference and runs the scripts:

```bash
# build a clean install zip from the plugin git root
scripts/build-zip.sh                       # auto-detects slug + version from the main file
scripts/build-zip.sh --vendor /path/to/no-dev-vendor   # when composer isn't on PATH

# pre-flight before uploading (exits non-zero if anything would fail the scan)
scripts/preflight.sh my-plugin-1.4.0.zip
```

When the reviewer emails feedback, `references/review-categories.md` has the canonical fix and a
ready reply paragraph per category; `references/real-review-lessons.md` has the per-category
sweep commands so the same category doesn't come back next round.

## What's inside

```
wporg-plugin-submit/
├── SKILL.md                       # entry: gates, quick checklist, workflow, gotchas
├── install.sh / install.ps1       # copy the skill into a Claude skills directory
├── references/
│   ├── plugin-check.md            # PCP runbook: UI/CLI, all 31 checks → fix map, errors vs warnings
│   ├── automated-scan.md          # upload-scan hard-blocks (hidden files, prefixes, DB, i18n)
│   ├── review-categories.md       # the 4 manual-review categories + fixes + reply phrasing
│   ├── real-review-lessons.md     # battle-tested: sample→sweep, 3-case nonce, phpcs≠escape, paths
│   ├── prefixing.md               # every global's prefix rule + what NOT to fix
│   ├── sanitization-escaping.md   # sanitize/validate/escape + $wpdb->prepare + webhooks
│   ├── enqueue.md                 # JS/CSS enqueue, inline, gating, block assets, gateway forms
│   ├── i18n.md                    # textdomain/literal strings/translators/JS i18n
│   ├── capabilities.md            # authz, current_user_can, REST permission_callback
│   ├── guidelines.md              # policy: license/remote code/tracking/nags/trademarks/disclosure
│   ├── readme-txt.md              # readme.txt format spec (headers, tags, screenshots, services)
│   ├── abilities-ai-mcp.md        # AI plugins: Abilities API + AI Client + MCP review rules
│   ├── security-extras.md         # files/WP_Filesystem, uploads, SSRF, disallowed calls, paths
│   ├── uninstall.md               # uninstall.php data cleanup; lifecycle; don't delete user data
│   └── packaging.md               # build recipe + version/header/readme sync + zip separators + .mo
├── scripts/
│   ├── build-zip.sh               # git archive → strip dev+dotfiles → vendor --no-dev → zip
│   └── preflight.sh               # hidden-file scan, version sync, header/readme, vendor, PHPCS
└── data/
    └── plugin-check-errors.csv    # scan / PHPCS / PCP codes → fix → reference
```

## License

MIT — see [LICENSE](LICENSE). — [moksa](https://moksaweb.com)
