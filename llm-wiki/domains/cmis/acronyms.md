# CMIS & 光模組管理介面領域縮寫與名詞對照

本文件整理光模組（Optical Module）與 OIF CMIS 領域常用的協定縮寫、角色術語、Memory Map 屬性、單位尾碼與版本命名慣例，供開發、技術文件與 LLM Wiki 查閱。

一般程式縮寫規則（例如 `Id`、`Url`、`Uri`、`Uuid` 採單字形式）見 [acronym-rules.md](../../../code-style/references/acronym-rules.md)；C 識別字前綴與模組邊界實作見 [cmis-boundary-notes.md](cmis-boundary-notes.md)。

## 1. 標準、管理介面與角色術語

| 縮寫 / 術語 | 全稱 / 說明 | 識別字與文件規範 |
|---|---|---|
| `CMIS` | Common Management Interface Specification | C 識別字固定寫 `CMIS` |
| `OIF` | Optical Internetworking Forum | 保留大寫 |
| `SFF` | Small Form Factor | 使用正式文件編號，例：`SFF8024` |
| `IEEE` | Institute of Electrical and Electronics Engineers | 保留大寫 |
| `I2C` | Inter-Integrated Circuit | 識別字用 ASCII `I2C`；一般文字可寫 I²C |
| `TWI` | Two-Wire Interface | 僅在 MCU peripheral 正式名為 TWI 時使用 |
| `SMBus` | System Management Bus | 固定寫 `SMBus`，不拼成 `SMBUS` |
| `MCU` / `HAL` / `RTOS` / `ISR` | Microcontroller Unit / Hardware Abstraction Layer / Real-Time OS / Interrupt Service Routine | 保留大寫 |
| `controller` / `target` | 發起 I²C transaction 的主端／回應位址的從端 | 新程式、log 與文件統一使用 `controller`/`target`，不新增 `master`/`slave`（僅保留於既有外部契約或第三方 API） |
| `host` / `module` | 操作 CMIS 的上層系統／被模擬或受控的 optical module | 依語境區分，`host` 不等同特定 MCU peripheral |

## 2. CMIS Memory Map 與存取屬性

| 術語 / 縮寫 | 說明 | 識別字與文件範例 |
|---|---|---|
| `Lower Memory` | Address `00h`–`7Fh` | `abyLowerMemory[CMIS_LOWER_MEMORY_SIZE]` |
| `Upper Memory` | Address `80h`–`FFh`（paged） | — |
| `Page` / `Bank` | 由 `PageSelect`（`0x7FU`）／`BankSelect` 選取的頁／lane bank | `nCurrentPage`、`nCurrentBank`（不重複加 `Reg` 縮寫） |
| `RO` / `RW` / `WO` | Read Only / Read-Write / Write Only | 規格屬性標註 |
| `SC` / `COR` | Self-Clearing / Clear On Read | 規格暫存器行為標註 |
| `Rqd` / `Opt` | Required / Optional | 僅用於文件或與規格欄位直接對照的名稱 |
| `ACK` / `NACK` | Acknowledged / Not Acknowledged | 匯流排應答狀態 |

對外文件寫 `Page 11h`、`address 80h`；C 常數使用十六進位無號數與完整名稱（例：`CMIS_PAGE_DATA_PATH_STATUS` `(0x11U)`、`CMIS_REGISTER_PAGE_SELECT` `(0x7FU)`）。

## 3. Module 與 Form Factor 縮寫

- `QSFP`：Quad Small Form-factor Pluggable
- `QSFP-DD`：Quad Small Form-factor Pluggable Double Density（一般文字保留連字號）
- `OSFP`：Octal Small Form Factor Pluggable
- `OUI`：Organizationally Unique Identifier（例：`abyVendorOUI[CMIS_OUI_SIZE]`）
- `EEPROM`：Electrically Erasable Programmable Read-Only Memory
- `AOC` / `DAC`：Active Optical Cable / Direct Attach Copper cable（例：`bIsAOC`）
- `SMF` / `MMF` / `PMD`：Single-Mode Fiber / Multi-Mode Fiber / Physical Medium Dependent

## 4. Data Path 與 Application 縮寫

| 縮寫 | 全稱 | 使用與展開規則 |
|---|---|---|
| `DP` | Data Path | 一般名稱優先展開為 `DataPath`（如 `eDataPathState`）；**僅**在與 CMIS register field 一對一對應時保留 `DPInit`、`DPDeinit`、`ApplyDPInit`（不創 `DpInit`、`DPI`、`DPathInit`） |
| `DPSM` | Data Path State Machine | 正式縮寫；一般文字首次出現應寫全名附縮寫 |
| `AppSel` | Application Select | 對應規格欄位時用 `AppSel`（如 `nAppSelCode`），一般敘述寫 `Application` |
| `SCS` / `ACS` | Staged Control Set / Active Control Set | 陣列等一般識別字可展開為 `abyStagedControlSet`、`abyActiveControlSet` |
| `NAD` | Normalized Application Descriptor | 一般文字首次出現應寫全名附縮寫 |
| `CDB` | Command Data Block | 保留大寫 |
| `VDM` | Vendor Defined Message（或 Vendor Diagnostics/Message） | 使用前須依目標 CMIS 版本與上下文消除歧義 |

## 5. Signal、Diagnostics 與 Optical 縮寫

- `Tx` / `Rx`：Transmit / Receive。**C 識別字固定寫 `Tx`/`Rx`**（例：`bIsTxDisabled`、`bHasRxLOS`），**Macro 與 Constant 依 `UPPER_SNAKE_CASE` 寫 `TX`/`RX`**（例：`CMIS_TX_POWER_SCALE_UW_X10`），一般文字可寫 TX/RX；**禁止在 C symbol 中混用 `TX/Tx/tx` 或 `RX/Rx/rx`**。
- `LOS` / `LOL`：Loss of Signal / Loss of Lock
- `CDR` / `EQ`：Clock and Data Recovery / Equalization
- `PRBS` / `BER` / `BLER` / `SNR` / `FEC`：Pseudo-Random Binary Sequence / Bit Error Ratio / Block Error Ratio / Signal-to-Noise Ratio / Forward Error Correction
- `VCC`：Supply voltage（僅於對應 CMIS 欄位或電源 rail 時使用）
- `TEC` / `WDM`：Thermoelectric Cooler / Wavelength-Division Multiplexing

## 6. 電子／韌體通用縮寫與單位尾碼

- **硬體與二進位**：`GPIO`、`UART`、`DMA`、`IRQ`、`CRC`、`MSB`/`LSB`、`NVM`、`RAM`/`ROM`；`BE`/`LE`（Big/Little Endian，僅在 endian 語意明確時使用，例：`CMISReadU16BE()`、`CMISWriteU32BE()`）。
- **固定單位與尺度 suffix（不可自由縮寫）**：
  - 時間：`Ms`、`Us`、`Ns`（例：`nPageChangeDelayUs`）
  - 溫度：`Celsius`（禁止只寫易誤讀的 `C`，例：`nTemperatureMilliCelsius`）
  - 工程換算值：`Mv`、`Ma`、`Uw`、`Dbm`、`Ghz`（僅用於已依 CMIS scale 換算後的數值）
  - 原始暫存器值：`Raw`（尚未換算的 register value，例：`nTemperatureRaw`、`nTxPowerRaw`）
  - 數量／容量／長度：`Count`、`Size`、`Length` 三者語意明確且**不可互換**

## 7. CMIS 版本命名慣例

- **文件與 Log**使用正式版本名稱：`CMIS 5.0`、`CMIS 5.3`、`CMIS 5.4`。
- **C 識別字與 Enum 尾碼**統一使用無標點尾碼 `V50`、`V53`、`V54`（例如 `CMIS_REVISION_V50 = 0x50`、`CMIS_REVISION_V53 = 0x53`、`CMIS_REVISION_V54 = 0x54`）。
- 禁止使用純數字 `54` 或混用 `V5_4`、`Ver54`、`CMIS54`。
