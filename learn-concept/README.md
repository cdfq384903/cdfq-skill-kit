# learn-concept

針對分析專案過程中遇到的陌生技術名詞、協定或實作概念，以**高中程度白話講解 → 確認測驗題數 → 單選題連勝測驗 → 可選筆記沉澱**的方式，確保真的理解而不只是看過名詞解釋。

## 適用情境

- 用 `/analyze-code` 看完專案架構後，針對其中不懂的片段技術（例如 `DMA`、`I3C DAA`、`Interrupt Latency`、`Opaque Pointer`、`State Machine` 等）逐一深入搞懂。
- 希望 AI 用生活類比、實務情境與技術演進脈絡教會你，學完後自訂題數（至少 3 題，預設 3 題）用選擇題考到連續答對才算 Pass。

## 教學與測驗機制

1. **5 面向白話教學**：一句話類比、誕生背景與痛點、實際／專案情境、後續技術演進、現今常用程度。
2. **詢問題數並一題一題測驗**：學完後先問你想做幾題（`N >= 3`，預設 `3`），難度依 `Easy : Medium : Hard ≈ 3 : 2 : 1` 比例由淺入深出題；每次只出 1 題單選題（A/B/C/D），答對累積連勝（`1/N` → `...` → `N/N` Pass），答錯連勝歸零並針對盲點補講解後重出新題。
3. **可選筆記存檔**：Pass 後提供精簡記憶卡，僅在明確要求時才寫入 `LLM_WIKI/` 或指定 `.md` 檔。

## 怎麼用

依使用的 AI 工具以 `/learn-concept`（Antigravity / Claude Code / Cursor）、`$learn-concept`（Codex）或直接點名觸發：

```text
用 /learn-concept 教我什麼是 µDMA（Micro DMA）？請結合剛才分析的 M450 專案說明
```

```text
用 /learn-concept 講解 C 語言的 Function Pointer Ops（策略模式），講完直接考我
```

## 與其他 Skill 連動

- 先用 **`/analyze-code`** 盤點專案架構並找出不熟悉的技術概念 → 再用 **`/learn-concept`** 逐一學懂並通過 3 連勝測驗 → 必要時沉澱進 **`/llm-wiki-maintenance`**。
