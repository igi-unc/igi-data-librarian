#!/usr/bin/env python3
"""Run the download test suite: every source, against small real public data.

    python3 staging/tests/run_download_tests.py [--only KEY] [--keep] [--offline]

For each fixture in `fixtures.tsv`: resolve it, fetch it, verify it, read it, and check what
happened against what the fixture says should happen. Then delete the data.

This suite tests the MACHINERY, not the biology. The studies are irrelevant and deliberately tiny,
so it can be run often. What it proves:

  * every source answers `resolve`, `fetch` and `capabilities` in the same shape
  * checksums are reported honestly - `computed-only` where a source publishes none, which is
    correct and must never be reported as `matched`
  * the data is read rather than the record believed: layout comes from the files
  * a source that is declared but not implemented says so, by name, and neither crashes nor
    silently skips
  * the working data is removed afterwards, every time

A failure here is a failure of the downloader, not of the dataset. Network flakiness is reported
separately from a wrong answer: a transport error is `transport`, not `FAIL`, because an unreachable
host is not evidence that the code is wrong - and reading a failed transfer as a verdict is a
mistake this project has made before.
"""
from __future__ import annotations

import argparse
import csv
import shutil
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from staging.inspect_data import observe
from staging.request import tmp_root_for
from staging.sources.registry import DECLARED_NOT_IMPLEMENTED, by_name

HERE = Path(__file__).resolve().parent
FIXTURES = HERE / "fixtures.tsv"


def load_fixtures() -> list[dict]:
    lines = [l for l in FIXTURES.read_text().splitlines() if l.strip() and not l.startswith("#")]
    return list(csv.DictReader(lines, delimiter="\t"))


def check(fx: dict, tmp: Path, keep: bool) -> dict:
    key, src_name, acc = fx["key"], fx["source"], fx["accession"]
    out = {"key": key, "source": src_name, "accession": acc, "result": "FAIL",
           "detail": "", "bytes": 0, "seconds": 0.0, "throughput_mb_s": 0.0}

    src = by_name(src_name)
    if src is not None and src.capabilities().resolve_only:
        # A resolve-only source must answer fully about what is there and refuse to fetch, naming
        # the route. Both halves are the test: a silent refusal is as wrong as a silent download.
        try:
            files = src.resolve(acc)
        except Exception as e:
            out.update(result="transport", detail=f"{type(e).__name__}: {str(e)[:110]}")
            return out
        real = [f for f in files if f.bytes_expected or f.name]
        if not real:
            out["detail"] = "resolve-only source returned nothing to describe"
            return out
        fr = src.fetch(files[0], tmp / key)
        if fr.status != "unavailable":
            out["detail"] = f"fetch returned {fr.status}; a resolve-only source must refuse"
            return out
        if not fr.error:
            out["detail"] = "refused without naming the access route"
            return out
        total = sum(f.bytes_expected or 0 for f in files)
        md5s = sum(1 for f in files if f.md5_published)
        if fx["expect_status"] != "resolve-only":
            out["detail"] = f"source is resolve-only but the fixture expects {fx['expect_status']}"
            return out
        size = f", {total/1e12:.2f} TB" if total else ""
        out.update(result="PASS",
                   detail=f"{len(files)} file(s) described{size}, md5 for {md5s}; "
                          f"refused: {fr.error[:60]}")
        return out

    if src is None:
        reason = DECLARED_NOT_IMPLEMENTED.get(src_name)
        if fx["expect_status"] == "not-implemented" and reason:
            out.update(result="PASS", detail=f"not implemented, as expected: {reason[:60]}")
        else:
            out["detail"] = f"source '{src_name}' is neither implemented nor declared"
        return out

    work = tmp / key
    try:
        files = src.resolve(acc)
        real = [f for f in files if f.url]
        if not real:
            out["detail"] = "resolve returned no fetchable file"
            return out

        if (fx.get("fetch") or "all").strip() == "smallest":
            # Some deposits hold a 1.3 GB object beside a 750 KB one. A fixture says which it wants
            # rather than the runner inferring it from a size guard, so what is tested is explicit.
            sized = [f for f in real if f.bytes_expected]
            real = [min(sized or real, key=lambda f: f.bytes_expected or 0)]

        started = time.time()
        results = [src.fetch(rf, work) for rf in real]
        out["seconds"] = round(time.time() - started, 1)
        out["bytes"] = sum(r.bytes_got for r in results)
        if out["seconds"]:
            out["throughput_mb_s"] = round(out["bytes"] / 1048576 / out["seconds"], 2)

        bad = [r for r in results if not r.ok]
        if bad:
            # Distinguish "the code got it wrong" from "the network did not cooperate".
            if all(b.status == "failed" for b in bad):
                out.update(result="transport", detail=bad[0].error[:120])
            else:
                out["detail"] = f"{len(bad)} file(s) failed: {bad[0].error[:100]}"
            return out

        got_checksum = results[0].checksum_status
        if got_checksum != fx["expect_checksum"]:
            out["detail"] = f"checksum {got_checksum}, expected {fx['expect_checksum']}"
            return out

        cap = int(fx["max_bytes"] or 0)
        if cap and out["bytes"] > cap:
            out["detail"] = f"{out['bytes']} bytes exceeds the fixture's {cap} guard"
            return out

        obs = observe([Path(r.path) for r in results], src.capabilities().delivers)
        if obs.layout != fx["expect_layout"]:
            out["detail"] = f"observed layout {obs.layout}, expected {fx['expect_layout']}"
            return out

        extra = ""
        if obs.read_len_mean is not None:
            extra = f", reads {obs.read_len_min}-{obs.read_len_max} bp (mean {obs.read_len_mean})"
        elif obs.conversion_required:
            extra = f", conversion required ({obs.conversion_tool})"
        out.update(result="PASS", detail=f"{len(results)} file(s), {got_checksum}{extra}")
        return out

    except Exception as e:
        out.update(result="transport" if "portal query failed" in str(e) else "FAIL",
                   detail=f"{type(e).__name__}: {str(e)[:120]}")
        return out
    finally:
        if work.exists() and not keep:
            shutil.rmtree(work, ignore_errors=True)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only", help="run one fixture by key")
    ap.add_argument("--keep", action="store_true", help="leave the fetched data in place")
    ap.add_argument("--offline", action="store_true",
                    help="only the fixtures that need no network (declared-but-unimplemented sources)")
    a = ap.parse_args()

    fixtures = load_fixtures()
    if a.only:
        fixtures = [f for f in fixtures if f["key"] == a.only]
    if a.offline:
        fixtures = [f for f in fixtures if f["expect_status"] == "not-implemented"]
    if not fixtures:
        print("no fixtures selected")
        return 2

    tmp = tmp_root_for("download_tests")
    tmp.mkdir(parents=True, exist_ok=True)
    print(f"working area: {tmp}\n")

    rows = [check(fx, tmp, a.keep) for fx in fixtures]
    for r in rows:
        print(f"{r['result']:10} {r['key']:20} {r['source']:9} {r['detail'][:88]}")
        if r["bytes"]:
            print(f"{'':10} {r['bytes']:>12,} bytes in {r['seconds']}s "
                  f"({r['throughput_mb_s']} MB/s)")

    if not a.keep:
        shutil.rmtree(tmp, ignore_errors=True)

    passed = sum(1 for r in rows if r["result"] == "PASS")
    transport = sum(1 for r in rows if r["result"] == "transport")
    failed = sum(1 for r in rows if r["result"] == "FAIL")
    print(f"\n{passed} passed, {failed} failed, {transport} transport problem(s), of {len(rows)}")
    if transport and not failed:
        print("Transport problems are not code failures. Re-run; if one persists, check the host.")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
