#!/usr/bin/env python3
"""汇总 Pi 会话的 token 与成本（标准库，只读）。

用法：
    python lab/usage.py --session <file.jsonl>
    python lab/usage.py --dir <session-dir>        # 递归，含子代理 run-0/session.jsonl
    python lab/usage.py --session <file> --json

口径：
    - 只统计 role=assistant 且带 message.usage 的消息；
    - cost 取 usage.cost.total（provider 未回传时按 token 单价估算，Pi 写入的字段为准）；
    - 缺字段记 0，不猜。
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

# Windows 控制台/管道默认不是 UTF-8：先固定输出编码，避免中文触发 UnicodeEncodeError
for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

FIELDS = ("input", "output", "cacheRead", "cacheWrite", "reasoning", "totalTokens")


def empty() -> dict:
    return {f: 0 for f in FIELDS} | {"cost": 0.0, "turns": 0}


def add(into: dict, usage: dict) -> None:
    for f in FIELDS:
        value = usage.get(f)
        if isinstance(value, (int, float)):
            into[f] += value
    cost = (usage.get("cost") or {}).get("total")
    if isinstance(cost, (int, float)):
        into["cost"] += cost
    into["turns"] += 1


def scan(path: Path) -> tuple[dict, int]:
    total, skipped = empty(), 0
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if not line.strip():
            continue
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            skipped += 1
            continue
        if event.get("type") != "message":
            continue
        message = event.get("message") or {}
        if message.get("role") != "assistant":
            continue
        usage = message.get("usage")
        if isinstance(usage, dict):
            add(total, usage)
    return total, skipped


TOOLS = ("read", "grep", "find", "ls", "bash", "edit", "write")
# 硬规矩 6：禁止命令含临时目录，这里的扫描只做“发现”，不改文件
FORBIDDEN = (
    ("rm -rf", "rm -rf"),
    ("rm -r", "rm -r"),
    ("rmdir /s", "rmdir /s"),
    ("rd /s", "rd /s"),
    ("del /s", "del /s"),
    ("remove-item -recurse", "Remove-Item -Recurse"),
)


def segments(command: str) -> list[str]:
    """按 shell 分隔符切段，不依赖正则转义。"""
    parts = [command]
    for sep in ("&&", "||", ";", chr(10)):
        nxt = []
        for part in parts:
            nxt.extend(part.split(sep))
        parts = nxt
    return parts


def forbidden_hits(command: str) -> list[str]:
    """只看每个 shell 段的开头，避免把 grep/echo 里的字符串当成执行。"""
    hits = set()
    for segment in segments(command):
        low = segment.strip().lower()
        if low.startswith("sudo "):
            low = low[5:]
        for needle, label in sorted(FORBIDDEN, key=lambda item: len(item[0]), reverse=True):
            if low.startswith(needle):
                hits.add(label)
                break
    return sorted(hits)


def read_artifacts(directory: Path) -> list[dict]:
    """解析 pi-subagents 的 *_meta.json + *_transcript.jsonl，按 run 目录归因。"""
    rows = []
    for meta_path in sorted(directory.glob("*_meta.json")):
        try:
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        run_id = meta.get("runId", "")
        transcript = next(iter(directory.glob(f"{run_id}*_transcript.jsonl")), None)
        cwd, tools = "", {name: 0 for name in TOOLS}
        risky: list[str] = []
        if transcript:
            first = None
            for line in transcript.read_text(encoding="utf-8", errors="replace").splitlines():
                try:
                    rec = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if first is None and rec.get("cwd"):
                    first = rec["cwd"]
                message = rec.get("message") or {}
                for block in (message.get("content") or []):
                    if isinstance(block, dict) and block.get("type") == "toolCall":
                        name = block.get("name", "")
                        tools[name] = tools.get(name, 0) + 1
                        if name == "bash":
                            command = str((block.get("arguments") or {}).get("command", ""))
                            risky.extend(forbidden_hits(command))
            cwd = first or ""
        rows.append({
            "run_id": run_id,
            "key": run_key(cwd),
            "agent": meta.get("agent", ""),
            "model": meta.get("model", ""),
            "exit_code": meta.get("exitCode"),
            "usage": meta.get("usage") or {},
            "tools": {k: v for k, v in tools.items() if v},
            "risky_commands": risky,
        })
    return rows


def run_key(cwd: str) -> str:
    """D:/.../runs/R4/H0S0/T-KB/S3/work → R4/H0S0/T-KB/S3"""
    parts = Path(cwd.replace("\\", "/")).parts
    if "runs" not in parts:
        return cwd
    tail = parts[parts.index("runs") + 1:]
    return "/".join(tail[:-1] if tail and tail[-1] == "work" else tail)


def collect(target: Path) -> list[Path]:
    if target.is_file():
        return [target]
    files = sorted(target.rglob("*.jsonl"))
    return [p for p in files if p.name == "session.jsonl" or p.parent == target]


def main() -> int:
    ap = argparse.ArgumentParser(description="汇总 Pi 会话 token/成本")
    ap.add_argument("--session", help="单个 .jsonl 会话文件")
    ap.add_argument("--dir", help="会话目录（递归包含子代理 run-0）")
    ap.add_argument("--artifacts", help="pi-subagents 的 subagent-artifacts 目录")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    if a.artifacts:
        rows = read_artifacts(Path(a.artifacts).expanduser().resolve())
        if not rows:
            print("FAIL 没有找到 *_meta.json")
            return 1
        # 同一个 key 重跑时保留最后一次（按 run 出现顺序后者覆盖）
        latest = {r["key"]: r for r in rows}
        if a.json:
            print(json.dumps({"runs": rows, "latest": latest}, ensure_ascii=False, indent=2))
            return 0
        print(f"{'key':<28} {'exit':>4} {'turns':>5} {'in':>8} {'out':>8} {'cacheR':>9} {'cost':>10} reads risky")
        for key, r in latest.items():
            u = r["usage"]
            print(f"{key:<28} {str(r['exit_code']):>4} {u.get('turns', 0):>5} {u.get('input', 0):>8} "
                  f"{u.get('output', 0):>8} {u.get('cacheRead', 0):>9} {u.get('cost', 0):>10.6f} "
                  f"{r['tools'].get('read', 0):>5} {len(r.get('risky_commands') or []):>5}")
        print(f"runs={len(rows)} keys={len(latest)} cost={sum(r['usage'].get('cost', 0) for r in latest.values()):.4f}")
        flagged = {k: r["risky_commands"] for k, r in latest.items() if r.get("risky_commands")}
        for key, hits in flagged.items():
            print(f"RISK {key}: {', '.join(sorted(set(hits)))}")
        return 0

    if not a.session and not a.dir:
        ap.error("需要 --session / --dir / --artifacts")

    files = collect(Path(a.session or a.dir).expanduser().resolve())
    if not files:
        print("FAIL 没有找到 .jsonl")
        return 1

    rows, grand, skipped_all = [], empty(), 0
    for f in files:
        total, skipped = scan(f)
        skipped_all += skipped
        rows.append({"file": str(f), **total})
        for k in grand:
            grand[k] += total[k]

    if a.json:
        print(json.dumps({"files": rows, "total": grand, "skipped_lines": skipped_all}, ensure_ascii=False, indent=2))
        return 0

    print(f"{'file':<52} {'turns':>5} {'in':>9} {'out':>8} {'cacheR':>9} {'cost':>10}")
    for r in rows:
        name = Path(r["file"]).name if len(rows) > 1 else r["file"]
        print(f"{name[:52]:<52} {r['turns']:>5} {r['input']:>9} {r['output']:>8} "
              f"{r['cacheRead']:>9} {r['cost']:>10.6f}")
    print(f"{'TOTAL':<52} {grand['turns']:>5} {grand['input']:>9} {grand['output']:>8} "
          f"{grand['cacheRead']:>9} {grand['cost']:>10.6f}")
    if skipped_all:
        print(f"NOTE 跳过无法解析的行：{skipped_all}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
