# What goes in which repository

Three IGI repositories divide the path from "a dataset exists somewhere" to "a workflow has run on
it". This document fixes the boundary between them, so that work on one does not duplicate or
contradict another.

**This repository is treated as public** (as `igi-automaton` and `igi-lims` state of themselves).
No participant IDs, UNC numbers, sample IDs, real bucket names, cluster paths, vendor names or
people's names appear in this document. Decisions are attributed, and the data inventory is held,
in the maintainer's own notes outside this repository.

## Orientation: tubes, buckets, and the join between them

Nothing about a *tube* is a cloud concept. `igi-lims` is a laboratory information management
system, the software category wet labs use to track physical specimens, and a tube is a literal
labelled vial of biological material in a freezer. The LIMS prints its label, barcode included. If
IGI never used the cloud at all, the tubes and the LIMS would still exist.

**"Every tube records the tube it was made from" means physical derivation.** Material that arrives
is not kept as one thing; each bench step makes new tubes from an existing one:

```
fluid as received                 ← a "collection", not a tube
  ├─ supernatant                  ← first-generation tubes: no parent tube,
  ├─ mononuclear cell vials          but each carries the collection it came from
  └─ tumour fraction
       └─ cell pellet
            └─ nucleic acid extract
                 └─ sequencing library (a LIB tube)
```

Every arrow is a real operation by a named person on a named date, and every box is a tube someone
can pick up. The parent links are therefore a chain of custody: from any data file you can walk back
to the library, the extract, the fraction, the collection and the participant, and see what was done
in between. Note that the specimen *as received* is a collection record rather than a tube, which is
why tubes made straight from it have no parent but do carry its identifier.

**The database is real and ordinary.** One row per tube in a SQL table — SQLite locally, PostgreSQL
hosted. The design principle that follows is that the arrangement of objects in cloud storage
carries no meaning: the LIMS holds each file's location and checksum, so the layout need only be
consistent.

**A bucket is not a tube.** A tube holds matter; a bucket holds bytes. The *incoming* bucket is
simply the one new files are delivered into, as against the permanent data bucket, which is
read-only and under a retention policy.

**They meet at the library.** The last tube in a chain is the sequencing library, the prepared
material actually loaded onto the instrument, and the files that come back are its output:

> library (a tube, in the LIMS) → output ID → data files (objects in a bucket)

The LIMS issues the output ID when someone records that a library was submitted, before any data
exists, and that ID travels on the facility's sample sheet so arriving files can be tied back to the
tube they came from. Output IDs are issued in two series, one for sequencing and one for mass
spectrometry, so the identifier scheme anticipates mass-spec outputs even though the library-type
code list has no entry for them yet.

**Why this matters here.** A public dataset has no tube: no vial, no collection event, no derivation
chain, no operator, no processing date. The custody model the LIMS is built around is simply absent,
and ingest expects a library record to exist already. So pushing public data raises a question the
system does not yet answer — what library is this the output of, when no tube ever existed? That is
open question 3 below, and it is conceptual rather than merely unimplemented.

## The three boxes

| | **igi-data-librarian** (this repository) | **igi-lims** | **igi-automaton** |
|---|---|---|---|
| **Question it answers** | What data exists, is it good enough, and how does it get to the cloud? | What is this tube or file, and what is it made from? | What should run now, and did it finish? |
| **Scope** | Data *not yet* in IGI: on the cluster, or public and not yet downloaded | Every specimen, tube, library and sequencing output IGI holds | Cloud execution from vendor upload to finished results |
| **Holds state?** | Yes: a catalogue of candidate datasets and their assessment | Yes: it is the single source of truth for all IGI state | No: it reads and writes the LIMS |
| **Runs where** | The cluster (and the open internet) | Cloud Run or a local Flask server, behind the identity proxy | Google Cloud |
| **User interface** | To be decided (today: Slack slash commands) | The web interface; the only user interface for automation | None; the LIMS is its interface |
| **Ends at** | Data staged, assessed, and pushed to the incoming bucket | — | Results recorded against the library |

## The handover

1. **The librarian discovers** a dataset, on the cluster or in a public repository, and records what
   data types it holds per patient.
2. **The librarian assesses** whether it is worth keeping: data types, completeness, quality, access
   terms and licence.
3. **The librarian stages** approved data to a ground-based location, then pushes it to the
   **incoming bucket**.
4. **The automaton ingests** from the incoming bucket: it verifies each object, promotes it to the
   data bucket, and proposes the libraries it belongs to.
5. **A person confirms** the proposal in the LIMS, which issues the output ID and records the file.
6. **The automaton runs** QC, and then the analysis workflows on whatever clears the QC gate.

Step 3 is where this repository stops. Steps 4 to 6 already exist.

## Boundaries that are easy to get wrong

* **Cataloguing IGI's own data is not the librarian's job.** The original version of this code
  accessioned newly arrived sequencing data into its own registry; the LIMS now owns that, and the
  automaton populates it. The librarian catalogues *candidate* data, which by definition has no LIMS
  record yet.
* **The librarian does not decide what a library is.** Library type, role (tumour or normal), assay
  and platform come from `igi-automaton`'s `contracts/library_types.yaml`, which is the one shared
  vocabulary. The librarian describes a candidate dataset in those terms wherever it can, and says
  plainly when a data type has no term (immunopeptidomics and functional assays have none today).
* **The librarian does not name files.** Canonical names are the LIMS's, assigned at confirmation.
* **The librarian is not a QC pipeline.** Per-library sequencing QC runs in the cloud after ingest.
  The librarian's assessment answers a different question, asked earlier: is this dataset worth
  downloading and pushing at all? See [data assessment scope](data_assessment.md).
* **Nothing in the cloud is organised by the librarian.** How objects are laid out in a bucket is
  deliberately not meaningful; the LIMS knows where every file is and what its checksum is. The
  data bucket is read-only with a retention policy.

## What this repository was, and what carries over

The code here was a Slack app that accessioned arriving sequencing data into a TSV and SQLite
registry, with one instance per lab. It was retired in favour of the LIMS and the automaton, and the
name was handed over for the work described above.

Three parts are directly reusable and should not be rewritten from nothing:

* **The RAFT launcher** (`pipelines/`): it sets up a workflow in its own RAFT workspace, symlinks
  inputs rather than copying them, writes a manifest, checks it, and submits the run; it groups
  newly accessioned data into one project per patient on a delay timer. **Starting analysis
  workflows is no longer this repository's job** — the automaton does it in the cloud, and builds
  the RAFT manifest itself from the same ten columns. The launcher is kept only as a possible way to
  run an assessment on the cluster, before data goes anywhere near the cloud, and may well not be
  needed at all.
* **The LIMS client** (`lims/`): it reads a single tube by identifier and keeps only an allowlist of
  non-PHI fields from the response.
* **The privacy model**: identifiers are shown only to the person who asked; channels get
  channel-safe labels and file names only.

The Slack accessioning forms and the local registry are superseded.

## Open questions

These need a decision before the corresponding work starts.

| # | Question |
|---|---|
| 1 | Does the librarian stay a Slack app, become a command-line tool on the cluster, or both? Discovery and staging are long-running cluster work; Slack suits approval and notification. |
| 2 | Where does the candidate catalogue live: a file in this repository, a database on the cluster, or a table in the LIMS? It must not hold PHI if it is in this repository. |
| 3 | How does external (non-IGI-generated) data enter the LIMS? Ingest currently expects a library record to exist already, created when a sequencing submission is recorded. A framework for external data exists but is untested. This gates step 4 for every public dataset. |
| 4 | What is the minimum a public dataset must have before it is pushed at all? See [data assessment scope](data_assessment.md). |
| 5 | Do public datasets get participant records in the LIMS, and under which cohort? They have no tubes, no collection and no custody chain, which the LIMS is built around. |
