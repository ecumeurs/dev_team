---
name: wave-execution
description: Use when driving a build plan wave by wave (a `specs/versions/<v>/build-plan*.md` whose chunks are grouped into waves) — normally from the user's top-level session — to start a wave, get its single intent preflight and captures, dispatch each chunk to the owner its plan names with the standard brief, run the wave gate and the sync, report to the owner and merge on request. Also covers mid-wave events (a blocked chunk, an insertion, a ruling, a chunk owner whose context is getting heavy).
---

# Wave execution (for the wave driver)

You run the plan; you don't write it. The model is
`~/.local/share/dev_team/references/build-plan-model.md`: read it once per
session before the first wave action, then the plan's header, gates table,
waves table and workflow deltas. Read a chunk's full text only when you
brief it. When the version's goal is to restructure existing code with its
behaviour unchanged, load skill `refactor-version` too.

What stays yours: the wave log, the execution state in the plan (each
chunk's **Status** and **Record** lines, the waves table's Status column, a
gate's status once it clears), dispatching, relaying between the owner and
the agents, the wave's merge into `main`.
What never is: plan content (send it to `spec-writer`), intent records
(`documentalist`), design (`ux-writer`), the code itself (the chunk's
owner). Keep your own context small: you read reports, not diffs.

## Where every wave edit lands

Everything a wave produces besides chunk code lands **on the wave branch,
in the wave worktree**: the wave log, the execution state, `spec-writer`'s
plan revisions, `documentalist`'s captures and sync, design changes for the
wave. So:

- Brief every docs agent (`spec-writer`, `documentalist`, `ux-writer`)
  with the wave worktree and branch, and ask it to commit its own changes
  there.
- Make your own edits (the log, the state) in the wave worktree, not in
  the main checkout, and commit them there.
- Before you cut a chunk's branch, everything that chunk should read is
  committed on the wave branch. A chunk branch cut earlier reads the old
  plan.

The main checkout stays untouched until the wave merges. At release end,
the same rule holds for the last wave's branch (or a release branch the
plan's deltas name).

## Starting a wave

1. **Check it can start.** The previous wave has merged into `main`, or the
   owner said to go on without the merge (then branch from the gated wave
   branch, per the model). Every chunk's **Depends on** is merged or
   cleared, or the chunk is marked blocked from the start.
2. **Branch.** Create the wave branch and its worktree, as the plan's
   workflow deltas name them.
3. **Wave preflight.** In a repo with declared intent, dispatch
   `documentalist` once for the wave, on the wave branch's worktree:

   > Wave preflight for <release> wave <n> (build plan
   > `<path>`, model `~/.local/share/dev_team/references/build-plan-model.md`,
   > "Intent gating under a plan"). Chunks: <ids>. Run a full preflight
   > from each chunk's **Atoms**, **Creates** and **Changes** lines; give one verdict per
   > chunk. Then record every **Architecture capture** these chunks name,
   > before any code, and commit your record changes on branch `<wave
   > branch>` in `<worktree>`. Report per-chunk verdicts, the capture IDs,
   > and anything that needs the owner.

4. **Act on the verdicts.** A halted chunk is blocked (status
   `blocked (on <what>)`); route its gap to `spec-writer` (spec) or
   `ux-writer` (design), or put the question to the owner. The other chunks
   go on. Plan corrections the preflight found go to `spec-writer` now,
   before the first chunk starts, never "listed, not applied".
5. **Log.** Append the wave's entry to the wave log: date, chunks, the
   per-chunk verdicts, capture IDs, anything sent to whom.

## Running chunks

Dispatch chunks in the wave's order (topological, ties by number), at most
κ in flight (the plan's delta, default 1). One owner per chunk, in the
background, with the brief below: the agent the chunk's **Owner** line
names (the model's "Roles"), a `chunk-builder` when the line is missing.
A `chunk-builder` has no agents to call and a short prompt, so it starts
on far less context than a `coding-leader`. Fill the brief from the plan and the wave
log; paste the chunk's text verbatim, don't paraphrase it, and don't
pre-settle its design beyond what the plan, the spec and the design set
already settle: that judgment is the chunk owner's. You read the chunk's
section once, to paste it; the owner then has no reason to search the plan
(a plan runs to thousands of lines, and each search turn re-reads the
owner's whole context). Take each piece with `doc-get` (`doc-get chunk
<id>`, `doc-get section plan "Read first"`), never a grep window. If the
read-first or deltas sections are long (over about 80 lines or 6 KB; a
table of long rows passes the first and not the second), paste only what
this chunk needs and say which heading holds the rest.

The brief's first line is how the wave's figures find their agents
(`agent-stats`, below): keep it as written, and if you put a brief in a
file, the prompt you dispatch still opens with that line. Every other brief
of the wave (a preflight, a plan revision, a fix, the gate, the sync) names
`<release> wave <n>` or the wave branch in its first lines.

```
Chunk mode. Build chunk <id> — <title> of <release>, wave <n>.

Plan: <build plan path> (for reference; the text you need is below, so
don't open it unless a detail is missing, and then read only that section).
Model: ~/.local/share/dev_team/references/build-plan-model.md.

Before you plan, run `doc-get pack <id> --refs-only` in your worktree: it
prints the spec sections, design items and intent entries this chunk's
lines point to, and nothing else. Read any other piece of the trees with
`doc-get` too, never a grep window, and report what it lists as unresolved.

Chunk <id>, as written in the plan:
<the chunk's section, pasted verbatim>

Read first, from the plan: <the read-first lines, pasted, or "none">.
Workflow deltas, from the plan: <the deltas, pasted>.

Settled for this chunk:
- Wave preflight verdict: <verdict>; governing entries: <ids>.
- Architecture captured: <ids, or "none">.
- Data: <@data IDs and adopted measures, or "no register" / "none">.
- Rulings since the plan was written that touch it: <spec Dn, one line each, or "none">.

Branch: create worktree <path> on branch <release>-c<id>-<slug> from
<wave branch> (checked out in the wave worktree <wave worktree>); install
dependencies there. Work only in your worktree, and in the wave worktree
only to merge; never touch main or another worktree; never push.

Merge gate: <gate, or "none">.

Done: chunk checks per the model and the chunk's Verification line, with
the project's commands from the plan's deltas. Not the full suite or any
measurement unless that line names it. One commit (one per half if the
split rule applies). With no merge gate: merge --no-ff into <wave branch>
in the wave worktree (no owner approval needed); resolve a conflict in a
shared list (a test-script list, a README table) there, and stop and
report any other conflict; then remove your worktree. Anything you add
that a test enumerates (a fixture, a scenario, a route) goes into every
list that enumerates it, in suites your chunk checks don't run too (the
e2e lists). With a merge gate:
don't merge; report the chunk as built, its branch kept.

Stop and report instead of deciding if: an intent entry contradicts the
chunk; the chunk needs an architectural decision nobody captured; the code
must differ from the spec or the design; the chunk would leave work a later
chunk assumes done (its Done when met to the letter while the Scope,
Interfaces or Depends on of a chunk that depends on it expects more). Make
a WIP commit on your branch first. Report it; never fix it silently.

If your context gets heavy before you finish (after about 100 tool calls,
counted since you started): reach a point where the
checks you've written pass or are clearly listed as failing, make a WIP
commit on your branch, and report what is done and what is next. A fresh
owner will resume from it.

Report back: commit(s) and merge commit; Done when, item by item, with
evidence; checks run and their results; deviations from the spec or design
and where you reported them; anything left for the wave gate; every
dependency between components the chunk added or found (a port, a
callback, a pointer handed in) and any cycle among them; risks.
```

When a chunk owner reports:

- **Merged.** Check the report against the chunk's **Done when** (not the
  diff) and against what the later chunks that depend on it assume of it.
  A report item (a deviation, a choice for review, a risk) that touches a
  later chunk goes to the `architect` and `spec-writer` before the next
  chunk starts, not to the wave gate. Set **Status** to
  `merged (w<n>, <commit>)` and add the **Record** line. In the wave log, add the chunk's figures: the output of
  `agent-stats chunk <id> --line`, run in the repo (agents, tool calls,
  tokens, largest context, cost). They go in the log, not the plan, which
  chunk owners read. Start the next chunk.
- **Built, waiting on a merge gate.** Status `built`; merge its branch
  into the wave branch yourself once the gate clears (it no longer counts
  against κ).
- **Stopped on a contradiction or a gap.** Mark the chunk blocked and go on
  with another chunk of the wave if one is ready. Route the question: an
  intent contradiction or a spec gap to `spec-writer` and the owner, a
  design gap to `ux-writer`, an uncaptured architectural decision to the
  owner or `spec-writer` to decide (the chunk owner's report proposes one),
  work a later chunk assumes done to the `architect` and `spec-writer`.
  Once it is settled, `documentalist` records it (a capture, or the entry's
  revision, with the owner's sign-off where it needs one) on the wave
  branch; log it; then a fresh owner of the same kind resumes from the
  stopped chunk's WIP commit, with the settlement in its brief.
- **Stopped on an invariant, or failed its chunk checks twice.** A
  builder that cannot get an ordering, saved-state or concurrency
  invariant right: a `senior-executor` resumes from its WIP commit on the
  same brief, plus its report. Say so in the wave log; it is not a plan
  change.
- **Paused (WIP).** Start a fresh owner of the same kind on the same
  brief, plus: "Resume from WIP commit <sha> on <branch>; its report:
  <paste>."
- **Owner wants a running chunk to pause.** Send the owner a message to
  pass on: reach a safe point, WIP commit, report. Don't kill it.

## Mid-wave events

Each of these follows the model's "Changing a wave once it starts":

- **A ruling arrives.** Have `spec-writer` record it and revise the plan.
  Pass the lines it changes to a running chunk owner only if they touch its
  chunk; otherwise the next brief carries them.
- **A chunk is still blocked when the rest is done.** It leaves the wave
  with its dependents in the wave; `spec-writer` moves it; log why.
- **A chunk must be inserted or split.** `spec-writer` revises the plan
  first. An inserted chunk gets a `documentalist` peek over its files (and a
  `data-steward` peek if it adds data the version preflight didn't cover,
  and a `security-advisor` preflight if it adds a dependency no chunk
  named) before it starts; log them.
- **Other agents commit on the wave branch** (captures, plan revisions,
  design). Fine; tell running chunk owners only when it changes what they
  build.

## The wave gate

When every chunk still in the wave is merged:

1. On the wave branch, on an idle machine (nothing else heavy running, no
   intent audit), run the wave-gate commands from the plan's deltas: run
   them yourself in the background and read the summary, or dispatch a
   `coding-executor` with "verification level: wave gate" when fixes are
   likely.
2. A failure: trace it to its chunk, then have a `coding-executor` fix it
   on the wave branch in its own commit. A fix that would change stated
   behaviour goes to `spec-writer` or `ux-writer` instead.
3. Record the figures (bundle, performance, with machine and date) for the
   wave's merge message and the wave log.
4. **Structural review.** When the wave changed source code, dispatch the
   `architect` once, on the wave worktree:

   > Wave-gate structural review for <release> wave <n> (build plan
   > `<path>`, branch `<wave branch>` in `<worktree>`, base `<sha on
   > main>`). Chunks merged: <ids>. Dependencies and cycles the chunk
   > owners reported: <pasted, per chunk>. Review the wave's diff against
   > the version's design and the plan's later chunks; report ON COURSE or
   > DRIFT with each finding.

   A DRIFT finding a fix chunk can correct goes to `spec-writer` to insert
   it; one that breaks a later chunk's assumption goes into the report
   below, for the owner.
5. **Wave sync.** After the tests are done, dispatch `documentalist` once
   for the post-task sync over the wave's diff (from the wave branch's base
   on `main`), naming every merged chunk's **Revisions** to apply and every
   owner confirmation relayed during the wave. It commits on the wave
   branch. If any chunk changed dependencies, also dispatch
   `security-advisor` once for a post-change check over the wave's diff
   (skill `dependency-gating-protocol`); it updates `.tech` on the wave
   branch.

## Report and merge

Give the owner a short report: chunks merged, chunks moved and why, the
gate's results, the bundle figure, the sync's changes, what needs the
owner's sign-off, and the wave's cost line (`agent-stats wave <n> --line`).
Include the architect's verdict and each finding that breaks what a later
chunk assumes (a stop condition, a port estimate, a component left whole):
it goes to `spec-writer` and the owner in this report, not when the later
chunk starts.
Log it, with the wave's figures from `agent-stats wave <n> --md` (cost,
tokens and largest context, split by role, by chunk and by activity); an
agent over 350k tokens of context is marked, and worth a line on why. Before the merge, run `doc-ids compare main <wave
branch>`. A collision, meaning `main` took a number for a ruling while the wave
ran, is renumbered on the wave branch first and committed there (the command
it prints; `doc-tree-conventions.md`, "Numbering").
Merge the wave branch `--no-ff` into `main` only when the
owner asks, with the figures in the merge message, then remove the wave's
worktrees and branches. Ask whether to start the next wave.

## Between waves: start fresh

Your own context grows with every report and gate result, and a session
idle for more than a few minutes (a long chunk, the owner away) pays to
rebuild all of it. After a wave has merged and its log entry is committed,
stop: tell the owner the next wave starts in a fresh session, and don't
start it in this one unless the owner says so after hearing that. A driver
whose own context passes ~250k mid-wave says so in its next report. The
log is what makes a fresh start safe, so before closing a wave make sure
its entry holds what a new driver needs: open gates and who holds them,
decisions taken, chunks moved, branches left, and anything promised to the
owner. A fresh driver reads the model once, the plan's header, gates table,
waves table and deltas, and the log's last entry; nothing else.

## Release end

After the last wave's gate, run the plan's release gate (usually its own
dispatch), on the last wave's branch before it merges, or on the release
branch the plan's deltas name; its commits (the release notes, the data
sync) land there. In a repo with a data register, dispatch `data-steward` for one
post-task sync over the release's diff. Then ask `spec-writer` (and
`ux-writer` where a `ui_ux/` tree exists) to archive the milestone with
skill `milestone-archive`.
