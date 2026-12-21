#!/usr/bin/env python3
"""A request: the unit of download work, at either scope.

A probe of one patient and a fetch of a whole study are the same thing with a different `scope`, so
they share this record rather than growing two implementations that drift apart. The ledger is one
row per file, which is what makes a long fetch resumable: a run that dies halfway is restarted and
skips what already arrived and verified.

Nothing here downloads. `staging/probe.py` and `staging/fetch.py` drive it.

Files written, per request, under `requests/<search>/<study_key>/`:

    request.tsv   one row: what was asked for, and the state it reached
    ledger.tsv    one row per file: where it came from and what happened to it

Both are committed. **Neither holds data** - they hold accessions, sizes, checksums and verdicts.
"""
from __future__ import annotations

import csv
import datetime as dt
import os
from dataclasses import dataclass, field, asdict
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]

# The states a request passes through. A terminal state carries its reason in `note`.
STATES = ("approved", "planned", "fetching", "fetched", "validated", "cleaned",
          "failed", "unavailable", "refused")

LEDGER_COLUMNS = [
    "study_key", "accession", "sample", "file", "source", "url",
    "state", "bytes_expected", "bytes_got", "md5_published", "md5_computed",
    "checksum_status", "size_status", "content_check", "attempts", "seconds",
    "throughput_mb_s", "error", "updated",
]

REQUEST_COLUMNS = [
    "request_id", "search", "study_key", "accession", "scope", "source_requested",
    "state", "approved_by", "approved_on", "started", "finished",
    "files_total", "files_ok", "bytes_total", "tmp_root", "tmp_deleted", "bytes_deleted", "note",
]


def today() -> str:
    return dt.date.today().isoformat()


def now() -> str:
    return dt.datetime.now().replace(microsecond=0).isoformat()


@dataclass
class Request:
    search: str
    study_key: str
    accession: str
    scope: str = "patient"              # patient | study
    source_requested: str = ""          # blank: take the registry's preference order
    approved_by: str = "NA"
    approved_on: str = "NA"
    state: str = "approved"
    started: str = ""
    finished: str = ""
    files_total: int = 0
    files_ok: int = 0
    bytes_total: int = 0
    tmp_root: str = ""
    tmp_deleted: str = "no"
    bytes_deleted: int = 0
    note: str = ""

    @property
    def request_id(self) -> str:
        return f"{self.search}:{self.study_key}:{self.scope}"

    @property
    def dir(self) -> Path:
        # Scope is part of the identity. Without it a probe and a fetch of the same study shared one
        # ledger: the probe's cleanup deleted the fetch's data while the ledger still reported those
        # files complete, so a resumed fetch skipped re-downloading them. Silent data loss.
        return REPO / "requests" / self.search / self.study_key / self.scope

    def row(self) -> dict:
        d = asdict(self)
        d["request_id"] = self.request_id
        return {c: d.get(c, "") for c in REQUEST_COLUMNS}

    def save(self) -> Path:
        self.dir.mkdir(parents=True, exist_ok=True)
        p = self.dir / "request.tsv"
        with p.open("w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=REQUEST_COLUMNS, delimiter="\t")
            w.writeheader()
            w.writerow(self.row())
        return p


class Ledger:
    """One row per file. Append-only in spirit: a row is updated in place, never deleted, so a
    failed attempt stays visible rather than being tidied away."""

    def __init__(self, request: Request):
        self.path = request.dir / "ledger.tsv"
        self.rows: dict[str, dict] = {}
        if self.path.exists():
            with self.path.open(newline="") as fh:
                for r in csv.DictReader(fh, delimiter="\t"):
                    self.rows[r["file"]] = r

    def done(self, filename: str, dest: Path | None = None) -> bool:
        """True where this file already arrived AND is still there at the stated size.

        A remembered verdict is not evidence of a present file. The ledger once said `ok` for files
        a probe had since deleted, so a resumed fetch skipped them and produced a study with holes
        and no error. Reuse now requires a receipt: the file exists and its size matches what was
        recorded.
        """
        r = self.rows.get(filename)
        if not r or r.get("state") != "ok":
            return False
        if dest is None:
            return False          # no destination to check against is not a reason to trust the row
        f = Path(dest) / filename
        if not f.exists():
            r["state"] = "missing-at-destination"
            r["error"] = "recorded ok, but absent when checked; will be fetched again"
            return False
        try:
            recorded = int(r.get("bytes_got") or 0)
        except ValueError:
            recorded = 0
        if recorded and f.stat().st_size != recorded:
            r["state"] = "size-changed-at-destination"
            r["error"] = f"recorded {recorded} bytes, found {f.stat().st_size}; will be fetched again"
            return False
        return True

    def record(self, *, study_key, accession, sample, source, url, result) -> None:
        self.rows[result.name] = {
            "study_key": study_key, "accession": accession, "sample": sample,
            "file": result.name, "source": source, "url": url,
            "state": "ok" if result.ok else result.status,
            "bytes_expected": "", "bytes_got": result.bytes_got,
            "md5_published": result.md5_published or "",
            "md5_computed": result.md5_computed or "",
            "checksum_status": result.checksum_status,
            "size_status": result.size_status,
            "content_check": result.content_check,
            "attempts": result.attempts, "seconds": result.seconds,
            "throughput_mb_s": result.throughput_mb_s,
            "error": result.error, "updated": now(),
        }

    def save(self) -> Path:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=LEDGER_COLUMNS, delimiter="\t")
            w.writeheader()
            for name in sorted(self.rows):
                w.writerow({c: self.rows[name].get(c, "") for c in LEDGER_COLUMNS})
        return self.path


# ---- the approval gate --------------------------------------------------------------------------

def read_approved(search_dir: Path) -> list[dict]:
    """Rows of a search's approved.tsv, comments skipped.

    A study absent from this file, or present with anything but `yes`, is REFUSED. The gate does not
    interpret: `maybe`, blank and a missing row all mean no. Nothing is fetched on an inference.
    """
    p = Path(search_dir) / "approved.tsv"
    if not p.exists():
        raise FileNotFoundError(
            f"No {p}. A search has no approved studies until a person writes them there.")
    lines = [l for l in p.read_text().splitlines() if l.strip() and not l.startswith("#")]
    return list(csv.DictReader(lines, delimiter="\t"))


def approved_rows(search_dir: Path) -> list[dict]:
    return [r for r in read_approved(search_dir) if (r.get("approved") or "").strip().lower() == "yes"]


# ---- where working data goes ---------------------------------------------------------------------

def config_value(key: str) -> str:
    cfg = REPO / "search" / "config.sh"
    if not cfg.exists():
        return ""
    for line in cfg.read_text().splitlines():
        line = line.strip()
        if line.startswith(f"{key}=") and not line.startswith("#"):
            return line.split("=", 1)[1].strip().strip('"').strip("'")
    return ""


def work_dir_for(search: str, study_key: str, scope: str) -> Path:
    """Where a request's data goes. Scoped, so a probe's disposable copy and a fetch's kept data
    can never be the same directory."""
    root = tmp_root_for(search)
    return root / ("probe" if scope == "patient" else "fetch") / study_key


def tmp_root_for(search: str) -> Path:
    """STAGING_TMP_ROOT, else a sibling of the repository: ../tmp_<search>.

    Outside the repository by default and by preference: this repository is public, and reads that
    may be controlled-access have no business inside it even for the minutes a probe runs.
    """
    configured = config_value("STAGING_TMP_ROOT")
    if configured:
        return Path(os.path.expanduser(configured)) / search
    return REPO.parent / f"tmp_{search}"
