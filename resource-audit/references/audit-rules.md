# Resource Audit 雙 Profile 一般化評估規則

本文件定義 `mcu-baremetal` 與 `mpu-linux` 兩個 Profile 的資源量化、靜態安全、Soak 穩定度與速度決策標準。

## 1. 資源使用率與 WARN / FAIL 判定門檻

凡具備已知容量上限（開發者指定、linker script `.ld` 定義或裝置樹／分區表確認）之項目，一律計算 **使用率 `% = (實測值 / 上限) × 100%`**：

| 狀態 | 預設門檻 | 處置要求 |
|---|---|---|
| **`PASS`** | `< 80%` | 資源餘裕充足，通過該項資源閘門 |
| **`WARN`** | `80% <= 使用率 < 95%` | 必須於報告標註 **`WARN`**，評估後續功能擴充或 debug symbol 成長是否會爆表 |
| **`FAIL`** | `>= 95%` 或 `> 100%`（或觸發禁忌項） | 必須於報告標註 **`FAIL`**，禁止宣告資源驗收通過，須先瘦身或調整架構／上限 |

> 若無法取得總容量上限（無 `.ld` 且開發者未設定），使用率欄位應實事求是填為 `N/A (待補容量上限)`，僅輸出實測 bytes 與基線增量 $\Delta$，不可猜測總容量。

### Profile A：`mcu-baremetal` 資源項目
- **Flash**：`.text + .rodata + .data`（不含純 RAM 佔用之 `.bss` 與 `NOLOAD` stack/heap 預留區）；建議提醒確認是否須扣除 Bootloader／EEPROM emulation 保留區。
- **Static RAM**：`.data + .bss`（排除 `._user_heap_stack` 預留區避免重複計入）；並列 Top-N 大型靜態 buffer（如 adapter buffer、ring buffer）。
- **Worst-Case Stack**：整合 `.su` 單函式使用量（注意有無 `dynamic` / `bounded`），估算最深呼叫鏈＋中斷嵌套餘裕，對照 `_Min_Stack_Size` 或開發者上限計算使用率 `%`。
- **禁忌符號檢查（觸發即列 `WARN` 或 `FAIL`）**：`baremetal-lite` 專案不應意外連結 `_sbrk`／`malloc`／`free`、無 FPU 晶片不應出現軟浮點庫（`__aeabi_f*`、`__aeabi_d*`），也不應意外引入重型 `_printf_float`。

### Profile B：`mpu-linux` 資源項目
- **Storage / Rootfs 佔用**：目標執行檔＋專案專屬 `.so`／Yocto package 增量對照目標 Flash／eMMC 分區上限的使用率 `%`。
- **Runtime 記憶體（`VmRSS` / `VmHWM`）**：對照裝置可用記憶體配額或開發者指定 `max-rss`，計算使用率 `%` 與 Soak 前後增量 $\Delta \text{RSS}$。
- **FD 與 Thread 配額**：`/proc/<pid>/fd` 數量對照 `max-fd`（或 `ulimit -n`），以及 Thread 數 × 預設 Thread Stack 估算。

## 2. 靜態安全邊界掃描規則

### Profile A：`mcu-baremetal`
- **有界逾時（Bounded Timeout）**：所有硬體狀態 polling（`while`/`for` 等 flag）必有明確上限與逾時復原（如發出 I2C `STOP` 或重置周邊）。
- **ISR 紀律**：`IRQHandler`／ISR callback 內不得阻塞延遲（`HAL_Delay`）、不得呼叫 `printf`／UART 阻塞輸出、不得宣告大型區域陣列。
- **臨界區保護**：ISR 與主迴圈共享之多欄位 struct／統計值須以短臨界區保護，不可僅靠 `volatile`。
- **記憶體安全**：無 `malloc`、無 VLA、無遞迴、DMA buffer 具對齊宣告。

### Profile B：`mpu-linux`
- **資源與 FD 配對釋放**：`open()`、`socket()`、`fopen()`、`malloc()`／`new` 在所有 early return 與 error path 皆有釋放，無 FD leak / zombie。
- **無永久阻塞 I/O**：`ioctl()`、`read()`/`write()`、`poll()`/`epoll()`、`pthread_mutex_lock()` 須設 timeout 或使用 non-blocking + timeout，避免單一裝置掛死整個 daemon。
- **系統呼叫與訊號健壯性**：`read`/`write`/`poll` 正確處理 `EINTR`；支援 `SIGTERM`/`SIGINT` 優雅退場；多執行緒同步使用 mutex / atomic，不可僅以 `volatile` 當跨執行緒同步。

## 3. Soak 壓測穩定度規則

- **分層採計**：
  - **Host／模擬器 Soak**（如 500–1000+ 輪）：證明協定狀態機、邊界邏輯無記憶體／狀態殘留。
  - **實板壓測 Soak**（如低速 200 輪、高速 50+ 輪，或長時數小時）：必須達成 **`error_count == 0`、`timeout_count == 0`、無 HardFault／Watchdog／OOM／Kernel oops**。
- **MPU 專屬趨勢檢核**：必須比較壓測前後 `/proc/<pid>/status` 與 `fd` 數，要求 **$\Delta \text{RSS} \approx 0$**（無持續線性成長）且 **$\Delta \text{FD} == 0$**，並檢查 `dmesg`／`journalctl` 無 bus timeout 或 driver 報錯。
- **證據缺口誠實標註**：若實板功能與 Soak 已過，但尚缺示波器／Logic Analyzer 波形（或實板某極端 fault 尚未注入），報告必須顯式標註為「條件式通過（對應 `spec-driven-dev` `[~] PARTIAL`）」。

## 4. 速度拆解與架構升級決策規則

先將單次或平均交易耗時拆解為三項：

$$T_{\text{total}} = T_{\text{wait}} + T_{\text{bus}} + T_{\text{cpu/os}}$$

- $T_{\text{wait}}$：外部裝置內部等待時間（例如 CMIS 換頁等待、EEPROM write cycle、感測器轉換時間）。
- $T_{\text{bus}}$：物理匯流排實際傳送位元組的時間（$\approx \text{bits} / \text{clock\_freq}$）。
- $T_{\text{cpu/os}}$：MCU ISR 進出與搬運開銷，或 MPU User-space ↔ Kernel syscall／context switch 開銷。

### 決策準則（避免過度設計）
1. **MCU：維持中斷／Polling vs 導入 DMA**
   - **建議「不導入 DMA」**：當 $(T_{\text{wait}} + T_{\text{bus}})$ 主導總時間（例如 $T_{\text{wait}}$ 佔總耗時 $> 60\%$，開 DMA 對端到端時間改善 $< 10\%$），且既有中斷模式在最高目標頻率下無 overrun、無 timeout、主迴圈亦未飢餓。
   - **建議「評估導入 DMA」**：符合任一條件——(a) ISR 搬運造成 CPU 負載過高或延遲其他即時任務；(b) 高頻大 burst 連續傳輸（如高階 SPI/I2S/ADC/UART）；(c) 目前頻率下因 ISR latency 發生 overrun／NACK／資料遺漏。
2. **MPU：User-Space `ioctl` vs 批次合併 / Kernel Driver / RT 排程**
   - **建議「維持 User-Space `ioctl`」**：當 $T_{\text{wait}}$ 佔主導且周期性 syscall 開銷可忽略，不應為無感加速而增加 Kernel module 維護成本。
   - **建議「改用批次轉移（如 `I2C_RDWR` / SPI `ioc_transfer` 陣列）」**：單筆交易被拆成大量細碎 `read()`/`write()` 或 `sysfs` 讀寫，導致 $T_{\text{os}}$ 占比過高。
   - **建議「下沉 Kernel Driver／`SCHED_FIFO`／協同 MCU」**：僅當 user-space 排程 jitter 實測超標、需要中斷精準回應或硬即時微秒級控制時才導入。
