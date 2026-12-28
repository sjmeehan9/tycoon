#!/usr/bin/env python3
"""Check that the template is internally consistent.

The checks are structural: they compare files with each other and never pin a sentence, so
prose can be edited freely. Each failure says what to change.

    python3 scripts/check-template.py              checks that hold in any repository
    python3 scripts/check-template.py --template   adds the checks that only apply to project-template
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SKILL = "skills-src/build-with-agent-team.src.md"

# Files the template owns in every repository. Project-owned files are never scanned.
OWNED = (
    "agents-src/*.md",
    "agents-src/shared/*.md",
    "skills-src/*.md",
    "templates/*",
    "templates/*/*",
    "templates/*/*/*",
    "supporting-files/*.md",
    ".github/instructions/*.md",
    ".github/workflows/agents-drift-check.yml",
    ".github/workflows/template-sync.yml",
    "bootstrap.sh",
    "scripts/build-agents.py",
    "scripts/machine.py",
    "scripts/template-cleanup.sh",
    ".claude/settings.json",
    ".codex/hooks.json",
    ".github/hooks/*.json",
)
# Files that name retired things on purpose.
EXEMPT = {"templates/retired-paths.txt", "supporting-files/UPGRADING.md"}

# Vocabulary of roles, tools and pipelines the template has retired. It must not reappear.
RETIRED_TERMS = {
    r"\bSteward\b": "the Steward is merged into the coordinator",
    r"\bLead Coordinator\b": "the role is called the coordinator",
    r"ASSURANCE_CONTRACT|assurance lane": "there are no assurance lanes; every component is implemented, then reviewed",
    r"fingerprint": "evidence is identified by commit",
    r"light-phase-gate|build-with-agent-team-light": "there is one build path",
    r"validate-with-waitlist": "the waitlist path was removed",
    r"\bTest Phase X\b|\bTest agent\b|\bDebug agent\b|\bPhase Docs\b": "Review tests, Implement repairs, the coordinator closes the phase",
    r"phase-X-component-breakdown|phase-X-component-X-Y-overview|phase-X-test-report": "phase documents live in docs/phases/phase-X/",
    r"steward-ledger|docs/journal/|docs/decisions/": "the records are docs/state.md, decisions.md, deferred.md and knowledge.md",
    r"[Hh]appy[ -][Cc]oder": "Happy Coder is no longer part of the toolchain",
}

# Sections of docs/project-profile.md that agents and the skill cite by name.
PROFILE_HEADINGS = (
    "## Platform & languages",
    "## Validation tiers",
    "### Tier 1 — Targeted",
    "### Tier 2 — Component",
    "### Tier 3 — Phase",
    "### Slow tests",
    "## Test frameworks",
    "## Human validation channel",
    "## Project layout",
    "## Run instructions",
    "## Git workflow contract",
    "## External services & human-task inventory",
    "## Harness and toolchain facts",
    "## Delivery mode",
    "## Delivery posture",
    "## Standards file",
)

TOOLING = "supporting-files/TOOLING.md"
INVENTORIED = (
    "scripts/*",
    ".github/workflows/*",
    "bootstrap.sh",
    "templates/ios/fastlane/Fastfile",
    "templates/ios/mcp.json",
    "templates/ios/project.yml",
    "templates/codex/*.toml",
    ".claude/settings.json",
    ".codex/hooks.json",
    ".github/hooks/*.json",
)
LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")


def read(relative: str) -> str:
    return (REPO / relative).read_text(encoding="utf-8")


def retired_paths() -> set[str]:
    listing = REPO / "templates" / "retired-paths.txt"
    if not listing.is_file():
        return set()
    return {line.split("#", 1)[0].strip() for line in listing.read_text(encoding="utf-8").splitlines()} - {""}


def owned_files(include_readme: bool) -> list[str]:
    retired = retired_paths()
    found = {
        str(path.relative_to(REPO))
        for pattern in OWNED
        for path in REPO.glob(pattern)
        if path.is_file() and path.name != ".DS_Store"
    }
    if include_readme:
        found.add("README.md")
    return sorted(found - EXEMPT - retired)


def header(relative: str) -> dict[str, str]:
    lines = read(relative).splitlines()
    fields = {}
    for line in lines[1 : lines.index("---", 1)]:
        key, _, value = line.partition(":")
        fields[key.strip()] = value.strip()
    return fields


def check_team() -> list[str]:
    """The skill's team table and the agent sources name exactly the same agents."""
    problems = []
    skill = read(SKILL)
    table = skill.split("## The Team", 1)[1].split("\n## ", 1)[0]
    named = dict(re.findall(r"\|\s*`([a-z][a-z0-9-]*)`\s*\|\s*`(\w+)`\s*\|", table))
    sources = {
        header(str(path.relative_to(REPO)))["name"]: header(str(path.relative_to(REPO)))["copilot-name"]
        for path in sorted((REPO / "agents-src").glob("*.src.md"))
        if str(path.relative_to(REPO)) not in retired_paths()
    }
    for name in sorted(sources.keys() - named.keys()):
        problems.append(f"{SKILL}: agents-src/{name}.src.md exists but '{name}' has no row in the team table — add it or delete the source")
    for name in sorted(named.keys() - sources.keys()):
        problems.append(f"{SKILL}: the team table names '{name}' but agents-src/{name}.src.md does not exist")
    for name in sorted(named.keys() & sources.keys()):
        if named[name] != sources[name]:
            problems.append(f"{SKILL}: the team table gives '{name}' the Copilot name '{named[name]}'; its source says '{sources[name]}'")
    return problems


def check_vocabulary(files: list[str]) -> list[str]:
    problems = []
    for relative in files:
        try:
            text = read(relative)
        except UnicodeDecodeError:
            continue
        for number, line in enumerate(text.splitlines(), start=1):
            for pattern, reason in RETIRED_TERMS.items():
                match = re.search(pattern, line)
                if match:
                    problems.append(f"{relative}:{number}: retired term '{match.group(0)}' — {reason}")
    return problems


def check_links(files: list[str]) -> list[str]:
    """Relative Markdown links in the template's own documentation resolve."""
    problems = []
    documents = [f for f in files if f.endswith(".md") and (f.startswith("supporting-files/") or f in ("README.md", "agents-src/FORMAT.md"))]
    for relative in documents:
        for number, line in enumerate(read(relative).splitlines(), start=1):
            for target in LINK.findall(line):
                if re.match(r"[a-z][a-z0-9+.-]*:|#", target):
                    continue
                path = (REPO / relative).parent / target.split("#", 1)[0]
                if not path.exists():
                    problems.append(f"{relative}:{number}: link target '{target}' does not exist")
    return problems


def check_profiles() -> list[str]:
    problems = []
    for path in sorted((REPO / "templates").glob("project-profile.*.md")):
        relative = str(path.relative_to(REPO))
        lines = read(relative).splitlines()
        for heading in PROFILE_HEADINGS:
            if not any(line.startswith(heading) for line in lines):
                problems.append(f"{relative}: missing the section '{heading}' that agents cite — add it, or stop citing it")
    return problems


def check_inventory() -> list[str]:
    inventory = read(TOOLING)
    return [
        f"{TOOLING}: no row for {path.relative_to(REPO)} — add one in the same commit as the file"
        for pattern in INVENTORIED
        for path in sorted(REPO.glob(pattern))
        if path.is_file() and str(path.relative_to(REPO)) not in inventory
    ]


def check_ignore_seed() -> list[str]:
    if read("templates/templatesyncignore") != read(".templatesyncignore"):
        return [".templatesyncignore: differs from templates/templatesyncignore — copy the seed over it"]
    return []


def main() -> int:
    template = "--template" in sys.argv[1:]
    files = owned_files(include_readme=template)
    problems = check_team() + check_vocabulary(files) + check_links(files) + check_profiles()
    if template:
        problems += check_inventory() + check_ignore_seed()
    if problems:
        print(f"Template check failed ({len(problems)}):")
        for problem in problems:
            print(f"- {problem}")
        return 1
    print(f"OK: {len(files)} template files are consistent" + (" (template checks included)" if template else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
