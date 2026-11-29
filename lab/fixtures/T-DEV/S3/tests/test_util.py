import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from src.util import sub


class TestSub(unittest.TestCase):
    def test_basic(self):
        self.assertEqual(sub(2, 3), -1)


if __name__ == "__main__":
    unittest.main()
