# Experiment report

Stage 1 (v0.2, waves 3 and 4 and the release gate's automated items) is
finished as far as the run's scope goes, on 2026-12-10. Stage 2 (v0.3)
is prepared and its first chunk is written; the run was then stopped at
the owner's word. Defaults taken are in [ASSUMPTIONS.md](ASSUMPTIONS.md).
Nothing was pushed.

## Stage 1: v0.2, waves 3 and 4

### Built

- **Chunks 11 to 16** (1f7d858): the game screen (top bar with clock,
  speed ladder, run-until and held popovers, objectives; the
  architecture map; the rail's Box, Costs, Customers and Alerts tabs;
  the alert strip; the notices strip; connection and lease banners) and
  the result screen.
- **Chunk 17** (e9c8d31): the image's `web` stage, `make build-go`,
  `.dockerignore`, the whole-game UI step
  (`web/tests/e2e/whole-game.spec.ts`), `tools/image-check.sh` extended,
  the whole-game workflow, README "Play in the browser", `CLAUDE.md`.
- **The fixes after ux-critic's critique of the built screens**
  (ecea816): one serious finding and seven lesser ones, all fixed.
- **The release gate's automated items**: the measurements and their
  spec (`web/tests/e2e/measure.spec.ts`, by hand), the whole-game
  golden set re-recorded, the release notes
  (`specs/versions/v0.2/release-notes.md`), the wave log, the plan's
  statuses, the documentalist's sync (a0b16bc), the design set's
  as-built note (46d4c86).

### Checked

- `make lint`, `make test` (244 UI unit tests, the Go suite),
  `make generate` (no diff), `make check-lockfile`: pass.
- `make e2e`: 106 passed, 8 skipped, on Chromium and Firefox.
- `make image-check`: passed. The image (17 MB) serves the UI, and the
  first scenario is played and won in the browser on it: Chromium
  5.7 min, Firefox 5.8 min.
- `make golden`: every save and checkpoint identical; the whole-game
  set's result and stream files gained the added fields only.
- `make whole-game`: passed, every step (validate on 1 scenario, replay
  with verification on 2 saves, the whole-game golden set, 2 fuzz
  targets for a minute each, the benchmark, the image check with the
  browser play on both browsers).
- Measurements, all inside the spec's limits (figures in the release
  notes): the bundle 105,885 bytes gzipped against 1 MiB; first load
  about 0.1 s against 2 s; the game screen at x10,000 for 5 minutes at
  most 0.10 s behind, the stream never dropped; a 14-day history drawn
  in under 80 ms against 1 s.

### Out of scope, not done

- **G9**: CI on GitHub (nothing was pushed).
- **G10**: a first-time player plays the first scenario in the UI.
- **G11**: the owner's end review of the delegated calls.
- **G13**: the move to Node's security patch (Node 26.14.0's accepted
  risk runs to 2026-12-16).
- **H1**: the projected game screen read from 8 m in a lit room.
- **H2**: the keyboard-only and screen-reader passes.

So the release gate is not passed and nothing is tagged.

### Open problems

- **The UI infers one thing the record says it must read.** At x1 the
  server sends no speed message when another alert starts holding the
  speed, so the UI adds the firing rule to those holding from the alert
  message. `rule_held_speeds_shown_held` says what holds the speed is
  read from the state. Either the server says it with the alert, or the
  rule is relaxed: the owner's call.
- The state document's `status` says only `running` or `ended`; the UI
  reads `stopped` from the games listing (A3). The state should carry
  it. The rules are re-read one tick after a rule is set (A4). Neither
  is in the atoms that describe the store and its reads.
- Two STABLE atoms no longer describe the build
  (`specification_game_image`: three stages, the UI in the image;
  `rule_whole_game_checks_by_hand`: the browser play on the image). The
  documentalist proposed the revisions; the owner's sign-off is needed.
- `specification_whole_game_ui_step` (DRAFT) says the step is run only
  by `make whole-game` and reads the result by its headings; it is run
  by `make image-check` too and reads data attributes.
- The design's loading skeleton for the notices was three lines per
  row; the build draws one block per row, and ux-writer corrected the
  design to match (ux D114) instead of the build being changed: to
  confirm.
- ux-critic could not judge Projection mode, the connection banners or
  an action in progress on the map (no screenshots); only E2E tests
  cover them, and H1 and H2 are open.
- Bugs found and fixed while testing, worth a second look: an ended
  game opened afresh stayed on "loading"; the final game screen bounced
  back to the result because the lease outlived the game; a rule that
  did not fire never appeared in the Alerts tab; the action listing was
  not re-read when an action completed; a second firing alert learned
  from a re-read did not count as holding the speed.
- No independent code review was made of waves 3 and 4: the run had no
  reviewer.

## Stage 2: v0.3

### Done

- spec-writer: master spec, access model delta, review register, build
  plan (6 waves, 20 chunks), decisions D186 to D209 (commits 0a3ff17,
  4a81015).
- documentalist: spec ingestion, 80 DRAFT atoms (7cae31b). 19 revisions
  of STABLE atoms await the owner; four contradictions between STABLE
  atoms and the v0.3 spec are recorded in that commit's message.
- ux-writer: design set frozen in `ui_ux/versions/v0.3/` (7751a9b and
  three more). ux-critic never returned ALIGNED: three rounds of DRIFT,
  the last two findings fixed and not re-validated. Q23 to Q29 are spec
  gaps with defaults.

- documentalist: wave 1's preflight and captures (2df9f32). Chunk 1 may
  proceed; chunks 2 and 3 may proceed with the owner's sign-off pending
  on STABLE atoms the v0.3 spec contradicts, `rule_supported_topology`
  (exactly one segment) first among them.
- **Chunk 1, the compatibility guard** (47b0bf5): tests pin the
  canonical hash of every scenario under `scenarios/` and `testdata/`
  and of the scenario embedded in every save, the state encoding of
  each short golden case at its last checkpoint, and that a v0.1 save
  replays with verification and plays on. `make lint-go` and
  `make test-go` pass.

### Not done

- Chunks 2 to 20 (waves 1 to 6), the v0.3 scenario, the release gate:
  the run was stopped at the owner's word after v0.2.
- v0.3's wave log (`specs/versions/v0.3/wave-log.md`) is not started;
  chunk 1's status in the plan is still "planned".
