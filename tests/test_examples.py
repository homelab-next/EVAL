"""The examples are made BY RUNNING the library (examples/make.py), and the committed copies are byte-for-byte what it makes."""
import json
import subprocess
import sys
import unittest

from evallib import ledger
from evallib.spine import phasedoc
from .support import EXAMPLES, REPO, inproc, tmp

ONE, TWO = EXAMPLES / "cycle1", EXAMPLES / "cycle2"


def tree(root):
    return {str(p.relative_to(root)): p.read_bytes() for p in sorted(root.rglob("*")) if p.is_file()}


class Made(unittest.TestCase):
    def test_making_them_again_gives_the_same_bytes(self):
        work = tmp(self)
        done = subprocess.run([sys.executable, "-B", str(EXAMPLES / "make.py"), str(work)], capture_output=True, cwd=REPO, timeout=600,
                              env={"PATH": "/usr/bin:/bin", "PYTHONDONTWRITEBYTECODE": "1", "TZ": "Pacific/Kiritimati", "LC_ALL": "C"})
        self.assertEqual(done.returncode, 0, done.stderr.decode("utf-8")[-800:])
        for cycle in ("cycle1", "cycle2"):
            self.assertEqual(sorted(tree(work / cycle)), sorted(tree(EXAMPLES / cycle)), cycle)
            for name, raw in tree(work / cycle).items():
                self.assertEqual(raw, (EXAMPLES / cycle / name).read_bytes(), f"{cycle}/{name}")

    def test_make_refuses_a_folder_that_has_them_already(self):
        done = subprocess.run([sys.executable, "-B", str(EXAMPLES / "make.py"), str(EXAMPLES)], capture_output=True, cwd=REPO, timeout=60,
                              env={"PATH": "/usr/bin:/bin", "PYTHONDONTWRITEBYTECODE": "1"})
        self.assertEqual(done.returncode, 2)


class Content(unittest.TestCase):
    def setUp(self):
        self.one = phasedoc.parse(ONE / "EVAL_20261210T090000Z.md")[0]
        self.two = phasedoc.parse(TWO / "EVAL_20261217T090000Z.md")[0]

    def kinds(self, data, kind):
        return [i for i in data["items"] if i["kind"] == kind]

    def test_the_first_cycle_is_ten_items_three_measures_and_an_objective(self):
        self.assertEqual((len(self.kinds(self.one, "row")), len(self.kinds(self.one, "measure-row")), len(self.kinds(self.one, "objective"))),
                         (10, 3, 1))
        self.assertIsNone(self.one["revised_from"])
        results = [i["text"].split(",")[0] for i in self.kinds(self.one, "found") if i["text"].startswith("outcome")]
        self.assertEqual(sorted(results), sorted(["outcome done"] * 4 + ["outcome done-differently", "outcome partly", "outcome not-done",
                                                                            "outcome not-applicable"]))
        self.assertEqual([g["id"] for g in self.one["gaps"] if g["id"].startswith("GAP-none-")],
                         ["GAP-none-plans-PLN-0009", "GAP-none-plans-PLN-0010"])
        issues = [i for i in self.kinds(self.one, "found") if i["text"].startswith("issue")]
        self.assertEqual(len(issues), 1)
        self.assertTrue(any(g["id"].startswith("GAP-issue-plans-") for g in self.one["gaps"]))

    def test_the_filled_ledger_is_complete_and_the_blank_one_is_not(self):
        self.assertEqual(inproc(["check", ONE / "ledger-filled.toml", ONE / "EVAL_20261210T090000Z.md"])[0], 0)
        self.assertEqual(inproc(["check", ONE / "ledger-blank.toml", ONE / "EVAL_20261210T090000Z.md"])[0], 1)
        self.assertEqual((ONE / "ledger-blank.toml").read_text(encoding="utf-8"), ledger.blank(self.one, "2026-12-11T10:00:00Z"))

    def test_the_second_cycle_lays_the_reworded_items_outcome_beside_it_and_the_last_scores_beside_the_rows(self):
        row = next(i for i in self.two["items"] if i["id"] == "ROW-plans-PLN-0003")
        self.assertEqual(row["text"], "Remove accounts that nobody claims, after the owner has been asked twice.")
        found = [i["text"] for i in self.kinds(self.two, "found") if i["group"] == "ROW-plans-PLN-0003"]
        self.assertEqual(len(found), 1)
        self.assertIn("outcome done-differently, wording reworded since (written against: Remove accounts that nobody claims.)", found[0])
        self.assertEqual(len(self.kinds(self.two, "before")), 14)
        self.assertEqual(self.two["revised_from"]["name"], "EVAL_20261210T090000Z.md")
        self.assertEqual([c["item"] for c in self.two["changes"] if c["item"].startswith("ROW-")], ["ROW-plans-PLN-0003"])

    def test_almost_nothing_changed_between_the_cycles(self):
        old = {i["id"]: i["sha256"] for i in self.one["items"]}
        same = [i for i in self.two["items"] if old.get(i["id"]) == i["sha256"]]
        self.assertGreaterEqual(len(same), len(old) - 3)
        self.assertEqual(len(self.two["items"]), len(self.one["items"]) + 14 + 3)       # last scores, and the new lines

    def test_nothing_in_the_examples_is_real_or_private(self):
        text = "\n".join(p.read_text(encoding="utf-8") for p in sorted(EXAMPLES.rglob("*")) if p.is_file())
        self.assertNotIn("/" + "home" + "/", text)
        self.assertNotRegex(text, r"@[a-z]+\.(com|org|net)")


if __name__ == "__main__":
    unittest.main()
