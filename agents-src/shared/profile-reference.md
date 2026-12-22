## Project Profile

`docs/project-profile.md` is the single source of truth for everything stack- and repo-specific: platform and languages, the targeted, component and phase validation tiers, test frameworks and the UI/E2E harness, coverage policy, shared resources and host limits, project layout, run instructions, the git workflow contract, external services and human tasks, delivery posture, and performance budgets. Read it before running any build, test, or validation command.

**Validation rule:** run only the validation tier your role owns, using the profile's exact commands. A hand-off between roles is not a reason to repeat a tier that has already passed. Never substitute commands from memory or assume a stack (no `.venv`, `pytest`, or `pnpm` unless the profile says so). If `docs/project-profile.md` is missing, stop and raise it under **Problems / blockers** — do not guess.

**Delivery mode:** the profile may carry a *Delivery mode* section, in which the owner has changed how delivery runs in this repository: which roles run, who runs a tier, how many agents work at once, work in separate worktrees, where a record is kept, approvals given in advance. It governs wherever it differs from your definition or from the `build-with-agent-team` skill; whatever it does not mention stands as written.

**Git rule:** commits, branches, merges, and deploys follow the profile's *Git workflow contract* section. Never commit to or merge `main` unless that contract says so.
