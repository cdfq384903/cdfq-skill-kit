# cdfq-skill-kit

個人開發環境遷移用的 AI Skill、規範參考與 LLM Wiki 知識庫套件。集中管理跨專案通用的工程規範、領域知識筆記與常用 Prompt，方便在切換開發機器或整合不同 AI Coding Agent 時快速同步。

## 目錄結構

```text
cdfq-skill-kit/
├── analyze-code/                 # Skill：嵌入式／系統級專案唯讀架構與品質分析
├── code-style/                   # Skill：跨語言與 C/C++ 程式碼風格、命名、安全與審查標準
├── logging-style/                # Skill：跨語言結構化 Logging 規範與敏感資訊遮罩
└── llm-wiki/                     # 領域知識庫與規格萃取 Prompt
    ├── prompts/
    │   └── spec-chapter-extract.md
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
| [logging-style](logging-style/SKILL.md) | 新增、修改或審查應用程式 Log | 跨語言 `[context] Message.` 結構、6 級 Log Level 語意、One Boundary One Log、Exception context 與密碼遮罩規範。 |

### LLM Wiki

- **Prompts**：[spec-chapter-extract.md](llm-wiki/prompts/spec-chapter-extract.md) 用於 NotebookLM 或 GPT 從技術規格書 PDF 萃取指定章節為可驗證的繁體中文 Markdown 草稿。
- **Domains**：依產業或協定領域分類存放縮寫詞彙表與系統邊界筆記（例如 [ev-charging](llm-wiki/domains/ev-charging/acronyms.md)）。
- **開發連動原則**：使用 `code-style` 或 `logging-style` 進行開發時，應先查詢 `llm-wiki/domains/` 內對應領域定義；若該領域尚無記錄，先建立標註「初版／待人工確認」的初版文件再撰寫程式。

## 換機遷移與使用方式

將本倉庫 clone 至新機器後，可依使用的工具將需要的 Skill 目錄連結或複製到對應全域／專案 skills 目錄，例如：

```bash
# 範例：以 symlink 掛載到全域 skills 目錄（請依實際工具路徑調整）
ln -s /path/to/cdfq-skill-kit/analyze-code  ~/.gemini/antigravity/skills/analyze-code
ln -s /path/to/cdfq-skill-kit/code-style    ~/.gemini/antigravity/skills/code-style
ln -s /path/to/cdfq-skill-kit/logging-style ~/.gemini/antigravity/skills/logging-style
```

更新倉庫內容時只需 `git pull`，透過 symlink 掛載的 Skill 即會自動同步。

## License

見 [LICENSE](LICENSE)。
