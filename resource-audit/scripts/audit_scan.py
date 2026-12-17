#!/usr/bin/env python3
"""Deterministic resource, stack, and static safety clue scanner for MCU and MPU projects."""

from __future__ import annotations

import argparse
from dataclasses import dataclass, asdict
import json
from pathlib import Path
import re
import sys


SIZE_RE = re.compile(r"^\s*(0x[0-9a-fA-F]+|\d+)\s*([KkMm]?)[Bb]?\s*$")
MEM_CFG_RE = re.compile(
    r"^(?P<name>[A-Za-z0-9_]+)\s+(?P<origin>0x[0-9a-fA-F]+)\s+(?P<length>0x[0-9a-fA-F]+)\s*(?P<attr>\S*)\s*$"
)
TOP_SEC_RE = re.compile(
    r"^(?P<sec>\.[A-Za-z0-9_.$]+)\s+(?P<vma>0x[0-9a-fA-F]+)\s+(?P<size>0x[0-9a-fA-F]+)(?:\s+load address\s+(?P<lma>0x[0-9a-fA-F]+))?"
)
SUB_SYM_RE = re.compile(
    r"^\s+(?P<sec>\.(?:bss|data|rodata|text)[A-Za-z0-9_.$]*)\s+(?P<addr>0x[0-9a-fA-F]+)\s+(?P<size>0x[0-9a-fA-F]+)\s+(?P<obj>.+?)\s*$"
)
LD_REGION_RE = re.compile(
    r"^\s*(?P<name>[A-Za-z0-9_]+)\s*\([^)]*\)\s*:\s*ORIGIN\s*=\s*[^,]+,\s*LENGTH\s*=\s*(?P<len>[0-9xXa-fA-F]+[KkMm]?)"
)
LD_VAR_RE = re.compile(r"^\s*(?P<name>_Min_(?:Stack|Heap)_Size)\s*=\s*(?P<val>0x[0-9a-fA-F]+|\d+[KkMm]?)\s*;")

FLASH_ONLY_SECTIONS = {
    ".isr_vector",
    ".text",
    ".rodata",
    ".ARM.extab",
    ".ARM.exidx",
    ".preinit_array",
    ".init_array",
    ".fini_array",
    ".jcr",
}
RAM_STATIC_SECTIONS = {".data", ".bss", ".ccmram", "COMMON"}
RESERVED_RAM_SECTIONS = {"._user_heap_stack", ".heap", ".stack"}

FORBIDDEN_MCU_SYMBOLS = {
    "heap": ("_sbrk", "malloc", "calloc", "realloc", "free"),
    "soft_float": ("__aeabi_fadd", "__aeabi_fmul", "__aeabi_fdiv", "__aeabi_dadd", "__aeabi_dmul", "__aeabi_ddiv"),
    "float_printf": ("_printf_float", "_scanf_float"),
}

DEFAULT_SKIP_DIRS = {".git", "build", "Debug", "Release", ".tmp", "__pycache__", "node_modules"}
SOURCE_EXTS = {".c", ".h", ".cpp", ".hpp", ".cc"}


@dataclass
class BudgetEval:
    """Evaluated resource item against optional capacity limit."""

    name: str
    used_bytes: int
    baseline_bytes: int | None
    delta_bytes: int | None
    limit_bytes: int | None
    usage_pct: float | None
    status: str
    note: str = ""


def parse_size_arg(raw: str | None) -> int | None:
    """Parse integer, hex, or K/M-suffixed size string into bytes."""
    if raw is None:
        return None
    match = SIZE_RE.match(raw)
    if not match:
        raise ValueError(f"Invalid size specification: {raw!r}")
    num_str, unit = match.groups()
    base = int(num_str, 16) if num_str.lower().startswith("0x") else int(num_str, 10)
    multiplier = {"": 1, "k": 1024, "m": 1024 * 1024}[unit.lower()]
    return base * multiplier


def format_bytes(num: int | None) -> str:
    """Format byte count with readable KiB/MiB hint."""
    if num is None:
        return "N/A"
    if abs(num) >= 1024 * 1024:
        return f"{num} B ({num / (1024 * 1024):.2f} MiB)"
    if abs(num) >= 1024:
        return f"{num} B ({num / 1024:.2f} KiB)"
    return f"{num} B"


def evaluate_budget(
    name: str,
    used: int,
    limit: int | None,
    warn_pct: float,
    fail_pct: float,
    baseline: int | None = None,
    note: str = "",
) -> BudgetEval:
    """Compute usage percentage, baseline delta, and PASS/WARN/FAIL status."""
    delta = (used - baseline) if baseline is not None else None
    if limit is None or limit <= 0:
        return BudgetEval(
            name=name,
            used_bytes=used,
            baseline_bytes=baseline,
            delta_bytes=delta,
            limit_bytes=None,
            usage_pct=None,
            status="N/A",
            note=note or "待補容量上限",
        )
    pct = round((used / limit) * 100.0, 1)
    if pct >= fail_pct or used > limit:
        status = "FAIL"
    elif pct >= warn_pct:
        status = "WARN"
    else:
        status = "PASS"
    return BudgetEval(
        name=name,
        used_bytes=used,
        baseline_bytes=baseline,
        delta_bytes=delta,
        limit_bytes=limit,
        usage_pct=pct,
        status=status,
        note=note,
    )


def parse_ld_file(ld_path: Path) -> dict[str, int]:
    """Extract FLASH/RAM region sizes and _Min_Stack_Size/_Min_Heap_Size from GNU .ld file."""
    info: dict[str, int] = {}
    for line in ld_path.read_text(encoding="utf-8", errors="replace").splitlines():
        reg_match = LD_REGION_RE.match(line)
        if reg_match:
            name = reg_match.group("name").upper()
            size_val = parse_size_arg(reg_match.group("len"))
            if size_val is not None:
                info[name] = size_val
            continue
        var_match = LD_VAR_RE.match(line)
        if var_match:
            val = parse_size_arg(var_match.group("val"))
            if val is not None:
                info[var_match.group("name")] = val
    return info


def parse_map_file(map_path: Path, top_n: int = 10) -> dict[str, object]:
    """Parse GNU ld .map file for memory regions, section totals, top buffers, and forbidden symbols."""
    lines = map_path.read_text(encoding="utf-8", errors="replace").splitlines()
    regions: dict[str, dict[str, int]] = {}
    sections: dict[str, dict[str, int | None]] = {}
    ram_symbols: list[dict[str, object]] = []
    found_symbols: dict[str, list[str]] = {k: [] for k in FORBIDDEN_MCU_SYMBOLS}

    in_mem_cfg = False
    in_mem_map = False
    pending_sec: str | None = None
    pending_sub_sec: str | None = None

    for raw_line in lines:
        stripped = raw_line.strip()
        if stripped == "Memory Configuration":
            in_mem_cfg = True
            in_mem_map = False
            continue
        if stripped == "Linker script and memory map":
            in_mem_cfg = False
            in_mem_map = True
            continue

        if in_mem_cfg:
            m_cfg = MEM_CFG_RE.match(stripped)
            if m_cfg:
                name = m_cfg.group("name").upper()
                if name != "*DEFAULT*":
                    regions[name] = {
                        "origin": int(m_cfg.group("origin"), 16),
                        "length": int(m_cfg.group("length"), 16),
                    }
            continue

        if not in_mem_map:
            continue

        # Check forbidden symbols anywhere inside memory map lines
        for cat, syms in FORBIDDEN_MCU_SYMBOLS.items():
            for sym in syms:
                if re.search(rf"\b{re.escape(sym)}\b", raw_line):
                    if sym not in found_symbols[cat]:
                        found_symbols[cat].append(sym)

        # Handle wrapped top-level section line: ".rodata\n   0x0800...   0x123"
        if pending_sec is not None:
            joined = f"{pending_sec} {stripped}"
            pending_sec = None
            m_sec = TOP_SEC_RE.match(joined)
            if m_sec:
                sections[m_sec.group("sec")] = {
                    "vma": int(m_sec.group("vma"), 16),
                    "size": int(m_sec.group("size"), 16),
                    "lma": int(m_sec.group("lma"), 16) if m_sec.group("lma") else None,
                }
                continue

        if raw_line and not raw_line[0].isspace() and raw_line.startswith("."):
            m_sec = TOP_SEC_RE.match(raw_line)
            if m_sec:
                sections[m_sec.group("sec")] = {
                    "vma": int(m_sec.group("vma"), 16),
                    "size": int(m_sec.group("size"), 16),
                    "lma": int(m_sec.group("lma"), 16) if m_sec.group("lma") else None,
                }
                continue
            if len(stripped.split()) == 1:
                pending_sec = stripped
                continue

        # Handle wrapped sub-symbol line inside .bss / .data
        if pending_sub_sec is not None:
            joined_sub = f" {pending_sub_sec} {stripped}"
            pending_sub_sec = None
            m_sub = SUB_SYM_RE.match(joined_sub)
            if m_sub:
                sec_name = m_sub.group("sec")
                if sec_name.startswith((".bss.", ".data.")):
                    ram_symbols.append(
                        {
                            "symbol": sec_name,
                            "size": int(m_sub.group("size"), 16),
                            "object": m_sub.group("obj"),
                        }
                    )
                continue

        m_sub = SUB_SYM_RE.match(raw_line)
        if m_sub:
            sec_name = m_sub.group("sec")
            if sec_name.startswith((".bss.", ".data.")):
                ram_symbols.append(
                    {
                        "symbol": sec_name,
                        "size": int(m_sub.group("size"), 16),
                        "object": m_sub.group("obj"),
                    }
                )
        elif raw_line.startswith(" .bss.") or raw_line.startswith(" .data."):
            if len(stripped.split()) == 1:
                pending_sub_sec = stripped

    def in_region(addr: int | None, region_name: str) -> bool:
        if addr is None or region_name not in regions:
            return False
        reg = regions[region_name]
        return reg["origin"] <= addr < reg["origin"] + reg["length"]

    flash_bytes = 0
    static_ram_bytes = 0
    reserved_stack_heap_bytes = 0

    for sec_name, meta in sections.items():
        size = meta["size"] or 0
        if size == 0:
            continue
        vma = meta["vma"]
        lma = meta["lma"]
        if sec_name in RESERVED_RAM_SECTIONS:
            reserved_stack_heap_bytes += size
            continue
        if sec_name in FLASH_ONLY_SECTIONS or in_region(vma, "FLASH") or in_region(vma, "ROM"):
            flash_bytes += size
        if sec_name in RAM_STATIC_SECTIONS or in_region(vma, "RAM") or in_region(vma, "SRAM"):
            static_ram_bytes += size
            if lma is not None and (in_region(lma, "FLASH") or in_region(lma, "ROM") or sec_name == ".data"):
                flash_bytes += size

    ram_symbols.sort(key=lambda item: int(item["size"]), reverse=True)
    return {
        "regions": regions,
        "sections": sections,
        "flash_bytes": flash_bytes,
        "static_ram_bytes": static_ram_bytes,
        "reserved_stack_heap_bytes": reserved_stack_heap_bytes,
        "top_ram_symbols": ram_symbols[:top_n],
        "forbidden_symbols": {k: v for k, v in found_symbols.items() if v},
    }


def parse_su_dir(su_dir: Path, top_n: int = 10) -> dict[str, object]:
    """Parse GCC -fstack-usage (*.su) files recursively."""
    entries: list[dict[str, object]] = []
    su_files = sorted(su_dir.rglob("*.su"))
    for su_file in su_files:
        for line in su_file.read_text(encoding="utf-8", errors="replace").splitlines():
            if "\t" not in line:
                continue
            parts = line.rsplit("\t", 2)
            if len(parts) != 3:
                continue
            loc_func, size_str, qual = parts
            loc_parts = loc_func.rsplit(":", 3)
            if len(loc_parts) != 4:
                continue
            file_part, line_no, _, func_name = loc_parts
            try:
                stack_bytes = int(size_str.strip())
            except ValueError:
                continue
            entries.append(
                {
                    "function": func_name,
                    "stack_bytes": stack_bytes,
                    "qualifier": qual.strip(),
                    "location": f"{file_part}:{line_no}",
                }
            )

    entries.sort(key=lambda item: int(item["stack_bytes"]), reverse=True)
    dynamic_funcs = [e for e in entries if e["qualifier"] != "static"]
    max_stack = int(entries[0]["stack_bytes"]) if entries else 0
    return {
        "su_file_count": len(su_files),
        "function_count": len(entries),
        "max_single_function_stack_bytes": max_stack,
        "dynamic_or_bounded_count": len(dynamic_funcs),
        "dynamic_or_bounded_samples": dynamic_funcs[:top_n],
        "top_functions": entries[:top_n],
    }


def scan_source_clues(src_dir: Path, profile: str) -> list[dict[str, object]]:
    """Collect lightweight static safety clues from source files for semantic verification."""
    clues: list[dict[str, object]] = []
    if not src_dir.is_dir():
        return clues

    for path in sorted(src_dir.rglob("*")):
        if not path.is_file() or path.suffix.lower() not in SOURCE_EXTS:
            continue
        if any(part in DEFAULT_SKIP_DIRS for part in path.parts):
            continue
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
        rel = str(path.relative_to(src_dir))
        in_isr = False

        for idx, line in enumerate(lines, start=1):
            stripped = line.strip()
            if stripped.startswith("//"):
                continue
            if profile == "mcu":
                if re.search(r"\b\w*(?:IRQHandler|Callback)\s*\(", line):
                    in_isr = True
                if in_isr and "}" in line and "{" not in line:
                    in_isr = False
                if re.search(r"\b(malloc|calloc|realloc|free)\s*\(", line):
                    clues.append({"type": "dynamic_alloc", "location": f"{rel}:{idx}", "snippet": stripped[:100]})
                if in_isr and re.search(r"\b(HAL_Delay|printf|vprintf|snprintf)\s*\(", line):
                    clues.append({"type": "isr_heavy_or_blocking", "location": f"{rel}:{idx}", "snippet": stripped[:100]})
                if re.search(r"\bwhile\s*\(", line):
                    window = " ".join(lines[max(0, idx - 1) : min(len(lines), idx + 6)]).lower()
                    if not any(tok in window for tok in ("timeout", "tick", "limit", "retry", "cnt", "count", "while (1)", "while(1)")):
                        clues.append({"type": "while_check_timeout", "location": f"{rel}:{idx}", "snippet": stripped[:100]})
            else:
                if re.search(r"\bvolatile\b", line):
                    clues.append({"type": "volatile_sync_check", "location": f"{rel}:{idx}", "snippet": stripped[:100]})
                if re.search(r"\b(poll|epoll_wait|pthread_mutex_lock)\s*\(", line):
                    window = " ".join(lines[max(0, idx - 1) : min(len(lines), idx + 3)]).lower()
                    if "timed" not in window and "-1" in line:
                        clues.append({"type": "infinite_wait_clue", "location": f"{rel}:{idx}", "snippet": stripped[:100]})
    return clues[:40]


def parse_proc_status(status_path: Path) -> dict[str, int]:
    """Parse Linux /proc/<pid>/status snapshot for VmRSS, VmHWM, VmData, Threads, and optional FDCount."""
    metrics: dict[str, int] = {}
    for line in status_path.read_text(encoding="utf-8", errors="replace").splitlines():
        if ":" not in line:
            continue
        key, val = line.split(":", 1)
        key = key.strip()
        val_parts = val.strip().split()
        if not val_parts:
            continue
        if key in ("VmRSS", "VmHWM", "VmData", "VmSize"):
            kb = int(val_parts[0])
            metrics[key] = kb * 1024
        elif key in ("Threads", "FDCount", "FDSize"):
            metrics[key] = int(val_parts[0])
    return metrics


def parse_yocto_manifest(manifest_path: Path) -> dict[str, object]:
    """Count packages in a Yocto .manifest file."""
    pkgs = [
        line.strip()
        for line in manifest_path.read_text(encoding="utf-8", errors="replace").splitlines()
        if line.strip() and not line.strip().startswith("#")
    ]
    return {"package_count": len(pkgs), "sample_packages": pkgs[:10]}


def run_mcu_audit(args: argparse.Namespace) -> dict[str, object]:
    """Execute MCU resource, stack, and safety clue audit."""
    ld_info = parse_ld_file(Path(args.ld)) if args.ld else {}
    map_info = parse_map_file(Path(args.map), top_n=args.top) if args.map else None
    base_map = parse_map_file(Path(args.baseline_map), top_n=args.top) if args.baseline_map else None
    su_info = parse_su_dir(Path(args.su_dir), top_n=args.top) if args.su_dir else None

    regions = map_info["regions"] if map_info else {}
    flash_limit = parse_size_arg(args.max_flash) or ld_info.get("FLASH") or ld_info.get("ROM") or (
        regions.get("FLASH", {}).get("length") if isinstance(regions, dict) else None
    )
    ram_limit = parse_size_arg(args.max_ram) or ld_info.get("RAM") or ld_info.get("SRAM") or (
        regions.get("RAM", {}).get("length") if isinstance(regions, dict) else None
    )
    stack_limit = parse_size_arg(args.max_stack) or ld_info.get("_Min_Stack_Size")

    evaluations: list[BudgetEval] = []
    if map_info is not None:
        evaluations.append(
            evaluate_budget(
                "Flash (.text+.rodata+.data)",
                int(map_info["flash_bytes"]),
                flash_limit,
                args.warn_pct,
                args.fail_pct,
                baseline=int(base_map["flash_bytes"]) if base_map else None,
            )
        )
        evaluations.append(
            evaluate_budget(
                "Static RAM (.data+.bss)",
                int(map_info["static_ram_bytes"]),
                ram_limit,
                args.warn_pct,
                args.fail_pct,
                baseline=int(base_map["static_ram_bytes"]) if base_map else None,
            )
        )
    if su_info is not None:
        evaluations.append(
            evaluate_budget(
                "Worst Single-Fn Stack (.su)",
                int(su_info["max_single_function_stack_bytes"]),
                stack_limit,
                args.warn_pct,
                args.fail_pct,
                note="單函式最大堆疊；實際總呼叫鏈需加計中斷嵌套",
            )
        )

    clues = scan_source_clues(Path(args.src_dir), profile="mcu") if args.src_dir else []
    return {
        "profile": "mcu-baremetal",
        "warn_pct": args.warn_pct,
        "fail_pct": args.fail_pct,
        "evaluations": [asdict(e) for e in evaluations],
        "map_summary": map_info,
        "su_summary": su_info,
        "static_clues": clues,
    }


def run_mpu_audit(args: argparse.Namespace) -> dict[str, object]:
    """Execute MPU storage, runtime RSS/FD, and safety clue audit."""
    evaluations: list[BudgetEval] = []
    storage_limit = parse_size_arg(args.max_storage)
    rss_limit = parse_size_arg(args.max_rss)

    storage_used: int | None = None
    if args.rootfs_bytes is not None:
        storage_used = parse_size_arg(args.rootfs_bytes)
    elif args.binary:
        storage_used = Path(args.binary).stat().st_size

    if storage_used is not None:
        label = "Rootfs / Image" if args.rootfs_bytes is not None else f"Binary ({Path(args.binary).name})"
        evaluations.append(evaluate_budget(label, storage_used, storage_limit, args.warn_pct, args.fail_pct))

    proc_before = parse_proc_status(Path(args.proc_before)) if args.proc_before else None
    proc_after = parse_proc_status(Path(args.proc_after)) if args.proc_after else None

    if proc_after and "VmRSS" in proc_after:
        rss_before = proc_before.get("VmRSS") if proc_before else None
        evaluations.append(
            evaluate_budget("Runtime VmRSS", proc_after["VmRSS"], rss_limit, args.warn_pct, args.fail_pct, baseline=rss_before)
        )

    fd_after = args.fd_after if args.fd_after is not None else (proc_after.get("FDCount") if proc_after else None)
    fd_before = args.fd_before if args.fd_before is not None else (proc_before.get("FDCount") if proc_before else None)
    if fd_after is not None:
        evaluations.append(
            evaluate_budget("Open File Descriptors", fd_after, args.max_fd, args.warn_pct, args.fail_pct, baseline=fd_before)
        )

    manifest_info = parse_yocto_manifest(Path(args.manifest)) if args.manifest else None
    clues = scan_source_clues(Path(args.src_dir), profile="mpu") if args.src_dir else []
    return {
        "profile": "mpu-linux",
        "warn_pct": args.warn_pct,
        "fail_pct": args.fail_pct,
        "evaluations": [asdict(e) for e in evaluations],
        "proc_before": proc_before,
        "proc_after": proc_after,
        "manifest_summary": manifest_info,
        "static_clues": clues,
    }


def print_text_report(report: dict[str, object]) -> None:
    """Print human-readable summary of resource audit scan."""
    print(f"Profile: {report['profile']} (WARN >= {report['warn_pct']}%, FAIL >= {report['fail_pct']}%)")
    print("\n[Resource Evaluations]")
    evals: list[dict[str, object]] = report["evaluations"]  # type: ignore[assignment]
    if not evals:
        print("  (No resource metrics provided)")
    for item in evals:
        pct_str = f"{item['usage_pct']}%" if item["usage_pct"] is not None else "N/A"
        delta_str = f" | delta={item['delta_bytes']:+d}" if item["delta_bytes"] is not None else ""
        is_count = "Descriptors" in str(item["name"])
        limit_str = (
            f"{item['limit_bytes']} count"
            if is_count and item["limit_bytes"] is not None
            else (format_bytes(item["limit_bytes"]) if item["limit_bytes"] is not None else "未指定")
        )
        used_str = f"{item['used_bytes']} count" if is_count else format_bytes(int(item["used_bytes"]))
        print(f"  - [{item['status']}] {item['name']}: used={used_str}, limit={limit_str}, usage={pct_str}{delta_str}")
        if item["note"]:
            print(f"      note: {item['note']}")

    manifest_sum = report.get("manifest_summary")
    if isinstance(manifest_sum, dict):
        print(f"\n[Yocto Manifest]: packages={manifest_sum['package_count']}")

    if report["profile"] == "mcu-baremetal":
        map_sum = report.get("map_summary")
        if isinstance(map_sum, dict):
            print(f"\n[Reserved Heap+Stack Section]: {format_bytes(int(map_sum['reserved_stack_heap_bytes']))}")
            forbidden = map_sum.get("forbidden_symbols") or {}
            print(f"[Forbidden Symbols]: {forbidden if forbidden else 'None detected'}")
            top_ram = map_sum.get("top_ram_symbols") or []
            if top_ram:
                print("[Top RAM Symbols (.bss/.data)]")
                for sym in top_ram:
                    print(f"  - {sym['symbol']}: {sym['size']} B ({sym['object']})")
        su_sum = report.get("su_summary")
        if isinstance(su_sum, dict):
            print(
                f"\n[Stack Usage (.su)]: files={su_sum['su_file_count']}, "
                f"functions={su_sum['function_count']}, dynamic/bounded={su_sum['dynamic_or_bounded_count']}"
            )
            for fn in su_sum.get("top_functions") or []:
                print(f"  - {fn['function']}: {fn['stack_bytes']} B [{fn['qualifier']}] ({fn['location']})")

    clues: list[dict[str, object]] = report.get("static_clues") or []  # type: ignore[assignment]
    if clues:
        print(f"\n[Static Safety Clues (requires semantic check): {len(clues)}]")
        for clue in clues:
            print(f"  - ({clue['type']}) {clue['location']}: {clue['snippet']}")


def build_parser() -> argparse.ArgumentParser:
    """Build CLI argument parser for MCU and MPU modes."""
    parser = argparse.ArgumentParser(description="Deterministic resource and safety clue scanner for MCU and MPU.")
    subparsers = parser.add_subparsers(dest="profile", required=True)

    def add_common(sub: argparse.ArgumentParser) -> None:
        sub.add_argument("--src-dir", help="Source directory for lightweight static safety clue scan.")
        sub.add_argument("--warn-pct", type=float, default=80.0, help="Warning threshold percentage (default: 80).")
        sub.add_argument("--fail-pct", type=float, default=95.0, help="Failure threshold percentage (default: 95).")
        sub.add_argument("--json", action="store_true", help="Output JSON report.")

    mcu_p = subparsers.add_parser("mcu", help="Scan MCU GNU ld .map, GCC .su, and .ld files.")
    add_common(mcu_p)
    mcu_p.add_argument("--map", help="Path to GNU ld .map file.")
    mcu_p.add_argument("--baseline-map", help="Optional baseline .map file for Flash/RAM delta.")
    mcu_p.add_argument("--su-dir", help="Directory containing GCC -fstack-usage (*.su) files.")
    mcu_p.add_argument("--ld", help="Optional linker script (.ld) to extract FLASH/RAM/_Min_Stack_Size.")
    mcu_p.add_argument("--max-flash", help="Custom Flash limit (e.g. 512K, 0x80000).")
    mcu_p.add_argument("--max-ram", help="Custom RAM limit (e.g. 128K).")
    mcu_p.add_argument("--max-stack", help="Custom Stack limit (e.g. 4K, 4096).")
    mcu_p.add_argument("--top", type=int, default=10, help="Top-N RAM symbols and functions to display.")
    mcu_p.set_defaults(func=run_mcu_audit)

    mpu_p = subparsers.add_parser("mpu", help="Scan MPU binary/rootfs size, /proc status snapshots, and Yocto manifest.")
    add_common(mpu_p)
    mpu_p.add_argument("--binary", help="Path to compiled target ELF/binary.")
    mpu_p.add_argument("--rootfs-bytes", help="Rootfs or image footprint (e.g. 64M).")
    mpu_p.add_argument("--manifest", help="Path to Yocto .manifest file.")
    mpu_p.add_argument("--proc-before", help="Path to /proc/<pid>/status snapshot before soak test.")
    mpu_p.add_argument("--proc-after", help="Path to /proc/<pid>/status snapshot after soak test.")
    mpu_p.add_argument("--fd-before", type=int, help="Open FD count before soak test.")
    mpu_p.add_argument("--fd-after", type=int, help="Open FD count after soak test.")
    mpu_p.add_argument("--max-storage", help="Custom storage/partition limit (e.g. 128M).")
    mpu_p.add_argument("--max-rss", help="Custom VmRSS limit (e.g. 64M).")
    mpu_p.add_argument("--max-fd", type=int, help="Custom open FD limit (e.g. 256).")
    mpu_p.set_defaults(func=run_mpu_audit)

    return parser


def main(argv: list[str] | None = None) -> int:
    """CLI entry point."""
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        report = args.func(args)
    except (ValueError, FileNotFoundError, OSError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print_text_report(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
