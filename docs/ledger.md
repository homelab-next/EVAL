# The ledger: `eval-ledger/1`

The ledger is the record a person or an agent makes by scoring a guide. **Its shape is a public hand-off to the LEARN library**: LEARN
reads a filled ledger and works from it, so every key and every word below is a promise. `eval ledger describe --json` prints this
same shape as data (`ledger.shape()` in `evallib/ledger.py` is its one source; `tests/test_ledger.py` holds this page and that data
equal). A change of the shape is a new schema number, never an edit of this one.

EVAL scores nothing and never says a score is right: `eval check LEDGER [GUIDE] [--earlier LEDGER] [--plan DOCUMENT ...]` reads the FORM only. A filled
ledger is a stated record, not a proof.

## The file

A TOML file. A blank one is made from a guide by `eval ledger new GUIDE`; a person fills it. The name `eval ledger new --out DIR
--made-at TIME` gives is `LEDGER_<YYYYMMDDTHHMMSSZ>.toml`. There is no clock: the times are given. `examples/cycle1/ledger-filled.toml`
and `examples/cycle2/ledger-filled.toml` are one filled ledger for each cycle (the second has an unplanned row and a correction).

## The top table

| Key | Type | Required | What it holds |
|---|---|---|---|
| `schema` | text | yes | always `eval-ledger/1` |
| `guide` | text | yes | the data hash (`sha256`) of the guide the ledger was made from: 64 lower-case hex digits |
| `by` | text | yes | who scored: `person:`, `model:` or `persona:` and a name |
| `made_at` | text | yes | when it was scored: UTC, `YYYY-MM-DDTHH:MM:SSZ` |
| `row` | list of tables | no | one `[[row]]` for each item row and measure row of the guide, and for each unplanned row and correction |
| `objective` | list of tables | no | one `[[objective]]` for each objective of the guide |

No other top key is allowed.

## `[[row]]`

| Key | Type | Required | What it holds |
|---|---|---|---|
| `row` | text | yes | the guide's item ID (`ROW-`, `MEAS-` or `OBJ-` and the rest): a plain token. A row of the guide is never renamed; an unplanned row has an ID of its own, such as `UNPLANNED-1` |
| `kind` | text | no | what the guide's row is: `row` (the default) or `measure-row`; in `[[objective]]` it is left out |
| `library` | text | no | the library the planned item or measure came from, as the guide says (empty for an unplanned row) |
| `item` | text | no | the planned item's own ID in that library (`PLN-0001`); the measure's or objective's own ID for a measure row or an objective; empty for an unplanned row |
| `item_sha256` | text | no | the hash (`sha256`) of the SCORED ITEM in its own document (the plan step's hash; for a measure the item that carries it, or the record that holds it), never the hash of a guide row; empty for an unplanned row |
| `row_sha256` | text | no | the hash (`sha256`) of the guide row when it was scored: with `guide`, it says what was in front of the scorer; may be left out, and is then not checked; empty for an unplanned row |
| `score` | text | yes | one word the guide allows for the row's kind (below); never blank, never a number or a percentage |
| `reason` | text | no | one line of at most 400 characters; required for `not-applicable`, `done-differently` and `partly` on an item row or a measure row, and for an unplanned row (what was done) |
| `evidence` | list of text | no | what the score relies on: 64-hex hashes and `name:place` locators, nothing else (no path) |
| `key` | text | no | a plain token naming this row inside the ledger, unique in it; the default is `row`. A correction has a new key |
| `replaces` | text | no | the `key` of the row in this ledger that this row corrects (the same `row`); the replaced row stays where it was, only the newest of a chain is the score |
| `unplanned` | boolean | no | `true` marks something done that the guide has no row for: a record, not a fault; only for a row the guide does not hold |

| `intent` | text | no | the INTENT GRADE of a piece of work (a row of kind `row` only): one of `meets intent`, `partly meets intent`, `does not meet intent`, `cannot tell`. Blank in the blank ledger. It answers a different question from `score` (see below). A ledger made before the intent grade has no such key and is still valid: `eval check` says so in a note |
| `intent_why` | text | no | one line of at most 400 characters; required when `intent` is `partly meets intent`, `does not meet intent` or `cannot tell` (what is missing, or whether the intent or the output is) |

No other key is allowed in a `[[row]]`.

## `[[objective]]`

The same keys as `[[row]]`, except that there is no `evidence` and there is `read`:

| Key | Type | Required | What it holds |
|---|---|---|---|
| `read` | list of text | yes | the guide's row IDs the scorer read before scoring the objective; not empty; each is a row of the guide or of this ledger |

`row`, `score` are required as in `[[row]]`; `kind`, `library`, `item`, `item_sha256`, `row_sha256`, `reason`, `key`, `replaces` and `unplanned`
are as in `[[row]]` (`kind` is left out; `reason` is optional for an objective). No other key is allowed.

## The words each kind of row may carry

| Kind of row | Table | Words (`unknown` is always allowed) | `reason` required for |
|---|---|---|---|
| `row` (an item) | `[[row]]` | `done`, `done-differently`, `partly`, `not-done`, `not-applicable`, `unknown` | `not-applicable`, `done-differently`, `partly` |
| `row` (an item), its `intent` | `[[row]]` | `meets intent`, `partly meets intent`, `does not meet intent`, `cannot tell` | `partly meets intent`, `does not meet intent`, `cannot tell` (in `intent_why`) |
| `measure-row` | `[[row]]` | `met`, `not-met`, `no-value`, `no-target`, `unknown` | none: none of its words needs one (a reason is still allowed) |
| `objective` | `[[objective]]` | `met`, `partly-met`, `not-met`, `unknown` | none: it lists `read` instead |

The intent grade and the score answer different questions. The score says what was done against what was worded (`done`, `partly`...). The
intent grade says whether the output does what the intent behind the work asks. A piece of work can be `done` and still `does not meet intent`
(the request was carried out to the letter and the intent was missed), and `done-differently` and `meets intent` (it was done another way and
the intent was met). `eval check` reads neither against the other: any intent word goes with any score word.

What each word means is in the guide's legend (`WORD-item-done` and the rest; the intent words are `WORD-item-intent-meets-intent` and the
three others) and in `evallib/data/scoring.toml`, which is versioned:
`eval describe --json` says `scoring_version`. LEARN reads a score by its word; the meanings are the guide's.

## The IDs

| Kind of row | `row` | `library` | `item` |
|---|---|---|---|
| item | `ROW-<library>-<item ID>` | the plan's library token | the planned item's ID |
| measure | `MEAS-<library>-<measure ID>` | the library of the document that holds the measure | the measure's ID |
| objective | `OBJ-<library>-<objective ID>` | likewise | the objective's ID |
| unplanned | any plain token the guide does not hold | `plans`, or what the scorer knows | empty |

## The rules (what `eval check` enforces)

1. Every row of the guide has exactly one live score: a score is never blank (write `unknown`), and a row is never dropped.
2. A row is never edited. A correction is a new row with a new `key` that `replaces` the old one; `--earlier` shows that nothing of
   an earlier version of the same ledger was edited or dropped.
3. A score is one of the words of its kind of row. There is no place for an average, a percentage or a number.
4. An unplanned row says in one line what was done (`reason`) and carries `unplanned = true`; a row of the guide never does.
5. An objective lists the rows read before it was scored; it is not worked out from them.
6. With a guide handed in, `library`, `item`, `item_sha256` and `row_sha256` are the guide's (a row is never edited); a ledger made from
   another guide is held against the one handed in and a note says so.
7. With a plan document handed in (`eval check LEDGER GUIDE --plan DOCUMENT`, repeatable), `item_sha256` is read against that item's
   own hash in it. A difference is a note, `the item reads differently now from when it was scored`: never a form problem.

8. The intent grade (form only). `intent`, where present, is one of the four words; `intent_why` is there for the three that need it and is one
   line. A ledger that gives `intent` on any row gives it on every live row of kind `row` the guide holds (a correction carries its own);
   `intent` on a `measure-row` or an objective is a problem, and an unplanned row may have one. A ledger with no `intent` key at all is an
   older ledger: valid, with one note (`no row carries an intent grade: an older ledger, still a valid one`, exit 3 when it is the only note).
   The check never says that a grade is right.

The intent grade was added without a new schema number because it only adds two optional keys and one list of words: no key, word or rule of
`eval-ledger/1` changed, and every ledger made before it still checks as it did (with the one note).

## What a guide does with a ledger

Handed a filled ledger beside its next cycle, `eval phase` shows last time's score for each row as a `Last time` row of the row's `beside`
(`<score>: <reason>`, then `; intent <word>: <intent_why>` where the earlier ledger gave an `intent`), outside the row's hash, so that a score never moves it. The `beside` row names the ledger's hash and cites the
ledger's row as `<row>#<key>` where it has a `key` (a correction) and `<row>` otherwise; an objective, which a ledger keeps under
`[[objective]]`, is cited the same way (the registry's `citable` lists name both). Only the newest scored ledger is used; a row that
a later row `replaces` is not shown. Revision 3 changed no key of the ledger. Revision 5 (E3) gave `item_sha256` its right meaning, the item's own hash
(the guide keeps it in the row's `detail`, which holds nothing else), and added `row_sha256` for what `item_sha256` had said: the guide row's hash. A
ledger of an earlier revision has the guide row's hash in `item_sha256`; with a guide of this revision handed in, `eval check` says so.
