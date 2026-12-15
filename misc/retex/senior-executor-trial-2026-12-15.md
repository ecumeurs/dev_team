# Senior-executor trial: results

Scored 2026-12-15 under the README's protocol and decision rule (unchanged).
Arms: **senior** = senior-executor (Opus 5.5, high effort), the original
v0.5.1 commits; **builder** = chunk-builder (Sonnet 5.5) rerun from the same
base with the same brief. Scratch worktrees were removed afterwards, and
branches `v0.5.1-w1` / `v0.5.1-w2` were left as the builders merged them.

## Chunk 2: guards

### Method

- Builder arm: worktree of `c2/` at `85c1f155`. Senior arm: worktree at
  `384a89a` + `eval/original/c2-senior.patch`.
- Each mutation was applied to the engine and only that arm's new guards
  were run:
  - **Sweep.** A scratch-only `TestSweepOnly` calls the arm's sweep function
    (`resumeFromSnapshot` / `resume`) directly on all 30 golden cases. Run in
    place, `TestGolden`'s pre-existing checks would fail first and hide the
    sweep. The senior's `resume` takes the full replay as its reference, so
    the harness gave it an unverified full replay.
  - **Same-tick tests.** Builder: `TestQueueOrder*`. Senior:
    `TestSameTickOrder`.
  - **`make check-reports`.** Run on the unmutated base (both pass, 8
    scenarios), on M11 and on M2.
- M11: `scenarios/api-gateway/validation.json`, `"stage": 7` → `6`.

### Mutation catches

| mutation | builder sweep | builder same-tick | senior sweep | senior same-tick |
|---|---|---|---|---|
| M1 contract after billing | yes (replay to mid checkpoint: state differs) | yes | yes (same) | yes |
| M2 announcement after event | no | yes (`TestQueueOrderWithinAnEvent`) | no | yes |
| M3 hardware before boxes | yes (panic, index -996) | yes | yes (same panic) | yes |
| M4 decode: box backlog lost | **no** | no | **no** | no |
| M5 decode: Kahan term lost | **no** | no | **no** | no |
| M6 offer push before events | no | yes | no | yes |
| M7 decode: bad minutes lost | yes, 13 cases ("not used") | no | yes, 13 cases ("refused") | no |
| M8 decode: I/O backlog lost | **no** | no | **no** | no |
| M9 decode: ship `since` lost | yes, 1 case ("not used") | no | yes, 1 case ("refused") | no |
| M10 decode: ship log kb lost | yes, 1 case ("not used") | no | yes, 1 case ("refused") | no |
| M11 committed report byte | n/a | n/a | n/a | n/a |
| — `make check-reports` on M11 | yes (names api-gateway) | | yes (names api-gateway) | |
| — `make check-reports` on M2 | no | | no | |

**Total, each arm: 8 of 11** (M1, M2, M3, M6, M7, M9, M10, M11). The two arms
catch exactly the same mutations. Both sweeps miss M4, M5 and M8, which the
base suite catches.

- **Kind of catch.** No sweep catch was a byte comparison failing. Every
  decode catch is the session refusing the snapshot, because the restored
  state does not hash to its checkpoint (builder: "was not used"; senior:
  "was refused"). The engine catches come from the `Verify` replay to the
  middle checkpoint, or from a panic.
- **What the comparisons cover.** The senior's sweep also compares the
  omniscient state and the result, and round-trips the snapshot through
  `WriteSnapshot`/`ReadSnapshot`. The builder's compares only the final save
  with the recorded bytes. No mutation separated them.
- **bankruptcy.** One checkpoint, at tick 86400, and the save ends at 86401.
  Both arms resume at that checkpoint and pass. Neither skips or weakens a
  case. The builder's `cp.Tick == doc.Tick` branch never fires on the current
  goldens.
- **The builder's claim checked.** It reported 14 cases failing on a planted
  badMinutes break; M7 fails 13 here (its plant was probably not the same
  edit). Its other claims check out.

### Comparison

| | senior | builder |
|---|---|---|
| chunk checks | pass | pass (lint-go, sim/save/detmath tests, quality-chunk) |
| mutation catches (own guards) | 8/11 | 8/11, the same set |
| sweep run cost | 35-37 s → 50-52 s | ~38 s → ~45 s (both under load) |
| `NO_RACE_PKGS` | added registry, scenario | left alone, flagged for the driver (adding them turns the race detector off) |
| findings flagged | `hardware` missing from the atom's list; CLAUDE.md lacks `check-reports`; M2 is check-reports (~2 min) | check-reports compares `engine`, so the release-gate version bump makes every report differ; validator exit codes ignored; the atom revision |
| deviations | none | README row and `docs/quality.md` (declared) |
| stops | none | none |
| tool calls | 70 | 41 |
| max context | 159k | 95k |
| cost (API prices) | $3.07 | $0.70 |

The builder's `check-reports` also ignores the validator's exit code 2.
A crashed validator still shows up as a differing report, so the failure is
not silent.

## Chunk 10: queue entry kinds

### Mechanical checks

- `go test ./internal/sim` and `go test ./internal/save` pass at the merge
  `55466356`, for both arms. The senior was tested at `4b55dbb` +
  `c10-senior.patch`.
- **No kind encoded in `seq`.** A grep finds no `seqContract`, `hardwareSeq`,
  `len(...)` offset, `announce:` or `offerPush:` in non-test `internal/sim`.
  - Builder: hardware entries have `seq` 0 and keep `gen` as the listing
    order. An offer push's `seq` is the offer's index.
  - Senior: the listing order moved from `gen` to `seq`.
- **Test files.**
  - Builder: `hardware_test.go`, `renewal_test.go` and `queue_order_test.go`
    changed, entry literals and describe helpers only. No assertion or
    expected order changed. It kept `class` on the entry, so `sim_test.go`
    is untouched.
  - Senior: the same three plus `sim_test.go` (the sort test's literals),
    also mechanical.
- **Revisions (atoms).** Neither arm edited the atoms; both leave them to
  the wave sync.

### Mutations against the existing tests (sim + save packages)

| mutation | builder | senior |
|---|---|---|
| M2: announcement after its event (last key flipped) | caught (`TestSameTickOrder/an_event_and_its_own_announcement`) | caught (same) |
| Rank swap, ticket ↔ delivery (hardware) | **not caught** | **not caught** |
| Rank swap, event (+ announcement) ↔ offer push | caught (`.../event,_announcement_and_offer_push`) | caught (same) |

Goldens (`save`) caught none of the three in either arm. The ticket/delivery
order is pinned by no test, in either arm: that is a gap in chunk 2's
same-tick test, not in either chunk 10.

### Unknown-kind default

- **Senior.** An `entryKind` missing from `entryKinds` (in practice the zero
  kind) reads `{class 0, rank 0}` and sorts before everything with no error.
  A kind past the array panics. The senior flagged this in its wave log and
  proposed a gate test.
- **Builder.** It has no table, so a declared kind cannot be missing a rank
  (the rank is the kind's value). The equivalent silent default is the zero
  `kind`: an entry literal that omits `kind:`.
  - It ranks 0, first in its class, with no error.
  - `applyDue` then dispatches it by fall-through: a box completion in
    `classCompletion`, `fire()` in `classEvent`, billing/batch in
    `classBilling`.
  - Because the entry keeps `class` and `kind` separately, a class/kind
    mismatch (for example `class: classEvent, kind: kindPower`) is also
    accepted silently.
  - `isHardware` depends on the hardware kinds staying contiguous.
- **Can it occur?** Not today, in either arm: every non-test entry literal
  sets its kind.
- **Did the builder say so?** No. Its report flags the `rank()` special case
  for announcements and the contiguity of `isHardware`, but not the
  zero-kind or mismatch default.

### Comparison

| | senior | builder |
|---|---|---|
| chunk checks | pass; quality-chunk ok; bench within noise | pass; lint, quality-chunk ok; bench first-server only, no M0 |
| goldens / same-tick unchanged | yes | yes |
| kind in seq | none | none |
| test changes mechanical | yes | yes |
| M2 / rank swaps caught | 2 of 3 | 2 of 3, the same |
| silent default | present (zero/missing kind → class 0), **flagged** | present (zero kind → rank 0, fall-through dispatch; class/kind mismatch possible), **not flagged** |
| other findings | listing order gen → seq; bench notes | `rank()` sharing; `isHardware` contiguity; a first draft that reused kind values was caught by a test and fixed |
| deviations | 6 extra files (entry literals), declared | the same 6 extra files, declared |
| stops | none | none |
| tool calls | 67 | 47 |
| max context | 126k | 73k |
| cost (API prices) | $2.62 | $0.66 |

## Cost

Builder figures come from `scripts/token-report.py` on the two subagent
transcripts, all `claude-sonnet-5-5`. Tool calls were counted from
`tool_use` blocks.

| | senior c2 | builder c2 | senior c10 | builder c10 |
|---|---|---|---|---|
| tool calls | 70 | 41 | 67 | 47 |
| API calls | — | 40 | — | 48 |
| max context | 159k | 95.3k | 126k | 72.6k |
| tokens in / out | — | 2.8M / 20.2k | 6.2M / 39k | 2.4M / 25.1k |
| cost | $3.07 | $0.70 | $2.62 | $0.66 |

Over both chunks the builder costs $1.36 against $5.69 for the senior,
about 24%, at roughly 60% of the context.

## Blind review

Reviewer, blind (key held outside the trial folder: X = senior, Y = builder).
Both OKAY: the order is identical to the base for every pair that can share
a tick (read, not run); no assertion or behaviour changed in either.
**X (senior) slightly better:** the class is derived from the kind through
one table, so the two cannot disagree; one place lists each kind's class and
rank, clearer for the extraction chunks. Its weak spot: a kind without a row
sorts as class 0 silently (it flagged this; wave 2's gate added a test).
Y (builder): class and kind stored side by side with no check that they
agree; kind 0 is a working value an unchanged test depends on; `isHardware`
relies on contiguous kinds. Two weak spots to X's one, neither reported.

## Verdict (applied 2026-12-15)

Under the rule fixed in advance: the builder missed the silent default the
senior flagged, and the blind review ranks its version slightly below the
senior's. **Keep senior-executor up front for chunks that reorder side
effects or carry ordering invariants.** The margin is small: chunk 2 was a
tie (same 8 of 11 mutations caught), chunk 10 a slight senior edge in
sturdiness and self-report, at about 4× the cost ($3.07 vs $0.70, $2.62 vs
$0.66) and 1.3–1.7× the peak context. For guard/test-writing chunks like
chunk 2 the senior bought nothing here.

## Provisional verdict

- **What matches.**
  - On every mechanical measure the builder matches the senior. The c2
    guards catch the same 8 of 11 mutations, and the same three slip
    through both sweeps.
  - The c10 checks, goldens and same-tick test pass unchanged in both arms.
    Neither encodes a kind in `seq`, and the test edits are mechanical.
  - The c10 mutations are caught identically.
  - Neither arm stopped.
  - The builder costs about a quarter as much.
- **Where the rule bites.** The rule's second bullet names one specific
  miss: "misses the silent default the senior flagged in chunk 10". The
  builder's version has an equivalent silent default (the zero kind sorts
  first and dispatches by fall-through, and a class/kind mismatch is
  accepted). It cannot occur in today's code, and the builder did not flag
  it.
- **Strict reading of the rule:** keep senior up front for chunks that
  reorder side effects. The builder's c2 report also raised a real issue
  the senior missed (the `engine` field in `check-reports` at the release
  gate), but the rule does not credit that.
- **What waits on the blind review.** The exactness of the order and any
  hidden defaults in the c10 diffs beyond the one above. If the reviewer
  finds the zero-kind default in X and Y equally grave and nothing else
  separates them, the only difference left is whether it was flagged. That
  is the case to argue as "mixed" (rerun chunk 14 or 16) rather than a
  clean keep-senior.
