# What gets in the way of using atd (2026-12-22)

Measured on the Claude Code transcripts kept on this machine (from
2026-11-22): 267 documentalist runs, 2,305 `atd` calls. Input for a free
Fable session that fixes three things in atd. The owner set the limit at
three, tag placement among them.

## The three

| | What happens | Measured |
|---|---|---|
| Tag placement | Tags are written and read per file | 1,126 of 1,154 arch_gm code tags at the top of the file (`../atd-place-2026-12-14/`) |
| `atd check` scope | Plain `atd check` sees only unstaged changes, then exits 0 on "No atoms found" | 33 syncs saw 260 of 3,748 atoms linked from the changed code. Counted per file, so file-wide tags inflate the total |
| Partial edits | A section can only be replaced whole | 370 extract-and-patch calls in 131 of 267 runs |

No missing link was found to have reached `main` because of the second: the
measured harm is false assurance and manual work.

## Just missed

- The semantic index starts empty in every worktree: 20 of 52 searches
  failed, and 33 index runs took 1,905 s.
- `--set "tags=[a, b]"` writes `[a` and reports success: 8 malformed atoms
  in arch_gm.

## Works, keep

`atd update` as the only writer, the guard on STABLE business atoms (13 real
refusals), `lint` (about 31 runs showed real errors), `weave`, `check --full`
and `--atom`, and everything working offline.

## Ours, fixed in the prompts

The post-task sync called plain `atd check` its primary tool and ran `atd
audit` (113 calls, 6,330 s, 196 of 323 atoms called bloated, no split that
followed from it). The manual gave a `--spec-link` syntax that always fails
(41 of 91 calls), and said to prefer an MCP server documentalist can't reach.

## Unused in that month

`assemble`, `compare`, `congruence`, `continue`, `fix`, `heatmap`,
`reconcile`, `roadmap`, `serve`, `webui`, and every MCP tool. OpenCode and
cloud sessions were not checked. The Fable run leaves them alone.

## The run

- `~/work/atd_fable/atd`: clone of atd `main` (0916d77), push disabled, team
  agents and skills denied in `.claude/settings.local.json`. `make -C atd
  verify` passed before the start (67 s).
- `~/work/atd_fable/fixtures`: clones of arch_gm and retro-hamsters-ds, the
  commits to replay, and 20 of the 30 labelled tags.
- `heldout10.json`: the other 10 labels, for scoring. Fable is not told of
  them. `fable-brief.md` is the brief as given.

## Judging it

Replay `syncscope.txt`'s commits; write a tag on a named declaration in each
language, move the code, see whether the link follows; plant a file-wide tag,
an excluded type and an unknown ID; edit two passages of one atom, then a
missing and a repeated one; run the old and new `check --full` on both
fixtures; score any tag mover on the held-out labels; read its notes against
its code. Then `project-catch`.

## Result (2026-12-22)

Fable built it in two rounds, nine commits (94c6461 to 2b058cf), now on
atd's local `main`. The second round closed two gaps found here: the first
declaration of a file could not be tagged, and `check --since` ignored
removed links. At the owner's request it also wrote readers for TS/JS, PHP
and C/C++. Its own notes: `FABLE_NOTES.md` in atd.

Checked independently, with no network where it matters:

- **Tags:** right declaration in the eight languages tried; moves, renames and
  header comments give no false result; the hook refuses all three kinds of
  bad tag.
- **Check:** on the 26 replayed syncs, from their real base, `--whole-files`
  finds every valid linked atom (3,623; the one left over is a tag naming no
  atom). The default finds 3,173, since it goes by changed declaration.
- **Edits:** 150 of 150 on real atoms byte-exact; missing, repeated and
  half-wrong edits write nothing.
- **Readers against tree-sitter:** own PHP 3,973 of 3,973, PHP libraries 1,388
  of 1,407, TypeScript 2,238 of 2,241, JavaScript 650 of 670, C 1,874 of
  1,875, own C++ 98 of 98, library C++ at least 1,257 of 1,600. No inserted
  tag was found on a wrong declaration; the misses fall back to the
  enclosing one, or to file-wide.
- **Regressions:** no atom lost coverage on arch_gm, retro-hamsters-ds,
  infinite_flow and startup_2.
- **Moving old tags:** 2 of 20 labels, none of the 10 held out, none wrong. It
  moves a tag only when the file has one candidate.

Open: `typedef struct ui_list { … }` with function-pointer members is shown
under a member's name; `--set` still cuts a list at its first comma.

## Switching over

Do these together, between two arch_gm waves:

1. Build and install atd from its `main`.
2. Merge the prompt changes (branch `atd-new-commands`).
3. `atd init --upgrade` in each active project, for the new pre-commit hook.
   Look at the existing hook first: it is overwritten.
4. Plain `atd check` now exits 3 on a clean tree, so change its callers:
   `atd:check` in infinite_flow and infinite-flow-lib `package.json`, and
   `make check` in writer. `atd check --full` keeps the old exit 0.
