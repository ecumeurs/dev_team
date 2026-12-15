# Draft: an `architect` agent

Status: proposal, not built (2026-12-15). Order agreed with the owner: the
arch_gm v0.5.2 Fable design session first
(`~/work/arch_gm/specs/versions/v0.5.2/fable-brief.md`), then this agent,
written from what that session teaches (its map, the shape of its design,
the owner's two stops).

## Why

arch_gm v0.5.1 was built "chunk after chunk, wave after wave, without any
vision applied to it", in the owner's words: no dedicated architect. An
advisor's opinion at the start, then nobody holding the structure for six
waves. Result: durability stayed embedded (D572), `Game` ~485 methods,
`siteHardware` 132 and `market` 118, every gate green. The fixes in
`2c35623` (owner gates for costly calls, risk first, the shared-source flag,
couplings in wave reports) are rules spread over three roles; nobody owns
the structure itself:

- spec-writer: product behaviour; keeps `architecture.md` as current state.
- principal-advisor: one question at a time, no standing documents.
- leaders and chunk owners: one task or one chunk.
- documentalist: records decisions, doesn't make them.

## Scope (narrow, so it is not a second spec-writer)

| When | The architect | Replaces |
|---|---|---|
| Project start, or a version that grows the system in a new direction | Finds the system's structure before its parts (below). The owner rules on the shape. | Nothing today |
| Version start | Designs the structural shape: components, responsibilities, interfaces, dependency direction, cut order. The owner rules. | What the v0.5.2 Fable session does by hand |
| Before plan approval | Checks the build plan against the design: cuts along responsibilities, risk first, no ordered file declared shared. A verdict. | Nothing today |
| Each wave gate | Structural review of the wave's diff: new cycles and ports, types growing past the rules or drifting from their responsibility. | The driver's coupling check from `2c35623` (better as judgment than a checklist) |
| Milestone close | Updates `specs/architecture.md`. | Moves from spec-writer (`milestone-archive`) |

### Finding the structure before the parts

Before designing components, the architect asks whether this kind of
application is common enough to have known structures: a simulation run
on a fixed tick, a request/response service, an event-sourced ledger, a
compiler pipeline, an editor with undo, a plugin host. When it is, the
architect has `web-researcher` survey how comparable applications are
built: the main components, who owns which state, how the parts talk
(direct calls, queues, events read on the next step), and where those
designs break as they grow. It names the structure it adopts, what it
borrows and what it leaves out and why, and records that in the target
structure. Matching is by structure, never by product or genre: a game
economy and a trading backend can share one.

When nothing common enough exists, the architect iterates on its own
design: it proposes a shape, walks the likely growth through it (a new
subsystem, a new kind of state, a new entry point, more load), sees which
existing parts each change reopens, and revises until a likely change
stays local. Where the direction of growth is unclear (more systems of the
same kind? more users? more platforms? more content?), it asks the owner
before settling a structure that bets on one, and keeps to the seams the
known growth needs: no plugin mechanism for systems nobody plans.

Both paths end in the same output: the target structure, the growth it is
meant to absorb, and the growth it does not.

### The growth projection

The growth projection is a standing document the architect owns
(`specs/growth.md`, name to confirm). It is to the structure what the
`VISION` atom is to the product: the frame every structural decision is
checked against. It changes rarely, and only with the owner's sign-off.
It lists:

- **Growth axes:** the directions the system is expected to grow (more
  systems of the same kind, more kinds of state, more content, more users
  or load, more platforms or entry points). Each axis gives its source (the
  roadmap, the owner, the structural survey), its horizon, and how sure it
  is.
- **In scope:** the axes the structure must absorb as a local change, with
  the seam that absorbs each one (the interface a new subsystem
  implements, the table new content goes into).
- **Out of scope:** axes deliberately not provided for, and what reaching
  one would cost (a restructure, a new version of its own).

It is used like `VISION`. At project start the architect drafts it from the
roadmap, the survey and the owner's answers. Every structural design checks
itself against it ("which axis does this serve, and does it keep the
in-scope ones local?"). Each wave-gate review flags a change that closes a
seam an in-scope axis needs. A roadmap item on an out-of-scope axis goes to
the owner before its version is specced: either the projection changes
(and the target structure with it) or the item does.

- Owns: `specs/architecture.md` (current state, rules unchanged from
  `doc-tree-conventions.md`), the growth projection, and a short
  target-structure document across versions, tied to the roadmap (where
  the structure is going; name and home to decide, maybe
  `specs/architecture-direction.md`).
- Does not: decide product behaviour (spec-writer), write code, record
  intent (documentalist captures its decisions as architecture atoms /
  entries).
- Asks the owner on every costly-to-reverse call; never decides one under
  delegation.
- Model: Opus by default; the one role where Fable may be worth it (few
  calls, high leverage). Tools: read-only on code, writes its documents;
  `codebase-explorer` for sweeps.

## Files to touch when built

- New: `claude-agents/architect.md`, `agents/architect.md` (OpenCode port).
- spec-writer (both ports): architecture document ownership moves; the
  build plan goes to the architect for review before the owner.
- `references/build-plan-model.md` (Roles; plan review; wave gate),
  `references/doc-tree-conventions.md` ("The architecture document"),
  skills `build-plan-authoring`, `wave-execution` (structural review at the
  gate, replacing the driver's check), `milestone-archive`.
- `README.md`, project `CLAUDE.md` model list, `profiles/claude-models.json`.

## Open questions

- Target-structure document: separate file, or a section of each version's
  design? How it stays short.
- Per-wave review cost: every wave, or only waves whose chunks have an
  `Architecture doc:` line other than "none"?
- Overlap with principal-advisor: keep the advisor for one-shot calls
  outside a plan.
- Fable or Opus pin.
- Growth projection and intent: does documentalist record it (a
  `VISION`-like atom or register entry that ARCHITECTURE atoms cite as
  their frame), or does it stay a spec-tree document that only the
  architect and spec-writer read? Is it merged with the target-structure
  document, or kept apart (the projection is the question, the target
  structure is the answer)?
- arch_gm: the v0.5.2 design's property 7 and its new-system walkthrough
  are a first growth projection in all but name; seed `growth.md` from
  them.
- The structural survey at project start: does it run for an existing
  project (arch_gm, upsilon) on its next large version, as a check of the
  structure it already has?
