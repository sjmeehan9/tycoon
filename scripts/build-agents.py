#!/usr/bin/env python3
"""Render agent and skill sources into the files each coding assistant reads.

Every agent is one agents-src/<name>.src.md and every skill one skills-src/<name>.src.md:
a short header and one body. The body is rendered unchanged for Claude Code, GitHub Copilot
and OpenAI Codex; only the wrapper around it differs. Format: agents-src/FORMAT.md.

    python3 scripts/build-agents.py            render everything
    python3 scripts/build-agents.py --check    fail when rendered files differ from source (CI)
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
AGENTS_SRC = REPO / "agents-src"
SKILLS_SRC = REPO / "skills-src"
RETIRED_LIST = REPO / "templates" / "retired-paths.txt"

MARKER = "GENERATED from"
# GitHub Copilot rejects an agent prompt longer than this, so no agent body may exceed it.
AGENT_BODY_LIMIT = 30_000
SKILL_DESCRIPTION_LIMIT = 1024
DEFAULT_COPILOT_TOOLS = "read, search, edit, execute, web, todo"
AGENT_KEYS = ("name", "description", "copilot-name", "argument-hint", "copilot-tools")
SKILL_KEYS = ("name", "description", "argument-hint")
NAME = re.compile(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*")
RENDERED_GLOBS = (
    ".claude/agents/*.md",
    ".github/agents/*.md",
    ".codex/agents/*.toml",
    ".claude/skills/*/SKILL.md",
    ".agents/skills/*/SKILL.md",
    ".github/skills/*/SKILL.md",
)


class SourceError(Exception):
    pass


def read_source(path: Path, allowed: tuple[str, ...], required: tuple[str, ...]):
    """Split a source file into its header fields and its body lines."""
    lines = path.read_text(encoding="utf-8").splitlines()
    if not lines or lines[0].strip() != "---":
        raise SourceError(f"{path}: the first line must be '---' (the header opens the file)")
    meta: dict[str, str] = {}
    for index, line in enumerate(lines[1:], start=2):
        if line.strip() == "---":
            body = lines[index:]
            break
        if not line.strip():
            continue
        key, separator, value = line.partition(":")
        key, value = key.strip(), value.strip()
        if not separator or not value:
            raise SourceError(f"{path}:{index}: header lines are 'key: value' on one line")
        if key not in allowed:
            raise SourceError(f"{path}:{index}: unknown header key '{key}' (allowed: {', '.join(allowed)})")
        if key in meta:
            raise SourceError(f"{path}:{index}: header key '{key}' appears twice")
        meta[key] = value
    else:
        raise SourceError(f"{path}: the header is never closed with '---'")
    missing = [key for key in required if key not in meta]
    if missing:
        raise SourceError(f"{path}: header is missing {', '.join(missing)}")
    stem = path.name.removesuffix(".src.md")
    if meta["name"] != stem or not NAME.fullmatch(stem):
        raise SourceError(f"{path}: 'name' must be lowercase-hyphenated and equal the file name ({stem})")
    return meta, body


def expand(lines: list[str], label: str, depth: int = 0) -> list[str]:
    """Replace every '%%% include shared/<file>' line with that file's content."""
    if depth > 8:
        raise SourceError(f"{label}: includes are nested too deeply (is there a cycle?)")
    out: list[str] = []
    for number, line in enumerate(lines, start=1):
        stripped = line.strip()
        if stripped.startswith("%%% include "):
            target = AGENTS_SRC / stripped.split(None, 2)[2]
            if not target.is_file():
                raise SourceError(f"{label}:{number}: include not found: {target.relative_to(REPO)}")
            out.extend(expand(target.read_text(encoding="utf-8").splitlines(), str(target.relative_to(REPO)), depth + 1))
        elif stripped.startswith("%%%"):
            raise SourceError(f"{label}:{number}: unknown directive '{stripped}' (only '%%% include' exists)")
        else:
            out.append(line)
    return out


def tidy(lines: list[str]) -> str:
    """Collapse runs of blank lines and trim blank lines at both ends."""
    out: list[str] = []
    for line in lines:
        if line.strip() or (out and out[-1].strip()):
            out.append(line.rstrip())
    while out and not out[-1].strip():
        out.pop()
    return "\n".join(out)


def quote(text: str) -> str:
    """A double-quoted string that is valid in both YAML frontmatter and TOML."""
    return json.dumps(text, ensure_ascii=False)


def markdown(frontmatter: list[str], source: Path, body: str) -> str:
    marker = f"<!-- {MARKER} {source} — edit the source, then run scripts/build-agents.py -->"
    return "\n".join(["---", *frontmatter, "---", "", marker, "", body]) + "\n"


def render_agent(path: Path) -> dict[str, str]:
    meta, raw = read_source(path, AGENT_KEYS, ("name", "description", "copilot-name", "argument-hint"))
    source = path.relative_to(REPO)
    body = tidy(expand(raw, str(source)))
    if len(body) > AGENT_BODY_LIMIT:
        raise SourceError(
            f"{source}: the rendered body is {len(body):,} characters; GitHub Copilot accepts at most "
            f"{AGENT_BODY_LIMIT:,}. Shorten the source or an include it uses."
        )
    if "'''" in body:
        raise SourceError(f"{source}: the body contains ''' and cannot be embedded in a TOML literal string")
    name, description = meta["name"], quote(meta["description"])
    tools = [tool.strip() for tool in meta.get("copilot-tools", DEFAULT_COPILOT_TOOLS).split(",") if tool.strip()]
    codex = (
        f"# {MARKER} {source} — edit the source, then run scripts/build-agents.py\n"
        f"name = {quote(name)}\ndescription = {description}\n\n"
        f"developer_instructions = '''\n{body}\n'''\n"
    )
    try:
        import tomllib

        tomllib.loads(codex)
    except ImportError:
        print(f"WARNING: tomllib unavailable — skipped TOML validation of {name}.toml", file=sys.stderr)
    except Exception as error:  # tomllib.TOMLDecodeError
        raise SourceError(f"{source}: the Codex output is not valid TOML: {error}")
    return {
        f".claude/agents/{name}.md": markdown(
            [f"name: {name}", f"description: {description}", "model: inherit"], source, body
        ),
        f".github/agents/{meta['copilot-name']}.agent.md": markdown(
            [
                f"name: {meta['copilot-name']}",
                f"description: {description}",
                f"argument-hint: {quote(meta['argument-hint'])}",
                "tools: [" + ", ".join(f"'{tool}'" for tool in tools) + "]",
            ],
            source,
            body,
        ),
        f".codex/agents/{name}.toml": codex,
    }


def render_skill(path: Path) -> dict[str, str]:
    meta, raw = read_source(path, SKILL_KEYS, ("name", "description"))
    source = path.relative_to(REPO)
    body = tidy(expand(raw, str(source)))
    if len(meta["description"]) > SKILL_DESCRIPTION_LIMIT:
        raise SourceError(f"{source}: the description exceeds {SKILL_DESCRIPTION_LIMIT} characters")
    name, description = meta["name"], quote(meta["description"])
    portable = markdown([f"name: {name}", f"description: {description}"], source, body)
    claude = [f"name: {name}", f"description: {description}"]
    if "argument-hint" in meta:
        claude.append(f"argument-hint: {quote(meta['argument-hint'])}")
    # A delivery pipeline is started by a person, never picked up by the model on its own.
    claude.append("disable-model-invocation: true")
    return {
        f".claude/skills/{name}/SKILL.md": markdown(claude, source, body),
        f".agents/skills/{name}/SKILL.md": portable,
        f".github/skills/{name}/SKILL.md": portable,
    }


def retired_paths() -> list[str]:
    """Paths the template no longer ships; a generated repository may still carry them."""
    if not RETIRED_LIST.is_file():
        return []
    entries = (line.split("#", 1)[0].strip() for line in RETIRED_LIST.read_text(encoding="utf-8").splitlines())
    return [entry for entry in entries if entry]


def exists_exactly(relative: str) -> bool:
    """True when the path exists with this exact spelling, even on a case-insensitive disk."""
    current = REPO
    for part in Path(relative.rstrip("/")).parts:
        try:
            if part not in {child.name for child in current.iterdir()}:
                return False
        except (FileNotFoundError, NotADirectoryError):
            return False
        current = current / part
    return True


def render_all(retired: list[str]) -> dict[str, str]:
    rendered: dict[str, str] = {}
    for directory, render in ((AGENTS_SRC, render_agent), (SKILLS_SRC, render_skill)):
        for path in sorted(directory.glob("*.src.md")):
            if str(path.relative_to(REPO)) in retired:
                continue
            for out_path, content in render(path).items():
                if out_path in rendered:
                    raise SourceError(f"two sources render {out_path}")
                rendered[out_path] = content
    if not rendered:
        raise SourceError("no *.src.md sources found")
    return rendered


def generated_orphans(rendered: dict[str, str]) -> list[str]:
    """Generated files that no source produces any more. Hand-written files carry no marker."""
    orphans = []
    for pattern in RENDERED_GLOBS:
        for path in sorted(REPO.glob(pattern)):
            relative = str(path.relative_to(REPO))
            if relative not in rendered and MARKER in "".join(path.read_text(encoding="utf-8").splitlines(True)[:12]):
                orphans.append(relative)
    return orphans


def main() -> int:
    check = "--check" in sys.argv[1:]
    retired = retired_paths()
    try:
        rendered = render_all(retired)
    except SourceError as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1

    stale = []
    for out_path, content in sorted(rendered.items()):
        target = REPO / out_path
        if target.is_file() and target.read_text(encoding="utf-8") == content:
            continue
        if check:
            stale.append(out_path)
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8")
            print(f"wrote {out_path}")

    present_retired = [path for path in retired if exists_exactly(path)]
    orphans = [path for path in generated_orphans(rendered) if path not in present_retired]
    if not check:
        for path in orphans:
            (REPO / path).unlink()
            try:
                (REPO / path).parent.rmdir()  # a skill folder left empty
            except OSError:
                pass
            print(f"removed {path} (generated, but no source renders it any more)")
        orphans = []

    for path in stale:
        print(f"STALE: {path} differs from its source — run scripts/build-agents.py", file=sys.stderr)
    for path in orphans:
        print(f"ORPHAN: {path} is generated but no source renders it — run scripts/build-agents.py", file=sys.stderr)
    for path in present_retired:
        print(
            f"RETIRED: {path} is no longer part of the template — run scripts/template-cleanup.sh, "
            "which deletes it or names the project file that still calls it",
            file=sys.stderr,
        )
    if stale or orphans or present_retired:
        return 1
    print(f"OK: {len(rendered)} rendered files match source" if check else f"done: {len(rendered)} rendered files are current")
    return 0


if __name__ == "__main__":
    sys.exit(main())
