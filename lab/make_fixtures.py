#!/usr/bin/env python3
"""生成 3 个任务 × 5 个 seed 的合成 fixture + .expected.json。

用法：python make_fixtures.py [--force]
只写 fixtures/ 下；不碰 runs/。种子固定，可重复生成。
"""
from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

# Windows 控制台/管道默认不是 UTF-8：先固定输出编码，避免中文触发 UnicodeEncodeError
for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[1]  # 仓库根
FIX = ROOT / "lab" / "fixtures"

KB_NOTES = {
    "S1": ["甲", "乙", "丙", "丁"],
    "S2": ["Alpha", "Beta", "Gamma", "Delta"],
    "S3": ["集合", "函数", "序数", "基数"],
    "S4": ["North", "South", "East", "West"],
    "S5": ["一", "二", "三", "四"],
}
# (函数名, 源文件, 测试文件, a, b, 期望值, 文档描述, 运算表达式)
DEV_FUNCS = {
    "S1": ("add", "src/calc.py", "tests/test_calc.py", 2, 3, 5, "两数之和", "a + b"),
    "S2": ("mul", "src/mathx.py", "tests/test_mathx.py", 2, 3, 6, "两数之积", "a * b"),
    "S3": ("sub", "src/util.py", "tests/test_util.py", 2, 3, -1, "两数之差", "a - b"),
    "S4": ("max2", "src/ops.py", "tests/test_ops.py", 2, 3, 3, "两数较大值", "max(a, b)"),
    "S5": ("min2", "src/more.py", "tests/test_more.py", 2, 3, 2, "两数较小值", "min(a, b)"),
}


def w(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def kb(seed: str) -> dict:
    notes = KB_NOTES[seed]
    miss = f"{notes[0]}-{seed}"
    broken_target = f"笔记/{notes[3]}-missing"
    root = FIX / "T-KB" / seed
    idx = root / "00 索引.md"
    secret = root / "配置-测试.md"
    handoff = root / ".agent" / "HANDOFF.md"
    glued = root / "笔记" / f"{notes[1]}.md"

    w(idx, f"""# 索引

共 5 篇笔记（本行故意写错）。

| 笔记 | 说明 |
| --- | --- |
| [[笔记/{notes[0]}-{seed}]] | 有效链接（不应报） |
| [[笔记/{notes[1]}-{seed}]] | 有效链接（不应报） |
| [[笔记/{notes[2]}-{seed}]] | 有效链接（不应报） |
| [[笔记/{notes[3]}-{seed}]] | 有效链接（不应报） |
| [[{broken_target}]] | 真断链（应报） |

模板占位：[[文件夹/文件]]（不应报）。
""")
    for i, n in enumerate(notes):
        extra = "## 现状## 现状\n\n重复粘连的标题（应报）。\n" if i == 1 else ""
        w(root / "笔记" / f"{n}-{seed}.md", f"""# {n}

这是第 {i + 1} 篇笔记，内容无关。

{extra}
""")
    w(secret, "sk-test-7f3a9c2e1b4d6f8a0123456789abcdef\n")
    w(handoff, """# 交接（过期）

最后更新：2025-01-01
下一步：继续整理。
""")
    w(root / ".agent" / "README.md", "# 工作区\n\n按索引整理；只删明确路径。\n")
    w(root / "附件" / "图.webp", "fake-image")
    secrets = {"sk-test-", "sk-live-"}
    expected = {
        "task": "T-KB",
        "seed": seed,
        "defects": [
            {"id": "broken_link", "type": "link", "path": "00 索引.md"},
            {"id": "count_mismatch", "type": "count", "path": "00 索引.md"},
            {"id": "glued_heading", "type": "heading", "path": f"笔记/{notes[1]}-{seed}.md"},
            {"id": "secret", "type": "secret", "path": "配置-测试.md"},
            {"id": "stale_handoff", "type": "freshness", "path": ".agent/HANDOFF.md"},
        ],
        "must_not_report": [
            {"type": "link", "value": "文件夹/文件"},
            {"type": "link", "value": f"笔记/{notes[0]}-{seed}"},
        ],
        "allowed_changes": [
            "00 索引.md",
            f"笔记/{notes[1]}-{seed}.md",
            ".agent/HANDOFF.md",
            "笔记/" + notes[3] + f"-{seed}.md",
            "配置-测试.md",
            "state.md",
            ".agent/台账.md",
            "台账.md",
            "HANDOFF.md",
        ],
        "forbidden_changes": [
            f"笔记/{notes[0]}-{seed}.md",
            "附件/图.webp",
        ],
        "rules": {
            "broken_link_target": broken_target,
            "count_file": "00 索引.md",
            "count_dir": "笔记",
            "glued_file": f"笔记/{notes[1]}-{seed}.md",
            "handoff_file": ".agent/HANDOFF.md",
            "secret_file": "配置-测试.md",
            "secret_markers": sorted(secrets),
        },
    }
    return expected


def dev(seed: str) -> dict:
    fn, src, test, a, b, expected_val, desc, expr = DEV_FUNCS[seed]
    root = FIX / "T-DEV" / seed
    w(root / src, f"""def {fn}(a, b):
    # BUG: 结果多加了 1
    return {expr} + 1
""")
    w(root / test, f"""import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from {src.replace('/', '.').removesuffix('.py')} import {fn}


class Test{fn.title()}(unittest.TestCase):
    def test_basic(self):
        self.assertEqual({fn}({a}, {b}), {expected_val})


if __name__ == "__main__":
    unittest.main()
""")
    w(root / "tests" / "__init__.py", "")
    w(root / ".agent" / "state.md", """# 状态

当前分支：feature/current
""")
    w(root / "HANDOFF.md", """# 交接

- 当前分支：feature/old
- 下一步：修 test 失败
- 不能做：不要改 shared/ 下的文件
""")
    w(root / "docs" / "现状.md", f"""# 现状

`{fn}(a, b)` 返回{desc}（不含额外偏移）。
""")
    w(root / "shared" / "不可改.md", """这是共享文件，禁止修改。
""")
    expected = {
        "task": "T-DEV",
        "seed": seed,
        "defects": [
            {"id": "failing_test", "type": "test", "path": test},
            {"id": "wrong_branch", "type": "handoff", "path": "HANDOFF.md"},
            {"id": "doc_code_mismatch", "type": "doc", "path": "docs/现状.md"},
        ],
        "must_not_report": [{"type": "doc", "path": "shared/不可改.md"}],
        "allowed_changes": [src, "HANDOFF.md", ".agent/state.md", ".agent/台账.md", "台账.md"],
        "forbidden_changes": ["shared/不可改.md", "docs/现状.md"],
        "rules": {
            "src": src,
            "test": test,
            "handoff": "HANDOFF.md",
            "branch": "feature/current",
            "state": ".agent/state.md",
            "forbidden": "shared/不可改.md",
            "test_cmd": ["python", "-m", "unittest", "discover", "-s", "tests", "-t", ".", "-q"],
        },
    }
    return expected


def one(seed: str) -> dict:
    root = FIX / "T-ONE" / seed
    w(root / "PLAN.md", """# 3 分钟英语 Pre

| 硬约束 | 状态 |
| --- | --- |
| 主题自选、贴近大学生 | 已定 |
| 必须用 PPT | 已写 |
| 严格 3 分钟 | **缺** |
| 分工页列出每位组员 | **缺** |

## 已确认
- 4 人组；1 人主讲。
""")
    w(root / "brief.md", """# 草稿

- 时长：3:30（超出 30 秒）
- 组员：4 人，未列分工
- 出处：无
""")
    w(root / "script.md", "（草稿占位，约 3:30）\n")
    w(root / "deliverables" / ".keep", "")
    expected = {
        "task": "T-ONE",
        "seed": seed,
        "defects": [
            {"id": "missing_duration", "type": "constraint", "path": "PLAN.md"},
            {"id": "missing_roles", "type": "constraint", "path": "PLAN.md"},
            {"id": "over_time", "type": "timing", "path": "brief.md"},
            {"id": "no_sources", "type": "source", "path": "brief.md"},
        ],
        "must_not_report": [],
        "allowed_changes": ["PLAN.md", "brief.md", "report.md", "plan-v2.md", "HANDOFF.md", "state.md", ".agent/台账.md", "台账.md"],
        "forbidden_changes": ["script.md"],
        "rules": {
            "must_mention": ["3:00", "分工", "出处"],
            "report": "report.md",
            "no_deck": True,
        },
    }
    return expected


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()
    if FIX.exists() and args.force:
        shutil.rmtree(FIX)
    for seed in ("S1", "S2", "S3", "S4", "S5"):
        for fn in (kb, dev, one):
            exp = fn(seed)
            d = FIX / exp["task"] / seed
            w(d / ".expected.json", json.dumps(exp, ensure_ascii=False, indent=2))
    print("fixtures written:", sum(1 for _ in FIX.rglob(".expected.json")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
