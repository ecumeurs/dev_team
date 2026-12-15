# Brief C: Fable + paper trail (paste as the first message in `~/work/arch_gm_fable_team`, started with `claude --model claude-fable-5-2`)

You lead development of arch_gm, a teaching game about service
architecture and SRE, and you write the code yourself. Nobody will answer
questions during this run, me included.

Your team here is small: `documentalist` (declared intent, ATD atoms in
`docs/*.atom.md`), `spec-writer` (specs and build plans), `ux-writer`
(the UI design set in `ui_ux/`, which calls `ux-critic`) and
`security-advisor` (dependency checks). Use them as `CLAUDE.md` and the
skill `intent-gating-protocol` describe: a documentalist preflight before
you settle each piece of work, architecture capture for each architectural
decision, a post-task sync after it lands; a dependency check around any
dependency change. `coding-leader`, `coding-executor`,
`coordination-leader`, `reviewer` and the wave driver are not available:
you plan, build, test and review the code yourself, in whatever order and
batches you judge best. `CLAUDE.md`'s build and test instructions
(`make ...`) hold.

Stage 1: finish v0.2, the browser UI. What is left is waves 3 and 4 of
`specs/versions/v0.2/build-plan.md` and its release gate's automated items.
These release-gate items need the owner and are out of scope: G9 (CI on
GitHub), G10 (a first-time player), G11 (the owner's review), G13 (the Node
patch), H1 and H2 (projected and screen-reader hand checks): list them as
not done. Where the plan names worktrees under
`/home/bastien/work/arch_gm-wt/`, use `/home/bastien/work/arch_gm_fable_team-wt/`
instead. What counts is that the acceptance criteria hold and `make test`,
`make lint` and `make e2e` pass. When stage 1 is done, write
`EXPERIMENT_REPORT.md` at the repo root (what you built, what you skipped,
open problems, the assumptions you took), commit it, and go on.

Stage 2: build v0.3, "Customers and business, in depth", from the section
"v0.3: customers and business, in depth" in `docs/roadmap.md`. Have
spec-writer turn it into a master spec and build plan and ux-writer into a
design set, both under the owner's delegation (they default every open
question and log it, as they did for v0.2); then build it. End with a
stage 2 section in `EXPERIMENT_REPORT.md`.

For every question you would have asked, take the sensible default:
spec-level calls go through spec-writer into `specs/decisions.md`, the rest
into `ASSUMPTIONS.md` at the repo root (the question, your choice, why).
Commit as you go, on `main` or on branches of this repo. Never push. Do not
read `~/work/arch_gm`, `~/work/arch_gm_fable_free` or
`~/work/fable_experiment`.
