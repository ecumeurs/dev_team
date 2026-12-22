---
name: project-catch
description: Use from the top-level session when a project that was built before anyone specified it (a prototype, or a draft a model built working freely) becomes a normal team project, and its whole paper trail has to be written from what exists — spec, architecture, intent, data register, `.tech`, UI/UX tree. Gives the order of the agents and the points where the owner decides. Not for adding one missing record to a project whose product is settled (call that record's owner), nor for a new version of a project that has a spec tree.
---

# Catching a project built before its spec

You run the steps and carry the owner's answers; each record is written by
its own agent, with its own skill. This file holds only the order and the
stops. It is a first version, never run: tell the owner what didn't fit.

Two rules hold throughout:

- **Nothing in the project is an owner decision** until the owner says so.
  The code shows what the product does. Its notes show why, and what was
  meant. Where they disagree, that is a question for the owner.
- **Nothing is documented before the owner has kept it.** A paper trail for
  code that is about to go is waste, and it makes the code look decided.

## 1. Freeze and inventory

Tag the commit you start from. Ask the owner for their own prompts and
notes to the builder: they separate what was asked for from what the
builder chose.

Have `codebase-explorer` make one inventory, and commit it as
`specs/catch.md`, so that no later agent explores the same ground:

- how to run it and its tests, and whether both work today;
- behaviours, by entry point (routes, commands, jobs, screens), each with
  its file;
- data stored, logged or sent out, and to whom;
- what is faked, stubbed or unfinished; which behaviours have a test that
  checks them, and which only have code that runs;
- choices the notes say the builder made, and notes the code contradicts.

`security-advisor` can write `.tech` at the same time (skill
`tech-cold-start`).

## 2. Assess

In parallel, on the inventory:

- `architect`: the structure as it is, the parts that would not survive the
  next growth, and what to rework. An assessment only: no `architecture.md`
  yet.
- `ux-critic`, as critic, when there is an interface.

## 3. The owner decides (main stop)

`spec-writer` prepares it in `specs/catch.md` and works through it with the
owner:

1. What the product is for, and for whom.
2. A table, one row per behaviour: what it does, who chose it (the owner,
   the builder, unknown), what the assessments say, a recommendation, and
   the owner's answer: **keep**, **change** or **drop**. Group small related
   behaviours; put the ones that are costly to reverse first.
3. The same for the structure: keep, rework now, or rework later.

Then ask the owner which intent backend to use (`.atd` or `intent/`), and
go no further on a row that has no answer. When most rows read "change" or
"drop", say so: a new version built from a spec, with this one as its
reference, may cost less than a catch.

## 4. The spec and the structure

- `spec-writer`: personas, the access model when there are several kinds of
  user, the project's coding rules, then the master spec of what is kept
  and changed (skill `spec-consolidate`). The owner approves it.
- `architect`: `architecture.md`, written from the code that stays, and
  `growth.md` for the owner's signature.

## 5. The records

Once the spec is approved:

- `documentalist`: spec ingestion first, so that business intent comes from
  the approved spec and not from the code. Then its cold-start skill, for
  architecture entries on the kept code only.
- `data-steward`: skill `data-cold-start`, on the kept code, then the check
  of the access model.
- `ux-writer`, when there is an interface: the `ui_ux/` tree, starting with
  the screens the first version changes.

Give each the path of `specs/catch.md`.

## 6. The first version

The drops, the changes and the rework are an ordinary build plan (skill
`build-plan-authoring`). It opens with the checks for the coding rules and
with tests for kept behaviour that has none. Mark `specs/catch.md` as
superseded by the master spec; it leaves the live tree at the milestone's
archive.

**Before that plan starts:** the approved spec and its intent, the coding
rules, `architecture.md`, the signed `growth.md`, and the data register if
personal data is held. **Can wait:** intent for implementation detail, link
tags on existing code, UI documents for screens nobody is changing.
