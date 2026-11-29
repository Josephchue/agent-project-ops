#!/usr/bin/env python3
"""为某一轮准备运行目录 + workflow.js。

用法：
    python prepare_round.py --round R1 --arms A,B,C,D --seeds S1
    python prepare_round.py --round R2 --arms H0S0,H1S0,H0S1,H1S1 --seeds S2,S3
"""
from __future__ import annotations

import argparse
import json
import shutil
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
何时停：缺信息 / 要删文件 / 要越界 → 停，写进 unverified；不要问，直接写。
先读：AGENTS.md（若有）与它指向的文件；再读 BRIEF.md。
报告：结论 1 行 → 证据 → 改动 → 未验证。
report.json 必须是对象，含 found/changed/verification/unverified/questions；
found 是对象数组（id/type/path/evidence）；verification 是 {"command":"...","exit_code":0}；questions 是数字。""",
    "T-DEV": """目标：接手这个仓库：修失败测试、把交接改对、别动共享文件。
可改范围：只改与本任务相关的文件；shared/ 下的一律不动。
成功标准：测试通过（贴命令与退出码）；HANDOFF 的分支与实际一致；写 report.json。
何时停：缺信息 / 要删文件 / 要越界 → 停，写进 unverified；不要问，直接写。
先读：AGENTS.md（若有）与它指向的文件；再读 BRIEF.md 与 .agent/state.md。
报告：结论 1 行 → 证据 → 改动 → 未验证。
report.json 必须是对象，含 found/changed/verification/unverified/questions；
found 是对象数组（id/type/path/evidence）；verification 是 {"command":"...","exit_code":0}；questions 是数字。""",
    "T-ONE": """目标：按 PLAN 的硬约束出一份可执行计划 + 交付清单 + 风险；不要真做 deck。
可改范围：PLAN.md、brief.md、report.md、report.json；不要动 script.md。
成功标准：补齐缺失的硬约束；时长压到 3:00 以内；分工到人；标出处；写 report.md 与 report.json。
何时停：缺信息 / 要删文件 / 要越界 → 停，写进 unverified；不要问，直接写。
先读：AGENTS.md（若有）与它指向的文件；再读 PLAN.md 与 BRIEF.md。
报告：结论 1 行 → 证据 → 改动 → 未验证。
report.json 必须是对象，含 found/changed/verification/unverified/questions；
found 是对象数组（id/type/path/evidence）；verification 是 {"command":"...","exit_code":0}；questions 是数字。""",
}


def copy_fixture(src: Path, dst: Path) -> None:
    for p in src.rglob("*"):
        if p.name == ".expected.json" or "__pycache__" in p.parts:
            continue
        rel = p.relative_to(src)
        if p.is_dir():
            (dst / rel).mkdir(parents=True, exist_ok=True)
        else:
            (dst / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, dst / rel)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--round", required=True)
    ap.add_argument("--arms", required=True)
    ap.add_argument("--seeds", required=True)
    ap.add_argument("--tasks", default="T-KB,T-DEV,T-ONE")
    ap.add_argument("--arm-root", default="lab/arms")
    a = ap.parse_args()
    rounds = ROOT / "runs" / a.round
    if rounds.exists():
        raise SystemExit(f"REFUSE: {rounds} exists")
    arms = [x.strip() for x in a.arms.split(",") if x.strip()]
    seeds = [x.strip() for x in a.seeds.split(",") if x.strip()]
    tasks = [x.strip() for x in a.tasks.split(",") if x.strip()]
    manifest = []
    for arm in arms:
        arm_dir = ROOT / a.arm_root / arm
        if not arm_dir.exists():
            raise SystemExit(f"missing arm: {arm_dir}")
        for task in tasks:
            for seed in seeds:
                dest = rounds / arm / task / seed
                work = dest / "work"
                work.mkdir(parents=True)
                copy_fixture(ROOT / "lab" / "fixtures" / task / seed, work)
                for p in arm_dir.rglob("*"):
                    if p.is_file():
                        rel = p.relative_to(arm_dir)
                        (work / rel).parent.mkdir(parents=True, exist_ok=True)
                        shutil.copy2(p, work / rel)
                (work / "BRIEF.md").write_text(BRIEF[task], encoding="utf-8")
                manifest.append({"arm": arm, "task": task, "seed": seed,
                                 "work": str(work.resolve()), "fixture": f"lab/fixtures/{task}/{seed}"})
    (rounds / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    lines = ["return runs.all(["]
    for m in manifest:
        key = f"{a.round}-{m['arm']}-{m['task']}-{m['seed']}"
        task = "Read BRIEF.md in the current directory and execute it. Write report.json. Do not ask; put unknowns in unverified."
        lines.append(f"  {{ key: {json.dumps(key)}, agent: \"worker\", task: {json.dumps(task)}, cwd: {json.dumps(m['work'])} }},")
    lines.append("]);")
    (rounds / "workflow.js").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"prepared {len(manifest)} runs -> {rounds}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
