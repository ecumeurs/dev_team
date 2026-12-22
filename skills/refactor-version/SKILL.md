---
name: refactor-version
description: Use when a version's goal is to restructure existing code while its behaviour stays unchanged (types or packages split, state moved to a new owner, a dependency cycle broken). The architect loads it with structural-design and before reviewing that version's plan or a wave gate, spec-writer with build-plan-authoring, the wave driver with wave-execution. Not for a version that adds or changes features, even when some of its chunks move code, nor for a refactor done inside a single task.
---

# Refactor version (for the architect, spec-writer and the wave driver)

This adds to your usual skill. Read your own part and the design's two
tables, which every part uses.

It is a first version, drawn from two versions of one project (arch_gm, a
deterministic simulation in Go). Test it on the next refactor, and report
to the owner each rule that didn't fit.

## The map (architect)

- **Say how unchanged behaviour will be shown.** List the reference outputs
  that exist (recorded runs, reports, saved files) and what each cannot
  see. Outputs that stay identical don't prove an order is kept: in
  arch_gm, a probe with one order reversed passed every suite.
- **Ask the owner which differences are allowed,** at the map's stop:
  which orders and values are rules of the product, and which are
  accidents a cut may change. Only the first kind needs a test. An allowed
  difference is re-recorded in its own commit, with its cause.
- **List the known defects in the area.** The refactor reproduces them; a
  fix is its own change, before or after the move.
- **Measure the benchmark's noise** when the version has a cost limit. Run
  the unchanged code against itself, reduce the spread (idle machine, old
  and new builds run alternately), then propose a limit well above what
  remains. arch_gm's limit was 5 % and its own runs spread 4.5 %, so gates
  were re-measured again and again. Keep the revision from before the first
  cut as the reference throughout.

### Without exact reference outputs (untried)

Before any cut, record what a fixed set of inputs produces on the old code,
with clocks, random seeds and generated IDs fixed or masked. Compare the old
code with itself first: what still differs is the tolerance. Then compare
old and new on the same inputs at every gate. Behaviour that can't be
compared this way goes to the owner, as a list, before the design is
approved.

## The design (architect)

**The end-state count.** One table for each type or module being
dissolved:

| Group | Count today | Destination | Leaves at cut |
|---|---|---|---|

- The groups cover every function and add up to the measured total, so
  code nobody planned to move shows up.
- Every group has a named destination. "Stays" is one, and what stays is
  added up and compared with the size limit. Look hardest at functions
  that join several owners: they fit none of the new parts.
- Below it, give the expected count after each cut, for the dissolved type
  and for each type that receives code. A cut that moves everything into
  one new large type has split nothing. Never use a total across types.
- A residual over the limit is a row of the owner's decisions table, now.

In arch_gm, 139 of a type's 485 methods were in groups that belonged to no
new package, against a limit of 40. The map had the figures; nobody
projected the end count until the eleventh wave.

**The surface table.** One row for each new package or module: who may
call it and through what (one front, or named inner types), how many
commands and reads callers need today, how reads leave it (copies,
read-only views), and how tests put it into a given state. Above the
table, write the rule that decides each row, including when a front has
too many calls to forward. The owner approves the rule once; you then
apply it without a new gate. Changing the rule goes back to the owner.
When a ruling changes how reads leave a package, recheck the end-state
count: callers may need forwards that stay on the old type.

**Two assumptions to probe** besides the design's own: the cost of a call
across a new boundary on the hottest path, and the tests that force
private state (read them, don't only count them).

## The plan (spec-writer)

- **A structural check lands before the first code it governs,** not in
  the last wave. Its planted faults include the cheapest way to satisfy it
  wrongly. arch_gm's ownership check passed a "split" that had only sorted
  the old type's methods into new files.
- **Trace check, before the owner approves the plan.** Each of these names
  the chunk that delivers it: every row of the end-state count, every
  cut's condition, every acceptance item about structure, every exception
  marked "removed by cut N". One without a chunk is a hole in the plan.
- **Moving a package takes two steps, in separate commits.** First the
  tests stop reading its private state, checked against the old code. Then
  the code moves, and the tests change only in names and imports. A test
  that can't be converted without changing what it checks goes to the
  owner.
- **Waves of two or three chunks are normal here:** successive cuts rewrite
  the same files. Give that reason once, above the waves table.

The architect's plan review also runs the trace check and compares the
chunks with both tables.

## The gate (wave driver)

- Open the wave's log entry with the actual count beside the expected one,
  for the dissolved type and each receiving type. Send the table to the
  architect with the structural review.
- A miss goes to the architect before the next wave starts, even when
  every check passes. The architect says which later cut recovers it, or
  takes the new residual to the owner.
- Hold the count at every wave gate, never only at the release gate. If a
  cut makes a figure worse for a while, the expected count already says so.
- At a stop where the owner decides whether to go on, show the count
  projected for the end, not only today's.
