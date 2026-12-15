# Archive note (2026-12-15)

Compacted copy of `~/work/fable_experiment` (3.7G) and the B/C clones
`~/work/arch_gm_fable_free`, `~/work/arch_gm_fable_team` (2.1G), all
deleted after this copy. Kept: the design (README.md, briefs), RESULTS.md,
every analysis, the small evidence (commits, tokens, B/C reports and
assumptions), the tools, and the chunking study's notes and summary data.

Dropped, not recoverable: the repo snapshots (`snapshots/`), the quality
checkouts (`quality/`), the per-run reruns and quality outputs
(`evidence/*/rerun`, `evidence/*/quality`, `evidence/C/checkpoint1`,
`evidence/C/interim1`), the test-diff patches, and the chunking study's
raw transcripts and trial repos (`chunking/data/{arch_gm,db_audit_gm,
infinite_flow,transcripts,trial-*,base-*,cache,fixtures,propose}`,
`chunking/trial-*`). Links to those paths in the files here dangle.

Where things ended up: the verdict is in `analysis/COMPARISON.md` and
`analysis/A-vs-C.md`; chunk-builder and `chunk-cost` were adopted into
dev_team (commit d43c947), so the live tool is `scripts/chunk-cost.py`,
not the study's copy.

Start with `RESULTS.md`, then `analysis/COMPARISON.md`.
