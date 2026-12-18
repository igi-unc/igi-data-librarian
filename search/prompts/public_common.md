# Public data search: {{TOPIC_TITLE}}

You are one of several independent agents, each searching one axis of the same question. Work alone: you have
web search and web fetch tools and a writable folder (this one). There is no other project material available
to you, by design. Your findings will be checked by someone else before anything is acted on, so
**traceability matters more than polish**, and a well-evidenced "this does not exist" is a real result.

{{GOAL}}

{{TIER0}}

## Tier 1: can the data files actually be obtained?

Once tier 0 passes, the next thing that decides whether a study is worth anything is **whether the data files
are reachable**. Record one of these in `data_access`, from opening the accession page itself:

| value | meaning |
|---|---|
| `open` | files are downloadable now, no account and no application — raw reads or processed files are actually deposited and listed |
| `registered` | a free account, site login, institutional sign-in or journal paywall stands between you and the files, but the route is defined and needs no committee |
| `controlled` | an access application: dbGaP, EGA, JGA, a data-access committee, a consortium agreement. Name the body and the contact or application route if the page states one |
| `unavailable` | the data cannot be obtained: "available from the authors on request" with no deposit, no accession given at all, an accession that does not resolve, a withdrawn or superseded record, an embargo with no stated end date, or a record that exists but lists no data files |

**`open` is strongly preferred. `registered` and `controlled` are acceptable but lower priority** — they are
pursued, just later. **`unavailable` is not pursued at all**, and gets verdict `data-inaccessible`: one row,
with the reason and the URL that showed it, and no further work. Recording these is deliberate and useful —
it is what stops the next search from spending its budget re-checking the same dead ends, so be specific about
*which* thing was missing rather than writing "no data".

Check access by **opening the accession page and reading what is deposited**. A data-availability statement in
a paper is a claim, not a check: where the two disagree, the repository record decides and you record the
disagreement. Do not download any data file; metadata only.

{{MINIMUM_SET}}

## Verdicts: every record you screen gets exactly one

| verdict | meaning |
|---|---|
| `tier0-fail` | the specimen does not meet the tier 0 requirement above |
| `tier0-unknown` | opened, and the specimen still could not be determined |
| `unreadable` | the record or page could not be opened at all; name what blocked it |
| `duplicate` | the same study already has a row from you; name the row it duplicates |
| `data-inaccessible` | tier 0 passed, but `data_access` is `unavailable` |
| `not-patient-data` | cell lines only, animal, simulated, reference or tooling material |
| `derived` | processed or analysis outputs only — no raw reads and no primary data to obtain |
| `lens-plus` | **more than** the minimum set on the same patient |
| `lens-only` | the minimum set and nothing more |
| `lens-minus` | **less than** the minimum set, or types that cannot be tied to a shared patient |

**Apply them in that order and stop at the first that fits.** `lens-plus`, `lens-only` and `lens-minus` are
mutually exclusive once reached.

Two things to keep straight, because an earlier pass of this work got both wrong:

* **`lens-plus` means more than the minimum set, not "three or more data types".** The minimum set is itself
  three types. A study with tumour exome, normal exome and tumour RNA and nothing else is `lens-only`.
* **`lens-only` and `lens-minus` are opposites, not degrees.** `lens-only` is a complete, usable set that is
  merely not novel. `lens-minus` is incomplete. `lens-minus` is low priority in this search, but still gets a
  full row — several such studies may together cover a question one of them cannot.

A cell line is `not-patient-data` **unless** qualifying patient specimens were themselves sequenced in the
same study, in which case judge it on those patients and say `cell-line` in the reason.

## How to search, and the floor your pass must meet

Work your topic's axis (below) systematically rather than following whatever looks interesting.

1. **Screen at least 25 candidate records or sources** by title and whatever metadata the listing shows. More
   is fine; 25 is the floor, unless your axis genuinely holds fewer, in which case say so and show the
   searches that establish it.
2. **Open and read at least 15 distinct pages** — accession records, sample attribute tables, run tables, or
   paper methods and data-availability sections. A claim counts only against a page you opened and read in
   this session. Never against a search-result snippet, and never against your own memory.
3. Apply tier 0 to every one of those 25 before spending anything further on it.
4. For every study that passes tier 0, open its accession page and settle tier 1.
5. Follow citations at most **one hop**, and only where the hop is clearly on your axis.
6. Reviews, editorials and meta-analyses may be used to find primary studies but are never themselves the
   evidence for a number or a specimen type.
7. Never invent a citation, accession, identifier, number or claim. Where sources disagree, give both and say
   so. Where you could not verify something, say so.
8. Expect 2–3 hours. Do not stop before the floor in points 1 and 2 is met. **Do not download data files.**

**Do not spend any budget on cancers or specimens outside tier 0.** Other diseases are deliberately out of
scope for this pass, however interesting the dataset. If you meet an obviously valuable out-of-scope dataset,
you may name it in one line at the very end of `RESPONSE.md` under "Seen and set aside" — one line, no
further reading.

## Already known to this project

These are known. Do not spend screening budget rediscovering them, but **do give each a row if your
axis reaches it**, marked `already_known` = `yes`, because their standing under the criteria above
may never have been assessed. Flag anything genuinely new you learn about one.

{{KNOWN_HOLDINGS}}

## Your axis

{{TOPIC_BODY}}

## What to write, in this folder

### 1. `records.tsv`

Tab-separated with a header row, one row per record or source you screened — including every `tier0-fail`,
because this table is how coverage is counted and how the next search knows what not to re-check.

Columns, in this order:

`repository, accession, url, date_read, study_key, verdict, reason, specimen_evidence, data_access,
already_known, blocked_by`

* `repository` — GEO, SRA, BioProject, ArrayExpress, dbGaP, EGA, JGA, HTAN, Synapse, CELLxGENE, Zenodo, PRIDE,
  journal, or whatever it was.
* `accession` — the identifier, or `none` where there is not one.
* `study_key` — a short key for the study, e.g. `Smith2021`, so rows about one study across repositories tie
  together.
* `reason` — one line, stating the evidence. For `tier0-fail`, the sentence or field value that failed it.
* `specimen_evidence` — `verified` (read from a sample record, metadata table or methods section) or
  `inferred` (reasoned from a name) or `unknown`. `inferred` is permitted but never reported as a specimen type
  without the marking.
* `data_access` — `open`, `registered`, `controlled`, `unavailable`, or `not-checked` where tier 0 already
  ended the row.
* `already_known` — `yes` or `no`.
* Use `NA` for anything genuinely unknown; never leave a cell empty.

### 2. `sample_sets.tsv`

Tab-separated with a header row, one row per patient group worth describing — written for `lens-plus`,
`lens-only`, `lens-minus` and `derived` rows only. Where one study holds groups that differ (qualifying and
non-qualifying specimens, or treated and untreated arms), give **one row per group**, linked by `parent_set`.

Columns, in this order:

`set, verdict, parent_set, study_key, source_accessions, urls, cancer_type, cancer_type_evidence,
specimen_type, specimen_evidence, patients, patient_ids, samples, libraries, timepoints, data_types,
types_per_patient, per_patient_matrix, platforms, lens_minimum_set, files_in_record, data_access,
access_route, has_mass_spec, has_functional_assay, has_single_cell, has_vdj, has_long_read, raw_or_processed,
derived_from, missing_for_minimum_set, evidence_level, consent_licence_stated, size_stated, staging_priority,
already_known, open_questions`

What some of them mean here:

* `patients`, `samples` and `libraries` are **three different counts** and are never collapsed into one. One
  patient can give several specimens and one specimen several libraries. Exclude controls, pooled references
  and non-person entries from `patients`, and say in `open_questions` how many you excluded.
* `data_types` — the types present, each as role + assay + platform where known, e.g.
  `tumour DNA / WES / Illumina`.
* `types_per_patient` — how many distinct types the same patient carries; give the range or per-group figure
  where patients differ.
* `per_patient_matrix` — **required for `lens-plus` rows**: write the patient × data-type table as a small
  tab-separated file beside this one, named `<set>.per_patient_matrix.tsv`, and put its filename in this
  column. Where sample-level metadata does not allow it, put `inferred: <reason>`.
* `lens_minimum_set` — `yes`, `no` or `partial`, judged per patient as described above.
* `files_in_record` — agreement between what the paper claims and what the repository actually lists: `all`,
  or name what is claimed and not deposited. **The record decides, not the paper.**
* `access_route` — for `registered` and `controlled`: the body, committee or contact route the page states.
* `missing_for_minimum_set` — for `lens-minus`: exactly which of the three types is absent. This is the reason,
  stated as data.
* `consent_licence_stated` — what the record or paper **states** about consent, licence or data-use terms.
  `not stated` is a valid and common value. Do not judge the terms; just record them.
* `staging_priority` — a band with its basis: `P1` lens-plus and open · `P2` lens-plus gated, or lens-only and
  open · `P3` lens-only and gated · `P4` lens-minus. Within a band, data beyond the minimum set (mass
  spectrometry, functional assay, single-cell, V(D)J, long read) raises it; say which in the basis.
* `evidence_level` — `verified`, `inferred` or `unknown` for the row as a whole. **Not** `high`,
  `medium` or `low`: those three words belong to the confidence rubric below, which is a different
  scale for a different purpose. Every enumerated column in these tables takes only the values its
  own list gives; a qualifier may follow in brackets, but the first word must come from the list.

### 3. `RESPONSE.md`

* **Summary** — 5 to 10 bullets, the findings that matter, each with its confidence.
* **What passed tier 0** — every study that did, with its verdict and one sentence on what it holds.
* **What failed tier 0, in groups** — the shapes of the misses (wrong specimen, wrong disease, wrong species,
  derived material), with counts. Do not list 25 rows in prose; the table has them.
* **Not pursued, and why** — the `data-inaccessible` and `tier0-unknown` rows, so a later search can skip them.
* **Gaps** — what you searched for on your axis and did not find, stated precisely enough to be trusted as an
  absence.
* **Search log** — every search you ran: where, the query, how many hits, how many screened, how many opened.
* **Seen and set aside** — at most five one-line notes on out-of-scope datasets, no further reading.

Confidence, for every conclusion **in this prose file**: **high** = read in a repository record or a methods
section you opened, with sample-level evidence · **medium** = read in a full text but resting on a claim rather
than a sample listing · **low** = abstract or snippet only, or an absence you could not test thoroughly. Say in
one clause why.

**This rubric is for the prose only.** The tables never take `high`, `medium` or `low`; their evidence columns
take `verified`, `inferred` or `unknown`, as specified above.

Finish by writing an empty file named `RESPONSE.md.done` so the commissioning session knows you completed
rather than stopped.
