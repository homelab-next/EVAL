# EVAL

EVAL: Effectiveness, Variances, Assessment, Ledger. Apache-2.0. Python 3.11 or later, standard library only.

**EVAL scores nothing.** It says how to score what was done against what was planned, and it checks that a filled ledger is
complete. A person or an agent does the scoring. A filled ledger is a stated record, not a proof. This is usable for exercises only:
no person has reviewed it.

EVAL is a phase module of the family of plan libraries. It is handed documents (the plan that was acted on, the outcomes and issues
written about it, the measures of a Strat2Task-style document, its own earlier guide and an earlier filled ledger) and hands back ONE
Markdown document: the scoring guide. For each planned item, measure and objective the guide says what was planned, puts what was
handed in beside it, says how to score, and leaves the score blank.

## Status

Version 0.4.3, on part 17 of the family contract at revision 6, patch 2 (`eval describe --json`). Built: the `phase` command (the scoring guide), the blank ledger and its form check, the intent grade, the cycle (a later guide shows last time's score beside each row), the family's blank forms and record check, and a read-only MCP server. Not built: any scoring; a score is always a person's or an agent's. `examples/` holds two invented cycles made by running the code.

## Try it

From a checkout. There is no installed script: from a checkout every command is run as `python3 -m evallib ...`, and `eval` in the table and the prose below
stands for that (it is the name the family's registry gives the command).

```sh
python3 -m evallib phase examples/cycle1/PLANS_20261201T090000Z.md examples/cycle1/GOALS_20261130T090000Z.md examples/cycle1/outcomes examples/cycle1/issues examples/cycle1/tasking-1.json examples/cycle1/notes-from-lead.txt --case C-EXAMPLE --made-at 2026-12-10T09:00:00Z
python3 -m evallib ledger new examples/cycle1/EVAL_20261210T090000Z.md --made-at 2026-12-11T10:00:00Z
python3 -m evallib check examples/cycle1/ledger-filled.toml examples/cycle1/EVAL_20261210T090000Z.md
python3 -m evallib check examples/cycle1/ledger-blank.toml examples/cycle1/EVAL_20261210T090000Z.md  # exit 1: every score is blank
```

The first prints the scoring guide (it is byte for byte `examples/cycle1/EVAL_20261210T090000Z.md`) and exits 0. The second prints the blank ledger, a TOML form, and exits 0. The third prints `complete` and exits 0. The fourth lists each blank score and exits 1.

## The commands

| Command | What it does |
|---|---|
| `eval phase [INPUT...]` | the scoring guide, a `phase-document/1` |
| `eval ledger new GUIDE`, `eval ledger describe` | the blank ledger of a guide; the shape of `eval-ledger/1` |
| `eval check LEDGER [GUIDE]` | the form of a filled ledger, never whether a score is right; exit 0 complete, 1 a form problem, 3 only notes, 2 unreadable |
| `eval outcome new`, `eval issue new`, `eval record check` | the family's blank forms and the check of a filled one |
| `eval describe`, `catalogue`, `get`, `list`, `gaps` | the family surface |
| `python3 -m evallib.mcp` | a read-only MCP server: `eval_describe`, `eval_phase`, `eval_check_ledger` |

Every flag is in `docs/commands.md`. Add `--json` to any command but `phase` for a `library-answer/1`.

## What it does not do

It takes no action, keeps nothing between calls and reads no clock. It scores nothing and never says that a score is right. It fetches nothing and writes nothing except a file you ask for with `--out`, and never over one that is there. Files handed in are read as hostile data; a link is never followed.

## Where it sits in the family

EVAL is one of the five modules of the main loop that HUB runs; it is handed the plan and the outcomes and hands its guide on, and its ledger goes to LEARN. The family is described in https://github.com/homelab-next/HUB/blob/main/docs/family.md.

## Read more

- `docs/commands.md`: every command and flag, the private folder
- `docs/guide.md`: what the guide holds, the intent grade, the scoring words, the cycle
- `docs/ledger.md`: the ledger's shape
- `docs/outline.md`: what EVAL is for; `docs/phase-spec.md`: what `phase` does
- `docs/contract-17.md`: the phase-document contract, from the HUB repository
- `docs/notes.md`: every point settled while building
- `docs/testing.md`: the tests

Tests: `python3 -m unittest discover -t . -s tests`.
