# Tooling inventory

Every script, workflow, lane and tool configuration the template ships: where it runs, what it does and what it needs. A generated repository can see exactly which template assets it carries, which of them execute there, and the one interpreter they all share.

**Rule.** A new script, workflow, lane or MCP configuration adds a row here in the same commit. In `project-template`, `python3 scripts/check-template.py --template` fails when one has no row.

**Runs where.** *Template* = only in `project-template`. *Target* = in repositories generated from it. *Both* = both.

## Prerequisites

| Scope | Needed | Why |
|---|---|---|
| Every stack | `git`, `bash` (macOS `/bin/bash` 3.2 is enough), `python3` 3.10 or newer | `bootstrap.sh` fills placeholders with python3; the generator and the consistency check are python3 (3.11 or newer also validates the Codex TOML) |
| Every stack, humans | GitHub CLI `gh` | `gh repo create --template`, `scripts/template-cleanup.sh --pr`, pull requests |
| iOS only | Xcode (full install), XcodeGen, fastlane, Node 18+ (`npx` launches the MCP servers), an App Store Connect API key in `fastlane/.env` | Scaffold, build, test, simulator automation and TestFlight; see [`ios-setup-runbook.md`](ios-setup-runbook.md) |
| Python only | The Python version and tools named in `pyproject.toml` and `docs/project-profile.md` | The project's own choice; nothing in the template depends on it |
| TypeScript only | Node and the package manager named in `package.json` and `docs/project-profile.md` | The project's own choice; nothing in the template depends on it |

python3 is the only interpreter the template itself requires on a generated repository, whatever the stack. The build, test and lint commands agents run come from `docs/project-profile.md`, never from the template's scripts.

## Scripts

| Asset | Runs where | What it does | Requires |
|---|---|---|---|
| `bootstrap.sh` | Target, once after creation | Prompts (or takes flags) for name, platform and bundle id; writes `docs/project-profile.md`, `AGENTS.md`, `CLAUDE.md`, `.codex/config.toml` and a project `README.md`; scaffolds the platform (iOS: `project.yml`, Swift stubs, `fastlane/`, `.mcp.json`; Python: `pyproject.toml`, `src/`, `tests/`; TypeScript: `package.json`, `src/`, `tests/`); seeds `.templatesyncignore` from `templates/templatesyncignore` | bash, git, python3. iOS: runs `xcodegen generate` when installed and warns when xcodegen, fastlane or npx are missing |
| `scripts/build-agents.py` | Both, in CI; run by hand only where sources are edited, which is the template | Renders `agents-src/*.src.md` and `skills-src/*.src.md` into `.claude/agents/`, `.github/agents/`, `.codex/agents/`, `.claude/skills/`, `.github/skills/` and `.agents/skills/`. `--check` fails on drift, on a generated file no source renders, on a retired path that still exists, and on an agent body longer than the 30,000 characters GitHub Copilot accepts | python3 |
| `scripts/check-template.py` | Both, in CI; `--template` in the template only | Structural consistency: the skill's team table and the agent sources name the same agents; retired vocabulary has not returned; links in the template's documentation resolve; the profile templates carry the sections agents cite. With `--template`: every script, workflow and tool configuration has a row here, and `.templatesyncignore` equals its seed | python3 |
| `scripts/machine.py` | Both: by every session, through the session hooks or by hand | Shares one computer between sessions. Keeps a register outside every repository (`~/.agent-machine/`, or `AGENT_MACHINE_HOME`): `machine.md`, the machine and its owner's limits, and `calendar.md`, every booking. `init` registers the machine; with no command it prints the machine against its limits and what is held; `book`, `run` and `release` hold a simulator, a heavy run or a named resource; `reclaim` shuts down a simulator nobody booked; `storage` reports free space and whose each store is to clear. Rules: `.github/instructions/machine.instructions.md` | python3 3.9 or newer, git, macOS or Linux (memory and simulator readings on macOS only); the register folder writable from the assistant's sandbox |
| `scripts/template-cleanup.sh` | Target: run by every template sync before it commits, or by hand; from the template with `--target` | Deletes the paths in `templates/retired-paths.txt`, except one that the project's own code still calls, which it keeps and reports with its callers; merges `templates/templatesyncignore` into the root `.templatesyncignore` and drops retired entries from it; adds `.evidence/` to `.gitignore`. Dry run by default; `--in-place` changes the worktree, `--apply` commits on a branch, `--pr` pushes and opens the pull request | bash, git; `gh` for `--pr` |

## Lists the scripts read

| Asset | Read by | Content |
|---|---|---|
| `templates/retired-paths.txt` | `scripts/template-cleanup.sh`, `scripts/build-agents.py`, `scripts/check-template.py` | Paths the template used to ship. The sync action never deletes a file, so the cleanup script does |
| `templates/templatesyncignore` | `bootstrap.sh`, `scripts/template-cleanup.sh` | The project-owned paths a template sync must never overwrite; the canonical copy of the root `.templatesyncignore`, which sync cannot update |

## GitHub Actions workflows

| Asset | Runs where | What it does | Requires |
|---|---|---|---|
| `.github/workflows/agents-drift-check.yml` | Both, on pushes to `main` and pull requests that touch template-owned paths | Runs `build-agents.py --check` and `check-template.py` (with `--template` in `project-template`) | GitHub Actions (`ubuntu-latest` provides python3 and git) |
| `.github/workflows/template-sync.yml` | Target only (`github.repository != 'sjmeehan9/project-template'`), Mondays 05:00 UTC and on manual dispatch | Opens a pull request bringing the template's `main` into the repository through `actions-template-sync` (squash pull; the template wins conflicts), and closes the older sync pull request it replaces. The action never deletes a file, so its `precommit` step runs `scripts/template-cleanup.sh --in-place`. Paths in `.templatesyncignore` are restored before the commit. GitHub disables the schedule in a public repository after 60 days without activity: `gh workflow enable template-sync.yml` turns it back on | `TEMPLATE_SYNC_PAT` secret: read on the template, contents + pull-requests + workflows write on the target |

## Lanes and tool configuration

| Asset | Runs where | What it does | Requires |
|---|---|---|---|
| `fastlane/Fastfile` lanes `beta` and `test` (from `templates/ios/fastlane/Fastfile`) | iOS targets | `beta`: `xcodegen generate`, archive and export for the App Store with the App Store Connect API key (role Admin) passed to `xcodebuild` as well as to the upload — no Xcode sign-in — with Xcode's build-number management disabled and the shipped `CFBundleVersion` read back from the ipa; upload to TestFlight. Run by the coordinator only after the owner approves at the phase's human validation gate, once per approval. `test`: unit and UI tests on the profile's simulator | fastlane, xcodegen, Xcode; `ASC_KEY_ID`, `ASC_ISSUER_ID`, `ASC_KEY_PATH` in `fastlane/.env` |
| `project.yml` (from `templates/ios/project.yml`) | iOS targets | XcodeGen spec that generates the gitignored `.xcodeproj`: app, unit-test and UI-test targets and one scheme | xcodegen |
| `.mcp.json` (from `templates/ios/mcp.json`) | iOS targets, Claude Code | Project-scoped MCP servers: XcodeBuildMCP with `XCODEBUILDMCP_ENABLED_WORKFLOWS=simulator,simulator-management,ui-automation` (build, run, test, tap/type/snapshot) and ios-simulator MCP (read-only tree verifier on Xcode 27), both launched with `npx` | Node 18+/npx; macOS 14.5+ and Xcode 16+ |
| `.codex/config.toml` (from `templates/codex/config.base.toml`, plus `templates/codex/config.ios-mcp.toml` on iOS) | All targets, Codex users | Sandbox and approval defaults, `~/.agent-machine` as a writable root so `scripts/machine.py` can reach the register, and `[agents] max_concurrent_threads_per_session`; on iOS, the same two MCP servers as Codex-native `[mcp_servers.*]` tables | Codex CLI; the repository must be trusted on its first run |
| `.claude/settings.json`, `.codex/hooks.json`, `.github/hooks/machine.json` | Both, at the start and end of every session in Claude Code, Codex and Copilot | Session hooks. At the start they run `scripts/machine.py hook start`, which puts the machine's state in front of the session; at the end `hook end`, which releases what the session holds. They never stop a session. A project that commits settings of its own to one of these paths lists the path in `.templatesyncignore` and keeps the two hooks | python3, git. Codex: a trusted repository, and the hooks reviewed once with `/hooks`. Copilot: read from the default branch by its cloud agent |

## Stack coupling at a glance

- iOS assets (`fastlane/`, `project.yml`, `.mcp.json`, the Codex MCP tables, the Swift stubs) land only through `bootstrap.sh --platform ios`. A Python or TypeScript repository carries them only as templates under `templates/ios/`, which nothing executes.
- The template's own scripts need python3 and git on every stack, and nothing else. `scripts/machine.py` is the same on every stack; it reads simulators and memory only where macOS provides them.
- Build, test, lint and distribution commands belong to the project. They are recorded in `docs/project-profile.md` and run from there.
