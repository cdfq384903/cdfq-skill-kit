# llm-wiki-maintenance

跨專案個人／團隊知識庫（預設目錄為專案內的 `LLM_WIKI/`）管理 Skill。參考 Andrej Karpathy 的 LLM Wiki 設計模式並加上可追溯性與完整性檢查，支援 `init`、`ingest`、`query`、`lint` 四種操作，並附帶確定性 Python 驗證腳本。

## 知識庫目錄結構

```text
LLM_WIKI/
├── raw/        # 不可變原始輸入（pdf-to-wiki 產出的 .md 草稿、Datasheet、筆記）
├── sources/    # 單一來源精煉摘要（含 YAML frontmatter: source_raw 與 source_sha256）
├── topics/     # 跨來源主題知識頁（狀態機、暫存器規範、領域縮寫表等）
├── index.md    # 知識庫總索引
└── log.md      # 只增不改（append-only）的維護與驗證紀錄
```

## 目錄與檔案

- [SKILL.md](SKILL.md)：定義 `init`、`ingest`、`query`、`lint` 四大操作流程與反虛報原則。
- [schema.md](references/schema.md)：各層職責、`sources/*.md` YAML frontmatter 規格與證據紀律。
- [templates.md](references/templates.md)：`index.md`、`log.md`、`sources/*.md`、`topics/*.md` 標準範本。
- [wiki_verify.py](scripts/wiki_verify.py)：確定性檢查工具，實測 `raw/` SHA-256、所有相對連結與 `#heading-anchor`。
- [openai.yaml](agents/openai.yaml)：UI 顯示名稱與預設提示詞。

## 怎麼用

### 1. 初始化知識庫（`init`）
```text
用 $llm-wiki-maintenance 在這個專案初始化 LLM_WIKI/。
```

### 2. 匯入新資料（`ingest`）
把新筆記或 `$pdf-to-wiki` 產出的 `.md` 放進 `LLM_WIKI/raw/` 後：
```text
LLM_WIKI 的 raw 有新資料，請用 $llm-wiki-maintenance 執行 ingest。
```
AI 會先掃描 SHA-256 找出 `NEW` / `MODIFIED` 檔案 → 產出／更新 `sources/` → 整合進 `topics/` → 更新 `index.md` 與 `log.md` → 跑 `wiki_verify.py verify` 實測回報結果。

### 3. 查詢與沉澱（`query`）
```text
用 $llm-wiki-maintenance 查詢 CMIS 5.4 的 Module State Machine 降功率切換條件，並附上來源頁碼。
```

### 4. 健康檢查（`lint`）
```text
請用 $llm-wiki-maintenance 對 LLM_WIKI 執行 lint 驗證，檢查斷裂連結、錨點與 SHA-256 一致性。
```

## CLI 驗證腳本手動用法

```bash
python3 llm-wiki-maintenance/scripts/wiki_verify.py init LLM_WIKI
python3 llm-wiki-maintenance/scripts/wiki_verify.py scan LLM_WIKI
python3 llm-wiki-maintenance/scripts/wiki_verify.py verify LLM_WIKI --strict
```

## 與其他 Skill 連動

- **上游匯入**：搭配 **`$extract-spec`** + **`$pdf-to-wiki`** 將大型 Spec 拆解轉換後放入 `LLM_WIKI/raw/`。
- **下游開發**：**`$code-style`** 與 **`$logging-style`** 寫碼前會優先查詢 `LLM_WIKI/` 內的詞彙與規格限制，確保實作與知識庫一致。
