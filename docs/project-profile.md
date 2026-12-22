# Project Profile — Laneway Tycoon

The single source of truth for stack- and repository-specific execution. The
approved product and implementation plan in the root Codex conversation remains
the product source of truth.

## Platform & languages

- Browser-only responsive Progressive Web App
- TypeScript in strict mode
- React 19.2 and Vite 8.1
- Node.js 22.12 or newer; pnpm 10
- No backend, account system, secrets, analytics, or runtime external services

## Validation tiers

Implement owns all three tiers here (§ Delivery mode). A tier that passed is not
run again for an unchanged commit. Every recorded run states the exact commands,
the result, the duration, the number of tests executed against the number
requested, and the commit it ran on. Evidence stays valid while nothing outside
`docs/` has changed since that commit. Raw evidence (logs, reports, screenshots)
lives under the gitignored `.evidence/phase-N/`.

### Tier 1 — Targeted inner loop

Run while building, and green before a component is committed: the focused unit,
component, or Playwright files the component's spec names. When there is no
narrower safe command, use this executable fallback:

```bash
pnpm build
pnpm lint
```

An isolated setup or documentation component may use this tier as its completion
gate, only when its approved spec says so explicitly.

### Tier 2 — Component gate

Run once on the component's commit. The spec may replace the two retained smoke
journeys with exact, narrower Playwright files that exercise the changed runtime
path, but it may not omit a real-browser path for UI, persistence, PWA, WebGL,
or responsive-layout work.

```bash
pnpm build
pnpm lint
pnpm test
pnpm exec playwright test tests/e2e/cart-day.spec.ts tests/e2e/accessibility.spec.ts
```

### Tier 3 — Phase gate

The final component of every phase runs the complete cumulative sequence and all
named phase-plan Validation Targets. "Phase PASS" means exactly this tier plus
those targets passed for the recorded commit:

```bash
pnpm install --frozen-lockfile
pnpm build
pnpm lint
pnpm test
pnpm test:e2e
```

### Shared resources

- Components are built one at a time on the phase branch.
- Browsers, the preview server and port `4173` are used by one agent at a time:
  before starting one, check that nothing else holds it.

## Test frameworks

- **Unit/component:** Vitest and React Testing Library
- **UI/E2E harness:** Playwright with desktop Chromium and representative touch-mobile projects
- **Game balance:** deterministic seeded simulation tests exercising full campaign outcomes

## Human validation channel

Run `pnpm dev` or `pnpm preview`, then play the named phase flows in a 1280×800
desktop browser and a 360×780 touch-mobile browser or Playwright project. Dense
3D service must also be checked on a representative mid-tier WebGL-capable
mobile device. GitHub Pages is the production channel; publishing an approved
phase requires the explicit release gate in the Git workflow contract.

## Test & coverage policy

Essential tests must prove primary gameplay, persistence, responsive UI, and
offline paths. Coverage is not measured; do not add a percentage gate.

## Project layout

```text
package.json       project metadata, scripts, and dependencies
pnpm-lock.yaml     reproducible dependency resolution
src/               application, simulation engine, UI, and content
public/            PWA metadata and bundled visual/audio assets
tests/             Vitest and Playwright tests
docs/              plans, one folder per phase from the next one on, records, and history
.evidence/         raw validation evidence (gitignored)
```

The obsolete bootstrap-only `pyproject.toml` is removed when the TypeScript
application scaffold is created.

## Run instructions

```bash
pnpm install
pnpm dev
pnpm build
pnpm preview
```

No `.env.local` is required for the game. Never add secrets to the repository.

## Git workflow contract

- Treat `main` as protected and never commit to it directly. Hosted evidence
  records that GitHub did not have an enforced protection rule at the last
  audit, so the PR/check workflow is mandatory even while server-side
  protection remains absent.
- Use one branch per additive phase: `phase-X` (Phase 7 onward for this
  initiative).
- Components are committed to their phase branch with messages in the form
  `feat(phase-X): Component X.Y — <name>`. A repair is a further
  `fix(phase-X): …` commit, and records are `docs(phase-X): …` commits.
- A phase may merge only after its validation targets pass,
  `docs/phases/phase-X/review.md` records PASS, and the human approves the merge.
  Merging to `main` publishes the site: the Pages workflow deploys every push.
- Each later phase may branch from the preceding phase's validated PASS head so
  implementation can continue before the preceding human-approved merge.
- Production publication and repository visibility changes require the final
  release gate, already identified as an intended outcome by the user.

## External services & human-task inventory

- Completed Phases 1–6 require no further setup.
- The next-level evolution introduces no account, credential, secret, backend,
  paid asset, or runtime external service.
- After each additive phase records PASS, the human approves or rejects its
  merge.
- The final additive phase requires explicit approval to publish the updated
  GitHub Pages release and a hosted desktop/touch-mobile/WebGL/offline check.

## Performance budgets

- Responsive at 360 CSS pixels wide through large desktop screens.
- At 360×780 during service, the compact 3D scene and complete rush dashboard
  must be simultaneously visible without document scrolling; live activity and
  stock follow below.
- Maintain at least a responsive 30 frames per second during a dense
  department-store rush on a representative mid-tier mobile device and target
  60 frames per second on desktop. Use bounded crowds, instancing, level of
  detail, and reduced-motion behavior where required without changing simulation
  truth.
- WebGL is required for gameplay. An unsupported browser receives an accessible
  explanatory message rather than a 2D gameplay fallback. Reduced-motion users
  retain the 3D scene and complete textual outcome parity with motion stopped or
  minimized.
- Lighthouse mobile scores of at least 90 for performance, accessibility, best
  practices, and PWA-installability checks where Lighthouse exposes them.
- Initial compressed application assets should remain practical for first load
  over mobile broadband; individual precached assets remain below the configured
  one-megabyte Workbox limit, and textures/models must be optimized.

## Framework versions

- React 19.2.x
- Vite 8.1.x
- TypeScript, Vitest, Playwright, ESLint, and `vite-plugin-pwa`: pin mutually
  compatible current stable releases in `pnpm-lock.yaml` during implementation.
- Three.js `0.185.1`, React Three Fiber `9.7.0`, and `@types/three` `0.185.4`
  are the exact MIT-licensed 3D pins verified against React 19.2 and Vite 8.1
  during Component 7.2 Technical Validation.
- Target Vite's modern-browser baseline, including Safari 16.4 or newer.

## Harness and toolchain facts

Written by the coordinator in the component's documentation commit whenever a
report records a discovery that changes how a command runs. One line each: date,
fact, source.

- 2026-08-08 · On a Mac, Chromium can't launch inside a restricted process
  sandbox, so the Playwright suites run outside it · source:
  `docs/phase-7-test-report.md`, `docs/agent-runbook.md`.
- 2026-08-09 · GitHub's runners draw WebGL with the Subzero software renderer.
  The Pages workflow sets `TYCOON_RENDERER_GATE_MODE: software-observation-subzero`,
  so its frame rates are observations; the calibrated 55 FPS gate is the local
  run · source: `.github/workflows/deploy-pages.yml`, `docs/phase-8-test-report.md`.

## Delivery mode — the lean team

The owner's decision of 18 July 2026, reconfirmed on 8 August 2026. It governs
over the `build-with-agent-team` skill and the agent definitions until the owner
changes it.

- **Two roles only:** `technical-business-analyst` and `implement`. No other
  agent role is started, Review included.
- **The Technical Business Analyst** owns the phase plan.
- **The coordinator** writes each phase's spec from the approved plan, keeps the
  work on scope and in sequence, and checks every result. It may run a validation
  itself. It writes no game code.
- **One Implement engagement delivers each component:** production code, tests, a
  review of its own work against the spec, corrections, and § Delivery of the
  component record. It passes Tier 1, commits, and runs Tier 2 on that commit.
- **The coordinator accepts the component** in § Review of its record: the commit,
  what it checked, and the verdict. The next component starts after that.
- **The final component closes the phase.** Implement runs Tier 3 and the
  Validation Targets and writes `docs/phases/phase-X/review.md` and the phase's
  documentation. The coordinator audits the report before the owner is asked to
  merge.
- **A clear failure goes back once** to the same engagement. A repeated,
  ambiguous, flaky, cross-component, data-corrupting, architecture or spec
  failure goes to the owner.

## Delivery posture

Recorded on 2026-12-22 from the README and this profile, for the owner to
correct.

- **Audience:** public, free · **Monetisation:** none · **Data sensitivity:**
  none, because saves stay in the player's browser and there are no accounts.
- **Scrutiny consequence:** the game's truth, saves, accessibility and offline use
  are held to a high bar. Security, abuse and scale hardening beyond that stay
  deferred.

## Standards file

`.github/instructions/copilot.instructions.md` (TypeScript section applies).
