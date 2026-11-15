# Plugin Check (PCP) — run it before every upload

> Every rule in this file is a row in `data/rules.csv` or `data/plugin-check-errors.csv` with its source and trust
> (官方原始碼 / 官方文件 / 站內風格 / 推論). Cite it with `python scripts/wporg.py search "<topic>"` before answering.

**Plugin Check** ("PCP", <https://wordpress.org/plugins/plugin-check/>, repo
`WordPress/plugin-check`) is the official tool that runs the *same automated checks* the
directory runs on upload, locally. **Failing PCP errors = the upload scan rejects you before a
human sees it.** Run it, get to zero errors, then upload. Passing PCP does NOT guarantee the
manual review passes (a human checks more — see `references/review-categories.md`), but failing
it guarantees you don't get that far.

## Two ways to run

**Admin UI:** install + activate the Plugin Check plugin → **Tools → Plugin Check** → pick your
plugin → choose categories → *Check it*. Runs both static and runtime checks automatically.

**WP-CLI** (scriptable, what `scripts/preflight.sh` would call if available):

```bash
# static checks only
wp plugin check mo-ectools

# include RUNTIME checks (must --require the plugin's cli.php, or they're skipped)
wp plugin check mo-ectools --require=./wp-content/plugins/plugin-check/cli.php

# scope + format + machine output
wp plugin check mo-ectools --categories=plugin_repo,security --format=csv
wp plugin check ./some-plugin.zip      # a path or even a URL also works
```

**Static vs runtime:** static checks are PHPCS-based (WordPressCS + PHPCSExtra +
PHPCompatibility + PluginCheck's own sniffs) and read the code without booting it. Runtime
checks actually load WordPress + the plugin to observe real behaviour (enqueued resources,
scripts in footer, etc.) — CLI skips them unless you pass `--require=…/plugin-check/cli.php`.

## Categories (`--categories=`)

`general` · `plugin_repo` · `security` · `performance` · `accessibility`

`plugin_repo` = the wordpress.org-directory-specific rules (readme, headers, trademarks,
disallowed files, updaters, prefixing…). `security` = escaping/SQL/uploads. Pass a subset to
focus, or omit to run all.

## Every check → where the fix lives in this skill

The full list (36 checks in Plugin Check 2.2.0, with categories and the PHPCS sniffs each
runs) is `data/pcp-checks.csv`; every result code with its severity is `data/pcp-codes.csv`.
Both are extracted from the PCP source by `tools/extract_pcp.py`. Checks missing from the
table below: `php_error_reporting`, `menu_image_icon`, `ai_provider`, `react_usage`.

| Check slug | Category | Fix reference |
|---|---|---|
| `prefixing` | plugin_repo | `prefixing.md` |
| `late_escaping` | security | `sanitization-escaping.md` §3 |
| `direct_db` / `direct_db_queries` | security | `sanitization-escaping.md` §4 |
| `safe_redirect` | security | use `wp_safe_redirect()`; `security-extras.md` |
| `setting_sanitization` | plugin_repo | `register_setting` needs a `sanitize_callback`; `sanitization-escaping.md` |
| `i18n_usage` | general | `i18n.md` |
| `enqueued_resources` | performance | `enqueue.md` (register/enqueue, no raw tags) |
| `enqueued_scripts_in_footer` | performance | `enqueue.md` (`$in_footer = true`) |
| `enqueued_scripts_scope` / `enqueued_styles_scope` | performance | `enqueue.md` (gate to the screens that need it) |
| `enqueued_scripts_size` / `enqueued_styles_size` | performance | ship built/minified assets; split large bundles |
| `non_blocking_scripts` | performance | `enqueue.md` (`defer`/`async` strategy, WP 6.3+) |
| `performant_wp_query_params` | performance | avoid `posts_per_page=-1`, `meta_query` without indexes; bound queries |
| `plugin_readme` | plugin_repo | `readme-txt.md` |
| `plugin_header_fields` | plugin_repo | `readme-txt.md` / `packaging.md` (header↔readme sync) |
| `file_type` | plugin_repo | `automated-scan.md` (hidden files) + `packaging.md` (no VCS/app files) |
| `plugin_content` | plugin_repo | no disallowed content/files in the package; `packaging.md` |
| `minified_files` | plugin_repo | ship the **source** alongside minified, or a public build repo; `guidelines.md` §2 |
| `code_obfuscation` | plugin_repo | remove obfuscators (ionCube/Zend/SourceGuardian); `guidelines.md` §2 |
| `direct_file_access` | plugin_repo | top of every PHP file: `defined( 'ABSPATH' ) || exit;` |
| `write_file` | plugin_repo | write via `WP_Filesystem` to uploads only; `security-extras.md` |
| `no_unfiltered_uploads` | plugin_repo | never set `ALLOW_UNFILTERED_UPLOADS`; `security-extras.md` (uploads) |
| `offloading_files` | plugin_repo | bundle assets locally; don't load executable JS/CSS from a CDN; `guidelines.md` §3 |
| `localhost` | plugin_repo | no hardcoded `localhost`/`127.0.0.1`/dev endpoints; `guidelines.md` |
| `external_admin_menu_links` | plugin_repo | admin menu items must not point off-site; `guidelines.md` §7 |
| `plugin_updater` | plugin_repo | remove update checkers / phone-home; wp.org handles updates; `guidelines.md` §10 |
| `plugin_uninstall` | plugin_repo | `uninstall.php` guarded by `WP_UNINSTALL_PLUGIN`; `uninstall.md` |
| `trademarks` | plugin_repo | no trademark in slug/name; `guidelines.md` §9 / `readme-txt.md` |
| `wp_functions_compatibility` | plugin_repo | don't call WP functions newer than your `Requires at least`; bump the header or guard |
| `plugin_review_phpcs` | plugin_repo | the aggregate PHPCS pass (security/prefix/i18n/escaping); `review-categories.md` |

## ERROR vs WARNING + severity

- Each result has a **type** — `ERROR` or `WARNING` — and a **code**.
- **ERROR = must fix.** These are what the upload scan blocks on; clear every one.
- **WARNING = review it.** Some are advisory; some still need fixing for the directory (e.g. a
  flagged `phpcs:ignore` the reviewer will re-examine). Don't blanket-ignore them.
- **Severity** is the PHPCS 1–10 scale for static checks. Filter with `--severity=<n>`, or split
  with `--error-severity=<n>` / `--warning-severity=<n>`. Default surfaces the directory-relevant
  set; lower the threshold to see more.
- `--ignore-warnings` / `--ignore-errors` only change what's *displayed*, not what the directory
  enforces — use them to triage, not to "pass".

## Experimental checks

Some checks (newer performance/accessibility ones) are **off by default**. Add
`--include-experimental` to run them. Worth doing before submission to catch what will likely
become blocking later — but the directory's current gate is the non-experimental set.

## Recommended pre-upload command

```bash
wp plugin check mo-ectools \
  --require=./wp-content/plugins/plugin-check/cli.php \
  --categories=general,plugin_repo,security,performance \
  --format=table
# fix every ERROR; review every WARNING; re-run until ERROR count = 0
```

Then `scripts/preflight.sh <zip>` for the packaging layer (hidden files, version sync,
header↔readme) that PCP doesn't fully cover on a built zip. The two are complementary: PCP =
code correctness, preflight = package correctness.

## Source of truth

Check list: `WordPress/plugin-check` →
`includes/Checker/Default_Check_Repository.php`. CLI options: the repo's `docs/CLI.md`. These
move — re-read before relying on an exact slug. (Verified against trunk, 2026-06.)
