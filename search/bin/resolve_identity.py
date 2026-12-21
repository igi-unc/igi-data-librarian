#!/usr/bin/env python3
"""Resolve study identity once, at merge, and write it into both tables.

    python3 search/bin/resolve_identity.py <search_dir>

Adds `_study_id` to `records.tsv` and `sample_sets.tsv`, so every consumer — the approval sheet, a
report, a web view — groups studies the same way.

**Why this is here and not in the report.** It used to live only inside the R script that builds a
PDF, recomputed on every render. Nothing else could see it. The approval sheet therefore grouped by
`study_key`, which each agent invents for itself, and a study found by two agents under two names
was drafted as two rows: a person would have ticked both and fetched the same data twice. That
happened on the first search where two axes overlapped.

**How identity is decided.** Union-find over both tables at once, linking rows that

  * share an accession, across agents — the strong signal, because an accession is assigned by an
    archive rather than chosen by a searcher; and
  * share a `study_key` **within one agent**, which is what that column is for. Keys are not joined
    across agents: two agents invent keys independently and may reuse a name for different things.

The id is the lexicographically smallest accession in the group, so it is stable across re-runs and
means something to a reader. A group with no accession at all falls back to `key:<study_key>`.
"""
from __future__ import annotations

import csv
import sys
from pathlib import Path


# How good an identifier is as a NAME for a study. Lowest rank wins. "Smallest accession" alone
# picked a PubMed Central id over the data accession a reader needs, and a dataset accession over
# the study that contains it.
import re as _re

_RANK = [
    (_re.compile(r"^(PRJ[EDN][A-Z]\d+|GSE\d+|E-[A-Z]{4}-\d+|EGAS\d+|phs\d+|[SED]RP\d+)$", _re.I), 0),  # study
    (_re.compile(r"^(EGAD\d+|GSM\d+|[SED]R[XRS]\d+|SAM[END][A-Z]?\d+|PXD\d+|MSV\d+)$", _re.I), 1),     # within a study
    (_re.compile(r"^(PMC\d+|PMID[:\d]+|10\.\d{4,}/.+)$", _re.I), 3),                                     # a paper, not data
]


def rank(acc: str) -> int:
    for rx, r in _RANK:
        if rx.match(acc):
            return r
    return 2


def bare(accession: str) -> str:
    """Agents sometimes annotate an accession: `GSE342167 (GEO, processed)`."""
    return (accession or "").split(" (", 1)[0].strip()


def accessions_of(row: dict) -> list[str]:
    raw = row.get("source_accessions") or row.get("accession") or ""
    out = []
    for part in raw.split(";"):
        a = bare(part)
        if a and a not in ("NA", "none") and not a.startswith("NA ") and "no accession" not in a:
            out.append(a)
    return out


class UnionFind:
    def __init__(self):
        self.parent: dict = {}

    def find(self, x):
        self.parent.setdefault(x, x)
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x

    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.parent[ra] = rb


def read(path: Path) -> tuple[list[str], list[dict]]:
    if not path.exists():
        return [], []
    with path.open(newline="") as fh:
        r = csv.DictReader(fh, delimiter="\t")
        return list(r.fieldnames or []), list(r)


def write(path: Path, fields: list[str], rows: list[dict]) -> None:
    with path.open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, delimiter="\t", extrasaction="ignore")
        w.writeheader()
        for row in rows:
            w.writerow({c: row.get(c, "") for c in fields})


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    search = Path(sys.argv[1])
    if not search.is_dir():
        print(f"not a directory: {search}", file=sys.stderr)
        return 2

    rec_f, rec = read(search / "records.tsv")
    set_f, sets = read(search / "sample_sets.tsv")
    if not rec and not sets:
        print(f"nothing to resolve in {search}", file=sys.stderr)
        return 2

    uf = UnionFind()
    tagged: list[tuple[dict, str]] = []

    # One node per row, linked to every accession it carries and to its own agent-scoped key.
    for i, row in enumerate(rec):
        node = f"rec:{i}"
        tagged.append((row, node))
        for a in accessions_of(row):
            uf.union(node, f"acc:{a}")
        key = (row.get("study_key") or "").strip()
        if key and key != "NA":
            uf.union(node, f"key:{row.get('_source','')}:{key}")
    for i, row in enumerate(sets):
        node = f"set:{i}"
        tagged.append((row, node))
        for a in accessions_of(row):
            uf.union(node, f"acc:{a}")
        key = (row.get("study_key") or "").strip()
        if key and key != "NA":
            uf.union(node, f"key:{row.get('_source','')}:{key}")

    # Name each group by its smallest accession, so the id is stable and legible.
    group_accs: dict[str, set[str]] = {}
    group_keys: dict[str, set[str]] = {}
    for row, node in tagged:
        root = uf.find(node)
        group_accs.setdefault(root, set()).update(accessions_of(row))
        k = (row.get("study_key") or "").strip()
        if k and k != "NA":
            group_keys.setdefault(root, set()).add(k)

    name: dict[str, str] = {}
    for root in set(list(group_accs) + list(group_keys)):
        accs = sorted(group_accs.get(root, set()), key=lambda a: (rank(a), a))
        if accs:
            name[root] = accs[0]
        else:
            keys = sorted(group_keys.get(root, set()))
            name[root] = f"key:{keys[0]}" if keys else root

    for row, node in tagged:
        row["_study_id"] = name[uf.find(node)]

    for fields in (rec_f, set_f):
        if fields and "_study_id" not in fields:
            fields.append("_study_id")
    if rec:
        write(search / "records.tsv", rec_f, rec)
    if sets:
        write(search / "sample_sets.tsv", set_f, sets)

    studies = {r["_study_id"] for r, _ in tagged}
    merged = sum(1 for root in name
                 if len(group_keys.get(root, set())) > 1)
    print(f"resolved {len(rec)} record(s) and {len(sets)} set(s) into {len(studies)} study/studies")
    if merged:
        print(f"  {merged} study/studies were found under more than one study_key and are now one")
    return 0


if __name__ == "__main__":
    sys.exit(main())
