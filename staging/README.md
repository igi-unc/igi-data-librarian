# staging/ — fetching data, and testing whether it can be used

`search/` finds datasets. `staging/` answers the next question: can we actually get one, and can the
pipeline run it? Those are two questions and they are kept apart, because a dataset can be perfectly
obtainable and still unusable — which is exactly what the first probe found.

## The shape

```
staging/
├── sources/           one module per place data lives; all answer the same three questions
│   ├── base.py        the Source contract, the shared fetch, and every verification
│   ├── registry.py    which source serves an accession, and the preference order with its evidence
│   ├── ena.py         ENA/EBI: FASTQ over anonymous HTTPS
│   ├── sra_aws.py     NCBI SRA mirror on AWS: the .sra object, fast
│   ├── geo.py         GEO: supplementary files and matrices, open, no credentials
│   ├── ega.py         EGA: resolve-only - what a controlled dataset holds, not the data
│   └── dbgap.py       dbGaP: resolve-only - released versions, not a file manifest
├── fetch.py           a whole approved study, resumably; AWS by default
├── capabilities/
│   ├── raft_capabilities.yaml   what the pipeline can actually handle — DERIVED from its code
│   └── refresh.py               re-derives it; --check fails on drift
└── schema/
    └── probe_results.schema.tsv one row per probe, in one shape whatever the source
```

The approval gate lives with the search it belongs to: `searches/<search>/approved.tsv`.

## How a probe is meant to run

1. Read `approved.tsv`. **A study not listed with `approved = yes` is refused, not interpreted.**
2. Pick one sample, preferring one with the full minimum set, and take **all** of its runs — a
   sample can hold several, and one project met eight runs per sample that had to be merged.
3. Choose a source by the registry's order; record which, and the throughput seen.
4. Fetch into the working root, verifying size, checksum and content as it goes.
5. Read the data itself — layout, read lengths — and compare with what the record claimed.
6. Check against `raft_capabilities.yaml`.
7. Write the result row and a short report.
8. **Delete the working data, recording the bytes removed.** A probe that leaves data behind has
   failed its contract, whatever else it found.

### Where the working data goes

`STAGING_TMP_ROOT` in `search/config.sh`; by default a sibling of the repository,
`../tmp_<search_key>`. **Outside the repository is the right answer**: this repository is public,
and controlled-access reads do not belong inside it even for the minutes a probe takes. A gitignored
directory in the tree is one `git add -f` away from a disclosure that cannot be undone.

## Resolving and fetching need different permissions

Keeping these apart is what makes a controlled archive useful instead of a dead end. EGA will tell
anyone, with no account, that a dataset holds 74 files totalling 7.04 TB with a published MD5 for
every one, and name the committee that governs them. None of it can be downloaded without a signed
agreement — but all of it is what decides whether applying is worth it, and an application made
without it is wasted effort. Establishing that before applying is exactly what Gate A screening is
for.

So a **resolve-only** source answers `resolve()` in full and refuses `fetch()` with the route named,
reported as `unavailable` — the same word a search uses for data that cannot be obtained. That is
declared in its capabilities, not special-cased by callers.

| source | resolve | fetch | what is public |
|---|---|---|---|
| `ena`, `sra_aws`, `geo` | yes | yes | everything |
| `ega` | yes | **no** | datasets, sample counts, every file's size and MD5, the governing policy |
| `dbgap` | partly | **no** | released versions only — not a file manifest, and the source says so |

**GEO needs no credentials at all.** It was absent from the first pass because that pass covered
sources serving *reads*, and GEO holds processed data: matrices, metadata tables, serialised
objects. A series' reads live in SRA and are reached through `ena` and `sra_aws`. GEO publishes no
checksums, so every fetch through it reports `computed-only`.

**dbGaP's data genuinely requires permission**: an eRA Commons login, an approved Data Access
Request and a `.ngc` repository key used with `prefetch`. That is a committee decision, not a
credential that can be configured.

## Fetching a whole study

```
python3 staging/fetch.py --search searches/<dir> --study KEY        # plan and stop
python3 staging/fetch.py --search searches/<dir> --study KEY --go   # fetch
```

Planning is the default. Nothing of this size should begin because a command was typed slightly
wrong, so `--go` is required, `--max-gb` caps a plan, and free space is checked before the first
byte.

**The default route is the SRA mirror on AWS.** On the same run from a compute node it moved 100 MB
at 21.0 MB/s against ENA's 1.2, and a complete 5.3 GB object at 15.6 MB/s. It delivers `.sra`, so
conversion is a later step — and conversion costs nothing: the same run fetched both ways gave
byte-identical sequences. `--source ena` takes FASTQ directly and accepts the slower route.

**It refuses a study the pipeline cannot run.** Fetching hundreds of gigabytes the workflow would
silently drop is the most expensive mistake available here, and it is not hypothetical — the first
study to reach this point is 345.6 GB of single-end reads, which LENS prepares and then drops with
no error. `--force` overrides and records the reason in the request.

## One study, by accession

A search finds studies nobody knew about. When someone already has an accession, that machinery is
overhead between them and the question:

```
python3 staging/study.py describe PRJNA339503          # free: what does it have?
python3 staging/study.py probe    PRJNA339503 --samples "A;B;C"
python3 staging/study.py fetch    PRJNA339503 --go
```

It is not a second implementation: every verb calls the same `run_study` that `probe.py` and
`fetch.py` drive, differing only in the `Policy`. The one thing a search supplies that a bare
accession does not is a row from an approval sheet, so it writes one into
`searches/adhoc/<accession>/` — which keeps the gate, the audit of who asked and when, the store,
the ledger and the cleanup contract all on a single code path rather than two that drift.

`describe` is study-scoped and transfers nothing. Where a source cannot enumerate patients — a
controlled archive will describe a dataset in full and list no patients, because patient metadata
sits behind the same agreement as the data — the study is described from its **file manifest**
instead: how many files, how large, how many carry a published checksum, and what obtaining them
would require. That is exactly what has to be known before an access application is made.

### Resume, proved

A whole-study fetch of 19 files was run, then three files were interfered with — two deleted, one
truncated to 1000 bytes — and the same command re-run. It transferred **0.04 GB instead of 0.32**,
restored all 19, and repaired the truncated file to its full 22,909,008 bytes.

That is the receipt rule working: a file recorded `ok` is reused only if it is still present at the
recorded size. A remembered verdict alone would have skipped all three and produced a study with
holes and no error.

## Destinations

```
--dest /path/to/study_data          a filesystem path
--dest gs://bucket/incoming/public  a cloud bucket
```

Inferred from the target rather than chosen by a flag. **Data is always staged locally first and
published once verified**: a bucket has nowhere to resume from, nothing to checksum before the
object exists, and a truncated transfer would become a truncated object. So the order is fetch,
verify, put, delete the local copy — which is also what a receiving system expects, since it checks
checksums on arrival.

A remote destination is **checked before any transfer**. Discovering at upload time that nothing
can authenticate wastes however long the download took, which for a study is hours.

| destination | scheme | credentials | verifies what it stored |
|---|---|---|---|
| `local` | `file` | no | no — a filesystem confirms by not failing |
| `gcs` | `gs://` | yes | yes — MD5 compared where the object has one |

GCS goes through `gcloud storage` rather than a client library: it is already how this cluster
talks to GCS, carries the authentication a person already has, and needs nothing installed into an
environment shared with the lab. A `Receipt` says `verified` only when a checksum was compared, not
when a command exited zero; a composite object has no MD5, and the receipt says so instead of
letting silence read as a mismatch.

S3 and Azure are declared and not implemented, so a target naming one is refused by name.

## Where state lives

The authority is a **SQLite store outside the checkout** (`STORE_PATH` in `search/config.sh`,
default a sibling of the repository). It holds jobs and their files, with opaque per-invocation job
ids, a durable claim and heartbeat so a dead worker is distinguishable from a slow one, every
attempt rather than only the latest state, and a pollable `status()`.

TSV is kept as an export for reading and sharing — `requests/<search>/<study>/<scope>/` — and is
**gitignored**: those tables carry destination paths, and this repository is public. The store is
the authority; the TSV is a view of it.

Reuse rests on a **receipt**, not a remembered verdict: a file recorded `ok` is skipped only if it
is still present at the destination at the recorded size. The ledger once said `ok` for files a
probe had since deleted, so a resumed fetch skipped them and produced a study with holes and no
error.

## Verdicts

Probe verdicts are their own small vocabulary and deliberately **not** the search's `lens-*` labels:

| verdict | meaning |
|---|---|
| `pipeline-ready` | fetched, understood, and the workflow can run it |
| `pipeline-gap` | fetched and understood; the workflow cannot run it as it stands |
| `fetch-failed` | the data exists and could not be retrieved |
| `unreachable` | no implemented source serves it |
| `not-implemented` | the resource is known but its source is declared, not written |

## What the sources must each report

Every source answers the same three questions — `resolve()`, `fetch()`, `capabilities()` — and
returns one `FetchResult` shape. A source needing credentials reports `unavailable` with the access
route named rather than throwing, reusing the words a search already uses for tier 1 (`open`,
`registered`, `controlled`, `unavailable`).

### Verification that happens on every fetch

Each of these is here because something went wrong without it, in this lab's own download work:

* **`.part` then rename** — an interrupted run never leaves a short file that looks complete.
* **Resume and retry** — EBI's host closes connections mid-stream; one failed attempt is not
  evidence of absence.
* **Skip if present and verified** — re-probing a study must not re-download it.
* **Refuse to write through a symlink** — a link here would write into whatever it points at.
* **Size and md5 against the record, failing on mismatch** — a changed size can mean the deposit was
  replaced or withdrawn.
* **`computed-only` as a distinct checksum state** — GEO and others publish no checksums, and
  reporting a computed hash as "matched" would be a lie.
* **Challenge-page detection** — anti-bot pages are served with HTTP 200 and look like success until
  something tries to read them.
* **Magic-byte checks** — "we got a file" is not "we got the right kind of file".

A transport failure is reported as a transport failure. A 404 or 405 on one route is not proof that
a service is unusable, and has been misread as such before.

## Source preference, and why

Measured 2026-12-18, same run, 100 MB range, **from a compute node**:

| source | throughput | delivers | notes |
|---|---|---|---|
| `sra_aws` | 21.0 MB/s | `.sra` | every read of a run; needs conversion before the pipeline reads it |
| `ena` | 1.2 MB/s | FASTQ | direct, but **omits the index and barcode reads of 10x runs**, and a multi-GB file may not complete at all |

A complete 5.3 GB object came down from AWS in 340 s. Over a few hundred GB that is the difference
between half a day and a week.

**Run downloads from compute nodes, not the login node.** The same range request closed mid-stream
twice on the login node and completed cleanly on a compute node. Throughput was similar, so this is
about reliability, not speed — and it matches an existing lab note that at least one other host
rate-limits the login node specifically.

**ENA is a fallback for bulk, not a peer.** A real probe of a 3.27 GB file took eight resumed
attempts over 47 minutes to reach 86% before the host refused again, and its mate never started.
The same study moved from the mirror at 21 MB/s with no retries. Use ENA for metadata, for small
files, and where only it serves a run.

**ENA can serve fewer reads than a run contains.** For 10x runs it offers only the cDNA read. The
ENA source compares the files offered against the layout the record claims and says so, rather than
quietly returning a short list. Where all reads are needed, the SRA route carries them.

## Conversion

The probe does **not** convert `.sra` to FASTQ. It reports that conversion is required and names the
tool. Conversion is slow, needs several times the archive's size in temporary space, and is a
decision about pipeline inputs rather than about whether data can be obtained.

Worth knowing when conversion is implemented: a bare sra-tools installation refuses to run with
"This sra toolkit installation has not been configured", and `vdb-config --interactive` is a
terminal UI. Running sra-tools from a pinned container image avoids this entirely — the default is
already set there — and that is what an earlier project in this lab did. Outside a container, a
minimal settings file does the same job.

## Status

Implemented: the `Source` contract and its verification, `ena`, `sra_aws`, `geo`, `arrayexpress`,
the resolve-only `ega` and `dbgap`, the registry, the capability matrix and its drift check, the
approval gate, the catalogue and the results schema.

⚠ **Tested less than that sentence once claimed.** An earlier version of this file said the
verification's "seven paths" were tested. They were exercised once, by hand, during development —
md5 mismatch, size mismatch, challenge page, wrong magic, symlink refusal, idempotent re-fetch and
transport failure — and **none of them has a committed test**. `staging/tests/` fetches real files
over the network and checks happy paths. So the most dangerous logic here is the least covered, and
what is covered is flaky by construction. Deterministic tests over local fixtures are the gap.

Not yet written: `probe.py`, `fetch.py` and `request.py` — the orchestration that reads
`approved.tsv`, runs the eight steps above, and holds a resumable per-file ledger so one probe and a
whole-study fetch are the same machinery at different scopes.

Declared but not implemented, so a probe says `not-implemented` rather than `unreachable`: EGA,
dbGaP, GEO, PRIDE, Synapse.
