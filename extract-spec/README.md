# extract-spec

自動化大型技術規格書（Spec PDF，例如 OCPP、ISO 15118、OIF CMIS 等數百頁規格文件）的目錄盤點、拆章清單寫入與單章 PDF 切分工作流，免去人工複製貼上 `plan.txt` 與手動下切分指令。

## 適用與不適用情境

- **適用**：剛拿到一份數十頁至上千頁的大型 Spec PDF，需要依照目錄拆成每份 15～30 頁的小 PDF，以便丟進 `$pdf-to-wiki` 或 NotebookLM 逐章萃取。
- **不適用**：已經切好且頁數在 30 頁以內的小 PDF（請直接使用 **`$pdf-to-wiki`**）。

## 目錄與檔案

- [SKILL.md](SKILL.md)：定義 5 步自動化流程（盤點 → 寫入 `.tmp/` 清單 → 切分 PDF → 交由 `$pdf-to-wiki` 萃取 → 彙整總覽）。
- 調用的共⽤工具與規範（位於 `../llm-wiki/`）：
  - [split_spec_pdf.py](../llm-wiki/tools/split_spec_pdf.py)：本地 PDF 檢視與切分 CLI（支援 `pypdf`、`qpdf`、`gs`、`poppler`）。
  - [spec-index-plan.md](../llm-wiki/prompts/spec-index-plan.md)：Step 1 拆章規劃規範。
  - [spec-chapter-extract.md](../llm-wiki/prompts/spec-chapter-extract.md)：Step 2 單章萃取規範。
  - [spec-wiki-index.md](../llm-wiki/prompts/spec-wiki-index.md)：Step 3 總覽索引規範。
- [openai.yaml](agents/openai.yaml)：UI 顯示名稱與預設提示詞。

## 怎麼用

把大型 PDF 放進 `.tmp/`（受 `.gitignore` 忽略），接著在對話中直接呼叫：

```text
用 $extract-spec 幫我盤點 .tmp/OIF-CMIS-05.4.pdf 的目錄，寫入 .tmp/plan.txt 並切出各章小 PDF。
```

```text
用 $extract-spec 先幫我分析 .tmp/spec.pdf 的章節與優先度，我確認後再切檔。
```

## 手動單獨執行切分工具（選用）

```bash
# 檢視總頁數與前 20 頁目錄
python3 llm-wiki/tools/split_spec_pdf.py inspect .tmp/OIF-CMIS-05.4.pdf --toc-pages 20

# 預覽與正式切分（預設輸出到 .tmp/<PDF檔名>/）
python3 llm-wiki/tools/split_spec_pdf.py split .tmp/OIF-CMIS-05.4.pdf --manifest .tmp/plan.txt --dry-run
python3 llm-wiki/tools/split_spec_pdf.py split .tmp/OIF-CMIS-05.4.pdf --manifest .tmp/plan.txt
```

## 與其他 Skill 連動

`extract-spec` 切出的單章小 PDF，可直接交給 **`$pdf-to-wiki`** 轉成 Markdown 存入 `LLM_WIKI/raw/`，再由 **`$llm-wiki-maintenance`** 執行 `ingest` 納入知識庫。
