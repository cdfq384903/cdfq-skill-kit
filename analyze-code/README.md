# analyze-code

針對嵌入式與系統級專案（主要支援 C/C++，涵蓋 Python、C#、Java 邊界）進行**唯讀架構分析、現有介面評估與維護導航**，產出含系統目標、**分層式軟體模組架構圖＋模組依賴與資料流／時序圖**、建置與操作方式、輕量 SBOM 元件清冊、現有介面評估（保留／封裝／重設計）、「要改 XXX 去哪裡」修改對照表與檔案行號證據的分析報告。

## 適用與不適用情境

- **適用**：快速看懂新接手或複雜專案的系統目標、架構圖與資料流、建置／燒錄／測試操作方式、外部相依與輕量 SBOM 清冊、**評估既有對外介面是否適合日後開發擴充**、掌握關鍵參數與常見異動入口、檢視中斷／ISR 與硬體約束觀察，以及規劃低成本模組化重構方向。
- **不適用**：直接實作改 code 或一般除錯修復。本 Skill 嚴格遵守唯讀界線，預設只在對話中輸出 Markdown 報告，不會修改專案檔案或產生建置產物（僅在使用者明確指定路徑要求存檔時才寫出報告 `.md`）。

## 目錄與檔案

- [SKILL.md](SKILL.md)：定義唯讀界線、雙模式切換（全專案導覽 vs 局部深挖）、Mermaid 相容規範與建議原則。
- [analysis-checklist.md](references/analysis-checklist.md)：專案定位、建置／SBOM 與修改導航、C/C++ 模組化與效能檢查清單。
- [report-template.md](references/report-template.md)：
  - **模式 A（全專案導覽，預設）**：6 段式總覽報告（專案目標、分層軟體模組架構圖＋模組依賴與資料流／時序圖、建置／輕量 SBOM／修改導航、關鍵觀察、風險清單、精簡微調與路線圖）。
  - **模式 B（局部深挖與重構規劃）**：4 段式聚焦報告（模組邊界與圖示、現況機制拆解、模組風險、純 C 重構設計藍圖與分步遷移）。
- [openai.yaml](agents/openai.yaml)：UI 顯示名稱與預設提示詞。

## 怎麼用

依使用的 AI 工具以 `/analyze-code`（Antigravity / Claude Code / Cursor）、`$analyze-code`（Codex）或直接點名觸發：

```text
用 /analyze-code 唯讀分析這個專案的架構、關鍵參數與重要工程觀察。
```

```text
用 /analyze-code 專注分析 CmisMemory.c/.h 與 I3cTargetApp.c 的協議狀態機，規劃純 C 重構藍圖。
```

```text
用 /analyze-code 分析這個專案並將報告存成 docs/architecture-report.md
```

> 若希望 AI 在分析後順便修復問題，須另外明確授權修改範圍；分析階段本身不會改動任何檔案。

## 與其他 Skill 連動

- 先透過 **`/analyze-code`**（Codex 為 `$analyze-code`）盤點系統架構、修改入口與風險點，決定微調方向後，再搭配 **`/code-style`**、**`/logging-style`** 與 **`/karpathy-guidelines`** 進行最小必要修改。
