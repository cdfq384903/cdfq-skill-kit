# Logging Style — Bare-Metal Lite 規範（`baremetal-lite`）

專為 **Flash / RAM 極小、強調時序與低功耗的 Bare-Metal MCU 韌體**（如 STM32 I2C / ADuCM450）設計的精簡版 Logging 規範。保留結構化可腳本解析、等級分級、通訊邊界方向、One Boundary One Log 與機密保護的核心精神，並省略吃 Flash 的檔名／行號／函式名與強制英文長句，大幅壓低字串、Stack 與 CPU／UART 開銷。

## 1. 與 `standard` 的核心差異

| 面向 | `standard` | `baremetal-lite` |
|---|---|---|
| 固定前綴 | ISO 8601 微秒時間戳 + `[PID:TID]` + `File:Line Func` | **預設強制 `<tick_ms>`**（如 `%07lu` 相對毫秒）+ 單字元 Level；省略 PID/TID 與檔名／行號／函式名 |
| Context 結構 | `[key:value, key:value]` | `[key:val,key:val]`（緊湊）或 `[key:val, key:val]`（非緊湊），依專案確認後統一 |
| Message / 方向 | **必填**英文句子（含 `==>`／`<==`／`<==>`） | **Message 為 Optional**；通訊邊界**同時保留 KV 與 `==>`／`<==`／`<==>`** |
| 等級設計 | 6 級（`TRACE`–`CRITICAL`） | **4 級精簡**（`E` / `W` / `I` / `D`），編譯期可裁切 |
| 輸出時機 | 非同步 / 背景 logger thread | **僅限前景（main loop）**；ISR 嚴禁直接印 log |

## 2. 兩種輸出格式（依 MCU 資源選用）

### 格式 A（預設推薦）：時間戳＋精簡 Context＋可選方向／訊息
保留與 `standard` 相容的 `[key:val,...]` 結構化視野與腳本自動解析能力，同時壓低空間與傳輸成本：

```text
<tick_ms> <L> [<key>:<val>,...] [方向|<Message>]
```

#### 各欄位規範

1. **時間戳（預設強制 `<tick_ms>`）**：
   - 預設必須輸出開機起算相對毫秒 `<tick_ms>`（建議固定寬度如 `%07lu`，例：`0001245`），方便追蹤事件時間差與毫秒級時序。
   - **例外**：**僅在 MCU 具備電池供電 RTC 且為離線記錄（例如寫入內部 Flash 或 SD 卡、無 PC 端即時補時間戳）時，才可改用 `YYYYMMDDHHMMSS`**（例：`20261215110925`）。

2. **等級 `<L>`**：單字元 `E`（Error）、`W`（Warn）、`I`（Info）、`D`（Debug）。

3. **省略欄位**：
   - 砍掉 `<PID>:<TID>`（Bare-Metal 無 OS process/thread）。
   - 砍掉 `<SourceFile>:<Line> <Function>`（避免 `__FILE__` 與 `__func__` 字串塞爆 `.rodata` Flash 與拉長 UART 傳輸）；改由 `[mod:...]` 與具區辨性的關鍵欄位（如 `at`、`st`、`err`）定位。

4. **Context `[key:val,...]`（兩種緊湊度皆允許，須與使用者確認）**：
   - 維持小寫短 `key`（如 `mod`、`app`、`op`、`dir`、`addr`、`st`、`err`、`at`），用冒號 `:` 連接鍵值，第一欄通常放 `mod:<模組>`（2–6 字元）。
   - **數值衛生**：為避免破壞外層 `[key:val,...]` 解析，value 內不可含空白、方括號、換行或未跳脫逗號／冒號（例如複合 bytes 可寫成 `rx:01.54` 或 `rx:01-54`，多計數器可寫成 `evt:aw=4+ar=2`）。
   - **允許以下兩種逗號緊湊度**（同一專案固定一種；動手設定前**必須提供下列兩者對比範例讓使用者選擇確認**）：

   - **風格 A1｜緊湊版 `[key:val,key:val]`**（逗號後**不加空白**，最省 UART 頻寬與字元空間）：
     ```text
     0000012 I [mod:boot,app:cmis_loopback,target:0x50]
     0000128 I [mod:i2c,dir:out,addr:0x50,len:8] Host ==> Target
     0000131 E [mod:i2c,dir:in,addr:0x50,err:nack] Host <== Target
     0000135 E [mod:loop,st:fail,at:5,err:tout,rx:01.54]
     0000540 I [mod:loop,st:pass,test:identity_page01_page9f_recovery]
     ```

   - **風格 A2｜非緊湊版 `[key:val, key:val]`**（逗號後**保留一個空白**，人眼閱讀較清楚，與 `standard` 風格一致）：
     ```text
     0000012 I [mod:boot, app:cmis_loopback, target:0x50]
     0000128 I [mod:i2c, dir:out, addr:0x50, len:8] Host ==> Target
     0000131 E [mod:i2c, dir:in, addr:0x50, err:nack] Host <== Target
     0000135 E [mod:loop, st:fail, at:5, err:tout, rx:01.54]
     0000540 I [mod:loop, st:pass, test:identity_page01_page9f_recovery]
     ```

5. **通訊與邊界記錄（KV 與方向符號皆須保留）**：
   - 跨匯流排或協定邊界（如 I2C / I3C / UART / SPI / CAN）的紀錄，Context 內保留方向 KV（如 `dir:out`／`dir:in` 或 `op:tx`／`op:rx`），且於 `[...]` 後保留方向符號：
     - `==>`：outbound／主動發起（例：`Host ==> Target` 或簡寫 `==>`）
     - `<==`：inbound／回應接收（例：`Host <== Target` 或簡寫 `<==`）
     - `<==>`：僅用於雙向通道或匯流排就緒描述，不用於單筆封包
   - 仍遵守 **One Boundary, One Log**：同一筆交易在同一層邊界只記錄一次。

6. **Message（Optional）**：
   - 接在 `[...]` 後方的 `<Message>` 為 **Optional**。
   - 不需要補充說明時可**完全省略不打**（如 `0000012 I [mod:boot,app:cmis_loopback,target:0x50]`）；需要標示通訊邊界或簡短補充時再接於 `[...]` 空格後方（極簡英文摘要或方向表達，不強制完整句子與句號）。

> 機器解析參考 Regex：`^(\d{7,14})\s+([EWID])\s+\[([^\]]+)\](?:\s+(.+))?$`

### 格式 B（極小 Flash 備選，如 ≤ 32 KB 或禁用 `printf`/`snprintf`）：Event Code + Hex
完全移除英文描述與 `snprintf` 依賴，僅輸出時間戳（或無時間戳）、等級、事件碼與 16 進位參數，搭配專案內的事件對照表（`log_events.h` / CSV）於 PC 端還原：

```text
<tick_ms> <L><evt_hex>:<arg_hex>
```

範例：
```text
0000128 I01:0050    /* [mod:i2c,dir:out,addr:0x50] Host ==> Target */
0000131 E12:0004    /* [mod:i2c,dir:in,err:0x04] Host <== Target (NACK) */
```

## 3. 4 級 Log Level 與編譯期零成本裁切

| Level | 代號 | 用途 | 量產（Release）預設 |
|---|---|---|---|
| Error | `E` | 通訊失敗、驗證失敗、超時、硬體錯誤（包含原本 CRITICAL 致命錯誤） | 開啟 |
| Warn | `W` | 可恢復異常（例如 NACK 重試、暫時性 fallback） | 開啟 |
| Info | `I` | 開機初始化、建置標籤、整體自測 `PASS/FAIL` 等少量里程碑 | 開啟（或依需求關閉） |
| Debug | `D` | 封包內容樣本、暫存器狀態、內部步驟追蹤 | **編譯期關閉** |

- **必須支援編譯期裁切**：透過 `#define LOG_LEVEL_CURRENT ...` 將停用等級直接展開為 `((void)0)`，確保 Release 版不把 `D` 級字串常數編進 Flash，也不執行參數求值。

```c
#if (LOG_LEVEL_CURRENT >= LOG_LEVEL_ERR)
#define LOG_E(mod, kv_fmt, ...) \
    DEBUG_MESSAGE("%07lu E [mod:" mod "," kv_fmt "]\r\n", (unsigned long)LOG_GET_TICK_MS(), ##__VA_ARGS__)
#else
#define LOG_E(mod, kv_fmt, ...) ((void)0)
#endif
```

## 4. 不可違反的 Bare-Metal 紀律

1. **ISR 嚴禁直接輸出**：中斷內禁止呼叫 `printf`、`DEBUG_MESSAGE` 或阻塞式 UART TX；ISR 只累積錯誤計數、設旗標或寫入極小固定 ring buffer，交由前景 `main` 迴圈印出。
2. **禁止在 Stack 開大型格式化 Buffer**：避免每次印 log 就配置如 `char line[150]` 並反覆呼叫 `snprintf`；應直接輸出或分小段（每次 ≤ 8 bytes）輸出。
3. **高頻路徑禁印 `I` / `W`**：I2C/I3C 每個 byte 傳輸或緊密 polling 迴圈內禁止輸出 `I`/`W` 以上 log；大量資料 sample 僅限 `D` 級別且限制筆數。
4. **One Boundary, One Log**：同一筆 I2C/CMIS 交易失敗只在處理邊界（如 `main` 協調層或驅動回傳處）記一次，不層層重複印出。
5. **密碼／機密零容忍**：即使在 `D` 級別也絕不輸出密碼明文（例如 CMIS Level 1/Level 2 密碼寫入僅記 `[mod:cmis,op:pwd_write,st:ok]`，不印密碼 bytes）。
