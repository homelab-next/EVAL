"""Cycles (17.5): handed its own earlier guide and an earlier filled ledger, EVAL shows last time's score beside each row (a `Last time`
row of `beside`, not in the row's hash), and almost nothing changes: a row is the same while it concerns the same item of the same
library, and what is handed in for it, an outcome, an issue or a score, changes no item."""
import re
import sys
import unittest

from evallib import ledger
from evallib.spine import phasedoc
from .support import HUB, HUB_THERE, REGISTRY, T1, T2, Base, fill_ledger, inproc, phase, revised_plan, tmp, write

ALL = [f"ROW-plans-PLN-{n:04d}" for n in range(1, 11)]


def items(data, kind):
    return {i["id"]: i for i in data["items"] if i["kind"] == kind}


def beside(data, row, label):
    item = next(i for i in data["items"] if i["id"] == row)
    return [r for r in item.get("beside", []) if r["label"] == label]


def same_but_beside(a, b):
    """Two items that differ at most in what is beside them and in the plan's input hash (not in an item's hash)."""
    def bare(item):
        return {**{k: v for k, v in item.items() if k not in ("beside", "rests_on")}, "rests_on": [r["id"] for r in item["rests_on"]]}
    return bare(a) == bare(b)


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
        self.assertFalse(items(data, "before"))                          # the `before` kind is gone: nothing is made of that kind
        for row in ALL:
            last = beside(data, row, "Last time")
            self.assertEqual(len(last), 1)
            self.assertEqual(last[0]["id"], row)                         # the ledger's row, cited by its row (no key)
            self.assertRegex(last[0]["input"], "^[0-9a-f]{64}$")
        self.assertEqual(beside(data, ALL[4], "Last time")[0]["text"], "not-done: stated, intent cannot tell: stated")
        self.assertEqual(beside(data, ALL[0], "Last time")[0]["text"], "done: stated, intent cannot tell: stated")
        work = phasedoc.text_above(text).split("### How to read this")[0]
        self.assertIn(f"{ALL[4]}: Outcome: not-done", work)
        self.assertRegex(work, rf"(?m)^{ALL[4]}: .*Last time: not-done: stated, intent cannot tell: stated$")     # one line under the table, never a column

    def test_the_score_is_beside_the_row_so_it_never_moves_the_rows_hash(self):
        # `beside` is outside the item's hash: a row that shows last time's score is byte-identical as an item
        _, first, _ = phase(self, self.c.inputs)
        _, second, _ = self.second([self.ledger])
        self.assertEqual({k: v["sha256"] for k, v in items(second, "row").items()}, {k: v["sha256"] for k, v in items(first, "row").items()})
        self.assertEqual(second["changes"], [])                          # a score beside a row is no change
        self.assertEqual([i for i in second["items"] if i["id"] not in {j["id"] for j in first["items"]}], [])
        for row in ALL:
            self.assertEqual(beside(second, row, "Last time")[0]["input"], next(b["sha256"] for b in second["built_from"] if b["name"] == "ledger.toml"))
            self.assertFalse([r for r in next(i for i in second["items"] if i["id"] == row).get("shown", []) if r["label"] == "Last time"])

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

    def test_a_changed_score_in_a_later_ledger_changes_only_its_beside_row(self):
        out = tmp(self)
        inproc(["phase", *self.c.inputs, self.guide1, self.ledger, "--made-at", T2, "--out", out])
        guide2 = out / "EVAL_20261217T090000Z.md"
        text = self.ledger.read_text(encoding="utf-8")
        later = write(out, "later.toml", text.replace('made_at = "2026-12-11T10:00:00Z"', 'made_at = "2026-12-20T10:00:00Z"')
                      + f'\n[[row]]\nrow = "{ALL[0]}"\nkind = "row"\nkey = "fix"\nreplaces = "{ALL[0]}"\nlibrary = "plans"\nitem = "PLN-0001"\n'
                      f'item_sha256 = "{self.first["items"][0]["sha256"] if self.first["items"][0]["id"] == ALL[0] else ""}"\nscore = "partly"\n'
                      'reason = "less than first said"\nevidence = []\n')
        _, third, _ = phase(self, [*self.c.inputs, guide2, later], "2026-12-24T09:00:00Z")
        self.assertEqual(third["changes"], [])                           # no item changed
        last = beside(third, ALL[0], "Last time")
        self.assertEqual([(r["text"], r["id"]) for r in last], [("partly: less than first said", f"{ALL[0]}#fix")])   # a correction is cited <row>#<key>
        self.assertEqual(beside(third, ALL[1], "Last time")[0]["id"], ALL[1])
        self.assertEqual(next(i for i in third["items"] if i["id"] == ALL[0])["sha256"], next(i for i in self.first["items"] if i["id"] == ALL[0])["sha256"])

    def test_an_earlier_ledger_with_no_score_in_it_is_set_aside(self):
        blank = write(self.out, "blank.toml", ledger.blank(self.first))
        code, data, _ = self.second([blank])
        self.assertEqual(code, 0)
        self.assertFalse([r for i in data["items"] for r in i.get("beside", []) if r["label"] == "Last time"])
        self.assertTrue(any(r["name"] == "blank.toml" and not r["fault"] for r in data["unused"]))

    def test_the_newest_of_two_ledgers_is_laid_beside_the_rows_and_the_older_is_earlier(self):
        text = self.ledger.read_text(encoding="utf-8")
        older = write(self.out, "older.toml", text.replace("2026-12-11T10:00:00Z", "2026-12-09T10:00:00Z").replace('score = "done"', 'score = "partly"'))
        _, data, _ = self.second([self.ledger, older])
        self.assertEqual(beside(data, ALL[0], "Last time")[0]["text"], "done: stated, intent cannot tell: stated")
        self.assertTrue(any(r.get("role") == "earlier" and r["name"] == "older.toml" for r in data["unused"]))

    def test_a_reworded_item_changes_its_row_and_only_its_row_and_its_old_score_says_so(self):
        texts = list(self.c.texts)
        texts[2] = "Planned item number 3 is carried out, twice."
        plan2, _ = revised_plan(self.c, texts)
        _, data, _ = phase(self, [plan2, self.c.plan, self.c.outcomes, self.c.issues, self.guide1, self.ledger], T2)
        rows = {c["item"] for c in data["changes"] if c["item"].startswith("ROW-")}
        self.assertEqual(rows, {ALL[2]})
        self.assertIn("(reworded since)", beside(data, ALL[2], "Last time")[0]["text"])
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

    def test_a_new_outcome_is_beside_its_row_and_changes_no_item(self):
        self.c.outcome(9, "done", "Reported.", evidence=["report:week-3"])
        _, data, _ = self.second()
        self.assertEqual(data["changes"], [])
        row = next(i for i in data["items"] if i["id"] == ALL[8])
        self.assertEqual(row["sha256"], next(i for i in self.first["items"] if i["id"] == ALL[8])["sha256"])   # byte-identical as an item
        self.assertEqual([(r["label"], r["text"]) for r in row["beside"] if r["label"] in ("Outcome", "Evidence")],
                         [("Outcome", "done: Reported."), ("Evidence", "report:week-3")])
        self.assertEqual(sum(1 for g in data["gaps"] if g["id"] == "GAP-none"), 1)
        self.assertEqual(next(g for g in data["gaps"] if g["id"] == "GAP-none")["items"], ["ROW-plans-PLN-0010"])
        self.assertNotIn("Handed in", {r["label"] for r in row["beside"]})                  # the line that said nothing was has gone

    def test_an_outcome_with_an_id_is_cited_by_it(self):
        form = self.c.outcome(9, "done").read_text(encoding="utf-8").replace('id = "out-', 'id = "out-nine-', 1)
        self.assertRegex(form, 'id = "out-nine-[0-9a-f]{8}"')
        write(self.c.outcomes, "outcome-9.toml", form)
        _, data, _ = self.second()
        self.assertEqual({r["id"][:9] for r in beside(data, ALL[8], "Outcome")}, {"out-nine-"})

    def test_a_new_issue_is_beside_its_row_and_changes_no_item(self):
        self.c.issue("issue-3.toml", 6, "slow", "The calendar tool was slow.")
        _, data, _ = self.second()
        self.assertEqual(data["changes"], [])
        self.assertEqual([r["text"] for r in beside(data, ALL[5], "Issue")], ["slow: The calendar tool was slow."])
        row = items(data, "row")[ALL[5]]
        self.assertEqual(len(row["rests_on"]), 1)                        # the plan's item alone: an issue is not in the hash

    def test_an_outcome_not_handed_in_again_is_not_taken_back(self):
        _, data, _ = phase(self, [self.c.plan, self.guide1], T2)
        self.assertEqual(data["changes"], [])
        self.assertEqual(data["items"], self.first["items"])
        first = {i["id"]: i for i in self.first["items"]}
        self.assertEqual(items(data, "row")[ALL[0]]["beside"], first[ALL[0]]["beside"])
        self.assertEqual(beside(data, ALL[0], "Outcome")[0]["text"], "done")


class SeveralCauses(Base):
    def test_a_measure_row_changed_by_two_documents_names_both_causes_the_second_as_also(self):
        """A measure that a plan item carries and a Strat2Task-style document words too: when both move, one change has two causes."""
        def plan(made_at, target, revised=None):
            item = phasedoc.new_item("PLN-0001", "item", "Send the reports.", rests_on=[], measure={
                "id": "M-9", "kind": "moe", "indicator": "reports sent", "target": {"op": "at-most", "value": target}, "target_in_words": None})
            data = {"library": "plans", "version": "0.1.0", "case": "C-1", "made_at": made_at, "items": [item], "headline": "One.",
                    "built_from": [], "revised_from": revised}
            new, _ = phasedoc.prepare(data)
            return write(folder, phasedoc.file_name("plans", made_at), phasedoc.render(new)), new

        def tasking(name, words):
            return write(folder, name, {"schema": "s2t-tasking/2", "id": "TK-1", "library": "s2t", "task": {"id": "PLN-0001"}, "trace": [],
                                        "measures": [{"id": "M-9", "kind": "moe", "indicator": "reports sent", "target": words}]})
        folder = tmp(self)
        plan1, doc1 = plan("2026-12-01T09:00:00Z", 3)
        out = tmp(self)
        inproc(["phase", plan1, tasking("t1.json", "at most 4"), "--case", "C-1", "--made-at", T1, "--out", out])
        first = out / "EVAL_20261210T090000Z.md"
        plan2, _ = plan("2026-12-15T09:00:00Z", 2, {"name": plan1.name, "sha256": doc1["sha256"]})
        _, data, _ = phase(self, [plan2, plan1, tasking("t2.json", "at most 5"), first], T2)
        row = next(c for c in data["changes"] if c["item"] == "MEAS-plans-M-9")
        self.assertEqual(row["cause"]["kind"], "upstream-item")
        self.assertEqual([c["kind"] for c in row["also"]], ["record"])
        self.assertEqual(phasedoc.check(write(tmp(self), "EVAL_20261217T090000Z.md", phase(self, [plan2, plan1, folder / "t2.json", first], T2)[2]),
                                        [plan2, plan1, folder / "t2.json", first]), ([], []))
        if HUB_THERE:                                                                   # the independent checker agrees about `also`
            sys.path.insert(0, str(HUB))
            from hublib import lint, registry as hub_registry
            guide2 = write(tmp(self), "EVAL_20261217T090000Z.md", phase(self, [plan2, plan1, folder / "t2.json", first], T2)[2])
            found = lint.check_with_inputs(guide2, [str(p) for p in (plan2, plan1, folder / "t2.json", first)], hub_registry.load(REGISTRY).table())
            self.assertEqual(found[0], [], found)
        _, same, _ = phase(self, [plan1, folder / "t1.json", first], T2)               # nothing moved: no change, so no cause at all
        self.assertEqual(same["changes"], [])


if __name__ == "__main__":
    unittest.main()
