# code-style

跨語言與 C/C++ 的工程風格、命名、資源所有權、並發安全、安全性與 Code Review 標準。撰寫或審查程式碼前會優先對齊目標專案既有設定與 `LLM_WIKI/` 領域詞彙表。

## 適用與不適用情境

- **適用**：新增功能、修復 Bug、明確指定的模組風格遷移、Code Review（涵蓋 C/C++、Python、C#、Go、TypeScript 等）。
- **排除範圍**：第三方程式碼、自動生成碼（Protobuf、OpenAPI、schema generator）與不可變更的外部契約（JSON key、DB schema、IPC/MQTT/HTTP 介面）；差異應隔離在 adapter / boundary layer。

## 目錄與檔案

- [SKILL.md](SKILL.md)：Style Profile 檢查（`standard` vs `baremetal-lite`）、規則優先順序、語言分派邏輯、`LLM_WIKI` 連動規則與驗證要求。
- [core-principles.md](references/core-principles.md)：所有語言皆須遵守的通用工程原則（檔案格式、函式設計、資源自動清理、錯誤處理、並發安全、外部邊界、安全性與 Git 紀律）。
- [baremetal-lite.md](references/baremetal-lite.md)：**精簡版 Bare-Metal C 規範**（純 C99、零 `malloc`、保護小 stack／Flash、ISR 與主迴圈邊界、薄 HAL 適配層）。
- [acronym-rules.md](references/acronym-rules.md)：通用縮寫規則（`Id`/`Url`/`Uri`/`Uuid` 視為單字、避免 `FW`/`DB`/`SHM` 等模糊簡寫、保留標準協定大寫）。
- [cpp-coding-style.md](references/cpp-coding-style.md)：C/C++ 詳細規範（C++20/C99、Allman 大括號、4 spaces、120 字元、Include 順序、`#pragma once`、RAII、Ownership、Concurrency、C callback 邊界與 Checklist）。
- [cpp-hungarian-notation.md](references/cpp-hungarian-notation.md)：C/C++ 輕量匈牙利命名（`b`/`by`/`ch`/`n`/`f`/`d`/`str`、容器前綴、`ptr`/`uptr`/`sptr`/`wptr`、`m_`/`s_`/`g_`）。
- [abbreviations-template.md](references/abbreviations-template.md)：C/C++ 專案根目錄 `ABBREVIATIONS.md` 範本（`standard` 與 `baremetal-lite` 雙版本，供初次開發時自動建立）。
- [openai.yaml](agents/openai.yaml)：UI 顯示名稱與預設提示詞。

## standard（詳細版）vs baremetal-lite（精簡版）差異比較

| 比較項目 | `standard`（詳細版） | `baremetal-lite`（精簡版） |
|---|---|---|
| **適用專案** | 桌機、伺服器、Linux Embedded、OS 上層 C++/Python/C# 應用 | 無 OS、Flash/RAM 受限的 Bare-Metal MCU（如 STM32 I2C、ADuCM450） |
| **語言與標頭** | C++20 / C99、`#pragma once`、`namespace` | 純 **C99**、`#ifndef <FILE>_H`、模組內全面 `static` |
| **記憶體與 Stack** | RAII、`std::unique_ptr`、`std::vector` / `std::string` | **嚴禁 `malloc`/`free`**，全靜態固定陣列、明示 DMA 對齊、避開大區域陣列與軟浮點 |
| **錯誤處理** | Exception / Result / 完整 error struct | 輕量回傳碼（`uint8_t` / `enum` / HAL status）+ `early return` |
| **解耦與多型** | 介面抽象、依賴注入、`std::function` | 預設直接呼叫；僅在跨 HAL／Loopback 邊界使用 `static const` `ops` |
| **ISR 與時序安全** | Lock / Mutex / Atomic / Worker thread 生命週期 | **ISR 極短非阻塞**（禁長 polling／UART 輸出），共用統計採短臨界區快照 |
| **命名慣例** | 完整輕量匈牙利 + 容器/智慧指標前綴（`vec`、`uptr`、`m_`） | 保留 `g_` / `s_` + 基本型態前綴（`b`/`n`/`by`/`p`），**不改寫 HAL 原生型別** |

- **兩者共同保留的核心精神**：模組邊界清楚、`early return`、禁止 magic number、polling 必有 timeout、所有外部輸入先驗證大小與邊界、不忽略錯誤碼、嚴禁硬編碼密碼。

### 寫法直覺對比（以模組設定／狀態為例）

- **`standard`（C++ 應用層）**：
  ```cpp
  class I2cDeviceService
  {
  public:
      explicit I2cDeviceService(std::unique_ptr<II2cTransport> uptrTransport);
      Result<void> ReadRegister(uint8_t byRegAddr, std::span<uint8_t> spanOut);
  private:
      std::unique_ptr<II2cTransport> m_uptrTransport;
  };
  ```
- **`baremetal-lite`（MCU Bare-Metal C99）**：
  ```c
  /* 靜態對齊緩衝 + 薄 HAL 邊界，零 malloc、ISR 不阻塞 */
  static uint8_t s_byRxBuf[I2C_RX_BUF_LEN] CMIS_ACC_ALIGN;
  uint8_t I2cTargetReadPage(uint8_t byPage, uint8_t *pOutBuf, uint8_t nLen);
  ```

## Style Profile 設定（專案開始前先決定）

在目標專案根目錄的 `AGENTS.md`（或 `GEMINI.md`）加入以下設定，Agent 就會自動依設定執行；若未設定且對話未指定，動手前會先詢問：

```markdown
## Style Profile
- code-style: baremetal-lite    # 或 standard
- logging-style: baremetal-lite # 或 standard
```

## 怎麼用

```text
依 $code-style 幫我實作這支 C++ 模組，注意 pointer ownership、Allman 格式與執行緒安全。
```

```text
依 $code-style 幫我把這段 Python 服務重構，強化外部輸入驗證與錯誤處理。
```

```text
用 $code-style 幫我 review 目前的 git diff，按正確性、安全、並發與風格依序回報。
```

## 語言分派與 Wiki 連動

1. **C / C++（`standard`）**：套用 `core-principles.md` + `cpp-coding-style.md` + `cpp-hungarian-notation.md` + `acronym-rules.md`。
2. **C Bare-Metal（`baremetal-lite`）**：套用 `core-principles.md`（排除 OS／動態記憶體假設）+ `baremetal-lite.md` + `acronym-rules.md`，並參考 `cpp-hungarian-notation.md` 基本前綴精神。
3. **Python / C# / Go / TypeScript 等高階語言**：套用 `core-principles.md` + `acronym-rules.md`，並遵循該語言生態慣例（**不套用** C++ 輕量匈牙利前綴）。
4. **Wiki 與縮寫說明連動**：實作前先查詢專案內的 `LLM_WIKI/` 與 `llm-wiki/domains/`；C / C++ 專案初次開發時若根目錄尚無 `ABBREVIATIONS.md`，會自動依選定的 Profile 建立輕量匈牙利前綴＋領域縮寫說明檔（後續開發同步補充）。涉及寫入或審查 log 時搭配 **`$logging-style`**。
