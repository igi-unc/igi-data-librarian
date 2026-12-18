# Verdicts

Every record a search screens gets exactly one verdict, and every folder or record in scope ends the
pass with one. There is no "unknown" resting state: a record that was never opened is not assessed,
and saying so is the point.

## The vocabulary

| verdict | meaning |
|---|---|
| `tier0-fail` | the subject does not meet the search's tier 0 requirement (disease, specimen, species) |
| `tier0-unknown` | opened, and tier 0 still could not be determined |
| `unreadable` | the record or page could not be opened at all; names what blocked it |
| `duplicate` | the same study already has a row from this agent; names the row it duplicates |
| `data-inaccessible` | tier 0 passed, but the data cannot be obtained at all |
| `not-patient-data` | cell lines only, animal, simulated, reference or tooling material |
| `derived` | processed or analysis outputs only — no raw data to obtain |
| `lens-plus` | **more than** the minimum set on the same patient |
| `lens-only` | the minimum set and nothing more |
| `lens-minus` | **less than** the minimum set, or types that cannot be tied to a shared patient |

## Precedence

Apply in the order above and stop at the first that fits. The first four describe whether assessment
happened at all, which has to be visible before anything is said about content.

`lens-plus`, `lens-only` and `lens-minus` are mutually exclusive once reached.

## The two definitions that have been got wrong

Both of these were errors in real passes, caught late, and both would have mis-ranked the result.

* **`lens-plus` means more than the minimum set, not "three or more data types".** The minimum set is
  itself three types. An earlier wording made `lens-only` unreachable and would have promoted nine
  exome-plus-RNA cohorts — several hundred patients of exactly the data already held in quantity.
* **`lens-only` and `lens-minus` are opposites, not degrees.** `lens-only` is a complete, usable set
  that is merely not novel. `lens-minus` is incomplete. Conflating them hides usable patients behind
  a word that sounds like a fault.

## The minimum set

Named for the LENS pipeline, which needs all three on the same person:

* tumour DNA — whole-exome or whole-genome sequencing of the tumour
* matched normal DNA — whole-exome or whole-genome of normal tissue or blood from the same person
* tumour RNA — bulk RNA sequencing of the tumour

Panel sequencing does not satisfy tumour DNA. Single-cell RNA does not satisfy tumour RNA. **Matched
normal DNA is the type most often missing and most often assumed**: tumour-only sequencing is common,
so a normal is not counted unless it was seen in a sample listing or stated in methods.

## The cell-line carve-out

A cell line is `not-patient-data` **unless** it carries mass spectrometry or functional assay data,
or unless qualifying patient specimens were sequenced in the same study. Strict precedence would
otherwise bury the one patient-linked immunopeptidome in a holding of dozens of uninformative
cell-line folders.

## Evidence markings

Separate from the verdict, and not optional:

* **verified** — read from a sample record, manifest, metadata table, directory listing or methods
  section.
* **inferred** — from a folder, file or study name only. Permitted, never reported as a fact without
  the marking.
* **unknown** — opened, and still not determinable. A reason is required.

File-extension counting, and the shape of a name, are hints about where to look. They are never a
reported data type.

**A row marked `tier0-unknown` cannot carry `verified` evidence.** One agent marked all 53 of its
rows verified while recording 15 as tier0-unknown; `search/bin/merge.sh` re-grades such rows from a
declared list rather than editing the agent's own file.
