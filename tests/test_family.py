"""The family surface: describe, catalogue, get, list, gaps, the answer envelope, the outcome and issue forms, the record check."""
import json
import unittest

from evallib import describe, reference, scoring
from evallib.spine import records
from .support import EXAMPLES, Base, inproc, run, tmp, write

PLAN = EXAMPLES / "cycle1" / "PLANS_20261201T090000Z.md"


class Surface(Base):
    def answer(self, *argv):
        code, out, _ = inproc([*argv, "--json"])
        return code, json.loads(out)

    def test_describe_says_everything_17_7_asks_for_the_phase_verb(self):
        said = describe.build()
        self.assertEqual((said["schema"], said["contract"], said["library"]), ("library-describe/1", 1, "eval"))
        phase = said["phase"]
        self.assertEqual(phase["item_kinds"], ["row", "measure-row", "objective", "found", "before", "word", "rule"])
        self.assertEqual(phase["inputs"], ["phase-document", "record", "folder"])
        self.assertEqual(phase["catalogues"], [])
        self.assertEqual(phase["siblings"], [])
        self.assertIn("scoring words and rules", phase["reference_content"][0])
        self.assertIn("eval-ledger/1", phase["case_work"])
        self.assertIn("an outcome for every item", phase["complete_input"])
        self.assertEqual(json.loads(inproc(["describe", "--json"])[1]), said)
        self.assertIn("phase", inproc(["describe"])[1])

    def test_every_command_the_describe_lists_runs_and_its_unknown_is_refused(self):
        for command in describe.build()["commands"]:
            with self.subTest(command["name"]):
                code, out, err = run(command["example"])
                self.assertIn(code, (0, 3))
                self.assertNotIn("Traceback", err)
                if "unknown" in command:
                    code, out, err = run(command["unknown"])
                    self.assertEqual(code, 2, (command["unknown"], out, err))
                    self.assertNotIn("Traceback", err)

    def test_the_answer_envelope(self):
        code, said = self.answer("get", "WORD-item-partly")
        self.assertEqual(code, 0)
        self.assertEqual({k: said[k] for k in ("schema", "library", "command", "ok", "private", "cut")},
                         {"schema": "library-answer/1", "library": "eval", "command": "get", "ok": True, "private": False, "cut": False})
        self.assertEqual(said["data"]["means"], dict(scoring.WORDS["item"])["partly"])
        code, said = self.answer("get", "NO-SUCH")
        self.assertEqual((code, said["ok"], said["error"]["code"]), (2, False, "unknown-id"))
        code, said = self.answer("list", "--bogus")
        self.assertEqual((code, said["error"]["code"]), (2, "unknown-argument"))

    def test_list_get_gaps_and_catalogue(self):
        code, said = self.answer("list")
        self.assertEqual(said["data"]["total"], 21)
        code, said = self.answer("list", "--kind", "rule")
        self.assertEqual([i["id"] for i in said["data"]["items"]], [f"RULE-0{n}" for n in range(1, 8)])
        code, said = self.answer("list", "--query", "percentage")
        self.assertEqual([i["id"] for i in said["data"]["items"]], ["RULE-07"])
        self.assertEqual(self.answer("gaps")[1]["data"], {"items": [], "total": 0, "more": 0})
        found = json.loads(inproc(["catalogue", "--json"])[1])
        self.assertEqual((found["schema"], found["library"]), ("library-catalogue/1", "eval"))
        self.assertEqual(len(found["items"]), 21)
        for item in found["items"]:
            self.assertEqual(set(item), {"id", "kind", "title", "sections", "status", "sha256"})
        self.assertEqual(found["content_sha256"], reference.catalogue()["content_sha256"])
        self.assertEqual(len({i["id"] for i in found["items"]}), 21)

    def test_the_words_are_versioned_reference_content(self):
        self.assertEqual(scoring.VERSION, "1")
        said = describe.build()["vocab"]
        self.assertEqual(said["scoring_version"], "1")
        self.assertEqual([w["word"] for w in said["item_words"]], ["done", "done-differently", "partly", "not-done", "not-applicable", "unknown"])

    # ---- the forms
    def test_the_outcome_and_issue_forms_come_from_the_vendored_records_code(self):
        code, out, _ = inproc(["outcome", "new", PLAN, "PLN-0001"])
        self.assertEqual(code, 0)
        from evallib.spine import phasedoc
        doc = phasedoc.parse(PLAN)[0]
        item = next(i for i in doc["items"] if i["id"] == "PLN-0001")
        self.assertEqual(out, records.form("outcome", library="plans", id="PLN-0001", sha256=item["sha256"], document=doc["sha256"],
                                           phase="plans"))
        code, out, _ = inproc(["issue", "new", PLAN, "PLN-0001"])
        self.assertIn('phase = "plans"', out)
        self.assertIn(item["sha256"], out)
        self.assertEqual(inproc(["issue", "new"])[0], 0)
        self.assertEqual(inproc(["issue", "new", PLAN])[0], 0)
        self.assertEqual(inproc(["outcome", "new", PLAN, "PLN-9999"])[0], 2)
        self.assertEqual(inproc(["issue", "new", "no-file.md", "PLN-0001"])[0], 2)

    def test_a_filled_record_is_checked_for_form_only(self):
        work = tmp(self)
        form = inproc(["outcome", "new", PLAN, "PLN-0001"])[1]
        self.assertEqual(inproc(["record", "check", write(work, "blank.toml", form)])[0], 1)
        filled = form.replace('result = ""', 'result = "done"').replace('by = "person:"', 'by = "person:operations-role"') \
            .replace('made_at = ""', 'made_at = "2026-12-05T10:00:00Z"')
        code, out, _ = inproc(["record", "check", write(work, "ok.toml", filled), "--json"])
        said = json.loads(out)
        self.assertEqual((code, said["ok"], said["data"]["schema"]), (0, True, "phase-outcome/1"))
        partly = filled.replace('"done"', '"partly"')
        self.assertEqual(inproc(["record", "check", write(work, "partly.toml", partly)])[0], 1)             # `what` is required
        self.assertEqual(inproc(["record", "check", work / "none.toml"])[0], 2)
        self.assertEqual(inproc(["record", "check", write(work, "junk.toml", "= =")])[0], 1)

    def test_a_bad_command_line_is_exit_2_and_never_a_traceback(self):
        for argv in (["nothing"], [], ["phase", "--made-at"], ["get"], ["ledger"], ["ledger", "new"], ["check"], ["outcome", "new"],
                     ["record", "check"]):
            code, out, err = run(argv)
            self.assertEqual(code, 2, argv)
            self.assertNotIn("Traceback", err)


if __name__ == "__main__":
    unittest.main()
