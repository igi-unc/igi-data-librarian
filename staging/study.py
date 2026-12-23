#!/usr/bin/env python3
"""One study, by accession. For when you already know what you are looking for.

    python3 staging/study.py describe PRJNA339503
    python3 staging/study.py probe    PRJNA339503 [--samples A;B;C] [--source ena]
    python3 staging/study.py fetch    PRJNA339503 --go [--dest DIR]

A search exists to find studies nobody knew about. When someone already has an accession, all that
machinery — agents, axes, prompts, merging, cataloguing — is overhead between them and the question
"what does this study actually have, and can we use it?". This is that question, directly.

It is **not a second implementation**. Every verb calls `staging/orchestrator.run_study`, the same
function `probe.py` and `fetch.py` drive; the verbs differ only in the `Policy` they pass. The one
thing a search provides that an accession does not is a row from an approval sheet, so this writes
one.

    describe   enumerate, resolve the real route, run the capability gate. No transfer, no cost.
    probe      fetch one patient, verify it, read it where the format allows, delete it.
    fetch      the whole study, kept.

**Why it writes an approval sheet instead of skipping the gate.** A person typing an accession is
plainly approving it, so the gate looks like ceremony. It is not: the sheet is also the record of
who asked for what and when, `fetch` at study scope can be hundreds of gigabytes, and every step
after it — the store, the ledger, resume-by-receipt, the cleanup contract — already reads that row.
Generating it costs one file and leaves exactly one code path instead of two that drift.

Work lands in `searches/adhoc/<accession>/`, so its outputs sit where every other search's do.
"""
from __future__ import annotations

import argparse
import csv
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from staging.catalog import APPROVED_COLUMNS, fetchability
from staging.orchestrator import Policy, RESULT_COLUMNS, outcome_row, run_study
from staging.sources.registry import DECLARED_NOT_IMPLEMENTED, enumerator_for, for_accession

REPO = Path(__file__).resolve().parents[1]
ADHOC = REPO / "searches" / "adhoc"


def sheet_for(accession: str, *, who: str, source: str, patient_regex: str,
              samples: str, scope: str) -> tuple[Path, dict]:
    """The one-row approval sheet this study is acted on through.

    Re-running keeps what is already there: a sheet edited by hand after the first call is not
    silently rewritten by the second.
    """
    d = ADHOC / accession
    d.mkdir(parents=True, exist_ok=True)
    p = d / "approved.tsv"

    existing = {}
    if p.exists():
        lines = [l for l in p.read_text().splitlines() if l.strip() and not l.startswith("#")]
        for r in csv.DictReader(lines, delimiter="\t"):
            existing = r
            break

    row = {
        "study_key": accession,
        "accession": accession,
        "approved": "yes",
        "scope": scope,
        "source": source or existing.get("source", ""),
        "patient_regex": patient_regex or existing.get("patient_regex", ""),
        "samples": samples or existing.get("samples", ""),
        "approved_by": existing.get("approved_by") or who,
        "approved_on": existing.get("approved_on") or date.today().isoformat(),
        "note": existing.get("note") or "named directly by accession, not found by a search",
    }
    # Which values came from the sheet rather than this invocation. The sheet is kept so a hand
    # edit survives a re-run - but a route chosen once for one call then applied silently to the
    # next is a surprise, so it is reported rather than hidden.
    inherited = [k for k in ("source", "patient_regex", "samples")
                 if not locals().get(k) and existing.get(k)]

    with p.open("w", newline="") as fh:
        fh.write("# One study, named directly by accession rather than found by a search.\n"
                 "# Written by staging/study.py. Everything downstream reads this row exactly as it\n"
                 "# reads a search's, so there is one code path rather than two.\n")
        w = csv.DictWriter(fh, fieldnames=APPROVED_COLUMNS, delimiter="\t")
        w.writeheader()
        w.writerow(row)
    return p, row, inherited


def show_routes(accession: str) -> None:
    srcs = for_accession(accession)
    if not srcs:
        known = next((k for k in DECLARED_NOT_IMPLEMENTED if k in accession.lower()), None)
        print(f"route      none — {DECLARED_NOT_IMPLEMENTED.get(known, 'no source serves this accession')}")
        return
    verdict, source, _ = fetchability([accession])
    names = ", ".join(s.name + ("*" if s.capabilities().resolve_only else "") for s in srcs)
    print(f"route      {names}   (* = describes but cannot fetch)")
    print(f"fetchable  {verdict} via {source or 'NA'}")
    e = enumerator_for(accession)
    if e:
        print(f"enumerator {e.name}")
    else:
        print("enumerator none — patients cannot be listed; the study is described from its "
              "file manifest instead")


def report(o, verb: str) -> None:
    print(f"study      {o.study_key}")
    if o.status == "unreachable":
        print(f"           {o.blocking_reason}")
        return
    if o.patients:
        print(f"patients   {o.patients}   runs {o.runs}   files {o.files_expected}")
    else:
        print(f"files      {o.files_expected}   (patients not listed by this source)")
    if o.bytes_planned:
        print(f"size       {o.bytes_planned/1e9:.2f} GB via {o.source}"
              + ("" if o.sizes_all_known else "   (some sizes not stated; a floor)"))
    if o.claimed.get("layout", "NA") not in ("NA", "", None) or o.claimed.get("platform"):
        print(f"claimed    layout={o.claimed.get('layout','?')} "
              f"platform={o.claimed.get('platform') or '?'}")
    planned = o.status == "planned"
    refused = o.status == "refused"
    if o.observed_layout != "NA":
        extra = (f", reads {o.read_len_min}-{o.read_len_max} bp" if o.read_len_min else "")
        print(f"observed   layout={o.observed_layout}{extra}")
    elif verb != "describe" and not (planned or refused):
        print("observed   nothing read"
              + ("  (delivered format needs conversion first)" if o.conversion_required else ""))
    print(f"pipeline   {o.pipeline_verdict}: {o.blocking_reason}")
    if verb == "describe":
        if o.patients:
            print("\nEverything above about layout and platform is what the RECORD claims. Only "
                  "`probe`\nreads the data, and only through a source that delivers FASTQ.")
        else:
            print("\nThis is the file manifest, which is public. The data is not: see the route "
                  "above\nfor what obtaining it would require.")
    elif refused:
        print(f"\nRefused: {o.blocking_reason}")
    elif planned:
        # Transfer stats for a run that deliberately transferred nothing read as a failure:
        # "0/19 file(s), 0.00 GB" is the correct outcome of a plan and the wrong thing to print.
        print(f"\nwould fetch {o.files_expected} file(s), {o.bytes_planned/1e9:.2f} GB")
    else:
        print(f"\n{o.files_fetched}/{o.files_expected} file(s), {o.bytes_got/1e9:.2f} GB "
              f"at {o.throughput_mb_s} MB/s, checksum {o.checksum_status}")
        if o.data_deleted:
            print(f"deleted    {o.bytes_deleted/1e9:.2f} GB")
        if o.note:
            print(f"note       {o.note[:200]}")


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
    ap.add_argument("verb", choices=("describe", "probe", "fetch"))
    ap.add_argument("accession")
    ap.add_argument("--samples", default="",
                    help="semicolon-separated sample names to treat as ONE patient, for a study "
                         "whose grouping lives in its paper rather than its sample names")
    ap.add_argument("--patient-regex", default="",
                    help="how this study's sample names encode a patient; first capture group wins")
    ap.add_argument("--source", default="", help="force a source rather than the preference order")
    ap.add_argument("--dest", help="where fetch writes (default: the configured staging root)")
    ap.add_argument("--go", action="store_true", help="fetch: actually transfer, rather than plan")
    ap.add_argument("--force", action="store_true",
                    help="fetch: transfer even where the pipeline could not run the data")
    ap.add_argument("--max-gb", type=float, default=0.0, help="refuse a plan larger than this")
    ap.add_argument("--by", default="", help="who is asking, recorded in the approval sheet")
    a = ap.parse_args()

    accession = a.accession.strip()
    scope = "patient" if a.verb == "probe" else "study"
    sheet, row, inherited = sheet_for(accession, who=a.by or "unnamed", source=a.source,
                                      patient_regex=a.patient_regex, samples=a.samples, scope=scope)
    if inherited:
        print(f"note       reusing from {sheet.name}: "
              + ", ".join(f"{k}={row[k]!r}" for k in inherited)
              + "\n           pass the flag explicitly to override, or edit that file")

    show_routes(accession)
    print()

    if a.verb == "describe":
        policy = Policy.describe(source=a.source or None)
    elif a.verb == "probe":
        policy = Policy.probe(source=a.source or None, max_gb=a.max_gb)
    else:
        policy = Policy.fetch(source=a.source or None, max_gb=a.max_gb, force=a.force,
                              plan_only=not a.go,
                              dest=_dest(a.dest))

    outcome = run_study(row, f"adhoc_{accession}", policy)
    report(outcome, a.verb)

    if a.verb == "fetch" and not a.go:
        print("\nPlan only. Re-run with --go to transfer.")
    if a.verb != "describe" and outcome.status != "planned":
        out = sheet.parent / f"{a.verb}_results.tsv"
        with out.open("w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=RESULT_COLUMNS, delimiter="\t", extrasaction="ignore")
            w.writeheader()
            w.writerow(outcome_row(outcome))
        print(f"\nwrote {out}")
        print(f"approval recorded in {sheet}")

    return 0 if outcome.status in ("ok", "planned") else 1


if __name__ == "__main__":
    sys.exit(main())
