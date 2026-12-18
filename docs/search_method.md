# How a data search is run

The method behind every search in `searches/`, for public repositories and for data already held on
local storage. It exists because the first attempt at each produced a result that looked like
coverage and was not: of 167 listed folders, 23 had actually been examined and the rest were matched
by name against a six-month-old catalogue.

Tooling and the step-by-step: [search/README.md](../search/README.md). The verdict vocabulary:
[search/schema/verdicts.md](../search/schema/verdicts.md). What has gone wrong and what changed:
[lessons_learned.md](lessons_learned.md).

## The shape

A search has two gates applied in order, a verdict for every record, and two tables that reconcile
against each other.

### Scope is enumerated, never described

Every root, archive or repository in scope is listed explicitly before the search starts. A subject
outside the list is out of scope; a subject inside it is either assessed or carries a recorded reason
why not. "The shared data tree" is not a scope: the two richest holdings on local storage were
outside the one named first, and were found by accident.

### Tier 0 — the subject gate

Disease, specimen and species, decided **before any other work**. A record that fails gets one row
with the sentence that failed it, and nothing further is read: no full text, no access check, no
counts. This is what keeps a search's budget on the question it was commissioned for.

Tier 0 is decided from a sample record, a metadata or characteristics table, or the methods section —
**never from the title, the disease name, a folder name, or an expectation of how that disease is
usually sampled.** The sentence or field value read is quoted in the row.

A subject that was opened and still cannot be determined is `tier0-unknown`. That is a work queue,
explicitly not an assessed absence, and it must never be presented as one.

### Tier 1 — can the data be obtained?

`open` (downloadable now), `registered` (an account, login or paywall, but no committee),
`controlled` (an application to a data-access committee, dbGaP, EGA, JGA or a consortium), or
`unavailable` (no deposit, no accession, a dead or withdrawn record, an indefinite embargo, or a
record listing no files).

`open` is preferred. `registered` and `controlled` are pursued, later. **`unavailable` is not
pursued, but is always recorded** — naming which thing was missing, so the next search does not spend
its budget re-reaching the same dead end. Across one search, 20 of 243 records were dead ends, and 11
of one axis's 28 records were cohorts whose data exists only "on request".

Tier 1 is settled by opening the accession page. A data-availability statement in a paper is a claim,
not a check.

### Every subject gets a verdict

No record or folder in scope ends a pass without one of the verdicts in
[verdicts.md](../search/schema/verdicts.md). **`unknown` is not a verdict.** It was the first pass's
failure mode: 144 rows resting at `unknown` read as "assessed and empty" when they meant "never
opened".

### The source decides, not the claim

On local storage, **disk wins**: where a manifest names a library and no file for it can be found,
the type does not count, and the disagreement is recorded. In public repositories, **the record
wins**: where a paper claims data the repository does not list, the claim does not count. Same rule,
two names, invented twice before it was written down.

### Two tables

`records.tsv` — one row per record or folder in scope, so coverage is countable and a later search
can ask "was this already checked?" in one lookup. Every subject gets a row whatever its verdict.

`sample_sets.tsv` — one row per patient group worth describing, with the columns its verdict
requires. One study with groups that differ gets one row per group, linked by `parent_set`.

The two reconcile through accessions or paths. Columns and which are required for which verdict:
[search/schema/](../search/schema/).

### Counts that are never collapsed

`patients`, `samples` and `libraries` are three different numbers. One patient gives several
specimens and one specimen several libraries. An early pass mixed them in a single column, which made
cohorts incomparable.

Controls, pooled references and pseudo-patient rows are excluded from patient counts, with the
exclusion stated.

### Evidence is marked per claim

`verified`, `inferred` or `unknown`, and the marking is not optional. File-extension counting and the
shape of a name are hints about where to look, never a reported data type. Tumour type in particular
carries its own evidence column, because catalogues get it wrong.

## The two kinds of search

A **public** search screens records in repositories and the literature; an **on-disk** search opens
every folder of an enumerated scope on local storage. The shape above is the same for both. Three
things differ:

* **The gate.** A public search gates on the subject (disease, specimen, species) before any other
  work. An on-disk search gates on the enumerated scope itself: a folder is in the partition or it
  is not, and every folder in it gets a verdict.
* **Coverage.** `records.tsv` against `folders.tsv`; see
  [search/schema/README.md](../search/schema/README.md) for the column-by-column mapping.
* **What may be published.** A public search's findings describe public data and are publishable. An
  **on-disk search's results are not**: they name folder paths and patient identifiers. Only its
  method, prompts, schema and tools belong in this repository.

## Who writes what

**Agents** write `records.tsv`, `sample_sets.tsv` and their own `RESPONSE.md`, inside a container that
can write nowhere else. They get no project files: every prompt is self-contained.

**The commissioning session** writes `FINDINGS.md` — what was searched, what was found, what was set
aside, what could not be read, what remains — and `RUN.md`, the run record and the corrections. It
also re-checks the claims that decide anything, against the source, before they are reported.

That last step is not ceremonial. In the 2026-12-17 search, two agents reached **opposite** verdicts
on the only candidate found, and both were wrong about the field that settled it.

## Searching with several agents

* **One prompt per axis**, not per idea: an archive group, or a literature route. Axes are expected
  to overlap, and the overlap is a cross-check rather than waste.
* **Two CLIs on one axis is worth it.** Run on the same prompt, two CLIs produced 82 and 53 records
  with **only 11 accessions in common** — complementary, so neither alone was a complete pass.
* **The literature route finds what metadata search cannot.** A cohort recorded only as "lung
  adenocarcinoma" may name its pleural specimens solely in its methods. The one qualifying study of
  the 2026-12-17 search was reached through papers; neither archive agent recognised it as complete.
* **Every prompt states a floor**: a minimum number of records to screen and pages to open, so a CLI
  that stops early still does a comparable pass.
