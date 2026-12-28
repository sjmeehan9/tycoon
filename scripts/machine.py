#!/usr/bin/env python3
"""Share one machine between agent sessions: its limits, and a calendar of who holds what.

The register lives outside every repository, in $AGENT_MACHINE_HOME or ~/.agent-machine:
machine.md is the machine and the limits its owner sets; calendar.md is every booking, coming,
current and past. The rules are in .github/instructions/machine.instructions.md.

    machine.py                            the machine now, what is held, what is booked
    machine.py book simulator 30          hold it for 30 minutes from now, or learn when it is free
    machine.py book heavy 90 --at 02:00   a set time, for a scheduled run (--next: the first free time)
    machine.py run heavy 20 -- <command>  book, run the command, release
    machine.py release [id]               give back what this session holds
    machine.py reclaim                    shut down a simulator nobody booked, once its wait is over
    machine.py storage                    free space, and whose it is to clear
    machine.py init                       register this machine, or detect it again

Exit status: 0 done, 2 booked by another session, 3 the machine is outside its limits,
4 no register. Anything else is 1.
"""

import argparse
import contextlib
import fcntl
import functools
import json
import os
import platform
import re
import secrets
import shutil
import signal
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path

HOME = Path(os.environ.get("AGENT_MACHINE_HOME") or Path.home() / ".agent-machine")
MACHINE, CALENDAR = HOME / "machine.md", HOME / "calendar.md"
KEYS = ("id", "res", "who", "start", "end", "state", "sid", "where", "note")
LIVE = ("booked", "held")  # booked: kept for later; held: in use now
STAMP = "%Y-%m-%d %H:%M%z"
# The binary's own path: an idle XcodeBuildMCP server does not match it.
XCODEBUILD = "Contents/Developer/usr/bin/xcodebuild"
SEALED = f"The register in {HOME} cannot be written from here. Allow that folder in the assistant's sandbox."
UNREGISTERED = (
    f"This machine has no register ({MACHINE}). On a computer that sessions share, run "
    "`python3 scripts/machine.py init` and ask the owner to check its limits. "
    "In a throwaway cloud sandbox there is nothing to share: carry on."
)
# The limits an owner may change in machine.md: key, default for the detected machine, meaning.
LIMITS = (
    ("heavy_slots", lambda d: max(1, d["ram_gb"] // 8), "heavy runs at once: a simulator, a large build, a slow suite"),
    ("simulators", lambda d: max(1, d["ram_gb"] // 8), "simulators booted at once"),
    ("disk_floor_gb", lambda d: 12, "nothing heavy starts with less free disk than this"),
    ("memory_floor_pct", lambda d: 20, "nothing heavy starts with less free memory than this"),
    ("load_ceiling", lambda d: d["cores"], "nothing heavy starts above this 1-minute load"),
    ("longest_booking_min", lambda d: 90, "a longer run books again before its time is up"),
    ("reclaim_after_min", lambda d: 15, "a simulator nobody booked may be shut down after this long"),
    ("history_days", lambda d: 30, "finished bookings stay in calendar.md this long"),
)
# Stores outside any repository. An agent reports their size; only the owner clears them.
STORES = (
    "~/Library/Developer/Xcode/DerivedData",
    "~/Library/Developer/Xcode/Archives",
    "~/Library/Developer/Xcode/iOS DeviceSupport",
    "~/Library/Developer/CoreSimulator/Devices",
    "/Library/Developer/CoreSimulator/Volumes",
    "~/Library/Developer/XcodeBuildMCP",
    "~/Library/Containers/com.docker.docker",
    "~/Library/Caches/ms-playwright",
    "~/Library/pnpm",
    "~/.npm",
    "~/.cache",
)
INTRO = """# This machine

Every agent session on this computer shares it. `scripts/machine.py`, in any repository made from
project-template, reads this file. The limits are the owner's: change a value and it holds from the
next command, and 0 closes heavy runs or the simulator. `machine.py init` detects the first table
again and leaves the rest as it is.
"""
NOTES = "What the owner wants every session to know: what is never deleted, when the machine is needed."
HEAD = """# Machine calendar

Every booking on this machine: coming, current and past. `scripts/machine.py` writes it; read it
freely, change it only through the script. Times are local. States: booked (kept for later), held
(in use), released, lapsed (its time ran out), unbooked (a simulator found booted with no booking).

| Id | Resource | Who | From | Until | State | Session | Where | Note |
|---|---|---|---|---|---|---|---|---|
"""
said = ""


def sh(*command, limit=20):
    """A command's output, or nothing when it is missing, fails or takes too long."""
    try:
        return subprocess.run(command, capture_output=True, text=True, timeout=limit).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ""


SID = (os.environ.get("AGENT_MACHINE_SESSION") or os.environ.get("CLAUDE_CODE_SESSION_ID") or "")[:8]
HERE = sh("git", "rev-parse", "--show-toplevel") or os.getcwd()


def fail(code, text):
    global said
    said = text
    print(text, file=sys.stderr)
    sys.exit(code)


def cells(text):
    """The rows of every Markdown table in a text."""
    lines = [line.strip() for line in text.splitlines()]
    return [
        [cell.strip() for cell in line[1:-1].split("|")]
        for line in lines
        if line.startswith("|") and not re.fullmatch(r"[|\-: ]+", line)
    ]


@functools.lru_cache(maxsize=None)
def values():
    """What machine.md records, key by key."""
    if not MACHINE.is_file():
        fail(4, UNREGISTERED)
    rows = cells(MACHINE.read_text(encoding="utf-8"))
    return {row[0]: row[1] for row in rows if len(row) > 1 and re.fullmatch(r"[a-z_]+", row[0])}


@functools.lru_cache(maxsize=None)
def detect():
    ram = int(sh("sysctl", "-n", "hw.memsize") or os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES"))
    return {
        "model": sh("sysctl", "-n", "hw.model") or platform.machine(),
        "ram_gb": round(ram / 2**30),
        "cores": os.cpu_count() or 1,
        "disk_gb": round(shutil.disk_usage(Path.home()).total / 2**30),
    }


def limit(key):
    try:
        return float(values()[key])
    except (KeyError, ValueError):  # a limit this machine.md does not carry yet
        return float(next(default for name, default, _ in LIMITS if name == key)(detect()))


def facts():
    """The machine as measured now."""
    free = re.search(r"free percentage: (\d+)%", sh("memory_pressure"))
    booted = sh("xcrun", "simctl", "list", "devices", "booted")
    return {
        "disk": shutil.disk_usage(Path.home()).free / 2**30,
        "load": os.getloadavg()[0],
        "memory": int(free.group(1)) if free else None,
        "sims": re.findall(r"^\s+(.+?) \(([0-9A-F-]{36})\) \(Booted\)", booted, re.M),
        "build": bool(sh("pgrep", "-f", XCODEBUILD)),
    }


def outside(f):
    """Why nothing heavy may start now; empty when the machine is clear."""
    why = []
    if f["disk"] < limit("disk_floor_gb"):
        why.append(f"disk {f['disk']:.0f} GB free is under the floor of {limit('disk_floor_gb'):g} (machine.py storage)")
    if f["memory"] is not None and f["memory"] < limit("memory_floor_pct"):
        why.append(f"memory {f['memory']}% free is under the floor of {limit('memory_floor_pct'):g}")
    if f["load"] > limit("load_ceiling"):
        why.append(f"load {f['load']:.1f} is over the ceiling of {limit('load_ceiling'):g}")
    return why


def clock():
    return datetime.now().astimezone().replace(second=0, microsecond=0)


def when(text, now):
    """A start time: HH:MM is the next time the clock shows it; a date and time is itself."""
    try:
        if re.fullmatch(r"\d{1,2}:\d{2}", text):
            at = now.replace(hour=int(text.split(":")[0]), minute=int(text.split(":")[1]))
            return at if at > now else at + timedelta(days=1)
        return max(now, datetime.fromisoformat(text.replace(" ", "T")).astimezone())
    except ValueError:
        fail(1, f"'{text}' is not a time: give HH:MM, or a date and time such as 2027-01-31T02:00")


@contextlib.contextmanager
def calendar(now):
    """The bookings, held under the register's lock and written back when they changed."""
    values()  # no register, no calendar
    try:
        lock = open(HOME / ".lock", "w")
    except OSError:
        fail(1, SEALED)
    with lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        table = cells(CALENDAR.read_text(encoding="utf-8") if CALENDAR.is_file() else "") or cells(HEAD)
        rows = [dict(zip(KEYS, row)) for row in table[1:]]
        try:
            if table[0] != cells(HEAD)[0] or any(len(row) != len(KEYS) for row in table[1:]):
                raise ValueError
            for row in rows:
                row["start"], row["end"] = (datetime.strptime(row[key], STAMP) for key in ("start", "end"))
        except ValueError:
            fail(1, f"{CALENDAR} has columns or a row this script cannot read. Update this repository from the template, or correct the file.")
        before = repr(rows)
        for row in rows:
            if row["state"] in LIVE and row["end"] <= now:
                row["state"] = "lapsed"
        try:
            yield rows
        finally:
            oldest = now - timedelta(days=limit("history_days"))
            rows[:] = sorted((r for r in rows if r["end"] > oldest or r["state"] in LIVE), key=lambda r: r["start"])
            if repr(rows) != before:
                show = lambda v: v.strftime(STAMP) if isinstance(v, datetime) else re.sub(r"[|\n]", "/", str(v))
                text = HEAD + "".join("| " + " | ".join(show(r[k]) for k in KEYS) + " |\n" for r in rows)
                try:
                    (HOME / "calendar.tmp").write_text(text, encoding="utf-8")
                    os.replace(HOME / "calendar.tmp", CALENDAR)
                except OSError:
                    fail(1, SEALED)


def entry(res, label, start, end, state, note=""):
    who = Path(HERE).name + (f" · {label}" if label else "")
    return {"id": secrets.token_hex(2), "res": res, "who": who, "start": start, "end": end, "state": state, "sid": SID, "where": HERE, "note": note}


def mine(row, sid=""):
    """A booking is this session's, or this checkout's when either side knows no session."""
    sid = (sid or SID)[:8]
    return row["sid"] == sid if sid and row["sid"] else row["where"] == HERE


def blocking(rows, res, start, end, skip, extra=0):
    """The bookings that leave no room in the window, counting `extra` uses nobody booked.

    A simulator is a heavy run too; any other name has one holder at a time.
    """
    for need in ("simulator", "heavy") if res == "simulator" else (res,):
        room = int(limit("simulators" if need == "simulator" else "heavy_slots")) if need in ("simulator", "heavy") else 1
        same = lambda r: r["res"] == need or (need == "heavy" and r["res"] == "simulator")
        taken = [r for r in rows if r["state"] in LIVE and r["id"] not in skip and r["start"] < end and start < r["end"] and same(r)]
        if len(taken) + extra >= room:
            return taken or [None]
    return []


def stray(rows, sims, now):
    """One open row for as long as a simulator is booted while nobody holds a simulator booking."""
    held = any(r["state"] == "held" and r["res"] == "simulator" for r in rows)
    seen = next((r for r in rows if r["state"] == "unbooked"), None)
    if sims and not held:
        if not seen:
            seen = entry("simulator", "", now, now, "unbooked", ", ".join(name for name, _ in sims))
            seen.update(who="nobody", sid="", where="")
            rows.append(seen)
        seen["end"] = now
        return seen
    if seen:
        seen["state"], seen["end"] = "ended", now
    return None


def reserve(res, length, at="", take_next=False, label="", note=""):
    """Book a resource. Returns an exit status, a sentence, and the booking when there is one."""
    now = clock()
    span = timedelta(minutes=min(length, int(limit("longest_booking_min"))))
    measured = facts() if res in ("heavy", "simulator") and not at else None
    with calendar(now) as rows:
        seen = stray(rows, measured["sims"], now) if measured else None
        held = [r for r in rows if r["state"] in LIVE and r["res"] == res and mine(r)]
        skip = {r["id"] for r in held}
        start = when(at, now) if at else now
        full = blocking(rows, res, start, start + span, skip)
        if full:
            ends = sorted(r["end"] for r in rows if r["state"] in LIVE and r["end"] > start)
            first = next((t for t in ends if not blocking(rows, res, t, t + span, skip)), None)
            if not first:
                return 3, f"{res} is closed on this machine: its limit in {MACHINE} is 0.", None
            if not take_next:
                holders = "; ".join(f"{r['who']} until {r['end']:%H:%M}" for r in full)
                return 2, f"{res} is booked: {holders}. It is free from {first:%a %H:%M}: add --next to take that time, and do other work until then.", None
            start = first
        merged = [r for r in held if r["start"] < start + span and start < r["end"]]
        using = [r for r in merged if r["state"] == "held"]
        if measured and start <= now and not using:  # a fresh start: the machine itself must be clear
            why, off = outside(measured), []
            if seen:
                due = seen["start"] + timedelta(minutes=limit("reclaim_after_min"))
                off.append(f"{seen['note']} is booted and nobody has booked it (machine.py reclaim, from {due:%H:%M})")
            if measured["build"] and not any(r["state"] == "held" and r["res"] in ("heavy", "simulator") for r in rows):
                off.append("an xcodebuild is running that nobody booked")
            if off and blocking(rows, res, now, now + span, skip, extra=len(off)):
                why += off
            if why:
                return 3, "The machine is outside its limits: " + "; ".join(why) + ". Read it again in ten minutes.", None
        row = entry(res, label, start, start + span, "held" if start <= now else "booked", note)
        if at:  # a set time belongs to the checkout: the session that turns up for it takes it over
            row["sid"] = ""
        if merged:  # the same booking, moved: it keeps its id and, unless given again, its name
            kept = (using or merged)[0]
            row.update(id=kept["id"], who=row["who"] if label else kept["who"], note=note or kept["note"])
            row["start"] = kept["start"] if using else row["start"]
        gone = {r["id"] for r in merged}
        rows[:] = [r for r in rows if r["id"] not in gone] + [row]
    verb = "is yours" if row["state"] == "held" else "is booked for you"
    return 0, f"{res} {verb} from {row['start']:%a %H:%M} to {row['end']:%H:%M}, id {row['id']}. Release it the moment you stop.", row


def release(booking="", sid=""):
    """End what this session holds and drop its places in the queue. A set time stays, unless named by id."""
    now, count = clock(), 0
    with calendar(now) as rows:
        for row in list(rows):
            if row["state"] not in LIVE or not (row["id"] == booking if booking else mine(row, sid)):
                continue
            if row["state"] == "held":
                row["state"], row["end"] = "released", now
            elif booking or row["sid"]:
                rows.remove(row)
            else:
                continue
            count += 1
    return f"released {count} booking{'' if count == 1 else 's'}"


def run(a):
    """Hold a resource for exactly as long as a command runs."""
    if not a.command:
        fail(1, "usage: machine.py run <resource> <minutes> -- <command>")
    code, text, row = reserve(a.resource, a.minutes, label=a.label, note=" ".join(a.command)[:60])
    if code:
        fail(code, text)
    print(text, file=sys.stderr)
    process = None
    try:
        process = subprocess.Popen(a.command)
        signal.signal(signal.SIGTERM, lambda *_: process.terminate())  # pass a stop on, then release
        code = process.wait()
    except OSError as error:
        code = 127
        print(f"{a.command[0]}: {error}", file=sys.stderr)
    except KeyboardInterrupt:
        code = 130
        process.terminate() if process else None
    finally:
        release(row["id"])
    sys.exit(code if code >= 0 else 128 - code)


def reclaim():
    now, measured = clock(), facts()
    code, text = 0, "No simulator is booted without a booking."
    with calendar(now) as rows:
        seen = stray(rows, measured["sims"], now)
        due = seen and seen["start"] + timedelta(minutes=limit("reclaim_after_min"))
        if seen and measured["build"]:
            code, text = 3, "An xcodebuild is running, so the simulator is in use, booked or not. Wait for it."
        elif seen and due > now:
            code, text = 3, f"{seen['note']} has been booted with no booking since {seen['start']:%H:%M}. It may be shut down from {due:%H:%M}."
        elif seen:
            for _, udid in measured["sims"]:
                sh("xcrun", "simctl", "shutdown", udid, limit=120)
            text = f"Shut down {seen['note']}. Nothing was erased."
            seen.update(state="reclaimed", end=now, note=f"{seen['note']}, shut down by {Path(HERE).name}")
    fail(code, text) if code else print(text)


def report(hint=False):
    """The machine now, what is held and what is booked, in a few lines."""
    v, now, f = values(), clock(), facts()
    with calendar(now) as rows:
        seen = stray(rows, f["sims"], now)
        live = [r for r in rows if r["state"] in LIVE]
    why = outside(f)
    memory = "memory not measured" if f["memory"] is None else f"memory {f['memory']}% free (floor {limit('memory_floor_pct'):g})"
    line = lambda r: f"{r['res']} · {r['who']}{' (yours)' if mine(r) else ''} · {r['start']:%a %H:%M}–{r['end']:%H:%M} · id {r['id']}"
    out = [
        f"Machine  {v.get('model')} · {v.get('ram_gb')} GB · {v.get('cores')} cores · register {HOME}",
        f"Now      disk {f['disk']:.0f} GB free (floor {limit('disk_floor_gb'):g}) · {memory} · load {f['load']:.1f} "
        f"(ceiling {limit('load_ceiling'):g}) · simulators booted {len(f['sims'])} of {limit('simulators'):g}",
        "         " + ("not clear for a heavy run: " + "; ".join(why) if why else "clear for a heavy run"),
    ]
    out += [f"Held     {line(r)}" for r in live if r["state"] == "held"] or ["Held     nothing"]
    out += [f"Booked   {line(r)}" for r in live if r["state"] == "booked"]
    if seen:
        due = seen["start"] + timedelta(minutes=limit("reclaim_after_min"))
        out.append(f"Unbooked {seen['note']} booted since {seen['start']:%H:%M} with no booking; machine.py reclaim may shut it down from {due:%H:%M}")
    if f["build"] and not any(r["state"] == "held" and r["res"] in ("heavy", "simulator") for r in live):
        out.append("Unbooked an xcodebuild is running that nobody booked")
    notes = " ".join(MACHINE.read_text(encoding="utf-8").partition("## Notes")[2].split())
    out += [f"Notes    {notes[:600]}"] if notes and notes != NOTES else []
    if hint:
        out.append(
            "Before a simulator, a large build or a slow suite: python3 scripts/machine.py book <simulator|heavy> <minutes>; "
            "release when you stop. Rules: .github/instructions/machine.instructions.md"
        )
    return "\n".join(out)


def storage():
    def show(title, paths):
        sizes = ((int((sh("du", "-sk", str(p), limit=90) or "0").split()[0]) / 2**20, str(p)) for p in paths if Path(p).exists())
        rows = [f"  {gb:6.1f} GB  {path}" for gb, path in sorted(sizes, reverse=True) if gb >= 0.05][:8]
        print("\n".join([title] + (rows or ["  nothing over 0.05 GB"])))

    disk = shutil.disk_usage(Path.home())
    print(f"Disk: {disk.free / 2**30:.1f} GB free of {disk.total / 2**30:.0f} (floor {limit('disk_floor_gb'):g})")
    ignored = sh("git", "-C", HERE, "ls-files", "--others", "--ignored", "--exclude-standard", "--directory").splitlines()
    show("This checkout, ignored by git. Clear only what a run made and can make again:", [Path(HERE) / p for p in ignored])
    trees = re.findall(r"^worktree (.+)$", sh("git", "-C", HERE, "worktree", "list", "--porcelain"), re.M)
    show("Other worktrees of this repository. Remove one once it has landed:", [t for t in trees if t != HERE])
    show("The machine. Report these; only the owner clears them:", [Path(s).expanduser() for s in STORES])


def init():
    found, known = detect(), MACHINE.is_file()
    old = values() if known else {}
    notes = MACHINE.read_text(encoding="utf-8").partition("## Notes")[2].strip() if known else ""
    lines = [INTRO, "## Detected", "", "| Key | Value |", "|---|---|"] + [f"| {k} | {v} |" for k, v in found.items()]
    lines += ["", "## Limits", "", "| Key | Value | Meaning |", "|---|---|---|"]
    lines += [f"| {key} | {old.get(key, default(found))} | {meaning} |" for key, default, meaning in LIMITS]
    try:
        HOME.mkdir(parents=True, exist_ok=True)
        MACHINE.write_text("\n".join(lines + ["", "## Notes", "", notes or NOTES, ""]), encoding="utf-8")
    except OSError:
        fail(1, SEALED)
    print(f"{'Detected again in' if known else 'Registered'} {MACHINE}. Its limits are the owner's to set: ask them to check the values.")


def hook(a):
    """What the assistants' session hooks call. It never stops a session: whatever happens, it exits 0."""
    text = ""
    try:
        sent = "" if sys.stdin.isatty() else sys.stdin.read()
        event = json.loads(sent) if sent.strip().startswith("{") else {}
        sid = str(event.get("session_id") or event.get("sessionId") or SID)
        if a.event == "end":
            release(sid=sid)
        else:
            if re.fullmatch(r"[\w.-]+", sid) and os.environ.get("CLAUDE_ENV_FILE"):
                with open(os.environ["CLAUDE_ENV_FILE"], "a") as env:  # Claude Code: later commands know their session
                    env.write(f"export AGENT_MACHINE_SESSION={sid}\n")
            text = report(hint=True) if MACHINE.is_file() else UNREGISTERED
    except SystemExit:
        text = said
    except Exception as error:  # noqa: BLE001 - a broken register must not block a session
        text = f"scripts/machine.py could not read the shared machine register: {error}"
    if text and a.event == "start":
        print(json.dumps({"additionalContext": text}) if a.json else text)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="do")
    for name in ("book", "run"):
        p = sub.add_parser(name)
        p.add_argument("resource", help="simulator, heavy, or any name one session holds at a time, such as port-3000")
        p.add_argument("minutes", type=int)
        p.add_argument("--as", dest="label", default="", help="who holds it: the role and the task")
        if name == "book":
            p.add_argument("--at", default="", help="HH:MM, or a date and time")
            p.add_argument("--next", action="store_true", help="take the first free time")
            p.add_argument("--note", default="")
    sub.add_parser("release").add_argument("id", nargs="?", default="")
    for name in ("status", "reclaim", "storage", "init"):
        sub.add_parser(name)
    p = sub.add_parser("hook")
    p.add_argument("event", choices=("start", "end"))
    p.add_argument("--json", action="store_true")
    words = sys.argv[1:]
    cut = words.index("--") if "--" in words else len(words)
    try:
        a = parser.parse_args(words[:cut])
    except SystemExit as stop:  # argparse leaves with 2 on a mistyped command; here 2 means "booked"
        sys.exit(1 if stop.code else 0)
    a.command = words[cut + 1 :]
    if a.do == "book":
        code, text, _ = reserve(a.resource, a.minutes, a.at, a.next, a.label, a.note)
        fail(code, text) if code else print(text)
    elif a.do == "release":
        print(release(a.id))
    elif a.do in ("run", "hook"):
        {"run": run, "hook": hook}[a.do](a)
    else:
        {"reclaim": reclaim, "storage": storage, "init": init}.get(a.do, lambda: print(report()))()


if __name__ == "__main__":
    main()
