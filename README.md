# EVAL

EVAL: Effectiveness, Variances, Assessment, Ledger.

**EVAL scores nothing.** It says how to score what was done against what was planned, and it checks that a filled ledger is
complete. A person or an agent does the scoring. A filled ledger is a stated record, not a proof. This is usable for exercises only:
no person has reviewed it.

EVAL is a phase module of the family of plan libraries. It is handed documents (the plan that was acted on, the outcomes and issues
written about it, the measures of a Strat2Task-style document, its own earlier guide and an earlier filled ledger) and hands back ONE
Markdown document: the scoring guide. For each planned item, measure and objective the guide says what was planned, puts what was
handed in beside it, says how to score, and leaves the score blank. It takes no action, keeps nothing between calls and reads no
clock. Python standard library only; Apache-2.0.

```sh
python3 -m evallib phase examples/cycle1/PLANS_20261201T090000Z.md examples/cycle1/GOALS_20261130T090000Z.md examples/cycle1/outcomes examples/cycle1/issues examples/cycle1/tasking-1.json examples/cycle1/notes-from-lead.txt --case C-EXAMPLE --made-at 2026-12-10T09:00:00Z
python3 -m evallib ledger new examples/cycle1/EVAL_20261210T090000Z.md --made-at 2026-12-11T10:00:00Z
python3 -m evallib check examples/cycle1/ledger-filled.toml examples/cycle1/EVAL_20261210T090000Z.md
python3 -m evallib check examples/cycle1/ledger-blank.toml examples/cycle1/EVAL_20261210T090000Z.md  # exit 1: every score is blank
```

## The commands

There is no installed script: from a checkout every command is run as `python3 -m evallib ...`, and `eval` in the table and the prose below
stands for that (it is the name the family's registry gives the command).

| Command | What it does |
|---|---|
| `eval phase [INPUT...] [--case ID] [--made-at TIME] [--out DIR] [--context DIR] [--rows-from TOKEN ...] [--json]` | the scoring guide, a `phase-document/1` (contract 17.2); `--out` needs `--made-at` and prints the file's NAME; a file is never written over; `--rows-from` (repeatable) says which modules' documents give rows; `--help` prints usage |
| `eval ledger new GUIDE [--out DIR --made-at TIME]` | the blank ledger of a guide, a TOML form (`eval-ledger/1`) |
| `eval ledger describe [--json]` | the shape of `eval-ledger/1`: every key, every allowed word, the intent grade's two keys (`docs/ledger.md`; a public hand-off to LEARN) |
| `eval check LEDGER [GUIDE] [--earlier LEDGER] [--plan DOCUMENT ...]` | the FORM of a filled ledger; never whether a score is right. With `--plan`, each row's `item_sha256` is read against the item's own hash there (a difference is a note). Exit 0 complete, 1 a form problem, 3 only notes, 2 unreadable |
| `eval outcome new DOCUMENT ITEM`, `eval issue new [DOCUMENT] [ITEM]` | the family's blank forms (17.9) |
| `eval record check FILE` | the form of a filled outcome or issue |
| `eval describe`, `catalogue`, `get`, `list`, `gaps` | the family surface; EVAL's reference content is its scoring words and rules |
| `python3 -m evallib.mcp` | a read-only MCP server: `eval_describe`, `eval_phase`, `eval_check_ledger` |

Add `--json` to any command but `phase` for a `library-answer/1`; with `--json`, `phase` prints only the data block as one line.

## The private folder

`--context DIR` (else the folder `FAMILY_PRIVATE_DIR` names; the argument wins) names the family's one private folder; only its
`eval/` subfolder is read, and only `eval/inputs/`: files and folders the operator puts there (an earlier ledger, a scorer's notes,
outcomes, issues) are handed to `eval phase` as inputs after those on the command line, read as hostile data like any input. A link
is never followed. A folder that is missing, has no `eval/` or cannot be read is a plain note on stderr and exit 3 (the guide is still
made); nothing is fetched and nothing is written. With neither the option nor the variable, every output is what it was. `eval describe`
lists `--context` and `FAMILY_PRIVATE_DIR` under `private_inputs` and the folder under `overlay`. See `evallib/context.py`.

## What the guide holds

A guide is Markdown for a person first, the exact data last (contract 17.3, revision 6 patch 2: EVAL's spine, `evallib/spine/`, is HUB's, and
`eval describe --json` says `part17_revision: 6` and `part17_patch: 2`, `phase.lessons: "none"`; a lesson that asks for attention is read once and listed under "For your attention", only `asks: change` is proposed). Under "Needs a person" it lists scoring the ledger and every gap a person could
close. Only work is scored: a row is made for a handed-in item whose kind the registry says `acts: true` (a plan `step`, a `collection`, a hand-written work item, a Strat2Task `task`), never for a limit, a goal, a line, an effect, an objective, a strategy or an authority; a measure on any item still makes a measure row. Where two documents plan one piece of work, `--rows-from plans` takes rows from the plan alone (the guide says which modules gave rows, and records the argument). Under "What to do" the rows to score come first, one table for each source, under a heading that names the module (`From plans`):
the row's ID and what was planned. The module whose item the row scores is the row's `for` (in the hash), not a shown label. What was
handed in goes BESIDE the row, as the `beside` rows, printed as one line under the table (`<ID>: Outcome: partly: ...; Evidence: ...;
Issue: ...; Last time: ...`): the outcome (and, where the item's wording was reworded since, what it was written against), the evidence
named, the issues logged, last time's score. Within a group the rows with something handed in come first; then the lane
`Nothing handed in` lists the rows with nothing: such a row has no `beside` row and no line (17.12.36); all of them are named in ONE gap, as are all the measures with no value. Each table's lines are printed directly under that table. A plan's own lane
`Already done by record` is kept: the row is listed there with the plan's record beside it (`Plan's record`), and the lane is no score. A
lane is not in the row's hash, nor is `beside`, so a row that gains an outcome or shows last time's score is the same item, byte for byte.
A measure row carries the measure it concerns and, only where the measure has a target, `Success` in plain words (`at least 5`); its
recorded value is an `Outcome` row beside it, or the measure is listed under the lane `No value recorded`. A table has at most four `shown` columns.
EVAL never compares the two. After the work, under HUB's `How to read this`, come the legend: each allowed word and exactly what it
means, and the rules the scorer applies. The legend is not counted in the two screens.

### The intent grade

Throughout, `Intent` is the intent that is wanted (the goal the work serves); the grade given to the output against it is the intent grade (`Intent grade`), and the two are different things.

For every piece of work (a row for an item that is `acts: true`) the guide holds four things side by side, and says each only once. The request is the
row's own words (its `What` cell). The output is the `Outcome` and `Evidence` beside the row. Beside it the guide lays, each with where it came from
(as `beside` rows, which are not in the row's hash): `Intent` (the goal the item serves and, where the documents handed in give it, the effect or
objective behind that goal, in their own words, found through the item's `rests_on`, `under` and `group`; a Strat2Task-style tasking that names the
task gives its objective) and `Plan` (what is about that row: the plan item's own module, role and order where the plan gives them, and a limit only
when the limit names this item's ID in its text, `concerns`, `under` or `rests_on`). Limits that name no item bear on every row and are listed once, in
the legend, under `Limits of the plan that bear on every row`, never per row. In a later cycle `Last time` shows the earlier `intent` word and its
reason beside the earlier score. Where no document gives the intent, no row pretends: one gap, `no intent was handed in for these rows`, lists the rows; where no outcome
was handed in, the row is under `Nothing handed in`. The legend states the grade once: `meets intent`, `partly meets intent`, `does not meet
intent` and `cannot tell`, each with its criteria. **A piece of work can be `done` and still `does not meet intent`, and `done-differently` and
`meets intent`: the two grades answer different questions.** The intent grade is the floor that always works, also when there is no measure at all;
standard scoring (the item, measure and objective words, and a measure's target) stays as it was. EVAL does not grade: a person or an agent writes
`intent` and `intent_why` on the ledger's row, and `eval check` reads only that the word is one of the four and the why is there when required.
A ledger made before the grade, with no `intent` key, is still valid (a note).

An outcome that itself carries a score from the method that did the work (its `[[values]]`) is laid beside the row as `Scored by the method`, with who
and what: it is read, never redone and never judged. A text or Markdown file handed in that is no form (no family record, no phase document) is
carried: it is the owner's text, hashed (a `built_from` row of kind `text`); a line of it that names an ID the guide holds (a row's ID, or the planned
item's, measure's or objective's own ID) is laid beside that row as `Handed in (not on a form)`, and the rest is counted once, with the file's name,
in a note under "Not used" (`handed in and not placed`; never a fault, never an error). A binary or oversized file stays unused with its reason.

The scoring words:

| For | Words |
|---|---|
| an item | `done`, `done-differently`, `partly`, `not-done`, `not-applicable`, `unknown` |
| a measure | `met`, `not-met`, `no-value`, `no-target` |
| an objective | `met`, `partly-met`, `not-met`, `unknown`: a person's assessment, never an average |
| the intent of a piece of work | `meets intent`, `partly meets intent`, `does not meet intent`, `cannot tell` (the ledger's `intent`, with `intent_why`) |

## The cycle

Hand the guide back with the new outcomes and, once it is filled, the ledger: each row then shows last time's score beside it
(a `Last time` row, cited `<row>` or `<row>#<key>` for a correction; objectives too); a row changes only when the plan's wording (or a
measure) changes, and the change names its cause (see `docs/notes.md`, "Following revision 3", "Following revision 4" and "Following revision 5" (patches 1 and 2)). A plan that supersedes an earlier one,
handed in with outcomes written against the earlier one, has each outcome laid beside the new item that rests on the old item, or
listed under a gap that says the new plan does not carry the item. `examples/` holds two invented cycles made by running the
library (`python3 examples/make.py FOLDER`); a test makes them again and compares every byte.

## More

`docs/ledger.md` (the ledger's shape), `docs/outline.md` (what EVAL is for), `docs/phase-spec.md` (what `phase` does), `docs/contract-17.md` (the phase-document
contract, from the HUB repository), `docs/notes.md` (every point settled while building; "The intent grade" says what it is, what it is not and what is awkward), `docs/testing.md` (the tests).
