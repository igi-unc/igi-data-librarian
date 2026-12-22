# Lessons learned: starting a data search

What to do differently, drawn from the searches run so far. Each entry names the mistake, what it
cost, and the rule that came out of it — so a future search inherits the correction rather than
rediscovering it. The method itself is [search_method.md](search_method.md).

Sources: the local-storage searches of 2026-12-16 (a first pass, then a full second pass over 287
folders) and the public MPE search of 2026-12-17 (five agents, 243 records).

## Before the search

**Write down what the search is ranking for, and whose decision it is.** The first searches ranked
candidates by how well a dataset bridged antigen prediction and measured effect. That criterion was
an *inference from one remark in a chat channel*, not a stated goal, and it became the shortlist
definition and the spine of two reports before anyone noticed it had never been confirmed. When the
actual preference arrived — one disease, measured results optional — almost nothing the earlier
search had ranked highly was relevant.

> Record the selection criterion, its source, and whether that source is a statement or a reading.
> If it is a reading, say so where the results are reported.

**Scope is a list, not a description.** "The shared data tree" sounded like a scope and was not: the
two richest holdings sat outside it and were found by accident.

> Enumerate every root, archive or repository before starting. Anything not listed is out of scope.

**Decide the gate before the agents run, and make it cheap to fail.** Tier 0 — disease, specimen,
species — ends a record in one row. Without it, effort goes into reading full texts for studies that
were never eligible.

**Ask what the absence will be worth.** A search whose honest answer is "this does not exist publicly"
is a useful result only if its coverage is countable. That is what `records.tsv` and the
`data-inaccessible` verdict are for.

## While the search runs

**Give every prompt a floor as well as a ceiling.** Under a ceiling-only prompt, one CLI screened 3–8
sources where another screened 12–20 on the same question. A stated minimum fixed it.

**Make each prompt self-contained.** No project files are bound into the agents' containers, so the
prompt carries the goal, the gate, what to skip, the limits, the output spec and a completion marker.
Anything private — such as what the group already holds — is injected at generation time from a file
outside the repository.

**Run one axis with two CLIs.** Same prompt, 82 records against 53, and **only 11 accessions in
common**. The passes were complementary; neither alone covered the axis.

**Expect the two CLIs to fail differently.** One strayed outside its axis and duplicated another
agent's work; the other stayed in lane but reached a third as many repositories and marked *every*
row's evidence `verified` while recording 15 rows as undetermined. Neither fault shows up in a
summary; both show up in the tables.

## Checking what comes back

**Re-check anything that decides something, against the source.** In the 2026-12-17 search, two
agents reached **opposite verdicts on the only candidate found**, and both were wrong about the field
that settled it. One reported matched normals absent after browsing 60 of 81 records; the other
reported the cohort complete at 18 patients with a per-patient breakdown that "could not be
resolved". The normals were present, the figure was 24, and the breakdown came out of one query.

> A verdict resting on "I looked and did not find it" must show the query. The field a label actually
> lives in is not the field it is expected to live in: here, tumour-versus-normal was in the sample
> *alias*, while every title and description read "tumour cells from pleural effusion".

**Treat agent prose as unverified.** It is kept because its search log is the evidence behind the
absences, not because its conclusions are reliable. The findings file is canonical.

**Do not coerce data to fit a schema.** Where an agent filled a column with the wrong vocabulary, the
value stays and the validation failure is recorded. Silently mapping `high` onto `verified` would
destroy the distinction the column exists to make.

**Correct the agents' files only by declaration.** A correction that changes a column value is
declared in the search's `_build/regrade.tsv` and applied at merge, with the change recorded per row.
A correction that comes from checking a number by hand belongs in `FINDINGS.md`, which is canonical
for it. The agents' own files stay exactly as produced.

## Prompt-writing faults found so far

| fault | consequence | fixed by |
|---|---|---|
| Two vocabularies that sound alike — a `high`/`medium`/`low` confidence rubric for prose beside `verified`/`inferred`/`unknown` for a table column | 11 rows filled with the wrong one | the template now states that the rubric is for prose only, and that enumerated columns take only their own values |
| "More than three data types" used to mean a rich dataset | would have promoted several hundred patients of exactly the data already held, because the minimum set is itself three types | `lens-plus` defined as *more than the minimum set*, stated twice in the prompt |
| `lens-only` reading as a fault rather than a complete set | usable cohorts hidden behind a word that sounds negative | the prompt says the two are opposites, not degrees |
| Accessions asked for without saying "bare" | 38 warnings: annotations inside the accession field | still open; tighten the column's wording |
| `tier0-unknown` not described as a queue | risk of reading an undetermined record as an assessed absence | the prompt and the findings template both say it is a queue |

## Keeping a public repository clean

**Do not rely on reading diffs.** Two derived artefacts carried a filesystem path into the
repository in one week — a report's prepared tables, and a job export whose `destination` column is
a path by definition. Both were noticed by eye, which is luck, not a process.

`search/bin/scan_staged.py` runs as a pre-commit hook and refuses the commit. Its patterns are
*shapes* — an absolute path, a key header, a token — because a scanner that hardcoded the lab's
name, its mounts and its members' usernames would publish exactly what it protects. Site-specific
terms live in a file outside the repository, named by `SCAN_DENYLIST`.

Its first audit found 21 matches, all in the retired Slack application's configuration and tests,
committed long before this work and **already public**. Scanning only staged content keeps those
from blocking unrelated commits; `--all` is how they were found.

It then caught a **third** leak within days: a probe's results table carried a `destination`
column, which is a filesystem path by definition. The first two were noticed by a person; this one
was not, which is the whole argument for the hook. The fix was not to allow the match but to take
the column out of the published table — working-area detail belongs in the job store outside the
checkout, not in a committed result.

The pattern across all three is the same: **a derived artefact inherits a field nobody thought of
as sensitive.** Prepared report tables, job exports and result tables are all generated, so nobody
reads them before they are committed. Generated output needs the check more than hand-written files
do, not less.

## Transfers

**Measure a retry budget; do not reason about it.** Raising ENA's attempts from three to eight was
argued from its error messages and looked obviously right. Tested on the same file, three attempts
reached 24% and eight reached 86% — better, and still a failure.

The arithmetic then showed the real fault: at 349 MB per attempt it needed about nine, so eight was
short by roughly one. **A counted budget was the wrong abstraction, not merely the wrong number.**
Retries are now progress-aware — only consecutive attempts that move nothing spend the budget,
under a wall-clock ceiling per file — because an attempt that resumed 400 MB before the host
dropped it is evidence the route works.

And a source now declares a size above which it should not be chosen automatically while another
can serve the same run. "Fallback for bulk" was a phrase that read as though the route worked; the
honest statement is that below its ceiling it is reliable and above it something else should be
used.

**Give a flaky host more attempts, not the same as a reliable one.** EBI's transfer host closed one
real probe's download with 2.47 GB still to come, then refused the next connection outright — three
times each, which was the whole retry budget. Resume means an extra attempt continues rather than
restarts, so patience costs almost nothing there. A source now declares its own `fetch_attempts`:
ENA asks for eight with exponential backoff, the AWS mirror three.

**A failed transfer must not be assessed.** That same probe fetched 0 of 2 files and reported
`fetch-failed: only 0 of 2 files arrived; not assessed because it is incomplete`, deleted the 0.79 GB
it had, and left nothing behind. A partial fetch assessed as though complete is how a study with
missing mates looks runnable.

**A setting stored for one call should not silently govern the next.** An ad-hoc study sheet keeps
`source`, `patient_regex` and `samples` so a hand edit survives a re-run — but a route chosen once
then applied silently is a surprise, so the reuse is now printed.

## Open questions for the next search

* **The `tier0-unknown` queue is the cheapest remaining lead** after a search finishes — 34 records in
  the last one, whose papers were never opened. Decide up front whether resolving them is part of the
  search or a follow-up.
* **Sample-attribute sweeps were asked for and not really done.** Both archive agents used
  phrase queries rather than sweeping the attribute fields, which is exactly where specimen type
  hides. Consider giving one agent a mechanical attribute sweep as its whole axis.
* **Abbreviations as attribute values** (`PE`, `MPE`) were never searched.
