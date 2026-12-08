# logging-style

跨語言（C/C++、Python、C#、Go、TypeScript 等）結構化 Logging 規範與審查標準，確保 log 具備一致的 `[context] Message.` 結構、合理的等級分級與嚴格的密碼遮罩。

## 適用與不適用情境

- **適用**：新增或修改應用程式 log、設定 logger pattern／sink、將舊專案 log 遷移成結構化格式、審查 log 是否有密碼外洩或高頻效能問題。
- **框架相容**：不綁定單一語言或 macro；自動偵測並沿用專案既有 logger（C++ `spdlog`/專案 macro、Python `logging`/`structlog`、C# `ILogger`/`Serilog`、Go `slog`/`zap`、TypeScript `pino`/`winston`）。

## 目錄與檔案

- [SKILL.md](SKILL.md)：跨語言與框架適配原則、不可違反的原則、`LLM_WIKI` 領域 key 連動與驗證重點。
- [logging-style.md](references/logging-style.md)：完整規範（固定欄位 vs `[key:value] Message.`、`snake_case` context key 與排列順序、6 級 Level `TRACE`–`CRITICAL` 定義、參數化輸出、One Boundary One Log、Exception 記錄、Payload 單行截斷與密碼遮罩）。
- [openai.yaml](agents/openai.yaml)：UI 顯示名稱與預設提示詞。

## 怎麼用

```text
依 $logging-style 統一這支檔案的 log 格式與等級，補齊 context key 並檢查密碼遮罩。
```

```text
用 $logging-style 審查 src/network/ 的所有 log，檢查是否有重複輸出、高頻 INFO 或未遮罩敏感欄位。
```

```text
依 $logging-style 幫我設計這個 Python 服務的 logging formatter 與 production 等級原則。
```

## 核心規則摘要

- **固定格式**：`[key:value, key:value] English sentence ending with period.`（結構化 JSON logger 則將 context 轉為對應欄位）。
- **One Boundary, One Log**：同一個 inbound／outbound 訊息在同一層邊界只記一次；同一個 exception 只在處理邊界記一次且不可只印 `exception.what()`。
- **密碼零容忍**：任何 log level（含 `TRACE`、`DEBUG`）都絕不得記錄 password，必須在傳入 logger API 前完成遮罩；完整 payload 僅限 `TRACE` 且須單行化與截斷。
- **Wiki 連動**：使用領域專屬 context key 與通訊方向前，先查詢專案 `LLM_WIKI/` 與 `llm-wiki/domains/`；缺漏時於開發過程先建初版再使用。
