import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from src.more import min2


class TestMin2(unittest.TestCase):
    def test_basic(self):
        self.assertEqual(min2(2, 3), 2)


if __name__ == "__main__":
    unittest.main()
