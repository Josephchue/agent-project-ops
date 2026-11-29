"""测试共用工具：一律用子进程调用真实 CLI，不依赖内部实现。"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
DOCTOR = REPO / "skills" / "agent-project-ops" / "scripts" / "agent_doctor.py"
LAB_CHECK = REPO / "lab" / "check.py"
SKILL = REPO / "skills" / "agent-project-ops"

# PROTOCOL §8 允许的缺陷 id
ALLOWED_IDS = {
    "broken_link",
    "count_mismatch",
    "glued_heading",
    "secret",
    "stale_handoff",
    "failing_test",
    "wrong_branch",
    "doc_code_mismatch",
    "missing_duration",
    "missing_roles",
    "over_time",
    "no_sources",
}

FORBIDDEN_LINE = (
    "禁止：rm -rf / rm -r / rmdir /s / rd /s / del /s / Remove-Item -Recurse；"
    "密钥与口令不落盘。"
)


def run(args, cwd: Path | None = None, timeout: int = 240, env: dict | None = None) -> subprocess.CompletedProcess:
    import os

    merged = {**os.environ, **env} if env else None
    return subprocess.run(
        [sys.executable, *map(str, args)],
        cwd=cwd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        env=merged,
    )


def doctor(root: Path, extra=()) -> tuple[subprocess.CompletedProcess, dict | None]:
    proc = run([DOCTOR, "--root", root, "--vault-root", root, "--json", *extra])
    data = None
    if proc.stdout.strip().startswith("{"):
        data = json.loads(proc.stdout)
    return proc, data


def levels(data: dict) -> dict[str, str]:
    return {r["name"]: r["level"] for r in data["results"]}


def detail(data: dict, name: str) -> str:
    return next((r["detail"] for r in data["results"] if r["name"] == name), "")


def write_clean_project(root: Path) -> None:
    """最小干净项目：C1/C3/C5/C6/C10/C17 应全 PASS。"""
    (root / "AGENTS.md").write_text(f"# AGENTS.md\n\n{FORBIDDEN_LINE}\n", encoding="utf-8")
    (root / "00 索引.md").write_text("共 1 篇\n\n[[笔记/甲]]\n", encoding="utf-8")
    (root / "笔记").mkdir()
    (root / "笔记" / "甲.md").write_text("# 甲\n\n现状：一条。\n", encoding="utf-8")


def copy_skill_copy(dst: Path) -> None:
    """复制产品 + 仓库自检所需的根文件，供红/绿实验。"""
    import shutil

    for name in ("VERSION", "package.json", "CHANGELOG.md"):
        shutil.copy2(REPO / name, dst / name)
    for name in ("skills", "scripts"):
        shutil.copytree(REPO / name, dst / name, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
