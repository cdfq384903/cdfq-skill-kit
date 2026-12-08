# C / C++ Coding Style

本文件定義手寫 C 與 C++ 程式碼的詳細規範。變數前綴與指標 ownership 見 [cpp-hungarian-notation.md](cpp-hungarian-notation.md)；縮寫大小寫見 [acronym-rules.md](acronym-rules.md)；跨語言通用原則見 [core-principles.md](core-principles.md)。

## 1. 適用範圍與優先順序

適用於所有手寫 C/C++ 原始碼、標頭檔、測試、模擬器與內部工具；不直接改寫第三方程式碼、工具生成碼（Protobuf、schema generator 等）或外部 ABI/契約（JSON key、DB schema、IPC/MQTT/HTTP 介面）。

## 2. 語言標準

- 應用程式 C++ baseline 建議為 C++20（或依專案建置設定統一版本）。
- C baseline 為 C99。
- C++ source 使用 `.cpp`，C source 使用 `.c`，header 使用 `.h`（或依專案一致副檔名）。
- 所有 application、library 與 test target 應維持一致的語言標準；引入新語言特性前須確認目標編譯器與 cross-build toolchain 皆支援。

## 3. 檔案格式與結構

- Encoding：UTF-8 without BOM；Line ending：LF。
- Indentation：4 spaces，禁止使用 tab。
- 建議每行不超過 120 characters；不保留 trailing whitespace；檔尾保留一個 newline。
- 一個檔案原則上只有一個主要 class、struct 或明確責任；手寫 C++ 檔名與主要 type 名稱完全一致。
- Header 與 source 使用相同 basename；header 使用 `#pragma once`。
- Internal-only helper 放在 `.cpp` 的 anonymous namespace，避免不必要的 external linkage。

```text
MQTTClientController.h
MQTTClientController.cpp
MessageHandler.h
MessageHandler.cpp
```

## 4. Formatting

### Braces

使用 braces 時採 Allman style。

當控制流程的 body 只有一個簡短且無歧義的 statement 時，可以省略 braces，但 statement 必須放在下一行並正確縮排。

可接受：

```cpp
if (bConnected)
    SendHeartbeat();
```

也可使用 braces：

```cpp
if (bConnected)
{
    SendHeartbeat();
}
else
{
    ScheduleReconnect();
}
```

不使用：

```cpp
if (bConnected) SendHeartbeat();
```

下列情況必須使用 braces：

- Body 有兩個以上 statements。
- Body 包含另一個 `if`、`for`、`while`、`switch` 或其他巢狀控制流程。
- Body 跨越多行，或包含會使控制範圍不清楚的註解、macro、preprocessor directive。
- `if/else` chain 中任一 branch 需要 braces；此時同一 chain 的所有 branch 都使用 braces。
- 未來新增第二個 statement 時，必須先補上 braces。

```cpp
if (bConnected)
{
    UpdateConnectionState();
    SendHeartbeat();
}

if (bConnected)
{
    if (bSyncRequired)
        SendSyncRequest();
}
```

### Spaces

- Binary operator 兩側加一個空白。
- Comma 後加一個空白。
- Control keyword 和 `(` 之間加一個空白。
- Function name 和 `(` 之間不加空白。
- Pointer/reference 符號靠近 type：`Type* ptrValue`、`const Type& value`。

### Statements

- 一行只寫一個 statement。
- 一個 declaration 只宣告一個 variable，並在宣告時立即初始化。
- 避免在單一 expression 中混合多個 side effect。

```cpp
int32_t nDeviceId = 0;
int32_t nRetryCount = 0;
```

不要使用：

```cpp
int32_t nDeviceId, nRetryCount;
```

## 5. Include 規則

`.cpp` 的 include 順序：

1. 對應的 project header。
2. C system headers。
3. C++ standard library headers。
4. Third-party headers。
5. 其他 project headers。

各群組之間空一行；群組內依字母順序排列（若特定 library 有明確順序要求則從其規定）。

```cpp
#include "MQTTClientController.h"

#include <cstdint>
#include <memory>
#include <string>

#include <nlohmann/json.hpp>

#include "MessageHandler.h"
#include "DeviceConfig.h"
```

其他規則：

- Project header 使用雙引號；standard library 與 third-party header 使用角括號。
- Header 必須 self-contained，可在不依賴 include 順序的情況下獨立編譯。
- 不依賴其他 header 的 transitive include；移除已不需要的 include。
- Forward declaration 只在能降低耦合且不影響型別完整性的情況下使用。
- Header 禁止 `using namespace`；`.cpp` 亦避免 file-scope `using namespace`，需要時於最小 scope 使用具體 `using` declaration。

## 6. Namespace

- 所有 project type 應位於明確 namespace（小寫或沿用專案既有命名）。
- 不在 header 將名稱匯入 global namespace。
- `.cpp` internal helper 使用 anonymous namespace；namespace alias 放在最小可用 scope。

## 7. Naming

### Type 與 Function

- Class、struct、enum、type alias：PascalCase。
- Function、method：PascalCase。
- Interface：`I` 加 PascalCase。
- Template type parameter：`T` 或 `T` 加角色名稱。
- Enum value：PascalCase；外部或 generated enum 依原始定義。
- Constant：大寫 `UPPER_SNAKE_CASE`。

```cpp
class MQTTClientController;
struct ConnectionSettings;
enum class ConnectionStatus;
class IConfigProvider;

void SendHeartbeat();
bool IsConnectionOpen() const;

constexpr uint32_t MAX_RETRY_COUNT = 5;
```

### Variable 與縮寫

- Variable 使用輕量匈牙利命名，見 [cpp-hungarian-notation.md](cpp-hungarian-notation.md)。
- 領域縮寫與一般程式縮寫拼法見 [acronym-rules.md](acronym-rules.md)。

## 8. 初始化與 `const`

- 所有 variable 在宣告時初始化；優先使用 brace initialization 避免 narrowing conversion（若會降低可讀性或與 API 不相容，可使用清楚的 constructor syntax）。
- 不會重新指定的 local variable 使用 `const`。
- 不修改物件狀態的 member function 必須標示 `const`。
- Compile-time constant 使用 `constexpr`。
- 不使用 magic number。

```cpp
const int32_t nDeviceId{GetDeviceId()};
constexpr std::chrono::seconds DEFAULT_TIMEOUT{30};
```

## 9. 基本型別與單位

- 協定、資料庫、硬體和 binary layout 使用 fixed-width integer（`int32_t`、`uint64_t` 等）。
- Container size/index 使用相容的 size type；不要無理由轉成 signed `int`。
- 時間與 duration 優先使用 `std::chrono`。
- 數值名稱包含必要單位，例如 `nTimeoutMs`、`dEnergyKWh`、`dPowerW`。
- 不使用 `0/1` 代替 `bool`，除非外部 API 明確要求。
- 使用 `std::byte` 或 `uint8_t` 表示 binary byte，不以 `char` 混用文字與 binary data。
- 所有 narrowing 與 signed/unsigned conversion 必須明確且經過範圍驗證。

## 10. `auto`

當右側能清楚顯示型別、型別冗長或為 structured binding 時，可使用 `auto`：

```cpp
auto itr = mapDevices.find(nDeviceId);
auto sptrHandler = std::make_shared<MessageHandler>();
auto [strHost, nPort] = LoadEndpoint();
```

若讀者無法從右側判斷型別、單位或 ownership，應明確寫出型別；避免 `auto value = GetValue();`。`auto` 不得隱藏 reference、constness 或非預期 copy，range-for 明確使用 `const auto&`、`auto&` 或 value。

## 11. Pointer、Reference 與 Ownership

- `std::unique_ptr` 表示唯一 ownership。
- `std::shared_ptr` 只用於確實需要共享 ownership 的物件；不以 `shared_ptr` 掩蓋尚未釐清的生命週期問題。
- `std::weak_ptr` 用於不延長 shared object 生命週期的 observer。
- Raw pointer 預設為 non-owning，並使用 `ptr` 前綴。
- Reference 表示呼叫期間必須存在且通常不可為 null 的借用。
- 不使用裸 `new`、`delete`；使用 `std::make_unique`、`std::make_shared`。
- 若 pointer 可為 null，函式契約與處理流程必須明確。

## 12. Function Design 與 Attributes

- 一個 function 負責一個主要工作，優先 early return。
- 小型 primitive 與 enum 直接傳值；大型 read-only input 使用 `const T&`；需要修改且不可為 null 的 input/output 使用 `T&`。
- 可缺少結果使用 `std::optional`；多個回傳值使用具名 struct；避免新增 output pointer。
- Boolean query 使用 `Is`、`Has`、`Can`、`Should`；不丟 exception 的嘗試性操作使用 `Try`；event callback 使用 `On`；避免為所有 member 機械式建立 accessor。
- Public API 中有多個 boolean parameter 時，改用 enum 或 options struct。
- 不得忽略具有操作意義的 return value；應被檢查的 function 標示 `[[nodiscard]]`。
- `noexcept` 只用於能保證不拋出 exception 的 function。
- Override 必須標示 `override`；不再允許衍生可標示 `final`。
- 單參數 constructor 預設使用 `explicit`，除非刻意提供 implicit conversion。

## 13. Class Design

- Constructor 完成必要初始化並維持 class invariant，不執行無法控制時間的長時間 background work（需要時使用明確 `Start()`）。
- Destructor 安全釋放資源且不得拋出 exception。
- 優先 Rule of Zero；polymorphic base class 必須有 virtual destructor。
- Data member 必須有明確 ownership 與 thread-safety 策略。
- Member initializer list 的順序必須與 member declaration 順序一致。
- Singleton 只用於真正 process-wide 且生命週期明確的資源；避免 global mutable state。

Class 內建議順序：

1. Public type aliases／nested types。
2. Constructor／destructor。
3. Public methods。
4. Protected methods/data。
5. Private methods。
6. Private data members。

## 14. Enum 與 Cast

- 新增 enum 使用 `enum class`，不依賴隱含 integer 值；external integer 轉 enum 前必須驗證範圍。
- 禁止 C-style cast；必要時依語意使用 `static_cast`、`dynamic_cast`、`const_cast` 或 `reinterpret_cast`。
- `reinterpret_cast` 與 `const_cast` 必須限制在底層 boundary 並附上理由。

## 15. Error Handling 與 Resource Management

- 依性質選擇：可預期失敗用 status/result type、可缺少資料用 `std::optional`、invariant 破壞用 exception、無法安全繼續用 critical log 後終止／安全 shutdown。
- `catch (...)` 只允許在 thread、callback、C ABI 或 process top-level boundary，且不可讓 exception 穿越 C ABI boundary。
- 同一錯誤只在實際處理或決定失敗的位置記錄一次。
- 使用 RAII 管理 file、socket、DB connection、certificate、mutex lock、thread 及第三方 library context；不在多個 object 間隱含轉移 ownership。

## 16. Concurrency 與 Callback / C Boundary

- 每個 thread/worker 必須有明確 owner 負責 stop、喚醒與 join；禁止無管理的 detached thread。
- Worker loop 必須有可觀察停止條件；condition variable 必須搭配 predicate。
- Mutex scope 儘可能短；禁止持鎖執行 network、IPC、file I/O 或 sleep；禁止對 non-recursive mutex 重入。
- 多把 mutex 使用固定 lock order 或 `std::scoped_lock`。
- Atomic 預設 sequential consistency；放寬 memory order 須有量測依據與註解說明。
- 非同步 callback／lambda 捕獲必須確保 object lifetime，不得無條件捕獲 raw `this`。
- Thread boundary 必須攔截 exception，避免 `std::terminate`。
- C callback 的 `void* userdata` 在單一 adapter 驗證轉型；C string 與 buffer 須驗證 null pointer 與長度；ownership 不明的 third-party pointer 不得包成 owning smart pointer。

## 17. 外部協定、版本邊界與持久化

- 同一協定／格式的不同版本（如 `V1`、`V2`）不得依賴隱式互轉；版本轉換集中在 converter/adapter，type alias 標示清楚版本尾碼。
- External payload 進入 domain logic 前驗證必填欄位、型別、range、size 與 enum；generated type 保留原名不直接修改。
- SQL 使用 parameter binding；多步驟更新包在 transaction；persistent enum 有穩定 mapping。

## 18. Comments、Doxygen 與 Logging

- 新增註解與 Doxygen 建議使用英文（或依專案既有語言統一），解釋原因、限制、協定要求與 thread-safety contract，不逐行翻譯程式碼。
- Function 文件須與實際參數、回傳值、exception 與 side effect 一致；修改行為時同步更新。
- Logging 規則依專案 logger 框架與 `logging-style` Skill 執行（`TRACE` 限完整 payload 且須先檢查 level 是否啟用、高頻路徑不放昂貴運算、絕不輸出密碼）。

## 19. 遷移與 Review Checklist

- 風格遷移可依模組、規則或風險分階段進行；高風險問題（密碼外洩、ownership 不明、deadlock、data race、未驗證輸入）優先處理。
- Style-only 遷移不混入 runtime behavior change；改名須同步更新檔名、include、forward declaration、建置設定與測試。

提交前檢查：

- [ ] 變更只涵蓋本次範圍，未誤改 generated code、第三方程式或外部契約？
- [ ] Allman braces、4 spaces、120 chars、header self-contained 且無 `using namespace`？
- [ ] 匈牙利前綴、領域縮寫大小寫與常數／型別命名一致？
- [ ] 變數皆初始化、ownership／nullability／lifetime 明確、無未檢查的 narrowing 或 enum 轉換？
- [ ] Thread 有 owner／stop／join、lock scope 安全且不持鎖阻塞、callback 生命週期安全？
- [ ] 外部輸入已驗證、SQL 用 parameter binding、無密碼外洩或未遮罩 payload？
- [ ] 已執行對應建置、測試與 diff 檢查？
