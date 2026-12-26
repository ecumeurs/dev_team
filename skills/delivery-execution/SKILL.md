---
name: delivery-execution
description: Use when driving a delivery plan (`specs/versions/<v>/delivery-<id>.md`), the build the owner gives to Fable — normally from the user's top-level session — to dispatch `fable-executor`, hand over between executors, then run the closing (full checks, the independent quality review, the fixes, the heavy records pass with documentalist, the report and the merge on request). Not for a plan of chunks and waves (see wave-execution).
---

# Delivery execution (for the driver)

The model is `~/.local/share/dev_team/references/delivery-plan-model.md`;
read it once, then the plan. You dispatch, you check, you relay. You don't
write the code, and you read reports rather than diffs.

## Start

1. The plan is approved, and every owner's call is answered or names what
   waits on it. Anything else goes back to the owner now.
2. Cut `<version>-d<id>` from `main`, in its own worktree.
3. Fill in the starting figures the plan leaves to you, set its status to
   `building` and commit it there.
4. Dispatch `fable-executor` in the background:

```
Delivery mode. Build delivery <id> of <version>.

Plan: <path>. Log: <path>, beside it.
Worktree: <path>, on branch <version>-d<id>, base <commit>.
<Owner's answers since the plan was approved, or "No ruling since the plan.">
<Resuming: "Go on from the log's State section. The last report: <paste>.">
```

Add no advice on how to build it.

When this session itself runs on Fable and the owner asks it to build
directly, follow `~/.claude/agents/fable-executor.md` as your own
instructions, and still give the closing's reviews to fresh agents.

## While it runs

- **Paused**: dispatch a fresh `fable-executor` with the same brief and the
  resuming line. Don't ask the owner.
- **An owner's call came up**: put it to the owner with the executor's
  recommendation. The executor goes on with the rest; pass the answer on
  when it comes.
- **Stopped by the usage limit**: the commits and the log hold the work. Go
  on once the limit resets, or ask the owner before continuing with
  another model. Never change the model silently.
- **A ruling that changes the plan**: `spec-writer` records it, you tell the
  executor.

Start nothing else on the same code.

## The closing

Set the plan's status to `closing`. Log each step's result in the delivery
log, under `## Closing`.

1. **Full checks.** Run the plan's commands yourself on the committed
   branch, end-to-end tests included, on an otherwise idle machine. Don't
   take the executor's results for it. Compare coverage with the plan's
   figure. A failure goes to the executor before any review starts.
2. **Quality review.** Start these side by side, each on a fresh agent:
   - skill `code-review` at level `high`, on the diff from the base to the
     branch; one run per component when the diff passes about 5,000 lines
     of code. Higher levels are for the owner to ask for.
   - `reviewer`:

     > Completion review of delivery <id> of <version>: plan `<path>`,
     > branch `<branch>` in `<worktree>`, base `<commit>`. Go through every
     > item of Acceptance and Must hold. For each, open the test or evidence
     > behind it and say whether it would fail if the item were broken. Then
     > read the diff of the test files for tests deleted, skipped or
     > loosened. An item without evidence is a blocking issue. The builder
     > is least sure of: <paste>.

   - `architect`, with the brief of a wave-gate structural review
     (`wave-execution`), naming the delivery, its branch and base, and the
     log's `structure` entries.
   - `ux-critic`, when screens changed, on the running program, in every
     display mode.
3. **Sort the findings.** Merge duplicates. Defects, unmet checks, broken
   rules and weakened tests are to be fixed. Taste and ideas go on the
   owner's list. When two reviewers disagree, look at the code.
4. **Fixes.** Send the list to the executor that built it, or to a fresh one
   when its context is heavy. Run the full checks again. Then have
   `reviewer` check each finding against the fixes' diff, and run
   `code-review` on that diff alone. Two rounds at most; what is still open
   goes to the owner.
5. **Records pass**, in this order, all on the delivery branch:
   1. `spec-writer`: the log into the spec (skill
      `delivery-plan-authoring`, "At the closing").
   2. `architect`: `architecture.md`, checked against the code.
   3. `documentalist`: the **delivery sync**, below.
   4. `data-steward`, in a repo with a data register, for a post-task sync
      over the diff; `security-advisor`, when a dependency changed.
6. **Last run** of the full checks, since the records pass adds tags to
   source files.

### The delivery sync

Nothing was preflighted or captured, so this pass does that work too. It is
the largest call `documentalist` gets: split it, or its end is done badly.
List the components the diff touches, and call it once per component (group
small ones, up to about 40 changed source files a call), one after the other,
since they write the same record:

> Delivery sync for delivery <id> of <version>, component <name> (<k> of
> <n>). Branch `<branch>` in `<worktree>`, base `<commit>`, files: <paths>.
> Spec: `<master spec>`. Log: `<path>`. Owner's confirmations: <list or
> "none">. No preflight or capture ran during this build.

The last call covers the whole record instead of a component: entries nothing
implements any more, business rules of the delivery's scope with no code or
no test, and the backend's consistency checks.

Drift it reports is settled before the merge: the code is wrong (the
executor fixes it), the record is wrong (the owner signs off when the entry
is confirmed), or the owner decides. In a repo without declared intent, skip
this step and say so in the report.

## Report and merge

Tell the owner, briefly:

- what they can now do, and how to try it;
- the acceptance checks left to their hand;
- the calls waiting for them, and the `behaviour` decisions taken in their
  stead;
- what the review found and what was fixed, with what is still open;
- what the records pass changed, and any entry to confirm;
- the time and the cost: `agent-stats delivery <id> --release <version>
  --line`.

Merge `--no-ff` into `main` when the owner asks (`Merge <version>-d<id>:
<name>`), set the plan to `accepted`, and remove the worktree and branch.
Push or deploy only when asked. When the version is finished, its release
gate and archive go as in `wave-execution`, "Release end".
