---
name: code-style
description: 跨語言與 C/C++ 程式碼風格、命名、資源所有權、並發安全、錯誤處理、安全性與審查標準。適用於新增、修改、重構、風格遷移或審查程式碼（C/C++、Python、C#、Go、TypeScript 等），依目標語言與專案慣例載入對應規範。
---

# Code Style

在撰寫、重構、遷移或審查手寫程式碼時，依目標語言與專案指定的 Style Profile 套用一致的工程品質、命名、所有權、並發、錯誤處理與安全規範。

## Style Profile 檢查（動手前必看）

本 Skill 支援兩種 Profile：
- **`standard`（詳細版）**：適用一般桌面／伺服器／大型嵌入式應用（C++20、Python、C#、Go、TypeScript 等）。
- **`baremetal-lite`（精簡版）**：適用 Flash／RAM 受限、無 OS 的 Bare-Metal MCU 韌體（如 STM32 I2C、ADuCM450 等純 C99 專案）。

動手修改或審查程式碼前，依下列順序確認 Profile：
1. 若使用者本次對話已明確指定 `standard` 或 `baremetal-lite`，直接採用。
2. 否則檢查目標專案根目錄的 `AGENTS.md`（或 `GEMINI.md`）是否已設定 `code-style: standard` 或 `code-style: baremetal-lite`；若有則自動套用。
3. **若兩者皆未設定**：
   - **開發／修改／重構任務**：**先停下來詢問開發者**，並在回覆文字中明確列出選項（不依賴可能未顯示的互動選單而留白）：
     - **選項 A｜`standard`（詳細版）**：適用桌機／伺服器／OS 應用（完整 C++20/C99、RAII 與容器規範）。
     - **選項 B｜`baremetal-lite`（精簡版）**：適用 Flash／RAM 受限的 Bare-Metal MCU 韌體（純 C99、零 `malloc`、小 stack 與 ISR 安全邊界）。
     - 確認後一併詢問是否協助寫入專案根目錄 `AGENTS.md`（或 `GEMINI.md`）的 `## Style Profile` 區塊，供後續對話自動沿用。
   - **唯讀 Code Review 任務**：不可擅自寫入檔案；應先詢問（同樣列出上述兩個選項）或於審查開頭明確標註暫時依專案特性假設的 Profile。

## 規則優先順序

當規範之間發生衝突時，依下列順序決定：

1. 安全性、正確性與資料完整性。
2. 既有外部契約（協定、JSON key、資料庫 schema、RPC/D-Bus/MQTT/HTTP 介面、ABI/API）。
3. 編譯器、執行期、平台與第三方函式庫的必要限制。
4. 目標專案本身明文定義的 Coding Style、linter 或 formatter 設定。
5. 本 Skill 定義的工程與語言規範。
6. 一般語言生態慣例與個人偏好。

外部契約不得為配合內部風格而任意改名；差異應隔離在 adapter / boundary layer。

## 必讀參考與語言分派

動手修改或審查程式碼前，依任務與語言載入對應參考文件：

1. **所有語言皆需遵守**通用工程標準：閱讀 [core-principles.md](references/core-principles.md)。
2. **C / C++ 專案**：
   - **若 Profile 為 `baremetal-lite`**：必讀 [baremetal-lite.md](references/baremetal-lite.md) 與 [acronym-rules.md](references/acronym-rules.md)，並參照 [cpp-hungarian-notation.md](references/cpp-hungarian-notation.md) 的基本型態／作用域前綴精神（忽略 C++ 容器與 smart pointer 規範）。
   - **若 Profile 為 `standard`**：必讀 [cpp-coding-style.md](references/cpp-coding-style.md)；新增、改名或審查識別字時，同時閱讀 [cpp-hungarian-notation.md](references/cpp-hungarian-notation.md) 與 [acronym-rules.md](references/acronym-rules.md)。
   - **專案縮寫說明檔（`ABBREVIATIONS.md`）**：參照 [abbreviations-template.md](references/abbreviations-template.md)（見下方「專案縮寫說明檔建立與維護」）。
3. **Python / C# / Go / TypeScript 等其他語言**：
   - 遵循 [core-principles.md](references/core-principles.md) 與 [acronym-rules.md](references/acronym-rules.md) 的大小寫原則（不套用 C++ 輕量匈牙利前綴）。
   - 命名與排版依該語言生態慣例與專案設定（例如 Python 採 PEP 8、`snake_case`、type hints 與 `with` 資源管理；C# 採 .NET 命名慣例、Allman 大括號、`IDisposable` 與 `async/await` 最佳實務）。
4. **涉及新增、修改或審查 log 時**：
   - 搭配 `logging-style` Skill（若專案有提供）或專案既有 logging 規範。
5. **涉及特定領域或協定縮寫時**：
   - 撰寫或修改領域相關程式前，務必先查詢 `llm-wiki/domains/` 與目標專案既有的領域詞彙表／說明文件（見下方「領域知識與 LLM Wiki 連動」）。

參考文件為詳細規則的單一真實來源，不要在本檔重複抄寫完整條文。

## 領域知識與 LLM Wiki 連動

1. **先查 Wiki 再命名／實作**：涉及特定產業、協定或系統邊界（例如充電協定、通訊規格、硬體介面）時，優先查詢專案內的 `LLM_WIKI/`（`index.md`、`topics/`、`sources/`）以及 `llm-wiki/domains/<領域>/`、`doc/`、`wiki/`，依其中定義的縮寫拼法、名詞全稱與邊界規則執行。
2. **查無定義先建初版（開發過程）**：若該領域尚未在 wiki 收錄，或開發過程中出現尚未記載的新領域縮寫與邊界慣例，**先建立一版初版**（例如寫入 `LLM_WIKI/topics/`／`LLM_WIKI/raw/` 並透過 `$llm-wiki-maintenance` 納入，或建於 `llm-wiki/domains/<領域>/acronyms.md`、專案 `doc/`），清楚標註「初版／待人工確認」，再據此撰寫一致的程式碼。
3. **純審查任務不擅自寫檔**：若本次僅執行唯讀 Code Review，不自行新增檔案，改於審查結果列出缺少的領域定義與建議初版。

## 專案縮寫說明檔建立與維護（`ABBREVIATIONS.md`）

由於 C / C++ 專案採用輕量匈牙利前綴（如 `m_`、`s_`、`g_`、`b`、`by`、`n`、`ptr`/`uptr` 等）與領域縮寫，為避免新進開發者或審查者看不懂前綴與簡稱：

1. **初次開發自動建立**：在 C / C++ 專案執行開發、重構或遷移任務（非唯讀審查）且專案根目錄尚未存在 `ABBREVIATIONS.md`（且 `AGENTS.md` 未另指定縮寫說明檔路徑）時，確認 Style Profile 後，依 [abbreviations-template.md](references/abbreviations-template.md) **自動在目標專案根目錄建立 `ABBREVIATIONS.md`**（依 `standard` 或 `baremetal-lite` 裁切對應前綴表，並填入本次開發實際用到的領域縮寫）。
2. **後續開發同步補充**：若開發過程中新增了該專案先前未記錄的自訂縮寫或邊界前綴，應同步補錄至 `ABBREVIATIONS.md`（若同時使用 `LLM_WIKI/`，保持名詞與縮寫一致）。
3. **唯讀審查／非 C++ 語言**：
   - **唯讀 Code Review**：不擅自新增 `ABBREVIATIONS.md`，於審查結論提醒缺少根目錄縮寫說明檔並建議補建。
   - **Python / C# / Go / TypeScript 等語言**：不使用匈牙利前綴，不產生前綴對照表（僅在專案需要領域專有名詞縮寫總表時，建立領域縮寫章節）。

## 任務範圍分類

動手前先界定本次任務類型：

- **一般功能開發或 Bug 修復**：將規範套用於新增與本次直接修改的程式碼，不順便擴大成無關的全庫風格遷移。
- **明確指定的風格遷移**：範圍內的手寫程式碼皆應統一化，依模組、規則或風險分階段執行，不保留永久例外。
- **Code Review**：依正確性、安全性、外部契約、所有權、並發、錯誤處理、logging 與風格的順序檢查。正確性與安全問題永遠優先於版面細節。

第三方程式碼、自動生成碼（Protobuf、OpenAPI、schema generator 等）與不可變更的外部契約不屬於直接改寫範圍。STM32CubeMX／CubeIDE 產生檔中的 `USER CODE BEGIN/END` 保留區屬官方提供的手寫擴充點；使用 `baremetal-lite` 時依 [baremetal-lite.md](references/baremetal-lite.md) 的規則修改，保留區以外仍視為不可直接改寫的 generated code。

## 工作流程

1. 先閱讀目標專案的指引、既有設定（`.clang-format`、`pyproject.toml`、`.editorconfig` 等）、相關 diff 與鄰近程式碼，掌握專案既有慣例。
2. 查詢對應領域的 `llm-wiki/domains/`（或專案詞彙表／說明文件）；開發過程中若尚未建立該領域規範或出現新縮寫，先建立一版初版（「初版／待人工確認」）。若屬 C / C++ 專案開發且根目錄尚無 `ABBREVIATIONS.md`，確認 Style Profile 後自動依 [abbreviations-template.md](references/abbreviations-template.md) 建立 `ABBREVIATIONS.md`。
3. 標出外部邊界、自動生成碼與手寫程式範圍。
4. 定義最小且連貫的修改範圍；保留使用者尚未提交的無關變更。
5. 實作變更；若牽涉符號或檔案改名，同步更新宣告、定義、呼叫端、檔名、import/include、建置設定、測試與文件。
6. 依風險執行對應檢查（diff 檢查、格式／lint、編譯、單元與整合測試）。
7. 回報修改檔案（含新建或更新的 wiki 初版）、已執行的驗證、未完成項目與任何刻意的規範例外。

## 不可違反的原則

- 維持一致性不是破壞功能正確性、協定相容性或可測試性的理由。
- 變數、物件與資源必須有明確初始化、所有權與清理路徑（RAII、`with`、`using`、`defer`）。
- 每個背景執行緒、worker 或非同步任務必須有明確 owner 與可控的停止、喚醒／取消與回收策略；避免無管理的前後端 detached task。
- 不在持有 lock 期間執行網路、檔案 I/O、IPC、sleep 或其他阻塞操作。
- 所有外部輸入（網路封包、JSON、DB、檔案、環境變數、CLI 參數）進入核心邏輯前必須驗證型別、範圍與大小。
- 不忽略錯誤碼或靜默吞掉 exception；不將未處理的內部錯誤細節直接暴露給外部系統。
- 絕不硬編碼密碼、金鑰或憑證；絕不在任何層級的 log 輸出密碼。
- 不將純風格重構／大量改名與執行期行為變更混在同一筆提交中（除非明確要求且可清楚審查）。

## Review 優先順序

審查程式碼時依下列順序排列問題：

1. 正確性、資料完整性與協定／契約相容性。
2. 資源所有權、生命週期、shutdown、並發安全與錯誤處理。
3. 輸入驗證、密碼／憑證保護、路徑安全、SQL 與 shell 邊界。
4. 版本隔離、持久化、重試與重啟後狀態一致性。
5. Logging 等級、context 結構、重複輸出與敏感資訊遮罩。
6. 命名、排版、縮寫、註解與 import/include 順序。

## 驗證要求

每次完成修改至少應確認：

- 檢查工作區無異常空白、換行或尾端格式問題（例如 `git diff --check`）。
- 確認未意外修改自動生成碼或第三方檔案；STM32CubeMX／CubeIDE 產生檔的手寫變更必須限制在成對的 `USER CODE BEGIN/END` 保留區內。
- 執行專案可用的 formatter、linter、靜態分析與編譯建置。
- 執行相關測試；若缺乏自動化測試或環境受限，明確說明原因並提供可重現的驗證步驟。
- 若屬改名遷移，全域搜尋確認無殘留舊拼法且檔名、引用與建置設定同步完成。
