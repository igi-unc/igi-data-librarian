# NUT carcinoma — pipeline test, 2026-12-21

**This search was run to test the pipeline, not to answer a question about NUT carcinoma.** A rare
disease was chosen so the result would be small and checkable. The findings below are real and
recorded honestly, but they were the by-product; what the run was for is the nine defects it found
in the tooling, listed at the end.

The search is kept as the record of that test and is not maintained. Companion tables:
`records.tsv` (80 rows), `sample_sets.tsv` (10), `accessions.tsv` (69), `probe_results.tsv` (1).

## What was found

Two agents — one on the sequence and processed-data archives, one on the published literature —
screened **80 records across 69 distinct accessions**, resolving to **58 studies**.

| verdict | records |
|---|---|
| `tier0-fail` | 33 |
| `data-inaccessible` | 24 |
| `lens-only` | 7 |
| `lens-minus` | 5 |
| other (`not-patient-data`, `unreadable`, `tier0-unknown`, `duplicate`, `derived`) | 11 |

Two-thirds failed the disease gate or had no obtainable data. For a rare carcinoma that is the
expected shape: most hits are adjacent diseases, cell lines, or case reports with nothing deposited.
Of the tier 0 failures, 16 were cell-line-only material, 7 sarcoma, 6 another carcinoma, 2 mouse.

### The five studies worth a row

| study | verdict | patients | obtainable |
|---|---|---|---|
| `EGAS00001001934` (Lee 2017) | `lens-only` | 2 | **resolve-only** — controlled at EGA |
| `PRJNA339503` (Stirnweiss 2017) | `lens-only` | 1 | yes, via ENA/SRA |
| `GSE241474` (Durall 2023) | `lens-minus` | 1 | yes, via GEO |
| `SAMD01928453` (Liang 2026) | `lens-minus` | 3 | yes, via ENA |
| `PMC11520346` (Kroening 2024) | `lens-minus` | 54 | **no source** — no deposit at all |

The 54-patient row is the largest cohort found and has no data behind it: a commercial sequencing
panel reported in a paper, with nothing deposited anywhere.

### Both axes found the same study independently

Lee 2017 was reached by the archive agent through its EGA accession and by the literature agent
through the paper's data-availability statement. Two routes, one study — which is the cross-check
that running more than one axis is for.

### The probe

`PRJNA339503` was approved and probed: **4 runs, 11.8 GB, fetched in 8m51s at 21.3 MB/s**, every
file verified, and all 11.8 GB deleted afterwards with nothing left behind.

Its verdict was `pipeline-ready`, but with a caveat the table records rather than hides: the AWS
route delivers `.sra`, so the reads could **not** be read and `observed_layout` is `NA`. The verdict
rests on the record's claim of paired Illumina, not on anything observed. Reading the reads would
need the ENA route, roughly 2.7 hours for this study.

Checksums are `computed-only`: the mirror publishes none, so a hash was computed and is **not**
reported as a verified match.

## What the test was actually for

Nine defects, all in the tooling, none in the data. Four would have produced silently wrong results
rather than errors.

| # | defect | how it would have shown |
|---|---|---|
| 1 | The schema marker for tool-added columns was `derived`, which is **also a verdict**, so `derived_from` was misread as tool-added | the whole header check wrong |
| 2 | The validator accepted only a bare table or a fully annotated one | step 6 failed purely for running before step 7 |
| 3 | Enumerated columns rejected `NA`, which the prompts **tell agents to write** | nine errors from a self-contradiction |
| 4 | Study identity was resolved only inside the R report | **the approval sheet drafted one study as two rows**; a person would have fetched the same data twice |
| 5 | A study was named by its smallest accession | a PubMed article id used as the study id instead of the data accession |
| 6 | No way to express a patient whose samples share no common name | the probe would have **picked an unrelated cell line and called it the patient** |
| 7 | A killed probe did not run its cleanup | 144 MB left behind, breaking a probe's one promise |
| 8 | Cleanup deleted a directory `curl` was still writing into | 66 MB left behind **and reported as removed** |
| 9 | The MPE search's study count was wrong | 192 corrected to 183, against 182 distinct accessions |

Defect 6 is the one worth remembering. `PRJNA339503` is 14 samples, 13 of them cell lines; its one
patient has tumour exome, matched normal exome and tumour RNA under three names sharing no token,
because the grouping lives in the paper and not in the archive. `approved.tsv` gained a `samples`
column so a person can name them.

Defects 7 and 8 were both found by a probe being killed at a tool timeout — an accident that turned
out to be the only test of the interrupt path there has been.

## What this run did not test

* **A whole-study fetch.** `fetch.py` has still never completed a real transfer; the only approved
  study large enough refuses on its capability gate.
* **The resolve-only path end to end.** `EGAS00001001934` was annotated `resolve-only` but never
  probed, so EGA's describe-and-refuse behaviour is still only unit-tested.
* **Reading the reads.** Every probe so far has either used a tiny fixture or taken the `.sra` route.
* **The cluster search definition**, which is committed and generates prompts but has never run.
