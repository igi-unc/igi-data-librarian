# Public MPE search report — process and observations

The report itself (`igi_public_mpe_report.pdf`) carries the answer and nothing else. Everything a
reader might *ask about* the answer is here: how it was counted, what else the search saw, and what
had to be corrected. Built from
[`searches/2026-12-17_public_mpe/`](../../searches/2026-12-17_public_mpe/FINDINGS.md); the full
findings and run record are there.

## Building it

```
bash reports/public_mpe_2026-12/render_report.sh
```

`prepare_report_data.R` writes the tables in `data/` from the search's merged output, then the
`.qmd` renders to PDF through Typst, all inside one container. No number in the report is typed by
hand. Change the search's tables and re-run; never edit the PDF or the prose figures.

## How things are counted

**Studies, never observations.** `records.tsv` holds one row per record *screened*: a study two
agents reached appears twice, and a study deposited in two repositories appears once per accession.
The report collapses these into studies before counting anything.

Rows are joined into studies by union-find, linking rows that share an accession (across agents) and
rows that share a `study_key` within one agent. Keys are not joined across agents, because agents
invent keys independently and may reuse a name. 243 records become **192 studies**, which tracks the
search's 182 distinct accessions closely; the excess is studies reached only through the literature,
with no accession of their own.

**Where observations disagree, the study takes its best label.** Disagreements are few and listed in
the search's `disagreements.tsv`. The one that mattered was checked by hand against the source, and
the better label was the correct one.

**Patients and samples are counted only for `lens-plus` and `lens-only`.** Everywhere else they are
blank, not zero: nobody counted them, because a study that cannot be used needs no patient count.
`not stated` means the record never gave a number — common in public repositories, where a specimen
count is far less often stated than in a sequencing manifest.

**A computed per-patient matrix outranks a stated figure.** Where a `<set>.per_patient_matrix.tsv`
sits beside the search's tables, the report counts patients from it whatever the set's
`per_patient_matrix` column says. That is deliberate: in this search the agent wrote "inferred: not
resolvable from public metadata" and a matrix was computed afterwards from the archive. Looking the
file up by set name and by accession means the correction lands automatically next time instead of
being re-argued.

## Observations the report leaves out

### Whether the data can be obtained

Of the 86 records whose specimen passed the gate: **40 open, 16 controlled, 22 unavailable**, 8 never
checked because a prior verdict ended the row. Nothing at all fell into `registered` — there was no
middle ground between an open download and a data-access committee.

Access was settled by opening each accession page, not by reading a paper's data-availability
statement. Where the two disagreed, the repository decided.

### Dead ends, recorded so they are not re-checked

22 records are `unavailable`: no deposit, no accession, a dead or withdrawn record, or "available
from the authors on request". On the carcinoma literature axis that was **11 of 28 records, nearly
four in ten** — cohorts that exist in the literature and whose data does not exist in public. They
are listed in the search's `records.tsv` with the reason each failed, which is the point of
recording them.

### What the lens-minus studies are missing

Of the incomplete sets, roughly 40 name *each* of the three types as absent. These are not
near-misses: most are single-modality studies, typically single-cell RNA of effusion cells with no
DNA at all. Matched normal DNA is the type most often missing and most often assumed, so a normal
was not counted unless it was seen in a sample listing.

### The undetermined queue

**34 records** had their repository pages opened and still did not say what the specimen was; their
papers and full sample tables were not read. They are a work queue, **not an assessed absence**, and
they are the cheapest remaining source of a second candidate. One agent states explicitly that its
15 did not meet the adjudication standard and warns against relying on the label.

### What was not searched

The Chinese repositories beyond one incidental record; a systematic sweep of SRA and BioProject
sample-attribute fields, which is where specimen type hides and which both archive agents
approximated with phrase queries; abbreviation variants (`PE`, `MPE`) as attribute values; and
ascites and pericardial effusion, which were deliberately out of scope.

## What was corrected after the agents finished

Three claims about the one qualifying cohort did not survive checking against the archive, and the
two agents that reached it were wrong in **opposite** directions. One reported its matched normals
absent after browsing 60 of 81 records; the other reported 18 patients with a per-patient breakdown
that "could not be resolved". The normals are present, the figure is 30 patients with 24 carrying
the full set, and the breakdown came out of a single query — the tumour/normal labels were in the
sample *alias* field, while every title and description read "tumour cells from pleural effusion".

The lesson generalises: **a verdict resting on "I looked and did not find it" has to show the
query.** The field a label actually lives in is not the field it is expected to live in.

Agent prose is kept in the search folder for its search log, which is the evidence behind the
absences above. It is not treated as reliable on its conclusions.
