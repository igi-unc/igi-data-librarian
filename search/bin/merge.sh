#!/bin/bash
# merge.sh - merges a search's per-agent tables into its combined output. Rebuilds from the agent
# folders, so it can be re-run after any correction to an agent's table.
#
# Usage:  bash search/bin/merge.sh <search_dir>
#
# Reads   <search_dir>/<topic>/<agent>/{records.tsv,sample_sets.tsv}  for every row of
#         <search_dir>/_build/topics.tsv
# Writes  <search_dir>/{records.tsv,sample_sets.tsv,accessions.tsv,disagreements.tsv}
#
# Rows are never dropped. Coverage is counted from records.tsv, and one record seen by two agents is
# two observations, not a duplicate to collapse: that two agents reached it independently is itself
# evidence. A `_source` column names the agent folder each row came from.
#
# Re-grading. An agent sometimes fills a column in a way its own definition forbids - most often by
# marking every row's evidence `verified` while also recording rows whose subject it could not
# determine. Corrections are declared per search in <search_dir>/_build/regrade.tsv rather than being
# written into the agents' files, which stay exactly as the agents produced them:
#
#   agent <tab> when_verdict <tab> column <tab> new_value
#   seq_archives/codex	tier0-unknown	specimen_evidence	unknown
#
# The new value must itself be valid for that column, so a re-grade cannot put the table out of
# schema. Which rows were changed is recorded in a `_regraded` column, not in the value.
#
# A correction that is not a column value - a count checked by hand against the source - belongs in
# the search's FINDINGS.md, which is canonical for it, and is not applied here.
set -euo pipefail

search_dir="${1:-}"
[ -n "$search_dir" ] || { sed -n '2,/^$/p' "$0" | sed 's/^# \{0,1\}//' >&2; exit 1; }
search_dir=$(cd "$search_dir" && pwd)
build="$search_dir/_build"
[ -f "$build/topics.tsv" ] || { echo "No $build/topics.tsv" >&2; exit 1; }
cd "$search_dir"

agents=()
while IFS=$'\t' read -r key agents_csv _title _body; do
  [ -n "$key" ] || continue
  IFS=',' read -r -a alist <<< "$agents_csv"
  for a in "${alist[@]}"; do
    [ -f "$key/$a/records.tsv" ] && agents+=("$key/$a")
  done
done < <(tail -n +2 "$build/topics.tsv")
[ ${#agents[@]} -gt 0 ] || { echo "No agent tables found under $search_dir" >&2; exit 1; }

regrade="$build/regrade.tsv"
[ -f "$regrade" ] || regrade=/dev/null

merge_table() {  # $1 = file name within each agent folder, $2 = output
  local name="$1" out="$2" a
  {
    head -1 "${agents[0]}/$name" | awk -F'\t' -v OFS='\t' '{print $0,"_source","_regraded"}'
    for a in "${agents[@]}"; do
      [ -f "$a/$name" ] || continue
      awk -F'\t' -v OFS='\t' -v src="$a" -v rg="$regrade" '
        BEGIN {
          while ((getline line < rg) > 0) {
            if (line ~ /^#/ || line == "") continue
            split(line, f, "\t")
            if (f[1] == src) { rg_col[f[2]] = f[3]; rg_val[f[2]] = f[4] }
          }
        }
        FNR==1 { for (i=1; i<=NF; i++) col[$i] = i; next }
        {
          v = $col["verdict"]; note = "NA"
          if (v in rg_col && (rg_col[v] in col)) {
            note = rg_col[v] ": " $col[rg_col[v]] " -> " rg_val[v]
            $col[rg_col[v]] = rg_val[v]
          }
          print $0, src, note
        }
      ' "$a/$name"
    done
  } > "$out"
}

merge_table records.tsv records.tsv.new && mv records.tsv.new records.tsv
merge_table sample_sets.tsv sample_sets.tsv.new && mv sample_sets.tsv.new sample_sets.tsv

# accessions.tsv - one row per distinct accession, so a later search answers "was this already
# checked?" in one lookup. Verdicts are joined, never resolved: where agents differ, all are listed.
awk -F'\t' -v OFS='\t' '
  FNR==1 { for (i=1;i<=NF;i++) col[$i]=i; next }
  {
    acc=$col["accession"]
    if (acc=="none" || acc=="NA" || acc ~ /^NA / || acc ~ /no accession/) next
    if (!(acc in seen)) { seen[acc]=1; order[++n]=acc; repo[acc]=$col["repository"]; url[acc]=$col["url"] }
    v=$col["verdict"]; s=$NF
    if (index(";" verds[acc] ";", ";" v ";") == 0) verds[acc] = (verds[acc]=="" ? v : verds[acc] ";" v)
    if (index(";" srcs[acc]  ";", ";" s ";") == 0) srcs[acc]  = (srcs[acc]==""  ? s : srcs[acc]  ";" s)
    cnt[acc]++
  }
  END {
    print "accession","repository","verdicts","n_observations","seen_by","url"
    for (i=1;i<=n;i++) { a=order[i]; print a, repo[a], verds[a], cnt[a], srcs[a], url[a] }
  }
' records.tsv > accessions.tsv

# disagreements.tsv - accessions given more than one verdict. These need a person, not a merge rule.
awk -F'\t' 'NR==1 || ($3 ~ /;/)' accessions.tsv > disagreements.tsv

# Study identity, resolved once here rather than recomputed by each consumer. Without this the
# approval sheet grouped by study_key and drafted one study as two rows when two agents named it
# differently.
python3 -I "$(dirname "$0")/resolve_identity.py" "$search_dir"

printf 'records.tsv      %s rows from %s agents\n' "$(( $(wc -l < records.tsv) - 1 ))" "${#agents[@]}"
printf 'sample_sets.tsv  %s rows\n' "$(( $(wc -l < sample_sets.tsv) - 1 ))"
printf 'accessions.tsv   %s distinct accessions\n' "$(( $(wc -l < accessions.tsv) - 1 ))"
printf 'disagreements    %s accessions with more than one verdict\n' "$(( $(wc -l < disagreements.tsv) - 1 ))"
