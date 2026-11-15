# Prefixing — every plugin-owned global needs a unique prefix

> Every rule in this file is a row in `data/rules.csv` or `data/plugin-check-errors.csv` with its source and trust
> (官方原始碼 / 官方文件 / 站內風格 / 推論). Cite it with `python scripts/wporg.py search "<topic>"` before answering.

The single most common manual-review rejection. The rule is blunt: **anything your plugin
puts into a shared/global namespace must carry a unique, ≥4-character, plugin-specific
prefix** so two plugins never collide. "Unique enough" means a reviewer can't plausibly
imagine another author picking it. `acme_`, `wc_`, `my_`, `theme_`, `plugin_` all fail.

## What counts as a "global" (the full surface)

Reviewers and Plugin Check check ALL of these — not just functions:

| Surface | How to prefix | Length cap | Bad → Good |
|---|---|---|---|
| Functions (non-namespaced) | `myprefix_do_thing()` | — | `get_orders()` → `mowc_get_orders()` |
| Classes / interfaces / traits / enums | prefix **or** PSR-4 namespace | — | `class Logger` → `MoksaWeb\Mowc\Logger` |
| Constants (`define` / `const`) | `MYPREFIX_VERSION` | — | `VERSION` → `MOKSAFOWO_VERSION` |
| Global `$variables` | `$myprefix_state` | — | `$GLOBALS['cart']` → `$GLOBALS['mowc_cart']` |
| Option keys (`get_option`) | `myprefix_*` | 191 (DB) | `enabled` → `moksafowo_ecpay_enabled` |
| Transients | `myprefix_*` | 172 (`_transient_` + key) | `api_cache` → `moksafowo_api_cache` |
| Post / user / term meta keys | `_myprefix_*` (leading `_` = protected) | — | `_invoice` → `_moksafowo_invoice` |
| Hooks you **create** (`do_action`/`apply_filters`) | `myprefix_*` | — | `do_action('booted')` → `do_action('moksafowo_booted')` |
| Shortcodes | `myprefix_*` | — | `[invoice]` → `[moksafowo_invoice]` |
| Custom post types | `myprefix_*` | **20** | `register_post_type('coupon'…)` → `mowc_coupon` |
| Taxonomies | `myprefix_*` | **32** | `product_brand` → `mowc_brand` |
| Custom DB tables | `$wpdb->prefix . 'myprefix_*'` | 64 total | `{$wpdb->prefix}log` → `..._mowc_log` |
| Cron event hooks | `myprefix_*` | — | `wp_schedule_event(…, 'sync')` → `moksafowo_sync` |
| Script / style handles | `myprefix-*` | — | `wp_enqueue_script('checkout'…)` → `moksafowo-checkout` |
| JS globals (`window.X`) | `myprefixData` / `MyprefixOpts` | — | `window.Options` → `window.moksafowoOptions` |
| REST namespace | `myprefix/v1` | — | `register_rest_route('shop/v1'…)` → `mowc/v1` |
| Image sizes (`add_image_size`) | `myprefix-*` | — | `add_image_size('thumb'…)` → `mowc-thumb` |
| Block name | `myprefix/block` | — | `register_block_type('checkout/x')` → `mowc/x` |
| Custom order-status slug (WC) | `myprefix-*` | **20** (`varchar(20)`) | `wc-shipped` clash → `moksa-shipped` |
| Nav-menu locations / widget IDs / settings groups | `myprefix_*` | — | `register_nav_menu('footer'…)` → `mowc_footer` |

## Forbidden prefixes (auto-reject)

- `wp_`, `_` (single leading underscore on a standalone function), `__` (double underscore —
  reserved for i18n), `php`, `wordpress_`.
- A platform's own namespace you don't own: `woocommerce_`, `wc_`, `acf_`, `elementor_`,
  `yoast_`/`wpseo_`, etc. — even if you integrate with it.
- Anything ≤3 chars, or a dictionary word with no plugin identity (`admin_`, `core_`,
  `data_`, `helper_`, `utils_`, `init_`).

## A PSR-4 namespace satisfies the rule for classes

wp.org explicitly accepts a namespace as the uniqueness mechanism. Inside
`namespace MoksaWeb\Mowc;` you do **not** prefix every method — the namespace already makes
`Logger`, `Helper`, etc. globally unique. This is the cleanest approach for OOP plugins. But
namespaces do **not** cover the non-class surfaces above (options, hooks, handles, meta…) —
those still need a string prefix.

## The surfaces that slip past "but I prefixed my functions"

Real misses found *after* the classes were already namespaced (namespace covers classes; it
does nothing for the rest). Hunt these specifically:

- **Hooks you FIRE** (`do_action`/`apply_filters` you define): `do_action('mo_modules_booted')`,
  `do_action('linepay_process_confirm_failed')` — `mo`/`linepay` are <4 chars or generic.
- **JS globals**: `wp_localize_script(…, 'moTappaySettings', …)` — `mo…` too short → `moksafowoTappay…`.
- **Transients**: `set_transient('mowp_payuni_store_…')` — `mowp` is an **old slug** leaking in.
- **Defines / constants**: `MOWC_PLUGIN_FILE`, `MOWC_VERSION` — `mo`/`mowc` flagged as too short.
- **Foreign prefixes (fork traces)**: `add_shortcode('ry_addfee', …)` — `ry_` is *another
  vendor's* prefix: a conflict risk **and** an attribution leak. Grep for every non-yours prefix.

Pick **one** ≥4-char prefix and apply it across all of these — `moksafowo_` (PHP),
`moksafowo-` (handles), `moksafowo…` (JS). See `references/real-review-lessons.md` §7.

## What is NOT a violation — do not "fix" these

Reviewers sometimes cite a sample that includes false hits. Leave these as-is:

- **Core / platform hooks you *call by name*** — `add_action('init', …)`,
  `add_filter('woocommerce_payment_gateways', …)`, `wp_footer`, `the_content`. These are the
  platform's API contract; renaming them breaks integration. (You prefix hooks you *fire*,
  not hooks you *subscribe to*.)
- **Core script/style handles as dependencies** — `jquery`, `wp-i18n`, `wp-element`,
  `wc-blocks-checkout`. You depend on them; you don't own them.
- **Filters/actions defined by another plugin** you intentionally hook into.
- **Length-capped slugs that are necessarily short** — order-status (`varchar(20)`), CPT
  (20), taxonomy (32). Their prefix is short *because the column is short*; note this in the
  reply rather than lengthening past the cap.

## Reply phrasing

> "All plugin-owned globals now use the unique `moksafowo_`/`mowc-` prefix (≥4 chars); PHP
> classes live under the `MoksaWeb\Mowc` namespace. The only unprefixed names flagged are
> WooCommerce/WordPress **core** hooks and script handles the plugin must reference by their
> canonical names, and the order-status slug, which is capped at 20 chars by the
> `wc_orders.status` column."

## Plugin Check codes

`WordPress.NamingConventions.PrefixAllGlobals.*` (`NonPrefixedFunctionFound`, `NonPrefixedClassFound`,
`NonPrefixedConstantFound`, `NonPrefixedHooknameFound`, `NonPrefixedVariableFound`; the sniff's
`MIN_PREFIX_LENGTH` is 4), run by the PCP check `prefixing`. See
`data/plugin-check-errors.csv`.
