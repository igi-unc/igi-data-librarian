#!/usr/bin/env python3
"""A Google Cloud Storage prefix, reached through the `gcloud storage` CLI.

    --dest gs://<bucket>/<prefix>

**The CLI rather than a library, deliberately.** `gcloud storage` is already how this cluster talks
to GCS, it carries the same authentication a person already has, and it needs no package installed
into an environment shared with the rest of the lab. A client library would be faster to resume and
is the right answer later; it is not the thing standing between here and a working upload.

**It verifies.** GCS returns an MD5 for a non-composite object, so a receipt from here can say
`verified` honestly rather than meaning "the command exited zero". Composite and some rewritten
objects carry only a CRC32C; the receipt records which, and says `verified: False` when it could
not compare like with like.

What this does NOT do, because it belongs to the receiving system rather than to a transfer:

  * decide where in a bucket data should land — the caller gives a full prefix
  * write any manifest or sample sheet the destination's own pipeline expects
  * create, assume or request credentials

Those are the caller's business, and for the IGI incoming bucket they are governed by that
repository's contracts rather than by this one.
"""
from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

from .base import Destination, DestinationCapabilities, Receipt

GS = re.compile(r"^gs://(?P<bucket>[^/]+)/?(?P<prefix>.*)$")


class GcsDestination(Destination):
    name = "gcs"

    def __init__(self, target: str, cli: str = "gcloud"):
        m = GS.match(target.strip())
        if not m:
            raise ValueError(f"not a gs:// target: {target}")
        self.bucket = m.group("bucket")
        self.prefix = m.group("prefix").strip("/")
        self.cli = cli

    def capabilities(self) -> DestinationCapabilities:
        return DestinationCapabilities(
            name=self.name, scheme="gs", requires_credentials=True,
            verifies_on_write=True, supports_remove=True,
            note="gcloud storage; MD5 compared where the object has one, CRC32C recorded otherwise")

    @staticmethod
    def handles(target: str) -> bool:
        return target.startswith("gs://")

    def uri(self, key: str) -> str:
        parts = [p for p in (self.prefix, key.strip("/")) if p]
        return f"gs://{self.bucket}/" + "/".join(parts)

    def _run(self, args: list[str], timeout: int = 3600) -> subprocess.CompletedProcess:
        return subprocess.run([self.cli, "storage", *args],
                              capture_output=True, text=True, timeout=timeout)

    def preflight(self) -> tuple[bool, str]:
        """Can we reach this prefix at all? Checked before a transfer, not after.

        Discovering at upload time that nothing here can authenticate wastes however long the
        download took, which for a study is hours.
        """
        out = self._run(["ls", f"gs://{self.bucket}"], timeout=120)
        if out.returncode == 0:
            return True, "reachable"
        err = (out.stderr or "").strip().splitlines()
        return False, (err[-1][:200] if err else f"{self.cli} storage ls exited {out.returncode}")

    def stat(self, key: str) -> Receipt:
        uri = self.uri(key)
        out = self._run(["ls", "--long", "--json", uri], timeout=120)
        if out.returncode != 0:
            return Receipt(key=key, exists=False, uri=uri)
        try:
            items = json.loads(out.stdout or "[]")
        except json.JSONDecodeError:
            return Receipt(key=key, exists=False, uri=uri, note="listing could not be parsed")
        if not items:
            return Receipt(key=key, exists=False, uri=uri)
        meta = items[0].get("metadata", items[0])
        size = meta.get("size")
        return Receipt(
            key=key, exists=True, uri=uri,
            bytes=int(size) if size is not None else None,
            checksum=meta.get("md5Hash") or meta.get("crc32c"),
            checksum_kind="md5" if meta.get("md5Hash") else ("crc32c" if meta.get("crc32c") else ""),
        )

    def put(self, local_path: Path, key: str) -> Receipt:
        uri = self.uri(key)
        local_path = Path(local_path)
        out = self._run(["cp", str(local_path), uri])
        if out.returncode != 0:
            return Receipt(key=key, exists=False, uri=uri,
                           note=f"upload failed: {(out.stderr or '').strip()[-200:]}")
        r = self.stat(key)
        if not r.exists:
            return Receipt(key=key, exists=False, uri=uri,
                           note="upload reported success and the object is not there")
        local_size = local_path.stat().st_size
        if r.bytes is not None and r.bytes != local_size:
            return Receipt(key=key, exists=True, bytes=r.bytes, uri=uri,
                           note=f"size differs: sent {local_size}, stored {r.bytes}")
        if r.checksum_kind == "md5":
            import base64
            from .local import md5_of
            want = base64.b64encode(bytes.fromhex(md5_of(local_path))).decode()
            r.verified = (want == r.checksum)
            if not r.verified:
                r.note = "stored object's MD5 does not match the file sent"
        else:
            # Not a failure: a composite object has no MD5 to compare. Say which, rather than
            # letting a silent False read as a mismatch.
            r.note = (f"no MD5 on the stored object ({r.checksum_kind or 'no checksum'}); "
                      "size matched but the bytes were not compared")
        return r

    def remove(self, key: str) -> bool:
        out = self._run(["rm", self.uri(key)], timeout=300)
        return out.returncode == 0
