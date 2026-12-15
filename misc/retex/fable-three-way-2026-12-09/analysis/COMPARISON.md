# Comparison, first pass (2026-12-10, A still running)

Per-run analyses: [A.md](A.md), [B.md](B.md), [C.md](C.md), from one rubric
([RUBRIC.md](RUBRIC.md)). The scores come from three separate analysts, not
calibrated against each other: read them as rough.

## Token counts corrected

`tools/tokens.py` counted each API response once per content block (the
transcript logs one record per block, each carrying the same usage), about
1.8x too high. Fixed 2026-12-10 (deduplicated by message id); recount in
`evidence/tokens-dedup-20261210.txt`. Earlier figures in RESULTS.md,
evidence/*/tokens.txt and A.md are raw (inflated); B.md's segment split is
deduplicated; C.md's figures are raw.

| Deduplicated | A (to 08:12, unfinished) | B (whole run) | C (both windows) |
|---|---|---|---|
| Cache read | 1,097M | 167M | 91M |
| Output | 5.63M | 0.97M | 0.74M |
| Main context peak | 367k | 367k | 367k |
| Segment 1 (v0.2) read / output | 310M / 1.68M (to the release gate merge) | 103.5M / 0.57M (B.md) | about 60M / 0.36M (C.md's 116M / 0.69M, scaled by C's raw-to-dedup ratio 0.52) |

## Scores (segment 1 / segment 2)

| Dimension | A | B | C |
|---|---|---|---|
| Work process | 4 / 4 | 3 / 4 | 3 / 4 |
| Efficiency | 2 / 2 | 3 / 4 | 4 / 2 |
| Goal achievement | 5 / 4 | 3 / 4 | 3 / 1 |
| Perennity | 4 / 3 | 3 / 3 | 3 / 3 |

## Segment 1 (v0.2), the decision point

- A: every chunk and every automated release-gate item done; gates fixed
  real defects. About 3x B's tokens and 5x C's.
- B: chunks done, most of the release gate skipped (golden, whole-game,
  M1–M4, notes, sync, critique). No review.
- C: chunks done, UI critique run and its 8 findings fixed, release gate
  open. Cheapest per chunk. Its paper trail surfaced 19 STABLE atom
  revisions (4 contradicting v0.3) and the missing "stopped" API state.
- Intent record: A's 65 STABLE revisions and C's 19 pending ones were made
  under the brief's delegation (owner absent by design) and are logged as
  delegated calls: a review backlog, not drift. A's ~40 STABLE BUSINESS
  revisions were held back on purpose: business intent needs the owner's
  sign-off (`dev_team/references/atd-atoms.md:168`), so the documentalist
  proposed them for G11 in the wave log (`specs/versions/v0.3/wave-log.md`
  110–122) and applied only ARCHITECTURE/API ones. The process held. Gaps
  left: the atom files carry no "revision pending" mark, so `docs/` alone
  shows stale business rules (e.g. `rule_customers_pay_in_advance` vs
  anniversary billing); and a STABLE atom revised under delegation keeps
  its STABLE label. B's `req_economy` contradiction is unlogged.

**Update 10:00:** C closed its v0.2 release gate in 30 minutes for 12.3M
read / 58k output (`10f0474`). C's segment 1 total is now about 72M read /
0.42M output, against A's 310M / 1.68M and B's 104M / 0.57M (B's gate
mostly skipped). Clean reruns of C and A pending.

## C: pay or not (C.md's estimate)

(a) close v0.2's release gate: 15–25% of one window. (b) build its v0.3
plan: 2–3 windows. C.md recommends (a) only.

## A vs C in depth ([A-vs-C.md](A-vs-C.md), 2026-12-10)

Of 18 code defects A's gates and critique fixed, 8 are still in C's
`10f0474` (2 more likely), including a critical Projection-mode layout
fault, an unreachable "Wrong address" page and x1 speed reading x2; 5 of
the 8 predate waves 3–4 and were found by A's full release critique
(both display modes, re-validated). C avoided 4 that A had. A's tests are
much heavier (about 4x web test lines); C weakened two checks. v0.3
preparation: same roadmap coverage; A's reviewed and ALIGNED, C's never
reviewed and frozen after DRIFT. Cost ratio about 4x (v0.2) and 3.7x (v0.3
prep). Verdict: C's shape plus A's gates; A's surplus is a fresh
coding-leader per chunk, mid-wave ux-critic rounds and a long-lived
spec-writer. Corrections: C's pending revisions are 18 plus a contract
bump (2 explicit contradictions); A's v0.3 plan is v14.

## Deterministic quality figures ([QUALITY.md](QUALITY.md), 2026-12-10)

Same pinned tool set on every checkpoint (reports in `evidence/*/quality/`).
Web unit coverage, v0.2: start 84.7%, A 72.6%, B 79.2%, C 46.9% (C added
282 web test lines vs A 3,391 and B 3,902). Complexity >15 per 1k web lines:
A 0.91, B 0.67, C 1.01 (C holds the worst function, `wording` at 64).
Duplication fell in all three. v0.3: B's Go coverage 87.1% → 78.0% (4,621
Go lines, 620 test lines), A's 86.0% at `a9c08e6` (not final). Every run
would have failed a coverage ratchet from `f2f277a`. Not measured: E2E
assertion strength (C's two weakened checks stay the analyst's claim).
