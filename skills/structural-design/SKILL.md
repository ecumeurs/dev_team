---
name: structural-design
description: Use when the architect writes a version's structural design — the version adds a component, moves a responsibility, restructures existing code, or a roadmap item strains the structure — to map the code's actual coupling, stop for the owner, then design the target components, interfaces and dependency order with probes, a new-component walkthrough and the order of the cuts, and stop for the owner's rulings before spec-writer consolidates the master spec.
---

# Structural design (for the architect)

Two documents in `specs/versions/<version>/`: `map.md`, then `design.md`.
Each ends at a stop for the owner. No code changes in either phase; a probe
runs in a scratch worktree and is removed. Commit your documents where the
version's spec work is committed.

When the version's goal is to restructure existing code with its behaviour
unchanged, load skill `refactor-version` too.

Read first: `specs/architecture.md`, `specs/growth.md`, the project's
coding rules, the roadmap entries the version touches, and the record of
the last version that changed the structure (its design, its wave log's
reported dependencies, its review). A version that tried this before and
fell short is the first thing to understand: say what it did and why it
stopped, and don't repeat its plan.

## Phase 1: the map

Measure the coupling; don't estimate it. Use a type-checked analysis where
the language has one (a small throwaway program over the compiler's own
packages is worth it on a large codebase), `chunk-cost map`, and
`codebase-explorer` for the sweeps. Keep the conclusions, not the dumps.

For each component of the area:

1. Its responsibilities: its functions sorted into groups, one sentence
   each.
2. The state it owns, and every reader and writer of that state from
   outside it. A write through a stored reference counts; say where the
   analysis cannot see one.
3. Its calls in each direction, to whom, how many.

Then:

- **The dependency graph, every cycle marked and classified.** A cycle
  that exists only because a helper sits in the wrong place; a
  notification (one side only tells the other); an exchange across steps
  (one side writes now, the other reads on the next step); two components
  changing each other inside one event. Only the last kind is hard.
- **The orders to keep:** every place where the order of effects shows in
  the output (saved state, a sum's rounding, a notice list), and whether a
  test pins it today.
- **The cost paths:** where the hot loops run, and what the cost budget
  forbids on them (an interface call, an allocation).
- **The tests:** how many reach into private state, and how.
- **Records that are wrong:** a count, an estimate or a decision whose
  premise the measure contradicts. Name them; a defect found goes to the
  project's issues.
- **Questions for the design,** each one sentence.

Write `map.md`, opening with what it found in five lines. **Stop: present
it to the owner.** The owner may add properties, constraints or questions
for phase 2.

## Phase 2: the design

`design.md`, in this order:

1. **What the owner decides:** a table of every call costly to reverse
   (`#`, question, your recommendation, section). It comes first.
2. **The target:** the few rules the design holds to (who owns state, which
   way calls go, what may go upward and how, what the coordinator may do);
   the components, each with its one responsibility, the state it owns and
   its part of the saved state; the dependency graph, shown acyclic, with
   one valid order; which boundaries are interfaces and which are concrete
   references, and why (the cost paths decide).
3. **One section per hard cycle or knot:** how it is broken, what each old
   cross-call becomes, and for each order of the map's list, why it holds.
4. **The main loop and the persistence, before and after:** a table of
   steps; how the saved bytes keep their order when their owners change.
5. **Inside each large component:** its types along its responsibility
   groups, with counts, and the calls that go against the order (that is
   the work).
6. **A new component, walked through:** a hypothetical one that touches
   most seams (not a proposal): what it implements, what it is handed,
   where it enters the loop and the persistence, which existing files
   change. Then the limit, plainly: the growth that fits without opening
   another component, and the growth that does not. Check it against
   `growth.md`'s rules; a mismatch is a question for the owner.
7. **The reopened questions:** for each, the options with what each costs,
   and your recommendation.
8. **What it makes easier,** one line per roadmap item it touches.
9. **The order of the cuts:** riskiest first. Each cut has a condition that
   says it worked, which its checks can show; if it is not met, work stops
   and comes to the owner. No cut is dropped or narrowed by a log entry.
   Guards come first (the orders no test pins, the dependency checks, the
   per-type limits), each shown to fail on a planted fault. Name the stops
   where the owner looks before going on.
10. **Checked by probe:** the ideas that carry the risk, tried on today's
    code in a scratch worktree. For an order, also run the reversed order:
    if the suites still pass, they don't pin it, and the first cut writes
    the test that does. Say what was not probed; the plan opens with a
    probe chunk for each.
11. **What you don't know.**

**Stop: present it to the owner.** Every row of the decisions table gets
the owner's answer, not a log entry. Then hand spec-writer the rulings to
record in `decisions.md` and fold into the master spec; the build plan
comes to you for review (the agent's "Reviewing a draft build plan").
Update `growth.md` if the owner's rulings changed a rule. A version's own
choices (today's components, the roadmap's next items) stay in
`design.md`.

## Working rules

- Fixed constraints from the owner (behaviour unchanged, outputs
  byte-identical, a cost budget) bind every option you offer. An option
  that breaks one is named as such, not offered.
- If your context gets heavy, write where you are into the phase document
  before stopping, so a fresh session resumes from it.
