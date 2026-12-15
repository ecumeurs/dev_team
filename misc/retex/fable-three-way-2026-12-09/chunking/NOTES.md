# Chunking study — working notes (2026-12-10)

Goal: rethink how build plans cut chunks so owners stay small and cheap, with a
deterministic tool to estimate, check and (next) propose plans. Started from the
A vs C finding that A's extra spend was mostly fresh context per delegate.

## Findings so far

- **A vs C v0.2 cost** (analysis/A-vs-C.md §5): A 309M reads vs C ~72M.
  Coding 205M (11 coding-leaders, each rebuilding ~200k) vs C's main thread 66M;
  design/intent roles 71M vs 6M (25 ux-critic calls, 5 rounds on D101).
- **A v0.2 chunk 11 (365k peak)**: one owner built both split halves (11a, 11b),
  14 new files; read ~200k before its first edit (whole frontend files, Go
  backend, generated types; pack only 18k); own output ~154k (thinking ~95k);
  auto-compacted at ~341k -> 92k.
- **Tool calibration, 161 chunks** (arch_gm v0.1–v0.3, db_audit_gm v1.1–v1.3,
  infinite_flow v3.3, v3.4, v4.0, v4.1; data/sample.json):
  - Context at first edit ≈ constant 124k (sd ~35k), whatever the chunk.
    Breakdown: turn-1 system+tools 34k, harness listings 11k, own
    thinking/text 13k, tool inputs 4k, command output 11k, search 8k, code
    27k (listed 12k, unlisted 8k), documents 12k. Plan/brief can cut ~10–35k.
  - Resumed owners pay ~70% of the fixed start again.
  - Carry between halves by the same owner = 100%: a lane costs
    fixed + Σ variable parts.
  - Variable part (peak − first edit) poorly predicted at plan time (pooled
    R² 0.25; peak R² 0.22); projects disagree.
  - Plans' file lists unreliable: touched/listed median 1.2–2.4, 4.3
    (infinite_flow v4.0), 11 (db_audit v1.3); one chunk 228 vs 5.
  - Hubs: db_audit `tools/gm/model.py` (128k tok) read by 24 owners;
    infinite_flow build-plan-model.md read by 16 owners.
- **Turn-1 context by agent type** (A transcripts): coding-leader 32.9k
  (37 KB prompt, all tools), coding-executor 22.8k, ux-critic 20.8k,
  reviewer 11.4k (Read, Bash). -> tool set + prompt size drive the baseline.
- **Trial re-cuts** (fresh spec-writers, trial skill):
  - v0.2 waves 3–4 at f2f277a -> commit 0b1b048 on `recut-v0.2`
    (data/base-v0.2): A's 7 chunks -> 12 chunks, 8 lanes, 2 waves; peaks
    185–221k, lanes 259–271k.
  - v0.3 from scratch at b6d2e9c -> commit 138bf3e on `recut-v0.3`
    (data/base-v0.3): 38 chunks, 9 waves, 32 lanes (A: 22 chunks, 6 waves,
    ~27 coding-leaders in practice).
  - Verdict: file caps over-fragment; more owners × 124k fixed = more cost,
    more waves = more gates. **Size by owner (lane) budget, not by chunk.**
  - Tool/skill issues they hit: stubs counted as whole new files; a Changes
    path created by an earlier chunk flagged "does not exist"; shared lists
    treated as conflicts (model exempts them); Interfaces can't name a
    surface the plan creates, nor part of a file; "same file -> same lane"
    rule set v0.3's wave count; lanes cap at 2 chunks with fixed 124k;
    dropped chunks shown as wave None.

## In flight

- **Slim chunk-builder replay of A's v0.2 chunk 13**, headless, started
  ~late 12-10. Agent def: `dev_team/.claude/agents/chunk-builder.md`
  (untracked, project-scoped; Read/Edit/Write/Bash, short chunk-mode
  prompt); JSON copy `chunking/chunk-builder-agents.json`. Command run in
  `data/trial-c13` (clone at f3582b1, branch trial-c13):
  `claude -p "<brief file>" --agents chunk-builder-agents.json --agent
  chunk-builder --tools Read,Edit,Write,Bash --strict-mcp-config
  --permission-mode auto --output-format stream-json --verbose`.
  Output: `chunking/trial-c13.stream.jsonl`; transcript
  `~/.claude/projects/-home-bastien-work-fable-experiment-chunking-data-trial-c13/dfdbeab0-c719-4931-8250-c4beecab191a.jsonl`.
  Brief: `chunking/trial-brief13.txt` (A's brief13, branch/merge lines adapted).
  Baseline to beat (A's coding-leader, agent ac5411c2f): 115 turns, first
  edit 166k, peak 260k, reads 20.6M, output 87k, 22 min; A's commit 791acc8
  (merge 886b731). Headless main session still lists skills as slash
  commands. A subagent rerun is now possible: `chunk-builder` became
  available as an Agent type in the session.
  To do when done: measure turn-1, first edit, peak, reads, output, turns
  (tool `actual`/`intake` or scratchpad peak.py), check chunk checks pass,
  compare diff with 791acc8.

## Result: slim chunk-builder replay of chunk 13 (done 2026-12-10)

| | A coding-leader | slim chunk-builder |
|---|---|---|
| turn-1 context | 32.9k | 7.1k |
| first edit | 166k | 128k |
| peak | 260k | 188k |
| cache reads | 20.6M | 8.3M |
| output | 87k | 63k |
| messages | 115 | 71 |
| duration | 22 min | 10.5 min ($4.42) |
| diff | 12 files, +1996 | 11 files, +2050 (be66064) |

Checks reported passing (lint, 121 unit tests touched, E2E parity+act on
Chromium+Firefox); I reran lint (clean) and full vitest (299/299). One
partial: alert condition shown raw in resize dialog. Before the first edit it
read ~169 KB of code (13 reads) + ~81 KB of search output (19 calls): reading,
not harness, is now the bulk of the 128k. Caveats: n=1; headless main session
(--agent), not a subagent; f3582b1 is the wave state at A's merge, slightly
later than A's start. Headless thinking not visible in transcript.

## Round 3 (owner said "ok", 2026-12-10) — in flight

- Inventory format: `inventory-format.md` (items with Refs, Done when,
  Creates/Stubs/Changes/Shared/Interfaces, Depends on, Affinity, Size).
- Agent: tool fixes (stubs, created-by-earlier, shared lists, Interfaces by
  chunk/partial file, dropped, same-file rule = same lane or later wave) +
  `propose` (objectives cost/duration/balanced, κ, budget, start 128k,
  wave overhead 400k default, cache-read model), unit tests, README.
- spec-writer: v0.3 inventory in data/base-v0.3, branch inv-v0.3 at b6d2e9c,
  file `specs/versions/v0.3/inventory.md`.
- Backend replay: slim builder on A's v0.3 chunk 6 in data/trial-c6
  (branch trial-c6 at 749b47c = fork point of chunk branch 8e37c74; brief
  `trial-brief6.txt`; stream `trial-c6.stream.jsonl`). A's figures: 116
  turns, first edit 148k, peak 242k, reads 19.3M, output 82.5k, 18 min;
  diff 41 files +1961/-38.
- **Chunk 6 replay done**: slim builder 86 msgs, turn1 7.3k, first edit
  97k, peak 187k, reads 10.1M, output 67k, 11.5 min, $4.83; commit 1f52217,
  36 files +1831/-43; checks reported passing (lint-go, go test, golden,
  make generate clean, validator diff identical); I reran `go test ./...`:
  pass. Spec-silent choices listed in its report (warning code name,
  reputation save timing; "days running" read as calendar days).
- **Inventory done**: a9d3f28 on inv-v0.3, 89 items (38 S, 47 M, 4 L),
  26 shared lists; encode.go/decode.go changed by ~15 items (ordered, not
  shared); I69–I71 are game-master/playtest work. Format gaps: globs,
  ordered shared lists, owner kind field, Regenerates, small-touch mark.
  Forwarded to the tool agent.
- **Tool round 3 done** (agent report): fixes in place, both trial plans
  check clean; `propose` added (12 greedy starts + local search, objectives,
  reads model R² 0.91 given true own work, 0.21 from S/M/L); 10 unit tests;
  outputs in data/propose/. Real inventory: cost 32 owners/17 waves/492M,
  duration 47/20/491M, balanced 53/20/486M, caps 14/8 32/17/459M. A actual
  v0.3: 25 owners, 6 waves, 403M reads (coding-leader, 22 chunks).
  Inventory own work sums ~2.8M (S/M/L medians are whole-chunk medians,
  summed per item, no saving) vs A's actual 2.2M: the projection is biased
  against fine slicing. Reads model says carrying context ~= a fresh
  owner's start, so lanes are token-neutral; their value is coherence and
  fewer hand-offs. 17+ waves is the real problem (owner stops at each wave).
- Then: run propose on the inventory, compare A's plan / trial re-cut /
  proposals; measure chunk 6 replay.

## Next (agreed direction, not started)

1. Read the replay result; if fixed start drops to ~90k, 3-chunk lanes fit.
2. Fix the tool issues above (Stubs field, created-by-earlier-chunk,
   shared-list exemption, Interfaces by chunk ID / partial file, dropped).
3. Trial skill: size by owner budget (fixed + Σ variable ≤ ~280k, target
   ~150k own work per owner); file caps only a per-chunk safety;
   "same file: same lane or wait", shared lists exempt.
4. **Owner's idea: the tool proposes the plan.** spec-writer writes a
   work-item inventory (slices with spec/design refs, Done when, Creates /
   Changes / Interfaces, Depends on, affinity tags); tool `propose` packs
   items -> chunks -> lanes -> waves under constraints (owner budget, deps,
   file rules, κ, new-file cap, affinity) and objectives (least cost =
   fewest owners and waves; shortest duration at κ; mix), prints 2–3
   alternatives with projected figures; owner picks; spec-writer writes
   the text; tool checks. Test: v0.3 inventory at b6d2e9c, compare A's
   plan, trial re-cut, and proposals.
5. Later: the per-chunk fixed cost also argues for a slim chunk agent in
   dev_team (and possibly headless `claude -p --agent` launches by the
   wave driver).

## Files

- `tool/chunk-cost.py` (+ README): commands `map`, `plan` (with `check`,
  `--coeffs`, `--carry`), `actual`, `intake`, `calibrate` (`--sample`).
- `data/`: clones `arch_gm`, `base-v0.2`, `base-v0.3`, `trial-c13`;
  `sample.json`; `coeffs.json` (A only), `coeffs-v2.json` (pooled);
  `intake-*.txt`, `calibration-*.txt`, `plan-A-*.txt`, `lanes-A-v2.txt`,
  `actual-*.txt`; `cache/`; `transcripts/` (A extracted).
- `skill/SKILL.md`: trial build-plan-authoring (sizing, Interfaces,
  Creates/Changes, measure step, lanes, model changes).

## Related, outside this folder

- dev_team commit 2062fcc (pushed): prompt-audit fixes, Gated mode replaced
  by stop at wave/milestone end, coordination-leader uses HANDOVER.md.
- /goal research: don't replace wave-execution; one goal per wave with a
  deterministic Stop-hook gate; trial not scheduled (owner: "not yet").
- Possible retirement of coordination-leader (owner never uses it): offered,
  not decided.

## Adopted in dev_team (commit d43c947, not pushed, 2026-12-10)

- `chunk-builder` agent (both ports; OpenCode on gpt-5.6-sol), dispatched
  by wave-execution; coding-leader chunk mode kept for chunks needing
  helper agents.
- Chunk template: Files -> Creates / Stubs / Changes / Shared / Interfaces;
  `Shared lists:` in the deltas; split rule at projected peak > 250k or
  > ~5 new source files. No lanes (token-neutral).
- `chunk-cost` installed (~/.local/bin, scripts/chunk-cost.py), coeffs in
  references/chunk-cost-coeffs.json, `--split-peak` flag added; tests in
  tests/test_chunk_cost.py. doc-get knows the new fields.
- build-plan-authoring: map first, measure step (8) before lint/approval.
- propose shelved (experimental in the tool).

## Reviewer: deferred until after v0.4 (owner, 2026-12-10)

v0.4 tests chunk-builder alone; reviewer change comes after, not together.
Proposed then: per-chunk `reviewer` after each merge (background, blocking
items only, fixes by coding-executor before the wave gate), per-area pass at
the release gate. Model question open: local qwen2.5-coder:14b on the
remote RTX 3060 (16–32k context, no tools: mechanical checks only) vs
reviewer on Sonnet vs Opus; test on the chunk 13 / chunk 6 replay diffs
(data/trial-c13 be66064, data/trial-c6 1f52217). Deterministic checks
belong to the quality-gate TODO.
