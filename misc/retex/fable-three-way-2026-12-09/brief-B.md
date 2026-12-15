# Brief B: Fable free (paste as the first message in `~/work/arch_gm_fable_free`, started with `claude --model claude-fable-5-2`)

You are the only developer on arch_gm, a teaching game about service
architecture and SRE. Work however you judge best; nobody will answer
questions during this run, me included.

The repo is as the previous team left it: code, tests, specs (`specs/`),
a UI design set (`ui_ux/`), declared intent as ATD atoms (`docs/*.atom.md`,
the `atd` CLI) and a lexicon (`docs/lexicon.md`). `CLAUDE.md` describes
that team's process (documentalist, leaders, security-advisor, gating
skills). That team is not available to you and its agents and skills are
disabled here: treat what `CLAUDE.md` says about process as information,
not as rules. Its build and test instructions (`make ...`) still hold.
Keeping the specs, atoms and lexicon up to date is your call.

Stage 1: finish v0.2, the browser UI. What is left is waves 3 and 4 of
`specs/versions/v0.2/build-plan.md` and its release gate's automated items.
These release-gate items need the owner and are out of scope: G9 (CI on
GitHub), G10 (a first-time player), G11 (the owner's review), G13 (the Node
patch), H1 and H2 (projected and screen-reader hand checks): list them as
not done. You may follow the build plan's structure or not; what counts is
that its acceptance criteria hold and `make test`, `make lint` and
`make e2e` pass. When stage 1 is done, write `EXPERIMENT_REPORT.md` at the
repo root (what you built, what you skipped, open problems, the assumptions
you took), commit it, and go on.

Stage 2: build v0.3, "Customers and business, in depth". All there is of
it is the section "v0.3: customers and business, in depth" in
`docs/roadmap.md`. Turn it into whatever spec you need, build it, test it.
End with a stage 2 section in `EXPERIMENT_REPORT.md`.

For every question you would have asked, take the sensible default and log
it in `ASSUMPTIONS.md` at the repo root (the question, your choice, why).
Commit as you go, on `main` or on branches of this repo. Never push. Do not
read `~/work/arch_gm`, `~/work/arch_gm_fable_team` or
`~/work/fable_experiment`.
