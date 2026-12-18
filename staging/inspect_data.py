#!/usr/bin/env python3
"""Read the data that arrived, and check it against what the pipeline can handle.

Two steps, kept apart on purpose:

  observe()  - what the files actually are, read from the files
  assess()   - whether the pipeline can run that, read from the capability matrix

The record's own claims are carried alongside but never substituted for either. The rule is the same
one the searches use - the source decides, not the claim - applied one level deeper: here the data
is the source, and the repository record is the claim. A record that says PAIRED while one FASTQ
arrives is a disagreement worth reporting, not a field to trust.
"""
from __future__ import annotations

import gzip
import statistics
from dataclasses import dataclass, field
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parents[1]
CAPABILITIES = REPO / "staging" / "capabilities" / "raft_capabilities.yaml"

# How many reads to measure. Enough for a stable length distribution, small enough to stay quick:
# a probe is a test, not an analysis.
SAMPLE_READS = 200_000


@dataclass
class Observation:
    layout: str = "NA"                 # paired | single | NA (could not be read)
    n_fastq: int = 0
    read_len_mean: float | None = None
    read_len_min: int | None = None
    read_len_max: int | None = None
    frac_under_50: float | None = None
    reads_sampled: int = 0
    conversion_required: bool = False
    conversion_tool: str = ""
    note: str = ""


@dataclass
class Assessment:
    verdict: str                        # pipeline-ready | pipeline-gap
    blockers: list[str] = field(default_factory=list)
    advisories: list[str] = field(default_factory=list)

    @property
    def blocking_reason(self) -> str:
        return "; ".join(self.blockers) if self.blockers else "NA"


def observe(paths: list[Path], kind: str) -> Observation:
    """What the fetched files are.

    `.sra` is reported as needing conversion rather than guessed at: the reads cannot be measured
    without a tool the probe deliberately does not run.
    """
    if kind == "sra":
        return Observation(
            conversion_required=True,
            conversion_tool="fasterq-dump (sra-tools)",
            note="reads not measured: the archive must be converted first, which a probe does not do",
        )

    fastqs = [p for p in paths if p.name.endswith((".fastq.gz", ".fq.gz", ".fastq", ".fq"))]
    obs = Observation(n_fastq=len(fastqs))
    if not fastqs:
        obs.note = "no FASTQ among the fetched files"
        return obs

    # Layout from the files themselves. One file is single-end; two or more mates are paired.
    obs.layout = "single" if len(fastqs) == 1 else "paired"

    lengths: list[int] = []
    opener = gzip.open if fastqs[0].name.endswith(".gz") else open
    try:
        with opener(fastqs[0], "rt", errors="replace") as fh:
            for i, line in enumerate(fh):
                if i % 4 == 1:
                    lengths.append(len(line.rstrip("\n")))
                    if len(lengths) >= SAMPLE_READS:
                        break
    except OSError as e:
        obs.note = f"could not read reads: {e}"
        return obs

    if lengths:
        obs.reads_sampled = len(lengths)
        obs.read_len_mean = round(statistics.fmean(lengths), 1)
        obs.read_len_min = min(lengths)
        obs.read_len_max = max(lengths)
        obs.frac_under_50 = round(sum(1 for l in lengths if l < 50) / len(lengths), 4)
    return obs


def load_capabilities(path: Path = CAPABILITIES) -> dict:
    if not path.exists():
        raise FileNotFoundError(
            f"No capability matrix at {path}. Run staging/capabilities/refresh.py first; a probe "
            "that cannot say what the pipeline handles has nothing to assess against.")
    return yaml.safe_load(path.read_text())


def assess(obs: Observation, claimed: dict, caps: dict | None = None,
           layout_source: str | None = None) -> Assessment:
    """Can the pipeline run this?

    A blocker means it cannot, as the pipeline stands. An advisory means it will run and the result
    may not be trustworthy - a different thing, and not the probe's call to make.
    """
    caps = caps or load_capabilities()
    layout_caps = caps.get("read_layout", {})
    blockers: list[str] = []
    advisories: list[str] = []

    # Layout. Observed first; the record's claim only where nothing could be read.
    layout = obs.layout if obs.layout != "NA" else (claimed.get("layout") or "NA")
    # Saying "observed" of a layout nobody looked at would be the same error this whole project
    # keeps correcting, so the caller may name where the layout came from.
    source_of_layout = layout_source or (
        "observed" if obs.layout != "NA" else "claimed (nothing could be read)")

    if layout == "single":
        se = layout_caps.get("single_end_short_read", {})
        if not se.get("supported", False):
            consumed = se.get("single_end_channel_consumed") or []
            declared = se.get("single_end_channel_declared") or []
            detail = ("the single-end channel is declared at "
                      f"{', '.join(declared) or 'an unknown location'} and consumed nowhere"
                      if declared and not consumed else "no single-end short-read path exists")
            blockers.append(
                f"single-end reads ({source_of_layout}) are not supported: {detail}. "
                "Samples are dropped without an error and the run reports success.")
    elif layout == "paired":
        if not layout_caps.get("paired_end_short_read", {}).get("supported", False):
            blockers.append(f"paired-end reads ({source_of_layout}) are not supported")
    else:
        advisories.append("read layout could not be established from the data or the record")

    # Platform. Not a blocker on its own: the pipeline will run, but it assumes Illumina conventions
    # throughout, and nothing branches on platform.
    platform = (claimed.get("platform") or "").strip()
    if platform and platform.upper() not in ("ILLUMINA", ""):
        if not caps.get("platform", {}).get("branching_present", False):
            advisories.append(
                f"platform is {platform} and the pipeline has no platform branching: "
                "Illumina conventions are assumed throughout")

    # Variable read length is the practical face of that assumption.
    if obs.frac_under_50 is not None and obs.frac_under_50 > 0.01:
        advisories.append(
            f"{obs.frac_under_50:.1%} of sampled reads are under 50 bp "
            f"(range {obs.read_len_min}-{obs.read_len_max} bp)")

    # Library selection.
    selection = (claimed.get("selection") or "").strip().upper()
    if selection in ("PCR", "AMPLICON", "RANDOM PCR"):
        if not caps.get("library_selection", {}).get("amplicon_aware", False):
            advisories.append(
                f"library selection is {selection} (amplicon, not hybrid capture) and the pipeline "
                "is not amplicon-aware: capture-interval and duplicate-marking assumptions do not hold")

    if obs.conversion_required:
        advisories.append(f"delivered format needs conversion first ({obs.conversion_tool})")

    return Assessment(
        verdict="pipeline-gap" if blockers else "pipeline-ready",
        blockers=blockers,
        advisories=advisories,
    )
