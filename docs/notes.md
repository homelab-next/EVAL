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
    kinds appear there (revision 4: the five that EVAL makes; HUB dropped `before`). The describe example for `phase` has no `unknown`: the family contract test demands a JSON failure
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

## Following revision 3

HUB's `phasedoc.py`, `records.py`, `inputs.py`, `registry.py` (`canon.py`, `text.py` and `danger.py` did not change), `registry.toml` and
`contract-17.md` are copied again, unchanged; the equality tests stay. `describe --json` says `part17_revision: 3`, and the kind `found` is gone from
`describe` (HUB's registry dropped it).

**What changed**

- **What was handed in is `beside` the row, not in it.** A row's `shown` is `For` (and `Plan` where the plan retired the item, and `Success` where
  a measure has a target). Its `beside` rows are `Outcome` (the result, `reworded since` or `(written against: ...)` where the wording moved, and
  the outcome's own words), `Evidence` (`none named` or the locators; a bare hash is counted), `Issue` (`<kind>: <what>`), a recorded value (an
  `Outcome` row on the measure row: `recorded 4 systems`) and `Last time` (`<score>: <reason>`). Each is carried text, names its `input` (the hash of
  the record) and its `id` where the record has one: an outcome's or issue's own `id`; a ledger row cited `<row>#<key>` where it has a `key` (a
  correction) and `<row>` otherwise, an objective too (the registry's `citable` lists). `beside` is not in the hash: a row that gains an outcome or
  shows last time's score is the same item, byte for byte (a test holds it). The `before` items and the `detail` convention (`handed in: <keys>`) are
  gone: not handed in again is not taken back by carrying the old guide's `beside` rows whose record is not handed in again (the checker accepts a
  row whose input is not handed in only if the earlier guide holds it). A `Last time` row is carried only where no scored ledger is handed in.
- **Where `nothing was handed in for this row` lives.** The spine prints a row's `beside` rows and nothing for a row with none, and the sentence
  cannot be text of the item (then the hash would move when an outcome arrives). So it is a `beside` row, label `Handed in`, naming the plan's
  (or the tasking's) hash as its input; it is dropped as soon as an outcome, an issue or an earlier guide's carried row exists. The measure row's is
  `no value was recorded`. An objective has no such row. A row that has only last time's score still says it: last time is not this work's input.
- **Causes.** An outcome, an issue or a score changes no item, so only the plan's wording or a measure's moves a row. A row's change names the
  plan's item (`upstream-item`) or the Strat2Task-style document that words the measure (`record`); where a measure is carried by a plan item and
  worded by another document too and both moved, the first is the cause and the other is `also`. A row rests on its plan item alone.
- **A measure with no kind** (neither the table's key nor the row's `kind` says `mop` or `moe`) has `kind: null` and a gap `measure <id> does not
  say whether it measures performance or effectiveness` (for a person). It is never read as `mop`.
- **`concerns` and `under`** on a handed-in item are read by the spine and not needed: no row carries them, there is no `Concerns` column and no
  string in `detail`. `detail` is no longer used at all.
- **A superseding plan.** Handed a plan that `supersedes` an earlier one (which is handed in too) together with outcomes written against the
  earlier one, EVAL lays each outcome beside every new item that rests on the old item (`rests_on` names the superseded document's hash and the old
  item's ID); the wording is `same` where the text is the same, else `(written against: <old text>)`. An outcome for an item the new plan did not
  carry is not laid anywhere: the gap `an outcome names an item the superseded plan held and the new plan does not carry: <library> item <ID>
  (<why>, by <by>)` gives the reason from `not_carried`, for a person (section 2). The test uses HUB's own supersede example. EVAL's own guide never
  supersedes (`describe` has no `phase.supersede`), so that kit rule is not run for it; `beside-does-not-edit-an-item` holds.
- **Section 5 lists only gaps not for a person** (spine); EVAL's gaps are almost all for a person, so section 5 is a count line.
- **An older guide of revision 2** handed in is read: its `before` and `found` items are retired and its rows are rebuilt (a row of revision 2 had
  `Handed in` in its hash, so every row of it moves once, with the plan's item as the cause).

**How long**, sections 1 to 5, `phasedoc.screen_lines`, the legend (51 lines) not counted:

| Guide | Revision 2 | Revision 3 |
|---|---|---|
| the example, cycle 1 | 80 | 77 |
| the example, cycle 2 | 97 | 80 |

Both fit two screens now (tests hold them at 80 or fewer). To get there the example's outcome and issue texts are shorter (a `beside` line
that is over 120 characters costs lines), the two assumptions say less and the headline is `Scoring guide, 10 rows, 3 measures, 1 objective: EVAL
scores nothing; 2 rows have nothing handed in.` Cycle 2 is exactly 80: one more gap or one long line does not fit. The legend is not counted.

**Carried forward in cycle 2** (a test holds it): of the 35 items of cycle 1, 34 are byte-identical in cycle 2 (the same `sha256`); the one that
changed is the reworded item's row. No item is added. All 14 rows, measures and objectives of cycle 1 gain something beside them (last time's
score; three also an outcome or a value) and 13 of the 14 are byte-identical as items. In revision 2 it was 31 of 35 with 14 `before` items added.

**What is still awkward in revision 3**

1. **HUB's registry still lists `before`** for EVAL, so `describe` must list it (the kit needs `same_thing` to match the registry); it says
   `no longer made`. *Designer: drop `before` from the entry, as `found` was.*
2. **A `beside` row has to name an input.** `nothing was handed in for this row` is not carried from any input; it names the plan's hash, which
   is true of where the row came from and says nothing else. A rule "a row with no `beside` prints this line" would need no row at all.
3. **A beside line costs lines.** It is one line under the table for each item, and `<ID>: ` is 20 or more characters of it: a row with an
   outcome, its evidence, an issue and last time's score is two or three screen lines. The two screens hold for the ten-item example only because the
   example's texts are short.
4. **`also` is rare.** Nothing in the shipped examples has two causes; it arises only where a measure is carried by a plan item and worded by another
   document too. Most changes in EVAL have one cause, the plan's wording.
5. A recorded value is an `Outcome` row, because the labels asked for are `Outcome`, `Issue`, `Evidence` and `Last time`; the text says
   `recorded ...` and the row cites its outcome's `id`.
6. `For` still repeats the group heading `From plans` (point 6 of revision 2).

## Following revision 4

HUB's revision 4 of part 17 (`docs/contract-17.md`, "What changed from revision 3 to revision 4" in HUB's `adopting.md`). Taken again, unchanged
but for import paths: `phasedoc.py`, `records.py`, `inputs.py`, `canon.py`, `text.py`, `danger.py`, `registry.py`, `data/registry.toml`; the equality
tests are kept. `describe` says `part17_revision: 4` and no longer lists the kind `before`.

- **No `beside` row for "nothing handed in" (17.12.36).** The row `Handed in: nothing was handed in for this row` is gone, and so is `no value was
  recorded` on a measure row (the lane `No value recorded` says it now). A row with nothing handed in has no `beside` row and no line. The lane says it: within a group the rows with something
  handed in (an outcome, evidence or an issue) are listed first, with no lane; then the lane `Nothing handed in`. The lane is not in the hash: a
  row that later gains an outcome leaves the lane and is the same item (a test holds it, and the cycle 2 example shows it). An earlier guide's
  `Handed in` row is dropped when it is read. The first line of the guide and the gap `GAP-none` still say how many rows have nothing.
- **`for`.** A row carries `for`, the module whose item it scores (the registry's token, in the hash); the shown label `For` is gone, and the
  group heading already names the module, so nothing is repeated. Every item hash moved once, because `for` is in it; a row keeps its hash from
  cycle to cycle.
- **Narrow tables.** A row's `shown` holds at most `Plan` (a retired item) and `Success`, never four more. `Success` only for a measure with a target.
- **Catalogue-sized inputs.** EVAL reads no catalogue (a `catalogue`, `text` or `answer` input is listed as not used), so the 16 MiB limit asks nothing
  of it.
- **A plan lane `Already done by record`.** PLANS sets it from a record. EVAL keeps the lane on the row as the plan set it and lays the plan item's
  own `beside` text beside the row as `Plan's record`, naming the plan as the input (the record itself may not be handed in). The lane is where the
  row is listed and never a score: no `Outcome` is made from it and the row is still to be scored. A test builds a small invented plan with such a lane.
- **A measure with no value** is listed under the lane `No value recorded` in its group (not in the hash; a measure that gains a value is the same item).
- **Order.** Items are listed with no lane first, then `Already done by record`, then `Nothing handed in`, then `No value recorded`.

**What is still awkward in revision 4**

1. A lane costs lines: a heading, a blank, and a second table (with its `(every row below is current)` line) for each group. The ten-item example
   is 87 lines in both cycles, so the checker's note "more than two screens" stands (R12: a note, never a reason to leave a marking out). A measure
   row with no recorded value is listed under the lane `No value recorded`, a row with nothing handed in under `Nothing handed in`; an objective has no lane.
2. A row with only last time's score beside it is in `Nothing handed in`: last time is not this work's input.
3. A `Plan's record` row names the plan, not the record, because the record may not be handed to EVAL.

## Following revision 5 (patch 1)

HUB's revision 5 and 5.1 of part 17 (`docs/contract-17.md`; `docs/decisions.md` "Revision 4.1", "Revision 5", "Revision 5.1"; "What changed from revision 4 to
revision 5" in HUB's `adopting.md`; `tests/loop/REPORT.md`, misfits 2, 3, 5 and the end of (e)). Taken again, unchanged but for import paths (there are
none: the vendored files import each other relatively): `phasedoc.py`, `records.py`, `inputs.py`, `canon.py`, `text.py`, `danger.py`, `registry.py`,
`data/registry.toml`, and `docs/contract.md` and `docs/contract-17.md`; the equality tests are kept. `describe` says `part17_revision: 5`,
`part17_patch: 1` and `phase.kinds` as `[{kind, acts}]`, all of EVAL's own kinds `acts: false`, equal to HUB's registry (a test holds it).

- **Only work is scored (E2; misfit 3).** A `row` is made for a handed-in item whose kind is `acts: true` in the registry; not for a limit, a goal, a
  line, an effect, an objective, a strategy, an authority or a legend item. A `measure-row` is made for every `measure` on any item, whatever its kind
  (a measure on a limit makes one). An `objective` row is made for each objective of a Strat2Task-style document, as before. A kind the registry does not
  know (or a library it does not know) is read as `acts: false`, and ONE assumption, `A-kinds`, names the kinds left out. The registry's flags for
  the modules that are not phase modules yet are HUB's cautious guess and the owner's to correct; EVAL reads them and guesses none.
- **Two documents, one piece of work.** `--rows-from TOKEN` (repeatable; sorted and recorded in `arguments` as `rows_from`, so a replay needs it): rows
  come only from documents of those modules. Without it rows come from every handed-in document, and the assumption `A-rows` says which modules gave
  rows. Measures and objectives come from every document either way. A name that gave no row is a gap. The MCP tool takes `rows_from` too.
- **The hash is the item's (E3; misfit 2).** In the ledger `item_sha256` is the `sha256` of the scored item in its own document (a plan step's own hash;
  for a measure, the item that carries it, or the record that holds it; for an objective, the record), and `row_sha256` is the guide row's hash. The guide
  has no other place for the item's hash than `detail` (a `rests_on` row holds the document's hash and the item's ID, not the item's hash), so a guide row's
  `detail` holds that one hash, as data for the ledger, never printed (revision 3 had dropped `detail`; this is the one thing it holds now). A row's
  hash therefore moves also when the plan item moves in a way that leaves its text alone. `eval check` reads `row` and `row_sha256` against the guide
  (a difference with the same guide is a form problem, with another guide a note, as `item_sha256` was) and, with `--plan DOCUMENT` (repeatable),
  `item_sha256` against the item in the plan document: a difference is the note `the item reads differently now from when it was scored`, never a form
  problem. `row_sha256` may be left out of a ledger (a scorer that does not copy it is not refused); `item_sha256` still may not be edited. A ledger of an
  earlier revision has the guide row's hash in `item_sha256`: against a guide of this revision that is a form problem, and the cause is said.
- **One gap, many items (E5).** The measures with no value are ONE gap, `no value was recorded for these measures`, with `items`; the rows with nothing
  handed in are ONE gap, `nothing was handed in for these rows`; the measures with no target and those that do not say what they measure are one gap each
  too (the earlier texts cut the list at three and said "and N more"). Each row and measure still sits under its lane. The IDs in `items` are the IDs of the
  guide's own items (`ROW-plans-PLN-0009`, `MEAS-s2t-M-02`), so a reader finds them in the document. Nothing is cut for length: a 100-measure guide
  prints 100 IDs.
- **Layout 4.1.** The spine now prints a table's lines directly under that table. In the revision 4 example the line `MEAS-s2t-M-01: Outcome: recorded 4
  systems` was printed after the next lane's table, after the heading `No value recorded`; now it is under the table of its own lane. A test reads both
  examples for it.
- **Help, catalogues, forms (E8, E9).** `eval phase --help` prints usage and exits 0 and makes nothing. A catalogue handed in positionally is `built_from`
  and `unused` with `fault: false`, as before; the kit rule `a-catalogue-is-an-input` holds. `eval outcome new DOCUMENT ITEM` fills `item`, `document` and a ready
  `id` (the vendored form does it) and starts with a comment line for an item whose kind has `acts: false` (a limit). A `done-differently` outcome is laid
  beside its row exactly as written (`done-differently: <what>`); EVAL adds no reading of it (E6 is the planner's).
- **Lessons (E1).** The kit now asks every module for it, EVAL included, though nothing of it was in the brief: an item of another module's document with `for: eval` is read
  whatever its state and becomes a `proposed` note of EVAL (kind `row`, the only kind EVAL has for something not scored: it is never current, so never scored),
  caused by the lesson and listed in `read`. EVAL knows no way to apply a lesson: a person's accept leaves the note waiting, with the decision and the lesson
  `nothing-to-change` and a `Decision` row beside the note saying `accepted, and this module does not know how to apply it: a person edits the input`; a
  reject retires the note (cause the decision, `also` the lesson) and it is not proposed again while the lesson's hash is unchanged; a model's or persona's
  decision counts for nothing. A LEARN document with nothing for EVAL gets one row, `none-for-this-module`.
- **The example.** The plan holds two limits (`LIM-0001`, `LIM-0002`) and one goal-like item (`CRT-0001`, kind `criteria`; the plan module has no `goal` kind) that give
  no row: the guide has 10 rows (the same ten steps) where the revision 4 code, handed this plan, would make 13. Rows, measures and objectives together: 14, as
  before the plan grew. Sections 1 to 5 are 93 lines in both cycles (87 before; the lines grow with the one gap that lists measures, the assumption `A-rows`
  and the two lines of the new gap); the legend is 51 and not counted. That is three screens by the checker's count: a note, never a reason to cut anything
  (R12), and nothing was cut. In cycle 2, 34 of the 35 items are byte-identical to cycle 1's (13 of the 14 rows): the reworded step's row is the one that moved.

**What is still awkward in revision 5**

1. **A task and the step that plans it are both work.** A walk with Strat2Task, GOALS, PLANS and EVAL (HUB's `tests/loop`) gives 9 step rows and 6 task rows
   (15 in all): five of the six tasks are what the steps rest on, so those are counted twice unless the caller says `--rows-from plans`. The sixth task has no step at
   all, and without `--rows-from plans` it is the one row that says so. EVAL cannot tell a task from its step; `rests_on` (a step rests on `T-01`) would, if the contract read it.
2. **A row of an earlier guide for something that is not work now.** A guide made by the revision 4 code, handed in again, holds rows for limits; the new code
   makes none, keeps those rows as they were ("not handed in is not taken back") and says so in `GAP-recheck`, whose words (a document that was not handed
   in again) are then not quite true. Retiring them would need a cause the checker accepts, and it accepts none for "this kind is not work".
3. **The item's hash lives in `detail`.** It is the only place, and it is data. A scorer that wants it without the guide must read the plan document.
4. **`phase.kinds` of EVAL is all `false`** because EVAL's items are rows about work, not work; the rows are listed in the guide so that a person scores them.

## Following revision 5 (patch 2)

Taken from HUB's `docs/decisions.md`, "Revision 5.2 of part 17", and `docs/contract-17.md` (17.3, 17.4 E1 (f) and (g), 17.9, 17.12.45 to 17.12.50). The spine
(`phasedoc.py`) is HUB's again, unchanged but for import paths, as are `contract-17.md` and the registry. Why now: PLANS and LEARN write 5.2-shaped documents, whose
hash an item with `asks` changes; the older spine computed another hash, so a guide made by it named no row of `built_from` for such a document. A length or a
screen count is still only reported: nothing was cut or shortened, and every row and measure is marked.

- **H1.** An item of a handed-in document with `for: eval` and `asks: attention`, or with no `asks`, is one `read` row of the effect `noted`, with `from` (the sending
  library) and `text`; it proposes nothing and the guide prints it under `### For your attention`. When any such item had no `asks`, ONE assumption (`A-asks`) says it
  was read as asking for attention. Only `asks: change` becomes a `proposed` note of EVAL (the revision 5 handling, unchanged).
- **H2.** `describe` says `phase.lessons: "none"`: no item kind of EVAL can be changed by a lesson. A lesson is read and listed and nothing is applied; the proposed note
  for a change stays, and a person's accept leaves it waiting.
- **H6.** Without `--rows-from`, the assumption `A-rows` is made only when items that are work come from MORE THAN ONE module (it names them and says work may be
  counted twice); with one module's work there is nothing to say, so the example guides no longer carry it (their sections 1 to 5 are 91 lines, two fewer).
- **The walk.** HUB's loop (`tests/loop/run_loop.py`) with this code: the cycle-2 guide of EVAL names a row of `built_from` for every input, and no document of the
  walk lists a gap twice; both EVAL guides pass both checkers with their inputs.

## The intent grade

Built from HUB's `docs/slice-2.md`, section 6, item 1 (the approved design). EVAL gives the method and the criteria; it never grades. A length or a
screen count is only reported, and nothing was cut or shortened to meet one.

**What it is.** For each piece of work (a `row`, so an item whose kind is `acts: true`) the guide lays, on the same row, four things, two of them as `beside` rows
(not in the row's hash, each naming the input it came from): `Intent` and `Plan`; the request is the row's own cell and the output is its `Outcome` and `Evidence` (said once, not again; see "The designer's corrections"). `Intent` is the goal, effect, objective or criteria
(kinds `goal`, `effect`, `objective`, `criteria`, which the registry says are not work) that the item reaches through `rests_on` (into a handed-in
document), `under` and `group` (an ID of its own document), up to eight steps, nearest first, each in its own words with `<kind> <ID> (<module>): <text>`;
a Strat2Task-style tasking whose `task.id` is the item's ID gives its `trace` objectives the same way. `Plan` is the plan item's own `shown` rows (its module, role and order, in PLANS' words) and `concerns`, and a limit only where it names this item's ID. The legend holds the four words once, each with its criteria, and RULE-08 to RULE-11 (the two grades answer different questions: `done` and
`does not meet intent`, `done-differently` and `meets intent`; the grade is the floor, given also where there is no measure; `intent_why` is required for
three words; a method's own score is read, never redone). The ledger's `intent` and `intent_why` are checked for form only (`docs/ledger.md`).

**Where an outcome carries a score from the method that did the work.** The outcome form (HUB's `records.py`) allows `[[values]]` (`measure`, `value`,
`unit`, `how`) and nothing else that is a score; each row of it is laid beside the work row as `Scored by the method: by <who>: measure <m> is <value>
<unit> (<how>)`, in addition to the old behaviour (a value for a measure that a document holds is still laid beside that measure; one for a measure no
document holds is still a gap). EVAL does not compare or judge it.

**A text that is no form.** Before: a text or Markdown file handed in that is no family record and no phase document was read by the spine's
`inputs.read_file` as kind `text` (its hash is that of its bytes, a `built_from` row of kind `text`); EVAL then made no use of it, listed it under
`unused` with `fault: false` and `EVAL makes rows from phase documents only; a text is not used`, and added one gap for a person, `GAP-lines`
(`N lines of the owner's text were handed in: ...plan them in a phase document first`). It was neither an error nor a fault, and neither was it used or
shown. (A `.json` or `.toml` with no or an unlisted schema, a Markdown file whose data block cannot be used, a non-text file and one over its size limit
are `unused` with `fault: true`: that is the contract, and it is unchanged.) Now the text is carried: the `built_from` row (its hash) stays; a line that
names an ID the guide holds (a row's ID, or the planned item's, measure's or objective's own ID, matched as a whole token) is laid beside each row it names
as `Handed in (not on a form)` (the line, screened by the danger screen as other handed-in text is, with the line's own `ln-` ID); the rest is ONE
`unused` row per file, `fault: false`: `handed in and not placed: N of its M lines name no item this guide holds`. `GAP-lines` is gone. A row with only such
a line beside it counts as something handed in: it is not under `Nothing handed in`.

**What it is not.** It is not a score, a verdict or a recommendation: no word is chosen for the scorer, the guide never says which intent word fits (the
gap `no intent was handed in for these rows` lists the rows; the legend's criterion for `cannot tell` says missing intent or output is that word). It does
not weigh `Scored by the method` or the text lines. `eval check` never compares `score` and `intent`. It adds no measure and no target.

**What is awkward.**

1. **`no intent was handed in` cannot be a row.** 17.12.36 says a `beside` row always names an input, and that "nothing handed in" is said in the item's
   text, a `shown` row or a gap, never in `beside`; `shown` is in the row's hash and would move it when an intent arrives, so it is a gap with `items`, for a
   person, and the absence of an `Intent` row on a row is the rest. A rule 17.12.36 could add: a `beside` row naming the plan document as `input` with the
   text `no intent was handed in` would put it on each row, but that is not what the contract allows.
2. **The word IDs.** HUB's registry gives EVAL's word IDs the shape `WORD-(item|measure|objective)-[a-z-]+`, which has no `intent`. The intent words are
   `WORD-item-intent-meets-intent` (and `-partly-meets-intent`, `-does-not-meet-intent`, `-cannot-tell`): a word about an item. HUB's registry should add
   `intent` to the shape if the owner wants `WORD-intent-...`.
3. **Duplication: removed.** The row used to say its own text again as `Request` and its outcome and evidence again as `Output`; both entries are gone.
4. **Limits.** The plan does not say which limit bears on which step, so a limit is laid beside a row only where it names the row's item ID (text, `concerns`,
   `under` or `rests_on`); the rest are listed once (see below).
5. **Texts in a folder are not placed.** The spine reads a text file inside a folder only as part of the folder's hash; EVAL cannot lay its lines. A text must be
   handed in on its own. The match on an ID is by token: a line that names `PLN-0009` in passing is laid beside that row.
6. **Last time's grade is shown.** `Last time` is `<score>: <reason>, intent <word>: <intent_why>` (patch 2 of revision 6 joins them with a comma, or a space after a reason that ends in a stop, so the intent grade is part of `Last time`'s part) where the earlier filled ledger has an `intent`.
7. **A ledger that gives the grade gives it everywhere.** A correction row must carry its own `intent` once any row has one, or the check says the piece of
   work has none. An older ledger is one note, not a problem.
8. **A model's own score** (`by model:...`) is laid beside the row exactly as a person's: EVAL does not weigh who said it.

## The designer's corrections (intent grade) and the family's pinning rule

**A row says nothing twice.** No `Request` entry (the row's `What` cell is the request) and no `Output` entry (`Outcome` and `Evidence` are the output);
RULE-12 says so once, beside the intent words: "the four things to hold side by side are the Intent beside the row, the request (the row's own words),
the Plan beside the row, and the output (Outcome and Evidence beside the row)". `Plan` beside a row holds only what is about that row. **What I chose
for the limits that name no item:** the spine renders a group as a heading with a table, and a legend item of kind `rule` (ID `RULE-nn`) is the only
kind that fits a limit's text, so they are `rule` items in the group `Limits of the plan that bear on every row`, RULE-13 onward, in the legend
after the work (one line each: `limit LIM-0001 of the <module> plan: <text>`), listed once for the whole guide and never per row. These items are
made fresh each cycle: an earlier one not made again is dropped, not kept. In the examples, sections 1 to 5 are 103 and 114 lines (123 and 126
before this correction; 91 before the intent grade), the legend 76 lines; only reported, nothing was cut.

**Pinning (HUB `adopting.md`, section 10).** The spine code is byte-equal to HUB's (import lines apart). `registry.toml` is a consistent part of HUB's
(every entry this copy holds equals HUB's; HUB may hold more; an entry HUB lacks or that differs fails); EVAL's copy was taken again from HUB's.
`docs/contract-17.md` is equal to HUB's while both report the same `part17_revision` and `part17_patch` (otherwise that test is skipped with the reason).
HUB's `contract.md` is no longer copied (the file and its test are removed): EVAL's own contract text lives in `docs/phase-spec.md` (the phase it
makes) and `docs/ledger.md` (its ledger form). The equality tests are skipped, with the reason printed, where HUB is not beside the repository;
`EVAL_HUB` names a HUB that is not a sibling folder.

## Revision 6 of part 17 (0.4.0)

Delegated decisions. EVAL took HUB's spine, registry and `contract-17.md` again (`part17_revision: 6`, `part17_patch: 0`) and says `phase.decisions: "delegable"`.
`records.counts` now answers three things (whether, why, the entry); EVAL calls it for every decision it reads, with the kind of its own item the row concerns (a
note made from a lesson is of kind `row`) and the lesson's `Change` word, and decides nothing itself. A decision that counts under an entry is applied as a person's;
the `read` row carries `under`; a reject's `changes` row names the list and entry in `also`. One that does not count says the rule's own reason. A document made
with no list handed in is byte for byte what 0.3.0 wrote (the examples were made again by 0.3.0's code and compared before the version moved; they now differ from the
earlier ones in the version and what it hashes, and in nothing else).

Choices made: (1) the item a note concerns is the item its lesson names in `concerns` as `eval:<ID>` that EVAL's guide holds; a lesson that names none concerns no
item, so two such lessons are no gap. (2) The `Also about this item` rows sit on the notes themselves (EVAL makes no row of an existing item from a lesson), one row for
each other note, citing the other note's lesson. (3) A note decided in this document still counts as about the item for this document's gap; it goes from the next one.
(4) `Intent` stays EVAL's label for the wanted intent; LEARN's grade label is `Intent grade`. The text a guide shows for last time's grade (`intent <word>`) is the
lower-case ledger key and is left as it is, so that no earlier document changes. (5) The six kit rules are `not run` for EVAL because `phase.lessons` is `none`.

## Revision 6, patch 1 (0.4.1)

The rulings P1 to P9 of HUB's `docs/revision-6.md`, section 10. EVAL hands `records.counts` the kinds of the existing items a lesson names in `concerns` (the note's own kind
where it names none); the `Also about this item` rows are `{label, id, text}` with the other note's ID and no `input`, made afresh for each document, and the gap stays only
while a note of them waits; a decision that is not whole is `unused` with a fault and no `read` row (the problem is quoted unless it holds a clock time or a path of the hostile
record, then it points at `eval record check`). P4 was narrowed by HUB: only notes waiting or applied in THIS document are named; a note applied in an earlier document is no longer named. This answers
finding 6 of 0.4.0 (the `input` of those rows). A document made with no list is what 0.4.0 wrote; the examples moved only in the version and what it hashes.

## Revision 6, patch 2 (0.4.2)

HUB's two rulings (`part17_patch: 2`): the spine keeps the document's own `made_at` whole when it sets strings aside, and the same-item gap reads
`these concern <ID> and may not all be wanted` with `closes` `decide which of them is wanted; deciding one does not decide the other` (`<ID>` the item the notes concern;
one gap for each such item, and EVAL only names items of its own document). Four fixes from a person reading the second cycle of HUB's walk:

1. **Words from the earlier cycle sit under `Last time`.** The intent grade of the earlier ledger is no longer a bare part after `Last time` (`Last time: unknown, intent cannot tell: no outcome was handed in`).
   A row carried from an earlier guide (its record not handed in again) is carried as it was, word for word, because 17.8 holds carried rows equal to the earlier document.
2. **Two outcomes on one row** name their record and the date at the start of the text, the label staying plain (`Outcome: out-c2-1, 2027-01-04: done`; a label is at most 40 characters), newest first, each followed by its own `Evidence`. A row with one outcome says `Outcome` as before.
3. **The plan's own records**: words said twice by two of the plan's records are one part `Plan's record: <record>, <record>: ...`, naming both; different words stay apart. A row never says the same label and words twice (a carried part equal to one handed in now is said once).
4. **One fact, one gap.** `GAP-none` now holds every row with no outcome (`no outcome was handed in for these rows`), including a row that has only an issue or a line of text.
   `GAP-nointent` holds only rows that HAVE an outcome and no intent text beside them (`no intent was handed in for these rows, which have an outcome`). No row is in both.
   The lane `Nothing handed in` and the first line of the guide still count a row as handed in when it has any outcome, issue or text.

## The family's private folder (0.4.3)

`--context DIR` was accepted and only checked to exist. It now follows the family's rule (as LOADOUT, GOALS and LEARN do): `--context`,
else `FAMILY_PRIVATE_DIR`; only `<dir>/eval/` is read; a missing, unreadable or empty-of-`eval/` folder is a note and exit 3, never a
crash or a fetch (it was exit 2 for a missing folder). EVAL has no table, gate or role to take from it, so the one thing read is
`eval/inputs/`: files and folders the operator supplies, added to the inputs of `phase`. `describe` reports `private_inputs` and `overlay`.
The only change to the examples is the version (and what it hashes).

## Where the spec was followed exactly

The scoring words and rules of the outline, section 3 (the rules are seven, with one added: no score is an average or a percentage);
rows from every phase document handed in; the blank ledger with one row per `row` and `measure-row` and an objective row per objective;
the form check with every mutation the spec lists; the records' forms through the vendored code; `eval_describe`, `eval_phase` and
`eval_check_ledger` in the MCP server, none of which records anything or takes a person's name.
