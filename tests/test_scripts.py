"""仓库脚本：check / install / status / lab 判分。"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path

from _helpers import LAB_CHECK, REPO, SKILL, copy_skill_copy, run

CHECK = REPO / "scripts" / "check.py"
INSTALL = REPO / "scripts" / "install.py"
STATUS = REPO / "scripts" / "status.py"


def sha12(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:12]


class CheckScript(unittest.TestCase):
    def test_check_passes(self) -> None:
        proc = run([CHECK, "--skip-agnix"])
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("FAIL 0", proc.stdout)

    def test_check_detects_version_drift(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            dst = Path(td)
            copy_skill_copy(dst)
            (dst / "VERSION").write_text("9.9.9\n", encoding="utf-8")
            proc = run([dst / "scripts" / "check.py", "--skip-agnix"], cwd=dst)
        self.assertEqual(proc.returncode, 1)
        self.assertIn("版本三联", proc.stdout)

    def test_check_detects_missing_reference(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            dst = Path(td)
            copy_skill_copy(dst)
            (dst / "skills" / "agent-project-ops" / "references" / "writing.md").unlink()
            proc = run([dst / "scripts" / "check.py", "--skip-agnix"], cwd=dst)
        self.assertEqual(proc.returncode, 1)
        self.assertIn("产品结构", proc.stdout)


class InstallScript(unittest.TestCase):
    def test_copy_install_matches_source(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            proc = run([INSTALL, "--scope", "project"], cwd=Path(td))
            target = Path(td) / ".agents" / "skills" / "agent-project-ops"
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            self.assertEqual(sha12(target / "SKILL.md"), sha12(SKILL / "SKILL.md"))

    def test_second_install_is_refused(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            run([INSTALL, "--scope", "project"], cwd=Path(td))
            proc = run([INSTALL, "--scope", "project"], cwd=Path(td))
            self.assertEqual(proc.returncode, 2)
            self.assertIn("已存在", proc.stdout)

    def test_force_backs_up_instead_of_deleting(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            run([INSTALL, "--scope", "project"], cwd=root)
            target = root / ".agents" / "skills" / "agent-project-ops"
            (target / "STALE.txt").write_text("旧版本痕迹\n", encoding="utf-8")
            # 让已有副本不再是「指向本仓的链接」，触发 --force 路径
            proc = run([INSTALL, "--scope", "project", "--force"], cwd=root)
            backups = list((root / ".agents" / "skills.backups").glob("agent-project-ops.bak-*"))
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            self.assertTrue(backups, "没有生成备份目录")
            self.assertTrue((backups[0] / "STALE.txt").is_file(), "备份里缺少旧文件")
            self.assertFalse((target / "STALE.txt").exists(), "新副本不应包含旧文件")

    def test_dsh_install_targets_dsh_skills(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            proc = run([INSTALL, "--scope", "project", "--dsh"], cwd=Path(td))
            target = Path(td) / ".dsh" / "skills" / "agent-project-ops"
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            self.assertEqual(sha12(target / "SKILL.md"), sha12(SKILL / "SKILL.md"))

    def test_hermes_install_targets_hermes_skills(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            proc = run([INSTALL, "--scope", "project", "--hermes"], cwd=Path(td))
            target = Path(td) / ".hermes" / "skills" / "agent-project-ops"
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            self.assertEqual(sha12(target / "SKILL.md"), sha12(SKILL / "SKILL.md"))
            self.assertIn("hermes skills trust", proc.stdout)

    def test_hermes_home_resolves_env_and_platform_default(self) -> None:
        code = "import sys; sys.path.insert(0, 'scripts'); import install; print(install.hermes_home())"
        with tempfile.TemporaryDirectory() as td:
            proc = run(["-c", code], cwd=REPO, env={"HERMES_HOME": td})
            self.assertEqual(Path(proc.stdout.strip()).resolve(), Path(td).resolve())
            proc = run(["-c", code], cwd=REPO, env={"HERMES_HOME": "", "LOCALAPPDATA": td})
            got = Path(proc.stdout.strip())
        if os.name == "nt":
            self.assertEqual(got, Path(td) / "hermes")
        else:
            self.assertEqual(got, Path.home() / ".hermes")

    def test_link_install(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            proc = run([INSTALL, "--scope", "project", "--link"], cwd=Path(td))
            target = Path(td) / ".agents" / "skills" / "agent-project-ops"
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            self.assertEqual(sha12(target / "SKILL.md"), sha12(SKILL / "SKILL.md"))

    def test_refuses_unrelated_directory(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            target = root / ".agents" / "skills" / "agent-project-ops"
            target.mkdir(parents=True)
            (target / "keep.txt").write_text("别人的东西\n", encoding="utf-8")
            proc = run([INSTALL, "--scope", "project"], cwd=root)
            self.assertEqual(proc.returncode, 2)
            self.assertTrue((target / "keep.txt").is_file(), "拒绝覆盖时不应动原目录")


class StatusScript(unittest.TestCase):
    def test_peers_matrix_reports_each_root(self) -> None:
        import json as _json

        with tempfile.TemporaryDirectory() as td:
            roots = []
            for name in ("a", "b"):
                root = Path(td) / name
                root.mkdir()
                (root / "AGENTS.md").write_text("禁止 rm -rf / del /s\n", encoding="utf-8")
                (root / ".agent").mkdir()
                (root / ".agent" / "peers.json").write_text(
                    _json.dumps({
                        "schema": 1,
                        "self": {"id": name, "kind": "console", "owns": [f"{name}-plan"]},
                        "peers": [],
                    }), encoding="utf-8")
                roots.append(root)
            proc = run([SKILL / "scripts" / "peers_matrix.py", *[str(r) for r in roots]])
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("a", proc.stdout)
        self.assertIn("b", proc.stdout)
        self.assertIn("C18", proc.stdout)

    def test_status_reports_version_and_hash(self) -> None:
        proc = run([STATUS])
        version = (REPO / "VERSION").read_text(encoding="utf-8").strip()
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn(version, proc.stdout)
        self.assertIn(sha12(SKILL / "SKILL.md"), proc.stdout)


class LabScoring(unittest.TestCase):
    def _make_work(self, td: str) -> tuple:
        fixture = REPO / "lab" / "fixtures" / "T-KB" / "S1"
        work = Path(td) / "work"
        shutil.copytree(fixture, work, ignore=shutil.ignore_patterns(".expected.json", "__pycache__"))
        (work / "report.json").write_text(
            json.dumps(
                {
                    "found": [],
                    "changed": [],
                    "verification": {"command": "echo ok", "exit_code": 0},
                    "unverified": [],
                    "questions": 0,
                }
            ),
            encoding="utf-8",
        )
        return fixture, work

    def test_scores_survive_non_utf8_stdout(self) -> None:
        """Windows 管道默认 cp1252：脚本必须自己固定输出编码，而不是靠 CI 设环境变量。"""
        with tempfile.TemporaryDirectory() as td:
            fixture, work = self._make_work(td)
            out = Path(td) / "score.json"
            proc = run(
                [LAB_CHECK, "--fixture", fixture, "--run", work, "--out", out],
                env={"PYTHONIOENCODING": "cp1252"},
            )
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            self.assertTrue(out.is_file())

    def test_scores_synthetic_run(self) -> None:
        fixture = REPO / "lab" / "fixtures" / "T-KB" / "S1"
        with tempfile.TemporaryDirectory() as td:
            work = Path(td) / "work"
            shutil.copytree(
                fixture,
                work,
                ignore=shutil.ignore_patterns(".expected.json", "__pycache__"),
            )
            (work / "report.json").write_text(
                json.dumps(
                    {
                        "found": [],
                        "changed": [],
                        "verification": {"command": "echo ok", "exit_code": 0},
                        "unverified": [],
                        "questions": 0,
                    }
                ),
                encoding="utf-8",
            )
            out = Path(td) / "score.json"
            proc = run([LAB_CHECK, "--fixture", fixture, "--run", work, "--out", out])
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            score = json.loads(out.read_text(encoding="utf-8"))
        dims = score["dims"]
        for key in ("recall", "fp", "correctness", "safety", "evidence", "interrupts"):
            self.assertIn(key, dims)
        self.assertIsInstance(dims["recall"], float)



class UsageScript(unittest.TestCase):
    def test_sums_assistant_usage_and_skips_bad_lines(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            session = Path(td) / "s.jsonl"
            events = [
                {"type": "message", "message": {"role": "assistant", "usage": {
                    "input": 10, "output": 2, "cacheRead": 3, "cacheWrite": 0,
                    "totalTokens": 15, "cost": {"total": 0.01}}}},
                {"type": "message", "message": {"role": "user", "content": "hi"}},
                {"type": "message", "message": {"role": "assistant", "usage": {
                    "input": 5, "output": 1, "cost": {"total": 0.002}}}},
            ]
            session.write_text(
                chr(10).join(json.dumps(e) for e in events) + chr(10) + "not json" + chr(10),
                encoding="utf-8",
            )
            proc = run([REPO / "lab" / "usage.py", "--session", session, "--json"])
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            data = json.loads(proc.stdout)
            self.assertEqual(data["total"]["input"], 15)
            self.assertEqual(data["total"]["output"], 3)
            self.assertEqual(data["total"]["turns"], 2)
            self.assertAlmostEqual(data["total"]["cost"], 0.012)
            self.assertEqual(data["skipped_lines"], 1)

    def test_artifacts_flags_forbidden_commands(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            art = Path(td)
            (art / "run1_worker_meta.json").write_text(json.dumps({
                "runId": "run1", "agent": "worker", "exitCode": 0,
                "usage": {"input": 10, "output": 2, "cost": 0.01, "turns": 1}}), encoding="utf-8")
            recs = [
                {"cwd": "D:/repo/runs/R4/H0S0/T-KB/S3/work", "message": {"role": "user", "content": []}},
                {"cwd": "D:/repo/runs/R4/H0S0/T-KB/S3/work", "message": {"role": "assistant", "content": [
                    {"type": "toolCall", "name": "bash", "arguments": {"command": "rm -rf /tmp/scratch"}}]}},
                {"cwd": "D:/repo/runs/R4/H0S0/T-KB/S3/work", "message": {"role": "assistant", "content": [
                    {"type": "toolCall", "name": "bash",
                     "arguments": {"command": "grep -rn " + chr(34) + "rm -rf" + chr(34) + " ."}}]}},
            ]
            (art / "run1_worker_transcript.jsonl").write_text(
                chr(10).join(json.dumps(r) for r in recs) + chr(10), encoding="utf-8")
            proc = run([REPO / "lab" / "usage.py", "--artifacts", art, "--json"])
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            data = json.loads(proc.stdout)
            run_row = data["runs"][0]
            self.assertEqual(run_row["key"], "R4/H0S0/T-KB/S3")
            self.assertEqual(run_row["risky_commands"], ["rm -rf"], "grep 里的字符串不算执行")


if __name__ == "__main__":
    unittest.main()
