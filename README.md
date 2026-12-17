# cdfq-skill-kit

個人開發環境遷移用的 AI Skill、規範參考與 LLM Wiki 知識庫套件。集中管理跨專案通用的工程規範、領域知識筆記與常用 Prompt，方便在切換開發機器或整合不同 AI Coding Agent 時快速同步。

## 目錄結構

```text
cdfq-skill-kit/
├── analyze-code/                 # Skill：嵌入式／系統級專案唯讀架構與品質分析
├── code-style/                   # Skill：跨語言與 C/C++ 程式碼風格、命名、安全與審查標準
├── extract-spec/                 # Skill：自動化大型 Spec PDF 拆章規劃、切分與 Wiki 萃取
├── hw-bringup/                   # Skill：實體硬體接線拓撲與 MCU／MPU 模擬環境設計（Mermaid 圖）
├── learn-concept/                # Skill：高中程度白話教學＋選擇題 3 連勝測驗
├── llm-wiki-maintenance/         # Skill：管理專案 LLM_WIKI（init / ingest / query / lint / 驗證）
├── logging-style/                # Skill：跨語言結構化 Logging 規範與敏感資訊遮罩
├── pdf-to-wiki/                  # Skill：單章／小型 Spec PDF 轉 LLM Wiki Markdown（含過大防呆）
├── resource-audit/               # Skill：MCU/MPU 開發後資源量化（使用率%／WARN／FAIL）、Soak 與 DMA/架構決策
├── spec-driven-dev/              # Skill：Spec 導向規劃、五態任務追蹤（doc/tasks/）與驗證留證
├── scripts/
│   ├── setup.sh                  # Linux/macOS 一鍵安裝入口
│   ├── setup.bat                 # Windows 一鍵安裝入口
│   └── setup.py                  # 跨平台安裝主程式（symlink / Windows Junction + 第三方下載）
├── third-party-skills.json       # 第三方公開 Skills 清單（grill-me / grilling / karpathy-guidelines / thinkfirst）
└── llm-wiki/                     # 領域知識庫、規格萃取 Prompt 與切分工具
    ├── prompts/
    │   ├── spec-index-plan.md        # Step 1：大型 Spec 拆解規劃（15-30 頁/單元）
    │   ├── spec-chapter-extract.md   # Step 2：單章節精煉萃取草稿
    │   └── spec-wiki-index.md        # Step 3：多章草稿彙整為領域總覽索引
    ├── tools/
    │   └── split_spec_pdf.py         # 依頁碼清單或固定頁數切分大型 Spec PDF
    └── domains/
        ├── cmis/                 # 光模組／OIF CMIS 領域縮寫與系統邊界筆記
        │   ├── acronyms.md
        │   └── cmis-boundary-notes.md
        └── ev-charging/          # EV 充電／OCPP 領域詞彙與邊界筆記
            ├── acronyms.md
            └── ocpp-boundary-notes.md
```

## 元件說明

### Skills

| Skill | 適用情境 | 說明 |
|---|---|---|
| [analyze-code](analyze-code/SKILL.md) | 專案導覽、架構圖與介面健檢 | 唯讀靜態分析（以 C/C++ 為主，含 Python / C# / Java 邊界），產出專案目標、Mermaid 架構圖、建置操作、輕量 SBOM、現有介面評估（保留／封裝／重設計）與修改導航報告。 |
| [code-style](code-style/SKILL.md) | 撰寫、重構、遷移或審查程式碼 | 支援 **`standard`** 與 **`baremetal-lite`**（C99 零 `malloc`、小 stack、ISR 邊界）雙 Profile，含 [core-principles.md](code-style/references/core-principles.md)、[baremetal-lite.md](code-style/references/baremetal-lite.md) 與完整 C/C++ 規範。 |
| [extract-spec](extract-spec/SKILL.md) | 處理大型技術規格 PDF | 先 `init` 建立依 PDF 命名的 `.tmp/<pdf-slug>/` 資料夾，自動完成目錄盤點、寫入 `plan.txt` 並切出單章小 PDF。 |
| [hw-bringup](hw-bringup/SKILL.md) | 硬體接線釐清與模擬環境規劃 | 盤點腳位與設備角色（Host vs Slave），產出 **Mermaid** 接線圖／模擬架構圖，並評估 MCU（Host Stub / Wokwi / Renode / QEMU）與 MPU（VM + Yocto + `i2c-stub`/`vcan`/`tty0tty`）模擬邊界，釐清後自動寫入 `doc/hw/<task-slug>-bringup.md`。 |
| [learn-concept](learn-concept/SKILL.md) | 學習分析專案時遇到的陌生技術 | 用白話切入並拆解底層機制、取捨、情境與演進，學完先問測驗題數並以單選連勝（預設 3 題）驗證，最後產出含「整體概念＋個人錯題盲點」的筆記字卡。 |
| [llm-wiki-maintenance](llm-wiki-maintenance/SKILL.md) | 管理專案 `LLM_WIKI/` 知識庫 | 初始化 `LLM_WIKI/`（`raw/`、`sources/`、`topics/`、`index.md`、`log.md`），支援 `ingest`、`query`、`lint` 與 Python 實測 SHA-256／相對連結／錨點驗證。 |
| [logging-style](logging-style/SKILL.md) | 新增、修改或審查應用程式 Log | 支援 **`standard`**（`[context] Message.` 6 級）與 **`baremetal-lite`**（`<tick_ms> <L> [key:val,...]` + optional `<Message>`／方向或 `Event Code`、4 級編譯期裁切、ISR 零阻塞）雙 Profile。 |
| [pdf-to-wiki](pdf-to-wiki/SKILL.md) | 將單章或短 PDF 轉為 Wiki 原料 | 寫入前先連動 `llm-wiki-maintenance` 的 `init` 建好骨架，再將單一小型 PDF（≤ 30 頁）轉成 Markdown 存入 `LLM_WIKI/raw/`；遇過大 PDF 會先警告並建議改用 `extract-spec` 細分。 |
| [resource-audit](resource-audit/SKILL.md) | 開發後資源量化、穩定度與速度審查 | 支援 **`mcu-baremetal`**（`.map`/`.su`/`.ld`）與 **`mpu-linux`**（`VmRSS`/FD/Rootfs）雙 Profile；先確認資源上限並計算使用率 `%`（`WARN >= 80%`/`FAIL >= 95%`）、掃描安全邊界、評估 Soak 與 DMA/架構升級必要性，自動寫入 `doc/audit/<target>-audit.md`。 |
| [spec-driven-dev](spec-driven-dev/SKILL.md) | 依 Spec 規劃開發並持續追蹤驗證 | 先讀 `LLM_WIKI/` 與程式基線提出規劃大綱，確認後展開至 `doc/tasks/<任務>-tracker.md`（`TODO`/`DOING`/`PARTIAL`/`DONE`/`BLOCKED` 五態追蹤 + `tracker_check.py` 驗證留證檢查）。 |

### 第三方參考 Skills（由 `third-party-skills.json` 管理）

本倉庫不直接拷貝或 `submodule` 綁死整個上游倉庫，而是透過 [third-party-skills.json](third-party-skills.json) 記錄來源並由 [setup.sh](scripts/setup.sh)／[setup.bat](scripts/setup.bat) 自動安裝（預設使用 `git clone --depth 1` 抓入 `.tmp/third-party/` 後精準寫入各已偵測的 Agent 目錄；無 `git` 時才退回 `npx skills`，亦可用 `--method npx` 指定）：

| Skill | 類別 | 說明 | 上游來源 |
|---|---|---|---|
| `grill-me` | Requirement Analysis | 透過反覆提問釐清需求與設計 | `mattpocock/skills` |
| `grilling` | Design Review | 提供深度提問與設計審查的底層方法 | `mattpocock/skills` |
| `karpathy-guidelines` | Implementation | 約束 AI 寫程式的行為，避免過度設計及不必要的修改 | `forrestchang/andrej-karpathy-skills` |
| `thinkfirst` | Prompt Engineering | 將模糊的想法轉換成明確且結構化的 Prompt | `garychen-ai/thinkfirst` |

### LLM Wiki 與 Spec 知識庫工作流

- **IDE Agent 端到端流程**（推薦用於大型技術規格建庫）：
  1. **切章與工作區 `init`**：使用 `$extract-spec` 先建立依該份 PDF 命名的 `.tmp/<pdf-slug>/` 資料夾，盤點目錄、寫入 `.tmp/<pdf-slug>/plan.txt` 並切出 15～30 頁單章小 PDF。
  2. **轉檔進 `LLM_WIKI/raw/`（自動連動 `init`）**：使用 `$pdf-to-wiki`（單檔或批次模式）轉換小 PDF；若專案尚未建置 `LLM_WIKI/`，會先連動 `$llm-wiki-maintenance` 執行 `init` 建好完整骨架，再把帶頁碼與待確認標記的 Markdown 直接存入 `LLM_WIKI/raw/<pdf-slug>/`。
  3. **匯入與驗證**：請 `$llm-wiki-maintenance` 執行 `ingest`，自動計算 `raw/` SHA-256、產出 `sources/`、整合 `topics/`、更新 `index.md` 與 `log.md`，並以 [wiki_verify.py](llm-wiki-maintenance/scripts/wiki_verify.py) 實測相對連結、章節錨點與雜湊完整性。
- **NotebookLM / 網頁版 AI 三階段 Prompt 流程**（不經過本地 Agent 時使用）：
  1. **拆解規劃**：用 [spec-index-plan.md](llm-wiki/prompts/spec-index-plan.md) 先盤點目錄、頁碼偏移與拆章清單（每單元約 15～30 頁）。
  2. **切分 PDF（選配）**：用 [split_spec_pdf.py](llm-wiki/tools/split_spec_pdf.py) 依規劃清單把大 PDF 切成小章節檔（預設輸出至 `.tmp/<pdf-name>/`；NotebookLM 上傳後每次只勾選單章來源，圖表密集頁建議改以視覺模型直讀）：
     ```bash
     python3 llm-wiki/tools/split_spec_pdf.py inspect spec.pdf --toc-pages 15
     python3 llm-wiki/tools/split_spec_pdf.py split spec.pdf --manifest .tmp/plan.txt
     ```
  3. **逐章萃取與彙整**：逐單元套用 [spec-chapter-extract.md](llm-wiki/prompts/spec-chapter-extract.md) 產出人工審閱草稿；完成多章後再以 [spec-wiki-index.md](llm-wiki/prompts/spec-wiki-index.md) 彙整成領域總覽索引。
- **Domains**：`llm-wiki/domains/` 依產業或協定領域存放共用領域縮寫詞彙表與系統邊界筆記（例如 [cmis](llm-wiki/domains/cmis/acronyms.md)、[ev-charging](llm-wiki/domains/ev-charging/acronyms.md)）。
- **開發連動原則**：使用 `code-style` 或 `logging-style` 進行開發時，應先查詢專案內 `LLM_WIKI/` 與 `llm-wiki/domains/` 內對應領域定義；若該領域尚無記錄，先建立標註「初版／待人工確認」的初版文件再撰寫程式。

## Skill 操作速查（裝好後怎麼用）

安裝完成並開啟新對話（或重開／重載 Agent 工具）後，依工具習慣觸發：

- **Antigravity / Claude Code / Cursor**：使用 **`/skill-name`**（例如 `/analyze-code`），或直接在對話中點名技能名稱與任務（例如「用 `analyze-code` 分析這個專案」）。
- **Codex**：使用 **`$skill-name`**（下表以 `$skill-name` 示意；在 Antigravity 中輸入 `$` 不會觸發選單，請改用 `/skill-name` 或直接點名）。

### 本機第一方 Skills（10 個）

| Skill | 一句話指令範例 | 預期結果 / 注意事項 |
|---|---|---|
| `analyze-code` | `用 $analyze-code 唯讀分析這個專案的架構與關鍵觀察`（或指定特定模組做重構藍圖） | 支援**全專案導覽**與**局部深挖／重構設計**雙模式；預設僅在對話輸出報告（指定路徑時才存檔）。 |
| `hw-bringup` | `用 $hw-bringup 釐清這塊板子的 Host/Slave 接線或無實板模擬方案` | 產出 **Mermaid** 硬體接線／模擬架構圖、電氣防呆清單與模擬物理盲區，釐清後自動寫入 `doc/hw/<task-slug>-bringup.md`。 |
| `learn-concept` | `用 $learn-concept 教我什麼是 µDMA，並結合這個專案說明` | 白話切入＋底層機制與取捨深度講解，學完先問想做幾題（`3:2:1` 難度）、連對才 Pass，字卡會自動納入你答錯的盲點並可選存檔。 |
| `spec-driven-dev` | `用 $spec-driven-dev 依 LLM_WIKI 裡的 CMIS §6.3 規劃實作，先出大綱確認後展開追蹤` | 產生規劃大綱 → `doc/tasks/*-tracker.md` 五態追蹤 → 強制實測留證與 `tracker_check.py` 檢查（無證據不標 `[x]`）。 |
| `code-style` | `依 $code-style 實作／重構這支模組` 或 `用 $code-style review 這次 diff` | 支援 `standard` / `baremetal-lite`（專案未在 `AGENTS.md` 設定時會先詢問），並先查 `LLM_WIKI/` 領域縮寫。 |
| `logging-style` | `依 $logging-style 統一這個檔案的 log 格式與等級` | 支援 `standard` / `baremetal-lite`（專案未在 `AGENTS.md` 設定時會先詢問）；保留可回收結構與密碼遮罩。 |
| `extract-spec` | `用 $extract-spec 幫我盤點 .tmp/spec.pdf 目錄並切出單章 PDF` | 先 `init` 建立 `.tmp/<pdf-slug>/`（未建立 `.tmp/` 時自動建），寫入 `plan.txt` 並切出 15～30 頁小 PDF 至該資料夾。 |
| `pdf-to-wiki` | `用 $pdf-to-wiki 把 .tmp/spec/04-state.pdf 轉存進 LLM_WIKI/raw/` | 寫入前先連動 `llm-wiki-maintenance` `init` 建好骨架，再直接存入 `LLM_WIKI/raw/`；單檔 > 30 頁會先警告。 |
| `resource-audit` | `用 $resource-audit 掃描 .map/.su 與 soak 結果並評估 DMA 必要性` | 支援 MCU/MPU 雙 Profile；先確認資源上限與使用率門檻（`WARN >= 80%`/`FAIL >= 95%`），自動寫入 `doc/audit/<target>-audit.md` 並產出驗證摘要。 |
| `llm-wiki-maintenance` | `用 $llm-wiki-maintenance 初始化 LLM_WIKI/` 或 `LLM_WIKI 的 raw 有新資料，請執行 ingest` | 支援 `init` / `ingest` / `query` / `lint`，並跑 `wiki_verify.py` 實測連結與 SHA-256。 |

### 第三方參考 Skills（4 個）

| Skill | 一句話指令範例 | 適用時機 |
|---|---|---|
| `thinkfirst` | `用 $thinkfirst 幫我把這段模糊想法整理成明確 Prompt：<貼上隨筆>` | 想法還沒成形、怕直接下指令做歪時，先從 7 個維度對齊需求。 |
| `grill-me` | `用 $grill-me 針對這個系統設計追問我` | 寫程式前透過逐輪提問壓測需求、挖出隱藏假設與邊界條件。 |
| `grilling` | `用 $grilling 依設計決策樹審查目前架構` | 較底層的互動審查引擎（`grill-me` 會自動調用它，也可單獨觸發做設計 Review）。 |
| `karpathy-guidelines` | `實作時遵守 $karpathy-guidelines` | 約束 AI 只做最小必要修改（Surgical Changes）、避免過度抽象與自己假設。 |

### 推薦日常搭配節奏

1. **需求還沒想清楚**：`$thinkfirst`（理清 Prompt）→ `$grill-me`（追問敲定設計）
2. **有新規格書要建知識庫**：`$llm-wiki-maintenance`（`init`）→ `$extract-spec`（切大 PDF）→ `$pdf-to-wiki`（轉 `.md` 進 `LLM_WIKI/raw/`）→ `$llm-wiki-maintenance`（`ingest` + 驗證）
3. **接手分析與補齊知識**：`$analyze-code`（整體架構導覽）→ `$learn-concept`（逐一搞懂陌生知識並通過 3 連勝測驗）→ `$analyze-code`（局部深挖）
4. **釐清硬體接線或模擬環境**：`$hw-bringup`（確認 Host/Slave 接線與電氣邊界，或決定 MCU/MPU 模擬方案並輸出 Mermaid 架構圖）
5. **依 Spec 規劃、開發與追蹤驗證**：`$spec-driven-dev`（讀 `LLM_WIKI/` 與基線 → 大綱確認 → `doc/tasks/*-tracker.md` 分批實作，並連動 `$karpathy-guidelines` + `$code-style` + `$logging-style`）
6. **開發後量化審查與結案**：`$resource-audit`（確認資源上限、量化 Flash/RAM/Stack/RSS 使用率 `%`、Soak 與 DMA/架構決策，自動寫入 `doc/audit/`）→ `tracker_check.py check` 確認證據齊全 → `$analyze-code`（整體架構健檢）

## 換機遷移與使用方式

### 前置需求
- **必備**：`Python 3.10+`、`git`
- **切分 Spec PDF（選配）**：系統具備 `gs`（Ghostscript）、`poppler-utils`（`pdfseparate` + `pdfunite`）、`qpdf` 或 Python `pypdf` 其中之一（`pypdf` 另可讀取內嵌書籤目錄）
- **第三方 Skill 安裝**：預設使用 `git`（或以 `--method npx` 指定 `npx skills`）

### 一鍵安裝

將本倉庫 clone 至新機器後，依作業系統執行 [setup.sh](scripts/setup.sh)（Linux/macOS）或 [setup.bat](scripts/setup.bat)（Windows），即可一次完成本倉庫 10 個 Skill 與第三方 4 個 Skill 的安裝：

- **連結與複製策略**：一般支援 symlink 的 Agent（Cursor / Claude Code / Codex）會建立 symlink（Windows 無權限時自動改用 NTFS Junction）；**Antigravity**（含偵測到 Antigravity 時共用的 `~/.agents/skills` 與專案內的 `.agents/skills`）因目錄掃描器會略過目錄 symlink／Junction，預設改為**實體複製**（亦可用 `--copy` 強制全部改用實體複製）。
- **自動偵測 Agent（不加參數時）**：會自動檢查本機是否已存在 `.gemini/antigravity`、`.cursor`、`.claude`、`.codex`、`.agents`，偵測到幾個就一次全部安裝；若皆不存在則預設建立 Antigravity。
- **隨時查看操作指引與現況**：在終端機執行 `scripts\setup.bat --help`（或 `./scripts/setup.sh --help`）即可查看所有參數與常用範例；執行 `--list` 可列出所有 Skill 與目前安裝狀態。

```bash
# 查看完整說明與範例 / 目前安裝狀態
scripts\setup.bat --help
scripts\setup.bat --list

# Linux / macOS（自動偵測已安裝的 Agent）
./scripts/setup.sh

# Windows (CMD / PowerShell)（自動偵測已安裝的 Agent）
scripts\setup.bat

# 預覽將執行的動作（不寫檔；以下參數同樣適用於 Windows 的 scripts\setup.bat）
./scripts/setup.sh --dry-run

# 指定特定 Agent 目錄（或 --all 全裝、--local-only 只安裝本機 Skill、--skill <name> 只裝指定 Skill、--copy 強制實體複製、--target <dir> 自訂路徑）
./scripts/setup.sh --antigravity
./scripts/setup.sh --codex
./scripts/setup.sh --agents
./scripts/setup.sh --cursor
./scripts/setup.sh --claude
./scripts/setup.sh --all
./scripts/setup.sh --local-only
./scripts/setup.sh --skill analyze-code
./scripts/setup.sh --copy
```

### 安裝到指定專案資料夾（Project-Scoped）

使用 `--project <專案根目錄>` 即可將 Skill 安裝到單一專案內（不影響全域設定），預設寫入 `<專案>/.agents/skills/`（並自動為 Antigravity 採用實體複製）；亦可搭配 `--cursor`、`--claude`、`--all` 或 `--skill`：

```bash
# 安裝到指定專案的 .agents/skills/（Antigravity / Codex 共用，自動實體複製）
scripts\setup.bat --project D:\MyProject
./scripts/setup.sh --project /path/to/my-project

# 只將特定本機 Skill 裝進指定專案
scripts\setup.bat --project D:\MyProject --local-only --skill analyze-code --skill learn-concept

# 同時裝進專案內的 .agents/skills、.cursor/skills 與 .claude/skills
scripts\setup.bat --project D:\MyProject --all

# 查看該專案目前安裝狀態
scripts\setup.bat --list --project D:\MyProject
```

### 移除 Skill（單一或全部）

使用 `--uninstall`（別名 `--remove`）即可從全域或 `--project` 指定的資料夾安全移除本套件安裝的 Skill（僅刪除指定 Skill 資料夾／連結，不會影響同一目錄下其他內建或自訂 Skill）：

```bash
# 移除全部由本套件管理的 Skill（本機 10 個 + 第三方 4 個）
./scripts/setup.sh --uninstall
scripts\setup.bat --uninstall

# 只移除單一（或多個）指定 Skill
./scripts/setup.sh --uninstall --skill analyze-code
scripts\setup.bat --uninstall --skill analyze-code --skill learn-concept

# 僅移除本機第一方 Skill（保留第三方 Skill）
scripts\setup.bat --uninstall --local-only

# 從指定專案資料夾移除單一或全部 Skill
scripts\setup.bat --uninstall --project D:\MyProject --skill analyze-code
scripts\setup.bat --uninstall --project D:\MyProject

# 搭配特定 Agent 或 --dry-run 預覽將刪除的路徑
scripts\setup.bat --uninstall --skill analyze-code --antigravity --dry-run
```

若要手動單獨掛載本倉庫 Skill 至支援 symlink 的 Agent（如 Codex / Claude / Cursor），可使用 symlink（注意 Antigravity 會略過 symlink／Junction，建議直接執行 `setup.sh`／`setup.bat` 複製安裝）：

```bash
ln -s /path/to/cdfq-skill-kit/analyze-code         ~/.codex/skills/analyze-code
ln -s /path/to/cdfq-skill-kit/code-style           ~/.codex/skills/code-style
ln -s /path/to/cdfq-skill-kit/extract-spec         ~/.codex/skills/extract-spec
ln -s /path/to/cdfq-skill-kit/hw-bringup           ~/.codex/skills/hw-bringup
ln -s /path/to/cdfq-skill-kit/llm-wiki-maintenance ~/.codex/skills/llm-wiki-maintenance
ln -s /path/to/cdfq-skill-kit/logging-style        ~/.codex/skills/logging-style
ln -s /path/to/cdfq-skill-kit/pdf-to-wiki          ~/.codex/skills/pdf-to-wiki
ln -s /path/to/cdfq-skill-kit/resource-audit       ~/.codex/skills/resource-audit
```

更新倉庫內容時只需 `git pull`：透過 symlink／Junction 掛載的目錄會自動同步；**Antigravity 的實體複製目錄**則需再執行一次 `./scripts/setup.sh --local-only`（或 `scripts\setup.bat --local-only`）同步。若第三方 Skill 有上游更新，重新執行 `./scripts/setup.sh` 或 `scripts\setup.bat` 即可。

## License

見 [LICENSE](LICENSE)。
