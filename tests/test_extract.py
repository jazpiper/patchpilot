import unittest

from patchpilot.core import extract_patch_text


class TestExtract(unittest.TestCase):
    def test_prefers_diff_fence(self):
        raw = """hello\n```diff\ndiff --git a/a.txt b/a.txt\n--- a/a.txt\n+++ b/a.txt\n@@\n+hi\n```\nbye\n"""
        out = extract_patch_text(raw)
        self.assertIn("diff --git", out)
        self.assertNotIn("hello", out)

    def test_fallback_to_full_text(self):
        raw = "diff --git a/a b/a\n--- a/a\n+++ b/a\n@@\n"
        out = extract_patch_text(raw)
        self.assertIn("diff --git", out)


if __name__ == "__main__":
    unittest.main()
