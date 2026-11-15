# Packaging the install zip + version/header consistency

> Every rule in this file is a row in `data/rules.csv` or `data/plugin-check-errors.csv` with its source and trust
> (官方原始碼 / 官方文件 / 站內風格 / 推論). Cite it with `python scripts/wporg.py search "<topic>"` before answering.

The zip you upload (→ SVN) is what users install. It is NOT your dev repo. Build it from a
clean tracked tree, never by hand-zipping the working directory.

## What goes IN the zip
- Main plugin file, `src/`, `assets/` (**including built output** — webpack `build/`, not the
  source `src/`), `languages/` (with compiled `.mo`), `templates/`, `uninstall.php`,
  `readme.txt`, `LICENSE`, `composer.json`.
- `vendor/` — **only if** the main file `require`s `vendor/autoload.php`. Build it with
  `composer install --no-dev --optimize-autoloader`.

## What stays OUT
`scripts/`, `phpcs.xml(.dist)`, `tests/`, `phpunit.xml(.dist)`, `package.json`,
`package-lock.json`, `composer.lock`, `webpack.config.js`, `node_modules/`, `.git/`,
`.github/`, `.wordpress-org/`, **every dotfile (.gitkeep, .gitignore, …)**, dev-only build
sources. Zip root folder name == plugin slug.

## Build recipe (what `scripts/build-zip.sh` does)
1. `git archive HEAD | tar -x` into `<tmp>/<slug>/` — clean tracked tree (no gitignored
   `vendor/`/`node_modules`, but does include tracked dev files → next step removes them).
2. `rm -rf` the dev files listed above.
3. `find -name '.*' -delete` — strip ALL dotfiles (the hidden_files block).
4. If main file requires autoload: `composer install --no-dev` into the stage (or copy a
   prebuilt `--no-dev` vendor via `--vendor`). Strip dotfiles again (vendor can ship some).
5. Zip with `<slug>/` as the root.

## Zip path separators (Windows trap)

The zip's internal entries MUST use forward slashes (`mo-ectools/src/x.php`). Windows
**PowerShell `Compress-Archive` (Windows PowerShell 5.1) writes backslash separators**
(`mo-ectools\src\x.php`) — on a Linux host (wp.org) that can extract as one flat file literally
named `mo-ectools\src\x.php`, breaking the plugin. `unzip -l yourzip.zip` will show `\` and warn
"appears to use backslashes as path separators".

Build with a tool that emits forward slashes: `zip` (Git Bash / WSL), **7-Zip**
(`7z a -tzip out.zip slug/`), `pwsh` 7+ `Compress-Archive` (forward slashes, unlike 5.1), or
PHP `ZipArchive` (needs the `zip` extension enabled). Avoid Windows PowerShell 5.1
`Compress-Archive` for wp.org packages. `scripts/preflight.sh`/`unzip -l` flags the backslash case.

## vendor: PSR-4 vs classmap
- With `--optimize-autoloader` (but NOT `--classmap-authoritative`), Composer keeps the PSR-4
  rule as a fallback, so classes added after the vendor build still autoload. Safe to reuse a
  prior `--no-dev` vendor/ if `composer.json`/`composer.lock` are unchanged.
- `--classmap-authoritative` would break new classes — avoid for a plugin that adds classes.

## Version + requires consistency (4+2 places)
Bump together, or things break silently:

**Version — 4 places** (1 = 3 is a wp.org rule: PCP `stable_tag_mismatch`; 2 and 4 are 站內風格):
1. Main file header `Version:`
2. The version constant (e.g. `define('MYPLUGIN_VERSION', ...)`)
3. `readme.txt` `Stable tag:`
4. `readme.txt` `== Changelog ==` entry

**Requires — main file header AND readme.txt must agree** (WP / PHP: PCP `readme_mismatched_header_*` error; WC and MIN_* constants: 站內風格):
- `Requires at least:` (WP), `Requires PHP:`, and `WC requires at least:` (if WooCommerce).
- **Plus any runtime gate constant** (`MIN_WP` / `MIN_PHP` / `MIN_WC` used by your
  Requirements/activation check). If the header says WC 9.9 but the constant still says 8.0,
  a user on WC 8.5 activates successfully then hits broken features — a real bug + an
  inconsistent declaration. `scripts/preflight.sh` checks header-vs-readme and warns on MIN_*.

## i18n (.mo) before shipping
New `__()` strings → regenerate the catalog so the `.mo` is current:
1. On a site with WP-CLI: `wp i18n make-pot <plugin-dir> <plugin-dir>/languages/<slug>.pot
   --slug=<slug> --domain=<slug> --exclude=vendor,node_modules,tests,assets/blocks/build`
2. Fill the `.po` (CJK msgids can be `msgstr = msgid`; English needs translations).
3. Compile `.mo` — `msgfmt`, or Python `polib`:
   `python -c "import polib; polib.pofile('x.po').save_as_mofile('x.mo')"`.
CJK msgids display via gettext fallback even without a `.mo` entry, so a slightly stale `.mo`
won't show English — but ship a current one anyway.

## Public GitHub repo (optional, not governed by wp.org)
wp.org distributes via SVN, not GitHub. A GitHub mirror is your choice; convention is the
**source** (no vendor, with composer.json/tests so people build it). Keep dev-only files
(`scripts/`, ruleset) out of it only if you want it to mirror the shipped plugin.
