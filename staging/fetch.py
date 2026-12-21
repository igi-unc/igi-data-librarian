#!/usr/bin/env python3
"""Fetch a whole approved study, resumably.

    python3 staging/fetch.py --search searches/<dir> --study KEY [--dest DIR] [--go]
                             [--source NAME] [--force] [--max-gb N]

Without `--go` it plans and stops: what would be fetched, from where, how much, and whether the
pipeline could run it. Nothing of this size should start because a command was typed slightly wrong.

Differences from `probe.py`, which are the whole point of having both:

  * every patient, not one
  * the data is KEPT - it is the deliverable, not a test
  * a ledger row per file, so an interrupted run resumes instead of restarting

**The default route is the SRA mirror on AWS**, not ENA. Measured from a compute node on the same
run, AWS moved 100 MB at 21.0 MB/s against ENA's 1.2, and a complete 5.3 GB object at 15.6 MB/s. The
mirror delivers `.sra`, so conversion is a later step - and conversion costs nothing in fidelity:
the same run fetched both ways gave byte-identical sequences (verified 2026-12-18, ERR1160846, 283
reads each). Pass `--source ena` to take FASTQ directly and accept the slower route.

**It refuses a study the pipeline cannot run.** Fetching hundreds of gigabytes that the workflow
would silently drop is the most expensive mistake available here, and it is not hypothetical: the
first study to reach this point is single-end, and single-end reads are prepared and then dropped
with no error at all. `--force` overrides, and says so in the ledger.
"""
from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from staging import request as req
from staging.inspect_data import Observation, assess, load_capabilities
from staging.sources.registry import enumerator_for, for_accession

REPO = Path(__file__).resolve().parents[1]
DEFAULT_SOURCE = "sra_aws"


def plan_study(accession: str, patient_regex: str | None, source_name: str):
    """Every run of every patient, with what the record claims and what it will cost."""
    src = enumerator_for(accession)
    if src is None:
        raise SystemExit(
            f"{accession}: no source can enumerate this study's samples. "
            "A source may be able to fetch a known accession and still not be able to list a "
            "study's contents; both are needed before a fetch can be planned.")
    patients = src.enumerate_patients(accession, patient_regex)
    runs = [r for p in patients for r in p["runs"]]
    # Every layout and platform in the study, not the first one seen. Taking `next(...)` judged a
    # mixed study on whichever sample happened to iterate first, which could pass a study that is
    # half unrunnable or refuse one that is mostly fine.
    layouts = sorted({l.lower() for p in patients for l in p["layout"] if l})
    platforms = sorted({x for p in patients for x in p["platform"] if x})
    claimed = {
        "layout": layouts[0] if len(layouts) == 1 else ("NA" if not layouts else "mixed"),
        "layouts": layouts,
        "platform": "; ".join(platforms),
        "selection": "",
    }
    # Sizes here are the ENA record's, which describe ENA's FASTQ. The route actually used may
    # carry different objects entirely - the AWS mirror serves a .sra of a different size - so this
    # is a budget estimate and is labelled as one. resolve_plan() below asks the real route.
    bytes_total = sum(p["bytes"] for p in patients)
    if not runs:
        raise SystemExit(f"{accession}: enumerated {len(patients)} patient(s) and no runs. "
                         "An empty plan is not a successful plan.")
    return patients, runs, claimed, bytes_total


def resolve_plan(runs: list[str], source_name: str) -> tuple[int, int, bool]:
    """Ask the route that will actually be used: (files, bytes, every_size_known).

    The record's figure and the route's can differ by gigabytes per run, so a limit checked against
    the wrong one is not a limit. Where a source will not state a size, that is reported rather than
    treated as zero.
    """
    files = total = 0
    all_known = True
    for run in runs:
        srcs = for_accession(run, prefer=source_name)
        if not srcs:
            all_known = False
            continue
        for rf in srcs[0].resolve(run):
            if not rf.url:
                continue
            files += 1
            if rf.bytes_expected:
                total += rf.bytes_expected
            else:
                all_known = False
    return files, total, all_known


def capability_gate(claimed: dict, caps: dict) -> tuple[bool, str]:
    """A study is runnable only if EVERY layout it contains is."""
    """Would the pipeline run this? Judged before a byte is moved, from the record's own claims -
    the data cannot be read until it is fetched, which is exactly the chicken-and-egg a probe
    exists to break. A probe's result for the same study is better evidence; this is the floor."""
    layouts = claimed.get("layouts") or [claimed.get("layout", "NA")]
    blockers, advisories = [], []
    for layout in layouts:
        a = assess(Observation(), {**claimed, "layout": layout}, caps,
                   layout_source=f"claimed by the record for {layout} samples; nothing fetched yet")
        blockers += a.blockers
        advisories += a.advisories
    if len(layouts) > 1:
        advisories.append(f"study mixes read layouts: {', '.join(layouts)}")
    if blockers:
        return False, "; ".join(dict.fromkeys(blockers))
    return True, "; ".join(dict.fromkeys(advisories)) if advisories else "no blockers"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--search", required=True)
    ap.add_argument("--study", help="study_key from the search's approved.tsv")
    ap.add_argument("--all", action="store_true",
                    help="every approved study in the search, in turn")
    ap.add_argument("--dest", help="where to write (default: the configured staging root)")
    ap.add_argument("--source", default=None, help=f"force a source (default: {DEFAULT_SOURCE})")
    ap.add_argument("--go", action="store_true", help="actually fetch; without it, plan and stop")
    ap.add_argument("--force", action="store_true",
                    help="fetch even where the pipeline could not run the data")
    ap.add_argument("--max-gb", type=float, default=0.0, help="refuse a plan larger than this")
    a = ap.parse_args()

    search_dir = Path(a.search) if Path(a.search).is_dir() else REPO / a.search
    rows = {r.get("study_key"): r for r in req.approved_rows(search_dir)}

    if not (a.study or a.all):
        raise SystemExit("Give --study KEY, or --all for every approved study.")

    if a.all:
        if not rows:
            print(f"No approved studies in {search_dir}/approved.tsv.")
            return 0
        print(f"{len(rows)} approved study/studies in {search_dir.name}\n")
        worst = 0
        for i, (key, row) in enumerate(sorted(rows.items()), 1):
            print(f"--- [{i}/{len(rows)}] {key}")
            worst = max(worst, fetch_one(row, key, search_dir, a))
            print()
        return worst

    row = rows.get(a.study)
    if row is None:
        raise SystemExit(
            f"{a.study} is not approved in {search_dir}/approved.tsv. "
            "A study is fetched only when a person marks it `yes`; the gate does not interpret.")
    return fetch_one(row, a.study, search_dir, a)


def fetch_one(row: dict, study_key: str, search_dir: Path, a) -> int:
    """One study, planned or fetched. Returns a shell-style status so a batch can report the worst.

    A batch keeps going after a refusal or a failure: one study the pipeline cannot run is not a
    reason to abandon the others, and stopping would hide the rest of the answer.
    """

    accession = (row.get("accession") or "").strip()
    source_name = a.source or (row.get("source") or "").strip() or DEFAULT_SOURCE
    patients, runs, claimed, bytes_total = plan_study(
        accession, (row.get("patient_regex") or "").strip() or None, source_name)

    caps = load_capabilities()
    runnable, why = capability_gate(claimed, caps)

    route_files, route_bytes, all_known = resolve_plan(runs, source_name)
    if route_files == 0:
        print(f"study      {study_key} ({accession})")
        print("No file is served for any run of this study by the chosen route.")
        return 1
    # The limit and the disk check are enforced against the route that will actually run.
    bytes_plan = route_bytes if route_bytes else bytes_total
    gb = bytes_plan / 1e9
    print(f"study      {study_key} ({accession})")
    print(f"patients   {len(patients)}   runs {len(runs)}   files {route_files}")
    print(f"size       {gb:.1f} GB via {source_name}"
          + ("" if all_known else "  (some sizes not stated; this is a floor)")
          + f"   [record states {bytes_total/1e9:.1f} GB]")
    print(f"source     {source_name}" + ("" if a.source else "  (default)"))
    print(f"claimed    layout={claimed['layout']} platform={claimed['platform'] or '?'}")
    print(f"pipeline   {'can run this' if runnable else 'CANNOT run this'}: {why}")

    if a.max_gb and gb > a.max_gb:
        print(f"\nplan is {gb:.1f} GB, over the --max-gb {a.max_gb} limit.")
        return 1

    if not runnable and not a.force:
        print("\nRefusing to fetch: the pipeline would not produce a result from this data.")
        print("Single-end samples in particular are prepared and then dropped with no error, so a")
        print("run over them reports success having analysed nothing.")
        print("Fix the workflow, or pass --force to fetch anyway with the reason recorded.")
        return 1

    if not a.go:
        print("\nPlan only. Re-run with --go to fetch.")
        return 0

    dest = (Path(a.dest).expanduser() / study_key if a.dest
            else req.work_dir_for(search_dir.name, study_key, "study"))
    dest.mkdir(parents=True, exist_ok=True)
    free = shutil.disk_usage(dest).free
    if free < bytes_plan * 1.1:
        print(f"\nonly {free/1e9:.1f} GB free where {gb*1.1:.1f} GB is needed.")
        return 1

    r = req.Request(search=search_dir.name, study_key=study_key, accession=accession, scope="study",
                    source_requested=source_name, approved_by=row.get("approved_by", "NA"),
                    approved_on=row.get("approved_on", "NA"), state="fetching",
                    started=req.now(), tmp_root=str(dest))
    if not runnable:
        r.note = f"FORCED past the capability gate: {why}"
    ledger = req.Ledger(r)

    ok = failed = skipped = 0
    for i, run in enumerate(runs, 1):
        candidates = for_accession(run, prefer=source_name)
        if not candidates:
            print(f"[{i}/{len(runs)}] {run}: no source serves this accession")
            failed += 1
            continue
        src = candidates[0]
        for rf in src.resolve(run):
            if not rf.url:
                continue
            if ledger.done(rf.name, dest):
                skipped += 1
                continue
            fr = src.fetch(rf, dest)
            ledger.record(study_key=study_key, accession=run, sample=run,
                          source=src.name, url=rf.url, result=fr)
            r.bytes_total += fr.bytes_got
            if fr.ok:
                ok += 1
                print(f"[{i}/{len(runs)}] {rf.name}  {fr.bytes_got/1e9:.2f} GB  "
                      f"{fr.throughput_mb_s} MB/s  {fr.checksum_status}")
            else:
                failed += 1
                print(f"[{i}/{len(runs)}] {rf.name}  FAILED: {fr.error[:90]}")
        ledger.save()

    r.files_ok, r.files_total = ok, ok + failed + skipped
    r.state = "fetched" if not failed else "failed"
    r.tmp_deleted = "no"            # a full fetch keeps its data; that is the point
    r.finished = req.now()
    ledger.save()
    r.save()

    print(f"\n{ok} fetched, {skipped} already present, {failed} failed -> {dest}")
    if source_name == "sra_aws":
        print("Delivered as .sra. Conversion to FASTQ is a separate step and is not run here;")
        print("it costs nothing in fidelity, verified against the same run fetched from ENA.")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
