#!/usr/bin/env python3
"""Shared tool for an on-disk data search (see docs/search_method.md).

Two jobs, both of which the 2026-12-16 smoke test showed every searcher otherwise
rewrites by hand:

  matrix   Build a patient x data-type matrix from RAFT manifests, excluding control
           rows, and check each library against what is actually on disk.
  xlsx     Dump a spreadsheet's cells as TSV. No openpyxl exists on this cluster or
           in the plotting image, so this reads .xlsx with the standard library.

Usage, from anywhere:

  python3 manifest_matrix.py matrix <manifest.tsv | folder of manifests> \
      [--reads DIR [DIR ...]] [--out PREFIX] [--all-manifests]
  python3 manifest_matrix.py xlsx <file.xlsx> [--sheet NAME] [--max-rows N]

matrix writes PREFIX.matrix.tsv (one row per patient) and prints a summary.
Without --out it prints the matrix to stdout.

Read-only: it never writes inside the data tree. Give --out a path in the search's
own output folder.

Conventions it implements, from the protocol:
  * Run_Name prefix gives the role: ad = tumour DNA, nd = normal DNA, ar = tumour RNA.
  * Control and pseudo-patient rows (CTRL, CNTRL, UNIV, nr-CTRL, ...) are excluded
    from every count and reported separately.
  * Disk wins: a library whose files are not found on disk is recorded as missing and
    does not count towards the patient's data types.
  * Platform is rarely in a manifest. The tag is emitted with ILM assumed and the
    platform_inferred column set, never silently.
  * The filtered manifest is authoritative: files whose names mark a subset
    (complete_pats, valid_pats, ...) are used alone unless --all-manifests is given.
"""
from __future__ import annotations

import os

import argparse
import csv
import pathlib
import re
import sys
import xml.etree.ElementTree as ET
import zipfile
from collections import defaultdict

# Run_Name prefix -> (role, analyte) per the protocol and library_types.yaml.
PREFIX_ROLE = {"ad": ("T", "DNA"), "nd": ("N", "DNA"), "ar": ("T", "RNA"), "nr": ("N", "RNA")}

# Sequencing_Method as manifests spell it -> the assay part of the tag.
ASSAY = {
    "WES": "WES", "WXS": "WES", "WGS": "WGS",
    "RNA": "RNASEQ", "RNA-SEQ": "RNASEQ", "RNASEQ": "RNASEQ", "RNA_SEQ": "RNASEQ",
    "SCRNA": "SCRNA", "SCRNA-SEQ": "SCRNA", "10X": "SCRNA",
    "SCTCR": "SCVDJ", "SCTCR-SEQ": "SCVDJ", "SCVDJ": "SCVDJ", "VDJ": "SCVDJ",
}

# Platform tokens, looked for in a platform column, the Sequencing_Method and the Run_Name.
PLATFORM_HINTS = (
    ("ONT", ("ont", "nanopore", "minion", "promethion", "gridion", "lrwgs", "longread", "long_read")),
    ("PCB", ("pacbio", "hifi", "kinnex", "isoseq", "iso-seq", "sequel", "revio", "pcb")),
    ("ILM", ("illumina", "novaseq", "nextseq", "hiseq", "miseq", "ilm")),
)

# `ntc` is deliberately NOT here: in PL_Mitra_11488 it means normal T cell, and those rows are
# patient-linked libraries with Normal=TRUE, not no-template controls. Excluding it dropped real data
# (added as a control 2026-12-17, removed the same day on evidence).
CONTROL = re.compile(
    r"(^|[^a-z0-9])(ctrl|cntrl|cntl|control|univ|universal|ref|reference|blank|pool|empty)([^a-z0-9]|$)",
    re.I)

# Manifest file names that mark a filtered subset: authoritative when present.
FILTERED = re.compile(r"(complete|valid|final|clean|pass|pruned)[-_]?(pats|patients|samples)?", re.I)


def library_types_path() -> pathlib.Path | None:
    """Where the library-type contract lives. In order: $IGI_LIBRARY_TYPES, then a sibling clone
    of the automaton repository beside this one, which is the usual working layout."""
    env = os.environ.get("IGI_LIBRARY_TYPES", "")
    if env:
        return pathlib.Path(env)
    repo = pathlib.Path(__file__).resolve().parents[2]
    guess = repo.parent / "igi-automaton" / "contracts" / "library_types.yaml"
    return guess if guess.exists() else None


def load_known_tags() -> set[str]:
    """The tags library_types.yaml actually defines, read without a YAML parser.

    An empty set is not an error: it means the contract was not found, and every tag is then
    reported unvalidated rather than silently accepted. Set IGI_LIBRARY_TYPES to point at it."""
    y = library_types_path()
    if y is None:
        return set()
    try:
        return set(re.findall(r"^\s*tag:\s*([A-Z0-9-]+)\s*$", y.read_text(), re.M))
    except OSError:
        return set()


KNOWN_TAGS = load_known_tags()


def is_control(patient: str, run_name: str) -> bool:
    return bool(CONTROL.search(patient or "")) or bool(CONTROL.search(run_name or ""))


def read_table(path: pathlib.Path) -> list[dict]:
    """A manifest as a list of dicts. Tab first, then comma; blank lines skipped."""
    text = path.read_text(errors="replace")
    if not text.strip():
        return []
    delim = "\t" if text.splitlines()[0].count("\t") >= text.splitlines()[0].count(",") else ","
    reader = csv.DictReader(text.splitlines(), delimiter=delim)
    if not reader.fieldnames or not any(
            k in (reader.fieldnames or []) for k in ("Patient_Name", "Run_Name", "File_Prefix")):
        print(f"  note: no header row in {path.name}; skipped (its first line is data)", file=sys.stderr)
        return []
    return [r for r in reader if any((v or "").strip() for v in r.values())]


def looks_like_manifest(path: pathlib.Path) -> bool:
    """A manifest is any table whose header names a patient or a run, whatever its extension.
    68 files under the metadata root end in `.manifest`, and 8 folders hold no .tsv at all."""
    try:
        with path.open(errors="replace") as fh:
            head = fh.readline()
    except OSError:
        return False
    return any(k in head for k in ("Patient_Name", "Run_Name", "File_Prefix"))


def pick_manifests(target: pathlib.Path, all_manifests: bool) -> list[pathlib.Path]:
    if target.is_file():
        return [target]
    exts = (".tsv", ".csv", ".manifest", ".txt", ".tsv2")
    found = sorted(p for p in target.rglob("*")
                   if p.is_file() and p.suffix.lower() in exts and looks_like_manifest(p))
    if all_manifests:
        return found
    filtered = [p for p in found if FILTERED.search(p.stem)]
    return filtered or found


def index_reads(dirs: list[pathlib.Path]) -> set[str]:
    """Every file name under the read directories, for the disk-wins check."""
    names: set[str] = set()
    for d in dirs:
        if not d.exists():
            sys.exit(f"read dir does not exist: {d}\n"
                     "Refusing to run: a missing read directory would silently pass the disk-wins "
                     "check and report sets as complete. Give the right path, or omit --reads and "
                     "say in the row that no disk check was done.")
        for p in d.rglob("*"):
            if p.is_file() or (p.is_symlink() and p.exists()):   # p.exists() follows the link
                names.add(p.name)
    return names


def on_disk(prefix: str, names: set[str]) -> bool:
    if not prefix:
        return False
    return any(n.startswith(prefix) for n in names)


def build(target: pathlib.Path, reads: list[pathlib.Path], all_manifests: bool):
    manifests = pick_manifests(target, all_manifests)
    if not manifests:
        sys.exit(f"no manifest found under {target} (looked for .tsv, .csv, .manifest, .txt, .tsv2 with a Patient_Name, Run_Name or File_Prefix header)")
    names = index_reads(reads) if reads else set()

    per_patient: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    missing: dict[str, list[str]] = defaultdict(list)
    controls: set[str] = set()
    role_source: dict[str, str] = {}
    platform_source: dict[str, str] = {}
    role_disagree: list[str] = []
    seen: set[tuple] = set()
    duplicates = [0]
    unmapped: list[str] = []
    rows_read = 0

    for m in manifests:
        for row in read_table(m):
            rows_read += 1
            run = (row.get("Run_Name") or "").strip()
            pat = (row.get("Patient_Name") or "").strip()
            # Folders hold overlapping manifests (full beside pruned and per-subset copies). Count each
            # library once, keyed by what identifies it, or totals double.
            key = (pat, run, (row.get("File_Prefix") or "").strip())
            if key in seen:
                duplicates[0] += 1
                continue
            seen.add(key)
            if is_control(pat, run):
                controls.add(pat or run)
                continue
            if not pat:
                continue
            pre = run.split("_")[0].split("-")[0].lower()[:2]
            role_analyte = PREFIX_ROLE.get(pre)
            method = (row.get("Sequencing_Method") or "").strip().upper()
            assay = ASSAY.get(method)
            norm = (row.get("Normal") or "").strip().upper()
            has_norm = norm in ("TRUE", "T", "YES", "1", "FALSE", "F", "NO", "0")
            # Most manifests do NOT follow the ad/nd/ar/nr convention: study and assay names are
            # common Run_Name prefixes. Fall back to the Normal column for the role, and count a row
            # unmapped only when the assay itself cannot be read.
            if not assay or not (role_analyte or has_norm):
                unmapped.append(f"{m.name}: Run_Name={run or '-'} Sequencing_Method={method or '-'} Normal={norm or '-'}")
                continue
            # The Normal column is the explicit field and wins in BOTH directions where it is
            # present; a prefix that disagrees with it is recorded, not silently preferred. An
            # `nr-` row marked Normal=FALSE is tumour RNA, which the prefix alone would get wrong.
            if has_norm:
                role = "N" if norm in ("TRUE", "T", "YES", "1") else "T"
                if role_analyte and role_analyte[0] != role:
                    role_disagree.append(f"{m.name}: {run} prefix says {role_analyte[0]}, Normal={norm}")
                    role_source[pat] = f"Normal column (disagrees with the {pre} prefix)"
                else:
                    role_source[pat] = "Normal column"
            else:
                role = role_analyte[0]
                role_source[pat] = "Run_Name prefix (no Normal column)"
            hay = " ".join([
                (row.get("Platform") or row.get("platform") or row.get("Sequencing_Platform") or ""),
                method, run,
            ]).lower()
            platform, plat_known = "ILM", False
            for code, tokens in PLATFORM_HINTS:
                if any(t in hay for t in tokens):
                    platform, plat_known = code, True
                    break
            if plat_known:
                platform_source[pat] = "stated or named in the manifest"
            else:
                platform_source.setdefault(pat, "ILM assumed; no platform stated")
            tag = f"{role}-{assay}-{platform}"
            # library_types.yaml has no normal-role single-cell tag, yet normal (T-cell) single-cell
            # libraries exist in the lab's own cohorts. Mark such a tag rather than inventing it.
            if tag not in KNOWN_TAGS:
                tag += " (no-tag)"
            prefix = (row.get("File_Prefix") or "").strip()
            if names and not on_disk(prefix, names):
                missing[pat].append(f"{tag}:{prefix or run}")
                continue
            per_patient[pat][tag] += 1

    tags = sorted({t for p in per_patient.values() for t in p})
    out_rows = []
    for pat in sorted(per_patient):
        have = per_patient[pat]
        lens_set = all(any(t.startswith(x) for t in have) for x in ("T-WES", "N-WES", "T-RNASEQ")) \
            or all(any(t.startswith(x) for t in have) for x in ("T-WGS", "N-WGS", "T-RNASEQ"))
        beyond = sorted(t for t in have if not t.startswith(("T-WES", "N-WES", "T-WGS", "N-WGS", "T-RNASEQ")))
        out_rows.append({
            "patient": pat,
            **{t: have.get(t, 0) for t in tags},
            "types_present": len(have),
            "libraries": sum(have.values()),
            "lens_minimum_set": "yes" if lens_set else ("partial" if have else "no"),
            "beyond_minimum_set": ";".join(beyond) or "none",
            "files_on_disk": "all" if not missing.get(pat) else "missing: " + ";".join(missing[pat]),
            "platform_inferred": platform_source.get(pat, "ILM assumed; no platform stated"),
            "role_source": role_source.get(pat, "Run_Name prefix"),
        })
    return out_rows, tags, dict(manifests=[m.name for m in manifests], rows_read=rows_read,
                                controls=sorted(controls), unmapped=unmapped,
                                role_disagree=role_disagree, duplicates=duplicates[0],
                                missing={k: v for k, v in missing.items() if v})


def write_matrix(rows, tags, out: pathlib.Path | None):
    cols = ["patient"] + tags + ["types_present", "libraries", "lens_minimum_set",
                                 "beyond_minimum_set", "files_on_disk", "platform_inferred",
                                 "role_source"]
    handle = out.open("w", newline="") if out else sys.stdout
    try:
        w = csv.DictWriter(handle, fieldnames=cols, delimiter="\t", extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    finally:
        if out:
            handle.close()


def cmd_matrix(a):
    rows, tags, info = build(pathlib.Path(a.target), [pathlib.Path(r) for r in a.reads or []], a.all_manifests)
    out = pathlib.Path(a.out + ".matrix.tsv") if a.out else None
    write_matrix(rows, tags, out)
    n_lens = sum(1 for r in rows if r["lens_minimum_set"] == "yes")
    n_beyond = sum(1 for r in rows if r["beyond_minimum_set"] != "none")
    print(f"\nmanifests used ({len(info['manifests'])}): {', '.join(info['manifests'][:6])}"
          f"{' ...' if len(info['manifests']) > 6 else ''}", file=sys.stderr)
    print(f"rows read: {info['rows_read']}", file=sys.stderr)
    print(f"patients (controls excluded): {len(rows)}", file=sys.stderr)
    print(f"controls excluded ({len(info['controls'])}): {', '.join(info['controls']) or 'none'}", file=sys.stderr)
    print(f"data types seen: {', '.join(tags) or 'none'}", file=sys.stderr)
    print(f"patients with the LENS minimum set: {n_lens}", file=sys.stderr)
    print(f"patients with anything beyond it: {n_beyond}", file=sys.stderr)
    if info["missing"]:
        print(f"patients with libraries NOT on disk: {len(info['missing'])} "
              f"(disk wins: those types are not counted)", file=sys.stderr)
    if info["duplicates"]:
        print(f"duplicate rows skipped across overlapping manifests: {info['duplicates']}", file=sys.stderr)
    if info["role_disagree"]:
        print(f"rows where the Run_Name prefix and the Normal column disagree "
              f"({len(info['role_disagree'])}; the Normal column was used):", file=sys.stderr)
        for d in info["role_disagree"][:6]:
            print(f"    {d}", file=sys.stderr)
    if info["unmapped"]:
        print(f"rows whose Run_Name/Sequencing_Method did not map ({len(info['unmapped'])}):", file=sys.stderr)
        for u in info["unmapped"][:10]:
            print(f"    {u}", file=sys.stderr)
    if out:
        print(f"wrote {out}", file=sys.stderr)


def cmd_xlsx(a):
    """Dump .xlsx cells as TSV using only the standard library."""
    path = pathlib.Path(a.file)
    ns = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
    with zipfile.ZipFile(path) as z:
        shared: list[str] = []
        if "xl/sharedStrings.xml" in z.namelist():
            root = ET.fromstring(z.read("xl/sharedStrings.xml"))
            for si in root.findall(f"{ns}si"):
                shared.append("".join(t.text or "" for t in si.iter(f"{ns}t")))
        sheets = []
        if "xl/workbook.xml" in z.namelist():
            wb = ET.fromstring(z.read("xl/workbook.xml"))
            sheets = [s.get("name") for s in wb.iter(f"{ns}sheet")]
        def sheet_no(n: str) -> int:
            m = re.search(r"sheet(\d+)\.xml$", n)
            return int(m.group(1)) if m else 0
        targets = [n for n in z.namelist() if re.search(r"xl/worksheets/sheet\d+\.xml$", n)]
        for i, name in enumerate(sorted(targets, key=sheet_no)):
            label = sheets[i] if i < len(sheets) else name
            if a.sheet and a.sheet != label:
                continue
            print(f"## sheet: {label}")
            root = ET.fromstring(z.read(name))
            for n, row in enumerate(root.iter(f"{ns}row")):
                if a.max_rows and n >= a.max_rows:
                    print(f"## ... truncated at {a.max_rows} rows")
                    break
                cells = []
                for c in row.findall(f"{ns}c"):
                    v = c.find(f"{ns}v")
                    text = ""
                    if v is not None and v.text is not None:
                        text = shared[int(v.text)] if c.get("t") == "s" and v.text.isdigit() else v.text
                    elif c.find(f"{ns}is") is not None:
                        text = "".join(t.text or "" for t in c.find(f"{ns}is").iter(f"{ns}t"))
                    cells.append(text.replace("\t", " ").replace("\n", " "))
                print("\t".join(cells))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    m = sub.add_parser("matrix", help="patient x data-type matrix from RAFT manifests")
    m.add_argument("target", help="a manifest file, or a folder holding manifests")
    m.add_argument("--reads", nargs="*", help="directories to check files against (disk wins)")
    m.add_argument("--out", help="output prefix; writes PREFIX.matrix.tsv")
    m.add_argument("--all-manifests", action="store_true",
                   help="use every manifest, not only the filtered one")
    m.set_defaults(func=cmd_matrix)
    x = sub.add_parser("xlsx", help="dump a spreadsheet's cells as TSV (no openpyxl needed)")
    x.add_argument("file")
    x.add_argument("--sheet")
    x.add_argument("--max-rows", type=int, default=200)
    x.set_defaults(func=cmd_xlsx)
    a = ap.parse_args()
    a.func(a)


if __name__ == "__main__":
    main()
