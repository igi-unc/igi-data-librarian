#!/usr/bin/env python3
"""ArrayExpress / BioStudies: a translator, not a downloader.

An `E-MTAB-*` accession names a study whose **reads live in ENA**. BioStudies holds the experiment
description and the sample tables; the FASTQ is in the sequence archive under a different accession
entirely. So this source does one job: turn the ArrayExpress accession into its ENA study accession,
and hand the work to the sources that already fetch from there.

That matters because the accession is how a study is cited in a paper. A search records
`E-MTAB-8767`, nothing in this toolchain recognised it, and a cohort of three effusion patients with
tumour WGS and matched lymphocyte reads read as unreachable when it was never anything of the kind.

Translation is by ENA's own index (`study_alias="E-MTAB-8767"` -> `PRJEB36594`), which is
authoritative, rather than by scraping accessions out of the BioStudies record.
"""
from __future__ import annotations

import csv
import io
import re
import subprocess

from .base import RemoteFile, Source, SourceCapabilities
from .ena import EnaSource

SEARCH = "https://www.ebi.ac.uk/ena/portal/api/search"
ACC = re.compile(r"^E-[A-Z]{4}-\d+$", re.I)


class ArrayExpressSource(Source):
    enumerates = True
    name = "arrayexpress"

    def __init__(self):
        self._ena = EnaSource()
        self._cache: dict[str, str | None] = {}

    def capabilities(self) -> SourceCapabilities:
        c = self._ena.capabilities()
        return SourceCapabilities(
            name=self.name,
            requires_credentials=False,
            access_tier="open",
            delivers=c.delivers,
            supports_resume=c.supports_resume,
            supports_ranges=c.supports_ranges,
            caveats=("an ArrayExpress accession is translated to its ENA study; the reads are "
                     "fetched from ENA and carry ENA's caveats",) + c.caveats,
        )

    def handles(self, accession: str) -> bool:
        return bool(ACC.match(accession.strip()))

    def ena_accession(self, accession: str) -> str | None:
        """The ENA study this ArrayExpress accession refers to, or None where ENA does not index it."""
        acc = accession.strip().upper()
        if acc in self._cache:
            return self._cache[acc]
        cmd = ["curl", "--fail", "--silent", "--show-error", "--max-time", "90", "--get", SEARCH,
               "--data-urlencode", "result=study",
               "--data-urlencode", f'query=study_alias="{acc}"',
               "--data-urlencode", "fields=study_accession,secondary_study_accession",
               "--data-urlencode", "format=tsv"]
        out = subprocess.run(cmd, capture_output=True, text=True)
        if out.returncode != 0:
            # A failed query says nothing about whether ENA indexes this accession. Reporting it as
            # absence is the mistake docs/lessons_learned.md records; raise instead.
            raise RuntimeError(f"ENA index query failed for {acc}: {out.stderr.strip()[:160]}")
        found = None
        if True:
            rows = list(csv.DictReader(io.StringIO(out.stdout), delimiter="\t"))
            if rows:
                found = (rows[0].get("study_accession") or
                         rows[0].get("secondary_study_accession") or None)
        self._cache[acc] = found
        return found

    def resolve(self, accession: str) -> list[RemoteFile]:
        ena_acc = self.ena_accession(accession)
        if not ena_acc:
            return [RemoteFile(
                accession=accession.strip().upper(),
                name=f"{accession}.no-ena-study", url="",
                note=("ENA does not index this ArrayExpress accession. Its data may be processed "
                      "files held at BioStudies rather than reads, which this source does not fetch."))]
        files = self._ena.resolve(ena_acc)
        for f in files:
            f.note = (f"{f.note}; " if f.note else "") + f"via {accession.strip().upper()} -> {ena_acc}"
        return files

    def patients(self, accession: str, patient_regex: str | None = None) -> list[dict]:
        ena_acc = self.ena_accession(accession)
        return self._ena.patients(ena_acc, patient_regex) if ena_acc else []

    def samples(self, accession: str) -> list[dict]:
        ena_acc = self.ena_accession(accession)
        return self._ena.samples(ena_acc) if ena_acc else []

    def enumerate_patients(self, accession: str, patient_regex: str | None = None) -> list[dict]:
        return self.patients(accession, patient_regex)
