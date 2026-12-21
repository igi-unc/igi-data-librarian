#!/usr/bin/env python3
"""dbGaP: controlled sequence data, with a public study directory.

**Resolve-only, and less generous than EGA.** The sequence data needs an eRA Commons login, an
approved Data Access Request and a repository key (`.ngc`) passed to `prefetch` - a committee
decision with a turnaround, not a credential that can be configured.

What is public is the study's own directory on the archive's FTP, which lists the released versions
and the study's public documents. That is enough to confirm a study exists, see which version is
current and record what an application would be for; it is NOT a file manifest, and this source does
not pretend otherwise.

Study pages redirect and the `phs` accession is not a valid E-utilities uid, so neither is used.
"""
from __future__ import annotations

import re
import subprocess

from .base import RemoteFile, Source, SourceCapabilities

FTP = "https://ftp.ncbi.nlm.nih.gov/dbgap/studies"
ACC = re.compile(r"^phs\d+(\.v\d+(\.p\d+)?)?$", re.I)
HREF = re.compile(r'<a href="([^"/?][^"]*)/"', re.I)


class DbGapSource(Source):
    name = "dbgap"

    def capabilities(self) -> SourceCapabilities:
        return SourceCapabilities(
            name=self.name,
            requires_credentials=True,
            access_tier="controlled",
            delivers="mixed",
            supports_resume=False,
            supports_ranges=False,
            access_route="eRA Commons login, an approved Data Access Request, and a .ngc repository key used with prefetch",
            resolve_only=True,
            caveats=(
                "the public directory lists released versions, not files",
                "study pages redirect and the phs accession is not an E-utilities uid",
            ),
        )

    def handles(self, accession: str) -> bool:
        return bool(ACC.match(accession.strip()))

    @staticmethod
    def _get(url: str) -> str | None:
        """None means the archive answered and had nothing; a transport failure raises.

        Returning None for both turned an unreachable host into 'no public study directory', which
        reads as 'this study does not exist' - the error docs/lessons_learned.md warns about.
        """
        out = subprocess.run(
            ["curl", "--silent", "--show-error", "--location", "--max-time", "90",
             "--write-out", "%{http_code}", "--output", "/dev/stdout", url],
            capture_output=True, text=True)
        if out.returncode != 0:
            raise RuntimeError(f"dbGaP request failed for {url}: {out.stderr.strip()[:160]}")
        body, code = out.stdout[:-3], out.stdout[-3:]
        if code == "404":
            return None
        if not code.startswith("2"):
            raise RuntimeError(f"dbGaP returned HTTP {code} for {url}")
        return body

    def versions(self, accession: str) -> list[str]:
        base = accession.strip().lower().split(".")[0]
        body = self._get(f"{FTP}/{base}/")
        return sorted(HREF.findall(body)) if body else []

    def resolve(self, accession: str) -> list[RemoteFile]:
        base = accession.strip().lower().split(".")[0]
        versions = self.versions(base)
        if not versions:
            return [RemoteFile(accession=base, name=f"{base}.not-found", url="",
                               note="no public study directory; the accession may be wrong or unreleased")]
        return [RemoteFile(
            accession=base,
            name=v,
            url="",                 # nothing fetchable without an approved application
            bytes_expected=None,
            md5_published=None,
            kind="unknown",
            note=("released version; file manifest is not public. "
                  "An approved Data Access Request is needed before anything can be listed or fetched."),
        ) for v in versions]
