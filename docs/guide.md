# wporg-plugin-submit guide

The long material that used to live in the README: every command, what
preflight checks, the submission and review-email workflows, and the full
file list. The README keeps the short version; `SKILL.md` is what the
assistant follows.

## Commands

Everything goes through one entry point, `python scripts/wporg.py`
(standard library only). `build` calls `scripts/build-zip.sh`, so it needs
bash and git (Git Bash on Windows).

### Look things up

```bash
python scripts/wporg.py search "hidden files"          # English
python scripts/wporg.py search "前綴"                   # Chinese works too
python scripts/wporg.py search "PCP" --domain checks   # one data file
python scripts/wporg.py lookup NonPrefixedFunctionFound
python scripts/wporg.py stats                          # rows per file, Plugin Check version
python scripts/wporg.py pending                        # questions nobody has a source for yet
```

Domains: `rules`, `errors`, `codes`, `checks`, `refs`, `pending`. Every hit
prints its `trust` (官方原始碼 = Plugin Check / WPCS source, 官方文件 =
Handbook, 實測 = measured, 站內風格 = house style, 推論 = inferred), `source`
and `doc_url`. Nothing found exits 1: add a row to `data/pending.csv`
instead of guessing. Chinese phrases are expanded through
`data/terms-zh.csv`.

### Build a clean zip

```bash
python scripts/wporg.py build                                  # from the plugin git root
python scripts/wporg.py build --dir ../my-plugin --out dist
python scripts/wporg.py build --vendor /path/to/no-dev-vendor  # when composer isn't on PATH
```

| Option | Default |
|---|---|
| `--dir` | current folder (must be a git repo) |
| `--slug` | `Text Domain:` of the main file, else the folder name |
| `--out` | current folder |
| `--vendor` | run `composer install --no-dev` if the main file loads `vendor/autoload` |

What it does: `git archive HEAD` into a temp folder; removes `scripts`,
`tests`, `phpcs.xml*`, `phpunit.xml*`, `package*.json`, `yarn.lock`,
`composer.lock`, `webpack.config.js`, `.github`, `.wordpress-org`, `bin`,
`Makefile`, `node_modules`; removes every dotfile; installs or copies
`vendor/` without dev packages; zips with the slug as root folder; prints
`hidden files in package: 0`; deletes the temp folder.

### Preflight

```bash
python scripts/wporg.py preflight my-plugin-1.4.0.zip
python scripts/wporg.py preflight path/to/plugin-folder
WPORG_PREFIX=myplug python scripts/wporg.py preflight my-plugin.zip   # override the detected prefix
```

Exit 0 = pass, 1 = at least one FAIL, 2 = the target is not a folder or zip.
`scripts/preflight.sh` runs the same checks (it hands over to the Python
version when Python is present, and keeps a bash fallback).

| # | Check | Fails when |
|---|---|---|
| 1 | hidden files | any dotfile in the package |
| 2 | dev/junk | `node_modules`, `tests`, `.git`, `phpcs.xml`, `webpack.config.js`, `package.json` |
| 3 | vendor --no-dev | `vendor/` holds squizlabs, phpunit, phpcompatibility, phpcsstandards |
| 4 | version sync | header Version, version constant (`const` or `define()`) and Stable tag differ |
| 5 | requires headers | Requires at least / Requires PHP differ between main file and readme |
| 6 | PHPCS | phpcs and a ruleset exist and phpcs reports issues |
| 7 | prefixes | a global function / class / constant lacks the plugin prefix, or uses `wp_`, `__`, `_` |
| 8 | enqueue | raw `<script>` / `<style>` printed from PHP |
| 9 | nonce + capability | a file reads `$_POST` / `$_REQUEST` without a nonce check |
| 10 | forbidden functions | `eval`, `create_function`, `passthru`, `proc_open`, `str_rot13`, `move_uploaded_file` |

Checks 7-10 are grep heuristics. Plugin Check on a WordPress site is the
real gate.

Sample FAIL output (`examples/bad-plugin/`):

```
[10] eval & forbidden functions
  ✗ FAIL: forbidden functions (PCP error):
        bad-demo-shop.php:26:	eval( get_option( 'baddemo_snippet' ) );

✗ PREFLIGHT: 11 check(s) failed — fix before uploading
```

## Workflows

### First submission

1. Look up anything unusual in the plugin (`search`); note the rule id.
2. `build` from the git root; expect `hidden files in package: 0`.
3. `preflight` the zip; expect `PREFLIGHT PASS`, exit 0.
4. Run Plugin Check on a test site (`wp plugin check <slug>` or Tools →
   Plugin Check); 0 errors, every warning read (`lookup` each code).
5. Run readme.txt through the wordpress.org readme validator.
6. Upload at wordpress.org/plugins/developers/add/. On a scan rejection,
   `lookup` the exact code, fix, rebuild, repeat steps 3-4.

### Review email

1. `search` / `lookup` each point in the email.
2. The quoted examples are a sample: sweep the whole tree for the same
   pattern (`references/real-review-lessons.md` has the grep per category).
3. Rebuild, preflight, Plugin Check; reply point by point with file:line
   changes (`references/review-categories.md` has a reply paragraph per
   category).

The full pre-upload checklist, with the rule id behind each item, is in
`SKILL.md` → Pre-upload checklist.

## Files

```
wporg-plugin-submit/
├── SKILL.md                       entry: sources, routing, tasks, checklist, verify
├── install.sh / install.ps1       copy the skill into a Claude skills folder
├── .claude-plugin/                plugin.json, marketplace.json, icon
├── docs/guide.md                  this file
├── data/
│   ├── rules.csv                  scan + review rules, each with source / doc_url / trust
│   ├── plugin-check-errors.csv    scan / PHPCS / PCP codes → fix → reference
│   ├── pcp-checks.csv             Plugin Check checks (extracted)
│   ├── pcp-codes.csv              Plugin Check result codes and severities (extracted)
│   ├── terms-zh.csv               Chinese phrase → search terms
│   └── pending.csv                open questions
├── references/
│   ├── plugin-check.md            PCP runbook: UI / CLI, check → fix, errors vs warnings
│   ├── automated-scan.md          upload-scan hard blocks
│   ├── review-categories.md       manual-review categories, fixes, reply wording
│   ├── real-review-lessons.md     sample → sweep, nonce cases, phpcs ≠ escape, paths
│   ├── prefixing.md               prefix rules and what not to fix
│   ├── sanitization-escaping.md   sanitize / validate / escape, $wpdb->prepare, webhooks
│   ├── enqueue.md                 JS / CSS enqueue, inline, block assets
│   ├── i18n.md                    text domain, translators comments, JS i18n
│   ├── capabilities.md            current_user_can, REST permission_callback
│   ├── guidelines.md              license, remote code, tracking, nags, trademarks
│   ├── readme-txt.md              readme.txt headers, tags, screenshots, services
│   ├── abilities-ai-mcp.md        Abilities API, AI Client, MCP review rules
│   ├── security-extras.md         WP_Filesystem, uploads, SSRF, disallowed calls
│   ├── uninstall.md               uninstall.php cleanup
│   └── packaging.md               build recipe, version sync, zip separators, .mo
├── scripts/
│   ├── wporg.py                   single entry point
│   ├── build-zip.sh               clean zip
│   ├── preflight.py / .sh         pre-upload gate
│   ├── test_wporg.py              self-test
│   └── check_numbers.py           numbers in SKILL.md and the READMEs
├── tools/                         extract_pcp.py, verify_codes.py (maintainer)
├── examples/                      good-plugin/ passes, bad-plugin/ fails on purpose
└── evals/                         cases.json, grade.py, RESULTS.md, runs/
```

`examples/bad-plugin/` contains deliberately bad PHP (an `eval`, a remote
`<script>` tag, a handler without a nonce) so the self-test can prove
preflight catches each one. It is a test fixture: never install it.

## Maintenance

- Self-test: `python scripts/test_wporg.py`.
- Numbers: `python scripts/check_numbers.py` (SKILL.md, README.md,
  README.zh-TW.md, plugin.json version).
- Evals: `python evals/grade.py --questions`, answer with and without the
  skill, then `python evals/grade.py --with … --without … --write`.
- New Plugin Check release: clone it, `python tools/extract_pcp.py <clone>`,
  then `python tools/verify_codes.py <clone> <wpcs-clone>`, re-run the
  self-test.
