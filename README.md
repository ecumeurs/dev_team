# dev_team

A small team of coding agents for Claude Code and OpenCode, kept in one git
repo and installed on this machine through symlinks. Edit a file here and the
next session uses it.

## Install

```bash
scripts/setup.sh      # team on: link agents, skills, references and tools
scripts/teardown.sh   # team off: remove those links
```

Both are idempotent and only ever create or remove symlinks; a real file or
directory at a target is left alone and reported. Setup links:

| Link | Points to |
|---|---|
| `~/.claude/agents` | `claude-agents/` |
| `~/.config/opencode/agents` | `agents/` |
| `~/.claude/skills/<name>` | `skills/<name>/`, one link per skill (OpenCode reads them too) |
| `~/.local/share/dev_team/references` | `references/` |
| `~/.local/bin/{doc-ids,doc-get,fedit,agent-stats,chunk-cost,cve-watch,atd-retag}` | `scripts/*.py` |
| `~/.config/systemd/user/cve-watch.{service,timer}` | `systemd/`, timer enabled |

`cve-watch` needs osv-scanner:
`GOBIN=$HOME/.local/bin go install github.com/google/osv-scanner/v2/cmd/osv-scanner@latest`.
Teardown leaves the timer running; stop it with
`systemctl --user disable --now cve-watch.timer`.

## The team

| Agent | Role |
|---|---|
| `coding-leader` | Default owner of coding work, end to end. |
| `coordination-leader` | Scopes ambiguous or multi-part requests before handing off. |
| `spec-writer` | Turns an unscoped idea into a master spec, then writes its build plan. |
| `architect` | Owns the structure across versions: the architecture document, the growth rules, a version's structural design; reviews build plans and each wave's structural drift. |
| `coding-executor` | Implements one bounded, already-scoped step. |
| `senior-executor` | Same, for a scoped step resting on an invariant the existing checks can't fully confirm, or as the escalation when a cheaper owner fails on one (Opus, high effort). |
| `chunk-builder` | Builds one build-plan chunk from the wave driver's brief, with a minimal toolset. |
| `fable-executor` | Builds a whole delivery on Fable from a one-page delivery plan. Only when the owner asks for it; Claude Code only. |
| `codebase-explorer` | Read-only: finds code, call chains, patterns. |
| `web-researcher` | Read-only: external libraries, docs, OSS source. |
| `reviewer` | OKAY/REJECT gate on plans and finished work. |
| `principal-advisor` | Read-only judgment on high-stakes design calls. |
| `multimodal-looker` | Reads screenshots, PDFs, diagrams. |
| `ux-writer` / `ux-critic` | Designs the `ui_ux/` document tree / critiques and validates it. |
| `documentalist` | Owns a project's declared intent and runs the intent gates. |
| `data-steward` | Owns a project's data register and runs the data gates. |
| `security-advisor` | Owns `.tech` and the vulnerability check on dependency changes. |

In Claude Code every agent is a subagent: ask your session to use one by
name. The mechanical roles run on Sonnet, the judgment roles on Opus (each
agent's `model:` line); the intended tiers are in
`profiles/claude-models.json`.

## Guardrails

The leaders check changes against up to three records. Each is optional per
project except dependency security.

| Record | Turned on by | Owner | Details |
|---|---|---|---|
| Declared intent: what the product must do and why | `.atd` (ATD atoms) or `intent/README.md` (plain register) at the project root | `documentalist` | `references/atd-atoms.md`, `references/intent-register.md` |
| Data register: what data is held, how sensitive, where it flows | `data-register/README.md` | `data-steward` | `references/data-register.md`, `references/data-security-baseline.md` |
| Dependency security | always, every project under `~/work` | `security-advisor` | `references/dependency-security.md` |
| Coding rules: size, responsibility, extension, duplication | a "Coding rules" section in the project's instructions, written at inception | `spec-writer` (the review); every implementer follows it | `references/coding-rules.md` |

Code links to the first two with comment tags (`@intent <id>` or
`@spec-link`, and `@data <id>`). To start one on an existing codebase, ask its
owner for a cold start. A daily `cve-watch` sweep (07:30) scans every project
under `~/work` and writes new findings to each project's `SECURITY_TODO.md`.

## Building a version: specs and build plans

1. `spec-writer` works an idea into a master spec under `specs/` (and
   `ux-writer` into `ui_ux/` if it has screens).
2. Once approved, `spec-writer` writes a build plan: chunks grouped into
   waves (`references/build-plan-model.md`).
3. From your top-level session, run each wave with the `wave-execution`
   skill: one builder per chunk, one shared preflight, test pass and merge
   per wave.

**Or give it to Fable.** Ask `spec-writer` for a delivery plan
(`references/delivery-plan-model.md`): one page with the outcome, the rules
that must hold and the acceptance checks. Then run it with the
`delivery-execution` skill: `fable-executor` builds it without gates on the
way, and the end is heavier, with an independent quality review, then a full
documentalist pass over the code.

## Tools

| Command | Does |
|---|---|
| `doc-get` | Prints exactly one chunk, spec section, register entry or atom; `doc-get pack <chunk>` gathers a chunk's context; `doc-get lint` checks the trees. |
| `doc-ids` | Hands out the next free `D`/`O`/`Q` register ID across worktrees; finds and fixes collisions. |
| `fedit` | Exact-match multi-block file edits that fail loudly instead of silently. |
| `atd-retag` | Moves a project's old file-wide atd tags onto declarations: Haiku proposes twice, `atd` writes, a person reviews. One-off, by the owner's exception to "no chat model in placement". |
| `chunk-cost` | A build plan's projected cost per chunk and lane (`plan`), its structural check, and measured costs from transcripts (`actual`, `calibrate`). |
| `agent-stats` | Cost, tokens and peak context of a chunk or wave, from session transcripts. |
| `cve-watch` | Vulnerability lookups and sweeps (osv-scanner + NVD). |

Conventions for the document trees are in `references/doc-tree-conventions.md`.
`references/contributor-brief.md` is a short handout a project owner may
copy into a project for contributors who don't use this team: what the
records are and what a change owes them.

## Layout

```
claude-agents/   Claude Code agents
agents/          OpenCode agents (same team, OpenCode dialect)
skills/          one workflow procedure per folder, loaded on demand
references/      manuals agents read by path
scripts/         setup/teardown and the tools above
systemd/         the cve-watch sweep units
opencode/        OpenCode config
profiles/        model tier mapping
tests/           python3 -m unittest discover -s tests
misc/            kept but not installed (secret-safe-authoring skill)
issues/          tracked issues
```

Contributing rules are in `CLAUDE.md`.
