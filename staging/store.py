#!/usr/bin/env python3
"""The service's store: jobs and their files, in SQLite.

Chosen over flat files after review. The previous `Request` + `Ledger` pair held useful fields but
was not a job runtime: state was written only at the end, ledgers were rewritten whole, and there
was no way to ask "what is running?" without opening files a caller should not have to know about.
A web request cannot wait for a fetch that takes days, so status has to be pollable, and a worker
that dies has to be distinguishable from one that is merely slow. That needs transactions, a
durable claim and a heartbeat.

TSV remains the interchange and inspection format — `export_tsv()` writes it — but it is no longer
the authority.

**The database lives outside the repository.** It records destinations, which are filesystem paths,
and this repository is public. `STORE_PATH` in `search/config.sh` names it; the default is a sibling
of the checkout.

Identity, which the review was specific about:

  * a **job id** is opaque and per invocation. Two probes of one study are two jobs. Deriving an id
    from (search, study) meant a probe and a fetch shared a record and the probe's cleanup deleted
    the fetch's data while its rows still read complete.
  * a **file** is keyed by job and by the name the route serves it under, and carries the remote
    identity it came from, so reuse can be checked against a destination rather than remembered.
"""
from __future__ import annotations

import os
import socket
import sqlite3
import threading
import time
import uuid
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]

SCHEMA_VERSION = 1

SCHEMA = """
CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);

CREATE TABLE IF NOT EXISTS jobs (
    job_id        TEXT PRIMARY KEY,
    kind          TEXT NOT NULL,              -- probe | fetch | search
    state         TEXT NOT NULL,              -- queued running done failed refused cancelled
    search        TEXT NOT NULL,
    study_key     TEXT NOT NULL,
    accession     TEXT NOT NULL,
    scope         TEXT NOT NULL,              -- patient | study
    source        TEXT,
    destination   TEXT,
    approved_by   TEXT,
    approved_on   TEXT,
    created       TEXT NOT NULL,
    started       TEXT,
    heartbeat     TEXT,
    finished      TEXT,
    worker        TEXT,
    files_total   INTEGER NOT NULL DEFAULT 0,
    files_ok      INTEGER NOT NULL DEFAULT 0,
    bytes_total   INTEGER NOT NULL DEFAULT 0,
    note          TEXT NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS jobs_by_state ON jobs(state, kind);
CREATE INDEX IF NOT EXISTS jobs_by_study ON jobs(search, study_key);

CREATE TABLE IF NOT EXISTS files (
    job_id         TEXT NOT NULL REFERENCES jobs(job_id) ON DELETE CASCADE,
    name           TEXT NOT NULL,
    accession      TEXT NOT NULL,
    sample         TEXT,
    source         TEXT NOT NULL,
    url            TEXT NOT NULL,
    state          TEXT NOT NULL,             -- ok failed unavailable skipped missing-at-destination
    bytes_expected INTEGER,
    bytes_got      INTEGER NOT NULL DEFAULT 0,
    md5_published  TEXT,
    md5_computed   TEXT,
    checksum_status TEXT,
    size_status     TEXT,
    content_check   TEXT,
    attempts        INTEGER NOT NULL DEFAULT 0,
    seconds         REAL NOT NULL DEFAULT 0,
    throughput_mb_s REAL NOT NULL DEFAULT 0,
    error           TEXT NOT NULL DEFAULT '',
    updated         TEXT NOT NULL,
    PRIMARY KEY (job_id, name)
);

-- Every attempt, not only the latest state. A failure that is later retried successfully still
-- happened, and hiding it loses the evidence that a route is unreliable.
CREATE TABLE IF NOT EXISTS attempts (
    job_id    TEXT NOT NULL,
    name      TEXT NOT NULL,
    at        TEXT NOT NULL,
    state     TEXT NOT NULL,
    bytes_got INTEGER NOT NULL DEFAULT 0,
    seconds   REAL NOT NULL DEFAULT 0,
    error     TEXT NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS attempts_by_file ON attempts(job_id, name);
"""

# A job whose heartbeat is older than this is presumed dead and may be reclaimed.
STALE_AFTER_S = 900


def now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def config_value(key: str) -> str:
    cfg = REPO / "search" / "config.sh"
    if not cfg.exists():
        return ""
    for line in cfg.read_text().splitlines():
        line = line.strip()
        if line.startswith(f"{key}=") and not line.startswith("#"):
            return line.split("=", 1)[1].strip().strip('"').strip("'")
    return ""


def store_path() -> Path:
    configured = config_value("STORE_PATH")
    if configured:
        return Path(os.path.expanduser(configured))
    return REPO.parent / "librarian_store.sqlite"


class Store:
    def __init__(self, path: Path | None = None):
        self.path = Path(path) if path else store_path()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(self.path, timeout=30, isolation_level=None)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA journal_mode=WAL")      # concurrent readers during a long fetch
        self._conn.execute("PRAGMA foreign_keys=ON")
        self._conn.executescript(SCHEMA)
        self._conn.execute("INSERT OR IGNORE INTO meta(key,value) VALUES('schema_version',?)",
                           (str(SCHEMA_VERSION),))

    # ---- transactions ----------------------------------------------------------------------------

    @contextmanager
    def tx(self):
        self._conn.execute("BEGIN IMMEDIATE")
        try:
            yield self._conn
            self._conn.execute("COMMIT")
        except Exception:
            self._conn.execute("ROLLBACK")
            raise

    # ---- jobs ------------------------------------------------------------------------------------

    def create_job(self, *, kind: str, search: str, study_key: str, accession: str,
                   scope: str, source: str = "", destination: str = "",
                   approved_by: str = "NA", approved_on: str = "NA") -> str:
        job_id = f"{kind}-{uuid.uuid4().hex[:12]}"
        with self.tx() as c:
            c.execute(
                "INSERT INTO jobs(job_id,kind,state,search,study_key,accession,scope,source,"
                "destination,approved_by,approved_on,created) "
                "VALUES(?,?,'queued',?,?,?,?,?,?,?,?,?)",
                (job_id, kind, search, study_key, accession, scope, source, destination,
                 approved_by, approved_on, now()))
        return job_id

    def claim(self, job_id: str) -> bool:
        """Take ownership. False if another live worker holds it — the guard against two workers
        writing one destination."""
        worker = f"{socket.gethostname()}:{os.getpid()}"
        cutoff = time.time() - STALE_AFTER_S
        with self.tx() as c:
            row = c.execute("SELECT state, heartbeat, worker FROM jobs WHERE job_id=?",
                            (job_id,)).fetchone()
            if row is None:
                return False
            if row["state"] == "running" and row["heartbeat"]:
                try:
                    beat = datetime.fromisoformat(row["heartbeat"]).timestamp()
                except ValueError:
                    beat = 0
                if beat > cutoff and row["worker"] != worker:
                    return False
            c.execute("UPDATE jobs SET state='running', started=COALESCE(started,?), "
                      "heartbeat=?, worker=? WHERE job_id=?", (now(), now(), worker, job_id))
        return True

    def heartbeat(self, job_id: str) -> None:
        self._conn.execute("UPDATE jobs SET heartbeat=? WHERE job_id=?", (now(), job_id))

    @contextmanager
    def beating(self, job_id: str, every_s: int = 60):
        """Keep a job's heartbeat fresh for as long as this block runs.

        Beating only between files was wrong: one legitimate transfer ran over thirty minutes with
        its heartbeat frozen at the start time, so a job doing exactly what it should looked dead
        and another worker could have claimed it and written the same destination.
        """
        stop = threading.Event()

        def beat():
            conn = sqlite3.connect(self.path, timeout=30, isolation_level=None)
            try:
                while not stop.wait(every_s):
                    try:
                        conn.execute("UPDATE jobs SET heartbeat=? WHERE job_id=?", (now(), job_id))
                    except sqlite3.Error:
                        pass        # a missed beat is not worth killing the transfer over
            finally:
                conn.close()

        t = threading.Thread(target=beat, name=f"heartbeat-{job_id}", daemon=True)
        t.start()
        try:
            yield
        finally:
            stop.set()
            t.join(timeout=5)

    def begin_file(self, job_id: str, *, name: str, accession: str, sample: str,
                   source: str, url: str, bytes_expected: int | None) -> None:
        """Record a file as being fetched, before it is.

        Without this a long transfer showed nothing at all until it ended: the status a caller
        polls was empty for the whole period it was most wanted.
        """
        with self.tx() as c:
            c.execute(
                "INSERT INTO files(job_id,name,accession,sample,source,url,state,bytes_expected,"
                "updated) VALUES(?,?,?,?,?,?,'fetching',?,?) "
                "ON CONFLICT(job_id,name) DO UPDATE SET state='fetching', updated=excluded.updated",
                (job_id, name, accession, sample, source, url, bytes_expected, now()))

    def progress(self, job_id: str, name: str, dest: Path) -> int:
        """Bytes on disk for a file still in flight, read from its .part."""
        part = Path(dest) / (name + ".part")
        whole = Path(dest) / name
        for f in (whole, part):
            if f.exists():
                return f.stat().st_size
        return 0

    def finish(self, job_id: str, state: str, *, note: str = "",
               files_total: int = 0, files_ok: int = 0, bytes_total: int = 0) -> None:
        with self.tx() as c:
            c.execute("UPDATE jobs SET state=?, finished=?, note=?, files_total=?, files_ok=?, "
                      "bytes_total=? WHERE job_id=?",
                      (state, now(), note, files_total, files_ok, bytes_total, job_id))

    def job(self, job_id: str) -> dict | None:
        r = self._conn.execute("SELECT * FROM jobs WHERE job_id=?", (job_id,)).fetchone()
        return dict(r) if r else None

    def jobs(self, *, state: str | None = None, kind: str | None = None,
             search: str | None = None, limit: int = 100) -> list[dict]:
        q = "SELECT * FROM jobs WHERE 1=1"
        args: list = []
        for col, val in (("state", state), ("kind", kind), ("search", search)):
            if val:
                q += f" AND {col}=?"
                args.append(val)
        q += " ORDER BY created DESC LIMIT ?"
        args.append(limit)
        return [dict(r) for r in self._conn.execute(q, args)]

    def status(self, job_id: str) -> dict:
        """What a caller polls: the job, its file tallies, and whether it is still alive."""
        job = self.job(job_id)
        if job is None:
            return {"job_id": job_id, "state": "unknown"}
        tally = {r["state"]: r["n"] for r in self._conn.execute(
            "SELECT state, COUNT(*) n FROM files WHERE job_id=? GROUP BY state", (job_id,))}
        got = self._conn.execute(
            "SELECT COALESCE(SUM(bytes_got),0) b FROM files WHERE job_id=?", (job_id,)).fetchone()["b"]
        in_flight = [dict(r) for r in self._conn.execute(
            "SELECT name, bytes_expected FROM files WHERE job_id=? AND state='fetching'", (job_id,))]
        if in_flight and job["destination"]:
            for f in in_flight:
                f["bytes_on_disk"] = self.progress(job_id, f["name"], Path(job["destination"]))
        alive = None
        if job["state"] == "running" and job["heartbeat"]:
            try:
                alive = (time.time() - datetime.fromisoformat(job["heartbeat"]).timestamp()) < STALE_AFTER_S
            except ValueError:
                alive = False
        return {**job, "files_by_state": tally, "bytes_got": got, "worker_alive": alive,
                "in_flight": in_flight}

    # ---- files -----------------------------------------------------------------------------------

    def record_file(self, job_id: str, *, accession: str, sample: str, source: str,
                    url: str, result, bytes_expected: int | None = None) -> None:
        with self.tx() as c:
            c.execute(
                "INSERT INTO files(job_id,name,accession,sample,source,url,state,bytes_expected,"
                "bytes_got,md5_published,md5_computed,checksum_status,size_status,content_check,"
                "attempts,seconds,throughput_mb_s,error,updated) "
                "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) "
                "ON CONFLICT(job_id,name) DO UPDATE SET state=excluded.state,"
                "bytes_got=excluded.bytes_got,md5_computed=excluded.md5_computed,"
                "checksum_status=excluded.checksum_status,size_status=excluded.size_status,"
                "content_check=excluded.content_check,attempts=excluded.attempts,"
                "seconds=excluded.seconds,throughput_mb_s=excluded.throughput_mb_s,"
                "error=excluded.error,updated=excluded.updated",
                (job_id, result.name, accession, sample, source, url,
                 "ok" if result.ok else result.status, bytes_expected, result.bytes_got,
                 result.md5_published, result.md5_computed, result.checksum_status,
                 result.size_status, result.content_check, result.attempts, result.seconds,
                 result.throughput_mb_s, result.error, now()))
            log = getattr(result, "attempt_log", None) or [
                (result.attempts, result.seconds, result.bytes_got, result.error)]
            for n, secs, got, err in log:
                c.execute("INSERT INTO attempts(job_id,name,at,state,bytes_got,seconds,error) "
                          "VALUES(?,?,?,?,?,?,?)",
                          (job_id, f"{result.name}#{n}", now(),
                           "ok" if not err else "failed", got, secs, err))

    def file_row(self, job_id: str, name: str) -> dict | None:
        r = self._conn.execute("SELECT * FROM files WHERE job_id=? AND name=?",
                               (job_id, name)).fetchone()
        return dict(r) if r else None

    def delivered(self, job_id: str, name: str, dest: Path) -> bool:
        """Reuse requires a receipt: recorded ok AND present at the destination at that size."""
        r = self.file_row(job_id, name)
        if not r or r["state"] != "ok":
            return False
        f = Path(dest) / name
        if not f.exists():
            self._conn.execute(
                "UPDATE files SET state='missing-at-destination', error=?, updated=? "
                "WHERE job_id=? AND name=?",
                ("recorded ok, absent when checked", now(), job_id, name))
            return False
        if r["bytes_got"] and f.stat().st_size != r["bytes_got"]:
            self._conn.execute(
                "UPDATE files SET state='size-changed-at-destination', error=?, updated=? "
                "WHERE job_id=? AND name=?",
                (f"recorded {r['bytes_got']}, found {f.stat().st_size}", now(), job_id, name))
            return False
        return True

    def prior_delivery(self, search: str, study_key: str, scope: str, name: str) -> dict | None:
        """The last successful delivery of this file for this study and scope, from any job.

        Resume must survive a new invocation: a job id is per invocation by design, so without this
        every re-run would start from nothing.
        """
        r = self._conn.execute(
            "SELECT f.* FROM files f JOIN jobs j ON j.job_id=f.job_id "
            "WHERE j.search=? AND j.study_key=? AND j.scope=? AND f.name=? AND f.state='ok' "
            "ORDER BY f.updated DESC LIMIT 1", (search, study_key, scope, name)).fetchone()
        return dict(r) if r else None

    # ---- export ----------------------------------------------------------------------------------

    def export_tsv(self, job_id: str, out_dir: Path) -> list[Path]:
        """TSV for reading and for sharing; the database stays the authority."""
        import csv
        out_dir = Path(out_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        written = []
        for table, name in (("jobs", "job.tsv"), ("files", "ledger.tsv"), ("attempts", "attempts.tsv")):
            rows = [dict(r) for r in self._conn.execute(
                f"SELECT * FROM {table} WHERE job_id=?", (job_id,))]
            if not rows:
                continue
            p = out_dir / name
            with p.open("w", newline="") as fh:
                w = csv.DictWriter(fh, fieldnames=list(rows[0]), delimiter="\t")
                w.writeheader()
                w.writerows(rows)
            written.append(p)
        return written

    def close(self) -> None:
        self._conn.close()
