# code-style

跨語言與 C/C++ 的工程風格、命名、資源所有權、並發安全、安全性與 Code Review 標準。撰寫或審查程式碼前會優先對齊目標專案既有設定與 `LLM_WIKI/` 領域詞彙表。

## 適用與不適用情境

- **適用**：新增功能、修復 Bug、明確指定的模組風格遷移、Code Review（涵蓋 C/C++、Python、C#、Go、TypeScript 等）。
- **排除範圍**：第三方程式碼、自動生成碼（Protobuf、OpenAPI、schema generator）與不可變更的外部契約（JSON key、DB schema、IPC/MQTT/HTTP 介面）；差異應隔離在 adapter / boundary layer。

## 目錄與檔案

- [SKILL.md](SKILL.md)：規則優先順序、語言分派邏輯、`LLM_WIKI` 連動規則、工作流程、6 級 Review 優先順序與驗證要求。
- [core-principles.md](references/core-principles.md)：所有語言皆須遵守的通用工程原則（檔案格式、函式設計、資源自動清理、錯誤處理、並發安全、外部邊界、安全性與 Git 紀律）。
- [acronym-rules.md](references/acronym-rules.md)：通用縮寫規則（`Id`/`Url`/`Uri`/`Uuid` 視為單字、避免 `FW`/`DB`/`SHM` 等模糊簡寫、保留標準協定大寫）。
- [cpp-coding-style.md](references/cpp-coding-style.md)：C/C++ 詳細規範（C++20/C99、Allman 大括號、4 spaces、120 字元、Include 順序、`#pragma once`、RAII、Ownership、Concurrency、C callback 邊界與 Checklist）。
- [cpp-hungarian-notation.md](references/cpp-hungarian-notation.md)：C/C++ 輕量匈牙利命名（`b`/`by`/`ch`/`n`/`f`/`d`/`str`、容器前綴、`ptr`/`uptr`/`sptr`/`wptr`、`m_`/`s_`/`g_`）。
- [openai.yaml](agents/openai.yaml)：UI 顯示名稱與預設提示詞。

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

1. **C / C++**：套用 `core-principles.md` + `cpp-coding-style.md` + `cpp-hungarian-notation.md` + `acronym-rules.md`。
2. **Python / C# / Go / TypeScript 等高階語言**：套用 `core-principles.md` + `acronym-rules.md`，並遵循該語言生態慣例（**不套用** C++ 輕量匈牙利前綴）。
3. **Wiki 連動**：實作前先查詢專案內的 `LLM_WIKI/` 與 `llm-wiki/domains/`；開發時若尚未收錄該領域詞彙，先建立標註「初版／待人工確認」的對照文件再命名。涉及寫入或審查 log 時搭配 **`$logging-style`**。
