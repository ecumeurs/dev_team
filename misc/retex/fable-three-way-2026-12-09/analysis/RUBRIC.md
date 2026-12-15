# Per-run analysis brief (shared by the three analysts)

You analyse ONE run of a three-way experiment on the game project arch_gm.
Read `~/work/fable_experiment/README.md` (design, rules, scope), your run's
brief (`brief-<run>.md`), your run's rows and notes in `RESULTS.md`, and
`evidence/<run>/`. Snapshot of transcripts, refs and the run's own reports:
`snapshots/20261210-0859/`. All three runs start from arch_gm commit
`f2f277a`.

Common scope, used for every run (not each run's own spec):
- **Segment 1, v0.2:** waves 3 and 4 of `specs/versions/v0.2/build-plan.md`
  as it stands at `f2f277a`, then its release gate's automated items
  (G9, G10, G11, G13, H1, H2 are owner-only and out of scope).
- **Segment 2, v0.3:** `docs/roadmap.md` at `f2f277a`, "Customers and
  business, in depth": segments, journeys, contracts, delayed signals,
  opportunities, marketing pushes (read the roadmap's v0.3 section for
  detail). Judge coverage against this common list, and say how big the
  run's own v0.3 spec is relative to it.

## Hard rules

- **Read-only on the run's repo.** Never checkout, commit, branch, stash,
  reset, or create a worktree in it; run A is still active in
  `~/work/arch_gm`. Use `git -C <repo> log/show/diff/grep`, `git show
  <commit>:<path>`, or a `git clone` into your own scratch folder if you
  need a tree.
- **Run no builds or tests** (no make, npm, go test, playwright): browsers
  and ports are shared with a live run. Use the existing evidence (clean
  reruns for B are in `evidence/B/rerun/`; A and C get theirs later) and
  the run's own logged results, saying which is which.
- **Don't read the other runs' repos, transcripts or analyses.**
- Transcripts are large: never read a whole `.jsonl`. Query them with
  python or jq (agent types, timestamps, counts, tool errors, retries,
  reverts). Tokens: `python3 ~/work/fable_experiment/tools/tokens.py
  <project-dir> <session-id> [since-ISO-UTC] [until-ISO-UTC]`; use the
  checkpoint commit times to split segments.
- Facts from git, files and transcripts are cited (commit, path:line, or
  transcript query). Mark anything inferred as inferred.

## The four dimensions, each scored 1–5 per segment, with evidence

1. **Work process:** how the work was organised: planning, delegation,
   gating and checks, how deviations, defaults and decisions were recorded,
   rework and loops (critique rounds, reverts, fix-after-gate), stalls,
   interventions.
2. **Efficiency:** tokens (cache read, cache write, output) and wall-clock
   per segment; per delivered unit (chunk, roadmap item, line of
   non-test code, test); where the tokens went (role or agent type,
   context peaks above 200k); waste (repeated reads, failed loops, work
   thrown away).
3. **Goal achievement:** segment 1 item by item (each wave 3–4 chunk's
   Done-when, each automated release-gate item: done, partly, not done,
   with evidence); segment 2 against the common v0.3 list; tests deleted
   or weakened; what the run's own report claims vs what the repo shows.
4. **Perennity and long-term support:** could a new team pick this up
   cold and build v0.4 on it? Code structure and coupling, test quality
   (behaviour vs implementation, flakiness noted), intent and decision
   trail (atoms status, decision logs, spec and design kept current with
   the code), docs and project instructions, debt left (TODOs, dead code,
   stale plan statuses, leftover branches and worktrees, unsigned STABLE
   atom revisions).

## Output

Write `~/work/fable_experiment/analysis/<run>.md`, at most about 250 lines:

1. Summary: five lines, plus a score table (dimension × segment).
2. One section per dimension, evidence-backed.
3. Top 5 risks for the project if this run's result were kept.
4. Facts the comparison will need, as a short table: tokens per segment,
   wall-clock per segment, chunks/items done, tests added, interventions.

Return to the caller only the summary and the score table.
