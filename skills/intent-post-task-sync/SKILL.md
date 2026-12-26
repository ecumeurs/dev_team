---
name: intent-post-task-sync
description: Use when documentalist, in a repo with an intent register (`intent/README.md`, no `.atd`), is called after coding-leader (or any other agent) closes a coding task, to verify the intent-register entries touched by that work still describe what the code does, complete missing @intent tags, and report drift (trigger B, ongoing sync).
---

# Intent Post-Task Sync

Verify the entries touched by a just-closed coding task still describe what
the code does, complete missing tags, record anything the user confirmed,
and report drift without resolving it.

1. **Scope the change.** Use the file list or base commit the handoff gives
   you, or `git diff --name-only <base>` / `git log` to find what code
   actually moved. Read the diff itself (`git diff <base> -- <file>`), not
   just the file names.
2. **Collect the entries involved.** Three sources, merged:
   - tags in the changed code, including removed lines:
     `git diff <base> | grep '@intent'`;
   - the governing entry IDs the leader's handoff carries (preflight and
     architecture capture);
   - entries the diff plainly implements but that no tag or handoff
     mentions — search the register for the diff's key terms, as preflight
     D1 does.
3. **For every entry involved**, read it in full, plus the entries it
   `Serves` or that serve it, and compare its `Rule`/`Decision` and
   `Expectation` against what the changed code now does. Read the code; a
   tag's presence proves nothing about behavior.
4. **Classify each entry:**
   - **Aligned** — the code satisfies the entry's `Expectation`. If the
     handoff says the user confirmed a `draft` entry, set it to
     `confirmed`. Otherwise leave the status alone, and list the entry as a
     candidate for confirmation with the evidence (the code, and the tests
     tagged with it) — moving to `confirmed` is a human call, never yours.
   - **Missing tag** — code clearly implements an entry but carries no
     `@intent` tag. Add the tag: one comment line, in the file's comment
     syntax, directly above the specific symbol. Change nothing else in the
     file. Do the same for a test that clearly tests the entry.
   - **Dangling tag** — a tag names an ID that doesn't exist or is
     `retired`. Don't delete or retarget it; report it with file and line.
   - **No entry exists at all** — new behavior with no plausible entry. If
     the leader ran architecture capture during planning, this should be the
     exception (an emergent decision made mid-implementation), not the
     default. Don't record it silently: draft the entry (business or
     architecture, with its `Serves`) in your report and hand it back for
     confirmation. You don't originate intent on your own authority.
   - **Drift** — the entry and the code both exist and disagree: the code
     now does something the entry's `Rule`/`Decision`/`Expectation` rules
     out, or no longer does something it requires. **Stop. Edit neither the
     entry's meaning nor the code.** Add one `Drift:` line to the entry
     naming both sides (the code's file:line and what it does, against what
     the entry says) and the task that surfaced it. Report it. The leader or
     a human decides which side is wrong.
5. **Apply what the handoff settled.** A preflight draft the user rejected
   and that never became code comes out of the register (it was never
   declared intent). A drift the leader resolved — by fixing the code, or
   by asking you to revise the entry with the user's sign-off when it's
   `confirmed` — gets its `Drift:` line removed once the two agree again.
   An entry the leader says no longer applies is set to `retired` with a
   `Retired:` line; its tags must come off the code in the same task, so
   report any that remain.
6. **Close the loop.** Run the consistency checks from the format reference
   (`~/.local/share/dev_team/references/intent-register.md`) on the whole
   register, since a tag change anywhere can dangle.
7. **Report** status changes, tags added, entries recorded or retired, and —
   most importantly — every drift you flagged and did not resolve yourself.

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
preflight, capture or new tag, so go through it from both sides:

- **From the code.** Read every changed source file of the component. For
  each function, type, route or stored format that carries out an entry, place
  the tag; do the same for each test that checks one. For behaviour with no
  entry, look in the spec and the delivery log: record what the spec
  settles (business) or the log marks `structure` (architecture), and
  report the rest.
- **From the record.** Take every entry the plan's **Must hold** cites and
  every live entry about this component. Find the code and the test that
  hold it. An entry with no code, or code with no test, is a finding even
  when nothing contradicts it.

Classify and treat drift as above. A log entry marked `deviation` explains a
drift; it doesn't settle it. An entry whose code the delivery removed on
purpose is proposed for retirement.

The **last call** covers the whole record: business entries in the
delivery's scope left without code or test, architecture entries that serve
no live business entry, duplicates written by separate calls, then the
consistency checks.

Report counts first (files read, tags placed, entries written), then every
finding with its file and line, then what you did not reach. Never report a
component as synced when part of it was not read.
