#!/usr/bin/env python3
"""把 skill 安装到用户级 / 项目级 skill 目录（跨平台，纯标准库）。

用法：
    python scripts/install.py                     # → ~/.agents/skills/agent-project-ops
    python scripts/install.py --scope project     # → ./.agents/skills/agent-project-ops
    python scripts/install.py --pi                # → ~/.pi/agent/skills/agent-project-ops
    python scripts/install.py --dsh               # → ~/.dsh/skills/agent-project-ops
    python scripts/install.py --hermes            # → <HERMES_HOME>/skills/agent-project-ops
    python scripts/install.py --dest /abs/target  # 显式目标目录（不含 skill 名）
    python scripts/install.py --link              # 符号链接（Windows 用 junction）
    python scripts/install.py --force             # 已存在时先改名备份，再安装

已存在时默认拒绝；--force 不做递归删除，而是改名为 <name>.bak-<时间戳>。
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "skills" / "agent-project-ops"
IGNORE = shutil.ignore_patterns("__pycache__", "*.pyc", ".ruff_cache", ".pytest_cache")


def sha12(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:12]


def hermes_home() -> Path:
    """Hermes home：HERMES_HOME → 平台默认（Windows = %LOCALAPPDATA%/hermes，其他 = ~/.hermes）。"""
    env = os.environ.get("HERMES_HOME", "").strip()
    if env:
        return Path(os.path.expandvars(os.path.expanduser(env)))
    if os.name == "nt":
        base = os.environ.get("LOCALAPPDATA", "").strip()
        if base:
            return Path(base) / "hermes"
        return Path.home() / "AppData" / "Local" / "hermes"
    return Path.home() / ".hermes"


def hermes_skills_dir(scope: str) -> Path:
    if scope == "project":
        return Path.cwd() / ".hermes" / "skills"
    return hermes_home() / "skills"


def target_root(scope: str, dest: str | None, use_pi: bool, use_dsh: bool, use_hermes: bool = False) -> Path:
    if dest:
        return Path(dest).expanduser().resolve()
    if use_dsh:
        return Path.cwd() / ".dsh" / "skills" if scope == "project" else Path.home() / ".dsh" / "skills"
    if use_hermes:
        return hermes_skills_dir(scope)
    if use_pi and scope == "user":
        return Path.home() / ".pi" / "agent" / "skills"
    if scope == "project":
        return Path.cwd() / ".agents" / "skills"
    return Path.home() / ".agents" / "skills"


def make_link(src: Path, dst: Path) -> None:
    if os.name == "nt":
        proc = subprocess.run(
            ["cmd", "/c", "mklink", "/J", str(dst), str(src)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if proc.returncode != 0:
            raise OSError((proc.stdout + proc.stderr).strip() or "mklink /J 失败")
    else:
        os.symlink(src, dst, target_is_directory=True)


def is_own_link(path: Path) -> bool:
    try:
        return path.resolve() == SRC.resolve()
    except OSError:
        return False


def main() -> int:
    ap = argparse.ArgumentParser(description="安装 agent-project-ops skill")
    ap.add_argument("--scope", choices=["user", "project"], default="user")
    ap.add_argument("--pi", action="store_true", help="装到 ~/.pi/agent/skills（仅 user scope）")
    ap.add_argument("--dsh", action="store_true", help="装到 ~/.dsh/skills（或项目 .dsh/skills）")
    ap.add_argument("--hermes", action="store_true", help="装到 Hermes 的 skills 目录（HERMES_HOME 或平台默认）")
    ap.add_argument("--dest", help="目标父目录（绝对路径）")
    ap.add_argument("--link", action="store_true", help="符号链接/junction，不复制")
    ap.add_argument("--force", action="store_true", help="已存在时改名备份后安装")
    a = ap.parse_args()

    if not (SRC / "SKILL.md").is_file():
        print(f"FAIL 源缺失：{SRC}")
        return 1

    base = target_root(a.scope, a.dest, a.pi, a.dsh, a.hermes)
    target = base / "agent-project-ops"

    if target.exists():
        if is_own_link(target):
            print(f"PASS 已安装（指向本仓）：{target}")
            return 0
        if not a.force:
            print(f"FAIL 已存在：{target}")
            print("     换路径用 --dest；确认替换用 --force（会改名备份，不删除）")
            return 2
        # 备份放在 skills 目录之外，避免被 skill 发现器当成第二个同名 skill
        backup_root = target.parent.parent / f"{target.parent.name}.backups"
        backup_root.mkdir(parents=True, exist_ok=True)
        backup = backup_root / f"{target.name}.bak-{dt.datetime.now():%Y%m%d-%H%M%S}"
        target.rename(backup)
        print(f"NOTE 已备份旧版本 → {backup}")

    base.mkdir(parents=True, exist_ok=True)
    mode = "link" if a.link else "copy"
    try:
        if a.link:
            make_link(SRC, target)
        else:
            shutil.copytree(SRC, target, ignore=IGNORE)
    except OSError as exc:
        print(f"FAIL 安装失败（{mode}）：{exc}")
        if a.link:
            print("     Windows 需开发者模式或管理员；改用不带 --link 的复制安装")
        return 1

    ok = sha12(target / "SKILL.md") == sha12(SRC / "SKILL.md")
    print(f"{'PASS' if ok else 'FAIL'} {mode} → {target}")
    print(f"     SKILL.md {sha12(SRC / 'SKILL.md')} / {sha12(target / 'SKILL.md')}")
    if ok:
        if a.hermes:
            hint = "hermes skills trust（项目级）或直接 /agent-project-ops（全局）"
            print(f"     下一步：{hint}")
        else:
            print("     下一步：Pi 里 /reload；项目级还需 /trust")
    return 0 if ok else 1


def _utf8_stdout() -> None:
    """控制台/管道统一 UTF-8，避免 Windows GBK 乱码。"""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            reconfigure(encoding="utf-8", errors="replace")


if __name__ == "__main__":
    _utf8_stdout()
    sys.exit(main())
