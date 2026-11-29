#!/usr/bin/env python3
"""多节点矩阵：逐仓跑 C18，一行一个节点（只读）。

用法：
    python peers_matrix.py <root1> <root2> ... [--json]
    python peers_matrix.py --list roots.txt        # 每行一个路径

退出码：0 = 全部 PASS/WARN/UNVERIFIED；1 = 有 FAIL 或读不到。
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

DOCTOR = Path(__file__).with_name("agent_doctor.py")
ORDER = {"PASS": 0, "WARN": 1, "UNVERIFIED": 2, "UNKNOWN": 2, "FAIL": 3, "ERROR": 4}


def run_one(root: Path) -> dict[str, str]:
    try:
        proc = subprocess.run(
            [sys.executable, str(DOCTOR), "--root", str(root), "--json"],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {"level": "ERROR", "detail": f"无法运行 doctor：{exc}"}
    out = proc.stdout
    try:
        data = json.loads(out[out.index("{"):])
    except (ValueError, json.JSONDecodeError):
        return {"level": "ERROR", "detail": (proc.stderr.strip() or "无法解析 doctor 输出")[:100]}
    for item in data.get("results", []):
        if item.get("name", "").startswith("C18"):
            return {"level": item.get("level", "UNKNOWN"), "detail": item.get("detail", "")}
    return {"level": "UNKNOWN", "detail": "没有 C18 结果"}


def main() -> int:
    ap = argparse.ArgumentParser(description="逐仓汇总 C18")
    ap.add_argument("roots", nargs="*", help="项目根目录")
    ap.add_argument("--list", help="从文件读根目录，每行一个")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()

    targets = list(a.roots)
    if a.list:
        targets += [ln.strip() for ln in Path(a.list).read_text(encoding="utf-8").splitlines() if ln.strip()]
    if not targets:
        ap.error("至少给一个 root，或用 --list")

    rows = []
    worst = 0
    for raw in targets:
        root = Path(raw).expanduser().resolve()
        result = run_one(root)
        rows.append({"root": str(root), **result})
        worst = max(worst, ORDER.get(result["level"], 2))

    if a.json:
        print(json.dumps(rows, ensure_ascii=False, indent=2))
    else:
        print("C18 多节点边界（逐仓）")
        for row in rows:
            print(f"{row['level']:10s} {row['root']}  {row['detail'][:80]}")
    return 1 if worst >= ORDER["FAIL"] else 0


if __name__ == "__main__":
    reconfigure = getattr(sys.stdout, "reconfigure", None)
    if callable(reconfigure):
        reconfigure(encoding="utf-8")
    sys.exit(main())
