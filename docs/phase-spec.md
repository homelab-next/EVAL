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
