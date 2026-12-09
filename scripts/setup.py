#!/usr/bin/env python3
"""Install or uninstall first-party and third-party skills across agent directories."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys


REPO_ROOT = Path(__file__).resolve().parent.parent
MANIFEST_PATH = REPO_ROOT / "third-party-skills.json"

AGENT_SKILL_DIRS = {
    "antigravity": Path.home() / ".gemini" / "antigravity" / "skills",
    "cursor": Path.home() / ".cursor" / "skills",
    "claude": Path.home() / ".claude" / "skills",
    "codex": Path.home() / ".codex" / "skills",
    "agents": Path.home() / ".agents" / "skills",
}

PROJECT_AGENT_SUBDIRS = {
    "antigravity": Path(".agents") / "skills",
    "agents": Path(".agents") / "skills",
    "codex": Path(".agents") / "skills",
    "cursor": Path(".cursor") / "skills",
    "claude": Path(".claude") / "skills",
}

NPX_AGENT_MAP = {
    "antigravity": "antigravity",
    "cursor": "cursor",
    "claude": "claude-code",
    "codex": "codex",
    "agents": "codex",
}


def discover_local_skills(repo_root: Path) -> list[Path]:
    """Return sorted root-level directories containing SKILL.md."""
    skills: list[Path] = []
    for entry in sorted(repo_root.iterdir()):
        if entry.name.startswith(".") or not entry.is_dir():
            continue
        if (entry / "SKILL.md").is_file():
            skills.append(entry)
    return skills


def load_third_party_manifest(manifest_path: Path) -> list[dict[str, str]]:
    """Load third-party skill definitions from JSON manifest."""
    if not manifest_path.is_file():
        return []
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    skills = data.get("skills", [])
    if not isinstance(skills, list):
        raise ValueError(f"Invalid 'skills' list in {manifest_path}")
    return skills


def is_windows_reparse_point(target_path: Path) -> bool:
    """Return True if target_path is a Windows junction or reparse point."""
    if hasattr(target_path, "is_junction") and target_path.is_junction():
        return True
    if sys.platform != "win32":
        return False
    try:
        attrs = os.lstat(target_path).st_file_attributes
    except (OSError, AttributeError):
        return False
    return bool(attrs & stat.FILE_ATTRIBUTE_REPARSE_POINT)


def remove_existing_target(target_path: Path) -> None:
    """Safely remove an existing symlink, Windows junction, file, or directory."""
    if target_path.is_symlink():
        target_path.unlink()
    elif is_windows_reparse_point(target_path):
        os.rmdir(target_path)
    elif target_path.exists():
        if target_path.is_dir():
            try:
                os.rmdir(target_path)
            except OSError:
                shutil.rmtree(target_path)
        else:
            target_path.unlink()


def validate_skill_name(name: str) -> str:
    """Validate that a skill name is a simple single directory segment."""
    cleaned = name.strip()
    if not cleaned or cleaned in {".", ".."} or "/" in cleaned or "\\" in cleaned:
        raise ValueError(f"Invalid skill name: '{name}'")
    return cleaned


def resolve_uninstall_skill_names(
    args: argparse.Namespace,
    local_skills: list[Path],
    third_party: list[dict[str, str]],
) -> list[str]:
    """Return ordered unique skill names to uninstall."""
    if args.skill:
        seen: list[str] = []
        for raw_name in args.skill:
            name = validate_skill_name(raw_name)
            if name not in seen:
                seen.append(name)
        return seen

    names = [skill.name for skill in local_skills]
    if not args.local_only:
        for entry in third_party:
            name = entry["name"]
            if name not in names:
                names.append(name)
    return names


def filter_install_skills(
    requested: list[str] | None,
    local_skills: list[Path],
    third_party: list[dict[str, str]],
) -> tuple[list[Path], list[dict[str, str]]]:
    """Filter first-party and third-party skills when --skill is specified."""
    if not requested:
        return local_skills, third_party

    wanted = [validate_skill_name(name) for name in requested]
    local_by_name = {skill.name: skill for skill in local_skills}
    third_by_name = {entry["name"]: entry for entry in third_party}

    unknown = [name for name in wanted if name not in local_by_name and name not in third_by_name]
    if unknown:
        available = ", ".join(sorted([*local_by_name.keys(), *third_by_name.keys()]))
        raise ValueError(
            f"Unknown skill(s): {', '.join(unknown)}. Available: {available}"
        )

    selected_local = [local_by_name[name] for name in dict.fromkeys(wanted) if name in local_by_name]
    selected_third = [third_by_name[name] for name in dict.fromkeys(wanted) if name in third_by_name]
    return selected_local, selected_third


def path_exists_or_link(path: Path) -> bool:
    """Return True if path exists or is a symlink/junction (including broken links)."""
    return path.is_symlink() or is_windows_reparse_point(path) or path.exists()


def uninstall_skills(
    skill_names: list[str],
    target_dirs: list[Path],
    dry_run: bool,
) -> int:
    """Uninstall selected skills from target agent directories without touching unrelated skills."""
    removed_count = 0
    for target_dir in target_dirs:
        for name in skill_names:
            dst_path = target_dir / name
            if not path_exists_or_link(dst_path):
                continue
            if dry_run:
                print(f"[uninstall-dry-run] would remove {dst_path}")
            else:
                remove_existing_target(dst_path)
                print(f"[uninstall] removed {dst_path}")
            removed_count += 1

    if removed_count == 0:
        print(f"[uninstall] nothing to remove (checked: {', '.join(skill_names)})")
    else:
        action = "would remove" if dry_run else "removed"
        print(f"[uninstall] {action} {removed_count} skill installation(s)")
    return removed_count


def should_copy_local_skills(
    target_dir: Path,
    agent_names: list[str],
    force_copy: bool,
    force_symlink: bool,
    is_project_mode: bool = False,
) -> bool:
    """Return True when local skills should be copied instead of linked.

    Antigravity skips directory symlinks and Windows junctions when scanning
    global or project .agents/skills folders, so copy local skills for
    Antigravity-compatible targets unless the caller explicitly requests symlinks.
    """
    if force_copy:
        return True
    if force_symlink:
        return False
    if is_project_mode:
        return target_dir.parent.name == ".agents" and (
            not agent_names or "antigravity" in agent_names or "agents" in agent_names
        )
    antigravity_dirs = {AGENT_SKILL_DIRS["antigravity"]}
    if "antigravity" in agent_names:
        antigravity_dirs.add(AGENT_SKILL_DIRS["agents"])
    return target_dir in antigravity_dirs


def install_local_skills(
    local_skills: list[Path], target_dir: Path, dry_run: bool, use_copy: bool = False
) -> None:
    """Install first-party skills via copy or symlink (with Windows junction/copy fallback)."""
    if not dry_run:
        target_dir.mkdir(parents=True, exist_ok=True)

    for skill_dir in local_skills:
        link_path = target_dir / skill_dir.name
        if dry_run:
            action = "local-copy" if use_copy else "local-link"
            print(f"[{action}] {link_path} -> {skill_dir}")
            continue
        remove_existing_target(link_path)
        if use_copy:
            shutil.copytree(skill_dir, link_path, ignore=shutil.ignore_patterns(".git"))
            print(f"[local-copy] {link_path} <- {skill_dir}")
            continue
        try:
            link_path.symlink_to(skill_dir, target_is_directory=True)
            print(f"[local-symlink] {link_path} -> {skill_dir}")
        except OSError:
            if sys.platform != "win32":
                raise
            junction_res = subprocess.run(
                ["cmd", "/c", "mklink", "/J", str(link_path), str(skill_dir)],
                capture_output=True,
                text=True,
                check=False,
            )
            if junction_res.returncode == 0:
                print(f"[local-junction] {link_path} -> {skill_dir}")
            else:
                shutil.copytree(skill_dir, link_path, ignore=shutil.ignore_patterns(".git"))
                print(f"[local-copy] {link_path} <- {skill_dir}")


def resolve_git_method(preferred: str) -> str:
    """Choose between git (preferred) and npx fallback."""
    if preferred == "npx":
        if not shutil.which("npx"):
            raise RuntimeError("--method npx requested, but 'npx' is not installed.")
        return "npx"
    if preferred == "git":
        if not shutil.which("git"):
            raise RuntimeError("--method git requested, but 'git' is not installed.")
        return "git"

    if shutil.which("git"):
        return "git"
    if shutil.which("npx"):
        return "npx"
    raise RuntimeError("Neither 'git' nor 'npx' is installed.")


def install_via_npx(
    entries: list[dict[str, str]], agent_names: list[str], dry_run: bool
) -> None:
    """Install third-party skills globally via Vercel skills CLI for selected agents."""
    npx_bin = shutil.which("npx") or "npx"
    npx_agents: list[str] = []
    for name in agent_names:
        mapped = NPX_AGENT_MAP.get(name)
        if mapped and mapped not in npx_agents:
            npx_agents.append(mapped)

    by_repo: dict[str, list[str]] = {}
    for entry in entries:
        by_repo.setdefault(entry["repo"], []).append(entry["name"])

    for repo, names in by_repo.items():
        cmd = [npx_bin, "--yes", "skills", "add", repo]
        for name in names:
            cmd.extend(["--skill", name])
        if npx_agents:
            cmd.append("--agent")
            cmd.extend(npx_agents)
        cmd.extend(["--global", "-y"])
        print(f"[npx] {' '.join(cmd)}")
        if dry_run:
            continue
        result = subprocess.run(cmd, check=False)
        if result.returncode != 0:
            raise RuntimeError(f"npx skills add failed for {repo} (exit {result.returncode})")


def find_skill_subdir(repo_dir: Path, entry: dict[str, str]) -> Path:
    """Locate the directory containing SKILL.md inside a cloned repository."""
    subpath = entry.get("subpath", ".").strip() or "."
    candidate = (repo_dir / subpath).resolve()
    if (candidate / "SKILL.md").is_file():
        return candidate

    skill_name = entry["name"]
    matches = [
        path.parent
        for path in sorted(repo_dir.rglob("SKILL.md"))
        if path.parent.name == skill_name
    ]
    if matches:
        return matches[0]
    raise FileNotFoundError(
        f"Cannot locate SKILL.md for '{skill_name}' inside {repo_dir} (checked '{subpath}')."
    )


def sync_third_party_repos(
    entries: list[dict[str, str]],
    cache_root: Path,
    dry_run: bool,
) -> dict[str, Path]:
    """Shallow-clone or update each unique third-party repository once into cache_root."""
    if not dry_run:
        cache_root.mkdir(parents=True, exist_ok=True)

    git_bin = shutil.which("git") or "git"
    cloned_repos: dict[str, Path] = {}
    for entry in entries:
        url = entry["url"]
        if url in cloned_repos:
            continue
        repo_slug = entry["repo"].replace("/", "__")
        repo_dir = cache_root / repo_slug
        cloned_repos[url] = repo_dir

        if dry_run:
            action = "git pull" if (repo_dir / ".git").is_dir() else "git clone --depth 1"
            print(f"[git] {action} {url} -> {repo_dir}")
            continue

        if (repo_dir / ".git").is_dir():
            print(f"[git] updating {repo_dir}")
            res = subprocess.run([git_bin, "-C", str(repo_dir), "pull", "--ff-only"], check=False)
        else:
            if repo_dir.exists():
                shutil.rmtree(repo_dir)
            print(f"[git] cloning {url} -> {repo_dir}")
            res = subprocess.run(
                [git_bin, "clone", "--depth", "1", url, str(repo_dir)],
                check=False,
            )
        if res.returncode != 0:
            raise RuntimeError(f"git failed for {url} (exit {res.returncode})")
    return cloned_repos


def copy_third_party_to_target(
    entries: list[dict[str, str]],
    cloned_repos: dict[str, Path],
    target_dir: Path,
    dry_run: bool,
) -> None:
    """Copy each third-party skill subdirectory from cached clones into target_dir."""
    if not dry_run:
        target_dir.mkdir(parents=True, exist_ok=True)

    for entry in entries:
        name = entry["name"]
        dst_dir = target_dir / name
        if dry_run:
            print(f"[3rd-party] install '{name}' ({entry.get('subpath', '.')}) -> {dst_dir}")
            continue

        repo_dir = cloned_repos[entry["url"]]
        src_dir = find_skill_subdir(repo_dir, entry)
        remove_existing_target(dst_dir)
        shutil.copytree(src_dir, dst_dir, ignore=shutil.ignore_patterns(".git"))
        print(f"[3rd-party] {dst_dir} <- {src_dir}")


def detect_installed_agents() -> tuple[list[Path], list[str]]:
    """Auto-detect existing agent config directories on the current machine."""
    detected: list[tuple[str, Path]] = []
    for agent_name, skills_dir in AGENT_SKILL_DIRS.items():
        if skills_dir.parent.is_dir():
            detected.append((agent_name, skills_dir))

    if detected:
        names = [name for name, _ in detected]
        print(f"[auto-detect] found installed agents: {', '.join(names)}")
        return [skills_dir for _, skills_dir in detected], names

    print("[auto-detect] no existing agent folders found; defaulting to antigravity")
    return [AGENT_SKILL_DIRS["antigravity"]], ["antigravity"]


def resolve_selected_agents(args: argparse.Namespace) -> list[str]:
    """Return explicitly selected agent names from CLI flags, or empty list if none."""
    if args.all:
        return list(AGENT_SKILL_DIRS.keys())
    return [name for name in AGENT_SKILL_DIRS if getattr(args, name)]


def deduplicate_paths(paths: list[Path]) -> list[Path]:
    """Return paths deduplicated while preserving original order."""
    unique: list[Path] = []
    for path in paths:
        if path not in unique:
            unique.append(path)
    return unique


def resolve_project_targets(
    project_paths: list[str], selected_agents: list[str]
) -> tuple[list[Path], list[str]]:
    """Resolve skill directories inside one or more project root directories."""
    agents_to_use = selected_agents or ["antigravity"]
    resolved_dirs: list[Path] = []
    for raw_project in project_paths:
        project_root = Path(raw_project).expanduser().resolve()
        if not project_root.is_dir():
            raise FileNotFoundError(f"Project directory does not exist: {project_root}")
        for agent_name in agents_to_use:
            resolved_dirs.append(project_root / PROJECT_AGENT_SUBDIRS[agent_name])
    return deduplicate_paths(resolved_dirs), agents_to_use


def resolve_targets(args: argparse.Namespace) -> tuple[list[Path], list[str]]:
    """Resolve target skill directories and logical agent names from CLI flags or auto-detection."""
    selected_agents = resolve_selected_agents(args)
    if args.project:
        return resolve_project_targets(args.project, selected_agents)
    if args.target:
        return deduplicate_paths([Path(p).expanduser().resolve() for p in args.target]), []
    if selected_agents:
        return [AGENT_SKILL_DIRS[name] for name in selected_agents], selected_agents
    return detect_installed_agents()


def describe_installed_kind(path: Path) -> str:
    """Describe how a skill is installed at path for --list output."""
    if path.is_symlink():
        return "symlink"
    if is_windows_reparse_point(path):
        return "junction"
    if path.is_dir():
        return "copy"
    return "file"


def print_skill_inventory(
    local_skills: list[Path],
    third_party: list[dict[str, str]],
    target_dirs: list[Path],
) -> None:
    """Print available skills in this kit and their installation status in target_dirs."""
    print("[first-party skills]")
    for skill_dir in local_skills:
        print(f"  - {skill_dir.name}")

    print("[third-party skills]")
    if third_party:
        for entry in third_party:
            print(f"  - {entry['name']} ({entry['repo']})")
    else:
        print("  (none)")

    managed_names = [s.name for s in local_skills] + [e["name"] for e in third_party]
    print("[target status]")
    for target_dir in target_dirs:
        installed = [
            f"{name} ({describe_installed_kind(target_dir / name)})"
            for name in managed_names
            if path_exists_or_link(target_dir / name)
        ]
        summary = ", ".join(installed) if installed else "(none installed)"
        print(f"  {target_dir}: {summary}")


def build_parser() -> argparse.ArgumentParser:
    """Build CLI parser."""
    examples = """examples:
  # Install all skills (auto-detect global agents)
  setup.py

  # List available skills and current install status
  setup.py --list
  setup.py --list --project D:\\MyProject

  # Install into a specific project folder (.agents/skills by default)
  setup.py --project D:\\MyProject
  setup.py --project . --local-only --skill analyze-code
  setup.py --project D:\\MyProject --cursor --claude

  # Uninstall a single skill or all kit-managed skills
  setup.py --uninstall --skill analyze-code
  setup.py --uninstall --local-only
  setup.py --uninstall --project D:\\MyProject --skill analyze-code
  setup.py --uninstall --dry-run"""

    parser = argparse.ArgumentParser(
        description="Install, inspect, or uninstall cdfq-skill-kit first-party and third-party skills.",
        epilog=examples,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    mode_group = parser.add_mutually_exclusive_group()
    mode_group.add_argument(
        "--list",
        action="store_true",
        help="List available kit skills and their status in selected target directories.",
    )
    mode_group.add_argument(
        "--uninstall",
        "--remove",
        action="store_true",
        help="Uninstall skills from selected target directories instead of installing.",
    )
    parser.add_argument(
        "--skill",
        action="append",
        metavar="NAME",
        help="Only install or uninstall the specified skill (can be passed multiple times).",
    )
    dest_group = parser.add_mutually_exclusive_group()
    dest_group.add_argument(
        "--project",
        action="append",
        metavar="DIR",
        help="Install or uninstall into a project folder (defaults to <DIR>/.agents/skills).",
    )
    dest_group.add_argument(
        "--target",
        action="append",
        help="Custom target skills directory (can be passed multiple times).",
    )
    parser.add_argument("--antigravity", action="store_true", help="Target Antigravity (~/.gemini/antigravity/skills or <project>/.agents/skills).")
    parser.add_argument("--cursor", action="store_true", help="Target Cursor (~/.cursor/skills or <project>/.cursor/skills).")
    parser.add_argument("--claude", action="store_true", help="Target Claude Code (~/.claude/skills or <project>/.claude/skills).")
    parser.add_argument("--codex", action="store_true", help="Target Codex (~/.codex/skills or <project>/.agents/skills).")
    parser.add_argument("--agents", action="store_true", help="Target shared .agents/skills (~/.agents/skills or <project>/.agents/skills).")
    parser.add_argument("--all", action="store_true", help="Target all supported agent directories.")
    parser.add_argument(
        "--method",
        choices=["auto", "npx", "git"],
        default="auto",
        help="Method for third-party skills (default: auto; prefers git, falls back to npx).",
    )
    parser.add_argument(
        "--local-only",
        action="store_true",
        help="Only install or uninstall first-party skills in this repo; skip third-party skills.",
    )
    link_group = parser.add_mutually_exclusive_group()
    link_group.add_argument(
        "--copy",
        action="store_true",
        help="Copy first-party skills as real directories for all targets instead of linking.",
    )
    link_group.add_argument(
        "--symlink",
        action="store_true",
        help="Force symlink/junction even for Antigravity targets (not recommended).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print planned actions without writing or deleting files.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """CLI entry point."""
    parser = build_parser()
    args = parser.parse_args(argv)

    local_skills = discover_local_skills(REPO_ROOT)
    third_party = load_third_party_manifest(MANIFEST_PATH)
    target_dirs, agent_names = resolve_targets(args)

    if args.list:
        print_skill_inventory(local_skills, third_party, target_dirs)
        return 0

    if args.uninstall:
        skill_names = resolve_uninstall_skill_names(args, local_skills, third_party)
        uninstall_skills(skill_names, target_dirs, args.dry_run)
        return 0

    local_skills, third_party = filter_install_skills(args.skill, local_skills, third_party)
    is_project_mode = bool(args.project)

    for target_dir in target_dirs:
        use_copy = should_copy_local_skills(
            target_dir, agent_names, args.copy, args.symlink, is_project_mode=is_project_mode
        )
        install_local_skills(local_skills, target_dir, args.dry_run, use_copy=use_copy)

    if args.local_only or not third_party:
        return 0

    method = resolve_git_method(args.method)
    if method == "npx" and not args.target and not args.project:
        install_via_npx(third_party, agent_names, args.dry_run)
    else:
        if method == "npx" and (args.target or args.project):
            reason = "--project" if args.project else "--target"
            print(f"[info] {reason} specified; using git clone to install directly into target dirs.")
        cache_root = REPO_ROOT / ".tmp" / "third-party"
        cloned_repos = sync_third_party_repos(third_party, cache_root, args.dry_run)
        for target_dir in target_dirs:
            copy_third_party_to_target(third_party, cloned_repos, target_dir, args.dry_run)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (RuntimeError, ValueError, FileNotFoundError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        raise SystemExit(1)
