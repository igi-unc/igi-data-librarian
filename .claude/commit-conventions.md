# Commit conventions — igi-data-librarian

Read by the `commit-points` and `commit-message` skills.

## Project commit points

* PC-T01: none beyond the skills' defaults (user sign-off, user request).

## Project git restrictions

* PC-G01: **This repository is treated as public.** No participant or sample identifiers, no cluster
  or filesystem paths, no real bucket names, and no people's names go into any committed file,
  including commit messages. Material of that kind stays in the working notes outside the
  repository. Scan before staging, not after pushing.
* PC-G02: Machine-specific values live in `search/config.sh`, which is gitignored. Only
  `search/config.sample.sh` is committed, and it carries placeholder paths.
* PC-G03: Work goes to a **versioned branch**, never straight to `main`. `main` is reached by
  external review and merge (decided 2026-12-18, Nathan Wheeler).
* PC-G04: On-disk search **results** are never committed: they name folder paths and patients. Only
  the method, prompts, schema and tools for an on-disk search belong here. A public search's results
  are committed, because they describe public data.

## Message format

* PC-F01: none; the skill's format applies.

## Tags

| tag | meaning | introduced |
|---|---|---|
