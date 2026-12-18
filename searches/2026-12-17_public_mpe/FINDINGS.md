# Public data search, malignant pleural effusion — 2026-12-17

Public datasets of malignant pleural effusion, screened for the LENS minimum set (tumour DNA +
matched normal DNA + tumour RNA on the same patient). Run by five confined agents; merged and checked 2026-12-18. What was run and what it cost in
corrections: [RUN.md](RUN.md). Companion tables: `records.tsv` (243 rows), `sample_sets.tsv` (52),
`accessions.tsv` (182 distinct accessions), `disagreements.tsv` (8).

Method and the prompt framework: [docs/search_method.md](../../docs/search_method.md). The agents'
own tables are unchanged under `agents/`; the merged tables rebuild from them with
`bash search/bin/merge.sh searches/2026-12-17_public_mpe`.

## The answer

**Public MPE data carrying the minimum set is one study.** Across 243 screened records and 182
distinct accessions, exactly one set reaches `lens-plus` and none reaches `lens-only`. Forty-seven
sets are `lens-minus`, and what they are missing is nearly always **matched normal DNA**.

That absence is now evidenced rather than assumed, which is the result's main value: a later search
does not need to repeat it.

## The one candidate: `PRJNA419420`

Malignant pleural mesothelioma, Western Australia (NCARD/UWA), registered 2017-11-21. **Open at
ENA and SRA, no account and no application**, 81 runs, 0.35 TB of FASTQ, Ion Torrent throughout.

**24 patients carry the full minimum set.** Computed from the run table's sample aliases, which are
labelled `MMCL_<id>_tumour`, `MMCL_<id>_normal` and `MMCL_<id>_RNA`:

| patients | tumour WXS | normal WXS | tumour RNA |
|---|---|---|---|
| **24** | ✔ | ✔ | ✔ |
| 3 | ✔ | ✔ | — |
| 3 | — | — | ✔ |

30 patients in total; 54 exome runs (27 tumour + 27 normal) and 27 RNA-Seq runs. Per-patient table:
`PRJNA419420.per_patient_matrix.tsv`.

It also carries a **functional readout**: IFN-γ ELISpot and FACS confirming a CD8+ T-cell response
to a predicted neoantigen (ROBO3), published in the follow-up paper (PMC6959430). The assay results
are in figures, not deposited as files. This is the prediction-to-effect pairing the project has been
looking for, in the right disease, openly available.

**Three qualifications, each needing a person:**

* **The specimen is short-term culture of effusion cells, not fluid directly.** The search's tier 0
  admitted cells or cell pellets isolated from pleural fluid; culture is a step beyond that. Whether
  it counts for this project is a judgement, not something the record settles.
* **Mesothelioma, not metastatic carcinoma effusion**, which is what this project's own MPE patients
  are.
* **Possible overlap with `EGAS00001005196`** (Creaney 2022, same group, shared author). Unresolved,
  and it matters only if that cohort is ever pursued.

## What the search cost in corrections

Three claims in the agents' own tables did not survive checking, all on this one study. They are
recorded because the pattern matters more than the instances.

* **`seq_archives/claude` called it `lens-minus`**, reporting that no germline sample could be found
  after browsing ~60 of 81 SRA entries. It read the sample *title* and *description* fields, which
  are generic ("tumour cels from pleural effusion") for every run including the normals. The
  tumour/normal label lives in the **alias** field. The normals are deposited.
* **`lit_meso_effusion/claude` called it `lens-plus` with 18 patients** and recorded the per-patient
  matrix as unresolvable from public metadata. Both wrong: the figure is 24, and the matrix is
  computable from the alias field in one query.
* Its run counts ("80 runs, 50 WXS + 30 RNA-Seq") are 81, 54 and 27.

The two agents reached opposite verdicts on the only candidate in the search, and **both were wrong
about the thing that decides it**. The lesson generalises: the field a label actually lives in is not the field it is expected to live in, and a
verdict resting on "I looked and did not find it" needs the query shown.

## By axis

| agent | records | passed tier 0 | sets described | outcome |
|---|---|---|---|---|
| `seq_archives/claude` | 82 | 33 | 20 | 20 `lens-minus`, 0 complete |
| `seq_archives/codex` | 53 | 15 | 15 | 13 `lens-minus`, 0 complete |
| `controlled_archives/claude` | 43 | 12 | 8 | 7 `lens-minus`, 0 complete |
| `lit_carcinoma_mpe/claude` | 28 | 16 | 5 | 5 `lens-minus`, 11 inaccessible |
| `lit_meso_effusion/claude` | 37 | 10 | 4 | the candidate above |

"Passed tier 0" counts rows whose verdict is neither `tier0-fail`, `tier0-unknown`, `unreadable` nor
`duplicate`.

**The literature route found what archive metadata search could not.** `PRJNA419420` was reached
through papers and then resolved at the archive; neither `seq_archives` agent recognised it as
complete. Worth remembering when scoping the next round.

**Carcinoma MPE data is largely not deposited.** Eleven of 28 records on that axis are
`data-inaccessible` — cohorts exist in the literature with "available on request" and no accession.
Twenty such dead ends are recorded across the run.

**The controlled archives held nothing for this disease.** 28 of 43 records failed tier 0. That was
the axis most likely to justify an access application, and it produced no candidate worth one.

## Tier 0 and tier 1 as filters

* **100 records failed tier 0** — mouse material, cell lines, bacteria exposed to fluid, organoids,
  saliva, pericardial fluid, ascites, and pleural *tissue*. For mesothelioma the tissue/fluid
  distinction did most of the work, as expected.
* **34 records are `tier0-unknown`** — opened, specimen still undetermined. **This is a work queue,
  not an assessed absence.** `seq_archives/codex` states explicitly that its 15 did not have their
  papers opened and warns against relying on the label; the merge re-graded its evidence column
  accordingly (it had marked all 53 of its rows `verified`, including these).
* **20 records are `data-inaccessible`** and are not to be re-checked: no deposit, an institutional
  SharePoint link, "on reasonable request", a conference abstract with work ongoing, or a record
  listing no files.

## Disagreements left for a person

`disagreements.tsv` lists 8 accessions two or more agents judged differently. `PRJNA419420` and
`EGAS00001005196` are resolved above. The remaining six are minor (`duplicate` against a content
verdict, or `derived` against `lens-minus`) and change nothing.

## What was not searched

* **Chinese repositories** (NGDC/GSA, OMIX) beyond one incidental record.
* **HTAN, Synapse and CELLxGENE** were named in the `controlled_archives` axis but reached shallowly.
* **SRA and BioProject sample-attribute fields** were not swept systematically; `seq_archives/codex`
  used broad exact-phrase queries and says so, and the alias-field lesson above shows what that
  misses.
* **Abbreviation variants** (`PE`, `MPE`) as sample attribute values.
* Ascites and pericardial effusion, deliberately out of scope this pass.

## Caveat that applies to every row

Patient counts come from what a record or paper states, except for `PRJNA419420`, whose matrix was
computed from the run table. Per-patient overlap is otherwise unverified — the thing Gate A exists to
check ([docs/data_assessment.md](../../docs/data_assessment.md)).
