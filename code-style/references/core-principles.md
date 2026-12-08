# 通用工程與程式碼品質原則

本文件定義跨語言（C/C++、Python、C#、Go、TypeScript 等）皆適用的設計、安全性、錯誤處理、並發與審查規範。

特定語言的語法細節、縮排與命名規則，依目標語言參考文件或該語言生態標準處理。

## 1. 檔案格式

- Encoding：UTF-8 without BOM。
- Line ending：LF（除非該專案／檔案因平台規範明確要求 CRLF）。
- 禁止保留 trailing whitespace。
- 每個文字檔結尾保留一個 newline。
- 單行長度保持合理可讀範圍（建議 100–120 字元以內，依語言或專案 formatter 為主）。
- 修改既有檔案若原為不同 line ending，避免產生整份檔案的無關 diff；格式統一應獨立提交。

## 2. 模組化與檔案責任

- 一個檔案／模組原則上只承擔一個清楚的責任。
- 避免建立內容模糊、不斷膨脹的 `Common`、`Helper`、`Manager` 或 `Utils` 雜物桶；名稱應描述實際責任。
- 僅供內部使用的輔助函式／型別應限制在最小可見範圍（例如 private、module-internal 或 anonymous namespace）。

## 3. 命名與資料意義

- 名稱必須清楚表達業務或技術語意，不以單純前綴或縮寫取代語意（避免 `data`、`value`、`tmp`、`info` 等空洞名稱）。
- 數值變數若具物理或時間單位，名稱應帶明確單位（例如 `timeout_ms`、`power_limit_w`、`energy_kwh` 或語言對應命名）。
- 不使用 magic number；為具有業務或協定意義的常數建立具名常數或明確設定。
- Boolean 變數與查詢函式優先使用 `Is`、`Has`、`Can`、`Should` 等是非語意命名。
- 縮寫大小寫依 [acronym-rules.md](acronym-rules.md) 及目標語言慣例處理。

## 4. 函式設計

- 一個函式負責一個主要工作，保持淺層巢狀與清楚的結構。
- 優先使用 early return 處理前置檢查與錯誤分支，減少深層 `if/else` 巢狀。
- 可缺少的結果使用語言原生的 optional／nullable／result 機制表達，不以隱含 magic value 代表缺失。
- 多個相關回傳值優先使用具名資料結構（struct / dataclass / record），避免難以閱讀的多元 tuple。
- 避免在單一公開函式使用多個意義接近的 boolean 旗標參數；改用 enum、options struct 或具名參數。
- 函式名稱應描述動作或結果，避免 `DoProcess`、`HandleData` 等模糊動詞。

## 5. 資源與生命週期管理

- 檔案、socket、資料庫連線、鎖、憑證與外部 handle 必須使用自動清理機制（C++ RAII、Python `with`、C# `using`、Go `defer` 等）。
- 每個 acquire/open/init 必須有明確且在失敗路徑上同樣可達的 release/close 路徑。
- 部分初始化完成後失敗時，已取得的資源必須能安全釋放。
- Temporary file、下載產物與暫存資料必須定義成功、失敗與正常關閉時的清理策略。

## 6. 錯誤處理

依錯誤性質選擇對應機制：

- **可預期操作失敗**：回傳明確的 status、error code、result type 或預期型別。
- **資料可缺少**：使用 optional / nullable 語意，不當成錯誤處理。
- **違反前提條件、初始化失敗或系統 invariant 破壞**：拋出或回傳明確失敗，避免帶著損毀狀態繼續執行。
- **程序無法安全繼續**：記錄 critical log 後安全關閉或終止。

共同紀律：

- 不忽略有意義的回傳值或錯誤碼。
- 不以 exception 作為正常控制流程。
- 不使用空的 `catch` / `except` 靜默吞掉錯誤。
- Top-level catch-all（例如 worker thread、callback、process boundary）必須記錄、轉換或安全收尾。
- 同一錯誤只在實際處理或決定失敗的邊界記錄一次，避免每一層重複 log。
- 不將內部 stack trace、SQL 或敏感實作細節直接回傳給外部呼叫端。

## 7. 並發與非同步安全

- 每個執行緒、worker 或背景任務必須有明確的 owner，負責啟動、停止、喚醒／取消與回收（join/await）。
- 不建立無管理、無法追蹤生命週期的 detached thread 或 fire-and-forget task（除非明確為刻意設計並驗證過程安全）。
- Worker loop 必須有可觀察的停止條件與安全的喚醒機制，不依賴無限 sleep 或強制 kill。
- 共用可變狀態必須受 mutex、atomic、channel、actor 或單一執行緒所有權保護。
- Lock 範圍儘可能短；禁止在持有鎖期間執行網路通訊、磁碟 I/O、IPC 或 sleep。
- 需要同時持有多把鎖時，必須有固定順序或使用 dead-lock safe 機制（如 `std::scoped_lock`）。
- Callback、closure 與非同步任務捕獲物件參考時，必須確保物件生命週期不會早於回呼結束。

## 8. 外部邊界與持久化

- 所有來自網路、WebSocket、HTTP、IPC、MQTT、訊息佇列、資料庫、檔案與環境變數的輸入皆視為不可信任。
- 解析前先檢查大小上限；解析後驗證型別、必填欄位、數值範圍與合法 enum 值。
- 資料庫存取必須使用 parameter binding，嚴禁以字串拼接組合 SQL。
- 多步驟一致性更新必須包在 transaction 中處理。
- 持久化至資料庫或檔案的 enum／狀態碼應使用穩定 mapping，不依賴原始碼宣告順序。
- 離線佇列、狀態機與背景重試必須定義失敗、重試上限／退避與重啟恢復行為。

## 9. 安全性

- 絕不將密碼、API key、token、private key 等秘密硬編碼於程式碼、設定範例或測試夾具。
- 絕不在任何 log 等級輸出密碼或未遮罩的敏感憑證。
- 檔案路徑操作必須防範 path traversal，並限制在預期目錄範圍內。
- 嚴禁將未驗證的外部輸入直接傳入 shell command。
- TLS 憑證驗證不得在 production 環境被靜默關閉或略過。

## 10. 註解、文件與 TODO

- 註解應解釋「為什麼（意圖、限制、協定要求、非直覺行為）」，而非逐行翻譯程式碼在做什麼。
- Public API、複雜協定流程與並發／所有權契約應撰寫清晰的 doc comment。
- 修改程式行為時同步更新相關註解與文件；不保留大段 commented-out code（交由版控保存）。
- `TODO` 必須說明尚缺的行為或完成條件，有追蹤系統時應附上 issue ID，避免只寫「待處理」。

## 11. 效能紀律

- 先量測再最佳化，不為未驗證的微最佳化犧牲可讀性與正確性。
- 避免在高頻路徑執行重複記憶體配置、完整序列化或無快取的重複 I/O。
- 大型物件傳遞優先避免不必要複製。
- Cache 必須有明確容量上限、淘汰與執行緒安全策略。
- 背景重試必須有明確間隔或退避機制，避免 busy loop。

## 12. Git 與變更紀律

- 一次變更只處理一個清楚目的。
- 不將大量純格式化、全域改名與功能修改混在同一提交中。
- 不改動與任務無關的使用者未提交變更。
- 不將建置產物、暫存檔或本機敏感設定意外納入提交。
- 變更公開 API 或外部契約時，必須在提交或回報中明確指出。
