<h1 align="center">WP.org Plugin Submit</h1>

<h3 align="center">WordPress.org 外掛上架送審工具</h3>

<p align="center">
  <strong>乾淨 zip 打包 · 上傳前預檢 · 附出處的審核規則</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/python-3.9%2B-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python 3.9+">
  <img src="https://img.shields.io/badge/bash-git%20%2B%20tar%20%2B%20zip-4EAA25?style=flat-square&logo=gnubash&logoColor=white" alt="bash, git, tar, zip">
  <img src="https://img.shields.io/badge/format-Agent%20Skill-blue?style=flat-square" alt="Agent Skill">
</p>

<p align="center">
  <img src="https://img.shields.io/badge/review%20rules-70-success?style=flat-square" alt="70 條審核規則">
  <img src="https://img.shields.io/badge/Plugin%20Check%20codes-111-success?style=flat-square" alt="111 個 Plugin Check 代碼">
  <img src="https://img.shields.io/badge/preflight%20checks-10-blueviolet?style=flat-square" alt="10 項預檢">
  <img src="https://img.shields.io/badge/self--tests-33-blueviolet?style=flat-square" alt="33 項自我測試">
  <a href="https://github.com/Moksa1123/wporg-plugin-submit"><img src="https://img.shields.io/github/stars/Moksa1123/wporg-plugin-submit?style=flat-square&logo=github&logoColor=white&color=181717" alt="GitHub stars"></a>
</p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-green?style=flat-square" alt="MIT"></a>
</p>

<p align="center"><a href="README.md">English</a> · <strong>正體中文</strong></p>

> 這是非官方的社群專案，不是 WordPress.org、WordPress 外掛審核團隊或 WordPress 基金會（WordPress Foundation）製作或背書，也和他們沒有關係。WordPress 是 WordPress Foundation 的商標。

## 功能

讓 WordPress 外掛一次通過 wordpress.org 的自動掃描和人工審核，不用來回重傳五次。規則來自 Plugin Check 原始碼和外掛開發手冊（Plugin Handbook），不靠記憶。

| 項目 | 內容 |
|---|---|
| 審核規則 | 70 條自動掃描與審核團隊規則（前綴、nonce、sanitize／escape、enqueue、readme、政策、AI／MCP），每條附出處、連結和可信度 |
| Plugin Check 資料 | 從 Plugin Check 2.2.0 讀出 36 項檢查、111 個結果代碼，另有 58 個掃描／PHPCS 代碼對應修法 |
| 乾淨 zip | `build` 打包 git HEAD，拿掉開發檔和所有點開頭的檔，vendor 用 `--no-dev`，zip 根目錄就是 slug |
| 預檢 | 上傳前對 zip 或資料夾跑 10 項檢查；有任何 FAIL 就回 exit 1 |
| 審核信 | 15 份參考文件：每類退件的修法和回信段落，以及避免下一輪再被退同一類的全專案掃法 |
| 查詢 | 中文或英文提問都從 `data/` 回答，每筆附出處 |

### 查規則

```bash
python scripts/wporg.py lookup hidden_files
# [errors] hidden_files
#     fix: Strip all dotfiles from the zip; remove .gitkeep from git
#     trust: 官方原始碼 | source: Plugin Check file_type check; plugin-check 2.2.0 @ c563e26
```

### 打包與預檢

```bash
python scripts/wporg.py build                          # 在外掛的 git 根目錄執行
python scripts/wporg.py preflight my-plugin-1.4.0.zip  # PREFLIGHT PASS，exit 0
```

### 能解決的退件

| 退件原因 | 本 skill 的處理 |
|---|---|
| 上傳掃描：hidden files、`.git`、`node_modules` | `build` 會拿掉；預檢 [1]-[3] 抓漏網的 |
| 「函式／類別名稱太通用」、前綴太短 | 前綴規則取自 WPCS sniff；預檢 [7] |
| nonce／權限／sanitize／escape 問題 | `references/review-categories.md` 的修法＋回信；每類都有全專案掃描指令 |
| 直接印 `<script>`／從 CDN 載入 | `references/enqueue.md`；預檢 [8] |
| Stable tag 和 Version 不同、Requires 標頭不一致 | 預檢 [4]-[5] |
| 下一輪又被退同一類 | 「信裡的例子只是抽樣」：整個專案 grep 一遍（`references/real-review-lessons.md`） |

## 適用情境

| 適用 | 不適用（改用） |
|---|---|
| 把外掛打包送上 wordpress.org，第一次送審或更新版本 | 一般外掛架構、hook、Settings API → `wp-plugin-development` |
| 回覆審核團隊的信或自動掃描的退件 | REST 端點設計 → `wp-rest-api`；WooCommerce 程式 → `woocommerce` |
| 同步外掛標頭、常數和 readme 的版本號 | 用 Pressship 跑 SVN 發版 → `wordpress-plugin-publish` |
| 用安全規則檢查私有外掛 | 翻譯外掛 → `tw-translate` |

## 安裝

| 需求 | 用途 |
|---|---|
| Python 3.9+ | `wporg.py` 和預檢（只用標準函式庫） |
| bash、git、tar、zip 或 PowerShell | `build`（Windows 用 Git Bash） |
| composer（選用） | 外掛需要 `vendor/` 時給 `build` 用 |
| phpcs＋ruleset（選用） | 預檢 [6] |
| Windows、macOS 或 Linux | 全部功能 |

### Step 1：選一種安裝方式

Claude plugin（Claude Code；上架 Claude 目錄後也可從目錄加入）：

```
/plugin marketplace add Moksa1123/wporg-plugin-submit
/plugin install wporg-plugin-submit@wporg-plugin-submit
```

git clone（Claude Code 個人 skill）：

```bash
git clone https://github.com/Moksa1123/wporg-plugin-submit ~/.claude/skills/wporg-plugin-submit
```

安裝腳本（複製到 `~/.claude/skills/`；可用參數或 `CLAUDE_SKILLS_DIR` 改位置）：

```bash
git clone https://github.com/Moksa1123/wporg-plugin-submit && cd wporg-plugin-submit
bash install.sh          # Windows PowerShell：./install.ps1
```

| 平台 | 資料夾放哪裡 |
|---|---|
| Claude Code（個人） | `~/.claude/skills/wporg-plugin-submit/` |
| Claude Code（單一專案） | `<project>/.claude/skills/wporg-plugin-submit/` |
| Claude.ai／Claude Desktop | 設定 → Capabilities → Skills → 把資料夾壓成 zip 上傳 |
| Claude Agent SDK | agent 的 skills 資料夾 |
| Claude API（Skills） | 用 Skills API 上傳資料夾 |
| 其他工具 | 複製資料夾，讓 `SKILL.md` 位於 `…/skills/wporg-plugin-submit/SKILL.md` |

## 快速開始

### Step 2：預檢一個外掛

```bash
python scripts/wporg.py preflight examples/good-plugin/moksa-demo-notes
```

```
[7] prefixes
  ✓ all 6 global names use 'moksadn'
...
✓ PREFLIGHT PASS — safe to upload
```

### Step 3：直接跟助理說

| 你說 | 會發生什麼 |
|---|---|
| 「幫我把這個外掛打包送 wordpress.org。」 | 打包 zip、跑預檢，列出 Plugin Check 還要看的項目 |
| 「審核信說我的 nonce 和 escape 不對，信在這裡。」 | 逐點查規則、全專案掃一遍、擬好回信 |
| 「上傳時自動掃描說有 hidden files。」 | 用 Plugin Check 原始碼解釋代碼，重新打包 |

| 指令 | 功能 |
|---|---|
| `wporg.py search "<問題>"` | 找規則、代碼或參考文件段落（中英文皆可） |
| `wporg.py lookup <code>` | 解釋 Plugin Check／PHPCS 代碼或規則 id |
| `wporg.py build [--dir --slug --out --vendor]` | 打包乾淨 zip |
| `wporg.py preflight <dir-or-zip>` | 上傳前檢查；exit 0 為通過 |
| `wporg.py stats`／`pending` | 各資料筆數與 Plugin Check 版本／待查問題 |

完整輸出、所有選項、檢查清單和審核信處理流程：[docs/guide.md](docs/guide.md)。

## 觸發詞

English: submit a plugin to wordpress.org, plugin review email, automated scan rejected, hidden files, prefix too short, nonce, enqueue, sanitize / escape, readme.txt, Stable tag, Plugin Check, build the plugin zip.

中文：上架 wordpress.org、送審外掛、外掛被退件、審核信、自動掃描沒過、hidden files、前綴太短、nonce、enqueue、sanitize／escape、readme.txt、Stable tag、Plugin Check、打包 zip。

## 會執行與連線的內容

不會自己執行：沒有 hook、沒有 MCP 伺服器、沒有背景程式。只有 Claude 照 `SKILL.md` 操作、而且你同意指令時，腳本才會跑。

| 工具 | 讀取 | 寫入 | 執行／連線 |
|---|---|---|---|
| `wporg.py search`、`lookup`、`stats`、`pending` | 本資料夾的檔案 | 不寫 | 無 |
| `wporg.py build`（`scripts/build-zip.sh`） | 你外掛的 git HEAD | 目前資料夾或 `--out` 裡的 `<slug>-<version>.zip`；暫存資料夾，用完刪除 | `git`、`tar`、`zip` 或 PowerShell；只有外掛需要 `vendor/` 又沒給 `--vendor` 時才跑 `composer install --no-dev`（composer 會從 Packagist 下載） |
| `wporg.py preflight`（`scripts/preflight.py`、`.sh`） | 你指定的 zip 或資料夾 | 檢查 zip 時建一個暫存資料夾，用完刪除 | 只有裝了 `phpcs` 且外掛有 ruleset 時才跑 `phpcs`；不連網 |
| `install.sh`、`install.ps1` | 本資料夾 | 複製到 `~/.claude/skills/` 或你指定的資料夾 | 無 |
| `scripts/test_wporg.py`、`check_numbers.py`、`evals/grade.py` | 本資料夾的檔案 | 不寫（`grade.py --write` 會更新 `evals/RESULTS.md`） | 無 |
| `tools/extract_pcp.py`、`tools/verify_codes.py`（維護用） | 你自己 clone 的 Plugin Check／WPCS | `data/pcp-*.csv` | 對那些 clone 跑 `git`；不連網 |

它不會跑 Plugin Check、`svn` 或上傳：這些由你自己做（在測試站跑 Plugin Check、到 wordpress.org 上傳）。不需要任何金鑰或密碼，安裝時不下載任何東西，也不會把資料傳給作者或其他人。

## 驗證方式

| 檢查 | 結果 | 證據 |
|---|---|---|
| Plugin Check 資料 | 從 Plugin Check 2.2.0 原始碼讀出；PHPCS 代碼對照 WordPress-Coding-Standards 核對 | `data/pcp-checks.csv`、`data/pcp-codes.csv`、`tools/verify_codes.py` |
| 手冊規則 | Plugin Handbook、Detailed Plugin Guidelines、Common issues，2026-11-15 讀過；每筆都有 `source`、`doc_url`、`trust`、`checked_on` | `data/rules.csv` |
| 預檢 | `examples/good-plugin/` 通過；`examples/bad-plugin/` 每個埋好的問題都抓到 | `scripts/test_wporg.py` |
| 自我測試 | 33 項離線測試：範例外掛、bash／Python 結果一致、查詢路由、出處、數字 | `python scripts/test_wporg.py` |
| Evals | 13 題；有 skill 13/13，沒有 skill 0/13 | [evals/RESULTS.md](evals/RESULTS.md) |
| 文件數字 | `SKILL.md` 和兩份 README 的數字都和資料一致 | `python scripts/check_numbers.py` |

## 限制

| 限制 | 說明 |
|---|---|
| 不是真正的關卡 | 預檢 [7]-[10] 是 grep 推估；真正決定的是 WordPress 站上的 Plugin Check 和審核人員 |
| Plugin Check 版本 | 資料來自 Plugin Check 2.2.0；新版釋出後要重新讀取 |
| 推論規則 | 標 推論 或 站內風格 的不是 wp.org 的要求，都有標明 |
| `build` | 需要 git repo 和 bash；沒 commit 的修改不會打包進去 |
| 待查問題 | [data/pending.csv](data/pending.csv) 共 6 筆 |

## 目錄結構

```
SKILL.md          助理載入的主檔：出處、路由、工作流程、驗證
data/             規則、Plugin Check 檢查／代碼、掃描錯誤、中文詞、待查
references/       15 份：掃描、退件類別、前綴、enqueue、政策、AI／MCP
scripts/          wporg.py（入口）、build-zip.sh、預檢、自我測試
tools/            Plugin Check／WPCS 讀取工具（維護用）
examples/         好與壞的範例外掛
evals/            計分題與結果
docs/             完整說明
.claude-plugin/   plugin 與 marketplace 設定
```

## 授權與作者

MIT 授權。作者 Moksa（[moksaweb.com](https://moksaweb.com)）。問題回報：[GitHub](https://github.com/Moksa1123/wporg-plugin-submit/issues)。
