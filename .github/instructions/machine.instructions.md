---
description: How agent sessions share this computer — the register, bookings, storage, heavy runs and the iOS simulator.
applyTo: '**'
---
# Sharing The Machine

Other sessions use this computer while you do: other projects, other assistants, scheduled runs, and its owner. Its disk, memory, processor and iOS simulator are shared by all of them. These rules hold in every repository made from `project-template`. They protect other projects' sessions, so a profile may be stricter than them, and its § Delivery mode cannot relax them.

## The register

`python3 scripts/machine.py` is the only way in. It keeps two files outside every repository, in `~/.agent-machine/` (or the folder `AGENT_MACHINE_HOME` names):

- **`machine.md`** — what the machine is, the limits its owner sets, and the owner's notes. `init` detects the machine and writes default limits. An agent never changes a limit or a note: propose it under **Required actions (human)**.
- **`calendar.md`** — every booking, coming, current and past, which makes it the timesheet of what each project used. It changes only through the script.

| Command | Use |
|---|---|
| `machine.py` | The machine now against its limits, what is held, what is booked |
| `machine.py book <resource> <minutes>` | Hold a resource from now. `--next` takes the first free time, `--at 02:00` a set time, `--as "review 3.2"` names the holder |
| `machine.py run <resource> <minutes> -- <command>` | Book, run the command, release, whatever the result |
| `machine.py release [id]` | End what this session holds and give up its places in the queue |
| `machine.py reclaim` | Shut down a simulator nobody booked, once its wait is over |
| `machine.py storage` | Free space against the floor, and whose each store is to clear |

A resource is `simulator` (a booted iOS simulator, which is a heavy run too), `heavy` (see *Heavy runs*), or any name one session uses at a time, such as `port-3000`. Exit status 2: another session has it. 3: the machine is outside its limits. 4: it has no register.

## Arriving

1. **Read the machine before anything else.** The session hooks print it in Claude Code, Codex and Copilot; where none ran, run `python3 scripts/machine.py`.
2. **No register:** run `init`, and ask the owner under **Required actions (human)** to check the limits. In a throwaway cloud sandbox there is nothing to share: carry on.
3. **A session started by a schedule** arrives the same way. Whoever sets the schedule up books its first run with `--at`, and each run books the next before it ends, so other sessions see it coming. A time set with `--at` belongs to the repository and outlives the session that set it: the session that turns up for it runs `book` again to start.
4. **Start nothing that cannot finish** before the next booking of that resource begins.

## Living together

- **Book, then start.** The calendar is what sessions intend and the measurement is what is true. Both must be clear, and `book` checks both.
- **Book what you will use:** the run's recorded duration and a margin. Book again before the time is up; if the next booking is in the way, stop at your time.
- **Release at once** when the run ends, passed or failed. Prefer `run`, which cannot forget.
- **Busy means wait.** On exit 2, take the next free time with `--next` and do work that needs no shared resource. On exit 3, read again in ten minutes, six times at most, then report Status **BLOCKED** with the script's output under **Problems / blockers**. Never start anyway.
- **Touch only what is yours.** Never stop, kill, change or delete another session's processes, simulators, bookings or files, and never quit the owner's applications. Release a booking by id only when it is your own.
- **Leave nothing behind.** End every process you started, shut down what you booted, release, and say so in your report.

## Storage

- Nothing heavy starts under the free-disk floor. `machine.py storage` shows the space and what holds it.
- **Yours to clear, without asking:** what this repository's runs made. Build products and caches inside the checkout; this project's own folder in `DerivedData`; result bundles and archives your run wrote; `.evidence/` of closed phases, except what a record cites; worktrees that have landed; simulator devices and containers your run created. Delete by explicit path, never by a pattern that reaches outside the repository. A file is not yours because git ignores it: an asset, a download or a dataset someone placed there stays.
- **The owner's to clear:** everything `storage` lists under the machine, other repositories, and whatever you cannot show your run created. Report the sizes under **Required actions (human)**.
- **Never deleted:** simulator runtimes, a simulator device you did not create, a signed-in device, session histories, and whatever the owner's notes name.
- Raw output goes where the profile says, under `.evidence/`; nothing that matters goes in `/tmp`. Clear your leftovers when a component is accepted and when a phase closes, and give the free space in the phase report.

## Heavy runs

A run is heavy when it boots a simulator, builds or archives an app, runs a component or phase tier, drives a browser, starts a container, or last time held about 1.5 GB of memory or every core for over a minute.

- Book `heavy` (a `simulator` booking covers it), and run one tier at a time: the narrowest your role owns.
- Use the workers the profile gives, never more: each is another copy in memory.
- Watch the machine while it runs. Outside its limits at three readings a minute apart, stop your own run, release, and report it as blocked by the machine, with the readings. That is never a test failure and never a repair round.
- A heavy run that failed on a timeout is run once more on a clear machine before anyone reads it as a finding.
- Close what the run opened (watchers, local servers, browsers, containers), then release.

## The simulator

- A `simulator` booking lasts from before the boot until the device reads `(Shutdown)`. Every `xcodebuild test` boots its destination, and a viewer that attaches boots one too: both need the booking.
- Use only the devices the profile names, by UDID. Create none the profile does not list, and delete one your run created.
- **Close:** `xcrun simctl shutdown <UDID>`, poll `xcrun simctl list devices` until it reads `(Shutdown)`, detach any viewer, then release. Never `shutdown all`.
- **Clear:** erase only a device that is this project's alone and has never been signed in, with the device shut down. A device another project uses, or a signed-in one, is erased on the owner's word. Never `erase all`, never `delete unavailable`, never remove a runtime.
- **Your time ran out with your simulator still up:** shut it down, then book again.
- **A simulator nobody booked** blocks a boot. The script notes when it was first seen. After the machine's wait, a session that needs the simulator now may run `machine.py reclaim`: it shuts the device down, erases nothing, and records who did it. It refuses while an `xcodebuild` is running. Nothing else is ever reclaimed.
- **The owner is a session too.** `python3 scripts/machine.py book simulator 120 --as owner` keeps agents off a simulator in use by hand.
