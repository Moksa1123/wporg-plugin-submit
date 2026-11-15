# Automated scan (Plugin Check) — the hard blocks

> Every rule in this file is a row in `data/rules.csv` or `data/plugin-check-errors.csv` with its source and trust
> (官方原始碼 / 官方文件 / 站內風格 / 推論). Cite it with `python scripts/wporg.py search "<topic>"` before answering.

Run on every upload. If it fails you never reach a human reviewer. Run the official
**Plugin Check** plugin locally first; these are the items it most often rejects on.

## Hidden files — `hidden_files: Hidden files are not permitted`
Any `.`-prefixed file in the package fails. The usual culprits:
`.gitkeep`, `.gitignore`, `.gitattributes`, `.DS_Store`, `.editorconfig`, `.env`, `.babelrc`.
- The package must have **zero** dotfiles: `find . -name '.*' -not -name '.' -not -name '..'`
  returns nothing.
- `.gitkeep` is the classic trap — it's tracked in git, so `git archive` re-adds it every
  build. Remove it from git entirely (a dir with real files doesn't need it; an empty dir
  isn't shipped). `scripts/build-zip.sh` strips all dotfiles regardless.

## Generic / reserved prefixes
Flagged when global functions/classes/options/etc. are too generic or use `wp_`/`__`/`_`.
See `references/review-categories.md` §4. A PSR-4 namespace satisfies uniqueness.

## Direct database calls
`$wpdb` queries without `$wpdb->prepare()`, or querying core tables directly when an API
exists (use `wc_get_orders()`, `get_posts()`, `WP_Query`, etc. instead of raw SQL).

## Disallowed / risky calls
- Filesystem: write only to `wp_upload_dir()` / `WP_CONTENT_DIR` via `WP_Filesystem`; never
  into the plugin dir. Avoid `file_get_contents()` on URLs (use `wp_remote_get`).
- No `eval()`, no `create_function()`, no `extract()`, no `base64_decode()` of code,
  no obfuscation, no loading remote code.
- `error_log()` / `var_dump()` / `print_r()` debug output left in → flagged.

## i18n
- `__()/_e()/_n()/_x()` arguments must be **literal strings** (no variables, no concatenation).
- textdomain must equal the plugin slug, in PHP **and** in block JS `__()`.
- Every `%s`/`%1$s` placeholder needs a `/* translators: */` comment on the line before.

## Enqueue / inline output
Raw `echo '<script>'` / `echo '<style>'` is flagged. See `references/review-categories.md` §1.

## readme / headers
- `Stable tag` must point at a real version.
- Header `Requires at least` / `Requires PHP` (and `WC requires at least` if relevant) present
  and consistent with readme.txt. See `references/packaging.md`.

## Note on false-positives
The scan output says some results "may contain false-positives… do not work around it. A
reviewer will manually confirm." So: fix real issues; for a genuine false-positive (e.g. a
webhook flagged for "no nonce"), leave the correct code + a documented `phpcs:ignore` and
explain it in the review reply — don't hack around the check.
