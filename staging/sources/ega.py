#!/usr/bin/env python3
"""EGA: controlled data whose shape is public.

**Resolve-only.** The files cannot be downloaded without a signed data access agreement, approved by
the study's committee. But everything needed to decide whether to apply is served to anyone, with no
account: the datasets in a study, how many samples each holds, every file's size and MD5, and which
committee governs them.

That gap is the point of this source. An access application made without knowing what is behind it
is wasted effort, and establishing per-patient overlap before applying is exactly what Gate A
screening exists to do. So this answers resolve() in full and refuses fetch() with the route named,
rather than being absent and leaving a controlled dataset looking like a dead end.
"""
from __future__ import annotations

import json
import re
import subprocess

from .base import RemoteFile, Source, SourceCapabilities

META = "https://metadata.ega-archive.org"
ACC = re.compile(r"^EGA[SD][0-9]+$", re.I)


class EgaSource(Source):
    name = "ega"

    def capabilities(self) -> SourceCapabilities:
        return SourceCapabilities(
            name=self.name,
            requires_credentials=True,
            access_tier="controlled",
            delivers="mixed",
            supports_resume=False,
            supports_ranges=False,
            access_route="a data access agreement from the study's committee (DAC), then the EGA download client",
            resolve_only=True,
            caveats=(
                "metadata, file sizes and checksums are public; the data is not",
                "a dataset's policy text is often only 'an agreement will be provided on request'",
            ),
        )

    def handles(self, accession: str) -> bool:
        return bool(ACC.match(accession.strip()))

    @staticmethod
    def _json(path: str):
        out = subprocess.run(
            ["curl", "--fail", "--silent", "--show-error", "--max-time", "90", f"{META}{path}"],
            capture_output=True, text=True)
        if out.returncode != 0:
            raise RuntimeError(f"EGA metadata query failed for {path}: {out.stderr.strip()[:160]}")
        return json.loads(out.stdout or "[]")

    def datasets(self, accession: str) -> list[dict]:
        """For a study, its datasets with sample counts, access tier and governing policy."""
        acc = accession.strip().upper()
        if acc.startswith("EGAS"):
            return self._json(f"/studies/{acc}/datasets")
        return [self._json(f"/datasets/{acc}")]

    def access_route(self, policy_accession: str) -> str:
        try:
            p = self._json(f"/policies/{policy_accession}")
        except RuntimeError:
            return "policy not readable"
        return f"{p.get('title', policy_accession)}: {p.get('policy_text', '')}".strip()[:300]

    def resolve(self, accession: str) -> list[RemoteFile]:
        acc = accession.strip().upper()
        dataset_ids = ([d["accession_id"] for d in self.datasets(acc)]
                       if acc.startswith("EGAS") else [acc])
        files: list[RemoteFile] = []
        for did in dataset_ids:
            for f in self._json(f"/datasets/{did}/files"):
                files.append(RemoteFile(
                    accession=did,
                    name=f.get("accession_id", "?"),
                    url="",                     # deliberately empty: there is nothing to fetch from
                    bytes_expected=f.get("filesize"),
                    md5_published=(f.get("unencrypted_checksum")
                                   if (f.get("unencrypted_checksum_type") or "").upper() == "MD5"
                                   else None),
                    kind="unknown",
                    note="controlled: size and checksum are public, the data is not",
                ))
        return files
