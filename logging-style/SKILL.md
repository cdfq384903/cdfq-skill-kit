---
name: logging-style
description: 跨語言（C/C++、Python、C#、Go、TypeScript 等）結構化 Logging 規範與審查標準。適用於新增、修改、遷移或審查應用程式 log、logger 設定、context 格式、log level 選擇、exception 記錄與敏感資料遮罩。
---

# Logging Style

在撰寫、修改、遷移或審查任何語言的應用程式 log 時，依專案指定的 Style Profile 套用結構化、可回收解析、合理分級且嚴格遮罩機密的 logging 規範。

## Style Profile 檢查（動手前必看）

本 Skill 支援兩種 Profile：
- **`standard`（詳細版）**：適用一般桌面／伺服器／大型應用（完整 `[key:value] English sentence.` 與 6 級 `TRACE`–`CRITICAL`）。
- **`baremetal-lite`（精簡版）**：適用 Flash／RAM 受限、強調時序的 Bare-Metal MCU 韌體（如 STM32 I2C、ADuCM450；採 `<tick_ms> <L> [key:val,...]` + optional `<Message>`／通訊方向，或極小 Flash `Event Code`，4 級編譯期可裁切，ISR 零阻塞輸出）。

動手修改或審查 log 前，依下列順序確認 Profile：
1. 若使用者本次對話已明確指定 `standard` 或 `baremetal-lite`，直接採用。
2. 否則檢查目標專案根目錄的 `AGENTS.md`（或 `GEMINI.md`）是否已設定 `logging-style: standard` 或 `logging-style: baremetal-lite`；若有則自動套用。
3. **若兩者皆未設定**：
   - **開發／修改／重構任務**：**先停下來詢問開發者**，並在回覆文字中明確列出選項（不依賴可能未顯示的互動選單而留白）：
     - **選項 A｜`standard`（詳細版）**：適用桌機／伺服器／OS 應用（完整 `[key:value] English sentence.` 與 6 級 `TRACE`–`CRITICAL`）。
     - **選項 B｜`baremetal-lite`（精簡版）**：適用 Flash／RAM 受限的 Bare-Metal MCU（`<tick_ms> <L> [key:val,...]` + optional `<Message>`／方向或 `Event Code`、4 級編譯期裁切、ISR 零阻塞）。
     - **若選用 `baremetal-lite`（且專案尚未鎖定 Context 逗號緊湊度）**：必須接著請開發者選擇 Context 逗號格式，並**在回覆中附上兩種格式的實際範例**供比較（禁止只問名詞不給範例）：
       - **緊湊版 `[key:val,key:val]`**（逗號後無空白，省字元／頻寬）：例 `0000128 I [mod:i2c,dir:out,addr:0x50,len:8] Host ==> Target`
       - **非緊湊版 `[key:val, key:val]`**（逗號後留一空白，較易人眼閱讀）：例 `0000128 I [mod:i2c, dir:out, addr:0x50, len:8] Host ==> Target`
     - 確認後一併詢問是否協助寫入專案根目錄 `AGENTS.md`（或 `GEMINI.md`）的 `## Style Profile` 區塊（可同時記錄 `logging-style: baremetal-lite` 與選定的 Context 緊湊度），供後續對話自動沿用。
   - **唯讀審查任務**：不可擅自寫入檔案；應先詢問（同樣列出上述兩個選項）或於審查開頭明確標註暫時依專案特性假設的 Profile。

## 必讀參考

依選定的 Profile 完整閱讀對應參考文件（單一真實來源）：
- **`standard`**：閱讀 [logging-style.md](references/logging-style.md)。
- **`baremetal-lite`**：閱讀 [baremetal-lite.md](references/baremetal-lite.md)。

## 領域知識與 LLM Wiki 連動

1. **先查 Wiki 再寫 Log**：撰寫或修改涉及特定領域／協定的 log（例如協定名稱、領域 context key、通訊方向 `==>`／`<==`、領域專屬識別縮寫與敏感資料界線）前，**務必先查詢**專案內的 `LLM_WIKI/`（`index.md`、`topics/`、`sources/`）以及 `llm-wiki/domains/<領域>/`、`doc/`、`wiki/`。
2. **查無定義先建初版（開發過程）**：若開發過程中發現 wiki 尚未收錄該領域的縮寫、通訊邊界或專屬 context key 慣例，應**先建立一版初版**（例如建立於 `LLM_WIKI/` 或 `llm-wiki/domains/<領域>/`、專案文件，並清楚標註「初版／待人工確認」），再依該初版統一撰寫 log，避免同一領域出現多種 key 或縮寫拼法。
3. **純審查任務**：若為唯讀審查，不擅自寫入檔案，於審查結論指出缺漏的領域定義並附上建議初版。

## 跨語言與框架適配原則

本 Skill 不綁定單一程式語言或特定專案的 logger macro（例如 `FE_INFO`、`spdlog`），實際使用時依目標專案調整：

1. **偵測並沿用專案既有 Logger API**：優先使用該專案既有的 logging framework／macro／wrapper（例如 C++ 的 `spdlog` 或專案 `LOG_*` macro、Python 的 `logging` / `structlog`、C# 的 `ILogger` / `Serilog`、Go 的 `slog` / `zap`、TypeScript 的 `pino` / `winston`），不擅自新增第二套 logger 系統。
2. **格式對應**：
   - 若專案使用文字型 logger（如 `spdlog`、Python `logging`、`ILogger` 字串模板），開發者輸出遵守 `[context] Message.` 結構。
   - 若專案使用原生 JSON / 結構化物件 logger（如 `structlog`、`slog`、`pino`），將 `[context]` 的 `key:value` 對應成結構化欄位（仍維持小寫 `snake_case` key、穩定命名與單位後綴），`msg` 欄位遵守 Message Style。
3. **Level 對應**：
   - 依規範定義之六個標準語意：`TRACE`、`DEBUG`、`INFO`、`WARN`、`ERROR`、`CRITICAL`。
   - 若框架將名稱命名為 `WARNING`、`Information`、`Fatal` 或不支援獨立 `TRACE`（如 Python 標準 `logging`），依專案設定對應至最接近等級，並於本專案保持一致。

## 不可違反的原則（跨 Profile 共用核心精神）

- **格式依 Profile 一致且可機器解析**：
  - `standard`：遵守 `[key:value, key:value] Message.`（英文、首字大寫、句號結尾），不在 payload 重複 logger 固定欄位（timestamp、level、PID/TID、檔名、行號、函式名）。
  - `baremetal-lite`：遵守 `<tick_ms> <L> [key:val,...]` 格式（預設強制 `<tick_ms>`，僅有電池 RTC 且離線記錄時才可改用 `YYYYMMDDHHMMSS`；省略 PID/TID 與檔名/行號/函式名；`[key:val,key:val]` 與 `[key:val, key:val]` 皆可，依確認設定統一；`<Message>` 為 optional；通訊邊界同時保留 KV 與 `==>`／`<==`／`<==>`；極小 Flash 可選 `Event Code + Hex`），嚴禁在 ISR 內直接阻塞輸出，避免大型 stack buffer，並支援編譯期裁切未啟用等級。
- 必須使用參數化／placeholder／結構化寫法，不使用字串串接，不在 log 參數中執行有副作用或昂貴的運算。
- 絕不記錄 password；完整 payload 僅限最低除錯等級（`TRACE` / `baremetal-lite` 的 `D`），且在傳入 logger 前必須完成遮罩、單行化與大小截斷。
- Exception / 錯誤 log 不可只輸出裸錯誤字串或無意義代碼，須保留操作 context 與結果。
- 同一個 inbound／outbound protocol message 在同一層 boundary 只記錄一次（One Boundary, One Log）。
- `standard` 的 `CRITICAL` 只用於程序無法安全繼續的情況，記錄後必須進入終止或安全 shutdown。

## 審查與驗證

修改或審查 log 時：

1. 確認沒有未遮罩的 password 或敏感憑證可能透過設定、payload、header 或第三方 exception message 流入任何 level 的 log。
2. 確認沒有高頻迴圈內的 `INFO` 以上輸出，或未先判斷 level 就執行的昂貴序列化。
3. 確認 `WARN`、`ERROR`、`CRITICAL` 的使用符合可恢復性與後續行為，且沒把正常流程記成 `WARN`/`ERROR`。
4. 若為純 logging style 遷移，與功能修改分開提交，並確認沒有影響現有 log parser、dashboard 或告警規則。
