# logging-style

跨語言（C/C++、Python、C#、Go、TypeScript 等）結構化 Logging 規範與審查標準，確保 log 具備一致的 `[context] Message.` 結構、合理的等級分級與嚴格的密碼遮罩。

## 適用與不適用情境

- **適用**：新增或修改應用程式 log、設定 logger pattern／sink、將舊專案 log 遷移成結構化格式、審查 log 是否有密碼外洩或高頻效能問題。
- **框架相容**：不綁定單一語言或 macro；自動偵測並沿用專案既有 logger（C++ `spdlog`/專案 macro、Python `logging`/`structlog`、C# `ILogger`/`Serilog`、Go `slog`/`zap`、TypeScript `pino`/`winston`）。

## 目錄與檔案

- [SKILL.md](SKILL.md)：Style Profile 檢查（`standard` vs `baremetal-lite`）、跨語言與框架適配原則、不可違反的原則、`LLM_WIKI` 領域 key 連動與驗證重點。
- [logging-style.md](references/logging-style.md)：**詳細版（`standard`）**完整規範（固定欄位 vs `[key:value] Message.`、`snake_case` context key 與排列順序、6 級 Level `TRACE`–`CRITICAL` 定義、參數化輸出、One Boundary One Log、Exception 記錄、Payload 單行截斷與密碼遮罩）。
- [baremetal-lite.md](references/baremetal-lite.md)：**精簡版（`baremetal-lite`）**規範（`<tick_ms> <L> [key:val,...]` + optional `<Message>`／通訊方向與極小 Flash `Event Code` 備選、緊湊/非緊湊 Context 規範、4 級編譯期裁切、ISR 零阻塞輸出、小 stack 保護）。
- [openai.yaml](agents/openai.yaml)：UI 顯示名稱與預設提示詞。

## standard（詳細版）vs baremetal-lite（精簡版）差異比較

| 比較項目 | `standard`（詳細版） | `baremetal-lite`（精簡版） |
|---|---|---|
| **適用專案** | 桌機、伺服器、OS 應用（不缺 Flash/RAM） | Flash/RAM 極小、講求時序的 Bare-Metal MCU（如 STM32 I2C、ADuCM450） |
| **固定前綴** | ISO 8601 微秒時間戳 + `[PID:TID]` + `File:Line Func` | **預設強制 `<tick_ms>`**（僅 RTC 離線記錄可用 `YYYYMMDDHHMMSS`）+ 單字元 Level；省略 PID/TID 與檔名／行號／函式名 |
| **輸出格式** | `[key:value, key:value] English sentence.`（或 JSON） | **格式 A**：`<tick_ms> <L> [key:val,...]`（緊湊／非緊湊皆可）+ optional `<Message>`／方向 ／ **格式 B（極小 Flash）**：`Event Code` |
| **Log 等級** | 6 級（`TRACE` / `DEBUG` / `INFO` / `WARN` / `ERROR` / `CRITICAL`） | 4 級（`E` / `W` / `I` / `D`），支援**編譯期 `#define` 零成本裁切** |
| **ISR／Stack 保護** | 非同步／背景 logger thread、依賴框架佇列 | **ISR 嚴禁直接輸出**（只設旗標／ring buffer 由前景印），禁開大 stack buffer |
| **腳本回收分析** | 完整欄位直接進 log pipeline／ELK／regex | 仍保持固定結構，可用單行 regex（格式 A）或事件對照表（格式 B）還原分析 |

### 同一事件輸出對比（以 I2C 讀取與 NACK 失敗為例）

- **`standard`（詳細版）**：
  ```text
  2026-12-09T11:20:01.123456+0800 INFO [1234:5678] I2cMaster.cpp:88 ReadPage - [protocol:I2C, direction:inbound, addr:0x50, len:8, status:ok] Target read completed.
  2026-12-09T11:20:01.130100+0800 ERROR [1234:5678] I2cMaster.cpp:94 ReadPage - [protocol:I2C, direction:outbound, addr:0x50, error_code:NACK] Target read failed; transaction aborted.
  ```
- **`baremetal-lite` 格式 A（預設推薦｜`[key:val,...]` 緊湊版示範）**：
  ```text
  0000128 I [mod:i2c,dir:in,addr:0x50,len:8,st:ok] Host <== Target
  0000131 E [mod:i2c,dir:out,addr:0x50,err:nack] Host ==> Target
  ```
- **`baremetal-lite` 格式 A（非緊湊版示範，留空白較易閱讀）**：
  ```text
  0000128 I [mod:i2c, dir:in, addr:0x50, len:8, st:ok] Host <== Target
  0000131 E [mod:i2c, dir:out, addr:0x50, err:nack] Host ==> Target
  ```
- **`baremetal-lite` 格式 B（極小 Flash 備選｜Event Code + Hex，免 `snprintf`）**：
  ```text
  0000128 I01:0050
  0000131 E12:0004
  ```

## Style Profile 設定

在目標專案根目錄 `AGENTS.md`（或 `GEMINI.md`）設定 `logging-style: baremetal-lite` 或 `logging-style: standard`；若專案未設定且對話未指定，動手前 Agent 會先詢問。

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

- **格式依 Profile 一致且可機器回收**：`standard` 採 `[key:value, key:value] English sentence.`（或 JSON 欄位）；`baremetal-lite` 採 `<tick_ms> <L> [key:val,...]`（緊湊/非緊湊依專案確認，`<Message>` 為 optional，通訊邊界保留 KV 與 `==>`/`<==`）或 `Event Code + Hex`，且支援編譯期裁切與 ISR 零阻塞。
- **One Boundary, One Log**：同一個 inbound／outbound 訊息在同一層邊界只記一次；同一個 exception／錯誤只在處理邊界記一次且須保留操作 context。
- **密碼零容忍**：任何 log level（含 `TRACE`、`DEBUG`）都絕不得記錄 password，必須在傳入 logger API 前完成遮罩；完整 payload 僅限 `TRACE` 且須單行化與截斷。
- **Wiki 連動**：使用領域專屬 context key 與通訊方向前，先查詢專案 `LLM_WIKI/` 與 `llm-wiki/domains/`；缺漏時於開發過程先建初版再使用。
