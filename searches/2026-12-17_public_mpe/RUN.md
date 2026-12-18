# Run record — public MPE search, 2026-12-17

What was run, by what, and what had to be corrected afterwards. The findings are in
[FINDINGS.md](FINDINGS.md); the method is [docs/search_method.md](../../docs/search_method.md).

## Agents

Five agent jobs, one per topic × CLI, each confined to its own prompt folder by the host-side
agentic launcher (`--cleanenv`, `--no-home`, `--no-mount hostfs,cwd`; prompt folder the only writable
bind; each CLI's credentials bound individually with history, sessions, skills and memories masked).
No project files were bound: each prompt is self-contained by design.

| topic | CLI | model | records | runtime |
|---|---|---|---|---|
| `seq_archives` | claude | Sonnet | 82 | 70 min |
| `seq_archives` | codex | its own | 53 | 48 min |
| `controlled_archives` | claude | Sonnet | 43 | 74 min |
| `lit_carcinoma_mpe` | claude | Sonnet | 28 | 75 min |
| `lit_meso_effusion` | claude | Sonnet | 37 | 65 min |

Scheduler: 2 CPU, 4 GB, 4 h wall each. All five wrote their completion marker; none failed, timed out
or exited empty. `seq_archives` was deliberately run by both CLIs on an identical prompt, to compare
them.

Reproducing the prompts:

```
bash search/bin/gen_prompts.sh searches/2026-12-17_public_mpe
bash search/bin/launch.sh -n searches/2026-12-17_public_mpe    # read this before submitting
bash search/bin/launch.sh    searches/2026-12-17_public_mpe
bash search/bin/merge.sh     searches/2026-12-17_public_mpe
python3 search/bin/validate.py searches/2026-12-17_public_mpe
```

The `{{KNOWN_HOLDINGS}}` list injected into these prompts is held outside this repository, so a
regenerated prompt matches the one that ran only on a machine configured with the same list.

## What the two CLIs did differently

Same prompt, same floor, same output spec:

| | claude | codex |
|---|---|---|
| records screened | 82 | 53 |
| repositories reached | 6 | 2 |
| evidence marking | 48 verified, 23 inferred, 11 unknown | 53 verified, 0 otherwise |
| stayed within its axis | no — 17 EGA rows belong to another topic | yes |

**Only 11 accessions appear in both.** The passes were complementary rather than redundant, so
neither alone was a complete sweep of the axis.

Codex finished in 48 minutes against claude's 70 on the same prompt and stayed tidily inside its
axis, but reached a third as many repositories, did little of the run-table work the prompt leans
on, and **marked all 53 of its rows `verified` while recording 15 as
`tier0-unknown`** — states that cannot both hold. Worth running again paired with claude rather than
alone, with its evidence column re-graded rather than trusted.

## Corrections applied

**At merge**, declared in `_build/regrade.tsv` and applied by `search/bin/merge.sh`, with the change
recorded per row in the `_regraded` column: codex's `tier0-unknown` rows re-graded from
`specimen_evidence = verified` to `unknown`. The agents' own files under `agents/` are left exactly
as produced.

**By hand, against the source**, and canonical only in [FINDINGS.md](FINDINGS.md) — not patched into
the agents' rows:

| claim | as reported | as read from ENA |
|---|---|---|
| `PRJNA419420` runs | 80 | 81 |
| library strategies | 50 WXS + 30 RNA-Seq | 54 WXS + 27 RNA-Seq |
| patients with the minimum set | 18, matrix "not resolvable" | **24**, matrix computed |
| matched normals present | "could not be confirmed" (other agent) | present, labelled in the alias field |

## Known validation failures

`python3 search/bin/validate.py searches/2026-12-17_public_mpe` reports **13 errors and 38 warnings**
against `search/schema/`. They are left in rather than coerced, because the data is honest and the
fault is in the prompt that produced it.

* **11 errors: `evidence_level` filled with `high`/`medium`/`low`** instead of
  `verified`/`inferred`/`unknown`, almost all from `controlled_archives`. Cause: the prompt's prose
  confidence rubric used the first vocabulary while the table column required the second, and nothing
  said they were different scales. **The template now says so explicitly**, so a future search should
  not repeat it.
* **2 errors: a `lens-plus` row leaves `patient_ids` and `libraries` as `NA`.** Correct at the time —
  SRA sample *titles* are generic — but the identifiers do exist in the sample *alias* field and are
  now in `PRJNA419420.per_patient_matrix.tsv`. Corrected in FINDINGS.md rather than in the agent's
  row.
* **38 warnings**: accessions carrying a parenthetical annotation where a bare accession was asked
  for, and sub-accessions (EGA datasets within a study) that have no row of their own. Both
  acceptable; both worth tightening in the prompt.

## What this run did not cover

Listed in FINDINGS.md, "What was not searched". The largest gaps are the Chinese repositories, a
systematic sweep of SRA and BioProject sample-attribute fields, and abbreviation variants as
attribute values.
