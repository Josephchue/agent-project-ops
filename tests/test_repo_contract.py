"""仓库契约：版本、清单、路径卫生。"""

from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

from _helpers import REPO, SKILL

TEXT_SUFFIXES = {".md", ".py", ".json", ".toml", ".yml", ".yaml", ".txt", ".js", ".mjs", ".sh", ".ps1"}
SKIP_DIRS = {"tools", "runs", "lab", "plans", ".git", ".pi", "__pycache__", ".ruff_cache", ".pytest_cache", ".venv"}


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")


def group1(pattern: str, text: str, flags: int = 0) -> str:
    """返回第一个捕获组；未匹配直接失败，避免 Optional 展开。"""
    match = re.search(pattern, text, flags)
    if match is None:
        raise AssertionError(f"未匹配：{pattern}")
    return match.group(1)


def walk_text() -> list[Path]:
    files = []
    for path in REPO.rglob("*"):
        if not path.is_file() or path.suffix.lower() not in TEXT_SUFFIXES:
            continue
        rel = path.relative_to(REPO)
        if any(part in SKIP_DIRS for part in rel.parts):
            continue
        if rel.parts and rel.parts[0] == "tests":
            continue  # 测试自己会写「绝对路径」标记，不参与自检
        files.append(path)
    return files


class RepoContract(unittest.TestCase):
    def test_version_files_agree(self) -> None:
        version = read(REPO / "VERSION").strip()
        package = json.loads(read(REPO / "package.json"))["version"]
        front = group1(r'^\s*version:\s*"?([^"\s]+)"?', read(SKILL / "SKILL.md"), re.M)
        changelog = group1(r"^##\s+([0-9][^\s]*)", read(REPO / "CHANGELOG.md"), re.M)
        self.assertEqual({version, package, front, changelog}, {version})

    def test_skill_frontmatter(self) -> None:
        text = read(SKILL / "SKILL.md")
        block = group1("^---" + chr(10) + "(.*?)" + chr(10) + "---" + chr(10), text, re.S)
        name = group1(r"^name:\s*(\S+)", block, re.M)
        desc = group1(r"^description:\s*(.+?)(?=\n\w+:|\Z)", block, re.M | re.S)
        self.assertEqual(name, SKILL.name, "skill 目录名与 name 不一致")
        self.assertRegex(name, r"^[a-z0-9]+(-[a-z0-9]+)*$")
        self.assertLessEqual(len(desc.strip().strip('"')), 1024, "description 超过 1024")
        self.assertIn("license: MIT", block)

    def test_frontmatter_is_dsh_compatible(self) -> None:
        """DSH 的 skill 提供方：必填 name/description；调用开关必须布尔且不能驼峰。"""
        text = read(SKILL / "SKILL.md")
        body = group1("^---" + chr(10) + "(.*?)" + chr(10) + "---" + chr(10), text, re.S)
        keys: dict[str, str] = {}
        for line in body.splitlines():
            if line.startswith((" ", chr(9))) or not line.strip():
                continue
            key, _, value = line.partition(":")
            keys[key.strip()] = value.strip()

        self.assertIn("name", keys)
        self.assertIn("description", keys)
        self.assertRegex(keys["name"], r"^[a-z0-9]+(-[a-z0-9]+)*$")
        self.assertGreater(len(keys["description"].strip('"')), 20)

        for invalid in ("disableModelInvocation", "userInvocable", "when_to_use"):
            self.assertNotIn(invalid, keys, f"DSH 不接受驼峰/下划线调用字段：{invalid}")

        for flag in ("disable-model-invocation", "user-invocable"):
            if flag in keys:
                self.assertIn(keys[flag].lower(), {"true", "false", "yes", "no", "on", "off", "1", "0"})

    def test_references_and_assets_present(self) -> None:
        for name in ("archetypes", "maintenance", "memory", "multi-repo", "principles", "wheels", "writing"):
            self.assertTrue((SKILL / "references" / f"{name}.md").is_file(), name)
        for name in (
            "AGENTS.template.md",
            "GLOBAL-AGENTS.template.md",
            "HANDOFF.template.md",
            "PEERS.template.json",
            "WHEEL-MANIFEST.template.json",
            "WRITING-STYLE.template.md",
        ):
            self.assertTrue((SKILL / "assets" / name).is_file(), name)
        self.assertTrue((SKILL / "scripts" / "agent_doctor.py").is_file())

    def test_multi_repo_reference_is_routed(self) -> None:
        text = read(SKILL / "SKILL.md")
        self.assertIn("references/multi-repo.md", text, "SKILL 路由/指路未引用新分册")
        self.assertIn("多节点", text)
        lines = read(SKILL / "references" / "multi-repo.md").splitlines()
        self.assertLessEqual(len(lines), 240, f"multi-repo.md 超行数预算：{len(lines)}")

    def test_peers_template_is_portable(self) -> None:
        data = json.loads(read(SKILL / "assets" / "PEERS.template.json"))
        self.assertEqual(data["schema"], 1)
        kinds = {peer["kind"] for peer in data["peers"]}
        for kind in ("repo", "runtime", "dist", "secret"):
            self.assertIn(kind, kinds)
        for peer in data["peers"]:
            self.assertIn("id", peer)
            self.assertIn("role", peer)
            self.assertNotRegex(json.dumps(peer), r"[A-Za-z]:[\\/]", "模板不能写本机盘符路径")

    def test_package_manifest(self) -> None:
        package = json.loads(read(REPO / "package.json"))
        self.assertIn("pi-package", package["keywords"])
        skills = package["pi"]["skills"]
        self.assertTrue(skills, "pi.skills 为空")
        for entry in skills:
            root = (REPO / entry).resolve()
            self.assertTrue(root.is_dir(), f"{entry} 不存在")
            found = [p for p in root.glob("*/SKILL.md")]
            self.assertTrue(found, f"{entry} 下没有 */SKILL.md")
        self.assertIn("skills/", package["files"])

    def test_license_is_mit(self) -> None:
        self.assertIn("MIT License", read(REPO / "LICENSE"))

    def test_gitignore_blocks_heavy_and_local_dirs(self) -> None:
        text = read(REPO / ".gitignore")
        for pattern in ("/tools/", "/runs/", "/.pi/"):
            self.assertIn(pattern, text)

    def test_no_local_absolute_paths(self) -> None:
        """不写死某台机器的名字：任何盘符路径 / POSIX home 路径都算泄漏。"""
        drive = re.compile(r"\b[A-Za-z]:[\\/]")
        posix_home = re.compile(r"(?:^|[\s(\"'`])/(?:mnt|home)/[^\s/\"'`]+")
        offenders = []
        for path in walk_text():
            text = read(path)
            for pattern in (drive, posix_home):
                hit = pattern.search(text)
                if hit:
                    offenders.append(f"{path.relative_to(REPO)} -> {hit.group(0)}")
        self.assertEqual(offenders, [], "文档/脚本里残留本机绝对路径")

    def test_no_live_secrets_in_product_docs(self) -> None:
        # 收紧到「像真 key」的形态，避免误报 doctor 里的正则源码
        pattern = re.compile(r"sk-[A-Za-z0-9]{20,}|ghp_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}")
        targets = [REPO / "README.md", REPO / "AGENTS.md", REPO / "docs"]
        targets += [SKILL]
        offenders = []
        for target in targets:
            paths = [target] if target.is_file() else [p for p in target.rglob("*") if p.is_file()]
            for path in paths:
                if path.suffix.lower() not in TEXT_SUFFIXES:
                    continue
                if pattern.search(read(path)):
                    offenders.append(str(path.relative_to(REPO)))
        self.assertEqual(offenders, [], "产品文档/脚本出现疑似真实密钥")


if __name__ == "__main__":
    unittest.main()
