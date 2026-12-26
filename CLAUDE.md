# dev_team

Source of the coding-agent team installed on this machine (see `README.md`).
Files here are live: `~/.claude/agents`, `~/.claude/skills/*` and
`~/.config/opencode/agents` symlink into this repo, so an edit changes every
later session on every project. Edit with care and commit as usual.

## Two ports, synced by hand

- `claude-agents/*.md` (Claude Code) and `agents/*.md` (OpenCode) are the
  same team. A behavioral change to one must be ported to the other by hand;
  nothing syncs them.
- Dialect differences when porting: Claude frontmatter is
  `name`/`description`/`model`/`tools` (flat allowlist); OpenCode's is
  `mode`/`model`/`permission` (per-tool allow/deny/ask). In prose,
  `todowrite` → task tools, `task` → `Agent`, `read`/`glob`/`grep` →
  `Read`/`Bash`, no `lsp`.
- Claude agents pin full model IDs (the bare `opus` alias was refused):
  `claude-sonnet-5-6` for codebase-explorer, multimodal-looker,
  coding-executor, chunk-builder, documentalist, security-advisor and
  web-researcher,
  `claude-fable-5-2` for fable-executor (Claude Code only, no OpenCode
  port), `claude-opus-5-6` for the rest. The tier mapping to restore later is
  `profiles/claude-models.json`.
- Claude Code has no primary-mode agents: every agent is a subagent.

## Skills, references, agents

- A skill (`skills/<name>/SKILL.md`) holds one self-contained workflow
  procedure, loaded on demand. Guidance used across several of an agent's
  workflows stays in the agent file.
- Backend-specific intent text lives only in `references/atd-atoms.md` /
  `references/intent-register.md` and the `atd-*` / `intent-*` skills; agent
  files stay backend-neutral.
- A renamed or removed skill: rerun `scripts/setup.sh`, which drops stale
  links.
- OpenCode agents need `permission.skill: allow` to use skills.

## Scripts and tests

- `scripts/*.py` are standard-library Python. `cve-watch` tests:
  `python3 -m unittest discover -s tests` (offline).
- `scripts/setup.sh`/`teardown.sh` are aliases of `hookup.sh`/`hookoff.sh`;
  keep both names working.

## Writing style

Agent and skill files are prompts other models follow: plain direct
sentences, one rule stated once, no restating intent in doc comments
(`intent-gating-protocol`). `TODO.md` tracks open team work; `issues/` holds
tracked issues (skill `issue_management`).
