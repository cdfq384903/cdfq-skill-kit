# cdfq-skill-kit

個人開發環境遷移用的 AI Skill、規範參考與 LLM Wiki 知識庫套件。集中管理跨專案通用的工程規範、領域知識筆記與常用 Prompt，方便在切換開發機器或整合不同 AI Coding Agent 時快速同步。

## 目錄結構

```text
cdfq-skill-kit/
├── analyze-code/                 # Skill：嵌入式／系統級專案唯讀架構與品質分析
├── code-style/                   # Skill：跨語言與 C/C++ 程式碼風格、命名、安全與審查標準
├── extract-spec/                 # Skill：自動化大型 Spec PDF 拆章規劃、切分與 Wiki 萃取
├── llm-wiki-maintenance/         # Skill：管理專案 LLM_WIKI（init / ingest / query / lint / 驗證）
├── logging-style/                # Skill：跨語言結構化 Logging 規範與敏感資訊遮罩
├── pdf-to-wiki/                  # Skill：單章／小型 Spec PDF 轉 LLM Wiki Markdown（含過大防呆）
└── llm-wiki/                     # 領域知識庫、規格萃取 Prompt 與切分工具
    ├── prompts/
    │   ├── spec-index-plan.md        # Step 1：大型 Spec 拆解規劃（15-30 頁/單元）
    │   ├── spec-chapter-extract.md   # Step 2：單章節精煉萃取草稿
    │   └── spec-wiki-index.md        # Step 3：多章草稿彙整為領域總覽索引
    ├── tools/
    │   └── split_spec_pdf.py         # 依頁碼清單或固定頁數切分大型 Spec PDF
    └── domains/
        └── ev-charging/          # EV 充電／OCPP 領域詞彙與邊界筆記
            ├── acronyms.md
            └── ocpp-boundary-notes.md
```

## 元件說明

### Skills

| Skill | 適用情境 | 說明 |
|---|---|---|
| [analyze-code](analyze-code/SKILL.md) | 架構健檢、模組化與效能分析 | 唯讀靜態分析（以 C/C++ 為主，含 Python / C# / Java 邊界），產出附證據的重構建議報告。 |
| [code-style](code-style/SKILL.md) | 撰寫、重構、遷移或審查程式碼 | 含跨語言工程原則（[core-principles.md](code-style/references/core-principles.md)、[acronym-rules.md](code-style/references/acronym-rules.md)）及完整 C/C++ 規範（[cpp-coding-style.md](code-style/references/cpp-coding-style.md)、[cpp-hungarian-notation.md](code-style/references/cpp-hungarian-notation.md)）。 |
| [extract-spec](extract-spec/SKILL.md) | 處理大型技術規格 PDF | 在 IDE Agent 自動完成目錄盤點、寫入 `.tmp/` 切分清單、切出單章 PDF 與整理 LLM Wiki 草稿。 |
| [llm-wiki-maintenance](llm-wiki-maintenance/SKILL.md) | 管理專案 `LLM_WIKI/` 知識庫 | 初始化 `LLM_WIKI/`（`raw/`、`sources/`、`topics/`、`index.md`、`log.md`），支援 `ingest`、`query`、`lint` 與 Python 實測 SHA-256／相對連結／錨點驗證。 |
| [logging-style](logging-style/SKILL.md) | 新增、修改或審查應用程式 Log | 跨語言 `[context] Message.` 結構、6 級 Log Level 語意、One Boundary One Log、Exception context 與密碼遮罩規範。 |
| [pdf-to-wiki](pdf-to-wiki/SKILL.md) | 將單章或短 PDF 轉為 Wiki | 依 `spec-chapter-extract` 將單一小型 PDF（≤ 30 頁）轉成可查證 Markdown；遇過大 PDF 會先警告並建議改用 `extract-spec` 細分。 |

### LLM Wiki

- **大型 Spec 三階段萃取流程**（避免整份文件一次丟進 NotebookLM / AI 導致 RAG 遺漏或過度壓縮）：
  1. **拆解規劃**：用 [spec-index-plan.md](llm-wiki/prompts/spec-index-plan.md) 先盤點目錄、頁碼偏移與拆章清單（每單元約 15～30 頁）。
  2. **切分 PDF（選配）**：用 [split_spec_pdf.py](llm-wiki/tools/split_spec_pdf.py) 依規劃清單把大 PDF 切成小章節檔（NotebookLM 上傳後每次只勾選單章來源，圖表密集頁建議改以視覺模型直讀）：
     ```bash
     python3 llm-wiki/tools/split_spec_pdf.py inspect spec.pdf --toc-pages 15
     python3 llm-wiki/tools/split_spec_pdf.py split spec.pdf --manifest plan.txt
     ```
  3. **逐章萃取與彙整**：逐單元套用 [spec-chapter-extract.md](llm-wiki/prompts/spec-chapter-extract.md) 產出人工審閱草稿；完成多章後再以 [spec-wiki-index.md](llm-wiki/prompts/spec-wiki-index.md) 彙整成領域總覽索引。
- **Domains**：依產業或協定領域分類存放縮寫詞彙表與系統邊界筆記（例如 [ev-charging](llm-wiki/domains/ev-charging/acronyms.md)）。
- **開發連動原則**：使用 `code-style` 或 `logging-style` 進行開發時，應先查詢 `llm-wiki/domains/` 內對應領域定義；若該領域尚無記錄，先建立標註「初版／待人工確認」的初版文件再撰寫程式。

## 換機遷移與使用方式

將本倉庫 clone 至新機器後，可依使用的工具將需要的 Skill 目錄連結或複製到對應全域／專案 skills 目錄，例如：

```bash
# 範例：以 symlink 掛載到全域 skills 目錄（請依實際工具路徑調整）
ln -s /path/to/cdfq-skill-kit/analyze-code         ~/.gemini/antigravity/skills/analyze-code
ln -s /path/to/cdfq-skill-kit/code-style           ~/.gemini/antigravity/skills/code-style
ln -s /path/to/cdfq-skill-kit/extract-spec         ~/.gemini/antigravity/skills/extract-spec
ln -s /path/to/cdfq-skill-kit/llm-wiki-maintenance ~/.gemini/antigravity/skills/llm-wiki-maintenance
ln -s /path/to/cdfq-skill-kit/logging-style        ~/.gemini/antigravity/skills/logging-style
ln -s /path/to/cdfq-skill-kit/pdf-to-wiki          ~/.gemini/antigravity/skills/pdf-to-wiki
```

更新倉庫內容時只需 `git pull`，透過 symlink 掛載的 Skill 即會自動同步。

## License

見 [LICENSE](LICENSE)。
