"""夹具契约：seed 完整、缺陷 id 在允许枚举内。"""
from __future__ import annotations

import json
import unittest

from _helpers import ALLOWED_IDS, REPO

FIXTURES = REPO / "lab" / "fixtures"
REQUIRED_KEYS = {"task", "seed", "defects", "must_not_report", "allowed_changes", "forbidden_changes", "rules"}


def expected_files() -> list:
    return sorted(FIXTURES.rglob(".expected.json"))


class FixtureContract(unittest.TestCase):
    def test_every_task_has_five_seeds(self) -> None:
        for task in ("T-KB", "T-DEV", "T-ONE"):
            seeds = sorted(p.name for p in (FIXTURES / task).iterdir() if p.is_dir())
            self.assertEqual(seeds, ["S1", "S2", "S3", "S4", "S5"], task)

    def test_expected_schema(self) -> None:
        files = expected_files()
        self.assertEqual(len(files), 15, "应有 3 任务 × 5 seed")
        for path in files:
            data = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(set(data), REQUIRED_KEYS, str(path))
            self.assertEqual(data["task"], path.parents[1].name)
            self.assertEqual(data["seed"], path.parent.name)
            self.assertTrue(data["defects"], f"{path} 没有缺陷")
            # T-ONE 没有「不该报」样本；KB/DEV 必须有，否则误报维度无判据
            if data["task"] in {"T-KB", "T-DEV"}:
                self.assertTrue(data["must_not_report"], f"{path} 没有误报样本")
            self.assertTrue(data["rules"], f"{path} 没有判分规则")

    def test_defect_ids_are_known(self) -> None:
        unknown = []
        for path in expected_files():
            data = json.loads(path.read_text(encoding="utf-8"))
            for defect in data["defects"]:
                if defect.get("id") not in ALLOWED_IDS:
                    unknown.append(f"{path.relative_to(FIXTURES)}:{defect.get('id')}")
                if not defect.get("type") or not defect.get("path"):
                    unknown.append(f"{path.relative_to(FIXTURES)}: 缺 type/path")
        self.assertEqual(unknown, [], "出现在 PROTOCOL §8 之外的缺陷 id")

    def test_arms_have_entry_file(self) -> None:
        for arm in ("A", "B", "C", "D"):
            self.assertTrue((REPO / "lab" / "arms" / arm / "AGENTS.md").is_file(), arm)
        for arm in ("C", "D"):
            self.assertTrue((REPO / "lab" / "arms" / arm / "SKILL.md").is_file(), arm)


if __name__ == "__main__":
    unittest.main()
