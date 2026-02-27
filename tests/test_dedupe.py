import unittest

from patchpilot.cli import _dedupe


class TestDedupe(unittest.TestCase):
    def test_dedupe_preserves_order(self):
        self.assertEqual(_dedupe(["a", "b", "a", " ", "b", "c"]), ["a", "b", "c"])


if __name__ == "__main__":
    unittest.main()
