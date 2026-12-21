#!/usr/bin/env python3
"""Probe approved studies: fetch one patient's data, see whether the pipeline could run it, delete.

    python3 staging/probe.py --search searches/<dir> [--study KEY] [--keep] [--dry-run]

For every study in that search's `approved.tsv` marked `approved = yes`:

  1. pick one sample, preferring one carrying the most data types
  2. take ALL of that sample's runs - a sample can hold several, and one project met eight per
     sample that had to be merged
  3. fetch through the best source that serves it, verifying size, checksum and content
  4. read the data and compare it with what the record claimed
  5. assess it against the capability matrix
  6. write the result row and a short report
  7. DELETE the working data, recording the bytes removed

Step 7 runs whatever happened in 1-6. A probe that leaves data behind has failed its contract, and
the data may be material this repository must never hold.

`--keep` suspends step 7 for debugging a single study. It prints where the data is and that it is
the caller's to remove. It is not for routine use.
"""
from __future__ import annotations

import argparse
import csv
import shutil
import sys
import traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from staging import request as req
from staging.inspect_data import assess, load_capabilities, observe
from staging.sources.registry import DECLARED_NOT_IMPLEMENTED, enumerator_for, for_accession

REPO = Path(__file__).resolve().parents[1]

RESULT_COLUMNS = [
    "study_key", "accession", "sample", "source", "date",
    "files_expected", "files_fetched", "bytes", "seconds", "throughput_mb_s",
    "checksum_status", "content_check",
    "claimed_layout", "observed_layout", "claimed_platform", "claimed_selection",
    "read_len_mean", "read_len_min", "read_len_max",
    "conversion_required", "pipeline_verdict", "blocking_reason",
    "tmp_deleted", "bytes_deleted",
]


def pick_sample(samples: list[dict]) -> dict | None:
    """One sample, preferring the richest: most library strategies, then most data.

    Probing the richest sample is deliberate. A study's thinnest sample can pass every check and
    tell you nothing about the data you actually want.
    """
    if not samples:
        return None
    return sorted(samples, key=lambda s: (len(s.get("strategies") or []), s.get("bytes", 0)),
                  reverse=True)[0]


def dir_bytes(path: Path) -> int:
    return sum(p.stat().st_size for p in path.rglob("*") if p.is_file())


def probe_study(row: dict, search_name: str, caps: dict, keep: bool, dry_run: bool) -> dict:
    study_key = row.get("study_key") or row.get("accession")
    accession = (row.get("accession") or "").strip()
    forced = (row.get("source") or "").strip()

    result = {c: "" for c in RESULT_COLUMNS}
    result.update(study_key=study_key, accession=accession, date=req.today(),
                  files_expected=0, files_fetched=0, bytes=0, seconds=0, throughput_mb_s=0,
                  tmp_deleted="no", bytes_deleted=0, blocking_reason="NA",
                  pipeline_verdict="fetch-failed")

    sources = for_accession(accession, prefer=forced or None)
    if not sources:
        known = next((k for k in DECLARED_NOT_IMPLEMENTED if k in accession.lower()), None)
        result["pipeline_verdict"] = "not-implemented" if known else "unreachable"
        result["blocking_reason"] = (DECLARED_NOT_IMPLEMENTED.get(known)
                                     if known else "no implemented source serves this accession")
        return result

    enumerator = enumerator_for(accession)
    # `patient_regex` in approved.tsv names how this study's sample aliases encode a patient; its
    # first capture group is the patient key. Without it each library stands alone, and the probe
    # fetches one library rather than one patient - which it says, instead of pretending otherwise.
    patient_regex = (row.get("patient_regex") or "").strip() or None
    samples = enumerator.enumerate_patients(accession, patient_regex) if enumerator else []
    sample = pick_sample(samples)
    if sample is None:
        result["blocking_reason"] = "no samples could be enumerated for this accession"
        return result

    result["sample"] = sample["sample"]
    runs = sample["runs"]
    if not sample.get("grouped", False):
        result["blocking_reason"] = ("no patient_regex for this study: one library was probed, "
                                     "not one patient")

    r = req.Request(search=search_name, study_key=study_key, accession=accession,
                    scope="patient", source_requested=forced,
                    approved_by=row.get("approved_by", "NA"),
                    approved_on=row.get("approved_on", "NA"),
                    state="planned", started=req.now())
    tmp = req.work_dir_for(search_name, study_key, "patient")
    r.tmp_root = str(tmp)
    ledger = req.Ledger(r)

    if dry_run:
        what = "patient" if sample.get("grouped") else "library (no patient_regex)"
        print(f"  would probe {what} {sample['sample']}: {len(runs)} run(s), "
              f"{sample['bytes']/1e9:.1f} GB, {'+'.join(sample.get('strategies') or [])} "
              f"via {sources[0].name}")
        result["pipeline_verdict"] = "dry-run"
        return result

    fetched: list[Path] = []
    kind = "fastq"
    try:
        r.state = "fetching"
        for run in runs:
            src = for_accession(run, prefer=forced or None)[0]
            kind = src.capabilities().delivers
            result["source"] = src.name
            for rf in src.resolve(run):
                if not rf.url:
                    continue
                result["files_expected"] += 1
                result.setdefault("_claimed", {})
                result["claimed_layout"] = rf.claimed_layout or result["claimed_layout"] or "NA"
                result["claimed_platform"] = rf.claimed_platform or result["claimed_platform"]
                result["claimed_selection"] = rf.claimed_selection or result["claimed_selection"]
                if ledger.done(rf.name, tmp):
                    continue
                fr = src.fetch(rf, tmp)
                ledger.record(study_key=study_key, accession=run, sample=sample["sample"],
                              source=src.name, url=rf.url, result=fr)
                result["seconds"] = round(result["seconds"] + fr.seconds, 1)
                result["bytes"] += fr.bytes_got
                result["checksum_status"] = fr.checksum_status
                result["content_check"] = fr.content_check
                if fr.ok:
                    result["files_fetched"] += 1
                    fetched.append(Path(fr.path))
                else:
                    result["blocking_reason"] = fr.error or "fetch failed"

        if result["seconds"]:
            result["throughput_mb_s"] = round(result["bytes"] / 1048576 / result["seconds"], 2)

        complete = (result["files_fetched"] > 0
                    and result["files_fetched"] == result["files_expected"])
        if result["files_fetched"] and not complete:
            # Assessing a partial fetch and calling it ready is how a study with missing mates or a
            # failed run looks runnable. Say what happened instead.
            result["pipeline_verdict"] = "fetch-failed"
            result["blocking_reason"] = (
                f"only {result['files_fetched']} of {result['files_expected']} files arrived; "
                "the sample was not assessed because it is incomplete"
                + (f". First error: {result['blocking_reason']}" if result["blocking_reason"] not in ("", "NA") else ""))
            r.state = "failed"
        elif complete:
            r.state = "fetched"
            obs = observe(fetched, kind)
            result.update(
                observed_layout=obs.layout,
                read_len_mean=obs.read_len_mean if obs.read_len_mean is not None else "",
                read_len_min=obs.read_len_min if obs.read_len_min is not None else "",
                read_len_max=obs.read_len_max if obs.read_len_max is not None else "",
                conversion_required="yes" if obs.conversion_required else "no",
            )
            a = assess(obs, {"layout": result["claimed_layout"],
                             "platform": result["claimed_platform"],
                             "selection": result["claimed_selection"]}, caps)
            result["pipeline_verdict"] = a.verdict
            notes = a.blockers + [f"advisory: {x}" for x in a.advisories]
            result["blocking_reason"] = "; ".join(notes) if notes else "NA"
            r.state = "validated"
    except Exception as e:                                  # a probe reports, it does not crash a sweep
        result["blocking_reason"] = f"{type(e).__name__}: {e}"
        r.note = traceback.format_exc(limit=2)
        r.state = "failed"
    finally:
        r.files_total = result["files_expected"]
        r.files_ok = result["files_fetched"]
        r.bytes_total = result["bytes"]
        if tmp.exists():
            if keep:
                print(f"  --keep: data left at {tmp} ({dir_bytes(tmp)/1e9:.2f} GB); "
                      "it is yours to remove")
                r.tmp_deleted = "no"
            elif "/probe/" not in str(tmp):
                # A probe deletes only its own scoped working directory. Refusing anything else is
                # cheap insurance against a path change turning cleanup into data loss.
                print(f"  refusing to delete {tmp}: not a probe working directory")
                r.tmp_deleted = "no"
            else:
                n = dir_bytes(tmp)
                shutil.rmtree(tmp, ignore_errors=True)
                r.tmp_deleted = "yes" if not tmp.exists() else "no"
                r.bytes_deleted = n
                result["tmp_deleted"], result["bytes_deleted"] = r.tmp_deleted, n
                if r.state == "validated":
                    r.state = "cleaned"
        r.finished = req.now()
        ledger.save()
        r.save()

    result.pop("_claimed", None)
    return result


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--search", required=True, help="a search directory, e.g. searches/2026-12-17_public_mpe")
    ap.add_argument("--study", help="probe only this study_key")
    ap.add_argument("--keep", action="store_true", help="do not delete the working data (debugging only)")
    ap.add_argument("--dry-run", action="store_true", help="say what would be fetched; fetch nothing")
    a = ap.parse_args()

    search_dir = Path(a.search)
    if not search_dir.is_dir():
        search_dir = REPO / a.search
    search_name = search_dir.name

    rows = req.approved_rows(search_dir)
    if a.study:
        rows = [r for r in rows if r.get("study_key") == a.study]
    if not rows:
        print(f"No approved studies in {search_dir}/approved.tsv."
              " A study is probed only when a person marks it `yes`.")
        return 0

    caps = load_capabilities()
    print(f"{len(rows)} approved study/studies in {search_name}")
    results = []
    for row in rows:
        print(f"- {row.get('study_key')} ({row.get('accession')})")
        results.append(probe_study(row, search_name, caps, a.keep, a.dry_run))

    if a.dry_run:
        # A dry run must not leave a results file behind: a table of "dry-run" rows beside real
        # ones would be read as results by anyone who did not watch it being made.
        print("\ndry run: nothing fetched, no results file written")
        return 0

    out = search_dir / "probe_results.tsv"
    with out.open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=RESULT_COLUMNS, delimiter="\t", extrasaction="ignore")
        w.writeheader()
        for r in results:
            w.writerow({c: r.get(c, "") for c in RESULT_COLUMNS})
    print(f"\nwrote {out}")
    for r in results:
        print(f"  {r['study_key']:20} {r['pipeline_verdict']:16} {r.get('blocking_reason','')[:80]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
