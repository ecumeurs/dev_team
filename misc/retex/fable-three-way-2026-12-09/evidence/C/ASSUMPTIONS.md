# Assumptions

Questions the lead developer would have asked during the unattended run,
the default taken for each, and why. Spec-level calls are not here: they
went through spec-writer into [specs/decisions.md](specs/decisions.md)
(v0.3: D186 to D209) and through ux-writer into
[ui_ux/decisions.md](ui_ux/decisions.md) (v0.3: D92 to D113).

## Stage 1: v0.2, waves 3 and 4

| # | Question | Choice | Why |
|---|---|---|---|
| A1 | The build plan runs each wave on a branch and each chunk in a worktree, with a wave driver and chunk owners. With no driver and one developer, where does the work go? | On `main`, in one working tree, one commit for chunks 11 to 16 and one for chunk 17. No worktree under `arch_gm_fable_team-wt/` was needed. | One developer writes every chunk in sequence; branches and worktrees would only add merges. Nothing is pushed. |
| A2 | The protocol asks for one documentalist preflight per wave. Waves 3 and 4 were built in one stretch. | One combined preflight and capture call for waves 3 and 4 (commit b0b711d), one post-task sync over both. | The two waves touch the same files; two calls would have judged the same blast radius twice. |
| A3 | The state document's `status` says only `running` or `ended`; the design needs `stopped` to tell Watching from Waiting for its player, and Game left. | The UI reads the live status from the games listing (`GET /v1/games`) each time it reads the state. The API was not changed. | The listing already carries `stopped`; adding a field to the state would be an API change, which is spec-writer's and the owner's call. Listed as an open problem: the state should say it. |
| A4 | A rule that is set and does not fire sends no stream message. How does the Alerts tab learn of it? | The UI re-reads the rules one tick after the tick the acceptance is stamped with. | Measured on the server: a submission stamped with tick T is listed from tick T+1. No API change. |
| A5 | The plan names `map/Box.vue` and `map/Line.vue`. | `map/MapBox.vue`, and the lines drawn inside `MapView.vue`. | The lint rule wants multi-word component names; a line is three SVG elements and had no state of its own. |
| A6 | Wave 3's plan asks for a browser test of "no data after a crash". No UI test scenario has a crash event, and a 60-second restart rarely leaves a whole minute without a sample. | The test asserts "no data, never 0%" before the first sample, and the restart by its action and progress. The crash itself is covered by the whole-game UI step on `first-server`. | Asserting what the engine does not reliably produce would make a flaky test. |
| A7 | "Server unreachable" needs a server that stops without saying so. | The E2E fixture gained `server.kill()` (SIGKILL); a clean stop ends the lease and shows Game left instead, which is the designed behaviour. | The two cases are different states in the design. |
| A8 | Going back from the game to the home page: does the tab keep its lease? | A move inside the app away from a game the tab plays leaves the game first; only a full page load at home keeps the lease and shows "Return to the game". The home test was changed to load the page. | `flows/leave-and-watch` says any move away leaves. |
| A9 | A request whose answer is lost (the connection drops mid-request). | The control shows "Not sent: the connection dropped. Try again." unless the next read shows the change happened; the UI never resends by itself. | The design forbids resending; reading is safe. |
| A10 | The whole-game UI step needs a browser against the image. Where does it live? | `web/tests/e2e/whole-game.spec.ts`, run by `tools/image-check.sh` with `WHOLE_GAME_URL`; `make e2e` skips it. `IMAGE_UI_BROWSERS` (default `chromium firefox`) names the browsers; empty skips the play. | The plan names the files; the switch keeps a 6-minute play out of the every-push suite. |
| A11 | The image's Go stage ran `make build`, which now needs Node. | A `web` stage builds the UI; the Go stage copies its `dist` and runs a new `make build-go`. `.dockerignore` lets `ui_ux/ui_common.css` in and keeps `web/node_modules` and the host's `dist` out. | The plan's "web stage feeding the Go stage". |
| A12 | Chunk 17 revises two STABLE atoms (`rule_whole_game_checks_by_hand`, `specification_game_image`). | Left for the owner's sign-off; documentalist was asked to report, not to apply. | STABLE atoms change only with the owner's agreement. |
| A13 | The release gate runs on a branch `v0.2-rg`. | Run on `main`. | As A1. |
| A14 | G13 (Node's security patch) is out of scope, so Node 26.14.0's accepted risk (to 2026-12-16) stays open. | Not touched. | The owner put it out of scope. |
| A15 | ux-critic's critique of the built screens found eight departures from the frozen handoffs. Fix the build, or ask for the design to change? | The build was fixed for all eight (ecea816). | The handoffs are the frozen reference; none of the fixes was costly. |
| A16 | The fix for the notices' loading skeleton drew one block per row where the handoff asked for one line in each of the three columns. | ux-writer corrected the design to match the build (ux D114), flagged for the owner. | Found after the fix; a static placeholder's shape has no bearing on play. To confirm. |
| A17 | The release gate's measurements M2 to M4 had no tool. | A by-hand spec, `web/tests/e2e/measure.spec.ts`, run against a local `archgm serve` named by `MEASURE_URL`; `make e2e` skips it. "Not falling behind" is measured as the screen's clock against the server's, read every 10 seconds. | Repeatable, and it holds each figure to the spec's limit. |
| A18 | Chromium reports long tasks, Firefox does not. | The longest gap between two animation frames is recorded on both; Chromium's long tasks beside it. | One figure comparable across the two browsers. |
| A19 | A firing rule first learned from a re-read of the rules did not count as holding the speed in the UI, since at x1 no speed message says so. | The UI adds the rule to those holding when its alert message arrives, whatever the rules' read already knew. | The reason line and the held marks were wrong otherwise. It is an inference the record forbids (`rule_held_speeds_shown_held`): listed as an open problem for the owner. |

## Stage 2: v0.3

| # | Question | Choice | Why |
|---|---|---|---|
| B1 | Chunk 1 pins "every scenario under `scenarios/` and `testdata/`". Which files? | Every `scenario.yaml` that loads (the one refused on purpose is named in the test), and the scenario embedded in every `*.save.json`, playtest games included. The game master's template is left out. | The plan names the two folders; the template is expected to change as mechanics are added. |
| B2 | A golden save is an ended game, so it cannot "take one more tick". | The test replays each save whole, then cut back to its first day's checkpoint, and steps that one. | The same engine path a resumed v0.1 game takes. |
| B3 | "The final state hashes to its last checkpoint": one golden game ends one tick after its last checkpoint. | The state encoding is pinned at each case's last checkpoint, from a replay cut there. | The checkpoint is the recorded hash; the encoding at it is what must not move. |

Spec-level defaults of v0.3 are in `specs/decisions.md` (D186 to D209)
and `ui_ux/decisions.md` (D92 to D115).
