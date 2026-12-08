---
name: extract-spec
description: 自動化技術規格書（Spec PDF）的目錄盤點、章節切分、單章精煉萃取與 LLM Wiki 總覽彙整。當使用者提供大型技術規格 PDF（如 OCPP、ISO 15118、OIF CMIS 等），要求分析目錄、切成單章 PDF 或萃取建立繁體中文 LLM Wiki 時使用。
---

# Extract Spec

在具備檔案與終端機工具的環境中，自動化完成大型技術規格書的「盤點目錄 → 寫入切分清單 → 切出單章小 PDF → 萃取 Markdown 草稿 → 彙整領域總覽」工作流，免去人工複製貼上 `plan.txt` 與手動下切分指令。

## 單一真實來源

本 Skill 協調既有工具與 Prompt，不重複抄寫詳細規則：

- 切分腳本：[split_spec_pdf.py](../llm-wiki/tools/split_spec_pdf.py)
- Step 1 拆章規劃規範：[spec-index-plan.md](../llm-wiki/prompts/spec-index-plan.md)
- Step 2 單章萃取規範：[spec-chapter-extract.md](../llm-wiki/prompts/spec-chapter-extract.md)
- Step 3 總覽索引規範：[spec-wiki-index.md](../llm-wiki/prompts/spec-wiki-index.md)

## 自動化工作流程

### 1. 盤點 PDF 頁數與目錄
1. 執行：
   ```bash
   python3 llm-wiki/tools/split_spec_pdf.py inspect <pdf-path> --toc-pages 20
   ```
2. 確認總頁數與目錄起訖頁；若內嵌書籤未啟用且目錄超過第 20 頁，使用 `pdftotext -layout` 補讀後續目錄頁與正文首頁，精確核對 PDF 頁碼與印刷頁碼偏移量。
3. 嚴禁猜測頁碼；若部分頁碼缺漏須明確指出。

### 2. 產出拆章規劃並直接寫入 `.tmp/`
1. 依 [spec-index-plan.md](../llm-wiki/prompts/spec-index-plan.md) 將整份規格拆分為 **15～30 頁**左右的單元，標註 `P0`/`P1`/`P2` 優先級與「圖表密集」風險警告。
2. **直接將切分清單寫入 `.tmp/<pdf-stem>-plan.txt`**（或使用者指定的 `.tmp/plan.txt`），格式為每行 `<slug>:<start>-<end>`。
3. 執行 `--dry-run` 驗證所有範圍皆在總頁數內且無重複檔名：
   ```bash
   python3 llm-wiki/tools/split_spec_pdf.py split <pdf-path> --manifest .tmp/<pdf-stem>-plan.txt --dry-run
   ```

### 3. 切分單章小 PDF
1. 若使用者已指示直接切分（或確認規劃清單後），執行：
   ```bash
   python3 llm-wiki/tools/split_spec_pdf.py split <pdf-path> --manifest .tmp/<pdf-stem>-plan.txt
   ```
   預設會輸出至 `.tmp/<pdf-stem>/`（`.tmp/` 已列於 `.gitignore`）。
2. 若原始大型 PDF 放在工作區根目錄且尚未被 Git 忽略，主動提醒使用者將其移入 `.tmp/` 或不要提交。

### 4. 逐單元萃取與建立領域 Wiki
1. 使用者確認要由本機 AI 直接萃取時，可交由 **`$pdf-to-wiki`**（嚴格依 [spec-chapter-extract.md](../llm-wiki/prompts/spec-chapter-extract.md)）逐單元轉換已切好的單章 PDF，寫入 `llm-wiki/domains/<領域>/`。
2. **表格與圖表保護**：若目標單元包含大量暫存器表、bitfield、時序圖或狀態機圖，不可只依賴純文字 `pdftotext` 推估欄位；應優先以支援視覺／PDF 檢視的工具直讀小 PDF 頁面，若遇到無法辨識的欄位須於「編輯推論與待確認事項」明確標註頁碼待查。
3. 若該領域尚未建立詞彙表，同步抽出本章縮寫建立或更新 `llm-wiki/domains/<領域>/acronyms.md`（標註「初版／待人工確認」），以便 `$code-style` 與 `$logging-style` 連動查詢。

### 5. 彙整領域總覽索引
當多個核心章節草稿完成人工審閱後，僅根據該批定稿 `.md` 檔案依 [spec-wiki-index.md](../llm-wiki/prompts/spec-wiki-index.md) 產出 `llm-wiki/domains/<領域>/index.md`。

## 不可違反的原則

- 任何中繼清單（`plan.txt`）與切出的單章 PDF 一律放在 `.tmp/`，不污染版控。
- 不得擅自修改、簡化或猜測規格書裡的數值、單位、Bit/Byte 位址與適用條件；讀不清或未驗證項目必須明確標為「待確認」。
- 若使用者僅要求切分 PDF 以便自行丟入 NotebookLM，切分完成並回報路徑即可，不擅自多做大量正文萃取。
