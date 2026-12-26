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
2. **Coverage check.** Run `atd check --since <base>`, where `<base>` is the
   commit the task or wave started from. It compares that commit with the
   current tree, so check out an older change before you check it. It lists
   the atoms whose tagged
   declarations or atom files changed, the links the change removed, and the
   bad tags it added. When it says that changed declarations carry no tag,
   list them with `--untagged`: they are where to look for missing links.
   Atoms it reports as linked elsewhere in the changed files need no review. Exit 3 means nothing was checked: wrong base, or no
   linked code in the change. Say which; it is not a pass. Exit 2 means a tag
   this change added is wrong: fix it (step 4). Quote the "Scope:" line in
   your report.
3. **For every atom the diff touches:** `atd trace <atom_id>`
   for context (what governs this code, what depends on it), then read the
   atom file directly (path comes from the trace output) to compare its
   `## THE RULE / LOGIC` and `## EXPECTATION` against what the diff actually
   does.
4. **Classify each touched atom:**
   - **Aligned** — code still satisfies INTENT/EXPECTATION. If the atom was
     DRAFT/REVIEW and implementation is now solid, consider advancing status
     (see Lifecycle in the ATD manual,
     `~/.local/share/dev_team/references/atd-atoms.md`).
   - **Missing link** — code clearly implements an atom but carries no
     `@spec-link`/`@test-link`. Add it with `atd links add <id>
     <file>:<declaration>` (`--test` for a test), once per declaration.
   - **Bad tag** — `atd check` names a tag this change added that is
     file-wide, names no atom, or links a type code never links. Read the
     code. Move a file-wide tag with `atd links move <file> --atom <id> --to
     <declaration>`; fix a mistyped ID; replace a REQUIREMENT, USER_STORY,
     VISION or CONTRACT tag with one to the rule or architecture atom the
     code serves. When you can't tell which declaration or atom is meant,
     report it. Leave tags that predate the change alone.
   - **Removed link** — the change deleted a tag or its declaration. If the
     atom has none left, either the behaviour is gone, which is drift, or
     the code moved without its tag, which is a missing link.
   - **Tooling** — no atom, no tag, nothing to report as missing
     (principle 7, business facts only).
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
   `atd check --atom <id>` for each atom you changed.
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

## Delivery sync — after a Fable build

Called once per component of a delivery (see "After a Fable build: delivery
mode"), after its quality review and fixes. The code was written with no
preflight, capture or new link, so go through it from both sides:

- **From the code.** Read every changed source file of the component. For
  each declaration that carries out an atom, place the `@spec-link`; for
  each test that checks one, the `@test-link` (placed as the ATD manual
  says, on the declaration, never file-wide). For behaviour with no atom,
  look in the spec and the delivery log: create the atom for what the spec
  settles (BUSINESS) or the log marks `structure` (ARCHITECTURE), as DRAFT
  and through `atd`, and report the rest.
- **From the record.** Take every atom the plan's **Must hold** cites and
  every live atom about this component. Find the code and the test that
  hold it. An atom with no code, or code with no test, is a finding even
  when nothing contradicts it.

Classify and treat drift as above. A log entry marked `deviation` explains a
drift; it doesn't settle it. An atom whose code the delivery removed on
purpose is proposed for retirement.

The **last call** covers the whole record: BUSINESS atoms in the delivery's
scope left without code or test, atoms with no live parent, duplicates
written by separate calls, then `atd weave`, `atd lint` and
`atd check --since <base>`.

Report counts first (files read, links placed, atoms written), then every
finding with its file and line, then what you did not reach. Never report a
component as synced when part of it was not read.
