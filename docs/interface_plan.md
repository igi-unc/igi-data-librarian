# One workflow, two front ends

Where this tooling is going, and the constraint that shapes every part of it: **a command line and a
web form must drive the same code by the same paths.** Not a shared library with two divergent
callers — one API, two thin presentations. Any behaviour that exists in only one of them is a defect.

The command line comes first and must be good on its own. The web interface is the end state, and
the reason it is written down now is that retrofitting an API onto a set of scripts produces exactly
the duplication this is meant to avoid.

## The workflow, as a user should experience it

1. The user is shown the cancer types and tissue types the pipeline supports, and the data labels
   defined here (`lens-plus`, `lens-only`, `lens-minus`, `derived`).
2. They choose at least one cancer type, one or more tissue types, and the lowest label they would
   accept, and start a search.
3. If a previous search matched those criteria, its results load immediately, with the option to run
   again looking for what has appeared since. Otherwise a new search starts.
4. Results arrive. The user sees a summary drawn from the report — some text, some figures — a link
   to the full report, and a table of studies **sorted by whether they can be downloaded and by
   label**, each row with a checkbox.
5. They tick studies and press *pull samples*. That writes an approval sheet and hands it to the
   fetching tool, prompting for a destination: a filesystem path, or a cloud bucket.
6. Fetching runs in the background with progress visible.

## What that implies, step by step

| step | exists | missing |
|---|---|---|
| 1. offer supported types | — | nothing publishes what the pipeline supports as *choices*. The capability matrix derives read layout and platform, not cancer or tissue types. |
| 2. criteria → a search | search prompts are assembled by hand from `_build/` files | no structured search request; `tier0.md` is prose a person writes |
| 3. reuse a previous search | searches are directories with dates | no index of what has been searched, no way to ask "has this been done?" |
| 4. results + report + table | `FINDINGS.md`, a built report, `sample_sets.tsv` with `_fetchable` | no machine-readable summary shared by the report and a web view; no sort order defined as data |
| 5. tick → approval → fetch | `catalog.py` drafts `approved.tsv`; `fetch.py` consumes it | destination is a local path only; no bucket support; approval is a file edit |
| 6. background with progress | `request.tsv` and `ledger.tsv` per request | nothing runs in the background; no status anyone can poll |

## The architecture this requires

**A single service layer.** Every operation becomes one function with structured input and
structured output, no printing and no `argv`:

```
search_request(criteria)        -> SearchRun          (existing or new)
search_status(run_id)           -> RunStatus
search_results(run_id)          -> StudyTable         (sorted, fetchable-annotated)
approve(run_id, study_keys, by) -> ApprovalSheet
fetch_request(sheet, dest)      -> FetchJob
job_status(job_id)              -> JobStatus
```

The CLI parses arguments and prints. The web app parses a form and renders. **Neither contains logic
the other lacks.** Where they differ today — `probe.py` loops over approved studies while `fetch.py`
needed a flag added to do the same — that is the duplication to remove.

**Every long operation is a job with an id and a status, not a blocking call.** Searching takes
hours and fetching takes days; a web form cannot wait and a terminal should not have to. The
`Request` record and per-file ledger already do this for fetching. Searching needs the same shape,
and both need a status a caller can poll without reading files it should not know about.

**Destinations become pluggable, like sources.** Fetching writes to a local path today. A bucket is
the same operation with a different writer, and it should be a `Destination` with the same
contract-and-report discipline the `Source` classes have: declare what it supports, report what
happened in one shape.

**A search index.** Step 3 needs an answer to "has this been searched?", which means criteria must be
structured and recorded, not prose in a `_build/` folder.

**Supported types must be published as data.** Step 1 offers choices, so the cancer and tissue types
the pipeline supports have to be a list something can read — derived where possible, in the spirit of
the capability matrix, rather than a hand-kept list that drifts.

## What must not be lost

Each of these is in the code because something went wrong without it. A refactor that simplifies
them away is a regression, however much tidier it looks:

* **The approval gate refuses rather than interprets.** `maybe`, blank and a missing row all mean no.
  Drafting is not approving: every drafted row starts `approved = no`.
* **The capability gate refuses a study the pipeline cannot run**, before transferring anything. It
  has already stopped a 345.6 GB fetch that would have been silently dropped.
* **Checksum honesty.** `computed-only` is a distinct state from `matched`, because several
  repositories publish no checksum.
* **The data decides, not the record.** Layout is read from the files. Where nothing has been read,
  the provenance of a claim is stated rather than implied.
* **Transport failure is not a verdict.** An unreachable host says nothing about the data.
* **Working data is deleted after a probe**, in a `finally`, and never written inside the repository
  by default.
* **Nothing private enters this repository**: machine paths in an untracked config, holdings list
  outside the tree.

## Open questions for the review

* Where should the service layer live — a package beside `search/` and `staging/`, or should those
  become its internals?
* Is a job a file-backed record (as `Request` is now), or does the web front end need something a
  process can poll without a shared filesystem?
* `records.tsv` is one row per record screened and studies are collapsed only in the report, by
  union-find. Should study identity be resolved once, early, and stored?
* TSV everywhere is readable and diffable, but `merge.sh` parses it with `awk`, which would corrupt a
  quoted field containing a tab. Keep TSV with a real parser, or move to something with a schema?
* How much of the agent-search machinery belongs behind the same service layer, given a search is the
  one operation that cannot be made synchronous or cheap?
