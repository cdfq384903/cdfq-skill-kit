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
6. **未經確認不得擅自 Commit／Push，也不得改寫已推歷史**：在開發者未明確選定 Git 提交策略與目標 branch 前，不可擅自執行 `git commit` 或 `git push`；提交時只 stage 本任務相關檔案（禁盲目 `git add -A`），且嚴禁對已 push 的 commit 執行 `--amend` 或 force push。
7. **禁止私自將任務約束升級為全專案 Subrule**：單次任務衍生的細部約束預設僅保留於當前 `doc/tasks/*-tracker.md`（Tier 3）；未經開發者明確核准，不得擅自新增或修改專案級 `.agents/rules/*.md`（或 `.cursor/rules/*.mdc`）。

## 三層規則治理與 Subrule 升級閘門（多人協作防呆）

為避免多人／多對話開發時各 Agent 各自衍生規則造成衝突或產生「沒人讀到的影子規則」，所有約束依以下三層治理：

| 層級 | 位置 | 定位與原則 |
|---|---|---|
| **Tier 1｜Golden Rule** | 根目錄 `AGENTS.md`（或 `GEMINI.md`） | 存放全專案不變鐵律、Style Profile 與現行有效 Subrules 索引，維持精簡。 |
| **Tier 2｜Project Subrule** | **`.agents/rules/<topic>.md`**（若專案同時用 Cursor 則對應 `.cursor/rules/*.mdc`） | 存放跨任務持續有效、Agent 會自動探索載入的強制邊界／契約規則。建議設定 `description`、`globs` 適用範圍與 `Status: ACTIVE / SUPERSEDED`，保持精簡可執行；長篇架構說明與圖表留在 `doc/` 或 `LLM_WIKI/`。 |
| **Tier 3｜Task Rule** | `doc/tasks/<task>-tracker.md`（§2） | 單次任務衍生的設計約束與檢查條件，僅對該任務有效，結案後不自動外溢。 |

- **升級閘門（Rule Promotion）**：只有經開發者確認「需長期跨人／跨任務遵守」的約束，才可從 Tier 3 升級寫入 `.agents/rules/<topic>.md` 並於 `AGENTS.md` 索引登記；若新規則取代舊架構或舊邊界文件，必須同步將舊檔標註 `Status: SUPERSEDED` 或移入封存區。

## 4 階段工作流程

### 階段 0｜檢查基線與現有追蹤檔
1. 檢查目標專案的現行規則層（`AGENTS.md` 與 `.agents/rules/*.md`，若專案有使用 Cursor 亦檢查 `.cursor/rules/*.mdc`）；若偵測到 `doc/` 內存在未登錄或互相衝突的舊架構／邊界文件，先提醒開發者確認何者為現行基準。
2. 檢查目標專案 `doc/tasks/` 是否已有 `*-tracker.md`：
   - **若已存在且使用者要接續開發**：先執行 `python3 <skill-dir>/scripts/tracker_check.py status doc/tasks/<file>-tracker.md`，閱讀「目前基準狀態（含 **Git 提交／推送策略**）」與最新「驗證紀錄」，直接從 `DOING`／下一個 `TODO`／可解鎖的 `PARTIAL` 接手（跳至階段 3；若 Tracker 尚未記錄 Git 策略且專案有 Git repo，先補確認策略再動手）。
   - **若為新任務**：先盤點目標專案的 `LLM_WIKI/` 規格資料、現有可建置／可測試的基線指令、`AGENTS.md` Style Profile（若未設定 Style Profile，依 `code-style` / `logging-style` 規則先確認），並檢查目標專案（與關聯外部專案，如 CubeIDE 專案）是否已建立 Git repository 與目前 branch。

### 階段 1｜提出規劃書大綱（停下來等確認）
依規格來源與現有基線，先在對話中產出一份**精簡規劃大綱**（不急著展開全部細節，也先不動實作碼）：
1. **目標與 Spec 參考依據**：要實作什麼，對應 `LLM_WIKI/` 或規格書哪幾個章節／圖表（明確區分本次 In Scope 與 Out of Scope）。
2. **現有基線與預計修改範圍**：目前建置／測試狀況，以及預計新增或修改的模組與檔案。
3. **Milestone 切分方向**：若任務較大，拆成 2～5 個可獨立驗證的 Milestone。
4. **預定驗證手法（`V01..Vn`）**：清楚區分「Host 編譯／Unit Test」與「實板／儀器量測」各怎麼驗。

接著在回覆文字明確列出選項等待確認（若設計分歧較多，建議先搭配 `/grill-me` 釐清）：
- **選項 A（確認大綱）**：展開完整規劃與寫入 `doc/tasks/<task-slug>-tracker.md`
- **選項 B（調整範圍）**：修改 In/Out of Scope、Milestone 切分或驗證項目後再展開

同時，若目標專案具備 Git repository（且尚未決定 Git 策略），一併在回覆文字列出 **Git 提交／推送策略 3 選 1** 請開發者確認（若僅為外部無 Git 專案，則直接標註 `尚未建立 Git repository`，不擅自 `git init`）：
- **Git 選項 1｜驗證通過後自動 `commit` + `push`**：每完成一項驗證或子任務（`[x]` 或階段 `[~]`），先 commit 程式碼取得 `<sha>`、補進 Tracker 驗證紀錄再 commit Tracker，並推送至**指定目標 branch**（請開發者一併指定 branch，建議開發分支而非直接推 `main`/`master`）。
- **Git 選項 2｜僅自動本地 `commit`（不 `push`）**：每完成一項驗證或子任務同樣執行兩段式本地 commit 留下精準 `<sha>` 與還原點，何時推送遠端由開發者統一決定。
- **Git 選項 3｜維持手動管理 Git（不自動 `commit` / `push`）**：維持現狀，驗證紀錄僅填寫 `working tree，尚未提交`。

### 階段 2｜建立詳細規劃與追蹤文件
取得大綱確認後，建立 `doc/tasks/<task-slug>-tracker.md`（可用腳本初始化骨架）：
```bash
python3 <skill-dir>/scripts/tracker_check.py init <task-slug> --title "<任務標題>"
```
嚴格參照 [tracker-template.md](references/tracker-template.md) 展開內容，確保包含：**設計修改原則**、**目前基準狀態與驗證指令（含已確認之 Git 提交／推送策略與目標 branch）**、**各 Milestone 的實作細項與驗收證據條件**、**建議執行順序**以及**驗證紀錄區**。建立後執行：
```bash
python3 <skill-dir>/scripts/tracker_check.py check doc/tasks/<task-slug>-tracker.md
```

### 階段 3｜分批執行、驗證與留證迴圈
每次只推進 **1 個子任務或 1 個小 Milestone**：
1. 將目標子任務標記改為 `[>]`（`DOING`）。
2. **實作與測試**：遵守目標專案指定的 `code-style`、`logging-style`（`standard` 或 `baremetal-lite`）與 `karpathy-guidelines`（最小必要修改），同步補上 Host-side Test（若可行）。
3. **執行驗證與收集證據**：跑編譯（建議含嚴格 warning）、Unit Test 或使用者提供的實板量測；保留實際指令與輸出摘要。
4. **誠實更新 Tracker、執行兩段式 Commit／Push 與留證**：
   - 依實測結果更新為 `[x]`、`[~]`（註明待補條件）或 `[!]`（註明阻塞原因）。
   - **若本輪取得通過驗證的階段成果（`[x]` 或有效里程碑 `[~]`），依已確認之 Git 策略執行**：
     - **策略為「自動 `commit` + `push`」或「僅自動本地 `commit`」（且該專案有 Git repository）**：
       1. 只 stage 本輪任務相關的程式碼與測試檔案（禁盲目 `git add -A`），執行 `git commit` 並取得產生的 `<sha>`。
       2. 在 Tracker 的「**驗證紀錄**」追加一筆完整紀錄，於 `Commit 或 Working Tree 參考：` 填入 `<sha> (<branch>)`（若同時涉及無 Git 之外部專案，一併註明外部專案 `尚未建立 Git repository`）。
       3. 先執行下方確定性檢查確認 Tracker 格式正確，再單獨 stage 該 Tracker 檔案並執行 `git commit`（例如 `docs(tracker): record verification for <task>`）。嚴禁對已 push 的 commit 使用 `--amend`。
       4. 若策略為「**自動 `commit` + `push`**」，執行 `git push` 推送至已確認之目標 branch（驗證失敗的中途 debug 狀態不當作完成驗證自動提交）。
     - **策略為「維持手動」或專案無 Git repository**：在「**驗證紀錄**」追加一筆完整紀錄，於 `Commit 或 Working Tree 參考：` 如實填入 `working tree，尚未提交` 或 `尚未建立 Git repository`。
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

若本輪任務（Tier 3）有衍生出值得全團隊長期沿用的模組邊界或介面契約，於結案時列出建議清單並詢問開發者是否升級寫入 `.agents/rules/<topic>.md`（Tier 2）。
