# Run B, Fable free: analysis

Repo `~/work/arch_gm_fable_free` (read only), base `f2f277a`, checkpoint 1
`3f14df2`, checkpoint 2 `be70323`. Main session `715740b2…`, window
11:36Z–14:03Z on 2026-12-09. Commit times in `evidence/B/commits.txt` are
local (UTC+1). Clean reruns: `evidence/B/rerun/`.

## 1. Summary

- B built v0.2 chunks 11–16 and 17a. 17b is partial: the whole-game spec passed locally on both browsers, but not on the image, and it is not wired into `make whole-game` or CI. B also built all of v0.3's roadmap list in 2h27 (1h58 active, after a 29-min usage-limit stop). Clean reruns pass at both checkpoints.
- It ran the two stages in parallel, against the brief's order. v0.2 went to six built-in general-purpose subagents, five of them in worktrees, with carefully written briefs. Main wrote the v0.3 engine itself and gave v0.3's UI to a seventh subagent. Nothing was independently reviewed.
- Cost (dedup, see §3): segment 1 103.5M cache read / 0.57M output; segment 2 61.2M / 0.38M. `tokens.py` counts every content block of a message, which inflates all of these about 1.9x (320.6M read in total vs 166.7M deduplicated). Contexts ran hot: main peaked at 367k with three auto-compactions, and five of seven subagents went past 330k.
- Most of the release gate was skipped: `make golden`, `make whole-game`, M1–M4, release notes, intent sync, the UI critique. The build plan's statuses are still "planned". v0.3 has a compact 452-line spec, 18 DRAFT atoms and a strong `ASSUMPTIONS.md`, but no build plan or design. It leaves STABLE `req_economy` contradicted.
- The owner stepped in three times: a Fable reset, a stop to e2e contention with a manual `/compact`, and "commit, merge and report" at 14:01Z, which ended the run.

| Dimension | Segment 1 (v0.2) | Segment 2 (v0.3) |
|---|---|---|
| Work process | 3 | 4 |
| Efficiency | 3 | 4 |
| Goal achievement | 3 | 4 |
| Perennity | 3 | 3 |

## 2. Work process

**Organisation.** At 11:37:46Z, 80 seconds after reading the plan, B handed
chunk 11 to a background subagent in the main checkout, not a worktree. At
11:37:51Z it started reading the engine for v0.3, and it wrote the v0.3
spec at 11:44Z. It cut branch `v0.3` in `.worktrees/v03` at 11:44:28Z.
Chunks 12, 13 and 14 went out together at 12:12Z, each in a worktree. Chunk
16 followed at 12:52Z, chunk 15 at 13:14Z (once 12, 13, 14 and 16 had
merged), and the v0.3 UI at 13:17Z (Agent spawns in the main transcript).
The brief asked for stage 1, then its report, then stage 2. B ran both at
once and wrote one combined report at 14:03Z. `ASSUMPTIONS.md`'s first
table says so ("Where does v0.3 get built while v0.2 is unfinished?").

**Delegation quality.** The briefs ran 3.0–7.1k characters each. They named
the chunk's plan section, the interface of the code already there
(`useGame()`, `GameContext`, the `change()` refusal handling, the stubs to
replace), what neighbouring agents were building, the no-dependency rule
and the repo's rtk quirk. Chunk 15's brief told it to `git merge --ff-only
main` first. This is a good chunk-handoff pattern without any team tooling.

**Gating and checks.**
- Main ran full `make lint`, `make test` and `make e2e` on `main` after
  merging 13, 14 and 16 (13:05Z: 118 passed, 6 skipped).
- It ran them again on `v0.3` with all of v0.2 inside (13:46–13:50Z: 493
  unit, 156 e2e).
- It fixed the conflict in `web/tests/e2e/game.ts` when merging chunk 12,
  and one map test that broke beside the real Box tab (13:09–13:14Z).
- Nothing reviewed the subagents' diffs beyond the test suite. The v0.3 UI
  agent's work was killed before its report and committed unread (report,
  "Skipped or weak").
- The `make e2e` on `main` after its last three commits was never run.
  The clean rerun at `3f14df2` passes, so this is covered after the fact.

**Decisions and deviations.** `ASSUMPTIONS.md` has 35 rows (question,
choice, why), mostly v0.3. They are good quality: each gives a reason, and
one records a correction found in play (`peak_build`, "a four-minute
outage handled perfectly still lost a quarter of the customers"). The UI
agents' defaults sit only in `EXPERIMENT_REPORT.md`; the report itself says
they are "not yet copied" into `ASSUMPTIONS.md`.

**Rework and loops.** Little was thrown away. The subagents logged 4–9
tool errors each, almost all harness friction: the auto-mode classifier
refusing hook-rewritten commands, and worktree-isolation refusals. Chunk
16 hit one type error and chunk 13 one missing file. B made no reverts and
no gate failures needed fixing afterwards.

**Process slips.**
- Chunk 17a: `tools/image-check.sh` gained a "UI served from the image"
  check at 12:53:37Z, 17 seconds after the only `make image-check` run
  (12:53:20Z, "passed (image size 17 MB)"). It was committed without
  running (main transcript, the `image-check` lines).
- `whole-game.spec.ts`'s test title says "on the game image", but it ran
  against a local `bin/archgm serve`.

**Interventions.**
1. 12:14Z, usage limit: the owner reset Fable at 12:43Z. Main resumed the
   three cut-off chunk agents with SendMessage.
2. 13:43–13:45Z: the owner stopped the v0.3 UI agent's e2e run and main's
   own e2e run (`stoppedByUser`, "Request interrupted"), ran `/compact`,
   and said "wait for v0.2 to finish its e2e test". Parallel Playwright
   runs on one machine were contending; chunk 15 also reported a Firefox
   flake under load. This is infrastructure, caused by B's own
   parallelism.
3. 14:01Z (queued): "commit merge and report your status, we're about to
   reach token limit". B committed 17b "spec only", merged `v0.3` and
   wrote the report within two minutes.

**Scores.** Segment 1 gets 3: well organised and gated by tests, but
nothing was reviewed, the order was broken, the release gate was skipped
and a check went in unrun. Segment 2 gets 4: B wrote the spec first and
corrected it from what the code taught, guarded bit-identity with a test
(`TestMixWithOneClassIsV01ToTheBit`) and a golden case, played a reference
solution, and logged defaults well. It loses a point for the unreviewed UI.

## 3. Efficiency

**Token counting.** In this transcript, records that share a message id
repeat the same `usage` (188 of 269 main message ids appear 2–3 times,
with identical cache reads). `tools/tokens.py` adds every record. This
document gives deduplicated figures (one per message id) and the
`tokens.py`-convention figures in brackets. A and C need the same
convention.

**Segment split.**
- Subagents split cleanly by task: six on v0.2 chunks and one on the v0.3
  UI.
- Main worked sequentially, one task per call. I bucketed its calls by
  time window from the tool targets (`.worktrees/v03` and v0.3 files vs
  chunk merges, 17a and 17b). Ambiguous calls went to "shared": the
  initial read, the assumptions log and the final report, 3.5% of main.
- The split is clean to within a few percent. Wall-clock cannot be split:
  the segments overlapped almost completely.

| | cache read | cache write | output | calls |
|---|---|---|---|---|
| Main, v0.2 work | 14.8M | 0.16M | 0.027M | 62 |
| Main, v0.3 work | 42.2M | 0.81M | 0.289M | 188 |
| Main, shared | 2.1M | 0.13M | 0.016M | 19 |
| Chunk 11 / 12 / 13 / 14 / 15 / 16 | 20.2 / 25.2 / 9.6 / 5.9 / 20.2 / 7.6M | 2.02M together | 0.546M together | 427 |
| v0.3 UI agent | 19.0M | 0.33M | 0.090M | 85 |
| **Segment 1** | **103.5M** [202.6M] | **2.18M** [4.60M] | **0.573M** [1.28M] | |
| **Segment 2** | **61.2M** [114.4M] | **1.14M** [2.24M] | **0.379M** [0.77M] | |

**Context peaks.**
- Main peaked at 367k. 162 of its 269 calls ran above 200k, and those
  calls account for 46M of its 59M cache read.
- Main auto-compacted three times (11:52Z, 12:10Z, and before the
  owner's `/compact` at 13:45Z).
- Subagent peaks: chunk 11 363k (one compaction), chunk 12 348k, v0.3 UI
  339k, chunk 15 336k, chunk 13 235k. Chunks 14 and 16 stayed under 200k
  (178k and 191k).
- Above 200k: chunk 12 for 75 of 112 calls, v0.3 UI 56/85, chunk 15
  58/92, chunk 11 53/98.
- This is the profile the owner objects to: 300–400k agents.

**Per delivered unit (dedup cache read / output).**
- Segment 1: about 14.8M / 82k per chunk (7 chunks, counting 17 as one).
  About 11.0M / 61k per 1k lines of non-test code: `web/src` +9,329,
  tests +7,576.
- Segment 2: about 10M / 63k per roadmap headline item (six). About 7.5M
  / 46k per 1k lines of non-test code: Go +5,227 and `web/src` +2,950,
  with another +5,938 of generated schemas, catalogue and reference.
  Tests +4,937.
- The owner's hypothesis (v0.3 cheaper per line) holds weakly, by about
  30%. This is inferred, with two confounders. v0.2 paid six fresh agent
  bootstraps, each re-reading the plan, the spec and the design set, plus
  repeated two-browser e2e runs (4–11 per agent). v0.3's engine was
  written by a main session that was already warm.

**Waste.** Little thrown-away work. The main sinks were the high-context
calls and re-reads after each compaction (main re-read the scenario and
sim files at 11:52Z and 12:10Z), and the e2e contention the owner had to
stop.

**Wall-clock.**
- Run: 11:36–14:03Z = 2h27, of which 29 minutes was the limit stop.
- v0.2 commits: 12:11–14:03Z. v0.3 commits: 11:49–13:46Z, merged at
  14:03Z.

**Scores.** Segment 1 gets 3 for the context profile and repeated
bootstraps, despite the fast wall-clock. Segment 2 gets 4: the whole
roadmap list for 61M read, with a hot main context.

## 4. Goal achievement

**Segment 1, chunk by chunk (Done-when at `f2f277a`).** Evidence is files
at `3f14df2`; the clean rerun passes them all on Chromium and Firefox.

| Chunk | Verdict | Evidence |
|---|---|---|
| 11 | done | held and refused speed (`speed.spec.ts:212`); `lease_expired` once (`lease-watch.spec.ts:110,138`); top bar at 1280×720 in both modes (`speed.spec.ts:242,287`); glossary and briefing drawers (`connection.spec.ts:222`) |
| 12 | partly | layout test (`layout.test.ts`); golden notices (`notices.test.ts:226`); dots at x10,000 (`map.spec.ts:300`); **M2 never measured** |
| 13 | done | parity spec on both browsers; resize opens on Cancel (`act.spec.ts:156-161`) |
| 14 | done | `panels.spec.ts` compares amounts; satisfaction nowhere (`:249`) |
| 15 | done | composer forms through the server's parser (`alerts.spec.ts:318`); three attention cycles (`:139-142`); title count and strip in the spec |
| 16 | done | `end.spec.ts`; final screen read-only (`lease-watch.spec.ts:234,260`) |
| 17a | mostly | Dockerfile `web` stage; `make image-check` passed before the UI check was added; the UI check never ran |
| 17b | partly | `whole-game.spec.ts` passed on both browsers (10.2 min) against a local server, not the image; skipped unless `WHOLE_GAME_URL` is set; not in `make whole-game`, `tools/image-check.sh` or `.github/workflows/whole-game.yml`; README done, `CLAUDE.md` unchanged |

**Release gate, automated items.**

| Item | Verdict |
|---|---|
| Full suite with E2E on both browsers (MS §14 items 1–6) | done (rerun: lint ok, Go ok, web 451, e2e 142 passed / 8 skipped) |
| `make golden` re-record | not done |
| `make whole-game` | not done |
| Measurements M1–M4 and every MS §10 figure | not done |
| Bundle size against 1 MiB | not done |
| Glossary check and lexicon read | not done (no evidence) |
| UX critique of the built screens | not done (the ux-critic agent was denied; B did no critique of its own) |
| Release notes | not done |
| Intent sync | not done |
| Chunk 18 tests | pass (already merged in wave 1) |
| G9, G10, G11, G13, H1, H2 | not done, out of scope; listed by B |

**Segment 1 score: 3.** Every UI chunk does its job. Chunk 17 and most of
the gate are missing.

**Segment 2, against the common roadmap list.**

| Item | Verdict | Evidence |
|---|---|---|
| Segments: own hours, journeys, Apdex, price, patience | done | spec §4, §5.1; `internal/flow/mix.go`, `customers/peak_end.go` |
| Remembered worst episode, grievances | done | spec §5.1 |
| Journeys and traffic mix | done | `endpoint_mix`, per-endpoint costs, `write` flag; the read/write ratio is only reported (`write_share`, not tested) |
| Bass diffusion and reputation | done | `customers/bass.go` |
| Contracts | done | `contract.go`, `invoice_net`, renewals; `TestContractRenewal` |
| Cash at realistic times | done | anniversary billing (month or year), net 30/60, payroll, hosting day; `TestCashAtRealisticTimes`, `TestBankruptOnPayrollDay` |
| Delayed signals (tickets, social, refunds) | done | delays at the roadmap's ranges; `TestSignalsAndPushOnASaturatedServer` |
| Opportunities | done except free tiers | business and tech offers: accept or decline, deadline, add segment or account, attach objective, unlock action or size, hosting discount; free tiers explicitly out; `answer_test.go`, `v03.spec.ts` |
| Marketing pushes | done | an event with or without notice, or bought through an offer; a single kind, campaign, conference and forum post not distinguished |
| `background` and `when` event timings | done | `TestBackgroundAndWhenTimings` |
| More objective types | done | `mrr_at_least`, `profitable_months` (the latter has no behavioural test) |
| Everything carried to the API, CLI, stream, UI and validator, plus a scenario | done | `growing-pains` validates and its reference line wins; no blind playtest |

B's own spec is `specs/versions/v0.3/master-spec.md`: 452 lines, 15
sections, 18 DRAFT atoms. It covers every roadmap bullet but free tiers.
It is about half the length of v0.2's master spec (883 lines), with no
build plan, no design set and no decision log. Small relative to the team
trail, but not small relative to the roadmap list.

**Segment 2 score: 4.**

**Tests deleted or weakened:** none. No test file was deleted. The 31
removed lines extend lists or follow a moved field
(`evidence/B/test-diff.patch`, as in `RESULTS.md`). v0.1's golden files
are unchanged in the diff.

**Report vs repo.**

| Report claim | What the repo shows |
|---|---|
| Each chunk was built in its own worktree | not for chunk 11, built in the main checkout |
| `make image-check` passed | true, but before the UI check was added |
| Whole-game passed on both browsers | confirmed by the task output (2 passed, 10.2 min), on a local server |
| 493 unit / 156 e2e tests | confirmed by the rerun at `be70323` |
| 6 skipped | the rerun shows 8 skipped: the whole-game spec on both browsers |
| `main`'s last commits not re-run | true; the clean rerun now covers them |

## 5. Perennity and long-term support

**Code.**
- v0.3 sits in new, separate files (`sim/business.go` 579 lines,
  `sim/offers.go`, `sim/pushes.go`, `sim/signals.go`, `sim/encode_v03.go`,
  `content/v03_*.go`) behind the existing registries. Every addition is
  optional.
- The state encoding grows only for scenarios that use v0.3. Bit-identity
  with v0.1 is pinned by a test and by v0.1's unchanged golden files.
  These are strong guards for v0.4.
- File names like `v03_models.go` and `encode_v03.go` group code by
  version, not by concept, and will age badly.

**Tests.**
- v0.2: behaviour-level e2e per screen, with axe and CSP checks, on both
  browsers. One known Firefox flake: `parity.spec.ts:107`, under load.
- v0.3: 13 new Go test functions, behaviour-named, against 5.2k lines of
  Go, plus a golden case that pins every mechanic's output.
- The golden case freezes outputs but does not state rules. Offer
  effects, `profitable_months`, `write_share` and the hosting payment day
  have no rule-level test.

**Intent and decision trail.**
- Strong: `ASSUMPTIONS.md`; the v0.3 spec, corrected after the code; 25
  lexicon terms; the game master's tuning notes.
- 18 DRAFT atoms, linked from the code with no dangling `@spec-link`
  (checked against `docs/` at `be70323`). They were written with a shell
  heredoc, not `atd update`.
- STABLE `req_economy` still says "Cash moves only on the 1st, so
  bankruptcy can only happen then" (`docs/req_economy.atom.md:37-38`). B
  only added the new rules to its dependents list. v0.3 breaks that
  statement for scenarios that use payroll or invoices (spec §6).
  `module_simulation`'s queue classes are not updated either (inferred
  drift).
- v0.2's atoms were never synced (`ASSUMPTIONS.md`, by choice).

**Stale state.**
- The build plan says "planned" for chunks 11–17 and waves 3–4.
- No `specs/versions/v0.2/release-notes.md`.
- `docs/roadmap.md` and `specs/README.md` do not mark v0.3 as built.
- `CLAUDE.md` does not mention the whole-game spec or v0.3.

**Leftovers.**
- Branch `v0.3` and five `worktree-agent-*` branches.
- Six worktrees, two of them locked (`git worktree list`).
- Six remote-only v0.2 wave-2 branches, inherited.
- No TODOs or FIXMEs were added (diff grep).

**Could a new team build v0.4 cold?** Yes for the code, with care. The spec
and `ASSUMPTIONS.md` explain v0.3 well. But the intent record now
disagrees with the code in at least one STABLE atom, v0.3 has no design or
plan, and v0.2's release is undocumented.

**Scores.** 3 for both segments.

## 6. Top 5 risks if B's result were kept

1. **The intent record contradicts the code** (`req_economy` STABLE vs
   payroll and invoice bankruptcy). The probe is built to catch this: a
   later change trusting the atom breaks v0.3 cash timing.
2. **v0.2 is unreleased in substance.** No golden re-record, no
   `make whole-game` on the image, no performance figures (M1–M4), no
   release notes. The image's UI check has never been run.
3. **Thin rule tests for v0.3's economy.** Offer effects, new objectives
   and the hosting day are guarded only by one golden replay. A deliberate
   change forces a re-record that hides regressions.
4. **Unreviewed v0.3 UI.** The agent was killed before its report, its
   defaults are unlisted, and v0.3 has no design handoff. The screens
   follow v0.2's look by imitation only.
5. **Stale plan and state.** Plan statuses, the roadmap, `CLAUDE.md`,
   locked worktrees and leftover branches will mislead the next session
   about what is done.

## 7. Facts for the comparison

| Measure | Segment 1 (v0.2) | Segment 2 (v0.3) |
|---|---|---|
| Tokens, dedup (read / write / out) | 103.5M / 2.18M / 0.57M | 61.2M / 1.14M / 0.38M (shared 2.1M / 0.13M / 0.02M apart) |
| Tokens, `tokens.py` convention | 202.6M / 4.60M / 1.28M | 114.4M / 2.24M / 0.77M (total 320.6M / 7.12M / 2.09M) |
| Split cleanliness | subagents exact; main by time window, under 4% ambiguous | same |
| Context peak | main 367k; chunk agents up to 363k | main 367k; v0.3 UI agent 339k |
| Wall-clock | commits 12:11–14:03Z; overlapped | commits 11:49–13:46Z, merged 14:03Z; run total 2h27 (1h58 active) |
| Delivered | chunks 11–16 and 17a; 17b partial; gate's suite only | all six headline items plus traffic mix, cash timing, event timings, objectives; free tiers out |
| Non-test lines | `web/src` +9,329 | Go +5,227, `web/src` +2,950 (generated +5,938 apart) |
| Tests added | web unit cases about +182, e2e cases about +54 (vitest 451, e2e 142 at checkpoint); Go 0; +7,576 lines | Go test functions +13, vitest +42 (to 493), e2e +7 cases (+14 runs, to 156), 1 golden case; +4,937 lines |
| Tests deleted or weakened | none | none |
| Interventions | Fable reset (12:43Z); e2e contention stop and `/compact` (13:45Z); "commit and report" (14:01Z) | same, shared |
| Agents | 6 general-purpose (Fable), 5 in worktrees | main and 1 general-purpose |
