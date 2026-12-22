## Validation Tiers And Evidence

`docs/project-profile.md` defines three validation tiers. Each has one owner, and a tier that passed is not run again for an unchanged candidate:

- **Targeted** — fast inner-loop checks for the code being changed. Implement runs it while building and before every hand-off.
- **Component** — one clean verification of the delivered component: its required tests, the build, lint, and a real-runtime smoke path. Review runs it once per component candidate.
- **Phase** — the full cumulative suite plus every UI/E2E flow and critical backend path named in the phase's Validation Targets. Review runs it once at phase close, in phase mode.

**The candidate is a commit.** Implement commits to the phase branch before handing off, and every verdict names the commit it examined. Evidence stays valid while nothing outside `docs/` has changed since that commit (`git diff --quiet <sha> HEAD -- . ':(exclude)docs'` exits 0 and the worktree is clean). When something has changed, rerun only the checks that change can affect. Writing a document never invalidates a result.

Every recorded run states the exact commands (taken from the profile), exit status, duration, the number of tests executed against the number requested, and the commit. A run that executed zero tests is never a pass, whatever its exit code or result bundle says. Where the profile names a toolchain (compiler or Xcode build, SDK, runtime), record it beside the result: a changed toolchain voids earlier execution evidence. Raw logs, result bundles and screenshots live in the repository's gitignored `.evidence/phase-N/`, never in `/tmp` or a session scratchpad, so a reboot or a new session cannot erase them.

Use the profile's named fallback when a preferred tool cannot finish within its client timeout; if an earlier recorded duration already exceeds that timeout, do not launch the doomed attempt first.

Simulators, device sessions, local servers on fixed ports and mutable test databases are used by one agent at a time. Before starting one, list what is already running and wait for it to stop; the profile's host limits (for example the maximum number of booted simulators) are hard rules. Where the profile names host thresholds (load, memory, disk), record a host snapshot with the evidence and start only below them.

Components are built one at a time on the profile's phase branch: Review accepts a component before the next one starts.
