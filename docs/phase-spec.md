# Phase spec: what `phase` does in this module

Date: 2026-12-08. It applies part 17 of the family contract (the phase-document contract, held in the HUB repository as
`docs/contract-17.md`) to this module. Schema first: the "complete input" row is the automated case; anything less is an
honest best effort that states its assumptions and gaps. The module prepares; a person or an agent acts and decides.

## EVAL (`eval phase`)

**Job.** Say how to score what was done against what was planned. As the outline agreed with the owner.

| | |
|---|---|
| Complete input | the phase documents acted on; an outcome for every item; the measures and targets (a Strat2Task document) |
| Also takes | issues; its own earlier document; an earlier filled ledger |
| Draws on | its scoring words and rules (reference content) |
| Items | `row` (one per planned item), `measure-row` (one per measure, carrying it), `objective`, `before` (last time's score), `word` and `rule` (the legend, `legend: true`) |
| Same across cycles | a row is the same while it concerns the same item of the same library; its hash moves when the plan's wording or what was handed in moves, and the change names the cause (an outcome, an issue, a ledger row) |
| Recommends | nothing. It lays out and leaves the score blank. |
| What success looks like | `Success` in `shown`, only for a measure that has a target, in plain words; nothing for a row with no measure |
| Gaps it states | the rows with nothing handed in for them (one gap); the measures with no target or whose target is in words (one gap); an outcome naming an item no handed-in document holds |
| Also | `eval ledger new GUIDE` prints the blank ledger; `eval check LEDGER [GUIDE]` checks form only |
