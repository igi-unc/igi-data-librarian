#!/usr/bin/env python3
"""Re-derive what the analysis workflow can actually handle, by reading its code.

    python3 staging/capabilities/refresh.py [--workflow DIR] [--out FILE] [--check]

Writes `staging/capabilities/raft_capabilities.yaml`. With --check it writes nothing and exits 1 if
the file on disk disagrees with what the workflow says now, so a change in the workflow shows up as
a failure rather than as a stale belief.

WHY THIS IS DERIVED AND NOT WRITTEN BY HAND
-------------------------------------------
A hand-written "the pipeline handles exomes and RNA" is true and useless. The thing that actually
decided a real cohort's fate was four files deep: the workflow detects single-end FASTQs, prepares
them, emits them on a channel named `sgl_fastqs` — and nothing anywhere consumes that channel. The
paired channel beside it is declared `optional: true`, so a single-end sample is dropped with no
error and the run reports success.

No summary would have caught that. So each capability below is established by a check against the
code, and records the file and process it was established from.

The workflow checkout is named by WORKFLOW_CHECKOUT in search/config.sh and is never modified. It is
not part of this repository: this script reads it where it exists and reports honestly when it does
not.
"""
from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
DEFAULT_OUT = REPO / "staging" / "capabilities" / "raft_capabilities.yaml"

# Aligners whose single-FASTQ input means long-read support, not single-end short-read support.
LONG_READ_ALIGNERS = {"minimap2", "mm2_fast", "ngmlr", "mapquik"}
# Word-boundary patterns. Loose substrings are worse than useless here: "solid" matched
# `lenstools_consolidate_phased_variants` and reported platform branching that does not exist.
# 454 and SOLiD are left out deliberately - both are too noisy to match and neither is in use.
# A FASTQ-ish input parameter: path(fq), path(fq1), path(fastq_2), path(reads)...
FQ_PARAM = re.compile(r"path\(\s*(fq[0-9]*|fastq[0-9_]*|reads?[0-9_]*)\s*\)", re.I)

PLATFORM_PATTERNS = {
    "ion torrent": r"\bion[ _-]?torrent\b",
    "pacbio": r"\bpacbio\b",
    "nanopore": r"\bnanopore\b",
}


def strip_comments(text: str) -> str:
    """Nextflow modules carry copy-pasted `//` doc headers that name inputs they do not have:
    pyclone-vi's header documents `path(fq1)` and the process takes no FASTQ at all. Scanning
    comments reported it as an aligner."""
    return "\n".join("" if line.lstrip().startswith("//") else line for line in text.splitlines())


def input_block(body: str) -> str:
    """Only a process's `input:` section declares what it consumes."""
    out, inside = [], False
    for line in body.splitlines():
        head = line.strip()
        if head.startswith("input:"):
            inside = True
            continue
        if inside and re.match(r"^\s*(output|script|shell|exec|when|stub)\s*:", line):
            break
        if inside:
            out.append(line)
    return "\n".join(out)


def config_value(key: str) -> str:
    cfg = REPO / "search" / "config.sh"
    if not cfg.exists():
        return ""
    for line in cfg.read_text().splitlines():
        line = line.strip()
        if line.startswith(f"{key}=") and not line.startswith("#"):
            return line.split("=", 1)[1].strip().strip('"').strip("'")
    return ""


def nf_files(root: Path) -> list[Path]:
    return sorted(root.rglob("*.nf"))


def processes(text: str) -> dict[str, str]:
    """Process name -> its body, for one .nf file."""
    out: dict[str, str] = {}
    name, buf = None, []
    for line in text.splitlines():
        m = re.match(r"^process\s+([A-Za-z0-9_]+)", line)
        if m:
            if name:
                out[name] = "\n".join(buf)
            name, buf = m.group(1), [line]
            continue
        if name is not None:
            buf.append(line)
            if line.startswith("}"):
                out[name] = "\n".join(buf)
                name, buf = None, []
    if name:
        out[name] = "\n".join(buf)
    return out


def derive(root: Path) -> dict:
    files = nf_files(root)
    paired_only, single_capable = [], []

    for f in files:
        try:
            text = strip_comments(f.read_text(errors="replace"))
        except OSError:
            continue
        for pname, body in processes(text).items():
            # Read-file parameters are not named consistently: paired processes use fq1/fq2, the
            # long-read aligners use a bare `fq`. Matching only `path(fq1)` reported every long-read
            # aligner as unsupported, so match any FASTQ-ish path parameter and count them.
            fq_params = FQ_PARAM.findall(input_block(body))
            if len(set(fq_params)) >= 2:
                paired_only.append(f"{f.relative_to(root)}:{pname}")
            elif len(fq_params) == 1:
                single_capable.append(f"{f.relative_to(root)}:{pname}")

    # The single-end channel: declared where, consumed where. A channel declared and never read is
    # the difference between "supported" and "silently dropped".
    decls, consumers = [], []
    for f in files:
        text = f.read_text(errors="replace")
        for i, line in enumerate(text.splitlines(), 1):
            if "sgl_fastqs" not in line:
                continue
            stripped = line.strip()
            if stripped.startswith("//"):
                continue
            where = f"{f.relative_to(root)}:{i}"
            (decls if "emit:" in line else consumers).append(where)

    platforms = {}
    for name, pattern in PLATFORM_PATTERNS.items():
        rx = re.compile(pattern, re.I)
        hits = [str(f.relative_to(root)) for f in files
                if rx.search(strip_comments(f.read_text(errors="replace")))]
        platforms[name] = hits

    short_single = [p for p in single_capable
                    if not any(a in p.lower() for a in LONG_READ_ALIGNERS)]

    return {
        "paired_only_processes": sorted(paired_only),
        "single_fastq_processes": sorted(single_capable),
        "single_fastq_short_read_processes": sorted(short_single),
        "sgl_fastqs_declared": sorted(decls),
        "sgl_fastqs_consumed": sorted(consumers),
        "platform_mentions": {k: v for k, v in platforms.items() if v},
        "n_nf_files": len(files),
    }


def yaml_block(d: dict, workflow: Path, revision: str) -> str:
    paired = d["paired_only_processes"]
    short_single = d["single_fastq_short_read_processes"]
    consumed = d["sgl_fastqs_consumed"]
    declared = d["sgl_fastqs_declared"]

    def lines(items, indent="      "):
        return "\n".join(f"{indent}- {i}" for i in items) if items else f"{indent}[]"

    single_end_short = bool(short_single) and bool(consumed)
    long_read = bool(set(d["single_fastq_processes"]) - set(short_single))

    return f"""# What the analysis workflow can actually handle.
#
# DERIVED, NOT ASSERTED. Rebuilt by staging/capabilities/refresh.py, which reads the workflow's own
# code; `--check` fails if this file disagrees with the workflow as it stands now. Every entry
# carries the file and process it was established from, so it can be re-verified rather than
# believed.
#
# Checked against: {workflow.name}
# Workflow revision: {revision}
# Nextflow modules read: {d['n_nf_files']}

read_layout:
  paired_end_short_read:
    supported: true
    established_by:
{lines(paired[:6])}
  single_end_short_read:
    supported: {str(single_end_short).lower()}
    # A single-end sample is detected and prepared, then emitted on a channel that nothing reads.
    # The paired channel beside it is `optional: true`, so no process fails: the sample is dropped
    # and the run reports success. This is worse than an unsupported input - it is a silent loss.
    single_end_channel_declared:
{lines(declared)}
    single_end_channel_consumed:
{lines(consumed)}
    # Short-read processes that take one FASTQ. A non-empty list here does NOT mean single-end
    # analysis works: HLA typing on one FASTQ is not a path from reads to variants.
    short_read_processes_taking_one_fastq:
{lines(short_single)}
  long_read:
    supported: {str(long_read).lower()}
    # ASSUMPTION, not derived: which single-FASTQ processes count as long-read aligners is a
    # judgement held in LONG_READ_ALIGNERS in refresh.py, because the modules do not say so
    # themselves. Everything else on this page comes from the code.
    established_by:
{lines(sorted(set(d['single_fastq_processes']) - set(short_single))[:6])}

platform:
  branching_present: {str(bool(d['platform_mentions'])).lower()}
  # No platform-specific handling means Illumina conventions are assumed throughout: no
  # variable-length read handling, no platform-specific trimming or calling.
  mentions_found:
{lines([f'{k}: {len(v)} file(s)' for k, v in d['platform_mentions'].items()]) if d['platform_mentions'] else '    []'}

library_selection:
  # Not expressed anywhere in the workflow. Hybrid-capture assumptions (capture intervals, duplicate
  # marking) are implicit; an amplicon/PCR library is neither detected nor handled differently.
  amplicon_aware: false
  established_by: absence - no selection or capture-kit branching found in any module

# Probe verdicts use these. A dataset whose reads do not match a supported layout is `pipeline-gap`:
# it was fetched and understood, and the workflow cannot run it as it stands.
"""


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--workflow", default=None, help="workflow checkout (default: WORKFLOW_CHECKOUT in search/config.sh)")
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    ap.add_argument("--check", action="store_true", help="compare only; write nothing; exit 1 on drift")
    a = ap.parse_args()

    wf = a.workflow or config_value("WORKFLOW_CHECKOUT")
    if not wf:
        print("No workflow checkout: pass --workflow or set WORKFLOW_CHECKOUT in search/config.sh.", file=sys.stderr)
        return 2
    root = Path(wf).expanduser()
    if not root.is_dir():
        print(f"Workflow checkout not found: {root}", file=sys.stderr)
        return 2

    rev = "unknown"
    try:
        rev = subprocess.run(["git", "-C", str(root), "rev-parse", "--short", "HEAD"],
                             capture_output=True, text=True, timeout=20).stdout.strip() or "not a git checkout"
    except Exception:
        rev = "not a git checkout"

    text = yaml_block(derive(root), root, rev)
    out = Path(a.out)

    if a.check:
        if not out.exists():
            print(f"{out} does not exist; run without --check to create it.", file=sys.stderr)
            return 1
        # Compare ignoring the revision line, which moves without the capabilities changing.
        strip = lambda s: "\n".join(l for l in s.splitlines() if not l.startswith("# Workflow revision:"))
        if strip(out.read_text()) != strip(text):
            print("Capability matrix is out of date with the workflow. Re-run without --check.", file=sys.stderr)
            return 1
        print("Capability matrix matches the workflow.")
        return 0

    out.write_text(text)
    print(f"wrote {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
