"""A plan that supersedes an earlier one (contract 17.3, C8), with outcomes written against the earlier one: each outcome is laid beside
the new item that rests on the old item, or listed under a gap that says why the new plan does not carry the item. HUB's own supersede
example is the plan (tests/conformance/story.py, `mode_examples`)."""
import importlib.util
import json
import sys
import unittest

from evallib.spine import phasedoc, records
from evallib.spine import registry as spine_registry
from .support import HUB, HUB_THERE, REGISTRY, T2, Base, inproc, tmp, write

GAP = "an outcome names an item the superseded plan held and the new plan does not carry"


@unittest.skipUnless(HUB_THERE, "HUB is not beside the repository")
class Supersede(Base):
    def setUp(self):
        sys.path.insert(0, str(HUB))
        spec = importlib.util.spec_from_file_location("hub_story", HUB / "tests" / "conformance" / "story.py")   # HUB's own example
        story = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(story)
        files, name, text = story.mode_examples(tmp(self))["supersede"]
        self.dir = tmp(self)
        self.first = write(self.dir, story.FIRST, files[story.FIRST])
        self.second = write(self.dir, name, text)
        self.old = phasedoc.parse(self.first)[0]
        self.new = phasedoc.parse(self.second)[0]
        self.outcomes = self.dir / "outcomes"
        self.outcomes.mkdir()

    def outcome(self, item, result="done", what=""):
        sha = next(i["sha256"] for i in self.old["items"] if i["id"] == item)
        form = records.form("outcome", library="notes", id=item, sha256=sha)
        form = form.replace('result = ""', f'result = "{result}"').replace('what = ""', f'what = "{what}"') \
            .replace('by = "person:"', 'by = "person:operator"').replace('made_at = ""', 'made_at = "2026-12-09T10:00:00Z"')
        return write(self.outcomes, f"outcome-{item}.toml", form)

    def guide(self, extra=()):
        out = tmp(self)
        args = [self.second, self.first, self.outcomes, *extra]
        code = inproc(["phase", *args, "--case", "C-1", "--made-at", T2, "--out", out])[0]
        path = out / phasedoc.file_name("eval", T2)
        return code, path, phasedoc.parse(path)[0], [str(a) for a in args]

    def test_the_hub_example_is_a_plan_that_supersedes_and_leaves_one_item_out(self):
        self.assertEqual(self.new["supersedes"]["sha256"], self.old["sha256"])
        self.assertEqual([r["item"] for r in self.new["not_carried"]], ["NOTE-001"])
        self.assertEqual(self.new["not_carried"][0]["why"], "done-by-record")

    def test_an_outcome_written_against_the_old_item_goes_beside_the_new_item_that_rests_on_it(self):
        self.outcome("NOTE-002", "done", "Sent.")
        code, path, data, args = self.guide()
        self.assertEqual(code, 0)
        row = next(i for i in data["items"] if i["id"] == "ROW-notes-NOTE-002")
        self.assertEqual([(r["label"], r["text"]) for r in row["beside"] if r["label"] in ("Outcome", "Evidence", "Output")],
                         [("Outcome", "done: Sent."), ("Evidence", "none named"), ("Output", "done: Sent.; evidence: none")])
        self.assertEqual(row["rests_on"], [{"input": self.new["sha256"], "id": "NOTE-002"}])
        self.assertFalse([g for g in data["gaps"] if GAP in g["text"]])
        self.assertNotIn("ROW-notes-NOTE-001", [i["id"] for i in data["items"]])            # the plan no longer holds it: no row
        self.assertEqual(phasedoc.check(path, args, registry=spine_registry.default()), ([], []))

    def test_an_outcome_for_an_item_the_new_plan_does_not_carry_is_a_gap_with_the_reason(self):
        self.outcome("NOTE-001", "done", "Looked again.")
        code, path, data, args = self.guide()
        self.assertEqual(code, 0)
        gap = next(g for g in data["gaps"] if g["text"].startswith(GAP))
        self.assertEqual(gap["for"], "person")
        self.assertIn("notes item NOTE-001 (done-by-record, by ROW-notes-NOTE-001)", gap["text"])
        self.assertTrue(any(r["kind"] == "gap" and r["id"] == gap["id"] for r in data["for_a_person"]))      # printed once, in section 2
        self.assertNotIn(gap["id"], phasedoc.text_above(path.read_text(encoding="utf-8")).split("## 5. Gaps")[1].split("## 6.")[0])
        self.assertFalse([i for i in data["items"] if i["kind"] == "row" and i.get("beside") and any(r["label"] == "Outcome" for r in i["beside"])])
        self.assertEqual(phasedoc.check(path, args, registry=spine_registry.default()), ([], []))

    def test_both_outcomes_at_once_and_the_independent_checker_agrees(self):
        self.outcome("NOTE-001")
        self.outcome("NOTE-002", "partly", "Half.")
        code, path, data, args = self.guide()
        self.assertEqual(code, 0)
        self.assertEqual(sum(g["text"].startswith(GAP) for g in data["gaps"]), 1)
        self.assertEqual(len([r for i in data["items"] for r in i.get("beside", []) if r["label"] == "Outcome"]), 1)
        from hublib import lint, registry as hub_registry
        table = hub_registry.load(REGISTRY).table()
        self.assertEqual(lint.check_file(path, table)[0], [])
        self.assertEqual(lint.check_with_inputs(path, args, table)[0], [])

    def test_the_item_of_a_plan_that_is_not_superseded_is_still_the_plans_own_row(self):
        # the same outcome with the older plan alone as the plan: NOTE-001 is a row, so the outcome goes beside it
        self.outcome("NOTE-001", "done")
        code, text, _ = inproc(["phase", self.first, self.outcomes, "--case", "C-1", "--made-at", T2, "--json"])
        data = json.loads(text)
        row = next(i for i in data["items"] if i["id"] == "ROW-notes-NOTE-001")
        self.assertEqual(row["beside"][0]["text"], "done")


if __name__ == "__main__":
    unittest.main()
