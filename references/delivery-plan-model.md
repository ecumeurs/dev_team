# Delivery plans — the model

A delivery plan is the second way to build a version. A **wave plan**
(`build-plan-model.md`) cuts the work into chunks that say which files to
create and which surfaces to use, so that a cheaper model can build each
one; intent, structure and tests are gated at every wave. A **delivery
plan** gives one capable model, `fable-executor`, a whole delivery: the
outcome, the limits and the proof expected. Nothing is gated on the way. In
exchange, the end is heavy: an independent quality review, then a full pass
over the records.

Read by `spec-writer` (skill `delivery-plan-authoring`), the driver (skill
`delivery-execution`) and `fable-executor`.

## Which one

The wave plan is the default. A delivery plan is used only when the owner
asks for a Fable build. It fits work whose outcome can be checked and whose
decisions are mostly cheap to reverse. Say so to the owner, and let them choose, when
the delivery migrates data real users depend on, or when its main risk is an
invariant no test can show.

One version may use both, one after the other: some deliveries by waves,
others by Fable. They never build at the same time on the same code.

## Terms

| Term | Meaning |
|---|---|
| **Delivery** | A part of the version that the owner can try and accept on its own. |
| **Delivery log** | `delivery-<id>-log.md`, beside the plan: the executor's `State`, its decisions, then the driver's record of the closing. |
| **Driver** | Whoever runs skill `delivery-execution`: normally the user's top-level session. |
| **Closing** | Everything after the executor reports done: full checks, quality review, fixes, records pass, report. |

## The plan

`specs/versions/<version>/delivery-<id>.md`, with `<id>` an integer. When
the spec numbers its own deliveries, take the next number it doesn't use.
One page: about 1,200 words, or 1,800 when it takes over a wave plan's
chunks. When it needs more, the delivery is too big or the plan is deciding
things that belong to the executor.

A delivery may also fix a defect: it is then built from its issue in place
of the master spec, and its first acceptance check reproduces the fault on
the starting commit.

```
# <Version>, delivery <id>: <name>

Status: draft | approved (<date>, spec Dn) | building | closing | accepted
Executor: fable-executor
Built from: <master spec and design versions, linked>

## Outcome
What a user can do at the end that they can't today. A few sentences.

## In scope, out of scope
Behaviours, not files. Out of scope names what the executor could
reasonably think is included.

## Must hold
The rules that stay true whatever the design: each a testable sentence, with
its source (a spec section, an intent entry, a growth rule, a data
measure). Only those this delivery could break.

## Read
Links to the spec sections, design documents and architecture sections that
govern it. For existing code, the entry points only. A design not written
yet is named as awaited, with the owner's call or gate that brings it.

## Acceptance
Numbered. Each check says how it is shown: a test, a run, a measurement, or
the owner's hand. The ones for the owner's hand come last.

## Owner's calls
| Call | Recommendation | Answer |
Decisions this delivery needs that are costly to reverse, and limits only
the owner can set (a wait, a memory budget, a price). Answered before the
build starts, or the part that waits on each is named.

## Project facts
The full checks' commands, how to run the program, the starting coverage and
the commit it was measured on (the driver fills these in when the starting
commit doesn't exist yet), what the project wants changed in the same commit
as the code, what may not be touched, the known traps. A project that keeps
no coverage figure says what it checks instead.
```

**It never holds** file lists, function signatures, an order of work, a
split into tasks, or code. A structural decision the owner has already ruled
on is a rule under **Must hold**, with its source.

## Branches

One branch, `<version>-d<id>`, cut from `main` in its own worktree. The
executor commits there step by step; the closing's fixes and record changes
land there too. It merges `--no-ff` into `main` when the owner asks, after
the closing. When the owner's checks need a test site, it is deployed from
the branch after the closing and before the merge, on their word.

## The gates it replaces

| In a wave plan | In a delivery plan |
|---|---|
| Intent preflight and captures before each wave | `spec-writer` puts the governing entries under **Must hold**; the structure is recorded from the log and the code at the closing |
| Data preflight once for the version | The same, on the delivery plan, before approval |
| Architect's review of the plan, then of each wave | Of the plan only when the version changes the structure; of the diff at the closing |
| Chunk checks, wave gate | The executor's own checks, then the full checks at the closing |
| Plan revisions while building | None. The log holds what was decided; `spec-writer` folds it into the spec at the closing |

## The closing

In this order, because each step works from what the one before settled.

1. **Full checks**, by the driver, on the committed branch: tests,
   end-to-end tests, lint, build, coverage against the starting figure.
2. **Quality review**, by fresh agents. Nobody who built the delivery
   reviews it.
   - *Defects*: skill `code-review` at `high` over the branch's diff, one
     run per component when the diff is large.
   - *Acceptance*: `reviewer` goes through **Acceptance** and **Must hold**
     one by one, opens the test behind each claim, and looks for tests
     deleted, skipped or loosened since the base.
   - *Structure*: `architect`, as at a wave gate.
   - *Interface*, when screens changed: `ux-critic` on the running program,
     in every display mode the product supports.
3. **Fixes**, by the executor. Every defect, unmet check, broken rule and
   weakened test is fixed or put to the owner. A matter of taste is listed
   for the owner, not fixed. The full checks run again, then a second review
   covers the fixes' diff and each finding. What is still open after two
   rounds goes to the owner.
4. **Records pass**, once the code has settled. `spec-writer` folds the log
   into the spec and `decisions.md`; `architect` updates
   `architecture.md`; `documentalist` makes the delivery sync, the heavy
   one, component by component; `data-steward` and `security-advisor` sync
   when their records are touched.
5. **Report** to the owner, who tries the delivery and accepts it.

The review and the records pass are what the delivery trades its missing
gates for. Neither is shortened because the build went well.
