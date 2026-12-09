# Logging Style — Bare-Metal Lite 規範（`baremetal-lite`）

專為 **Flash / RAM 極小、強調時序與低功耗的 Bare-Metal MCU 韌體**（如 STM32 I2C / ADuCM450）設計的精簡版 Logging 規範。保留結構化可腳本解析、等級分級、One Boundary One Log 與機密保護的核心精神，大幅壓低 Flash 字串、Stack 與 CPU 開銷。

## 1. 與 `standard` 的核心差異

| 面向 | `standard` | `baremetal-lite` |
|---|---|---|
| 固定前綴 | ISO 8601 微秒時間戳 + `[PID:TID]` + `File:Line Func` | 省略檔名/行號/PID/TID；僅可選 `<tick_ms>` + 單字元 Level |
| Payload 形式 | `[key:value, key:value] English sentence.` | **極短鍵值 `<L> [<mod>] <k>=<v>`**（或極小 Flash 用 `Event Code`） |
| 等級設計 | 6 級（`TRACE`–`CRITICAL`） | **4 級精簡**（`E` / `W` / `I` / `D`），編譯期可裁切 |
| 輸出時機 | 非同步 / 背景 logger thread | **僅限前景（main loop）**；ISR 嚴禁直接印 log |

## 2. 兩種輸出格式（依 MCU 資源選用）

### 格式 A（預設推薦）：極短鍵值文字格式（Compact KV）
兼顧人眼可讀性與 Python/腳本自動回收解析，單筆通常壓在 20～45 bytes 以內：

```text
[<tick_ms> ]<L> [<mod>] <k>=<v>[ <k>=<v>]
```

- **`<L>`**：單字元等級 `E`（Error）、`W`（Warn）、`I`（Info）、`D`（Debug）。
- **`[<mod>]`**：2～6 字元小寫模組代號（如 `[sys]`、`[i2c]`、`[cmis]`、`[dma]`）。
- **`<k>=<v>`**：小寫短 key（例：`op`、`addr`、`len`、`st`、`err`、`pg`、`ret`），空格分隔、無逗號、無冗長英文句子、不加驚嘆號。

範例：
```text
I [sys] boot tag=261209
I [i2c] op=rx addr=0x50 len=8 st=ok
W [i2c] op=tx err=nack retry=1
E [cmis] pg=0xA0 err=auth_fail
D [i2c] raw=0x1c,0x1d,0x1e,0x1f
```

> 機器解析參考 Regex：`^(?:(\d+)\s+)?([EWID])\s+\[([a-z0-9_]+)\]\s+(.+)$`

### 格式 B（極小 Flash 備選，如 ≤ 32 KB 或禁用 `printf`/`snprintf`）：Event Code + Hex
完全移除英文描述與 `snprintf` 依賴，僅輸出等級＋事件碼＋16 進位參數，搭配專案內的事件對照表（`log_events.h` / CSV）於 PC 端還原：

```text
<L><evt_hex>:<arg_hex>
```

範例：
```text
I01:0050    /* [i2c] rx ok, addr=0x50 */
E12:0004    /* [i2c] err=0x04 (AF/NACK) */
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
#define LOG_E(mod, fmt, ...) DEBUG_MESSAGE("E [" mod "] " fmt "\r\n", ##__VA_ARGS__)
#else
#define LOG_E(mod, fmt, ...) ((void)0)
#endif
```

## 4. 不可違反的 Bare-Metal 紀律

1. **ISR 嚴禁直接輸出**：中斷內禁止呼叫 `printf`、`DEBUG_MESSAGE` 或阻塞式 UART TX；ISR 只累積錯誤計數、設旗標或寫入極小固定 ring buffer，交由前景 `main` 迴圈印出。
2. **禁止在 Stack 開大型格式化 Buffer**：避免每次印 log 就配置如 `char line[150]` 並反覆呼叫 `snprintf`；應直接輸出或分小段（每次 ≤ 8 bytes）輸出。
3. **高頻路徑禁印 `I` / `W`**：I2C/I3C 每個 byte 傳輸或緊密 polling 迴圈內禁止輸出 `I`/`W` 以上 log；大量資料 sample 僅限 `D` 級別且限制筆數。
4. **One Boundary, One Log**：同一筆 I2C/CMIS 交易失敗只在處理邊界（如 `main` 協調層或驅動回傳處）記一次，不層層重複印出。
5. **密碼／機密零容忍**：即使在 `D` 級別也絕不輸出密碼明文（例如 CMIS Level 1/Level 2 密碼寫入僅記 `op=pwd_write st=ok/fail`，不印密碼 bytes）。
