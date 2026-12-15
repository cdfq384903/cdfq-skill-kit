#!/usr/bin/env python3
"""Initialize, summarize, and verify spec-driven development tracker files."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import json
from pathlib import Path
import re
import sys


TASK_LINE_RE = re.compile(r"^\s*-\s*\[(?P<mark>.)\]\s+(?P<text>.+?)\s*$")
HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*$")
FENCE_RE = re.compile(r"^\s*(```|~~~)")
SAFE_SLUG_RE = re.compile(r"[^A-Za-z0-9._-]+")

STATUS_MAP = {
    "x": "DONE",
    " ": "TODO",
    ">": "DOING",
    "~": "PARTIAL",
    "!": "BLOCKED",
}

REQUIRED_SECTION_KEYWORDS = (
    ("目標", "目的"),
    ("原則", "約束"),
    ("基準",),
    ("驗證紀錄",),
)

STARTER_TEMPLATE = """# {title}

## 1. 目標、參考依據與範圍

- **目標摘要**：[待填寫目標與平台]
- **Spec 與知識庫來源**：
  - [例如：LLM_WIKI/sources/...]
- **In Scope（本次實作）**：[...]
- **Out of Scope（本次不做／後續項目）**：[...]

### 任務狀態標記
- `[ ]` **TODO**：尚未開始
- `[>]` **DOING**：正在執行中
- `[~]` **PARTIAL**：部分完成（需註明剩餘條件）
- `[x]` **DONE**：已完成並通過實測驗證（已附證據紀錄）
- `[!]` **BLOCKED**：遭到阻塞（必須記錄阻塞原因）

## 2. 開發原則與設計約束

- [填寫架構邊界、記憶體／ISR 約束與測試紀律]

## 3. 目前基準狀態與修改範圍

- **範例／程式碼基線**：[...]
- **Git 提交／推送策略**：[待確認：自動 commit+push（branch: ...）／僅自動本地 commit／手動管理／無 Git repository]

基準 checklist：
- [ ] [確認目前基準可編譯／測試]

基準驗證指令：
```text
# 待填入實際驗證指令
```
預期結果：`...`

## 4. 驗證手法總表（驗收案例 `V01..Vn`）

| ID | 驗證目標 | 驗證手法 | 通過準則 | 狀態 |
|---|---|---|---|---|
| `V01` | [待填入] | Host Unit Test | [待填入] | `[ ]` |

## 5. Milestone 任務拆解與驗收證據

### Milestone 01：基準對齊與核心實作
狀態：`[ ]` 尚未開始

- [ ] [待拆解子任務]

驗收證據：
- [ ] [待填入驗收條件]

## 6. 建議執行順序

1. [步驟 1]

## 7. 驗證紀錄

每完成一項驗證或子任務就新增一筆紀錄。不可只憑 Code Inspection 就將可測試項目改為 `[x]`。

紀錄範本：
```text
日期：
任務：
Commit 或 Working Tree 參考：
環境：
測試指令或硬體配置：
觀察結果：
證據檔案或 Test Name：
剩餘限制：
```
"""


@dataclass
class TaskItem:
    """Represents a single Markdown task checklist item."""

    line: int
    section: str
    mark: str
    status: str
    text: str
    note: str = ""


def sanitize_task_slug(raw_slug: str) -> str:
    """Validate and normalize a task slug into a safe filename stem."""
    cleaned = raw_slug.strip()
    if not cleaned or cleaned in (".", "..") or "/" in cleaned or "\\" in cleaned:
        raise ValueError(f"Invalid task slug: {raw_slug!r}")
    normalized = SAFE_SLUG_RE.sub("-", cleaned).strip(".-")
    if not normalized:
        raise ValueError(f"Task slug contains no usable characters: {raw_slug!r}")
    if normalized.endswith("-tracker"):
        return normalized
    if normalized.endswith(".md"):
        normalized = normalized[:-3]
    return f"{normalized}-tracker"


def extract_inline_or_sub_note(text: str, sub_lines: list[str]) -> str:
    """Extract explanation text after delimiters or from indented continuation lines."""
    sub_text = " ".join(line.strip().lstrip("-* ").strip() for line in sub_lines if line.strip())
    if sub_text:
        return sub_text
    for sep in ("；", ";", "：", ":", "—", "--"):
        if sep in text:
            _, tail = text.split(sep, 1)
            if tail.strip():
                return tail.strip()
    return ""


def parse_tracker(tracker_path: Path) -> dict[str, object]:
    """Parse headings, task items, and verification records from a tracker Markdown file."""
    lines = tracker_path.read_text(encoding="utf-8", errors="replace").lstrip("\ufeff").splitlines()
    headings: list[str] = []
    tasks: list[TaskItem] = []
    invalid_marks: list[tuple[int, str]] = []
    verification_blocks: list[list[str]] = []

    in_fence = False
    in_verification_section = False
    current_h2 = "Top"
    current_section = "Top"
    current_fence_lines: list[str] = []
    current_plain_lines: list[str] = []

    idx = 0
    while idx < len(lines):
        line = lines[idx]
        if FENCE_RE.match(line):
            if current_plain_lines:
                verification_blocks.append(current_plain_lines)
                current_plain_lines = []
            if in_fence:
                if in_verification_section and current_fence_lines:
                    verification_blocks.append(current_fence_lines)
                current_fence_lines = []
                in_fence = False
            else:
                in_fence = True
                current_fence_lines = []
            idx += 1
            continue

        if in_fence:
            if in_verification_section:
                current_fence_lines.append(line)
            idx += 1
            continue

        heading_match = HEADING_RE.match(line)
        if heading_match:
            if current_plain_lines:
                verification_blocks.append(current_plain_lines)
                current_plain_lines = []
            level = len(heading_match.group(1))
            title = heading_match.group(2).strip()
            headings.append(title)
            if level == 2:
                current_h2 = title
                current_section = title
                in_verification_section = "驗證紀錄" in title
            elif level >= 3:
                current_section = f"{current_h2} / {title}"
            idx += 1
            continue

        if in_verification_section:
            if not line.strip() or line.strip() == "---":
                if current_plain_lines:
                    verification_blocks.append(current_plain_lines)
                    current_plain_lines = []
            else:
                current_plain_lines.append(line)

        task_match = TASK_LINE_RE.match(line)
        if task_match:
            mark = task_match.group("mark")
            text = task_match.group("text").strip()
            sub_lines: list[str] = []
            lookahead = idx + 1
            while lookahead < len(lines):
                next_line = lines[lookahead]
                if (
                    not next_line.strip()
                    or FENCE_RE.match(next_line)
                    or HEADING_RE.match(next_line)
                    or TASK_LINE_RE.match(next_line)
                ):
                    break
                if next_line.startswith((" ", "\t")):
                    sub_lines.append(next_line)
                    lookahead += 1
                else:
                    break

            if mark in STATUS_MAP:
                note = extract_inline_or_sub_note(text, sub_lines)
                tasks.append(
                    TaskItem(
                        line=idx + 1,
                        section=current_section,
                        mark=mark,
                        status=STATUS_MAP[mark],
                        text=text,
                        note=note,
                    )
                )
            else:
                invalid_marks.append((idx + 1, mark))
            idx = lookahead
            continue

        idx += 1

    if current_plain_lines:
        verification_blocks.append(current_plain_lines)

    filled_records = count_filled_verification_records(verification_blocks)
    return {
        "path": str(tracker_path),
        "headings": headings,
        "tasks": tasks,
        "invalid_marks": invalid_marks,
        "filled_verification_records": filled_records,
    }


def count_filled_verification_records(blocks: list[list[str]]) -> int:
    """Count verification log blocks containing real non-placeholder date and result data."""
    count = 0
    for block in blocks:
        fields: dict[str, str] = {}
        for raw_line in block:
            stripped = raw_line.strip()
            if "：" in stripped:
                key, val = stripped.split("：", 1)
            elif ":" in stripped:
                key, val = stripped.split(":", 1)
            else:
                continue
            fields[key.strip()] = val.strip()

        date_val = fields.get("日期", "")
        obs_val = fields.get("觀察結果", "")
        ev_val = fields.get("證據檔案或 Test Name", "") or fields.get("證據檔案", "")
        is_placeholder = (
            not date_val
            or "YYYY" in date_val
            or date_val == "..."
            or not (obs_val or ev_val)
            or obs_val == "..."
        )
        if not is_placeholder:
            count += 1
    return count


def build_status_summary(parsed: dict[str, object]) -> dict[str, object]:
    """Compute counts and active items from a parsed tracker file."""
    tasks: list[TaskItem] = parsed["tasks"]  # type: ignore[assignment]
    counts = {name: 0 for name in ("DONE", "DOING", "PARTIAL", "BLOCKED", "TODO")}
    for item in tasks:
        counts[item.status] += 1

    total = len(tasks)
    done_pct = round((counts["DONE"] / total) * 100.0, 1) if total else 0.0
    return {
        "file": parsed["path"],
        "total": total,
        "counts": counts,
        "done_percent": done_pct,
        "filled_verification_records": parsed["filled_verification_records"],
        "doing": [{"line": t.line, "section": t.section, "text": t.text} for t in tasks if t.status == "DOING"],
        "partial": [
            {"line": t.line, "section": t.section, "text": t.text, "note": t.note}
            for t in tasks
            if t.status == "PARTIAL"
        ],
        "blocked": [
            {"line": t.line, "section": t.section, "text": t.text, "note": t.note}
            for t in tasks
            if t.status == "BLOCKED"
        ],
    }


def build_check_report(parsed: dict[str, object], strict: bool) -> dict[str, object]:
    """Validate structure, status annotations, and verification evidence."""
    headings: list[str] = parsed["headings"]  # type: ignore[assignment]
    tasks: list[TaskItem] = parsed["tasks"]  # type: ignore[assignment]
    invalid_marks: list[tuple[int, str]] = parsed["invalid_marks"]  # type: ignore[assignment]
    records: int = parsed["filled_verification_records"]  # type: ignore[assignment]

    errors: list[str] = []
    warnings: list[str] = []

    joined_headings = "\n".join(headings)
    for keyword_group in REQUIRED_SECTION_KEYWORDS:
        if not any(kw in joined_headings for kw in keyword_group):
            errors.append(f"[MISSING_SECTION] Missing required section matching: {' / '.join(keyword_group)}")

    for line_no, mark in invalid_marks:
        errors.append(f"[INVALID_MARK] line {line_no}: unsupported checkbox '[{mark}]' (expected ' ', '>', '~', 'x', or '!')")

    done_count = sum(1 for item in tasks if item.status == "DONE")
    if done_count > 0 and records == 0:
        errors.append(
            f"[NO_EVIDENCE_LOG] {done_count} task(s) marked [x], but no filled verification record found under '驗證紀錄'."
        )

    for item in tasks:
        if item.status == "BLOCKED" and not item.note:
            errors.append(f"[MISSING_BLOCK_REASON] line {item.line}: [!] task must record a blocking reason: {item.text}")
        elif item.status == "PARTIAL" and not item.note:
            warnings.append(f"[MISSING_PARTIAL_NOTE] line {item.line}: [~] task should record remaining work/condition: {item.text}")

    if strict:
        incomplete = [item for item in tasks if item.status != "DONE"]
        if incomplete:
            errors.append(f"[STRICT_INCOMPLETE] {len(incomplete)} task(s) are not yet [x] DONE.")

    return {
        "file": parsed["path"],
        "passed": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
        "summary": build_status_summary(parsed),
    }


def resolve_tracker_files(target: str) -> list[Path]:
    """Return list of tracker markdown files from a file or directory path."""
    path = Path(target).resolve()
    if path.is_file():
        return [path]
    if path.is_dir():
        files = sorted(path.glob("*-tracker.md"))
        if not files:
            files = sorted(path.glob("*.md"))
        if not files:
            raise FileNotFoundError(f"No tracker Markdown files found in {path}")
        return files
    raise FileNotFoundError(f"Tracker path not found: {path}")


def handle_init(args: argparse.Namespace) -> int:
    """Create a starter tracker file under doc/tasks/<slug>-tracker.md."""
    slug = sanitize_task_slug(args.task)
    out_dir = Path(args.dir)
    out_path = out_dir / f"{slug}.md"
    if out_path.exists() and not args.force:
        print(f"Error: tracker already exists: {out_path} (use --force to overwrite)", file=sys.stderr)
        return 1

    title = args.title.strip() if args.title else slug.replace("-tracker", "").replace("-", " ").upper()
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path.write_text(STARTER_TEMPLATE.format(title=title), encoding="utf-8")
    print(f"[init] created {out_path}")
    return 0


def handle_status(args: argparse.Namespace) -> int:
    """Print progress summary for one or more tracker files."""
    files = resolve_tracker_files(args.target)
    summaries = [build_status_summary(parse_tracker(f)) for f in files]

    if args.json:
        print(json.dumps(summaries if len(summaries) > 1 else summaries[0], indent=2, ensure_ascii=False))
        return 0

    for summary in summaries:
        c = summary["counts"]  # type: ignore[index]
        print(f"Tracker: {summary['file']}")
        print(
            f"Progress: {c['DONE']}/{summary['total']} DONE ({summary['done_percent']}%) | "
            f"DOING={c['DOING']} PARTIAL={c['PARTIAL']} BLOCKED={c['BLOCKED']} TODO={c['TODO']} | "
            f"Evidence records={summary['filled_verification_records']}"
        )
        for label, key in (("DOING [>]", "doing"), ("PARTIAL [~]", "partial"), ("BLOCKED [!]", "blocked")):
            items = summary[key]  # type: ignore[index]
            if items:
                print(f"  {label}:")
                for entry in items:
                    note_suffix = f" ({entry['note']})" if entry.get("note") else ""
                    print(f"    - L{entry['line']} [{entry['section']}]: {entry['text']}{note_suffix}")
    return 0


def handle_check(args: argparse.Namespace) -> int:
    """Run structural and evidence consistency checks on tracker files."""
    files = resolve_tracker_files(args.target)
    reports = [build_check_report(parse_tracker(f), args.strict) for f in files]
    all_passed = all(r["passed"] for r in reports)

    if args.json:
        print(json.dumps(reports if len(reports) > 1 else reports[0], indent=2, ensure_ascii=False))
        return 0 if all_passed else 1

    for report in reports:
        status_label = "PASS" if report["passed"] else "FAIL"
        print(f"[{status_label}] {report['file']}")
        for err in report["errors"]:  # type: ignore[attr-defined]
            print(f"  ERROR: {err}")
        for warn in report["warnings"]:  # type: ignore[attr-defined]
            print(f"  WARN:  {warn}")
    return 0 if all_passed else 1


def build_parser() -> argparse.ArgumentParser:
    """Build CLI argument parser."""
    parser = argparse.ArgumentParser(
        description="Initialize, summarize, and verify spec-driven development trackers."
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    init_parser = subparsers.add_parser("init", help="Create doc/tasks/<task>-tracker.md skeleton.")
    init_parser.add_argument("task", help="Task slug (e.g. f280049c-cmis-msm).")
    init_parser.add_argument("--dir", default="doc/tasks", help="Target directory (default: doc/tasks).")
    init_parser.add_argument("--title", default="", help="Document title.")
    init_parser.add_argument("--force", action="store_true", help="Overwrite existing tracker file.")
    init_parser.set_defaults(func=handle_init)

    status_parser = subparsers.add_parser("status", help="Show progress counts and active/blocked tasks.")
    status_parser.add_argument("target", nargs="?", default="doc/tasks", help="Tracker file or directory.")
    status_parser.add_argument("--json", action="store_true", help="Output JSON summary.")
    status_parser.set_defaults(func=handle_status)

    check_parser = subparsers.add_parser("check", help="Validate structure, blocked reasons, and evidence logs.")
    check_parser.add_argument("target", nargs="?", default="doc/tasks", help="Tracker file or directory.")
    check_parser.add_argument("--strict", action="store_true", help="Fail unless all tasks are [x] DONE.")
    check_parser.add_argument("--json", action="store_true", help="Output JSON report.")
    check_parser.set_defaults(func=handle_check)
    return parser


def main(argv: list[str] | None = None) -> int:
    """CLI entry point."""
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except (ValueError, FileNotFoundError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
