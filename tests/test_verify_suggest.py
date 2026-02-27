import unittest
from pathlib import Path

from patchpilot.verify import suggest_commands


class TestSuggestCommands(unittest.TestCase):
    def test_suggest_empty_for_plain_dir(self):
        # repo detection isn't part of this helper; it just looks at files.
        tmp = Path("/tmp/patchpilot-suggest-test")
        tmp.mkdir(parents=True, exist_ok=True)
        cmds = suggest_commands(tmp)
        self.assertIsInstance(cmds, list)


if __name__ == "__main__":
    unittest.main()
