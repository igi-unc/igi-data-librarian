#!/usr/bin/env python3
"""One orchestration path. A probe and a fetch are the same operation at different scope.

They were two implementations. Both read the approval gate, enumerated a study, chose a source,
drove `resolve()` → `fetch()` → ledger, and ran the capability gate — and they drifted, because
nothing kept them together: one looped over studies while the other needed a flag added, one
resolved the route's real sizes while the other trusted the record, and a fix to either left the
other wrong.

So the difference between them is expressed as **policy**, not as code:

| | probe | fetch |
|---|---|---|
| scope | one patient | every patient |
| data afterwards | deleted | kept |
| reads the data | yes, to assess it | no |
| pipeline cannot run it | reported | refused, unless forced |

Everything else is shared and lives here. `probe.py` and `fetch.py` are argument parsing and
printing; they contain no logic the other lacks.

Structured in, structured out: no printing and no `argv`. That is what lets a command line and a web
request call the same function, which is the point of `docs/interface_plan.md`.
"""
from __future__ import annotations

import shutil
import signal
import time
import traceback
from contextlib import contextmanager
from dataclasses import dataclass, field, replace
from pathlib import Path

from staging import request as req
from staging.inspect_data import Observation, assess, load_capabilities, observe
from staging.destinations.registry import for_target
from staging.sources.registry import DECLARED_NOT_IMPLEMENTED, enumerator_for, for_accession
from staging.store import Store

REPO = Path(__file__).resolve().parents[1]

# The probe results table. One shape whatever the scope, so a report, a CLI and a web view read the
# same columns.
RESULT_COLUMNS = [
    "study_key", "accession", "sample", "source", "status", "job_id",
    "patients", "runs", "files_expected", "files_fetched",
    "bytes_planned", "bytes_got", "seconds", "throughput_mb_s", "sizes_all_known",
    "checksum_status", "content_check",
    "claimed_layout", "observed_layout", "claimed_platform",
    "read_len_mean", "read_len_min", "read_len_max",
    "conversion_required", "pipeline_verdict", "blocking_reason",
    "data_deleted", "bytes_deleted", "note",
]
# `destination` is deliberately NOT here. It is a filesystem path, this table is committed, and the
# repository is public. The path is in the job record in the store, which lives outside the
# checkout and is where working-area detail belongs. The pre-commit scan caught this one.


def outcome_row(o) -> dict:
    d = {c: getattr(o, c, "") for c in RESULT_COLUMNS}
    d["claimed_layout"] = o.claimed.get("layout", "NA")
    d["claimed_platform"] = o.claimed.get("platform", "")
    d["conversion_required"] = "yes" if o.conversion_required else "no"
    d["data_deleted"] = "yes" if o.data_deleted else "no"
    d["sizes_all_known"] = "yes" if o.sizes_all_known else "no"
    for k in ("read_len_mean", "read_len_min", "read_len_max"):
        if d[k] is None:
            d[k] = ""
    return d


class Interrupted(Exception):
    """A signal arrived. Raised so `finally` blocks run.

    Python does not unwind the stack for SIGTERM or SIGINT by default, so a probe killed by a
    timeout, a scheduler or Ctrl-C skipped its cleanup entirely and left part-downloaded data in
    place - breaking the one promise a probe makes. Turning the signal into an exception makes the
    existing `finally` do its job.
    """


@contextmanager
def _cleanup_on_signal():
    def raise_it(signum, _frame):
        raise Interrupted(f"received {signal.Signals(signum).name}")
    previous = {}
    for sig in (signal.SIGTERM, signal.SIGINT):
        try:
            previous[sig] = signal.signal(sig, raise_it)
        except (ValueError, OSError):
            pass            # not the main thread, or not supported here; nothing to restore
    try:
        yield
    finally:
        for sig, handler in previous.items():
            try:
                signal.signal(sig, handler)
            except (ValueError, OSError):
                pass


@dataclass
class Policy:
    """What makes a probe a probe and a fetch a fetch."""
    scope: str = "patient"              # patient | study
    keep_data: bool = False             # a probe deletes; a fetch keeps
    read_data: bool = True              # a probe opens the files; a fetch does not
    refuse_unrunnable: bool = False     # a fetch refuses; a probe reports and carries on
    source: str | None = None
    # Where kept data ends up. A filesystem path, or gs://bucket/prefix. Data is always staged
    # locally first and put here once verified: a bucket has nowhere to resume from and no way to
    # check a file before the object exists.
    dest: Path | str | None = None
    max_gb: float = 0.0
    force: bool = False
    plan_only: bool = False

    # The named policies set the defaults that make a probe a probe and a fetch a fetch; a caller
    # may still override any of them (a probe with --keep, for instance), so these are defaults
    # rather than fixed values.
    @classmethod
    def probe(cls, **kw) -> "Policy":
        return cls(**{"scope": "patient", "keep_data": False, "read_data": True,
                      "refuse_unrunnable": False, **kw})

    @classmethod
    def describe(cls, **kw) -> "Policy":
        """Say what a whole study holds, transferring nothing.

        Study scope, because the question is "what does this study have?" - a patient-scoped
        describe answers about one patient and reads as if it were the study, which is worse than
        no answer. It never refuses: a study the pipeline cannot run is exactly the thing a person
        wants described.
        """
        return cls(**{"scope": "study", "keep_data": False, "read_data": False,
                      "refuse_unrunnable": False, "plan_only": True, **kw})

    @classmethod
    def fetch(cls, **kw) -> "Policy":
        return cls(**{"scope": "study", "keep_data": True, "read_data": False,
                      "refuse_unrunnable": True, **kw})


@dataclass
class Outcome:
    """One study's result, in one shape whatever the scope."""
    study_key: str
    accession: str
    status: str = "failed"              # planned | ok | partial | refused | failed | unreachable
    job_id: str = ""
    source: str = ""
    sample: str = ""
    patients: int = 0
    runs: int = 0
    files_expected: int = 0
    files_fetched: int = 0
    bytes_planned: int = 0
    bytes_got: int = 0
    seconds: float = 0.0
    throughput_mb_s: float = 0.0
    sizes_all_known: bool = True
    checksum_status: str = "not-checked"
    content_check: str = "not-checked"
    claimed: dict = field(default_factory=dict)
    observed_layout: str = "NA"
    read_len_mean: float | None = None
    read_len_min: int | None = None
    read_len_max: int | None = None
    conversion_required: bool = False
    pipeline_verdict: str = "not-assessed"
    blocking_reason: str = "NA"
    destination: str = ""
    data_deleted: bool = False
    bytes_deleted: int = 0
    note: str = ""

    @property
    def ok(self) -> bool:
        return self.status in ("ok", "planned")


# ---- the shared steps ----------------------------------------------------------------------------

def enumerate_study(accession: str, patient_regex: str | None) -> list[dict]:
    src = enumerator_for(accession)
    if src is None:
        raise LookupError(
            f"{accession}: no source can enumerate this study. A source may be able to fetch a "
            "known accession and still not list a study's contents; both are needed.")
    return src.enumerate_patients(accession, patient_regex)


def pick_patients(patients: list[dict], scope: str, named: list[str] | None = None) -> list[dict]:
    """A probe takes the richest patient; a fetch takes them all. `named` overrides both.

    Richest means most library strategies, then most data: probing the thinnest sample can pass
    every check and tell you nothing about the data you actually want.

    `named` exists because a patient's samples are not always recognisably one patient. In one real
    study the tumour exome, the matched normal and the RNA sit under three aliases sharing no token
    - the grouping lives in the paper, not in the archive - so no regex can find it, and the richest
    sample is an unrelated cell line. Naming the samples is then the only honest way to probe that
    patient, and the names come from a person reading the paper.
    """
    if not patients:
        return []
    if named:
        wanted = {n.strip() for n in named if n.strip()}
        chosen = [p for p in patients if p["sample"] in wanted]
        missing = wanted - {p["sample"] for p in chosen}
        if missing:
            raise LookupError(
                "approved.tsv names sample(s) this study does not have: "
                + ", ".join(sorted(missing)))
        # Named samples are treated as one patient: that is what naming them means.
        merged = {
            "sample": "+".join(p["sample"] for p in chosen),
            "runs": [r for p in chosen for r in p["runs"]],
            "bytes": sum(p.get("bytes", 0) for p in chosen),
            "strategies": sorted({s for p in chosen for s in (p.get("strategies") or [])}),
            "layout": sorted({l for p in chosen for l in (p.get("layout") or [])}),
            "platform": sorted({x for p in chosen for x in (p.get("platform") or [])}),
            "libraries": [p["sample"] for p in chosen],
            "grouped": True,
        }
        return [merged]
    if scope == "study":
        return patients
    return [sorted(patients,
                   key=lambda p: (len(p.get("strategies") or []), p.get("bytes", 0)),
                   reverse=True)[0]]


def resolve_route(runs: list[str], source_name: str | None):
    """What the chosen route will actually serve: (files, bytes, all_sizes_known).

    The record's size and the route's differ - the AWS mirror serves a `.sra` of a different size
    from ENA's FASTQ - so a budget checked against the record is not a budget.
    """
    plan, total, all_known, notes = [], 0, True, []
    for run in runs:
        srcs = for_accession(run, prefer=source_name)
        if not srcs:
            all_known = False
            continue
        src = srcs[0]
        files = [rf for rf in src.resolve(run) if rf.url]

        # A source may declare a size above which it should not be chosen automatically. ENA does:
        # it serves multi-GB files, it just drops connections doing it, while the mirror does not.
        # The ceiling only applies when the caller did not force this source and another can serve
        # the run - a slow route is better than no route.
        cap = src.capabilities().auto_select_max_bytes
        biggest = max((rf.bytes_expected or 0 for rf in files), default=0)
        if cap and biggest > cap and not source_name:
            alternative = next((o for o in srcs[1:] if not o.capabilities().resolve_only), None)
            if alternative is not None:
                notes.append(f"{run}: {biggest/1e9:.1f} GB is over {src.name}'s {cap/1e9:.0f} GB "
                             f"auto-select limit; using {alternative.name}")
                src = alternative
                files = [rf for rf in alternative.resolve(run) if rf.url]
            else:
                notes.append(f"{run}: {biggest/1e9:.1f} GB is over {src.name}'s limit and nothing "
                             "else serves it; proceeding on the slow route")

        for rf in files:
            plan.append((src, run, rf))
            if rf.bytes_expected:
                total += rf.bytes_expected
            else:
                all_known = False
    return plan, total, all_known, notes


def claimed_from(patients: list[dict]) -> dict:
    """Every layout and platform the selection contains, not the first one seen."""
    layouts = sorted({l.lower() for p in patients for l in (p.get("layout") or []) if l})
    platforms = sorted({x for p in patients for x in (p.get("platform") or []) if x})
    return {
        "layout": layouts[0] if len(layouts) == 1 else ("NA" if not layouts else "mixed"),
        "layouts": layouts,
        "platform": "; ".join(platforms),
        "selection": "",
    }


def capability_verdict(claimed: dict, caps: dict, obs: Observation | None = None):
    """(runnable, blockers, advisories). A selection is runnable only if EVERY layout it holds is."""
    layouts = claimed.get("layouts") or [claimed.get("layout", "NA")]
    blockers, advisories = [], []
    for layout in layouts:
        o = obs if (obs and obs.layout != "NA") else Observation(layout=layout if obs is None else "NA")
        source = ("observed" if (obs and obs.layout != "NA")
                  else f"claimed by the record for {layout} samples; nothing read")
        a = assess(o if (obs and obs.layout != "NA") else Observation(), {**claimed, "layout": layout},
                   caps, layout_source=source)
        blockers += a.blockers
        advisories += a.advisories
    if len(layouts) > 1:
        advisories.append(f"selection mixes read layouts: {', '.join(layouts)}")
    return (not blockers), list(dict.fromkeys(blockers)), list(dict.fromkeys(advisories))


# ---- the one path --------------------------------------------------------------------------------

def run_study(row: dict, search: str, policy: Policy, caps: dict | None = None,
              store: Store | None = None) -> Outcome:
    """Plan, and unless planning only, transfer — at whichever scope the policy asks for."""
    study_key = row.get("study_key") or row.get("accession") or "?"
    accession = (row.get("accession") or "").strip()
    out = Outcome(study_key=study_key, accession=accession)
    caps = caps or load_capabilities()
    source_name = policy.source or (row.get("source") or "").strip() or None

    # 1. is there any route at all?
    if not for_accession(accession) and enumerator_for(accession) is None:
        known = next((k for k in DECLARED_NOT_IMPLEMENTED if k in accession.lower()), None)
        out.status = "unreachable"
        out.pipeline_verdict = "not-implemented" if known else "unreachable"
        out.blocking_reason = DECLARED_NOT_IMPLEMENTED.get(known, "no implemented source serves this accession")
        return out

    # 2. enumerate, then select by scope.
    #
    # Not every source can enumerate. A controlled archive will describe a dataset in full - every
    # file, its size, its checksum, the committee that governs it - and offer no way to list
    # patients, because patient-level metadata is behind the same agreement as the data. Treating
    # that as failure threw away the one thing such an archive is useful for before an application
    # is made, so the study is described from its file manifest instead.
    patients: list[dict] = []
    enumerated = True
    try:
        patients = enumerate_study(accession, (row.get("patient_regex") or "").strip() or None)
    except LookupError:
        enumerated = False
    except Exception as e:
        out.blocking_reason = f"{type(e).__name__}: {e}"
        return out

    if not enumerated:
        srcs = for_accession(accession, prefer=source_name)
        if not srcs:
            out.blocking_reason = "no source can enumerate or resolve this accession"
            return out
        src = srcs[0]
        files = [f for f in src.resolve(accession)]
        described = [f for f in files if f.bytes_expected or f.md5_published or f.url]
        out.source = src.name
        out.sample = f"{len(described)} file(s); patients not listed by this source"
        out.files_expected = len(described)
        out.bytes_planned = sum(f.bytes_expected or 0 for f in described)
        out.sizes_all_known = all(f.bytes_expected for f in described) if described else False
        caps_src = src.capabilities()
        out.pipeline_verdict = "not-assessed"
        with_md5 = sum(1 for f in described if f.md5_published)
        out.blocking_reason = (
            f"{caps_src.access_tier}: patients cannot be listed without access. "
            f"{len(described)} file(s)"
            + (f", {out.bytes_planned/1e12:.2f} TB" if out.bytes_planned else "")
            + (f", checksum published for {with_md5}" if with_md5 else "")
            + (f". Route: {caps_src.access_route}" if caps_src.access_route else ""))
        out.status = "planned" if policy.plan_only else "refused"
        return out
    named = [n for n in (row.get("samples") or "").split(";") if n.strip()]
    selected = pick_patients(patients, policy.scope, named)
    if not selected:
        out.blocking_reason = "no patients could be enumerated for this accession"
        return out
    out.patients = len(selected)
    out.sample = selected[0]["sample"] if policy.scope == "patient" else f"{len(selected)} patients"
    if policy.scope == "patient" and not selected[0].get("grouped", False):
        out.note = "no patient_regex: one library was selected, not one patient"
    runs = [r for p in selected for r in p["runs"]]
    out.runs = len(runs)
    out.claimed = claimed_from(selected)

    # 3. what the route will actually serve
    plan, bytes_planned, all_known, route_notes = resolve_route(runs, source_name)
    if route_notes:
        out.note = (out.note + " | " if out.note else "") + "; ".join(route_notes[:3])
    out.bytes_planned, out.sizes_all_known = bytes_planned, all_known
    out.files_expected = len(plan)
    if not plan:
        out.blocking_reason = "no file is served for any run of this selection by the chosen route"
        return out
    out.source = plan[0][0].name

    # 4. can the pipeline run it? Judged before transferring anything.
    runnable, blockers, advisories = capability_verdict(out.claimed, caps)
    out.pipeline_verdict = "pipeline-ready" if runnable else "pipeline-gap"
    out.blocking_reason = "; ".join(blockers + [f"advisory: {x}" for x in advisories]) or "NA"

    if policy.max_gb and bytes_planned / 1e9 > policy.max_gb:
        out.status = "refused"
        out.blocking_reason = f"plan is {bytes_planned/1e9:.1f} GB, over the limit of {policy.max_gb} GB"
        return out

    if policy.refuse_unrunnable and not runnable and not policy.force:
        out.status = "refused"
        return out

    if policy.plan_only:
        out.status = "planned"
        return out

    # 5. transfer
    store = store or Store()
    # The working directory is always local. Where the policy names a remote destination, the data
    # is verified here first and published afterwards.
    remote = None
    if policy.dest is not None and not isinstance(policy.dest, Path) and str(policy.dest).startswith(
            ("gs://", "s3://", "az://")):
        remote = for_target(str(policy.dest))
        ok, why = (remote.preflight() if hasattr(remote, "preflight") else (True, ""))
        if not ok:
            out.status = "refused"
            out.blocking_reason = f"destination unreachable before any transfer: {why}"
            return out
        dest = req.work_dir_for(search, study_key, policy.scope)
    else:
        dest = (Path(policy.dest) / study_key if policy.dest
                else req.work_dir_for(search, study_key, policy.scope))
    out.destination = str(policy.dest) if remote else str(dest)
    job_id = store.create_job(kind="probe" if policy.scope == "patient" else "fetch",
                              search=search, study_key=study_key, accession=accession,
                              scope=policy.scope, source=out.source, destination=str(dest),
                              approved_by=row.get("approved_by", "NA"),
                              approved_on=row.get("approved_on", "NA"))
    out.job_id = job_id
    if not store.claim(job_id):
        out.status = "refused"
        out.blocking_reason = "another live worker holds this job"
        return out

    fetched: list[Path] = []
    kind = "fastq"
    try:
      with _cleanup_on_signal():
          dest.mkdir(parents=True, exist_ok=True)
          free = shutil.disk_usage(dest).free
          if free < bytes_planned * 1.1:
              out.status = "refused"
              out.blocking_reason = (f"only {free/1e9:.1f} GB free where "
                                     f"{bytes_planned*1.1/1e9:.1f} GB is needed")
              store.finish(job_id, "refused", note=out.blocking_reason)
              return out

          for src, run, rf in plan:
              kind = src.capabilities().delivers
              prior = store.prior_delivery(search, study_key, policy.scope, rf.name)
              if prior and store.delivered(prior["job_id"], rf.name, dest):
                  out.files_fetched += 1
                  fetched.append(dest / rf.name)
                  continue
              result = src.fetch(rf, dest)
              store.record_file(job_id, accession=run, sample=out.sample, source=src.name,
                                url=rf.url, result=result, bytes_expected=rf.bytes_expected)
              store.heartbeat(job_id)
              out.seconds = round(out.seconds + result.seconds, 1)
              out.bytes_got += result.bytes_got
              out.checksum_status = result.checksum_status
              out.content_check = result.content_check
              if result.ok:
                  out.files_fetched += 1
                  fetched.append(Path(result.path))
              elif out.blocking_reason == "NA":
                  out.blocking_reason = result.error or "fetch failed"
          if out.seconds:
              out.throughput_mb_s = round(out.bytes_got / 1048576 / out.seconds, 2)

          complete = out.files_fetched == out.files_expected and out.files_fetched > 0
          out.status = "ok" if complete else ("partial" if out.files_fetched else "failed")

          # 6. read the data, where the policy says to, and only if it all arrived
          if policy.read_data and complete:
              o = observe(fetched, kind)
              out.observed_layout = o.layout
              out.read_len_mean, out.read_len_min, out.read_len_max = (
                  o.read_len_mean, o.read_len_min, o.read_len_max)
              out.conversion_required = o.conversion_required
              runnable, blockers, advisories = capability_verdict(out.claimed, caps, o)
              out.pipeline_verdict = "pipeline-ready" if runnable else "pipeline-gap"
              out.blocking_reason = "; ".join(blockers + [f"advisory: {x}" for x in advisories]) or "NA"
          elif policy.read_data and not complete:
              # Assessing a partial fetch and calling it ready is how a selection with missing files
              # looks runnable.
              out.pipeline_verdict = "fetch-failed"
              out.blocking_reason = (f"only {out.files_fetched} of {out.files_expected} files arrived; "
                                     "not assessed because it is incomplete")
    except Interrupted as e:
        out.status = "failed"
        out.blocking_reason = f"interrupted: {e}"
    except Exception as e:
        out.status = "failed"
        out.blocking_reason = f"{type(e).__name__}: {e}"
        out.note = (out.note + " | " if out.note else "") + traceback.format_exc(limit=2)
    finally:
        if not policy.keep_data and dest.exists():
            if "/probe/" not in str(dest):
                out.note = (out.note + " | " if out.note else "") + \
                    f"refused to delete {dest}: not a probe working directory"
            else:
                n = sum(p.stat().st_size for p in dest.rglob("*") if p.is_file())
                # Retry: a just-killed transfer can still have a file open for a moment, and a
                # single ignore_errors sweep then leaves data behind while reporting it removed.
                for attempt in range(3):
                    shutil.rmtree(dest, ignore_errors=True)
                    if not dest.exists():
                        break
                    time.sleep(0.5 * (attempt + 1))
                out.data_deleted = not dest.exists()
                out.bytes_deleted = n if out.data_deleted else 0
                if not out.data_deleted:
                    out.note = (out.note + " | " if out.note else "") + \
                        f"CLEANUP FAILED: data remains at {dest}"
        store.finish(job_id, out.status, note=out.blocking_reason[:500],
                     files_total=out.files_expected, files_ok=out.files_fetched,
                     bytes_total=out.bytes_got)
        store.export_tsv(job_id, REPO / "requests" / search / study_key / policy.scope)

    return out


def run_search(search_dir: Path, policy: Policy, study: str | None = None,
               store: Store | None = None) -> list[Outcome]:
    """Every approved study in a search, or one of them. A refusal or a failure does not stop the
    rest: one study the pipeline cannot run is not a reason to abandon the others."""
    rows = {r.get("study_key"): r for r in req.approved_rows(search_dir)}
    if study:
        if study not in rows:
            raise LookupError(
                f"{study} is not approved in {search_dir}/approved.tsv. A study is acted on only "
                "when a person marks it `yes`; the gate does not interpret.")
        rows = {study: rows[study]}
    caps = load_capabilities()
    store = store or Store()
    return [run_study(row, search_dir.name, policy, caps, store)
            for _, row in sorted(rows.items())]
