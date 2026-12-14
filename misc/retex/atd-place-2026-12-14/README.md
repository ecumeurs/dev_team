# Retex: `atd place` and link-tag placement (2026-12-14)

Paused on 2026-12-14, to resume later. The owner's rule: no file-wide
`@spec-link` / `@test-link`; each tag sits on the declaration it covers, and
placement is a tool's job, never an LLM check in agent prompts.

## State left behind

- `~/work/atd`, branch `feat/atd-place` (unmerged, unpushed): command
  `atd place`, pre-commit hook extension, `.atd` `place` block, atoms
  `service_atd_place`, `specification_atd_link_placement`,
  `service_atd_precommit_hook` (DRAFT), placement rules in ATD.md /
  CLAUDE.md / AGENTS.md, remote Ollama switched to Tailscale (15cbf80).
- `~/work/atd` stash "WIP coverage scorer for atd place": unfinished,
  unreviewed coverage scorer (agent stopped mid-run).
- Installed `~/.local/bin/atd` rebuilt from main (no `place`); prints
  "revision: unknown" until rebuilt with `compile_tools.sh`.
- arch_gm and dev_team unchanged by this work.
- Data here: `sample30.txt` (30 spec-links from arch_gm `internal/` at
  dc30d7e, seed 14) and `labels.json` (blind hand labels: declarations each
  tag belongs on, confidence, reason).

## Owner rulings

1. No file-wide tags, MODULE/ENTITY/API included.
2. REQUIREMENT, USER_STORY, VISION, CONTRACT never in code or unit tests;
   business RULEs stay, at their validation point; e2e tests may link any
   type.
3. E2E test-links per `test()`; a single-test e2e file may keep them
   file-wide.
4. No chat LLM in placement (deterministic signals, embeddings at most).

## Measurements (arch_gm)

- Placement today: 1,126 of 1,154 spec-links file-wide; all 251 web
  test-links file-wide; Go test-links 1,632 of 1,719 on their test.
- Tag targets: 66% of code tags point at BUSINESS atoms (RULEs are BUSINESS
  in arch_gm: 368 RULE, 449 BUSINESS vs 138 ARCHITECTURE atoms); ~350 point
  at REQUIREMENTs; 14–21% of Go test-links would be refused.
- Go test-links stripped and re-placed: embeddings top-1 76%, top-3 91%;
  embeddings + llama3.2 pick 70% (llama overrode ~7 correct top-1s);
  lexical name match 48% right / 28% no signal / 24% wrong.
- Spec-links, 6 hand-checked (llama3.2, local CPU): 1/6 right, embeddings
  4/6. Coverage of an atom's linked tests narrows candidates (satisfaction.go:
  rules out `Adequacy`, keeps `Minute`/`Remembered`) but constructors need a
  specificity weight and some pairs stay tied. Never measured on the 30.
- Labels: 16/30 belong on several declarations (up to 8); ~6/30 are in the
  wrong file (1 matches nothing, 5 enforced mostly elsewhere); 1 already
  placed.
- Speed: ~12 s per tag with llama3.2 on local CPU.

## Problems with the tool

- Accuracy below what an unattended writer needs: a wrong placement looks
  right, worse than a visible file-wide tag.
- Chat model adds nothing; its confidence is uncalibrated (almost always
  1.0), so no threshold separates safe from guessed.
- One atom often spans several declarations; some tags belong in another
  file; some tests don't show their atom in name or body.
- Hook dilemma: auto-write risks silent errors, blocking sends the fix back
  to an agent, warning lets the backlog grow.
- Slow for a hook; coverage needs test runs; cloud sessions have no Ollama;
  TS has no per-test coverage and comment-parsing gaps (one-line `/* */`,
  empty `/** */` left behind, Vue script-block comment).
- An unmerged branch build ended up installed as `~/.local/bin/atd`.

## Problems with atd's maturity

- atd contradicts itself: its atoms put a RULE's link at the validation
  point, but `atd update --spec-link`, the only sanctioned writer, prepends
  to the file top.
- Links are read per file (regex over the whole file): `atd check` / `trace`
  cannot see placement, so nothing flagged the 97%.
- Ollama dependency is fragile: hosts hard-coded in every project `.atd`
  (~90 still on 192.168.1.10), vector drift across Ollama versions, no Ollama
  in cloud sessions, a 3B default model.
- Known defects carried as `*_known_defects_test.go` (map link
  recommendation, congruence, audit); `make verify` tripwire fails on an
  untracked file; upsilon's ISS-168 and bad atom statuses pending.

## Problems with how dev_team uses atd

- Thin architecture layer: code links skip from business rules to code,
  and REQUIREMENTs land in unit tests.
- No placement rule in `references/atd-atoms.md`; builders tag the file
  top by habit, including atoms that belong elsewhere.
- No one checks links: documentalist's post-task sync completes missing
  tags but checks neither placement nor fitness; no reviewer or hook does.
- atd's gaps get patched by prompt rules for an LLM documentalist instead
  of by deterministic tooling.
- dev_team's atd text and atd's behaviour are kept in step by hand.

## Suggested order when resuming

1. Decide which atoms may appear in code and whether code links require an
   ARCHITECTURE layer (documentalist / spec-writer question).
2. Make atd deterministic about links: write on a named declaration
   (`atd update --symbol`), read links per declaration, check placement and
   excluded types in the hook. No LLM.
3. Shrink team prompts to "link what you implement"; drop by-hand tag
   completion from documentalist.
4. Only then, backfill existing tags (coverage + embeddings, reviewed as a
   diff), measured against `labels.json` first.
