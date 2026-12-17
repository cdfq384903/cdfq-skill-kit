# 專案命名與縮寫說明範本（`ABBREVIATIONS.md`）

在 C / C++ 專案**初次開發**且根目錄尚無縮寫說明檔時，依專案選定的 Style Profile（`standard` 或 `baremetal-lite`）裁切對應範本，自動於目標專案根目錄建立 `ABBREVIATIONS.md`（若專案另有文件目錄規範並於 `AGENTS.md` 指定路徑則依指定路徑），並隨開發持續補充專案專屬領域縮寫。

## 範本 A：`baremetal-lite`（純 C99 Bare-Metal MCU 專案）

```markdown
# 程式碼命名與縮寫說明（Abbreviations）

本專案採用 **`code-style: baremetal-lite`**（純 C99、輕量匈牙利命名），以精簡前綴辨識變數作用域與基本型態，不改寫原廠 HAL／CMSIS 原生型別與外部協定契約。

## 1. 作用域前綴（Scope Prefixes）

| 前綴 | 含義 | 範例 |
|---|---|---|
| `g_` | 全域變數（應盡量少用，跨檔案共享須注意初始化與臨界區） | `g_bSystemReady` |
| `s_` | 模組／檔案私有靜態變數（`static`）或函式內 `static` | `s_byRxBuf`、`s_nRetryCount` |
| *(無)* | 區域變數或函式參數 | `byPage`、`nLen` |

## 2. 基本型態與指標前綴（Type Prefixes）

| 前綴 | 對應型態與語意 | 範例 |
|---|---|---|
| `b` | 布林值（`bool`），名稱以 `Is`/`Has`/`Can`/`Should` 開頭 | `bIsBusy`、`bTxReady` |
| `by` | 原始位元組／資料 byte（`uint8_t` 代表 raw byte/octet） | `byPageId`、`s_byTxBuf` |
| `ch` | 字元（`char`，僅用於文字字元） | `chDelim` |
| `n` | 一般整數、計數、長度或狀態碼（`int`、`uint8_t`/`uint16_t`/`uint32_t`） | `nLen`、`nRetryCount` |
| `p` | 指標（C99 函式參數／buffer 指標，不取得擁有權） | `pOutBuf`、`pCtx` |
| `psz` | 指向 null-terminated C 字串的指標（邊界用） | `pszTag` |
| `pfn` | C 函式指標（callback / `ops` table 欄位） | `pfnRead` |
| *(全大寫)* | `#define` 常數、`enum` 值或編譯期常數（`UPPER_SNAKE_CASE`） | `I2C_RX_BUF_LEN` |

> **不使用前綴的項目**：`struct`／`enum`／`typedef` 型別名稱、函式名稱、迴圈短索引或原廠 HAL 結構原生欄位。

## 3. 專案與領域專有名詞縮寫（Domain Acronyms）

| 縮寫 | 全稱 / 說明 | 備註 |
|---|---|---|
| `HAL` | Hardware Abstraction Layer | 廠商硬體抽象層 |
| `ISR` | Interrupt Service Routine | 中斷服務常式（嚴禁阻塞） |
| *(待補充)* | *(隨開發新增之協定／模組縮寫，如 CMIS、I2C、DMA)* | — |
```

## 範本 B：`standard`（C++20 / C99 應用與系統專案）

```markdown
# 程式碼命名與縮寫說明（Abbreviations）

本專案採用 **`code-style: standard`**（輕量匈牙利命名），以單一最外層前綴表達變數作用域、基本型態、標準容器或指標所有權，不改寫第三方／協定／DB／JSON 外部契約。

## 1. 作用域前綴（Scope Prefixes）

| 前綴 | 含義 | 範例 |
|---|---|---|
| `m_` | Class / Struct 成員變數 | `m_bConnected`、`m_uptrTransport` |
| `s_` | Class static、檔案 static 或函式內 static | `s_nInstanceCount` |
| `g_` | 全域變數（新程式應盡量避免） | `g_bShutdownRequested` |
| *(無)* | 區域變數與函式參數 | `nDeviceId`、`strUrl` |

## 2. 基本型態前綴（Primitive Prefixes）

| 前綴 | 對應型態與語意 | 範例 |
|---|---|---|
| `b` | 布林值（`bool`） | `bIsConnected`、`bCanReconnect` |
| `by` | 原始位元組（`uint8_t` byte、`std::byte`） | `byPacketHeader` |
| `ch` | 文字字元（`char`） | `chDelimiter` |
| `n` | 一般整數（`int`、`int32_t`、`uint32_t`、`int64_t`） | `nDeviceId`、`nRetryCount` |
| `f` / `d` | 單精度 `float` / 雙精度 `double` | `fCurrentA`、`dPowerLimitW` |
| `str` | 字串（`std::string` / `std::string_view`） | `strConnectionUrl` |

## 3. 容器、Callable 與 Optional 前綴（只標最外層）

| 前綴 | 對應型態 | 範例 |
|---|---|---|
| `arr` / `vec` / `lst` | `std::array` / `std::vector` / `std::list` | `vecTelemetrySamples` |
| `map` / `umap` | `std::map` / `std::unordered_map` | `mapDeviceIdsByGroup` |
| `set` / `uset` | `std::set` / `std::unordered_set` | `usetActiveIds` |
| `stk` / `que` / `deq` | `std::stack` / `std::queue` / `std::deque` | `quePendingEvents` |
| `fn` / `opt` | `std::function` / `std::optional` | `fnCompleted`、`optSessionId` |

## 4. 指標所有權與 C 邊界前綴

| 前綴 | 含義 | 範例 |
|---|---|---|
| `ptr` | Non-owning raw pointer（不負責釋放） | `ptrConfig` |
| `uptr` / `sptr` / `wptr` | `std::unique_ptr` / `std::shared_ptr` / `std::weak_ptr` | `uptrWorkerService` |
| `psz` / `pn32` / `pf` / `pfn` / `h` | 僅限 C API／IPC／callback 邊界（C 字串、指標、函式指標、handle） | `pfnCallback`、`hDevice` |

> **不使用／已淘汰前綴**：不再新增 `c`、`cb`、`i`、`s`、`l`、`ui`、`ul`、`p`、`sz` 與 Win16/32 前綴；`class`/`struct`/`enum`/函式/reference/range-for 元素不加型態前綴；`Id`/`Url`/`Uri`/`Uuid` 在識別字中視為一般單字（例：`nDeviceId`）。

## 5. 專案與領域專有名詞縮寫（Domain Acronyms）

| 縮寫 | 全稱 / 說明 | 備註 |
|---|---|---|
| *(待補充)* | *(隨開發新增之領域／協定縮寫，如 MQTT、TLS、OCPP、CMIS)* | — |
```
