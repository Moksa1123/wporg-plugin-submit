<h1 align="center">WP.org Plugin Submit</h1>

<h3 align="center">WordPress.org 外掛上架送審工具</h3>

<p align="center">
  <strong>Clean zip builder · Pre-upload preflight · Review rules with sources</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/python-3.9%2B-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python 3.9+">
  <img src="https://img.shields.io/badge/bash-git%20%2B%20tar%20%2B%20zip-4EAA25?style=flat-square&logo=gnubash&logoColor=white" alt="bash, git, tar, zip">
  <img src="https://img.shields.io/badge/format-Agent%20Skill-blue?style=flat-square" alt="Agent Skill">
</p>

<p align="center">
  <img src="https://img.shields.io/badge/review%20rules-70-success?style=flat-square" alt="70 review rules">
  <img src="https://img.shields.io/badge/Plugin%20Check%20codes-111-success?style=flat-square" alt="111 Plugin Check codes">
  <img src="https://img.shields.io/badge/preflight%20checks-10-blueviolet?style=flat-square" alt="10 preflight checks">
  <img src="https://img.shields.io/badge/self--tests-33-blueviolet?style=flat-square" alt="33 self-tests">
  <a href="https://github.com/Moksa1123/wporg-plugin-submit"><img src="https://img.shields.io/github/stars/Moksa1123/wporg-plugin-submit?style=flat-square&logo=github&logoColor=white&color=181717" alt="GitHub stars"></a>
</p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-green?style=flat-square" alt="MIT"></a>
</p>

<p align="center"><strong>English</strong> · <a href="README.zh-TW.md">正體中文</a></p>

> This is an unofficial community project. It is not made by, endorsed by, or affiliated with WordPress.org, the WordPress Plugin Review Team or the WordPress Foundation. WordPress is a trademark of the WordPress Foundation.

## What it does

Gets a WordPress plugin through the wordpress.org automated scan and manual review without re-uploading five times. The rules come from the Plugin Check source and the Plugin Handbook, not from memory.

| Area | What you get |
|---|---|
| Review rules | 70 rules for the scan and the review team (prefixes, nonces, sanitize / escape, enqueue, readme, policy, AI / MCP), each with source, link and trust level |
| Plugin Check data | 36 checks and 111 result codes extracted from Plugin Check 2.2.0, plus 58 scan / PHPCS codes mapped to a fix |
| Clean zip | `build` packs tracked HEAD, strips dev files and every dotfile, installs vendor with `--no-dev`, zip root = slug |
| Preflight | 10 checks on a zip or folder before upload; any FAIL exits 1 |
| Review emails | 15 reference pages: the fix and a reply paragraph for each review category, plus the sweep that stops the same issue coming back |
| Lookup | Chinese or English questions answered from `data/`, each with its source |

### Look a rule up

```bash
python scripts/wporg.py lookup hidden_files
# [errors] hidden_files
#     fix: Strip all dotfiles from the zip; remove .gitkeep from git
#     trust: 官方原始碼 | source: Plugin Check file_type check; plugin-check 2.2.0 @ c563e26
```

### Build and preflight

```bash
python scripts/wporg.py build                          # from the plugin's git root
python scripts/wporg.py preflight my-plugin-1.4.0.zip  # PREFLIGHT PASS, exit 0
```

### Problems it fixes

| Rejection | Fix in this skill |
|---|---|
| Upload scan: hidden files, `.git`, `node_modules` | `build` strips them; preflight [1]-[3] catch leftovers |
| "Generic function/class names", prefix too short | Prefix rules from the WPCS sniff; preflight [7] |
| Nonce / capability / sanitize / escape findings | `references/review-categories.md` fix + reply; sweep commands per category |
| Raw `<script>` / CDN scripts | `references/enqueue.md`; preflight [8] |
| Stable tag ≠ Version, Requires headers drift | preflight [4]-[5] |
| Same issue comes back next round | "Examples are a sample": grep the whole tree (`references/real-review-lessons.md`) |

## When to use

| Use it for | Use something else for |
|---|---|
| Packaging a plugin for wordpress.org, first submission or update | General plugin architecture, hooks, Settings API → `wp-plugin-development` |
| Answering a review-team email or an automated-scan rejection | REST endpoint design → `wp-rest-api`; WooCommerce code → `woocommerce` |
| Bumping versions across header, constant and readme | Driving the SVN release with Pressship → `wordpress-plugin-publish` |
| Checking a private plugin against the security rules | Translating the plugin → `tw-translate` |

## Install

| Need | For |
|---|---|
| Python 3.9+ | `wporg.py` and preflight (standard library only) |
| bash, git, tar, zip or PowerShell | `build` (Git Bash on Windows) |
| composer (optional) | `build` when the plugin needs `vendor/` |
| phpcs + a ruleset (optional) | preflight [6] |
| Windows, macOS or Linux | Everything |

### Step 1: Pick an install method

Claude plugin (Claude Code; the Claude directory once listed):

```
/plugin marketplace add Moksa1123/wporg-plugin-submit
/plugin install wporg-plugin-submit@wporg-plugin-submit
```

Git clone (Claude Code, personal skills):

```bash
git clone https://github.com/Moksa1123/wporg-plugin-submit ~/.claude/skills/wporg-plugin-submit
```

Installer (copies into `~/.claude/skills/`; override with an argument or `CLAUDE_SKILLS_DIR`):

```bash
git clone https://github.com/Moksa1123/wporg-plugin-submit && cd wporg-plugin-submit
bash install.sh          # Windows PowerShell: ./install.ps1
```

| Platform | Where the folder goes |
|---|---|
| Claude Code (personal) | `~/.claude/skills/wporg-plugin-submit/` |
| Claude Code (per-project) | `<project>/.claude/skills/wporg-plugin-submit/` |
| Claude.ai / Claude Desktop | Settings → Capabilities → Skills → upload the folder as a zip |
| Claude Agent SDK | Your agent's skills directory |
| Claude API (Skills) | Upload the folder through the Skills API |
| Any other tool | Copy the folder so `SKILL.md` sits at `…/skills/wporg-plugin-submit/SKILL.md` |

## Quick start

### Step 2: Preflight a plugin

```bash
python scripts/wporg.py preflight examples/good-plugin/moksa-demo-notes
```

```
[7] prefixes
  ✓ all 6 global names use 'moksadn'
...
✓ PREFLIGHT PASS — safe to upload
```

### Step 3: Ask the assistant

| You say | What happens |
|---|---|
| "Package this plugin for wordpress.org." | Builds the zip, runs preflight, lists what Plugin Check should still look at |
| "The reviewer says my nonces and escaping are wrong. Here's the email." | Looks up each point, sweeps the whole tree, drafts the reply |
| "The upload scan rejected my zip for hidden files." | Explains the code with its Plugin Check source and rebuilds the zip |

| CLI | Does |
|---|---|
| `wporg.py search "<question>"` | Find the rule, code or reference section (zh or en) |
| `wporg.py lookup <code>` | Explain a Plugin Check / PHPCS code or a rule id |
| `wporg.py build [--dir --slug --out --vendor]` | Clean zip |
| `wporg.py preflight <dir-or-zip>` | Pre-upload gate; exit 0 = pass |
| `wporg.py stats` / `pending` | Row counts and Plugin Check version / open questions |

Full output, every option, the checklist and the review-email workflow: [docs/guide.md](docs/guide.md).

## Trigger phrases

English: submit a plugin to wordpress.org, plugin review email, automated scan rejected, hidden files, prefix too short, nonce, enqueue, sanitize / escape, readme.txt, Stable tag, Plugin Check, build the plugin zip.

中文：上架 wordpress.org、送審外掛、外掛被退件、審核信、自動掃描沒過、hidden files、前綴太短、nonce、enqueue、sanitize／escape、readme.txt、Stable tag、Plugin Check、打包 zip。

## What it runs and connects to

Nothing runs on its own: the plugin has no hooks, no MCP servers and no background processes. Scripts run only when Claude follows `SKILL.md` and you approve the command.

| Tool | Reads | Writes | Runs / connects to |
|---|---|---|---|
| `wporg.py search`, `lookup`, `stats`, `pending` | Files in this folder | Nothing | Nothing |
| `wporg.py build` (`scripts/build-zip.sh`) | Your plugin's git HEAD | `<slug>-<version>.zip` in the current folder or `--out`; a temp folder, deleted afterwards | `git`, `tar`, `zip` or PowerShell; `composer install --no-dev` only when the plugin needs `vendor/` and `--vendor` is not given (composer downloads from Packagist) |
| `wporg.py preflight` (`scripts/preflight.py`, `.sh`) | The zip or folder you name | A temp folder for a zip, deleted afterwards | `phpcs` only when it is installed and the plugin has a ruleset; no network |
| `install.sh`, `install.ps1` | This folder | A copy under `~/.claude/skills/` or the folder you pass | Nothing |
| `scripts/test_wporg.py`, `check_numbers.py`, `evals/grade.py` | Files in this folder | Nothing (`grade.py --write` updates `evals/RESULTS.md`) | Nothing |
| `tools/extract_pcp.py`, `tools/verify_codes.py` (maintainer) | Local Plugin Check / WPCS clones you made | `data/pcp-*.csv` | `git` on those clones; no network |

It never runs Plugin Check, `svn` or an upload: those stay in your hands (Plugin Check on your test site, the upload at wordpress.org). No keys or passwords are needed, nothing is downloaded at install time, and no data is sent to the author or anyone else.

## How it's verified

| Check | Result | Evidence |
|---|---|---|
| Plugin Check data | Extracted from Plugin Check 2.2.0 source; PHPCS codes checked against WordPress-Coding-Standards | `data/pcp-checks.csv`, `data/pcp-codes.csv`, `tools/verify_codes.py` |
| Handbook rules | Plugin Handbook, Detailed Plugin Guidelines and Common issues, read 2026-11-15; every row has `source`, `doc_url`, `trust`, `checked_on` | `data/rules.csv` |
| Preflight | `examples/good-plugin/` passes; `examples/bad-plugin/` fails on every planted problem | `scripts/test_wporg.py` |
| Self-test | 33 offline tests: fixtures, bash / Python parity, routing, provenance, numbers | `python scripts/test_wporg.py` |
| Evals | 13 questions; with the skill 13/13, without it 0/13 | [evals/RESULTS.md](evals/RESULTS.md) |
| Numbers in docs | Every number in `SKILL.md` and both READMEs matches the data | `python scripts/check_numbers.py` |

## Limits

| Limit | Details |
|---|---|
| Not the real gate | Preflight [7]-[10] are grep heuristics; Plugin Check on a WordPress site and the human reviewer decide |
| Plugin Check version | Data is from Plugin Check 2.2.0; re-extract after a new release |
| Inferred rules | Rows marked 推論 (inferred) or 站內風格 (house style) are not wp.org requirements and are labelled so |
| `build` | Needs a git repo and bash; uncommitted changes are not packed |
| Open questions | 6 rows in [data/pending.csv](data/pending.csv) |

## Repo layout

```
SKILL.md          what the assistant loads: sources, routing, tasks, verify
data/             rules, Plugin Check checks / codes, scan errors, zh terms, pending
references/       15 pages: scan, review categories, prefixes, enqueue, policy, AI / MCP
scripts/          wporg.py (entry point), build-zip.sh, preflight, self-test
tools/            Plugin Check / WPCS extractors (maintainer)
examples/         good and bad fixture plugins
evals/            graded questions and results
docs/             the long guide
.claude-plugin/   plugin and marketplace manifests
```

## License & author

MIT License. Made by Moksa ([moksaweb.com](https://moksaweb.com)). Issues: [GitHub](https://github.com/Moksa1123/wporg-plugin-submit/issues).
