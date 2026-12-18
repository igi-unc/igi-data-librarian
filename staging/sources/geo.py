#!/usr/bin/env python3
"""GEO: supplementary files for a series or sample, served over anonymous HTTPS.

**No credentials of any kind.** A directory listing and every file in it return 200 to anyone.

What GEO holds, and does not: processed data — count matrices, metadata tables, serialised objects.
A series' *reads* are not here; they live in SRA, reached through the linked SRP/SRX and handled by
`ena` and `sra_aws`. So this source is for the processed half of a dataset, and a probe that needs
reads should not be pointed at it.

GEO publishes no checksums. Every fetch through it therefore reports `computed-only`, which is the
honest answer and must never be dressed up as a verified match.

Sizes in the directory listing are rounded for humans ("1.2G"), so this source asks each file for
its exact `Content-Length` rather than parsing the pretty number.
"""
from __future__ import annotations

import re
import subprocess

from .base import RemoteFile, Source, SourceCapabilities

BASE = "https://ftp.ncbi.nlm.nih.gov/geo"
SERIES = re.compile(r"^(GSE\d+)$", re.I)
SAMPLE = re.compile(r"^(GSM\d+)$", re.I)
HREF = re.compile(r'<a href="([^"/?][^"]*)"', re.I)


def _bucket(acc: str) -> str:
    """GEO shards by replacing an accession's last three digits with `nnn`.

    GSE243446 -> GSE243nnn, GSE1000 -> GSE1nnn, and anything under a thousand -> GSEnnn (verified
    against the archive: GSE1 and GSE10 both live under GSEnnn). Treating short accessions as their
    own bucket, as a first version did, 404s on every series below GSE1000.
    """
    m = re.match(r"^([A-Z]+)(\d+)$", acc.upper())
    if not m:
        return acc.upper()
    prefix, digits = m.group(1), m.group(2)
    return prefix + (digits[:-3] if len(digits) > 3 else "") + "nnn"


class GeoSource(Source):
    name = "geo"

    def capabilities(self) -> SourceCapabilities:
        return SourceCapabilities(
            name=self.name,
            requires_credentials=False,
            access_tier="open",
            delivers="matrix",
            supports_resume=True,
            supports_ranges=True,
            caveats=(
                "processed data only: a series' reads are in SRA, not here",
                "publishes no checksums, so every fetch reports computed-only",
            ),
        )

    def handles(self, accession: str) -> bool:
        a = accession.strip()
        return bool(SERIES.match(a) or SAMPLE.match(a))

    def _dir_url(self, accession: str) -> str:
        a = accession.strip().upper()
        kind = "series" if a.startswith("GSE") else "samples"
        return f"{BASE}/{kind}/{_bucket(a)}/{a}/suppl/"

    @staticmethod
    def _get(url: str, timeout: int = 90) -> str:
        out = subprocess.run(
            ["curl", "--fail", "--silent", "--show-error", "--location", "--max-time", str(timeout), url],
            capture_output=True, text=True)
        if out.returncode != 0:
            raise RuntimeError(f"GEO listing failed for {url}: {out.stderr.strip()[:200]}")
        return out.stdout

    @staticmethod
    def _size(url: str) -> int | None:
        out = subprocess.run(
            ["curl", "--fail", "--silent", "--show-error", "--location", "--head",
             "--max-time", "60", url], capture_output=True, text=True)
        if out.returncode != 0:
            return None
        for line in out.stdout.splitlines():
            if line.lower().startswith("content-length:"):
                try:
                    return int(line.split(":", 1)[1].strip())
                except ValueError:
                    return None
        return None

    def resolve(self, accession: str) -> list[RemoteFile]:
        acc = accession.strip().upper()
        root = self._dir_url(acc)
        names = [n for n in HREF.findall(self._get(root))
                 if not n.startswith(("http", "/", "?")) and not n.endswith("/")]
        files: list[RemoteFile] = []
        for n in sorted(set(names)):
            url = root + n
            files.append(RemoteFile(
                accession=acc,
                name=n,
                url=url,
                bytes_expected=self._size(url),
                md5_published=None,          # GEO publishes none; fetch records computed-only
                kind="matrix",
                note="processed data; reads for this series are in SRA",
            ))
        if not files:
            files.append(RemoteFile(accession=acc, name=f"{acc}.no-suppl", url="", kind="matrix",
                                    note="no supplementary files listed for this accession"))
        return files
