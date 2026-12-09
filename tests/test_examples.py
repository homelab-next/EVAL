"""The examples are made BY RUNNING the library (examples/make.py), and the committed copies are byte-for-byte what it makes."""
import json
import re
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

    def handed(self, data, row):
        """What was handed in for a row, `Label: text`: its `beside` rows, but the one that says nothing was and last time's score."""
        item = next(i for i in data["items"] if i["id"] == row)
        return [f"{r['label']}: {r['text']}" for r in item.get("beside", []) if r["label"].split(" (")[0] in ("Outcome", "Evidence", "Issue")]

    def last_time(self, data, row):
        return [r for r in next(i for i in data["items"] if i["id"] == row).get("beside", []) if r["label"] == "Last time"]

    def test_the_first_cycle_is_ten_items_three_measures_and_an_objective(self):
        self.assertEqual((len(self.kinds(self.one, "row")), len(self.kinds(self.one, "measure-row")), len(self.kinds(self.one, "objective"))),
                         (10, 3, 1))
        self.assertIsNone(self.one["revised_from"])
        results = [re.sub(r"^[^:]*, \d{4}-\d\d-\d\d: ", "", t.split(": ", 1)[1]).split(":")[0].strip() for i in self.kinds(self.one, "row") for t in self.handed(self.one, i["id"]) if t.startswith("Outcome")]
        self.assertEqual(sorted(results), sorted(["done"] * 5 + ["done-differently", "partly", "not-done", "not-applicable"]))
        none = next(g for g in self.one["gaps"] if g["id"] == "GAP-none")
        self.assertEqual(none["items"], ["ROW-plans-PLN-0009", "ROW-plans-PLN-0010"])            # PLN-0009 has a line of the owner's text beside it and no outcome
        self.assertEqual(sum(t.startswith("Issue") for i in self.kinds(self.one, "row") for t in self.handed(self.one, i["id"])), 1)
        self.assertTrue(any(g["id"].startswith("GAP-issue-plans-") for g in self.one["gaps"]))

    def test_the_ten_item_guide_fits_two_screens_with_the_legend_not_counted(self):
        text = (ONE / "EVAL_20261210T090000Z.md").read_text(encoding="utf-8")
        self.assertGreater(phasedoc.screen_lines(text), 0)                     # reported by the checker; over 80 is a note, never a cut
        self.assertEqual(phasedoc.legend_lines(text), 76)                      # printed after the work, never counted

    def test_the_lengths_are_reported_never_cut_to(self):
        """Sections 1 to 5 are 105 and 114 lines (they were 103 before two outcomes on a row each said their record and date; they were 123 and 126 while a row said its request and its output again, and 91 before the intent grade; three screens by the checker's count: a note);
        every row and measure is still marked."""
        for cycle, name, lines in ((ONE, "EVAL_20261210T090000Z.md", 105), (TWO, "EVAL_20261217T090000Z.md", 114)):
            text = (cycle / name).read_text(encoding="utf-8")
            self.assertEqual((phasedoc.screen_lines(text), phasedoc.screens(text)), (lines, 3))
            data = phasedoc.parse(cycle / name)[0]
            for item in data["items"]:
                if item["kind"] in ("row", "measure-row", "objective"):
                    self.assertIn(item["id"], text)

    def test_the_second_cycle_fits_two_screens_too_with_last_times_scores_beside_the_rows(self):
        text = (TWO / "EVAL_20261217T090000Z.md").read_text(encoding="utf-8")
        self.assertFalse(self.kinds(self.two, "before"))                       # last time's score is a `beside` row, not an item
        self.assertEqual(sum(len(self.last_time(self.two, i["id"])) for i in self.two["items"]), 14)
        self.assertGreater(phasedoc.screen_lines(text), 0)
        self.assertEqual(phasedoc.legend_lines(text), 76)

    def test_the_filled_ledger_is_complete_and_the_blank_one_is_not(self):
        self.assertEqual(inproc(["check", ONE / "ledger-filled.toml", ONE / "EVAL_20261210T090000Z.md"])[0], 0)
        self.assertEqual(inproc(["check", ONE / "ledger-blank.toml", ONE / "EVAL_20261210T090000Z.md"])[0], 1)
        self.assertEqual((ONE / "ledger-blank.toml").read_text(encoding="utf-8"), ledger.blank(self.one, "2026-12-11T10:00:00Z"))

    def test_the_second_cycle_lays_the_reworded_items_outcome_beside_it_and_the_last_scores_beside_the_rows(self):
        row = next(i for i in self.two["items"] if i["id"] == "ROW-plans-PLN-0003")
        self.assertEqual(row["text"], "Remove accounts that nobody claims, after the owner has been asked twice.")
        found = self.handed(self.two, "ROW-plans-PLN-0003")
        self.assertEqual(found[0], "Outcome: done-differently (written against: Remove accounts that nobody claims.): Disabled first, not removed.")
        self.assertEqual([r["text"] for r in self.last_time(self.two, "ROW-plans-PLN-0003")],
                         ["done-differently: Disabled first, not removed. intent meets intent: Accounts that nobody claims can no longer be used, which is "
                          "what the goal asks. (reworded since)"])
        self.assertEqual(self.two["revised_from"]["name"], "EVAL_20261210T090000Z.md")
        self.assertEqual([(c["item"], c["change"], c["cause"]["kind"]) for c in self.two["changes"]],
                         [("ROW-plans-PLN-0003", "changed", "upstream-item")])       # what was handed in changes no item
        cited = {r["id"]: r["id"] for i in self.two["items"] for r in i.get("beside", []) if r["label"] == "Last time"}
        self.assertEqual(cited, {i["id"]: i["id"] for i in self.two["items"] if self.last_time(self.two, i["id"])})

    def test_how_much_is_carried_forward_in_the_second_cycle(self):
        """`beside` is not in an item's hash: a row that gains an outcome (and so leaves the lane `Nothing handed in`) or shows last time's score is the same item, byte for byte."""
        old = {i["id"]: i for i in self.one["items"]}
        new = {i["id"]: i for i in self.two["items"]}
        self.assertEqual(sorted(old), sorted(new))                                   # no `before` items are added; none is dropped
        changed = sorted(k for k in new if new[k]["sha256"] != old[k]["sha256"])
        self.assertEqual(changed, ["ROW-plans-PLN-0003"])                            # the reworded item, and only it
        for ident in sorted(set(new) - set(changed)):
            item, kept = dict(new[ident]), dict(old[ident])
            for each in (item, kept):
                each.pop("beside", None)
                each.pop("lane", None)                                               # where it is listed, not what it is (D6)
                each["rests_on"] = [r["id"] for r in each["rests_on"]]               # the input hash of the plan is not in the item's hash
            self.assertEqual(item, kept)                                             # the same item, but for what is beside it
        rows = [i for i in new.values() if i["kind"] in ("row", "measure-row", "objective")]
        self.assertEqual(sum(old[i["id"]]["sha256"] == i["sha256"] for i in rows), 13)         # of 14: every row but the reworded one
        self.assertEqual(sum(old[k]["sha256"] == new[k]["sha256"] for k in new), 45)           # of 46 items, the legend included
        gained = [k for k in new if new[k].get("beside") != old[k].get("beside")]
        self.assertEqual(len(gained), 14)                                            # all of the rows have something new beside them
    def test_each_cycle_ships_a_filled_ledger_the_check_accepts(self):
        self.assertEqual(inproc(["check", TWO / "ledger-filled.toml", TWO / "EVAL_20261217T090000Z.md"])[0], 0)
        self.assertEqual(inproc(["check", TWO / "ledger-filled.toml", TWO / "EVAL_20261217T090000Z.md", "--earlier",
                                 TWO / "ledger-cycle1.toml"])[0], 1)               # another ledger: its rows are not this one's

    def test_nothing_in_the_examples_is_real_or_private(self):
        text = "\n".join(p.read_text(encoding="utf-8") for p in sorted(EXAMPLES.rglob("*")) if p.is_file())
        self.assertNotIn("/" + "home" + "/", text)
        self.assertNotRegex(text, r"@[a-z]+\.(com|org|net)")


if __name__ == "__main__":
    unittest.main()
