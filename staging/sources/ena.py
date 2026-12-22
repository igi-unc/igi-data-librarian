#!/usr/bin/env python3
"""ENA / EBI: FASTQ served over anonymous HTTPS.

Open, no account, and it hands over FASTQ directly, which is what the pipeline wants. Two things to
know before preferring it:

**It can serve fewer reads than the run actually has.** For 10x runs ENA serves only the cDNA read;
the index and barcode reads exist but are not offered. A previous project hit this and switched to
the NCBI route with `--include-technical` to get all three. So this source compares the number of
FASTQ files offered against what the record claims the layout is, and says so when they disagree
rather than quietly handing back a short list.

**Its transfer host drops connections, and a counted retry budget is the wrong defence.** Measured
on one real probe of a 3.27 GB file from a compute node: three attempts reached 24%, eight reached
86% over 47 minutes — about one attempt short — and its 3.31 GB mate never started. Each attempt
that connected resumed and advanced; what ended the run was the budget, not the host.

So retries here are **progress-aware**: only consecutive attempts that move nothing count against
the budget, under an hour-per-file ceiling. And this source is **not selected automatically for
files over 2 GB** where another serves the same run — not because it cannot do it, but because the
mirror does it 20x faster without dropping anything. Below 2 GB it is reliable and direct, and it
remains the only source that can enumerate a study at all.
"""
from __future__ import annotations

import csv
import io
import re
import subprocess

from .base import RemoteFile, Source, SourceCapabilities

PORTAL = "https://www.ebi.ac.uk/ena/portal/api/filereport"
FIELDS = ("run_accession,sample_alias,sample_accession,library_strategy,library_layout,"
          "library_selection,instrument_platform,instrument_model,read_count,"
          "fastq_ftp,fastq_bytes,fastq_md5,submitted_ftp,sra_ftp")

# What this source is willing to be asked about.
ACC = re.compile(r"^(PRJ[EDN][A-Z]\d+|[SED]RR\d+|[SED]RS\d+|[SED]RP\d+|[SED]RX\d+|SAM[END][A-Z]?\d+)$", re.I)


class EnaSource(Source):
    enumerates = True
    name = "ena"

    def capabilities(self) -> SourceCapabilities:
        return SourceCapabilities(
            name=self.name,
            requires_credentials=False,
            access_tier="open",
            delivers="fastq",
            supports_resume=True,
            supports_ranges=True,
            # Measured, not guessed: on one real probe this host closed a transfer with 2.47 GB
            # still to come and refused the next connection outright, three times each. Resume
            # means an extra attempt continues rather than restarts, so patience is cheap here and
            # three attempts is simply too few.
            # Six consecutive no-progress attempts, not six attempts: every attempt that connects
            # to this host resumes and advances, and giving up on those was the real fault. A fixed
            # count of 3 stopped at 24% of a 3.27 GB file and 8 stopped at 86% - about one attempt
            # short - which is what showed the count itself to be the wrong abstraction.
            fetch_attempts=6,
            # An hour per file. Long enough for a multi-GB transfer that keeps advancing at this
            # host's rate, short enough that a dribbling connection is abandoned rather than
            # occupying a worker all day.
            fetch_max_seconds=3600,
            # Do not pick this route automatically for anything over 2 GB while another source
            # serves the same run. Below that it is reliable; above it, the mirror is 20x faster
            # and does not drop connections.
            auto_select_max_bytes=2_000_000_000,
            caveats=(
                "serves only the cDNA read of 10x runs; index and barcode reads are not offered",
                "transfer host closes connections mid-stream and refuses connections for long "
                "stretches; a multi-GB file may not complete even with eight resumed attempts",
            ),
        )

    def handles(self, accession: str) -> bool:
        return bool(ACC.match(accession.strip()))

    def _query(self, accession: str) -> list[dict]:
        cmd = ["curl", "--fail", "--silent", "--show-error", "--max-time", "120",
               "--get", PORTAL,
               "--data-urlencode", f"accession={accession}",
               "--data-urlencode", "result=read_run",
               "--data-urlencode", f"fields={FIELDS}",
               "--data-urlencode", "format=tsv"]
        out = subprocess.run(cmd, capture_output=True, text=True)
        if out.returncode != 0:
            raise RuntimeError(f"ENA portal query failed: {out.stderr.strip()[:200]}")
        return list(csv.DictReader(io.StringIO(out.stdout), delimiter="\t"))

    def resolve(self, accession: str) -> list[RemoteFile]:
        files: list[RemoteFile] = []
        for row in self._query(accession):
            run = row.get("run_accession", "")
            urls = [u for u in (row.get("fastq_ftp") or "").split(";") if u]
            sizes = [s for s in (row.get("fastq_bytes") or "").split(";") if s]
            md5s = [m for m in (row.get("fastq_md5") or "").split(";") if m]
            layout = (row.get("library_layout") or "").strip().upper() or None

            note = ""
            # The 10x / paired shortfall. PAIRED with one file means ENA is not offering everything
            # the run contains; the SRA route will. Say so here, where a person can act on it.
            if layout == "PAIRED" and len(urls) < 2:
                note = (f"ENA offers {len(urls)} FASTQ for a run the record calls PAIRED - "
                        "reads are missing from this route; use the SRA mirror")
            submitted = [u for u in (row.get("submitted_ftp") or "").split(";") if u]
            if submitted and len(submitted) > len(urls):
                note = (note + "; " if note else "") + \
                    f"{len(submitted)} submitted files against {len(urls)} FASTQ offered"

            for i, url in enumerate(urls):
                files.append(RemoteFile(
                    accession=run,
                    name=url.rsplit("/", 1)[-1],
                    url="https://" + url if not url.startswith("http") else url,
                    bytes_expected=int(sizes[i]) if i < len(sizes) and sizes[i].isdigit() else None,
                    md5_published=md5s[i] if i < len(md5s) else None,
                    kind="fastq",
                    claimed_layout={"PAIRED": "paired", "SINGLE": "single"}.get(layout),
                    claimed_platform=(row.get("instrument_platform") or "").strip() or None,
                    claimed_selection=(row.get("library_selection") or "").strip() or None,
                    note=note,
                ))

            if not urls:
                files.append(RemoteFile(
                    accession=run, name=f"{run}.no-fastq", url="", kind="fastq",
                    claimed_layout={"PAIRED": "paired", "SINGLE": "single"}.get(layout),
                    note="ENA lists no FASTQ for this run; try the SRA mirror",
                ))
        return files

    def runs_for_sample(self, accession: str, sample_alias: str) -> list[str]:
        """Run accessions belonging to one sample. A sample can hold several runs - one project met
        eight runs per sample that had to be merged - so a probe must take them all, not the first."""
        return [r["run_accession"] for r in self._query(accession)
                if r.get("sample_alias", "") == sample_alias]

    def patients(self, accession: str, patient_regex: str | None = None) -> list[dict]:
        """Samples grouped into patients.

        There is no universal patient field in a sequence archive. Aliases often encode it -
        `MMCL_00068_tumour`, `MMCL_00068_normal`, `MMCL_00068_RNA` are one person - but the encoding
        is per study, so it cannot be guessed safely. `patient_regex` names it, with its first
        capture group the patient key; without one, each sample stands alone and the caller is told
        so, because probing one library of a patient and calling it "a patient's data" would be
        a quiet lie.
        """
        rx = re.compile(patient_regex) if patient_regex else None
        groups: dict[str, dict] = {}
        for s in self.samples(accession):
            key, grouped = s["sample"], False
            if rx:
                m = rx.search(s["sample"])
                if m:
                    key = m.group(1) if m.groups() else m.group(0)
                    grouped = True
            g = groups.setdefault(key, {"sample": key, "runs": [], "bytes": 0, "strategies": set(),
                                        "layout": set(), "platform": set(), "libraries": [],
                                        "grouped": grouped})
            g["runs"].extend(s["runs"])
            g["libraries"].append(s["sample"])
            g["bytes"] += s["bytes"]
            for k in ("strategies", "layout", "platform"):
                g[k].update(s[k])
        for g in groups.values():
            for k in ("strategies", "layout", "platform"):
                g[k] = sorted(x for x in g[k] if x)
        return list(groups.values())

    def samples(self, accession: str) -> list[dict]:
        """One entry per sample in a study, with what the record claims about it."""
        seen: dict[str, dict] = {}
        for r in self._query(accession):
            alias = r.get("sample_alias") or r.get("sample_accession") or r.get("run_accession")
            e = seen.setdefault(alias, {"sample": alias, "runs": [], "bytes": 0,
                                        "strategies": set(), "layout": set(), "platform": set()})
            e["runs"].append(r.get("run_accession", ""))
            e["bytes"] += sum(int(s) for s in (r.get("fastq_bytes") or "").split(";") if s.isdigit())
            e["strategies"].add((r.get("library_strategy") or "").strip())
            e["layout"].add((r.get("library_layout") or "").strip())
            e["platform"].add((r.get("instrument_platform") or "").strip())
        for e in seen.values():
            for k in ("strategies", "layout", "platform"):
                e[k] = sorted(x for x in e[k] if x)
        return list(seen.values())

    def enumerate_patients(self, accession: str, patient_regex: str | None = None) -> list[dict]:
        return self.patients(accession, patient_regex)
