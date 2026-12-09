# Testing

Run the whole suite from the repository root:

    python3 -m unittest discover -t . -s tests

It needs only the Python standard library. Where the sibling repository HUB lies beside this one (`../HUB`), or `EVAL_HUB` names it (a worktree has no sibling), the tests that use HUB's
code read it from there, never write into it, and run HUB's independent checker and conformance kit against `eval phase`; where it
does not, those tests are skipped cleanly and the suite still means something: the same rules are re-stated in EVAL's own tests.

| File | What it holds |
|---|---|
| `test_spine.py` | each vendored file of `evallib/spine/` equals HUB's, the registry a consistent part of HUB's and `contract-17.md` equal to HUB's while the revision and patch agree (HUB's rule, `adopting.md` section 10; `contract.md` is not copied), `describe`'s `phase` block equals HUB's registry entry for `eval`, `part17_revision` is 5 and `part17_patch` 2, only the standard library is imported |
| `test_phase.py` | the phase spec row by row: rows, what is beside them, measures, the legend, gaps, plug and play, replay, input order, arguments, exit codes; a grep that no output holds a filled score |
| `test_cycles.py` | last time's score beside each row (`beside`, cited `<row>#<key>`); a score, outcome or issue moves no item's hash and makes no change; one change with several causes; not handed in again is not taken back; the second call changes nothing |
| `test_supersede.py` | HUB's supersede example: an outcome written against the superseded plan beside the new item that rests on the old one, or under a gap with the `not_carried` reason |
| `test_intent.py` | the intent grade: the Intent and Plan beside a work row (no repeat of the row's own words or its output; limits once) and where each came from, the hash of a row unmoved by them, `Scored by the method`, a text that is no form carried (a line beside its row, one note, a trap line withheld, a binary or oversized file unused), the ledger's `intent` and `intent_why` (form only; an older ledger is a note) and the legend |
| `test_ledger.py` | the form check, with one-break mutations (a dropped row, a blank score, a word of the wrong kind, a missing reason, an edited row, an unplanned row without the mark, an objective with no rows read); the ledger's shape (`eval ledger describe`, `docs/ledger.md` and the shipped filled ledgers hold the same keys and words) |
| `test_independent.py` | every guide passes HUB's `hublib.lint`, from the file alone and with its inputs, and the library's own check agrees |
| `test_revision5.py` | revision 5 patches 1 and 2: items for attention (`noted`, `For your attention`), `phase.lessons`, the rows assumption only for more than one module; only work gets a row, `--rows-from`, the item's own hash in the ledger and `eval check --plan`, one gap with `items`, each table's lines under that table, `phase --help`, catalogues, the forms, lessons |
| `test_revision6.py` | revision 6: a delegate's decision that counts (applied as a person's, `under` on its `read` row, the list and entry in `also`), one below the level, one a restraint stops, a list no person issued, a role or level that does not fit, a person's decision with a hostile list present, a hostile text in the list never copied, two lessons about one item named beside each other and one gap, deciding one leaving the other waiting |
| `test_conformance.py` | HUB's conformance kit against `eval phase`, and the same rules re-stated |
| `test_examples.py` | the examples are made again by `examples/make.py` and compared byte for byte; what they hold |
| `test_family.py`, `test_mcp.py`, `test_contract.py` | the family surface, the MCP server, and the family's shared contract test (copied unchanged; `contract_shapes.json` holds the shapes that may only grow) |
| `test_fuzz.py` | a seeded fuzz of hostile inputs and ledgers: never a traceback; every guide passes the library's own check |
| `test_tmp_hygiene.py`, `test_privacy.py` | every temporary folder is removed by its exact path; no private data, no trailer in the history |

Knobs:

- `EVAL_FUZZ=N` rounds of the fuzz (the default, 700, takes about ten seconds); `EVAL_FUZZ_SEED=S` the seed.
- `CONTRACT_WRITE_SHAPES=1` rewrites `tests/contract_shapes.json` (only when a schema's number goes up).

## Making the examples again

`examples/make.py FOLDER` runs the library and writes `cycle1/` and `cycle2/` into FOLDER (it refuses a folder that has them). To
refresh the committed ones after a change on purpose, remove `examples/cycle1` and `examples/cycle2` by those two exact paths and run
`python3 examples/make.py examples`. The scores in the filled ledger are a scripted stand-in for a scorer: invented, made by text
replacement, and accepted by `eval check`.

## Temporary folders

Tests make folders only through `tests/support.py`, which removes each by its exact path when the test ends. No test globs or
deletes anything else, and `test_tmp_hygiene.py` holds that by reading the code.
