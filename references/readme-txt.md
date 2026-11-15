# readme.txt — the exact format wp.org parses

> Every rule in this file is a row in `data/rules.csv` or `data/plugin-check-errors.csv` with its source and trust
> (官方原始碼 / 官方文件 / 站內風格 / 推論). Cite it with `python scripts/wporg.py search "<topic>"` before answering.

`readme.txt` is not documentation prose — it's a **machine-parsed manifest** that drives your
directory page, the "Tested up to" badge, the update mechanism, and search. A malformed header
fails the scan (`no_plugin_readme`); a wrong `Stable tag` breaks updates. Validate it at
<https://wordpress.org/plugins/developers/readme-validator/> before every upload.

## Skeleton

```
=== Plugin Name ===
Contributors: yourwporgid, anotherid
Tags: woocommerce, invoice, taiwan, payment, shipping
Requires at least: 6.7
Tested up to: 6.8
Requires PHP: 8.2
Stable tag: 1.4.0
License: GPLv2 or later
License URI: https://www.gnu.org/licenses/gpl-2.0.html
WC requires at least: 9.9
WC tested up to: 10.8

Short description, max 150 characters, plain text, no markup.

== Description ==
Longer description. Limited Markdown (headings, lists, links, `code`).

== Installation ==
== Frequently Asked Questions ==
== Screenshots ==
== External services ==
== Changelog ==
== Upgrade Notice ==
```

## The header block — every field

| Field | Rule |
|---|---|
| `=== Plugin Name ===` | 3 `=`, matches the plugin's display name |
| `Contributors` | wp.org **usernames** (not display names), comma-separated. Wrong/empty here loses your authorship |
| `Tags` | **max 5**; anything past 5 is ignored. No competitor/brand/keyword stuffing |
| `Requires at least` | min **WP** version. Since WP 5.8 the main-file header is the value used; if the readme also has it, PCP errors unless equal (`readme_mismatched_header_requires`) |
| `Tested up to` | latest WP you tested (major.minor, e.g. `6.8`). Stale value = "untested with your version" warning |
| `Requires PHP` | same rule (`readme_mismatched_header_requires_php`) |
| `Stable tag` | the version users download — must be a **real SVN tag** and match the shipped version + main-file `Version:` |
| `License` / `License URI` | GPL-compatible; match the main-file header |
| `WC requires at least` / `WC tested up to` | WooCommerce plugins: keep equal to the main-file headers (站內風格: PCP does not compare them) |

Short description (the line right after the header block): **≤150 chars**, plain text — it's
the search-result subtitle. Over-length or marked-up = truncated/flagged.

## The sections

- **Description** — what it does, key features. Limited Markdown only.
- **Installation** — steps; mention dependencies (WC version, PHP).
- **FAQ** — `= Question =` then answer; populates the FAQ tab.
- **Screenshots** — a numbered list; image files live in `/assets/` of the **SVN repo** (NOT
  the plugin zip) named `screenshot-1.png`, `screenshot-2.png`, … matching the list order.
- **External services** — a disclosure is **required if you call any third party** (Handbook
  common issues, "Undocumented 3rd party"); the section name itself is our convention (推論). See
  `references/guidelines.md` §3/§4): what service, what data is sent, when, + TOS/privacy URLs.
- **Changelog** — newest version first; every shipped version needs an entry. The entry for
  `Stable tag` must exist.
- **Upgrade Notice** — optional; ≤300 chars per version; shown in the update prompt.

## The version-sync trap

`Stable tag` (readme) · `Version:` (main-file header) · the version **constant** · the
top **Changelog** entry must all be the **same** string. wp.org serves whatever `Stable tag`
points at — if it names a tag that doesn't exist in SVN, users get no update or a broken one.
`scripts/preflight.sh` checks header-vs-readme; also eyeball the changelog. Full rules in
`references/packaging.md` §Version.

## Assets live in SVN `/assets/`, not the zip

Banner (`banner-772x250.png` / `banner-1544x500.png`), icon (`icon-128x128.png` /
`icon-256x256.png`), and `screenshot-N.png` go in the SVN repo's top-level `/assets/`
directory — **not** inside the plugin folder/zip. Shipping them in the zip just bloats it.

## Plugin Check codes

`no_plugin_readme`, `stable_tag_mismatch`, `mismatched_plugin_headers`,
`trademarked_term` (name/tags), `tested_up_to` (stale). See `data/plugin-check-errors.csv`.
