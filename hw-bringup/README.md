# hw-bringup

嵌入式與硬體專案的**實體接線拓撲梳理、MCU／MPU 模擬環境選型與 Mermaid 硬體架構圖設計** Skill，協助在動手開發與測試前，釐清誰是 Host、誰是 Slave、腳位與電氣邊界怎麼接，或在無實板時選對模擬工具並標出物理盲區。

## 適用與不適用情境

- **適用**：
  - 規劃實體板卡對接、單板 Loopback、PC Host Adapter 接 DUT，需要畫出 **Mermaid 接線架構圖**、Pin-to-Pin 接線表與電氣防呆檢查（電壓域、上拉、共地、Debug/LA 接點）。
  - 無實板時評估 MCU 模擬方式（`Host Stub`、`Wokwi`、`Renode`、`QEMU Cortex-M`）或 MPU 模擬架構（`VM / QEMU + Linux + Yocto` + `i2c-stub`/`vcan`/`tty0tty`/`spi-mockup`）。
- **不適用**：取代原理圖 PCB Layout 審查或直接修改實作程式碼；專案未記載的腳位與電氣規格會先在對話釐清，不憑空猜測。資訊確認後**自動寫入 `doc/hw/<task-slug>-bringup.md`**（或使用者指定路徑）。

## 目錄與檔案

- [SKILL.md](SKILL.md)：定義不猜測腳位原則、Mermaid 圖規範、模擬盲區揭露要求與 3 階段工作流程（線索盤點 → 模式與拓撲釐清 → 產出並自動存檔至 `doc/hw/<task-slug>-bringup.md`）。
- [sim-matrix.md](references/sim-matrix.md)：MCU 模擬器選型矩陣（Host Stub / Wokwi / Renode / QEMU）、MPU/Linux 虛擬匯流排手冊（`i2c-stub` / `spi-mockup` / `vcan` / `tty0tty` / Yocto）與實體電氣防呆檢查表。
- [bringup-template.md](references/bringup-template.md)：涵蓋實體接線、MCU 模擬與 MPU 模擬三類 Mermaid 範本與接線清冊模板。
- [openai.yaml](agents/openai.yaml)：UI 顯示名稱與預設提示詞。

## 怎麼用

```text
用 /hw-bringup 盤點目前專案的 I2C1/I2C2 設定，幫我梳理實體接線怎麼接、誰是 Host 誰是 Slave，並畫出 Mermaid 接線架構圖。
```

```text
用 /hw-bringup 評估這個 STM32 專案在沒有實板時適合用 Wokwi、Renode 還是 Host Stub 模擬，說明各方案限制並產出架構圖。
```

```text
用 /hw-bringup 規劃這個 Yocto Linux MPU 專案在 VM 內的模擬與虛擬匯流排驗證架構。
```

## 與其他 Skill 連動

- **前置探索**：搭配 **`/analyze-code`** 先釐清專案現有程式碼的 PinMux／HAL／Driver 邊界，並讀取 **`LLM_WIKI/`** 協定筆記。
- **任務追蹤**：將 `hw-bringup` 產出的環境配置與「可驗證範圍 vs 物理盲區」直接導入 **`/spec-driven-dev`** 的 `doc/tasks/<task>-tracker.md`，作為 `V01..Vn` 與 `[~] PARTIAL` 解除條件依據。
