# LLM Wiki 結構與資料治理規範

本文件定義個人／專案專屬知識庫（預設目錄為專案根目錄下的 `LLM_WIKI/`，亦可依專案設定指定其他目錄）的結構、中繼資料格式與可追溯性規範。

## 1. 目錄結構

```text
LLM_WIKI/
├── raw/            # 不可變原始輸入（pdf-to-wiki 產出的 .md 草稿、PDF、Datasheet、App Note、既有筆記）
├── sources/        # 單一來源精煉摘要（每份 raw 對應一份可追溯摘要）
├── topics/         # 跨來源主題知識頁（整合多份來源、比較表、狀態機、領域縮寫表）
├── index.md        # 知識庫總目錄與檢索入口
└── log.md          # 只增不改（append-only）的維護與驗證紀錄
```

### 各層職責

- **`raw/`（唯讀原料層）**：
  - 存放所有匯入來源。**AI 不得擅自修改 `raw/` 內已存在的原始內容**（新產出的草稿如來自 `$pdf-to-wiki` 可寫入 `raw/`，既有來源應保持原貌以便 SHA-256 驗證）。
  - 建議依領域或來源建立子資料夾（如 `raw/oif-cmis/`、`raw/datasheets/`），方便大型專案分類管理。
- **`sources/`（來源摘要層）**：
  - 一份 `raw/` 原則上對應一份 `sources/<slug>.md`（或 `sources/<領域>/<slug>.md`）。
  - 記錄該來源的精煉重點、關鍵數值／單位、適用條件、出處頁碼／章節，以及原文查核後的限制。
  - 必須包含 YAML frontmatter 以記錄 `source_raw` 與 `source_sha256`。
- **`topics/`（主題知識層）**：
  - 跨越多份來源整合而成的概念頁、系統架構、狀態機、協定比較或領域詞彙表（例如 `topics/acronyms.md`、`topics/cmis-state-machines.md`）。
  - 當兩份來源對同一概念有版本差異或衝突時，在對應 `topics/` 頁明確並陳來源、版本與頁碼，不自行抹平差異。
- **`index.md`（知識總索引）**：
  - 列出所有已收錄的 `sources/` 與 `topics/` 連結與一句話摘要，作為跨對話檢索的起點。
- **`log.md`（維護日誌）**：
  - 只在檔案尾端（或最新區塊）追加紀錄，不覆蓋歷史紀錄；記下每次 `init`、`ingest`、`query` 沉澱或 `lint` 的時間、輸入來源、異動檔案與驗證結果。

## 2. `sources/*.md` Frontmatter 規範

每份 `sources/` 檔案頂部必須包含以下 YAML frontmatter，供 `wiki_verify.py` 自動核對完整性：

```yaml
---
title: "文件標題"
source_raw: "raw/oif-cmis/04-core-state-machines.md"
source_sha256: "<64-char lowercase hex sha256>"
source_version: "Rev 5.4 / 待確認"
ingested_at: "2026-12-08"
status: "verified" # verified | draft | needs_review
---
```

- `source_raw`：相對於知識庫根目錄（`LLM_WIKI/`）的原始檔案路徑。
- `source_sha256`：匯入當下對該 `raw/` 檔案計算出的真實 SHA-256（由 `wiki_verify.py` 計算與覆核，嚴禁手寫或猜測）。

## 3. 可追溯性與證據紀律

1. **原文對照**：每條重要技術主張、數值、單位、Bit/Byte 位址或狀態轉移條件，必須保留可回到 `sources/` 進而回到 `raw/` 的頁碼／章節錨點。
2. **區分事實與推論**：原文明確敘述、編輯整合推論、以及待人工查證事項必須分開標註；不補寫原來源未記載的規格數值。
3. **不虛報驗證結果**：只有實際執行 `wiki_verify.py` 並觀察到輸出數據後，才能於回覆或 `log.md` 報告通過的連結數、錨點數與 SHA-256 數量。
