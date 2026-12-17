# spec-driven-dev

以 **Spec 與 `LLM_WIKI/`** 為核心的開發追蹤工作流：從讀取規格與程式基線開始，先交規劃大綱取得確認，再展開至 `doc/tasks/<task-slug>-tracker.md` 進行五態追蹤（`TODO`/`DOING`/`PARTIAL`/`DONE`/`BLOCKED`），並強制每段驗證留下實測證據。

## 適用情境

- 依技術規格書（例如 OIF CMIS §6.3、OCPP、I²C/I3C 協定）在嵌入式平台或應用層進行跨模組開發與移植。
- 需要把大任務拆成 Milestone 與細項、跨多個對話接續開發，且要求 Agent 誠實區分「已實測通過 `[x]`」與「缺實板／儀器待驗證 `[~]`」或「阻塞 `[!]`」。

## 目錄與檔案

- [SKILL.md](SKILL.md)：定義 5 態狀態標記、不可違反界線、三層規則治理（Golden Rule `AGENTS.md`／專案 Subrule `.agents/rules/`／任務規則 `doc/tasks/` 與升級閘門）與 4 階段工作流程（基線讀取 → 大綱與 Git 提交策略確認 → 追蹤檔展開 → 分批執行、兩段式 commit 留證與驗證）。
- [tracker-template.md](references/tracker-template.md)：整合規劃書（目標、Spec 依據、基線、驗證手法 `V01..Vn`）與開發追蹤表（Milestone、驗收證據、驗證紀錄）。
- [tracker_check.py](scripts/tracker_check.py)：確定性進度統計與防呆檢查腳本（支援 `init`、`status`、`check`）。
- [openai.yaml](agents/openai.yaml)：UI 顯示名稱與預設提示詞。

## 怎麼用

### 1. 發起新開發任務（先產出大綱確認）
```text
用 /spec-driven-dev 參考 LLM_WIKI 裡的 CMIS §6.3，幫我規劃將 CMIS 狀態機實作在 F280049C EVM 的方案，先給我大綱與驗證手法，確認後再展開追蹤檔。
```

### 2. 接續既有追蹤檔繼續開發
```text
用 /spec-driven-dev 讀取 doc/tasks/cmis-fsm-tracker.md，接續下一個未完成的 Milestone 實作並補齊驗證紀錄。
```

### 3. 手動執行進度與防呆檢查（選用）
```bash
# 查看單一追蹤檔或整個 doc/tasks/ 目錄進度
python3 <skill-dir>/scripts/tracker_check.py status doc/tasks/cmis-fsm-tracker.md
python3 <skill-dir>/scripts/tracker_check.py status doc/tasks

# 檢查結構與驗證證據一致性（結案時可加 --strict）
python3 <skill-dir>/scripts/tracker_check.py check doc/tasks/cmis-fsm-tracker.md
python3 <skill-dir>/scripts/tracker_check.py check doc/tasks/cmis-fsm-tracker.md --strict
```

## 與其他 Skill 連動

1. **規格準備**：`extract-spec` → `pdf-to-wiki` → `llm-wiki-maintenance`（先建好 `LLM_WIKI/`）。
2. **規劃與開發追蹤**：`spec-driven-dev`（搭配 `analyze-code` 看現有基線、`grill-me` 釐清模糊規格）。
3. **寫程式品質守護**：執行階段自動遵守 `code-style`、`logging-style`（`standard` / `baremetal-lite`）與 `karpathy-guidelines`。
