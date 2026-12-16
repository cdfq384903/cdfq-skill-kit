# 硬體接線與模擬環境規劃範本（`doc/hw/<task-slug>-bringup.md`）

依選定模式（實體接線 / MCU 模擬 / MPU 模擬 / HIL 混搭）裁切對應章節，只保留本次專案實際採用的圖表與清冊；未從專案檔案驗證到的腳位或電氣參數一律標註 `[待確認]`。

```markdown
# <專案／板卡名稱> 硬體接線與模擬環境規劃

## 1. 環境定位與決策摘要

- **目標平台與系統**：[例：STM32G474RE Bare-Metal MCU ／ i.MX8MP Yocto Linux MPU]
- **採用模式**：[實體接線 ／ MCU 模擬（Host Stub + Renode/Wokwi）／ MPU 模擬（QEMU + Yocto）／ HIL 半實物]
- **角色定義**：
  - **Host / Controller（Master）**：[...]
  - **Target / Peripheral（Slave）**：[...]
- **依據來源**：[例：`.ioc`、`board.dts`、`LLM_WIKI/sources/...`]

## 2. 系統架構與接線拓撲圖（Mermaid）

> 依實際模式擇一或組合繪製；節點含空白或括號時一律加雙引號，禁用 HTML 標籤。

### 範本 A｜實體硬體接線拓撲（含燒錄與量測接點）
```mermaid
flowchart LR
    subgraph PC["開發主機 (PC)"]
        IDE["IDE / Build & Flash"]
        TERM["Serial Terminal / Logic SW"]
    end

    subgraph DBG["燒錄與儀器"]
        PROBE["Debug Probe (ST-Link / J-Link)"]
        LA["Logic Analyzer"]
    end

    subgraph DUT["目標硬體 (3.3V 邏輯域)"]
        HOST_IF["Host 介面 (Controller)"]
        SLAVE_IF["Target 介面 (Slave 0x50)"]
        LOG_UART["Debug UART"]
    end

    PWR["上拉電阻 (4.7k Ohm @ 3.3V)"]

    IDE --> PROBE
    PROBE -- "SWDIO / SWCLK / NRST" --> DUT
    LOG_UART -- "TX / RX" --> PROBE
    PROBE --> TERM

    HOST_IF -- "SCL" --- SLAVE_IF
    HOST_IF -- "SDA" --- SLAVE_IF
    PWR -. "Pull-up" .-> HOST_IF
    DUT --- GND["Common GND"]
    LA -. "CH0:SCL / CH1:SDA / CH2:GND" .- HOST_IF
    LA --- TERM
```

### 範本 B｜MCU 無實板模擬架構（Host Stub / Wokwi / Renode）
```mermaid
flowchart TB
    subgraph DEV["開發與測試環境"]
        TEST["Host Unit Test / Robot Script"]
        CORE["共用協定核心 (Platform-Neutral C99)"]
    end

    subgraph SIM["MCU 模擬層（依選定工具保留）"]
        STUB["Tier 1: Host HAL Stub"]
        EMU["Tier 2: Renode / Wokwi / QEMU 虛擬 MCU"]
        VDEV["虛擬 Slave / 週邊模型"]
    end

    TEST --> CORE
    CORE --> STUB
    CORE --> EMU
    EMU <-->|"虛擬匯流排 (I2C / UART / SPI)"| VDEV
```

### 範本 C｜MPU / Linux 模擬架構（VM + Yocto + 虛擬匯流排）
```mermaid
flowchart TB
    subgraph HOST["開發主機"]
        VM["VM / QEMU (ARM64 / x86_64)"]
        PTY["虛擬序列埠 / SSH / GDB"]
    end

    subgraph GUEST["Guest Linux (Yocto / Buildroot)"]
        APP["User-Space App / Service"]
        VBUS["Kernel 虛擬匯流排 (i2c-stub / vcan0 / tty0tty)"]
        VSIM["虛擬 Slave / Test Harness"]
    end

    APP -- "ioctl / sysfs / socket" --> VBUS
    VBUS <--> VSIM
    APP <--> PTY
```

## 3. 接線對照表 / 模擬環境配置

### （若為實體／HIL）Pin-to-Pin 接線清冊
| 訊號名稱 | 起點（Host / Probe） | 終點（Target / 儀器） | 電壓域 | 備註（上拉／方向／衝突檢查） |
|---|---|---|---|---|
| `I2C_SCL` | `[待確認腳位]` | `[待確認腳位]` | `3.3V` | 雙向開漏，需上拉 `[待確認]` |
| `I2C_SDA` | `[待確認腳位]` | `[待確認腳位]` | `3.3V` | 雙向開漏，需上拉 `[待確認]` |
| `GND` | Probe / Adapter GND | DUT GND | `0V` | 必接共地 |

### （若為實體／HIL）電氣防呆檢查
- [ ] I/O 電壓域相容或已配置雙向 Level Shifter
- [ ] 上拉電阻阻值與參考電源已確認（無重複並聯過載）
- [ ] 所有設備共地（Common GND）且無電源倒灌風險
- [ ] 腳位未與板載周邊（LED / Button / VCP）衝突

### （若為 MCU / MPU 模擬）環境建置與啟動步驟
- **模擬工具與版本**：[...]
- **虛擬匯流排／節點啟動指令**：
  ```text
  # 例：modprobe i2c-stub chip_addr=0x50
  # 例：ip link add dev vcan0 type vcan && ip link set up vcan0
  ```

## 4. 驗證覆蓋範圍與物理盲區（對應 `spec-driven-dev`）

| 項目 / `V01..Vn` | 在當前環境可測？ | 說明與剩餘物理盲區（若僅模擬則不可標為實板完成） |
|---|---|---|
| `V01` 協定狀態機與錯誤碼 | 是（Host / 模擬） | 僅驗證邏輯轉移；尚未涵蓋真實硬體中斷延遲 |
| `V02` I2C 電氣波形與 Clock Stretch | 否（需實板） | 模擬器不涵蓋上拉上升時間與實體 SCL stretch；Tracker 維持 `[~] PARTIAL` |
```
