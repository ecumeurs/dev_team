---
name: atd-post-task-sync
description: Use when documentalist is called after coding-leader (or any other agent) closes a coding task, to verify the atoms touched by that work still describe what the code does and advance their status (ATD trigger B, ongoing traceability sync).
---

# ATD Post-Task Traceability Sync

Verify the atoms touched by a just-closed coding task still describe what
the code does, complete missing links, and advance status where the
evidence supports it.

1. **Scope the change.** Use `git diff`/`git log` (via bash) or whatever
   file list the handoff gives you to know what code actually moved.
2. **Bidirectional coverage check.** Run `atd check <base>...HEAD`, where
   `<base>` is the commit the task or wave started from. Plain `atd check`
   sees only unstaged changes: after a commit it prints "No atoms found" and
   exits 0, which is not a pass. A range leaves out uncommitted work, and
   atoms linked only from changed test files: look those up from their
   `@test-link` tags. Add
   `--semantic` for an LLM compliance verdict per `@spec-link` (slower, use
   it before promoting an atom to STABLE, not on every routine sync).
3. **For every atom the diff touches:** `atd trace <atom_id> --summary`
   for narrative context (what governs this code and why), then read the
   atom file directly (path comes from the trace output) to compare its
   `## THE RULE / LOGIC` and `## EXPECTATION` against what the diff actually
   does.
4. **Classify each touched atom:**
   - **Aligned** — code still satisfies INTENT/EXPECTATION. If the atom was
     DRAFT/REVIEW and implementation is now solid, consider advancing status
     (see Lifecycle in the ATD manual,
     `~/.local/share/dev_team/references/atd-atoms.md`).
   - **Missing link** — code clearly implements an atom but carries no
     `@spec-link`/`@test-link`. Confirm via `atd map --file <path> --atom
     <id>`, then add the tag with `atd update --spec-link <id>,<file>`.
   - **No atom exists at all** — new code with no plausible parent. If the
     leader ran the atd-architecture-capture skill during planning, this
     should be the exception (an emergent decision made mid-implementation,
     not a planned one), not the default path — most ARCHITECTURE atoms
     should already exist by the time code lands. Either way, do not invent
     one silently: run `atd map --file <path> --new` to get a proposed atom
     skeleton and hand it back for confirmation (the "No Parent, No Code"
     rule applies to you too — you don't get to originate BUSINESS/
     ARCHITECTURE intent on your own authority).
   - **Drift** — a link exists, but the atom's LOGIC/EXPECTATION and the
     code's actual behavior no longer agree. **Stop. Do not edit either
     side.** Report the exact atom (id, path, section) versus the exact code
     (file, line, what it does instead) and let coding-leader/human decide
     which side is wrong.
5. **Close the loop.** After any atom edits: `atd weave`, `atd lint`, and
   `atd check --atom <id>` for each atom you changed. Don't run `atd audit`
   in a sync: it is slow and flags most sound atoms as bloated.
6. **Report** status changes, links added, and — most importantly — every
   drift you flagged and did not resolve yourself. The report, not the
   atom, carries the provenance: whose sign-off, which chunk or merge. Atoms
   stay in the present tense (see "Atoms describe the present" in the ATD
   manual).

## Wave sync — once for a build-plan wave

Called by a wave driver after the wave gate's tests have run (see "Under a
build plan: wave mode"). Scope the diff from the wave branch's base on
`main`. The driver names each merged chunk's **Revisions**: these were
approved with the plan, so apply them as confirmed changes, still through
the backend's own guards and the Vision and Contract gates. Anything the
diff changed beyond them is classified as usual, drift included. Report per
chunk, so the driver can trace a finding to its chunk.
