"""The private folder: `--context DIR`, else FAMILY_PRIVATE_DIR; only `eval/inputs/` is read; a missing folder is a note, exit 3."""
import json
import os
import unittest
from unittest import mock

from evallib import context, describe
from .support import Case, T1, inproc, tmp, write


class Resolve(unittest.TestCase):
    def test_the_argument_wins_over_the_variable(self):
        self.assertEqual(context.resolve("a", {"FAMILY_PRIVATE_DIR": "b"}), "a")
        self.assertEqual(context.resolve(None, {"FAMILY_PRIVATE_DIR": "b"}), "b")
        self.assertIsNone(context.resolve(None, {}))
        self.assertIsNone(context.resolve(None, {"FAMILY_PRIVATE_DIR": ""}))

    def test_the_tests_do_not_see_the_real_variable(self):
        self.assertNotIn("FAMILY_PRIVATE_DIR", os.environ)

    def test_describe_says_it(self):
        data = describe.build()
        self.assertEqual(data["private_inputs"], ["--context", "FAMILY_PRIVATE_DIR"])
        self.assertEqual(data["overlay"]["folder"], "eval")


class Phase(unittest.TestCase):
    def setUp(self):
        self.case = Case(self)
        self.base = ["phase", *self.case.inputs, "--case", "C-1", "--made-at", T1, "--json"]

    def run_it(self, extra=(), env=None):
        with mock.patch.dict(os.environ, env or {}):
            return inproc([*self.base, *extra])

    def test_no_folder_is_what_it_was(self):
        code, plain, err = inproc(self.base)
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(self.run_it(env={"FAMILY_PRIVATE_DIR": ""})[1], plain)

    def test_a_missing_folder_is_a_note_and_exit_3(self):
        gone = tmp(self) / "nothing"
        code, out, err = self.run_it(["--context", gone])
        self.assertEqual(code, 3)
        self.assertEqual(json.loads(out)["library"], "eval")
        self.assertIn("cannot be read", err)
        self.assertNotIn(str(gone), err)
        code, out, err = self.run_it(env={"FAMILY_PRIVATE_DIR": str(gone)})
        self.assertEqual(code, 3)

    def test_a_folder_without_eval_is_a_note(self):
        code, out, err = self.run_it(["--context", tmp(self)])
        self.assertEqual(code, 3)
        self.assertIn("no eval/ folder", err)
        self.assertEqual(json.loads(out)["built_from"], json.loads(inproc(self.base)[1])["built_from"])

    def test_an_empty_eval_folder_changes_nothing(self):
        ctx = tmp(self)
        (ctx / "eval").mkdir()
        code, out, err = self.run_it(["--context", ctx])
        self.assertEqual((code, err, out), (0, "", inproc(self.base)[1]))

    def test_inputs_of_the_folder_are_read_and_only_that_subfolder(self):
        ctx = tmp(self)
        write(ctx, "eval/inputs/notes-from-scorer.txt", "PLN-0001 was seen done on the fourth.\n")
        write(ctx, "hunt/inputs/other.txt", "not ours\n")
        write(ctx, "eval/elsewhere.txt", "not an input\n")
        code, out, err = self.run_it(["--context", ctx])
        self.assertEqual((code, err), (0, ""))
        names = [row["name"] for row in json.loads(out)["built_from"]]
        self.assertIn("notes-from-scorer.txt", names)
        self.assertNotIn("other.txt", names)
        self.assertNotIn("elsewhere.txt", names)

    def test_the_variable_is_the_fallback_and_the_argument_wins(self):
        mine, other = tmp(self), tmp(self)
        write(mine, "eval/inputs/mine.txt", "a line\n")
        write(other, "eval/inputs/other.txt", "a line\n")
        names = lambda out: [row["name"] for row in json.loads(out)["built_from"]]
        self.assertIn("mine.txt", names(self.run_it(env={"FAMILY_PRIVATE_DIR": str(mine)})[1]))
        got = names(self.run_it(["--context", mine], env={"FAMILY_PRIVATE_DIR": str(other)})[1])
        self.assertIn("mine.txt", got)
        self.assertNotIn("other.txt", got)

    def test_a_link_is_not_followed(self):
        ctx, outside = tmp(self), tmp(self)
        write(outside, "secret.txt", "a line\n")
        (ctx / "eval" / "inputs").mkdir(parents=True)
        os.symlink(outside / "secret.txt", ctx / "eval" / "inputs" / "link.txt")
        code, out, err = self.run_it(["--context", ctx])
        self.assertEqual(code, 3)
        self.assertNotIn("link.txt", out)
        self.assertNotIn(str(outside), err)
