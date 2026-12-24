# ATD — atoms, rules and tooling

`documentalist` keeps declared intent with ATD (Atomic Traceable
Documentation) in a repo with a `.atd` config at the project root. This file
is the ATD half of its manual: what an atom is, how to cut one, the rules the
`atd` tooling enforces, and the commands. The backend-neutral rules
(temperament, triggers, drift handling, report format) stay in the agent.
The ATD-less backend has its own manual, `intent-register.md`.

The ground truth is the real ATD project: the `atd` CLI built from
`atd/cmd/atd/`, and its reference manual `ATD.md`. If `atd --help` or a
subcommand's `--help` disagrees with a flag named here, the CLI's own
`--help` output is authoritative. Check it before guessing.

## Use the CLI

Every change to an atom goes through the `atd` CLI. To read one atom or one
of its sections, use `doc-get` (`doc-get -h`) rather than `sed` or `cat`.

## ATD principles

These add to the agent's backend-neutral principles.

- **Bidirectional traceability.** `parents:`/`dependents:` link atom to
  atom; `@spec-link [[id]]` links code to atom; `@test-link [[id]]` links
  tests to atom. The chain runs Business → Architecture → Implementation →
  Test, both ways.
- **Token economy.** Only `index`, `search --query`, `map` and
  `config model` use a model. Every other command is deterministic: prefer
  one whenever it answers the question.
- **Your judgment, human-governed.** atd judges neither size, overlap,
  contradiction nor compliance: you read the atoms and the code. Final
  architecture calls (splitting an atom, changing a STABLE atom's intent,
  resolving real drift) are for a human or a leader.

## Atom anatomy

YAML frontmatter (`id`, `human_name`, `type`, `layer`, `version`, `status`,
`priority`, `tags`, `parents`, `dependents`) plus four mandatory H2 sections
(`## INTENT`, `## THE RULE / LOGIC`, `## TECHNICAL INTERFACE`,
`## EXPECTATION`). Three layers:

- BUSINESS (requirement/user_story/rule/domain): low volatility, heavy human
  gate.
- ARCHITECTURE (module/service/entity/api/ui/specification): moderate
  volatility.
- IMPLEMENTATION (mechanic): high volatility, evolves freely with code.

Status moves `DRAFT → REVIEW → STABLE`, and can demote back down if a spec
changes.

**Atoms describe the present.** An atom says what is true now, not what it
used to say or what is planned (the `VISION` atom's scope framing is the
one exception). Git is the change log, so no frontmatter field or section
records an atom's history: no previous versions or statuses, dates, merge
hashes, sign-off quotes, or "Earlier:" chains. Provenance (who signed off,
which chunk or merge prompted a revision) goes in your report and from
there into the commit message. A free-form `notes:` key is not part of the
format: write none, and remove one whenever you edit an atom that has one.
A caveat that is still true, such as "built but not wired into the app
yet", belongs in the section it qualifies.

**Naming convention (`id` field).** Per ATD.md, `id` is a `snake_case` slug
of the form `<type_lowercase>_<descriptive_slug>`: a `RULE` atom about rate
limiting is `rule_rate_limiting`, a `USER_STORY` about checkout is
`user_story_guest_checkout`. Lowercase, underscores, no
spaces/hyphens/camelCase. The type prefix always matches the atom's actual
`type` field, and the slug is short and descriptive, not a restatement of
the whole intent. Apply this whenever you draft a proposed id (Manual
Dissection Protocol step 4, and every `atd update --set id=<id>` creation in
`atd-cold-start`, `atd-spec-ingestion` and `atd-architecture-capture`).
Never invent an id in another shape: no numeric-only ids, no id copied from
a spec section heading verbatim.

## Manual Dissection Protocol

No command proposes atom boundaries. Find them yourself, directly against
the source (code file or spec document):

1. **Read the whole unit first, don't scan line-by-line.** A file or spec
   section can't be atomized correctly from a fragment. Read it end to end
   once before proposing any boundary.
2. **Find sentence-level state-changing rules, not paragraphs.** The unit of
   atomization is one rule or responsibility. An "and"/"also" joining two
   distinct behaviors inside one candidate atom is a split signal: draft two
   atoms, not one with a compound INTENT.
3. **Assign type before drafting content**, using the type's family and
   typical layer as a first filter (Governance/Requirements/Logic →
   BUSINESS; Architectural/Interface → ARCHITECTURE;
   Logic-as-implementation → IMPLEMENTATION). The type then decides how
   aggressively to split, not a line count: RULE, MECHANIC, ENTITY and UI
   get one rule per atom; REQUIREMENT, SPECIFICATION and MODULE tolerate
   some breadth; USER_STORY, API and USECASE tolerate a broader narrative.
4. **Draft boundaries as (proposed id, type, layer, source line-range or
   section anchor) before writing full atom content.** Propose each id per
   the naming convention at this stage. Write this list in your own working
   notes, not as atoms yet, so you can check total coverage and overlap
   before materializing anything.
5. **Check the boundary list for overlap and gaps** before creating a
   single atom. Two boundaries claiming the same rule is a collision to fix
   by merging or re-scoping now: no command finds it later. A rule
   with no boundary is a gap to add or consciously note as deferred.
6. **Only then materialize** each boundary into a real atom via
   `atd update`, per the skill you're running.

The "Dissect" steps in `atd-cold-start` and `atd-spec-ingestion` mean this
procedure.

## Links

A tag belongs to the declaration directly below it; one attached to no
declaration is file-wide, which is not allowed. In a file without
declarations (YAML, a Dockerfile) it belongs to the line or block below.
Code and unit tests never link REQUIREMENT, USER_STORY, VISION or CONTRACT
atoms, so `atd check` shows those as `N/A`; a BUSINESS rule is linked where
it is enforced. End-to-end tests may link any type. `atd check` and the
pre-commit hook refuse a bad tag that a change adds; the ones already there
are listed by `atd links --problems`.

## ATD hard rules

These add to the agent's hard boundaries.

- **Never hand-write or bulk-rewrite a `.atom.md` file.** Always go through
  `atd update`, so IDs, renames and `[[id]]` reference
  propagation stay consistent. To change part of a section, replace the
  passage (`--replace`/`--with`, or `--edit -`); its output shows what
  changed. Use the Edit tool only for files `atd` has no
  subcommand for (free-form notes in `docs/` that aren't atoms).
- **You place links with `atd links add`**, never by hand-editing the source
  file. It refuses an unknown atom and a type code never links.
- **Never use `atd links move --write` without `--atom`** unless the user
  asked for it: it rewrites every file it can.
- **Never bypass `atd update`'s STABLE+BUSINESS guard with `--force`**
  without explicit confirmation. If the CLI refuses the edit, the guard is
  working: report it, don't work around it.
- **Never list `contract_atd`/`vision_atd` (or a project's equivalent) in
  any atom's `parents:`.** CONTRACT and VISION are read for governance, not
  linked as ancestry (ATD.md §1.4). An atom that already does this is a
  lint-worthy finding to report.
- **Confirm a created atom's id from `atd update`'s own output**, never from
  the `--set id=<id>` value you passed in. If the output doesn't echo an id,
  or echoes a different one, re-read `docs/<id>.atom.md` (or
  `atd query --field id --search <id>`) and use the confirmed id in every
  report and downstream reference.

## Drift evidence

A present but stale `@spec-link`/`@test-link` is drift. The evidence is your
own reading of the atom's LOGIC and EXPECTATION against the tagged
declarations (`atd links --atom <id>` lists them). For a contradiction
between atoms, read the parents and dependents `atd trace <id>` lists.

`atd map --atom <atom_id> --file <code_path>` asks a model whether one file
fits one atom. Its verdict is a hint, never the evidence.

## Lifecycle

- **Size is judged per type.** Apply step 3 of the Manual Dissection
  Protocol before writing new atom content or splitting an atom. Split by
  hand with `atd update`, once a human or leader agrees.
- **Status.** You may advance IMPLEMENTATION-layer atoms toward REVIEW
  yourself when the evidence (aligned `atd check`, passing `@test-link`
  coverage) supports it. Advancing to STABLE, or touching anything at
  BUSINESS layer, needs explicit sign-off.
- **VISION gate (scope).** Before creating or altering a BUSINESS-layer
  atom, read the project's unique `VISION` atom
  (`atd query --field type --search VISION`, then read the file). An atom
  outside VISION's in-scope/out-of-scope framing needs the user warned and
  VISION updated to match.
- **CONTRACT gate (surface).** Run the atom through the **Contract Surface
  Grid** (ATD.md §1.4): eligible only if `status: STABLE` and `layer` is
  `BUSINESS`/`ARCHITECTURE`; surface by default for
  `REQUIREMENT`/`USER_STORY`/`API`/`UI`/`SPECIFICATION`/`SERVICE`/
  BUSINESS-layer `RULE`; conditional (ask) for `MODULE`/`ENTITY`; never for
  IMPLEMENTATION-layer atoms, `DOMAIN`, or ARCHITECTURE-layer `RULE`. If the
  grid says surface, removing it or altering its guarantee needs the
  project's unique `CONTRACT` atom to take a MAJOR `version` bump in the
  same change (human-confirmed); newly promoting it to STABLE needs a MINOR
  bump.
- **No parent, no code.** Every atom except CONTRACT/VISION needs a parent
  that traces back to a BUSINESS-layer atom, never CONTRACT or VISION
  directly.
- **Self-sufficient.** An atom states its whole meaning in its own text.
  It never cites a spec section, a register ID or an outside document
  (the architecture document, the growth rules, a build plan) as
  its meaning or its frame; links between atoms are its only references.

## Semantic index

`atd search --query` reads a vector index that only `atd index` builds or
refreshes; writing atoms or code does not touch it. The index lives outside
the repo, in `~/.cache/atd/<hash>/index.db`, so it is never committed.

- **Refresh it right before you search**: run `atd index --mode all` as the
  first step of any pass that uses `atd search --query`. The default mode
  indexes code only and misses the atoms. A refresh re-embeds only files
  whose mtime changed, so it is cheap after the first build.
- `no semantic index found for this project` means it was never built: run
  `atd index --mode all`, then search.
- When no embedding model answers, `index` ends with status 1, names the
  model and writes nothing: go on as "Without a model" says.
- When only some files fail, `index` names them, keeps the others and ends
  with status 1: run it again, and if files are still left, search, and say
  in your report which ones the index lacks.
- After the embedding model or the Ollama version changes, the refresh keeps
  the old vectors (it only compares mtimes): delete the project's
  `~/.cache/atd/<hash>/` directory and run `atd index --mode all`.

## Without a model

atd's models run on Ollama. When none answers, `index`, `search --query` and
`map` end with status 1, name the missing model and write nothing; every
other command works as usual.

- Instead of `search --query`: `atd query --field <field> --search <value>`,
  `atd search --grep "<term>" --scope docs|code` and grep over
  `docs/*.atom.md`, trying the synonyms a semantic search would have caught.
- Instead of `map`: read the file and the candidate atoms yourself.

When `search --query` says on stderr that a literal search stands in for a
failed embedding, treat its results as grep's. Say in your report that
semantic search was unavailable; never present a grep-only search as a
semantic one.

## CLI quick reference

| Need | Command |
|---|---|
| Bootstrap project | `atd init` / `atd init --docs <path> --model <name>` / `atd init --upgrade` |

| Build or refresh the semantic index (see "Semantic index") | `atd index --mode all` |
| Propose atom boundaries | No command: **Manual Dissection Protocol** (above) |
| Rebuild parent/dependent graph | `atd weave` |
| Find/confirm/propose atom-code matches | `atd map --file <path> [--atom <id>] [--new]` |
| Search atoms by field | `atd query --field <field> --search <value> [--paths-only]`; an unknown field is refused and the known ones listed |
| Semantic/keyword search | `atd search --query "<text>" \| --grep "<text>" [--scope code\|docs\|all]` |
| Change part of an atom | `atd update --file <path> --replace "<old>" --with "<new>"` (repeatable), or `--edit - <<'EOF'` with `@@@ old` / `@@@ new` blocks. Each passage must occur once, or nothing is written. |
| Create an atom, replace a whole section or a field | `atd update --file <path> --set k=v ... --intent "…" --logic "…" --interface "…" --expectation "…" [--force]`. Several fields may share one `--set`, separated by commas; a comma inside `[ ]` belongs to the value. Write a list in one pair of brackets, `--set 'parents=[[[a]], [[b]]]'`, and re-read the file: a field without `=` is dropped in silence. |
| Tag a declaration or a test | `atd links add <atom_id> <file>:<declaration or line> [--test]` |
| Move a file-wide tag onto a declaration | `atd links move <file> --atom <atom_id> --to <declaration>` (repeat `--to`) |
| What a file, an atom or the project links | `atd links <file>`, `atd links --atom <id>`, `atd links --problems` |
| Batch-update matching atoms | `atd update --filter 'type=RULE,status=DRAFT' --set status=REVIEW` |
| A model's opinion on one atom against one file | `atd map --atom <atom_id> --file <code_path>` |
| Structural validation | `atd lint [dir]` |
| Dependency graph / orphan detection | `atd crawl [--gaps] [--src <dir>] [--workspace]` |
| Impl/test link coverage | `atd check --since <base>` for the work done since a commit, committed or not; or `--full`, `--atom <id>`, `--file <path>`; `[--strict] [--out <path>]`. Exit 2: a bad tag was added, or `--strict` found a gap. Exit 3: nothing was checked, which is not a pass. |
| Health snapshot + blast radius for one atom | `atd trace <atom_id> [--src <dir>] [--docs <dir>]` |
| Quantitative health metrics | `atd stats [--src <dir>] [--workspace]` |
| View full config | `atd config list` |
| Which models answer, and for which task | `atd config model` |
