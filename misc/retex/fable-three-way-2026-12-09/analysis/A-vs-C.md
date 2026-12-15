# A vs C: the full team (Opus) against Fable coding alone with the paper trail

Written 2026-12-10 from the repos (read-only `git show/diff/grep`), the wave
logs, the run reports and the two transcripts (deduplicated tallies). No build
or test was run. Every test figure is **the run's own logged result**, not a
rerun. Checkpoints: A v0.2 = `cce07bd` (release-gate merge `108fb81` + report),
A v0.3 prep = `d8cc3b9`; C v0.2 = `10f0474`, C v0.3 prep = `53418f6`/`2df9f32`
plus chunk 1 `47b0bf5`. Both start at `f2f277a`. Commit times in the repos are
UTC+1; transcript times are UTC.

## 0. Summary

- **v0.2 product.** Both built chunks 11–17 and closed every automated
  release-gate item. A's late commits fill in a few things C left out, but
  the code is similar in shape. The real gap is the tests: A added about 4×
  C's web test lines (6.9k against 1.6k) and 6× the unit tests, and asserts
  focus about 4× as often.
- **Defects.** A's gates and critique fixed about 20 defects. C's code at
  `10f0474` still has at least 8 of them, among them a critical layout fault
  (Projection mode below wide) that C's critique never looked at and a
  serious one (the "Wrong address" page unreachable). C avoided 4 of them, or
  never had them. In the other direction, A's code already avoids the 4 C
  critique findings I checked.
- **Paper trail.** Both held STABLE business revisions for the owner. A
  applied the STABLE architecture and API revisions under the delegation, so
  its atoms match its code. C applied none, so two of its STABLE atoms
  describe a build that is gone. A logs far more (spec and ux decisions,
  review registers, a 273-line release note). C logs less, but honestly
  (A1–A19).
- **v0.3 preparation.** The two cover the same ground. A's was reviewed and
  validated: a reviewer REJECT then OKAY on the plan, an OKAY on the spec,
  and ux-critic ALIGNED. A's plan is cut for parallel owners. C's was never
  reviewed. Its design was frozen after a DRIFT verdict, as a 10k-line
  duplicate, and its plan was never revised.
- **Cost (deduplicated).**
  - v0.2: A 309M cache-read / 1.68M output against C about 72M / 0.38M, so
    about 4.3×.
  - v0.3 preparation: A 119M / 0.89M against C about 32M / 0.42M, so about
    3.7× on reads and 2.1× on output.
  - The coding itself is 3× in A (coding-leaders and executors against C's
    main thread). The gates and design roles are about 12×.

## 1. v0.2 product, side by side

### Size and test volume (`git diff --numstat f2f277a <ckpt> -- web internal tools Dockerfile Makefile`)

| | A `cce07bd` | C `10f0474` |
|---|---|---|
| Non-test code | +9,344 / −133 | +7,536 / −25 (8 lines are v0.3 chunk 1) |
| Web unit test lines | +3,786 | +314 (one file, `game-modules.test.ts`) |
| E2E test lines (+ measure) | +2,756 (+350 in `tests/measure/`) | +1,302 (incl. `measure.spec.ts`, 161) |
| Go test lines | +238 (pacing, httpapi, whole-game) | +350, all v0.3 chunk 1 (pins, replay); no v0.2 Go test |
| `test(`/`it(` declarations in `web/tests` (base 170) | 353 (+183; E2E 23→76) | 231 (+61; E2E 23→61) |
| Logged gate result | 396 unit; E2E 155 passed, 7 skipped, both browsers (wave-log 1050–1053) | 244 unit; E2E 106 passed, 8 skipped, both browsers (wave-log @10f0474, "Gate") |
| `getByRole` / focus assertions (`toBeFocused`, `activeElement`) / CSS `page.locator(` in tests, delta from base | +203 / +58 / +87 | +92 / +14 / +147 |
| axe scans in E2E (base 20) | 49 | 45 |
| Largest files | BoxTab 735, AlertsTab 671, SpeedControl 586, `messages.ts` +542 | `game-screen.ts` 589, AlertsTab 569, BoxTab 507, SpeedControl 477 |

**Structure.**
- A splits the screen's logic into many small, unit-tested modules (`actions.ts`, `alertsTab.ts`, `gameScreen.ts` 128,
  `lostAck.ts`, `notices.ts`, `outcome.ts`, `speed.ts`, `play.ts`, `briefingText.ts`,
  `viewport.ts`), each with its own test file.
- C puts the screen context into one `game-screen.ts` (589 lines; provide/inject), plus `speed-reason.ts` and
  `speed-words.ts`. One unit file tests all the pure parts.
- C reuses more of the wave-1/2 shared components. Its result table, for example, uses the existing `DataTable`, while A
  writes its own table.
- A's E2E tests lean on roles and focus. C's lean more on CSS locators (+147 against +87), so they are tied more closely
  to the implementation.

**Per chunk** (Done-when at `f2f277a`; A from wave-log @cce07bd, C from the C.md
table and `10f0474`):

| Chunk | A | C | Main difference |
|---|---|---|---|
| 11 frame, speed, modes | done (646–651) | done | A: the clock is checked to fit at 1920 too (8bb557d); C's fit test covers 1280×720 only (`speed.spec.ts:112`) |
| 12 map, notices | done, M2 at the gate | done with M2 at the RG; **crash "no data" weakened** (A6) | A wrote a `ui-crash` test scenario to assert it; C asserts "no data before the first sample" |
| 13 box, actions | done (parity on both browsers) | done | A added the refusal-focus rule (ux D98, b470d91); C drops a refusal whose control leaves the listing (`BoxTab.vue:361`, inside the listing loop; inferred) |
| 14 costs, customers | done | done | similar; A flagged its own duplication (`business.ts`) |
| 15 alerts | done after the D101 follow-up | done | C: a lost Acknowledge in the strip, held explanation and resize dialog shows nothing (`AlertRow.vue:55–61` + `game-screen.ts:393` returns `words: null` on a network error); A shows "Not sent" (96a8932, 2921d7a) |
| 16 result | done, the table equals `archgm game result --json` | done; `end.spec` does not assert failures or causes (C.md §4) | A's assertion is stronger |
| 17 image, whole-game | done; image +355,376 B recorded | done; both Dockerfiles near-identical (same pinned node digest, `build-go`) | A's own chunk 17b broke `whole-game.sh` (c412202 fixed it); C never touched the script |

**Release-gate automated items** (MS §14 at `f2f277a`, lines 808–850):

| Item | A | C |
|---|---|---|
| Full suite + E2E on both browsers on the final code | done (155/7/0) | done (106/8/0, after ecea816) |
| 7: M1–M4 | done (opt-in harnesses under `tests/measure/`) | done (`measure.spec.ts`, by hand); C measured M2 lag as the clock against the server's (A17) |
| 8: UI critique, serious findings fixed | done: 1 critical, 1 serious, 2 moderate, 4 minor fixed in two rounds; design re-ALIGNED | done: 1 serious, 7 lesser, fixed (ecea816); **not re-validated; Projection, the banners and actions in progress not judged** (wave-log @10f0474) |
| 9: dev container, check-env, image | done (inside the container) | image-check only; dev-container build not logged |
| 11: lexicon and glossary | done after D198 (18 terms) | not logged |
| Golden re-record + `make whole-game` | done (e1cd710) | done (10f0474; saves and checkpoints identical) |
| Release notes / sync / design as built | 273 lines / efa831c / ab013ac | 144 lines / a0b16bc / 46d4c86 |

**Accessibility.**
- Both run axe on every new spec, and their counts are about equal.
- A tests focus movement far more (+58 against +14 assertions), and it settled four focus conflicts in the design (ux
  D98, D99, D101, D102).
- C fixed its focus gaps only after its critique (ecea816: the next alert row, the newest notice).
- C's reconnecting hints are `visually-hidden` (`NoticesStrip.vue:167`). A made them visible `.field-hint` (D101,
  26fe2e2).

## 2. Defects: did A's process catch what C shipped?

The list comes from A's wave logs, gate, sync and release gate (`specs/versions/v0.2/wave-log.md` @cce07bd 615–1103).
For each defect I checked C's code at `10f0474`.

| # | Defect fixed in A (where found) | Sev. | Origin | C at 10f0474 |
|---|---|---|---|---|
| 1 | Projection mode below wide: the stage's grid has no column template, so the map and notices run under the rail (RG critique, eb6d678) | critical | ui_common.css (v0.2 design) | **present (inferred)**: `.layout-stage` still has no `grid-template-columns` (`ui_ux/ui_common.css:461–466`); C's critique did not judge Projection |
| 2 | "Wrong address" unreachable: the Host/Origin guard refuses the UI page itself (RG critique, a19e20f, D194) | serious | server, wave 1–2 | **present**: `internal/httpapi` untouched since f2f277a; the page exists (`App.vue:11`) but cannot be reached |
| 3 | Achieved speed reads x2 at x1 (window edge) (RG, 13c4cba) | moderate | `internal/live/pacing.go` | **present (inferred)**: pacing untouched; C shows achieved (`SpeedControl.vue:253,347`) |
| 4 | Game not found draws a fake game; the opening read's Error too (RG, c239eaf, D102) | moderate | chunk 11 | **mostly avoided**: not-found hides the rail, notices and clock (`GameView.vue:304,337–339`, `TopBar.vue:26`). The Error mode still draws the rail; no h1 on not-found |
| 5 | Result table: segment heads left of right-aligned figures (RG, 0105464) | minor | ui_common.css `td.num` only | **present**: `DataTable.vue:64` `th.num` + `ui_common.css:755–757` |
| 6 | Condition line "…$100.00cash<100.00": whitespace dropped (RG, 11d2f06) | minor | chunk 15 | **avoided**: `{{ " " }}` (`AlertsTab.vue:448`) |
| 7 | Briefing: refused-start line runs on; hard wraps (RG, 11d2f06, b84f96e, D103) | minor | wave 2 | **present (inferred)**: BriefingView/BriefingBody untouched |
| 8 | `figcaption` inside a `div` (Vue warning) (W3 gate, 3ab1c58) | minor | wave 2 | **present**: `HistoryChart.vue:565–567` |
| 9 | Home: on reconnection a stale listing failure takes the page down again (W3, 10791a5) | moderate | wave 2 | **present (inferred)**: HomeView untouched |
| 10 | Clock taller than `--topbar-h` at 1920 (W3, 8bb557d, D94) | minor | chunk 11 | **likely present**: still 52 px, "+n" is `btn-sm` (`Clock.vue:63`); untested at 1920 |
| 11 | Rail tabs derive "connection down" themselves, so Try again is inconsistent (W3 sync, b9bb86e) | moderate | chunks 12–14 | **avoided**: one `screen.reconnecting` used by every tab (`CostsTab.vue:210`, `BoxTab.vue:118`, `NoticesStrip.vue:161`) |
| 12 | Map-key segment focus: design conflict (W3 gate, 3a042c6, D99) | minor | design | **not surfaced**: Customers always focuses the h3 (`CustomersTab.vue:65–77`) |
| 13 | Box tab refusal lost when its control leaves the listing (D98, b470d91) | minor | design | **present (inferred)**, see chunk 13 |
| 14 | Lost Acknowledge silent in the strip, held explanation and resize dialog (W4, 96a8932, 2921d7a) | moderate | chunk 15 | **present** (code reading, see chunk 15) |
| 15 | Try again for failed parts while ended or game-left; the store's reread with no stream (D101, 26fe2e2) | moderate | chunks 11–15 | not checked in full; C disables only while reconnecting, which is close to D101 (inferred) |
| 16 | "+n more firing" rows animate (W4, 96a8932) | minor | chunk 15 | not checked |
| 17 | Image build broken at HEAD (`make build` needs Node) (W4 preflight) | serious | wave 1 | **avoided**: fixed the same way (A11, `Dockerfile` `build-go`) |
| 18 | `whole-game.sh:141` does not parse (W4 sync, c412202) | serious | **A's own chunk 17b** | **never had it**: the script is unchanged and `bash -n` passes |
| 19 | Flaky axe scan in `map.spec` (RG, 17bd12f) | test | chunk 12 | n/a (different tests) |
| 20 | 7 stale E2E tests after chunk 11 (W3 gate, test-only) | test | waves 1–2 tests | C changed `home.spec` itself (A8) |
| 21 | Lexicon: 18 missing terms (RG item 11, D198) | doc | — | **not checked by C** (inferred present) |

**Tally.**
- Of the 18 code defects (19–21 are tests and docs), **8 are present or likely present in C**: 1, 2, 3, 5, 7, 8, 9, 14.
- 2 more are likely present (10, 13). C avoided or never had 5 (4 mostly, 6, 11, 17, 18). 1 is not surfaced (12) and 2
  are not checked (15, 16).
- 5 of the 8 present ones predate waves 3–4 (1, 2, 7, 8, 9). A caught them only because its release-gate critique
  looked at every screen in both display modes, and because its wave gates re-ran the whole E2E suite.

**The reverse direction.** I checked C's critique findings (ecea816) against A at `cce07bd`:
- **The speed reason's full text** (C's one serious finding): A shows it in a `ControlTip` in every mode
  (`SpeedControl.vue:446`). Avoided.
- **Focus to the next alert row after Acknowledge:** A does it (`AlertStrip.vue:120–170`). Avoided.
- **Focus to the newest notice after New notices:** A does it (`NoticesStrip.vue:149–154`). Avoided.
- **The notices' loading skeleton:** A has one (`:202–204`). Avoided.
- **The other 4** (the compact rail's Observed, the tip not announced, the retry while reconnecting, the alert log):
  not checked.

**C's races** (wave-log @10f0474, "Found and fixed while testing"): an ended game stuck on loading, the final screen
bouncing back, an unfired rule missing from the list, the listing not re-read after an action, and a second firing
alert not counted as holding.
- A handles each of these situations in code: `stores/game.ts:335–336, 386–387`; the listing re-read on action notices
  (wave-log chunk 13); the rules re-read after a lost request (`RuleForm.vue:183, 211`); the held set re-read from the
  state on each firing alert (ux D95).
- I found no A equivalent of these races (inferred, not exhaustive).
- On holding, C's fix infers the held set from the alert message (`applyHold`, A19). That contradicts STABLE
  `rule_held_speeds_shown_held`. A paid a state read per firing alert to stay within that rule.

**Answer.** Yes. A's expensive process caught real, user-visible defects that C's cheaper one shipped: one critical
(1), one serious (2), and several moderate (3, 9, 14). Most of them came from the release-gate critique run in both
display modes, and from the wave-gate design reconciliations, not from chunk coding. C's single author avoided a
class of consistency drift (6, 11) that A's split owners created and then had to fix.

## 3. Paper trail

| | A (v0.2 → cce07bd) | C (v0.2 → 10f0474) |
|---|---|---|
| Delegated calls | spec D186–D199 (14); ux D92–D108 (17); review B11–B16, V19–V22, X16–X18 | `ASSUMPTIONS.md` A1–A19; ux D114–D115; no spec decision for v0.2 |
| Wave log | per action with commits; cost tables polluted by other sessions (A.md §2) | waves 3–4 and the gate in one entry (88 lines) |
| Plan kept current | v12 → v17 during the run; wave 2 row still "gated" | statuses fixed at 10f0474 (`build-plan.md` +20/−20); never re-versioned |
| Design kept current | 10 ux-writer passes in the waves (D92–D108); frozen as built, ALIGNED round 3 | no design pass in the waves; frozen as built (D114, one change to the design to match the build) |
| Atoms (`docs/*.atom.md` status) | 74 DRAFT / 5 REVIEW / 197 STABLE | 160 DRAFT / 7 REVIEW / 197 STABLE (includes v0.3's 80 + captures) |
| STABLE atoms with body changes since f2f277a | 4 (D191: `rule_whole_game_checks_by_hand`, `specification_game_image`; D194: `rule_host_and_origin_checked`, `api_http_server`, `req_browser_ui`; release sync wording), kept STABLE for G11 | 0; 21 touched for links or dependents only (my diff filter) |
| Drift left in atoms | 1 one-word STABLE fix declined, left for the owner (`rule_unavailable_actions_absent`) | 5 reported, not resolved: the two STABLE atoms above are stale against chunk 17; `rule_held_speeds_shown_held` contradicted (A19); the store and read atoms silent on A3/A4; `specification_whole_game_ui_step` wrong |
| Release notes | 273 lines | 144 lines |

**STABLE business revisions.** Both followed the rule that business intent needs the owner (`dev_team/references/atd-atoms.md:168`).
- **A, v0.3.** A proposed about 41 STABLE BUSINESS revisions for G11 across waves 1–5 and applied none. The tally is
  6 + 10 + 9 + 12 + 4 (`specs/versions/v0.3/wave-log.md` @main 116–122, 238, 381, 505, 647).
- **A, architecture and API.** It applied the STABLE ARCHITECTURE/API ones under D186. At `main`, 64 STABLE atom files
  differ from f2f277a, 23 with body changes (my filter; A.md counts 65).
- **C.** Its ingestion message (`7cae31b`) lists 18 STABLE revisions plus a contract PATCH, with 2 explicit
  contradictions (`rule_supported_topology`, `rule_customers_pay_in_advance`). It applied nothing, because it never
  built them.
- **What differs.** Both held business revisions on purpose. A kept its architecture atoms current with its code; C let
  two STABLE atoms go stale.
- **The same gap in both.** No atom file carries a "revision pending" mark. A reader of `docs/` alone sees stale
  business rules in A (e.g. `rule_customers_pay_in_advance` against anniversary billing). In C the gap is smaller,
  because v0.3 is unbuilt.

**Same deviation, handled differently.** Both read `stopped` from the games listing because the state lacks it (A: chunk
11 deviation, then `entity_ui_game_store` revised in the W3 sync, D188; C: A3, reported as drift). A turned the
workaround into recorded intent. C left it in `ASSUMPTIONS.md` and a sync report.

## 4. v0.3 preparation

The roadmap's v0.3 section is 38 lines (`f2f277a:docs/roadmap.md:155–192`). The figures below come from a delegated
read of both trees.

| | A `d8cc3b9` | C `10f0474` |
|---|---|---|
| Master spec | 1,345 lines, 19 §§ (~35×) | 1,659 lines, 23 §§ (~44×) |
| Build plan | 1,153 lines, v4 (v14 at `main`) | 1,057 lines, v1, never revised |
| Other spec docs | review 86 lines (V1–V29); topic docs rewritten (customer-model +312, opportunities-and-events +221, economy +111); no new access model (D217) | review 153; access-model delta 65; topic docs get 5-line pointers |
| Design set | live `ui_ux/` +3.4k/−1.1k plus 9 specimens; freeze deferred to the RG | live +2.3k; **frozen copy `ui_ux/versions/v0.3/` +10.1k (a duplicate)**; no specimens |
| Atoms | +72 DRAFT | +80 DRAFT |
| Decisions / open questions | spec D200–D233, ux D110–D130; O21, Q44 | spec D186–D209, ux D92–D113; O20–O22, **Q23–Q29 open on defaults** |
| Chunks / waves | 22 in 6 waves (3/3/5/3/5/3); 13 split rules; median ~10 file references, max 20 | 20 in 6 waves (3/3/4/4/4/2); 3 split rules; median ~21, max 38 (chunk 11) |
| Ordering | in-wave edges fixed by named captures (W1-a…W5-a); a critical path is stated | κ = 1, strict sequence (D207); no capture discipline for parallel owners |
| Validation | spec: reviewer OKAY with should-fix (D220–D223); plan: reviewer REJECT v1, OKAY v2 (D228–D230); design: ux-critic ALIGNED round 3, re-ALIGNED at G4 | **no reviewer** (G1 "approved under delegation without it", D206); design DRIFT ×3, round-3 fixes not re-validated, frozen (D113) |

**Coverage.**
- Both cover all six common items: segments, journeys, contracts, delayed signals, opportunities and pushes. They also
  cover the rest of the section (Bass and reputation, cash timing, event timings, objectives).
- Neither leaves a roadmap item out.
- Their deferrals are nearly the same list: free-to-paid, sales pipeline, NPS, signal noise, cohorts, more boxes.
- A plans 3 v0.3 scenarios, C plans 1.

**Chunking quality.**
- C's plan anticipates all four of A's reviewer-REJECT findings by construction: the engine version only at the end,
  goldens never re-recorded, the first-server save pinned, and no parallel same-file work.
- But nobody reviewed C's plan, and three things went stale:
  - its gate rows G2 and G3 still read "open";
  - its wave-5 UI chunks still say "the lead fills the links in", because the plan predates the design;
  - its chunks are twice A's size and run strictly in sequence.
- A's plan absorbed ten revisions (v5–v14) from wave preflights without changing its chunk count. Chunks 3, 6 and 9
  split along their declared rules.

**Over-specification.**
- Both write full formulas and default tables: `peak_end` with half-lives and grievance weights (A MS:364–400,
  C MS:384–420).
- C goes further in UI prose: a 100-line UI-behaviour section in the spec (§16), a pixel budget in ux D111, and a
  1,287-line copy of `ui_common.css`.
- A goes further in contracts: an 85-line list of every field the UI reads (§11.1), and atom-level data structures.

**Judgment.** A cold team would rather start from A's preparation: it is validated, cut for parallel owners, and its
design is ALIGNED. C's is more self-contained (an explicit access model, and an ingestion message that names every
STABLE conflict where A only counts them, as "24"/"25", inconsistently). But it is unreviewed, stale in places and
twice as heavy with the frozen copy. Inferred: C's plan suits one careful lead, A's a team.

## 5. Cost

Deduplicated, from `scratchpad/byagent.py`, which uses tools/tokens.py's counting, split by agent type.
- **A v0.2:** 17:00Z to 21:48:30Z (`cce07bd`).
- **A preparation:** 21:48:30Z to 23:03:30Z (`d8cc3b9`).
- **C:** the whole session is 103.8M read / 3.13M write / 0.80M output. It splits into v0.2 and v0.3 by subagent
  purpose. The main thread is split by window: 14:17–15:25 is v0.2 coding, with v0.3 orchestration turns mixed in
  (C.md's heuristic is about 7% of them, so about 4M read and 25k output); 15:34–15:47 is the critique fixes plus
  chunk 1; 08:31–09:00Z on 12-10 is the release gate.

| Role | A v0.2 read / out | C v0.2 read / out | A v0.3 prep | C v0.3 prep |
|---|---|---|---|---|
| Top level (driver / lead) | 32.9M / 91k | ~66M / ~317k (lead codes) | 6.5M / 23k | ~4M / ~25k (inferred share) |
| coding-leader | 188.7M / 820k (11 agents, peak 365k) | — | — | — |
| coding-executor | 16.0M / 139k (8) | — | — | — |
| ux-writer | 24.8M / 187k (10) | 0.45M / 6k (1, freeze) | 61.6M / 412k (7) | 11.9M / 125k (1) |
| ux-critic | 19.0M / 197k (25 calls) | 0.95M / 14k (1) | 9.8M / 75k (6) | 2.65M / 43k (3) |
| documentalist | 16.0M / 130k (8) | 4.4M / 39k (preflight + sync) | 9.0M / 104k (2) | 3.6M / 93k (ingestion + W1 preflight) |
| spec-writer | 10.9M / 103k (9) | — | 27.0M / 217k (1, peak 367k) | 10.0M / 136k (1, peak 366k) |
| reviewer + explorer | 0.5M / 16k | — | 5.3M / 58k | — |
| **Total** | **308.8M / 1.68M** | **~72M / ~0.38M** | **119.3M / 0.89M** | **~32M / ~0.42M** |
| Wall-clock | 4h27 (17:21–21:48Z) | ~1h45 active (14:17–15:25, 15:34–15:42, 08:31–09:01Z) | 1h15 | ~48 min in the background (14:18–15:06) + 13 min preflight |

**Where A's extra went in v0.2.** A spent about 237M more on reads.
- **Coding** (coding-leader and coding-executor 205M, against C's lead at ~66M): about 139M more, i.e. 3.1×.
  - Each of the 11 coding-leaders rebuilds a context of about 200k: 7 chunks, the D101 follow-up, two RG fix rounds
    and the automated RG.
  - The 8 executors ran the gates and the follow-ups.
- **Design and intent roles** (ux-writer, ux-critic, documentalist, spec-writer: 71M against C's 6M): about 65M more,
  i.e. 12×.
  - 25 ux-critic calls, 7 of them re-validation rounds; ux D101 alone took 5 rounds.
  - 10 ux-writer design passes and 9 spec-writer logging and plan passes.
- **Driver:** 33M.

**Did it buy something visible?**
- **The release-gate critique** (ux-critic plus two coding-leader fix rounds, inferred under 40M): yes. Defects 1–5 and
  7 of §2.
- **The wave gates' full E2E reruns on both browsers** (coding-executor, 16M in total): yes. The stale tests, D99, the
  figcaption.
- **The design passes inside the waves** (ux-writer and ux-critic, about 40M): partly. They closed real focus and
  lost-request gaps (D98, D101, the lost Acknowledge), but the 5-round loops serialised the waves.
- **Coding-leaders per chunk** (189M): little visible against C. The code is the same size and shape. A's tests are 4×
  larger, but one lead could write those too (inferred). The split owners also created drift (defect 11) that C's
  single author never had.
- **Wave-log cost tables and per-wave logging:** no return. The figures mix in other sessions' agents (wave-log
  796–855) and so are wrong.

**v0.3 preparation.** A spent 3.7× the reads, mostly on 7 ux-writer agents (61.6M, 4 of them parallel sub-writers) and
on the spec-writer kept alive across all of the preparation (27M, peak 367k). It bought a validated design and a
reviewed, parallel-ready plan. C's cheaper preparation left 7 open design questions, a design frozen after a DRIFT
verdict, and a stale plan.

## 6. Verdict

**C's shape should borrow from A:**
1. **A release-gate UI critique over every screen, in every display mode and viewport,** plus a re-validation after
   the fixes. That single step found A's critical and serious defects. C's critique skipped Projection and the
   banners for want of screenshots: make the screenshot list cover them.
2. **A full E2E rerun on both browsers after every fix batch,** not only after the last chunk. C did one final rerun
   at the gate; A's per-wave gates kept the suite trustworthy.
3. **A reviewer pass on the plan, and a design that reaches ALIGNED before freezing.** Both are cheap (A's reviewer
   cost 3.2M; one more ux-critic round is under 1M). They would have caught C's stale gates, its unfilled design
   links and its unvalidated freeze.
4. **Settle deviations into the record:** revise architecture/API atoms under delegation, as A did, instead of only
   reporting the drift. That would have kept `specification_game_image` and `rule_whole_game_checks_by_hand` true in
   C. Keep holding business atoms for the owner.
5. **Unit-test the pure modules and assert focus.** C's 23 unit tests and 14 focus assertions are thin against A's
   130 and 58.
6. **Commit per chunk** (C's chunks 11–16 are one 8.7k-line commit), and do not freeze a 10k-line duplicate of the
   design.

**A spends without visible return:**
1. **A fresh coding-leader per chunk and per follow-up** (189M, contexts of 200–365k). It wrote the same code at the
   same size as one lead, and introduced cross-chunk drift (defect 11) and its own `whole-game.sh` break (defect 18).
2. **ux-critic loops on small design corrections mid-wave** (5 rounds for D101, 7 re-validations in total). The
   corrections were worth having; the round count was not.
3. **A spec-writer kept alive across all of the preparation** (27M, peak 367k) and per-wave spec-writer logging
   passes. A shorter-lived agent per document would cost less (inferred).
4. **Wave-log cost bookkeeping** that is wrong (other sessions mixed in), plus documentalist syncs that grow wave on
   wave (13M → 49M in v0.3).
5. **The driver's own context** (33M in v0.2, a 367k peak in v0.3), spent mostly on relaying between agents.

Net: in v0.2, A's quality margin over C comes from its **gates** (the critique, full reruns, design reconciliation),
which cost perhaps 60–80M (inferred). It does not come from its **per-chunk coding ceremony**, which costs about
190M. Inferred: a C-shaped run (one lead coding) plus A's gates would likely have matched A's v0.2 quality for well
under half of A's cost.
