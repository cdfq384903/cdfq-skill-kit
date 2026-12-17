# resource-audit

針對開發完成後的嵌入式程式碼與測試成果，執行**資源量化（含使用率 `%` 與 `WARN`/`FAIL` 預警紅線）、靜態安全邊界掃描、Soak 壓測穩定度分析、耗時拆解與 DMA／Linux I/O 架構升級決策**，支援 **`mcu-baremetal`** 與 **`mpu-linux`** 雙 Profile，並於評估完成後自動產出報告至 `doc/audit/<target>-audit.md`。

## 適用與不適用情境

- **適用**：
  - **MCU（Bare-Metal / RTOS）**：解析 `.map`、`.su`、`.ld` 量化 Flash / Static RAM / Buffer / Stack 增量與使用率 `%`，檢查無 timeout polling、ISR 阻塞、`malloc`／軟浮點禁忌符號，並彙整 Soak 與 DMA 必要性評估。
  - **MPU（Embedded Linux / Yocto）**：評估執行檔／Rootfs 佔用、Soak 前後 `VmRSS` 與 `/proc/<pid>/fd` 趨勢、FD/Heap 洩漏、blocking I/O timeout／`EINTR`，以及是否需要批次 `ioctl`、下沉 Kernel driver 或調整 RT 排程。
- **不適用**：開發前的唯讀架構導覽（請用 `/analyze-code`）或實體接線／模擬選型規劃（請用 `/hw-bringup`）。

## 目錄與檔案

- [SKILL.md](SKILL.md)：定義雙 Profile、動手前確認資源上限與使用率門檻規則、4 階段評估流程與自動存檔規範。
- [audit-rules.md](references/audit-rules.md)：`WARN`（`80%`）／`FAIL`（`95%`）閾值、MCU/MPU 靜態邊界、Soak 指標與 $T_{\text{total}}$ 拆解／DMA 決策規則。
- [audit-template.md](references/audit-template.md)：`doc/audit/<target>-audit.md` 報告模板（含可直接貼入 `spec-driven-dev` 驗證紀錄的精簡摘要）。
- [audit_scan.py](scripts/audit_scan.py)：純 Python 標準庫確定性掃描工具（解析 GNU `ld` `.map`、GCC `.su`、`.ld`、MPU `/proc` 快照與靜態邊界線索）。
- [openai.yaml](agents/openai.yaml)：UI 顯示名稱與預設提示詞。

## 怎麼用

```text
用 /resource-audit 掃描目前 STM32 build 的 .map 與 .su，搭配這次 100/400 kHz soak 結果幫我做資源、穩定性與 DMA 必要性評估。
```

```text
用 /resource-audit 檢查這支 Yocto Linux I2C daemon 的記憶體上限、FD 洩漏風險、Soak 前後 VmRSS 變化與效能瓶頸。
```

## 與其他 Skill 連動

- **搭配 `spec-driven-dev`**：將自動產出的 `doc/audit/<target>-audit.md` 與精簡摘要直接填入 `doc/tasks/*-tracker.md` 的 Milestone 驗收與「驗證紀錄」；若尚缺實板波形等證據，維持 `[~] PARTIAL`。
- **搭配 `code-style`**：依 `baremetal-lite` 或 `standard` 檢查發現的靜態安全邊界問題。
