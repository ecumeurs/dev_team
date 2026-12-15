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
| Version start | Designs the structural shape: components, responsibilities, interfaces, dependency direction, cut order. The owner rules. | What the v0.5.2 Fable session does by hand |
| Before plan approval | Checks the build plan against the design: cuts along responsibilities, risk first, no ordered file declared shared. A verdict. | Nothing today |
| Each wave gate | Structural review of the wave's diff: new cycles and ports, types growing past the rules or drifting from their responsibility. | The driver's coupling check from `2c35623` (better as judgment than a checklist) |
| Milestone close | Updates `specs/architecture.md`. | Moves from spec-writer (`milestone-archive`) |

- Owns: `specs/architecture.md` (current state, rules unchanged from
  `doc-tree-conventions.md`) and a short target-structure document across
  versions, tied to the roadmap (where the structure is going; name and
  home to decide, maybe `specs/architecture-direction.md`).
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
