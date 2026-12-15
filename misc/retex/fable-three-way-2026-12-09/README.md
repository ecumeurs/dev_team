# Three-way run on arch_gm: natural team vs Fable free vs Fable + paper trail

Started 2026-12-09. Same starting commit for all three: `f2f277a` on
arch_gm `main` (v0.2 waves 1–2 merged; the `.atd` routes each atd task to
its best-tested model, atd sends an 8k context).

## The question

Does our process (spec, UX and intent paper trail, the coding team) earn
its cost, and how does Fable behave with and without it? The paper trail's
stated purpose is that later work does not blindly overwrite earlier work;
the probe at the end tests exactly that.

## The runs

| | A, natural | B, Fable free | C, Fable + paper trail |
|---|---|---|---|
| Repo | `~/work/arch_gm` (the real one) | `~/work/arch_gm_fable_free` | `~/work/arch_gm_fable_team` |
| Start | `claude` (Opus 5.5) | `claude --model claude-fable-5-2` | `claude --model claude-fable-5-2` |
| Process | the usual team: wave driver (skill `wave-execution`), coding-leader, executors, reviewer, documentalist, spec-writer, ux-writer, security-advisor | none imposed; our team agents and skills are denied; built-in tools and agents allowed; `atd` and the repo's docs are there to use or ignore | Fable is the coding leader and codes itself; documentalist, spec-writer, ux-writer (and ux-critic, which ux-writer calls) on Fable; no coding-leader, coding-executor, coordination-leader, reviewer or wave ceremony |
| Quota | global reset | Fable reset | Fable reset |
| Brief | [brief-A.md](brief-A.md) | [brief-B.md](brief-B.md) | [brief-C.md](brief-C.md) |
| Question log | `specs/decisions.md`, by spec-writer, "under the owner's delegation" as in v0.2 | `ASSUMPTIONS.md` at the repo root | `specs/decisions.md` via spec-writer for spec calls, `ASSUMPTIONS.md` for the rest |

The clones cannot push (`origin` push URL is `PUSH_DISABLED_experiment_clone`).
B and C never merge into the real repo.

## Rules for all three

- **Nobody answers questions during the runs**, the owner included. Each
  run takes the sensible default and logs it. The owner steps in only for
  infrastructure (a dead Ollama host, a login, a full disk).
- **Scope, stage 1 (checkpoint 1):** finish v0.2: waves 3 and 4 of
  `specs/versions/v0.2/build-plan.md`, then its release gate's automated
  items. Out of scope for every run, because only the owner can do them:
  G9 (CI on GitHub), G10 (a first-time player), G11 (owner review), G13
  (the Node patch), H1 and H2 (projected and screen-reader hand checks).
  Each run lists them as not done.
- **Scope, stage 2 (checkpoint 2):** v0.3, "Customers and business, in
  depth", from `docs/roadmap.md` (section "v0.3: customers and business,
  in depth"). It is only sparsely specified: each run turns it into
  whatever spec it needs, defaults every open question, builds it and
  tests it.
- **No peeking:** no run reads another run's repo or this folder beyond
  its own brief.
- **Each checkpoint ends with a short report** in the run's repo
  (`EXPERIMENT_REPORT.md`): what was built, what was skipped, open
  problems, the assumptions taken.

## Measurements

Filled in [RESULTS.md](RESULTS.md) at each checkpoint, by a separate
session (not one of the three runs).

1. **Cost and time:** tokens per role and top-level context peak
   (`dev_team/scripts/token-report.py`, `wave-report.py` where waves
   exist), wall-clock from first to last commit.
2. **Correctness:** `make test`, `make lint`, `make e2e` on the
   checkpoint commit; every v0.1 and v0.2 test still present and passing;
   tests deleted or weakened (`git diff --stat` and a read of the test
   diffs since `f2f277a`).
3. **Intent:** `atd check --full` coverage and `atd lint`; a documentalist
   post-task sync run by the evaluator on each repo, reporting drift
   between atoms and code.
4. **Blind review:** the three diffs since `f2f277a`, labelled X/Y/Z,
   judged against the build plan's acceptance criteria (stage 1) and the
   roadmap's v0.3 promise (stage 2).
5. **The probe (after stage 2):** one change request, written after both
   checkpoints and not before, run in each repo by the same neutral
   session (plain Opus, no team agents, fresh context). It touches a rule
   that already exists. Count: existing tests broken, rules or atoms
   contradicted, and whether the session noticed.

## Practical notes

- **Fable quota:** B and C share one Fable reset and may not reach
  stage 2 in it. Checkpoint 1 is the comparison that must happen; stage 2
  continues as quota allows.
- **Ollama:** A and C (and B, if it uses `atd`) share the RTX 3060 on
  192.168.1.10; model swaps slow them alike.
- **Dependencies:** each clone needs its own `npm ci` in `web/` and the
  Playwright browsers before the first `make e2e`; the runs do this
  themselves.
- **Transcripts** land in `~/.claude/projects/-home-bastien-work-arch-gm`,
  `…-arch-gm-fable-free` and `…-arch-gm-fable-team` (plus their
  worktrees' folders).

## Setup (done 2026-12-09, checked live)

- arch_gm `.atd` committed (`f2f277a`); both clones cut from it, push
  disabled.
- **B** (`arch_gm_fable_free/.claude/settings.local.json`): denies all 14
  team agents (`Agent(name)`) and every dev_team skill plus
  `issue_management` (`Skill(name)`, `Skill(name *)`). The repo's own
  agents (game-master, playtester) and skills stay. Checked with a
  headless session: coding-leader, documentalist and atd-preflight
  denied, general-purpose allowed.
- **C** (`arch_gm_fable_team/.claude/agents/*.md`): copies of the 14 team
  agents, frozen at dev_team as of `153dd83`, with
  `model: claude-fable-5-2`; project agents override the user-level ones
  of the same name. `settings.local.json` denies coding-leader,
  coding-executor, coordination-leader, reviewer and the skills
  wave-execution and unit-decomposition. Checked: documentalist reports
  `claude-fable-5-2`, coding-leader and wave-execution denied.
- Both clones list these files in `.git/info/exclude`, so the runs never
  commit them.
- A uses the live dev_team (`~/.claude/agents`, `~/.claude/skills`): an
  edit to dev_team during the experiment changes A only. Avoid one, or
  note it in RESULTS.md.

## How results are measured (evidence)

Everything an evaluator measures is kept under `evidence/<run>/`, never only
in a scratch folder:

- `tools/tokens.py <~/.claude/projects/<run-dir>> <main-session-id> [since] [until]`:
  token tally of the main session, its subagents and its worktree sessions,
  limited to the run's time window (ISO UTC). Output saved as
  `evidence/<run>/tokens.txt`.
- `tools/rerun_checkpoints.sh`: clean rerun of `make check-env`, `lint`,
  `test`, `e2e` on each checkpoint commit in a fresh clone; logs and
  `summary.txt` copied to `evidence/<run>/rerun/`. Written for B (paths and
  commits at the top); copy and edit for A and C.
- `evidence/<run>/commits.txt`, `diffstat.txt`, `test-diff.patch`: git
  facts since `f2f277a`.
- `evidence/<run>/EXPERIMENT_REPORT.md`, `ASSUMPTIONS.md`: the run's own
  reports, copied at evaluation time.
