# 硬體模擬選型矩陣與電氣防呆指南

在 `hw-bringup` 階段評估模擬器或規劃實體接線時，依本文件做技術取捨，避免錯用模擬器或忽略電氣風險。

## 1. MCU 模擬方案選型矩陣（無實板／早期驗證）

| 方案 | 適用晶片與層級 | 核心優勢 | 物理／晶片盲區（不可取代實板的部分） |
|---|---|---|---|
| **Host Stub / C99 Simulator** | 任何 MCU 的純 C 協定核心、狀態機、HAL mock | 編譯秒級完成、可跑 strict C99、容易注入異常與做 CI regression | 無真實中斷優先權搶佔、無 NVIC/DMA 競態、無真實匯流排時序 |
| **Wokwi** | Arduino、ESP32、RP2040、部分基礎 STM32 | 瀏覽器／VS Code 可視化接線圖、GPIO/UART/LED/基礎 I2C Master 快速驗證 | 進階廠牌特定暫存器（如 STM32G4 I2C Slave clock-stretch、I3C、特定矽智財）多半不支援 |
| **Renode** | STM32、nRF、RISC-V 等 Cortex-M／多節點系統 | 暫存器級週邊模擬、支援**多節點對接**（例：Controller MCU + Target 腳本）、可接 Robot Framework 自動化 | 無真實類比訊號品質、上拉電阻效應、ns 級建立／保持時間邊界 |
| **QEMU（ARM Cortex-M / RISC-V）** | FreeRTOS / Zephyr / ARM 通用邏輯與 UART CLI | 執行速度快、與 GDB 整合佳、適合 OS 排程與純通訊協議層 | 僅支援少數標準板級（如 `lm3s6965evb`、`netduinoplus2`），缺各廠牌專屬 I2C/SPI/DMA 硬體行為 |

> **分層建議**：實務上最穩健的順序是「**Host Stub（協定核心）→ Renode/Wokwi（驅動與節點邏輯）→ 實板 + Logic Analyzer（時序與電氣簽核）**」，不要期待單一免費模擬器覆蓋全部硬體行為。

## 2. MPU / Linux 模擬與虛擬匯流排手冊

MPU 開發以 **VM（QEMU / VirtualBox / VMware / WSL2）+ Linux + Yocto / Buildroot** 為主軸，並透過 Linux Kernel 內建虛擬匯流排模擬周邊裝置：

| 介面類型 | Linux 虛擬模組／工具 | 常見驗證用途 | 補充限制 |
|---|---|---|---|
| **I2C / SMBus** | `i2c-stub`（`modprobe i2c-stub chip_addr=0x50`）搭配 `i2c-tools`（`i2cdetect`、`i2cget`、`i2cset`） | 驗證 user-space I2C daemon、register map 讀寫邏輯、SMBus 指令 | 僅模擬標準 byte/word/block SMBus register 模型，不模擬複雜 I2C clock stretching 或動態 Page 切換狀態機（複雜 Target 建議改以 user-space 模擬 daemon 或 CUSE/vhci） |
| **SPI** | `spi-mockup`（Kernel `CONFIG_SPI_MOCKUP`）或 `spidev` mock | 驗證 `spidev` / kernel SPI driver probing 與傳輸封包格式 | 無法模擬高速訊號完整性或真實 CS/DMA 時序抖動 |
| **CAN / SocketCAN** | `vcan`（`ip link add dev vcan0 type vcan && ip link set up vcan0`）+ `can-utils` | 驗證 CAN / CAN-FD frame 收發、DBC 解析、重送狀態機 | 無實體 bus-off、terminal resistor 遺漏或仲裁電氣問題 |
| **UART / Serial** | `socat -d -d pty,raw,echo=0 pty,raw,echo=0` 或 `tty0tty` | 驗證 AT 指令集、Modbus RTU、序列協定雙端對接 | 無真實 baud rate 誤差、RS-485 DE/RE 切換延遲或雜訊 |
| **Yocto / Buildroot** | `runqemu`（`qemux86-64` / `qemuarm64`）+ 模擬器內建網卡／virtio | 驗證 systemd 服務、rootfs 權限、udev 規則、交叉編譯 binary | 無法直接反映真實 SoC PinMux 衝突或外部 PMIC 上電時序 |

## 3. 實體接線與電氣防呆檢查表（Physical / HIL 必核對）

規劃實體線路或半實物（HIL）接線時，逐項確認以下項目：

- [ ] **角色確認（Host vs Slave）**：明確標註哪一側輸出 Clock（`SCL` / `SCK`）或發起通訊（`TX` -> `RX` 交叉、`SDA` -> `SDA` 直連），不可兩顆同時設為 Master 搶匯流排。
- [ ] **I/O 電壓域一致**：核對兩端 `VDD_IO`（例如 `1.8V` 光模組 vs `3.3V` MCU vs `5V` 轉接器）；跨電壓域**必須插入雙向 Level Shifter**（Open-Drain I2C/I3C 不可直接用單向推挽轉壓器）。
- [ ] **上拉電阻（Pull-up）**：I2C／Open-Drain 線路必須確認上拉電源（接在正確電壓域）與總並聯阻值（如 `2.2kΩ`–`4.7kΩ` @ 100k/400kHz；注意開發板是否已有板載上拉，避免重複並聯導致低電位拉不下來）。
- [ ] **Common GND（共地）**：DUT、Host Adapter、ST-Link/J-Link、Logic Analyzer 與外部電源之間必須共有參考地線（`GND`），不可只接訊號線。
- [ ] **電源與防倒灌**：確認誰負責供電（USB / 外部電源 / Debug Probe）；若 DUT 已有外部供電，禁止 Debug Probe 同時輸出 `3.3V/5V` 造成電源衝突（僅接 `VREF`/`VTref` 偵測腳）。
- [ ] **單板 Loopback 腳位隔離**：若在同一顆 MCU 上做 `I2C1` 對接 `I2C2` loopback，需確認兩組 Alternate Function 腳位未與板載 LED、按鈕、ST-Link VCP 或外部 Arduino 腳位衝突。
- [ ] **除錯與量測接點預留**：`SWDIO`/`SWCLK`/`NRST`、UART `TX`/`RX` 與 Logic Analyzer 探棒接點（至少包含訊號線 + `GND`）需事先列出，避免接線後才發現沒有預留分接排針。
