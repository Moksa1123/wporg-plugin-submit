# Capabilities & permission callbacks — authorization, not just authentication

> Every rule in this file is a row in `data/rules.csv` or `data/plugin-check-errors.csv` with its source and trust
> (官方原始碼 / 官方文件 / 站內風格 / 推論). Cite it with `python scripts/wporg.py search "<topic>"` before answering.

A nonce proves *the request came from your form* (anti-CSRF). It does **not** prove *this user
is allowed to do this*. Reviewers reject handlers that check a nonce but never check a
capability — and REST routes that omit `permission_callback` entirely. Authentication
(who/where) and **authorization** (may they?) are separate; you need both.

## The pairing rule

Every state-changing entry point checks a **nonce AND `current_user_can()`**, and fails
**closed** (missing/invalid → reject):

```php
add_action( 'wp_ajax_moksafowo_save', function () {
    check_ajax_referer( 'moksafowo_save', 'nonce' );          // CSRF
    if ( ! current_user_can( 'manage_woocommerce' ) ) {        // authorization
        wp_send_json_error( array( 'message' => 'forbidden' ), 403 );
    }
    // …sanitize input, then act
} );
```

## Pick the right capability — not just "logged in"

`is_user_logged_in()` is almost never the right gate for an action. Use the capability that
matches the resource:

| Action | Capability |
|---|---|
| Plugin/site settings | `manage_options` |
| WooCommerce settings / orders | `manage_woocommerce` / `edit_shop_orders` |
| Edit any post | `edit_posts` |
| Edit **this** post | `edit_post`, `$post_id` (meta-cap, object-level) |
| Manage users | `edit_users` / `delete_users` |
| Install/update plugins | `install_plugins` / `update_plugins` |

Prefer object-level meta-caps (`current_user_can( 'edit_post', $id )`) over broad ones when
the action targets a specific object — a user may edit their own post but not others'.

## REST: `permission_callback` is mandatory

Every `register_rest_route()` **must** pass a `permission_callback`. Omitting it is a
`_doing_it_wrong` notice and a review rejection. `__return_true` is allowed **only** for a
genuinely public, read-only, non-sensitive endpoint — and say so.

```php
register_rest_route( 'mowc/v1', '/orders/(?P<id>\d+)', array(
    'methods'             => WP_REST_Server::READABLE,
    'callback'            => array( $this, 'get_order' ),
    'permission_callback' => function ( $request ) {
        return current_user_can( 'edit_shop_orders' );        // not __return_true
    },
    'args'                => array(
        'id' => array( 'sanitize_callback' => 'absint', 'validate_callback' => 'is_numeric' ),
    ),
) );
```

Validate/sanitize args via the schema (`sanitize_callback`/`validate_callback`), not by reading
`$_GET` inside the callback.

## AJAX & admin-post: priv vs nopriv

- `wp_ajax_{action}` fires only for **logged-in** users; `wp_ajax_nopriv_{action}` for
  **visitors**. Same for `admin_post_{action}` / `admin_post_nopriv_{action}`.
- A `nopriv` handler must touch **only the visitor's own session** + a one-time transient
  token. It must never read a capability it can't have, write order/payment/user state, or
  trust the request to identify a privileged user.
- Don't register a `nopriv` handler for an admin action "to be safe" — that exposes it to the
  world.

## Webhooks have no user — verify the signature

An external IPN/callback has no logged-in user and can't carry a WP nonce. There's no
capability to check; instead verify the **provider signature** with `hash_equals()` before
acting (see `references/sanitization-escaping.md` §5 and `references/review-categories.md` §2).

## Hiding ≠ securing

Not rendering an admin menu, hiding a button with CSS, or only printing a link to admins does
**not** protect the handler — the endpoint is still reachable directly. Authorization must be
enforced **server-side in the handler**, every time.

## Reply phrasing

> "Every state-changing AJAX/admin-post handler now verifies a nonce together with
> `current_user_can()` (the resource-appropriate capability, failing closed). All REST routes
> declare an explicit `permission_callback` with a capability check; `__return_true` is used
> only on the public read-only endpoints. `nopriv` handlers touch only the visitor's own
> session and never privileged state."

## Plugin Check codes

`WordPress.Security.NonceVerification.*` (paired with caps),
`restapi.permission_callback` / `_doing_it_wrong` for missing REST permission callback. See
`data/plugin-check-errors.csv` and `references/sanitization-escaping.md`.
