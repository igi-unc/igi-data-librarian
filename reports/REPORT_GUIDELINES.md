# What a search report is, and what it is not

Settled with Nathan Wheeler on 2026-12-18, after reviewing the first public search report. Written
beside the code that builds reports so the next one starts here instead of being corrected into
shape. Each rule names what went wrong without it.

## The one rule the rest follow from

**A report answers the question it was commissioned for. Everything else goes in the README beside
it.** The first draft of the MPE report carried the access breakdown, the dead-end list, the
coverage gaps and a corrections section — all true, none of it the answer. It took four pages to say
what two pages say now.

Process detail, observations, caveats, counting rules and corrections belong in
`<report_dir>/README.md`. They are not deleted; they are moved, and the report links nothing because
the reader who wants them is a different reader.

## What belongs in the report

* The answer, in the first paragraph, with the numbers that support it.
* What the labels mean. A reader who does not know the vocabulary cannot read any of the rest.
* The counts: **studies**, and for usable studies, **patients** and **samples**.
* Each qualifying cohort: what it holds, and what a person must decide about it.
* How thorough the pass was — enough to judge how much to trust an absence.

## What does not belong

* Observations about what else the search saw.
* Access or availability breakdowns, unless access *is* the question asked.
* Lists of what was not pursued, what was not searched, or what could not be reached.
* Corrections made after the agents finished, and lessons about agent behaviour.
* Any paragraph that restates a table or a figure caption. If a table says it, the prose does not.

## Counts

**Count studies, never records or observations.** A record is one screening event: a study two
agents reached appears twice, a study deposited in two repositories appears once per accession. A
reader asking "how many studies are there?" does not want either number. Collapse first, count after,
and expect the result to track the search's distinct-accession count closely — if it does not,
the study-joining is wrong.

**Patients and samples only where a study could be used** (`COUNTED_LABELS` in `labels.R`).
Elsewhere, blank. Blank and zero are different claims: zero says somebody counted and found none,
blank says nobody counted, which is the truth for a study nobody will stage.

**Distinguish blank from "not stated".** Blank means not counted; *not stated* means counted for, and
the record never gave a number. Public repositories state specimen counts far less often than
sequencing manifests do, so the second case is common and should not masquerade as the first.

**A computed table outranks a stated figure.** Where a per-patient matrix exists beside the search's
tables, it decides the patient count whatever the set's own column says. In the MPE search the agent
wrote "inferred: not resolvable" and a matrix was computed by hand afterwards; the lookup now finds
it by set name or accession, so that correction never has to be made in conversation again.

## Labels

Defined once, in [`labels.R`](labels.R): the label set, the order, the verdict mapping, and which
labels carry counts. `palette.R` is keyed on them and asserts the two agree.

| label | meaning |
|---|---|
| `lens-plus` | more than the minimum set, or any measured-effect data |
| `lens-only` | the minimum set exactly: runnable today, nothing new |
| `lens-minus` | incomplete for prediction |
| `not usable` | nothing to stage: processed-only, unobtainable, cell line, animal, reference, tooling |
| `cancer unknown or not MPE` | did not pass the subject gate |

**The order is the scale and never varies** — table rows, bar order, legend keys, prose. Never
re-sort a report by count: a reader who learns the order once should not relearn it per figure. The
first draft sorted its bars by magnitude, which put the two least important categories at the top.

**A label with no studies still gets its row and its bar, at zero.** `lens-only` was absent from the
first draft's figure entirely; a zero that is never drawn reads as an oversight, when here it was the
finding.

The report's labels are deliberately coarser than the search's verdicts
(`search/schema/verdicts.md`). A reader deciding what to pursue does not need the difference between
"withdrawn" and "never deposited".

## Figures and tables

* Every figure and table carries a caption saying what it shows. `tinytable`'s own `caption`
  argument does not reach the Typst output — use the chunk options `#| fig-cap:` and `#| tbl-cap:`.
* Captions are short. "Verdicts given to the 192 studies assessed" is a caption; a paragraph of
  method is not.
* Colours come from `palette.R`, never typed inline, and any new or changed palette is checked for
  colour-blind safety in R before use. The palette inherited from the cluster report was rejected
  on exactly this test: under protanopia its `lens-plus` and `lens-minus` fell to a CIEDE2000
  distance of 7.2, so the two categories a reader most needs to separate were the two that merged.
* Look at the rendered PDF before calling it done. Rasterise it and read every page: stranded
  figures, missing captions and categories silently dropped for having no rows are all invisible in
  the source.

## Mechanics

* One command rebuilds everything: `bash reports/<dir>/render_report.sh`.
* `prepare_report_data.R` writes `data/*.tsv`; the `.qmd` only draws them. Numbers can then be
  checked without rendering, and the report holds no analysis.
* **No number is typed into the prose.** Quote it from a prepared table — `counts.tsv` exists so
  that sentences and tables cannot drift apart.
* Machine-specific paths live in `search/config.sh`, never in a report.

## Still manual, and worth fixing next

* **Samples.** `sample_sets.samples` is free text in public searches ("WES: 18 tumour + 18
  germline; RNA-seq: up to 36"), so it parses to nothing and the column reads *not stated*. Either
  the prompt should require a bare integer with the detail in `open_questions`, or the schema should
  split the count from its description.
* **Accession annotations.** Agents write `GSE342167 (GEO, processed)` where a bare accession was
  asked for; the study-joining strips the parenthetical, but the prompt should stop it at source.
* **Cohort prose is hand-written.** The qualifying cohort's paragraph is typed, not generated. With
  one cohort that is right; with ten it would not be, and the fields are all in `sample_sets.tsv`.
