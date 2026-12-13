# The commands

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
