# 資源、穩定性與效能評估報告範本（`doc/audit/<target>-audit.md`）

依目標 Profile（`mcu-baremetal` 或 `mpu-linux`）選填對應欄位；使用率 `%` 與 `PASS`／`WARN`／`FAIL` 必須有腳本或實測數據根據。

```markdown
# <專案／目標名稱> 資源、穩定性與效能評估報告

## 1. 評估基準與資源上限設定

- **目標 Profile**：`mcu-baremetal` / `mpu-linux`
- **目標平台與版本**：[例：STM32G474RE @ 170 MHz / Commit `abc1234` ／ i.MX8MP Yocto Kirkstone]
- **資源上限來源**：[開發者指定 ／ Linker Script `.ld` 自動推算 ／ 預設通用預警比例（`WARN >= 80%`, `FAIL >= 95%`）]
- **基線比較對象**：[例：`baseline.map` / 壓測前 `/proc/<pid>/status` ／ 無基線]

## 2. 靜態／執行期資源量化

> 預警規則：`< 80%` = `PASS`；`80%–94.9%` = `WARN`；`>= 95%` 或 `> 100%` = `FAIL`；無總容量基準時寫 `N/A (待補容量上限)`。

| 資源項目 | 實測值 | 基線增量 $\Delta$ | 容量上限 | 使用率 `%` | 狀態 | 備註 |
|---|---|---|---|---|---|---|
| Flash（`.text+.rodata+.data`） | `[bytes / KB]` | `[+X B]` | `[bytes / KB]` | `[XX.X%]` | `PASS/WARN/FAIL` | [...] |
| Static RAM（`.data+.bss`） | `[bytes / KB]` | `[+X B]` | `[bytes / KB]` | `[XX.X%]` | `PASS/WARN/FAIL` | [...] |
| Worst-Case Stack（`.su` / 預留） | `[bytes]` | `[+X B]` | `[bytes]` | `[XX.X%]` | `PASS/WARN/FAIL` | [...] |
| *(MPU)* `VmRSS` / Storage | `[MB / KB]` | `[+X KB]` | `[MB / KB]` | `[XX.X%]` | `PASS/WARN/FAIL` | [...] |
| *(MPU)* FD 數量 | `[count]` | `[+0]` | `[limit]` | `[XX.X%]` | `PASS/WARN/FAIL` | [...] |

### Top-N 資源佔用與禁忌符號檢查
- **大型 Buffer／物件 Top-N**：[列出 `.bss`/`.data` 前幾大 buffer 與尺寸，例：`g_cmisPageBuf (2048 B)`]
- **Stack 最深函式 Top-N（`.su`）**：[列出前幾大函式與 `static`/`dynamic` 屬性]
- **禁忌符號掃描**：[例：未檢出 `_sbrk`/`malloc` 與軟浮點 `__aeabi_f*`；或列出發現位置]

## 3. 靜態安全邊界掃描

| 檢查項目 | 結果 | 依據位置（`檔案:行號`）或說明 |
|---|---|---|
| *(MCU)* 無界 Polling / 缺 Timeout | `PASS/WARN/FAIL` | [...] |
| *(MCU)* ISR 阻塞／`printf`／臨界區 | `PASS/WARN/FAIL` | [...] |
| *(MPU)* FD / Heap 釋放與 Error Path | `PASS/WARN/FAIL` | [...] |
| *(MPU)* Blocking I/O Timeout / `EINTR` / `SIGTERM` | `PASS/WARN/FAIL` | [...] |

## 4. 穩定性與 Soak 壓測評估

| 測試層級 | 環境與條件 | 輪數 / 時長 | 失敗 / Timeout | 平均與最大耗時 | 狀態 |
|---|---|---|---|---|---|
| Host / 模擬器 Soak | [...] | `[1024 輪]` | `0 / 0` | `[...]` | `PASS` |
| 實板壓測（低速／預設） | [...] | `[200 輪 @ 100 kHz]` | `0 / 0` | `[avg 54.5 ms]` | `PASS` |
| 實板壓測（高速／極限） | [...] | `[50 輪 @ 400 kHz]` | `0 / 0` | `[avg 50.9 ms]` | `PASS / 缺波形` |

- *(MPU 若適用)* **Soak 前後系統健康**：`ΔVmRSS = ...`、`ΔFD = ...`、`dmesg/journalctl` 異常數 `= 0`。
- **剩餘證據缺口（物理／儀器盲區）**：[例：400 kHz 實板尚缺 Logic Analyzer 波形擷取，對應 `spec-driven-dev` 維持 `[~] PARTIAL`。]

## 5. 速度拆解與架構升級決策

- **耗時拆解**：$T_{\text{total}} = T_{\text{wait}} + T_{\text{bus}} + T_{\text{cpu/os}}$
  - $T_{\text{wait}}$：`[例：3 × 12 ms = 36 ms（換頁等待，約 70%）]`
  - $T_{\text{bus}}$：`[例：... ms]`
  - $T_{\text{cpu/os}}$：`[例：... ms]`
- **架構決策**：**`[維持現狀（不上 DMA / 維持 User-space ioctl）]`** 或 **`[建議導入 DMA / 批次 I2C_RDWR / 下沉 Kernel]`**
  - 理由：[量化說明瓶頸歸因與複雜度取捨]

## 6. 可直接貼入 `spec-driven-dev` 驗證紀錄之摘要

```text
日期：YYYY-MM-DD
任務：<Milestone / Vxx> 資源、穩定性與速度審查
Commit 或 Working Tree 參考：<sha / branch>
環境：<目標硬體與 toolchain>
測試指令或硬體配置：<audit_scan.py 與 soak 條件>
觀察結果：Flash=<...> (<%>) [<狀態>], RAM=<...> (<%>) [<狀態>], Stack=<...> (<%>) [<狀態>]; Soak <輪數> 零錯誤; <DMA/架構決策摘要>
證據檔案或 Test Name：doc/audit/<target>-audit.md
剩餘限制：<例如仍缺 Logic Analyzer 實板波形>
```
```
