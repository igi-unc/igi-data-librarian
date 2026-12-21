#!/usr/bin/env python3
"""Join a search's results to what this toolchain can actually fetch, and draft the approval sheet.

    python3 staging/catalog.py --search searches/<dir> [--write-approved] [--force]

Two jobs, both answering questions a search cannot answer on its own:

**Can we get it?** A search records `data_access` — whether *anyone* can obtain a dataset. It says
nothing about whether *this* toolchain can, and the two come apart. `E-MTAB-8767` is open to the
world and, until a source for it existed, was unreachable here. A study that reads as fetchable and
is not wastes exactly the time the search was meant to save, so fetchability is written down as its
own fact, derived by asking the registry rather than by reading a record.

**Which ones shall we take?** The approval sheet is drafted from the search's own sample sets, every
row set to `approved = no`, with the accession, the verdict, the size and the fetchability already
filled in. A person then edits a sheet instead of authoring one — and the gate still refuses
anything they do not change to `yes`.

Nothing here fetches, and nothing here approves.
"""
from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from staging.sources.registry import DECLARED_NOT_IMPLEMENTED, for_accession

REPO = Path(__file__).resolve().parents[1]

FETCHABLE_VALUES = ("yes", "resolve-only", "no-source")

APPROVED_COLUMNS = ["study_key", "accession", "approved", "scope", "source", "patient_regex",
                    "samples", "approved_by", "approved_on", "note"]

# Verdicts worth drafting into an approval sheet at all. `lens-minus` is included because a person
# may still want it; everything below describes data there is no reason to fetch.
DRAFTABLE = ("lens-plus", "lens-only", "lens-minus")


def split_accessions(cell: str) -> list[str]:
    """`source_accessions` is semicolon-separated and agents sometimes annotate an entry."""
    out = []
    for part in (cell or "").split(";"):
        bare = part.split(" (", 1)[0].strip()
        if bare and bare not in ("NA", "none"):
            out.append(bare)
    return out


def fetchability(accessions: list[str]) -> tuple[str, str, str]:
    """(verdict, source, accession) for the best-served accession of a set.

    A set often carries several accessions — a study deposited in two places, or a processed mirror
    beside the reads. The best one decides, because that is the one a fetch would use.
    """
    best = ("no-source", "", accessions[0] if accessions else "")
    rank = {"yes": 0, "resolve-only": 1, "no-source": 2}
    for acc in accessions:
        srcs = for_accession(acc)
        if not srcs:
            known = next((k for k in DECLARED_NOT_IMPLEMENTED if k in acc.lower()), None)
            cand = ("no-source", f"declared: {known}" if known else "", acc)
        else:
            s = srcs[0]
            cand = ("resolve-only" if s.capabilities().resolve_only else "yes", s.name, acc)
        if rank[cand[0]] < rank[best[0]]:
            best = cand
    return best


def read_sets(search_dir: Path) -> tuple[list[str], list[dict]]:
    p = search_dir / "sample_sets.tsv"
    if not p.exists():
        raise SystemExit(f"No {p}. Run the search's merge step first.")
    with p.open(newline="") as fh:
        r = csv.DictReader(fh, delimiter="\t")
        return list(r.fieldnames or []), list(r)


def annotate(search_dir: Path) -> list[dict]:
    """Add `_fetchable` and `_fetch_source` to a search's sample sets, in place.

    Derived columns, prefixed like the merge step's `_source` and `_regraded`, so it is visible that
    no agent wrote them and that they are recomputed rather than maintained.
    """
    fields, rows = read_sets(search_dir)
    for row in rows:
        verdict, source, acc = fetchability(split_accessions(row.get("source_accessions", "")))
        row["_fetchable"] = verdict
        row["_fetch_source"] = source or "NA"
        row["_fetch_accession"] = acc or "NA"
    for c in ("_fetchable", "_fetch_source", "_fetch_accession"):
        if c not in fields:
            fields.append(c)
    out = search_dir / "sample_sets.tsv"
    with out.open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, delimiter="\t", extrasaction="ignore")
        w.writeheader()
        for row in rows:
            w.writerow({c: row.get(c, "") for c in fields})
    return rows


def draft_approved(search_dir: Path, rows: list[dict], force: bool) -> Path:
    out = search_dir / "approved.tsv"
    existing: dict[str, dict] = {}
    if out.exists():
        if not force:
            lines = [l for l in out.read_text().splitlines()
                     if l.strip() and not l.startswith("#")]
            for r in csv.DictReader(lines, delimiter="\t"):
                existing[r.get("study_key", "")] = r
        else:
            print(f"--force: {out} will be rewritten, losing any decisions in it")

    best: dict[str, dict] = {}
    for row in rows:
        if row.get("verdict") not in DRAFTABLE:
            continue
        # Group by the identity resolved at merge, not by study_key: two agents name one study
        # differently, and grouping by their names drafts it twice.
        key = row.get("_study_id") or row.get("study_key") or row.get("set") or ""
        if not key:
            continue
        # One row per study: keep the richest verdict seen for it.
        order = {v: i for i, v in enumerate(DRAFTABLE)}
        if key not in best or order[row["verdict"]] < order[best[key]["verdict"]]:
            best[key] = row

    written = []
    for key, row in sorted(best.items()):
        prior = existing.get(key)
        if prior:                      # a decision already made is never overwritten
            written.append({c: prior.get(c, "") for c in APPROVED_COLUMNS})
            continue
        keys = sorted({r.get("study_key") for r in rows
                       if (r.get("_study_id") or r.get("study_key")) == key and r.get("study_key")})
        alias = f"; also called {', '.join(k for k in keys if k != key)}" if len(keys) > 1 else ""
        note = (f"{row.get('verdict')}{alias}; fetchable={row.get('_fetchable')}"
                f" via {row.get('_fetch_source') or 'NA'}"
                f"; patients={row.get('patients') or '?'}"
                f"; {row.get('size_stated') or 'size not stated'}")
        written.append({
            "study_key": key,
            "accession": row.get("_fetch_accession") or "",
            "approved": "no",
            "scope": "patient",
            "source": "",
            "patient_regex": "",
            "samples": "",
            "approved_by": "NA",
            "approved_on": "NA",
            "note": note,
        })

    header = (
        "# Studies drafted from this search's sample sets by staging/catalog.py. EVERY ROW STARTS\n"
        "# `approved = no`: drafting is not approving, and the gate refuses anything not changed to\n"
        "# `yes` by a person. Re-running keeps decisions already made here and adds only new studies.\n"
        "#\n"
        "# scope          patient | study\n"
        "# source         blank for the registry's preference order, or a source name to force one\n"
        "# patient_regex  how this study's sample aliases encode a patient; first capture group is\n"
        "#                the key. Without it a probe fetches one library and says so.\n"
        "# samples        semicolon-separated sample names to treat as ONE patient, for a study whose\n"
        "#                grouping lives in its paper rather than in its sample names. Overrides\n"
        "#                patient_regex and the richest-sample rule.\n"
        "# note           carries the search's verdict and whether this toolchain can fetch it:\n"
        "#                yes | resolve-only (describable, not downloadable) | no-source\n"
    )
    with out.open("w", newline="") as fh:
        fh.write(header)
        w = csv.DictWriter(fh, fieldnames=APPROVED_COLUMNS, delimiter="\t")
        w.writeheader()
        for r in written:
            w.writerow(r)
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--search", required=True)
    ap.add_argument("--write-approved", action="store_true",
                    help="draft approved.tsv as well as annotating the sample sets")
    ap.add_argument("--force", action="store_true",
                    help="rewrite approved.tsv from scratch, discarding decisions in it")
    a = ap.parse_args()

    search_dir = Path(a.search) if Path(a.search).is_dir() else REPO / a.search
    rows = annotate(search_dir)

    counts: dict[str, int] = {}
    for r in rows:
        counts[r["_fetchable"]] = counts.get(r["_fetchable"], 0) + 1
    print(f"annotated {len(rows)} sample set(s) in {search_dir.name}")
    for v in FETCHABLE_VALUES:
        if counts.get(v):
            print(f"  {v:14} {counts[v]}")

    if a.write_approved:
        out = draft_approved(search_dir, rows, a.force)
        n = sum(1 for _ in csv.DictReader(
            [l for l in out.read_text().splitlines() if l.strip() and not l.startswith("#")],
            delimiter="\t"))
        print(f"\ndrafted {out} with {n} study/studies, all `approved = no`")
    return 0


if __name__ == "__main__":
    sys.exit(main())
