# Baseline of the 5.5 team, to compare with 5.6

arch_gm v0.5.2, waves 1–10 (2026-12-15 to 2026-12-21): the last work done
wholly on Opus 5.5 and Sonnet 5.5. The agents moved to 5.6 on 2026-12-21 in the
evening (commit 0520d9c). Prices are the same, so a cost difference is a token
difference.

Source: `agent-stats wave <n> --release v0.5.2 --json`, run from arch_gm
(API list prices), the models stamped on the transcripts, and
`specs/versions/v0.5.2/wave-log.md`.

## Totals

10 waves, 131 agents (drivers included), $244.97, $24.50 per wave (range
$15.59–$39.07).

| role | model | agents | cost | $/agent | calls/agent | tokens in/agent | out/agent | median ctx | max ctx |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| senior-executor | Opus | 17 | $90.82 | 5.34 | 89 | 13.6M | 77k | 198k | 313k |
| chunk-builder | Sonnet | 26 | $44.93 | 1.73 | 72 | 8.4M | 54k | 130k | 314k |
| driver | Opus | 11 | $42.52 | 3.87 | 51 | 8.0M | 43k | 173k | 238k |
| spec-writer | Opus | 33 | $27.92 | 0.85 | 20 | 1.3M | 12k | 70k | 131k |
| architect | Opus | 15 | $26.05 | 1.74 | 42 | 3.6M | 25k | 120k | 155k |
| documentalist | Sonnet | 24 | $10.67 | 0.44 | 23 | 1.4M | 13k | 82k | 108k |
| coding-executor | Sonnet | 5 | $2.05 | 0.41 | 32 | 1.5M | 12k | 65k | 76k |

| wave | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| cost | $27.77 | $21.35 | $15.59 | $20.68 | $20.98 | $28.66 | $24.17 | $39.07 | $25.22 | $21.49 |

## Per chunk

| chunks built only by | chunks | mean | median | range | $/100 added code+test lines |
|---|---:|---:|---:|---:|---:|
| chunk-builder | 22 | $1.81 | $1.44 | 0.29–5.11 | 0.16 |
| chunk-builder, waves 7–10 only | 12 | $2.23 | $1.76 | 0.40–4.67 | |
| senior-executor (chunk 6, a probe, left out) | 10 | $7.06 | | 2.38–10.00 | 0.84 |

- The senior/builder gap is mostly the work, not the model: the plan gives the
  senior the chunks with ordering or save-state risk.
- v0.5.2 moves existing code into packages, so $/100 lines is low. Don't set it
  against v0.5's $0.70.
- The $3.69 senior fix of chunk 11b's tick slowdown is in wave 4's total, not
  in the chunk.

## Quality

- Report goldens identical at all 10 gates, no re-record.
- Mechanical checks green with no commit on the wave branch: 6 of 10 (waves 1,
  2, 3, 5, 6, 7). Wave 4 needed a coverage-method fix; wave 8 a complexity
  split, a silent default made to panic, and baseline entries; waves 9 and 10
  baseline entries only.
- Architect's gate verdict: DRIFT 5 of 10 (waves 1, 4, 7, 9, 10). Several were
  plan gaps, not builder errors (wave 7's F1).
- Builder chunks handed to a senior: 3 in wave 1 (3, 4, 5) and 11b's 12 % tick
  slowdown. None in waves 5–10.
- Contexts over 300k: 3 (senior 15 is 301k, senior 14 313k, builder 23 314k).
- Open when wave 10 merged: the bench is past 5 % over M0 (first-server 347 →
  378 ns, v04-reference 1108 → 1261), measured on a loaded machine; the idle
  re-measure was dropped by the owner for a new batch of measurements after
  wave 11. Measure f31bf677 (wave 10's merge, the last all-5.5 code) beside
  wave 11's head there, or a 5.6 chunk can be blamed for a 5.5 slowdown.

## Comparing 5.6

- **Wave 11 is mixed.** Its preflight, plan corrections, reviews and architect
  estimate ran on 5.5, and so does its driver (session a586fd0e, started 19:43
  UTC on 2026-12-21). Agents started from 19:52 UTC run on 5.6, every chunk
  builder included.
  Compare wave 11 by role and by chunk, never by its total.
- `agent-stats` doesn't show the model: read `message.model` in the transcripts.
- Compare its builder chunks with the "waves 7–10 only" row. The range is
  0.40–4.67, so two or three chunks can show a break, not a 10–20 % change.
  Give it two or three more waves before a verdict on cost.
- Signals that don't need volume: gate fixes, golden changes, architect DRIFT
  traced to a builder, stops and questions (Opus 5.6 can be over-cautious),
  details missing from builder reports (Sonnet 5.6), contexts over 300k.

## First look at 5.6 (2026-12-22, provisional)

The sample is still small, so the owner draws no conclusion yet. Transcripts
from 2026-12-15 to 2026-12-22 13:16 UTC, in arch_gm, db_audit_gm and
retro-hamsters-ds, sorted by the model stamped on each turn. Every wave driver
was still on Opus 5.5, so no wave is all-5.6.

| chunks built only by chunk-builder | chunks | median | range | median ctx |
|---|---:|---:|---:|---:|
| 5.5, all three projects | 61 | $1.10 | 0.15–5.63 | 102k |
| 5.6, all three projects | 13 | $1.33 | 0.30–4.32 | 151k |
| 5.5, arch_gm waves 7–10 | 12 | $1.76 | 0.40–4.67 | 157k |
| 5.6, arch_gm waves 11–12 | 5 | $2.00 | 0.44–2.86 | 216k |

- Cost: no difference that can be told apart from the 5.5 range, in any role.
- Way of working, in nearly every role: more tool calls per turn (builders 1.04
  → 1.38, architects 1.04 → 2.59), more output per turn, larger contexts
  (architect median 100k → 244k).
- Quality: no 5.6 chunk handed to a senior, no golden moved, two chunks fixed
  after merging. Four of the 13 had not been through a wave gate.
- To watch: chunks over 1,100 added lines, median $2.67 and 257k of context on
  5.6 (5 chunks) against $1.31 and 126k on 5.5 (13, some of them cheap moves).
- arch_gm's first-server slowdown: about 8 points of wave 11's 9.9 % were
  already in wave 10's code, built on 5.5.
- `opus` resolves by Claude Code version: 2.1.353 gives Opus 5.5, 2.1.354 and
  later Opus 5.6. `/clear` keeps the old process; quit and restart `claude`.

Look again after two or three waves with a 5.6 driver.
