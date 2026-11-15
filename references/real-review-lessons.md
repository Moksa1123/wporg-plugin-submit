# Real-review lessons — what actually gets a plugin re-rejected

> Every rule in this file is a row in `data/rules.csv` or `data/plugin-check-errors.csv` with its source and trust
> (官方原始碼 / 官方文件 / 站內風格 / 推論). Cite it with `python scripts/wporg.py search "<topic>"` before answering.

Distilled from real multi-round wp.org reviews of a WooCommerce payment/shipping/invoice
plugin. Every item here is a mistake that **survived one round and got flagged again** — read
this before resubmitting, because the cited examples in a review email are always a *sample*.

## #1 rule: the reviewer SAMPLES — you must SWEEP

Every category in the email ends with "**… out of a total of 23 incidences**". The reviewer
shows ~5 lines and expects you to fix the **pattern everywhere**. The single biggest cause of
re-rejection: fixing the cited `file:line` only, resubmitting, and getting the *same category*
back next round with new examples.

Before resubmitting, grep the whole tree for each flagged pattern and fix all of it:

```bash
# raw superglobals assigned/used/logged before sanitizing
grep -rnE '\$_(POST|GET|REQUEST|SERVER|COOKIE)' src/ | grep -vE 'sanitize|absint|wc_clean|wp_unslash.*sanitize'
# echoed variables (escape-late check)
grep -rnE 'echo \$|echo [A-Z][A-Za-z]+::' src/ templates/
# raw <script>/<style> in PHP
grep -rnE '<script|<style' src/ templates/
# every hook you FIRE, every option/transient/handle — check the prefix
grep -rnE "do_action\('|apply_filters\('|set_transient\('|update_option\('|add_shortcode\('|wp_localize_script\('" src/
```

Then run Plugin Check + PHPCS (WPCS ruleset) over the *entire* plugin, not the changed files.
"I know the team may not list every case" is literally on their checklist — they expect a full
sweep.

## #2 Nonces: there are THREE input-origin cases, not one

The plugin kept getting nonce findings because it treated everything as a webhook. They are
distinct — apply the right one:

| Case | Origin | How to validate | Wrong move that got flagged |
|---|---|---|---|
| **Server-to-server webhook / IPN** | gateway's server POSTs to you | **provider signature** (CheckMacValue / TradeSha / HMAC / Verify_key) via `hash_equals()` **before** reading anything; `phpcs:ignore NonceVerification -- IPN, signature verified` | a WP nonce is impossible here — but you still must verify the signature *and* sanitize |
| **Browser-redirect return URL** | the **user's browser** returns from the gateway carrying `?order_id=…` | verify a **per-order token** you stored on that order (compare with `hash_equals`); don't trust `order_id`/status from the query alone | LINE Pay return read `$_GET['order_id']` + `request_type` with no token check → forgeable |
| **Admin / front-end form or AJAX** | your own form | `wp_verify_nonce` / `check_ajax_referer` **AND** `current_user_can()` | bulk-edit (`$_REQUEST['…_bulk']`), order-edit (`$_POST['post_ID']`), and "restore store selection from POST → write to WC session" all had NO nonce → forgeable |

The "restore checkout data from `$_POST` straight into the WooCommerce session" case was called
out explicitly: *"allowing forged store-selection data to be restored."* A checkout-facing
write still needs origin validation — being on the front end is not an excuse.

**Nonce-logic bypass:** the reviewer manually scrutinizes any nonce wrapped in a compound
condition (`if ( '' === $token || ! wp_verify_nonce(...) )`). Keep it simple and **fail
closed**; don't let an OR/short-circuit create a path where the body runs without a valid nonce.

## #3 Sanitize: assigning/logging raw superglobals is itself the finding

Even on webhooks (where you can't nonce), these got flagged:

- `$posted = $_POST;` then `Helper::log( 'IPN raw', [ 'data' => $posted ] )` — **logging the raw
  array before per-field sanitization**. Sanitize at the point of assignment:
  `$posted = map_deep( wp_unslash( $_POST ), 'sanitize_text_field' );`
- `$req = wp_unslash( $_REQUEST );` then `(string) $req['Amount']` written to order meta —
  **a `(string)`/`(int)` cast is NOT sanitization.** Run each value through a sanitizer.
- `Helper::log( 'All POST keys: ' . implode( ', ', array_keys( $_POST ) ) )` and
  `wc_print_r( $_POST, true )` in a log — **don't dump superglobals into logs at all.** Strip
  verbose request logging before shipping (it's also a `DevelopmentFunctions` flag).
- `json_decode( $raw_body, true )` from a webhook → still raw. `map_deep( …, 'sanitize_text_field' )`.

Rule: by the time a request value is *assigned to a variable you reuse*, it should already be
unslashed **and** sanitized — not at the moment you happen to store it.

## #4 Escape: a `phpcs:ignore` comment is NOT an escape

The reviewer rejected lines that carried a `// phpcs:ignore WordPress.Security.EscapeOutput…`
with a hand-wave reason:

- `echo $card['html']; // phpcs:ignore … caller responsibility` — **"caller responsibility" is
  not accepted.** Escape at the sink: `echo wp_kses_post( $card['html'] );`.
- `echo TrackingLink::render_button_html( $info ); // phpcs:ignore …` — same; either
  `wp_kses_post()` it at the echo, or prove the builder only emits already-escaped output.
- `echo $body;` where `$body = wp_remote_retrieve_body( $response )` — **echoing a remote HTTP
  body raw** (courier label/print HTML). Real XSS sink → `echo wp_kses_post( $body )` (or build
  the page from escaped pieces).

Silencing the sniffer ≠ satisfying the human. Suppress only a *genuine* false positive, with a
reason that explains *why it's already safe* (e.g. "value is `esc_url()`'d on the line above"),
not "someone else should have escaped it."

## #5 The payment-gateway auto-submit form (every TW gateway hits this)

`echo '<form …><script>document.getElementById("x").submit();</script>'` — flagged as **both**
an enqueue violation (raw `<script>`) **and** an escape violation (unescaped `$params`). The
gateway redirect pattern, done right:

- Build the form with every field value `esc_attr()`'d.
- Trigger submit via `wp_print_inline_script_tag( 'document.getElementById("mo-pay").submit();' )`
  on a standalone redirect page (no `wp_head`), or an enqueued file with
  `wp_add_inline_script()` on a normal page. Never a raw echoed `<script>`.

## #6 File & directory locations — no hardcoded paths

`WP_CONTENT_DIR . '/uploads/wc-logs'` was flagged: hardcoding the uploads location breaks on
custom `WP_CONTENT_DIR`/`UPLOADS`/multisite. Use the API:

- Plugin paths: `plugin_dir_path()`, `plugin_dir_url()`, `plugins_url()`.
- Writable files: `wp_upload_dir()['basedir']` — and put them under a slug-named folder:
  `wp_upload_dir()['basedir'] . '/mo-ectools'`. (Logs → prefer WooCommerce's `wc_get_logger()`.)
- Never write into the plugin directory (overwritten on update, may be read-only).

## #7 Prefixes: the surfaces that slip past "I prefixed my functions"

Detected real misses after the classes were already namespaced (`MoksaWeb\Mowc` counted fine):

- **Hooks you FIRE:** `do_action( 'mo_modules_booted' )`, `do_action( 'linepay_process_confirm_failed' )`,
  `do_action( 'mo_shipping_email_tracking_info' )` — `mo`/`linepay` are <4 chars or generic.
- **JS globals:** `wp_localize_script( …, 'moTappaySettings', … )` — `mo…` too short.
- **Transients:** `set_transient( 'mowp_payuni_store_…' )` — `mowp` is the **old plugin slug**
  leaking through.
- **Defines/constants:** `MOWC_PLUGIN_FILE`, `MOWC_VERSION` — `mo`/`mowc` flagged as too short.
- **Shortcodes / foreign prefixes:** `add_shortcode( 'ry_addfee', … )` — `ry_` is **another
  vendor's** prefix (a fork trace): both a conflict risk *and* an attribution leak. Hunt these.

All must move to the one chosen ≥4-char prefix (here `moksafowo_` / handles `moksafowo-` /
JS `moksafowo…`). A namespace covers *classes*; it does nothing for hooks/options/transients/
handles/JS/shortcodes. See `references/prefixing.md`.

## The meta-pattern

Across rounds, the same four categories recurred because each fix was scoped to the emailed
lines. **Treat every finding as "find all N of these," run the tooling over the whole tree, and
only then resubmit.** That single discipline is the difference between two rounds and six.
