# C Bare-Metal Lite 規範（`baremetal-lite`）

專為 **Flash / RAM 受限、無 OS（Bare-Metal）MCU 韌體**（如 STM32 I2C / ADuCM450 I3C 等）設計的精簡版 C 規範。保留 `code-style` 的邊界清晰、安全防呆與可移植精神，同時移除不適合小容量單晶片的 C++20／桌機假設。

> 參考範例基準：純 C99、零動態配置、全靜態對齊緩衝區、ISR 與主迴圈旗標／臨界區分離、薄硬體邊界層。

## 1. 與 `standard` 的核心差異

| 面向 | `standard` | `baremetal-lite` |
|---|---|---|
| 語言與標頭 | C++20 / C99、`#pragma once`、`namespace` | **純 C99**、`#ifndef <FILE>_H` include guard、`static` 模組私有化 |
| 記憶體配置 | RAII、智慧指標、標準容器 | **嚴禁 `malloc`/`free`**，全靜態陣列或 caller 提供 buffer |
| 錯誤處理 | Exception / Result / 完整 error struct | 輕量狀態碼（`uint8_t` / `enum` / HAL status）+ `early return` |
| 多型／解耦 | 介面抽象、依賴注入 | 預設直接呼叫；僅在需切 HAL／Loopback 測試時於邊界用 `static const` `ops` |
| 命名細節 | 完整匈牙利 + 容器前綴 | 保留 `g_` / `s_` + 基本前綴（`b`/`n`/`by`/`p`）或沿用專案一致命名，**不動 HAL 原生型別** |

## 2. 記憶體、Stack 與效能紀律

- **零 Heap**：禁止 `malloc`、`calloc`、`realloc`、`free` 及任何隱性動態配置。
- **保護小 Stack**：
  - 禁止遞迴與深層呼叫鏈。
  - 避免在函式內宣告大型區域陣列（例如 `char line[150]`）；若確需暫存緩衝區，評估改為模組內 `static` 單例緩衝區並標註「不可重入／僅限前景使用」。
  - 超過 8 bytes 的結構體一律以 `const struct *` 傳址，不按值傳遞。
- **硬體對齊**：供給 DMA 或硬體加速器存取的 SRAM 緩衝區（例如 CMIS page buffer），必須加上明確對齊巨集（如 `__attribute__((aligned(4)))` 或編譯器對應語法）並註明原因。
- **避免軟浮點**：無 FPU 的 MCU 禁止在執行路徑使用 `float` / `double`（例如通訊分頻／時序計算改以純整數定點搜尋）。

## 3. ISR 與前景主迴圈邊界

- **ISR 極短原則**：中斷服務常式（ISR）內只做「讀／清旗標、搬運短 FIFO、觸發 DMA、設定狀態／事件」。
  - **嚴禁**在 ISR 內執行長迴圈阻塞等待（如無上限 `while` 或數十萬次 polling）。
  - **嚴禁**在 ISR 內呼叫 `printf`、阻塞式 UART 輸出或長時間延遲。
  - 發生錯誤時應上報錯誤狀態給前景復原，避免在 ISR 內單向永久關閉整個周邊 IRQ（除非明確屬於不可恢復致命故障且有系統處理）。
- **共用狀態保護**：
  - 單一位元組／原子旗標加上 `volatile`。
  - 跨 ISR 與主迴圈讀取的多欄位統計或複合狀態，必須在短臨界區內（關閉對應 IRQ 或 `__disable_irq()`）完成快照，防止撕裂讀（torn read）。
- **有限逾時**：所有硬體狀態輪詢（polling）必須設有 bounded timeout，超時時執行匯流排清理（如 I2C/I3C 發出 `STOP` 或重置周邊狀態）並回報錯誤。

## 4. 硬體抽象與可移植邊界（如 ADI → ST HAL 遷移）

- **協定與記憶體層純淨化**：協定解析、記憶體頁表、狀態機模組（如 CMIS 頁管理）不得直接 `#include` 晶片暫存器或特定廠牌 HAL 標頭，只接收原始位元組陣列與回傳狀態。
- **薄硬體適配層**：將 STM32 `HAL_I2C_*` / LL / GPIO / DMA 呼叫隔離在獨立的板級／周邊驅動檔，不把暫存器細節洩漏給測試流程或上層協調器。
- **不改寫外部契約**：CMSIS / ST HAL / CMSIS-Device 原生 API 名稱、struct 與 macro 不強制套用匈牙利命名。

## 5. 保留的基礎程式碼品質

- 縮排統一 `4 spaces`（不混用 tab）、UTF-8、不留 trailing whitespace。
- 使用 `early return` 降低巢狀；單行不混寫多個敘述與副作用。
- 不使用 magic number：暫存器遮罩、位址、緩衝區長度、逾時次數一律定義具名常數或 `enum`（無號常數加 `u` 後綴）。
- 註解聚焦「為什麼」（硬體勘誤、暫存器讀取順序、對齊需求、不可寫某 bit 的限制），不對顯而易見的賦值寫廢話註解。

## 6. STM32CubeMX／CubeIDE 產生碼保留區

STM32CubeMX／CubeIDE 產生的 `.c`／`.h` 檔案仍屬自動生成碼，但成對的 `/* USER CODE BEGIN <name> */` 與 `/* USER CODE END <name> */` 之間是 ST 官方保留給韌體工程師的手寫擴充點。修改這類檔案時：

- **優先寫入既有保留區**：一般功能開發、初始化與 callback 實作只能放在語意相符的 `USER CODE` 區塊；區塊外的 generated code 不直接修改。
- **保護 marker**：不得刪除、改名、移動、重新排序或破壞 `BEGIN/END` 配對，也不得自行建立 Cube 不認得的同名保留區。
- **依實際模板位置判斷生命週期**：CubeMX 版本、MCU family 與產生選項可能讓區塊位置略有差異；寫入前先閱讀所在函式與相鄰 generated code，不可只依區塊名稱猜測執行時機。
- **重新產碼安全**：調整 `.ioc` 或重新 Generate Code 後，檢查 diff，確認手寫內容仍在正確保留區、沒有被覆寫或重複產生，且保留區外沒有殘留手動修改。
- **需要突破邊界時先停下來**：若必要修正無法放入既有保留區，優先建立獨立手寫模組並由保留區呼叫；仍無法處理時，先向開發者說明再產碼風險與替代方案，不可默默修改 generated code。

`main.c` 常見保留區的用途如下；若實際模板位置與此表不同，以檔案中的執行位置為準：

| 保留區 | 優先放置內容 |
|---|---|
| `USER CODE BEGIN Includes` | 自行引入的專案／模組 header；不重複 Cube 已產生的 include。 |
| `USER CODE BEGIN PV` | 私有模組狀態、TX/RX buffer、flag；能限制在本檔時使用 `static`，ISR 共用旗標依本規範使用 `volatile` 與必要的臨界區。 |
| `USER CODE BEGIN 0` | 本檔私有 helper、HAL callback 與其他需在 `main()` 前定義的手寫函式。較大邏輯優先移至獨立手寫模組。 |
| `USER CODE BEGIN 2` | Cube 完成 `HAL_Init()`、clock 與 `MX_*_Init()` 後的一次性應用／硬體啟動程式；檢查相依周邊已初始化。 |
| `USER CODE BEGIN WHILE` | 主迴圈進入點附近的手寫控制流程；先確認該 Cube 模板中此區塊位於 `while (1)` 之前或之內。 |
| `USER CODE BEGIN 3` | `while (1)` 內反覆執行的應用程式、狀態機與事件處理；不得加入無上限阻塞等待。 |

對新建且完全由工程師維護的 `.c`／`.h` 模組，不需要仿造 `USER CODE` marker；依本規範正常組織，並從產生檔的適當保留區呼叫即可。
