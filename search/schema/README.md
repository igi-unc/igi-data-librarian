# search/schema/

What a search's tables must contain, so that two searches a year apart can be compared and a later
one can tell what was already checked.

| file | describes |
|---|---|
| `verdicts.md` | the verdict vocabulary, its precedence, and the definitions that have been got wrong |
| `records.schema.tsv` | one row per record screened — **public repository** searches |
| `folders.schema.tsv` | one row per folder in scope — **on-disk** searches |
| `sample_sets.schema.tsv` | one row per patient group described — **both** |

## Two coverage tables, one description table

A public search and an on-disk search ask the same question of different material, so they share
`sample_sets.tsv` and differ only in how coverage is counted: by record screened, or by folder
opened.

| on-disk | public |
|---|---|
| `folders.tsv`, one row per folder in scope | `records.tsv`, one row per record screened |
| `path` | `accession` and `url` |
| `catalogue_agrees` | — (no catalogue) |
| — | `data_access` (tier 1), `already_known` |
| `size` | `size_stated` |

In `sample_sets.tsv`, four columns take the other form of their evidence:

| on-disk | public |
|---|---|
| `source_paths` | `source_accessions`, `urls` |
| `files_on_disk`, and the **disk wins** rule | `files_in_record`, and **the record wins** |
| `consent_licence_stated` | `data_access`, `access_route` |
| `size` | `size_stated` |

`missing_for_shortlist` is named `missing_for_minimum_set`. Everything else is identical.

## The rule behind both

**The source decides, not the claim.** On disk, where a manifest names a library and no file for it
is found, the type does not count. In a repository, where a paper claims data the record does not
list, the claim does not count. Same rule, two names; it was invented twice before it was written
down.

## Checking a table

```
python3 search/bin/validate.py <search_dir> [--agents]
```

It checks shape and vocabulary, never truth: a well-formed row can still be wrong, which is what the
commissioning session's checking is for.
