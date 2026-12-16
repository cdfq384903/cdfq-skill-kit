---
name: hw-bringup
description: 嵌入式與硬體專案的實體接線拓撲梳理、MCU／MPU 模擬環境選型與 Mermaid 硬體架構圖設計指南。當使用者需要畫硬體接線圖、釐清 Host／Slave 角色與電氣腳位連接、或在缺乏實板時評估 MCU 模擬器（Host Stub／Wokwi／Renode／QEMU）與 MPU 模擬方案（VM／QEMU + Linux + Yocto + 虛擬匯流排）時使用。
---

# Hardware Bring-Up：硬體接線與模擬環境規劃

在撰寫或驗證硬體相關韌體／驅動前，先釐清「**實體接線拓撲與電氣邊界**」或「**無實板時的 MCU／MPU 模擬架構**」，以 **Mermaid 架構／接線圖**、清冊表格與明確驗證邊界交付。

## 必備參考

- 模擬器選型矩陣與電氣防呆清單：[sim-matrix.md](references/sim-matrix.md)
- 硬體接線／模擬環境報告範本：[bringup-template.md](references/bringup-template.md)

## 不可違反的界線

1. **先讀現有線索，絕不猜測腳位或硬體參數**：動手畫圖或開接線表前，必須先搜尋並讀取專案內的腳位與硬體設定檔（如 STM32CubeMX `.ioc`、DeviceTree `.dts`/`.dtsi`、`PinMux`、board `.h`、`CMakeLists.txt`、`README`）及 `LLM_WIKI/`（`llm-wiki/domains/`）硬體邊界筆記；專案未定義的腳位編號、從機位址、I/O 電壓域或上拉阻值，**必須標記為「待確認」並詢問使用者**，絕不可憑記憶猜測。
2. **資訊不足時停下來詢問，並在文字明確列出選項**：若目標模式（實體接線 / MCU 模擬 / MPU 模擬 / HIL 半實物）或關鍵拓撲（誰是 Host／Controller、誰是 Slave／Target、電壓域等）尚未明確，停下來於回覆文字中明確列出選項請開發者確認，不可留下空白提問。
3. **所有架構與接線圖一律使用 Mermaid**：使用 `flowchart LR`、`flowchart TB` 或 `sequenceDiagram`。凡含空白、括號、斜線或符號的節點標籤與 `subgraph` 標題，一律以雙引號包住（例：`Master["I2C1 Controller (PB8/PB9)"]`），不使用 HTML 標籤（如 `<br>`）。
4. **誠實標註模擬邊界（Simulation Boundary）**：任何模擬方案（Host Stub / Wokwi / Renode / QEMU / VM + Yocto）都必須清楚區分「**可驗證範圍**」與「**無法取代實板的物理／晶片盲區**」（如電氣上拉、clock stretching 細部時序、DMA 競態、類比雜訊），絕不將模擬 PASS 宣稱為實體硬體驗證完成。
5. **釐清後自動寫入專案 Markdown**：階段 1 釐清目標模式與接線／模擬資訊後，**預設自動將完整規劃寫入 `doc/hw/<task-slug>-bringup.md`**（若專案尚無 `doc/hw/` 目錄則自動建立；若使用者另有指定路徑則依指定路徑），不需等待使用者額外要求才存檔；僅在模式或關鍵拓撲尚未確認前先停在對話提問，不寫入猜測內容。

## 3 階段工作流程

### 階段 0｜盤點專案硬體線索與規格依據
1. 檢查目標專案與關聯檔案：
   - **MCU 專案**：`.ioc`、HAL/LL 初始化碼（`MX_I2C*_Init`、`MX_GPIO_Init`）、linker script、板級標頭檔。
   - **MPU／Linux 專案**：DeviceTree（`.dts`/`.dtsi`/overlay）、`Kconfig`、Yocto recipe / layer 設定、driver source。
   - **知識庫**：`LLM_WIKI/` 與 `llm-wiki/domains/` 內的協定／腳位邊界定義。
2. 辨識目前介面與協定需求（I2C / I3C / SPI / UART / CAN / Ethernet / GPIO / SWD）。

### 階段 1｜釐清目標模式與拓撲（缺資訊時明確列選項確認）
若開發者尚未講明硬體條件，在回覆文字中列出以下選項與關鍵問題確認：

- **模式選擇（4 選 1）**：
  - **模式 A｜實體硬體接線（Physical Wiring）**：已有實板／轉接器，需釐清接線、電氣安全與量測接點。
  - **模式 B｜無實板 MCU 模擬（MCU Simulation）**：依處理器與待測層級，從 `Host Stub` / `Wokwi` / `Renode` / `QEMU Cortex-M` 擇一或分層搭配。
  - **模式 C｜MPU／Linux 模擬（MPU Simulation）**：以 `VM / QEMU (ARM64 / x86_64) + Linux + Yocto / Buildroot` 搭配虛擬匯流排（`i2c-stub`、`spi-mockup`、`vcan`、`tty0tty`/`socat`）建立環境。
  - **模式 D｜半實物混搭（HIL / Hybrid）**：例如 PC / VM Linux 透過實體 USB-I2C / USB-TTL 接真實 DUT，或真實 Host MCU 對接模擬 Target。

- **模式 A／D 必問接線 4 要素**（專案檔有記載者先預填、未記載者提問確認）：
  1. **角色與拓撲**：誰是 Host／Controller（Master）、誰是 Target／Peripheral（Slave）？是單板 Loopback、雙板對接，還是 PC Adapter 接 DUT？
  2. **匯流排與位址**：介面、7-bit/10-bit 位址（如 `0x50`）、速率、控制腳（`nRESET`、`INT`、`CS`、`LPMode`）。
  3. **電氣相容性**：I/O 電壓域（`1.8V`/`3.3V`/`5V`，是否需雙向 Level Shifter）、上拉電阻阻值與參考電源、供電來源（防電流倒灌）、**Common GND**。
  4. **除錯與量測點**：燒錄器（ST-Link / J-Link SWD）、Log UART（VCP 或外接 USB-TTL）、Logic Analyzer / 示波器通道配置。

- **模式 B／C 必問模擬目標**（對照 [sim-matrix.md](references/sim-matrix.md)）：
  1. 目標晶片／架構與 OS 層級（Bare-Metal / FreeRTOS / Zephyr / Linux Yocto）。
  2. 本階段核心待測層級（純協定狀態機 vs 暫存器級週邊／中斷 vs User-space／Kernel driver）。

### 階段 2｜產出 Bring-Up 方案並自動存檔
嚴格參照 [bringup-template.md](references/bringup-template.md) 產出完整設計，並**自動寫入 `doc/hw/<task-slug>-bringup.md`**（或使用者指定路徑）：
1. **環境與拓撲摘要**：目標平台、選定模式、Host/Slave 角色定義。
2. **Mermaid 架構／接線拓撲圖**：清楚呈現開發主機、燒錄/量測工具、DUT 或模擬器/虛擬匯流排與訊號流向。
3. **接線對照表與電氣防呆**（模式 A/D）或 **模擬建置步驟與虛擬節點配置**（模式 B/C）。
4. **可驗證範圍 vs 物理盲區**：明確列出哪些項目可透過當前架構驗證、哪些必須留到實板／儀器（可直接對應 `spec-driven-dev` 的 `V01..Vn` 與 `[~] PARTIAL` 條件）。
5. **自動寫入與後續銜接**：將完整內容寫入 `doc/hw/<task-slug>-bringup.md`，在回覆附上檔案連結與重點摘要，並說明可直接搭配 `/spec-driven-dev` 展開追蹤任務。
