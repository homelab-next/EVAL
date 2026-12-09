"""The phase spec, row by row: what `eval phase` lays out, beside what, and that it scores nothing."""
import json
import re
import unittest

from evallib import guide, scoring
from evallib.spine import phasedoc
from .support import EXAMPLES, T1, T2, Base, Case, inproc, phase, tmp, write

TASKING = EXAMPLES / "cycle1" / "tasking-1.json"


def rows(data):
    return {i["id"]: i for i in data["items"] if i["kind"] == "row"}


def shown(item):
    return {r["label"]: r["text"] for r in item.get("shown", [])}


def beside_rows(data, row):
    """The `beside` rows of a row: {label, text, input, id?}."""
    return next(i for i in data["items"] if i["id"] == row).get("beside", [])


def beside(data, row, label=None):
    """What was handed in for a row, as `Label: text`; none where the row says nothing was."""
    return [f"{r['label']}: {r['text']}" for r in beside_rows(data, row) if r["label"] != "Handed in" and label in (None, r["label"])]


def tasking(test, **over):
    doc = json.loads(TASKING.read_text(encoding="utf-8"))
    doc.update(over)
    return write(tmp(test), "tasking.json", doc)


class Rows(Base):
    def setUp(self):
        self.c = self.case()
        self.code, self.data, self.text = phase(self, self.c.inputs)

    def test_one_row_per_planned_item_with_its_library_id_and_text(self):
        self.assertEqual(self.code, 0)
        found = rows(self.data)
        self.assertEqual(sorted(found), [f"ROW-plans-PLN-{n:04d}" for n in range(1, 11)])
        for n, text in enumerate(self.c.texts, 1):
            row = found[f"ROW-plans-PLN-{n:04d}"]
            self.assertEqual((row["text"], row["state"], row.get("carried")), (text, "current", True))
            self.assertEqual(row["rests_on"][0], {"input": self.c.plan_data["sha256"], "id": f"PLN-{n:04d}"})
            self.assertEqual(row["for"], "plans")                    # `for` (D7), in the hash; no shown label `For`
            self.assertNotIn("For", shown(row))
            self.assertNotIn("Handed in", shown(row))             # what was handed in is beside the row, not in its hash

    def test_rows_are_grouped_under_the_library_they_come_from(self):
        self.assertEqual({r.get("group") for r in rows(self.data).values()}, {"From plans"})
        self.assertIn("**From plans**", self.text)

    def test_an_outcome_is_laid_beside_the_row_it_names_and_says_same(self):
        rows = beside_rows(self.data, "ROW-plans-PLN-0001")
        self.assertEqual([(r["label"], r["text"]) for r in rows if r["label"] in ("Outcome", "Evidence", "Issue")],
                         [("Outcome", "done"), ("Evidence", "none named")])
        self.assertEqual([(r["label"], r["text"]) for r in rows if r["label"] not in ("Outcome", "Evidence", "Issue")],
                         [("Request", "Planned item number 1 is carried out."), ("Output", "done; evidence: none")])
        for r in [r for r in rows if r["label"] in ("Outcome", "Evidence")]:                                    # the input's hash: the outcome's own row in built_from's folder
            self.assertRegex(r["input"], "^[0-9a-f]{64}$")
            self.assertRegex(r["id"], "^out-[0-9a-f]{8}$")      # the form fills its own id in (E9)
        reworded = beside(self.data, "ROW-plans-PLN-0001", "Outcome")
        self.assertNotIn("reworded", reworded[0])

    def test_the_evidence_the_outcome_names_is_named(self):
        self.c.outcome(1, "done", evidence=["checklist:list-1", "a" * 64])
        _, data, _ = phase(self, self.c.inputs)
        text = beside(data, "ROW-plans-PLN-0001", "Evidence")[0]
        self.assertEqual(text, "Evidence: checklist:list-1, 1 hash")
        self.assertNotIn("a" * 64, text)

    def test_a_row_with_nothing_handed_in_is_in_its_own_lane_and_is_a_gap_for_a_person(self):
        """The lane is not in the hash: when an outcome arrives the row is unchanged as an item."""
        for n in (9, 10):
            row = f"ROW-plans-PLN-{n:04d}"
            self.assertEqual([r["label"] for r in beside_rows(self.data, row)], ["Request"])     # 17.12.36: nothing was handed in about the work; only the plan's own words
            line = next(x for x in self.text.split("### How to read this")[0].split("## 3.")[1].split("\n") if x.startswith(f"{row}: "))
            self.assertNotIn("Outcome", line)                                       # the plan's own words only: nothing about what was done
            self.assertEqual(next(i for i in self.data["items"] if i["id"] == row)["lane"], "Nothing handed in")
        self.assertEqual(self.text.count("*Nothing handed in*"), 1)
        self.assertNotIn("*Nothing handed in*", "".join(self.text.split("\n**From plans**")[1].split("*Nothing handed in*")[0]))
        gaps = {g["id"]: g for g in self.data["gaps"]}
        self.assertEqual(gaps["GAP-none"]["for"], "person")
        self.assertEqual(gaps["GAP-none"]["text"], "nothing was handed in for these rows")
        self.assertEqual(gaps["GAP-none"]["items"], ["ROW-plans-PLN-0009", "ROW-plans-PLN-0010"])      # ONE gap, many items
        section5 = self.text.split("## 5. Gaps")[1].split("## 6.")[0]
        self.assertNotIn("GAP-none", section5)             # a gap for a person is listed once, in section 2
        persons = len([g for g in self.data["gaps"] if g["for"] == "person"])
        self.assertIn(f'{persons} gap(s) for a person are listed under "Needs a person".', section5)
        self.assertEqual([g for g in self.data["gaps"] if g["for"] != "person"], [])      # section 5 lists only gaps not for a person

    def test_an_issue_is_laid_beside_its_row_and_one_with_no_item_is_a_gap_of_its_phase(self):
        self.assertTrue(any(t.startswith("Issue: blocked:") for t in beside(self.data, "ROW-plans-PLN-0004")))
        gap = next(g for g in self.data["gaps"] if g["id"].startswith("GAP-issue-plans-"))
        self.assertIn("no item (unclear)", gap["text"])
        self.assertEqual((gap["for"], gap.get("carried")), ("person", True))

    def test_a_reworded_item_still_has_its_outcome_beside_it_marked_reworded(self):
        texts = list(self.c.texts)
        texts[2] = "Planned item number 3 is carried out, twice."
        newer = Case(self, texts=texts, outcomes=())
        old_sha = self.c.sha["PLN-0003"]
        newer.outcome(3, "done-differently", "Done a different way.", sha=old_sha)
        _, data, _ = phase(self, [newer.plan, newer.outcomes])
        line = beside(data, "ROW-plans-PLN-0003", "Outcome")
        self.assertEqual(len(line), 1)
        self.assertIn("done-differently, reworded since", line[0])
        # with the older plan handed in, what it was written against is shown
        _, data, _ = phase(self, [newer.plan, self.c.plan, newer.outcomes])
        self.assertIn("(written against: Planned item number 3 is carried out.)", beside(data, "ROW-plans-PLN-0003", "Outcome")[0])

    def test_an_outcome_for_an_item_no_document_holds_is_a_gap_and_makes_no_row(self):
        form = self.c.outcome(10, "done")
        text = form.read_text(encoding="utf-8").replace("PLN-0010", "PLN-0099")
        write(self.c.outcomes, "outcome-99.toml", text)
        _, data, _ = phase(self, self.c.inputs)
        self.assertTrue(any("PLN-0099" in g["text"] and "no document handed in holds" in g["text"] for g in data["gaps"]))
        self.assertNotIn("ROW-plans-PLN-0099", rows(data))

    def test_success_is_not_a_constant_and_detail_is_never_printed(self):
        for row in rows(self.data).values():
            self.assertNotIn("Success", shown(row))          # a row has no measure: there is nothing to state
            self.assertEqual(row.get("shown", []), [])             # `For` is `for`; the group heading names the module
            self.assertEqual(row["detail"], self.c.sha[row["rests_on"][0]["id"]])         # `detail` is the scored item's own hash, nothing else
        work = phasedoc.text_above(self.text).split("### How to read this")[0]
        self.assertNotIn("as worded", work)
        self.assertNotIn("Success", work)
        self.assertNotIn("handed in: ", work)

    def test_the_words_and_rules_are_a_legend_after_the_work(self):
        words = [i for i in self.data["items"] if i["kind"] == "word"]
        self.assertEqual(len(words), 18)
        self.assertEqual({i["id"]: i["text"] for i in words}, {scoring.word_id(k, w): m for k in scoring.KINDS for w, m in scoring.WORDS[k]})
        self.assertEqual([i["id"] for i in self.data["items"] if i["kind"] == "rule"], [f"RULE-{n:02d}" for n in range(1, 12)])
        self.assertTrue(all(i.get("legend") is True for i in self.data["items"] if i["kind"] in ("word", "rule")))
        self.assertFalse(any(i.get("legend") for i in self.data["items"] if i["kind"] not in ("word", "rule")))
        above, legend = self.text.split("### How to read this")
        self.assertEqual(above.count("**word**"), 0)
        self.assertIn("ROW-plans-PLN-0010", above)
        self.assertNotIn("ROW-plans", legend.split("## 4.")[0])
        self.assertEqual(phasedoc.legend_lines(self.text), len(("### How to read this" + legend.split("## 4.")[0]).split("\n")) - 1)
        for word, _ in scoring.WORDS["item"]:
            self.assertEqual(self.text.count(f"| WORD-item-{word} |"), 1)
        self.assertEqual(scoring.words("item"), ("done", "done-differently", "partly", "not-done", "not-applicable", "unknown"))
        self.assertEqual(scoring.words("measure"), ("met", "not-met", "no-value", "no-target"))
        self.assertEqual(scoring.words("objective"), ("met", "partly-met", "not-met", "unknown"))

    def test_needs_a_person_lists_the_scoring_and_every_gap_a_person_could_close(self):
        needs = {r["id"] for r in self.data["for_a_person"]}
        self.assertIn("GAP-score", needs)
        self.assertEqual(needs, {g["id"] for g in self.data["gaps"] if g["for"] == "person"})
        section = self.text.split("## 2. Needs a person")[1].split("## 3.")[0]
        self.assertIn("Score the ledger", section)

    def test_the_text_is_rendered_from_the_data(self):
        self.assertEqual(phasedoc.text_hash(phasedoc.text_above(self.text)), self.data["text_sha256"])
        self.assertEqual(self.data["sha256"], phasedoc.data_hash(self.data))
        self.assertEqual(self.data["library"], "eval")

    def test_the_length_is_reported_and_no_marking_is_dropped_to_meet_it(self):
        """Two screens is a note (R12), never a reason to leave out what the scorer must be told: the checker says the count."""
        lines = phasedoc.screen_lines(self.text)
        problems, notes = phasedoc.check(write(tmp(self), "EVAL_20261210T090000Z.md", self.text), self.c.inputs)
        self.assertEqual(problems, [])
        self.assertEqual(bool(notes), lines > 2 * 40, (lines, notes))
        if notes:
            self.assertIn(f"sections 1 to 5 take {lines} lines", notes[0])
        self.assertGreater(phasedoc.legend_lines(self.text), 40)

    def test_the_first_line_says_who_has_to_score(self):
        self.assertTrue(self.text.startswith("# Scoring guide, 10 rows: EVAL scores nothing;"))


class Measures(Base):
    def setUp(self):
        self.c = self.case()
        self.code, self.data, self.text = phase(self, [*self.c.inputs, TASKING])

    def measures(self):
        return {i["id"]: i for i in self.data["items"] if i["kind"] == "measure-row"}

    def test_one_measure_row_per_measure_with_the_indicator_and_the_target(self):
        found = self.measures()
        self.assertEqual(sorted(found), ["MEAS-s2t-M-01", "MEAS-s2t-M-02", "MEAS-s2t-M-03"])
        self.assertEqual(found["MEAS-s2t-M-01"]["text"], "count at the weekly check")
        self.assertEqual(found["MEAS-s2t-M-01"]["measure"], {"id": "M-01", "kind": "mop", "indicator": "count at the weekly check",
                                                            "target": {"op": "at-least", "value": 5}, "target_in_words": None})
        self.assertEqual(found["MEAS-s2t-M-02"]["measure"]["kind"], "moe")
        self.assertEqual((found["MEAS-s2t-M-02"]["measure"]["target"], found["MEAS-s2t-M-02"]["measure"]["target_in_words"]),
                         (None, "gone within the agreed window"))
        self.assertEqual((found["MEAS-s2t-M-03"]["measure"]["target"], found["MEAS-s2t-M-03"]["measure"]["target_in_words"]), (None, None))
        # Success is stated only where a measure has a target
        self.assertEqual({k: shown(v).get("Success") for k, v in found.items()},
                         {"MEAS-s2t-M-01": "at least 5", "MEAS-s2t-M-02": "gone within the agreed window", "MEAS-s2t-M-03": None})
        self.assertEqual(found["MEAS-s2t-M-01"]["rests_on"][0]["id"], "TK-PLN-0002")

    def test_a_value_is_laid_beside_its_target_in_plain_words_and_never_compared(self):
        c = self.case(outcomes=(1,))
        values = '\n[[values]]\nmeasure = "M-01"\nvalue = 4\nunit = ""\nhow = "counted"\n'
        c.outcome(2, "done", values=values)
        _, data, text = phase(self, [*c.inputs, TASKING])
        self.assertEqual(beside(data, "MEAS-s2t-M-01"), ["Outcome: recorded 4"])
        self.assertIn("MEAS-s2t-M-01: Outcome: recorded 4", text)

    def test_no_value_no_target_and_a_target_in_words_are_each_said_plainly(self):
        self.assertEqual(phasedoc.text_above(self.text).split("### How to read this")[0].count("Handed in: no value was recorded"), 0)       # no such `beside` row (17.12.36)
        self.assertEqual([i["lane"] for i in self.data["items"] if i["kind"] == "measure-row" and "lane" in i], ["No value recorded"] * 3)
        ids = {g["id"]: g for g in self.data["gaps"]}
        self.assertEqual(ids["GAP-targets"]["for"], "person")
        self.assertEqual(ids["GAP-targets"]["items"], ["MEAS-s2t-M-02", "MEAS-s2t-M-03"])
        self.assertEqual((ids["GAP-novalue"]["text"], ids["GAP-novalue"]["items"]),
                         ("no value was recorded for these measures", ["MEAS-s2t-M-01", "MEAS-s2t-M-02", "MEAS-s2t-M-03"]))   # every lane member is listed
        c = self.case(outcomes=(1,))
        c.outcome(2, "done", values='\n[[values]]\nmeasure = "M-02"\nvalue = "six days"\nunit = ""\nhow = "log"\n')
        _, data, _ = phase(self, [*c.inputs, TASKING])
        self.assertEqual(beside(data, "MEAS-s2t-M-02"), ["Outcome: recorded six days"])

    def test_a_value_for_a_measure_no_document_holds_is_a_gap(self):
        c = self.case(outcomes=(1,))
        c.outcome(2, "done", values='\n[[values]]\nmeasure = "M-77"\nvalue = 1\nunit = ""\nhow = "x"\n')
        _, data, _ = phase(self, [*c.inputs, TASKING])
        self.assertTrue(any("measure M-77" in g["text"] for g in data["gaps"]))

    def test_a_measure_on_a_handed_in_item_makes_a_measure_row_too(self):
        measure = {"id": "MEAS-9", "kind": "moe", "indicator": "reports sent", "target": {"op": "at-most", "value": 3},
                   "target_in_words": None}
        item = phasedoc.new_item("PLN-0001", "item", "Send the reports.", rests_on=[], measure=measure)
        plan, _ = phasedoc.prepare({"library": "plans", "version": "0.1.0", "case": "C-1", "made_at": "2026-12-01T09:00:00Z",
                                    "items": [item], "headline": "One.", "built_from": [], "revised_from": None})
        path = write(tmp(self), phasedoc.file_name("plans", "2026-12-01T09:00:00Z"), phasedoc.render(plan))
        _, data, text = phase(self, [path])
        row = next(i for i in data["items"] if i["kind"] == "measure-row")
        self.assertEqual((row["id"], row["measure"], shown(row)["Success"]), ("MEAS-plans-MEAS-9", measure, "at most 3"))
        self.assertEqual(row["rests_on"], [{"input": plan["sha256"], "id": "PLN-0001"}])

    def test_a_measure_that_does_not_say_what_it_measures_has_no_kind_and_a_gap_and_is_never_read_as_mop(self):
        doc = json.loads(TASKING.read_text(encoding="utf-8"))
        doc["measures"] = [{"id": "M-09", "indicator": "reports sent", "target": "at least 2"},
                           {"id": "M-10", "kind": "other", "indicator": "calls made"}]
        path = write(tmp(self), "tasking.json", doc)
        _, data, text = phase(self, [*self.c.inputs, path])
        found = {i["id"]: i for i in data["items"] if i["kind"] == "measure-row"}
        self.assertEqual({k: v["measure"]["kind"] for k, v in found.items()}, {"MEAS-s2t-M-09": None, "MEAS-s2t-M-10": None})
        said = {g["text"]: g for g in data["gaps"] if g["id"] == "GAP-kind"}
        self.assertEqual(list(said), ["a measure does not say whether it measures performance or effectiveness"])
        self.assertEqual(list(said.values())[0]["items"], ["MEAS-s2t-M-09", "MEAS-s2t-M-10"])
        self.assertTrue(all(g["for"] == "person" for g in said.values()))
        problems, notes = phasedoc.check(write(tmp(self), "EVAL_20261210T090000Z.md", text), [*self.c.inputs, path])
        self.assertEqual(problems, [])
        self.assertTrue(all("more than two screens" in n for n in notes), notes)     # the lane headings of a table that is split cost lines
        self.assertFalse([g for g in data["gaps"] if g["id"].startswith("GAP-kind-") and "M-01" in g["text"]])    # a measure with a kind has none
        self.assertEqual(guide.tasking_measures({"measures": [{"id": "M-1", "indicator": "x"}]})[0]["kind"], None)

    def test_a_target_is_read_as_a_number_an_op_or_words(self):
        self.assertEqual([guide.measure_target(t) for t in ("at least 5", "at most 2", "exactly 7", "9", 4, "2.5", "more than 3", "", None)],
                         [({"op": "at-least", "value": 5}, None), ({"op": "at-most", "value": 2}, None),
                          ({"op": "equals", "value": 7}, None), (9, None), (4, None), (None, "2.5"), (None, "more than 3"),
                          (None, None), (None, None)])

    def test_every_row_and_measure_row_is_beside_something_or_under_a_nothing_lane(self):
        for data in (self.data, phase(self, [self.case().plan, TASKING])[1], phase(self, [*self.c.inputs, TASKING])[1]):
            for item in data["items"]:
                if item["kind"] == "row":
                    self.assertTrue(any(r["label"] in ("Outcome", "Evidence", "Issue") for r in item.get("beside", []))
                                    or item.get("lane") in ("Nothing handed in", "Already done by record"), item["id"])
                elif item["kind"] == "measure-row":
                    self.assertTrue(any(r["label"] == "Outcome" for r in item.get("beside", [])) or item.get("lane") == "No value recorded", item["id"])

    def test_a_measure_that_gains_a_value_leaves_its_lane_and_is_unchanged_as_an_item(self):
        c = self.case(outcomes=(1,))
        _, first, _ = phase(self, [*c.inputs, TASKING])
        c.outcome(2, "done", values='\n[[values]]\nmeasure = "M-02"\nvalue = 4\nunit = ""\nhow = "counted"\n')
        _, second, text = phase(self, [*c.inputs, TASKING])
        one, two = (next(i for i in d["items"] if i["id"] == "MEAS-s2t-M-02") for d in (first, second))
        self.assertEqual((one["lane"], "lane" in two, one["sha256"]), ("No value recorded", False, two["sha256"]))
        self.assertEqual([c for c in second["changes"] if c["item"] == "MEAS-s2t-M-02"], [])

    def test_an_objective_row_is_scored_by_a_person_who_has_read_its_rows(self):
        obj = next(i for i in self.data["items"] if i["kind"] == "objective")
        self.assertEqual((obj["id"], obj.get("shown", []), obj["for"]), ("OBJ-s2t-O-01", [], "s2t"))
        self.assertIn("RULE-04", [i["id"] for i in self.data["items"] if i["kind"] == "rule"])     # a person scores it: said in the legend

    def test_a_strat2task_outcome_gives_a_value_too(self):
        out = write(tmp(self), "s2t-outcome.json", {"schema": "s2t-outcome/1", "library": "s2t", "version": "0.1.0",
                                                    "measures": [{"id": "M-01", "value": 7}]})
        _, data, _ = phase(self, [*self.c.inputs, TASKING, out])
        rows = beside_rows(data, "MEAS-s2t-M-01")
        self.assertEqual([(r["label"], r["text"], r.get("id")) for r in rows], [("Outcome", "recorded 7", None)])


class ConcernsAndUnder(Base):
    def test_concerns_and_under_on_a_handed_in_item_are_read_and_carry_no_string_convention(self):
        """EVAL does not need `concerns` or `under`: it reads the plan (the spine checks both), shows no `Concerns` column and keeps
        nothing in `detail`."""
        c = self.case()
        items = [phasedoc.new_item("PLN-0001", "item", "Review the list.", rests_on=[]),
                 phasedoc.new_item("PLN-0002", "item", "Record the owners.", rests_on=[], group="PLN-0001", concerns=["access list"],
                                   under=["PLN-0001"])]
        plan, _ = phasedoc.prepare({"library": "plans", "version": "0.1.0", "case": "C-1", "made_at": "2026-12-01T09:00:00Z",
                                    "items": items, "headline": "Two.", "built_from": [], "revised_from": None})
        path = write(c.dir, "PLANS_20261201T090000Z.md", phasedoc.render(plan))
        code, data, text = phase(self, [path])
        self.assertEqual(code, 0)
        found = rows(data)
        self.assertEqual(sorted(found), ["ROW-plans-PLN-0001", "ROW-plans-PLN-0002"])
        for row in found.values():
            self.assertNotIn("concerns", row)
            self.assertNotIn("under", row)
            self.assertRegex(row["detail"], "^[0-9a-f]{64}$")            # only the scored item's own hash: no string convention
        self.assertNotIn("Concerns", phasedoc.text_above(text))
        self.assertEqual(phasedoc.check(write(tmp(self), "EVAL_20261210T090000Z.md", text), [path]), ([], []))
        self.assertFalse([i for i in data["items"] if "detail" in i and i["kind"] not in ("row", "measure-row", "objective")])


class NoScore(Base):
    SCORED = re.compile(r'(?m)^\s*score\s*=\s*"[a-z-]+"|"score"\s*:|\bscore:\s*"?[a-z-]+|last time')

    def outputs(self, c):
        out = [phase(self, c.inputs), phase(self, [c.plan]), phase(self, [*c.inputs, TASKING]), phase(self, [])]
        return [data and json.dumps(data) for _, data, _ in out] + [text for _, _, text in out]

    def test_no_output_of_phase_holds_a_filled_score(self):
        for output in self.outputs(self.case()):
            found = self.SCORED.search(output or "")
            self.assertIsNone(found, found and found.group(0))

    def test_the_only_score_words_beside_a_row_are_last_times_carried_text(self):
        c = self.case()
        _, data, _ = phase(self, c.inputs)
        self.assertFalse([i for i in data["items"] if i["kind"] == "before"])


class Lanes(Base):
    def test_a_row_that_later_gains_an_outcome_is_unchanged_as_an_item(self):
        """The lane is outside the hash (D6): `Nothing handed in` goes when an outcome arrives; the item is the same, and no change is made."""
        bare = self.case(outcomes=())
        _, first, _ = phase(self, [bare.plan])
        self.assertEqual({i["lane"] for i in first["items"] if i["kind"] == "row"}, {"Nothing handed in"})
        bare.outcome(1, "done")
        _, second, _ = phase(self, [bare.plan, bare.outcomes])
        one, two = (next(i for i in d["items"] if i["id"] == "ROW-plans-PLN-0001") for d in (first, second))
        self.assertEqual((one["sha256"], "lane" in two), (two["sha256"], False))
        self.assertEqual({k: v for k, v in one.items() if k not in ("lane", "beside")}, {k: v for k, v in two.items() if k != "beside"})
        self.assertEqual(second["changes"], [])
        text = phasedoc.text_above(phase(self, [bare.plan, bare.outcomes])[2])
        self.assertIn("*Nothing handed in*", text)
        self.assertLess(text.index("ROW-plans-PLN-0001"), text.index("*Nothing handed in*"))     # something handed in first, then the lane

    def test_each_row_is_for_the_module_whose_item_it_scores_and_no_label_repeats_it(self):
        code, data, text = phase(self, [self.case().plan])
        for item in (i for i in data["items"] if i["kind"] == "row"):
            self.assertEqual(item["for"], "plans")
            self.assertNotIn("For", [r["label"] for r in item.get("shown", [])])
        self.assertNotIn("| For |", text)
        # `for` is in the hash: the same plan item for another module would be another item
        self.assertNotEqual(phasedoc.item_sha256({**data["items"][0], "for": "path"}), data["items"][0]["sha256"])

    def test_a_table_has_at_most_four_shown_columns_and_success_only_with_a_target(self):
        _, data, text = phase(self, [*self.case().inputs, TASKING])
        for item in data["items"]:
            labels = [r["label"] for r in item.get("shown", [])]
            self.assertLessEqual(len(labels), 4)
            self.assertEqual("Success" in labels, item["kind"] == "measure-row" and bool(item["measure"].get("target") is not None
                                                                                       or item["measure"].get("target_in_words")))

    def test_a_plan_lane_already_done_by_record_is_shown_with_the_plans_record_and_is_no_score(self):
        c = self.case(outcomes=())
        record = "a" * 64
        items = [phasedoc.new_item(f"PLN-{n:04d}", "item", c.texts[n - 1], rests_on=[]) for n in (1, 2)]
        items[0] = phasedoc.new_item("PLN-0001", "item", c.texts[0], rests_on=[], lane="Already done by record",
                                     beside=[{"label": "Outcome", "text": "done, by the weekly record", "input": record}])
        data = {"library": "plans", "version": "0.1.0", "case": "C-1", "made_at": "2026-12-01T09:00:00Z", "items": items,
                "headline": "Two planned items.", "built_from": [], "revised_from": None}
        plan, _ = phasedoc.prepare(data)
        path = write(c.dir, "PLANS_20261202T090000Z.md", phasedoc.render(plan))
        _, out, text = phase(self, [path])
        row, other = (next(i for i in out["items"] if i["id"] == f"ROW-plans-PLN-000{n}") for n in (1, 2))
        self.assertEqual(row["lane"], "Already done by record")
        self.assertEqual(other["lane"], "Nothing handed in")
        self.assertEqual([(r["label"], r["text"]) for r in row["beside"]], [("Plan's record", "done, by the weekly record"), ("Request", c.texts[0])])
        self.assertEqual(row["beside"][0]["input"], plan["sha256"])
        self.assertIn("ROW-plans-PLN-0001: Plan's record: done, by the weekly record", text)
        self.assertIn("*Already done by record*", text)
        # it is no score: the row is still to be scored, with no Outcome beside it, and its hash is the plan's wording alone
        self.assertFalse([r for r in row["beside"] if r["label"] == "Outcome"])
        self.assertEqual(phasedoc.check(write(c.dir, "EVAL_20261210T090000Z.md", text), [path])[0], [])


class PlugAndPlay(Base):
    def test_handed_only_a_plan_every_row_says_nothing_was_handed_in_and_the_first_line_says_so(self):
        c = self.case()
        code, data, text = phase(self, [c.plan])
        self.assertEqual(code, 0)
        self.assertTrue(text.startswith("# Nothing was handed in for any of the 10 rows"))
        self.assertEqual(text.count("Handed in:"), 0)
        self.assertEqual({i["lane"] for i in data["items"] if i["kind"] == "row"}, {"Nothing handed in"})
        self.assertEqual(text.count("*Nothing handed in*"), 1)
        self.assertEqual(len(next(g for g in data["gaps"] if g["id"] == "GAP-none")["items"]), 10)

    def test_handed_nothing_it_says_what_it_needs_and_exits_zero(self):
        code, data, text = phase(self, [])
        self.assertEqual(code, 0)
        self.assertTrue(text.startswith("# Nothing to score yet: hand in the phase documents that were acted on"))
        gap = next(g for g in data["gaps"] if g["id"] == "GAP-input")
        self.assertIn("hand in the phase documents that were acted on", gap["closes"])
        self.assertEqual(gap["for"], "hub")
        self.assertEqual([i["kind"] for i in data["items"] if i["kind"] not in ("word", "rule")], [])

    def test_outcomes_without_a_plan_are_gaps_not_a_refusal(self):
        c = self.case()
        code, data, _ = phase(self, [c.outcomes, c.issues])
        self.assertEqual(code, 0)
        self.assertTrue(any(g["id"].startswith("GAP-orphan-") for g in data["gaps"]))
        self.assertTrue(any(g["id"] == "GAP-rows" for g in data["gaps"]))

    def test_the_plan_alone_may_run_past_two_screens_and_the_checkers_note_it(self):
        c = Case(self, texts=[f"Planned item number {n} is carried out." for n in range(1, 61)], outcomes=())
        _, _, text = phase(self, [c.plan])
        self.assertGreater(phasedoc.screen_lines(text), 80)


class Replay(Base):
    def test_replay_input_order_and_the_file(self):
        c = self.case()
        a = inproc(["phase", *c.inputs, "--made-at", T1, "--case", "C-1"])
        self.assertEqual(a, inproc(["phase", *c.inputs, "--made-at", T1, "--case", "C-1"]))
        self.assertEqual(a, inproc(["phase", *reversed(c.inputs), "--made-at", T1, "--case", "C-1"]))
        self.assertEqual(a[1], inproc(["phase", c.outcomes, "--case", "C-1", c.plan, c.issues, "--made-at", T1])[1])
        out = tmp(self)
        code, name, _ = inproc(["phase", *c.inputs, "--made-at", T1, "--case", "C-1", "--out", out])
        self.assertEqual((code, name), (0, "EVAL_20261210T090000Z.md\n"))
        self.assertEqual((out / "EVAL_20261210T090000Z.md").read_text(encoding="utf-8"), a[1])
        before = (out / "EVAL_20261210T090000Z.md").read_bytes()
        self.assertEqual(inproc(["phase", *c.inputs, "--made-at", T1, "--out", out])[0], 1)
        self.assertEqual((out / "EVAL_20261210T090000Z.md").read_bytes(), before)

    def test_arguments(self):
        c = self.case()
        out = tmp(self)
        self.assertEqual(inproc(["phase", *c.inputs, "--out", out])[0], 2)
        self.assertEqual(list(out.iterdir()), [])
        self.assertEqual(inproc(["phase", *c.inputs, "--made-at", "2026-12-10"])[0], 2)
        self.assertEqual(inproc(["phase", *c.inputs, "--made-at", "2026-02-30T09:00:00Z"])[0], 2)
        self.assertEqual(inproc(["phase", out / "nothing.md"])[0], 2)
        self.assertEqual(inproc(["phase", *c.inputs, "--bogus"])[0], 2)
        self.assertEqual(inproc(["phase", *c.inputs, "--made-at", T1, "--out", out / "nothing"])[0], 2)
        self.assertEqual(inproc(["phase", *c.inputs, "--context", out / "nothing"])[0], 2)
        self.assertEqual(inproc(["phase", *c.inputs, "--context", out])[0], 0)
        code, text, _ = inproc(["phase", *c.inputs, "--case", "42"])
        self.assertIn("Case 42.", text)
        self.assertEqual(json.loads(inproc(["phase", *c.inputs, "--case", "42", "--json"])[1])["case"], "42")

    def test_json_with_out_prints_only_the_data(self):
        c = self.case()
        out = tmp(self)
        code, text, _ = inproc(["phase", *c.inputs, "--made-at", T1, "--out", out, "--json"])
        self.assertTrue(text.startswith('{"answers":[]'))
        self.assertEqual(text.count("\n"), 1)

    def test_exit_3_only_for_an_unused_input_with_a_fault(self):
        c = self.case()
        junk = write(c.dir, "junk.bin", b"\xff\xfe\x00\x01")
        code, data, _ = phase(self, [*c.inputs, junk])
        self.assertEqual(code, 3)
        self.assertTrue(any(r["fault"] and r["name"] == "junk.bin" for r in data["unused"]))
        bad = write(c.dir, "bad.toml", 'schema = "phase-outcome/1"\nresult = "done"\n')
        self.assertEqual(phase(self, [*c.inputs, bad])[0], 3)
        other = write(c.dir, "note.txt", "A line of the owner's own text.\n")
        code, data, _ = phase(self, [*c.inputs, other])
        self.assertEqual(code, 0)
        self.assertFalse(any(g["id"] == "GAP-lines" for g in data["gaps"]))               # a text is carried, never a gap and never a fault
        self.assertTrue(any(r["name"] == "note.txt" and not r["fault"] and r["why"].startswith("handed in and not placed") for r in data["unused"]))

    def test_a_reason_never_quotes_a_hostile_record(self):
        c = self.case()
        key = "/" + "srv" + "/" + "secret.txt"                       # a path, built here so that no such text is written down
        bad = write(c.dir, "bad.toml", f'schema = "phase-outcome/1"\n"{key}" = 1\nresult = "done"\n')
        code, data, text = phase(self, [*c.inputs, bad])
        self.assertEqual(code, 3)
        row = next(r for r in data["unused"] if r["name"] == "bad.toml")
        self.assertTrue(row["fault"])
        self.assertNotIn("secret", row["why"] + text)
        self.assertEqual(phasedoc.check(write(tmp(self), "EVAL_20261210T090000Z.md", text), [*c.inputs, bad]), ([], []))

    def test_a_model_decision_and_other_records_are_understood_and_set_aside(self):
        c = self.case()
        for name, who in (("d1.toml", "person:a-role"), ("d2.toml", "model:drafter")):
            from evallib.spine import records
            form = records.form("decision", library="eval", id="ROW-plans-PLN-0001", sha256="0" * 64)
            form = form.replace('decision = ""', 'decision = "accept"').replace('by = "person:"', f'by = "{who}"') \
                .replace('made_at = ""', 'made_at = "2026-12-11T10:00:00Z"').replace('id = ""   # a plain token', f'id = "dec-{name[:2]}"   # a plain token', 1)
            write(c.dir, name, form)
        code, data, _ = phase(self, [*c.inputs, c.dir / "d1.toml", c.dir / "d2.toml"])
        self.assertEqual(code, 0)
        self.assertEqual({r["effect"] for r in data["read"]}, {"nothing-to-change", "counts-for-nothing"})


if __name__ == "__main__":
    unittest.main()
