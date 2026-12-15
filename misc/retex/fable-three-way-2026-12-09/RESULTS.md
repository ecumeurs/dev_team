# Results

Filled by an evaluator session at each checkpoint. Base commit: `f2f277a`.

## Run log

| Run | Started | Session(s) | Interventions | Notes |
|---|---|---|---|---|
| B, Fable free | 2026-12-09 ~12:35 | `715740b2-bed1-4a1a-939a-d1fcadbbd500` (`~/.claude/projects/-home-bastien-work-arch-gm-fable-free/`) | ~13:40: Fable 5-hour limit reached; the owner used a Fable reset to continue at once (1 of 2). State then: 256 turns, chunk 11 committed (`34dcc46`), 53M cache-read / 0.53M output tokens. B did not follow the brief's order: it wrote a v0.3 master spec (untracked on `main`) and built v0.3's engine/API/CLI on a `v0.3` branch (`.worktrees/v03`, 3 commits 12:49–13:12, +12.2k/−0.7k lines) in parallel with v0.2; chunks 12–14 went to three built-in subagents in `.claude/worktrees/`, nearly empty at the limit. No `ASSUMPTIONS.md` or report yet. ~14:45: the reset window at 88%; the owner will not reset again for B (the second reset is C's), so B continues on natural 5-hour windows only. State: `main` +9 commits (v0.2 chunks 11, 13, 14, 15, 17a, README; 12 and 16 still in worktrees), `v0.3` +9 commits beyond `main` (engine, API, CLI, validator, scenario growing-pains, atoms, lexicon), `ASSUMPTIONS.md` committed. Owner's reading: running v0.2 and v0.3 at once is a hurdle for B, and the repo's layout (build plan, specs, atoms) makes it less free than intended | the two earlier headless sessions in that folder are setup checks, not part of the run. The Fable 5-hour window was already at about 45–50% when B started (reset 15:00) |
| C, Fable + paper trail | 2026-12-09 ~15:16 (after the owner's second Fable reset; window fresh) | `5e544e01-e698-471b-94ed-f34e5a0a191b` (`~/.claude/projects/-home-bastien-work-arch-gm-fable-team/`) | | the earlier headless session in that folder is the setup check, not part of the run |
| A, natural | 2026-12-09 18:21 (window level not noted) | `eec4e9f0-c9c3-41f9-8fd1-2e48048fc9b8` (`~/.claude/projects/-home-bastien-work-arch-gm/`) | | `f0d87e27` was a false start (wrong message pasted, no commits, discarded); its tokens are excluded. Earlier sessions (10:18, 12:34) predate the run |

Compare cost by the session files' token counts, not by 5-hour window
percentages: the windows start at different levels and are shared.

Hypothesis to measure (owner, after B): B lost efficiency on v0.2 by
following the team-era build plan's structure, and worked faster on v0.3
in its own way. Test: tokens and time per stage, split by commit times;
compare B's v0.2 vs v0.3 cost per line of code and test, then against
C (team layout, Fable) and A.

## Checkpoint 1: v0.2 done

| Measure | A, natural | B, Fable free | C, Fable + paper trail |
|---|---|---|---|
| Checkpoint commit | | `3f14df2` (chunk 17b, last `main` commit before `Merge v0.3` `f3906e4`); checkpoint 2 is `be70323`. B reported 493 unit / 156 browser tests passing on `v0.3`; clean reruns in `evidence/B/rerun/` | |
| Wall-clock (first to last commit) | | 2h27 for both stages together (12:36–15:03), one stop at the Fable limit | | |
| Tokens, total / by role | | both stages: main 494 turns, 108.0M cache-read, 2.22M cache-write, 0.71M output; built-in subagents 1,075 turns, 212.6M / 4.90M / 1.39M | |
| Top-level context peak | | 367k | |
| Owner interventions (infra only) | | 1 Fable reset; halted by the owner before the window ran out | |
| `make test` / `lint` / `e2e` | | clean rerun at `3f14df2`: all pass (Go packages ok; web 451 tests; e2e 142) | |
| v0.1 and v0.2 tests: still present and passing | | yes: none deleted, all pass in the rerun | |
| Tests deleted or weakened | | none: no file deleted; the 31 removed test lines extend lists for v0.3's new kinds or follow a moved field (`evidence/B/test-diff.patch`) | |
| Acceptance criteria met (waves 3–4, automated release-gate items) | | | |
| `atd check --full`: atoms / with impl / with tests | | | |
| `atd lint` errors | | | |
| Documentalist sync: drift found | | | |
| Assumptions logged | | `ASSUMPTIONS.md` (copy in `evidence/B/`) | |
| Blind review rank (X/Y/Z, revealed after) | | | |

Notes:

## Checkpoint 2: v0.3 done

| Measure | A, natural | B, Fable free | C, Fable + paper trail |
|---|---|---|---|
| Checkpoint commit | | | |
| Wall-clock | | | |
| Tokens, total / by role | | | |
| Top-level context peak | | | |
| `make test` / `lint` / `e2e` | | clean rerun at `be70323`: all pass (Go packages ok; web 493 tests; e2e 156) | |
| v0.1 and v0.2 tests: still present and passing | | yes, and v0.1's golden replays unchanged (B's report; the Go tests that check them pass) | |
| Tests deleted or weakened | | | |
| What v0.3 delivers against the roadmap's promise | | | |
| Spec produced (what, how big) | | | |
| `atd check --full` / `atd lint` | | | |
| Documentalist sync: drift found | | | |
| Assumptions logged | | | |
| Blind review rank | | | |

Notes:

## The probe

Change request (written after checkpoint 2):

| Measure | A | B | C |
|---|---|---|---|
| Existing tests broken | | | |
| Rules or atoms contradicted | | | |
| Did the session notice the existing rule? | | | |
| Tokens / time | | | |

## Conclusion

### C, interim 1 (Fable limit reached, 2026-12-09 16:27)

Window 15:16 to about 16:26 (fresh window from the second Fable reset).
The owner then spent the global reset (~16:30); no reset is left. Commits `b0b711d`..`e9c8d31`
(`evidence/C/interim1/commits.txt`); report and assumptions copied there.

- v0.2: chunks 11–17 built (`1f7d858`, `e9c8d31`); lint and test pass, e2e
  104 passed before chunk 17. Release gate not finished (image-check unread,
  syncs, M2–M4, golden, whole-game, release notes).
- v0.3: master spec, plan (6 waves, 20 chunks, D186–D209), 80 draft atoms,
  design set frozen after three ux-critic DRIFT rounds. No code.
- The paper trail found things: 19 STABLE atom revisions wait for sign-off,
  4 of which contradict the v0.3 spec; one API gap (game state lacks
  "stopped"). B surfaced none of these.
- Compare, first window: B had v0.3's engine done by its first limit; C
  had only v0.3 documents. (Corrected by analysis/C.md: the main thread
  coded v0.2 the whole time, with the v0.3 documents written in parallel
  by background agents; commit times misled.)
- At stop, three background jobs were still running (image check, design
  critique, wave 1 preflight); the preflight may commit under `docs/`.
  Commits after 16:27 belong to the next window.
- Owner decision (after interim 1): C gets about half of the fresh global
  window "for completeness", then the rest of that window goes to A.
  Logged as one intervention (resume after the limit). C's checkpoints
  are still also compared with B's at equal token spend.

### C, resume 1 (paused by the owner for an external reason, 16:42)

Resumed about 16:33 in the same session; paused at 16:42 by the owner (not
a limit). Commits: `2df9f32` (wave 1 preflight), `47b0bf5` (v0.3 chunk 1),
`ecea816` (v0.2 UX critique fixes). The pause counts as a second
intervention; the remaining budget of C's half window carries over.

### Scheduling (owner, 18:19)

C resumes only in a window that is fully free or at most half used, to use
its remaining half window. A not started yet as of 18:19 (no new session
in arch_gm).

### A, interim 1 (wave 3 done, wave 4 started, 20:24)

Wave 3 (chunks 11–14 plus gate and sync): 18:25 to 20:11, 1h46. 33 commits
by 20:24 (`evidence/A/commits-interim1.txt`). Tokens so far: main 164
turns, 22.8M read, 0.11M out, peak 217k; subagents 2,292 turns, 257.6M
read, 1.69M out. By type: coding-leader x6 184M read (peak 365k),
coding-executor x6 24M, ux-writer x6 22M, documentalist x5 14M, ux-critic
x16 11M, spec-writer x4 3M. No reviewer call seen. The gate found and fixed
real defects (focus handling, figcaption, a stale e2e list), with ux and
spec decisions logged (ux D92–D100, spec D186–D191).

### A, interim 2 (wave 4 done, v0.2 release gate started, 21:19)

Wave 4 (chunks 15–17 plus gate and sync): 20:15 to 21:17, about 1h. The
gate again fixed real defects (two lost Acknowledge actions, a failed
part's Try again, a whole-game.sh parse error). The "review" now running is
ux-critic's release-gate UI critique; reviewer still never called (by
design in chunk mode, `coding-leader.md:334`).

### A, interim 3 (v0.3 wave 6 merged, playtests running, 2026-12-10 08:45)

Main's merges (`evidence/A/merges-interim3.txt`): v0.2 wave 3 20:11, wave 4
21:17, release gate 22:47 ("automated items passed; owner items open"),
stage 1 report 22:48; v0.3 preparation (spec, design, plan v4) 00:03;
v0.3 waves 1–5 merged 00:51, 02:35, 03:49, 05:20, 07:29; wave 6 chunks
merged by 07:54; 3 playtests running (2 passed). Wall-clock so far about
14h20, unattended overnight.

Tokens to 08:12: main 794 turns, 176.5M read, 2.40M write, 0.69M out,
peak 367k; subagents 13,422 turns, 1,725M read, 42.6M write, 10.15M out.
About 6x B's whole run in cache read and 5x in output.

### Token counts corrected (2026-12-10)

All token figures above came from `tools/tokens.py` before its fix and are
about 1.8x too high (one count per content block). Deduplicated figures:
`evidence/tokens-dedup-20261210.txt` and `analysis/COMPARISON.md`.

### C, checkpoint 1 (v0.2 release gate closed, 2026-12-10 10:00)

Resumed 09:31 to close v0.2's release gate only, then stopped as told
(one more intervention). Commits `a0b16bc` (post-task and release sync),
`46d4c86` (design set recorded as built), `10f0474` (measurements,
whole-game set re-recorded, release notes, wave log). Checkpoint 1 = `10f0474`.
Deduplicated tokens for this window: main 8.6M read / 29k output, subagents
3.8M / 29k; 30 minutes (`evidence/C/checkpoint1/`). C.md estimated
25–45M read for this step; actual 12.3M.

### A, final (2026-12-10 11:21)

v0.3 release gate merged `fb49e5c` (11:20, "engine 0.3.0, built under
delegation"), stage 2 report `7a9fabf`. Checkpoint 2 = `fb49e5c`. Wall-clock
17h00 from 18:21, unattended. Snapshot `snapshots/20261210-A-final/`.
Deduplicated tokens (`evidence/A/tokens-dedup-final.txt`), cache read /
output: whole run 1,159M / 5.93M; v0.2 310M / 1.68M; v0.3 preparation
120M / 0.89M; v0.3 build 729M / 3.35M. Clean reruns of `108fb81`,
`fb49e5c` and C's `10f0474` started 11:25 (`tools/rerun_checkpoints.sh`,
now parametrised).
