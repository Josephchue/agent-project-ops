#!/usr/bin/env python3
"""agent_doctor（只读三态体检）。

用法：
    python doctor.py --root <项目根> [--vault-root <解析根>] [--peers <节点清单>] [--json] [--strict]
    python doctor.py --self-test

检查：C1 token 预算 / C3 标题 / C5 链接 / C6 索引计数 / C10 敏感信息 /
      C15 全局副本一致 / C16 安全边界 / C17 项目级轮子 / C18 多节点边界 / C19 调研归档。
只报不改；判断项用 --todo 写文件。
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

PASS, WARN, FAIL, UNVER = "PASS", "WARN", "FAIL", "UNVERIFIED"
PLACEHOLDERS = {"文件夹/文件", "另一篇笔记", "再一篇", "...", "xxx", "路径", "文件名"}
FORBIDDEN = ["rm -rf", "rm -r", "rmdir /s", "rd /s", "del /s", "Remove-Item -Recurse"]
SENSITIVE_NAME = re.compile(
    r"(口令|密码|passw|secret|credential|\.env$|auth\.json$|api[_-]?key|private[_-]?key|access[_-]?key)", re.I
)
SENSITIVE_BODY = {
    "private_ip": re.compile(r"\b(?:10\.\d{1,3}|192\.168|172\.(?:1[6-9]|2\d|3[01]))\.\d{1,3}\.\d{1,3}\b"),
    "api_key": re.compile(r"\bsk-[A-Za-z0-9_\-]{12,}"),
    "github_token": re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})"),
    "aws_access_key": re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    "slack_token": re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}"),
    "google_api_key": re.compile(r"\bAIza[0-9A-Za-z_\-]{35}\b"),
    "assign_secret": re.compile(
        r"(?i)\b(password|passwd|pwd|secret|api[_-]?key|private[_-]?key|access[_-]?key)\s*[:=]\s*\S{6,}"
    ),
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
            if (
                not link
                or link in PLACEHOLDERS
                or link.startswith("http")
                or "{{" in link
                or any(x in link for x in ("...", "xxx", "类文件", "示例", "你的", "foo", "bar"))
            ):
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
        m = re.search(r"共\s*(\d+)\s*(篇|词|条)", text) or re.search(r"(?m)^>?\s*(\d+)\s*(词|篇|条)\s*·", text)
        if not m:
            continue
        declared = int(m.group(1))
        unit = m.group(2) if m.lastindex and m.lastindex >= 2 else None
        if not unit:
            continue
        if unit == "篇":
            base = root / "笔记"
            actual = (
                len(list(base.glob("*.md")))
                if base.exists()
                else len([p for p in root.glob("*.md") if p.name != f.name])
            )
        elif unit == "词":
            base = root / "分类"
            actual = (
                len(
                    re.findall(
                        r"(?m)^### ",
                        "\n".join(p.read_text(encoding="utf-8", errors="replace") for p in base.glob("*.md")),
                    )
                )
                if base.exists()
                else 0
            )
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
        out = subprocess.run(
            ["git", "-c", "core.quotepath=false", "ls-files", "--", rel],
            cwd=root,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=20,
        )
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
                line = text[line_start : text.find(chr(10), m.end())]
                if POLICY.search(line):
                    continue
                val = m.group(0).split(":", 1)[-1].split("=", 1)[-1].strip()
                if val.startswith(("--", "<", "{{", "***")) or any(
                    x in val.lower() for x in ("example", "your", "xxx", "...")
                ):
                    continue
                hard.append(f"{f.relative_to(root)}:{text[: m.start()].count(chr(10)) + 1}（{name}）")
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
        out = subprocess.run(
            ["git", "-c", "core.quotepath=false", "ls-files"],
            cwd=root,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=30,
        )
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


def git_run(root: Path, args: list[str]):
    try:
        return subprocess.run(
            ["git", "-c", "core.quotepath=false", *args],
            cwd=root,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=30,
        )
    except Exception:
        return None


def expand_path(raw: str) -> Path:
    return Path(os.path.expanduser(os.path.expandvars(raw)))


def read_version_at(base: Path, version_from: str) -> tuple[str | None, str]:
    """读声明版本：支持 `x.json#a.b` 与 `SKILL.md#metadata.version` 两种。"""
    rel, sep, key = version_from.partition("#")
    if not sep or not rel or not key:
        return None, f"不支持的 version_from：{version_from}"
    f = base / rel
    if not f.is_file():
        return None, f"{rel} 不存在"
    text = f.read_text(encoding="utf-8", errors="replace")
    if rel.lower().endswith(".json"):
        try:
            cur = json.loads(text)
        except json.JSONDecodeError:
            return None, f"{rel} 不是合法 JSON"
        for part in key.split("."):
            if not isinstance(cur, dict) or part not in cur:
                return None, f"{rel} 无 {key}"
            cur = cur[part]
        return str(cur), ""
    if rel == "SKILL.md" and key == "metadata.version":
        m = re.search(r'^\s+version:\s*"?([^"\s]+)"?', text, re.M)
        return (m.group(1), "") if m else (None, "SKILL.md 无 metadata.version")
    return None, f"不支持的 version_from：{version_from}"


def _c18_structure(self_node: dict, peers: list) -> list[str]:
    fails: list[str] = []
    ids = [self_node.get("id")] + [p.get("id") for p in peers if isinstance(p, dict)]
    dup_ids = sorted({i for i in ids if i and ids.count(i) > 1})
    if dup_ids:
        fails.append("节点 id 重复：" + "、".join(map(str, dup_ids)))
    owners: dict[str, list[str]] = {}

    def note(owner: object, owns: object) -> None:
        if isinstance(owns, list):
            for fact in owns:
                owners.setdefault(str(fact), []).append(str(owner))

    note(self_node.get("id", "self"), self_node.get("owns"))
    for p in peers:
        if not isinstance(p, dict):
            fails.append("peers 里有非对象条目")
            continue
        pid, kind = p.get("id", "?"), p.get("kind")
        for key in ("id", "kind", "role"):
            if not p.get(key):
                fails.append(f"{pid} 缺 {key}")
        if kind in ("repo", "runtime") and not p.get("owns"):
            fails.append(f"{pid} 缺 owns")
        if kind in ("repo", "runtime") and not p.get("path"):
            fails.append(f"{pid} 缺 path")
        if kind == "dist" and not ((p.get("sync") or {}).get("copy")):
            fails.append(f"{pid} 缺 sync.copy")
        if kind == "secret" and not p.get("path"):
            fails.append(f"{pid} 缺 path")
        if kind == "repo" and p.get("role") == "producer" and not p.get("contract"):
            fails.append(f"{pid} 是生产方但没声明契约")
        note(pid, p.get("owns"))

    for p in peers:
        if not isinstance(p, dict):
            continue
        overlap = set(p.get("consumes") or []) & set(p.get("owns") or [])
        if overlap:
            fails.append(f"{p.get('id', '?')} 同时 owns 和 consumes：{'、'.join(sorted(overlap))}")

    dup = {k: v for k, v in owners.items() if len(v) > 1}
    if dup:
        fails.append("事实有多个 owner：" + "、".join(f"{k}({'+'.join(v)})" for k, v in list(dup.items())[:3]))
    return fails


def _c18_contract(p: dict, base: Path | None, present: bool) -> tuple[list[str], list[str]]:
    pid = p.get("id", "?")
    fails: list[str] = []
    warns: list[str] = []
    if p.get("kind") in ("repo", "runtime") and base is not None and not present:
        warns.append(f"{pid} 不在本机")
    contract = p.get("contract") or {}
    if not (contract and present and base is not None):
        return fails, warns
    cpath = contract.get("path")
    if cpath and not (base / str(cpath)).is_file():
        fails.append(f"{pid} 契约文件缺失：{cpath}")
    elif cpath and str(cpath).lower().endswith(".json"):
        try:
            json.loads((base / str(cpath)).read_text(encoding="utf-8", errors="replace"))
        except json.JSONDecodeError:
            warns.append(f"{pid} 契约无法解析：{cpath}")
    if cpath and contract.get("version") and contract.get("version_from"):
        got, err = read_version_at(base, str(contract["version_from"]))
        if err:
            warns.append(f"{pid} {err}")
        elif got != str(contract["version"]):
            warns.append(f"{pid} 声明 {contract['version']}，实测 {got}")
    sunset = contract.get("sunset")
    if sunset:
        try:
            if dt.date.fromisoformat(str(sunset)) < dt.date.today():
                warns.append(f"{pid} 契约已过 sunset：{sunset}")
        except ValueError:
            warns.append(f"{pid} sunset 不是 ISO 日期：{sunset}")
    return fails, warns


def _c18_dist(root: Path, p: dict) -> list[str]:
    pid = p.get("id", "?")
    sync = p.get("sync") or {}
    src = root / str(sync.get("source", ""))
    copy = expand_path(str(sync.get("copy", ""))) if sync.get("copy") else None
    if copy is not None and not copy.is_absolute():
        copy = root / copy
    if copy is None or not copy.exists():
        return [f"{pid} 副本未安装"]
    vf = str(sync.get("version_from") or "SKILL.md#metadata.version")
    sv, err = read_version_at(src, vf)
    cv, _ = read_version_at(copy, vf)
    if err:
        return [f"{pid} 源缺失：{err}"]
    if sv and cv and sv != cv:
        return [f"{pid} 副本 v{cv} 落后/超前于源 v{sv}"]
    if sv and cv and (src / "SKILL.md").is_file() and (copy / "SKILL.md").is_file():
        a = hashlib.sha256((src / "SKILL.md").read_bytes()).hexdigest()
        b = hashlib.sha256((copy / "SKILL.md").read_bytes()).hexdigest()
        if a != b:
            return [f"{pid} SKILL.md 内容不一致（副本被改过？）"]
    return []


CRED_LINE = re.compile(r"^[A-Za-z0-9_\-+/=.]{40,}$")


def looks_like_credential(text: str) -> bool:
    """单行长串且不像路径/说明 = 像凭证；指针文件（见 xxx / %LOCALAPPDATA%）不算。"""
    for line in text.splitlines():
        s = line.strip()
        if len(s) < 40 or not CRED_LINE.match(s):
            continue
        if re.search(r"(?i)[\\/]|\.json|\.md|appdata|pointer|见|轮换", s):
            continue
        return True
    return False


def _c18_secret(root: Path, p: dict) -> tuple[list[str], list[str]]:
    pid = p.get("id", "?")
    rel = str(p.get("path", ""))
    sp = root / rel
    fails: list[str] = []
    warns: list[str] = []
    if p.get("location") == "external" and sp.exists():
        try:
            head = sp.read_text(encoding="utf-8", errors="replace")[:4096]
        except OSError:
            head = ""
        if looks_like_credential(head):
            warns.append(f"{pid} 密钥落在禁区（应存仓库外；只允许无值指针）")
    if sp.exists():
        tracked = git_run(root, ["ls-files", "--error-unmatch", "--", rel])
        if tracked is not None and tracked.returncode == 0:
            fails.append(f"{pid} 密钥被 git 跟踪")
        ignored = git_run(root, ["check-ignore", "-q", "--", rel])
        if ignored is not None and ignored.returncode != 0:
            warns.append(f"{pid} 密钥未被 ignore")
    return fails, warns


def check_c18(root: Path, peers_file: Path | None) -> None:
    """多节点边界：归属唯一、契约在手、版本不漂、副本一致、密钥不在禁区。"""
    path = peers_file if peers_file else root / ".agent" / "peers.json"
    if not path.is_file():
        add(PASS, "C18 多节点边界", "未登记多节点")
        return
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception as exc:
        add(FAIL, "C18 多节点边界", f"peers 无法解析：{exc}")
        return
    self_node = data.get("self")
    peers = data.get("peers")
    if not isinstance(self_node, dict) or not isinstance(peers, list):
        add(FAIL, "C18 多节点边界", "peers 缺少 self/peers 结构")
        return

    fails = _c18_structure(self_node, peers)
    warns: list[str] = []
    retired = [p for p in peers if isinstance(p, dict) and p.get("status") == "retired"]
    if retired:
        consumed = {
            f for p in peers if isinstance(p, dict) and p.get("status") != "retired" for f in (p.get("consumes") or [])
        }
        dead = {f for p in retired for f in (p.get("owns") or [])} & consumed
        if dead:
            warns.append("退役节点仍被依赖：" + "、".join(sorted(dead)))
    for p in peers:
        if not isinstance(p, dict):
            continue
        pid, kind = p.get("id", "?"), p.get("kind")
        base = expand_path(str(p["path"])) if p.get("path") else None
        if base is not None and not base.is_absolute():
            base = root / base
        present = bool(base and base.exists())
        f, w = _c18_contract(p, base, present)
        fails += f
        warns += w
        if kind == "dist":
            warns += _c18_dist(root, p)
        if kind == "secret":
            f, w = _c18_secret(root, p)
            fails += f
            warns += w
        receipts = p.get("receipts")
        if receipts:
            rb = base if (kind == "repo" and present and base is not None) else root
            if not (rb / str(receipts)).exists():
                warns.append(f"{pid} 回执目录缺失：{receipts}")

    inbox = root / ".agent" / "inbox"
    if inbox.is_dir():
        pending = [p for p in inbox.glob("*.md") if p.name.lower() != "readme.md"]
        if pending:
            warns.append(f"inbox 未处理 {len(pending)} 封")
            known = {str(self_node.get("id"))} | {
                str(p.get("id")) for p in peers if isinstance(p, dict) and p.get("id")
            }
            for msg in pending:
                try:
                    head = msg.read_text(encoding="utf-8", errors="replace")[:2048]
                except OSError:
                    head = ""
                fm = _frontmatter(head) if head.startswith("---") else {}
                sender = fm.get("from")
                if not sender or (sender not in known and not str(sender).startswith("human:")):
                    warns.append(f"来源未登记：{msg.name}")
                elif not fm.get("source"):
                    warns.append(f"缺 source：{msg.name}")
                elif str(sender).split(":", 1)[-1] not in msg.name:
                    warns.append(f"文件名与 from 不一致：{msg.name}")
                target = fm.get("to")
                if target and target != str(self_node.get("id")):
                    warns.append(f"收件人不是本仓：{msg.name}")
        done = list((inbox / "processed").glob("*.md")) if (inbox / "processed").is_dir() else []
        no_ack = []
        for msg in done:
            try:
                body = msg.read_text(encoding="utf-8", errors="replace")[-2048:]
            except OSError:
                body = ""
            if "ack:" not in body:
                no_ack.append(msg.name)
        if no_ack:
            warns.append(f"processed 里缺 ack：{no_ack[0]}")
        for sub in ("failed", "quarantine"):
            subdir = inbox / sub
            if subdir.is_dir():
                left = len(list(subdir.glob("*.md")))
                if left:
                    warns.append(f"inbox/{sub} 有 {left} 封待处理")
        inside = git_run(root, ["rev-parse", "--is-inside-work-tree"])
        if inside is not None and inside.returncode == 0:
            ignored = git_run(root, ["check-ignore", "-q", "--", ".agent/inbox"])
            if ignored is not None and ignored.returncode != 0:
                warns.append("inbox 未进 .gitignore（消息含对方内部细节）")

    level = FAIL if fails else (WARN if warns else PASS)
    detail = "；".join((fails + warns)[:4]) or f"{len(peers)} 个节点：归属/契约/副本均通过"
    add(level, "C18 多节点边界", detail)


ABS_PATH_RE = re.compile(r"\b[A-Za-z]:[\/]|%LOCALAPPDATA%")


def _frontmatter(text: str) -> dict[str, str]:
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n", text, re.S)
    if not m:
        return {}
    out: dict[str, str] = {}
    for line in m.group(1).splitlines():
        if not line.strip() or line[:1].isspace() or line.startswith("#"):
            continue
        key, sep, value = line.partition(":")
        if sep:
            out[key.strip()] = value.strip().strip('"').strip("'")
    return out


def check_c19(root: Path) -> None:
    """调研归档：索引计数一致、每篇可溯源、slug 唯一、无内部绝对路径。"""
    folder = root / "research"
    if not folder.is_dir():
        add(PASS, "C19 调研归档", "未建调研归档")
        return
    notes = sorted(p for p in folder.glob("*.md") if p.name != "INDEX.md")
    fails: list[str] = []
    warns: list[str] = []
    index = folder / "INDEX.md"
    if not index.is_file():
        warns.append("有 research/ 但缺 INDEX.md")
    else:
        m = re.search(r"共\s*(\d+)\s*篇", index.read_text(encoding="utf-8", errors="replace"))
        if not m:
            warns.append("INDEX 未写「共 N 篇」")
        elif int(m.group(1)) != len(notes):
            fails.append(f"INDEX 声明 {m.group(1)} 篇，实际 {len(notes)} 篇")
    slugs: dict[str, str] = {}
    sourced = 0
    for p in notes:
        text = p.read_text(encoding="utf-8", errors="replace")
        fm = _frontmatter(text)
        slug = fm.get("slug") or p.stem
        if slug in slugs:
            fails.append(f"slug 重复：{slug}")
        slugs[slug] = p.name
        for key in ("date", "accessed"):
            if not fm.get(key):
                warns.append(f"{p.name} 缺 {key}")
        if not fm.get("topic"):
            warns.append(f"{p.name} 缺 topic")
        has_sources = (
            bool(re.search(r"(?im)^#{1,3}\s*(?:\d+(?:\.\d+)*[.)]?\s*)?sources\b", text)) and "http" in text.lower()
        )
        if has_sources:
            sourced += 1
        else:
            warns.append(f"{p.name} 无 sources")
        if ABS_PATH_RE.search(text):
            fails.append(f"{p.name} 含内部绝对路径")
    if notes and sourced == 0:
        fails.append("没有任何一篇带来源")
    if index.is_file():
        idx_text = index.read_text(encoding="utf-8", errors="replace")
        unlisted = [s for s in slugs if s not in idx_text]
        if unlisted:
            warns.append(f"INDEX 未列：{unlisted[0]}")
    level = FAIL if fails else (WARN if warns else PASS)
    detail = "；".join((fails + warns)[:4]) or f"{len(notes)} 篇，索引/slug/来源均通过"
    add(level, "C19 调研归档", detail)


def run(
    root: Path,
    vault: Path,
    ga: Path | None,
    gb: Path | None,
    todo: Path | None,
    as_json: bool = False,
    peers: Path | None = None,
) -> int:
    for fn in (
        lambda: check_c1(root, vault),
        lambda: check_c3(root),
        lambda: check_c5(root, vault),
        lambda: check_c6(root),
        lambda: check_c10(root, vault),
        lambda: check_c15(ga, gb),
        lambda: check_c16(root),
        lambda: check_c17(root),
        lambda: check_c18(root, peers),
        lambda: check_c19(root),
    ):
        fn()
    fails = sum(1 for r in results if r[0] == FAIL)
    warns = sum(1 for r in results if r[0] == WARN)
    unver = sum(1 for r in results if r[0] == UNVER)
    summary = {"pass": len(results) - fails - warns - unver, "warn": warns, "fail": fails, "unverified": unver}
    if as_json:
        print(
            json.dumps(
                {"results": [{"level": lv, "name": nm, "detail": dt} for lv, nm, dt in results], "summary": summary},
                ensure_ascii=False,
                indent=2,
            )
        )
    else:
        for level, name, detail in results:
            print(f"[{level:10s}] {name}: {detail}")
        print(f"\nPASS {summary['pass']}  WARN {warns}  FAIL {fails}  UNVERIFIED {unver}")
    if todo:
        todo.write_text(
            "# todo（需要人判断）\n\n"
            + "\n".join(f"- [{lv}] {nm}: {dt}" for lv, nm, dt in results if lv in (WARN, UNVER))
            + "\n",
            encoding="utf-8",
        )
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
        expect = {
            "C1 常驻预算": WARN,
            "C3 标题": FAIL,
            "C5 链接": FAIL,
            "C6 索引计数": FAIL,
            "C10 敏感信息": FAIL,
            "C15 全局副本": UNVER,
        }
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
        for k, v in {
            "C3 标题": PASS,
            "C5 链接": PASS,
            "C6 索引计数": PASS,
            "C10 敏感信息": PASS,
            "C15 全局副本": UNVER,
        }.items():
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
        (wheel / ".agent" / "tools.lock.json").write_text(
            json.dumps(
                {
                    "tools": [
                        {
                            "name": "x",
                            "source": "local",
                            "commit": "1",
                            "license": "MIT",
                            "sha256": {"x.py": digest},
                            "scope": "read-only",
                        }
                    ]
                }
            ),
            encoding="utf-8",
        )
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
        multi = root / "multi"
        (multi / ".agent").mkdir(parents=True)
        (multi / "AGENTS.md").write_text("禁止 rm -rf / Remove-Item -Recurse / del /s\n", encoding="utf-8")
        (multi / ".agent" / "peers.json").write_text(
            json.dumps(
                {
                    "schema": 1,
                    "self": {"id": "me", "kind": "console", "owns": ["plan"]},
                    "peers": [{"id": "p", "kind": "repo", "role": "producer", "path": ".", "owns": ["plan"]}],
                },
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )
        results = []
        run(multi, multi, None, None, None)
        if next((lv for lv, nm, _ in results if nm == "C18 多节点边界"), None) != FAIL:
            print("SELFTEST MISMATCH C18: duplicate owner should FAIL")
            ok = False
        results = []
        run(clean, clean, None, None, None)
        if next((lv for lv, nm, _ in results if nm == "C18 多节点边界"), None) != PASS:
            print("SELFTEST MISMATCH C18: no peers file should PASS")
            ok = False
        reg = root / "reg"
        (reg / "research").mkdir(parents=True)
        (reg / "AGENTS.md").write_text("禁止 rm -rf / Remove-Item -Recurse / del /s\n", encoding="utf-8")
        (reg / "research" / "INDEX.md").write_text("共 2 篇\n", encoding="utf-8")
        note = (
            "---\nslug: a\ntopic: t\ndate: 2026-01-01\naccessed: 2026-01-01\n---\n\n"
            "# a\n\n## sources\n\n<https://example.com>\n"
        )
        (reg / "research" / "2026-01-01-a.md").write_text(note, encoding="utf-8")
        results = []
        run(reg, reg, None, None, None)
        if next((lv for lv, nm, _ in results if nm == "C19 调研归档"), None) != FAIL:
            print("SELFTEST MISMATCH C19: index count mismatch should FAIL")
            ok = False
        results = []
        run(clean, clean, None, None, None)
        if next((lv for lv, nm, _ in results if nm == "C19 调研归档"), None) != PASS:
            print("SELFTEST MISMATCH C19: no research dir should PASS")
            ok = False

    print("SELFTEST", "OK" if ok else "FAILED")
    return 0 if ok else 1


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root")
    ap.add_argument("--vault-root")
    ap.add_argument("--global-a")
    ap.add_argument("--global-b")
    ap.add_argument("--peers")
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
    code = run(
        root, vault, ga, gb, Path(a.todo) if a.todo else None, as_json=a.json, peers=Path(a.peers) if a.peers else None
    )
    if a.strict and any(r[0] == WARN for r in results):
        code = 1
    return code


if __name__ == "__main__":
    reconfigure = getattr(sys.stdout, "reconfigure", None)
    if callable(reconfigure):
        reconfigure(encoding="utf-8")
    sys.exit(main())
