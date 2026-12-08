# OCPP 系統邊界與通訊實作筆記

本文件彙整 EV 充電系統（ChargePoint / LocalController / CSMS / MCU）在版本隔離、資料邊界與通訊 Log 上的實作慣例，搭配 [acronyms.md](acronyms.md) 使用。

## 1. OCPP 版本邊界與資料驗證

- `OCPP 1.6`、`OCPP 2.0.1`、`OCPP 2.1` 的 message 與 schema type 不得依賴隱式互轉。
- 版本轉換邏輯集中於明確的 converter / adapter，不散落於核心業務邏輯。
- Type alias 應加上清楚的版本尾碼（如 `MeterValueTypeV201`、`MeterValueTypeV21`）。
- Command factory、caller 與 wrapper 遇到不支援的協定版本必須回傳明確錯誤。
- 新增 `OCPP 2.1` 或其他版本 wrapper 時，必須完成 required-field、occurrence 與 data-type validation，不以 TODO 視為完成。
- 外部 payload（WebSocket、MQTT、D-Bus、JSON）進入 domain logic 前，必須先驗證 message type、action、required field、range、enum 與 size。
- Generated OCPP protocol type 保留原始定義與名稱，不為配合內部命名風格而修改自動生成碼；差異由 adapter / boundary layer 處理。

## 2. 離線處理與持久化邊界

- Offline message queue、transaction 狀態與 charging profile 更新必須明確定義失敗處理、重試策略與重啟後恢復行為。
- 資料庫中的持久化 enum/code 應維持穩定 mapping，不依賴程式原始碼中 enum 的宣告順序。

## 3. 通訊方向與 Log Context 慣例

依循跨語言 `logging-style` 規範（`[context] Message.` 與 One Boundary, One Log 原則），EV 充電領域常見的邊界欄位與方向如下：

- **常見 Domain Context Keys**：`ocpp_version`、`evse_id`、`connector_id`、`box_id`、`transaction_id`、`reservation_id`、`remote_start_id`、`message_id`、`connection_id`、`action`。
- **常見通訊方向表示**：
  - OCPP（ChargePoint ↔ CSMS）：`[protocol:OCPP, direction:outbound, connection_id:..., message_id:..., action:...] CP ==> CSMS.`
  - 本地控制（ChargePoint ↔ LocalController）：`[protocol:MQTT, direction:outbound, topic:...] ChargePoint ==> LocalController.`
  - 硬體／MCU 介面（MCU ↔ OCPP）：`[protocol:DBus, direction:inbound, method:..., connector_id:...] MCU ==> OCPP.`
- **Payload 與敏感資訊邊界**：
  - `INFO` 等級僅記錄 metadata 與方向（例如 `BootNotification`、`Transaction` 開始與結束），不輸出完整 OCPP payload。
  - 完整 OCPP payload 僅限 `TRACE`，輸出前必須先遮罩 `password` 欄位並單行化。
  - 任何 log 等級都不得記錄 `password`（含設定、request header、payload 或 exception message）；而對現場診斷有幫助的 `IdToken`、Plug & Charge identity、certificate 等資料，可視實際專案安全政策決定是否以合適等級與 context 記錄。
