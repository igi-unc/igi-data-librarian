#!/usr/bin/env python3
"""Which destination a target string means.

Inferred from the target rather than selected by a flag, so `--dest /path/to/dir` and
`--dest gs://bucket/x` are the same argument and a caller does not have to say twice where
something is going.
"""
from __future__ import annotations

from pathlib import Path

from .base import Destination, DestinationCapabilities, Receipt
from .gcs import GcsDestination
from .local import LocalDestination

DESTINATIONS = [GcsDestination, LocalDestination]       # order matters: local accepts anything

DECLARED_NOT_IMPLEMENTED = {
    "s3://": "AWS S3",
    "az://": "Azure Blob Storage",
}


def for_target(target: str | Path) -> Destination:
    t = str(target)
    for scheme, what in DECLARED_NOT_IMPLEMENTED.items():
        if t.startswith(scheme):
            raise NotImplementedError(f"{what} is not implemented as a destination")
    for cls in DESTINATIONS:
        if cls.handles(t):
            return cls(t) if cls is not LocalDestination else cls(Path(t))
    raise ValueError(f"no destination handles {t!r}")
