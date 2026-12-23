#!/usr/bin/env python3
"""Fetch a whole approved study, resumably.

    python3 staging/fetch.py --search searches/<dir> (--study KEY | --all) [--dest DIR] [--go]
                             [--source NAME] [--force] [--max-gb N]

A fetch is `staging/orchestrator.run_search` at study scope with the data kept. This file parses
arguments and prints; the orchestration it drives is the same code a probe drives.

Planning is the default: nothing of this size should begin because a command was typed slightly
wrong. `--go` is required, `--max-gb` caps a plan, and free space is checked before the first byte.

**The default route is the SRA mirror on AWS.** On the same run from a compute node it moved 100 MB
at 21.0 MB/s against ENA's 1.2, and a complete 5.3 GB object at 15.6 MB/s. It delivers `.sra`, so
conversion is a later step - and conversion costs nothing: the same run fetched both ways gave
byte-identical sequences. `--source ena` takes FASTQ directly and accepts the slower route.

**It refuses a study the pipeline cannot run.** Fetching hundreds of gigabytes the workflow would
silently drop is the most expensive mistake available here. `--force` overrides and records why.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from staging.orchestrator import Policy, run_search

REPO = Path(__file__).resolve().parents[1]
DEFAULT_SOURCE = "sra_aws"


def report(o) -> None:
    print(f"study      {o.study_key} ({o.accession})")
    print(f"patients   {o.patients}   runs {o.runs}   files {o.files_expected}")
    print(f"size       {o.bytes_planned/1e9:.1f} GB via {o.source or '?'}"
          + ("" if o.sizes_all_known else "  (some sizes not stated; this is a floor)"))
    print(f"claimed    layout={o.claimed.get('layout','?')} "
          f"platform={o.claimed.get('platform') or '?'}")
    runnable = o.pipeline_verdict == "pipeline-ready"
    print(f"pipeline   {'can run this' if runnable else 'CANNOT run this'}: {o.blocking_reason}")
    if o.status == "refused" and not runnable:
        print("\nRefusing to fetch: the pipeline would not produce a result from this data.")
        print("Single-end samples in particular are prepared and then dropped with no error, so a")
        print("run over them reports success having analysed nothing.")
        print("Fix the workflow, or pass --force to fetch anyway with the reason recorded.")
    elif o.status == "refused":
        print(f"\nRefused: {o.blocking_reason}")
    elif o.status == "planned":
        print("\nPlan only. Re-run with --go to fetch.")
    else:
        print(f"\n{o.files_fetched} of {o.files_expected} file(s), {o.bytes_got/1e9:.2f} GB "
              f"at {o.throughput_mb_s} MB/s -> {o.destination}")
        if o.source == "sra_aws":
            print("Delivered as .sra. Conversion to FASTQ is a separate step and is not run here;")
            print("it costs nothing in fidelity, verified against the same run fetched from ENA.")


def _dest(value: str | None):
    """A destination is a filesystem path or a URI. Only the former becomes a Path: making a URI
    one turned `gs://bucket/x` into a relative directory, so a remote destination was silently
    treated as local and a fetch reported success having published nothing."""
    if not value:
        return None
    return value if "://" in value else Path(value).expanduser()

def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--search", required=True)
    ap.add_argument("--study", help="study_key from the search's approved.tsv")
    ap.add_argument("--all", action="store_true", help="every approved study in the search, in turn")
    ap.add_argument("--dest", help="where to write (default: the configured staging root)")
    ap.add_argument("--source", default=None, help=f"force a source (default: {DEFAULT_SOURCE})")
    ap.add_argument("--go", action="store_true", help="actually fetch; without it, plan and stop")
    ap.add_argument("--force", action="store_true",
                    help="fetch even where the pipeline could not run the data")
    ap.add_argument("--max-gb", type=float, default=0.0, help="refuse a plan larger than this")
    a = ap.parse_args()

    if not (a.study or a.all):
        print("Give --study KEY, or --all for every approved study.", file=sys.stderr)
        return 2

    search_dir = Path(a.search) if Path(a.search).is_dir() else REPO / a.search
    policy = Policy.fetch(source=a.source or DEFAULT_SOURCE,
                          dest=_dest(a.dest),
                          max_gb=a.max_gb, force=a.force, plan_only=not a.go)

    try:
        outcomes = run_search(search_dir, policy, a.study)
    except LookupError as e:
        print(e, file=sys.stderr)
        return 2
    if not outcomes:
        print(f"No approved studies in {search_dir}/approved.tsv.")
        return 0

    for i, o in enumerate(outcomes, 1):
        if len(outcomes) > 1:
            print(f"--- [{i}/{len(outcomes)}] {o.study_key}")
        report(o)
        print()
    return 0 if all(o.ok or o.status == "refused" for o in outcomes) else 1


if __name__ == "__main__":
    sys.exit(main())
