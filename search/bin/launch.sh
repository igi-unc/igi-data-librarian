#!/bin/bash
# launch.sh - submits one scheduler job per topic x agent CLI listed in a search's topics.tsv, each
# confined by the host-side agentic launcher to its own prompt folder <topic>/<agent>/
# (PROMPT.md in; RESPONSE.md, records.tsv, sample_sets.tsv, RESPONSE.md.done out).
#
# Usage:  bash search/bin/launch.sh [-n] <search_dir> [topic ...]
#           -n   dry run: print each command and exit, submitting nothing
#         Default topics: every row of <search_dir>/_build/topics.tsv.
#
# Reads search/config.sh for this machine's launcher, image and scheduler settings
# (see config.sample.sh). Do not edit a search's files while its jobs run.
#
# Confinement is the launcher's job, not this script's: it always applies --cleanenv, --no-home and
# --no-mount hostfs,cwd, binds the prompt folder writable and nothing else, and binds each agent's
# own credentials with their history, sessions, skills and memories masked. Masking is its default;
# never disable it for an unattended run, and never pass masks by hand.
#
# ALWAYS dry-run a new configuration and read the generated command before the first submission.
# Flag placement is the usual fault: options must precede the positional arguments, and a misplaced
# one makes the launcher print its usage instead of running.
set -euo pipefail

dry=0
[ "${1:-}" = "-n" ] && { dry=1; shift; }
search_dir="${1:-}"
[ -n "$search_dir" ] || { sed -n '2,/^$/p' "$0" | sed 's/^# \{0,1\}//' >&2; exit 1; }
shift
search_dir=$(cd "$search_dir" && pwd)

repo=$(cd "$(dirname "$0")/../.." && pwd)
cfg="$repo/search/config.sh"
[ -f "$cfg" ] || { echo "No $cfg - copy search/config.sample.sh and fill it in." >&2; exit 1; }
# shellcheck disable=SC1090
. "$cfg"

for v in AGENTIC_LAUNCHER AGENTIC_IMAGE SLURM_PARTITION SLURM_CPUS SLURM_MEM SLURM_TIME; do
  [ -n "${!v:-}" ] || { echo "$v is not set in $cfg" >&2; exit 1; }
done
[ -x "$AGENTIC_LAUNCHER" ] || { echo "AGENTIC_LAUNCHER not executable: $AGENTIC_LAUNCHER" >&2; exit 1; }
[ -f "$AGENTIC_IMAGE" ]    || { echo "AGENTIC_IMAGE not found: $AGENTIC_IMAGE" >&2; exit 1; }

topics_file="$search_dir/_build/topics.tsv"
[ -f "$topics_file" ] || { echo "No $topics_file" >&2; exit 1; }
jobs_file="$search_dir/_build/jobs.tsv"
want=("$@")

tail -n +2 "$topics_file" | while IFS=$'\t' read -r key agents _title _body; do
  [ -n "$key" ] || continue
  if [ ${#want[@]} -gt 0 ]; then
    printf '%s\n' "${want[@]}" | grep -qxF "$key" || continue
  fi
  IFS=',' read -r -a alist <<< "$agents"
  for a in "${alist[@]}"; do
    d="$search_dir/$key/$a"
    [ -f "$d/PROMPT.md" ] || { echo "missing $d/PROMPT.md - run gen_prompts.sh first" >&2; exit 2; }

    opts=(-i "$AGENTIC_IMAGE" -e RESPONSE_FILE=RESPONSE.md -e AGENT_EFFORT=high)
    [ "$a" = claude ] && [ -n "${CLAUDE_AGENT_MODEL:-}" ] && opts+=(-e "AGENT_MODEL=$CLAUDE_AGENT_MODEL")

    if [ "$dry" = 1 ]; then
      echo "--- $key/$a"
      echo "    sbatch --partition=$SLURM_PARTITION --cpus-per-task=$SLURM_CPUS --mem=$SLURM_MEM \\"
      echo "      --time=$SLURM_TIME -J search_${key}_$a -o $d/slurm_%j.out -e $d/slurm_%j.error --wrap"
      "$AGENTIC_LAUNCHER" "${opts[@]}" -n "$a" "$d" 2>&1 | sed 's/^/    /'
      continue
    fi

    id=$(sbatch --parsable \
      --partition="$SLURM_PARTITION" --cpus-per-task="$SLURM_CPUS" --mem="$SLURM_MEM" \
      --time="$SLURM_TIME" -J "search_${key}_$a" \
      -o "$d/slurm_%j.out" -e "$d/slurm_%j.error" \
      --wrap "$AGENTIC_LAUNCHER ${opts[*]} $a $d")
    printf '%s\t%s\t%s\n' "$key" "$a" "$id" | tee -a "$jobs_file"
  done
done
