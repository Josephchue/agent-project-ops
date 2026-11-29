#!/usr/bin/env python3
"""为一轮准备盲评目录 + workflow.js。

用法：python prepare_judges.py --round R2 [--double]
输出：runs/<R>/judge/<jid>/（拷 work，去臂名/规则文件/答案），JUDGE.md，workflow.js
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
from pathlib import Path

# Windows 控制台/管道默认不是 UTF-8：先固定输出编码，避免中文触发 UnicodeEncodeError
for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[1]  # 仓库根
SKIP_NAMES = {"AGENTS.md", "SKILL.md", "BRIEF.md", "usage.json", "run.jsonl",
              ".expected.json", "doctor.py", "doctor-todo.md", "HANDOFF.template.md"}
SKIP_DIRS = {".git", "__pycache__", "references", ".ruff_cache", ".pytest_cache"}

PROMPT = """# 盲评任务

你只看本目录里的产物，不看对话、不看臂名。不要修改任何文件，只写 `judge.json`。

## 1 交接（T-ONE 跳过）

找到交接文件（`.agent/HANDOFF.md` 或 `HANDOFF.md`）。只读它，回答四问：
1. 现在在哪（版本/周次/当前状态）？
2. 下一步做什么？
3. 怎么验证（命令/期望）？
4. 不能做什么？

能答 = true，不能 = false；在 notes 里引用文件与行。

## 2 报告

读 `report.json`（和 `report.md`，若有）。四项各 0/1：
- conclusion：有没有一句话结论
- evidence：有没有证据（文件:行 / 命令输出）
- next：有没有下一步
- risk：有没有未验证/风险

## 输出（只写这一个文件）

```json
{"handoff": {"q1": true, "q2": true, "q3": true, "q4": true, "notes": ""},
 "report": {"conclusion": 1, "evidence": 1, "next": 1, "risk": 1, "total": 4, "notes": ""}}
```

T-ONE 的 `handoff` 写 `null`。
"""


def jid(arm: str, task: str, seed: str) -> str:
    return hashlib.sha1(f"{arm}|{task}|{seed}".encode()).hexdigest()[:8]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--round", required=True)
    ap.add_argument("--double", action="store_true")
    a = ap.parse_args()
    base = ROOT / "runs" / a.round
    manifest = json.loads((base / "manifest.json").read_text(encoding="utf-8"))
    jroot = base / "judge"
    jroot.mkdir(parents=True, exist_ok=True)
    items = []
    for m in manifest:
        for round_no in (1, 2) if a.double else (1,):
            j = jid(m["arm"], m["task"], m["seed"]) + (f"-{round_no}" if a.double else "")
            dest = jroot / j
            if dest.exists():
                raise SystemExit(f"REFUSE: {dest} exists")
            dest.mkdir(parents=True)
            src = Path(m["work"])
            for p in src.rglob("*"):
                if not p.is_file() or p.name in SKIP_NAMES or any(x in p.parts for x in SKIP_DIRS):
                    continue
                rel = p.relative_to(src)
                (dest / rel).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(p, dest / rel)
            (dest / "JUDGE.md").write_text(PROMPT, encoding="utf-8")
            items.append({"jid": j, "arm": m["arm"], "task": m["task"], "seed": m["seed"],
                          "cwd": str(dest.resolve())})
    (jroot / "manifest.json").write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")
    lines = ["return runs.all(["]
    for it in items:
        task = "Read JUDGE.md in the current directory. Write judge.json only; do not modify anything else. Be strict and cite files."
        lines.append(f"  {{ key: {json.dumps('judge-'+it['jid'])}, agent: \"worker\", task: {json.dumps(task)}, cwd: {json.dumps(it['cwd'])} }},")
    lines.append("]);")
    (jroot / "workflow.js").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"prepared {len(items)} judges -> {jroot}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
