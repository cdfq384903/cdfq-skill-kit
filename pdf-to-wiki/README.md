# pdf-to-wiki

將單一或批次已切分的小型技術 PDF（建議單檔 ≤ 30 頁）依 [spec-chapter-extract.md](../llm-wiki/prompts/spec-chapter-extract.md) 轉換為繁體中文 Markdown 草稿，寫入 `LLM_WIKI/raw/` 供後續匯入知識庫。

## 適用與過大防呆機制

- **適用**：透過 `$extract-spec` 切出來的單章 PDF、短 Datasheet、Application Note。
- **過大檔案防呆（必做檢查）**：
  - 開始萃取前會先以 `pdfinfo` 或 `split_spec_pdf.py inspect` 檢查頁數。
  - 若目標 PDF（或清單中任一檔案）**超過 30 頁**，AI 會先**停下來**警告直接硬抽的風險（漏表格與註腳條件、過度濃縮、頁碼錯置與圖表誤讀），並建議先使用 **`$extract-spec`** 細分後再轉換；只有使用者明確確認後才會繼續。

## 目錄與檔案

- [SKILL.md](SKILL.md)：定義單檔與批次模式（Batch Mode）、過大防呆門檻、Context 保護分級與輸出連動流程。
- 遵循的規範（位於 `../llm-wiki/prompts/`）：
  - [spec-chapter-extract.md](../llm-wiki/prompts/spec-chapter-extract.md)
  - [spec-wiki-index.md](../llm-wiki/prompts/spec-wiki-index.md)
- [openai.yaml](agents/openai.yaml)：UI 顯示名稱與預設提示詞。

## 怎麼用

### 單一檔案轉換
```text
用 $pdf-to-wiki 把 .tmp/OIF-CMIS-05.4/04-core-state-machines.pdf 轉成 Markdown 存進 LLM_WIKI/raw/oif-cmis/。
```

### 批次轉換已切好的資料夾（Batch Mode）
```text
用 $pdf-to-wiki 批次轉換 .tmp/OIF-CMIS-05.4/ 裡所有 P0 章節到 LLM_WIKI/raw/oif-cmis/（略過 toc.pdf）。
```

- **1～5 份小 PDF**：在同一對話依序處理並立即寫檔落盤。
- **超過 5 份或總頁數超過 ~120 頁**：會主動建議先轉 `P0`／分批執行，或拆成獨立 context 的子任務各自寫檔，避免單一對話上下文爆滿造成後段降質。

## 與其他 Skill 連動

1. **寫入前連動 `init`**：轉換前若專案尚未建置 `LLM_WIKI/`，會先連動 **`$llm-wiki-maintenance`** 的 `init` 建立完整骨架（`raw/`、`sources/`、`topics/`、`index.md`、`log.md`）。
2. **產出直接落入 `LLM_WIKI/raw/`**：轉換後的 `.md` 直接寫入 `LLM_WIKI/raw/<pdf-slug>/`（標記為待人工審閱）。
3. **完成後接續 `ingest`**：接著呼叫 **`$llm-wiki-maintenance`** 執行 `ingest`，整理進 `sources/`、`topics/`、`index.md`、`log.md` 並驗證 SHA-256 與連結。
