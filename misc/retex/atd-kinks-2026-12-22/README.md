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
