# EV Charging & OCPP 領域縮寫與名詞對照

本文件整理 EV 充電樁與 OCPP 領域常用的協定縮寫、元件全稱與版本命名慣例，供開發、技術文件與 LLM Wiki 查閱。

一般程式縮寫規則（例如 `Id`、`Url`、`Uri`、`Uuid` 採單字形式，以及 `MQTT`、`TLS`、`DBus`、`JSON`、`RPC` 等通用傳輸縮寫）見 [acronym-rules.md](../../../code-style/references/acronym-rules.md)。

## 1. 充電與通訊協定縮寫（保留大寫）

| 縮寫 | 全稱 / 說明 | 識別字與文件範例 |
|---|---|---|
| `OCPP` | Open Charge Point Protocol | `OCPPClientController`、`strOCPPVersion` |
| `EVSE` | Electric Vehicle Supply Equipment | `nEVSEId`、`GetEVSEId()` |
| `CSMS` | Charging Station Management System | `ConnectToCSMS()`、`strCSMSUrl` |
| `ISO15118` | ISO 15118 協定族（Plug & Charge 等） | `ISO15118Controller`、`uptrISO15118Service` |
| `V2G` | Vehicle-to-Grid | `SignV2GCertificate()` |
| `V2X` | Vehicle-to-Everything | — |
| `EVCC` | Electric Vehicle Communication Controller | `strEVCCId` |
| `SECC` | Supply Equipment Communication Controller | `strSECCId` |
| `SOC` | State of Charge | `nPresentSOC` |

## 2. 憑證與安全相關縮寫（EV 充電語境）

- `OCSP`：Online Certificate Status Protocol（如 `OCSPCache`、`strOCSPResponderUrl`）。
- `CSR`：Certificate Signing Request（如 `GenerateCSR()`、`strCSR`）。
- `CA`：Certificate Authority（僅在憑證語境明確時使用，例如 `ValidateCACertificate()`；非憑證語境應展開）。

## 3. 建議展開的領域角色名稱

撰寫新程式碼或技術文件時，在名稱不會過長的前提下優先展開下列容易混淆的縮寫：

- `CP` → `ChargePoint`（如 `ChargePointController`，避免 `CPController`）
- `LC` → `LocalController`（如 `LocalControllerClient`，避免 `LCClient`）

若既有外部 API、C interface 或外部契約已使用簡稱，呼叫端應保留其原始名稱。

## 4. OCPP 版本命名慣例

- **文件、Log 與顯示文字**使用正式版本名稱：`OCPP 1.6`、`OCPP 2.0.1`、`OCPP 2.1`。
- **型別／類別尾碼（Type Suffix）**：統一使用 `V16`、`V201`、`V21`（例如 `MeterValueTypeV201`、`CommandCallerV201`、`CommandWrapperV21`、`SchemaConverterV21`）。
- **版本 Enum Value**：統一使用 `V1_6`、`V2_0_1`、`V2_1`，避免與型別尾碼格式混用。
