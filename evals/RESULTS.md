# evals 結果

最新的在最上面。題目與評分標準見 `cases.json`，評分程式 `grade.py`。

## 2026-11-15 第 2 輪（現行題組）

- 第 1 輪有 5 題沒 skill 也答對，已標 `retired` 換成 5 題新題（根目錄 md、.sh 檔、中文簡短說明、block apiVersion、五星評價）；本輪答案＝第 1 輪留下的 10 題＋新 5 題（`r2-merged-*`）。
- 新題中 `root-md-allowlist`、`sh-file-code` 沒 skill 也答對，本輪後標 `retired`；現行計分題 13 題。
- 全部題目答案都來自 Plugin Check 2.2.0 原始碼（c563e26，2026-11-13）。


| 項目 | 有 skill | 沒有 skill |
|---|---|---|
| 計分題答對率（13 題） | **13/13（100.0%）** | 0/13（0.0%） |
| 全部題目（15 題） | 15/15 | 2/15 |
| 模型 | claude-opus-5-5 | claude-opus-5-5 |
| 作答方式 | subagent 讀 SKILL.md、用 wporg.py search/lookup 查；第 1 輪 10 題＋第 2 輪 5 題新題合併 | subagent 不用任何工具，憑記憶作答；第 1 輪 10 題＋第 2 輪 5 題新題合併 |
| 答案檔 | `evals/runs/2026-11-15-r2-merged-with-skill.json` | `evals/runs/2026-11-15-r2-merged-without-skill.json` |

| 題目 | 可信度 | 有 skill | 沒有 skill | 備註 |
|---|---|---|---|---|
| `pcp-hidden-vendor` | 官方原始碼 | ✅ | ❌ |  |
| `pcp-check-count` | 官方原始碼 | ✅ | ❌ |  |
| `eval-sniff` | 官方原始碼 | ✅ | ❌ |  |
| `ai-provider-check` | 官方原始碼 | ✅ | ❌ |  |
| `root-claude-md` | 官方原始碼 | ✅ | ❌ |  |
| `ai-dirs-list` | 官方原始碼 | ✅ | ❌ |  |
| `trademark-severity` | 官方原始碼 | ✅ | ❌ |  |
| `uninstall-code` | 官方原始碼 | ✅ | ❌ |  |
| `tested-minor-code` | 官方原始碼 | ✅ | ❌ |  |
| `requires-plugins-offsite` | 官方原始碼 | ✅ | ❌ |  |
| `root-md-allowlist` | 官方原始碼 | ✅ | ✅ | 沒 skill 也對：不計分，要換題 |
| `sh-file-code` | 官方原始碼 | ✅ | ✅ | 沒 skill 也對：不計分，要換題 |
| `zh-short-desc-code` | 官方原始碼 | ✅ | ❌ |  |
| `block-api-code` | 官方原始碼 | ✅ | ❌ |  |
| `five-star-code` | 官方原始碼 | ✅ | ❌ |  |

## 2026-11-15 第 1 輪（15 題，其中 5 題無鑑別度）

| 項目 | 有 skill | 沒有 skill |
|---|---|---|
| 計分題答對率（10 題） | **10/10（100.0%）** | 0/10（0.0%） |
| 全部題目（15 題） | 15/15 | 5/15 |
| 模型 | claude-opus-5-5 | claude-opus-5-5 |
| 作答方式 | subagent 讀 SKILL.md、用 wporg.py search/lookup 查 | subagent 不用任何工具，憑記憶作答 |
| 答案檔 | `evals/runs/2026-11-15-with-skill.json` | `evals/runs/2026-11-15-without-skill.json` |

| 題目 | 可信度 | 有 skill | 沒有 skill | 備註 |
|---|---|---|---|---|
| `pcp-hidden-vendor` | 官方原始碼 | ✅ | ❌ |  |
| `pcp-gitignore-warning` | 官方原始碼 | ✅ | ✅ | 沒 skill 也對：不計分，要換題 |
| `pcp-check-count` | 官方原始碼 | ✅ | ❌ |  |
| `readme-requires-php-code` | 官方原始碼 | ✅ | ✅ | 沒 skill 也對：不計分，要換題 |
| `eval-sniff` | 官方原始碼 | ✅ | ❌ |  |
| `forbidden-str-rot13` | 官方原始碼 | ✅ | ✅ | 沒 skill 也對：不計分，要換題 |
| `ai-provider-check` | 官方原始碼 | ✅ | ❌ |  |
| `abspath-code` | 官方原始碼 | ✅ | ✅ | 沒 skill 也對：不計分，要換題 |
| `root-claude-md` | 官方原始碼 | ✅ | ❌ |  |
| `ai-dirs-list` | 官方原始碼 | ✅ | ❌ |  |
| `trademark-severity` | 官方原始碼 | ✅ | ❌ |  |
| `nonce-ruleset-type` | 官方原始碼 | ✅ | ✅ | 沒 skill 也對：不計分，要換題 |
| `uninstall-code` | 官方原始碼 | ✅ | ❌ |  |
| `tested-minor-code` | 官方原始碼 | ✅ | ❌ |  |
| `requires-plugins-offsite` | 官方原始碼 | ✅ | ❌ |  |

