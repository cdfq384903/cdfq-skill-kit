# C / C++ 輕量匈牙利命名規範

本文件定義手寫 C/C++ 程式碼的輕量匈牙利命名規範，與 [cpp-coding-style.md](cpp-coding-style.md) 及 [acronym-rules.md](acronym-rules.md) 搭配使用。

> 僅適用於 C / C++。Python、C#、Go、TypeScript 等高階語言依其各自生態命名慣例，不使用本規範的型態前綴。

## 1. 適用範圍

適用於手寫 C/C++ 原始碼與標頭檔的新增識別字及重構遷移；不直接改寫第三方程式碼、工具生成碼（Protobuf、schema 等）、外部函式庫要求的 callback signature 與結構欄位，以及 JSON key、DB 欄位、IPC 名稱等外部契約。

## 2. 設計原則

輕量匈牙利命名只表達能快速提升閱讀性的資訊：

- 基本值的主要型態。
- 標準容器的最外層型態。
- 指標的所有權語意。
- 變數的作用域。

名稱本身仍必須表達業務意義，前綴不能取代清楚的名稱。

推薦：

```cpp
int32_t nDeviceId;
std::string strTransactionId;
std::vector<TelemetrySample> vecTelemetrySamples;
std::unique_ptr<FirmwareUpdateService> uptrFirmwareService;
```

不推薦：

```cpp
int32_t nValue;
std::string strData;
std::vector<TelemetrySample> v;
std::unique_ptr<FirmwareUpdateService> ptr;
```

## 3. 識別字基本形式

區域變數與參數使用：

```text
<type-prefix><PascalCaseSemanticName>
```

成員、靜態與全域變數在型態前綴之前加上作用域前綴：

```text
<scope-prefix><type-prefix><PascalCaseSemanticName>
```

例如：

```cpp
bool bConnected;
int32_t nDeviceId;
std::string strConnectionUrl;

bool m_bConnected;
uint32_t s_nInstanceCount;
std::atomic<bool> g_bShutdownRequested;
```

## 4. 基本型態前綴

### `b`：布林值

用於 `bool`，名稱應能讀成是非問題，優先使用 `Is`、`Has`、`Can`、`Should` 等語意：

```cpp
bool bIsConnected;
bool bHasInitialized;
bool bCanReconnect;
bool bShouldNotify;
```

### `by`：原始位元組

只用於代表 byte/octet 的 `uint8_t`、`std::byte` 或相同性質資料。若 `uint8_t` 實際代表一般數字、計數或識別碼，仍使用 `n`。

```cpp
uint8_t byPacketHeader;
std::byte byFlagByte;
uint8_t nRetryCount;
```

### `ch`：字元

用於代表文字字元的 `char`。不使用 `c`、`cb` 等重複前綴。

```cpp
char chDelimiter;
```

### `n`：整數

用於一般 signed、unsigned 與 fixed-width integer。Signedness 與位元寬度由實際 C++ 型態表達，不再使用 `i`、`s`、`l`、`ui` 或 `ul` 編碼。

```cpp
int nStatus;
int32_t nDeviceId;
uint32_t nRetryCount;
int64_t nEnergyWh;
```

### `f`：單精度浮點數 / `d`：雙精度浮點數

```cpp
float fCurrentA;
double dPowerLimitW;
double dEnergyKWh;
```

### `str`：C++ 字串

主要用於 `std::string`。`std::string_view` 可使用 `str...View` 表達非擁有 view。

```cpp
std::string strTransactionId;
std::string strConnectionUrl;
std::string_view strActionView;
```

## 5. 標準容器前綴

容器只標示最外層型態，不疊加所有元素型態。

- `arr`：`std::array` 或語意明確的固定陣列。
- `vec`：`std::vector`。
- `lst`：`std::list`。
- `map`：`std::map`。
- `umap`：`std::unordered_map`。
- `set`：`std::set`。
- `uset`：`std::unordered_set`。
- `stk`：`std::stack`。
- `que`：`std::queue`。
- `deq`：`std::deque`。

巢狀型態仍只使用最外層前綴：

```cpp
std::vector<std::shared_ptr<MessageHandler>> vecHandlers;
std::map<std::string, std::vector<int32_t>> mapDeviceIdsByGroup;
```

不要寫成 `vecSptrHandlers` 或 `mapStrVecNDeviceIds`。

## 6. Callable 與 Optional

- `fn`：`std::function` 或語意等同 function object 的變數（原始 C function pointer 使用邊界限定的 `pfn`）。
- `opt`：`std::optional<T>`。

```cpp
std::function<void()> fnCompleted;
std::optional<int32_t> optSessionId;
```

## 7. 指標與所有權

指標前綴優先表達所有權：

- `ptr`：Non-owning raw pointer（變數不負責刪除或釋放；若需擁有所有權應改用智慧指標）。
- `uptr`：`std::unique_ptr`。
- `sptr`：`std::shared_ptr`。
- `wptr`：`std::weak_ptr`。

```cpp
IConfigProvider* ptrConfig = nullptr;
std::unique_ptr<WorkerService> uptrWorkerService;
std::shared_ptr<MessageHandler> sptrHandler;
std::weak_ptr<Connection> wptrConnection;
```

Reference 的借用關係已由函式 signature 表達，不加 `ref` 或 `r` 前綴：

```cpp
void UpdateProfile(DeviceProfile& profile);
void SendMessage(const Message& message);
```

## 8. 作用域前綴

- `m_`：instance member。
- `s_`：class static、translation-unit static 或函式內 static。
- `g_`：global variable（新程式應盡量避免）。

`constexpr` 或 namespace/class constant 不使用型態前綴，使用大寫 `UPPER_SNAKE_CASE`：

```cpp
constexpr uint32_t MAX_RETRY_COUNT = 5;
constexpr std::chrono::seconds DEFAULT_TIMEOUT{30};
```

## 9. C、IPC 與底層第三方邊界

以下前綴只允許在 C API、IPC、共享記憶體、第三方 callback 或底層 buffer 邊界使用：

- `psz`：指向 null-terminated C string 的指標。
- `pn32`：指向 `int32_t` 的指標。
- `pf`：指向 `float` 的指標。
- `pfn`：原始 C function pointer。
- `h`：真正的 opaque handle。

一般 C++ 業務邏輯優先使用 reference、`std::span`、`std::optional` 或回傳物件。

## 10. 不採用或停止新增的前綴

Win16/Win32 歷史前綴（`cr`、`cx`、`cy`、`dw`、`w`、`lp`、`np`、`lpsz`、`lpfn`、`hwnd`、`hr`）不納入一般命名（除非位於必須保留的 Windows interop 邊界）。

下列模糊或重複前綴不再新增：

```text
c, cb, i, s, l, ui, ul, p, pn, pstr, pp, sz
```

替代方式：

- `c`、`cb` → `ch` 或 `by`
- `i`、`s`、`l`、`ui`、`ul` → `n`
- `p` → `ptr`、`uptr`、`sptr` 或 `wptr`
- `sz` → 一般字串用 `str`；C string pointer 邊界用 `psz`

## 11. 不需要型態前綴的識別字

- Class、struct、enum、type alias 與 template parameter。
- Domain object 或第三方型別的 value object（不寫 `objConfig`、`enumStatus`）。
- Function、method 與 namespace。
- Iterator、range-for element 及語意清楚的短 lambda 區域變數。

```cpp
DeviceProfile deviceProfile;
ConnectionStatus connectionStatus;

for (const auto& message : vecMessages)
{
    ProcessMessage(message);
}
```

## 12. 遷移與 Review Checklist

- 大範圍改名應獨立提交並同步更新宣告、定義、呼叫端、include、建置設定與測試，不混入功能修改。
- [ ] 變數名稱同時表達型態與業務意義，且只保留最外層單一前綴？
- [ ] Raw pointer 為 non-owning；`uptr`/`sptr`/`wptr` 與 `m_`/`s_`/`g_` 使用正確？
- [ ] `psz`/`pn32`/`pf`/`pfn`/`h` 只出現在底層邊界，且未引入已淘汰前綴？
