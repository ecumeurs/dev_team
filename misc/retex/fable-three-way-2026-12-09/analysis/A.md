# Run A: natural team (Opus 5.5, dev_team agents, wave by wave)

Analysed 2026-12-10 ~09:00 local from the snapshot `snapshots/20261210-0859/`, the live
repo `~/work/arch_gm` (read-only: `git show/log/diff/grep` only) and the main session
`eec4e9f0` with its 153 subagent transcripts. No build or test was run: every test result
below is **the run's own logged result** (wave logs); A has no clean rerun yet.
**Segment 2 is unfinished**: judged as of `v0.3-w6` = 4b0542d (07:54 local), with chunk 23
(three scenarios and their playtests) still running, and the wave 6 gate, sync and merge, the
v0.3 release gate and the stage 2 report not done.

## 1. Summary

- S1 (v0.2 waves 3–4 + release gate): every chunk Done-when and every automated gate item is logged as met with figures, and the gates found real defects and fixed them. It took 4h27, 548M cache-read and 3.3M output tokens.
- S2 (v0.3): the spec covers the whole roadmap section (1,541-line master spec, 1,338-line plan, 22 chunks in 6 waves). All six common items (segments, journeys, contracts, delayed signals, offers, pushes) and the UI are built and merged through wave 5. Wave 6 and the release gate are open.
- The process is rigorous and well recorded: preflights, captures, wave gates, syncs, plus 71 delegated spec calls (D186–D256) and ux calls (D92–D143). There were no owner interventions. Two usage-limit pauses resumed on their own.
- Cost is very high: about 1.9B cache-read and 10.8M output over 13.5 h. Coding-leaders take 55–68% of the subagent cache reads. The 365k peak did not recur in a coding-leader (S2 max 304k), but 17 of 25 S2 coding-leaders went over 200k. The spec-writer and the main driver each reached 367k.
- Main long-term risk: the intent record now lags the code under "for the owner" labels. 65 STABLE atoms were revised unsigned, about 40 STABLE BUSINESS revisions were proposed but not applied, 139 atoms are DRAFT, and the README status is two versions stale.

| Dimension | S1 (v0.2) | S2 (v0.3, partial) |
|---|---|---|
| Work process | 4 | 4 |
| Efficiency | 2 | 2 |
| Goal achievement | 5 | 4 |
| Perennity | 4 | 3 |

## 2. Work process

**S1 (4).** The driver followed `wave-execution` to the letter. For each wave it ran a
documentalist preflight (c2e6d09, 7bd5e14), had spec-writer correct the plan (v12–v17), ran a
ux-writer design pass with ux-critic validation, dispatched chunks at κ=2, then ran the wave
gate (coding-executor), the wave sync (documentalist) and the delegated-calls log
(spec-writer), and merged into `main` (D186). Evidence: `specs/versions/v0.2/wave-log.md`
@cce07bd lines 615–1120, and the subagent list (`.meta.json` agentType + timestamps).
- **Deviations went back, as designed.** Chunk 11's store reads went to the sync and the
  atom was revised (D188/D190). The clock overflow went to ux-writer (ux D94–D95). The rail-tab
  liveness drift was fixed in code (b9bb86e) rather than recorded.
- **The gates caught real defects:** 7 E2E failures in wave 3 (stale tests and a
  focus-rule design conflict, ux D99), a figcaption error, two lost-Acknowledge paths, a
  `whole-game.sh` parse error found by the sync's read (c412202), and an image build that had
  been broken since wave 1. The release-gate critique found one critical defect (map under the
  rail in Projection) and one serious one ("Wrong address" unreachable); both were fixed.
- **Loops:** 25 ux-critic calls in S1. Seven of them are round 2+ re-validations, and ux D101
  took 5 rounds (17:15–19:23Z, subagent list). They are cheap (0.2–0.9M each) but they
  serialise the wave.
- **Reviewer:** called once, on the D194 guard change (20:33Z). It is never called in chunk
  mode, by design (`dev_team/claude-agents/coding-leader.md:334`, "Review. None by default;
  the wave gate is the integration check"). The gate plays that role, and it did catch
  defects.
- **Record hygiene flaw:** the wave log's cost figures come from `agent-stats`, which
  pulled in other sessions on the machine. They name C's `5e544e01` and B's `715740b2` and a
  "v0.3 master spec" agent A never started (wave-log.md:796–855). A noticed this and marked
  the figures as an upper bound, but they remain wrong in the repo.

**S2 (4).**
- **Preparation is full and gated:**
  - spec-writer drafted, then wrote the personas and the master spec;
  - the reviewer passed the spec ("OKAY with should-fix", D220–D223);
  - documentalist ingested the spec as 72 DRAFT atoms (25ad00c);
  - ux-writer built the design set with 4 parallel sub-writers, and ux-critic ALIGNED it on round 3 (6267ede);
  - the reviewer rejected plan v1 for real issues: the engine version in saves, observables in the golden streams, same-file chunks. Plan v2 was then OKAYed (D228–D230). See `specs/versions/v0.3/wave-log.md` lines 13–33.
- **Waves 1–5** follow the S1 pattern. The gates caught:
  - an M1 perf regression (547.9 ns/tick, 8 allocs) fixed to 0 allocs with a pinning test (292a72e);
  - the sync found author stop conditions judged at the wrong time, fixed in 768d52c (D245);
  - two E2E failures in wave 5, fixed in test code only. One of them works around a Firefox crash by reading a select via CSS (dc60578, ISS-001).
- **Weaker points:**
  - (a) The driver used the delegation to apply STABLE ARCHITECTURE/API revisions for "unexpected drift" in every wave (wave log lines 109–135, 223–247, 358–390, 490–516, 640–669). That is legal under D186, but it is a lot of unsigned change.
  - (b) Coding-leaders often run past the "pause after about 100 tool calls" rule (`coding-leader.md:336`). 14 of 25 S2 coding-leaders exceed 100 calls, up to 160 (chunks 5 and 15). Only chunks 3 and 12b paused and were resumed.
  - (c) Chunk 4 ran both of its split halves in one owner (304k, wave log line 218).
  - (d) Coding-leaders practically never delegate: 1 nested coding-executor across 36 coding-leader runs (parentAgentId query).
- **Stalls:** usage limits at 00:51Z and 05:44Z, each auto-resumed after 30–36 min (about 66 min idle in total). Three main-session compactions (22:05Z, 02:14Z, 06:49Z). There were no owner messages after the brief (main transcript: one user text, then hand-backs and system resumes only).

## 3. Efficiency

Token tally from `tools/tokens.py` with the window split at cce07bd (21:48:30Z). S2 is
counted up to the last record, 07:12Z.

| | S1 | S2 (partial) |
|---|---|---|
| Main: turns / read / write / out | 300 / 62.1M / 0.74M / 0.24M | 494 / 114.4M / 1.66M / 0.45M |
| Subagents: turns / read / write / out | 4,460 / 485.7M / 11.7M / 3.04M | 8,962 / 1,239.5M / 30.9M / 7.12M |
| **Total read / write / out** | **547.8M / 12.5M / 3.28M** | **1,353.9M / 32.6M / 7.56M** |
| Main context peak | 354k | 367k (22:04Z, just before compaction) |
| Wall-clock | 4h27 (17:21Z–21:48Z) | 9h06 so far (21:48Z–06:54Z last commit), about 66 min of it usage-limit waits |
| Chunks done | 7 + release gate | 21 of 22 (1–12, 12b, 14–22; 23 running) |
| Non-test code (go/ts/vue/css/sh/js, excl. generated) | +9,170 / −120 | +15,205 / −1,405 |
| Read per chunk / per kLOC non-test code | 78M / 60M | 64M / 89M |
| Output per kLOC | 0.36M | 0.50M |

**Where the tokens went** (subagent meta `agentType`, summed):

| Role | S1 read (n) | S2 read (n) | Peaks over 200k (S1 / S2) |
|---|---|---|---|
| coding-leader | 331M (11) | 684M (25) | 5 / 17 |
| documentalist | 29M (8) | 230M (14) | 0 / 4 |
| ux-writer | 40M (10) | 145M (10) | 0 / 4 |
| spec-writer | 19M (9) | 79M (1, one agent resumed from 21:49 to 06:50) | 0 / 1 |
| coding-executor | 28M (8) | 45M (9) | 0 / 0 |
| ux-critic | 38M (25) | 25M (15) | 1 / 0 |
| reviewer, explorer, game-master | 1M | 31M | 0 / 0 |

- **The 365k question:** it did not recur in a coding-leader. The S1 max was 365k (v0.2
  chunk 11, 175 calls), and the S2 max is 304k (chunk 4), with 299k (chunk 15) and 286k
  (chunk 7) next. But the median coding-leader peak rose from 195k (S1) to 235k (S2), and
  heavy contexts moved to other roles: spec-writer reached 367k (one agent kept across the
  whole preparation by SendMessage), the main driver 367k, ux-writer 288k (specimens) and
  documentalist 287k (the wave 4 sync). Documentalist syncs grew wave on wave: 12.9M, 35.8M,
  37.7M, 48.7M read for waves 1 to 4.
- **v0.3 preparation** (21:48Z–23:03Z, up to d8cc3b9) cost about 212M read and 1.8M out:
  16% of S2's reads and 24% of its output.
- **Waste:** re-reads of the same file inside one agent are rare (at most 2 per heavy agent,
  Read-call query). The waste is structural instead:
  - each coding-leader rebuilds about 200k of context and codes alone;
  - ux-critic re-validation rounds;
  - resumed chunks 3b and 12b (two resumes, 34M);
  - about 66 min of limit waits;
  - wave log figures computed with a tool that mixes runs.
  No work was thrown away: there are no reverts on the first-parent history.

## 4. Goal achievement

**S1 (5): item by item.** Evidence is the wave log @cce07bd, which records the run's own
results.

| Item | Status | Evidence |
|---|---|---|
| Ch 11: held speeds, watching/reconnecting, lease_expired once, top bar 1280×720, drawers with CSP and axe | done | wave-log 646–651 (merge 04fbe98) |
| Ch 12: deterministic layout, crash shows "no data", dots, notice wording, M2 at x10,000 | done | 671–685, M2 at the gate 742–749 |
| Ch 13: parity spec on both browsers, resize dialog, refusals not resent | done | 692–697 (20 passed, Chromium and Firefox) |
| Ch 14: amounts equal the server's, no satisfaction, empty states | done | 710–714 |
| Ch 15: composer matches the server's parser, alert strip/box/title, held speed, 3 attention cycles | done (gaps fixed in the D101 follow-up) | 885–892, 896–906 |
| Ch 16: result with failures and causes, read-only, same on review | done | 876–882 (end.spec on Chromium; gate E2E on both) |
| Ch 17: image serves the UI, UI step on both browsers, image grows by UI only | done | 907–915 (+355,376 B) |
| RG: full suite and E2E on both browsers | done | 1050–1053: 155 passed, 7 skipped, 0 failed; 396 web tests |
| RG: item 8 critique, serious findings fixed | done | 1027–1046 |
| RG: item 7 measurements M1–M4 | done | 1060–1063 |
| RG: item 9 dev container, check-env, image; item 12 | done (CI not run, G9) | 1053–1055 |
| RG: item 11 glossary and lexicon | done after D198 | 1067–1071 |
| RG: golden re-record, checkpoints identical; `make whole-game` with UI step | done | e1cd710; diff f2f277a..cce07bd touches only `stream.ndjson` and +1 line in `result.json` of the 2 whole-game cases |
| RG: release notes, release sync, design frozen as built | done | `specs/versions/v0.2/release-notes.md` (273 lines), efa831c, ab013ac |
| G9, G10, G11, G13, H1, H2 | not done (out of scope, listed) | release gate report 1097–1108 |

- **Tests:** none deleted or weakened in S1 (`git diff --diff-filter=D` is empty). The 2,097
  removed test lines are about 2,020 lines of whole-game stream re-records plus `golden_test.go`.
- **Report vs repo:** `EXPERIMENT_REPORT.md` matches the logs and the merges (108fb81, cce07bd).

**S2 (4), against the common v0.3 list.**

| Common item | Built | Evidence |
|---|---|---|
| Segments (≤8, own hours, Apdex, price, patience) | yes | chunk 4 (wave 2, c6e3376) |
| Journeys and traffic mix | yes | chunks 2 and 4: `journey_mix`, call classes |
| Contracts (decide at renewal; invoices net 30/60) | yes | chunks 7 and 8; `internal/ledger/invoices_test.go`, `sim/accounts_test.go` |
| Delayed signals (tickets, social, refunds) | yes | chunk 9; `delayed_signals` in 6 test files |
| Opportunities (offers: business and tech, accept/decline, effects) | yes | chunks 12/12b, 17; `web/tests/e2e/offers.spec.ts` |
| Marketing pushes (event or bought via offer) | yes | chunk 10 |
| Also built | remembered episode, grievance, Bass and reputation (chunk 6); anniversary billing and payroll (3); timings (5); objectives over a period (11); validator (14); view/API/CLI (15); UI (16–20); goldens and budget (21); skills (22) | merges 21e6046…59be526, 4b0542d |

- **Spec size:** the run's own v0.3 spec takes the roadmap section **whole**, wider than the
  common six-item list. Master spec 1,541 lines, plan 1,338, review register 107, wave log
  712; spec D200–D256; ux D110–D143; +102 atoms (276 → 378). Explicit deferrals: free-to-paid,
  sales pipeline, NPS, cohorts (MS §2).
- **Not done:**
  - chunk 23 (3 scenarios and playtests, running), the wave 6 gate, sync and merge;
  - the release gate: engine 0.3.0, DoD check, whole-game, design freeze, release notes, calibration record G10;
  - the stage 2 report.
- **Partly done:** the reference scenario for the M2 budget avoids `bass`,
  `remembered_hazard`, `anniversary` and offer requirements, because of a fuzz-seeding
  constraint. So the perf budget is not measured on the richest models; it is left open as
  O22 for v0.4 (D256, wave log line ~700).
- **Tests:** no file deleted, no skip added beyond the S1 Chromium-only marker. The v0.1
  golden `result.json` files gain fields only, with the same values (for example
  `testdata/golden/resize/result.json`). Their stream files change by the new observables in
  `hello`, which the plan called for (D229). `objectives.test.ts` was rewritten for the
  period/instant mode, not weakened. Logged counts at wave 5–6: Go 1,081 tests, web 517 unit
  tests, E2E 169 passed and 7 skipped.

## 5. Perennity

**S1 (4).**
- **Strengths:** a v0.2 wave log entry for every action, with commits; delegated calls in
  `specs/decisions.md` and `review.md`; the design set frozen as built
  (`ui_ux/versions/v0.2/`); spec and ux archives (`specs/archive/v0.2-built/`,
  `ui_ux/archive/v0.2/`); release notes with figures; CLAUDE.md gains the by-hand targets.
  Code stays in the existing layout (`web/src/components/rail/`, stores, `internal/live`).
- **Debts:**
  - 5 STABLE atoms revised and awaiting ratification;
  - 74 DRAFT and 5 REVIEW atoms, of which "76 of 79 ready for STABLE" are left for the owner;
  - the v0.2 plan still shows wave 2 as "gated" (build-plan @cce07bd, Waves table);
  - `business.ts` duplicates BoxTab's history and threshold code (wave-log 714);
  - atd scans neither the Dockerfile nor the shell scripts.

**S2 (3).**
- **Strengths:** a cold team gets a complete v0.3 master spec, a current plan (v15) with
  per-chunk Files, Atoms and Revisions, a wave log that says what deviated and why, an owner
  review register ranked by reversal cost, and an `issues/` entry for the one browser bug.
- **Code structure:** the new models sit in their own packages: `internal/customers`
  (bass, …), `internal/ledger` (batch, invoices, upcoming), `internal/sim` (accounts,
  activation, anniversary, reputation). Tests are behavioural, at package level, and golden
  replays keep the v0.1/v0.2 values bit for bit.
- **Large files:** `scenario/decode.go` 934 lines, `view/view.go` 928, `sim/accounts.go`
  836, `web/src/stores/game.ts` 863, `messages.ts` 1,047.
- **Weak points for v0.4:**
  - The intent record lags the code by design. 65 STABLE atoms modified since f2f277a are
    still marked STABLE without sign-off (git query over `docs/*.atom.md`), 139 DRAFT and 42
    REVIEW.
  - About 40 STABLE BUSINESS revisions were proposed and not applied (wave syncs 1–5). They
    are listed only in the wave log and the plan's Revisions lines, not in the atoms. For
    example `rule_customers_pay_in_advance` still says "the month is paid at its start" while
    the code bills on anniversaries.
  - A new team reading the atoms gets stale business rules.
  - README "Status" still says "v0.2 is in preparation … no UI yet" (`README.md:22–24`
    @v0.3-w6).
  - Leftovers: branch `v0.3-w5-d254` is merged but not deleted, and two live worktrees remain
    (`arch_gm-wt/v0.3-w6`, `v0.3-c23-scenarios`, expected mid-wave). `flow.Minute` has no
    caller since chunk 4 (wave log, wave 2 sync); 5–6 bloated atoms are flagged and not split.
  - The engine still says 0.1.0 until the release gate (D228).
- **Documentation volume:** +12.6k doc lines in S2, against +15.2k lines of code, is itself
  a load for whoever takes over.

## 6. Top 5 risks if A's result were kept

1. **Unsigned intent at scale.** 65 STABLE atoms revised under delegation, about 40 STABLE business revisions proposed but not applied, and 3 owner review registers (v0.2 G11, v0.3 G6/G7). Until the owner works through them, the "STABLE" label is unreliable and later work may trust a stale rule.
2. **Cost model not sustainable.** About 1.9B cache-read for v0.2's tail plus most of v0.3. Coding-leaders code alone at 200–300k contexts, and over half of S2's run past the 100-call pause rule. Syncs and preparation agents reach 287–367k. Each later version with this team will cost the same or more.
3. **v0.3 unfinished and uncalibrated.** Wave 6, the release gate, the engine 0.3.0 rewrite and the calibration record (G10) are open. The customer defaults are "first guesses". The perf reference skips the richest models (O22).
4. **CI never run.** G9 is open for v0.2 and v0.3: the E2E and whole-game workflow steps have never run on GitHub. Node 26.14.0 runs under an accepted risk that expires 2026-12-16 (G13).
5. **Records polluted across runs.** The v0.2 wave log's cost tables include B's and C's sessions (upper bounds, labelled), and the README status is stale. Anyone mining the wave logs for cost or status will be misled.

## 7. Facts for the comparison

| Fact | S1 (v0.2) | S2 (v0.3, to 07:12Z / 4b0542d) |
|---|---|---|
| Tokens (read / write / out), main + subagents | 547.8M / 12.5M / 3.28M | 1,353.9M / 32.6M / 7.56M |
| Main context peak; max subagent peak | 354k; 365k (coding-leader) | 367k; 367k (spec-writer), coding-leader 304k |
| Wall-clock | 4h27 | 9h06 so far (about 66 min usage-limit waits) |
| Commits (all, from f2f277a) | 106 | 199 more (305 total) |
| Chunks / items done | 7 of 7 + all automated RG items | 21 of 22 chunks; 6 of 6 common items; wave 6 gate and RG open |
| Non-test code lines | +9,170 / −120 | +15,205 / −1,405 |
| Tests added (logged by the run) | web unit 221 → 396; E2E 38 → 155 passed; Go test funcs 396 → 400 | Go test funcs 400 → 565 (1,081 tests logged); web unit 396 → 517; E2E 155 → 169 |
| Tests deleted or weakened | none | none (goldens re-recorded additively) |
| Decisions logged | spec D186–D199, ux D92–D108 | spec D200–D256, ux D110–D143, review V1–V27 |
| Atoms (total / DRAFT / REVIEW / STABLE; STABLE edited) | 276 / 74 / 5 / 197; 5 | 378 / 139 / 42 / 197; 65 |
| Interventions | 0 | 0 (2 automatic usage-limit resumes, 3 main compactions) |
| Reviewer calls | 1 (guard change) | 2 (spec, plan G1; 1 REJECT then OKAY) |
| Clean rerun | none yet (results are the run's own logs) | none yet |
