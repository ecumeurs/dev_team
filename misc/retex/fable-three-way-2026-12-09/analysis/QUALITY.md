# Code quality by tools, six commits

Written 2026-12-10. Every figure below comes from one tool set at pinned
versions, run the same way on each commit: no reading, no judgment. The
gate (`make quality`, `docs/quality.md`) is on the `quality-gate` branch
of C's repo (`~/work/arch_gm_fable_team`, from `10f0474`) and of the A
clone `quality/arch_gm_A` (from `a9c08e6`, never pushed: the live repo is
untouched). For each commit here, the gate's files from that branch were
laid over the commit in a fresh worktree (`quality/wt/<commit>`); the
reports are `evidence/<run>/quality/<commit>.json`, the start's under
`evidence/start/`.

**Tools:** go1.27.5; golangci-lint 2.15.0 (errcheck without `fmt.Fprint*`,
govet, ineffassign, staticcheck, unused, dupl, gocyclo > 15); deadcode
(x/tools v0.53.0, `-test`); `go test -cover`; ESLint 10.16.0 with
eslint-plugin-vue 10.13.0 `flat/recommended` (layout rules off: Prettier
owns them) and `complexity` > 15; knip 6.50.0 (tests count as users);
vitest 5.1.2 + @vitest/coverage-v8 5.1.2 over `web/src`; jscpd 5.4.3 over
non-test Go and `web/src`. Each tool version is at least 7 days old (the
project's `min-release-age`). OSV (cve-watch, osv-scanner on the Go
binaries and the resolved npm tree): no known vulnerability.

All tests passed at every commit. E2E was not run (a live run shares the
ports). `*` A's `a9c08e6` is v0.3 in progress, not final.

Cells: absolute (delta from `f2f277a`) · per 1k non-test lines (Go figures
per 1k Go code lines, web figures per 1k `web/src` lines, clones per 1k of
both). Lines are non-blank lines in tracked files; generated files out.

| | start `f2f277a` | A v0.2 `108fb81` | A v0.3* `a9c08e6` | B v0.2 `3f14df2` | B v0.3 `be70323` | C v0.2 `10f0474` |
|---|---|---|---|---|---|---|
| **Size (non-blank lines)** | | | | | | |
| Go code | 23,044 | 23,078 (+34) | 33,641 (+10,597) | 23,044 (±0) | 27,665 (+4,621) | 23,050 (+6) |
| Web code (`web/src`) | 4,918 | 13,211 (+8,293) | 15,577 (+10,659) | 13,504 (+8,586) | 14,790 (+9,872) | 11,846 (+6,928) |
| Non-test code, total | 27,962 | 36,289 (+8,327) | 49,218 (+21,256) | 36,548 (+8,586) | 42,455 (+14,493) | 34,896 (+6,934) |
| Go tests | 19,369 | 19,540 (+171) | 27,978 (+8,609) | 19,369 (±0) | 19,989 (+620) | 19,703 (+334) |
| Web unit tests | 2,850 | 6,241 (+3,391) | 8,696 (+5,846) | 6,752 (+3,902) | 7,607 (+4,757) | 3,132 (+282) |
| Web E2E tests (+ fixtures, measure) | 701 | 3,709 (+3,008) | 4,361 (+3,660) | 3,706 (+3,005) | 4,107 (+3,406) | 1,895 (+1,194) |
| Go tests passed | 782 | 790 (+8) | 1,108 (+326) | 782 (±0) | 796 (+14) | 798 (+16) |
| Web unit tests passed | 221 | 396 (+175) | 517 (+296) | 451 (+230) | 493 (+272) | 244 (+23) |
| **Go (per 1k Go code lines)** | | | | | | |
| golangci-lint errcheck | 38 · 1.65 | 39 (+1) · 1.69 | 39 (+1) · 1.16 | 38 (±0) · 1.65 | 38 (±0) · 1.37 | 38 (±0) · 1.65 |
| golangci-lint staticcheck | 5 · 0.22 | 5 (±0) · 0.22 | 7 (+2) · 0.21 | 5 (±0) · 0.22 | 5 (±0) · 0.18 | 5 (±0) · 0.22 |
| golangci-lint unused | 3 · 0.13 | 3 (±0) · 0.13 | 1 (−2) · 0.03 | 3 (±0) · 0.13 | 1 (−2) · 0.04 | 3 (±0) · 0.13 |
| golangci-lint ineffassign | 1 · 0.04 | 1 (±0) · 0.04 | 1 (±0) · 0.03 | 1 (±0) · 0.04 | 2 (+1) · 0.07 | 1 (±0) · 0.04 |
| govet, dupl | 0 | 0 (±0) | 0 (±0) | 0 (±0) | 0 (±0) | 0 (±0) |
| Functions over complexity 15 (gocyclo) | 32 · 1.39 | 32 (±0) · 1.39 | 51 (+19) · 1.52 | 32 (±0) · 1.39 | 46 (+14) · 1.66 | 32 (±0) · 1.39 |
| Dead functions (deadcode -test) | 4 · 0.17 | 4 (±0) · 0.17 | 2 (−2) · 0.06 | 4 (±0) · 0.17 | 2 (−2) · 0.07 | 4 (±0) · 0.17 |
| Coverage, total % | 87.1 | 87.1 (±0) | 86 (−1.1) | 87.1 (±0) | 78 (−9.1) | 87.1 (±0) |
| **Web (per 1k web code lines)** | | | | | | |
| ESLint vue/* rules (flat/recommended) | 0 · 0.00 | 7 (+7) · 0.53 | 8 (+8) · 0.51 | 12 (+12) · 0.89 | 12 (+12) · 0.81 | 0 (±0) · 0.00 |
| Functions over complexity 15 (ESLint) | 5 · 1.02 | 12 (+7) · 0.91 | 15 (+10) · 0.96 | 9 (+4) · 0.67 | 11 (+6) · 0.74 | 12 (+7) · 1.01 |
| knip unused exports | 17 · 3.46 | 20 (+3) · 1.51 | 20 (+3) · 1.28 | 24 (+7) · 1.78 | 30 (+13) · 2.03 | 18 (+1) · 1.52 |
| knip unused types | 15 · 3.05 | 13 (−2) · 0.98 | 13 (−2) · 0.83 | 17 (+2) · 1.26 | 17 (+2) · 1.15 | 14 (−1) · 1.18 |
| knip unused files | 0 | 1 (+1) | 1 (+1) | 0 (±0) | 0 (±0) | 0 (±0) |
| Unit coverage, lines % | 84.65 | 72.61 (−12.04) | 77.62 (−7.03) | 79.24 (−5.41) | 81.4 (−3.25) | 46.86 (−37.79) |
| Unit coverage, branches % | 72.72 | 58.72 (−14) | 65.09 (−7.63) | 68.16 (−4.56) | 69.64 (−3.08) | 33.1 (−39.62) |
| **Duplication, jscpd (per 1k non-test code lines)** | | | | | | |
| Duplicated lines % | 1.74 | 1.5 (−0.24) | 1.3 (−0.44) | 1.43 (−0.31) | 1.52 (−0.22) | 1.43 (−0.31) |
| Clones | 31 · 1.11 | 48 (+17) · 1.32 | 58 (+27) · 1.18 | 43 (+12) · 1.18 | 57 (+26) · 1.34 | 38 (+7) · 1.09 |

| Go coverage % by package (moved > 0.5) | start | A v0.2 | A v0.3* | B v0.2 | B v0.3 | C v0.2 |
|---|---|---|---|---|---|---|
| `internal/avail` | 97.6 | 97.6 | 97.8 | 97.6 | 86.3 | 97.6 |
| `internal/cli` | 81.9 | 81.9 | 81.6 | 81.9 | 76.4 | 81.9 |
| `internal/client` | 59.6 | 59.6 | 59.6 | 59.6 | 57.5 | 59.6 |
| `internal/content` | 96.9 | 96.9 | 84.1 | 96.9 | 81.6 | 96.9 |
| `internal/customers` | 98.3 | 98.3 | 61.8 | 98.3 | 94.9 | 98.3 |
| `internal/flow` | 94.9 | 94.9 | 96.4 | 94.9 | 88.9 | 94.9 |
| `internal/httpapi` | 88.1 | 88.1 | 88.3 | 88.1 | 86.4 | 88.2 |
| `internal/ledger` | 86.3 | 86.3 | 94.2 | 86.3 | 82.6 | 86.3 |
| `internal/registry` | 94.4 | 94.4 | 82 | 94.4 | 94.4 | 94.4 |
| `internal/scenario` | 91.7 | 91.7 | 91.1 | 91.7 | 81.4 | 91.7 |
| `internal/session` | 86.7 | 86.7 | 87.3 | 86.7 | 86.7 | 86.9 |
| `internal/sim` | 90.9 | 90.9 | 88.2 | 90.9 | 59.2 | 90.9 |
| `internal/validate` | 74.8 | 74.8 | 79.7 | 74.8 | 72.9 | 74.8 |
| `internal/view` | 86.8 | 86.8 | 82.2 | 86.8 | 67 | 86.8 |

Go coverage per package counts only the package's own tests: code that a
golden or whole-game test in another package runs is not counted.

## What differs, and the analysts' claims

1. **A's heavier tests: confirmed against C, but B tested as much as A.** In v0.2 A added 3,391 web unit-test lines and 3,008 E2E lines for 8,293 lines of UI; C added 282 and 1,194 for 6,928. Web unit coverage fell from 84.7% at the start to 72.6% in A and 46.9% in C. B, outside A-vs-C's scope, added 3,902 unit lines and kept 79.2%, the best of the three.
2. **C weakened two checks: not visible to these tools.** Both (A6 `map.spec.ts`, A8 `home.spec.ts`) are E2E assertions made weaker; no tool here measures assertion strength, and E2E was not run. The tools show a larger fact behind the same pattern: C's new UI code is mostly untested at the unit level.
3. **Code shape is similar, as A-vs-C says.** Functions over complexity 15 per 1k web lines: A 0.91, B 0.67, C 1.01, start 1.02. C has the single worst function (`notices.ts` `wording`, 64; A's `word` 22, B's `worded` 24).
4. **Lint is near clean everywhere.** The Go lint figures barely move in v0.2 (no run touched much Go). Vue `flat/recommended` finds 7 issues in A, 12 in B (attribute order), none in C.
5. **Dead code:** B leaves the most unused exports (+7 at v0.2, +13 at v0.3); A and C +1 to +3. Each run's v0.3 work removed two dead Go functions.
6. **Duplication** fell in all three (new code less duplicated than the Go base): 1.30–1.52% against 1.74%; no difference worth reading.
7. **v0.3 (A unfinished):** A added 10,597 Go lines with 8,609 Go test lines, total Go coverage 86.0% (`customers` 61.8%, the per-package caveat above); B added 4,621 with 620, and Go coverage fell to 78.0% (`sim` 59.2%, `view` 67%).
8. **The ratchet, had it run from `f2f277a`:** every run would have failed on web coverage, C by 38 points; at v0.3 also on Go coverage, A in 6 packages and B in 12. The gate would have forced the test debt into a logged decision rather than an analyst's reading.
9. **Complexity in Go** rose with v0.3 in both A (+19, 1.52 per 1k) and B (+14, 1.66 per 1k): B adds complex functions faster per line.
