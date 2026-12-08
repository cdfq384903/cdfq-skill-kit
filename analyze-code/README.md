# analyze-code

針對嵌入式與系統級專案（主要支援 C/C++，涵蓋 Python、C#、Java 邊界）進行**唯讀架構與程式碼品質分析**，產出具檔案行號證據、可執行且兼顧嵌入式資源限制的重構建議報告。

## 適用與不適用情境

- **適用**：架構健檢、模組依賴解耦、中斷／ISR 與執行緒邊界檢視、低成本 C 語言設計模式落地建議（如 opaque context、`static const` 函式指標 `ops`、表格驅動狀態機、ring-buffer 事件佇列）。
- **不適用**：直接實作改 code 或一般除錯修復。本 Skill 嚴格遵守唯讀界線，不會修改專案檔案或產生建置產物。

## 目錄與檔案

- [SKILL.md](SKILL.md)：定義唯讀界線、6 步分析流程、嵌入式建議原則與不可將靜態推論寫成已重現缺陷的要求。
- [analysis-checklist.md](references/analysis-checklist.md)：專案結構與依賴、C/C++ 模組化與效能檢查清單。
- [report-template.md](references/report-template.md)：4 段式標準輸出報告模板（總覽診斷、2–4 項重構建議、依嚴重程度排序風險清單、行動路線圖）。
- [openai.yaml](agents/openai.yaml)：UI 顯示名稱與預設提示詞。

## 怎麼用

依使用的 AI 工具以 `$analyze-code`、`/analyze-code` 或直接點名觸發：

```text
用 $analyze-code 唯讀分析這個專案的架構、模組耦合與潛在效能／中斷安全風險。
```

```text
用 $analyze-code 檢視 src/drivers/ 與 src/protocol/ 的邊界設計，提供 C 語言解耦重構建議。
```

> 若希望 AI 在分析後順便修復問題，須另外明確授權修改範圍；分析階段本身不會改動任何檔案。

## 與其他 Skill 連動

- 先透過 **`$analyze-code`** 找出架構與耦合痛點，決定重構方向後，再搭配 **`$code-style`**、**`$logging-style`** 與 **`$karpathy-guidelines`** 進行最小必要修改。
