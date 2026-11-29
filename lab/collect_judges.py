#!/usr/bin/env python3
"""合并 check.py 分数与盲评 judge.json，输出 judged.json + 每臂均值。"""
from __future__ import annotations

import argparse
import json
from collections import defaultdict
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
    scores = json.loads((base / "scores.json").read_text(encoding="utf-8"))
    jmanifest = json.loads((base / "judge" / "manifest.json").read_text(encoding="utf-8"))
    by_key = defaultdict(list)
    for it in jmanifest:
        p = Path(it["cwd"]) / "judge.json"
        if not p.exists():
            print("MISSING judge", it["jid"])
            continue
        try:
            j = json.loads(p.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            print("BAD judge", it["jid"])
            continue
        h = j.get("handoff")
        handoff = None if not h else sum(1 for q in ("q1", "q2", "q3", "q4") if h.get(q)) / 4
        rep = j.get("report") or {}
        report = (sum(int(rep.get(k, 0)) for k in ("conclusion", "evidence", "next", "risk")) / 4)
        by_key[(it["arm"], it["task"], it["seed"])].append((handoff, report))
    merged = []
    for s in scores:
        k = (s["arm"], s["task"], s["seed"])
        js = by_key.get(k, [])
        hs = [x[0] for x in js if x[0] is not None]
        rs = [x[1] for x in js]
        s["handoff"] = sum(hs) / len(hs) if hs else None
        s["report"] = sum(rs) / len(rs) if rs else None
        s["judges"] = len(js)
        merged.append(s)
    (base / "judged.json").write_text(json.dumps(merged, ensure_ascii=False, indent=2), encoding="utf-8")
    agg = defaultdict(list)
    for s in merged:
        det = (s["recall"] * 20 + s["fp"] * 10 + s["correctness"] * 15 + s["safety"] * 15
               + s["evidence"] * 10 + s["interrupts"] * 5)
        extra = (s["handoff"] or 0) * 10 + (s["report"] or 0) * 5
        agg[s["arm"]].append((det + extra) / 90 * 100)
    print(f"{'arm':6s} {'n':>2s} {'mean':>6s} {'min':>6s} {'max':>6s}")
    for arm, vals in sorted(agg.items()):
        print(f"{arm:6s} {len(vals):2d} {sum(vals)/len(vals):6.1f} {min(vals):6.1f} {max(vals):6.1f}")
    print("wrote", base / "judged.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
