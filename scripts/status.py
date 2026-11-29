#!/usr/bin/env python3
"""打印版本、SKILL.md hash 与安装位置状态（跨平台，纯标准库）。"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

from install import hermes_skills_dir

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "agent-project-ops"
LINK = ROOT / ".pi" / "skills" / "agent-project-ops"


def sha12(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:12]


def version_of(skill_dir: Path) -> str:
    skill = skill_dir / "SKILL.md"
    if not skill.is_file():
        return "<missing>"
    m = re.search(r'^\s*version:\s*"?([0-9][^"\s]*)"?', skill.read_text(encoding="utf-8", errors="replace"), re.M)
    return m.group(1) if m else "<unversioned>"


def describe(skill_dir: Path) -> str:
    return f"v{version_of(skill_dir)}  SKILL.md {sha12(skill_dir / 'SKILL.md')}"


def main() -> int:
    repo_version = (ROOT / "VERSION").read_text(encoding="utf-8", errors="replace").strip()
    try:
        package_version = json.loads((ROOT / "package.json").read_text(encoding="utf-8")).get("version", "<missing>")
    except (OSError, json.JSONDecodeError) as exc:
        package_version = f"<error: {exc}>"

    print(f"repo    : {ROOT}")
    print(f"  VERSION {repo_version} / package.json {package_version}")
    print(f"skill   : {SKILL}")
    print(f"  {describe(SKILL)}")

    print("project : .pi/skills/agent-project-ops")
    if LINK.exists():
        try:
            target = LINK.resolve()
            state = "OK" if target == SKILL.resolve() else "MISMATCH"
        except OSError as exc:
            target, state = f"<unresolvable: {exc}>", "FAIL"
        print(f"  {state} -> {target}")
        if state == "OK":
            print(f"  {describe(LINK)}")
    else:
        print("  missing（python scripts/install.py --scope project --link）")

    for label, path in [
        ("user .agents", Path.home() / ".agents" / "skills" / "agent-project-ops"),
        ("user .pi", Path.home() / ".pi" / "agent" / "skills" / "agent-project-ops"),
        ("user .dsh", Path.home() / ".dsh" / "skills" / "agent-project-ops"),
        ("user .hermes", hermes_skills_dir("user") / "agent-project-ops"),
    ]:
        print(f"{label:8s}: {path}")
        if path.exists():
            match = "same" if sha12(path / "SKILL.md") == sha12(SKILL / "SKILL.md") else "DIFF"
            print(f"  {match}  {describe(path)}")
        else:
            print("  not installed")
    return 0


def _utf8_stdout() -> None:
    """控制台/管道统一 UTF-8，避免 Windows GBK 乱码。"""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            reconfigure(encoding="utf-8", errors="replace")


if __name__ == "__main__":
    _utf8_stdout()
    sys.exit(main())
