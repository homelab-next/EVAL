"""Every guide passes HUB's INDEPENDENT checker (hublib.lint), from the file alone and with its inputs, and the library's own check
agrees with it. Skipped cleanly where HUB is not beside the repository."""
import json
import sys
import unittest

from evallib.spine import phasedoc
from evallib.spine import registry as spine_registry
from .support import EXAMPLES, HUB, HUB_THERE, REGISTRY, T1, T2, Base, fill_ledger, inproc, phase, revised_plan, tmp, write

if HUB_THERE:
    sys.path.insert(0, str(HUB))
    from hublib import lint, registry as hub_registry   # noqa: E402

TASKING = EXAMPLES / "cycle1" / "tasking-1.json"


@unittest.skipUnless(HUB_THERE, "HUB is not beside the repository")
class Independent(Base):
    def setUp(self):
        self.table = hub_registry.load(REGISTRY).table()

    def judge(self, args, made_at=T1, notes_ok=False):
        out = tmp(self)
        code = inproc(["phase", *args, "--case", "C-1", "--made-at", made_at, "--out", out])[0]
        path = next(out.iterdir())
        alone = lint.check_file(path, self.table)
        with_inputs = lint.check_with_inputs(path, [str(a) for a in args], self.table)
        own = phasedoc.check(path, [str(a) for a in args], registry=spine_registry.default())
        self.assertEqual(alone[0], [], alone)
        self.assertEqual(with_inputs[0], [], with_inputs)
        self.assertEqual(bool(own[0]), False, own)
        if not notes_ok:
            self.assertEqual((alone[1], with_inputs[1]), ([], []))
        return code, path

    def test_a_ten_item_plan_with_outcomes_and_issues(self):
        c = self.case()
        self.judge(c.inputs)

    def test_a_plan_alone_may_only_be_noted_for_its_length(self):
        c = self.case()
        self.judge([c.plan], notes_ok=True)

    def test_nothing_at_all(self):
        self.judge([])

    def test_outcomes_without_a_plan(self):
        c = self.case()
        self.judge([c.outcomes, c.issues], notes_ok=True)

    def test_measures_and_objectives(self):
        c = self.case()
        self.judge([*c.inputs, TASKING], notes_ok=True)

    def test_a_goal_an_off_form_text_and_a_score_the_method_gave_itself(self):
        from .test_intent import goals_document, plan_resting_on
        c = self.case()
        goal_path, goal = goals_document(c)
        plan, _ = plan_resting_on(c, goal)
        text = write(c.dir, "owner.txt", "PLN-0001 was done by phone.\nOne more line that names nothing.\n")
        scored = write(c.dir, "scored.txt", "Nothing here names a row.\n")
        self.judge([plan, goal_path, text, scored], notes_ok=True)
        c.outcome(2, "done", by="model:checker-role", values='\n[[values]]\nmeasure = "M-1"\nvalue = 3\nunit = "systems"\nhow = "counted"\n')
        self.judge([c.plan, c.outcomes, text, scored], notes_ok=True)

    def test_the_shipped_examples(self):
        for cycle, name in (("cycle1", "EVAL_20261210T090000Z.md"), ("cycle2", "EVAL_20261217T090000Z.md")):
            with self.subTest(cycle):
                folder = EXAMPLES / cycle
                path = folder / name
                self.assertEqual(lint.check_file(path, self.table)[0], [])
                inputs = [p for p in sorted(folder.iterdir()) if p.name != name and not p.name.startswith(("LEDGER_", "ledger-blank"))
                          and p.name != "ledger-filled.toml" and p.name != "decision-1.json"]
                found = lint.check_with_inputs(path, [str(p) for p in inputs], self.table)
                self.assertEqual(found[0], [], found)

    def test_the_independent_checker_on_the_command_line_with_the_registry(self):
        """`python3 -m hublib.lint FILE [INPUT ...] --registry FILE`, as HUB's adopting page says to run it: no problem, and no note but the length."""
        import subprocess
        env = {"PATH": "/usr/bin:/bin", "PYTHONDONTWRITEBYTECODE": "1", "PYTHONPATH": str(HUB)}
        for cycle, name in (("cycle1", "EVAL_20261210T090000Z.md"), ("cycle2", "EVAL_20261217T090000Z.md")):
            folder = EXAMPLES / cycle
            inputs = [str(p) for p in sorted(folder.iterdir()) if p.name != name and not p.name.startswith(("LEDGER_", "ledger-blank"))
                      and p.name not in ("ledger-filled.toml", "decision-1.json")]
            for args in ([], inputs):
                with self.subTest(f"{cycle} {'with inputs' if args else 'alone'}"):
                    done = subprocess.run([sys.executable, "-B", "-m", "hublib.lint", str(folder / name), *args, "--registry", str(REGISTRY)],
                                          capture_output=True, env=env, timeout=120, cwd=str(HUB.parent))
                    out = done.stdout.decode("utf-8")
                    self.assertIn(done.returncode, (0, 3), out + done.stderr.decode("utf-8"))
                    self.assertRegex(out, r"\b0 problems, [01] notes")
                    for line in out.splitlines():                          # the length is a note (R12): the only one allowed, never a cut
                        self.assertTrue(not line.startswith("note:") or "more than two screens" in line, line)

    def test_a_second_cycle_with_the_earlier_guide_and_ledger(self):
        c = self.case()
        out = tmp(self)
        inproc(["phase", *c.inputs, "--made-at", T1, "--out", out])
        first = out / "EVAL_20261210T090000Z.md"
        from evallib import ledger
        scores = {r["row"]: "done" for r in ledger.guide_rows(phasedoc.parse(first)[0])}
        filled = write(out, "ledger.toml", fill_ledger(ledger.blank(phasedoc.parse(first)[0]), scores))
        c.outcome(9, "done", "Reported.")
        self.judge([*c.inputs, first, filled], made_at=T2)

    def test_a_reworded_plan_and_a_retired_item(self):
        c = self.case()
        texts = list(c.texts)
        texts[2] = "Planned item number 3 is carried out, twice."
        plan2, _ = revised_plan(c, texts, retire=("PLN-0010",))
        out = tmp(self)
        inproc(["phase", *c.inputs, "--made-at", T1, "--out", out])
        first = out / "EVAL_20261210T090000Z.md"
        self.judge([plan2, c.plan, c.outcomes, c.issues, first], made_at=T2, notes_ok=True)

    def test_a_hand_edited_guide_is_caught_by_the_independent_checker_too(self):
        c = self.case()
        out = tmp(self)
        inproc(["phase", *c.inputs, "--made-at", T1, "--out", out])
        path = out / "EVAL_20261210T090000Z.md"
        edited = write(out, "edited.md", path.read_text(encoding="utf-8").replace('"library":"eval"', '"library":"evax"', 1))
        self.assertTrue(lint.check_file(edited, self.table)[0])
        self.assertTrue(phasedoc.check(edited, registry=spine_registry.default())[0])


if __name__ == "__main__":
    unittest.main()
