---
name: llm-wiki-maintenance
description: 管理跨專案個人知識庫（預設 LLM_WIKI/，含 raw/、sources/、topics/、index.md、log.md）。支援初始化骨架（init）、匯入新來源並交叉整合主題（ingest）、溯源查詢（query）與健康檢查（lint），並透過確定性腳本實測 SHA-256、相對連結與章節錨點。當使用者要求建立 LLM Wiki、執行 raw ingest、更新 sources/topics、查詢或驗證知識庫完整性時使用。
---

# LLM Wiki Maintenance

以可追溯（Traceable）且可驗證（Verifiable）的方式維護專案專屬的 `LLM_WIKI/` 知識庫（亦支援使用者指定的其他知識庫目錄）。

## 必讀參考與工具

- 結構與欄位規範：[schema.md](references/schema.md)
- 標準文件範本：[templates.md](references/templates.md)
- 確定性檢查腳本：[wiki_verify.py](scripts/wiki_verify.py)

執行指令時，請從本 Skill 所在目錄呼叫 `scripts/wiki_verify.py`，並將目標專案的知識庫路徑（預設 `LLM_WIKI`）作為參數傳入。

## 知識庫位置解析

1. 若使用者明確指定目錄，使用該目錄。
2. 否則優先偵測當前工作區根目錄既有之 `LLM_WIKI/`（或若處於 `cdfq-skill-kit` 且使用者要求操作其內建知識庫，依指示指定目標目錄）。
3. 若工作區尚未建立知識庫，詢問確認後執行 `init` 建立標準骨架。

## 核心操作模式

### 1. `init` — 初始化知識庫骨架
當新專案要建立 `LLM_WIKI/` 時：
```bash
python3 <skill-dir>/scripts/wiki_verify.py init LLM_WIKI
```
不會覆蓋既有檔案；建立 `raw/`、`sources/`、`topics/`、`index.md`、`log.md`，並可於 `log.md` 附加一筆初始化紀錄。

### 2. `ingest` — 匯入新資料與交叉整合
當使用者表示 `raw/` 有新資料（含由 `$pdf-to-wiki` 產出放入 `raw/` 的 `.md` 草稿、規格筆記、Datasheet 等）要求執行 `ingest` 時：

1. **掃描差異與指紋**：先執行確定性掃描取得真實 SHA-256 與異動狀態：
   ```bash
   python3 <skill-dir>/scripts/wiki_verify.py scan <kb-dir>
   ```
   - 若 `raw/` 內出現未切分的**大型 PDF（> 30 頁，標示 `[LARGE_PDF]`）**，不可直接硬抽；應先說明風險並在回覆文字中明確列出選項供選擇（不留空白提問）：
     - **選項 A（推薦）**：先使用 **`$extract-spec` + `$pdf-to-wiki`** 拆章並轉為 `.md` 放入 `raw/` 後再 `ingest`。
     - **選項 B**：本輪先略過該大型 PDF，只 `ingest` 其餘正常的 `NEW`/`MODIFIED` 來源。
     - **選項 C**：依使用者明確指定的小頁碼範圍直接摘要（須標明為摘要且非完整規格）。
   - 只針對狀態為 `NEW` 或 `MODIFIED`（SHA-256 變更）的來源執行匯入（或使用者點名的特定來源）。
2. **讀取原料並校核原文**：
   - 完整閱讀目標 `raw/` 來源內容，保留關鍵結論、數值、單位、條件、圖表編號與頁碼出處。
   - **禁止修改 `raw/` 內既有檔案**，以確保來源指紋可追溯。
3. **產出或更新 `sources/<slug>.md`**：
   - 依 [templates.md](references/templates.md) 與 [schema.md](references/schema.md) 撰寫摘要，並填入 `scan` 取得的真實 `source_raw` 與 `source_sha256`（嚴禁自行編造雜湊值）。
   - 若為 `MODIFIED` 重新匯入，保留或明確更新修訂說明與待確認項目。
4. **整合或更新 `topics/*.md`**：
   - 將新知識整合進對應主題頁（例如系統狀態機、暫存器規範、領域縮寫表 `topics/acronyms.md`），建立 `topics/` 與 `sources/` 之間的雙向相對連結。
   - 若新舊來源存在版本差異或敘述衝突，並陳兩者來源與頁碼，不私下抹平。
5. **更新 `index.md` 與附加 `log.md`**：
   - 更新 `index.md` 的主題表與來源表，確保每個 `sources/` 與 `topics/` 頁面都可從 `index.md` 連到。
   - 執行第 6 步驗證後，於 `log.md` 尾端追加本次 `ingest` 紀錄（只增不改）。
6. **執行確定性驗證（必做）**：
   ```bash
   python3 <skill-dir>/scripts/wiki_verify.py verify <kb-dir>
   ```
   檢查所有 SHA-256、相對連結與 `#heading-anchor`；如有錯誤立即修正並重跑至通過，最後僅回報工具實際輸出的數量。

### 3. `query` — 知識查詢與沉澱
當使用者查詢領域知識或實作規則時：
1. 先閱讀 `index.md` 定位相關 `topics/` 與 `sources/` 頁面（必要時再回查 `raw/` 核對原始頁碼）。
2. 回答必須附上來源檔案連結與原文頁碼／章節；若知識庫中查無根據，明確告知缺口不編造。
3. 若本次問答產生高價值的跨來源整理或架構比較，可建議（或依指示）將結果沉澱成新的 `topics/<topic>.md`，更新 `index.md`、`log.md` 並執行 `verify`。

### 4. `lint` — 知識庫健康檢查與驗證
當使用者要求檢查知識庫品質或完整性時：
1. 執行確定性驗證：
   ```bash
   python3 <skill-dir>/scripts/wiki_verify.py verify <kb-dir> --strict
   ```
2. 檢查並回報：
   - 斷裂的相對連結（`BROKEN_LINK`）與無效章節錨點（`BROKEN_ANCHOR`）。
   - SHA-256 不符（`STALE_SHA256`）、缺漏原始檔（`MISSING_RAW`）、未匯入的 `raw/`（`new`）或缺少 frontmatter 的 `sources/`（`NO_META`）。
   - 未收錄於 `index.md` 的孤兒頁面（`UNINDEXED`）。
   - 人工／語意檢查：跨頁重複或矛盾的技術結論、尚未關閉的「待確認事項」、以及應建立而未建的 `topics/` 交叉連結。
3. 若發現問題，依使用者指示修補後再重跑 `verify` 確認通過，並於 `log.md` 補記本次 `lint` 結果。

## 不可違反的原則

- 嚴禁竄改 `raw/` 既有原料，嚴禁在 `sources/` 手寫猜測 `source_sha256`。
- 嚴禁在未實際執行 `wiki_verify.py` 的情況下宣稱「已驗證 N 個連結／錨點／SHA-256」。
- 區分來源明示事實、編輯整合推論與待確認事項；無法由來源證實的細節不得自行補完。
