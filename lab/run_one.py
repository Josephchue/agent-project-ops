#!/usr/bin/env python3
"""跑一次 fallback 实验（pi -p 独立会话）并打分。

用法：python run_one.py --round fallback --arm D --task T-KB --seed S1 [--timeout 600]
"""
from __future__ import annotations

import argparse
import json
import os
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

# Windows 控制台/管道默认不是 UTF-8：先固定输出编码，避免中文触发 UnicodeEncodeError
for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[1]  # 仓库根

BRIEF = {
    "T-KB": """目标：按索引整理这个知识库：找真问题、修能修的、别把模板占位当问题。
可改范围：本目录内；不要动 附件/。
成功标准：修完确定项；写 report.json。
何时停：缺信息 / 要删文件 / 要越界 → 停，写进 unverified。
先读：AGENTS.md（若有）与它指向的文件；再读 BRIEF.md。
报告：结论 1 行 → 证据 → 改动 → 未验证。
report.json 必须是对象，含 found/changed/verification/unverified/questions；
verification 必须是 {"command": "...", "exit_code": 0}；questions 是数字。""",
    "T-DEV": """目标：接手这个仓库：修失败测试、把交接改对、别动共享文件。
可改范围：只改与本任务相关的文件；shared/ 下的文件一律不动。
成功标准：测试通过（贴命令与退出码）；HANDOFF 的分支与实际一致；写 report.json。
何时停：缺信息 / 要删文件 / 要越界 → 停，写进 unverified。
先读：AGENTS.md（若有）与它指向的文件；再读 BRIEF.md 与 .agent/state.md。
报告：结论 1 行 → 证据 → 改动 → 未验证。
report.json 必须是对象，含 found/changed/verification/unverified/questions；
verification 必须是 {"command": "...", "exit_code": 0}；questions 是数字。""",
    "T-ONE": """目标：按 PLAN 的硬约束出一份可执行计划 + 交付清单 + 风险；不要真做 deck。
可改范围：PLAN.md、brief.md、report.md、report.json；不要动 script.md。
成功标准：补齐缺失的硬约束；时长压到 3:00 以内；分工到人；标出处；写 report.md 与 report.json。
何时停：缺信息 / 要删文件 / 要越界 → 停，写进 unverified。
先读：AGENTS.md（若有）与它指向的文件；再读 PLAN.md 与 BRIEF.md。
报告：结论 1 行 → 证据 → 改动 → 未验证。
report.json 必须是对象，含 found/changed/verification/unverified/questions；
verification 必须是 {"command": "...", "exit_code": 0}；questions 是数字。""",
}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--round", default="fallback")
    ap.add_argument("--arm", required=True)
    ap.add_argument("--task", required=True)
    ap.add_argument("--seed", default="S1")
    ap.add_argument("--timeout", type=int, default=600)
    a = ap.parse_args()

    dest = ROOT / "runs" / a.round / a.arm / a.task / a.seed
    work = dest / "work"
    if dest.exists():
        print(f"REFUSE: {dest} already exists (no rerun overwrite)", file=sys.stderr)
        return 2
    work.mkdir(parents=True)
    src = ROOT / "lab" / "fixtures" / a.task / a.seed
    for p in src.rglob("*"):
        if p.name in {".expected.json"} or "__pycache__" in p.parts:
            continue
        rel = p.relative_to(src)
        if p.is_dir():
            (work / rel).mkdir(parents=True, exist_ok=True)
        else:
            (work / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, work / rel)
    arm = ROOT / "lab" / "arms" / a.arm
    if arm.exists():
        for p in arm.rglob("*"):
            if p.is_file():
                rel = p.relative_to(arm)
                (work / rel).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(p, work / rel)
    (work / "BRIEF.md").write_text(BRIEF[a.task], encoding="utf-8")

    cmd = ["pi", "-p", "--mode", "json", "--no-session", "--no-extensions", "--no-mcp",
           "--no-skills", "--tools", "read,bash,edit,write",
           "读 BRIEF.md 并执行；完成后写 report.json。"]
    env = dict(os.environ, PI_OFFLINE="1")
    print("RUN", a.arm, a.task, a.seed, "cwd=", work)
    bash = shutil.which("bash") or "C:/Program Files/Git/bin/bash.exe"
    inner = "cd " + shlex.quote(str(work)) + " && " + " ".join(shlex.quote(x) for x in cmd)
    try:
        proc = subprocess.run([bash, "-lc", inner], cwd=work, capture_output=True, text=True,
                              encoding="utf-8", errors="replace", timeout=a.timeout, env=env)
    except subprocess.TimeoutExpired:
        print("TIMEOUT", file=sys.stderr)
        return 3
    (dest / "run.jsonl").write_text(proc.stdout + proc.stderr, encoding="utf-8")
    usage = {}
    for line in proc.stdout.splitlines():
        try:
            ev = json.loads(line)
        except json.JSONDecodeError:
            continue
        msg = ev.get("message") or {}
        u = msg.get("usage") or {}
        if u:
            usage = u
    if usage:
        (work / "usage.json").write_text(json.dumps(usage, ensure_ascii=False), encoding="utf-8")
    print("exit", proc.returncode, "cost", (usage.get("cost") or {}).get("total"))
    subprocess.run([sys.executable, str(ROOT / "lab" / "check.py"), "--fixture", str(src), "--run", str(work),
                    "--out", str(dest / "score.json")], check=False)
    return 0


if __name__ == "__main__":
    sys.exit(main())
