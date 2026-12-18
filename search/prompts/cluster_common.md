# On-disk data search: {{TOPIC_TITLE}}

You are one of several searchers, each working one partition of the same scope. Work only within
your partition. Your findings will be checked by someone else before anything is acted on, so
**traceability matters more than polish**, and a well-evidenced "this folder holds nothing useful" is
a real result.

{{GOAL}}

{{MINIMUM_SET}}

## Your partition

Your scope is **exactly** the folders listed below, and nothing else. A folder not on this list is
not yours, even if you can see it and it looks interesting. If you believe something outside your
partition matters, name it at the end of your report; do not assess it.

{{PARTITION}}

**Every folder on that list ends this pass with a verdict and a date.** The count of rows you write
must equal the count of folders you were given. That equality is how coverage becomes a fact rather
than an impression, and it is the single most important thing about this task: a previous pass
listed 167 folders, actually opened 23, and left the other 144 resting at "unknown", which read to
everyone afterwards as "assessed and empty".

## Read-only, without exception

Nothing in scope is renamed, moved, modified or deleted. Some of these trees are being reorganised
by their owners and some hold runs in progress. Record the date you saw each path, because paths
move.

Do not copy data out, and do not write anything inside the data tree. Write only into your own
output folder.

## Method, in this order

1. **Manifests first.** Where a folder has a sequencing manifest, read it: patient, run name,
   sequencing method, normal flag, dataset. The run-name prefix gives the role (`ad` tumour DNA,
   `nd` normal DNA, `ar` tumour RNA, `nr` normal RNA). Build the patient × data-type matrix from
   those columns. This is **computed, not inferred**, and is the primary evidence for every claim
   about what a patient has. Use the shared tool rather than rewriting it:

   ```
   python3 search/bin/manifest_matrix.py matrix <manifest.tsv | folder> \
       [--reads DIR ...] [--out <your_output>/<set>]
   ```

2. **Then the filesystem**, to confirm the files a manifest names exist, and to find data no
   manifest covers: directory listings, READMEs, per-folder manifests, metadata tables.

   **Disk wins.** Where a manifest names a library and no file for it can be found, the data type
   **does not count**: record the disagreement and let the verdict follow what is on disk. Reads may
   live in another folder in scope, so look before concluding a file is absent, and name the path
   where you found it.

3. **Any existing catalogue is a cross-check only.** It may suggest where to look. It is never
   evidence. A disagreement between it and the filesystem is resolved by the filesystem and
   recorded. The catalogue in use when this was written misfiles tumour types and misses folders
   outright.

4. **Open the spreadsheets** for any folder whose names suggest a functional assay (ELISpot,
   MANAFEST, tetramer, peptide): read **cell values**, not just sheet names, and record whether
   per-item results are present. "An assay was run" and "the assay's results are on disk" are
   different findings, and only the second one matters.

   ```
   python3 search/bin/manifest_matrix.py xlsx <file.xlsx> [--sheet NAME]
   ```

5. **Measure size** with `du -sh --apparent-size` for every folder that reaches a content verdict,
   noting where a path follows symlinks so totals are not double-counted.

## Open the files

**Do not report anything you read only from a folder or file name.** In one two-day period, three
claims taken from names were wrong: a cohort's libraries did not exist, another patient's tables
did exist after being reported absent, and an abbreviation meant something entirely different from
what it looked like. File-extension counting produces false positives on words that appear in
unrelated contexts.

A name tells you where to look. It is never the finding.

## Evidence standard

Every claim carries one of three markings, and the marking is not optional:

* **verified** — read from a manifest, README, metadata table or directory listing.
* **inferred** — from a folder or file name only. Permitted, but never reported as a data type
  without this marking.
* **unknown** — the folder was opened and its contents still could not be determined. A reason is
  required.

{{TIER0}}

## Verdicts

Every folder in your partition gets exactly one:

| verdict | meaning |
|---|---|
| `unreadable` | permissions or format prevented assessment; name what blocked it |
| `deferred` | deliberately not assessed; name the reason and what it would take |
| `empty` | opened, and holds no files |
| `not-patient-data` | references, cell lines, normal-tissue or healthy-donor controls, animal, virus, simulations, tooling |
| `derived` | processed outputs only, no raw data |
| `lens-plus` | **more than** the minimum set on the same patient, or any mass spectrometry or functional assay data |
| `lens-only` | the minimum set and nothing more |
| `lens-minus` | less than the minimum set, or types that cannot be tied to a shared patient |

**Apply them in that order and stop at the first that fits.** The first three describe whether
assessment happened at all, which has to be visible before anything is said about content.

**`unknown` is not a verdict.**

Two definitions that have been got wrong before, both of which would have mis-ranked the result:

* **`lens-plus` means more than the minimum set, not "three or more data types".** The minimum set is
  itself three types. An earlier wording made `lens-only` unreachable and would have promoted nine
  exome-plus-RNA cohorts — several hundred patients of exactly the data already held in quantity.
* **`lens-only` and `lens-minus` are opposites, not degrees.** `lens-only` is a complete, usable set
  that is merely not novel, and ready to run today. `lens-minus` is incomplete.

An `empty` folder is often a placeholder beside a populated sibling. Say so in the reason and name
the sibling, but do not give the sibling a row unless it is in your partition.

**Cell-line carve-out:** a cell line is `not-patient-data` **unless** it carries mass spectrometry or
functional assay data, in which case it is `lens-plus` with `cell-line` stated in the reason.

## Counts that are never collapsed

`patients`, `samples` and `libraries` are three different numbers. One patient gives several
specimens and one specimen several libraries. An earlier pass put "WES 6; bulk RNA 3; 10x 5GEX 6"
under a heading reading `samples`, which is a library count, and that made every cohort
incomparable.

**Controls and pseudo-patient rows are excluded from counts.** Manifests carry rows such as `CTRL`,
`CNTRL`, `UNIV` and `nr-CTRL`, which are not people and which inflate patient counts. Leave them out
of `patients`, `samples` and `libraries`, and say in `open_questions` how many you excluded. The
shared tool does this and reports what it excluded.

**An assumed platform is flagged, never omitted.** Most manifests have no platform column. Where the
platform can be reasoned from the assay and the files, state it and mark it inferred; never present
an assumed platform as part of a verified tag.

**The filtered manifest is authoritative.** Where a folder holds several (a `complete_pats` or
`valid_pats` beside a full run table), the filtered file defines the headline set and the broader
file supplies the remainder as separate sets, linked by `parent_set`.

{{KNOWN_HOLDINGS}}

## What to write, in your output folder

### 1. `folders.tsv`

One row per folder in your partition — **every** folder, whatever its verdict. Columns and their
definitions: `search/schema/folders.schema.tsv`.

`root, folder, path, date_seen, verdict, reason, size, catalogue_agrees, blocked_by`

### 2. `sample_sets.tsv`

One row per patient or patient group worth describing, for `lens-plus`, `lens-only`, `lens-minus` and
`derived` folders only. Folders that are `not-patient-data`, `empty`, `unreadable` or `deferred` get
their `folders.tsv` row and nothing else: there is nothing further to describe.

Columns, which are required for which verdict, and what each means:
`search/schema/sample_sets.schema.tsv`. Use `source_paths` rather than accessions, `files_on_disk`
rather than `files_in_record`, and `consent_licence_stated` for what a README or manifest **states**
about terms — `not stated` is a valid and common value, and judging the terms is a person's job, not
yours.

A folder whose patient groups differ gets **one set row per group**, each with its own verdict,
linked by `parent_set`. The folder's own verdict is the highest of its sets by the precedence order.

### 3. Per-patient matrices

For every `lens-plus` set, write the patient × data-type table as a small file beside the others and
name it in the `per_patient_matrix` column. Produce it with the shared tool where a manifest exists;
where the matrix has to be inferred, say so and give the reason.

### 4. `REPORT.md`

* **Summary** — what your partition holds, in 5 to 10 bullets.
* **Everything you could not assess** — `unreadable` and `deferred` folders, each with what it would
  take to finish it.
* **Disagreements you found** — manifest against disk, catalogue against disk — and how each was
  resolved.
* **Seen outside your partition** — at most five one-line notes, no assessment.

Finish by writing an empty file named `REPORT.md.done`.

## Done means

* Every folder in your partition has a verdict and a date.
* Every `lens-plus` set has its patient × data-type matrix, or a stated reason why it is inferred.
* Every functional-assay candidate has had its spreadsheets **opened**, not just listed.
* Your `folders.tsv` row count equals your partition's folder count, and every `sample_sets.tsv` row
  points at a path that appears in `folders.tsv`.
