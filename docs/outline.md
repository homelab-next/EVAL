# EVAL: Effectiveness, Variances, Assessment, Ledger: outline

Date: 2026-12-08. An outline, not a design. Nothing is built.

EVAL is a phase like the others in the family: it is handed documents and hands back one document for an operator
or an agent to act on. It says how to score what was done against what was planned. A person or an agent does the
scoring. LEARN then works out why, from the scored ledger and the issues noted while the work was done.

## 1. Purpose

EVAL is the accountability phase. It sits after the acting and before LEARN. Like every phase it hands back text for
an operator or an agent to act on. Here the action is SCORING: holding what we said we would do against what we did.

EVAL does not score, explain or judge. It lays the work out so that scoring is quick, consistent and complete.

| Letter | The job |
|---|---|
| Effectiveness | how to judge each measure against its target: what to compare, and what each score means |
| Variances | how to find and record where what was done differs from what was planned |
| Assessment | the scoring rules and the allowed words, the same for every scorer |
| Ledger | the form to fill in, row by row, and the check that a filled one is complete |

## 2. What it is handed, and what it hands back

It is a phase module like the others (the family's phase-document contract, to be published with the first build): documents in, one Markdown document out.

| Handed in | Used for |
|---|---|
| one or more phase documents (from any module) | the rows to score: their items, each with its line on what "done" looks like |
| outcome records (`phase-outcome/1`, and Strat2Task's, HUNT's and ASSESS's own) | laid beside the row they concern, for the scorer to read |
| issue notes (`phase-issue/1`) | laid beside the row or the phase they concern |
| Strat2Task's document, where there is one | the measures and their targets |
| EVAL's own earlier document, and an earlier filled ledger | what was scored last time, shown beside each row |

It hands back `EVAL_<time>.md`: the scoring guide for this piece of work. Its parts:

1. **The rows.** One per planned item and one per measure. Each shows what was said and what "done" was to look like.
2. **What to look at.** Beside each row: the outcomes, issues and evidence handed in for it. A row with nothing
   beside it says "nothing was handed in for this row".
3. **How to score.** The allowed words and exactly what each means. For a measure: the target and the recorded
   value side by side, in plain words ("recorded 4; target at least 5").
4. **What not to do.** The rules of section 3.
5. **The ledger form.** A blank row for each, to be filled in by the scorer.

With little handed in it still answers: a phase document and no outcomes gives a guide in which every row says
nothing was handed in, and the first line says so.

## 3. The scoring words and rules EVAL states (the scorer applies them)

Per planned item: `done`, `done-differently`, `partly`, `not-done`, `not-applicable`, `unknown`.
Per measure: `met`, `not-met`, `no-value`, `no-target`.
Per objective: `met`, `partly-met`, `not-met`, `unknown`: a person's assessment, never an average.

The rules the guide prints for the scorer:

- A row with no evidence is scored `unknown`. It is not left blank and not assumed done.
- `not-applicable` needs a one-line reason and is counted apart from done.
- `done-differently` and `partly` need one line saying what differed or what is left.
- An objective is scored by a person who has read its rows. It is not worked out from them.
- A score may be changed only by a new ledger row that names the old one. Nothing is edited.
- Something done that no plan asked for is added as an `unplanned` row. It is a record, not a fault.

## 4. The filled ledger

The scorer fills the form and saves it: `eval-ledger/1`, one row per scored row: the phase document and item, the
score, the one-line reason where the rules ask for one, the evidence relied on, who scored it, and when.
It is the formal record of accountability. It is a stated record unless the hub's own record backs it.

EVAL has `eval check LEDGER [GUIDE]`. It checks FORM only: every row of the guide has a score or `unknown`; every
score is an allowed word; every reason the rules require is present; no row was dropped or added without the
`unplanned` mark; nothing was edited in place. It never says a score is wrong.

## 5. What goes to LEARN

The filled ledger, and the issue notes. LEARN reads every row that is not `done` or `met` as a lead, already tied
to the phase and the item, with the scorer's one-line reason and the issues logged at the time. LEARN's own phase
document then says how to work out why.

## 6. Boundaries

- **ASSESS** checks whether security safeguards hold, against expected evidence. EVAL checks whether planned work
  was done and measures were met. Same strictness, different subject. ASSESS's standings may be handed to EVAL as
  outcomes of the items they concern.
- **Strat2Task** defines measures and collects values. It reports values, not verdicts. EVAL holds the value
  against the target.
- **LEARN** explains variances and proposes changes. EVAL explains nothing.
- **PUBLISH** may write an evaluation up for a reader. EVAL's document is the source.
- **The hub** writes outcomes and issues as work is done. EVAL writes neither.

## 7. Risks

- A guide read as a verdict. It is a guide. The first line says who has to score.
- A ledger filled in without reading the rows. The check catches a skipped row; it cannot catch a careless score.
- Scorers using the words differently. The guide prints each word's meaning beside the form, every time.
- A typed score read as proof. Every ledger is a stated record unless the hub's record backs it.
- An objective scored by averaging. The guide forbids it in words and the form has no place for a percentage.

## 8. Staged build

- A: the `phase` verb over phase documents and outcomes: the guide and the blank ledger; `eval check` for a filled
  one; the independent checker; invented examples.
- B: measures from Strat2Task; issue notes laid beside rows; the earlier ledger shown beside each row.
- C: reading the executor's run records once they exist.

## 9. Decisions made

- The scoring words of section 3 stand for now and may be adapted with use.
- `eval check` checks the form of a filled ledger and never a score.
- Package `evallib`, command `eval`. Python standard library only. Apache-2.0.
