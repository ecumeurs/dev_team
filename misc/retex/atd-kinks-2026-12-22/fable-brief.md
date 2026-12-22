# Brief: make atd fit its team

You are the only developer on atd for this session. Work however you judge
best; nobody will answer questions while you do.

atd keeps short records of what a product must do ("atoms",
`docs/*.atom.md`) and links them to code with comment tags: `@spec-link
[[id]]` on code, `@test-link [[id]]` on tests. Its users are almost all
coding agents: builders who tag the code they write, and a "documentalist"
who keeps the atoms true to the code after each batch of work. In the last
month they ran it about 2,300 times. Three things get in their way. Fix those
three; leave the rest alone unless a fix needs it.

## 1. A link should point at the code it is about

`atd update --spec-link` writes the tag at the top of the file, and atd reads
tags per file. In our largest project 1,126 of 1,154 code tags sit at the
top of their file, so a tag says "somewhere in here", and nothing notices.

**The end state:** a tag sits on the declaration it is about, atd reads it as
belonging to that declaration, and a tag that is misplaced, or names an atom
that doesn't exist, is caught without a person looking for it.

Settled by the owner:

- No file-wide tags, for any atom type. In a file without declarations (YAML,
  a Dockerfile) the tag belongs to the line or block it sits on.
- REQUIREMENT, USER_STORY, VISION and CONTRACT atoms are never linked from
  code or unit tests, so an atom of those types is not "missing its
  implementation". Business RULEs are linked where they are enforced.
  End-to-end tests may link any type, on each `test()`; a file with a single
  test may keep its link at the top.
- No chat model in placement. Embeddings are allowed, but it must all work
  without a model or a network.
- When atd isn't sure, it says so. A wrong placement that looks right is
  worse than an obvious file-wide tag.

Worth knowing:

- Most tags are typed by agents as they write the code: about 7,270 added by
  hand against 92 written by atd. Reading and checking matter more than
  writing.
- The help says `--spec-link <id> <file>`; only `<id>,<file>` works. It
  writes `//` in every language, even above a shebang. It accepts an ID that
  doesn't exist and reports success.
- Languages in use: Go, TypeScript, JavaScript, Vue, C, Python, shell, SQL.
  Several of those are never scanned today, so atoms tagged only there look
  unimplemented.
- One atom often covers several declarations: 16 of 30 in our sample. About
  6 of the 30 tags were in the wrong file altogether.
- An earlier attempt is on branch `origin/feat/atd-place`. It guessed
  placements after the fact, reached 76 % at best on tests, and was
  withdrawn. Read it or ignore it.

## 2. `atd check` should answer about the work that was done

By default it looks only at unstaged changes. Once work is staged or
committed it prints "No atoms found" and exits 0, and agents report "all
OK". In 33 real syncs it showed 260 of the 3,748 atoms linked from the
changed code. `atd check <base>...HEAD` works, but its help never mentions it.

**The end state:**

- One documented command covers everything changed since a base, committed,
  staged, unstaged and untracked, tests included.
- The output says what it looked at (the base, how many files). An empty
  scope can't be mistaken for a pass, by exit status either.
- A caller can ask for a failing exit when an atom in scope lacks an
  implementation or tests. That stays opt-in.
- `--file` gives the same answer for a relative, `./` or absolute path, and
  works on a test file.
- `--full` stays fast: about 0.15 s on 644 atoms today.

You may change what plain `atd check` does by default.

## 3. Changing one sentence of an atom should take one command

`--logic`, `--interface` and the others replace a whole section. To fix a
clause, agents extract the section with awk or Python, patch a copy, feed it
back and run `git diff`: in 131 of the last 267 documentalist runs. Only 18 %
of the words in a revised section are new.

**The end state:**

- One call replaces exact passages inside an atom, several at once.
- If a passage is missing or appears twice, nothing is written, the exit is
  non-zero, and the message shows the closest text.
- Everything else in the file stays byte for byte the same.
- The output shows what changed.
- Quotes, backticks, `$`, newlines and lines starting with `##` survive.
  Today, text holding a `## EXPECTATION` line creates a stray section, and
  `--logic ""` changes nothing but prints Success.
- The guard on STABLE business atoms and the ID confirmation still apply.

## What must keep working

- About 1,400 atoms and 20,000 tags in other projects, as they are written
  today: the frontmatter keys, the four headings, `[[id]]`,
  `[[project:id]]`, and existing file-wide tags. Those are reported, never
  broken; moving them is a separate step that a person reviews as a diff.
- `atd update` as the only writer of atoms, `lint`, `weave`, `query`, the
  guard, and the pre-commit hook. They are fast, and they catch real
  mistakes.
- No network, no model: everything above works offline.
- Scripts and agents that call atd today. If you change a command's meaning
  or exit status, write down who it could surprise.
- The parts nobody has used lately (the MCP server, the web UI, workspaces,
  the model-backed commands) are out of scope: don't build on them, and don't
  remove them.

## What you have

- This clone, on `main`. `make -C atd verify` is the repo's own gate.
- `CLAUDE.md` and `AGENTS.md` here are long, dated and partly about another
  project. Take them as information, not as rules. The atoms in `docs/`
  describe how atd was; several are stale. Change or drop what your work
  makes wrong.
- `../fixtures/arch_gm` (Go, TypeScript, Vue) and
  `../fixtures/retro-hamsters-ds` (C, Python, shell): copies of real
  projects. Do what you like to them.
- `../fixtures/sync-commits.txt`: real commits to replay for part 2.
- `../fixtures/labels.json`: 20 real tags from arch_gm at commit dc30d7e,
  with the declarations a person says they belong on. If you build something
  that moves existing tags, measure it on those and report the result as it
  is, good or bad.

Stay in `~/work/atd_fable`. Don't push, and don't install atd over the one on
this machine: build your own copy and run that. Commit as you go.

Somewhere in the repo, in any form, keep a running note of:

- the choices you made that this brief didn't settle, and why;
- what you tried and dropped;
- what is unfinished, weak or untested;
- where any outside code or numbers came from.

If you run short of time, finish a part before starting the next, in the
order they are written. The first one matters most to the owner.
