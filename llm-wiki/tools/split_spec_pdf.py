#!/usr/bin/env python3
"""Split large specification PDFs into smaller chapter PDFs for LLM Wiki extraction."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import importlib.util
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from typing import Iterable


SAFE_SLUG_PATTERN = re.compile(r"[^A-Za-z0-9._-]+")
RANGE_SPEC_PATTERN = re.compile(r"^(?:(?P<slug>[^:]+):)?(?P<start>\d+)-(?P<end>\d+)$")


@dataclass(frozen=True)
class PageSlice:
    """Represents one named page range to export as a PDF file."""

    slug: str
    start_page: int
    end_page: int


def has_pypdf() -> bool:
    """Return True when the optional pypdf package is importable."""
    return importlib.util.find_spec("pypdf") is not None


def detect_backend(preferred: str) -> str:
    """Select an available PDF splitting backend."""
    candidates = ["pypdf", "qpdf", "gs", "poppler"] if preferred == "auto" else [preferred]
    for candidate in candidates:
        if candidate == "pypdf" and has_pypdf():
            return "pypdf"
        if candidate in ("qpdf", "gs") and shutil.which(candidate):
            return candidate
        if candidate == "poppler" and shutil.which("pdfseparate") and shutil.which("pdfunite"):
            return "poppler"
    raise RuntimeError(
        f"No usable PDF backend found for '{preferred}'. "
        "Install pypdf, qpdf, ghostscript (gs), or poppler-utils (pdfseparate + pdfunite)."
    )


def get_total_pages(pdf_path: Path) -> int:
    """Return total page count of a PDF using pypdf or pdfinfo."""
    if has_pypdf():
        from pypdf import PdfReader

        reader = PdfReader(str(pdf_path))
        return len(reader.pages)

    if shutil.which("pdfinfo"):
        result = subprocess.run(
            ["pdfinfo", str(pdf_path)],
            capture_output=True,
            text=True,
            check=False,
        )
        if result.returncode != 0:
            raise RuntimeError(f"pdfinfo failed: {result.stderr.strip()}")
        for line in result.stdout.splitlines():
            if line.startswith("Pages:"):
                return int(line.split(":", 1)[1].strip())

    if shutil.which("gs"):
        result = subprocess.run(
            [
                "gs",
                "-q",
                "-dNODISPLAY",
                "-dNOSAFER",
                "-c",
                f"({pdf_path}) (r) file runpdfbegin pdfpagecount = quit",
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        if result.returncode == 0 and result.stdout.strip().isdigit():
            return int(result.stdout.strip())

    raise RuntimeError("Cannot determine PDF page count; install pdfinfo, gs, or pypdf.")


def sanitize_slug(raw_slug: str) -> str:
    """Normalize a slice name into a safe single filename stem."""
    stripped = raw_slug.strip()
    if not stripped or stripped in (".", "..") or "/" in stripped or "\\" in stripped:
        raise ValueError(f"Invalid slice filename slug: {raw_slug!r}")
    normalized = SAFE_SLUG_PATTERN.sub("-", stripped).strip(".-")
    if not normalized:
        raise ValueError(f"Slice slug contains no usable characters: {raw_slug!r}")
    return normalized


def parse_range_spec(spec: str, total_pages: int) -> PageSlice:
    """Parse '<slug>:<start>-<end>' or '<start>-<end>' into a validated PageSlice."""
    match = RANGE_SPEC_PATTERN.match(spec.strip())
    if not match:
        raise ValueError(
            f"Invalid range format {spec!r}; expected '<slug>:<start>-<end>' or '<start>-<end>'."
        )

    start_page = int(match.group("start"))
    end_page = int(match.group("end"))
    if start_page < 1 or end_page < start_page or end_page > total_pages:
        raise ValueError(
            f"Page range {start_page}-{end_page} is out of bounds (1-{total_pages})."
        )

    raw_slug = match.group("slug") or f"pages_{start_page}-{end_page}"
    return PageSlice(
        slug=sanitize_slug(raw_slug),
        start_page=start_page,
        end_page=end_page,
    )


def load_manifest_slices(manifest_path: Path, total_pages: int) -> list[PageSlice]:
    """Load slice definitions from a manifest text file, skipping blanks and # comments."""
    if not manifest_path.is_file():
        raise FileNotFoundError(f"Manifest file not found: {manifest_path}")

    slices: list[PageSlice] = []
    with manifest_path.open("r", encoding="utf-8") as handle:
        for line_number, raw_line in enumerate(handle, start=1):
            stripped = raw_line.split("#", 1)[0].strip()
            if not stripped:
                continue
            try:
                slices.append(parse_range_spec(stripped, total_pages))
            except ValueError as exc:
                raise ValueError(f"{manifest_path}:{line_number}: {exc}") from exc
    return slices


def build_chunk_slices(
    total_pages: int,
    chunk_size: int,
    start_page: int,
    end_page: int | None,
) -> list[PageSlice]:
    """Build fixed-size page slices across the requested page span."""
    if chunk_size < 1:
        raise ValueError("--chunk-size must be >= 1.")
    effective_end = total_pages if end_page is None else end_page
    if start_page < 1 or effective_end < start_page or effective_end > total_pages:
        raise ValueError(
            f"Page span {start_page}-{effective_end} is out of bounds (1-{total_pages})."
        )

    slices: list[PageSlice] = []
    current = start_page
    index = 1
    while current <= effective_end:
        chunk_end = min(current + chunk_size - 1, effective_end)
        slices.append(
            PageSlice(
                slug=f"part_{index:03d}_p{current}-{chunk_end}",
                start_page=current,
                end_page=chunk_end,
            )
        )
        current = chunk_end + 1
        index += 1
    return slices


def split_with_pypdf(src_pdf: Path, page_slice: PageSlice, dst_pdf: Path) -> None:
    """Write a page range to dst_pdf using pypdf."""
    from pypdf import PdfReader, PdfWriter

    reader = PdfReader(str(src_pdf))
    writer = PdfWriter()
    for page_index in range(page_slice.start_page - 1, page_slice.end_page):
        writer.add_page(reader.pages[page_index])
    with dst_pdf.open("wb") as handle:
        writer.write(handle)


def split_with_qpdf(src_pdf: Path, page_slice: PageSlice, dst_pdf: Path) -> None:
    """Write a page range to dst_pdf using qpdf."""
    page_range = f"{page_slice.start_page}-{page_slice.end_page}"
    result = subprocess.run(
        ["qpdf", str(src_pdf), "--pages", ".", page_range, "--", str(dst_pdf)],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        raise RuntimeError(f"qpdf failed for {page_range}: {result.stderr.strip()}")


def split_with_gs(src_pdf: Path, page_slice: PageSlice, dst_pdf: Path) -> None:
    """Write a page range to dst_pdf using Ghostscript."""
    result = subprocess.run(
        [
            "gs",
            "-sDEVICE=pdfwrite",
            "-dNOPAUSE",
            "-dBATCH",
            "-dSAFER",
            "-dQUIET",
            f"-dFirstPage={page_slice.start_page}",
            f"-dLastPage={page_slice.end_page}",
            f"-sOutputFile={dst_pdf}",
            str(src_pdf),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        raise RuntimeError(
            f"gs failed for {page_slice.start_page}-{page_slice.end_page}: {result.stderr.strip()}"
        )


def split_with_poppler(src_pdf: Path, page_slice: PageSlice, dst_pdf: Path) -> None:
    """Write a page range to dst_pdf using pdfseparate and pdfunite."""
    with tempfile.TemporaryDirectory(prefix="split_spec_pdf_") as temp_dir:
        temp_path = Path(temp_dir)
        pattern = str(temp_path / "page_%06d.pdf")
        sep_result = subprocess.run(
            [
                "pdfseparate",
                "-f",
                str(page_slice.start_page),
                "-l",
                str(page_slice.end_page),
                str(src_pdf),
                pattern,
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        if sep_result.returncode != 0:
            raise RuntimeError(f"pdfseparate failed: {sep_result.stderr.strip()}")

        extracted_pages = sorted(temp_path.glob("page_*.pdf"))
        if not extracted_pages:
            raise RuntimeError("pdfseparate produced no pages.")

        unite_cmd = ["pdfunite", *[str(page) for page in extracted_pages], str(dst_pdf)]
        unite_result = subprocess.run(unite_cmd, capture_output=True, text=True, check=False)
        if unite_result.returncode != 0:
            raise RuntimeError(f"pdfunite failed: {unite_result.stderr.strip()}")


def export_slices(
    src_pdf: Path,
    output_dir: Path,
    slices: Iterable[PageSlice],
    backend: str,
    dry_run: bool,
) -> list[Path]:
    """Export all validated slices using the chosen backend."""
    slice_list = list(slices)
    if not slice_list:
        raise ValueError("No page slices specified.")

    seen_names: set[str] = set()
    for item in slice_list:
        filename = f"{item.slug}.pdf"
        if filename in seen_names:
            raise ValueError(f"Duplicate output filename in slices: {filename}")
        seen_names.add(filename)

    if not dry_run:
        output_dir.mkdir(parents=True, exist_ok=True)

    dispatch = {
        "pypdf": split_with_pypdf,
        "qpdf": split_with_qpdf,
        "gs": split_with_gs,
        "poppler": split_with_poppler,
    }
    exporter = dispatch[backend]

    written_paths: list[Path] = []
    for item in slice_list:
        dst_pdf = output_dir / f"{item.slug}.pdf"
        page_count = item.end_page - item.start_page + 1
        print(
            f"[{'DRY-RUN' if dry_run else backend}] "
            f"{dst_pdf} <- pages {item.start_page}-{item.end_page} ({page_count} pages)"
        )
        if not dry_run:
            exporter(src_pdf, item, dst_pdf)
        written_paths.append(dst_pdf)
    return written_paths


def print_pypdf_outline(pdf_path: Path, max_depth: int) -> None:
    """Print PDF bookmark outline with 1-based page numbers when pypdf is installed."""
    from pypdf import PdfReader

    reader = PdfReader(str(pdf_path))
    outline = reader.outline
    if not outline:
        print("Outline: (none embedded in PDF)")
        return

    def walk(items: list[object], depth: int) -> None:
        if depth > max_depth:
            return
        indent = "  " * (depth - 1)
        for entry in items:
            if isinstance(entry, list):
                walk(entry, depth + 1)
                continue
            title = getattr(entry, "title", str(entry)).strip()
            try:
                page_num = reader.get_destination_page_number(entry) + 1
                page_label = f"p.{page_num}"
            except Exception:
                page_label = "p.?"
            print(f"{indent}- {title} ({page_label})")

    print("Outline:")
    walk(outline, 1)


def check_gitignore_for_tmp(base_dir: Path) -> None:
    """Warn if a repository .gitignore exists and does not ignore .tmp/."""
    if base_dir.name != ".tmp":
        return
    gitignore_path = Path(".gitignore")
    if not gitignore_path.is_file():
        return
    content = gitignore_path.read_text(encoding="utf-8", errors="replace")
    entries = {line.strip().rstrip("/") for line in content.splitlines() if line.strip()}
    if ".tmp" not in entries and "/.tmp" not in entries:
        print(
            "[warn] .gitignore does not mention '.tmp/'; avoid committing split PDFs.",
            file=sys.stderr,
        )


def handle_init(args: argparse.Namespace) -> int:
    """Initialize .tmp/<pdf-slug>/ workspace folder for a spec PDF."""
    pdf_path = Path(args.pdf)
    pdf_slug = sanitize_slug(pdf_path.stem)
    base_dir = Path(args.base_dir)
    workspace_dir = base_dir / pdf_slug
    manifest_path = workspace_dir / "plan.txt"

    if args.dry_run:
        print(f"[init-dry-run] workspace={workspace_dir}")
        print(f"[init-dry-run] manifest={manifest_path}")
        return 0

    workspace_dir.mkdir(parents=True, exist_ok=True)
    check_gitignore_for_tmp(base_dir)
    print(f"[init] workspace={workspace_dir}")
    print(f"[init] manifest={manifest_path}")
    return 0


def handle_inspect(args: argparse.Namespace) -> int:
    """Run the inspect subcommand."""
    pdf_path = Path(args.pdf).resolve()
    if not pdf_path.is_file():
        print(f"Error: PDF not found: {pdf_path}", file=sys.stderr)
        return 1

    total_pages = get_total_pages(pdf_path)
    print(f"File: {pdf_path.name}")
    print(f"Total pages: {total_pages}")

    if has_pypdf():
        print_pypdf_outline(pdf_path, args.max_depth)
    else:
        print("Outline: pypdf not installed; skipping embedded bookmark inspection.")
        if args.toc_pages > 0 and shutil.which("pdftotext"):
            end_page = min(args.toc_pages, total_pages)
            result = subprocess.run(
                ["pdftotext", "-f", "1", "-l", str(end_page), str(pdf_path), "-"],
                capture_output=True,
                text=True,
                check=False,
            )
            if result.returncode == 0 and result.stdout.strip():
                print(f"\n--- First {end_page} pages text preview (for TOC check) ---")
                print(result.stdout.strip())
    return 0


def handle_split(args: argparse.Namespace) -> int:
    """Run the split subcommand."""
    pdf_path = Path(args.pdf).resolve()
    if not pdf_path.is_file():
        print(f"Error: PDF not found: {pdf_path}", file=sys.stderr)
        return 1

    total_pages = get_total_pages(pdf_path)
    backend = detect_backend(args.backend)

    if args.ranges:
        slices = [parse_range_spec(spec, total_pages) for spec in args.ranges]
    elif args.manifest:
        slices = load_manifest_slices(Path(args.manifest), total_pages)
    else:
        slices = build_chunk_slices(total_pages, args.chunk_size, args.start, args.end)

    output_dir = (
        Path(args.output_dir)
        if args.output_dir
        else Path(".tmp") / sanitize_slug(pdf_path.stem)
    )
    export_slices(pdf_path, output_dir, slices, backend, args.dry_run)
    return 0


def build_parser() -> argparse.ArgumentParser:
    """Construct the CLI argument parser."""
    parser = argparse.ArgumentParser(
        description="Inspect and split large spec PDFs into chapter-sized files."
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    init_parser = subparsers.add_parser(
        "init", help="Initialize .tmp/<pdf-slug>/ folder for splitting a spec PDF."
    )
    init_parser.add_argument("pdf", help="PDF filename or path used to name the .tmp/<pdf-slug>/ folder.")
    init_parser.add_argument(
        "--base-dir",
        default=".tmp",
        help="Base temporary workspace directory (default: .tmp).",
    )
    init_parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview the target .tmp/<pdf-slug>/ path without creating directories.",
    )
    init_parser.set_defaults(func=handle_init)

    inspect_parser = subparsers.add_parser(
        "inspect", help="Show total page count and PDF outline/TOC preview."
    )
    inspect_parser.add_argument("pdf", help="Path to the input PDF file.")
    inspect_parser.add_argument(
        "--max-depth",
        type=int,
        default=2,
        help="Maximum bookmark nesting depth to display when pypdf is available (default: 2).",
    )
    inspect_parser.add_argument(
        "--toc-pages",
        type=int,
        default=0,
        help="If pypdf is unavailable, preview text from pages 1..N via pdftotext (default: 0).",
    )
    inspect_parser.set_defaults(func=handle_inspect)

    split_parser = subparsers.add_parser(
        "split", help="Split a PDF by explicit ranges, a manifest file, or fixed chunk size."
    )
    split_parser.add_argument("pdf", help="Path to the input PDF file.")
    split_parser.add_argument(
        "-o",
        "--output-dir",
        default=None,
        help="Directory where split PDF files will be saved (default: .tmp/<pdf-name>).",
    )
    mode_group = split_parser.add_mutually_exclusive_group(required=True)
    mode_group.add_argument(
        "--ranges",
        nargs="+",
        help="Explicit slices formatted as '<slug>:<start>-<end>' or '<start>-<end>'.",
    )
    mode_group.add_argument(
        "--manifest",
        help="Text file containing one '<slug>:<start>-<end>' slice per line (# comments allowed).",
    )
    mode_group.add_argument(
        "--chunk-size",
        type=int,
        help="Split into fixed-size PDFs of N pages each (e.g. 25).",
    )
    split_parser.add_argument(
        "--start",
        type=int,
        default=1,
        help="Start page for --chunk-size mode (default: 1).",
    )
    split_parser.add_argument(
        "--end",
        type=int,
        default=None,
        help="End page for --chunk-size mode (default: last page).",
    )
    split_parser.add_argument(
        "--backend",
        choices=["auto", "pypdf", "qpdf", "gs", "poppler"],
        default="auto",
        help="PDF backend to use (default: auto).",
    )
    split_parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate ranges and preview output filenames without writing files.",
    )
    split_parser.set_defaults(func=handle_split)
    return parser


def main(argv: list[str] | None = None) -> int:
    """CLI entry point."""
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except (RuntimeError, ValueError, FileNotFoundError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
