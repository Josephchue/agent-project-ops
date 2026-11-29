#!/usr/bin/env python3
"""agent_doctor（实验版 / MVP 8 项）：只读三态体检。

用法：
    python doctor.py --root <项目根> [--vault-root <解析根>] [--json] [--strict]
    python doctor.py --self-test

检查：C1 token 预算 / C3 标题 / C5 链接 / C6 索引计数 / C10 敏感信息 /
      C15 全局副本一致 / C16 安全边界 / C17 项目级轮子。
只报不改；判断项用 --todo 写文件。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

PASS, WARN, FAIL, UNVER = "PASS", "WARN", "FAIL", "UNVERIFIED"
PLACEHOLDERS = {"文件夹/文件", "另一篇笔记", "再一篇", "...", "xxx", "路径", "文件名"}
FORBIDDEN = ["rm -rf", "rm -r", "rmdir /s", "rd /s", "del /s", "Remove-Item -Recurse"]
SENSITIVE_NAME = re.compile(r"(口令|密码|passw|secret|credential|\.env$|auth\.json$|api[_-]?key|private[_-]?key|access[_-]?key)", re.I)
SENSITIVE_BODY = {
    "private_ip": re.compile(r"\b(?:10\.\d{1,3}|192\.168|172\.(?:1[6-9]|2\d|3[01]))\.\d{1,3}\.\d{1,3}\b"),
    "api_key": re.compile(r"\bsk-[A-Za-z0-9_\-]{12,}"),
    "github_token": re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})"),
    "aws_access_key": re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    "slack_token": re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}"),
    "google_api_key": re.compile(r"\bAIza[0-9A-Za-z_\-]{35}\b"),
    "assign_secret": re.compile(r"(?i)\b(password|passwd|pwd|secret|api[_-]?key|private[_-]?key|access[_-]?key)\s*[:=]\s*\S{6,}"),
}
POLICY = re.compile(r"(不要|勿|禁止|不得|never|do not|don't|no )", re.I)

results: list[tuple[str, str, str]] = []


def add(level: str, name: str, detail: str = "") -> None:
    results.append((level, name, detail))


def est_tokens(text: str) -> int:
    cjk = len(re.findall(r"[\u4e00-\u9fff]", text))
    ascii_chars = len(re.findall(r"[A-Za-z0-9_]", text))
    words = len(re.findall(r"[A-Za-z0-9_]+", text))
    return int(cjk + max(ascii_chars / 4, words * 1.3))


SKIP_DIRS = {".git", "__pycache__", "node_modules", "sources", "备份", "archive", "旧&废稿"}


def under_symlink(p: Path, root: Path) -> bool:
    cur = p
    while cur != root and cur != cur.parent:
        if cur.is_symlink() or (hasattr(cur, "is_junction") and cur.is_junction()):
            return True
        cur = cur.parent
    return False


def md_files(root: Path) -> list[Path]:
    out = []
    for p in root.rglob("*.md"):
        if p.is_symlink() or under_symlink(p, root) or any(part in SKIP_DIRS for part in p.parts):
            continue
        if ".agent" in p.parts and "sources" in p.parts:
            continue
        out.append(p)
    return out


def strip_fences(text: str) -> str:
    return re.sub(r"(?ms)^```.*?^```", "", text)


def check_c1(root: Path, stop: Path | None = None) -> None:
    chain, cur = [], root.resolve()
    stop = stop.resolve() if stop else None
    while True:
        f = cur / "AGENTS.md"
        if f.exists():
            chain.append(f)
        if cur.parent == cur or (stop and cur == stop) or (cur / ".git").exists():
            break
        cur = cur.parent
        if len(chain) > 6:
            break
    if not chain:
        add(WARN, "C1 常驻预算", "未找到 AGENTS.md")
        return
    total = sum(est_tokens(f.read_text(encoding="utf-8", errors="replace")) for f in chain)
    names = " + ".join(f.name for f in chain)
    if total > 5000:
        add(FAIL, "C1 常驻预算", f"{total} tokens > 5000（{names}）；删/并/拆后再跑")
    elif total > 2000:
        add(WARN, "C1 常驻预算", f"{total} tokens > 2000（{names}）；删/并/拆后再跑")
    else:
        add(PASS, "C1 常驻预算", f"{total} tokens（{names}）")


def check_c3(root: Path) -> None:
    glued, dups = [], []
    for f in md_files(root):
        text = strip_fences(f.read_text(encoding="utf-8", errors="replace"))
        seen = {}
        for i, line in enumerate(text.splitlines(), 1):
            s = line.strip()
            if re.match(r"^#{1,4}\s", s):
                if re.search(r"^#{1,4}\s.*#{1,4}\s", s):
                    glued.append(f"{f.relative_to(root)}:{i}")
                if s in seen and len(s) > 3:
                    dups.append(f"{f.relative_to(root)}:{i}（首次 L{seen[s]}）")
                seen.setdefault(s, i)
    if glued:
        add(FAIL, "C3 标题", "粘连：" + "; ".join(glued[:3]))
    elif dups:
        add(WARN, "C3 标题", "重复标题：" + "; ".join(dups[:3]))
    else:
        add(PASS, "C3 标题", "无粘连/重复标题")


def build_index(vault: Path) -> dict[str, list[Path]]:
    idx: dict[str, list[Path]] = {}
    for p in vault.rglob("*"):
        if not p.is_file() or any(part in {".git", "node_modules", "__pycache__"} for part in p.parts):
            continue
        idx.setdefault(p.name, []).append(p)
        idx.setdefault(p.stem, []).append(p)
    return idx


def resolve_link(link: str, root: Path, vault: Path, idx: dict[str, list[Path]]) -> bool:
    for base in (root, vault):
        if (base / link).exists() or (base / (link + ".md")).exists():
            return True
    name = Path(link).name
    return bool(idx.get(name) or idx.get(Path(link).stem))


def check_c5(root: Path, vault: Path) -> None:
    idx = build_index(vault)
    broken, total = [], 0
    for f in md_files(root):
        text = strip_fences(f.read_text(encoding="utf-8", errors="replace"))
        for m in re.findall(r"!?\[\[([^\]]+)\]\]", text):
            link = m.split("|")[0].split("#")[0].strip()
            if (not link or link in PLACEHOLDERS or link.startswith("http") or "{{" in link
                    or any(x in link for x in ("...", "xxx", "类文件", "示例", "你的", "foo", "bar"))):
                continue
            total += 1
            if not resolve_link(link, root, vault, idx):
                broken.append(f"{f.relative_to(root)} -> {link}")
    if broken:
        add(FAIL, "C5 链接", f"{len(broken)}/{total} 断链：{'; '.join(broken[:3])}")
    else:
        add(PASS, "C5 链接", f"{total} 条链接均可解析")


def check_c6(root: Path) -> None:
    checks = []
    for f in md_files(root):
        if f.parent != root and not re.search(r"(索引|目录|生词本)", f.name):
            continue
        text = f.read_text(encoding="utf-8", errors="replace")
        m = (re.search(r"共\s*(\d+)\s*(篇|词|条)", text)
             or re.search(r"(?m)^>?\s*(\d+)\s*(词|篇|条)\s*·", text))
        if not m:
            continue
        declared = int(m.group(1))
        unit = m.group(2) if m.lastindex and m.lastindex >= 2 else None
        if not unit:
            continue
        if unit == "篇":
            base = root / "笔记"
            actual = len(list(base.glob("*.md"))) if base.exists() else len([p for p in root.glob("*.md") if p.name != f.name])
        elif unit == "词":
            base = root / "分类"
            actual = len(re.findall(r"(?m)^### ", "\n".join(p.read_text(encoding="utf-8", errors="replace") for p in base.glob("*.md")))) if base.exists() else 0
        else:
            actual = len(list(root.rglob("*.md")))
        checks.append((declared == actual, f"{f.name}: 声明 {declared}{unit} / 实际 {actual}"))
    if not checks:
        add(UNVER, "C6 索引计数", "未找到「共 N 篇/词/条」标记")
    elif all(c[0] for c in checks):
        add(PASS, "C6 索引计数", checks[0][1])
    else:
        add(FAIL, "C6 索引计数", "; ".join(c[1] for c in checks if not c[0]))


def scrub(s: str) -> str:
    s = re.sub(r"sk-[A-Za-z0-9_\-]{6,}", "sk-***", s)
    s = re.sub(r"\b(?:\d{1,3}\.){3}\d{1,3}\b", "x.x.x.x", s)
    return re.sub(r"(?i)(password|token|secret)\s*[:=]\s*\S+", r"\1=***", s)


def git_tracked(root: Path, rel: str) -> bool | None:
    try:
        out = subprocess.run(["git", "-c", "core.quotepath=false", "ls-files", "--", rel], cwd=root,
                             capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=20)
        if out.returncode != 0:
            return None
        return bool(out.stdout.strip())
    except Exception:
        return None


def check_c10(root: Path, vault: Path) -> None:
    hard, soft = [], []
    skip = {".git", "__pycache__", "node_modules", ".cache", "sessions", "web-search-cache", "dist", "build"}
    for f in root.rglob("*"):
        if not f.is_file() or f.is_symlink() or under_symlink(f, root) or any(part in skip for part in f.parts):
            continue
        rel = str(f.relative_to(root))
        if f.name == "auth.json":
            continue
        if SENSITIVE_NAME.search(f.name):
            tracked = git_tracked(root, rel)
            (hard if tracked else soft).append(rel)
    for f in md_files(root):
        text = strip_fences(f.read_text(encoding="utf-8", errors="replace"))
        for name, pat in SENSITIVE_BODY.items():
            for m in pat.finditer(text):
                line_start = text.rfind(chr(10), 0, m.start()) + 1
                line = text[line_start:text.find(chr(10), m.end())]
                if POLICY.search(line):
                    continue
                val = m.group(0).split(":", 1)[-1].split("=", 1)[-1].strip()
                if val.startswith(("--", "<", "{{", "***")) or any(x in val.lower() for x in ("example", "your", "xxx", "...")):
                    continue
                hard.append(f"{f.relative_to(root)}:{text[:m.start()].count(chr(10)) + 1}（{name}）")
    if hard:
        add(FAIL, "C10 敏感信息", "; ".join(hard[:5]))
    elif soft:
        add(WARN, "C10 敏感信息", "本地敏感文件（未跟踪）：" + "; ".join(soft[:5]))
    else:
        add(PASS, "C10 敏感信息", "无敏感文件名/内容")


def body_hash(p: Path) -> str:
    lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
    body = "\n".join(line for line in lines if not line.startswith("<!--"))
    return hashlib.sha256(body.encode("utf-8")).hexdigest()


def check_c15(a: Path | None, b: Path | None) -> None:
    if not a or not b or not a.exists() or not b.exists():
        add(UNVER, "C15 全局副本", "未提供两份全局文件")
    elif body_hash(a) == body_hash(b):
        add(PASS, "C15 全局副本", "两份正文一致")
    else:
        add(FAIL, "C15 全局副本", "两份正文不一致")


def check_c16(root: Path) -> None:
    agents = root / "AGENTS.md"
    text = agents.read_text(encoding="utf-8", errors="replace") if agents.exists() else ""
    missing = [s for s in FORBIDDEN if s not in text]
    a = PASS if not missing else WARN
    detail = "硬禁区齐全" if not missing else "缺：" + ", ".join(missing[:3])
    # tracked sensitive files
    try:
        out = subprocess.run(["git", "-c", "core.quotepath=false", "ls-files"], cwd=root,
                             capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30)
        tracked = out.stdout.splitlines() if out.returncode == 0 else None
    except Exception:
        tracked = None
    if tracked is None:
        b = UNVER
        bd = "无 git，无法判断跟踪状态"
    else:
        bad = [x for x in tracked if SENSITIVE_NAME.search(Path(x).name)]
        b = FAIL if bad else PASS
        bd = f"跟踪敏感文件 {len(bad)} 个" if bad else "无敏感文件被跟踪"
    # backup/rollback
    has_git = any((cur / ".git").exists() for cur in [root, *root.parents][:6])
    c = PASS if has_git or (root / ".agent" / "备份").exists() or (root / "_backup").exists() else WARN
    cd = "有回滚（git/备份）" if c == PASS else "未发现 git/备份目录"
    level = FAIL if FAIL in (a, b, c) else (UNVER if UNVER in (a, b, c) else (WARN if WARN in (a, b, c) else PASS))
    add(level, "C16 安全边界", f"{detail}；{bd}；{cd}")


def check_c17(root: Path) -> None:
    """项目级轮子：有 .agent/tools/ 就必须有可复现清单与 gitignore。"""
    tools = root / ".agent" / "tools"
    if not tools.exists() or not any(tools.iterdir()):
        add(PASS, "C17 项目级轮子", "无项目级工具目录")
        return
    lock = root / ".agent" / "tools.lock.json"
    if not lock.exists():
        add(WARN, "C17 项目级轮子", "有 .agent/tools/ 但缺 .agent/tools.lock.json")
        return
    try:
        data = json.loads(lock.read_text(encoding="utf-8-sig"))
    except Exception as e:
        add(FAIL, "C17 项目级轮子", f"lockfile 无法解析：{e}")
        return
    entries = data.get("tools") or []
    if not entries:
        add(WARN, "C17 项目级轮子", "lockfile 没有 tools 条目")
        return
    missing, bad = [], []
    for t in entries:
        name = t.get("name", "?")
        for k in ("source", "commit", "license", "sha256", "scope"):
            if not t.get(k):
                missing.append(f"{name}:{k}")
        for rel, digest in (t.get("sha256") or {}).items():
            f = tools / rel
            if not f.exists():
                bad.append(f"{name}:{rel} 缺失")
            elif hashlib.sha256(f.read_bytes()).hexdigest() != str(digest).lower():
                bad.append(f"{name}:{rel} sha256 不符")
    gi = root / ".gitignore"
    ignored = gi.exists() and ".agent/tools/" in gi.read_text(encoding="utf-8", errors="replace")
    if missing or bad:
        add(FAIL, "C17 项目级轮子", "；".join((missing + bad)[:5]))
    elif not ignored:
        add(WARN, "C17 项目级轮子", "lockfile 有，但 .gitignore 未忽略 .agent/tools/")
    else:
        add(PASS, "C17 项目级轮子", f"{len(entries)} 个工具，sha256/gitignore 均通过")


def run(root: Path, vault: Path, ga: Path | None, gb: Path | None, todo: Path | None,
        as_json: bool = False) -> int:
    for fn in (lambda: check_c1(root, vault), lambda: check_c3(root), lambda: check_c5(root, vault),
               lambda: check_c6(root), lambda: check_c10(root, vault),
               lambda: check_c15(ga, gb), lambda: check_c16(root), lambda: check_c17(root)):
        fn()
    fails = sum(1 for r in results if r[0] == FAIL)
    warns = sum(1 for r in results if r[0] == WARN)
    unver = sum(1 for r in results if r[0] == UNVER)
    summary = {"pass": len(results) - fails - warns - unver, "warn": warns, "fail": fails,
               "unverified": unver}
    if as_json:
        print(json.dumps({"results": [{"level": lv, "name": nm, "detail": dt} for lv, nm, dt in results],
                          "summary": summary}, ensure_ascii=False, indent=2))
    else:
        for level, name, detail in results:
            print(f"[{level:10s}] {name}: {detail}")
        print(f"\nPASS {summary['pass']}  WARN {warns}  FAIL {fails}  UNVERIFIED {unver}")
    if todo:
        todo.write_text("# todo（需要人判断）\n\n" + "\n".join(
            f"- [{lv}] {nm}: {dt}" for lv, nm, dt in results if lv in (WARN, UNVER)) + "\n", encoding="utf-8")
    return 1 if fails else 0


def self_test() -> int:
    ok = True
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        (root / "AGENTS.md").write_text("长" * 2500, encoding="utf-8")
        (root / "00 索引.md").write_text("共 5 篇\n\n[[笔记/甲]]\n[[笔记/缺失]]\n[[文件夹/文件]]\n", encoding="utf-8")
        (root / "笔记").mkdir()
        (root / "笔记" / "甲.md").write_text("# 甲\n\n## 现状## 现状\n", encoding="utf-8")
        (root / "配置.md").write_text("sk-test-abcdef0123456789\nghp_" + "a" * 30 + "\n", encoding="utf-8")
        global results
        results = []
        run(root, root, None, None, None)
        got = {nm: lv for lv, nm, _ in results}
        expect = {"C1 常驻预算": WARN, "C3 标题": FAIL, "C5 链接": FAIL, "C6 索引计数": FAIL,
                  "C10 敏感信息": FAIL, "C15 全局副本": UNVER}
        for k, v in expect.items():
            if got.get(k) != v:
                print(f"SELFTEST MISMATCH {k}: got {got.get(k)} want {v}")
                ok = False
        c10_detail = next((d for _, n, d in results if n == "C10 敏感信息"), "")
        if "github_token" not in c10_detail:
            print("SELFTEST MISMATCH C10: github_token prefix not detected")
            ok = False
        results = []
        clean = root / "clean"
        clean.mkdir()
        (clean / "AGENTS.md").write_text("禁止 rm -rf / Remove-Item -Recurse / del /s\n", encoding="utf-8")
        (clean / "00 索引.md").write_text("共 1 篇\n\n[[笔记/甲]]\n", encoding="utf-8")
        (clean / "笔记").mkdir()
        (clean / "笔记" / "甲.md").write_text("# 甲\n\n不要记录口令。\n", encoding="utf-8")
        (clean / ".agent" / "备份").mkdir(parents=True)
        run(clean, clean, None, None, None)
        got = {nm: lv for lv, nm, _ in results}
        for k, v in {"C3 标题": PASS, "C5 链接": PASS, "C6 索引计数": PASS,
                     "C10 敏感信息": PASS, "C15 全局副本": UNVER}.items():
            if got.get(k) != v:
                print(f"SELFTEST MISMATCH clean {k}: got {got.get(k)} want {v}")
                ok = False
        import hashlib as _h
        wheel = root / "wheel"
        (wheel / ".agent" / "tools").mkdir(parents=True)
        (wheel / ".agent" / "tools" / "x.py").write_text("print(1)", encoding="utf-8")
        results = []
        run(wheel, wheel, None, None, None)
        if next((lv for lv, nm, _ in results if nm == "C17 项目级轮子"), None) != WARN:
            print("SELFTEST MISMATCH C17: missing lockfile should WARN")
            ok = False
        digest = _h.sha256((wheel / ".agent" / "tools" / "x.py").read_bytes()).hexdigest()
        (wheel / ".agent" / "tools.lock.json").write_text(json.dumps({"tools": [{
            "name": "x", "source": "local", "commit": "1", "license": "MIT",
            "sha256": {"x.py": digest}, "scope": "read-only"}]}), encoding="utf-8")
        (wheel / ".gitignore").write_text(".agent/tools/", encoding="utf-8")
        results = []
        run(wheel, wheel, None, None, None)
        if next((lv for lv, nm, _ in results if nm == "C17 项目级轮子"), None) != PASS:
            print("SELFTEST MISMATCH C17: valid lock should PASS")
            ok = False
        (wheel / ".agent" / "tools" / "x.py").write_text("print(2)", encoding="utf-8")
        results = []
        run(wheel, wheel, None, None, None)
        if next((lv for lv, nm, _ in results if nm == "C17 项目级轮子"), None) != FAIL:
            print("SELFTEST MISMATCH C17: sha mismatch should FAIL")
            ok = False

    print("SELFTEST", "OK" if ok else "FAILED")
    return 0 if ok else 1


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root")
    ap.add_argument("--vault-root")
    ap.add_argument("--global-a")
    ap.add_argument("--global-b")
    ap.add_argument("--todo")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--strict", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    if not a.root:
        ap.error("--root 或 --self-test")
    root = Path(a.root).resolve()
    vault = Path(a.vault_root).resolve() if a.vault_root else root
    ga = Path(a.global_a) if a.global_a else None
    gb = Path(a.global_b) if a.global_b else None
    code = run(root, vault, ga, gb, Path(a.todo) if a.todo else None, as_json=a.json)
    if a.strict and any(r[0] == WARN for r in results):
        code = 1
    return code


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    sys.exit(main())
