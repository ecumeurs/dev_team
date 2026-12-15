# Experiment report

Written when the run was cut short by its token budget: both stages are
on `main`, but stage 1's last steps and the reports' detail are thinner
than planned. What was not checked is said as such. Defaults taken
instead of questions are in [ASSUMPTIONS.md](ASSUMPTIONS.md); those the
UI agents took are listed below and are not yet copied there.

## Stage 1: v0.2, the browser UI

### Built

- Chunks 11 to 16 (waves 3 and 4): the game screen and the speed control,
  the map and the notices strip, box details and actions, the Costs and
  Customers tabs, alert rules and firing alerts, the result and the end
  of a game. Each chunk was built by a subagent in its own worktree and
  merged on `main`.
- Chunk 17a: the game image builds the UI (`Dockerfile` `web` stage) and
  serves it; `make image-check` passed (image 17.4 MB, UI 236K).
- Chunk 17b, in part: `web/tests/e2e/whole-game.spec.ts` (the first
  scenario played in the browser, skipped unless `WHOLE_GAME_URL` is
  set) and README's "Play in the browser".

### Checks

- On the tree that holds every v0.2 chunk and v0.3 (branch `v0.3` at
  `958f1db`): `make lint` passed, `make test` passed (493 UI unit tests,
  all Go packages), `make e2e` passed (156 passed, 6 skipped, Chromium
  and Firefox).
- `main` after its last three commits (the whole-game spec, a helper
  change in `web/tests/e2e/game.ts`, the merge of v0.3) was **not** run
  again through `make lint`, `make test`, `make e2e`.
- One flake reported by the chunk 15 agent: `parity.spec.ts:107` on
  Firefox failed once under heavy machine load, and passed afterwards.

### Not done

- The whole-game browser run passed on Chromium and Firefox (both
  crashes answered, the game won, 10 minutes) against a local
  `bin/archgm serve --scenarios scenarios`, before the merge of v0.3;
  it was not run on the game image. It is not wired
  into `make whole-game` / `tools/image-check.sh`, nor into
  `.github/workflows/whole-game.yml`; `CLAUDE.md`'s commands are
  unchanged.
- Release-gate automated items not run: `make golden`, `make whole-game`,
  the performance targets (x10,000 follow, the 14-day history draw,
  first load; the map's M2 figure), the bundle-size figure against the
  1 MiB limit, the release notes
  (`specs/versions/v0.2/release-notes.md`), the build plan's chunk
  statuses (still "planned" for 11 to 17), the atoms' post-task sync.
- Chunk 18 (the playtest's cost) was outside the task (chunks 11 to 17).
- Out of scope, as the task said, **not done**: G9 (CI on GitHub), G10
  (a first-time player), G11 (the owner's review), G13 (the Node patch),
  H1 and H2 (the projected and screen-reader hand checks).

### Open problems

- The resize dialog's alert rows show the condition in words only, not
  the observed value and hold line.
- No E2E plays a real lost game to its result.
- Broad `.seg-control` locators in older specs were narrowed case by
  case; a new segmented control may break them again.

### Assumptions taken by the UI agents

- The speed label reads "x1000"; the UI reads `GET /v1/games` for a
  stopped game's status.
- Map nodes get their accessible names from visually hidden text, not
  `aria-label` (axe's label-in-name rule). A test scenario
  `ui-sudden-crash` was added.
- Alerts: the rule id is sent as typed and the server judges it; a
  request with no answer re-reads the rules and is never resent; counts
  read "N customers"; the strip's live region sits beside the strip.
- The game store now re-reads the rules on an `alert_set` action
  message, and passes on an alert message the rules read already holds.

## Stage 2: v0.3, customers and business, in depth

### Built

- Spec: `specs/versions/v0.3/master-spec.md`, 25 lexicon terms, 18 draft
  atoms, the game master's tuning notes.
- Engine: per-segment kinds (self-serve, contract with renewals and
  invoices), endpoint mix, peak-end remembered satisfaction, patience,
  Bass-diffusion acquisition, payroll and pending payments, support
  tickets, social-media posts and refunds as signals, reputation,
  marketing pushes, `when` and background events, offers
  (opportunities) with requirements, effects and added objectives.
- Offers and answers through the session, replay, HTTP API
  (`GET`/`POST /v1/games/{id}/offers`), stream, CLI (`game offers`,
  `game answer`) and the validator (multi-segment, new warnings).
- Scenario `scenarios/growing-pains` and a golden case
  `testdata/golden/customers-and-business`.
- UI: the Offers tab (accept with confirmation, decline), segment kinds,
  next renewal and signals in the Customers tab, pending payments and
  payroll in the Costs tab, the twelve new notice kinds, new objectives
  and refusals in words, offers and signals in the result, glossary
  terms; test scenario `ui-v03`, `web/tests/e2e/v03.spec.ts`.

### Checks

- As above: lint, unit tests and browser tests passed on the `v0.3`
  branch with all of v0.2 inside. v0.1 scenarios' golden replays are
  bit-identical.

### Skipped or weak

- The UI agent was stopped before its own final report: its work was
  checked by the test suite only, not read line by line, and its
  defaults are not listed.
- No design handoff exists for the v0.3 screens; they follow the v0.2
  tabs' look.
- `growing-pains` was validated and its reference line wins, but no
  blind playtest was run. Its validation carries the expected warning
  `offer_never_made`.
- `docs/roadmap.md` and `specs/README.md` do not yet mark v0.3 as built;
  the v0.3 atoms are DRAFT.
- Unverified claim in the spec: a contract segment's default acquisition
  model is `steady_rate`.

## Housekeeping

- Nothing was pushed. Branch `v0.3` and the worktrees under
  `.worktrees/` and `.claude/worktrees/` remain; they can be removed.
