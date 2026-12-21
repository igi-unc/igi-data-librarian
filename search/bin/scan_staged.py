#!/usr/bin/env python3
"""Refuse to commit material that does not belong in a public repository.

    python3 search/bin/scan_staged.py            # what is staged (what a pre-commit hook runs)
    python3 search/bin/scan_staged.py --all      # everything tracked, for an audit
    python3 search/bin/scan_staged.py --files A B

Exit 0 clean, 1 if something was found, 2 if it could not run.

**Why this exists.** Twice in one week a derived artefact carried a filesystem path into this
repository without anyone intending it: a report's prepared tables, and a job export whose
`destination` column is a path by definition. Both were caught by eye. Eyes are the wrong mechanism
for a rule that matters every single commit.

**Why the patterns here are generic.** A scanner that hardcoded the lab's name, its storage mounts
and its members' usernames would publish exactly what it exists to protect, in a file that is itself
public. So this file holds only *shapes* — an absolute path under a common root, a private key
header, a long hex string. Site-specific terms live in a denylist named by `SCAN_DENYLIST` in
`search/config.sh`, which is untracked and outside this repository.

A match is not always a leak. `--allow` and an `allow.txt` beside this script hold the exceptions,
each with a reason, because an unexplained exception is how a scanner stops being trusted.
"""
from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]

# Shapes, not identities. Each is something that should never appear in a public repository
# regardless of whose it is.
PATTERNS: list[tuple[str, str, str]] = [
    ("abs-path-home", r"(?<![\w.])/home/[A-Za-z0-9._-]+", "an absolute path under /home"),
    ("abs-path-users", r"(?<![\w.])/Users/[A-Za-z0-9._-]+", "an absolute path under /Users"),
    ("abs-path-mnt", r"(?<![\w.])/(?:datastore|mnt|nas|scratch|lustre|gpfs)/[A-Za-z0-9._/-]+",
     "an absolute path under a storage mount"),
    ("private-key", r"-----BEGIN (?:RSA |OPENSSH |EC |DSA |PGP )?PRIVATE KEY-----", "a private key"),
    ("token-like", r"\b(?:gh[pousr]_[A-Za-z0-9]{20,}|glpat-[A-Za-z0-9_-]{15,}|sk-[A-Za-z0-9]{20,})\b",
     "something shaped like an access token"),
    ("aws-key", r"\bAKIA[0-9A-Z]{16}\b", "an AWS access key id"),
]

# Files whose whole purpose is to carry example paths.
ALLOWED_FILES = {"search/config.sample.sh", "search/bin/scan_staged.py", "search/bin/allow.txt"}

# Placeholders that look like paths and are not.
PLACEHOLDER = re.compile(r"/path/to/|/your/|<[^>]+>|\$\{?[A-Z_]+\}?|example\.com", re.I)

BINARY_SUFFIXES = {".pdf", ".png", ".jpg", ".jpeg", ".gif", ".sqlite", ".img", ".sif",
                   ".gz", ".bz2", ".zip", ".xz", ".bam", ".cram"}


def config_value(key: str) -> str:
    cfg = REPO / "search" / "config.sh"
    if not cfg.exists():
        return ""
    for line in cfg.read_text().splitlines():
        line = line.strip()
        if line.startswith(f"{key}=") and not line.startswith("#"):
            return line.split("=", 1)[1].strip().strip('"').strip("'")
    return ""


def site_patterns() -> list[tuple[str, str, str]]:
    """Site-specific terms, from a file outside this repository.

    One term per line; a line may be a plain string or /a regex/. Blank lines and # comments are
    ignored. This is where a lab name, a storage mount, a username or an identifier convention goes
    — none of which can be written down here.
    """
    path = config_value("SCAN_DENYLIST")
    if not path:
        return []
    p = Path(os.path.expanduser(path))
    if not p.exists():
        print(f"warning: SCAN_DENYLIST is set but not found: {p}", file=sys.stderr)
        return []
    out = []
    for i, line in enumerate(p.read_text().splitlines(), 1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if len(line) > 2 and line.startswith("/") and line.endswith("/"):
            out.append((f"site:{i}", line[1:-1], "a site-specific term"))
        else:
            out.append((f"site:{i}", re.escape(line), "a site-specific term"))
    return out


def allowances() -> set[str]:
    """`<file>:<pattern-id>:<matched text>` entries that are known-good."""
    p = Path(__file__).resolve().parent / "allow.txt"
    if not p.exists():
        return set()
    return {l.split("#", 1)[0].strip() for l in p.read_text().splitlines()
            if l.strip() and not l.strip().startswith("#")}


def staged_files() -> list[str]:
    out = subprocess.run(["git", "-C", str(REPO), "diff", "--cached", "--name-only",
                          "--diff-filter=ACMR"], capture_output=True, text=True)
    return [f for f in out.stdout.splitlines() if f.strip()]


def tracked_files() -> list[str]:
    out = subprocess.run(["git", "-C", str(REPO), "ls-files"], capture_output=True, text=True)
    return [f for f in out.stdout.splitlines() if f.strip()]


def content_of(rel: str, staged: bool) -> str | None:
    if Path(rel).suffix.lower() in BINARY_SUFFIXES:
        return None
    if staged:
        out = subprocess.run(["git", "-C", str(REPO), "show", f":{rel}"],
                             capture_output=True)
    else:
        out = subprocess.run(["git", "-C", str(REPO), "show", f"HEAD:{rel}"],
                             capture_output=True)
    if out.returncode != 0:
        return None
    try:
        return out.stdout.decode()
    except UnicodeDecodeError:
        return None


def scan(files: list[str], staged: bool) -> list[tuple[str, int, str, str, str]]:
    rules = PATTERNS + site_patterns()
    allowed = allowances()
    hits = []
    for rel in files:
        if rel in ALLOWED_FILES:
            continue
        text = content_of(rel, staged)
        if text is None:
            continue
        for lineno, line in enumerate(text.splitlines(), 1):
            for pid, pattern, why in rules:
                for m in re.finditer(pattern, line):
                    found = m.group(0)
                    if pid.startswith("abs-path") and PLACEHOLDER.search(found):
                        continue
                    if f"{rel}:{pid}:{found}" in allowed:
                        continue
                    hits.append((rel, lineno, pid, why, found))
    return hits


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--all", action="store_true", help="scan everything tracked, not only staged")
    ap.add_argument("--files", nargs="*", help="scan these paths from the working tree")
    a = ap.parse_args()

    if a.files:
        hits = []
        rules = PATTERNS + site_patterns()
        allowed = allowances()
        for rel in a.files:
            p = Path(rel)
            if not p.exists() or p.suffix.lower() in BINARY_SUFFIXES:
                continue
            try:
                text = p.read_text()
            except (UnicodeDecodeError, OSError):
                continue
            for lineno, line in enumerate(text.splitlines(), 1):
                for pid, pattern, why in rules:
                    for m in re.finditer(pattern, line):
                        found = m.group(0)
                        if pid.startswith("abs-path") and PLACEHOLDER.search(found):
                            continue
                        if f"{rel}:{pid}:{found}" in allowed:
                            continue
                        hits.append((rel, lineno, pid, why, found))
    else:
        files = tracked_files() if a.all else staged_files()
        if not files:
            print("nothing to scan")
            return 0
        hits = scan(files, staged=not a.all)

    if not hits:
        print(f"scan clean")
        return 0

    print(f"\nRefusing: {len(hits)} thing(s) that do not belong in a public repository.\n",
          file=sys.stderr)
    for rel, lineno, pid, why, found in hits[:40]:
        shown = found if len(found) < 70 else found[:67] + "..."
        print(f"  {rel}:{lineno}  [{pid}] {why}\n      {shown}", file=sys.stderr)
    if len(hits) > 40:
        print(f"  ... and {len(hits) - 40} more", file=sys.stderr)
    print("\nIf one of these is genuinely safe, add it to search/bin/allow.txt as\n"
          "  <file>:<pattern-id>:<matched text>   # why it is safe\n"
          "An exception without a reason is how a scanner stops being trusted.", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
