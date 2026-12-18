#!/usr/bin/env python3
"""Which source answers for an accession, and in what order they are preferred.

Preference is not a matter of taste. It is set from measurement and from what each source actually
delivers, and both are recorded beside the order so it can be argued with:

  sra_aws  21.0 MB/s, carries every read of a run, delivers .sra needing conversion
  ena       1.2 MB/s, delivers FASTQ directly, omits the index and barcode reads of 10x runs

Measured 2026-12-18 from a compute node, same run, 100 MB range each. Downloads are run from compute
nodes rather than the login node: the same range request closed mid-stream twice on the login node
and completed cleanly on the compute node, which matches an existing lab note that at least one
other host rate-limits the login node specifically.

A probe records which source it used and what throughput it saw, so this order stays evidence.
"""
from __future__ import annotations

from .base import Source
from .ena import EnaSource
from .sra_aws import SraAwsSource

# Order is preference, best first.
SOURCES: list[Source] = [SraAwsSource(), EnaSource()]

# Sources that exist as resources but are not implemented. Named so a probe over a search reports
# "not implemented" rather than "unknown accession", which are different answers.
DECLARED_NOT_IMPLEMENTED = {
    "ega": "controlled; a data access agreement is provided on request by the study's committee",
    "dbgap": "controlled; requires an approved application and a repository key",
    "geo": "open; supplementary files and matrices rather than reads",
    "pride": "open; mass spectrometry",
    "synapse": "registered; account and sometimes a use agreement",
}


def for_accession(accession: str, prefer: str | None = None) -> list[Source]:
    """Every source that can serve this accession, best first. `prefer` forces one to the front."""
    able = [s for s in SOURCES if s.handles(accession)]
    if prefer:
        able.sort(key=lambda s: 0 if s.name == prefer else 1)
    return able


def by_name(name: str) -> Source | None:
    return next((s for s in SOURCES if s.name == name), None)
