# igi-data-librarian

Finding, assessing and staging data for IGI: data already held on local storage, and public data not
yet downloaded.

The goal is to make it straightforward to search for, pull down, assess and ultimately deposit into
cloud storage the data IGI can use — and to answer "what do we have, and what else is out there?"
without it costing the time of whoever happens to know.

## Where this sits

| repository | owns |
|---|---|
| **igi-data-librarian** (here) | discovering data, assessing whether it is worth keeping, staging it |
| [igi-lims](https://github.com/igi-unc/igi-lims) | cataloguing the data IGI already holds |
| [igi-automaton](https://github.com/igi-unc/igi-automaton) | receiving data in the cloud, QC, and starting analysis runs |

How the three divide the work, and what carries over from this repository's earlier life:
[`docs/roles.md`](docs/roles.md).

## What is here

```
docs/     how a search is run, what previous searches taught, how the
          repositories divide the work, and what is checked before data is kept
search/   prompt frameworks, schema and tooling for running a data search
          with confined agents
searches/ the results of each public-data search
reports/  reports built from a search's output, each rebuilt by one command
```

Start with [`docs/search_method.md`](docs/search_method.md) for what a search is and why it is
shaped this way, [`search/README.md`](search/README.md) to run one, and
[`docs/lessons_learned.md`](docs/lessons_learned.md) before writing a new prompt.

### Searching

A search is run by several agents working one axis each, confined to a container that can write only
to their own prompt folder. Every record or folder they assess ends with a verdict, so coverage is
countable rather than an impression, and an absence can be trusted.

Two gates decide how much effort a candidate gets. The first is the subject — disease, specimen,
species — applied before anything else is read. The second is whether the data can actually be
obtained. Candidates that fail either are recorded with the reason, so a later search does not spend
its budget reaching the same dead ends.

```
bash search/bin/gen_prompts.sh searches/<dir>
bash search/bin/launch.sh -n  searches/<dir>     # dry run; read it before submitting
bash search/bin/launch.sh     searches/<dir>
bash search/bin/merge.sh      searches/<dir>
python3 search/bin/validate.py searches/<dir>
```

Machine-specific paths live in `search/config.sh`, which is not tracked; copy
`search/config.sample.sh` and fill it in.

### Reporting

Each report rebuilds itself from a search's output with one command, so no number in a report is
maintained by hand:

```
bash reports/<dir>/render_report.sh
```

[`reports/REPORT_GUIDELINES.md`](reports/REPORT_GUIDELINES.md) sets out what belongs in a report and
what belongs in the README beside it, how studies, patients and samples are counted, and the label
set and its fixed order.

## What is not built yet

Downloading approved data to a staging area, and pushing it to the cloud, are this repository's job
and are not written. The last step is also blocked on a design question: ingest expects a library
record to exist already, so the route for data that IGI did not generate is not yet settled
([`docs/roles.md`](docs/roles.md), open questions).

Whether the librarian stays a Slack app or becomes a command-line tool is also open. The Slack
application this repository began as is still present (`app.py`, `listeners/`, `agent/`, `lims/`,
`pipelines/`, `registry/`, `instances/`) and is kept until that is decided: its LIMS client,
registry and RAFT launcher are the parts worth reusing rather than rewriting. It is **not**
maintained, and the accessioning role it used to serve now belongs to `igi-automaton` and
`igi-lims`.

## Working here

Enable the pre-commit scan once per clone — git does not share hooks:

```
git config core.hooksPath .githooks
cp search/config.sample.sh search/config.sh   # then fill it in
```

The scan refuses a commit carrying an absolute path, a key or a token, plus any site-specific term
listed in the file `SCAN_DENYLIST` names. It checks **staged** content only, so pre-existing
material does not block unrelated work; `python3 search/bin/scan_staged.py --all` audits everything
tracked.

## Conventions

This repository is treated as public. No participant or sample identifiers, no filesystem paths, no
bucket names and no individuals' names belong in it — including in commit messages. Material of that
kind stays in working notes outside the repository. On-disk search *results* are never committed for
the same reason; only the method, prompts, schema and tools for running one.

That rule is enforced by the pre-commit scan rather than by vigilance: twice a derived artefact
carried a path in without anyone intending it, and both times it was caught by eye, which is the
wrong mechanism for something that matters every commit.
