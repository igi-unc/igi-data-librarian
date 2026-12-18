# Data assessment: scope and tools

What the librarian checks before a dataset is downloaded, kept, or pushed to the cloud. The
[repository roles](roles.md) document says where this sits: it is the *earlier* question, asked
before anything reaches the cloud. Per-library sequencing QC is a cloud workflow that runs after
ingest, and is out of scope here.

This document is a design, not yet an implementation. Checks marked **manual** are done by a person
or an agent reading a record; the rest are candidates for automation.

## Three gates

Each gate is cheaper than the one after it, and each can reject. Nothing moves to the next gate
without a decision recorded against the dataset.

### Gate A — Screening: is it worth downloading?

From repository records, publications and directory listings only. No bulk download; metadata files
of a few hundred megabytes at most.

| Check | Rejects when |
|---|---|
| **Data types per patient**, named in the shared library-type vocabulary where a term exists | Only one data type, or only the combinations already held in quantity |
| **Same-patient linkage**: are the types actually matched, or separate cohorts in one record? (manual) | Types cannot be tied to a common participant |
| **Participant count** and how many have the full combination | Too few patients carry the combination to be useful |
| **Access level**: open, registered, controlled, on request, unavailable | Unobtainable; controlled access is recorded as cost, not a rejection |
| **Licence and terms**: redistribution, and whether a data-use agreement forbids cloud storage | Terms forbid the intended use |
| **Raw data present**, not only processed matrices or summary tables | Only derived data, where the analysis needs reads |
| **Platform, chemistry and read layout** (manual) | Incompatible with the analysis workflows |
| **Size estimate** and transfer route | — |

Licence and data-use terms are decided by a person, never by an agent alone.

### Gate B — Verification: is what arrived what was promised?

After download, before the dataset is accepted into the staging area.

| Check | Tool |
|---|---|
| **Checksums** against the repository's published values; recorded for every file | `md5sum` |
| **File count and naming** against the record's manifest | shell |
| **Format validity**: files open, are not truncated, read counts are plausible | `samtools quickcheck`; a read-count pass over FASTQ |
| **Reads look like the stated library**: read length, pairing, adapter and barcode structure | `fastqc` |
| **Content matches the claim**: the stated data types are present per patient, and single-cell data has the expected barcode and cell structure | per-type, to be defined |
| **Metadata completeness**: every file maps to a participant and a data type | the catalogue |

A dataset that fails Gate B is recorded as failed with the reason and not silently re-downloaded.

### Gate C — Pre-push: is it fit for the cloud?

Before pushing to the incoming bucket.

* The dataset has a decision from a person, naming what is being pushed and why.
* Every file has a verified checksum from Gate B.
* Each file's participant and library type are known, so the ingest's proposal can be confirmed.
* The route by which external data gets a library record exists (open question 3 in
  [roles](roles.md)); until it does, Gate C cannot complete for public datasets.
* Total size and estimated storage cost are stated. Cost control is a standing concern of the
  project and is checked before any large push.

## What is deliberately not checked here

* **Per-library sequencing QC** (coverage, duplication, contamination, same-person identity): a
  cloud workflow after ingest, whose verdicts the LIMS records. The librarian must not reimplement
  it, and must not present Gate B as a QC verdict.
* **Biological or analytical quality** (does the tumour content suffice, do the cell types resolve):
  answered by the analysis workflows, not by the librarian.
* **Reorganising data already held by IGI.**

## Tools available on the cluster

Confirmed present on 2026-12-16. Shared conda environments are read-only references; adding to them
needs the lab's agreement.

| Need | What exists |
|---|---|
| Checksums, counts, listings | `md5sum`, shell, `jq` |
| Read and alignment inspection | `fastqc`, `samtools`, `bcftools` |
| Public repository metadata | `entrez-direct` (NCBI) |
| Sequence download | `sra-tools`, `aspera`; `wget` and `curl` |
| Controlled access | `pyega3` (EGA), `gdc-client` (GDC), `synapse` (Synapse), `awscli` |
| Cloud transfer | `gcloud`, `gsutil`, `gcsfuse` |
| Catalogue storage | `sqlite3` |

Gaps worth noting: no `multiqc`, `seqkit` or `rclone`, and no proteomics tooling of any kind, which
matters because immunopeptidomics data is the highest-value target and nothing here reads mass-spec
formats.

## Open decisions

| # | Decision |
|---|---|
| 1 | The screening threshold: the minimum combination of data types that justifies a download. Drafted as "three or more data types on the same patient, or any mass spectrometry or functional assay data at all", but not agreed. |
| 2 | Whether Gate B checks are a script, a RAFT workflow, or the existing cloud QC workflow run early on the cluster. |
| 3 | What content checks apply to data types the cloud QC workflow does not cover: mass spectrometry, functional assay readouts, long-read and spatial data. |
| 4 | Where the staging area lives on the cluster, and its size budget. |
| 5 | Whether a dataset's assessment record is kept per dataset beside the data, in one catalogue, or both. |
