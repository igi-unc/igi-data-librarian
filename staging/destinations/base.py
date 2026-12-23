#!/usr/bin/env python3
"""Where fetched data is put, once it has been verified.

A `Source` obtains bytes. A `Destination` keeps them. Separating the two is what lets the same
fetch write to a filesystem or to a cloud bucket without a second implementation of everything
around it — which is the blocker both code reviews named: verification was welded to the local
filesystem, so a bucket could not reuse any of it.

**Data is always staged locally first, then put.** Streaming a download straight into a bucket is
possible and worse: there is nowhere to resume from, nothing to checksum before the object exists,
and a truncated transfer becomes a truncated object. Staging means a file is complete and verified
*before* anything is published, which is also the order the receiving end expects — it verifies
checksums on arrival, so sending it something unverified wastes a round trip.

So the flow is: fetch to a working directory, verify, put, delete the local copy. A local
destination short-circuits the put, because the working directory is already where it wanted to be.

A destination answers three questions, in one shape whatever it is:

    stat(key)             -> Receipt | None   is it already there, and at what size?
    put(local_path, key)  -> Receipt          put it there, and prove it arrived
    remove(key)           -> bool             take it away again
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass
class Receipt:
    """Evidence that an object is where it should be. Not a promise that it is correct.

    `verified` means the destination itself confirmed the bytes — by returning a checksum that
    matched, not by the absence of an error. Where a destination cannot do that, the receipt says
    so rather than implying it, the same distinction `computed-only` makes for a source's checksum.
    """
    key: str
    exists: bool
    bytes: int | None = None
    checksum: str | None = None
    checksum_kind: str = ""        # md5 | crc32c | ""
    verified: bool = False
    uri: str = ""
    note: str = ""


@dataclass
class DestinationCapabilities:
    name: str
    scheme: str                    # file | gs | s3
    requires_credentials: bool
    verifies_on_write: bool        # does the destination itself check what arrived?
    supports_remove: bool
    note: str = ""


class Destination:
    name = "base"

    def capabilities(self) -> DestinationCapabilities:
        raise NotImplementedError

    @staticmethod
    def handles(target: str) -> bool:
        raise NotImplementedError

    def stat(self, key: str) -> Receipt:
        raise NotImplementedError

    def put(self, local_path: Path, key: str) -> Receipt:
        raise NotImplementedError

    def remove(self, key: str) -> bool:
        raise NotImplementedError

    # ---- shared ---------------------------------------------------------------------------------

    def already_there(self, key: str, expect_bytes: int | None) -> bool:
        """True only with a receipt: present, and the right size where a size is known.

        The same rule a source's resume uses. A remembered success is not evidence that an object
        is still there — on a bucket even less so than on a filesystem, because anything with
        delete rights on the prefix can remove it.
        """
        r = self.stat(key)
        if not r.exists:
            return False
        if expect_bytes is not None and r.bytes is not None and r.bytes != expect_bytes:
            return False
        return True
