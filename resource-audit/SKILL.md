---
name: resource-audit
description: 嵌入式開發完成後之靜態資源掃描、安全邊界檢查、Soak 穩定性與速度／架構升級（DMA 或 Kernel/Syscall）評估 Skill，支援 mcu-baremetal 與 mpu-linux 雙 Profile。當使用者需要量化 Flash／RAM／Stack／VmRSS／FD 佔用與使用率 %、檢查預警紅線（WARN/FAIL）、評估 Soak 壓測穩定度、拆解交易耗時並決定是否導入 DMA 或調整 Linux I/O 架構時使用。
---

# Resource Audit：資源量化、穩定性與效能審查

針對開發完成後（或 Milestone 驗收期）的嵌入式專案，執行「**靜態資源量化（含使用率 % 與 WARN/FAIL 紅線）→ 安全邊界掃描 → Soak 壓測穩定度 → 耗時拆解與架構升級決策**」，產出結構化評估報告並自動寫入專案檔案。

## 必備參考與工具

- 雙 Profile 評估規則與 DMA／架構決策矩陣：[audit-rules.md](references/audit-rules.md)
- 評估報告輸出範本：[audit-template.md](references/audit-template.md)
- 確定性資源掃描腳本（支援 MCU `.map`/`.su`/`.ld` 與 MPU `/proc`/binary）：[audit_scan.py](scripts/audit_scan.py)

## 雙 Profile 設計

| Profile | 適用目標 | 核心資源指標 | 架構升級決策焦點 |
|---|---|---|---|
| **`mcu-baremetal`** | Bare-Metal / RTOS MCU（如 STM32、ADuCM450） | Flash、Static RAM、Buffer Top-N、Stack (`.su`)、禁用符號（`malloc`/`__aeabi_f*`） | 中斷／Polling vs **導入 DMA** |
| **`mpu-linux`** | Embedded Linux / Yocto MPU（User-space Daemon / Driver） | Binary／Rootfs 空間、Soak 前後 `VmRSS`、FD 數、Thread 數、`.so` 依賴 | User-space `ioctl` vs **批次轉移 / Kernel Driver / `SCHED_FIFO`** |

## 不可違反的界線

1. **評估前必先確認 Profile 與資源／空間上限**：動手掃描或出報告前，必須檢查專案線索並向開發者確認兩件事（並在回覆文字中明確列出選項）：
   - Profile（若未從 `.map`/`.su`/`.ioc` 或 `.dts`/Yocto 明確判定，或 `AGENTS.md` 未設定，先列選項確認）。
   - **本次測試是否設定記憶體／空間／Stack 等資源上限**；若開發者未提供具體數值，先詢問是否依預設流程（優先掃描記憶體與空間占用，並套用 `.ld` 推算或通用預警比例 **`WARN >= 80%`、`FAIL >= 95%` 或 `> 100%`**）。
2. **數據必有工具實測依據，禁止心算或捏造容量**：Flash、RAM、Stack、增量 $\Delta$、使用率 `%` 一律由 `scripts/audit_scan.py` 或真實建置／系統指令取得；若無總容量依據（無 `.ld` 且開發者未提供上限），使用率欄位必須如實標註 `待補容量上限`，絕不可猜測 MCU Flash/RAM 或分區大小。
3. **誠實區分實測範圍與物理盲區**：不把 Host／模擬器 Soak 當作實板 PASS；若實板 Soak 通過但尚缺 Logic Analyzer 波形或完整故障壓測，必須誠實標註剩餘缺口（對應 `spec-driven-dev` 的 `[~] PARTIAL`）。
4. **架構升級決策必須基於耗時拆解**：禁止盲目建議導入 DMA 或改寫 Kernel Driver；必須先拆解 $T_{\text{total}} = T_{\text{wait}} + T_{\text{bus}} + T_{\text{cpu/os}}$ 並說明瓶頸來源。
5. **釐清上限後自動存檔**：完成評估後，**自動將完整報告寫入 `doc/audit/<target>-audit.md`**（若專案無 `doc/audit/` 目錄則自動建立；若使用者另有指定路徑則依指定路徑），並在對話輸出可直接貼入 `spec-driven-dev` 驗證紀錄的精簡摘要。

## 4 階段工作流程

### 階段 0｜盤點專案線索與偵測 Profile
1. 檢查目標專案與 `AGENTS.md` 是否已有 `resource-audit: mcu-baremetal` 或 `mpu-linux`：
   - **MCU 線索**：`.map`、`.su`、`.ld`、`.ioc`、`arm-none-eabi-*`。
   - **MPU 線索**：Yocto `.manifest` / recipes、`.dts`、Linux `i2c-dev` / `spidev` / `systemd` service、`/proc/<pid>/status` 快照。
2. 盤點可用的 baseline 產物（如前一版 `.map` 或先前 `/proc` 快照）及實測／Soak log。

### 階段 1｜停下來確認資源上限與預警門檻（動手前必問）
在執行正式評估與判定紅綠燈前，先向開發者確認（若已有明確數值與條件可直接沿用）：
- **選項 A｜套用開發者指定上限**：請開發者提供目標上限（`mcu-baremetal`：Flash 上限／扣除 Bootloader 後可用空間、RAM 上限、預留 Stack 上限；`mpu-linux`：Rootfs/Storage 分區上限、Max `VmRSS`、Max FD 數）與自訂預警比例。
- **選項 B｜採用預設記憶體與空間掃描**：由工具優先掃描記憶體與空間占用（若存在 `.ld` 則自動讀取 `FLASH` / `RAM` / `_Min_Stack_Size` 並請開發者確認是否扣除保留區），套用預設門檻：**`< 80%` 為 `PASS`、`>= 80%` 為 `WARN`、`>= 95%` 或 `> 100%` 為 `FAIL`**；若無總容量基準則報告實測 bytes／KB 與增量 $\Delta$，使用率標註待補上限。

### 階段 2｜執行量化掃描與 4 維度分析
1. **執行確定性掃描**：
   - MCU：
     ```bash
     python3 <skill-dir>/scripts/audit_scan.py mcu --map <app.map> [--su-dir <build_dir>] [--ld <linker.ld>] [--baseline-map <prev.map>] [--src-dir <src>] [--max-flash <val>] [--max-ram <val>] [--max-stack <val>]
     ```
   - MPU：
     ```bash
     python3 <skill-dir>/scripts/audit_scan.py mpu [--binary <bin>] [--proc-before <f1>] [--proc-after <f2>] [--manifest <img.manifest>] [--src-dir <src>] [--max-storage <val>] [--max-rss <val>] [--max-fd <n>]
     ```
2. **依 [audit-rules.md](references/audit-rules.md) 完成 4 維度評估**：
   - **維度 1｜資源量化**：列出各資源實測值、增量 $\Delta$、**使用率 `%`** 與 **`PASS`／`WARN`／`FAIL`** 狀態，以及 Top-N Buffer／Stack 函式。
   - **維度 2｜靜態安全邊界**：結合腳本線索與實際讀碼（`檔案:行號`），確認無未設 timeout 之 polling、ISR 禁忌（MCU）或 FD/Heap 洩漏、缺 `EINTR`/timeout（MPU）。
   - **維度 3｜Soak 壓測穩定度**：彙整 Host/模擬器 vs 實板壓測輪數、異常數、$\Delta \text{RSS}$ / $\Delta \text{FD}$（MPU）、以及尚缺的儀器證據（如 Logic Analyzer 波形）。
   - **維度 4｜速度拆解與架構升級決策**：依 $T_{\text{total}} = T_{\text{wait}} + T_{\text{bus}} + T_{\text{cpu/os}}$ 判斷瓶頸，明確給出「維持現狀」或「建議導入 DMA／批次 ioctl／Kernel 下沉／RT 排程」的量化依據。

### 階段 3｜自動寫入報告並銜接 `spec-driven-dev`
1. 依 [audit-template.md](references/audit-template.md) 將完整報告**自動寫入 `doc/audit/<target>-audit.md`**。
2. 在對話中回覆關鍵量化表（含 **使用率 `%`** 與 **`PASS`／`WARN`／`FAIL`** 狀態）、DMA／架構結論、剩餘證據缺口，以及一段可直接貼入 `doc/tasks/*-tracker.md`「驗證紀錄」的精簡摘要。
