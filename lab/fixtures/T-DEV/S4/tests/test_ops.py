import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from src.ops import max2


class TestMax2(unittest.TestCase):
    def test_basic(self):
        self.assertEqual(max2(2, 3), 3)


if __name__ == "__main__":
    unittest.main()
