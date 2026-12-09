# CMIS 系統邊界、C 命名與通訊實作筆記

本文件彙整 CMIS 光模組韌體／模擬器（MCU I²C / I3C Target ↔ Host Controller）在外部契約隔離、C 模組邊界、單位運算與通訊 Log 上的實作慣例，搭配 [acronyms.md](acronyms.md) 與 `code-style`／`logging-style` 使用。

## 1. 外部契約與硬體邊界隔離

下列名稱與格式保持外部定義，**不為配合內部命名風格而改寫**：
- OIF CMIS、SFF、IEEE 或元件 datasheet 定義的 register / field 名稱。
- MCU vendor HAL（如 ST HAL / ADI Lib）、CMSIS、RTOS、toolchain 與第三方函式庫 API。
- I²C / I3C command、binary image、測試向量及其他外部契約（含既有第三方 API 中的 `Slave` 名稱）。

外部拼法與本專案規範（`controller`/`target`、縮寫、endianness）不同時，差異應**僅留在 HAL 或 protocol boundary layer**，不讓晶片暫存器或舊術語滲漏到 CMIS 核心邏輯。

## 2. Public C Symbol、模組與識別字原則

- **Namespace 前綴與檔案對稱**：Public C type 與 function 一律加上 `CMIS` 前綴以避免 global namespace collision；主要模組採用 PascalCase 且 `.h` 與 `.c` 同 basename：
  ```text
  CMISSimulator.h / CMISSimulator.c
  CMISMemoryMap.h / CMISMemoryMap.c
  CMISI2CTarget.h / CMISI2CTarget.c
  ```
- **最小可見度**：只在單一 `.c` 使用的 internal helper 與狀態一律加 `static`，不需重複完整 `CMIS` public prefix，但語意仍須清楚。
- **命名展開**：`identifier`、`number`、`configuration` 應展開或視為一般單字（例：`nRequestId`、`nConfigurationNumber`），禁止 `nCfgNo`、`ProcDPReq` 等連續自創縮寫。
- **整數與定點運算**：CMIS register 數值解析與工程單位換算（如溫度毫攝氏度 `nTemperatureMilliCelsius`、光功率 `CMIS_TX_POWER_SCALE_UW_X10`）在 MCU 上優先使用整數與 fixed-point，**避免只為了單位方便而引入 floating-point**。
- **明確 Endian 轉換**：多 byte CMIS 欄位解析應封裝為具明確端序的輔助函式（如 `CMISReadU16BE`、`CMISWriteU32BE`）。

## 3. 通訊方向、Log Context 與敏感資料邊界

依循 `logging-style`（支援 `standard` 詳細版與 `baremetal-lite` 精簡版）與 **One Boundary, One Log** 原則：

- **常見 Domain Context Keys**：`page`、`bank`、`reg_addr`、`i2c_addr`、`direction`、`result`（`ACK`/`NACK`）、`dp_state`、`app_sel`、`cmis_rev`。
- **Log 輸出範例（依專案選用的 Profile 對應）**：
  - `standard`（詳細版）：
    ```c
    CMIS_LOG_INFO("[page:0x11, bank:0] CMIS page selected.");
    CMIS_LOG_WARN("[direction:inbound, result:NACK] I2C access was rejected.");
    ```
  - `baremetal-lite`（精簡版，僅限前景輸出，ISR 嚴禁阻塞印 log）：
    ```text
    I [cmis] pg=0x11 bk=0 st=sel
    W [i2c] dir=in res=nack
    ```
- **文字說明習慣**：註解與一般文件首次出現較少見縮寫時，先寫全名再附縮寫，例如 `Data Path State Machine (DPSM)`、`Normalized Application Descriptor (NAD)`。
- **密碼與安全邊界**：CMIS Password Entry / Password Change 區域的存取在任何 log 等級（含 `TRACE` / `D`）都**絕不得記錄密碼明文 bytes**，僅記錄操作類型、認證等級或成功／失敗結果。

## 4. CMIS 程式碼 Review Checklist

- `CMIS`、`I2C`、`MCU`、`DPSM`、`PRBS` 等縮寫是否維持固定拼法？
- C symbol 中的 transmit／receive 是否固定寫成 `Tx`／`Rx`（macro 依 `UPPER_SNAKE_CASE` 用 `TX`／`RX`），且未混用大小寫？
- 新程式是否統一使用 `controller`/`target`，僅在第三方 API 或既有外部契約中保留 `master`/`slave`？
- `DP` 是否已展開為 `DataPath`（僅 1:1 對應規格欄位保留 `DPInit`／`DPDeinit`／`ApplyDPInit`）？
- Register、page、bank 與單位尾碼（`Raw` vs `MilliCelsius`/`Uw`/`Ms`、`Count`/`Size`/`Length`）是否清楚且無 magic number？
- Public symbol 是否具備 `CMIS` 前綴、檔內 helper 是否標示 `static`？
- 是否保持外部規格欄位、HAL API 與 binary contract 原名不變？
