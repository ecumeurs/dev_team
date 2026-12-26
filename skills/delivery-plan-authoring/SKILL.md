---
name: delivery-plan-authoring
description: Use when the owner asks for a Fable build of a version or a part of one, for spec-writer to write the one-page delivery plan that `fable-executor` builds from, in place of a wave plan's chunks — from an approved master spec, or by taking over the chunks of an existing wave plan that are not started. Covers cutting a version into deliveries, the rules that must hold, acceptance checks, and what to leave out. Not for a wave plan (see build-plan-authoring), which stays the default when the owner names no executor.
---

# Delivery plan authoring (for spec-writer)

The model and the template are in
`~/.local/share/dev_team/references/delivery-plan-model.md`; read it first.
You are writing for a model that designs better from a clear outcome than
from instructions. Every line that says how, where the outcome would do,
takes away what it is good at.

## Writing it

1. **Check the ground.** The master spec is approved, and the design set too
   when there are screens. A missing design is a delivery that waits, not a
   screen for the executor to invent, unless the owner says so.
2. **Cut deliveries.** Each ends with something the owner can try. Prefer
   one large delivery to several small ones: each pays a full closing. Cut
   where the owner's acceptance would change what comes next.
3. **Collect what must hold.** This stands in for the intent preflight, so
   be thorough. Search the intent record and `growth.md` for entries that
   govern the area, confirmed ones first, and read the spec's rules. Keep
   what the delivery could break. State each rule so a test could fail it.
   An entry the delivery must change is an owner's call, not a rule.
4. **Write the acceptance checks** from the spec's definition of done, each
   with how it is shown. A check that says "works well" is replaced by what
   someone would see. Checks no program can make are the owner's: keep them
   few.
5. **Find the owner's calls.** Go through what the delivery stores, exposes
   and depends on, and list each costly-to-reverse decision the spec leaves
   open, with your recommendation. Ask them all together before the build:
   the executor runs for hours without anyone to ask.
6. **Fill in the project facts.** Run the full checks on the starting
   commit, and write down the coverage figure and any test that already
   fails. When that commit doesn't exist yet, leave both to the driver.
7. **Data.** In a repo with a data register, hand the draft to
   `data-steward` for its preflight. Its measures go under **Must hold**,
   its human decisions under **Owner's calls**.
8. **Structure.** When the version adds a component or moves a
   responsibility and has no `design.md`, ask the `architect` whether it
   needs one before you go on. Otherwise its review waits for the closing.
9. **Cut it down.** Remove every file list, signature, order of work and
   restated spec paragraph. Check that each link resolves. Then put it to
   the owner; it is approved only when they say so (`decisions.md`).

## Taking over chunks of a wave plan

When the owner moves the rest of a version to Fable:

- Take only chunks that are not started, in whole waves. A wave under way
  finishes first.
- Carry over the outcome, the gates still open, and each **Done when** and
  **Data** line as acceptance checks and rules. Leave the file lists,
  interfaces and split rules behind.
- Mark each chunk `dropped (built by delivery <id>)`, with the decision, so
  that nobody builds it twice.

## While it is built

Don't revise the plan. A ruling that changes the outcome, the scope or an
acceptance check is recorded in `decisions.md` and changes the plan's line;
the driver tells the executor. Everything else is in the executor's log
until the closing.

## At the closing

The driver calls you after the review's fixes. From the delivery log:

- a `behaviour` entry becomes text in the spec, and a decision in
  `decisions.md`, marked as taken in the owner's stead;
- a `deviation` changes the spec when the owner accepted it, or stays listed
  as open for them;
- a `structure` entry is the `architect`'s and `documentalist`'s: leave it.

One decision may cover several related entries. Then finish before
`documentalist` starts: it works from the spec as you leave it.
