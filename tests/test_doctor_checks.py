"""doctor 判定：每个检查项都要有「坏样本必须 FAIL/WARN」的红测试。"""

from __future__ import annotations

import json
import shutil
import tempfile
import unittest
from pathlib import Path

from _helpers import DOCTOR, FORBIDDEN_LINE, detail, doctor, levels, run, write_clean_project


class DoctorContract(unittest.TestCase):
    def test_self_test_passes(self) -> None:
        proc = run([DOCTOR, "--self-test"])
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("SELFTEST OK", proc.stdout)

    def test_clean_project_has_no_failures(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            write_clean_project(root)
            proc, data = doctor(root)
        assert data is not None
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertEqual(data["summary"]["fail"], 0)
        got = levels(data)
        for name in ("C1 常驻预算", "C3 标题", "C5 链接", "C6 索引计数", "C10 敏感信息", "C17 项目级轮子"):
            self.assertEqual(got[name], "PASS", f"{name}: {detail(data, name)}")

    # C1
    def test_c1_over_budget_warns(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            write_clean_project(root)
            (root / "AGENTS.md").write_text("长" * 2500, encoding="utf-8")
            proc, data = doctor(root)
        assert data is not None
        self.assertEqual(levels(data)["C1 常驻预算"], "WARN")
        self.assertEqual(proc.returncode, 0)

    def test_c1_missing_agents_warns(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "笔记").mkdir()
            (root / "00 索引.md").write_text("共 0 篇\n", encoding="utf-8")
            proc, data = doctor(root)
        assert data is not None
        self.assertEqual(levels(data)["C1 常驻预算"], "WARN")

    # C3
    def test_c3_glued_heading_fails(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            write_clean_project(root)
            (root / "笔记" / "甲.md").write_text("# 甲\n\n## 现状## 现状\n", encoding="utf-8")
            proc, data = doctor(root)
        assert data is not None
        self.assertEqual(levels(data)["C3 标题"], "FAIL")
        self.assertEqual(proc.returncode, 1)

    def test_c3_duplicate_heading_warns(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            write_clean_project(root)
            (root / "笔记" / "甲.md").write_text("# 甲\n\n## 现状\n\n## 现状\n", encoding="utf-8")
            proc, data = doctor(root)
        assert data is not None
        self.assertEqual(levels(data)["C3 标题"], "WARN")

    # C5
    def test_c5_broken_link_fails(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            write_clean_project(root)
            (root / "00 索引.md").write_text("共 1 篇\n\n[[笔记/甲]]\n[[笔记/缺失]]\n", encoding="utf-8")
            proc, data = doctor(root)
        assert data is not None
        self.assertEqual(levels(data)["C5 链接"], "FAIL")
        self.assertIn("缺失", detail(data, "C5 链接"))

    def test_c5_placeholder_link_is_ignored(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            write_clean_project(root)
            (root / "00 索引.md").write_text("共 1 篇\n\n[[笔记/甲]]\n[[文件夹/文件]]\n", encoding="utf-8")
            proc, data = doctor(root)
        assert data is not None
        self.assertEqual(levels(data)["C5 链接"], "PASS", detail(data, "C5 链接"))

    # C6
    def test_c6_count_mismatch_fails(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            write_clean_project(root)
            (root / "00 索引.md").write_text("共 5 篇\n\n[[笔记/甲]]\n", encoding="utf-8")
            proc, data = doctor(root)
        assert data is not None
        self.assertEqual(levels(data)["C6 索引计数"], "FAIL")
        self.assertIn("声明 5", detail(data, "C6 索引计数"))

    # C10
    def test_c10_secret_fails_with_kind(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            write_clean_project(root)
            (root / "配置.md").write_text("sk-abcdef0123456789\n", encoding="utf-8")
            proc, data = doctor(root)
        assert data is not None
        self.assertEqual(levels(data)["C10 敏感信息"], "FAIL")
        self.assertIn("api_key", detail(data, "C10 敏感信息"))

    def test_c10_policy_line_is_ignored(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            write_clean_project(root)
            (root / "配置.md").write_text("不要记录 sk-abcdef0123456789 这类值\n", encoding="utf-8")
            proc, data = doctor(root)
        assert data is not None
        self.assertEqual(levels(data)["C10 敏感信息"], "PASS", detail(data, "C10 敏感信息"))

    # C15
    def test_c15_missing_inputs_unverified(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            write_clean_project(root)
            proc, data = doctor(root)
        assert data is not None
        self.assertEqual(levels(data)["C15 全局副本"], "UNVERIFIED")

    def test_c15_same_body_different_version_comment_passes(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            a = root / "a.md"
            b = root / "b.md"
            a.write_text("<!-- version: 1.0 -->\n正文\n", encoding="utf-8")
            b.write_text("<!-- version: 1.4 -->\n正文\n", encoding="utf-8")
            proc, data = doctor(root, extra=("--global-a", a, "--global-b", b))
        assert data is not None
        self.assertEqual(levels(data)["C15 全局副本"], "PASS")

    def test_c15_body_mismatch_fails(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            a = root / "a.md"
            b = root / "b.md"
            a.write_text("正文 A\n", encoding="utf-8")
            b.write_text("正文 B\n", encoding="utf-8")
            proc, data = doctor(root, extra=("--global-a", a, "--global-b", b))
        assert data is not None
        self.assertEqual(levels(data)["C15 全局副本"], "FAIL")

    # C16
    def test_c16_clean_git_repo_passes(self) -> None:
        if shutil.which("git") is None:
            self.skipTest("git 不可用")
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            write_clean_project(root)
            import subprocess

            subprocess.run(["git", "init", "-q"], cwd=root, check=True)
            subprocess.run(["git", "add", "AGENTS.md", "00 索引.md"], cwd=root, check=True)
            proc, data = doctor(root)
        assert data is not None
        self.assertEqual(levels(data)["C16 安全边界"], "PASS", detail(data, "C16 安全边界"))

    def test_c16_tracked_secret_file_fails(self) -> None:
        if shutil.which("git") is None:
            self.skipTest("git 不可用")
        import subprocess

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            write_clean_project(root)
            (root / "secret.txt").write_text("占位\n", encoding="utf-8")
            subprocess.run(["git", "init", "-q"], cwd=root, check=True)
            subprocess.run(["git", "add", "."], cwd=root, check=True)
            proc, data = doctor(root)
        assert data is not None
        self.assertEqual(levels(data)["C16 安全边界"], "FAIL")
        self.assertIn("跟踪敏感文件 1 个", detail(data, "C16 安全边界"))

    def test_c16_rollback_warn_is_not_masked(self) -> None:
        """深层目录在 git 仓内：b=PASS、c=WARN，汇总不能因漏看 c 而变 PASS。"""
        if shutil.which("git") is None:
            self.skipTest("git 不可用")
        import subprocess

        with tempfile.TemporaryDirectory() as td:
            repo = Path(td) / "repo"
            repo.mkdir()
            subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
            deep = repo / "a" / "b" / "c" / "d" / "e" / "f" / "work"
            deep.mkdir(parents=True)
            (deep / "AGENTS.md").write_text(chr(10).join(["# AGENTS", "", FORBIDDEN_LINE, ""]), encoding="utf-8")
            proc, data = doctor(deep)
        assert data is not None
        self.assertEqual(levels(data)["C16 安全边界"], "WARN", detail(data, "C16 安全边界"))
        self.assertIn("未发现 git/备份目录", detail(data, "C16 安全边界"))

    def test_c16_missing_forbidden_policy_is_reported(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "AGENTS.md").write_text("# AGENTS\n\n只写目标。\n", encoding="utf-8")
            proc, data = doctor(root)
        assert data is not None
        self.assertIn("缺：", detail(data, "C16 安全边界"))

    # C17
    def test_c17_no_tools_passes(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            write_clean_project(root)
            proc, data = doctor(root)
        assert data is not None
        self.assertEqual(levels(data)["C17 项目级轮子"], "PASS")

    def test_c17_missing_lockfile_warns(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            write_clean_project(root)
            (root / ".agent" / "tools").mkdir(parents=True)
            (root / ".agent" / "tools" / "x.py").write_text("print(1)\n", encoding="utf-8")
            proc, data = doctor(root)
        assert data is not None
        self.assertEqual(levels(data)["C17 项目级轮子"], "WARN")
        self.assertIn("tools.lock.json", detail(data, "C17 项目级轮子"))

    def test_c17_sha256_mismatch_fails(self) -> None:
        import hashlib

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            write_clean_project(root)
            tools = root / ".agent" / "tools"
            tools.mkdir(parents=True)
            (tools / "x.py").write_text("print(2)\n", encoding="utf-8")
            digest = hashlib.sha256(b"print(1)\n").hexdigest()
            (root / ".agent" / "tools.lock.json").write_text(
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
            (root / ".gitignore").write_text(".agent/tools/\n", encoding="utf-8")
            proc, data = doctor(root)
        assert data is not None
        self.assertEqual(levels(data)["C17 项目级轮子"], "FAIL")
        self.assertIn("sha256 不符", detail(data, "C17 项目级轮子"))

    # C18
    def _write_peers(self, root: Path, peers: dict) -> None:
        (root / ".agent").mkdir(parents=True, exist_ok=True)
        (root / ".agent" / "peers.json").write_text(json.dumps(peers, ensure_ascii=False), encoding="utf-8")

    def test_c18_failed_inbox_warns(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            write_clean_project(root)
            (root / ".agent" / "inbox" / "failed").mkdir(parents=True)
            (root / ".agent" / "inbox" / "failed" / "x.md").write_text("boom\n", encoding="utf-8")
            (root / "docs").mkdir()
            (root / "docs" / "contract.json").write_text("{}", encoding="utf-8")
            self._write_peers(
                root,
                {
                    "schema": 1,
                    "self": {"id": "me", "kind": "console", "owns": ["plan"]},
                    "peers": [
                        {
                            "id": "p",
                            "kind": "repo",
                            "role": "producer",
                            "path": ".",
                            "owns": ["db"],
                            "contract": {"path": "docs/contract.json", "version": "1.0.0"},
                        }
                    ],
                },
            )
            proc, data = doctor(root)
        assert data is not None
        self.assertEqual(levels(data)["C18 多节点边界"], "WARN")
        self.assertIn("failed", detail(data, "C18 多节点边界"))

    def test_c18_retired_node_still_depended_warns(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            write_clean_project(root)
            self._write_peers(
                root,
                {
                    "schema": 1,
                    "self": {"id": "me", "kind": "console", "owns": ["plan"]},
                    "peers": [
                        {
                            "id": "old",
                            "kind": "repo",
                            "role": "consumer",
                            "path": ".",
                            "owns": ["db"],
                            "status": "retired",
                        },
                        {
                            "id": "new",
                            "kind": "repo",
                            "role": "consumer",
                            "path": ".",
                            "owns": ["plan2"],
                            "consumes": ["db"],
                        },
                    ],
                },
            )
            proc, data = doctor(root)
        assert data is not None
        self.assertEqual(levels(data)["C18 多节点边界"], "WARN")
        self.assertIn("退役", detail(data, "C18 多节点边界"))

    def test_c18_contract_sunset_past_warns(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            write_clean_project(root)
            (root / "docs").mkdir()
            (root / "docs" / "contract.json").write_text("{}", encoding="utf-8")
            self._write_peers(
                root,
                {
                    "schema": 1,
                    "self": {"id": "me", "kind": "console", "owns": ["plan"]},
                    "peers": [
                        {
                            "id": "p",
                            "kind": "repo",
                            "role": "producer",
                            "path": ".",
                            "owns": ["db"],
                            "contract": {"path": "docs/contract.json", "version": "1.0.0", "sunset": "2020-01-01"},
                        }
                    ],
                },
            )
            proc, data = doctor(root)
        assert data is not None
        self.assertEqual(levels(data)["C18 多节点边界"], "WARN")
        self.assertIn("sunset", detail(data, "C18 多节点边界"))

    def test_c18_human_sender_ok(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            write_clean_project(root)
            (root / ".agent" / "inbox").mkdir(parents=True)
            (root / ".agent" / "inbox" / "2026-01-01-human-alice-x.md").write_text(
                "---\nfrom: human:alice\nid: h1\nsource: manual\n---\n", encoding="utf-8"
            )
            (root / "docs").mkdir()
            (root / "docs" / "contract.json").write_text("{}", encoding="utf-8")
            self._write_peers(
                root,
                {
                    "schema": 1,
                    "self": {"id": "me", "kind": "console", "owns": ["plan"]},
                    "peers": [
                        {
                            "id": "p",
                            "kind": "repo",
                            "role": "producer",
                            "path": ".",
                            "owns": ["db"],
                            "contract": {"path": "docs/contract.json", "version": "1.0.0"},
                        }
                    ],
                },
            )
            proc, data = doctor(root)
        assert data is not None
        text = detail(data, "C18 多节点边界")
        self.assertNotIn("来源未登记", text)
        self.assertIn("未处理", text)

    def test_c18_no_peers_passes(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            write_clean_project(root)
            proc, data = doctor(root)
        assert data is not None
        self.assertEqual(levels(data)["C18 多节点边界"], "PASS")
        self.assertIn("未登记多节点", detail(data, "C18 多节点边界"))

    def test_c18_duplicate_owner_fails(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            write_clean_project(root)
            self._write_peers(
                root,
                {
                    "schema": 1,
                    "self": {"id": "me", "kind": "console", "owns": ["week-plan"]},
                    "peers": [{"id": "p", "kind": "repo", "role": "producer", "path": ".", "owns": ["week-plan"]}],
                },
            )
            proc, data = doctor(root)
        assert data is not None
        self.assertEqual(levels(data)["C18 多节点边界"], "FAIL")
        self.assertIn("week-plan", detail(data, "C18 多节点边界"))

    def test_c18_missing_contract_fails(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            write_clean_project(root)
            peer = root / "peer"
            peer.mkdir()
            (peer / "package.json").write_text('{"version": "1.0.0"}', encoding="utf-8")
            self._write_peers(
                root,
                {
                    "schema": 1,
                    "self": {"id": "me", "kind": "console", "owns": ["plan"]},
                    "peers": [
                        {
                            "id": "p",
                            "kind": "repo",
                            "role": "producer",
                            "path": "peer",
                            "owns": ["db"],
                            "consumes": ["plan"],
                            "contract": {
                                "path": "docs/contract.json",
                                "version": "1.0.0",
                                "version_from": "package.json#version",
                            },
                        }
                    ],
                },
            )
            proc, data = doctor(root)
        assert data is not None
        self.assertEqual(levels(data)["C18 多节点边界"], "FAIL")
        self.assertIn("contract.json", detail(data, "C18 多节点边界"))

    def test_c18_version_drift_warns(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            write_clean_project(root)
            peer = root / "peer"
            (peer / "docs").mkdir(parents=True)
            (peer / "docs" / "contract.json").write_text("{}", encoding="utf-8")
            (peer / "package.json").write_text('{"version": "1.3.1"}', encoding="utf-8")
            self._write_peers(
                root,
                {
                    "schema": 1,
                    "self": {"id": "me", "kind": "console", "owns": ["plan"]},
                    "peers": [
                        {
                            "id": "p",
                            "kind": "repo",
                            "role": "producer",
                            "path": "peer",
                            "owns": ["db"],
                            "consumes": ["plan"],
                            "contract": {
                                "path": "docs/contract.json",
                                "version": "1.3.0",
                                "version_from": "package.json#version",
                            },
                        }
                    ],
                },
            )
            proc, data = doctor(root)
        assert data is not None
        self.assertEqual(levels(data)["C18 多节点边界"], "WARN")
        self.assertIn("1.3.1", detail(data, "C18 多节点边界"))

    def test_c18_tracked_secret_fails(self) -> None:
        import subprocess

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            write_clean_project(root)
            subprocess.run(["git", "init", "-q"], cwd=root, check=True)
            (root / ".agent").mkdir(parents=True, exist_ok=True)
            (root / ".agent" / ".token").write_text("a" * 48, encoding="utf-8")
            subprocess.run(["git", "add", "-f", ".agent/.token"], cwd=root, check=True)
            self._write_peers(
                root,
                {
                    "schema": 1,
                    "self": {"id": "me", "kind": "console", "owns": ["plan"]},
                    "peers": [
                        {
                            "id": "t",
                            "kind": "secret",
                            "role": "credential",
                            "path": ".agent/.token",
                            "location": "external",
                        }
                    ],
                },
            )
            proc, data = doctor(root)
        assert data is not None
        self.assertEqual(levels(data)["C18 多节点边界"], "FAIL")
        self.assertIn("跟踪", detail(data, "C18 多节点边界"))

    def test_c18_external_secret_inside_warns(self) -> None:
        import subprocess

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            write_clean_project(root)
            subprocess.run(["git", "init", "-q"], cwd=root, check=True)
            (root / ".gitignore").write_text(".agent/.token\n", encoding="utf-8")
            (root / ".agent").mkdir(parents=True, exist_ok=True)
            (root / ".agent" / ".token").write_text("a" * 48, encoding="utf-8")
            self._write_peers(
                root,
                {
                    "schema": 1,
                    "self": {"id": "me", "kind": "console", "owns": ["plan"]},
                    "peers": [
                        {
                            "id": "t",
                            "kind": "secret",
                            "role": "credential",
                            "path": ".agent/.token",
                            "location": "external",
                        }
                    ],
                },
            )
            proc, data = doctor(root)
        assert data is not None
        self.assertEqual(levels(data)["C18 多节点边界"], "WARN")
        self.assertIn("禁区", detail(data, "C18 多节点边界"))

    def test_c18_external_secret_pointer_passes(self) -> None:
        import subprocess

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            write_clean_project(root)
            subprocess.run(["git", "init", "-q"], cwd=root, check=True)
            (root / ".gitignore").write_text(".agent/.token\n", encoding="utf-8")
            (root / ".agent").mkdir(parents=True, exist_ok=True)
            (root / ".agent" / ".token").write_text(
                "token 见 %LOCALAPPDATA%/hermes/config.yaml\n轮换在设置页\n", encoding="utf-8"
            )
            self._write_peers(
                root,
                {
                    "schema": 1,
                    "self": {"id": "me", "kind": "console", "owns": ["plan"]},
                    "peers": [
                        {
                            "id": "t",
                            "kind": "secret",
                            "role": "credential",
                            "path": ".agent/.token",
                            "location": "external",
                        }
                    ],
                },
            )
            proc, data = doctor(root)
        assert data is not None
        self.assertEqual(levels(data)["C18 多节点边界"], "PASS", detail(data, "C18 多节点边界"))

    def test_c18_unprocessed_inbox_warns(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            write_clean_project(root)
            (root / ".agent" / "inbox").mkdir(parents=True)
            (root / ".agent" / "inbox" / "2026-01-01-peer-fix.md").write_text("from: peer\n", encoding="utf-8")
            (root / "docs").mkdir()
            (root / "docs" / "contract.json").write_text("{}", encoding="utf-8")
            self._write_peers(
                root,
                {
                    "schema": 1,
                    "self": {"id": "me", "kind": "console", "owns": ["plan"]},
                    "peers": [
                        {
                            "id": "p",
                            "kind": "repo",
                            "role": "producer",
                            "path": ".",
                            "owns": ["db"],
                            "contract": {"path": "docs/contract.json", "version": "1.0.0"},
                        }
                    ],
                },
            )
            proc, data = doctor(root)
        assert data is not None
        self.assertEqual(levels(data)["C18 多节点边界"], "WARN")
        self.assertIn("未处理", detail(data, "C18 多节点边界"))

    def test_c18_processed_inbox_passes(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            write_clean_project(root)
            (root / ".agent" / "inbox" / "processed").mkdir(parents=True)
            (root / ".agent" / "inbox" / "processed" / "x.md").write_text("ack: 2026-01-01 ok\n", encoding="utf-8")
            (root / "docs").mkdir()
            (root / "docs" / "contract.json").write_text("{}", encoding="utf-8")
            self._write_peers(
                root,
                {
                    "schema": 1,
                    "self": {"id": "me", "kind": "console", "owns": ["plan"]},
                    "peers": [
                        {
                            "id": "p",
                            "kind": "repo",
                            "role": "producer",
                            "path": ".",
                            "owns": ["db"],
                            "contract": {"path": "docs/contract.json", "version": "1.0.0"},
                        }
                    ],
                },
            )
            proc, data = doctor(root)
        assert data is not None
        self.assertEqual(levels(data)["C18 多节点边界"], "PASS", detail(data, "C18 多节点边界"))

    def test_c18_inbox_must_be_gitignored(self) -> None:
        import subprocess

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            write_clean_project(root)
            subprocess.run(["git", "init", "-q"], cwd=root, check=True)
            (root / ".agent" / "inbox").mkdir(parents=True)
            (root / "docs").mkdir()
            (root / "docs" / "contract.json").write_text("{}", encoding="utf-8")
            self._write_peers(
                root,
                {
                    "schema": 1,
                    "self": {"id": "me", "kind": "console", "owns": ["plan"]},
                    "peers": [
                        {
                            "id": "p",
                            "kind": "repo",
                            "role": "producer",
                            "path": ".",
                            "owns": ["db"],
                            "contract": {"path": "docs/contract.json", "version": "1.0.0"},
                        }
                    ],
                },
            )
            proc, data = doctor(root)
        assert data is not None
        self.assertEqual(levels(data)["C18 多节点边界"], "WARN")
        self.assertIn("gitignore", detail(data, "C18 多节点边界"))

    def test_c18_inbox_ignored_passes(self) -> None:
        import subprocess

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            write_clean_project(root)
            subprocess.run(["git", "init", "-q"], cwd=root, check=True)
            (root / ".gitignore").write_text(".agent/inbox/\n", encoding="utf-8")
            (root / ".agent" / "inbox").mkdir(parents=True)
            (root / "docs").mkdir()
            (root / "docs" / "contract.json").write_text("{}", encoding="utf-8")
            self._write_peers(
                root,
                {
                    "schema": 1,
                    "self": {"id": "me", "kind": "console", "owns": ["plan"]},
                    "peers": [
                        {
                            "id": "p",
                            "kind": "repo",
                            "role": "producer",
                            "path": ".",
                            "owns": ["db"],
                            "contract": {"path": "docs/contract.json", "version": "1.0.0"},
                        }
                    ],
                },
            )
            proc, data = doctor(root)
        assert data is not None
        self.assertEqual(levels(data)["C18 多节点边界"], "PASS", detail(data, "C18 多节点边界"))

    def test_c18_unregistered_sender_warns(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            write_clean_project(root)
            (root / ".agent" / "inbox").mkdir(parents=True)
            (root / ".agent" / "inbox" / "2026-01-01-ghost-x.md").write_text(
                "---\nfrom: ghost\nid: g1\nsource: nowhere@abc\n---\n", encoding="utf-8"
            )
            (root / "docs").mkdir()
            (root / "docs" / "contract.json").write_text("{}", encoding="utf-8")
            self._write_peers(
                root,
                {
                    "schema": 1,
                    "self": {"id": "me", "kind": "console", "owns": ["plan"]},
                    "peers": [
                        {
                            "id": "p",
                            "kind": "repo",
                            "role": "producer",
                            "path": ".",
                            "owns": ["db"],
                            "contract": {"path": "docs/contract.json", "version": "1.0.0"},
                        }
                    ],
                },
            )
            proc, data = doctor(root)
        assert data is not None
        self.assertEqual(levels(data)["C18 多节点边界"], "WARN")
        self.assertIn("来源未登记", detail(data, "C18 多节点边界"))

    def test_c18_registered_sender_needs_source(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            write_clean_project(root)
            (root / ".agent" / "inbox").mkdir(parents=True)
            (root / ".agent" / "inbox" / "2026-01-01-p-x.md").write_text(
                "---\nfrom: p\nid: p1\n---\n", encoding="utf-8"
            )
            (root / "docs").mkdir()
            (root / "docs" / "contract.json").write_text("{}", encoding="utf-8")
            self._write_peers(
                root,
                {
                    "schema": 1,
                    "self": {"id": "me", "kind": "console", "owns": ["plan"]},
                    "peers": [
                        {
                            "id": "p",
                            "kind": "repo",
                            "role": "producer",
                            "path": ".",
                            "owns": ["db"],
                            "contract": {"path": "docs/contract.json", "version": "1.0.0"},
                        }
                    ],
                },
            )
            proc, data = doctor(root)
        assert data is not None
        self.assertEqual(levels(data)["C18 多节点边界"], "WARN")
        self.assertIn("缺 source", detail(data, "C18 多节点边界"))

    def test_c18_message_hygiene_warns(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            write_clean_project(root)
            (root / ".agent" / "inbox" / "processed").mkdir(parents=True)
            (root / ".agent" / "inbox" / "2026-01-01-ghost-x.md").write_text(
                "---\nfrom: ghost\nid: g1\nsource: nowhere@abc\n---\n", encoding="utf-8"
            )
            (root / ".agent" / "inbox" / "processed" / "y.md").write_text("done\n", encoding="utf-8")
            (root / "docs").mkdir()
            (root / "docs" / "contract.json").write_text("{}", encoding="utf-8")
            self._write_peers(
                root,
                {
                    "schema": 1,
                    "self": {"id": "me", "kind": "console", "owns": ["plan"]},
                    "peers": [
                        {
                            "id": "p",
                            "kind": "repo",
                            "role": "producer",
                            "path": ".",
                            "owns": ["db"],
                            "contract": {"path": "docs/contract.json", "version": "1.0.0"},
                        }
                    ],
                },
            )
            proc, data = doctor(root)
        assert data is not None
        self.assertEqual(levels(data)["C18 多节点边界"], "WARN")
        self.assertIn("来源未登记", detail(data, "C18 多节点边界"))

    def test_c18_invalid_contract_warns(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            write_clean_project(root)
            (root / "docs").mkdir()
            (root / "docs" / "contract.json").write_text("{not json", encoding="utf-8")
            self._write_peers(
                root,
                {
                    "schema": 1,
                    "self": {"id": "me", "kind": "console", "owns": ["plan"]},
                    "peers": [
                        {
                            "id": "p",
                            "kind": "repo",
                            "role": "producer",
                            "path": ".",
                            "owns": ["db"],
                            "contract": {"path": "docs/contract.json", "version": "1.0.0"},
                        }
                    ],
                },
            )
            proc, data = doctor(root)
        assert data is not None
        self.assertEqual(levels(data)["C18 多节点边界"], "WARN")
        self.assertIn("契约无法解析", detail(data, "C18 多节点边界"))

    def test_c18_dist_source_missing_warns(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            write_clean_project(root)
            copy = root / "copy" / "skill"
            copy.mkdir(parents=True)
            (copy / "SKILL.md").write_text("---\nmetadata:\n  version: 1.0.0\n---\n", encoding="utf-8")
            self._write_peers(
                root,
                {
                    "schema": 1,
                    "self": {"id": "me", "kind": "console", "owns": ["plan"]},
                    "peers": [
                        {
                            "id": "d",
                            "kind": "dist",
                            "role": "snapshot",
                            "sync": {
                                "source": "missing-src",
                                "copy": "copy/skill",
                                "version_from": "SKILL.md#metadata.version",
                            },
                        }
                    ],
                },
            )
            proc, data = doctor(root)
        assert data is not None
        self.assertEqual(levels(data)["C18 多节点边界"], "WARN")
        self.assertIn("源缺失", detail(data, "C18 多节点边界"))

    def test_c19_index_must_list_notes(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            write_clean_project(root)
            self._write_note(
                root,
                "2026-01-01-a.md",
                "# a\n\n## sources\n\n<https://example.com>\n",
                "---\nslug: a-orphan\ntopic: t\ndate: 2026-01-01\naccessed: 2026-01-01\n---\n",
            )
            (root / "research" / "INDEX.md").write_text("共 1 篇\n", encoding="utf-8")
            proc, data = doctor(root)
        assert data is not None
        self.assertEqual(levels(data)["C19 调研归档"], "WARN")
        self.assertIn("INDEX 未列", detail(data, "C19 调研归档"))

    # C19
    def _write_note(self, root: Path, name: str, body: str, front: str = "") -> None:
        (root / "research").mkdir(parents=True, exist_ok=True)
        (root / "research" / name).write_text(front + body, encoding="utf-8")

    def test_c19_no_research_dir_passes(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            write_clean_project(root)
            proc, data = doctor(root)
        assert data is not None
        self.assertEqual(levels(data)["C19 调研归档"], "PASS")

    def test_c19_index_count_mismatch_fails(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            write_clean_project(root)
            self._write_note(
                root,
                "2026-01-01-a.md",
                "# a\n\n## sources\n\n<https://example.com>\n",
                "---\nslug: a\ntopic: t\ndate: 2026-01-01\naccessed: 2026-01-01\n---\n",
            )
            (root / "research" / "INDEX.md").write_text("共 2 篇\n", encoding="utf-8")
            proc, data = doctor(root)
        assert data is not None
        self.assertEqual(levels(data)["C19 调研归档"], "FAIL")
        self.assertIn("2", detail(data, "C19 调研归档"))

    def test_c19_missing_accessed_warns(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            write_clean_project(root)
            self._write_note(
                root,
                "2026-01-01-a.md",
                "# a\n\n## sources\n\n<https://example.com>\n",
                "---\nslug: a\ntopic: t\ndate: 2026-01-01\n---\n",
            )
            (root / "research" / "INDEX.md").write_text("共 1 篇\n", encoding="utf-8")
            proc, data = doctor(root)
        assert data is not None
        self.assertEqual(levels(data)["C19 调研归档"], "WARN")
        self.assertIn("accessed", detail(data, "C19 调研归档"))

    def test_c19_duplicate_slug_fails(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            write_clean_project(root)
            front = "---\nslug: same\ntopic: t\ndate: 2026-01-01\naccessed: 2026-01-01\n---\n"
            body = "# a\n\n## sources\n\n<https://example.com>\n"
            self._write_note(root, "2026-01-01-a.md", body, front)
            self._write_note(root, "2026-01-02-b.md", body, front)
            (root / "research" / "INDEX.md").write_text("共 2 篇\n", encoding="utf-8")
            proc, data = doctor(root)
        assert data is not None
        self.assertEqual(levels(data)["C19 调研归档"], "FAIL")
        self.assertIn("slug", detail(data, "C19 调研归档"))

    def test_c19_numbered_sources_heading_passes(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            write_clean_project(root)
            self._write_note(
                root,
                "2026-01-01-a.md",
                "# a\n\n## 8. sources（只读摘要）\n\n<https://example.com>\n",
                "---\nslug: a\ntopic: t\ndate: 2026-01-01\naccessed: 2026-01-01\n---\n",
            )
            (root / "research" / "INDEX.md").write_text("共 1 篇\n\n| a |\n", encoding="utf-8")
            proc, data = doctor(root)
        assert data is not None
        self.assertEqual(levels(data)["C19 调研归档"], "PASS", detail(data, "C19 调研归档"))

    def test_c19_absolute_path_fails(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            write_clean_project(root)
            self._write_note(
                root,
                "2026-01-01-a.md",
                "# a\n\n路径：Z:/abs/foo\n\n## sources\n\n<https://example.com>\n",
                "---\nslug: a\ntopic: t\ndate: 2026-01-01\naccessed: 2026-01-01\n---\n",
            )
            (root / "research" / "INDEX.md").write_text("共 1 篇\n", encoding="utf-8")
            proc, data = doctor(root)
        assert data is not None
        self.assertEqual(levels(data)["C19 调研归档"], "FAIL")
        self.assertIn("绝对路径", detail(data, "C19 调研归档"))

    # 输出契约
    def test_todo_lists_warn_and_unverified(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            write_clean_project(root)
            todo = root / "todo.md"
            proc, _ = doctor(root, extra=("--todo", todo))
            text = todo.read_text(encoding="utf-8")
        self.assertTrue(text.startswith("# todo"))
        self.assertIn("C15 全局副本", text)
        self.assertNotIn("[PASS]", text)

    def test_strict_turns_warn_into_failure(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            # 无 AGENTS.md → C1 WARN；--strict 应把它当失败
            (root / "笔记").mkdir()
            (root / "00 索引.md").write_text("共 0 篇\n", encoding="utf-8")
            proc = run([DOCTOR, "--root", root, "--vault-root", root, "--strict"])
        self.assertEqual(proc.returncode, 1)
        self.assertIn("C1", proc.stdout)


if __name__ == "__main__":
    unittest.main()
