#!/usr/bin/env python3
"""NCBI SRA public mirror on AWS: the `.sra` object, served anonymously and fast.

Measured against ENA for the same run from a compute node: 21.0 MB/s here against 1.2 MB/s there,
and 15.6 MB/s sustained over a complete 5.3 GB object. For a cohort of a few hundred GB that is the
difference between half a day and a week.

Two costs, both real:

**It delivers `.sra`, not FASTQ.** Converting needs `fasterq-dump`. The probe does not convert - it
reports that conversion is required, with the tool named - because conversion is slow, needs
temporary space several times the archive's size, and is a decision about pipeline inputs rather
than about whether the data can be obtained.

**sra-tools needs configuring before it will run at all.** A bare installation refuses with "This
sra toolkit installation has not been configured", and `vdb-config --interactive` is a terminal UI.
A previous project avoided this entirely by running sra-tools from a pinned container image, where
the default is already set; outside a container a minimal settings file does the same job. Recorded
here so whoever implements conversion does not rediscover it.
"""
from __future__ import annotations

import re
import subprocess

from .base import RemoteFile, Source, SourceCapabilities

ODP = "https://sra-pub-run-odp.s3.amazonaws.com/sra/{run}/{run}"
RUN = re.compile(r"^[SED]RR\d+$", re.I)


class SraAwsSource(Source):
    name = "sra_aws"

    def capabilities(self) -> SourceCapabilities:
        return SourceCapabilities(
            name=self.name,
            requires_credentials=False,
            access_tier="open",
            delivers="sra",
            supports_resume=True,
            supports_ranges=True,
            caveats=(
                "delivers .sra; FASTQ requires fasterq-dump, which the probe does not run",
                "sra-tools refuses to run until configured; a container image or a minimal "
                "settings file avoids the interactive step",
                "carries all reads of a run, including the index and barcode reads that ENA omits",
            ),
        )

    def handles(self, accession: str) -> bool:
        return bool(RUN.match(accession.strip()))

    def resolve(self, accession: str) -> list[RemoteFile]:
        run = accession.strip().upper()
        url = ODP.format(run=run)
        size = self._head_size(url)
        return [RemoteFile(
            accession=run,
            name=f"{run}.sra",
            url=url,
            bytes_expected=size,
            md5_published=None,     # the mirror publishes none; fetch() records `computed-only`
            kind="sra",
            note="conversion to FASTQ required before the pipeline can read this",
        )]

    @staticmethod
    def _head_size(url: str) -> int | None:
        out = subprocess.run(
            ["curl", "--fail", "--silent", "--show-error", "--head", "--max-time", "60", url],
            capture_output=True, text=True)
        if out.returncode != 0:
            return None
        for line in out.stdout.splitlines():
            if line.lower().startswith("content-length:"):
                try:
                    return int(line.split(":", 1)[1].strip())
                except ValueError:
                    return None
        return None
