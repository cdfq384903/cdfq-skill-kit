#!/usr/bin/env python3
"""Deterministic integrity, SHA-256, and Markdown link/anchor checks for LLM Wiki."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import unicodedata
from urllib.parse import unquote


IGNORED_FILENAMES = {".DS_Store", ".gitkeep", "Thumbs.db"}
EXTERNAL_SCHEMES = ("http://", "https://", "mailto:", "tel:", "data:", "javascript:")

HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*#*\s*$")
HTML_ANCHOR_RE = re.compile(r"""<a\s+[^>]*(?:id|name)=["']([^"']+)["'][^>]*>""", re.IGNORECASE)
LINK_RE = re.compile(r"(?<!!)\[([^\]]+)\]\(([^)]+)\)")
FRONTMATTER_RE = re.compile(r"^---\r?\n(.*?)\r?\n---\r?\n", re.DOTALL)


@dataclass(frozen=True)
class SourceRecord:
    """Metadata extracted from a sources/*.md YAML frontmatter block."""

    source_md: Path
    source_raw: str
    source_sha256: str


def compute_sha256(file_path: Path) -> str:
    """Compute lowercase SHA-256 hex digest using buffered reads."""
    digest = hashlib.sha256()
    with file_path.open("rb") as handle:
        while chunk := handle.read(65536):
            digest.update(chunk)
    return digest.hexdigest()


def get_pdf_page_count(pdf_path: Path) -> int | None:
    """Return PDF page count via pdfinfo when available, else None."""
    if not shutil.which("pdfinfo"):
        return None
    result = subprocess.run(
        ["pdfinfo", str(pdf_path)],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        return None
    for line in result.stdout.splitlines():
        if line.startswith("Pages:"):
            raw_val = line.split(":", 1)[1].strip()
            if raw_val.isdigit():
                return int(raw_val)
    return None


def parse_frontmatter(md_path: Path) -> dict[str, str]:
    """Parse simple key: value YAML frontmatter from the top of a Markdown file."""
    text = md_path.read_text(encoding="utf-8", errors="replace")
    match = FRONTMATTER_RE.match(text)
    if not match:
        return {}
    fields: dict[str, str] = {}
    for line in match.group(1).splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or ":" not in stripped:
            continue
        key, value = stripped.split(":", 1)
        cleaned = value.strip()
        if len(cleaned) >= 2 and cleaned[0] == cleaned[-1] and cleaned[0] in ("'", '"'):
            cleaned = cleaned[1:-1]
        fields[key.strip()] = cleaned
    return fields


def normalize_raw_rel(raw_ref: str) -> str:
    """Normalize a source_raw reference to a POSIX path relative to the KB root."""
    normalized = Path(raw_ref.strip()).as_posix().lstrip("./")
    if normalized and not normalized.startswith("raw/"):
        normalized = f"raw/{normalized}"
    return normalized


def collect_raw_files(kb_dir: Path) -> dict[str, str]:
    """Return mapping of 'raw/...' relative POSIX path -> SHA-256 hex digest."""
    raw_dir = kb_dir / "raw"
    if not raw_dir.is_dir():
        return {}
    results: dict[str, str] = {}
    for path in sorted(raw_dir.rglob("*")):
        if not path.is_file() or path.name in IGNORED_FILENAMES:
            continue
        rel = path.relative_to(kb_dir).as_posix()
        results[rel] = compute_sha256(path)
    return results


def collect_source_records(kb_dir: Path) -> tuple[list[SourceRecord], list[str]]:
    """Collect SourceRecord entries from sources/**/*.md and list files missing metadata."""
    sources_dir = kb_dir / "sources"
    if not sources_dir.is_dir():
        return [], []
    records: list[SourceRecord] = []
    missing_meta: list[str] = []
    for md_path in sorted(sources_dir.rglob("*.md")):
        meta = parse_frontmatter(md_path)
        raw_ref = meta.get("source_raw", "").strip()
        sha = meta.get("source_sha256", "").strip().lower()
        if not raw_ref or not re.fullmatch(r"[0-9a-f]{64}", sha):
            missing_meta.append(md_path.relative_to(kb_dir).as_posix())
            continue
        records.append(
            SourceRecord(
                source_md=md_path,
                source_raw=normalize_raw_rel(raw_ref),
                source_sha256=sha,
            )
        )
    return records, missing_meta


def github_slugify(heading_text: str) -> str:
    """Convert a Markdown heading to a GitHub-compatible anchor slug."""
    text = re.sub(r"`([^`]*)`", r"\1", heading_text)
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    text = re.sub(r"<[^>]+>", "", text)
    text = text.strip().lower()

    out_chars: list[str] = []
    for ch in text:
        if ch.isspace() or ch == "-":
            out_chars.append("-")
            continue
        if ch == "_" or ch.isalnum():
            out_chars.append(ch)
            continue
        category = unicodedata.category(ch)
        if category.startswith(("L", "N")):
            out_chars.append(ch)
    return "".join(out_chars)


def extract_anchors(md_path: Path) -> set[str]:
    """Extract all valid heading slugs and explicit HTML anchor IDs from a Markdown file."""
    text = md_path.read_text(encoding="utf-8", errors="replace")
    anchors: set[str] = set()
    slug_counts: dict[str, int] = {}
    in_fence = False
    fence_char = ""

    for line in text.splitlines():
        stripped = line.lstrip()
        if stripped.startswith(("```", "~~~")):
            marker = stripped[:3]
            if not in_fence:
                in_fence = True
                fence_char = marker
            elif stripped.startswith(fence_char):
                in_fence = False
                fence_char = ""
            continue
        if in_fence:
            continue

        for html_match in HTML_ANCHOR_RE.finditer(line):
            anchors.add(html_match.group(1).strip().lower())

        heading_match = HEADING_RE.match(line)
        if heading_match:
            base_slug = github_slugify(heading_match.group(2))
            if not base_slug:
                continue
            count = slug_counts.get(base_slug, 0)
            slug = base_slug if count == 0 else f"{base_slug}-{count}"
            slug_counts[base_slug] = count + 1
            anchors.add(slug)

    return anchors


def iter_wiki_markdown_files(kb_dir: Path) -> list[Path]:
    """List managed Markdown files inside index.md, log.md, sources/, and topics/."""
    files: list[Path] = []
    for top_name in ("index.md", "log.md"):
        candidate = kb_dir / top_name
        if candidate.is_file():
            files.append(candidate)
    for folder_name in ("sources", "topics"):
        folder = kb_dir / folder_name
        if folder.is_dir():
            files.extend(sorted(folder.rglob("*.md")))
    return files


def strip_inline_code(line: str) -> str:
    """Remove inline backtick spans from a single Markdown line."""
    return re.sub(r"`[^`]*`", "", line)


def verify_links_and_anchors(kb_dir: Path) -> dict[str, object]:
    """Validate relative file links and heading anchors across managed Markdown files."""
    wiki_files = iter_wiki_markdown_files(kb_dir)
    anchor_cache: dict[Path, set[str]] = {}
    links_checked = 0
    anchors_checked = 0
    broken_links: list[dict[str, object]] = []
    broken_anchors: list[dict[str, object]] = []
    linked_targets: set[Path] = set()
    index_links: set[Path] = set()

    for md_path in wiki_files:
        text = md_path.read_text(encoding="utf-8", errors="replace")
        rel_src = md_path.relative_to(kb_dir).as_posix()
        in_fence = False
        fence_char = ""

        for line_num, line in enumerate(text.splitlines(), start=1):
            stripped = line.lstrip()
            if stripped.startswith(("```", "~~~")):
                marker = stripped[:3]
                if not in_fence:
                    in_fence = True
                    fence_char = marker
                elif stripped.startswith(fence_char):
                    in_fence = False
                    fence_char = ""
                continue
            if in_fence:
                continue

            cleaned_line = strip_inline_code(line)
            for match in LINK_RE.finditer(cleaned_line):
                raw_target = match.group(2).strip()
                if not raw_target:
                    continue
                if raw_target.startswith("<") and ">" in raw_target:
                    raw_target = raw_target[1 : raw_target.index(">")].strip()
                else:
                    raw_target = raw_target.split()[0]

                if raw_target.lower().startswith(EXTERNAL_SCHEMES):
                    continue

                links_checked += 1
                file_part, _, anchor_part = raw_target.partition("#")
                file_part = unquote(file_part)
                anchor_part = unquote(anchor_part).strip().lower()

                target_path = md_path if not file_part else (md_path.parent / file_part).resolve()
                if not target_path.exists():
                    broken_links.append(
                        {"file": rel_src, "line": line_num, "target": raw_target}
                    )
                    continue

                linked_targets.add(target_path)
                if md_path.name == "index.md":
                    index_links.add(target_path)

                if anchor_part:
                    anchors_checked += 1
                    if target_path.is_file() and target_path.suffix.lower() == ".md":
                        if target_path not in anchor_cache:
                            anchor_cache[target_path] = extract_anchors(target_path)
                        if anchor_part not in anchor_cache[target_path]:
                            broken_anchors.append(
                                {"file": rel_src, "line": line_num, "target": raw_target}
                            )

    unindexed: list[str] = []
    for folder_name in ("sources", "topics"):
        folder = kb_dir / folder_name
        if not folder.is_dir():
            continue
        for page in sorted(folder.rglob("*.md")):
            if page.resolve() not in index_links:
                unindexed.append(page.relative_to(kb_dir).as_posix())

    return {
        "files_scanned": len(wiki_files),
        "links_checked": links_checked,
        "anchors_checked": anchors_checked,
        "broken_links": broken_links,
        "broken_anchors": broken_anchors,
        "unindexed": unindexed,
    }


def handle_init(args: argparse.Namespace) -> int:
    """Scaffold raw/, sources/, topics/, index.md, and log.md without overwriting."""
    kb_dir = Path(args.kb_dir).resolve()
    for subdir in ("raw", "sources", "topics"):
        target = kb_dir / subdir
        created = not target.exists()
        target.mkdir(parents=True, exist_ok=True)
        print(f"[{'CREATED' if created else 'EXISTS'}] {target}")

    index_path = kb_dir / "index.md"
    if not index_path.exists():
        index_path.write_text(
            "# LLM Wiki 知識庫索引\n\n"
            "本索引為知識庫的總檢索入口；新增或更新來源後同步維護。\n\n"
            "## 主題知識（Topics）\n\n"
            "| 主題 | 說明 | 涵蓋來源 |\n"
            "|---|---|---|\n\n"
            "## 來源摘要（Sources）\n\n"
            "| 來源摘要 | 對應原始檔 | 版本 / 日期 | 狀態 |\n"
            "|---|---|---|---|\n",
            encoding="utf-8",
        )
        print(f"[CREATED] {index_path}")
    else:
        print(f"[EXISTS]  {index_path}")

    log_path = kb_dir / "log.md"
    if not log_path.exists():
        log_path.write_text(
            "# LLM Wiki 維護日誌\n\n"
            "本檔案採只增不改（append-only）原則，記錄每次匯入、查詢沉澱與健康檢查結果。\n",
            encoding="utf-8",
        )
        print(f"[CREATED] {log_path}")
    else:
        print(f"[EXISTS]  {log_path}")
    return 0


def build_scan_report(kb_dir: Path) -> dict[str, object]:
    """Compare raw/ files and their SHA-256 digests against sources/ metadata."""
    raw_hashes = collect_raw_files(kb_dir)
    records, missing_meta = collect_source_records(kb_dir)
    recorded_by_raw: dict[str, list[SourceRecord]] = {}
    for rec in records:
        recorded_by_raw.setdefault(rec.source_raw, []).append(rec)

    new_files: list[dict[str, object]] = []
    modified_files: list[dict[str, object]] = []
    unchanged_files: list[dict[str, object]] = []
    large_pdfs: list[dict[str, object]] = []

    for rel_path, actual_sha in raw_hashes.items():
        full_path = kb_dir / rel_path
        if full_path.suffix.lower() == ".pdf":
            pages = get_pdf_page_count(full_path)
            if pages is not None and pages > 30:
                large_pdfs.append({"raw": rel_path, "pages": pages})

        matched = recorded_by_raw.get(rel_path)
        if not matched:
            new_files.append({"raw": rel_path, "sha256": actual_sha})
            continue

        all_match = all(rec.source_sha256 == actual_sha for rec in matched)
        if all_match:
            unchanged_files.append(
                {
                    "raw": rel_path,
                    "sha256": actual_sha,
                    "sources": [rec.source_md.relative_to(kb_dir).as_posix() for rec in matched],
                }
            )
        else:
            modified_files.append(
                {
                    "raw": rel_path,
                    "actual_sha256": actual_sha,
                    "recorded": [
                        {
                            "source": rec.source_md.relative_to(kb_dir).as_posix(),
                            "sha256": rec.source_sha256,
                        }
                        for rec in matched
                    ],
                }
            )

    missing_raw: list[dict[str, str]] = []
    for rec in records:
        if rec.source_raw not in raw_hashes:
            missing_raw.append(
                {
                    "source": rec.source_md.relative_to(kb_dir).as_posix(),
                    "expected_raw": rec.source_raw,
                }
            )

    return {
        "kb_dir": str(kb_dir),
        "raw_total": len(raw_hashes),
        "sources_with_sha256": len(records),
        "sources_missing_metadata": missing_meta,
        "new": new_files,
        "modified": modified_files,
        "unchanged": unchanged_files,
        "missing_raw": missing_raw,
        "large_pdfs": large_pdfs,
    }


def handle_scan(args: argparse.Namespace) -> int:
    """Run the scan subcommand."""
    kb_dir = Path(args.kb_dir).resolve()
    if not kb_dir.is_dir():
        print(f"Error: Knowledge base directory not found: {kb_dir}", file=sys.stderr)
        return 1

    report = build_scan_report(kb_dir)
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0

    print(f"KB: {kb_dir}")
    print(
        f"Raw files: {report['raw_total']} | "
        f"Sources with SHA-256: {report['sources_with_sha256']}"
    )
    for item in report["new"]:
        print(f"[NEW]       {item['raw']}  sha256={item['sha256']}")
    for item in report["modified"]:
        print(f"[MODIFIED]  {item['raw']}  actual={item['actual_sha256']}")
    for item in report["unchanged"]:
        print(f"[UNCHANGED] {item['raw']}  sha256={item['sha256']}")
    for item in report["missing_raw"]:
        print(f"[MISSING]   {item['expected_raw']} (referenced by {item['source']})")
    for item in report["sources_missing_metadata"]:
        print(f"[NO_META]   {item} (missing source_raw or valid source_sha256)")
    for item in report["large_pdfs"]:
        print(
            f"[LARGE_PDF] {item['raw']} ({item['pages']} pages) -> "
            "recommend $extract-spec + $pdf-to-wiki before ingest"
        )
    return 0


def handle_verify(args: argparse.Namespace) -> int:
    """Run deterministic SHA-256, relative link, and heading anchor verification."""
    kb_dir = Path(args.kb_dir).resolve()
    if not kb_dir.is_dir():
        print(f"Error: Knowledge base directory not found: {kb_dir}", file=sys.stderr)
        return 1

    scan_report = build_scan_report(kb_dir)
    link_report = verify_links_and_anchors(kb_dir)
    combined = {"integrity": scan_report, "links": link_report}

    if args.json:
        print(json.dumps(combined, indent=2, ensure_ascii=False))
    else:
        print(f"KB: {kb_dir}")
        print(
            f"Links: {link_report['links_checked']} checked, "
            f"{len(link_report['broken_links'])} broken | "
            f"Anchors: {link_report['anchors_checked']} checked, "
            f"{len(link_report['broken_anchors'])} broken"
        )
        print(
            f"SHA-256: {len(scan_report['unchanged'])} verified, "
            f"{len(scan_report['modified'])} modified/stale, "
            f"{len(scan_report['missing_raw'])} missing raw, "
            f"{len(scan_report['new'])} un-ingested raw, "
            f"{len(scan_report['sources_missing_metadata'])} missing metadata"
        )
        for item in link_report["broken_links"]:
            print(f"[BROKEN_LINK]   {item['file']}:{item['line']} -> {item['target']}")
        for item in link_report["broken_anchors"]:
            print(f"[BROKEN_ANCHOR] {item['file']}:{item['line']} -> {item['target']}")
        for item in scan_report["modified"]:
            print(f"[STALE_SHA256]  {item['raw']} (actual={item['actual_sha256']})")
        for item in scan_report["missing_raw"]:
            print(f"[MISSING_RAW]   {item['expected_raw']} (from {item['source']})")
        for item in scan_report["sources_missing_metadata"]:
            print(f"[NO_META]       {item}")
        for item in link_report["unindexed"]:
            print(f"[UNINDEXED]     {item}")

    has_errors = bool(
        link_report["broken_links"]
        or link_report["broken_anchors"]
        or scan_report["modified"]
        or scan_report["missing_raw"]
        or scan_report["sources_missing_metadata"]
    )
    if args.strict and (scan_report["new"] or link_report["unindexed"]):
        has_errors = True
    return 1 if has_errors else 0


def build_parser() -> argparse.ArgumentParser:
    """Build CLI argument parser."""
    parser = argparse.ArgumentParser(
        description="Initialize, scan, and verify an LLM_WIKI knowledge base."
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    init_parser = subparsers.add_parser("init", help="Scaffold LLM_WIKI directory structure.")
    init_parser.add_argument("kb_dir", nargs="?", default="LLM_WIKI", help="KB directory (default: LLM_WIKI).")
    init_parser.set_defaults(func=handle_init)

    scan_parser = subparsers.add_parser("scan", help="Scan raw/ SHA-256 digests against sources/.")
    scan_parser.add_argument("kb_dir", nargs="?", default="LLM_WIKI", help="KB directory (default: LLM_WIKI).")
    scan_parser.add_argument("--json", action="store_true", help="Output JSON report.")
    scan_parser.set_defaults(func=handle_scan)

    verify_parser = subparsers.add_parser("verify", help="Verify SHA-256, Markdown links, and heading anchors.")
    verify_parser.add_argument("kb_dir", nargs="?", default="LLM_WIKI", help="KB directory (default: LLM_WIKI).")
    verify_parser.add_argument("--json", action="store_true", help="Output JSON report.")
    verify_parser.add_argument(
        "--strict",
        action="store_true",
        help="Also fail on un-ingested raw files or pages missing from index.md.",
    )
    verify_parser.set_defaults(func=handle_verify)
    return parser


def main(argv: list[str] | None = None) -> int:
    """CLI entry point."""
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
