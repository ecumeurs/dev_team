# Brief for a free run on link-tag placement (draft, not sent)

For a Fable session working alone in its own clone of atd. It says what must
be true at the end, not how to get there. Setup notes for the owner are at
the bottom.

---

atd links code to short records of intent ("atoms") with comment tags:
`@spec-link [[id]]` on code, `@test-link [[id]]` on tests. The only command
that writes them, `atd update --spec-link`, puts the tag at the top of the
file. In our largest project 1,126 of 1,154 code tags ended up there, so a
tag says "somewhere in this file" and the traceability is worth little.
Nothing noticed, because `atd check` and `atd trace` read tags per file too.

**Make atd's links precise: a tag sits on the declaration it is about, atd
reads it as belonging to that declaration, and a tag in the wrong place is
caught without a person looking for it.**

Settled, please don't reopen:

1. No file-wide tags, for any atom type.
2. REQUIREMENT, USER_STORY, VISION and CONTRACT atoms are never linked from
   code or unit tests. Business RULEs are, at the point that enforces them.
   End-to-end tests may link any type.
3. End-to-end links go on each `test()`. A file with a single test may keep
   its link at the top.
4. No chat model anywhere in placement. Embeddings are allowed, but it must
   work without any model or network.
5. When the tool isn't sure, it says so. A wrong placement that looks right
   is worse than an obvious file-wide tag.

What you should know:

- Languages in use: Go, TypeScript, JavaScript, Vue. C is coming.
- Whoever writes the tag has just written the code, so they know the
  declaration. Guessing it afterwards is the hard way round.
- One atom often covers several declarations: 16 of 30 in our sample. About
  6 of the 30 tags were in the wrong file altogether.
- Existing projects hold thousands of file-wide tags. They must keep working,
  and moving them should be a separate step that a person reviews as a diff.
- An earlier attempt is on branch `feat/atd-place`. It guessed placements
  after the fact, reached 76 % at best on tests, and was withdrawn. Read it
  or ignore it.
- `sample.txt` and `labels.json` hold 20 real tags with hand-made answers.
  If you build something that moves existing tags, measure it on those and
  report the result as it is, good or bad.

Work however you like. Stay in this clone: don't push, don't install atd
over the one on this machine, and don't touch other projects.

Somewhere in the repo, in any form, keep a running note of the choices you
made that this brief didn't settle and why, what you tried and dropped, and
what is unfinished or weak.

---

## Setup notes for the owner

- **A clone, not a worktree** of `~/work/atd`: that repo has a stash and an
  unmerged branch worth keeping out of reach. Leave its `.env` out.
- Copy in 20 of the 30 entries of `sample30.txt` and `labels.json`, and keep
  the other 10 out, to check any accuracy it reports. Add a copy of arch_gm
  at dc30d7e, which the sample was taken from.
- Disable the team's agents and skills there, as for run B of the December
  experiment, so that the run is really free.
- **Judging it:** write a tag on a named declaration in each language, move
  the code, and see whether the link follows; plant a file-wide tag, an
  excluded type and an unknown ID, and see whether each is caught with no
  network; run `atd check` on arch_gm before and after; read its notes
  against its code; run any tag mover on the 10 labels it never saw.
- It also rehearses `project-catch`: a small free-built change to straighten
  afterwards, before the real one.
