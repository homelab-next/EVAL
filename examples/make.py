"""Make the invented examples BY RUNNING the library: `python3 examples/make.py FOLDER` (a folder that holds no cycle1 or cycle2 yet).

Nothing here is real: a plan of ten invented items (roles, no persons), outcomes and issues written on the library's own forms, a
Strat2Task-style document with two measures and one objective. The guide and the blank ledger are made by `eval`. A ledger is then
filled the way a scorer would fill it (a stand-in: by text replacement, with invented scores); `eval check` accepts it. A second
cycle revises the plan (one item reworded), adds outcomes, hands in the earlier ledger and the earlier guide, and makes the second
guide. A test makes the examples again and compares them, byte for byte, with the committed ones.
"""

import json
import os
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from evallib.spine import inputs, phasedoc  # noqa: E402

T_PLAN1, T_PLAN2 = "2026-12-01T09:00:00Z", "2026-12-15T09:00:00Z"
T_GUIDE1, T_GUIDE2 = "2026-12-10T09:00:00Z", "2026-12-17T09:00:00Z"
T_LEDGER1 = "2026-12-11T10:00:00Z"
T_GOALS = "2026-11-30T09:00:00Z"
GOAL = "GOAL-LOE-0001-O-01"
GOAL_TEXT = "Every account on the list has a named owner, and no account is left that nobody claims."
SERVE = {3: "goal", 4: "goal", 1: "criteria"}       # the plan items that say what they are for: a goal of a goals document, or the plan's own criteria
OFF_FORM = ("Notes from the programme lead, not on any form.\n"
            "PLN-0009 was reported by phone on the fourteenth; nothing was written down.\n"
            "The audit role asked for a copy of the weekly list.\n"
            "Nothing else was agreed at the meeting.\n")
SCORER = "person:scoring-lead"
TEXTS = [
    "Review the weekly access list for every system.",
    "Record the owner of each system on the access list.",
    "Remove accounts that nobody claims.",
    "Check that each remaining account has a second approver.",
    "Move the shared accounts to named accounts.",
    "Write the weekly check into the operations calendar.",
    "Run the weekly check for four weeks in a row.",
    "Brief the system owners on the new check.",
    "Report the weekly counts to the programme lead.",
    "Retire the old paper access list.",
]
EXTRA = [("LIM-0001", "limit", "At most three accounts are moved in one week."),
         ("LIM-0002", "limit", "No account is removed on a Friday."),
         ("LIM-0003", "limit", "PLN-0005 waits until PLN-0002 is done."),
         ("CRT-0001", "criteria", "Every system has a claimed owner and a weekly check.")]       # limits and a goal-like item: no row for them
REWORDED = "Remove accounts that nobody claims, after the owner has been asked twice."


def eval_cli(*argv, cwd=REPO):
    done = subprocess.run([sys.executable, "-B", "-m", "evallib", *map(str, argv)], capture_output=True, cwd=cwd,
                          env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONPATH": str(REPO), "LC_ALL": "C", "TZ": "UTC"},
                          timeout=300)
    return done.returncode, done.stdout.decode("utf-8"), done.stderr.decode("utf-8")


def must(*argv):
    code, out, err = eval_cli(*argv)
    assert code in (0, 3), (argv, code, err)
    return out


def goals(folder):
    """The goals document of the case: one goal, which some plan items rest on."""
    data = {"library": "goals", "version": "0.1.0", "case": "C-EXAMPLE", "made_at": T_GOALS, "headline": "1 goal, current.", "built_from": [],
            "revised_from": None, "items": [phasedoc.new_item(GOAL, "goal", GOAL_TEXT, rests_on=[])]}
    new, _ = phasedoc.prepare(data)
    name = phasedoc.file_name("goals", T_GOALS)
    (folder / name).write_text(phasedoc.render(new), encoding="utf-8")
    return name, new


def plan(folder, made_at, texts, revised=None, change=None, decision=None, goal=None):
    rest = [{"input": goal[1]["sha256"], "id": GOAL}] if goal else []
    items = [phasedoc.new_item(f"PLN-{n:04d}", "item", text, rests_on=rest if SERVE.get(n) == "goal" else [],
                               under=["CRT-0001"] if SERVE.get(n) == "criteria" else None) for n, text in enumerate(texts, 1)]
    items += [phasedoc.new_item(ident, kind, text, rests_on=[]) for ident, kind, text in EXTRA]
    data = {"library": "plans", "version": "0.1.0", "case": "C-EXAMPLE", "made_at": made_at, "items": items,
            "headline": f"{len(items)} planned items, all current.",
            "built_from": [{"name": goal[0], "kind": "phase-document", "sha256": goal[1]["sha256"]}] if goal else [], "revised_from": None}
    if revised:
        data["revised_from"] = {"name": revised[0], "sha256": revised[1]}
        data["built_from"] = [*data["built_from"], decision[1]]
        data["changes"] = [change]
        data["read"] = [{"kind": "decision", "input": decision[1]["sha256"], "id": "dec-reword", "effect": "applied"}]
        data["headline"] = f"{len(items)} planned items; one reworded by a decision."
    new, _ = phasedoc.prepare(data)
    name = phasedoc.file_name("plans", made_at)
    (folder / name).write_text(phasedoc.render(new), encoding="utf-8")
    return name, new


def form(command, document, item, *, folder, name, replace, extra=""):
    text = must(*command, *([document] if document else []), *([item] if item else []))
    for old, new in replace:
        assert old in text, (old, text)
        text = text.replace(old, new, 1)
    (folder / name).write_text(text + extra, encoding="utf-8")


def outcome(folder, name, document, item, result, what, by, when, evidence=(), values=(), ident=None):
    extra = "".join(f'\n[[values]]\nmeasure = "{m}"\nvalue = {v}\nunit = "{u}"\nhow = "{h}"\n' for m, v, u, h in values)
    form(["outcome", "new"], document, item, folder=folder, name=name, extra=extra, replace=[
        ('result = ""', f'result = "{result}"'), ('what = ""', f'what = "{what}"'),
        ('evidence = []', "evidence = [" + ", ".join(f'"{e}"' for e in evidence) + "]"),
        ('by = "person:"', f'by = "{by}"'), ('made_at = ""', f'made_at = "{when}"')])
    if ident:                      # a second record about one item needs an `id` of its own
        path = folder / name
        path.write_text(re.sub(r'(?m)^id = "out-[0-9a-f]{8}"', f'id = "{ident}"', path.read_text(encoding="utf-8"), count=1), encoding="utf-8")


def issue(folder, name, document, item, kind, what, when):
    form(["issue", "new"], document, item, folder=folder, name=name, replace=[
        ('kind = ""', f'kind = "{kind}"'), ('what = ""', f'what = "{what}"'), ('by = "person:"', 'by = "person:operations-role"'),
        ('made_at = ""', f'made_at = "{when}"')] + ([] if item else [('phase = ""', 'phase = "plans"')]))


def score(text, row, word, reason="", evidence=(), read=()):
    """Fill one row of a blank ledger the way a scorer would."""
    at = text.index(f'row = "{row}"')
    end = text.find("\n[[", at)
    end = len(text) if end < 0 else end
    block = text[at:end]
    block = block.replace('score = ""', f'score = "{word}"', 1).replace('reason = ""', f'reason = "{reason}"', 1)
    if evidence:
        block = block.replace("evidence = []", "evidence = [" + ", ".join(f'"{e}"' for e in evidence) + "]", 1)
    if read:
        block = block.replace("read = []", "read = [" + ", ".join(f'"{r}"' for r in read) + "]", 1)
    return text[:at] + block + text[end:]


def grade(text, row, word, why=""):
    """Give one row of a ledger its intent grade the way a scorer would (a stand-in, invented)."""
    at = text.index(f'row = "{row}"')
    end = text.find("\n[[", at)
    end = len(text) if end < 0 else end
    block = text[at:end].replace('intent = ""', f'intent = "{word}"', 1).replace('intent_why = ""', f'intent_why = "{why}"', 1)
    return text[:at] + block + text[end:]


MISSING = "No intent was handed in for this piece of work."
GRADES = (("does not meet intent", "It was done, but the criteria needs an owner claimed for every system, which a review alone does not give."),
          ("meets intent", ""),
          ("meets intent", "Accounts that nobody claims can no longer be used, which is what the goal asks."),
          ("partly meets intent", "Three of five accounts have a second approver; the goal needs every account owned."),
          ("cannot tell", MISSING), ("cannot tell", MISSING), ("cannot tell", MISSING), ("cannot tell", MISSING),
          ("cannot tell", MISSING + " Nothing was handed in."), ("cannot tell", MISSING + " Nothing was handed in."))


def main(argv):
    if len(argv) != 1 or (Path(argv[0]) / "cycle1").exists() or (Path(argv[0]) / "cycle2").exists():
        print("usage: make.py FOLDER   (a folder that holds no cycle1 or cycle2 yet)", file=sys.stderr)
        return 2
    root = Path(argv[0])
    one, two = root / "cycle1", root / "cycle2"
    for folder in (one / "outcomes", one / "issues", two / "outcomes", two / "issues"):
        folder.mkdir(parents=True)
    # the plan, and the Strat2Task-style document with its measures
    gname, gdoc = goals(one)
    name1, doc1 = plan(one, T_PLAN1, TEXTS, goal=(gname, gdoc))
    (one / "notes-from-lead.txt").write_text(OFF_FORM, encoding="utf-8")
    tasking = {"schema": "s2t-tasking/2", "id": "TK-PLN-0002", "library": "s2t", "task": {"id": "PLN-0002"},
               "trace": [{"id": "O-01", "level": "objective", "statement": "Every system has a claimed owner and a weekly check."}],
               "measures": {"mop": [{"id": "M-01", "kind": "mop", "question": "How many systems were checked this week?",
                                     "indicator": "count at the weekly check", "target": "at least 5", "target_by": "person:programme-role"}],
                            "moe": [{"id": "M-02", "kind": "moe", "question": "How long did an unclaimed account stay?",
                                     "indicator": "days an unclaimed account stays", "target": "gone within the agreed window",
                                     "target_by": "person:programme-role"},
                                    {"id": "M-03", "kind": "moe", "question": "How many accounts were shared?",
                                     "indicator": "shared accounts found at the weekly check"}]}}
    for folder in (one, two):
        (folder / "tasking-1.json").write_text(json.dumps(tasking, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    plan1 = one / name1
    # cycle 1: outcomes for most items (one done-differently, one not-done, two with none), two issues (one with no item)
    sha = {i["id"]: i["sha256"] for i in doc1["items"]}
    plan_arg = str(plan1)
    spec = [
        (1, "done", "", ["checklist:weekly-list-1"], []),
        (2, "done", "", ["checklist:weekly-list-2"], [("M-01", 4, "systems", "counted at the weekly check")]),
        (3, "done-differently", "Disabled first, not removed.", ["ticket:acct-cleanup"], []),
        (4, "partly", "Three of five are in place.", ["ticket:approver-list"], []),
        (5, "not-done", "Left as they were.", [], []),
        (6, "done", "", ["calendar:weekly-check"], []),
        (7, "done", "", ["log:weekly-run-1", "log:weekly-run-2"], []),
        (8, "not-applicable", "Lead did it.", [], []),
    ]
    for n, result, what, evidence, values in spec:
        outcome(one / "outcomes", f"outcome-{n}.toml", plan_arg, f"PLN-{n:04d}", result, what, "person:operations-role",
                f"2026-12-0{min(n, 8)}T10:00:00Z", evidence, values)
    # a model's own grade of its own work: an outcome that carries a score from the method that did it (laid beside the row, never redone)
    outcome(one / "outcomes", "outcome-1-checker.toml", plan_arg, "PLN-0001", "done", "", "model:checker-role",
            "2026-12-02T10:00:00Z", ["report:checker-run-1"], [("M-02", 6, "days", "counted by the access-list checker itself")], ident="out-checker-1")
    issue(one / "issues", "issue-1.toml", plan_arg, "PLN-0004", "blocked", "Two approvers were away.",
          "2026-12-04T11:00:00Z")
    issue(one / "issues", "issue-2.toml", None, None, "unclear", "The counts have no agreed unit.", "2026-12-06T11:00:00Z")
    # the guide and the blank ledger (made by the library)
    must("phase", plan1, one / gname, one / "tasking-1.json", one / "notes-from-lead.txt", one / "outcomes", one / "issues", "--case",
         "C-EXAMPLE", "--made-at", T_GUIDE1, "--out", one)
    guide1 = one / "EVAL_20261210T090000Z.md"
    assert guide1.is_file()
    blank = must("ledger", "new", guide1, "--made-at", T_LEDGER1)
    (one / "ledger-blank.toml").write_text(blank, encoding="utf-8")
    # a scorer fills it (a stand-in): every row a word, reasons where the rules ask, evidence named, the objective's rows read
    led = blank.replace('by = "person:"', f'by = "{SCORER}"')
    rows = [f"ROW-plans-PLN-{n:04d}" for n in range(1, 11)]
    led = score(led, rows[0], "done", evidence=["checklist:weekly-list-1"])
    led = score(led, rows[1], "done", evidence=["checklist:weekly-list-2"])
    led = score(led, rows[2], "done-differently", "Disabled first, not removed.", ["ticket:acct-cleanup"])
    led = score(led, rows[3], "partly", "Three of five are in place.", ["ticket:approver-list"])
    led = score(led, rows[4], "not-done")
    led = score(led, rows[5], "done", evidence=["calendar:weekly-check"])
    led = score(led, rows[6], "done", evidence=["log:weekly-run-1", "log:weekly-run-2"])
    led = score(led, rows[7], "not-applicable", "Lead did it.")
    led = score(led, rows[8], "unknown")
    led = score(led, rows[9], "unknown")
    for row, (word, why) in zip(rows, GRADES):
        led = grade(led, row, word, why)
    led = score(led, "MEAS-s2t-M-01", "not-met")
    led = score(led, "MEAS-s2t-M-02", "not-met")
    led = score(led, "MEAS-s2t-M-03", "no-target")
    led = score(led, "OBJ-s2t-O-01", "partly-met", read=rows[:8] + ["MEAS-s2t-M-01"])
    led = led.rstrip("\n") + (
        '\n\n[[row]]\nrow = "UNPLANNED-1"\nkind = "row"\nunplanned = true\nlibrary = "plans"\nitem = ""\nitem_sha256 = ""\nrow_sha256 = ""\n'
        'score = "done"\nreason = "The weekly list was also sent to the audit role."\nevidence = ["mail:audit-copy"]\n')
    filled1 = one / "ledger-filled.toml"
    filled1.write_text(led, encoding="utf-8")
    code, out, err = eval_cli("check", filled1, guide1, "--plan", plan1)
    assert not err.strip(), err
    assert code == 0, (out, err)
    # cycle 2: the plan revised (PLN-0003 reworded by a decision), new outcomes, the earlier ledger and guide handed in
    dec = {"schema": "phase-decision/1", "id": "dec-reword",
           "about": {"library": "plans", "item": "PLN-0003", "item_sha256": sha["PLN-0003"]}, "decision": "accept",
           "reason": "The wording now says the owner is asked twice.", "by": "person:planning-role", "made_at": "2026-12-14T09:00:00Z"}
    (two / "decision-1.json").write_text(json.dumps(dec, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    drow = inputs.read_input(two / "decision-1.json").row()
    texts2 = list(TEXTS)
    texts2[2] = REWORDED
    ident = "PLN-0003"
    old_hash = sha[ident]
    new_item = phasedoc.item_sha256(phasedoc.new_item(ident, "item", REWORDED, rests_on=[]))
    assert new_item != old_hash
    (two / gname).write_bytes((one / gname).read_bytes())
    (two / "notes-from-lead.txt").write_text(OFF_FORM + "PLN-0010 was signed off on the sixteenth.\n", encoding="utf-8")
    name2, doc2 = plan(two, T_PLAN2, texts2, revised=(name1, doc1["sha256"]), decision=(None, drow), goal=(gname, gdoc),
                       change={"item": ident, "change": "changed", "cause": {"kind": "decision", "input": drow["sha256"], "id": "dec-reword",
                                                                          "name": "decision-1.json"}})
    plan2 = two / name2
    # the outcomes of cycle 1 are handed in again (their copies), and new ones for items 9 and 10
    for source in sorted((one / "outcomes").iterdir()):
        (two / "outcomes" / source.name).write_bytes(source.read_bytes())
    for source in sorted((one / "issues").iterdir()):
        (two / "issues" / source.name).write_bytes(source.read_bytes())
    outcome(two / "outcomes", "outcome-9.toml", str(plan2), "PLN-0009", "done", "", "person:operations-role", "2026-12-16T10:00:00Z",
            ["report:week-3"])
    outcome(two / "outcomes", "outcome-10.toml", str(plan2), "PLN-0010", "not-done", "The paper list is in use.",
            "person:operations-role", "2026-12-16T11:00:00Z", [],
            [("M-02", '"six days"', "", "read from the access log")])
    (two / "ledger-cycle1.toml").write_bytes(filled1.read_bytes())
    (two / name1).write_bytes(plan1.read_bytes())
    (two / "EVAL_20261210T090000Z.md").write_bytes(guide1.read_bytes())
    must("phase", plan2, two / name1, two / gname, two / "tasking-1.json", two / "notes-from-lead.txt", two / "outcomes", two / "issues",
         two / "ledger-cycle1.toml",
         two / "EVAL_20261210T090000Z.md", "--case", "C-EXAMPLE", "--made-at", T_GUIDE2, "--out", two)
    must("ledger", "new", two / "EVAL_20261217T090000Z.md", "--made-at", "2026-12-18T10:00:00Z", "--out", two)
    # the second cycle's ledger, filled the same way: a correction names the row it replaces, an unplanned row is marked
    blank2 = (two / "LEDGER_20261218T100000Z.toml").read_text(encoding="utf-8")
    led2 = blank2.replace('by = "person:"', f'by = "{SCORER}"')
    led2 = score(led2, rows[0], "done", evidence=["checklist:weekly-list-1"])
    led2 = score(led2, rows[1], "done", evidence=["checklist:weekly-list-2"])
    led2 = score(led2, rows[2], "done-differently", "Disabled first; owner asked twice.", ["ticket:acct-cleanup"])
    led2 = score(led2, rows[3], "partly", "Three of five are in place.", ["ticket:approver-list"])
    led2 = score(led2, rows[4], "not-done")
    led2 = score(led2, rows[5], "done", evidence=["calendar:weekly-check"])
    led2 = score(led2, rows[6], "done", evidence=["log:weekly-run-1", "log:weekly-run-2"])
    led2 = score(led2, rows[7], "not-applicable", "Lead did it.")
    led2 = score(led2, rows[8], "done", evidence=["report:week-3"])
    led2 = score(led2, rows[9], "not-done")
    for row, (word, why) in zip(rows, GRADES):
        led2 = grade(led2, row, word, why)
    led2 = score(led2, "MEAS-s2t-M-01", "not-met")
    led2 = score(led2, "MEAS-s2t-M-02", "not-met")
    led2 = score(led2, "MEAS-s2t-M-03", "no-target")
    led2 = score(led2, "OBJ-s2t-O-01", "partly-met", read=rows[:8] + ["MEAS-s2t-M-01"])
    ident4 = "PLN-0004"
    sha4 = next(i["sha256"] for i in phasedoc.parse(two / "EVAL_20261217T090000Z.md")[0]["items"] if i["id"] == rows[3])
    led2 = led2.rstrip("\n") + (
        '\n\n[[row]]\nrow = "UNPLANNED-1"\nkind = "row"\nunplanned = true\nlibrary = "plans"\nitem = ""\nitem_sha256 = ""\nrow_sha256 = ""\n'
        'score = "done"\nreason = "The weekly list was also sent to the audit role."\nevidence = ["mail:audit-copy"]\n'
        f'\n[[row]]\nrow = "{rows[3]}"\nkind = "row"\nkey = "{rows[3]}-b"\nreplaces = "{rows[3]}"\nlibrary = "plans"\nitem = "PLN-0004"\n'
        f'item_sha256 = "{sha[ident4]}"\nrow_sha256 = "{sha4}"\nscore = "done"\nreason = "The fifth approver was confirmed after the first scoring."\n'
        'intent = "meets intent"\nintent_why = ""\nevidence = ["ticket:approver-list"]\n')
    filled2 = two / "ledger-filled.toml"
    filled2.write_text(led2, encoding="utf-8")
    code, out, err = eval_cli("check", filled2, two / "EVAL_20261217T090000Z.md", "--plan", plan2)
    assert code == 0, (out, err)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
