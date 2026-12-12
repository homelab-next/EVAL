"""The README's commands run, its first screen says what EVAL is, and the docs the repository promises are there."""
import re
import shlex
import unittest

from .support import REPO, run


class Readme(unittest.TestCase):
    def setUp(self):
        self.text = (REPO / "README.md").read_text(encoding="utf-8")

    def test_the_first_screen_says_what_eval_is_and_is_not(self):
        first = "\n".join(self.text.split("\n")[:40])
        for phrase in ("EVAL scores nothing", "checks that a filled ledger is", "complete", "stated record", "exercises only",
                       "no person has reviewed it"):
            self.assertIn(phrase, " ".join(first.split()))

    def test_every_command_in_the_readme_runs(self):
        blocks = re.findall(r"```sh\n(.*?)```", self.text, re.S)
        self.assertTrue(blocks)
        ran = 0
        for block in blocks:
            for line in block.strip().split("\n"):
                if not line.startswith("python3 -m evallib"):
                    continue
                want = re.search(r"# exit (\d)", line)
                argv = shlex.split(line.split("  #")[0])[3:]
                code, out, err = run(argv)
                with self.subTest(line):
                    self.assertEqual(code, int(want.group(1)) if want else 0, err[-300:])
                    self.assertNotIn("Traceback", err)
                ran += 1
        self.assertGreaterEqual(ran, 4)

    def test_the_readme_says_what_the_bare_command_name_stands_for(self):
        self.assertIn("no installed script", self.text)
        self.assertIn("`eval` in the table and the prose below\nstands for that", self.text)

    def test_every_command_the_readme_tables_name_is_a_command(self):
        from evallib import cli
        for word in re.findall(r"`eval ([a-z]+)", self.text):
            self.assertIn(word, cli.COMMANDS, word)

    def test_the_docs_are_there(self):
        for name in ("outline.md", "phase-spec.md", "contract-17.md", "notes.md", "testing.md"):
            self.assertTrue((REPO / "docs" / name).is_file(), name)
        self.assertIn("Points settled while building", (REPO / "docs" / "notes.md").read_text(encoding="utf-8"))
        self.assertIn("EVAL_FUZZ", (REPO / "docs" / "testing.md").read_text(encoding="utf-8"))

    def test_the_licence_is_apache_2_0(self):
        self.assertIn("Apache License", (REPO / "LICENSE").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
