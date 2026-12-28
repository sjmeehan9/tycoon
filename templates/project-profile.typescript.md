# Project Profile — __PROJECT_NAME__

The single source of truth for everything stack- and repo-specific. Every agent reads this before running build, test, or validation commands. Keep it current — agents trust it over their own assumptions.

## Platform & languages

- TypeScript (strict mode)
- Package manager: pnpm

## Validation tiers

Each tier has one owner, and a tier that passed is not run again for an unchanged commit. Every recorded run states the exact commands, the result, the duration, the number of tests executed against the number requested, and the commit it ran on. Evidence stays valid while nothing outside `docs/` has changed since that commit. Raw evidence (logs, reports, screenshots) lives under the gitignored `.evidence/phase-N/`.

### Tier 1 — Targeted inner loop

Owned by Implement: run while building, and green before every hand-off to Review. Run focused checks for the changed files and tests through the available runner; the executable repository fallback has no unresolved placeholders:

```bash
pnpm lint
pnpm build
```

### Tier 2 — Component gate

Owned by Review: run once for each component's committed candidate, before Review exercises the feature. Implement does not run it first.

```bash
pnpm build
pnpm lint
pnpm test
pnpm exec playwright test --grep @smoke  # when the project has a web UI
```

The component spec may name a narrower concrete test command before implementation. Maintain a stable `@smoke` Playwright set for the primary runtime flow; omit the Playwright command only when the profile explicitly records that the project has no web UI. Never leave shell metasyntax placeholders in the profile.

### Tier 3 — Phase gate

Mandatory, and owned by Review in its phase review, after every component of the phase is accepted. Run the full cumulative suite plus the phase plan's named UI and critical-backend Validation Targets:

```bash
pnpm install --frozen-lockfile
pnpm build
pnpm lint
pnpm test
pnpm exec playwright test  # when the project has a web UI
```

### Slow tests

Tier 1 and Tier 2 stay fast as the suite grows. A test that takes over 2 seconds is kept in a file named `*.slow.test.ts`, which the Tier 2 test command leaves out and the Tier 3 command includes (record both commands above once the test runner is chosen). A random test keeps a small fixed-seed sample in an ordinary test file. Tier 2's tests have [record — for example 5] minutes: a component that takes them over it moves its slowest tests before hand-off. No test is deleted or weakened to meet it.

### Shared resources

- Components are built one at a time on the phase branch: Review accepts a component before the next one starts.
- Mutable databases, browsers, fixed ports, local services and fixtures are used by one agent at a time: before starting one, check nothing else holds it.
- Other projects' sessions share this machine. Book a slow suite, a browser run or a container as `heavy`, and a fixed port by its name, with `python3 scripts/machine.py`; `.github/instructions/machine.instructions.md` has the rules.
- Once a phase spec is approved, agents do not pause for per-component plan approval. Pause only for a material spec change, conscious descope, new external authority, or a human gate named in this profile.

## Test frameworks

- **Unit:** Jest (or Vitest — record the choice here once made)
- **UI / E2E harness:** Playwright — this is the harness Review's phase review runs over the phase's user-facing flows

## Human validation channel

Preview deployment (or local dev server) per Run instructions; phase validation lists the flows to exercise under **Required actions (human)** when manual verification is needed.

## Test & coverage policy

Essential tests proving the primary paths. Coverage is **not measured** — do not add coverage flags or report coverage gaps as findings.

## Project layout

```
package.json     project metadata & scripts
src/             application code
tests/           unit tests (e2e/ for Playwright specs)
docs/            project documents: plans, the design, one folder per phase, running records
```

## Run instructions

```bash
pnpm install
pnpm dev    # adjust to the real dev script once it exists
```

Secrets and configuration live in root-level `.env.local` (copied from `.env.example`; gitignored) — never commit real secrets.

## Git workflow contract

- `main` is protected — never commit to or merge `main` directly.
- One branch per phase: `phase-[X]`. Components are built one at a time and committed to the phase branch (`feat(phase-X): Component X.Y — [name]`); a repair is a further `fix(phase-X): …` commit, and review and coordination documents are `docs(phase-X): …` commits.
- The phase branch merges to `main` only after `docs/phases/phase-X/review.md` records PASS **and** the human has approved (the merge request goes under Required actions).
- Production deploys additionally require an explicit approval gate (Required actions) — preview deploys are unrestricted.
- Standalone fixes outside a phase: short-lived branch + PR.

## External services & human-task inventory

Feeds Component X.1 (human setup) of each phase. List accounts, API keys, and infrastructure the project needs (fill in during planning):

- (none yet)

## Performance budgets

- Lighthouse mobile ≥ 90 on primary pages (adjust per project)
- LCP < 2.5s on a mid-tier device over 4G

## Framework versions

- Verify current framework versions (Next.js/Node/etc.) against official documentation during Technical Validation; record them here.

## Harness and toolchain facts

Written by the coordinator in the component's documentation commit whenever a report records a discovery that changes how a command runs: a tool breakage, a runtime or SDK behaviour, a service or host limit, a working procedure. One line each — date · fact · source (report or evidence path). If a fact changes a default, update `AGENTS.md` in the same commit. A fact kept only in a session resurfaces later as new drift. At most 40 lines: a fact that replaces an older one deletes it, and a fact that no command in this profile depends on any more is removed.

List here, too, any test known to fail now and then, with its symptom: a listed test that fails alone is run again before it is read.

- none yet

## Delivery mode (optional)

How delivery runs here where it differs from the `build-with-agent-team` skill. Leave as `standard` to follow the skill as written. Anything set here governs over the skill and the agent definitions, so state each rule with the owner's decision behind it: which roles run, who runs a validation tier, agent caps, writing ahead in worktrees, where a record is kept, approvals given in advance and exactly what they cover.

- standard

## Delivery posture

Read by the coordinator and by Review to keep scrutiny proportionate; update when the answer changes.

- **Audience:** [personal/local tool · internal team · public free · public paid]
- **Monetisation:** [none · one-off · subscription]
- **Data sensitivity:** [none · personal data · regulated]
- **Accepted risks:** [what the owner has knowingly accepted, which Review records and does not block on — for example: loss in the one-off migration from the previous version; two devices changing one record at the same moment — or `none`]
- **Scrutiny consequence:** [what hardening is proportionate now and what is not — e.g. a personal/local tool needs essential-path correctness only, no multi-tenant/abuse/scale/compliance hardening, and Hardening notes stay deferred; a public paid app makes security, privacy, and payment findings proportionate]

## Standards file

`.github/instructions/copilot.instructions.md` (TypeScript section applies).
