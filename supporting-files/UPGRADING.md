# Upgrading a repository generated before December 2026

Repositories created from the earlier template carry two build skills, a waitlist skill, twenty agents, a separate Steward and fingerprint-based evidence. This page moves one to the single `build-with-agent-team` path, in one pull request.

Delete this file from `project-template` once every generated repository has been upgraded, and add its path to `templates/retired-paths.txt`. To list them: `gh repo list <owner> --json name,templateRepository`.

## When

Between phases, if you can wait for one. A run in flight can move over too, once it is stopped and nothing is being written: see *A run in flight*.

## Steps

1. **Bring in the template.** Work on the branch of the open template-sync pull request, or dispatch the `template-sync` workflow to get one. That run still uses the repository's old workflow, which cannot delete, so delete the retired files on the branch yourself. The first command is a dry run:

   ```bash
   scripts/template-cleanup.sh
   ```

   ```bash
   scripts/template-cleanup.sh --in-place
   ```

   Every later sync does this by itself.

2. **Keep what the project still calls.** The cleanup keeps a retired file that a script of the project's own still calls, and names the callers; `scripts/worktree-fingerprint.py` is the usual one. Move it to a project-owned name, update the callers, run the scripts' own tests, and run the cleanup again.

3. **Carry over the project's delivery rules.** The profile may hold rules the owner approved for how delivery runs: a lane override, a lean team, a parallel-worktree protocol, a hands-off mode. Collect them under one `## Delivery mode` section, which governs over the skill. Keep the owner's decision and its date; rewrite the mechanics in the new roles (see *Reading older text*). Drop only what the new flow already does.

4. **Update the other project-owned files.** The sync never touches these:

   - `docs/project-profile.md` — compare it with `templates/project-profile.<platform>.md`. Rewrite the introduction to *Validation tiers* and the owner of each tier (targeted: Implement; component and phase: Review). Replace *Risk routing and shared resources* with *Shared resources*. Delete *Pace budgets* and *Context budgets*. In the git workflow contract, make the merge condition `docs/phases/phase-X/review.md`. Add *Delivery posture* and *Harness and toolchain facts* if they are missing. Keep everything the project recorded: commands, simulators, host capacity, harness facts.
   - `docs/project-profile.md`, from the December 2026 review changes — add *Slow tests* under *Validation tiers* and the *Accepted risks* line under *Delivery posture*, both from the template. A repository generated after the upgrade needs these two by hand as well: the profile is the project's own, and a sync does not change it.
   - For the shared machine — add the `scripts/machine.py` bullet under *Read first* in `AGENTS.md`; reword *Shared resources* in the profile, and *Host capacity* on iOS, as the template has them; add the `writable_roots` line of `templates/codex/config.base.toml` to `.codex/config.toml`. Run `python3 scripts/machine.py init` once on each computer. A repository generated after the upgrade needs these by hand as well.
   - `docs/deferred.md` — add the *Who meets it* and *Outcome* columns. A row without an outcome gets one at the next phase's settlement.
   - `AGENTS.md` and `CLAUDE.md` — rewrite them from `templates/AGENTS.md.template` and `templates/CLAUDE.md.template`, replacing `__PROJECT_NAME__` and carrying over the project's own notes.
   - `.claude/agent-memory/` — agents no longer load per-agent memory. Move what is still true into `docs/knowledge.md`, then delete the folder.

5. **Check it.** `python3 scripts/build-agents.py --check` and `python3 scripts/check-template.py` both pass, and so does the project's own CI. Merge, then close any older sync or cleanup pull request.

6. **Start the next phase** with `/build-with-agent-team implementation <phase>`, or `refinement` if it has no spec. The coordinator opens `docs/state.md` from the old state files and works in `docs/phases/phase-X/` from then on.

   - A phase that was already refined: `git mv docs/phase-X-component-breakdown.md docs/phases/phase-X/spec.md`. Record which components are `spec-validated` in `docs/state.md`; the spec itself need not change.
   - A project with a user interface and no `docs/DESIGN.md`: name the documents that hold the design in the profile, or have the `design` agent write them from the existing app.

## A run in flight

Do the steps above on a branch from the phase branch, with its pull request into the phase branch, and add:

- **Stop first.** No session or agent is writing, and nobody's uncommitted work is in the way. Commit the run's records as they stand before changing them.
- **Rewrite the state, do not convert it.** Open `docs/state.md` with where each component really is: accepted ones with their commits, the one in progress with what it still owes and where its worktree is, the rest `spec-validated` or `queued`.
- **Carry the obligations.** Terms held in a Steward's ledger, contracts or a journal that bind components not yet built go into one document the next assignments can cite by heading. The ledger, journal and tracker then stay as history.
- **Finish an unfinished component on the new route.** Implement commits what exists, repairs and commits again; Review then verifies those commits from the start.
- **Rewrite the prompt that resumes the run**, if it has one, so it names no retired role or file.

## Reading older text

Specs, decisions and backlog rows written before the upgrade keep their wording. Read them so:

| Older text says | Read |
|---|---|
| Lead Coordinator; the Steward's verdict, Challenge or Hold | The coordinator, and the *Stewardship* checks in the skill |
| Test, or Implement, runs the component tier or gate | Review runs it, once, on the committed component |
| Test Phase X; the aggregate Review; the phase-gate commit | Review Phase X |
| Debug | Implement's repair |
| Phase Docs | The coordinator's phase summary |
| FROZEN; a scoped or unscoped fingerprint | The component's commit |
| The Git, host or simulator lease | One agent at a time |
| A component overview; a component test or review report | § Delivery and § Review of `docs/phases/phase-X/component-X-Y.md` |

## What moved

| Before | Now |
|---|---|
| `docs/agent-team-state.md`, `docs/phase-progress.json` | `docs/state.md` |
| `docs/decisions/` | `docs/decisions.md`; earlier records can stay in the folder, indexed from it |
| `docs/journal/`, `docs/steward-ledger.md` | Not kept: Git history, the component records and `docs/decisions.md` carry it |
| `docs/phase-X-component-breakdown.md` | `docs/phases/phase-X/spec.md` |
| `docs/components/phase-X-component-X-Y-overview.md`, `docs/test-reports/phase-X-component-X-Y-test-report.md` | `docs/phases/phase-X/component-X-Y.md` (§ Delivery and § Review) |
| `docs/phase-X-test-report.md` | `docs/phases/phase-X/review.md` |
| `docs/phase-summaries/phase-X.md` | `docs/phases/phase-X/summary.md` |
| `docs/technical-research-phase-X.md` | `docs/phases/phase-X/research.md` |
| `docs/stitch-design-prompt.md` | `docs/DESIGN.md` and `docs/design/screens.md` |

Documents from closed phases stay where they are as history. Nothing needs converting.

## What changed in the flow

| Before | Now |
|---|---|
| A Lead Coordinator plus a persistent Steward with Challenges, Holds and a ledger | One coordinator, which applies the *Stewardship* checks in the skill itself |
| Five assurance lanes choosing between Implement, Test and Review | Every component is implemented, then reviewed |
| Test, Debug and Phase Docs agents | Review runs the component and phase tiers, Implement repairs, the coordinator writes the phase summary |
| Evidence identified by `scripts/worktree-fingerprint.py` | Evidence identified by the commit it ran on |
| Review or Implement owning the commit depending on the lane | Each role commits what it owns before it reports |
| Parallel authors only with a complete integration protocol in the profile | *Writing Ahead* in the skill, when the profile's *Delivery mode* allows it |
| Light and expansive build skills, and a waitlist skill | One skill: `build-with-agent-team` |
| Autonomous and Lite variant agents | `Mode: autonomous` in the assignment |
| Design only on the waitlist path | Design is a planning step, alongside the solution design |
| Per-agent memory in `.claude/agent-memory/` | `docs/knowledge.md`, readable by all three assistants |
