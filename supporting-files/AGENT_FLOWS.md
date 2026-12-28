# Agent flows

How a project moves from an idea to a shipped phase with this template: who does what, in what order, where the owner decides, and which documents carry the work.

This page is the map. The instructions the agents actually follow are the skill ([`skills-src/build-with-agent-team.src.md`](../skills-src/build-with-agent-team.src.md)) and the agent definitions in [`agents-src/`](../agents-src/FORMAT.md).

## At a glance

One skill, `build-with-agent-team`, runs delivery in three stages. The session that runs the skill is the **coordinator**: it talks to the owner, delegates each piece of work to a specialist agent, holds the team to its standards, and keeps the records. It writes no product code and no document another role owns.

```mermaid
flowchart LR
    Idea([Idea]) -.-> Ideate["ideate (optional)"]
    Ideate -.-> Req[/"requirements.md"/]
    Req --> P["1 · Planning<br/>brief, design, solution design"]
    P --> R["2 · Refinement<br/>phase plan, a spec per phase"]
    R --> I["3 · Implementation<br/>one phase at a time"]
    I -->|next phase| I
    I --> Done([Shipped product])
```

## The team

| Role | Agent | Stage | Owns |
|---|---|---|---|
| Coordinator | the skill itself | all | The conversation with the owner, `docs/state.md`, `docs/decisions.md`, `docs/deferred.md`, each phase's `summary.md` |
| Ideation | `ideate` | before planning, optional | `docs/requirements.md` |
| Repository analysis | `repo-analysis` | planning, existing code only | `docs/repository-analysis.md` |
| Project manager | `project-manager` | planning | `docs/brief.md` |
| Competitor analysis | `competitor-analysis` | planning | `docs/competitor-analysis.md` |
| Design | `design` | planning | `docs/DESIGN.md`, `docs/design/screens.md` |
| Solutions architect | `solutions-architect` | planning | `docs/solution-design.md` |
| Technical research | `technical-research` | planning; refinement on request | `docs/technical-research.md`, `docs/phases/phase-X/research.md` |
| Technical business analyst | `technical-business-analyst` | refinement | `docs/phase-plan.md` |
| Tech lead | `tech-lead` | refinement | `docs/phases/phase-X/spec.md` |
| Implement | `implement` | implementation | Source, tests, § Delivery of each component record |
| Review | `review` | implementation | § Review of each component record, `docs/phases/phase-X/review.md` |

Review does the testing, Implement repairs what Review finds, and the coordinator closes each phase. There is no separate tester, debugger, documentation writer or overseer.

## Stage 1 — Planning

```mermaid
flowchart TD
    Req[/"docs/requirements.md"/] --> PM["project-manager"]
    PM --> Brief[/"docs/brief.md"/]
    Brief --> G1{{"Owner approves the brief"}}
    G1 --> CA["competitor-analysis"]
    G1 --> D["design"]
    G1 --> SA["solutions-architect"]
    RA["repo-analysis<br/>(existing code only)"] -.-> SA
    CA --> CAdoc[/"docs/competitor-analysis.md"/]
    D --> Ddoc[/"docs/DESIGN.md<br/>docs/design/screens.md"/]
    SA --> SAdoc[/"docs/solution-design.md"/]
    CAdoc -.->|findings| SA
    Ddoc -.->|screens and flows| SA
    SAdoc -.->|constraints| D
    SAdoc --> TR["technical-research<br/>(design scope)"]
    TR -->|corrections| SA
    Ddoc --> G2{{"Owner approves the design<br/>and the solution design"}}
    SAdoc --> G2
```

- The project manager interviews the owner through the coordinator and writes the brief. Nothing else starts until the brief is approved.
- Competitor analysis, design and architecture then run in parallel from the brief. The coordinator relays what each one means for the others, and each owner revises only its own document.
- Design confirms the screen inventory with the owner before it specifies screens. A product with no user interface skips design, and the coordinator records that.
- Technical research validates the solution design's external assumptions against current official documentation before the owner is asked to approve it.

## Stage 2 — Refinement

```mermaid
flowchart TD
    In[/"brief, design, solution design"/] --> TBA["technical-business-analyst"]
    TBA --> Plan[/"docs/phase-plan.md"/]
    Plan --> G1{{"Owner approves the phase plan"}}
    G1 --> TL["tech-lead<br/>one per phase, in parallel"]
    TR["technical-research<br/>(component scope, on request)"] -.-> TL
    TL --> Spec[/"docs/phases/phase-X/spec.md<br/>every component spec-validated"/]
    Spec --> XR["Cross-review<br/>adjacent tech leads; the analyst against the plan"]
    XR --> G2{{"Owner approves the specs"}}
```

- Every phase is one or more end-to-end features, stated as "a user can now …", with named **Validation Targets**: the user-facing flows and critical backend features that prove it.
- Every component is a vertical slice. Component X.1 holds the phase's human setup tasks; the final component builds the end-to-end suites for the Validation Targets.
- A component is `spec-validated` once its tech lead has checked its external assumptions against current documentation. Nothing is implemented before that.

## Stage 3 — Implementation, one phase

```mermaid
flowchart TD
    S["Start of phase<br/>branch, phase base, dependency order"] --> X1["implement — Component X.1<br/>human setup"]
    X1 --> HG{{"Human task gate"}}
    HG --> I["implement<br/>build · targeted tier · commit · § Delivery"]
    I --> R["review<br/>read the commit · component tier · use the feature · § Review"]
    R -->|CHANGES REQUIRED| I
    R -->|APPROVED| More{"More components?"}
    More -->|yes| I
    More -->|no| DS{{"Owner settles the<br/>deferred rows, once"}}
    DS --> PR["review — phase mode<br/>whole-phase audit · phase tier → review.md"]
    PR -->|FAIL — owning components reopened| I
    PR -->|PASS| HV{{"Owner validates on device<br/>when the profile names a channel"}}
    HV --> C["coordinator<br/>summary · backlog · knowledge"]
    C --> M{{"Owner approves the merge"}}
```

- Every component takes the same route: Implement builds and commits it, then Review verifies that commit. There are no lanes and no optional gates.
- Review reads the change against the spec, runs the component tier once, uses the feature the way a user would, and checks user-facing work against the design.
- A finding goes back to the same Implement engagement. After two failed reviews of one component the tech lead rules on whether the spec is at fault; after three, the owner decides.
- A repair fixes what blocks and nothing else. Everything else waits in `docs/deferred.md`, which the owner settles once before the phase review: fix now, as one hardening component, later, or drop.
- The phase review runs the cumulative suite and every Validation Target through the real interface. On iOS, an automated pass never replaces TestFlight validation on a device.
- Distribution runs only on the owner's approval, once per approval, with the exact command in the project profile.

A component's status in `docs/state.md` moves through: `queued` → `spec-validated` → `implementing` → `in review` → `accepted`, with `changes required`, `reopened` and `blocked` as the detours.

## Where the owner decides

| Gate | Stage | The owner |
|---|---|---|
| Requirements | planning, when `ideate` ran | approves `docs/requirements.md` |
| Brief | planning | approves the scope |
| Screen inventory | planning | adds, removes or reorders screens |
| Design and solution design | planning | approves both, then confirms the move to refinement |
| Phase plan | refinement | approves phases and their Validation Targets |
| Specs | refinement | approves, then confirms the move to implementation |
| Human tasks | each phase, at the start | completes setup: accounts, credentials, signing |
| Deferred work | each phase, before the phase review | settles the phase's deferred rows once: fix now, later or drop |
| Distribution and on-device validation | each phase, when the profile names a channel | approves the distribution run, then validates the build |
| Merge | each phase, at the close | approves merging the phase branch |

## Rules that hold everywhere

- **One model.** Every agent inherits the session's model; none pins one.
- **Structured reports.** Every agent message is one Agent Report: status, questions, outputs, blockers, drift, deferred work, human actions, next steps. Evidence lives in files.
- **Only the coordinator delegates.** Task agents report to whoever gave them the work and never start or message other agents.
- **The profile is the stack contract.** `docs/project-profile.md` supplies every build, test and validation command, the git workflow and the delivery posture. Nothing stack-specific is in an agent prompt.
- **Three validation tiers, one owner each.** Implement runs the targeted tier; Review runs the component tier once per component and the phase tier once per phase. A tier that passed is not rerun for an unchanged commit.
- **A candidate is a commit.** Each role commits what it owns before it reports, and every verdict names the commit it examined. The worktree is clean between engagements.
- **One component at a time**, on the phase branch. `main` changes only by an approved merge.
- **One machine, many sessions.** Sessions from every project book the simulator and heavy runs on one calendar kept outside the repositories, and each clears only its own output. `scripts/machine.py` is the tool and `.github/instructions/machine.instructions.md` the rules.
- **A project sets its own exceptions.** A *Delivery mode* section in `docs/project-profile.md` governs wherever it differs from this flow: roles that run, agent caps, components written ahead in worktrees, approvals the owner gives in advance.
- **Features before polish.** Working end-to-end behaviour outranks test breadth and documentation; error-handling polish and coverage gaps are Hardening notes, never defects; nothing is sized to a count or a time box.
- **Bounded review.** A review covers the spec and stops; a repair fixes what blocks and nothing else; everything else is settled once, before the phase review.
- **Read by assignment.** An agent reads the sections its assignment names, not every document that exists.
- **Autonomous runs.** An agent whose assignment says `autonomous` records its assumptions and proceeds instead of asking. The skill's own gates with the owner always stand.

## Project documents

```
docs/
├── project-profile.md          stack contract (bootstrap; owner and coordinator)
├── requirements.md             owner or ideate
├── repository-analysis.md      repo-analysis (existing code only)
├── brief.md                    project-manager
├── competitor-analysis.md      competitor-analysis
├── DESIGN.md                   design — the design system
├── design/
│   ├── screens.md              design — every screen, state and flow
│   └── mockups/                optional exports from a design tool
├── solution-design.md          solutions-architect
├── technical-research.md       technical-research (design scope)
├── phase-plan.md               technical-business-analyst
├── phases/phase-X/
│   ├── spec.md                 tech-lead
│   ├── research.md             technical-research (component scope, optional)
│   ├── component-X-Y.md        implement (§ Delivery) and review (§ Review)
│   ├── review.md               review — the phase review
│   └── summary.md              coordinator
├── state.md                    coordinator — where delivery stands, rewritten in place
├── decisions.md                coordinator — rulings
├── deferred.md                 coordinator — postponed work and Hardening notes
└── knowledge.md                implement and review append; coordinator curates
```

Raw evidence (logs, result bundles, screenshots) goes in the gitignored `.evidence/`.

## Using an agent on its own

Every agent also works when invoked directly; it then reports to you instead of to a coordinator. Common cases:

- `ideate` — turn a raw idea into `docs/requirements.md` before any pipeline run.
- `repo-analysis` — assess an existing codebase before planning a refactor.
- `competitor-analysis` or `technical-research` — a market scan, or a check of stack and API assumptions, at any time.
- `implement` then `review` — build and verify one component without the pipeline.

## The three assistants

Each agent and the skill are written once and rendered for all three assistants with the same body.

| Assistant | Agents load from | Skill loads from | Entry file | Start the pipeline |
|---|---|---|---|---|
| Claude Code | `.claude/agents/<name>.md` | `.claude/skills/build-with-agent-team/` | `CLAUDE.md`, which imports `AGENTS.md` | `/build-with-agent-team planning` |
| GitHub Copilot | `.github/agents/<CopilotName>.agent.md` | `.github/skills/build-with-agent-team/` | `AGENTS.md` and `.github/instructions/` | Ask for the `build-with-agent-team` skill and name the stage |
| OpenAI Codex | `.codex/agents/<name>.toml` | `.agents/skills/build-with-agent-team/` | `AGENTS.md` | `/skills`, or `$build-with-agent-team planning` |

- Copilot shows the agents under their Copilot names (`TechLead`, `Implementation`); the skill's team table lists both names.
- Codex loads `.codex/agents/` and `.codex/config.toml` only after you trust the repository.
- VS Code also lists the Claude-format definitions in `.claude/agents/`; they are the same agents.

## Commands

```bash
/build-with-agent-team planning            # brief, design, solution design
/build-with-agent-team refinement          # phase plan and a spec for every phase
/build-with-agent-team implementation 1    # build, review, validate and close phase 1
/build-with-agent-team full                # all three, asking before each stage
```

The coordinator runs at most four agents at once, and implements one component at a time, unless you or the profile's *Delivery mode* say otherwise.

## Changing the flow

1. Edit the source in `agents-src/` or `skills-src/`, never a rendered file, then run `python3 scripts/build-agents.py`.
2. Run `python3 scripts/check-template.py --template`. It fails when the skill's team table and the agent sources disagree.
3. Update the diagrams and tables on this page.
4. When you delete a file the template ships, add its path to `templates/retired-paths.txt` so generated repositories remove it.
