# Security beyond input/output — files, requests, disallowed calls

> Every rule in this file is a row in `data/rules.csv` or `data/plugin-check-errors.csv` with its source and trust
> (官方原始碼 / 官方文件 / 站內風格 / 推論). Cite it with `python scripts/wporg.py search "<topic>"` before answering.

`references/sanitization-escaping.md` covers superglobals, SQL, and escaping. This file covers
the rest of what the scan and reviewer reject: **filesystem writes, file uploads, remote
requests (SSRF), path traversal, and disallowed/obfuscation calls.**

## Disallowed & discouraged functions

Flat rejections (the scan flags these, the reviewer confirms):

- **Code execution:** `eval()`, `assert()` on a string, `create_function()`,
  `call_user_func` of attacker-controlled names. None, ever.
- **Shell:** `system()`, `exec()`, `shell_exec()`, `passthru()`, `popen()`, `proc_open()`,
  backticks. A WordPress plugin has no business shelling out.
- **Obfuscation / remote code:** `base64_decode()`/`gzinflate()`/`str_rot13()` used to hide or
  load code; `eval`-ing a downloaded string. (Encoding *data* is fine; encoding *code* is not —
  see `references/guidelines.md` §2/§3.)
- **Variable injection:** `extract()` of request data.
- **Left-in debug:** `var_dump()`, `print_r()` to output, `error_log()` in shipped code.
  Strip them.

## Filesystem — write only where you're allowed, via the API

- Write only to `wp_upload_dir()` (or `WP_CONTENT_DIR` subdirs you create) — **never into the
  plugin directory** (it's overwritten on update and may be read-only).
- Use the **`WP_Filesystem` API**, not raw `fopen`/`fwrite`/`file_put_contents`/`unlink`:

  ```php
  global $wp_filesystem;
  require_once ABSPATH . 'wp-admin/includes/file.php';
  WP_Filesystem();
  $wp_filesystem->put_contents( trailingslashit( wp_upload_dir()['basedir'] ) . 'mowc/cache.json', $data, FS_CHMOD_FILE );
  ```
- Never build a path from unsanitized input. `sanitize_file_name()` the leaf; validate the
  resolved path stays under your base (path-traversal guard below).

## File & directory locations — no hardcoded paths

A real rejection: `WP_CONTENT_DIR . '/uploads/wc-logs'`. Hardcoding `WP_CONTENT_DIR` / `ABSPATH`
/ `wp-content/uploads` breaks on custom content dirs, a relocated `UPLOADS`, and multisite. Use
the API every time:

| Need | Function |
|---|---|
| Path inside your plugin | `plugin_dir_path( __FILE__ )` |
| URL inside your plugin | `plugin_dir_url( __FILE__ )` / `plugins_url( 'assets/x.js', __FILE__ )` |
| Writable dir | `wp_upload_dir()['basedir']` — under a slug folder: `… . '/mo-ectools'` |
| Plugin logs | prefer `wc_get_logger()` (WooCommerce) over rolling your own log path |

Never reference another plugin's directory by relative path, and never write into your own
plugin directory (overwritten on update; may be read-only). See
`references/real-review-lessons.md` §6.

## File uploads — never trust the client

```php
require_once ABSPATH . 'wp-admin/includes/file.php';
$file = wp_handle_upload( $_FILES['mowc_csv'], array(
    'test_form' => false,
    'mimes'     => array( 'csv' => 'text/csv' ),   // server-side whitelist
) );
if ( isset( $file['error'] ) ) { /* reject */ }
```

- Always go through `wp_handle_upload()` (or `media_handle_upload`) — it checks the real type.
- **Whitelist** allowed MIME/extension; never derive trust from `$_FILES[...]['type']` or the
  filename extension (client-controlled). Cross-check with
  `wp_check_filetype_and_ext()`.
- Never accept executable types (`.php`, `.phtml`, `.phar`, `.htaccess`). Store uploads under
  `wp_upload_dir()` (which already blocks PHP execution on a correct host).

## Remote requests — use the HTTP API, prevent SSRF

- Use `wp_remote_get()` / `wp_remote_post()` / `wp_safe_remote_*()` — **not** `curl_*` or
  `file_get_contents()` on a URL (both are flagged and bypass WP's protections).
- For **user-supplied** URLs, prefer `wp_safe_remote_*` (blocks redirects to internal hosts)
  and additionally reject private/loopback ranges (`127.0.0.0/8`, `10/8`, `172.16/12`,
  `192.168/16`, `169.254/16`, `::1`) to stop **SSRF** into the internal network/metadata.
- Always set a `timeout`, check `is_wp_error()`, and verify
  `wp_remote_retrieve_response_code()` before using the body. Sanitize the response — a remote
  body is untrusted input (`map_deep` after `json_decode`).

## Path traversal

```php
$base = realpath( trailingslashit( wp_upload_dir()['basedir'] ) . 'mowc' );
$path = realpath( $base . '/' . sanitize_file_name( $leaf ) );
if ( false === $path || strpos( $path, $base ) !== 0 ) {
    return; // resolved outside the allowed base — reject
}
```

Never concatenate request input into `include`/`require`/`fopen` without resolving and
confining it under a known base.

## Secrets

API keys/tokens: store in options (encrypted where possible), **never** echo them, log them,
or return them in REST/ability output. Don't commit them. Redact in any debug path.

## Reply phrasing

> "No `eval`/shell/obfuscation calls remain; debug output removed. Filesystem writes go through
> `WP_Filesystem` into the uploads directory only; uploads use `wp_handle_upload` with a
> server-side MIME whitelist. All outbound HTTP uses `wp_safe_remote_*` with internal-range
> blocking, timeouts, and response validation; remote bodies are sanitized. Path inputs are
> confined under a fixed base via `realpath`. Secrets are never logged or output."

## Plugin Check codes

`WordPress.PHP.DiscouragedPHPFunctions.*`, `WordPress.PHP.DevelopmentFunctions.*`
(var_dump/print_r/error_log), `WordPress.WP.AlternativeFunctions.*` (file_get_contents/curl →
wp_remote), `Generic.PHP.ForbiddenFunctions.Found` (eval, create_function, passthru, proc_open,
str_rot13, move_uploaded_file — PCP ruleset). See `data/plugin-check-errors.csv`.
