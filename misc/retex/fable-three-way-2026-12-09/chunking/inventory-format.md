# Work-item inventory (trial format)

A spec-writer writes the inventory; `chunk-cost.py propose` packs it into
chunks, lanes and waves. The inventory holds judgment (what belongs together,
what a slice touches, what it depends on); the tool holds arithmetic (budgets,
order, file rules, κ).

File: `specs/versions/<v>/inventory.md`.

```markdown
# <v> work inventory

Base: <commit the inventory was written against>
Shared lists: `web/src/messages.ts`, `internal/content/register.go`, ...

## Item I1 — <short title>

- Refs: <spec/design/intent citations, as doc-get reads them>
- Done when: <observable outcome, one or two sentences>
- Creates: `path`, `path`
- Stubs: `path` — filled by I7; `path` — filled by I9
- Changes: `path`, `path`
- Shared: `web/src/messages.ts`
- Interfaces: <surface> — `defining/file.go`; <surface> — I3
- Depends on: I2, I5
- Affinity: screen:offers, module:sim
- Size: S | M | L
- Note: <optional: anything the packer must respect, e.g. "first commit of the engine">
```

Rules for the writer:

- An item is the smallest slice that is a sensible commit: tests and code for
  one behaviour, reviewable on its own. Prefer more small items over a few big
  ones; the tool merges.
- **Creates**: files this item brings into existence. **Stubs**: placeholder
  files it creates for another item to fill (named item). **Changes**:
  existing files it edits, *or* files an earlier item creates (name them; the
  tool knows the order). **Shared**: declared shared lists it appends to
  (exempt from file conflicts). Only backticked repo paths.
- **Interfaces**: surfaces the item uses but does not change, each with the
  file defining it, or the item that will create it (`— I3`).
- **Depends on**: items that must be merged before this one starts.
- **Affinity**: tags for things that read best in one owner's hands (one
  screen, one flow, one module). Free-form `kind:name`.
- **Size**: the writer's estimate of the item's own work (S ≈ under 300
  changed lines, M ≈ 300–900, L ≈ over 900). L items are candidates to split
  in the inventory itself.
- Every item names the Refs that hold its rules; the plan's chunk text is
  later written from them.

What the tool does with it (`propose`):

- Chunks: an item, or several items sharing affinity and files when together
  they stay under the per-chunk limits (new files, listed files, own work).
- Lanes: chunks in one wave given to one owner, ordered by dependency, while
  fixed start + Σ own work stays under the owner budget.
- Waves: the dependency layers, with file rules (one non-shared file per lane
  per wave, otherwise same lane or a later wave) and κ lanes in flight.
- Objectives: `cost` (fewest owners, then fewest waves), `duration` (fewest
  waves at κ, then fewest owners), or `balanced`. Prints alternatives with
  owners, waves, projected peaks, projected cache reads, critical path.

Accepted by `propose` beyond the above (optional):

- `Regenerates:` generated files the item regenerates; read as Shared.
- `` `path` (small) `` in Changes: a small touch of a hub file (read at
  20%, 1k own work, not a listed file; still one lane per wave).
- `Note:` saying `not a coding owner` / `non-coding` (or `Kind:
  non-coding`), or `Note: as I69` of such an item: not packed into
  coding lanes; reported apart with the wave it can start after.
- `Status: dropped`: left out.
