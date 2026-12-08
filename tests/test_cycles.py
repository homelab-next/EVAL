"""Cycles (17.5): handed its own earlier guide and an earlier filled ledger, EVAL shows last time's score beside each row as carried
text, and almost nothing changes: a row is the same while it concerns the same item of the same library."""
import re
import unittest

from evallib import ledger
from evallib.spine import phasedoc
from .support import T1, T2, Base, fill_ledger, inproc, phase, revised_plan, tmp, write

ALL = [f"ROW-plans-PLN-{n:04d}" for n in range(1, 11)]


def items(data, kind):
    return {i["id"]: i for i in data["items"] if i["kind"] == kind}


class Cycles(Base):
    def setUp(self):
        self.c = self.case()
        self.out = tmp(self)
        inproc(["phase", *self.c.inputs, "--case", "C-1", "--made-at", T1, "--out", self.out])
        self.guide1 = self.out / "EVAL_20261210T090000Z.md"
        self.first = phasedoc.parse(self.guide1)[0]
        scores = {row: "done" for row in ALL}
        scores[ALL[4]] = "not-done"
        scores[ALL[8]] = scores[ALL[9]] = "unknown"
        self.ledger = write(self.out, "ledger.toml", fill_ledger(ledger.blank(self.first), scores))

    def second(self, extra=(), made_at=T2, inputs=None):
        return phase(self, [*(inputs or self.c.inputs), self.guide1, *extra], made_at)

    def test_the_filled_ledger_is_complete_before_it_is_handed_in(self):
        self.assertEqual(inproc(["check", self.ledger, self.guide1])[0], 0)

    def test_last_times_score_is_beside_each_row_as_carried_text(self):
        code, data, text = self.second([self.ledger])
        self.assertEqual(code, 0)
        before = items(data, "before")
        self.assertEqual(len(before), 10)
        for row, item in zip(ALL, sorted(before.values(), key=lambda i: ALL.index(i["group"]))):
            self.assertEqual((item["group"], item.get("carried"), item["state"]), (row, True, "current"))
        said = {i["group"]: i["text"] for i in before.values()}
        self.assertEqual(said[ALL[4]], "last time: not-done: stated")
        self.assertEqual(said[ALL[0]], "last time: done: stated")
        work = phasedoc.text_above(text).split("### How to read this")[0]
        self.assertRegex(work, r"\| ↳ B-[0-9a-f]{8} \| last time: not-done: stated \|")     # under its row, in the row's table

    def test_the_score_is_a_separate_item_so_that_it_never_moves_a_rows_hash(self):
        # revision 2 hashes `shown` into the row: last time's score in a row's `shown` would move the hash of every row at every
        # cycle (appearing in cycle 2, changing whenever a row is scored again), so it stays a `before` item under its row.
        _, first, _ = phase(self, self.c.inputs)
        _, second, _ = self.second([self.ledger])
        self.assertEqual({k: v["sha256"] for k, v in items(second, "row").items()}, {k: v["sha256"] for k, v in items(first, "row").items()})
        changed = {c["item"]: c["change"] for c in second["changes"]}
        self.assertEqual(sorted(changed), sorted(items(second, "before")))
        self.assertEqual(set(changed.values()), {"added"})
        self.assertEqual({c["cause"]["kind"] for c in second["changes"]}, {"ledger-row"})
        for row in items(second, "row").values():
            self.assertFalse([r for r in row["shown"] if r["label"] == "Last time"])
        for item in items(second, "before").values():
            self.assertEqual(item["rests_on"], [{"input": next(b["sha256"] for b in second["built_from"] if b["name"] == "ledger.toml"),
                                                 "id": item["group"]}])

    def test_the_second_call_with_the_same_inputs_changes_nothing(self):
        _, second, _ = self.second([self.ledger])
        out = tmp(self)
        inproc(["phase", *self.c.inputs, self.guide1, self.ledger, "--case", "C-1", "--made-at", T2, "--out", out])
        second_file = out / "EVAL_20261217T090000Z.md"
        _, third, _ = phase(self, [*self.c.inputs, second_file, self.ledger], "2026-12-24T09:00:00Z")
        self.assertEqual(third["changes"], [])
        self.assertEqual(third["items"], second["items"])
        self.assertEqual(third["revised_from"]["sha256"], second["sha256"])

    def test_with_no_new_input_a_second_guide_changes_nothing(self):
        _, second, _ = phase(self, [*self.c.inputs, self.guide1], T2)
        self.assertEqual(second["changes"], [])
        self.assertEqual(second["items"], self.first["items"])

    def test_a_changed_score_in_a_later_ledger_changes_only_its_line(self):
        out = tmp(self)
        inproc(["phase", *self.c.inputs, self.guide1, self.ledger, "--made-at", T2, "--out", out])
        guide2 = out / "EVAL_20261217T090000Z.md"
        text = self.ledger.read_text(encoding="utf-8")
        later = write(out, "later.toml", text.replace('made_at = "2026-12-11T10:00:00Z"', 'made_at = "2026-12-20T10:00:00Z"')
                      + f'\n[[row]]\nrow = "{ALL[0]}"\nkind = "row"\nkey = "fix"\nreplaces = "{ALL[0]}"\nlibrary = "plans"\nitem = "PLN-0001"\n'
                      f'item_sha256 = "{self.first["items"][0]["sha256"] if self.first["items"][0]["id"] == ALL[0] else ""}"\nscore = "partly"\n'
                      'reason = "less than first said"\nevidence = []\n')
        _, third, _ = phase(self, [*self.c.inputs, guide2, later], "2026-12-24T09:00:00Z")
        self.assertEqual([c["item"] for c in third["changes"]], [i["id"] for i in third["items"] if i["kind"] == "before" and i["group"] == ALL[0]])
        self.assertIn("last time: partly: less than first said", [i["text"] for i in third["items"] if i["kind"] == "before"])

    def test_an_earlier_ledger_with_no_score_in_it_is_set_aside(self):
        blank = write(self.out, "blank.toml", ledger.blank(self.first))
        code, data, _ = self.second([blank])
        self.assertEqual(code, 0)
        self.assertFalse(items(data, "before"))
        self.assertTrue(any(r["name"] == "blank.toml" and not r["fault"] for r in data["unused"]))

    def test_the_newest_of_two_ledgers_is_laid_beside_the_rows_and_the_older_is_earlier(self):
        text = self.ledger.read_text(encoding="utf-8")
        older = write(self.out, "older.toml", text.replace("2026-12-11T10:00:00Z", "2026-12-09T10:00:00Z").replace('score = "done"', 'score = "partly"'))
        _, data, _ = self.second([self.ledger, older])
        self.assertTrue(any(i["text"] == "last time: done: stated" for i in items(data, "before").values()))
        self.assertTrue(any(r.get("role") == "earlier" and r["name"] == "older.toml" for r in data["unused"]))

    def test_a_reworded_item_changes_its_row_and_only_its_row_and_its_old_score_says_so(self):
        texts = list(self.c.texts)
        texts[2] = "Planned item number 3 is carried out, twice."
        plan2, _ = revised_plan(self.c, texts)
        _, data, _ = phase(self, [plan2, self.c.plan, self.c.outcomes, self.c.issues, self.guide1, self.ledger], T2)
        rows = {c["item"] for c in data["changes"] if c["item"].startswith("ROW-")}
        self.assertEqual(rows, {ALL[2]})
        before = next(i for i in data["items"] if i["kind"] == "before" and i["group"] == ALL[2])
        self.assertIn("(the plan's wording was different then)", before["text"])
        self.assertEqual(items(data, "row")[ALL[2]]["text"], texts[2])

    def test_an_item_the_plan_retired_keeps_its_row_to_be_scored_and_says_so(self):
        plan2, _ = revised_plan(self.c, self.c.texts, retire=("PLN-0010",))
        _, data, text = phase(self, [plan2, self.c.outcomes, self.c.issues, self.guide1, self.ledger], T2)
        row = items(data, "row")[ALL[9]]
        self.assertEqual(row["state"], "current")
        self.assertIn({"label": "Plan", "text": "this item is retired in the plan; it is kept to be scored"}, row["shown"])
        self.assertEqual(next(c for c in data["changes"] if c["item"] == ALL[9])["change"], "changed")
        self.assertEqual([c["item"] for c in data["changes"] if c["item"].startswith("ROW-")], [ALL[9]])

    def test_an_item_is_never_dropped_when_its_document_is_left_out(self):
        _, data, _ = phase(self, [self.c.outcomes, self.c.issues, self.guide1], T2)
        self.assertEqual(sorted(items(data, "row")), ALL)
        self.assertTrue(any(g["id"] == "GAP-recheck" and g["for"] == "hub" for g in data["gaps"]))
        self.assertEqual([c for c in data["changes"] if c["item"] in ALL], [])

    def test_a_new_outcome_changes_its_row_and_says_which_record_caused_it(self):
        self.c.outcome(9, "done", "Reported.", evidence=["report:week-3"])
        _, data, _ = self.second()
        self.assertEqual([(c["item"], c["change"], c["cause"]["kind"]) for c in data["changes"]], [(ALL[8], "changed", "outcome")])
        cause = data["changes"][0]["cause"]
        self.assertEqual(cause["name"], "outcome-9.toml")
        self.assertNotIn("id", cause)               # an outcome has no id of its own: a cause by its hash
        self.assertEqual(sum(1 for g in data["gaps"] if g["id"] == "GAP-none"), 1)
        self.assertIn("1 row: plans-PLN-0010", next(g for g in data["gaps"] if g["id"] == "GAP-none")["text"])

    def test_a_new_issue_changes_its_row_with_an_issue_cause_and_the_row_rests_on_it(self):
        self.c.issue("issue-3.toml", 6, "slow", "The calendar tool was slow.")
        _, data, _ = self.second()
        self.assertEqual([(c["item"], c["cause"]["kind"]) for c in data["changes"]], [(ALL[5], "issue")])
        self.assertEqual(len(items(data, "row")[ALL[5]]["rests_on"]), 2)

    def test_an_outcome_not_handed_in_again_is_not_taken_back(self):
        _, data, _ = phase(self, [self.c.plan, self.guide1], T2)
        self.assertEqual(data["changes"], [])
        self.assertEqual(data["items"], self.first["items"])
        first = {i["id"]: i for i in self.first["items"]}
        self.assertEqual(items(data, "row")[ALL[0]]["shown"], first[ALL[0]]["shown"])
        self.assertIn("outcome done", items(data, "row")[ALL[0]]["shown"][1]["text"])


if __name__ == "__main__":
    unittest.main()
