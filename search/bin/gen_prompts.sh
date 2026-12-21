#!/bin/bash
# gen_prompts.sh - writes <search_dir>/<topic>/<agent>/PROMPT.md for every topic x agent in a
# search's topics.tsv, by substituting into a prompt template.
#
# Usage:  bash search/bin/gen_prompts.sh <search_dir> [topic ...]
#         Default topics: every row of <search_dir>/_build/topics.tsv.
#
# Inputs, under <search_dir>/_build/:
#   template      the prompt template, or a file named `template` holding its repo-relative path
#                 (default: search/prompts/public_common.md)
#   topics.tsv    key <tab> agents <tab> title <tab> body        (agents: comma-separated CLIs)
#
# Placeholders substituted in the template:
#   {{TOPIC_TITLE}}      the topic's title
#   {{TOPIC_BODY}}       the topic's axis, one line in topics.tsv
#   {{GOAL}}             <search_dir>/_build/goal.md         - what this search is for
#   {{TIER0}}            <search_dir>/_build/tier0.md        - the gate applied before all else
#   {{MINIMUM_SET}}      <search_dir>/_build/minimum_set.md  - what counts as the set being present
#   {{PARTITION}}        the starting points THIS topic owns. For an on-disk search these are real
#                        filesystem paths and must not enter this repository, so the search names a
#                        roots file by a logical name in _build/roots.pointer and the path is
#                        resolved as $SEARCH_ROOTS_DIR/<name>.tsv (search/config.sh). Columns:
#                        topic, root, entry, note. A <topic>/partition.md still works where the
#                        starting points are not sensitive.
#   {{KNOWN_HOLDINGS}}   lines from KNOWN_HOLDINGS_FILE (search/config.sh), each as a bullet, so the
#                        list of what the group already holds stays OUT of this repository. With no
#                        such file the placeholder becomes a sentence saying nothing is pre-excluded.
#
# The template is the reusable framework - tiers, verdicts, the floor, the two tables. The three
# per-search files above carry everything specific to one question, so a new search is written by
# replacing them and topics.tsv, not by editing the framework.
#
# Safe to re-run: it writes PROMPT.md only, and refuses a folder that already holds a RESPONSE.md,
# so a re-generation cannot overwrite the prompt an existing answer was produced from.
set -euo pipefail

search_dir="${1:-}"
[ -n "$search_dir" ] || { sed -n '2,/^$/p' "$0" | sed 's/^# \{0,1\}//' >&2; exit 1; }
shift
search_dir=$(cd "$search_dir" && pwd)
repo=$(cd "$(dirname "$0")/../.." && pwd)
build="$search_dir/_build"

template="$repo/search/prompts/public_common.md"
if [ -f "$build/template" ]; then
  t=$(tr -d '[:space:]' < "$build/template")
  [ -n "$t" ] && template="$repo/$t"
fi
[ -f "$template" ] || { echo "Template not found: $template" >&2; exit 1; }
[ -f "$build/topics.tsv" ] || { echo "No $build/topics.tsv" >&2; exit 1; }

# Known holdings, from the untracked site config.
known="None recorded: nothing is excluded in advance, so judge every record on its own evidence."
cfg="$repo/search/config.sh"
# shellcheck disable=SC1090
[ -f "$cfg" ] && . "$cfg"
if [ -n "${KNOWN_HOLDINGS_FILE:-}" ]; then
  if [ -f "$KNOWN_HOLDINGS_FILE" ]; then
    known=$(grep -vE '^\s*(#|$)' "$KNOWN_HOLDINGS_FILE" | sed 's/^/* /')
    [ -n "$known" ] || known="None recorded."
  else
    echo "Warning: KNOWN_HOLDINGS_FILE is set but not found: $KNOWN_HOLDINGS_FILE" >&2
  fi
fi

# Per-search prose parts. A placeholder with no file becomes a visible marker rather than silently
# emptying: a prompt missing its tier 0 definition must fail loudly, not run without a gate.
part() {
  if [ -f "$build/$1" ]; then cat "$build/$1"
  else echo "MISSING: $build/$1 was not provided" >&2; echo "**MISSING SECTION: $1**"; fi
}
# Resolve the roots file, if this search names one. The repository holds a logical name only.
roots_file=""
if [ -f "$build/roots.pointer" ]; then
  roots_name=$(tr -d '[:space:]' < "$build/roots.pointer")
  if [ -z "${SEARCH_ROOTS_DIR:-}" ]; then
    echo "This search names a roots file ('$roots_name') but SEARCH_ROOTS_DIR is unset in search/config.sh." >&2
    exit 2
  fi
  roots_file="$SEARCH_ROOTS_DIR/$roots_name.tsv"
  [ -f "$roots_file" ] || { echo "Roots file not found: $roots_file" >&2; exit 2; }
fi

GOAL=$(part goal.md)
TIER0=$(part tier0.md)
MINIMUM_SET=$(part minimum_set.md)

want=("$@")
tail -n +2 "$build/topics.tsv" | while IFS=$'\t' read -r key agents title body; do
  [ -n "$key" ] || continue
  if [ ${#want[@]} -gt 0 ]; then
    printf '%s\n' "${want[@]}" | grep -qxF "$key" || continue
  fi
  IFS=',' read -r -a alist <<< "$agents"
  for a in "${alist[@]}"; do
    d="$search_dir/$key/$a"
    if [ -f "$d/RESPONSE.md" ]; then echo "skip $key/$a: RESPONSE.md present" >&2; continue; fi
    mkdir -p "$d"
    # Per-topic starting points. A roots file outside the repository takes precedence; a
    # partition.md beside the topic is the fallback for searches whose roots are not sensitive.
    if [ -n "${roots_file:-}" ] && [ -f "$roots_file" ]; then
      PARTITION=$(awk -F'\t' -v t="$key" 'NR>1 && $1==t {printf "* %s/%s%s\n", $2, $3, ($4==""?"":"  - "$4)}' "$roots_file")
      [ -n "$PARTITION" ] || PARTITION="(the roots file names no starting point for this topic)"
    elif [ -f "$search_dir/$key/partition.md" ]; then
      PARTITION=$(cat "$search_dir/$key/partition.md")
    else
      PARTITION="(no roots file and no partition file: this search is not partitioned by folder)"
    fi

    TOPIC_TITLE="$title" TOPIC_BODY="$body" KNOWN_HOLDINGS="$known" \
    GOAL="$GOAL" TIER0="$TIER0" MINIMUM_SET="$MINIMUM_SET" PARTITION="$PARTITION" \
      awk '
        function put(ph, var,   i) {
          i = index($0, ph)
          if (i == 0) return 0
          $0 = substr($0, 1, i-1) ENVIRON[var] substr($0, i + length(ph))
          return 1
        }
        {
          put("{{GOAL}}", "GOAL"); put("{{TIER0}}", "TIER0"); put("{{MINIMUM_SET}}", "MINIMUM_SET")
          put("{{KNOWN_HOLDINGS}}", "KNOWN_HOLDINGS"); put("{{PARTITION}}", "PARTITION")
          put("{{TOPIC_TITLE}}", "TOPIC_TITLE"); put("{{TOPIC_BODY}}", "TOPIC_BODY")
          print
        }' \
      "$template" > "$d/PROMPT.md"
    echo "wrote $d/PROMPT.md"
  done
done
