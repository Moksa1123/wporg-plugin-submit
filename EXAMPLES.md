# Examples

| Path | What it shows | Expected result |
|---|---|---|
| `examples/good-plugin/moksa-demo-notes/` | a small plugin that follows every checked rule: prefixed globals, `define()` version constant, enqueue + inline script, nonce + `current_user_can` on AJAX and admin_post, guarded `uninstall.php` | `python scripts/wporg.py preflight examples/good-plugin/moksa-demo-notes` → `PREFLIGHT PASS`, exit 0 |
| `examples/bad-plugin/bad-demo-shop/` | one planted problem per preflight check, each marked `PLANTED [n]` in the file | same command on it → every planted problem reported as FAIL, exit 1 |

`scripts/test_wporg.py` runs both, plus variants of the good plugin for each preflight
check (double-quoted `define()`, PHPCS over the whole tree, 3-letter prefix, inline
`<style>`, webhook `phpcs:ignore`, forbidden functions) and a `build` round trip.
