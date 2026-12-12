"""The blank ledger and the check of its FORM: complete, allowed words, reasons, nothing dropped, added unmarked or edited. The
check never says a score is wrong; one-break mutations of a filled ledger are each caught."""
import json
import re
import tomllib
import unittest

from evallib import ledger
from evallib.spine import phasedoc
from .support import EXAMPLES, inproc, tmp, write

GUIDE = EXAMPLES / "cycle1" / "EVAL_20261210T090000Z.md"
FILLED = EXAMPLES / "cycle1" / "ledger-filled.toml"
ROW1 = "ROW-plans-PLN-0001"


def blocks(text):
    """(the head, [the text of each [[row]] / [[objective]] block])."""
    parts = re.split(r"(?m)^(?=\[\[(?:row|objective)\]\])", text)
    return parts[0], parts[1:]


def mutate(text, row, old, new):
    head, found = blocks(text)
    out = []
    for block in found:
        out.append(block.replace(old, new, 1) if f'row = "{row}"' in block else block)
    return head + "".join(out)


def setrow(text, row, score, reason=None):
    """The ledger with one row's score (and reason) set."""
    head, found = blocks(text)
    out = []
    for block in found:
        if f'row = "{row}"' in block:
            block = re.sub(r'(?m)^score = ".*"', f'score = "{score}"', block, count=1)
            if reason is not None:
                block = re.sub(r'(?m)^reason = ".*?"', f'reason = "{reason}"', block, count=1)
        out.append(block)
    return head + "".join(out)


class Ledger(unittest.TestCase):
    def setUp(self):
        self.text = FILLED.read_text(encoding="utf-8")
        self.guide = phasedoc.parse(GUIDE)[0]
        self.dir = tmp(self)

    def check(self, text, guide=True, earlier=None):
        path = write(self.dir, "ledger.toml", text)
        early = write(self.dir, "earlier.toml", earlier) if earlier is not None else None
        problems, notes, unreadable = ledger.check_files(path, GUIDE if guide else None, early)
        self.assertEqual(unreadable, [])
        return problems, notes

    def says(self, problems, *words):
        self.assertTrue(any(all(w in p for w in words) for p in problems), (words, problems))

    # ---- the filled example is complete
    def test_the_filled_example_is_complete(self):
        self.assertEqual(self.check(self.text), ([], []))
        self.assertEqual(inproc(["check", FILLED, GUIDE])[0], 0)

    def test_the_blank_ledger_has_a_row_for_each_row_and_each_blank(self):
        blank = ledger.blank(self.guide, "2026-12-11T10:00:00Z")
        said = tomllib.loads(blank)
        rows = ledger.guide_rows(self.guide)
        self.assertEqual([r["row"] for r in said.get("row", [])] + [o["row"] for o in said.get("objective", [])],
                         [r["row"] for r in rows if r["kind"] != "objective"] + [r["row"] for r in rows if r["kind"] == "objective"])
        for entry in said["row"]:
            self.assertEqual((entry["score"], entry["reason"], entry["evidence"]), ("", "", []))
            self.assertEqual(("intent" in entry, entry.get("intent", ""), entry.get("intent_why", "")), (entry["kind"] == "row", "", ""))
        for entry in said["objective"]:
            self.assertEqual((entry["score"], entry["reason"], entry["read"]), ("", "", []))
        self.assertEqual(said["guide"], self.guide["sha256"])
        self.assertEqual((said["by"], said["made_at"], said["schema"]), ("person:", "2026-12-11T10:00:00Z", "eval-ledger/1"))
        kinds = {r["row"]: r["kind"] for r in rows}
        self.assertEqual({e["kind"] for e in said["row"]}, {"row", "measure-row"})
        self.assertEqual(sum(k == "row" for k in kinds.values()), 10)

    def test_a_blank_ledger_is_never_complete(self):
        problems, _ = self.check(ledger.blank(self.guide))
        self.says(problems, "score is blank")
        self.says(problems, "by is a principal")
        self.assertEqual(inproc(["check", write(self.dir, "b.toml", ledger.blank(self.guide)), GUIDE])[0], 1)

    def test_ledger_new_prints_the_form_and_writes_only_with_a_time(self):
        code, out, _ = inproc(["ledger", "new", GUIDE])
        self.assertEqual((code, out), (0, ledger.blank(self.guide)))
        self.assertEqual(inproc(["ledger", "new", GUIDE, "--out", self.dir])[0], 2)
        code, out, _ = inproc(["ledger", "new", GUIDE, "--out", self.dir, "--made-at", "2026-12-11T10:00:00Z"])
        self.assertEqual((code, out.strip()), (0, "LEDGER_20261211T100000Z.toml"))
        self.assertEqual(inproc(["ledger", "new", GUIDE, "--out", self.dir, "--made-at", "2026-12-11T10:00:00Z"])[0], 1)
        self.assertEqual(inproc(["ledger", "new", GUIDE, "--made-at", "2026-13-11T10:00:00Z"])[0], 2)

    # ---- one break each
    def test_a_dropped_row(self):
        head, found = blocks(self.text)
        problems, _ = self.check(head + "".join(b for b in found if f'row = "{ROW1}"' not in b))
        self.says(problems, ROW1, "not in the ledger")

    def test_a_blank_score(self):
        problems, _ = self.check(mutate(self.text, ROW1, 'score = "done"', 'score = ""'))
        self.says(problems, ROW1, "blank")

    def test_a_word_of_the_wrong_kind(self):
        problems, _ = self.check(mutate(self.text, ROW1, 'score = "done"', 'score = "met"'))
        self.says(problems, ROW1, "'met' is not a word for a row")
        problems, _ = self.check(mutate(self.text, "MEAS-s2t-M-01", 'score = "not-met"', 'score = "done"'))
        self.says(problems, "MEAS-s2t-M-01", "'done' is not a word for a measure-row")
        problems, _ = self.check(mutate(self.text, "OBJ-s2t-O-01", 'score = "partly-met"', 'score = "partly"'))
        self.says(problems, "OBJ-s2t-O-01", "not a word for a objective")

    def test_unknown_is_allowed_for_every_kind_and_a_percentage_is_not(self):
        for row, old in ((ROW1, 'score = "done"'), ("MEAS-s2t-M-01", 'score = "not-met"')):
            self.assertEqual(self.check(mutate(self.text, row, old, 'score = "unknown"')), ([], []))
        problems, _ = self.check(mutate(self.text, ROW1, 'score = "done"', 'score = "80%"'))
        self.says(problems, ROW1)

    def test_a_missing_reason(self):
        for row, word in (("ROW-plans-PLN-0003", "done-differently"), ("ROW-plans-PLN-0004", "partly"),
                          ("ROW-plans-PLN-0008", "not-applicable")):
            head, found = blocks(self.text)
            block = next(b for b in found if f'row = "{row}"' in b)
            wiped = re.sub(r'(?m)^reason = ".*?"', 'reason = ""', block)
            problems, _ = self.check(self.text.replace(block, wiped))
            self.says(problems, row, f"{word} needs a one-line reason")

    def test_an_edited_row(self):
        problems, _ = self.check(mutate(self.text, ROW1, 'library = "plans"', 'library = "other"'))
        self.says(problems, ROW1, "never edited")
        sha = re.search(rf'row = "{ROW1}".*?item_sha256 = "([0-9a-f]{{64}})"', self.text, re.S).group(1)
        problems, _ = self.check(self.text.replace(sha, "0" * 64, 1))
        self.says(problems, ROW1, "item_sha256")
        rsha = re.search(rf'row = "{ROW1}".*?row_sha256 = "([0-9a-f]{{64}})"', self.text, re.S).group(1)
        self.assertNotEqual(sha, rsha)                          # the scored item's own hash is not the guide row's (E3)
        problems, _ = self.check(self.text.replace(rsha, "0" * 64, 1))
        self.says(problems, ROW1, "row_sha256")

    def test_an_unplanned_row_needs_the_mark(self):
        extra = '\n[[row]]\nrow = "EXTRA-1"\nkind = "row"\nlibrary = "plans"\nitem = ""\nitem_sha256 = ""\nscore = "done"\nreason = "x"\nevidence = []\n'
        problems, _ = self.check(self.text + extra)
        self.says(problems, "EXTRA-1", "unplanned = true")
        self.assertEqual(self.check(self.text + extra.replace('kind = "row"', 'kind = "row"\nunplanned = true'))[0], [])
        problems, _ = self.check(mutate(self.text, ROW1, 'kind = "row"', 'kind = "row"\nunplanned = true'))
        self.says(problems, ROW1, "unplanned marks only a row the guide does not hold")

    def test_an_objective_lists_the_rows_it_read(self):
        head, found = blocks(self.text)
        block = next(b for b in found if 'row = "OBJ-s2t-O-01"' in b)
        problems, _ = self.check(self.text.replace(block, re.sub(r"(?m)^read = \[.*\]", "read = []", block)))
        self.says(problems, "OBJ-s2t-O-01", "rows read")
        problems, _ = self.check(self.text.replace(block, re.sub(r"(?m)^read = \[.*\]", 'read = ["ROW-plans-PLN-9999"]', block)))
        self.says(problems, "not a row")

    def test_a_row_scored_twice_needs_a_correction_that_names_the_old_one(self):
        again = f'\n[[row]]\nrow = "{ROW1}"\nkind = "row"\nlibrary = "plans"\nitem = "PLN-0001"\n'
        sha = re.search(rf'row = "{ROW1}".*?item_sha256 = "([0-9a-f]{{64}})"', self.text, re.S).group(1)
        rsha = re.search(rf'row = "{ROW1}".*?row_sha256 = "([0-9a-f]{{64}})"', self.text, re.S).group(1)
        base = again + f'item_sha256 = "{sha}"\nrow_sha256 = "{rsha}"\nscore = "partly"\nreason = "corrected"\nintent = "meets intent"\nevidence = []\n'
        problems, _ = self.check(self.text + base)
        self.says(problems, ROW1, "key", "used twice")
        problems, _ = self.check(self.text + base.replace('kind = "row"', 'kind = "row"\nkey = "ROW-1-b"'))
        self.says(problems, ROW1, "scored 2 times")
        fixed = base.replace('kind = "row"', 'kind = "row"\nkey = "ROW-1-b"\nreplaces = "%s"' % ROW1)
        self.assertEqual(self.check(self.text + fixed), ([], []))
        problems, _ = self.check(self.text + fixed.replace(f'replaces = "{ROW1}"', 'replaces = "nothing"'))
        self.says(problems, "replaces")

    def test_a_replace_cycle_and_hostile_shapes_are_form_problems_not_crashes(self):
        sha = re.search(rf'row = "{ROW1}".*?item_sha256 = "([0-9a-f]{{64}})"', self.text, re.S).group(1)
        rsha = re.search(rf'row = "{ROW1}".*?row_sha256 = "([0-9a-f]{{64}})"', self.text, re.S).group(1)

        def two(a, b):
            return "".join(f'\n[[row]]\nrow = "{ROW1}"\nkind = "row"\nkey = "{k}"\nreplaces = "{r}"\nlibrary = "plans"\nitem = "PLN-0001"\n'
                           f'item_sha256 = "{sha}"\nrow_sha256 = "{rsha}"\nscore = "partly"\nreason = "x"\nintent = "meets intent"\nevidence = []\n'
                           for k, r in ((a, b), (b, a)))
        problems, _ = self.check(self.text + two("c-1", "c-2"))
        self.says(problems, "cycle")
        problems, _ = self.check(self.text + f'\n[[row]]\nrow = "{ROW1}"\nkey = "z"\nreplaces = ["x"]\nscore = "done"\n')
        self.says(problems, "replaces")
        head, found = blocks(self.text)
        block = next(b for b in found if 'row = "OBJ-s2t-O-01"' in b)
        problems, _ = self.check(self.text.replace(block, re.sub(r"(?m)^read = \[.*\]", 'read = [["x"]]', block)))
        self.assertTrue(problems)

    def test_the_header_is_checked(self):
        problems, _ = self.check(self.text.replace(f'by = "{ "person:scoring-lead" }"', 'by = "scoring-lead"'))
        self.says(problems, "by is a principal")
        problems, _ = self.check(re.sub(r'made_at = ".*"', 'made_at = "yesterday"', self.text, count=1))
        self.says(problems, "made_at")
        problems, _ = self.check(self.text.replace("schema = \"eval-ledger/1\"", "schema = \"eval-ledger/2\""))
        self.says(problems, "schema")
        problems, _ = self.check(self.text.replace("[[row]]", "percent = 5\n[[row]]", 1))
        self.assertTrue(problems)

    def test_evidence_is_hashes_and_locators_only(self):
        problems, _ = self.check(mutate(self.text, "ROW-plans-PLN-0001", 'evidence = ["checklist:weekly-list-1"]',
                                        'evidence = ["/etc/hosts"]'))
        self.says(problems, "evidence")

    # ---- nothing is edited in place
    def test_an_edit_in_place_is_caught_against_an_earlier_version_and_a_correction_is_not(self):
        edited = setrow(self.text, ROW1, "partly", "x")
        problems, _ = self.check(edited, earlier=self.text)
        self.says(problems, ROW1, "was edited")
        head, found = blocks(self.text)
        problems, _ = self.check(head + "".join(b for b in found if f'row = "{ROW1}"' not in b), earlier=self.text)
        self.says(problems, ROW1, "never dropped")
        sha = re.search(rf'row = "{ROW1}".*?item_sha256 = "([0-9a-f]{{64}})"', self.text, re.S).group(1)
        rsha = re.search(rf'row = "{ROW1}".*?row_sha256 = "([0-9a-f]{{64}})"', self.text, re.S).group(1)
        fixed = self.text + (f'\n[[row]]\nrow = "{ROW1}"\nkind = "row"\nkey = "fix-1"\nreplaces = "{ROW1}"\nlibrary = "plans"\n'
                             f'item = "PLN-0001"\nitem_sha256 = "{sha}"\nrow_sha256 = "{rsha}"\nscore = "partly"\nreason = "less than first said"\nintent = "meets intent"\nevidence = []\n')
        self.assertEqual(self.check(fixed, earlier=self.text), ([], []))

    # ---- exit codes
    def test_exit_codes(self):
        good = write(self.dir, "good.toml", self.text)
        self.assertEqual(inproc(["check", good, GUIDE])[0], 0)
        code, out, err = inproc(["check", good])
        self.assertEqual(code, 3)                     # only a note: no guide, so completeness was not checked
        self.assertIn("note", err)
        bad = write(self.dir, "bad.toml", mutate(self.text, ROW1, 'score = "done"', 'score = ""'))
        self.assertEqual(inproc(["check", bad, GUIDE])[0], 1)
        self.assertEqual(inproc(["check", self.dir / "none.toml", GUIDE])[0], 2)
        self.assertEqual(inproc(["check", write(self.dir, "junk.toml", "= = ="), GUIDE])[0], 2)
        self.assertEqual(inproc(["check", good, write(self.dir, "junk.md", "not a guide")])[0], 2)
        code, out, _ = inproc(["check", bad, GUIDE, "--json"])
        said = json.loads(out)
        self.assertEqual((code, said["ok"], said["error"]["code"]), (1, False, "rejected"))
        self.assertTrue(said["error"]["problems"])

    def test_another_guide_is_a_note_and_never_a_verdict(self):
        other = tmp(self)
        stale = self.text.replace(self.guide["sha256"], "1" * 64)
        problems, notes = self.check(stale)
        self.assertEqual(problems, [])
        self.assertTrue(any("another guide" in n for n in notes))

    def test_nothing_in_the_ledger_check_says_a_score_is_wrong(self):
        for word in ledger.allowed("row"):
            problems, notes = self.check(setrow(self.text, ROW1, word, "a reason"))
            self.assertEqual((problems, notes), ([], []))        # every allowed word, whatever the evidence, is accepted


class Shape(unittest.TestCase):
    """The ledger's shape is a public hand-off to LEARN: written once in code, once in docs/ledger.md, and the two are held equal."""

    DOC = (EXAMPLES.parent / "docs" / "ledger.md").read_text(encoding="utf-8")

    def test_ledger_describe_prints_the_shape(self):
        code, out, _ = inproc(["ledger", "describe", "--json"])
        said = json.loads(out)
        self.assertEqual((code, said["ok"], said["command"]), (0, True, "ledger describe"))
        self.assertEqual(said["data"], ledger.shape())
        self.assertEqual(json.loads(inproc(["ledger", "describe"])[1]), ledger.shape())

    def test_every_key_of_the_shape_is_in_the_form_the_check_reads(self):
        said = ledger.shape()
        self.assertEqual(set(said["top"]), ledger.TOP_KEYS)
        self.assertEqual(set(said["tables"]["row"]), ledger.ROW_KEYS)
        self.assertEqual(set(said["tables"]["objective"]), ledger.OBJECTIVE_KEYS)
        self.assertEqual(set(said["row_kinds"]), set(ledger.SCORED))
        for table in (said["top"], *said["tables"].values()):
            for key, row in table.items():
                self.assertEqual(set(row), {"type", "required", "means"}, key)

    def test_the_page_names_every_key_and_every_word(self):
        said = ledger.shape()
        for section, table in (("top", said["top"]), ("row", said["tables"]["row"]), ("objective", said["tables"]["objective"])):
            for key in table:
                self.assertIn(f"| `{key}` |", self.DOC, f"{section}: {key}")
        for kind in said["row_kinds"].values():
            for word in kind["words"]:
                self.assertIn(f"`{word}`", self.DOC)
        for key in ("kind", "key", "row", "item", "item_sha256", "row_sha256", "library", "score", "reason", "evidence", "replaces", "unplanned", "read"):
            self.assertIn(key, said["tables"]["row"] if key != "read" else said["tables"]["objective"])
        for word in (ledger.SCHEMA, "[[row]]", "[[objective]]", "LEARN"):
            self.assertIn(word, self.DOC)

    def test_the_words_of_the_shape_are_the_words_the_check_allows(self):
        said = ledger.shape()["row_kinds"]
        for kind in ledger.SCORED:
            self.assertEqual(said[kind]["words"], list(ledger.allowed(kind)))
            self.assertIn("unknown", said[kind]["words"])

    def test_each_shipped_filled_ledger_uses_only_the_shape(self):
        said = ledger.shape()
        for cycle in ("cycle1", "cycle2"):
            text = (EXAMPLES / cycle / "ledger-filled.toml").read_text(encoding="utf-8")
            data = tomllib.loads(text)
            self.assertEqual(set(data) - {"row", "objective"}, set(said["top"]) - {"row", "objective"})
            for row in data["row"]:
                self.assertLessEqual(set(row), set(said["tables"]["row"]))
                kind = row.get("kind", "row")
                self.assertIn(row["score"], said["row_kinds"][kind]["words"])
            for row in data["objective"]:
                self.assertLessEqual(set(row), set(said["tables"]["objective"]))
                self.assertIn(row["score"], said["row_kinds"]["objective"]["words"])
        second = tomllib.loads((EXAMPLES / "cycle2" / "ledger-filled.toml").read_text(encoding="utf-8"))
        self.assertTrue(any(r.get("unplanned") for r in second["row"]))
        self.assertTrue(any(r.get("replaces") for r in second["row"]))


if __name__ == "__main__":
    unittest.main()
