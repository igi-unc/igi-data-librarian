#!/usr/bin/env python3
"""The contract every download source implements, and the result every one reports.

A source is one place data lives: ENA, the NCBI SRA mirror, EGA, dbGaP, GEO. They differ in almost
everything - protocol, naming, what they deliver, whether they need credentials - so the only way a
probe over several studies means anything is if they all answer the same three questions in the same
words. That is what this file fixes.

    resolve(accession)  -> list[RemoteFile]   what exists, how big, what checksum, what is claimed
    fetch(file, dest)   -> FetchResult        what happened, in one shape for every source
    capabilities()      -> SourceCapabilities what this source can and cannot do

Conventions here are not invented: they come from download work already done in this lab's projects,
and each one is kept because something went wrong without it. The `why` is written beside each.
"""
from __future__ import annotations

import hashlib
import os
import signal
import re
import shutil
import subprocess
import time
from dataclasses import dataclass, field, asdict
from pathlib import Path

# A download that returns a web page instead of data. Anti-bot challenges are served with HTTP 200
# and look like a successful fetch until something tries to read them.
# Why: a previous acquisition run received reCAPTCHA challenge bodies in place of source files.
CHALLENGE_MARKERS = (b"recaptcha", b"<title>just a moment", b"<!doctype html", b"<html")

# First bytes of the formats these sources deliver, so "we got a file" can be checked against
# "we got the right kind of file".
MAGIC = {
    "gzip": b"\x1f\x8b",
    "sra": b"NCBI.sra",
    "bam": b"\x1f\x8b",          # BGZF is gzip-framed; distinguished by extension, not magic
    "zip": b"PK\x03\x04",
}


@dataclass
class RemoteFile:
    """One downloadable object, as the source describes it."""
    accession: str                  # the run/file accession this belongs to
    name: str                       # filename to write
    url: str
    bytes_expected: int | None = None
    md5_published: str | None = None
    kind: str = "unknown"           # fastq | sra | bam | matrix | other
    # What the RECORD claims about the reads. Never trusted; compared against the data later.
    claimed_layout: str | None = None      # paired | single
    claimed_platform: str | None = None
    claimed_selection: str | None = None
    note: str = ""


@dataclass
class SourceCapabilities:
    name: str
    requires_credentials: bool
    access_tier: str                # open | registered | controlled   (same words as a search's tier 1)
    delivers: str                   # fastq | sra | matrix | mixed
    supports_resume: bool
    supports_ranges: bool
    access_route: str = ""          # for controlled sources: the committee or application route
    caveats: tuple[str, ...] = ()
    # Resolving and fetching need different permissions, and conflating them wastes the gap.
    # A controlled archive will tell anyone, without credentials, what a dataset contains: how many
    # files, how large, under which committee. That is exactly what has to be known BEFORE applying
    # for access - and an application made without it is wasted effort. So a resolve-only source
    # answers resolve() fully and refuses fetch() with the route named, rather than being absent.
    resolve_only: bool = False
    # Consecutive attempts that make NO progress before giving up. An attempt that moves bytes
    # does not spend the budget, because resume means it was useful: a fixed count of total tries
    # is the wrong abstraction, and picking 8 of them was the wrong number for a 3.27 GB file that
    # needed about 9.
    fetch_attempts: int = 3
    # Wall-clock ceiling for one file, so "retry while progressing" cannot run forever against a
    # host that dribbles. None means no ceiling.
    fetch_max_seconds: int | None = None
    # Above this, do not pick this source automatically when another can serve the same data. It
    # stays available when forced or when nothing else serves the run.
    auto_select_max_bytes: int | None = None


@dataclass
class FetchResult:
    """What happened, in the same shape whatever the source.

    `ok` means the bytes arrived and matched everything checkable. It does NOT mean the data is
    usable - that is the capability check's job, and it is deliberately a separate question.
    """
    source: str
    accession: str
    name: str
    ok: bool
    status: str                     # fetched | skipped-present | unavailable | failed
    path: str | None = None
    bytes_got: int = 0
    seconds: float = 0.0
    throughput_mb_s: float = 0.0
    attempts: int = 0
    # Checksum vocabulary. `computed-only` is its own value on purpose: GEO and several other
    # repositories publish no checksums, and reporting those as "matched" would be a lie.
    # Why: a previous run recorded 'MD5 computed; published checksum unavailable' rather than
    # claiming a match, and that honesty is worth keeping.
    checksum_status: str = "not-checked"   # matched | computed-only | mismatch | absent | not-checked
    md5_computed: str | None = None
    md5_published: str | None = None
    size_status: str = "not-checked"       # matched | mismatch | unknown-expected
    content_check: str = "not-checked"     # ok | challenge-page | wrong-magic | empty
    error: str = ""
    # One entry per attempt: (attempt, seconds, bytes_on_disk_after, error). The `attempts` count
    # alone said "8 tries, final error X" and lost what happened in between - which is exactly the
    # evidence needed to judge whether a host is slow, flaky, or refusing outright.
    attempt_log: list = field(default_factory=list)

    def row(self) -> dict:
        return asdict(self)


class Source:
    """Base class. A subclass implements resolve(); fetch() is shared unless a source needs its own."""

    name = "base"

    def capabilities(self) -> SourceCapabilities:
        raise NotImplementedError

    def handles(self, accession: str) -> bool:
        raise NotImplementedError

    def resolve(self, accession: str) -> list[RemoteFile]:
        raise NotImplementedError

    # ---- enumeration -----------------------------------------------------------------------------

    # Turning a study accession into its patients, samples and runs is a first-class operation, not
    # an extra some subclasses happen to offer. It was not in this contract once, and callers
    # reached for one named source instead (`by_name("ena")`); the result was that an ArrayExpress
    # study could be drafted into an approval sheet as fetchable and then enumerate to nothing.
    enumerates = False

    def enumerate_patients(self, accession: str, patient_regex: str | None = None) -> list[dict]:
        """Patients of a study: [{sample, runs, bytes, strategies, layout, platform, grouped}]."""
        raise NotImplementedError(f"{self.name} cannot enumerate a study")

    # ---- shared fetch ---------------------------------------------------------------------------

    def fetch(self, rf: RemoteFile, dest_dir: Path, attempts: int | None = None,
              timeout_s: int = 7200) -> FetchResult:
        """Download one file into dest_dir, atomically, verifying what can be verified.

        Behaviours and why each is here:
          * `.part` then rename - an interrupted run never leaves a short file that looks complete.
          * resume with `--continue-at -` and retries - EBI's transfer host closes connections
            mid-stream, so a single-shot download is not a fair test of availability.
          * skip if already present and verified - re-probing a study must not re-download it.
          * refuse to write through a symlink - a link here would write into its target, which may
            be a copy kept elsewhere.
          * size and md5 checked against the record; a mismatch fails rather than warning, because
            a changed size can mean the deposit was withdrawn or replaced.
        """
        caps = self.capabilities()
        if attempts is None:
            attempts = caps.fetch_attempts
        if caps.resolve_only:
            # Not a failure: the file is real, its size and checksum are known, and the route to it
            # is named. Reported with the same word a search uses for data that cannot be obtained.
            return FetchResult(
                source=self.name, accession=rf.accession, name=rf.name, ok=False,
                status="unavailable",
                error=f"{caps.access_tier}: {caps.access_route or 'credentials required'}",
                md5_published=rf.md5_published)

        dest_dir = Path(dest_dir)
        dest_dir.mkdir(parents=True, exist_ok=True)
        final = dest_dir / rf.name
        part = dest_dir / (rf.name + ".part")

        res = FetchResult(source=self.name, accession=rf.accession, name=rf.name, ok=False,
                          status="failed", md5_published=rf.md5_published, path=str(final))

        if final.is_symlink():
            res.status, res.error = "failed", "refusing to write through a symlink"
            return res

        if final.exists():
            # stat -L semantics: judge a linked file by its target, not by the link.
            got = final.stat().st_size
            if rf.bytes_expected in (None, got):
                res.ok, res.status, res.bytes_got = True, "skipped-present", got
                res.size_status = "matched" if rf.bytes_expected else "unknown-expected"
                return self._verify(res, final, rf)
            final.unlink()

        start = time.time()
        rc, err = 1, ""
        stale = 0              # consecutive attempts that moved nothing
        attempt = 0
        budget_s = caps.fetch_max_seconds
        while stale < attempts:
            attempt += 1
            res.attempts = attempt
            attempt_started = time.time()
            before = part.stat().st_size if part.exists() else 0
            if budget_s and (time.time() - start) > budget_s:
                err = (f"gave up after {int(time.time() - start)}s, over this source's "
                       f"{budget_s}s ceiling for one file")
                rc = rc or 1
                break
            cmd = ["curl", "--fail", "--location", "--silent", "--show-error",
                   "--continue-at", "-", "--connect-timeout", "30",
                   "--max-time", str(timeout_s), "--output", str(part), rf.url]
            # Its own process group, so an interrupted transfer can be stopped outright. Without
            # this, a probe killed mid-download raised, ran its cleanup, and deleted a directory
            # that curl was still writing into - leaving the data behind and reporting it removed.
            rc, err = 1, ""
            proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                    text=True, start_new_session=True)
            try:
                _, err = proc.communicate()
                rc = proc.returncode
                err = (err or "").strip()
            except BaseException:
                try:
                    os.killpg(proc.pid, signal.SIGKILL)
                except (ProcessLookupError, PermissionError, OSError):
                    proc.kill()
                proc.wait(timeout=10)
                raise
            after = part.stat().st_size if part.exists() else 0
            res.attempt_log.append((
                attempt, round(time.time() - attempt_started, 1), after,
                "" if rc == 0 else f"curl exit {rc}: {err[:120]}"))
            if rc == 0:
                break
            # Progress resets the budget: an attempt that resumed 400 MB before the host dropped
            # it is evidence the route works, not evidence it is hopeless.
            stale = 0 if after > before else stale + 1
            # A refused connection or a closed stream is a transport problem, not absence.
            # Why: a HEAD 404 and a 405 were both once read as "this service is unusable"; they
            # were neither. Transport failures are retried and reported as such.
            time.sleep(min(60, 3 * 2 ** min(stale, 5)))

        res.seconds = round(time.time() - start, 1)
        if rc != 0:
            res.status = "failed"
            res.error = f"curl exit {rc}: {err[:300]}"
            if part.exists():
                res.bytes_got = part.stat().st_size
            return res

        part.rename(final)
        res.bytes_got = final.stat().st_size
        res.throughput_mb_s = round(res.bytes_got / 1048576 / max(res.seconds, 0.001), 2)
        res.status = "fetched"
        return self._verify(res, final, rf)

    # ---- verification ---------------------------------------------------------------------------

    def _verify(self, res: FetchResult, path: Path, rf: RemoteFile) -> FetchResult:
        if res.bytes_got == 0:
            res.ok, res.content_check, res.error = False, "empty", "zero-length file"
            return res

        head = path.open("rb").read(2048)
        low = head.lower()
        if any(m in low for m in CHALLENGE_MARKERS) and rf.kind in ("fastq", "sra", "bam"):
            res.ok, res.content_check = False, "challenge-page"
            res.error = "server returned a web page in place of data"
            return res

        expect = MAGIC.get("gzip" if rf.kind == "fastq" else rf.kind)
        if expect and not head.startswith(expect):
            res.ok, res.content_check = False, "wrong-magic"
            res.error = f"expected {rf.kind} magic bytes, got {head[:8]!r}"
            return res
        res.content_check = "ok"

        if rf.bytes_expected is None:
            res.size_status = "unknown-expected"
        elif res.bytes_got == rf.bytes_expected:
            res.size_status = "matched"
        else:
            res.ok, res.size_status = False, "mismatch"
            res.error = f"expected {rf.bytes_expected} bytes, got {res.bytes_got}"
            return res

        if rf.md5_published:
            res.md5_computed = md5_of(path)
            if res.md5_computed == rf.md5_published.lower():
                res.checksum_status = "matched"
            else:
                res.ok, res.checksum_status = False, "mismatch"
                res.error = "md5 mismatch: the deposit may have been replaced or withdrawn"
                return res
        else:
            # Publishing no checksum is common and is not a fault. Record what was computed and say
            # plainly that nothing was available to compare it with.
            res.md5_computed = md5_of(path)
            res.checksum_status = "computed-only"

        res.ok = True
        return res


def md5_of(path: Path, chunk: int = 8 << 20) -> str:
    h = hashlib.md5()
    with path.open("rb") as fh:
        for block in iter(lambda: fh.read(chunk), b""):
            h.update(block)
    return h.hexdigest()


def human(n: int | None) -> str:
    if n is None:
        return "?"
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if n < 1024 or unit == "TB":
            return f"{n:.1f} {unit}" if unit != "B" else f"{n} B"
        n /= 1024
    return str(n)
