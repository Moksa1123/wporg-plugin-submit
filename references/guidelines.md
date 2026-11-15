# The plugin guidelines — policy rejections the code scan won't catch

> Every rule in this file is a row in `data/rules.csv` or `data/plugin-check-errors.csv` with its source and trust
> (官方原始碼 / 官方文件 / 站內風格 / 推論). Cite it with `python scripts/wporg.py search "<topic>"` before answering.

The automated scan checks *code*. A human reviewer also enforces the **18 Detailed Plugin
Guidelines** — policy rules about licensing, data, external code, and honesty. These are the
rejections no linter flags, and the ones authors are most surprised by. Below: the ones you
can actually prevent, what triggers them, and the fix.

## 1. GPL-compatible license (everything you bundle, too)

- The plugin must be GPLv2-or-later compatible. State it in the header (`License: GPL-2.0-or-later`)
  and ship a `LICENSE` file.
- **Every bundled library/font/image** must also be GPL-compatible (MIT, Apache-2.0, BSD, GPL,
  OFL all fine; "free for personal use", CC-NC, or proprietary are NOT). One incompatible
  vendored asset rejects the whole plugin.

## 2. Human-readable source — no obfuscation, ship the source

- No obfuscated, packed (`p,a,c,k,e,r`), or encoded code. No shipping **only** a minified
  bundle — if you minify, the **un-minified source must be in the package or a public repo**
  linked in the readme.
- No `eval()` of dynamic strings, no `base64_decode()` of code, no `gzinflate` tricks.

## 3. No remote / external code execution — bundle everything

- All executable code runs **from the plugin**. You may not download and run PHP/JS from a
  remote server, pull a script tag from a CDN you don't host, or `include` a remote file.
- Bundle your JS/CSS locally and enqueue them (see `references/enqueue.md`). The only remote
  calls allowed are **data** API calls (`wp_remote_get/post`) to a service — and that service
  must be **disclosed in the readme** (what it is, what data is sent, its TOS/privacy URL).
- Calling a payment/logistics/invoice provider's REST API is fine and expected; loading their
  JS SDK from their CDN is a grey area — prefer bundling; if you must load it remotely,
  document why (their TOS often forbids self-hosting).

## 4. No tracking / data collection without explicit opt-in

- You may not send usage data, emails, domains, or any PII off-site **by default**. Collection
  must be **opt-in** (an unchecked box the admin actively enables), with what-is-collected
  disclosed.
- This includes "anonymous usage stats", newsletter auto-signup, and registering the site with
  your server on activation. Default = off.

## 5. No admin hijacking — nags, upsells, persistent notices

- No constant `admin_notices` begging for reviews/pro upgrades. Notices must be **dismissible
  and stay dismissed**, relevant to the current screen, and not site-wide on every page.
- No full-screen takeovers / redirects to a "welcome"/upsell page on activation that the user
  can't skip.

## 6. Freemium is fine — crippleware is not

- A free plugin on the directory must be **functional on its own**. You can upsell a pro
  version, but you can't ship a non-working stub whose only purpose is to sell the paid one,
  and you can't lock the advertised core feature behind a paywall.

## 7. Public-facing credits/links are opt-in only

- A "Powered by X" link, badge, or attribution on the site **front end** must default to
  **off** — the admin chooses to turn it on. Same for any external ad/link the plugin injects
  into the site's output.

## 8. Honest readme — no keyword/competitor stuffing

- No stuffing the readme/Tags with unrelated keywords, competitor plugin names, or other
  brands to game search. No fake reviews/testimonials. The description must match what the
  plugin does. (Tags are capped — see `references/readme-txt.md`.)

## 9. Trademarks

- The **slug** (and display name) may not start with or be dominated by a trademark you don't
  own (`woocommerce-…`, `facebook-…`, `google-…`). Integrating with a service is fine; naming
  yourself as if you're official is not. Move the brand to a descriptive subtitle:
  `my-toolkit-for-woocommerce`, not `woocommerce-my-toolkit`. (Plugin Check: `trademarked_term`.)

## 10. A real, downloadable stable version

- `Stable tag` in readme.txt must point at a tag that actually exists in SVN and is the version
  users get. wp.org hosts and updates the plugin — you must not bundle your own update checker
  or push updates from your own server for a directory-hosted plugin.

## What to disclose in the readme (covers #3 + #4)

If the plugin talks to any external service, add a short section:

```
== External services ==
This plugin connects to <Provider>'s API to <issue invoices / create shipments / take payment>.
It sends <order id, amount, buyer name…> to <endpoint URL> when <a checkout completes>.
Provider terms: <url> · Privacy policy: <url>
```

Reviewers reject plugins that contact a third party without this disclosure.

## Reply phrasing

> "The plugin is GPL-2.0-or-later (LICENSE included); all bundled assets are GPL-compatible.
> No code is obfuscated or loaded remotely — all executable code ships in the package. The
> only external calls are documented API requests to <provider> (disclosed under *External
> services* in readme.txt). No data is collected; any optional reporting is opt-in and off by
> default. Admin notices are screen-scoped and dismissible; the front-end credit link is off by
> default."

## Reference

Official source: developers.wordpress.org → *Plugin Handbook → Plugin Guidelines* (the 18
Detailed Guidelines). When in doubt about a policy edge case, read it there rather than guess.
