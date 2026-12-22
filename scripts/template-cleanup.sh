#!/usr/bin/env bash
# Remove files the template has retired from a repository generated from project-template, and
# bring its .templatesyncignore up to date.
#
# Why: actions-template-sync adds and updates files but never deletes one, and never updates
# .templatesyncignore itself. The template-sync workflow runs this script with --in-place before
# it commits, so each sync pull request also deletes what the template has dropped. Run it by hand
# when `python3 scripts/build-agents.py --check` reports RETIRED paths.
#
# A retired file that the project's own code still calls is kept, and its callers are listed.
# Move it to a name of the project's own, update the callers, and run this again.
#
# Usage:
#   scripts/template-cleanup.sh                      dry run on the current repository
#   scripts/template-cleanup.sh --target ../my-app   dry run on another checkout
#   scripts/template-cleanup.sh --in-place           make the changes in the worktree; no branch, no commit
#   scripts/template-cleanup.sh --apply              make the changes and commit them on a new branch
#   scripts/template-cleanup.sh --apply --pr         ...then push the branch and open the PR (needs gh)
#   scripts/template-cleanup.sh --apply --branch chore/template-cleanup-2
#
# Lists come from templates/retired-paths.txt and templates/templatesyncignore in the repository
# this script lives in (project-template itself, or a generated repository that already received
# them by sync). Requires bash and git; gh only for --pr. Also adds .evidence/ to .gitignore.
set -euo pipefail

usage() { sed -n '2,24p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; }

SELF_REPO=$(git -C "$(dirname "${BASH_SOURCE[0]}")" rev-parse --show-toplevel)
TARGET="" APPLY=false IN_PLACE=false PR=false BRANCH="chore/template-cleanup"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --target)   TARGET="$2"; shift 2 ;;
    --in-place) IN_PLACE=true; shift ;;
    --apply)    APPLY=true; shift ;;
    --pr)       PR=true; shift ;;
    --branch)   BRANCH="$2"; shift 2 ;;
    -h|--help)  usage; exit 0 ;;
    *) echo "unknown flag: $1" >&2; usage >&2; exit 1 ;;
  esac
done
if $PR && ! $APPLY; then echo "--pr requires --apply" >&2; exit 1; fi
if $IN_PLACE && $APPLY; then echo "use --in-place or --apply, not both" >&2; exit 1; fi

TARGET=$(git -C "${TARGET:-$SELF_REPO}" rev-parse --show-toplevel)
RETIRED_LIST="$SELF_REPO/templates/retired-paths.txt"
IGNORE_SEED="$SELF_REPO/templates/templatesyncignore"
for f in "$RETIRED_LIST" "$IGNORE_SEED"; do
  [[ -f "$f" ]] || { echo "missing $f (run from project-template, or a repository that has received it by sync)" >&2; exit 1; }
done

# One entry per line: comments and surrounding whitespace stripped, blank lines dropped.
entries() { tr -d '\r' < "$1" | sed 's/#.*//;s/^[[:space:]]*//;s/[[:space:]]*$//' | awk NF; }
# Print each line of $2 prefixed with $1.
list() { printf '%s' "$2" | while IFS= read -r x; do echo "  $1 $x"; done; }

cd "$TARGET"
echo "Target repository: $TARGET"
echo "Lists from:        $SELF_REPO/templates/"

# Where a mention of a retired path is not a call: the template's own files, documents and prose.
not_callers=(':(exclude)docs' ':(exclude)*.md' ':(exclude).templatesyncignore' ':(exclude).gitignore'
  ':(exclude)agents-src' ':(exclude)skills-src' ':(exclude)templates' ':(exclude)supporting-files'
  ':(exclude).claude' ':(exclude).agents' ':(exclude).codex' ':(exclude).github/agents'
  ':(exclude).github/skills' ':(exclude).github/instructions' ':(exclude)bootstrap.sh'
  ':(exclude).github/workflows/agents-drift-check.yml' ':(exclude).github/workflows/template-sync.yml'
  ':(exclude)scripts/build-agents.py' ':(exclude)scripts/check-template.py' ':(exclude)scripts/template-cleanup.sh')
while IFS= read -r p; do not_callers+=(":(exclude)${p%/}"); done < <(entries "$RETIRED_LIST")
# file:line of every line of project code, comments aside, that still names a retired path.
callers() {
  git grep -n -I -F -e "${1%/}" -- . "${not_callers[@]}" 2>/dev/null \
    | awk '{ text = $0; sub(/^[^:]*:[0-9]+:[[:space:]]*/, "", text)
             if (text !~ /^(#|\/\/|\/\*|\*|--|<!--)/) { split($0, part, ":"); print part[1] ":" part[2] } }' || true
}

deletions="" kept=""
while IFS= read -r p; do
  case "$p" in "/"|"."|".."|/*|*..*) echo "refusing unsafe path in retired-paths.txt: $p" >&2; exit 1 ;; esac
  [[ -e "$p" ]] || continue
  used_by=$(callers "$p" | awk -F: '{ lines[$1] = lines[$1] (lines[$1] ? "," : "") $2 } END { for (f in lines) print f ":" lines[f] }' | sort | tr '\n' ' ')
  if [[ -n "$used_by" ]]; then kept+="$p — still called by ${used_by% }"$'\n'; else deletions+="$p"$'\n'; fi
done < <(entries "$RETIRED_LIST")

existing=""
[[ -f .templatesyncignore ]] && existing=$(entries .templatesyncignore)
ignore_adds="" ignore_drops=""
while IFS= read -r l; do
  grep -qxF -- "$l" <<<"$existing" || ignore_adds+="$l"$'\n'
done < <(entries "$IGNORE_SEED")
# An ignored path is restored by every sync, so a retired path left in the list could never go.
while IFS= read -r l; do
  grep -qxF -- "$l" <<<"$existing" && ignore_drops+="$l"$'\n'
done < <(entries "$RETIRED_LIST")

gitignore_add=true
[[ -f .gitignore ]] && grep -qxE -- '\.evidence/?' .gitignore && gitignore_add=false

echo
echo "Planned changes:"
if [[ -n "$deletions" ]]; then list "delete   " "$deletions"; else echo "  delete    (nothing to delete)"; fi
if [[ -n "$kept" ]]; then list "keep     " "$kept"; fi
if [[ -n "$ignore_adds" ]]; then list "ignore  +" "$ignore_adds"; fi
if [[ -n "$ignore_drops" ]]; then list "ignore  -" "$ignore_drops"; fi
if [[ -z "$ignore_adds$ignore_drops" ]]; then echo "  ignore    (.templatesyncignore already complete)"; fi
if $gitignore_add; then echo "  gitignore +.evidence/"; else echo "  gitignore (.evidence/ already ignored)"; fi

if [[ -n "$kept" ]]; then
  echo
  echo "Kept, because the project still calls them. Move each one to a name of the project's own,"
  echo "update the callers named above, and run this again. Until then the drift check reports it."
fi
memory_notes=$(find .claude/agent-memory -type f -name '*.md' 2>/dev/null | sort || true)
if [[ -n "$memory_notes" ]]; then
  echo
  echo "Not changed, for you to review: agents no longer load per-agent memory. Move anything still"
  echo "true from these files into docs/knowledge.md, then delete them:"
  list "  " "$memory_notes"$'\n'
fi

if ! $APPLY && ! $IN_PLACE; then
  echo
  echo "Dry run. Re-run with --in-place to change the worktree, or --apply to commit on branch '$BRANCH'."
  exit 0
fi
if [[ -z "$deletions$ignore_adds$ignore_drops" ]] && ! $gitignore_add; then
  echo
  echo "Nothing to do."
  exit 0
fi

if $APPLY; then
  [[ -z "$(git status --porcelain)" ]] || { echo "worktree is not clean; commit or stash first" >&2; exit 1; }
  if git show-ref --verify --quiet "refs/heads/$BRANCH"; then
    echo "branch '$BRANCH' already exists; pass --branch <name>" >&2; exit 1
  fi
  git switch -q -c "$BRANCH"
fi

printf '%s' "$deletions" | while IFS= read -r p; do
  git rm -r -q --cached --ignore-unmatch -- "$p"
  rm -rf -- "$p"
done

append_block() { # append_block <file> <comment> <lines>
  { [[ -f "$1" && -n "$(tail -c1 "$1")" ]] && echo; echo "# $2"; printf '%s' "$3"; } >> "$1"
}
if [[ -n "$ignore_drops" ]]; then
  while IFS= read -r line || [[ -n "$line" ]]; do
    entry=$(printf '%s' "$line" | tr -d '\r' | sed 's/#.*//;s/^[[:space:]]*//;s/[[:space:]]*$//')
    if [[ -n "$entry" ]] && grep -qxF -- "$entry" <<<"$ignore_drops"; then continue; fi
    printf '%s\n' "$line"
  done < .templatesyncignore > .templatesyncignore.new
  mv .templatesyncignore.new .templatesyncignore
fi
if [[ -n "$ignore_adds" ]]; then
  append_block .templatesyncignore "Added by scripts/template-cleanup.sh $(date +%F): project-owned files the sync must never touch" "$ignore_adds"
fi
if $gitignore_add; then
  append_block .gitignore "Raw validation evidence stays out of the repository" ".evidence/"$'\n'
fi

if $IN_PLACE; then
  echo
  echo "Changed the worktree. Nothing is committed."
  exit 0
fi

git add -- .templatesyncignore .gitignore
git commit -q -m "chore(template): remove retired template files and refresh .templatesyncignore" \
  -m "Template sync never propagates deletions and cannot update .templatesyncignore. This commit removes the paths listed in project-template's templates/retired-paths.txt and brings the ignore list up to the template's current seed."
echo
echo "Committed on '$BRANCH':"
git --no-pager show --stat --format='  %h %s' HEAD

if $PR; then
  command -v gh >/dev/null 2>&1 || { echo "gh is not installed; push '$BRANCH' and open the PR by hand" >&2; exit 1; }
  git push -q -u origin "$BRANCH"
  gh pr create --title "chore(template): remove retired template files and refresh .templatesyncignore" \
    --body "Cleanup from project-template: deletes the files the template has retired, which template sync can never remove, and brings .templatesyncignore (which sync cannot update) to the current seed."
fi
