# Points settled while building

Every place where contract 17 (`docs/contract-17.md`), the phase spec (`docs/phase-spec.md`) or the HUB checkers were silent,
contradicted each other, or were awkward for EVAL, and what was done. These go back to the designer. Where a point is a defect of the
contract or of HUB's code and not of EVAL, it says so.

Points 1 to 15, 22 and the table of lengths were written for the first adoption (part 17 before revision 2). Revision 2 answered most
of them: "Following revision 2", at the end, says what holds now. Where a point below says what EVAL does and revision 2 changed it,
the end of this page is the current word.

## What the guide is made of

1. **A row cannot hold what was handed in beside it.** An item is one line of at most 400 characters (17.12.1) and its hash covers
   its text and detail (17.3). The row, what was handed in for it, and last time's score change for different reasons: if all three
   were one item, a new outcome would change the row, and 17.5 has no cause for that. So the guide has seven item kinds, not the
   four of the spec: `row`, `measure-row`, `objective` (one per thing planned; the hash moves only when the plan's own wording moves),
   `found` (one line of what was handed in for a row, grouped under it), `before` (last time's score, grouped under its row), `word`
   and `rule` (the legend). The registry lists all seven (the spec and HUB's registry say `measure`; it is `measure-row`).
2. **Last time's score cannot go in the row's `detail`.** The spec asked for that "only if the hash stays stable"; 17.12.17 forbids
   an outcome word (`done`, `partly`, `unknown`...) in a `detail` at all, and a score is one. It is a `before` item whose text is
   carried (`carried: true`) from the earlier ledger: `last time: partly: <reason>`. The row's hash is the same with or without it.
   How "almost nothing changes" holds: a row's hash depends only on the plan item's text, the success line and the group; what was
   handed in and the old score are separate items; so handing in the same inputs again changes nothing, handing in a new outcome adds
   one `found` line, and handing in a filled ledger adds one `before` line per row and changes no row. In the example, cycle 2 keeps
   43 of cycle 1's 45 items byte for byte (rows: 9 of 10; the tenth is the one reworded on purpose) and adds the 14 `before` lines and
   3 new `found` lines.
3. **"Nothing was handed in for this row" is not an item.** It was one, and an arriving outcome then had to retire it, which the
   checker reads as "the input no longer holds it". It is now derived by the renderer from the absence of any `found` line under a
   row; the gap `GAP-none-...` is in the data.
4. **A row is never retired.** The checker (`hublib.lint`) reads the retirement of an item because of an upstream item as "the input
   no longer holds it", but a plan keeps a retired item in its `items` (17.5), so the retirement of a row can never have a cause the
   checker accepts. A plan item the plan retired keeps its row, which says `the plan has retired this item` in its detail, and the
   scorer decides (the work may have been done before). *Designer: 17.5 says "an upstream item changed or was retired" is a cause;
   the checker only accepts a vanished item.*
5. **There is no cause kind for an outcome, an issue, a value or a ledger.** The kinds of 17.5 are an upstream item, a decision, a
   lesson, a taken proposal, an owner line and an answer, and the checker accepts `upstream-item` only where the input is a phase
   document. EVAL's changes come from records. A `found` line for an outcome, and a `before` line, are caused by the planned item
   in the plan document (`upstream-item`, its ID); a row made from a Strat2Task-style record is anchored the same way to the planned
   item the tasking is about (`task.id`), because a record cannot be an upstream item. A measure whose tasking names no handed-in
   item has no cause the checker accepts: this shows only in a cycle after the first, and the checker says so. A new issue that names
   an item is a `found` line caused by its plan item; an issue with no item is a gap, not an item, because it has no plan item to
   rest on. *Designer: either add a cause kind `record` (an outcome, issue or value handed in), or accept `upstream-item` for
   records.*
6. **The registry.** HUB's entry for `eval` has no schema and no shape for any kind. EVAL ships its own `evallib/spine/data/registry.toml`,
   equal to HUB's except for that one table: schemas `["eval-ledger/1"]` (without it a ledger handed to `phase` is an unusable input
   with a fault, exit 3, in HUB's `inputs.py` and `lint.py` as well) and the seven kinds with their ID shapes. HUB's registry should
   take the same table. With HUB's own registry, guides pass the kit and the checker unless a ledger is handed in.
7. **One line of what was handed in carries its own ID in the text.** The checker requires every item's ID, text and group to be shown
   in section 3 (17.8). A `found` or `before` line is therefore printed as `<text> (F-xxxxxxxx)`. This is noise: 13 characters on
   every line. The ID is `F-` and 8 hex digits of a hash (not a prefix of any hash in the document), `B-` likewise.
8. **Section 3 is EVAL's own rendering, section 2 and 4 to 9 are the spine's.** 17.3 says the layout is the module's own, but
   `phasedoc.prepare` and `seal` call the spine's `render_text`, with no way to give another. EVAL calls `prepare`, renders its own
   section 3, and seals again (`text_sha256`, then the data hash). *Designer: let `seal` take a renderer.*
9. **The group heading is the library, not the document.** The spec says rows are grouped "under the document and library they come
   from". The document's name changes every cycle; if it were in the group, every row would change every cycle. The group is
   `From <library>` (and `<library> measures`, `<library> objectives`, `item words`, `measure words`, `objective words`, `rules`).
   Two cases of one library cannot be told apart (EVAL has no case key): the newest document of a library is the plan; older ones
   are `unused` with `role: earlier` and only show what an outcome was written against.
10. **`same` / `reworded` / `missing`.** `same` and `reworded` are said in the line of the outcome (the item's hash against the
    outcome's `item.sha256`; with the older document handed in, `written against: <the older wording>`). `missing` is not a word in
    a line: an outcome naming an item that no handed-in document holds makes no row; it is the gap `GAP-orphan-...`. A row with
    other things handed in but no outcome simply has no outcome line; the spec's `missing` and "nothing was handed in" are not
    different enough to need two phrases.

## Measures and objectives

11. **Phase documents have no key for a measure,** so "any item carrying a measure" cannot be done: 17.3 gives an item no place for
    one. Only a Strat2Task-style record is read: `s2t-tasking/2` with `measures` (a list, or a table of lists such as `mop` and
    `moe`), each `{id, indicator or question, target}`, and `trace` entries whose `level` or `kind` is `objective`. Its real shape is
    not in the contract; this was read from Strat2Task's design text and may need correcting. A value comes from an outcome's
    `values` or from an `s2t-outcome/1` (`measures: [{id, value}]`).
12. **A target in words** is any target that is not an optional `at least|at most|exactly|more than|less than` and a whole number.
    The row says `target in words`, the value line says `recorded six days; target in words: <the target>`, and a gap says a person
    reads both. A decimal target is therefore "in words". Nothing is ever compared.
13. **The task's row names its measures.** Where a tasking's `task.id` (or its `id`, without `TK-`) is the ID of a planned item, that
    row's success line says `measure M-01: target at least 5`. This is the only place a measure is tied to a row.
14. **Objectives** get an `objective` item and a `[[objective]]` in the ledger; they have no `found` lines. 17.3 and the spec do
    not name an objective kind; the outline gives them words.

## The success line

15. "What success would look like" is the same for every item: `as worded`, and the legend says what that means (done as the row says,
    shown by evidence). 17.3 says what is the same for every item is printed once, so the column is shown only when a row's line
    differs (a measure, a retired item). The line is in the row's `detail` in the data. The spec asks for a line per row "from the
    item's text": there is nothing in an item's text that EVAL could turn into a better line without judging it, so none is made.

## The ledger

16. **Extra keys.** A row has `kind` (`row` or `measure-row`, so a ledger can be checked without its guide), `key` and `replaces`
    (a correction is a new row naming the old one's key), `unplanned`. An objective is a `[[objective]]` with `read`. `item_sha256`
    is the hash of the GUIDE's row item (it moves when the plan's wording moves), not of the plan's item; that is what lets a later
    guide say `the row was worded differently then`.
17. **"Nothing is edited" can only be checked against something.** `eval check LEDGER GUIDE --earlier OLDER` compares with an earlier
    version of the same ledger file: every row must still be there, identical. Without it only duplicates are caught.
18. **An objective's rows read** are the IDs of `[[row]]` entries (item rows and measure rows) of the same ledger or the guide.
    `unknown` needs the list too: a person who has read nothing writes `unknown` and still says what they read.
19. **Exit 3 of `check`** is only notes: no guide handed in (completeness not checked), a ledger made from another guide, or a row
    written against another wording. 17.2's exit 3 for `phase` is a different thing.
20. `by` is a principal (`person:`, `model:` or `persona:` and a name); a model's score is not refused, it is stated. `made_at` is
    prefilled by `ledger new --made-at`, which is when the form was made; the scorer sets it to when they scored.

## The contract and the checkers

21. **`describe` for `phase`.** `phase.item_kinds` must match `id_shape` and `same_thing` key for key (HUB's `phase_problems`), so the
    seven kinds appear there. The describe example for `phase` has no `unknown`: the family contract test demands a JSON failure
    for it, and 17.2 has `phase` fail on stderr with exit 2.
21a. `--json` with `--out` prints only the JSON (the reference module does too); 17.2 is silent. `--context` is accepted and only
    checked for existing: EVAL has no private overlay.
22. **Hostile text in a reason.** The spine's `inputs._from_value` puts the input's own schema text into an `unused` reason
    (`the schema <text> is not one the registry lists`), and the library's own check then flags a path or a clock time in it. Found by
    the fuzz. EVAL strips paths and clock times from every `unused` reason it prints. *Designer: fix in `inputs.py`.*
23. **Replay and the MCP tool.** `eval_phase` takes documents and records as objects, so they have no names; they are called
    `document-N` and `record-N.json` in `built_from`, and replay gives the same bytes for the same objects.
24. **IDs over 100 characters.** `ROW-<library>-<item>` is a plain token; an item ID too long for that gives `ROW-<library>-x<12 hex>`;
    the ledger's `item` is then read from `rests_on`.
25. **A dropped input.** "Not handed in is not taken back": rows and lines whose input is not handed in again are kept and one gap
    `GAP-recheck` (for the hub) says so. A `found` line is never retired because a record is not handed in again.
26. **Proposals and the owner's text.** EVAL takes no proposal (it makes no item from a line); a line count is the gap
    `GAP-lines`. Decisions about EVAL items are `read`: a person's as `nothing-to-change`, a model's as `counts-for-nothing`.

## How long the guide is (17.3: two screens, 80 lines)

Screen lines are counted as `phasedoc.screen_lines` does (a line of more than 120 characters counts as the lines it wraps to).

| Case | Sections 1 to 5 | Whole file |
|---|---|---|
| nothing handed in | 48 | |
| a ten-item plan alone | 84 | |
| a ten-item plan, eight outcomes, two issues (the test's case) | 80 | |
| the example, cycle 1: ten items, three measures, one objective, eight outcomes, two issues | 106 | 111 lines |
| the example, cycle 2: the same, plus the earlier ledger and guide | 109 | 141 lines |

Be blunt: **the legend alone is 27 screen lines** (14 words and 7 rules, one line each, and its frame), a third of two screens, and
it is printed on every guide; ten rows are another 24 (a row is about 150 characters, so two lines); and sections 2 and 5 say each
gap twice (17.3 derives the first from the second). A ten-item plan with its outcomes only just fits; any measure or objective,
or a plan with more than a few gaps, does not. The guide fits two screens in the test's case and says so in a test; the others
exceed it with a note from both checkers. The savings made so far: the success column is dropped when it is constant, the word and
rule tables are one table, texts are short, a `GAP-none` line is one line. What would help: allow the legend to sit in section 8
(or print it from a list the reader already has), or give EVAL four screens.

## Following revision 2

EVAL's spine is HUB's (`phasedoc.py`, `records.py`, `inputs.py`, `contract-17.md`, `registry.toml`, copied unchanged; a test holds each
equal where HUB lies beside), `describe --json` says `part17_revision: 2`, and the guide is `phasedoc.render`: EVAL no longer renders
section 3 or seals its own text (points 8 and the table of lengths of the first adoption are gone with `evallib/render.py`).

**What changed**

- **The legend after the work.** The `word` and `rule` items are `legend: true`. The rows to score come first; HUB's `### How to read
  this` and the words and rules come after, and are not counted in the two screens. The hand-made "How to score" frame is gone.
- **`shown`, not `detail`.** A row's `shown` is `For` (the library), `Handed in` (the outcomes, issues and evidence, carried text) and,
  on a measure row that has a target, `Success` (`at least 5`, or the target's own words). There is no constant "as worded". `detail`
  is data and is never printed: on a row it holds the keys of what is in `Handed in` (see below). An objective has `For` only.
- **`found` is gone** as an item (point 1): what was handed in for a row is the row's own `Handed in`. A row's hash now moves when the
  plan's wording moves or when something new is handed in for it, and its change is caused by that input (below), not by the plan item.
- **Measures.** A `measure` on any handed-in item (`{id, kind, indicator, target, target_in_words}`) makes a `measure-row` that
  carries it (cause: the item, `upstream-item`). A Strat2Task-style `measures` is read as before and now also becomes a `measure`: the
  table's key (`mop`, `moe`) is the kind, `at least|at most|exactly N` is `{op, value}`, a bare whole number is the number, anything
  else (a decimal, `more than 3`, a sentence) is `null` with `target_in_words` (cause: `record`, the tasking's own ID). The row
  concerns the measure; the old "the task's row names its measures" detail (point 13) is gone.
- **Causes.** A row changed by a new outcome is caused by `outcome` (the outcome's hash; an outcome has no ID, so none is named), by a
  new issue `issue`, by a value of a Strat2Task-style outcome `record`; a row changed by the plan's wording or by a measure's
  wording `upstream-item` or `record`. A `before` line is caused by `ledger-row` (the ledger and the row's ID, and it rests on that
  row). A row rests on its plan item and on the issues handed in for it.
- **Registry.** HUB's registry has EVAL's kinds and `eval-ledger/1`; EVAL's own copy is deleted (the file is HUB's, byte for byte). A
  test holds EVAL's `describe` `phase` block equal to HUB's entry (item kinds, ID shapes, schemas); `id_shape` is now the registry's
  regular expressions, where it was prose.
- **No stripping.** `_safe` is gone: the spine's reasons never quote the input; EVAL's own reasons for a record that is not whole say
  `eval record check` says what is wrong (the form's own messages quote keys of the record, which can hold a path).
- **The ledger** is written down (`docs/ledger.md`, `eval ledger describe --json`) and each cycle ships a filled one.

**The decision on last time's score** (point 6 of the task). Revision 2 puts `shown` in an item's hash. Last time's score in a row's
`shown` would move the row's hash from no score to a score in the second cycle, and again whenever a row is scored again: every row
changes at every cycle, with a cause that is only "the ledger", and the ledger's `item_sha256` (the hash of the row when it was scored)
could never match the row of the next guide. So it stays a separate carried `before` item under its row (`↳ B-...`), caused by the
ledger row. The row's own hash does not move with a score; it moves with what is handed in. The `before` text no longer says "the row
was worded differently then" (the row moves for other reasons too): it says `(the plan's wording was different then)` only where the
earlier guide is handed in and the row it held when scored has other wording.

**Not handed in is not taken back, for a text that holds several things.** `Handed in` is one text of at most 400 characters:
segments joined with ` | `, and `and N more` where they do not fit. A segment has no ID in the text, so the row's `detail` (data, never
printed) holds the keys of the segments. A later guide reads them to keep a segment whose record is not handed in again, and to see
which segment is new (the cause of the row's change). Handed nothing at all about a row, the text says `nothing was handed in for this
row`, and one gap `GAP-none` lists those rows (it was one gap each: they were printed twice, in sections 2 and 5).

**How long**, sections 1 to 5, as `phasedoc.screen_lines` counts (a line of over 120 characters counts as the lines it wraps to), with
the legend (51 lines, five tables) not counted:

| Guide | Before | After | The legend |
|---|---|---|---|
| the example, cycle 1: ten items, three measures, one objective, eight outcomes, two issues | 106 | 80 | 51, not counted |
| the example, cycle 2: the same, the earlier ledger and guide, one reworded item, two more outcomes | 109 | 97 | 51, not counted |
| the test's case: ten items, eight outcomes, two issues | 80 | 47 | |

The first cycle's guide now fits two screens (a test holds it at 80). What remains in cycle 2 is last time's score: 14 `before` lines,
one line each, and three lines of longer text that wrap. The whole file is 139 and 184 lines (it was 112 and 142): the legend is five
tables of 51 lines where it was one of 27, and it is not counted, so a reader of sections 1 to 5 sees the work first. The first
cycle only just fits (80 of 80): a row is over 120 characters once an outcome is beside it, so it costs two lines, and one more
row, or one more gap, does not fit.

**Carried forward in cycle 2** (a test holds these): 10 of the 14 rows, measures and objectives keep their hash; the four that changed
are the reworded item (cause: the plan item), two rows that now have an outcome and one measure that now has a value (cause:
the outcome). 31 of the 35 items of cycle 1 are the same, byte for byte, and 14 `before` items are added. The kept ones include
the whole legend.

**What was still awkward in revision 2**

1. A `before` line needs a row of its own in the table (its ID, `↳ B-...`, and a Kind column in a table that holds two kinds). It
   costs a line for each row scored. A row of `shown` would cost none and moves the row's hash (above). *Designer: either let an item
   carry a part that is outside its hash (a `shown` row marked `carried-over`), or accept it.*
2. **An outcome and an issue have no `id`** (the issue has the lesson ID, 17.12.9, which a cause may not name). A cause by hash alone
   cannot tell which of several new outcomes changed a row: the change names the first one that is new. A change has one cause.
3. **A ledger's `[[objective]]` rows are not in `inputs.row_ids`** (it reads the list `row` only), so an objective's `before` line
   cannot rest on, or be caused by, a `ledger-row`: it is a `record` cause by the ledger's hash. *Designer: read `objective` too.*
4. **HUB's registry still lists `found`**, which EVAL no longer makes. The describe keeps it (a test holds describe equal to the
   registry): it says it is only kept where an older guide that holds one is handed in. *Designer: drop `found` from the entry.*
5. **A measure's kind is a guess** where a Strat2Task-style row is in a list with no `kind` (neither the table's key nor the row's
   own `mop` or `moe`): it is read as `mop`, because a `measure` must have a kind.
6. `For` repeats the group heading `From plans`. It is what the task asked for; a reader gains nothing from it in a one-library plan.
7. **The ledger's `item_sha256` is the hash of the guide's row**, which now moves with what is handed in. It still says what was in
   front of the scorer (with `guide`), but a later guide can no longer tell from it alone that the plan's wording had changed: it
   compares the texts only when the earlier guide is handed in.
8. A row that was handed an outcome AND a new issue at once is one change with one cause (the first, by key). 17.5 has one cause for
   a change.

## Where the spec was followed exactly

The scoring words and rules of the outline, section 3 (the rules are seven, with one added: no score is an average or a percentage);
rows from every phase document handed in; the blank ledger with one row per `row` and `measure-row` and an objective row per objective;
the form check with every mutation the spec lists; the records' forms through the vendored code; `eval_describe`, `eval_phase` and
`eval_check_ledger` in the MCP server, none of which records anything or takes a person's name.
