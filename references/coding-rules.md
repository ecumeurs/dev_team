# Coding rules (the owner's defaults)

The owner's default rules for code on every project. They are not
applied from here: each project reviews them at its inception, with the
owner, and keeps its own copy in its instructions (`CLAUDE.md` /
`AGENTS.md`, a "Coding rules" section), adapted to its languages. That
copy is the authority on the project; this file is where a new project
starts from. "Soft" means a smoke alarm: break it when splitting would
cost more than it saves (a 601-line file is not a drama), and say why.

## Size and shape

- Functions: at most 200 lines (soft). Nesting: at most 5 levels (soft);
  split the function before going deeper.
- Files: at most 600 lines (soft); past 800, a refactor candidate.
- One file, one job. Line count is a proxy; the number of concepts is the
  measure. A file that parses, validates, persists and renders the same
  type is four files.
- Measure the unit, not only the file. Where a language spreads one type
  over many files (Go's methods in sibling files, partial classes), the
  limits apply to the type and the package too: a type with 600 methods
  in 40 small files breaks the rules as surely as one 6,000-line file.

## Responsibility

- One package (module) = one sentence. If its purpose needs "and" or
  "also", split it.
- Dependencies flow one way: higher levels import lower ones, never the
  reverse. A cycle that "wants" to happen is fixed by pushing the shared
  piece down.
- No god object. A type with more than about 10 methods on unrelated
  concerns is split: compose smaller types, or move a concern with its own
  state into its own package behind a typed handle. Quick check: group
  the methods by responsibility; three or more groups of four or more
  methods each are separate types.
- A feature's state lives with the feature, not as fields and flags
  accumulated on a core type.
- Interfaces are defined by the code that consumes them, with only the
  methods it needs. No interface "for future flexibility" without a
  consumer.

## Extension

- Kinds are typed, not strings. An object type, a mode or a status is an
  enum (a named type with declared constants), never a bare string or int
  compared by name across the code.
- A new kind is one new object. It implements the kind's interface and
  registers itself in one central registry; nothing else is edited to add
  it. If it grows complex, it gets its own package. Behaviour that is a
  switch on the kind's name, repeated in several places, is a registry or
  an interface method waiting to be written.
- God switch test: a `switch` of five or more cases that each delegate to
  a separate function becomes a registry. Three cases is fine; ten is a
  refactor.
- Registries hold stateless definitions; state is passed in, never held
  by a registered entry.
- The UI follows the same rules: it renders a kind from what the registry
  says about it (group, label, order), not from lists of kind names
  hard-coded per component.

## Duplication

- DRY where it matters: logic, rules, formats and conversions have one
  implementation. Before writing a helper, search for an existing one and
  extend it if it is close. Two copies that must change together are a
  bug waiting for the first change.
- Accidental resemblance is not duplication: two pieces of code that look
  alike but change for different reasons stay apart.

## Errors and types

- Crash early, fail loud: no silent defaults, no catch-all fallback, no
  swallowed error. A clear refusal at the boundary beats undefined
  behaviour downstream.
- No untyped values (`any`, `interface{}`, `map[string]any`) outside a
  serialization boundary.
- Every public function says what it is for.

## Construction

- Constructors stay thin: validate, assign, return. Anything that opens
  files or connects goes in a method named for it (`Open`, `Connect`).
- Settings fixed at construction are options of the constructor, not
  setters; a setter is for state that must change at run time.

## Tests

- Testing is not optional: every feature gets at least its working-path
  test, and the edge cases that real use will hit.
- Tests drive code through its public surface. A test that reaches into
  private fields pins the implementation and breaks on every refactor.
- A bug is reproduced as a failing test before it is fixed.

## Adopting the rules on a project

At a project's inception (its first spec), `spec-writer` goes through this
file with the owner and writes the project's "Coding rules" section into
its instructions: which rules hold, with what limits, per language, and
what the language changes (Go: limits on types and packages as well as
files; a component framework: limits per component).

Every rule a tool can decide the same way each time gets a check in the
project's quality gate: function and file length, nesting, methods per
type, fields per struct, package size, forbidden imports, string
comparisons on kind names where an enum exists. The section lists each
rule as checked (the command) or reviewed (by eye). Building the checks
is the first chunk of the version's build plan, ahead of any feature
chunk, so every later chunk runs against them. A soft limit warns and
names the offender; a firm one fails. On a project that already breaks
them, the check starts from the current offenders as a baseline that may
only shrink, and the version's refactor work shrinks it.

A project that predates this file gets the same review when its next
version's spec starts.
