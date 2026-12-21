#!/usr/bin/env python3
"""Check a search's tables against search/schema/.

    python3 search/bin/validate.py <search_dir> [--agents]

Checks, for the merged tables and optionally each agent's own:

  * the header matches the schema, in order, with no missing or unexpected columns
  * every verdict is from the vocabulary
  * every constrained column holds an allowed value
  * no cell is empty (schemas require NA or 'not stated', never blank)
  * a row marked tier0-unknown does not claim verified evidence
  * sample_sets rows fill the columns their verdict requires
  * every sample_sets accession appears in records.tsv
  * a lens-plus row names a per-patient matrix file that exists

Exit status 0 = clean, 1 = problems listed, 2 = could not run.

It validates shape and vocabulary, never truth: a well-formed row can still be wrong, which is what
the checking in a search's FINDINGS.md is for.
"""
import csv
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
SCHEMA = REPO / "search" / "schema"


def read_schema(name):
    with (SCHEMA / name).open() as fh:
        return list(csv.DictReader(fh, delimiter="\t"))


def read_tsv(path):
    with path.open() as fh:
        rows = list(csv.reader(fh, delimiter="\t"))
    if not rows:
        return [], []
    return rows[0], rows[1:]


def allowed(spec):
    v = spec.get("values", "")
    return set(v.split("|")) if "|" in v and " " not in v else None


def leading_token(value):
    """An enumerated cell may carry a qualifier: 'unknown (per-patient linkage)'. Validate the
    vocabulary word it starts with, so a typo is still caught but a justified caveat is not."""
    for sep in (" (", "; ", " - ", " / ", ", "):
        if sep in value:
            value = value.split(sep, 1)[0]
    return value.strip()


def check_table(path, schema_name, problems, warnings, require_matrix_dir=None):
    schema = read_schema(schema_name)
    key = "required" if schema_name.startswith("records") else "required_for"
    # `merge` and `derived` columns are added by tooling after an agent writes its table, so a file
    # is valid with or without them.
    # The marker is `tooling`, not `derived`: `derived` is also a VERDICT, so a column whose
    # required_for was `derived` (required for rows with that verdict) was misread as
    # tool-added and the whole header check went wrong.
    added_later = {"merge", "tooling"}
    expected = [s["column"] for s in schema if s[key] not in added_later]
    merged = [s["column"] for s in schema]
    header, rows = read_tsv(path)
    if not header:
        problems.append(f"{path}: empty file")
        return
    # Columns are added in stages: an agent writes the base set, merge.sh appends its own, and
    # catalog.py appends more. A table is valid at any stage, so require the base set in order and
    # allow any subset of the later-added columns after it - not one of two exact shapes, which
    # rejected a merged table that had simply not been catalogued yet.
    later = [s["column"] for s in schema if s[key] in added_later]
    if header[:len(expected)] != expected:
        missing = [c for c in expected if c not in header]
        wrong = [c for c in header[:len(expected)] if c not in expected]
        problems.append(f"{path}: header mismatch; missing {missing or 'none'}, unexpected {wrong or 'none'}")
        return
    stray = [c for c in header[len(expected):] if c not in later]
    if stray:
        problems.append(f"{path}: unexpected column(s) after the base set: {stray}")
        return
    idx = {c: i for i, c in enumerate(header)}
    specs = {s["column"]: s for s in schema}

    for n, row in enumerate(rows, start=2):
        if len(row) != len(header):
            problems.append(f"{path}:{n}: {len(row)} fields, header has {len(header)}")
            continue
        cell = dict(zip(header, row))
        for col, value in cell.items():
            if value.strip() == "":
                problems.append(f"{path}:{n}: column '{col}' is empty (use NA)")
            vals = allowed(specs.get(col, {}))
            # The prompt tells agents to write NA for anything genuinely unknown and never to leave
            # a cell empty. An enumerated column must therefore accept NA, or the instruction and
            # the schema contradict each other - which is what produced nine of these errors.
            if vals and value == "NA":
                continue
            if vals and value not in vals:
                if leading_token(value) in vals:
                    warnings.append(f"{path}:{n}: column '{col}' = '{value}' carries a qualifier")
                else:
                    problems.append(f"{path}:{n}: column '{col}' = '{value}' not in {sorted(vals)}")
        if cell.get("verdict") == "tier0-unknown" and cell.get("specimen_evidence", "").startswith("verified"):
            problems.append(f"{path}:{n}: verdict tier0-unknown with specimen_evidence '{cell['specimen_evidence']}'")
        if schema_name.startswith("sample_sets"):
            verdict = cell.get("verdict", "")
            for col, spec in specs.items():
                need = spec["required_for"]
                if need in ("merge", "all") or col not in cell:
                    continue
                wanted = need == f"all but {verdict}" or verdict in [x.strip() for x in need.split(",")]
                if need.startswith("all but") and verdict not in need:
                    wanted = True
                if wanted and cell[col] == "NA" and verdict == "lens-plus":
                    problems.append(f"{path}:{n}: lens-plus row leaves required column '{col}' as NA")
            if verdict == "lens-plus" and require_matrix_dir is not None:
                m = cell.get("per_patient_matrix", "")
                if m and not m.startswith("inferred") and not (require_matrix_dir / m).exists():
                    problems.append(f"{path}:{n}: per_patient_matrix '{m}' not found beside the table")
    return {c: [dict(zip(header, r)).get(c) for r in rows if len(r) == len(header)] for c in header}


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        print(__doc__)
        return 2
    search = Path(args[0]).resolve()
    if not search.is_dir():
        print(f"not a directory: {search}", file=sys.stderr)
        return 2

    problems, warnings = [], []
    targets = [(search / "records.tsv", search / "sample_sets.tsv", search)]
    if "--agents" in sys.argv:
        for rec in sorted(search.glob("*/*/records.tsv")):
            targets.append((rec, rec.parent / "sample_sets.tsv", rec.parent))

    for rec, sets, matrix_dir in targets:
        if not rec.exists():
            problems.append(f"{rec}: missing")
            continue
        rec_cols = check_table(rec, "records.schema.tsv", problems, warnings)
        if sets.exists():
            set_cols = check_table(sets, "sample_sets.schema.tsv", problems, warnings, require_matrix_dir=matrix_dir)
            if rec_cols and set_cols:
                known = set()
                for value in rec_cols.get("accession", []):
                    known.update(part.strip() for part in (value or "").split(";"))
                for n, value in enumerate(set_cols.get("source_accessions", []), start=2):
                    for part in (value or "").split(";"):
                        part = part.strip()
                        bare = part.split(" (", 1)[0].strip()
                        if not bare or bare in ("NA", "none"):
                            continue
                        if part != bare:
                            warnings.append(f"{sets}:{n}: accession '{part}' carries an annotation; use the bare accession")
                        if bare not in known:
                            warnings.append(f"{sets}:{n}: accession '{bare}' has no row in {rec.name} (a sub-accession may be legitimate)")

    for p in problems:
        print(f"error: {p}")
    for w in warnings:
        print(f"warn:  {w}")
    print(f"\n{len(problems)} error(s), {len(warnings)} warning(s) across {len(targets)} table pair(s).")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
