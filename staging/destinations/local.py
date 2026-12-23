#!/usr/bin/env python3
"""A directory on this machine. The default, and the one a probe uses.

Nothing is copied: the working directory is already where the data was asked to go, so `put` is a
move within the same tree where it can be, and a copy only across filesystems. A probe never calls
`put` at all — it deletes instead.
"""
from __future__ import annotations

import hashlib
import os
import shutil
from pathlib import Path

from .base import Destination, DestinationCapabilities, Receipt


class LocalDestination(Destination):
    name = "local"

    def __init__(self, root: Path):
        self.root = Path(root).expanduser()

    def capabilities(self) -> DestinationCapabilities:
        return DestinationCapabilities(
            name=self.name, scheme="file", requires_credentials=False,
            verifies_on_write=False, supports_remove=True,
            note="a filesystem confirms a write by not failing; it returns no checksum of its own")

    @staticmethod
    def handles(target: str) -> bool:
        return not target.startswith(("gs://", "s3://", "az://"))

    def _path(self, key: str) -> Path:
        p = (self.root / key).resolve()
        root = self.root.resolve()
        # A key is a relative path the caller chose; it must not be able to climb out of the root.
        if not str(p).startswith(str(root)):
            raise ValueError(f"key escapes the destination root: {key}")
        return p

    def stat(self, key: str) -> Receipt:
        p = self._path(key)
        if not p.exists():
            return Receipt(key=key, exists=False, uri=str(p))
        return Receipt(key=key, exists=True, bytes=p.stat().st_size, uri=str(p))

    def put(self, local_path: Path, key: str) -> Receipt:
        dst = self._path(key)
        dst.parent.mkdir(parents=True, exist_ok=True)
        src = Path(local_path)
        if src.resolve() == dst.resolve():
            return Receipt(key=key, exists=True, bytes=dst.stat().st_size, uri=str(dst),
                           note="already in place; nothing moved")
        try:
            os.replace(src, dst)           # same filesystem: atomic, no copy
        except OSError:
            shutil.copy2(src, dst)         # across filesystems
            src.unlink(missing_ok=True)
        return Receipt(key=key, exists=True, bytes=dst.stat().st_size, uri=str(dst))

    def remove(self, key: str) -> bool:
        p = self._path(key)
        if p.exists():
            p.unlink()
        return not p.exists()


def md5_of(path: Path, chunk: int = 8 << 20) -> str:
    h = hashlib.md5()
    with Path(path).open("rb") as fh:
        for block in iter(lambda: fh.read(chunk), b""):
            h.update(block)
    return h.hexdigest()
