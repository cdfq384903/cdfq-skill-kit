# Logging Style 規範

本文件定義跨語言（C/C++、Python、C#、Go、TypeScript 等）應用程式手寫程式碼的 Logging Style，旨在讓人工排查、自動化搜尋與告警系統都能快速關聯事件並確保安全。

## 1. 適用範圍

適用於專案自行維護的所有模組、服務、背景 worker 與開發／測試／production 環境之 logger 設定。

第三方函式庫自行產生的 log 不強制符合本格式，但專案的 adapter layer 不得將未遮罩的 password 轉送至專案 log。

## 2. 核心結構

每筆文字型 log 由 **Logger 固定欄位**與**開發者撰寫的 payload** 組成：

```text
<Timestamp> <Level> [<PID>:<TID>] <SourceFile>:<Line> <Function> - [<Context>] <Message>
```

完整範例：

```text
2026-10-08T16:39:12.288123+0800 INFO [1234:5678] ClientController.cpp:336 SendTaskAsync - [protocol:MQTT, direction:outbound, connection_id:abc, message_id:123, action:Telemetry] Device ==> Broker.
```

- **Logger 固定欄位**（由框架自動產生）：Timestamp、Log level、Process ID、Thread/Task ID、Source file、Source line、Function name。
- **開發者只負責**：`[Context] Message`（若專案使用純 JSON 結構化 logger，則將 Context 拆為結構化欄位、Message 放入 `msg`）。
- 禁止在 message 內手動重複 timestamp、level、檔名、行號、函式名、PID 或 TID。

## 3. Logger Pattern 與時間格式

- Timestamp 應採含 timezone offset（及高精度秒數如 microseconds/milliseconds）的 ISO 8601 格式（例如 spdlog pattern `%Y-%m-%dT%H:%M:%S.%f%z %-8l [%P:%t] %s:%# %! - %v`）。
- Console sink 可使用 color marker；file sink 與機器收集管線不得依賴 ANSI color code。
- 同一份 log 檔或服務所有 sink 必須使用一致的時區基準與格式，不可混用 UTC、local time 與無時區時間。

## 4. Context Header

Context header 為選擇性的結構化欄位集合：

```text
[key:value, key:value]
```

規則：

- Context 必須放在 message 最前面，以 `[` 開頭、`]` 結尾。
- Key 使用小寫 `snake_case`。
- Key 與 value 之間用冒號分隔，冒號後不加多餘空白。
- 不同欄位以「逗號加一個空白」分隔。
- `]` 後加一個空白直接接 message，不要再加逗號。
- 同一概念在全專案使用固定 key，不自行創造同義詞（例如統一使用 `transaction_id`，不混用 `trxn_id`、`tx_id`）。
- 只放可搜尋、可關聯或具診斷價值的資料；value 不得包含換行。

推薦（以各語言既有 logger 寫出對應語法）：

```cpp
LOG_INFO("[device_id:{}, session_id:{}, status:{}] Session started.", nDeviceId, strSessionId, strStatus);
```

```python
logger.info("[device_id:%s, session_id:%s, status:%s] Session started.", device_id, session_id, status)
```

```csharp
_logger.LogInformation("[device_id:{DeviceId}, session_id:{SessionId}, status:{Status}] Session started.", deviceId, sessionId, status);
```

不推薦：

```text
[device id is 12, session:abc], it ready to start session
```

## 5. 共用 Context Keys 與欄位順序

### 常見標準 Keys

- **關聯與識別**：`request_id`、`message_id`、`session_id`、`transaction_id`、`connection_id`、`device_id`、`user_id`（不放未遮罩敏感個資）。
- **操作與狀態**：`protocol`、`direction`、`action`、`event`、`source`、`destination`、`status`、`reason`、`error`、`error_code`、`attempt`、`max_attempts`、`duration_ms`、`queue_size`、`payload_size`。

### 建議順序

同一類事件應維持穩定順序：

1. Protocol 與 direction（`protocol`、`direction`）。
2. Correlation identifier（`connection_id`、`request_id`、`message_id`、`transaction_id`）。
3. Domain identifier（`device_id`、`session_id` 等）。
4. Operation（`action`、`event`）。
5. Result（`status`、`reason`、`error_code`、`error`）。
6. Measurement（`attempt`、`duration_ms`、`queue_size`、`payload_size`）。

只加入對該事件有診斷價值的欄位，不強塞無關欄位。

## 6. Context Value 表示方式

- 無值：`null`
- 無法判斷：`unknown`
- 已遮罩：`<redacted>`
- 布林值：`true` 或 `false`
- Enum：使用穩定可讀的名稱，不以任意整數取代（需保留底層數值時另外使用 `status_code`）
- Duration：key 必須含單位，例如 `duration_ms`
- Size / Count：使用明確 key，例如 `payload_size`、`queue_size`、`retry_count`

若 value 可能含空白、逗號、方括號或換行，須先轉為安全的單行表示（或加引號／跳脫），不得破壞 `[key:value]` 結構。

## 7. Message Style

Message body 必須：

- 使用英文。
- 第一個字母大寫，以句號 `.` 結尾。
- 明確指出主詞或操作，一筆 log 只描述一個主要事件。
- 描述實際狀態、結果或下一步處理（例如重試、略過、降級）。
- 不重複 context header 已提供的資料。
- 避免驚嘆號、自創縮寫與模糊口語句型（禁止 `it ready to...`、`as shown header...`、`detail as below...`、`something failed...`、`please check...`、`Something was wrong.`）。

推薦：

```text
Session started.
Connection metadata is invalid; reconnection was skipped.
Firmware download failed; the previous image remains active.
```

## 8. 參數化與結構化 Logging

必須使用 logger 的參數化 placeholder 或結構化參數機制，不使用字串串接，不先建立只供 log 使用的大型字串（尤其當該 level 可能被關閉時）。

- C/C++（fmt/spdlog）：`LOG_INFO("[device_id:{}] Status changed.", nDeviceId);`
- Python：`logger.info("[device_id:%s] Status changed.", device_id)`（不使用 f-string 或 `+` 拼接）
- C#（Message Template）：`_logger.LogInformation("[device_id:{DeviceId}] Status changed.", deviceId);`
- Go / TypeScript（結構化物件）：`slog.Info("Status changed.", "device_id", deviceID)` 或依專案既有格式。

Placeholder 數量、順序與型態必須與參數一致。

## 9. Log Levels

標準六個等級語意（若目標框架無獨立 `TRACE` 或使用 `WARNING`/`Information`/`Fatal`，依專案對應表統一）：

| Level | 用途 | 範例情境 | Production 預設 |
|---|---|---|---|
| `TRACE` | 極細流程、封包/payload 原文、轉換前後狀態、高頻診斷點 | 解析後 payload、原始封包 sample | 關閉 |
| `DEBUG` | 排查問題所需內部狀態、分支選擇、重試資訊、計算結果 | 檢查離線 queue 容量、快取命中追蹤 | 關閉（診斷時暫開） |
| `INFO` | 重要且成功的生命週期與業務里程碑 | 服務啟動/停止、連線建立/關閉、交易完成 | 開啟 |
| `WARN` | 非預期但可恢復、可重試或可降級處理的異常 | 連線暫時失敗將重試、使用 fallback 設定 | 開啟 |
| `ERROR` | 當前操作確實失敗，但程序仍能繼續服務或安全降級 | 請求驗證失敗、遠端呼叫錯誤 | 開啟 |
| `CRITICAL` | 程序無法安全繼續、核心資料完整性受威脅或必要初始化失敗 | 核心 DB 初始化失敗、無法修復的狀態毀損 | 開啟（必觸發終止或安全 shutdown） |

禁止事項：

- 不使用 `NOTICE`（歸入 `INFO`）；`FATAL` 若與 `CRITICAL` 重疊則統一成單一最高等級。
- 高頻、每筆資料或每個 polling cycle 都會發生的內部動作不得使用 `INFO`。
- 預期的 optional state、正常 cache miss 或一般條件分支不得使用 `WARN`。
- 沒有操作失敗、只是記錄狀態時不得使用 `ERROR`。
- 不得只記錄 `CRITICAL` 卻讓程序繼續正常執行。

## 10. Exception Logging

不得只輸出裸錯誤訊息（例如 `LOG_ERROR(ex.what())` 或 `logger.error(str(e))`），必須包含操作 context 與結果：

```text
[action:SyncConfig, request_id:req-42, error:Timeout] Configuration sync failed; cached config remains active.
```

規則：

- 同一個 exception 只在真正處理或決定失敗的位置記錄一次；若只是 catch 後重新拋出（rethrow），不要在每一層重複記錄。
- Exception message 寫入 log 前必須檢查並遮罩 password，不可假設第三方 exception 訊息不含密碼或敏感字串。

## 11. 通訊與邊界記錄（One Boundary, One Log）

跨程序或跨網路通訊保留明確方向表示：

- `==>`：outbound（搭配 `direction:outbound`）
- `<==`：inbound（搭配 `direction:inbound`）
- `<==>`：僅用於整體雙向通道描述，不用於單筆訊息

範例：

```text
[protocol:HTTP, direction:outbound, request_id:123, method:POST] Client ==> AuthServer.
```

**One Boundary, One Log 原則**：同一個 inbound 或 outbound message 在同一層邊界只記錄一次，不得在 `OnMessage`、`ParseMessage`、`RouteMessage` 等連續階段重複輸出相同 payload；後續階段只記錄新的處理結果或錯誤。

## 12. Payload Logging 與截斷

- `INFO` 以上只記錄 metadata（如 `message_id`、`payload_size`、`status`）或 hash，不記錄完整 payload。
- 完整 payload 僅限 `TRACE`。
- 輸出前必須：**遮罩密碼／敏感欄位** → **轉成單行** → **依設定截斷過大內容**。
- 截斷時於 context 標示 `truncated:true` 與原始 `payload_size`。
- Binary data 不得在 `WARN`/`ERROR` 直接輸出完整 hex dump。

## 13. 密碼與敏感資料保護

- **任何 log level（含 `TRACE`、`DEBUG`）都絕不得記錄 password**，涵蓋設定檔、payload、request header、URL userinfo、exception message 與第三方錯誤文字。
- Password redaction 必須在傳入 logger API 之前完成，不得依賴 production 關閉 `TRACE`/`DEBUG` 或 sink 過濾來保護密碼。
- 若專案／產業對其他機敏欄位（例如 API key、access/refresh token、private key、PII、憑證資料）有額外合規要求，依專案安全規範一併遮罩為 `<redacted>`。

## 14. Production 設定與效能可靠性

- Production 預設 level 為 `INFO`；`DEBUG`/`TRACE` 僅於受控診斷期間暫時啟用，結束後立即恢復。
- 不得依賴 `DEBUG`/`TRACE` 作為正常監控或告警來源；必須設定明確的 log rotation、retention 與總容量上限。
- 高頻迴圈不無條件記錄 `INFO` 以上 log；高成本 `TRACE`/`DEBUG` 資料應先檢查對應 level 是否啟用再組裝。
- 不得在 logging 參數中執行有副作用的操作。
- Logging failure（如磁碟滿、非同步佇列滿載）不得導致主流程崩潰，須有明確的 drop/block policy。

## 15. 常見情境範本

- **啟動成功 (`INFO`)**：`[version:1.2.0, env:prod] Service started.`
- **可恢復失敗 (`WARN`)**：`[connection_id:c-1, attempt:2, max_attempts:5, error:ECONNREFUSED] Upstream connection failed; reconnecting.`
- **請求驗證失敗 (`ERROR`)**：`[request_id:r-9, action:CreateOrder, error_code:INVALID_INPUT] Request validation failed.`
- **正常停止 (`INFO`)**：`[signal:SIGTERM] Service shutdown started.` → `Service stopped.`
- **不可恢復初始化錯誤 (`CRITICAL`)**：`[database_path:/var/lib/app.db, error:PermissionDenied] Core database initialization failed; the process will terminate.`

## 16. 遷移原則與 Review Checklist

- 純 logging style 重構應與功能修改分開提交；調整 log level 或修改 context key 名稱前，必須確認既有 log parser、dashboard 與告警規則是否受影響。

提交前確認：

- [ ] 符合 `[context] Message.` 結構（或對應 JSON 結構化欄位），key 為固定小寫 `snake_case`？
- [ ] Message 使用英文、首字大寫、句號結尾、語意明確且不重複 context？
- [ ] 使用參數化／結構化寫法，未用字串串接且無副作用參數？
- [ ] Log level 正確（`INFO` 只記里程碑、不把正常狀態記成 `WARN`/`ERROR`、`CRITICAL` 後有終止或安全 shutdown）？
- [ ] 完整 payload 僅限 `TRACE`，已單行化、限制大小並完成密碼遮罩？
- [ ] 無任何層級可能輸出 password（含 exception message 與第三方錯誤）？
- [ ] 同一個通訊 message 在同一邊界只記錄一次，同一 exception 不在多層重複記錄？
- [ ] 高頻路徑無大量 `INFO` 以上輸出或無謂序列化？
