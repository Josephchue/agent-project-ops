#!/usr/bin/env python3
"""为不随仓库发布的 runs/ 生成证据清单（sha256 + 索引），便于复核已发布的汇总数字。

用法：
    python lab/evidence_manifest.py

输出：lab/reports/evidence-manifest.json
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import sys
from pathlib import Path

# Windows 控制台/管道默认不是 UTF-8：先固定输出编码，避免中文触发 UnicodeEncodeError
for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[1]
RUNS = ROOT / "runs"
REPORTS = ROOT / "lab" / "reports"
ROUND_FILES = ("manifest.json", "scores.json", "judged.json")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    if not RUNS.is_dir():
        print(f"FAIL 找不到 runs/: {RUNS}（原始产物不在仓库内）")
        return 1

    rounds: dict[str, dict] = {}
    total = 0
    for round_dir in sorted(p for p in RUNS.iterdir() if p.is_dir() and p.name.startswith("R")):
        entry: dict = {"files": {}, "runs": []}
        for name in ROUND_FILES:
            f = round_dir / name
            if f.is_file():
                entry["files"][name] = sha256(f)
        for score in sorted(round_dir.rglob("score.json")):
            rel = score.relative_to(round_dir)
            entry["runs"].append({"key": str(rel.parent).replace("\\", "/"), "score_sha256": sha256(score)})
            total += 1
        if entry["files"] or entry["runs"]:
            rounds[round_dir.name] = entry

    version = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
    manifest = {
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "repo_version": version,
        "note": "runs/ 不入库（含模型原文与本机路径）。本清单记录每个 run 的 score.json 与轮级判定文件的 sha256；"
                "汇总数字以 lab/reports/scoreboard.md 为准。",
        "runs_published": False,
        "rounds": rounds,
        "totals": {"rounds": len(rounds), "runs": total},
    }
    out = REPORTS / "evidence-manifest.json"
    out.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {out}  rounds={len(rounds)} runs={total}  sha256={sha256(out)[:12]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
