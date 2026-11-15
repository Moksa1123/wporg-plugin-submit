# Manual-review: the 4 categories (canonical fixes + reply phrasing)

> Every rule in this file is a row in `data/rules.csv` or `data/plugin-check-errors.csv` with its source and trust
> (官方原始碼 / 官方文件 / 站內風格 / 推論). Cite it with `python scripts/wporg.py search "<topic>"` before answering.

After the automated scan passes, a human reviewer emails issues. They almost always fall
into these four buckets. For each: what they flag, the correct fix, and how to phrase the
reply.

> ⚠️ **The examples are a SAMPLE.** Every category ends with "… out of a total of N
> incidences." Real reviews re-reject the *same four categories* round after round because the
> author fixed only the cited `file:line`. **Grep the whole tree for the pattern and run Plugin
> Check + PHPCS over the entire plugin before resubmitting** — see
> `references/real-review-lessons.md` for the per-category sweep commands and the specific
> traps (3-case nonce taxonomy, `phpcs:ignore` ≠ an escape, casting ≠ sanitizing, raw
> `$_POST` logging, hardcoded paths, foreign/short prefixes).

---

## 1. Enqueueing scripts & styles

**Flagged:** raw `<script>` / `<style>` echoed from PHP; inline `onclick=` handlers; loading
JS/CSS without `wp_enqueue_*`.

**Fix:**
- `wp_register_script/style` + `wp_enqueue_script/style` with an explicit deps array and an
  explicit version (stable → version constant; changes often → `filemtime()`; external CDN
  SDK only → `null` ver + a targeted `phpcs:ignore`).
- Inline code → `wp_add_inline_script()` / `wp_add_inline_style()` attached to a registered
  handle (`wp_register_*(handle, false, deps, ver)`).
- Standalone output pages (label print, interstitial) → `wp_print_inline_script_tag()`.
- No inline event attributes — `addEventListener` from an enqueued file, target by id/data-attr.
- Admin enqueues: gate on `get_current_screen()->id` (or the `$hook` arg). Frontend: gate
  `is_checkout()`/`is_cart()`/etc. `$in_footer = true`. Block JS using `@wordpress/i18n` →
  `wp_set_script_translations(handle, slug)`.

**Reply:** "All inline `<script>`/`<style>` output removed. Assets load via `wp_register_*` /
`wp_enqueue_*`, inline code via `wp_add_inline_*`, standalone pages via
`wp_print_inline_script_tag()`."

---

## 2. Nonces & user permissions

**Flagged:** `$_POST`/`$_GET` read in an AJAX/admin handler with no nonce; or nonce without a
capability check.

**Fix:**
- State-changing `wp_ajax_*` / `admin_post_*`: `check_ajax_referer()` / `check_admin_referer()`
  (or `wp_verify_nonce( sanitize_text_field( wp_unslash($_POST['_nonce']) ), ... )`) **AND**
  `current_user_can(<cap>)`. Both, not just the nonce. Fail **closed** (missing nonce = reject).
- `nopriv` handlers: only touch the visitor's own session + a one-time transient token; never
  write order/payment state directly.
- **Browser-redirect return URLs** (the user's browser returns from the gateway with
  `?order_id=…`): a nonce won't survive the cross-site round-trip — verify a **per-order token**
  you stored on that order with `hash_equals()`. Never trust `order_id`/status from the query
  alone (it's forgeable). This is NOT a webhook — see `references/real-review-lessons.md` §2.
- **Webhooks / IPN (external server callbacks):** a WP nonce is impossible. Verify the
  provider's signature with `hash_equals()` (CheckMacValue / TradeSha / HMAC / per-order token)
  **before reading any field or changing any state**, then `map_deep(sanitize_text_field)` the
  payload. Mark each `$_POST` line with `// phpcs:ignore WordPress.Security.NonceVerification.Missing -- <provider> IPN; signature verified via hash_equals before use`.

**Reply:** "Admin AJAX handlers now verify a nonce together with `current_user_can()`. Payment/
logistics webhooks cannot receive a WordPress nonce (the request originates from an external
provider server), so each verifies the provider's signature (e.g. CheckMacValue / HMAC) with
`hash_equals()` before any data is read or any order is changed."

---

## 3. Sanitize / validate / escape

**Flagged:** `$_POST`/`$_GET` used without sanitization; `json_decode` of request body used raw;
output echoed without escaping.

**Fix (Sanitize early, Validate always, Escape late):**
- Input: `wp_unslash()` + the right sanitizer — `sanitize_text_field` / `absint` /
  `sanitize_key` / `sanitize_email` / `esc_url_raw` / `wc_clean`. `$_SERVER`/`$_COOKIE` too.
- **`json_decode()` does NOT sanitize.** Decode then `map_deep( $data, 'sanitize_text_field' )`.
  A `(string)`/`(int)` cast is not sanitization either.
- Output: escape late, per context — `esc_html` (text), `esc_attr` (attributes incl. hidden
  field values), `esc_url` (href/src), `wp_kses(_post)` (rich HTML). Every
  `phpcs:ignore ...EscapeOutput` needs a reason.
- DB: `$wpdb->prepare()` always. `unserialize` → `['allowed_classes' => false]`.

**Reply:** "All `$_POST`/`$_GET`/`$_REQUEST` input is sanitized on entry (`sanitize_text_field`/
`absint`/`wc_clean` with `wp_unslash`); `json_decode` results are run through `map_deep`
sanitization; output is escaped at display time (`esc_html`/`esc_attr`/`esc_url`/`wp_kses`)."

---

## 4. Generic / unsafe prefixes

**Flagged:** plugin-owned globals that are too generic, too short, or use reserved prefixes.

**Fix:**
- Every plugin-owned global (function, class, define, option, transient, hook, shortcode,
  script handle, JS global, order meta, custom status slug) uses a **unique prefix, ≥4 chars**.
- **Forbidden prefixes:** `wp_`, `__` (double underscore), a single `_` on a standalone
  function, and anything ≤3 chars or too common.
- A **PSR-4 namespace counts** as a uniqueness mechanism (wp.org accepts it; you don't have to
  prefix every function inside a namespaced class).
- **Not violations (don't "fix" these):** core hooks you *call* (`woocommerce_*`, `init`) are
  the platform's API contract — use their names; core script handles (jquery, wp-i18n) are
  dependencies. Custom order-status slugs are length-capped (`wc_orders.status` varchar(20)) so
  their prefix is necessarily short.

**Reply:** "All plugin-owned globals now use the unique `<prefix>` prefix (4+ chars). The PHP
namespace is `<Vendor>\<Pkg>`. The only non-prefixed calls flagged are WooCommerce/WordPress
core hooks the plugin must call by their core names."

---

## Reply email skeleton

```
Hi, thank you for the review. All <N> points are addressed in the updated submission (vX.Y.Z):

1. <category> — <one or two sentences of the canonical fix above>
2. ...

Plugin Check passes with no errors. Thanks again for your time.
```

Keep it factual and point-by-point. Reference the new version number. Don't argue
false-positives aggressively — note them politely (e.g. "the `woocommerce_*` calls flagged are
core hooks") and let the human confirm.
