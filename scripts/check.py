#!/usr/bin/env python3
"""仓库自检（跨平台，纯标准库）。

用法：
    python scripts/check.py
    python scripts/check.py --skip-agnix
    python scripts/check.py --agnix /path/to/agnix

检查项：
    1. 版本三联一致：VERSION / package.json / SKILL.md metadata.version / CHANGELOG 首条
    2. 产品结构完整：SKILL.md + references + assets + doctor
    3. 项目链接：.pi/skills/agent-project-ops（存在则必须指向本仓产品）
    4. doctor self-test：坏样本必须 FAIL
    5. agnix（可选，缺失记为 SKIP）

退出码：0 全绿；1 有 FAIL。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "agent-project-ops"
LINK = ROOT / ".pi" / "skills" / "agent-project-ops"

REFERENCES = [
    "archetypes.md",
    "maintenance.md",
    "memory.md",
    "multi-repo.md",
    "principles.md",
    "wheels.md",
    "writing.md",
]
ASSETS = [
    "AGENTS.template.md",
    "GLOBAL-AGENTS.template.md",
    "HANDOFF.template.md",
    "PEERS.template.json",
    "RESEARCH.template.md",
    "WHEEL-MANIFEST.template.json",
    "WRITING-STYLE.template.md",
]

results: list[tuple[str, str, str]] = []  # (level, name, detail)


def record(level: str, name: str, detail: str = "") -> None:
    results.append((level, name, detail))


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")


def sha12(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:12]


def skill_version() -> str | None:
    m = re.search(r'^\s*version:\s*"?([0-9][^"\s]*)"?', read(SKILL / "SKILL.md"), re.M)
    return m.group(1) if m else None


# ---------------------------------------------------------------- 1. 版本
def check_versions() -> None:
    problems: list[str] = []
    version_file = read(ROOT / "VERSION").strip()
    try:
        package = json.loads(read(ROOT / "package.json")).get("version", "")
    except json.JSONDecodeError as exc:
        record("FAIL", "版本三联", f"package.json 解析失败：{exc}")
        return
    front = skill_version() or "<缺失>"
    changelog = re.search(r"^##\s+([0-9][^\s]*)", read(ROOT / "CHANGELOG.md"), re.M)

    pairs = [
        ("VERSION", version_file),
        ("package.json", package),
        ("SKILL.md metadata.version", front),
        ("CHANGELOG 首条", changelog.group(1) if changelog else "<缺失>"),
    ]
    base = version_file
    for label, got in pairs:
        if got != base:
            problems.append(f"{label}={got}，期望 {base}")
    if problems:
        record("FAIL", "版本三联", "；".join(problems))
    else:
        record("PASS", "版本三联", f"{base}（4 处一致）")


# ---------------------------------------------------------------- 2. 结构
def check_structure() -> None:
    missing = [p for p in ["SKILL.md", "scripts/agent_doctor.py"] if not (SKILL / p).is_file()]
    missing += [f"references/{n}" for n in REFERENCES if not (SKILL / "references" / n).is_file()]
    missing += [f"assets/{n}" for n in ASSETS if not (SKILL / "assets" / n).is_file()]
    if missing:
        record("FAIL", "产品结构", "缺少：" + "、".join(missing))
    else:
        record("PASS", "产品结构", f"SKILL + {len(REFERENCES)} references + {len(ASSETS)} assets + doctor")


# ---------------------------------------------------------------- 3. 链接
def check_link() -> None:
    if not LINK.exists():
        record("SKIP", "项目链接", "未创建（可选：python scripts/install.py --scope project --link）")
        return
    try:
        resolved = LINK.resolve()
    except OSError as exc:
        record("FAIL", "项目链接", f"无法解析：{exc}")
        return
    if resolved == SKILL.resolve():
        record("PASS", "项目链接", str(resolved))
    else:
        record("FAIL", "项目链接", f"指向 {resolved}，应为 {SKILL.resolve()}")


# ---------------------------------------------------------------- 4. self-test
def check_selftest() -> None:
    doctor = SKILL / "scripts" / "agent_doctor.py"
    proc = subprocess.run(
        [sys.executable, str(doctor), "--self-test"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=180,
    )
    if proc.returncode == 0:
        record("PASS", "doctor self-test", "坏样本已证明会 FAIL")
    else:
        tail = (proc.stdout + proc.stderr).strip().splitlines()[-3:]
        record("FAIL", "doctor self-test", " | ".join(tail) or f"exit {proc.returncode}")


# ---------------------------------------------------------------- 5. agnix
def find_agnix(explicit: str | None) -> str | None:
    candidates = [
        explicit,
        os.environ.get("AGNIX_BIN"),
        shutil.which("agnix"),
        str(ROOT / "tools" / "agnix-bin" / "agnix.exe"),
        str(ROOT / "tools" / "agnix-bin" / "agnix"),
    ]
    for cand in candidates:
        if cand and Path(cand).is_file():
            return cand
    return None


def check_agnix(explicit: str | None) -> None:
    binary = find_agnix(explicit)
    if not binary:
        record("SKIP", "agnix", "未找到（可用 --agnix / AGNIX_BIN / PATH 指定）")
        return
    proc = subprocess.run(
        [binary, "--target", "pi", str(SKILL)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=180,
    )
    if proc.returncode == 0:
        record("PASS", "agnix", "0 error")
    else:
        tail = (proc.stdout + proc.stderr).strip().splitlines()[-3:]
        record("FAIL", "agnix", " | ".join(tail) or f"exit {proc.returncode}")


# ---------------------------------------------------------------- main
def main() -> int:
    ap = argparse.ArgumentParser(description="agent-project-ops 仓库自检")
    ap.add_argument("--agnix", help="agnix 可执行文件路径")
    ap.add_argument("--skip-agnix", action="store_true", help="跳过 agnix")
    a = ap.parse_args()

    check_versions()
    check_structure()
    check_link()
    check_selftest()
    if a.skip_agnix:
        record("SKIP", "agnix", "--skip-agnix")
    else:
        check_agnix(a.agnix)

    width = max(len(n) for _, n, _ in results)
    for level, name, detail in results:
        print(f"[{level:<10}] {name:<{width}} {detail}")

    fails = sum(1 for level, _, _ in results if level == "FAIL")
    skips = sum(1 for level, _, _ in results if level == "SKIP")
    passes = sum(1 for level, _, _ in results if level == "PASS")
    print(f"\nPASS {passes}  FAIL {fails}  SKIP {skips}")
    print(f"skill: {SKILL}  SKILL.md: {sha12(SKILL / 'SKILL.md')}")
    return 1 if fails else 0


def _utf8_stdout() -> None:
    """控制台/管道统一 UTF-8，避免 Windows GBK 乱码。"""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            reconfigure(encoding="utf-8", errors="replace")


if __name__ == "__main__":
    _utf8_stdout()
    sys.exit(main())
