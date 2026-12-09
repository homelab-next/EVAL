"""The conformance rules of contract 17, twice: HUB's kit run against `eval phase` where HUB is beside the repository, and the same
rules re-stated here so that the suite means something alone."""
import json
import sys
import unittest

from evallib import describe as describe_module
from evallib.spine import phasedoc
from evallib.spine import registry as spine_registry
from .support import HUB, HUB_THERE, REGISTRY, REPO, T1, T2, Base, Case, inproc, run, tmp, write

RULES = ("same-bytes", "text-from-data", "input-order", "missing-input-is-a-gap", "bad-path-is-exit-2", "out-needs-made-at",
         "never-overwrites", "exit-codes", "document-passes-check", "second-call-changes-nothing", "changes-are-exact",
         "every-change-has-a-cause", "outcome-never-edits-an-item", "describe-says-17-7", "legend-after-the-work", "no-wording-workaround",
         "a-view-is-not-a-case-document", "checkers-agree", "no-path-machine-or-account", "beside-does-not-edit-an-item",
         "supersede-lists-what-it-left-out", "a-saved-answer-replays-exactly",
         "a-lesson-for-this-module-is-proposed-and-a-persons-accept-applies-it", "a-models-decision-about-a-lesson-counts-for-nothing",
         "a-catalogue-is-an-input", "phase-help-works", "an-item-for-attention-is-not-a-decision",
         "a-delegates-decision-counts-under-an-entry-at-the-level-in-force", "a-delegates-decision-below-the-level-counts-for-nothing",
         "a-restraint-overrides-an-action", "a-list-no-person-issued-counts-for-nothing", "a-persons-decision-counts-whatever-the-list-says",
         "rows-about-the-same-item-are-named-beside-each-other")


@unittest.skipUnless(HUB_THERE, "HUB is not beside the repository")
class HubKit(Base):
    def test_every_rule_of_the_kit_holds(self):
        sys.path.insert(0, str(HUB))
        from hublib import conformance, registry as hub_registry
        first, other = Case(self), None
        texts = list(first.texts)
        texts[2] = "Planned item number 3 is carried out, twice."
        other = Case(self, texts=texts, outcomes=())
        other.outcome(3, "done-differently", "Another way.", sha=first.sha["PLN-0003"])
        other.outcome(9, "done", "Reported.")
        work = tmp(self)
        results = conformance.run([sys.executable, "-B", "-m", "evallib"], first.inputs, work, changed=other.inputs,
                                  registry=hub_registry.load(REGISTRY), env={"PYTHONPATH": str(REPO)})
        self.assertEqual([r.name for r in results], list(conformance.RULES))
        self.assertEqual([repr(r) for r in results if not r.ok], [])
        self.assertEqual(set(RULES), set(conformance.RULES))


class Rules(Base):
    """The rules of the kit, in EVAL's own words, against EVAL's own check (`phasedoc.check`)."""

    def setUp(self):
        self.c = self.case()
        self.registry = spine_registry.default()

    def phase(self, args, made_at=T1, *extra):
        return inproc(["phase", *args, "--case", "C-1", "--made-at", made_at, *extra])

    def doc(self, args, made_at=T1):
        out = tmp(self)
        code = self.phase(args, made_at, "--out", out)[0]
        path = out / phasedoc.file_name("eval", made_at)
        return code, path, phasedoc.parse(path)[0]

    def test_same_bytes(self):
        self.assertEqual(self.phase(self.c.inputs), self.phase(self.c.inputs))
        a, b = run(["phase", *self.c.inputs, "--made-at", T1], env={"TZ": "Pacific/Kiritimati", "LC_ALL": "C"}), \
            run(["phase", *self.c.inputs, "--made-at", T1], env={"TZ": "UTC"})
        self.assertEqual(a, b)

    def test_text_from_data(self):
        code, out, _ = self.phase(self.c.inputs, T1, "--json")
        data = json.loads(out)
        self.assertEqual(out, phasedoc.canonical(data).decode("utf-8") + "\n")
        text = self.phase(self.c.inputs)[1]
        self.assertEqual(phasedoc.text_hash(phasedoc.text_above(text)), data["text_sha256"])
        self.assertEqual(data["sha256"], phasedoc.data_hash(data))

    def test_input_order(self):
        a = self.phase(self.c.inputs, T1, "--json")
        self.assertEqual(a, self.phase(list(reversed(self.c.inputs)), T1, "--json"))
        self.assertEqual(a, self.phase([*self.c.inputs[1:], self.c.inputs[0]], T1, "--json"))

    def test_missing_input_is_a_gap(self):
        for args in ([], self.c.inputs[1:], self.c.inputs[:-1]):
            self.assertEqual(self.phase(args, T1, "--json")[0], 0)
            code, path, data = self.doc(args)
            self.assertEqual(phasedoc.check(path, args, registry=self.registry)[0], [])

    def test_bad_path_is_exit_2(self):
        self.assertEqual(self.phase([*self.c.inputs, self.c.dir / "no-such-input"])[0], 2)

    def test_out_needs_made_at(self):
        out = tmp(self)
        self.assertEqual(inproc(["phase", *self.c.inputs, "--out", out])[0], 2)
        self.assertEqual(list(out.iterdir()), [])

    def test_never_overwrites(self):
        out = tmp(self)
        self.assertEqual(self.phase(self.c.inputs, T1, "--out", out)[:2], (0, "EVAL_20261210T090000Z.md\n"))
        before = (out / "EVAL_20261210T090000Z.md").read_bytes()
        self.assertEqual(self.phase(self.c.inputs, T1, "--out", out)[0], 1)
        self.assertEqual((out / "EVAL_20261210T090000Z.md").read_bytes(), before)
        self.assertEqual(self.phase(self.c.inputs, T1, "--out", out / "no-such-folder")[0], 2)

    def test_exit_codes(self):
        junk = write(self.c.dir, "junk.bin", b"\xff\xfe\x00")
        self.assertEqual(self.phase([*self.c.inputs, junk])[0], 3)
        code, path, first = self.doc(self.c.inputs)
        edited = write(tmp(self), path.name, path.read_text(encoding="utf-8").replace("## 3.", "## 3. (edited)", 1))
        code, out, _ = self.phase([*self.c.inputs, edited], T2, "--json")
        self.assertEqual(code, 3)
        self.assertEqual(json.loads(out)["revised_from"]["sha256"], first["sha256"])        # the data of the edited text is used
        flipped = write(tmp(self), path.name, path.read_text(encoding="utf-8").replace('"library":"eval"', '"library":"evax"', 1))
        self.assertEqual(self.phase([*self.c.inputs, flipped], T2, "--json")[0], 3)

    def test_the_document_passes_the_check_and_fits_two_screens(self):
        code, path, data = self.doc(self.c.inputs)
        self.assertEqual(phasedoc.check(path, self.c.inputs, registry=self.registry), ([], []))
        self.assertEqual(phasedoc.check(path, registry=self.registry), ([], []))
        self.assertLessEqual(phasedoc.screens(path.read_text(encoding="utf-8")), 2)

    def test_second_call_changes_nothing(self):
        code, path, first = self.doc(self.c.inputs)
        code, second_path, second = self.doc([*self.c.inputs, path], T2)
        self.assertEqual(second["revised_from"], {"name": path.name, "sha256": first["sha256"]})
        self.assertEqual((second["items"], second["changes"], second["proposed"]), (first["items"], [], first["proposed"]))
        self.assertEqual(phasedoc.check(second_path, [*self.c.inputs, path], registry=self.registry), ([], []))

    def test_changes_are_exact_and_every_change_has_a_cause(self):
        code, path, first = self.doc(self.c.inputs)
        texts = list(self.c.texts)
        texts[2] = "Planned item number 3 is carried out, twice."
        other = Case(self, texts=texts, outcomes=())
        other.outcome(3, "done-differently", "Another way.", sha=self.c.sha["PLN-0003"])
        code, third_path, third = self.doc([*other.inputs, path], "2026-12-22T09:00:00Z")
        self.assertEqual(phasedoc.check(third_path, [*other.inputs, path], registry=self.registry), ([], []))
        self.assertEqual([{k: r[k] for k in ("item", "change")} for r in third["changes"]], phasedoc.diff(first, third))
        self.assertTrue(third["changes"])
        hashes = {first["built_from"][0]["sha256"], *(r["sha256"] for r in third["built_from"])}
        for row in third["changes"]:
            self.assertIn(row["cause"]["kind"], phasedoc.CAUSES)
            self.assertIn(row["cause"]["input"], hashes)

    def test_an_outcome_never_edits_an_item(self):
        code, path, first = self.doc(self.c.inputs)
        from evallib.spine import records
        item = first["items"][0]
        form = records.form("outcome", library="eval", id=item["id"], sha256=item["sha256"], document=first["sha256"])
        form = form.replace('result = ""', 'result = "done"').replace('by = "person:"', 'by = "person:operator"').replace('made_at = ""', f'made_at = "{T2}"')
        outcome = write(tmp(self), "outcome.toml", form)
        code, out, _ = self.phase([*self.c.inputs, path, outcome], T2, "--json")
        second = json.loads(out)
        self.assertEqual((second["items"], second["changes"]), (first["items"], []))

    def test_beside_does_not_edit_an_item_and_a_guide_makes_no_supersede(self):
        """The kit's rule `beside-does-not-edit-an-item`, in EVAL's words: an outcome handed in changes `beside` and no item, state or change.
        `supersede-lists-what-it-left-out` is not run for EVAL: its guide never supersedes (`describe` has no `phase.supersede`)."""
        _, path, first = self.doc(self.c.inputs)
        self.c.outcome(9, "done", "Reported.")
        _, _, second = self.doc([*self.c.inputs, path], T2)
        self.assertEqual({i["id"]: (i["sha256"], i["state"]) for i in second["items"]}, {i["id"]: (i["sha256"], i["state"]) for i in first["items"]})
        self.assertEqual(second["changes"], [])
        self.assertNotEqual([i.get("beside") for i in second["items"]], [i.get("beside") for i in first["items"]])
        self.assertNotIn("supersede", json.loads(inproc(["describe", "--json"])[1])["phase"])
        self.assertNotIn("supersedes", second)

    def test_describe_says_17_7(self):
        said = json.loads(inproc(["describe", "--json"])[1])
        phase = said["phase"]
        for key in ("inputs", "item_kinds", "id_shape", "same_thing", "catalogues", "siblings", "reference_content", "case_work",
                    "complete_input"):
            self.assertIn(key, phase)
        self.assertEqual(set(phase["item_kinds"]), set(phase["id_shape"]))
        self.assertEqual(set(phase["item_kinds"]), set(phase["same_thing"]))
        self.assertTrue(set(phase["inputs"]) <= set(phasedoc.INPUT_KINDS))
        self.assertEqual(said["library"], "eval")
        self.assertEqual(set(phase["item_kinds"]), set(self.registry.find("eval")["kinds"]))

    def test_nothing_printed_names_a_path_the_machine_or_an_account(self):
        import os
        import socket
        secrets = [str(self.c.dir), str(os.path.expanduser("~")), socket.gethostname(), str(REPO)]
        for argv in (["phase", *self.c.inputs, "--made-at", T1], ["phase", "--json"], ["describe", "--json"],
                     ["ledger", "new", self.c.plan, "--json"]):
            code, out, err = run(argv)
            for secret in secrets:
                if len(secret) >= 4:
                    self.assertNotIn(secret, out + err)

    def test_the_ids_follow_the_registry(self):
        _, data, _ = (lambda r: (r[0], json.loads(r[1]), r[2]))(self.phase(self.c.inputs, T1, "--json"))
        for item in data["items"]:
            shape = self.registry.id_shape("eval", item["kind"])
            self.assertTrue(shape.fullmatch(item["id"]), item["id"])


if __name__ == "__main__":
    unittest.main()
