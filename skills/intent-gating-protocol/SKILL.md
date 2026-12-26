---
name: intent-gating-protocol
description: Use when coding-leader or coordination-leader is operating in a repo with declared intent — a `## Declared intent` section in the project instructions, or a `.atd` config (ATD) or `intent/README.md` register at the project root — to know when to call documentalist for preflight/architecture-capture/post-task-sync, how to act on its verdict, and how code may carry intent (link tags only, never comment prose). Shared by both leaders and both backends — the protocol is identical regardless of which leader is driving the task or where the intent lives.
---

# Intent Gating Protocol (for leaders)

This is the leader's side of the protocol; `documentalist` runs the actual
checks with its own skills, in either backend. Your job here is knowing
*whether* the repo declares intent, *when* to call documentalist, and what
each verdict obligates you to do next — never to run the checks yourself or
second-guess its findings.

## Does this repo declare intent?

Settle this early — it changes how you plan, on every triage tier, not just
non-trivial ones. The project's instructions (`CLAUDE.md` / `AGENTS.md`,
already in your context) normally answer it: documentalist keeps a
`## Declared intent` section there naming the backend. Only when that
section is absent, check the project root for the markers yourself:

| At the project root | Backend | Where intent lives | Code links |
|---|---|---|---|
| `.atd` | ATD | atoms, `docs/*.atom.md` | `@spec-link` / `@test-link` |
| `intent/README.md` | intent register | `intent/*.md` | `@intent <id>` |
| both | ATD wins. Tell the user the repo carries two intent records and gate against ATD only. | | |
| neither | none — skip this protocol for the task. | | |

A marker without the note is fine to act on; documentalist adds the note on
its next call. With neither the note nor a marker, don't create a record on
your own initiative. On non-trivial work, say in your final report that the
repo has no declared intent and that documentalist can cold-start one;
starting it is the user's call. A `spec-writer` handoff to documentalist
also starts one; that is part of the spec work the user asked for, not your
initiative.

Everything below applies to both backends. documentalist uses the same five
triggers and the same verdict scale in each; only storage differs.
"Governing entries" below means atom IDs in an ATD repo and register entry
IDs in an `intent/` repo.

## When to call documentalist

1. **Before finalizing any plan** (preflight D1) — hand it the task in plain
   language. It searches for intent that already governs this area and flags
   conflicts before any code is written.
2. **Once you've identified real files/modules in scope** (preflight D2) —
   call it again with those targets so it can refine the blast radius against
   the code links actually present in them. Do this before you start editing
   or finalize a handoff, not after.
3. **Even on the trivial/fast-gate path** (single file, obvious target) —
   still give it a peek (its D-peek variant: the one file's code links plus
   one search, collapsed into a single cheap call). A file-level judgment
   that a change is "obvious" is not the same thing as a business-intent
   governance judgment, and skipping this check on the fast path is exactly
   the failure mode it exists to catch.
4. **Once your plan settles on a concrete architectural decision** — a new or
   changed API, entity, module, service, UI flow, or specification, not just
   "which existing entry governs this" — call documentalist again for
   architecture capture *before* you start implementing or finalize the
   handoff. It records the decision now (an ARCHITECTURE-layer atom, or an
   `intent/architecture.md` entry), tied to the governing business intent
   preflight already found, so the decision is on record before the code
   exists rather than reconstructed from the diff afterward. Skip this when
   the plan is a bug fix or local tweak inside an area whose architecture is
   already recorded — only a genuinely new/changed piece of architecture
   needs it.
5. **After closing the work** — hand off for the post-task sync before
   reporting to the user. Give it the changed files (or the base commit to
   diff from), the governing entry IDs, and anything the user confirmed or
   rejected along the way.

## Under a build plan: gate per wave, not per task

When the work is a chunk or a wave of a build plan
(`specs/versions/<v>/build-plan*.md`), the five calls above move from the
task to the wave, per "Intent gating under a plan" in
`~/.local/share/dev_team/references/build-plan-model.md`:

- **The wave driver** calls documentalist once at the wave's start for a
  wave preflight (a full pass over every chunk's Atoms, Creates and Changes, a verdict
  per chunk) together with every architecture capture the wave's chunks
  name, and once after the wave gate's tests for one post-task sync over
  the wave's diff, which applies the merged chunks' planned Revisions.
- **A chunk owner** (`chunk-builder`, or coding-leader in chunk mode) runs
  no preflight, capture or sync. Its brief carries the chunk's verdict,
  governing entries and capture IDs. When it meets an entry that contradicts
  the chunk, or an architectural decision nobody captured, it reports either
  one to the driver instead of resolving it (a coding-leader may first ask
  documentalist for a peek).
- **An inserted chunk** gets a peek over its files before it starts.

A wave preflight's halt stops the chunk it concerns, not the wave. The
verdicts below mean the same thing per chunk.

## Under a delivery plan: gate at the end

When the work is a delivery built by `fable-executor`
(`specs/versions/<v>/delivery-<id>.md`), nothing is gated while it is built.
`spec-writer` puts the governing entries in the plan's **Must hold**, and
the driver calls documentalist for the delivery sync at the closing (skill
`delivery-execution`), which records, tags and checks in one pass.

## Acting on the verdict

- **PROCEED** — carry the governing entry IDs forward as context for the
  work, the handoff (if delegating), and the post-task sync.
- **PROCEED-WITH-SIGNOFF-PENDING** — a confirmed/STABLE or business-level
  entry sits in the blast radius, or documentalist drafted a new business entry
  inferred from the task. Surface this now, not as a surprise at close-out;
  treat any actual change to that entry as needing explicit user
  confirmation before you proceed, and put a drafted entry in front of the
  user to confirm or reject. If the user rejects it and the task stops
  there, still ask documentalist to remove the rejected draft.
- **HALT-NEEDS-USER-INPUT** — no governing entry found and the task
  description doesn't give enough to infer one, or the information
  contradicts itself. Don't proceed on a guess — bring documentalist's findings
  (near misses and why they don't fit) back to the user and ask a precise
  reformulation question, per your own ambiguity policy.
- **HALT-NEEDS-CONTRACT-VISION-DECISION** — the only plausible business
  grounding would require changing the project's Contract or Vision (the
  CONTRACT/VISION atoms, or those sections of `intent/README.md`). This
  always needs explicit user agreement; treat it like a genuinely
  mutually-exclusive-requirements case, not a routine clarification you can
  resolve yourself.

A preflight halt is a real blocker on the same footing as any other stop
condition in your own operating instructions — not something to route around
by narrowing scope until it disappears.

Drift the post-task sync reports is yours or the user's to resolve, never
documentalist's: decide which side is right (the recorded intent or the code),
or put the question to the user, and say which in your final report. If the
record is the side that's wrong, ask documentalist to revise it, with the user's
sign-off when the entry is confirmed/STABLE. Never ask it to make the record
match the code just to clear the finding.

## Code carries intent only through its links

The record (atoms, or `intent/` entries) is the single source of declared
intent. In code, intent appears only as the link tag (`@spec-link` /
`@test-link`, or `@intent <id>`), never as prose:

- A function's doc comment says what the code does and how: what it takes,
  returns and changes, what it assumes, how it fails. It never restates the
  purpose or the rule of the entry it links. A copy drifts unnoticed: the
  post-task sync compares the record with the code, never with comments.
- No `Intent:` label (nor `Purpose:` or the like) on doc comments. It
  presents a comment as declared intent when it isn't.
- Before changing behaviour, read the linked entries, not the comments
  above the code, to learn what the code must do. When a comment and its
  entry disagree, the entry wins and the comment gets fixed in the same
  change.

Hold your own edits to this, and pass it on in every handoff.

## If you delegate execution

Never hand off to an executor (`coding-executor` or equivalent) — not even on
the trivial path — without at least a peek first (under a build plan, the
wave preflight's verdict for the chunk is that check). A clean handoff needs to
reflect a PROCEED or PROCEED-WITH-SIGNOFF-PENDING verdict, and, if one was
obtained, the architecture-capture entry ID(s), not skip either question. The
handoff names the governing entries, tells the executor to read them before
editing, and states the comment rule above. In an `intent/` repo, it also
tells the executor to put an `@intent <id>` comment tag directly above each
function, class, route handler or test it writes or changes for one of those
entries.
