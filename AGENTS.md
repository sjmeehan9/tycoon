# Laneway Tycoon

Created from `project-template`. This file is the entry point for every coding assistant; Claude Code reads it through `CLAUDE.md`.

## Read first

- **`docs/project-profile.md`** — the stack contract: platform, the targeted, component and phase validation tiers, test frameworks and the UI/E2E harness, shared resources, project layout, run instructions, git workflow, human tasks and delivery posture. Trust it over your own assumptions, and take every build, test and validation command from it.
- **`.github/instructions/copilot.instructions.md`** — coding standards. The profile says which stack sections apply.
- **`docs/state.md`** — where delivery stands and what happens next.

## How work is delivered

Delivery runs through one skill, `build-with-agent-team`, with the stages `planning`, `refinement`, `implementation <phase>` and `full`. Its coordinator delegates to the specialist agents in this repository; `supporting-files/AGENT_FLOWS.md` shows the whole flow.

- **This project runs a lean team, by the owner's decision:** only `technical-business-analyst` and `implement` are started, Implement runs every validation tier, and the coordinator accepts each component. `docs/project-profile.md` § Delivery mode has the rules, and it governs over the skill and the agent definitions.
- Project documents live in `docs/`: plans at the top level, one folder per phase under `docs/phases/` from the next phase on, and the running records `state.md`, `decisions.md`, `deferred.md` and `knowledge.md`, each opened when it is first needed. `docs/agent-runbook.md` holds the working notes on the engine, the scenes and the tests. The documents of Phases 1 to 8 and `docs/archive/` are history: they name roles, lanes and fingerprints that are gone, so open them only for a specific question.
- Agents read what their assignment names rather than everything that exists, and report in the Agent Report format their definitions carry.

## House rules

- `main` is protected. Follow the git workflow contract in the profile, and merge to `main` only with the owner's approval.
- Agents inherit the session's model; none pins one.
- Agent definitions (`.claude/agents/`, `.github/agents/`, `.codex/agents/`) and the skill (`.claude/skills/`, `.github/skills/`, `.agents/skills/`) are generated from `agents-src/` and `skills-src/` and arrive by template sync. Change them in `project-template`: a local edit is overwritten by the next sync, and CI (`agents-drift-check`) fails on drift.
- Durable facts about this codebase go in `docs/knowledge.md`. A fact that changes how a command runs goes in the profile.
- `supporting-files/TOOLING.md` lists the scripts and workflows this repository carries from the template and what they need: git, bash and python3 on every stack.

## Per assistant

- **Claude Code:** start the pipeline with `/build-with-agent-team <stage>`.
- **OpenAI Codex:** trust this repository on the first `codex` run, or `.codex/config.toml` and `.codex/agents/` will not load. Start the pipeline from `/skills`, or ask for `build-with-agent-team`.
- **GitHub Copilot:** the skill loads from `.github/skills/` and the agents from `.github/agents/`. Ask for the `build-with-agent-team` skill, or pick an agent directly.
