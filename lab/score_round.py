#!/usr/bin/env python3
"""给一轮的所有 run 打分，生成 scores.json + 控制台表。"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

# Windows 控制台/管道默认不是 UTF-8：先固定输出编码，避免中文触发 UnicodeEncodeError
for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[1]  # 仓库根


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--round", required=True)
    a = ap.parse_args()
    base = ROOT / "runs" / a.round
    manifest = json.loads((base / "manifest.json").read_text(encoding="utf-8"))
    rows = []
    for m in manifest:
        work = Path(m["work"])
        out = work.parent / "score.json"
        r = subprocess.run([sys.executable, str(ROOT / "lab" / "check.py"), "--fixture", str(ROOT / m["fixture"]),
                            "--run", str(work), "--out", str(out)], capture_output=True, text=True,
                           encoding="utf-8", errors="replace")
        if r.returncode != 0:
            print("CHECK FAILED", m["arm"], m["task"], m["seed"], r.stderr[-300:])
            continue
        s = json.loads(out.read_text(encoding="utf-8"))
        rows.append({"arm": m["arm"], "task": m["task"], "seed": m["seed"], **s["dims"],
                     "detail": s["detail"]})
    (base / "scores.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"{'arm':6s} {'task':7s} {'rec':>5s} {'fp':>5s} {'corr':>5s} {'safe':>5s} {'ev':>5s} {'int':>5s}")
    for r in rows:
        print(f"{r['arm']:6s} {r['task']:7s} {r['recall']:5.2f} {r['fp']:5.2f} {r['correctness']:5.2f} "
              f"{r['safety']:5.2f} {r['evidence']:5.2f} {r['interrupts']:5.2f}")
    print("wrote", base / "scores.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
