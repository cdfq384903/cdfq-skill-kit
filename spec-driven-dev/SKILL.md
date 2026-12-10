---
name: spec-driven-dev
description: 以 Spec 與 LLM Wiki 為核心的漸進式開發與追蹤工作流（Spec-Driven Development）。支援先讀取規格與程式基線 → 提出規劃書大綱待確認 → 展開至 doc/tasks/<任務>-tracker.md（含設計修改、驗證手法與 TODO/DOING/PARTIAL/DONE/BLOCKED 五態追蹤）→ 逐項實作並留存實測驗證證據。當使用者要求依規格書／LLM_WIKI 規劃開發、拆解 Milestone、移植韌體功能或追蹤開發進度與驗證證據時使用。
---

# Spec-Driven Development & Task Tracker

把「**規格依據 → 規劃大綱確認 → 子任務拆解追蹤 → 實作與驗證留證**」串成單一可控閉環，避免 Agent 未經確認就亂改程式碼，或沒實測就自己打勾結案。

## 必備參考與工具

- 規劃與追蹤文件範本：[tracker-template.md](references/tracker-template.md)
- 確定性進度與證據檢查腳本：[tracker_check.py](scripts/tracker_check.py)

執行腳本時，從本 Skill 所在目錄呼叫 `scripts/tracker_check.py`，並傳入目標專案的追蹤文件路徑（預設位於 `doc/tasks/<task-slug>-tracker.md`）。

## 任務狀態標記標準（5 態）

追蹤文件中的所有開發任務與驗收項目一律使用統一狀態記號：

- `[ ]` **`TODO`**：尚未開始
- `[>]` **`DOING`**：目前正在執行中（同一時間只保持 1～2 個焦點子任務，避免發散）
- `[~]` **`PARTIAL`**：部分完成（例如程式碼或 Host 測試已通過，但**缺少實板燒錄、示波器／Logic Analyzer 量測等外部硬體條件**；必須寫明剩餘待測項目）
- `[x]` **`DONE`**：已完成並**取得實際執行證據**（已寫入「驗證紀錄」）
- `[!]` **`BLOCKED`**：遭到阻塞（必須緊接記錄阻塞原因與解除條件）

## 不可違反的界線

1. **先讀庫與基線，再談規劃**：動手前必先讀取目標專案的 `LLM_WIKI/`（或 `llm-wiki/domains/`）對應規格條文、`AGENTS.md`（Style Profile）以及現有程式基線；查無根據不得憑記憶補寫規格行為。
2. **先大綱、確認後才展開與改 code**：在規劃大綱與驗收條件未獲使用者明確確認前，**不得擅自寫入或修改實作程式碼**。
3. **變更重確認閘門**：開發中若發現需求範圍、腳位／硬體假設或驗收條件需要調整，必須先停下來更新規劃與 Tracker 並重新取得確認，禁止私自偷改規格硬做。
4. **無實測證據不得標 `[x]`**：凡有可執行的編譯、Host Unit Test 或硬體量測時，不可只憑讀 code 就標 `[x]`。缺少設備或外部條件時，誠實標為 `[~]`（`PARTIAL`）或 `[!]`（`BLOCKED`）並記錄未執行原因。
5. **停下來詢問時必須在文字明確列出選項**：無論是否使用互動提問工具，回覆文字中都必須寫出具體選項與摘要，不可留下空白提問。

## 4 階段工作流程

### 階段 0｜檢查基線與現有追蹤檔
1. 檢查目標專案 `doc/tasks/` 是否已有 `*-tracker.md`：
   - **若已存在且使用者要接續開發**：先執行 `python3 <skill-dir>/scripts/tracker_check.py status doc/tasks/<file>-tracker.md`，閱讀「目前基準狀態」與最新「驗證紀錄」，直接從 `DOING`／下一個 `TODO`／可解鎖的 `PARTIAL` 接手（跳至階段 3）。
   - **若為新任務**：先盤點目標專案的 `LLM_WIKI/` 規格資料、現有可建置／可測試的基線指令與 `AGENTS.md` Style Profile（若未設定 Style Profile，依 `code-style` / `logging-style` 規則先確認）。

### 階段 1｜提出規劃書大綱（停下來等確認）
依規格來源與現有基線，先在對話中產出一份**精簡規劃大綱**（不急著展開全部細節，也先不動實作碼）：
1. **目標與 Spec 參考依據**：要實作什麼，對應 `LLM_WIKI/` 或規格書哪幾個章節／圖表（明確區分本次 In Scope 與 Out of Scope）。
2. **現有基線與預計修改範圍**：目前建置／測試狀況，以及預計新增或修改的模組與檔案。
3. **Milestone 切分方向**：若任務較大，拆成 2～5 個可獨立驗證的 Milestone。
4. **預定驗證手法（`V01..Vn`）**：清楚區分「Host 編譯／Unit Test」與「實板／儀器量測」各怎麼驗。

接著在回覆文字明確列出選項等待確認（若設計分歧較多，建議先搭配 `/grill-me` 釐清）：
- **選項 A（確認大綱）**：展開完整規劃與寫入 `doc/tasks/<task-slug>-tracker.md`
- **選項 B（調整範圍）**：修改 In/Out of Scope、Milestone 切分或驗證項目後再展開

### 階段 2｜建立詳細規劃與追蹤文件
取得大綱確認後，建立 `doc/tasks/<task-slug>-tracker.md`（可用腳本初始化骨架）：
```bash
python3 <skill-dir>/scripts/tracker_check.py init <task-slug> --title "<任務標題>"
```
嚴格參照 [tracker-template.md](references/tracker-template.md) 展開內容，確保包含：**設計修改原則**、**目前基準狀態與驗證指令**、**各 Milestone 的實作細項與驗收證據條件**、**建議執行順序**以及**驗證紀錄區**。建立後執行：
```bash
python3 <skill-dir>/scripts/tracker_check.py check doc/tasks/<task-slug>-tracker.md
```

### 階段 3｜分批執行、驗證與留證迴圈
每次只推進 **1 個子任務或 1 個小 Milestone**：
1. 將目標子任務標記改為 `[>]`（`DOING`）。
2. **實作與測試**：遵守目標專案指定的 `code-style`、`logging-style`（`standard` 或 `baremetal-lite`）與 `karpathy-guidelines`（最小必要修改），同步補上 Host-side Test（若可行）。
3. **執行驗證與收集證據**：跑編譯（建議含嚴格 warning）、Unit Test 或使用者提供的實板量測；保留實際指令與輸出摘要。
4. **誠實更新 Tracker 狀態與驗證紀錄**：
   - 依實測結果更新為 `[x]`、`[~]`（註明待補條件）或 `[!]`（註明阻塞原因）。
   - 在「**驗證紀錄**」追加一筆完整紀錄（日期、任務、Commit／Tree、環境、測試指令或硬體配置、觀察結果、證據檔案／Test Name、剩餘限制）。
5. **執行確定性檢查**：
   ```bash
   python3 <skill-dir>/scripts/tracker_check.py check doc/tasks/<task-slug>-tracker.md
   ```
   若本輪進度達 Milestone 邊界或有疑問，停下來向使用者回報真實進度、證據與待確認事項，再進行下一批。

### 階段 4｜階段收尾與驗收檢查
全部規劃項目實作完成後，執行：
```bash
python3 <skill-dir>/scripts/tracker_check.py status doc/tasks/<task-slug>-tracker.md
python3 <skill-dir>/scripts/tracker_check.py check doc/tasks/<task-slug>-tracker.md --strict
```
若仍有因缺乏實體硬體／儀器而無法執行的 `[~]` 或 `[!]` 項目，不可強行改為 `[x]`；在結案回報中清楚區分「**已取得實測證據的 `[x]` 項目**」與「**尚待實板／外部條件的 `[~]`／`[!]` 項目與原因**」。
