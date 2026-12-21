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

from .arrayexpress import ArrayExpressSource
from .base import Source
from .dbgap import DbGapSource
from .ega import EgaSource
from .ena import EnaSource
from .geo import GeoSource
from .sra_aws import SraAwsSource

# Order is preference, best first. Resolve-only sources sit here too: they cannot fetch, but they
# answer fully about what a controlled dataset contains, which is what decides whether to apply.
SOURCES: list[Source] = [SraAwsSource(), EnaSource(), ArrayExpressSource(), GeoSource(),
                         EgaSource(), DbGapSource()]

# Resources with no source at all. Named so a probe reports "not implemented" rather than "unknown
# accession", which are different answers.
DECLARED_NOT_IMPLEMENTED = {
    "pride": "open; mass spectrometry, and no reader for its formats on this cluster",
    "synapse": "registered; account and sometimes a use agreement",
    "cellxgene": "open; processed single-cell data through its own API",
    "zenodo": "open; arbitrary deposits",
}


def resolve_only(name: str) -> bool:
    s = by_name(name)
    return bool(s and s.capabilities().resolve_only)


def for_accession(accession: str, prefer: str | None = None) -> list[Source]:
    """Every source that can serve this accession, best first. `prefer` forces one to the front."""
    able = [s for s in SOURCES if s.handles(accession)]
    if prefer:
        able.sort(key=lambda s: 0 if s.name == prefer else 1)
    return able


def enumerator_for(accession: str) -> Source | None:
    """The best source that can turn this accession into patients and runs.

    Callers must ask this rather than naming a source. Hardcoding `by_name("ena")` meant an
    ArrayExpress accession enumerated to nothing while the catalogue called it fetchable.
    """
    return next((s for s in SOURCES if s.enumerates and s.handles(accession)), None)


def by_name(name: str) -> Source | None:
    return next((s for s in SOURCES if s.name == name), None)
