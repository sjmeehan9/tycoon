# Agent and skill source format

Every agent and every skill is written once, as a `*.src.md` file. `scripts/build-agents.py` renders each source into the files Claude Code, GitHub Copilot and OpenAI Codex read. Edit the source and re-render; rendered files are never edited by hand, and CI fails when they differ from their source.

## Layout

```
agents-src/
  FORMAT.md          this file
  <name>.src.md      one source per agent
  shared/*.md        text included by more than one source
skills-src/
  <name>.src.md      one source per skill
scripts/build-agents.py
```

## A source file

A header between two `---` lines, then the body:

```
---
name: tech-lead
description: Refines one phase of the approved phase plan into a technically validated spec. Use when a phase needs component-level detail before it is built.
copilot-name: TechLead
argument-hint: Name the phase to refine, for example "Phase 2".
copilot-tools: read, search, edit, web, todo
---
# Agent: Tech Lead

…body…
```

| Header key | Agents | Skills | Meaning |
|---|---|---|---|
| `name` | required | required | Lowercase and hyphenated, equal to the file name without `.src.md`. The name Claude Code and Codex use. |
| `description` | required | required | What it does and when to use it, on one line. Identical on every platform. |
| `copilot-name` | required | — | The Copilot file and display name (`<copilot-name>.agent.md`). |
| `argument-hint` | required | optional | Input hint shown by Claude Code skills and VS Code agents. |
| `copilot-tools` | optional | — | Comma-separated Copilot tool aliases. Default: `read, search, edit, execute, web, todo`. |

Each header value sits on one line. No other keys are accepted.

## The body

The body is plain Markdown, rendered unchanged on all three platforms, with one directive:

- `%%% include shared/<file>.md` on a line of its own splices in that file from `agents-src/shared/`. Includes may include other files.

Write the body so it reads correctly on any of the three assistants: name agents as the build skill's team table does, and keep platform mechanics in the skill's *Delegating* section.

## What is rendered

| Source | Claude Code | GitHub Copilot | OpenAI Codex |
|---|---|---|---|
| `agents-src/<name>.src.md` | `.claude/agents/<name>.md` | `.github/agents/<copilot-name>.agent.md` | `.codex/agents/<name>.toml` |
| `skills-src/<name>.src.md` | `.claude/skills/<name>/SKILL.md` | `.github/skills/<name>/SKILL.md` | `.agents/skills/<name>/SKILL.md` |

- Claude Code agents declare `model: inherit`; Copilot and Codex agents declare no model, which also inherits the session's model.
- Codex agents are TOML: the body becomes `developer_instructions`, so it must not contain `'''`.
- Claude Code skills add `disable-model-invocation: true`: a delivery pipeline is started by a person.
- Every rendered file carries a `GENERATED from <source>` marker. A file in those folders without the marker is treated as hand-written and left alone.

## Limits the generator enforces

- An agent body may not exceed 30,000 characters, the longest prompt GitHub Copilot accepts.
- A skill description may not exceed 1,024 characters.
- A generated file that no source renders any more is removed on render and reported by `--check`.
- A path listed in `templates/retired-paths.txt` that still exists is reported with the cleanup command.

## Shared text

Doctrine that several agents follow lives once in `shared/` and is included, so every agent reads the same words:

| File | Content | Included by |
|---|---|---|
| `agent-report.md` | The Agent Report message format, routing, approval gates and autonomous runs | every agent, the skill |
| `priority-doctrine.md` | What gives way when something must: working features first | ideate, project-manager, solutions-architect, technical-business-analyst, tech-lead, implement, review, the skill |
| `sizing-doctrine.md` | Phases and components are sized by completeness, never by count or time | technical-business-analyst, tech-lead, the skill |
| `feature-vertical.md` | Phases and components are end-to-end feature slices | technical-business-analyst, tech-lead, implement, review, the skill |
| `bugs-vs-polish.md` | Error-handling polish and coverage breadth are not defects | implement, review |
| `profile-reference.md` | `docs/project-profile.md` as the stack contract | technical-business-analyst, tech-lead, implement, review, the skill |
| `verification.md` | The three validation tiers, who runs each, and what counts as evidence | implement, review, the skill |
| `reading-contract.md` | What each role reads, and when | tech-lead, implement, review |

## Commands

```bash
python3 scripts/build-agents.py            # render everything
python3 scripts/build-agents.py --check    # verify rendered files match source
python3 scripts/check-template.py          # verify the template is internally consistent
```
