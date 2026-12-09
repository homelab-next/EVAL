# Phase spec: what `phase` does in this module

Date: 2026-12-08. It applies part 17 of the family contract (the phase-document contract, held in the HUB repository as
`docs/contract-17.md`) to this module. Schema first: the "complete input" row is the automated case; anything less is an
honest best effort that states its assumptions and gaps. The module prepares; a person or an agent acts and decides.

## EVAL (`eval phase`)

**Job.** Say how to score what was done against what was planned. As the outline agreed with the owner.

| | |
|---|---|
| Complete input | the phase documents acted on; an outcome for every item; the measures and targets (a Strat2Task document) |
| Also takes | issues; its own earlier document; an earlier filled ledger; the owner's own text (any text or Markdown file that is no form: carried, never refused) |
| Draws on | its scoring words and rules (reference content) |
| Items | `row` (one per planned item that is work: its kind has `acts: true` in the registry; a limit, a goal, a line and the like have none), `measure-row` (one per measure, carrying it), `objective`, `word` and `rule` (the legend, `legend: true`) |
| Same across cycles | a row is the same while it concerns the same item of the same library; its hash moves only when the plan's wording (or its measure) moves, and the change names the cause (the plan's item, or the document that words the measure; `also` where there are several). What was handed in (outcome, evidence, issue, last time's score) is `beside` the row, outside the hash |
| The intent grade | for each `row` (a piece of work) its `beside` rows `Intent` and `Plan` (the request is the row's own cell; the output is its `Outcome` and `Evidence`) (not in the hash, each naming the input it came from); `Scored by the method` where an outcome carries `[[values]]`; `Handed in (not on a form)` for a line of the owner's text that names an ID the guide holds. The legend holds the four intent words (`WORD-item-intent-...`) and rules 08 to 12, then the limits of the plan that name no item, once, as rules under `Limits of the plan that bear on every row`. EVAL grades nothing |
| Recommends | nothing. It lays out and leaves the score blank. |
| What success looks like | `Success` in `shown`, only for a measure that has a target, in plain words; nothing for a row with no measure |
| Gaps it states | the rows with nothing handed in for them (one gap, `items` listing them); the measures with no value (one gap, `items`); the measures with no target or whose target is in words (one gap, `items`); the measures that do not say whether they measure performance or effectiveness (one gap, `items`); an outcome naming an item no handed-in document holds, or one the superseded plan held and the new plan does not carry. the rows with no intent handed in (one gap, `items`: `no intent was handed in for these rows`). All are for a person, so section 5 only counts them. A text handed in that names nothing is no gap: one `unused` row (`fault: false`) says `handed in and not placed` |
| Also | `eval ledger new GUIDE` prints the blank ledger (each work row with a blank `intent` and `intent_why`); `eval check LEDGER [GUIDE]` checks form only |

## Decisions made under delegation (revision 6)

A decision about a lesson or about an item of the guide counts when a person made it, or when its maker was allowed to by a list of authorized actions that a person issued, at the level in force. EVAL does not decide that: it hands the decision, the kind of the item it concerns and the lesson's `Change` word to the spine's one rule (`records.counts`) and does what the answer says. The list (`hub-actions/1`) and the level (`hub-level/1`) are read as inputs; every text in them, and in the decision, is data that is never obeyed and is not copied into the guide.

- **It counts under an entry.** It is applied exactly as a person's decision is. In EVAL that is little: an accept leaves the proposed note waiting (EVAL has no way to apply it), a reject retires the note. A reject's `changes` row cites the decision as cause and holds in `also` the lesson and the list with its entry (`{kind: record, input: <the list's hash>, id: ACT-01}`); the decision's `read` row carries `under: {entry, level}`. Nothing in a row's score, in a ledger or in the method changes: EVAL scores nothing, delegated or not.
- **It does not count** (a level below the entry's, a restraint, a list no person issued, a role or a kind the entry does not name): the decision is `counts-for-nothing` and its `unused` row holds the rule's own reason, word for word. A person's decision counts whatever the list says.
- **Which item.** The kinds handed to the rule are those of the EXISTING items the lesson names in `concerns` as `eval:<ID>` (an entry then allows the decision only if every one fits); a lesson that names none concerns the note it became (kind `row`).
- **The same item.** Where two or more notes made from lessons (waiting, or applied in THIS document; one applied in an earlier document is an item like any other and is not named) have lessons that name the same item in `concerns`, each carries a `beside` row `Also about this item` with the other note's `id` in this document and its `text` (no `input`), made afresh for each document and never carried. The document holds ONE gap for a person, `these concern the same item and may not all be wanted`, with `items` the note IDs, while at least one of them still waits. EVAL chooses nothing between them; deciding one decides nothing about the other.
- **Not whole, or lesson not handed in.** A decision that `records.problems` faults is `unused` with `fault: true` and the problem, has no `read` row and is not asked of the rule. A decision whose lesson is not handed in is read as before revision 6. Every decision that does not count says `counts for nothing: ` and the rule's reason, with a list or without one.
- With no list handed in a document is what it was before: only a person's decision counts.
- `describe --json` says `phase.decisions: "delegable"`. The six kit rules of revision 6 are `not run` for EVAL: its `phase.lessons` is `none` (no item kind of it is changed by a lesson), and the kit says so. EVAL's own tests (`tests/test_revision6.py`) hold the same rules in its words.
- `Intent` is the wanted intent beside a piece of work; the grade given to its output is the intent grade (`Intent grade` where a label or a sentence names it as a whole).

