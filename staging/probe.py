#!/usr/bin/env python3
"""Probe approved studies: fetch one patient's data, see whether the pipeline could run it, delete.

    python3 staging/probe.py --search searches/<dir> [--study KEY] [--keep] [--dry-run]

A probe is `staging/orchestrator.run_search` at patient scope with the data deleted afterwards.
This file parses arguments and prints; it holds no logic that `fetch.py` lacks, because the two were
the same operation written twice and drifted apart.

The working data is deleted whatever happened, in a `finally` inside the orchestrator. A probe that
leaves data behind has failed its contract, and that data may be material this repository must never
hold. `--keep` suspends it for debugging one study; it is not for routine use.
"""
from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from staging.orchestrator import Policy, RESULT_COLUMNS, outcome_row, run_search

REPO = Path(__file__).resolve().parents[1]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--search", required=True,
                    help="a search directory, e.g. searches/2026-12-17_public_mpe")
    ap.add_argument("--study", help="probe only this study_key")
    ap.add_argument("--source", help="force a source rather than the registry's preference order")
    ap.add_argument("--keep", action="store_true",
                    help="do not delete the working data (debugging only)")
    ap.add_argument("--dry-run", action="store_true", help="plan only; fetch nothing")
    a = ap.parse_args()

    search_dir = Path(a.search) if Path(a.search).is_dir() else REPO / a.search
    policy = Policy.probe(source=a.source, keep_data=a.keep, plan_only=a.dry_run)

    try:
        outcomes = run_search(search_dir, policy, a.study)
    except LookupError as e:
        print(e, file=sys.stderr)
        return 2
    if not outcomes:
        print(f"No approved studies in {search_dir}/approved.tsv."
              " A study is probed only when a person marks it `yes`.")
        return 0

    for o in outcomes:
        what = f"{o.sample}" + (f" ({o.runs} run(s), {o.bytes_planned/1e9:.1f} GB)" if o.runs else "")
        print(f"- {o.study_key} ({o.accession}): {what} via {o.source or '?'}")
        if o.note:
            print(f"    note: {o.note[:120]}")

    if a.dry_run:
        print("\ndry run: nothing fetched, no results file written")
        return 0

    out = search_dir / "probe_results.tsv"
    with out.open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=RESULT_COLUMNS, delimiter="\t", extrasaction="ignore")
        w.writeheader()
        for o in outcomes:
            w.writerow(outcome_row(o))
    print(f"\nwrote {out}")
    for o in outcomes:
        print(f"  {o.study_key:20} {o.pipeline_verdict:16} {o.blocking_reason[:78]}")
    return 1 if any(o.status in ("failed",) for o in outcomes) else 0


if __name__ == "__main__":
    sys.exit(main())
