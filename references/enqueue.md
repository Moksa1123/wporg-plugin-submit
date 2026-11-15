# Enqueueing scripts & styles — the wp.org-safe way

> Every rule in this file is a row in `data/rules.csv` or `data/plugin-check-errors.csv` with its source and trust
> (官方原始碼 / 官方文件 / 站內風格 / 推論). Cite it with `python scripts/wporg.py search "<topic>"` before answering.

The reviewer's #1 asset complaint: JS/CSS that isn't registered/enqueued through the WP API,
or raw `<script>`/`<style>` echoed from PHP. The fix pattern is always the same: **register +
enqueue with an explicit deps array and version, gate it to the screens that need it, and
route inline code through `wp_add_inline_*`.**

## The rule

- Never `echo '<script>…'` / `echo '<style>…'` / `echo '<link>'` / `echo '<img onclick=…'`.
- Never inline event attributes (`onclick=`, `onchange=`). Bind with `addEventListener` from an
  enqueued file, targeting by `id` / `data-*`.
- Every enqueue passes **deps** (array, even if empty) and an **explicit version** (so caches
  bust correctly). Missing either is `WordPress.WP.EnqueuedResourceParameters`.

## Canonical enqueue

```php
add_action( 'wp_enqueue_scripts', function () {
    if ( ! is_checkout() ) {           // gate — see below
        return;
    }
    wp_enqueue_style(
        'moksafowo-checkout',                         // prefixed handle
        plugins_url( 'assets/checkout.css', __FILE__ ),
        array(),                                       // deps
        MOKSAFOWO_VERSION                              // version
    );
    wp_enqueue_script(
        'moksafowo-checkout',
        plugins_url( 'assets/checkout.js', __FILE__ ),
        array( 'jquery' ),
        MOKSAFOWO_VERSION,
        true                                           // $in_footer
    );
} );
```

### Version: which value

| Asset | Version arg |
|---|---|
| Stable, ships with releases | the plugin version constant (`MOKSAFOWO_VERSION`) |
| Changes often in dev | `filemtime( $path )` |
| External CDN/SDK you don't host | `null` + a targeted `phpcs:ignore WordPress.WP.EnqueuedResourceParameters -- third-party SDK, versioned by vendor` |

`false`/missing version makes WP append its own version → stale-cache bugs and a Plugin Check
flag. Always pass one of the above.

### `$in_footer` / loading strategy

Pass `true` (footer) unless the script must run in `<head>`. On WP 6.3+ you can pass an args
array for a loading strategy:

```php
wp_enqueue_script( 'moksafowo-checkout', $src, array(), MOKSAFOWO_VERSION,
    array( 'in_footer' => true, 'strategy' => 'defer' ) );
```

## Inline code — never echo a tag

Attach inline JS/CSS to a **registered** handle:

```php
wp_register_script( 'moksafowo-checkout', $src, array(), MOKSAFOWO_VERSION, true );
wp_enqueue_script( 'moksafowo-checkout' );
wp_add_inline_script( 'moksafowo-checkout',
    'window.moksafowoCfg = ' . wp_json_encode( $cfg ) . ';', 'before' );

wp_register_style( 'moksafowo-checkout', $css, array(), MOKSAFOWO_VERSION );
wp_enqueue_style( 'moksafowo-checkout' );
wp_add_inline_style( 'moksafowo-checkout', '.moksafowo-row{display:none}' );
```

- Passing data to JS: `wp_add_inline_script(... wp_json_encode ...)` (modern) or the legacy
  `wp_localize_script()`. Both are scan-safe; raw `<script>var x=…</script>` is not.
- A page with **no `wp_head`/`wp_footer`** (a standalone label-print / interstitial endpoint)
  → `wp_print_inline_script_tag()` / `wp_print_script_tag()` / `wp_print_inline_style_tag()`,
  which emit a properly-attributed, filterable tag instead of a raw echo.

## Gate to the right screens (don't load everywhere)

Loading every asset on every page is a performance flag and sometimes a rejection.

```php
// Admin — use the $hook arg, or get_current_screen()->id
add_action( 'admin_enqueue_scripts', function ( $hook ) {
    if ( 'woocommerce_page_wc-settings' !== $hook ) {
        return;
    }
    // For metaboxes on the order screen:
    // if ( get_current_screen()->id !== 'woocommerce_page_wc-orders' ) return;
    …
} );

// Frontend — conditional tags
if ( is_checkout() || is_cart() ) { … }
if ( is_singular( 'product' ) ) { … }
if ( has_block( 'mowc/checkout' ) ) { … }
```

Never enqueue admin-only assets on the frontend or vice-versa.

## Block / build-tool assets

- `@wordpress/scripts` (`wp-scripts build`) emits a `*.asset.php` returning the exact
  `dependencies` + `version` (content hash). Feed it straight in:

  ```php
  $asset = require plugin_dir_path( __FILE__ ) . 'build/index.asset.php';
  wp_enqueue_script( 'moksafowo-block', plugins_url( 'build/index.js', __FILE__ ),
      $asset['dependencies'], $asset['version'], true );
  ```
- Prefer registering block assets via `block.json` (`editorScript`/`viewScript`/`style`) —
  WordPress handles deps/version for you.
- Any script using `@wordpress/i18n` `__()` needs translations wired:
  `wp_set_script_translations( 'moksafowo-block', 'my-slug' );` (see `references/i18n.md`).

## The payment-gateway auto-submit form (a common rejection)

`echo '<form …><script>document.getElementById("pay").submit();</script>'` — the redirect-to-
gateway pattern — is flagged **twice**: raw `<script>` (this file) **and** unescaped field
values (`references/sanitization-escaping.md`). Do it right:

- Build the form, `esc_attr()` **every** field value.
- Fire the submit via `wp_print_inline_script_tag( 'document.getElementById("mo-pay").submit();' )`
  on the standalone redirect page (no `wp_head`), or `wp_add_inline_script()` on a normal page —
  never a raw echoed `<script>`.
- Echoing the assembled form HTML → `wp_kses_post()` (or `wp_kses` with `<form>/<input>` allowed)
  so a `phpcs:ignore` isn't load-bearing. See `references/real-review-lessons.md` §5.

## What goes in the zip

Ship the **built** output (`build/`, minified `assets/`), not the build sources (`src/` of a
webpack pipeline) and not `node_modules/`. See `references/packaging.md`.

## Reply phrasing

> "All inline `<script>`/`<style>` output has been removed. Assets are registered and enqueued
> via `wp_register_*`/`wp_enqueue_*` with explicit dependency arrays and versions; inline code
> uses `wp_add_inline_script`/`wp_add_inline_style` on a registered handle, and standalone
> output pages use `wp_print_inline_script_tag()`. Enqueues are gated by admin screen / WC
> conditional tags. No inline event attributes remain."

## Plugin Check codes

`WordPress.WP.EnqueuedResources.NonEnqueuedScript` / `.NonEnqueuedStylesheet` (PCP check
`enqueued_resources`),
`WordPress.WP.EnqueuedResourceParameters` (missing deps/version),
`WordPress.WP.EnqueuedResourceOffset`. See `data/plugin-check-errors.csv`.
