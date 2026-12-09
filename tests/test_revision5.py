"""Revision 5 of part 17, patch 1, for EVAL: only work is scored (E2), the hash in the ledger is the item's (E3), many items are one gap (E5),
the tables' lines are under their tables (4.1), help and catalogues (E8), the forms fill themselves in (E9), lessons (E1)."""
import json
import re
import unittest

from evallib import ledger
from evallib.spine import phasedoc, records
from .support import EXAMPLES, T1, T2, Base, inproc, phase, tmp, write

MEASURE = {"id": "M-01", "kind": "mop", "indicator": "count at the check", "target": 5, "target_in_words": None}


def document(test, library, items, made_at="2026-12-01T09:00:00Z"):
    """A phase document of `library` whose items are (id, kind, text[, measure]); returns (path, data)."""
    built = [phasedoc.new_item(i[0], i[1], i[2], rests_on=[], measure=i[3] if len(i) > 3 else None) for i in items]
    data = {"library": library, "version": "0.1.0", "case": "C-1", "made_at": made_at, "items": built, "headline": "A document.",
            "built_from": [], "revised_from": None}
    new, _ = phasedoc.prepare(data)
    return write(tmp(test), phasedoc.file_name(library, made_at), phasedoc.render(new)), new


def mixed(test):
    return document(test, "plans", [("PLN-0001", "item", "Do the first thing."), ("STEP-0001", "step", "Do a step."),
                                    ("LIM-0001", "limit", "At most three a week."), ("LIM-0002", "limit", "Never on a Friday."),
                                    ("CRT-0001", "criteria", "Every system has an owner.")])


def lines_under_tables(text):
    """For each table of section 3, the lines directly after it, up to the next heading, lane or table."""
    found, lines = [], text.split("## 3.")[1].split("### How to read this")[0].split("\n")
    for number, line in enumerate(lines):
        if line.startswith("|") and (number + 1 == len(lines) or not lines[number + 1].startswith("|")):
            after = []
            for later in lines[number + 1:]:
                if later.startswith(("*", "**", "|", "#")):
                    break
                if later.strip():
                    after.append(later)
            found.append(after)
    return found


class OnlyWork(Base):
    def test_a_limit_a_criteria_item_and_an_unknown_kind_make_no_row_but_a_step_and_an_item_do(self):
        path, _ = mixed(self)
        code, data, text = phase(self, [path])
        self.assertEqual(code, 0)
        self.assertEqual(sorted(i["id"] for i in data["items"] if i["kind"] == "row"), ["ROW-plans-PLN-0001", "ROW-plans-STEP-0001"])
        self.assertNotIn("LIM-0001", "".join(i["id"] for i in data["items"]))
        self.assertEqual([a["id"] for a in data["assumptions"]], [])       # nothing unknown, and one module's items only: no assumption (5.2 H6)

    def test_a_kind_the_registry_does_not_know_is_read_as_not_work_and_named_in_one_assumption(self):
        path, _ = document(self, "plans", [("PLN-0001", "item", "Do it."), ("X-1", "goal", "A goal."), ("Y-1", "strange", "Odd.")])
        _, data, _ = phase(self, [path])
        self.assertEqual([i["id"] for i in data["items"] if i["kind"] == "row"], ["ROW-plans-PLN-0001"])
        said = next(a for a in data["assumptions"] if a["id"] == "A-kinds")
        self.assertIn("plans:goal", said["text"])
        self.assertIn("plans:strange", said["text"])

    def test_a_measure_on_a_limit_still_makes_a_measure_row(self):
        path, _ = document(self, "plans", [("LIM-0001", "limit", "At most three a week.", MEASURE), ("PLN-0001", "item", "Do it.")])
        _, data, _ = phase(self, [path])
        self.assertEqual([i["id"] for i in data["items"] if i["kind"] == "row"], ["ROW-plans-PLN-0001"])
        self.assertEqual([i["id"] for i in data["items"] if i["kind"] == "measure-row"], ["MEAS-plans-M-01"])
        measure = next(i for i in data["items"] if i["id"] == "MEAS-plans-M-01")
        self.assertEqual(measure["rests_on"][0]["id"], "LIM-0001")

    def test_two_documents_give_rows_unless_rows_from_says_which(self):
        plan, _ = mixed(self)
        task, _ = document(self, "s2t", [("T-01", "task", "Do the first thing.", MEASURE), ("O-01", "objective", "An objective.")])
        code, data, text = phase(self, [plan, task])
        self.assertEqual(sorted(i["id"] for i in data["items"] if i["kind"] == "row"),
                         ["ROW-plans-PLN-0001", "ROW-plans-STEP-0001", "ROW-s2t-T-01"])
        said = next(a for a in data["assumptions"] if a["id"] == "A-rows")
        self.assertIn("plans, s2t", said["text"])
        self.assertIn("counted twice", said["text"])
        self.assertNotIn("arguments", data)
        code, only, text = phase(self, [plan, task, "--rows-from", "plans"])
        self.assertEqual(code, 0)
        self.assertEqual(sorted(i["id"] for i in only["items"] if i["kind"] == "row"), ["ROW-plans-PLN-0001", "ROW-plans-STEP-0001"])
        self.assertEqual(only["arguments"], {"rows_from": ["plans"]})
        self.assertIn("Arguments: rows_from: plans.", text)
        self.assertEqual([i["id"] for i in only["items"] if i["kind"] == "measure-row"], ["MEAS-s2t-M-01"])   # a measure still comes from every document
        self.assertNotIn("A-rows", [a["id"] for a in only["assumptions"]])
        self.assertEqual(phase(self, [task, plan, "--rows-from", "plans", "--rows-from", "plans"])[1], only)    # order and repeats change no byte
        self.assertEqual(phasedoc.check(write(tmp(self), phasedoc.file_name("eval", T1), text), [plan, task]), ([], []))

    def test_rows_from_a_module_that_gave_no_row_is_a_gap_and_a_bad_token_is_exit_2(self):
        plan, _ = mixed(self)
        _, data, _ = phase(self, [plan, "--rows-from", "learn"])
        self.assertTrue([i for i in data["items"] if i["kind"] == "row"] == [])
        self.assertIn("learn", next(g for g in data["gaps"] if g["id"] == "GAP-rowsfrom")["text"])
        self.assertEqual(inproc(["phase", plan, "--rows-from", "no way"])[0], 2)

    def test_the_example_plan_has_limits_and_a_criteria_item_that_give_no_row(self):
        plan = phasedoc.parse(EXAMPLES / "cycle1" / "PLANS_20261201T090000Z.md")[0]
        guide = phasedoc.parse(EXAMPLES / "cycle1" / "EVAL_20261210T090000Z.md")[0]
        self.assertEqual([i["kind"] for i in plan["items"]].count("limit"), 3)
        self.assertEqual([i["kind"] for i in plan["items"]].count("criteria"), 1)
        self.assertEqual(len([i for i in guide["items"] if i["kind"] == "row"]), 10)
        self.assertFalse([i for i in guide["items"] if "LIM-" in i["id"] or "CRT-" in i["id"]])


class TheHashIsTheItems(Base):
    def setUp(self):
        self.plan, self.data = mixed(self)
        self.code, self.guide, self.text = phase(self, [self.plan])
        self.guide_path = write(tmp(self), phasedoc.file_name("eval", T1), self.text)

    def test_the_blank_ledger_has_the_items_hash_and_the_guide_rows_hash_apart(self):
        item = next(i for i in self.data["items"] if i["id"] == "STEP-0001")
        row = next(i for i in self.guide["items"] if i["id"] == "ROW-plans-STEP-0001")
        blank = inproc(["ledger", "new", self.guide_path])[1]
        found = next(r for r in __import__("tomllib").loads(blank)["row"] if r["row"] == "ROW-plans-STEP-0001")
        self.assertEqual((found["item_sha256"], found["row_sha256"]), (item["sha256"], row["sha256"]))
        self.assertNotEqual(item["sha256"], row["sha256"])

    def test_check_reads_row_and_row_sha256_against_the_guide_and_item_sha256_against_the_plan(self):
        blank = inproc(["ledger", "new", self.guide_path])[1]
        filled = re.sub(r'(?m)^score = ""', 'score = "unknown"', blank)
        filled = re.sub(r'(?m)^intent = ""', 'intent = "cannot tell"', filled)
        filled = re.sub(r'(?m)^intent_why = ""', 'intent_why = "no intent was handed in"', filled).replace('by = "person:"', 'by = "person:lead"') \
            .replace('made_at = ""', 'made_at = "2026-12-11T10:00:00Z"')
        ledger_path = write(tmp(self), "ledger.toml", filled)
        self.assertEqual(inproc(["check", ledger_path, self.guide_path, "--plan", self.plan]), (0, "complete\n", ""))
        # the plan reads differently now: a note, never a form problem
        other, _ = document(self, "plans", [("PLN-0001", "item", "Do the first thing, twice."), ("STEP-0001", "step", "Do a step.")])
        code, out, err = inproc(["check", ledger_path, self.guide_path, "--plan", other])
        self.assertEqual(code, 3)
        self.assertIn("ROW-plans-PLN-0001: the item reads differently now from when it was scored", err)
        self.assertNotIn("STEP-0001: the item reads", err)
        # a row's own hash edited in a ledger of the same guide is a form problem
        edited = filled.replace(next(i for i in self.guide["items"] if i["id"] == "ROW-plans-STEP-0001")["sha256"], "0" * 64)
        code, out, _ = inproc(["check", write(tmp(self), "edited.toml", edited), self.guide_path, "--json"])
        self.assertEqual(code, 1)
        self.assertIn("row_sha256", out)

    def test_the_item_hash_is_in_the_row_and_in_nothing_a_reader_sees(self):
        row = next(i for i in self.guide["items"] if i["id"] == "ROW-plans-STEP-0001")
        self.assertEqual(row["detail"], next(i for i in self.data["items"] if i["id"] == "STEP-0001")["sha256"])
        self.assertNotIn(row["detail"], phasedoc.text_above(self.text))

    def test_a_measure_row_carries_the_hash_of_the_item_that_carries_the_measure(self):
        path, data = document(self, "plans", [("LIM-0001", "limit", "At most three a week.", MEASURE)])
        _, guide, text = phase(self, [path])
        self.assertEqual(next(i for i in guide["items"] if i["kind"] == "measure-row")["detail"], data["items"][0]["sha256"])

    def test_the_shipped_examples_are_checked_against_their_plans(self):
        for cycle, name, plan in (("cycle1", "EVAL_20261210T090000Z.md", "PLANS_20261201T090000Z.md"),
                                  ("cycle2", "EVAL_20261217T090000Z.md", "PLANS_20261215T090000Z.md")):
            self.assertEqual(inproc(["check", EXAMPLES / cycle / "ledger-filled.toml", EXAMPLES / cycle / name,
                                     "--plan", EXAMPLES / cycle / plan]), (0, "complete\n", ""))


class OneGapManyItems(Base):
    def test_rows_with_nothing_and_measures_with_no_value_are_one_gap_each_and_still_sit_under_their_lanes(self):
        path, _ = document(self, "plans", [(f"PLN-{n:04d}", "item", f"Do thing {n}.", {**MEASURE, "id": f"M-{n:02d}"} if n < 4 else None)
                                           for n in range(1, 7)])
        _, data, text = phase(self, [path])
        gaps = {g["id"]: g for g in data["gaps"]}
        self.assertEqual(gaps["GAP-none"]["text"], "no outcome was handed in for these rows")
        self.assertEqual(len(gaps["GAP-none"]["items"]), 6)
        self.assertEqual(gaps["GAP-novalue"]["text"], "no value was recorded for these measures")
        self.assertEqual(gaps["GAP-novalue"]["items"], ["MEAS-plans-M-01", "MEAS-plans-M-02", "MEAS-plans-M-03"])
        self.assertEqual({i["lane"] for i in data["items"] if i["kind"] == "row"}, {"Nothing handed in"})
        self.assertEqual({i["lane"] for i in data["items"] if i["kind"] == "measure-row"}, {"No value recorded"})
        self.assertEqual([g["id"] for g in data["gaps"]].count("GAP-none"), 1)
        persons = [r for r in data["for_a_person"] if r["id"] == "GAP-none"]
        self.assertEqual(persons[0]["items"], gaps["GAP-none"]["items"])
        self.assertIn("MEAS-plans-M-03", text.split("## 2.")[1].split("## 3.")[0])      # every item is printed: nothing is cut for length


class Layout(Base):
    def test_each_tables_lines_are_directly_under_that_table(self):
        for cycle, name in (("cycle1", "EVAL_20261210T090000Z.md"), ("cycle2", "EVAL_20261217T090000Z.md")):
            text = (EXAMPLES / cycle / name).read_text(encoding="utf-8")
            work = text.split("## 3.")[1].split("### How to read this")[0]
            under = lines_under_tables(text)
            self.assertTrue(any(any("MEAS-s2t-M-01: Outcome" in line for line in after) for after in under), cycle)
            # the measure's line is above the heading of the next lane
            self.assertLess(work.index("MEAS-s2t-M-01: Outcome"), work.index("*No value recorded*"))
            # no ID line sits under a table that does not hold that ID
            for table_lines in re.split(r"(?m)^(?=\*\*|\*[A-Z])", work):
                for line in re.findall(r"(?m)^((?:ROW|MEAS|OBJ)-[^:]+): ", table_lines):
                    self.assertIn(f"| {line} |", table_lines, f"{cycle}: {line}")


class HelpCataloguesAndForms(Base):
    def test_phase_help_prints_usage_and_exits_0_and_makes_nothing(self):
        out = tmp(self)
        code, said, err = inproc(["phase", "--help"])
        self.assertEqual((code, err), (0, ""))
        self.assertIn("usage: eval phase", said)
        self.assertIn("--rows-from", said)
        self.assertEqual(list(out.iterdir()), [])

    def test_a_catalogue_handed_in_positionally_is_not_a_fault(self):
        plan, _ = mixed(self)
        snapshot = write(tmp(self), "catalogue.json", {"schema": "library-catalogue/1", "library": "hunt", "version": "0.1.0",
                                                       "items": [{"id": "T1059", "text": "a technique"}]})
        base = phase(self, [plan])
        code, data, _ = phase(self, [plan, snapshot])
        self.assertEqual(code, base[0])
        self.assertTrue(any(r["name"] == "catalogue.json" and r["kind"] == "catalogue" for r in data["built_from"]))
        self.assertFalse([r for r in data["unused"] if r["fault"]])

    def test_the_outcome_and_issue_forms_fill_themselves_in_from_the_document(self):
        plan, data = mixed(self)
        item = next(i for i in data["items"] if i["id"] == "STEP-0001")
        code, form, _ = inproc(["outcome", "new", plan, "STEP-0001"])
        self.assertEqual(code, 0)
        self.assertRegex(form, r'(?m)^id = "out-[0-9a-f]{8}"')
        self.assertIn(f'sha256 = "{item["sha256"]}"', form)
        self.assertIn(f'document = "{data["sha256"]}"', form)
        self.assertNotIn(records.NOT_ACTED_ON, form)
        self.assertRegex(inproc(["issue", "new", plan, "STEP-0001"])[1], r'(?m)^id = "iss-[0-9a-f]{8}"')
        said = inproc(["outcome", "new", plan, "LIM-0001"])[1]              # a limit is not something an outcome is written against
        self.assertTrue(said.startswith(f"# {records.NOT_ACTED_ON}\n"))

    def test_a_done_differently_outcome_is_laid_beside_its_row_exactly_as_written(self):
        c = self.case(outcomes=())
        c.outcome(3, "done-differently", "Disabled first, not removed.")
        _, data, text = phase(self, c.inputs)
        row = next(i for i in data["items"] if i["id"] == "ROW-plans-PLN-0003")
        self.assertEqual([(r["label"], r["text"]) for r in row["beside"] if r["label"] == "Outcome"],
                         [("Outcome", "done-differently: Disabled first, not removed.")])
        self.assertNotIn("planner", text)                                   # EVAL adds no reading of it (E6 is the planner's)


class Lessons(Base):
    """E1, for a module that applies nothing: a lesson for EVAL is a proposed note and a person's accept leaves it waiting."""

    def lesson(self):
        item = phasedoc.new_item("PRP-0001", "proposal", "Look again at how the rows are scored.", state="proposed", for_="eval", asks="change", carried=True)
        row = {"id": "PRP-0001", "item": None, "change": "added", "text": item["text"], "carried": True,
               "cause": {"kind": "proposal", "input": "1" * 64, "id": "p-1", "name": "proposal.toml"}}
        text = phasedoc.make({"library": "learn", "version": "0.1.0", "case": "C-1", "made_at": T1, "headline": "One lesson.", "built_from": [],
                              "revised_from": None, "items": [item], "assumptions": [], "gaps": [], "changes": [], "proposed": [row],
                              "asked": [], "answers": [], "read": [], "unused": [], "suggested_timing": []}, strict=False)
        return write(tmp(self), phasedoc.file_name("learn", T1), text), phasedoc.parse(write(tmp(self), "x.md", text))[0]["items"][0]

    def decision(self, item, verdict, by, name):
        form = records.form("decision", library="learn", id=item["id"], sha256=item["sha256"])
        form = form.replace('id = ""   # a plain token', f'id = "{name}"   # a plain token', 1).replace('decision = ""', f'decision = "{verdict}"') \
            .replace('reason = ""', 'reason = "r"').replace('by = "person:"', f'by = "{by}"').replace('made_at = ""', f'made_at = "{T2}"')
        return write(tmp(self), f"{name}.toml", form)

    def test_a_lesson_is_a_proposed_note_and_each_decision_is_read(self):
        c = self.case()
        lesson, item = self.lesson()
        _, first, text = phase(self, [*c.inputs, lesson])
        sha = phasedoc.parse(lesson)[0]["sha256"]
        self.assertEqual([r for r in first["read"] if r["kind"] == "lesson"], [{"kind": "lesson", "input": sha, "id": "PRP-0001", "effect": "proposed"}])
        self.assertEqual(len(first["proposed"]), 1)
        self.assertEqual(first["proposed"][0]["cause"], {"kind": "lesson", "input": sha, "id": "PRP-0001", "name": lesson.name})
        self.assertEqual(first["changes"], [])
        self.assertIn("### Proposed, not applied", text)
        out = tmp(self)
        inproc(["phase", *c.inputs, lesson, "--case", "C-1", "--made-at", T1, "--out", out])
        mine = out / phasedoc.file_name("eval", T1)
        accept = self.decision(item, "accept", "person:lead", "d-accept")
        _, second, _ = phase(self, [*c.inputs, lesson, accept, mine], T2)
        self.assertEqual(len(second["proposed"]), 1)                                    # EVAL cannot apply it: the note waits
        self.assertEqual({(r["kind"], r["effect"]) for r in second["read"] if r["id"] in ("PRP-0001", "d-accept")},
                         {("lesson", "nothing-to-change"), ("decision", "nothing-to-change")})
        model = self.decision(item, "accept", "model:helper", "d-model")
        _, third, _ = phase(self, [*c.inputs, lesson, model, mine], T2)
        self.assertEqual([r["effect"] for r in third["read"] if r["id"] == "d-model"], ["counts-for-nothing"])
        self.assertEqual(len(third["proposed"]), 1)
        reject = self.decision(item, "reject", "person:lead", "d-reject")
        code, fourth, _ = phase(self, [*c.inputs, lesson, reject, mine], T2)
        self.assertEqual((fourth["proposed"], [r["effect"] for r in fourth["read"] if r["id"] == "PRP-0001"]), ([], ["rejected"]))
        self.assertEqual([(r["change"], r["cause"]["kind"], r["also"][0]["kind"]) for r in fourth["changes"]], [("retired", "decision", "lesson")])

    def attention(self, asks):
        kw = {"asks": asks} if asks else {}
        item = phasedoc.new_item("LEAD-0001", "lead", "Look at the order of the lanes.", state="current", for_="eval", **kw)
        text = phasedoc.make({"library": "learn", "version": "0.1.0", "case": "C-1", "made_at": T1, "headline": "One lead.", "built_from": [],
                              "revised_from": None, "items": [item], "assumptions": [], "gaps": [], "changes": [], "proposed": [],
                              "asked": [], "answers": [], "read": [], "unused": [], "suggested_timing": []}, strict=False)
        return write(tmp(self), phasedoc.file_name("learn", T1), text)

    def test_an_item_for_attention_is_one_noted_row_and_proposes_nothing(self):
        c = self.case()
        for asks, assumed in (("attention", False), (None, True)):
            with self.subTest(asks=asks):
                lesson = self.attention(asks)
                code, data, text = phase(self, [*c.inputs, lesson])
                self.assertEqual(code, 0)
                sha = phasedoc.parse(lesson)[0]["sha256"]
                self.assertEqual([r for r in data["read"] if r["kind"] == "lesson"],
                                 [{"kind": "lesson", "input": sha, "id": "LEAD-0001", "effect": "noted", "from": "learn",
                                   "text": "Look at the order of the lanes."}])
                self.assertEqual((data["proposed"], data["changes"]), ([], []))
                self.assertIn("### For your attention", text)
                self.assertIn("learn LEAD-0001: Look at the order of the lanes.", text)
                self.assertEqual([a["id"] for a in data["assumptions"] if a["stands_for"] == phasedoc.NO_ASKS], ["A-asks"] if assumed else [])
                self.assertEqual(phasedoc.check(write(tmp(self), phasedoc.file_name("eval", T1), text), [*c.inputs, lesson]), ([], []))

    def test_a_learn_document_with_nothing_for_eval_is_one_row(self):
        c = self.case()
        item = phasedoc.new_item("PRP-0001", "proposal", "Look again at the order.", state="proposed", for_="plans", carried=True)
        text = phasedoc.make({"library": "learn", "version": "0.1.0", "case": "C-1", "made_at": T1, "headline": "One.", "built_from": [],
                              "revised_from": None, "items": [item], "assumptions": [], "gaps": [], "changes": [], "proposed": [],
                              "asked": [], "answers": [], "read": [], "unused": [], "suggested_timing": []}, strict=False)
        path = write(tmp(self), phasedoc.file_name("learn", T1), text)
        _, data, _ = phase(self, [*c.inputs, path])
        self.assertEqual([r["effect"] for r in data["read"] if r["kind"] == "lesson"], ["none-for-this-module"])
        self.assertEqual(data["proposed"], [])


if __name__ == "__main__":
    unittest.main()
