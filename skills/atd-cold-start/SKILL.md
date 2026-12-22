---
name: atd-cold-start
description: Use when documentalist is pointed at a codebase with little or no ATD coverage and needs to extract an initial honest draft of docs/*.atom.md from the existing implementation (ATD trigger A, cold-start onboarding).
---

# ATD Cold-Start Extraction

Code is the source of truth; your job is to produce an honest first draft of
`docs/`, not a complete one. If the product itself was never settled (the
core agent instructions, "Entries encode decided state"), do steps 2 and 4,
then report the candidate behaviours, each with its file and any note that
explains it, and stop: create no atom, and don't run `atd init`.

If `.atd` and atoms already exist, extend them over the uncovered areas
rather than starting again. An inventory the invoker gives you replaces the
search in step 2.

1. **Bootstrap if needed.** Check for `.atd` at the project root. If absent:
   `atd init` (or `atd init --docs <path>` / `atd init --model <name>` for
   non-default layout). It overwrites `.git/hooks/pre-commit`: when the
   project has one, stop and ask first. `atd init` also installs the ATD
   pre-commit hook and the
   `req_tech_debt_backlog` escape-hatch atom — don't fight either; they
   exist so day-to-day work isn't blocked by imperfect ancestry. Then add
   the `## Declared intent` section to the project instructions (see the core
   agent instructions).
2. **Find where behaviour enters.** List the entry points before reading
   deeply: routes and handlers, CLI commands, public API modules, jobs and
   consumers, UI routes. Read the project's README and docs for its stated
   purpose. Work the areas that carry the most business behaviour first; on
   a large codebase, stop after the first few and report the rest as
   uncovered. Internal tooling (build scripts, dev helpers) gets no atoms.
3. **Index (best-effort).** `atd index --mode all` builds the semantic vector DB. This
   needs a configured embedding provider (Ollama by default); if it's not
   available, skip it and rely on `atd query` / grep instead — don't block
   cold-start on infrastructure that isn't your job to stand up.
4. **Dissect manually.** For each prioritized file, run the Manual
   Dissection Protocol in the ATD manual
   (`~/.local/share/dev_team/references/atd-atoms.md`) to get proposed atom
   boundaries (id, type, line range). Describe what the code does,
   including behaviour that looks like a bug; list each suspected bug in
   your report, with file:line, instead of recording what you guess was
   intended.
5. **Materialize DRAFT atoms,** business atoms first, then the architecture
   that carries them. For each proposed boundary, create the atom
   via `atd update --file docs/<id>.atom.md --set id=<id>
   --set human_name="<name>" --set type=<TYPE>
   --set layer=<LAYER> --set status=DRAFT --set priority=<n> --intent "..."
   --logic "..." --interface "..." --expectation "..."`. An ARCHITECTURE or
   IMPLEMENTATION atom also takes `--set parents=[[<id>]]`: the commit hook
   refuses it without one. Check the type's
   bloat tolerance first with `atd config bloating-factor <TYPE>` — types
   like `RULE`/`MECHANIC` (factor ≥0.7) must stay single-rule; `MODULE`/
   `REQUIREMENT`/`SPECIFICATION` (0.3) and `USER_STORY`/`API`/`USECASE` (0.1)
   tolerate broader narrative. Confirm the id from the command's own output
   before moving on (see the ATD manual's CLI quick reference)
   — don't just assume your proposed id landed.
6. **Weave.** `atd weave` after any batch of new atoms, to populate
   `dependents[]` from `parents:` declarations.
   Then draft the one VISION atom (purpose, in scope, out of scope) from the
   project's stated purpose and what the code evidently does. Create no
   CONTRACT atom: list candidate guarantees in your report. `atd lint`
   reports the missing CONTRACT until a human settles one; say so.
7. **Tag what you extracted from.** For each atom, tag the declarations you
   read it from, and the tests that check it, with `atd links add <id>
   <file>:<declaration>` (`--test` for a test). Tag no others. If the code
   already has file-wide tags, leave them and report how many
   `atd links --problems` lists.
8. **Verify the extraction, don't just dump it.** Run, in order:
   `atd weave`, `atd audit` (bloat + collision detection across the new
   atoms), `atd congruence --target <atom_id>` for any atom whose parents/
   dependents/tag-siblings look suspicious, `atd lint` (structural
   validation — required fields, enum values, broken `[[id]]` references),
   `atd crawl --gaps` (orphan STABLE atoms — shouldn't exist yet since
   everything starts DRAFT, but check anyway), `atd check --full` (atoms
   left without an implementation or tests).
9. **Leave atoms at DRAFT (or REVIEW at most).** Cold-start extraction never
   self-promotes to STABLE. Extracted atoms describe what the code currently
   does, not what's been reviewed and approved as the durable spec — that
   promotion is a human call.
10. **Report** what was extracted, at what confidence, what's still
    uncovered, the suspected bugs and the candidate guarantees (see Output
    format in the core agent instructions).
