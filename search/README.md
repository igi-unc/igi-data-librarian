# search/ — running a data search

Tooling for searching for datasets with confined agents, and the schema their results must meet. What
a search *is* and why it is shaped this way: [docs/search_method.md](../docs/search_method.md). What
previous searches have taught: [docs/lessons_learned.md](../docs/lessons_learned.md).

## Layout

```
search/
├── config.sample.sh      copy to config.sh (untracked) and fill in this machine's paths
├── prompts/
│   ├── public_common.md  framework for a PUBLIC REPOSITORY search: two gates, verdicts, output spec
│   └── cluster_common.md framework for an ON-DISK search: partitions, manifests, disk wins
├── schema/
│   ├── README.md                how the two kinds of search differ, column by column
│   ├── records.schema.tsv       one row per record screened  (public)
│   ├── folders.schema.tsv       one row per folder in scope  (on-disk)
│   ├── sample_sets.schema.tsv   one row per patient group described  (both)
│   └── verdicts.md              the verdict vocabulary, precedence, and the definitions
│                                that have been got wrong before
└── bin/
    ├── gen_prompts.sh    template + per-search parts -> <topic>/<agent>/PROMPT.md
    ├── launch.sh         one scheduler job per topic x agent, via the confining launcher
    ├── merge.sh          per-agent tables -> merged tables + accessions + disagreements
    ├── validate.py       checks any search's tables against schema/
    └── manifest_matrix.py  on-disk: patient x data-type matrix from sequencing manifests,
                            excluding controls and checking each library against the disk;
                            also dumps a spreadsheet to TSV where no openpyxl exists
```

## Starting a search

```
mkdir -p searches/<YYYY-MM-DD>_<name>/_build
```

Two kinds of search share this tooling. A **public** search screens repository records; an
**on-disk** search opens every folder of an enumerated scope. They differ in their prompt framework
and their coverage table, and in nothing else — see [schema/README.md](schema/README.md).

Write four files in `_build/`, and nothing else is needed:

| file | holds |
|---|---|
| `goal.md` | what this search is for, and the data combination it is looking for |
| `tier0.md` | the gate applied before any other work, with how it is decided and what fails it |
| `minimum_set.md` | what counts as the set being present, judged per patient |
| `topics.tsv` | `key <tab> agents <tab> title <tab> axis`, one row per topic; `agents` comma-separated |

Optionally `template` (a repo-relative path — on-disk searches point it at
`search/prompts/cluster_common.md`) and `regrade.tsv` (declared corrections applied at merge).

An on-disk search also needs **one `<topic>/partition.md` per topic**, listing exactly the folders
that searcher owns. Partitioning by folder is what makes coverage countable: the searcher's row
count must equal its partition's folder count.

Then:

```
bash search/bin/gen_prompts.sh searches/<dir>      # write the prompts
bash search/bin/launch.sh -n  searches/<dir>       # DRY RUN - read the command before submitting
bash search/bin/launch.sh     searches/<dir>       # submit
bash search/bin/merge.sh      searches/<dir>       # once every agent has finished
python3 search/bin/validate.py searches/<dir>      # check the tables against the schema
```

Each agent writes `RESPONSE.md`, `records.tsv`, `sample_sets.tsv` and a completion marker into its own
folder. The commissioning session — not the agents — then writes `FINDINGS.md` and `RUN.md`.

A report is then built from the merged tables, never written by hand: see [reports/](../reports/README.md).

## Rules that are not optional

* **Dry-run a new configuration and read the generated command.** Two launches have failed on flag
  placement alone: options must precede the positional arguments.
* **Never weaken the container's confinement.** The agent CLIs run unattended with their permission
  checks off, so the container's view of the filesystem is the only boundary. The launcher applies
  `--cleanenv`, `--no-home`, `--no-mount hostfs,cwd`, binds the prompt folder as the only writable
  path, and masks each CLI's own history, sessions, skills and memories inside its credential bind.
  Do not disable masking and do not pass masks by hand.
* **A run that exits 0 with no output has failed until explained.**
* **Give every prompt a floor, not only a ceiling.** Under a ceiling-only prompt one CLI screened 3–8
  sources where another screened 12–20. State a minimum number of records to screen and pages to
  open.
* **Keep prompts self-contained.** No project files are bound into the container. Everything an agent
  needs — goal, gate, limits, output spec, what to skip — is in its prompt.
* **Keep private holdings out of this repository.** The list of what the group already holds is
  injected at prompt-generation time from a file named in `config.sh`, which is untracked.
* **An on-disk search is read-only, without exception**, and its *results* stay out of this
  repository: folder paths and patient identifiers are not public. Only the method, the prompt
  framework, the schema and the tools live here. This is the one asymmetry between the two kinds of
  search — a public search's findings are publishable, an on-disk search's are not.

## What is kept, and what is not

Kept in the repository: the prompts' framework and per-search parts, the schema, the scripts, each
agent's `records.tsv`, `sample_sets.tsv` and `RESPONSE.md`, the merged tables, `FINDINGS.md` and
`RUN.md`.

Not kept (`.gitignore`): scheduler logs, CLI transcripts, fetched metadata dumps, completion markers,
and the generated `PROMPT.md` files — a prompt is reproduced from the template and the `_build/`
parts, which is also what makes a change to the framework visible in a diff.

**Agent prose is unverified.** Each `agents/*/RESPONSE.md` is kept because its search log is the
evidence behind the absences a search reports, but its claims are the agent's own and several have
not survived checking. `FINDINGS.md` is canonical; a disagreement between the two is settled there.
