# Sanitize · Validate · Escape — the full reference

> Every rule in this file is a row in `data/rules.csv` or `data/plugin-check-errors.csv` with its source and trust
> (官方原始碼 / 官方文件 / 站內風格 / 推論). Cite it with `python scripts/wporg.py search "<topic>"` before answering.

The wp.org security model in one line: **sanitize on input, validate for logic, escape on
output.** Three distinct operations — sanitize *transforms* the value, validate *accepts or
rejects* it, escape *encodes it for a specific output context*. You generally need all three;
one is not a substitute for another.

```
request → [unslash + sanitize] → [validate] → store/process → [escape for context] → output
```

## 1. Input — sanitize EVERY superglobal on entry

`$_POST`, `$_GET`, `$_REQUEST`, `$_COOKIE`, `$_SERVER` (incl. `REMOTE_ADDR`,
`HTTP_USER_AGENT`, `REQUEST_URI`), `$_FILES['…']['name']`. Always `wp_unslash()` first (WP
slash-escapes superglobals), then the narrowest sanitizer:

| Data | Sanitizer |
|---|---|
| Single-line text | `sanitize_text_field( wp_unslash( $_POST['x'] ) )` |
| Multi-line text | `sanitize_textarea_field()` |
| Positive integer | `absint()` |
| Signed integer | `intval()` / `(int)` after an `is_numeric` check |
| Float | `(float)` after `is_numeric` |
| Email | `sanitize_email()` |
| URL (store) | `esc_url_raw()` |
| Array key / option name | `sanitize_key()` |
| Slug | `sanitize_title()` |
| Filename | `sanitize_file_name()` |
| Hex color | `sanitize_hex_color()` |
| HTML you must keep | `wp_kses_post()` (post-editor tags) or `wp_kses( $html, $allowed )` |
| WooCommerce-ish text | `wc_clean()` (recursive `sanitize_text_field`) |
| Array of scalars | `array_map( 'sanitize_text_field', wp_unslash( $arr ) )` or `map_deep( $arr, 'sanitize_text_field' )` |

### `json_decode()` is NOT sanitization

A decoded request body (webhook payload, fetch POST) is still raw user input. Decode, then:

```php
$data = json_decode( $raw, true );
$data = map_deep( $data, 'sanitize_text_field' );   // recurse arrays + objects
```

A `(string)` / `(int)` cast is also not sanitization — it changes type, not safety.

## 2. Validate — business logic, after sanitizing

Sanitizing makes input *safe*; validation makes it *acceptable*. Reject, don't coerce, when
the value must come from a known set:

```php
$status = sanitize_key( wp_unslash( $_POST['status'] ?? '' ) );
if ( ! in_array( $status, array( 'pending', 'paid', 'shipped' ), true ) ) {
    wp_die( esc_html__( 'Invalid status', 'my-slug' ) );   // fail closed
}
$qty = absint( $_POST['qty'] ?? 0 );
if ( $qty < 1 || $qty > 999 ) { /* reject */ }
if ( ! is_email( $email ) ) { /* reject */ }
```

Whitelist > blacklist. `in_array(..., true)` (strict) avoids type-juggling bypass.

## 3. Output — escape LATE, per context

Escape at the moment of output, against the destination context — never store pre-escaped
data. Picking the wrong escaper (e.g. `esc_html` for a URL attribute) is itself a finding.

| Output context | Escaper |
|---|---|
| HTML text node | `esc_html()` / `esc_html__()` / `esc_html_e()` |
| HTML attribute (incl. hidden `value=""`) | `esc_attr()` / `esc_attr__()` / `esc_attr_e()` |
| `href` / `src` | `esc_url()` |
| Inside `<textarea>` | `esc_textarea()` |
| Inline JS value | `wp_json_encode()` (preferred) or `esc_js()` (single-quoted strings only) |
| Rich HTML (allow some tags) | `wp_kses_post()` / `wp_kses( $h, $allowed )` |
| Whole translated+formatted string | escape the **pieces**, or `wp_kses` the result |
| `printf`/`sprintf` | escape each `%s` arg individually before formatting |

```php
printf(
    /* translators: %s: order number */
    esc_html__( 'Order %s shipped', 'my-slug' ),
    esc_html( $order_number )
);
echo '<input type="hidden" value="' . esc_attr( $token ) . '">';
echo '<a href="' . esc_url( $url ) . '">' . esc_html( $label ) . '</a>';
```

Every `phpcs:ignore WordPress.Security.EscapeOutput*` needs a one-line reason (e.g. value is
already escaped upstream, or is a constant literal).

## 4. Database — always prepare

```php
$wpdb->get_results( $wpdb->prepare(
    "SELECT * FROM {$wpdb->prefix}mowc_log WHERE order_id = %d AND status = %s",
    $order_id, $status
) );
```

- Placeholders: `%d` int, `%f` float, `%s` string, `%i` **identifier** (table/column, WP 6.2+).
- Never concatenate variables into SQL. Prefer a core API (`wc_get_orders()`, `WP_Query`,
  `get_posts`) over raw SQL — direct queries to core tables get flagged even when prepared.
- `unserialize()` on any external/stored value → `unserialize( $v, array( 'allowed_classes' => false ) )`
  to block object injection.

## 5. The one place you don't have a nonce — webhooks

External IPN/callback requests can't carry a WP nonce. Verify the **provider signature**
(`CheckMacValue` / `TradeSha` / HMAC / per-order token) with `hash_equals()` **before reading
any field or changing any state**, then sanitize. See `references/review-categories.md` §2 for
the `phpcs:ignore` wording.

## Reply phrasing

> "All superglobal input is unslashed and sanitized on entry (`sanitize_text_field` / `absint`
> / `wc_clean`); `json_decode` payloads are passed through `map_deep` sanitization; all output
> is escaped at display time against its context (`esc_html` / `esc_attr` / `esc_url` /
> `wp_kses_post`); all SQL uses `$wpdb->prepare()`."

## Plugin Check codes

`WordPress.Security.ValidatedSanitizedInput.*`, `...MissingUnslash`,
`WordPress.Security.EscapeOutput.OutputNotEscaped`, `WordPress.Security.NonceVerification.*`,
`WordPress.DB.PreparedSQL.NotPrepared`, `WordPress.DB.DirectDatabaseQuery.*`,
`WordPress.PHP.DiscouragedPHPFunctions` (unserialize). See `data/plugin-check-errors.csv`.
