# 縮寫與領域名詞規範

本文件定義程式碼識別字、檔名、註解與技術文件中縮寫的使用與大小寫原則。

## 1. 核心原則

1. **領域與標準協定縮寫**：使用其正式或專案公認的拼法（例如 `MQTT`、`TLS`、`HTTP`、`RPC`、`JSON`、`DBus`）。
2. **一般程式縮寫**：視為普通單字（依該語言命名慣例套用 PascalCase / camelCase / snake_case），避免連續大寫字母造成閱讀困難。
3. **專案專屬領域縮寫**：若專案屬於特定產業或協定領域，應先查詢該領域在 `llm-wiki/domains/<領域>/` 或專案詞彙表中的正式縮寫與展開規則（如充電協定之 `OCPP`、`EVSE`、`CSMS`、`ISO15118`）；若開發時發現尚無對應記錄，應先建立一版「初版／待人工確認」詞彙對照再進行命名。

不改寫第三方 API、工具生成碼（Protobuf / schema）、JSON key、DB 欄位、IPC 名稱與其他外部契約。

## 2. 常見標準與傳輸縮寫

在 PascalCase / camelCase 組合（如 C++、C#、TypeScript、Go）中保留正式拼法：

- **傳輸與序列化**：`HTTP`、`HTTPS`、`WS`、`WSS`、`TLS`、`TCP`、`UDP`、`MQTT`、`RPC`、`JSON`、`XML`、`SQL`、`DBus`（一般文章可寫作 D-Bus）。
- **憑證與安全**：`OCSP`、`CSR`、`CA`（只在憑證語境明確時使用）、`MAC`（用於 MAC address）。

C++ / C# 範例：

```cpp
class MQTTClient;
class DBusServer;
class TLSContext;
class RPCMessage;

bool bUsingTLS;
std::string strWSSUrl;
void ParseJSONPayload();
```

Python / `snake_case` 語言範例（依語言慣例統一小寫）：

```python
tls_context
wss_url
parse_json_payload()
```

## 3. 一般程式縮寫視為單字

以下一般程式縮寫不採全大寫，而視為單字：

- `Id`（identifier）
- `Url`（Uniform Resource Locator）
- `Uri`（Uniform Resource Identifier）
- `Uuid`（Universally Unique Identifier）

推薦（PascalCase / camelCase 語言）：

```cpp
int32_t nDeviceId;
std::string strConnectionUrl;
std::string strStorageUri;
std::string strRequestUuid;

int32_t GetDeviceId() const;
bool IsInvalidUrl(const std::string& strUrl);
```

不推薦：

```cpp
int32_t nDeviceID;
std::string strConnectionURL;
std::string strStorageURI;
std::string strRequestUUID;
```

Python 對應使用 `device_id`、`connection_url`、`storage_uri`、`request_uuid`。

## 4. 避免使用模糊的內部簡寫

新程式碼在名稱不會過長時，應優先展開以下容易在不同語境混淆的簡寫：

- `FW` → `Firmware`
- `DB` → `Database`
- `SHM` → `SharedMemory`
- `CP` / `LC` 等過短縮寫 → 使用完整領域名稱（例如 `ChargePoint`、`LocalController`）
- `CA` → 非 Certificate Authority 語境時必須展開

若既有外部 library 或 API 已使用該縮寫，呼叫端維持其原始名稱。

## 5. 架構角色與版本尾碼

- **架構角色縮寫**（專案採用時維持統一大寫）：`DAO`、`DTO`、`VO`（例如 `DAOUserProfile`、`DTOTransactionQueue`，不混用 `Dao` / `Dto`）。
- **版本名稱**：技術文件、log 與顯示文字使用正式版本（如 `v2.0.1`、`API v2`）；型別或類別尾碼採精簡一致格式（例如 `V1`、`V201`），不要在 type suffix 與 enum value 之間混用不同規則。

## 6. 註解、Log 與文件

- 一般文件第一次出現非常識性縮寫時，先寫全名再附縮寫，例如 `Online Certificate Status Protocol (OCSP)`，後續再直接使用縮寫。
- Log 訊息使用正式縮寫，不得為了縮短訊息自行發明縮寫（避免 `conn ok`、`cert chk fail` 等碎片用語）。
