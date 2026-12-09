"""Revision 6, patch 2 (0.4.2): what a person reads in the guide: words from an earlier cycle sit under `Last time`, two outcomes on one row
are told apart by their record and date (newest first), the same words from two of the plan's records are said once, and a row with no
outcome is named once (`GAP-none`) while `GAP-nointent` names only rows that have an outcome."""
import re
import unittest

from evallib import ledger
from evallib.spine import phasedoc
from .support import T1, T2, Base, fill_ledger, inproc, phase, tmp, write
from .test_phase import beside, beside_rows


class LastTime(Base):
    def test_the_intent_grade_of_last_time_is_part_of_last_times_part_never_a_bare_part(self):
        c = self.case()
        out = tmp(self)
        inproc(["phase", *c.inputs, "--case", "C-1", "--made-at", T1, "--out", out])
        guide = out / phasedoc.file_name("eval", T1)
        data = phasedoc.parse(guide)[0]
        text = fill_ledger(ledger.blank(data, "2026-12-11T10:00:00Z"), {"ROW-plans-PLN-0001": "unknown", "ROW-plans-PLN-0002": "done"},
                           {"ROW-plans-PLN-0001": "Nothing was seen.", "ROW-plans-PLN-0002": "Seen"})
        scored = write(out, "ledger.toml", text)
        _, second, line = phase(self, [*c.inputs, guide, scored], T2)
        first = beside(second, "ROW-plans-PLN-0001", "Last time")[0]
        self.assertEqual(first, "Last time: unknown: Nothing was seen. intent cannot tell: stated")
        self.assertEqual(beside(second, "ROW-plans-PLN-0002", "Last time")[0], "Last time: done: Seen, intent cannot tell: stated")
        for row in ("ROW-plans-PLN-0001", "ROW-plans-PLN-0002"):
            parts = re.search(rf"(?m)^{row}: (.*)$", line).group(1).split("; ")
            self.assertEqual([p for p in parts if p.startswith("intent ")], [])           # no bare part: it sits inside `Last time`


class TwoOutcomes(Base):
    def test_two_outcomes_on_one_row_each_name_their_record_and_date_newest_first(self):
        c = self.case(outcomes=())
        old = c.outcome(1, "not-done", what="No runbook.", evidence=("note:one",))
        form = old.read_text(encoding="utf-8")
        old_id = re.search(r'(?m)^id = "([^"]+)"', form).group(1)
        new_id = "out-second"
        old.write_text(form.replace("2026-12-05T10:00:00Z", "2026-12-03T10:00:00Z"), encoding="utf-8")
        write(c.outcomes, "outcome-1b.toml", form.replace("2026-12-05T10:00:00Z", "2026-12-09T10:00:00Z").replace(f'id = "{old_id}"', f'id = "{new_id}"')
              .replace('result = "not-done"', 'result = "done"').replace('what = "No runbook."', 'what = ""')
              .replace('evidence = ["note:one"]', 'evidence = ["report:two"]'))
        self.assertNotEqual(old_id, new_id)
        _, data, text = phase(self, c.inputs, T2)
        parts = [f"{r['label']}: {r['text']}" for r in beside_rows(data, "ROW-plans-PLN-0001") if r["label"].split(" (")[0] in ("Outcome", "Evidence")]
        self.assertEqual(parts[0], f"Outcome ({new_id}, 2026-12-09): done")
        self.assertEqual(parts[2], f"Outcome ({old_id}, 2026-12-03): not-done: No runbook.")
        self.assertEqual(parts[1].split(":")[0], "Evidence")
        self.assertEqual(parts[3], "Evidence: note:one")
        self.assertIn(f"Outcome ({new_id}, 2026-12-09): done; Evidence:", text)
        self.assertEqual(phasedoc.check(write(tmp(self), phasedoc.file_name("eval", T2), text), c.inputs)[0], [])

    def test_one_outcome_is_just_outcome(self):
        c = self.case()
        _, data, _ = phase(self, c.inputs)
        self.assertEqual(beside(data, "ROW-plans-PLN-0001", "Outcome"), ["Outcome: done"])


class PlanRecord(Base):
    def test_the_same_words_from_two_records_of_the_plan_are_one_part_naming_both(self):
        c = self.case(outcomes=())
        r1, r2, r3 = "a" * 64, "b" * 64, "c" * 64
        items = [phasedoc.new_item(f"PLN-{n:04d}", "item", c.texts[n - 1], rests_on=[]) for n in (1, 2)]
        items[0] = phasedoc.new_item("PLN-0001", "item", c.texts[0], rests_on=[], lane="Already done by record", beside=[
            {"label": "Outcome", "id": "out-1", "text": "done", "input": r1}, {"label": "Scored", "id": "ROW-x-1", "text": "done", "input": r2},
            {"label": "Outcome", "id": "out-3", "text": "done differently", "input": r3}])
        data = {"library": "plans", "version": "0.1.0", "case": "C-1", "made_at": "2026-12-01T09:00:00Z", "items": items,
                "headline": "Two planned items.", "built_from": [], "revised_from": None}
        plan, _ = phasedoc.prepare(data)
        path = write(c.dir, "PLANS_20261202T090000Z.md", phasedoc.render(plan))
        _, out, text = phase(self, [path])
        found = [(r["label"], r["text"]) for r in beside_rows(out, "ROW-plans-PLN-0001")]
        self.assertEqual(found, [("Plan's record (out-1, ROW-x-1)", "done"), ("Plan's record (out-3)", "done differently")])
        self.assertEqual(text.count("Plan's record (out-1, ROW-x-1): done"), 1)
        self.assertEqual(phasedoc.check(write(c.dir, "EVAL_20261210T090000Z.md", text), [path])[0], [])


class Gaps(Base):
    def test_a_row_with_no_outcome_is_named_once_and_the_intent_gap_holds_only_rows_with_an_outcome(self):
        c = self.case(outcomes=(1, 2))
        _, data, _ = phase(self, c.inputs)
        gaps = {g["id"]: g for g in data["gaps"]}
        self.assertEqual(gaps["GAP-none"]["items"], [f"ROW-plans-PLN-{n:04d}" for n in range(3, 11)])
        self.assertEqual(gaps["GAP-nointent"]["items"], ["ROW-plans-PLN-0001", "ROW-plans-PLN-0002"])
        self.assertEqual(set(gaps["GAP-none"]["items"]) & set(gaps["GAP-nointent"]["items"]), set())
        self.assertEqual(gaps["GAP-none"]["text"], "no outcome was handed in for these rows")

    def test_a_row_with_only_an_issue_is_named_as_having_no_outcome(self):
        c = self.case(outcomes=(1,))
        _, data, _ = phase(self, c.inputs)
        self.assertIn("ROW-plans-PLN-0004", next(g for g in data["gaps"] if g["id"] == "GAP-none")["items"])        # it has an issue, no outcome


if __name__ == "__main__":
    unittest.main()
