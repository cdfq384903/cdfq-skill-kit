---
name: logging-style
description: 跨語言（C/C++、Python、C#、Go、TypeScript 等）結構化 Logging 規範與審查標準。適用於新增、修改、遷移或審查應用程式 log、logger 設定、context 格式、log level 選擇、exception 記錄與敏感資料遮罩。
---

# Logging Style

在撰寫、修改、遷移或審查任何語言的應用程式 log 時，確保 log 具備結構化 context、清楚一致的英文訊息、合理的 level 分級與嚴格的敏感資料遮罩。

## 必讀參考

執行編輯或審查前，先完整閱讀 [logging-style.md](references/logging-style.md)。該文件為詳細規範的單一真實來源。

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

## 不可違反的原則

- 不在 message payload 中重複 logger 已自動輸出的欄位（timestamp、level、PID/TID、檔名、行號、函式名）。
- Context key 使用固定小寫 `snake_case`，放在訊息最前面 `[key:value, key:value] Message.`，value 不得包含換行。
- Message body 使用英文、首字大寫、句號結尾，一筆 log 只描述一個主要事件，不寫模糊句型，不重複 context 已表達的欄位。
- 必須使用參數化／placeholder／結構化欄位寫法，不使用字串串接，不在 log 參數中執行有副作用或昂貴的運算。
- 絕不記錄 password；完整 payload 僅限 `TRACE` 等級，且在傳入 logger 前必須完成遮罩、單行化與大小截斷。
- Exception log 不可只輸出 `exception.what()`／`str(e)`，須包含操作、識別 context 與處理結果，且同一錯誤只在處理邊界記錄一次。
- 同一個 inbound／outbound protocol message 在同一層 boundary 只記錄一次（One Boundary, One Log）。
- `CRITICAL` 只用於程序無法安全繼續的情況，記錄後必須進入終止或安全 shutdown。

## 審查與驗證

修改或審查 log 時：

1. 確認沒有未遮罩的 password 或敏感憑證可能透過設定、payload、header 或第三方 exception message 流入任何 level 的 log。
2. 確認沒有高頻迴圈內的 `INFO` 以上輸出，或未先判斷 level 就執行的昂貴序列化。
3. 確認 `WARN`、`ERROR`、`CRITICAL` 的使用符合可恢復性與後續行為，且沒把正常流程記成 `WARN`/`ERROR`。
4. 若為純 logging style 遷移，與功能修改分開提交，並確認沒有影響現有 log parser、dashboard 或告警規則。
