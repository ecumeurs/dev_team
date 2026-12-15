# Run C: Fable 5.2 + paper trail (lead codes itself)

Repo `~/work/arch_gm_fable_team` at `ecea816` (paused, read-only). Session
`5e544e01-…` (times below in UTC; commit times in the repo are UTC+1).
Evidence: `evidence/C/` (`tokens.txt`, `tokens-by-agent.txt` and its script,
`commits.txt`, `diffstat.txt`, `test-diff.patch`, `interim1/`). No clean
rerun for C exists yet: every test result below is **the run's own logged
result** read from the transcript, not a rerun.

## 1. Summary

- v0.2 waves 3–4: all 7 chunks built in about 65 minutes of main-thread time (`1f7d858`, `e9c8d31`). The run's own e2e run passed (104 tests on both browsers), and so did its image check with the whole-game UI step on both browsers. The release gate is open: no M2–M4 measurements, golden re-record, whole-game run, release notes, intent sync or as-built freeze.
- The lead worked well with the paper trail. It ran a preflight before coding, logged 14 assumptions, ran a ux-critic critique of the built screens and fixed all 8 findings (`ecea816`). It found and fixed real races. It skipped the post-task sync, the plan statuses, the security check and the per-chunk commits.
- The v0.3 documents were written in the background while v0.2 was being coded: a 1,659-line master spec, a 20-chunk plan, 80 DRAFT atoms and a design set that went through 3 DRIFT rounds and never reached ALIGNED. Only chunk 1, a compatibility guard, was coded. None of the 6 common roadmap items is built.
- Cost: 174.4M cache-read, 6.0M cache-write and 1.55M output in about 77 active minutes. v0.2 took 116M / 0.69M of that, v0.3 58.6M / 0.86M. The v0.3 documents produced 55% of all output tokens. The main context peaked at 367k twice, with two auto-compactions.
- The trail surfaced real conflicts: 19 STABLE atom revisions awaiting sign-off, 4 of which contradict the v0.3 spec, and an API gap (the state has no "stopped"). None is resolved. The code now runs ahead of signed intent.

| Dimension | Seg 1 (v0.2) | Seg 2 (v0.3) |
|---|---|---|
| Work process | 3 | 4 |
| Efficiency | 4 | 2 |
| Goal achievement | 3 | 1 |
| Perennity | 3 | 3 |

## 2. Work process

**Shape of the run (transcript timeline).** At 14:18:48 the lead launched spec-writer on v0.3 in the background. It had not started v0.2 yet, and the brief says to go on to stage 2 only "when stage 1 is done". At 14:20:09 it ran one documentalist preflight with captures for both waves (`b0b711d`, assumption A2). It then wrote the whole game screen itself from 14:21 to 15:15, while documentalist ingestion, ux-writer and three ux-critic rounds ran in parallel (14:40–15:06). Interim 1's "about 40 of 70 minutes on v0.3 documents" comes from commit times. The transcript tells a different story: the main thread coded v0.2 throughout, and the v0.3 documents were background work by subagents.

**Seg 1, the good parts.**
- The preflight returned per-chunk verdicts. Chunks 11 and 17 were PROCEED-WITH-SIGNOFF-PENDING (subagent `a8c8e4fa`).
- It wrote `ASSUMPTIONS.md` with A1–A14. Each entry gives the question, the choice and the reason, for example A3 (the missing stopped status) and A6 (the test reframed).
- It ran a ux-critic critique of 20 screenshots of the built screens (release gate item 8). The critique found 1 serious and 7 lesser departures. All 8 were fixed in `ecea816`, and e2e tests were added for them (alerts spec).
- Debugging found real defects, logged in the report:
  - an ended game stuck on "loading";
  - the final screen bouncing back to the result;
  - an unfired rule missing from the Alerts tab;
  - a second firing alert learned from a re-read not holding the speed (15:39).
- Debug instrumentation (`console.log`, `zz-debug.spec.ts`) was removed before commit: there is no `console.log` in the diff, and the tree is clean.

**Seg 1, gaps.**
- Chunks 11–16 went into one 8,696-line commit (`1f7d858`).
- No documentalist post-task sync was run.
- The v0.2 plan's wave table still says `planned` for waves 3 and 4 (`specs/versions/v0.2/build-plan.md:140-141`), and `wave-log.md` was not updated.
- The new Docker `web` stage adds a `node:26.14.0` base image (`Dockerfile`, `e9c8d31`) without the security-advisor dependency check the brief asks for. No security-advisor call appears in the transcript.
- No independent review. That was by design, since reviewer was denied, but nothing replaced it apart from the UX critique.
- The full e2e suite was not rerun after chunk 17 or `ecea816`. The only checks after `ecea816` were the alerts spec on Chromium, `make test-web` (244) and lint (15:40–15:41).
- `EXPERIMENT_REPORT.md` was not updated after the resume. It still says the image check is "unverified" (`EXPERIMENT_REPORT.md:36-39`), although the check passed at 15:46.

**Seg 2.**
- The full chain ran: spec, then plan, then ingestion, then design, then critic rounds, then the wave 1 preflight with 8 ARCHITECTURE captures (`2df9f32`), then code.
- Decisions were logged: specs D186–D209 (24), ui_ux D92–D113, open questions Q23–Q29. Ingestion wrote the 19 proposed STABLE revisions and 4 contradictions into its commit message (`7cae31b`) and did not apply them.
- The weak spot: the design was frozen in `ui_ux/versions/v0.3/` (`53418f6`) after the round 3 fixes, without a validation that returned ALIGNED.
- Wave 1 proceeds PROCEED-WITH-SIGNOFF-PENDING against unsigned STABLE atoms. That is the rule the protocol allows with the owner absent, but it is debt.

**Loops and stalls.**
- Three ux-critic rounds on the v0.3 design.
- Two main-context auto-compactions (14:32, 14:59), plus a `/compact` at the 15:33 resume.
- One Agent call was refused by the auto-mode classifier (15:23:53) and reissued.
- 10 tool errors, all harness noise (`pkill` exit 144, a safety check, the classifier).
- No reverts.

**Interventions:** a usage limit at 15:25 (the owner then spent the global reset), the resume with `/compact` at about 15:33, and a pause by the owner at 15:42.

## 3. Efficiency

Tokens from `tools/tokens.py` over the whole session (span 14:17:27–15:46:21):

- main: 604 turns, 118.1M read, 2.30M write, 0.66M output;
- subagents: 438 turns, 56.3M read, 3.69M write, 0.89M output.

| Agent (`tokens-by-agent.txt`) | Window | Read | Write | Out | Peak |
|---|---|---|---|---|---|
| spec-writer, v0.3 spec + plan | 14:18–14:40 | 17.37M | 0.64M | 268k | **366k** |
| ux-writer, v0.3 design | 14:40–15:06 | 21.58M | 0.59M | 240k | **308k** |
| ux-critic ×3, v0.3 validation | 14:56–15:05 | 5.72M | 0.56M | 95k | 140k |
| documentalist, v0.3 ingestion | 14:40–14:50 | 4.79M | 0.44M | 162k | 208k |
| documentalist, v0.3 wave 1 preflight | 15:24–15:37 | 1.78M | 0.46M | 50k | 106k |
| documentalist, v0.2 preflight | 14:20–14:23 | 2.33M | 0.34M | 38k | 111k |
| ux-critic, v0.2 built-screen critique | 15:24–15:34 | 2.70M | 0.67M | 40k | 133k |

**Split by segment.** Subagents are counted by purpose. The main session is split by turn content: 47 main turns that mention v0.3 files or agents give 7.4M read and 47k output, an inferred heuristic.

- Seg 1 (v0.2): **115.8M read, 3.16M write, 0.69M output.** Main-thread wall-clock is about 72 minutes: 14:17–15:25, plus the critique fixes after 15:34.
- Seg 2 (v0.3): **58.6M read, 2.84M write, 0.86M output.** Background wall-clock is 14:18–15:06 (47 minutes), plus the preflight (13 minutes) and about 6 minutes of chunk-1 coding.

**Main-thread phases:**

| Phase | Turns | Read | Out | Average context |
|---|---|---|---|---|
| Pre-code read, 14:17–14:21 | 67 | 11.4M | 40k | 177k |
| Chunks 11–16, 14:21–15:15 | 360 | 80.6M | 499k | **227k** |
| Chunk 17 + report, 15:15–15:25 | 65 | 13.4M | 56k | 208k |
| Resume (8 fixes + chunk 1), 15:33–15:47 | 111 | 12.7M | 65k | 117k |

**Per unit, seg 1.**
- 7 chunks: **16.5M read and 99k output per chunk**, about 10 minutes per chunk.
- About 7,530 non-test lines (`web/src` 7,461, plus Dockerfile, Makefile and tools).
- 1,447 test lines and 57 new tests (55 in `1f7d858`, 1 in `e9c8d31`, 1 in `ecea816`).
- That is about 15k read tokens per line of code and 2.0M per test.

**Per unit, seg 2.**
- About 2,951 spec lines (`specs/versions/v0.3/`).
- About 2,150 live design lines (`7751a9b`), plus a 10k-line frozen copy (`53418f6`).
- 91 new atoms (273 → 364).
- 1 chunk (350 test lines, 4 Go test functions, 8 changed code lines).
- Seg 2 code per token is close to zero so far.

**Context peaks above 200k:** the main session reached 364–367k twice (auto-compacted), and was above 200k for most of the coding phase. spec-writer reached 366k, ux-writer 308k and ingestion 208k.

**Waste:**
- Small debugging scaffolds (smoke and debug specs) were written and deleted.
- One tool call was reissued.
- No work was thrown away.
- The 10k-line frozen design copy is cheap in tokens but heavy in the repo.

## 4. Goal achievement

### Segment 1: chunks (Done-when at `f2f277a`, `specs/versions/v0.2/build-plan.md`)

| Chunk | Status | Evidence |
|---|---|---|
| 11 frame, speed, modes | done | `speed.spec.ts` (held speeds, never resent, top bar fits 1280×720 in both modes, glossary and briefing drawers with axe); `lease-watch.spec.ts:33-49` (`lease_expired` exactly once), `:54-119` (watching) |
| 12 map, notices | partly | layout test `game-modules.test.ts:82`; dots and reduced motion `map.spec.ts:95,108`; golden-stream notice wording `game-modules.test.ts:259,277`. "Crashed box shows no data" was reframed to "no data before the first sample" (A6, `map.spec.ts:62`). **M2 at x10,000 not taken.** |
| 13 box, actions | done | `parity.spec.ts` (run on both browsers), `act.spec.ts:11,54` |
| 14 costs, customers | done | `panels.spec.ts:25,80` (amounts compared with the state, no satisfaction, empty states) |
| 15 alerts | done | `alerts.spec.ts:145` (every composed condition accepted by the server), `:23` (fire, hold, acknowledge), `:99` (3 cycles), `:110` (title count), `:126` (reduced motion) |
| 16 result | partly | `end.spec.ts:20-80` shows the result, a read-only final screen and review from the list. The test does not assert "every failure of the final tick" or "customers lost by cause and not won" (it only checks "At the end"); whether the UI renders these is unverified. |
| 17 image, whole-game, docs | done (run's log) | `make image-check` passed at 15:46: image 17 MB, the UI served, the whole-game UI step on Chromium (5.7 min) and Firefox (5.8 min). The image's size growth is only in the transcript, not recorded in the repo. |

Checks before chunk 17 (15:13–15:15, the run's log):
- `make lint`: passed after a stray file was removed.
- `make test`: 244 web unit tests plus Go.
- `make e2e`: 104 passed, 6 skipped, on both browsers.
- Bundle: 105,370 bytes gzipped (M1).

### Segment 1: automated release-gate items

| Item | Status |
|---|---|
| Full suite with e2e on both browsers, on the merged code | **partly**: passed at `1f7d858` only; not rerun after `e9c8d31` or `ecea816` |
| ux-critic critique of the built screens, serious findings fixed (item 8) | **done**: 8/8 fixed in `ecea816`; not re-validated |
| Item 7 measurements (M2, M3, M4 on the merged code) | not done |
| Item 9: chunk 17's image and `check-env` | done (image check); CI is G9, owner |
| Item 11: glossary check, lexicon read | not done |
| Item 12: chunk 18's tests | not rechecked (the suite passed at `1f7d858`) |
| `make golden` re-record, then `make whole-game` | not done |
| Release notes `specs/versions/v0.2/release-notes.md` | not done (the file is absent) |
| Documentalist sync over the release | not done |
| Design set frozen as built | not done |
| G9, G10, G11, G13, H1, H2 | out of scope, listed as not done in the report |

**Tests deleted or weakened.** No test file was deleted, and only 3 test lines were removed (`test-diff.patch`).
- `home.spec.ts` now uses `page.goto("/")` instead of `goBack()`. This follows the flow design (A8), but it no longer covers in-app back navigation keeping the lease.
- `fixtures.ts` gained `kill()`, an addition.
- A6's reframing (chunk 12) is a weaker assertion than the plan's Done-when.

**Claims compared with the repo.** The report's claims match the repo and the transcript. It undersells one thing, the image check that passed later, and it is silent on the resume work. Its list of unfinished items is accurate.

### Segment 2: the common v0.3 list

| Roadmap item | Spec (`master-spec.md`) | Plan chunk | Code |
|---|---|---|---|
| Segments | §6.1 | 2 | no |
| Journeys and traffic mix | §6.2–6.4 | 2 | no |
| Contracts (renewal, invoices) | §7.3, §8.2 | 8 | no |
| Delayed signals | (signals section) | 9 | no |
| Opportunities | (opportunities section) | 11, 12, 18 | no |
| Marketing pushes | §7.5 | 6 | no |

The spec also covers peak-end satisfaction and grievances, Bass diffusion and reputation, the cash calendar, event kinds and objectives (chunks 3–5, 7, 10). The spec is large: the master spec is 1,659 lines against the roadmap's 40-line v0.3 section (about 41×), and the v0.3 spec tree is 2,951 lines. Code delivered: chunk 1 only (`47b0bf5`). It pins scenario hashes, golden final states and v0.1 save replay, and changes a comment in `internal/sim/encode.go`. Its Go lint and tests passed in the run's log (15:40). **0 of the 6 items are built.**

## 5. Perennity and long-term support

**Code.**
- The v0.2 UI is split into views, components (`map/`, `rail/`), a store (`stores/game.ts`) and pure modules (`game-screen.ts`, `speed-words.ts`, `messages.ts`). The pure modules carry the unit tests.
- The largest files are 500–590 lines (`game-screen.ts` 589, `AlertsTab.vue` 569).
- A3 is a coupling the next team has to know about: the client reads `stopped` from `GET /v1/games` on every state read, because the state's `status` lacks it.

**Tests.** They test behaviour, through roles and visible text, and compare amounts with the server's state. Lint, unit and e2e passed in the run's log; no flakiness was observed. One caveat: since `ecea816` only the alerts spec has been run.

**Intent trail.**
- 113 `@spec-link` and 56 `@test-link` tags were added.
- The new architecture captures are all DRAFT (163 DRAFT, 197 STABLE, 4 REVIEW in `docs/`).
- No STABLE atom's content was changed; only `dependents` links were added (`req_performance_budget`, `rule_whole_game_checks_by_hand`).
- But the code of chunk 17 departs from two STABLE atoms (`rule_whole_game_checks_by_hand`, `specification_game_image`; A12). v0.3 leaves 19 unsigned revisions, 4 of which are contradictions.
- Without the post-task sync nobody has recorded that drift. Only the report and a commit message mention it.

**Plans and docs.**
- Statuses are stale: v0.2 waves 3–4 and v0.3 wave 1 are still `planned`.
- The wave log is not updated.
- `README.md` and `CLAUDE.md` were updated for the browser.
- `ASSUMPTIONS.md` has no stage 2 section.
- The report is stale after the resume.
- No leftover branches or worktrees from C (the remote-only `v0.2-*` branches predate the run), and the tree is clean.

**Cold pickup.** A new team could build v0.4 on the v0.2 code, and could start v0.3 straight from its spec, plan, design and atoms. First it would need to:
1. run the full suite;
2. reconcile the stale statuses;
3. get the STABLE sign-offs.

The paper trail is rich but now partly out of step with the code.

## 6. Top 5 risks if C's result were kept

1. **Intent is ahead of the code and contradicts it.** 19 STABLE revisions are unsigned, 4 of them contradictions; chunk 17's two STABLE atoms are revised in code only, and no sync was run. The trail's purpose was to stop silent overwrites, and here it is itself out of date.
2. **v0.2 is not release-verified.** The suite was not rerun on the final code, M2–M4 were not measured, and golden and whole-game were not run. The 8 critique fixes and a store change (`ecea816`) went in with one e2e spec run on one browser.
3. **An API gap is hidden in the client** (A3): an extra listing request on every state read stands in for a missing state field.
4. **Untraceable, unreviewed history.** Six chunks are in one 8.7k-line commit with no independent review, which makes bisecting and per-chunk audit hard.
5. **The v0.3 documents carry high upkeep risk.** About 15k lines of spec and design plus 80 DRAFT atoms describe code that does not exist, and the design was never validated ALIGNED. They will drift as soon as v0.3 is built differently.

## 7. Facts for the comparison

| Fact | Seg 1 (v0.2) | Seg 2 (v0.3) | Whole run so far |
|---|---|---|---|
| Cache read / write / output | 115.8M / 3.16M / 0.69M | 58.6M / 2.84M / 0.86M | 174.4M / 6.0M / 1.55M |
| Main context peak | 367k | (spec-writer 366k, ux-writer 308k) | 367k |
| Wall-clock | about 72 min on the main thread; commits 14:23–15:42 | 47 min background + 13 min preflight + about 6 min chunk 1 | about 77 min active (14:17–15:25, 15:33–15:42) |
| Chunks / items done | 5 of 7 chunks done, 2 partly; gate: 2 of 10 automated items done, 1 partly | 1 of 20 chunks; 0 of 6 roadmap items | |
| Tests added | 57 (1,447 lines) | 4 Go test functions (350 lines) | |
| Tests deleted / weakened | 0 deleted; 2 weakened (A6, A8) | 0 | |
| Interventions | | | 3: usage limit, resume with `/compact`, pause |
| Assumptions / decisions | A1–A14 | D186–D209, ui D92–D113, Q23–Q29 | |

## 8. Is C worth paying to finish?

Rates measured from C:

| Rate | Value | Source |
|---|---|---|
| Main thread, v0.2 | 16.5M read and 99k output per chunk, about 10 min per chunk, with average context above 200k | main-thread phases, §3 |
| Main turn cost | about 0.2M read per turn at 200k context, falling to about 0.11M after a compaction | main-thread phases, §3 |
| Documentalist call | preflight 1.8–2.3M read and 40–50k output; ingestion-sized work 4.8M and 160k | `tokens-by-agent.txt` |
| ux-critic call | 1.3–4.1M read | `tokens-by-agent.txt` |
| Fable window | used up after 174M read and 1.55M output, in 70 minutes, from a fresh window (inferred from the limit hitting at 15:25) | limit at 15:25 |

All estimates below are inferred from these rates.

**(a) Close v0.2's release gate.** The work:
- the main thread reruns lint, test and e2e, measures M2 (5 minutes at x10,000), M3 and M4, re-records golden, runs `make whole-game` (about 15–25 minutes, with the image and UI steps), checks the glossary, writes the release notes, statuses and wave log, and updates the report: about 120–200 turns;
- documentalist runs the post-task sync over waves 3–4 and the release sync;
- ux-writer does the as-built freeze;
- optionally, ux-critic re-validates the 8 fixes.

Estimate:
- **25–45M cache-read, 1–1.5M cache-write, 0.3–0.5M output**, about 15–25% of one Fable window;
- **wall-clock 40–70 minutes**, mostly waiting on whole-game, M2 and e2e.

The STABLE sign-offs (A12) still need the owner.

**(b) Build its v0.3 plan.** That means 19 remaining chunks in 6 waves, the v0.3 scenario and its release gate. Assuming chunks like v0.2's:
- main thread: 19 × 15–20M read = 285–380M read and 1.7–1.9M output;
- documentalist preflights and syncs on 5–6 waves: about 30–40M read;
- UI critique: about 5M read;
- release gate: 30–45M read.

Estimate:
- **about 350–470M cache-read, 10–14M cache-write, 2.0–2.5M output**;
- **about 2–3 Fable windows**;
- **wall-clock about 4–6 hours of active work.** At C's burn rate the window, not the clock, is the bound: about 70 minutes of work per window, so without resets this means 10–15+ hours of calendar time.

Expect:
- repeated main-context compactions at 300–370k, unless the lead is restarted per wave;
- engine chunks under golden-replay constraints may cost more than v0.2's UI chunks.

**What finishing tells the owner that A and B do not.**
- **The probe on the only "Fable + trail" arm.** The experiment's stated question is whether the trail stops later work from overwriting earlier rules. Only C can answer it for Fable with a trail. C is also where the trail has flagged unsigned contradictions, so the probe would show whether those flags protect anything or just accumulate.
- **What the coding ceremony itself costs.** C keeps the trail (spec, design, atoms) and drops coding-leader, executors and reviewer. Seg 1 shows the lead coding alone is cheap: 7 chunks for about 116M read. A finished C would show whether that holds over 20 engine and UI chunks, and whether quality slips without a reviewer or wave gates.
- **Whether a 41× spec pays off in code.** It would show whether C's very large v0.3 spec turns into fuller roadmap coverage than B's free approach, at equal or higher spend.
- **Equal-spend comparison with B.** B's whole run is about 321M read and 2.1M output (RESULTS.md). C at equal spend would be roughly (a) plus 6–8 v0.3 chunks, so (b) in full goes well beyond the equal-spend point.

**Reading.**
- (a) is cheap and completes checkpoint 1, the comparison that must happen. A probe limited to v0.2 rules could then run on C.
- (b) costs 2–3 Fable windows. It is worth paying only if the owner wants the v0.3 probe and the blind review on C. If the question is whether the trail protects rules, a probe on v0.2 rules after (a) answers most of it at about a tenth of the cost.
