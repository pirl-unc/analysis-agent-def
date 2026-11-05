#!/usr/bin/env python3
"""Build the agent review bundle: everything a reviewing agent needs to challenge this
analysis, in one place, without opening the repository.

    python3 presentations/build/build_review_bundle.py [--dry-run]

That command runs the project's thin script, which calls this library (the presenter's own
/workspace/lib/presentation/build_review_bundle.py) as

    python3 /workspace/lib/presentation/build_review_bundle.py --project ROOT [--dry-run]

ROOT is the project root, the directory holding contract.lock.yaml and workspace/ (lib/project.py).

--dry-run writes nothing under presentations/: it prints how many independent-verification
lines each claim would carry in the bundle.

A human reads the decks. An agent asked to review this analysis critically needs something
else: every claim with the numbers behind it, the assumptions and limitations of every
artifact those numbers come from, the decisions that constrain what may be concluded, what
the independent context review found, and what the project says it cannot settle. Gathering
that by walking twenty artifact directories is the work this script removes.

Reads   claims/claims.yaml
        artifacts/*/manifest.yaml, README.md, characterization/*.tsv
        figures/*/manifest.yaml, README.md, characterization/*.tsv
        docs/DECISIONS.md, docs/QUESTIONS.md, docs/ANALYSIS.md
        audit/*/index.md and audit/*/<ID>/audit.yaml        (status only; never written)
        scientific_context/review.yaml                       (read only; never written)
        presentations/*/deck.yaml
        audit/statistics/<claim>/audit.yaml checks            (the independent-verification lines,
        audit/transforms/<artifact>/audit.yaml checks          with the declared-bound checks of each
                                                        claim's evidence, contract 0.1.52; through
                                                        presentations/build/lib/verification.py)
Writes  presentations/agent_review/review_bundle.json   the whole bundle, machine-readable
        presentations/agent_review/review_bundle.md     the same content, linear, for reading
        presentations/agent_review/README.md            what it is, how to use it, what it omits
        presentations/agent_review/audit_view_snapshot.yaml  the audit_view.py --yaml output the
                                                        audit statuses were read from, with its time

What the bundle deliberately does not do. It states no finding of its own: every sentence in
it is copied from a claim, a manifest, a README, a decision, a question or the context review,
and the JSON records where each came from. It resolves no disagreement between those sources;
where they differ, both are present, because a disagreement is exactly what a reviewer should
see. And it asks no questions of the reviewer, because a prompt that suggests what to doubt
would shape the review it is meant to serve.
"""
import csv
import hashlib
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import yaml

# The project comes from --project, never from this file's location: the library sits in the
# presenter's repository, not in the project it builds for (lib/project.py).
sys.path.insert(0, str(Path(__file__).resolve().parent / "lib"))
from project import audit_record_dirs_of, take_project, slide_text_dir, project_text, lock_of, review_dir_of  # noqa: E402
WS, PRES, ROOT = take_project(sys.argv, "build_review_bundle.py", presentations=True)
OUT_DIR = PRES / "agent_review"
DRY = "--dry-run" in sys.argv[1:]
if not DRY:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
from verification import claim_lines, bound_lines, evidence_ids, short_names  # noqa: E402  (presentations/build/lib/verification.py)

# The contract's own audit_view.py is the one place staleness is defined, by content identity,
# not only by output checksum (audit_contract.md, "Results and staleness"); read once here so
# the audit rows this bundle carries match it exactly. Path resolution follows
# scripts/validate_manifests.py: /contract in the container, and on the host the path a lock
# names, where it names one; no lock pins a contract, so a build on the host whose lock names
# none says so rather than failing on a missing key.
_CONTRACT = Path("/contract")
_lock = yaml.safe_load(lock_of(ROOT).read_text())
if not (_CONTRACT / "VERSION").exists():
    _named = str((_lock.get("contract") or {}).get("path") or "")
    if not _named:
        raise SystemExit("build_review_bundle.py: no contract at /contract and the project's lock "
                         "names none; run it in the agent container, or bind a contract release "
                         "at /contract.")
    _CONTRACT = Path(_named)
# The writing skills in force and the skills collection's commit, named beside what this
# bundle already records about how the analysis was produced (0.1.42,
# presentation_provenance.md, "Transparency"), read here rather than typed in, as the decks do.
WRITING_SKILLS = [s for s in _lock.get("skills", {}).get("selected", [])
                  if s in ("communication-style", "scientific-writing")]
if not WRITING_SKILLS:
    raise SystemExit("build_review_bundle.py: contract.lock.yaml selects neither communication-style nor "
                     "scientific-writing; the bundle cannot name them.")
# The commit comes from the /skills checkout where it is bound. The collection is not
# versioned or pinned and the lock records no commit (D-39, versioning.md), so a build
# outside the agent container, where /skills is not a git checkout, says so instead.
SKILLS_COMMIT_UNAVAILABLE = "skills commit unavailable (built outside the agent container)"
try:
    SKILLS_COMMIT = subprocess.run(["git", "-C", "/skills", "rev-parse", "HEAD"],
                                   check=True, capture_output=True, text=True).stdout.strip()
except (subprocess.CalledProcessError, FileNotFoundError):
    SKILLS_COMMIT = ""
SKILLS_COMMIT = SKILLS_COMMIT or SKILLS_COMMIT_UNAVAILABLE
_av = subprocess.run([sys.executable, str(_CONTRACT / "tools" / "audit_view.py"), str(WS), "--yaml"],
                     check=True, capture_output=True, text=True)
_av_doc = yaml.safe_load(_av.stdout)
# The audit statuses the bundle carries change whenever an audit does, so the snapshot read here
# is a declared input: written beside the bundle with the time it was taken, and named with its
# checksum in review_bundle.json.
AV_TAKEN_AT = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
AV_SNAPSHOT = OUT_DIR / "audit_view_snapshot.yaml"
if not DRY:
    AV_SNAPSHOT.write_text(f"# audit_view.py --yaml output, taken {AV_TAKEN_AT} by presentations/build/build_review_bundle.py;\n"
                       "# the audit statuses in this bundle are as of this time.\n" + _av.stdout)
AV_SUBJECTS = {r["subject"]: r["audits"] for r in _av_doc.get("subjects", [])}
AV_CLAIMS = {r["claim_id"]: r["audits"] for r in _av_doc.get("claims", [])}
# The short name each artifact has on the decks (PRE-U13, PRE-U14), from the full deck's process table.
_DECKS = json.loads((PRES / "decks.json").read_text())
_FULL = [d for d in _DECKS["decks"] if d.get("audience") == "full"]
if not _FULL:
    raise SystemExit("build_review_bundle.py: decks.json has no full deck; the bundle reviews the project's decks")
SHORT_NAMES = short_names(slide_text_dir(PRES, _DECKS["decks"], _FULL[0]))
# The project's name and design are the project's wording, from decks.json's `project` block; the
# library names no project (README.md beside this file, "Project wording").
PROJECT_NAME = project_text(_DECKS, "name", "build_review_bundle.py")
DESIGN = project_text(_DECKS, "design", "build_review_bundle.py")
_missing = [k for k in ("summary", "samples_per_condition", "conditions", "consequence", "platform", "reviewer_note")
            if k not in DESIGN]
if _missing:
    raise SystemExit(f"build_review_bundle.py: decks.json's project.design lacks {', '.join(_missing)}")
AV_KIND = {"transforms": "transformation", "figures": "figure", "rationale": "rationale",
           "reproducibility": "reproducibility", "statistics": "statistics"}

# A characterization table is carried whole when it is small enough to read; a large one is
# carried by shape and head, with its path, so the reviewer knows it exists and where it is.
MAX_TABLE_ROWS = 120
HEAD_ROWS = 8


def read_yaml(p):
    return yaml.safe_load(p.read_text()) if p.exists() else None


def read_table(p):
    """A characterization TSV as {columns, n_rows, rows | head, path, truncated}."""
    with open(p, newline="") as fh:
        r = list(csv.reader(fh, delimiter="\t"))
    if not r:
        return {"path": str(p.relative_to(WS)), "columns": [], "n_rows": 0, "rows": []}
    cols, body = r[0], r[1:]
    out = {"path": str(p.relative_to(WS)), "columns": cols, "n_rows": len(body)}
    if len(body) <= MAX_TABLE_ROWS:
        out["rows"] = [dict(zip(cols, row)) for row in body]
        out["truncated"] = False
    else:
        out["head"] = [dict(zip(cols, row)) for row in body[:HEAD_ROWS]]
        out["truncated"] = True
    return out


def subject(d):
    """One artifact or figure: what it is, what it assumed, what it admits, and its tables."""
    man = read_yaml(d / "manifest.yaml")
    if man is None:
        return None
    op = man.get("operation") or {}
    rec = {
        "id": man.get("artifact_id") or man.get("figure_id"),
        "kind": "artifact" if "artifact_id" in man else "figure",
        "name": man.get("name"),
        "status": man.get("status"),
        "dir": str(d.relative_to(WS)),
        "script": ((man.get("generated_by") or {}).get("script")),
        "inputs": [{"artifact_id": i.get("artifact_id"), "path": i.get("path"),
                    "sha256": i.get("sha256")} for i in (man.get("inputs") or man.get("sources") or [])],
        "method_status": op.get("method_status") or man.get("importance"),
        "operation_description": op.get("description"),
        "rationale": op.get("rationale"),
        "question": man.get("question"),
        "population": man.get("population"),
        "assumptions": list(man.get("assumptions") or []),
        "limitations": list(man.get("limitations") or []),
        "citations": [c.get("citation") for c in (op.get("citations") or [])],
        "declared_steps": [{"kind": s.get("kind"), "description": s.get("description"),
                            "axis": s.get("axis"), "consequential": s.get("consequential")}
                           for s in (op.get("steps") or [])],
        "figure_filters": [{"kind": s.get("kind"), "description": s.get("description")}
                           for s in (man.get("filters") or [])],
        "figure_transforms": [{"kind": s.get("kind"), "description": s.get("description")}
                              for s in (man.get("transforms") or [])],
        "plot": man.get("plot"),
        "output_sha256": (man.get("output") or {}).get("sha256"),
        "characterization": {},
    }
    cdir = d / "characterization"
    if cdir.is_dir():
        for t in sorted(cdir.glob("*.tsv")):
            rec["characterization"][t.stem] = read_table(t)
    return {k: v for k, v in rec.items() if v not in (None, [], {}, "")}


def split_decisions(text):
    """docs/DECISIONS.md into one record per dated entry, fields kept as written."""
    out = []
    for block in re.split(r"\n---\n", text):
        m = re.search(r"^##\s+(\d{4}-\d{2}-\d{2})\s+[-—]+\s*(.+)$", block, re.M)
        if not m:
            continue
        rec = {"date": m.group(1), "title": m.group(2).strip(), "fields": {}}
        for fm in re.finditer(r"\*\*([A-Za-z ]+?)\.\*\*\s*(.*?)(?=\n\*\*[A-Za-z ]+?\.\*\*|\Z)",
                              block, re.S):
            rec["fields"][fm.group(1).strip().lower()] = " ".join(fm.group(2).split())
        out.append(rec)
    return out


def split_questions(text):
    out = []
    for m in re.finditer(r"^###\s+(Q\d+)\.\s*(.+?)$(.*?)(?=^###\s+Q|\Z)", text, re.M | re.S):
        out.append({"id": m.group(1), "title": m.group(2).strip(),
                    "body": " ".join(m.group(3).split())})
    return out


def audit_status():
    """Every audit result's status, by subtree and subject: the audit's own `status` field,
    which is what was true when it ran and never STALE by itself, with a note naming when
    audit_view.py (AV_SUBJECTS/AV_CLAIMS above, the contract's own staleness rule by content
    identity, not only by output checksum) shows the result as STALE now. Read only; nothing
    is written."""
    out = {}
    for name, sub in audit_record_dirs_of(WS):
        if not sub.is_dir():
            continue
        av_type = AV_KIND.get(name)
        for sd in sorted(p for p in sub.iterdir() if p.is_dir()):
            a = read_yaml(sd / "audit.yaml")
            if not a:
                continue
            when = (a.get("evaluated_at") or "")[:10]
            av = (AV_CLAIMS.get(sd.name) if name == "statistics" else AV_SUBJECTS.get(sd.name)) or {}
            stale = av.get(av_type) == "STALE"
            note = f"{when}; audited an earlier output, re-audit pending" if stale else when
            out.setdefault(sd.name, {})[name] = {
                "status": a.get("status"),
                "evaluated_at": a.get("evaluated_at"),
                "note": note,
                "stale": stale,
                "not_pass_checks": [{"check_id": c.get("check_id"), "status": c.get("status"),
                                     "cause": c.get("cause"), "expected": c.get("expected"),
                                     "observed": c.get("observed")}
                                    for c in (a.get("checks") or [])
                                    if c.get("status") not in ("PASS", "NOT_RUN", None)],
            }
    return out


# ------------------------------------------------------------------ gather
claims_doc = read_yaml(WS / "claims" / "claims.yaml") or {}
claims = claims_doc.get("claims") or []

subjects = {}
for d in sorted((WS / "artifacts").iterdir()) + sorted((WS / "figures").iterdir()):
    if d.is_dir():
        rec = subject(d)
        if rec:
            subjects[rec["id"]] = rec

review = read_yaml(review_dir_of(ROOT) / "review.yaml") or {}
context_by_claim = {a["claim_id"]: {k: a.get(k) for k in
                                    ("relation", "support", "statement", "alternatives", "references")}
                    for a in (review.get("assessments") or [])}

decisions = split_decisions((WS / "docs" / "DECISIONS.md").read_text())
questions = split_questions((WS / "docs" / "QUESTIONS.md").read_text())
audits = audit_status()

decks = []
for dy in sorted((PRES).glob("*/deck.yaml")):
    d = read_yaml(dy) or {}
    # Named from the project root, because a project with one folder per agent keeps its decks in
    # the presenter's folder, which is not under the workspace.
    d["dir"] = str(dy.parent.relative_to(ROOT))
    decks.append(d)

# Each claim, with the subjects it cites resolved so a reviewer never has to look one up.
claim_recs = []
for c in claims:
    ev = c.get("evidence") or []
    rec = dict(c)
    rec["evidence_resolved"] = [
        {"id": e.get("id"), "role": e.get("role"), "locator": e.get("locator"),
         "subject_exists": e.get("id") in subjects,
         "subject_name": (subjects.get(e.get("id")) or {}).get("name"),
         "subject_assumptions": (subjects.get(e.get("id")) or {}).get("assumptions"),
         "subject_limitations": (subjects.get(e.get("id")) or {}).get("limitations")}
        for e in ev]
    rec["audit_status"] = {k: {"status": v.get("status"), "note": v.get("note"), "stale": v.get("stale")}
                           for k, v in (audits.get(c["claim_id"]) or {}).items()}
    rec["scientific_context_review"] = context_by_claim.get(c["claim_id"])
    rec["in_decks"] = [d.get("audience") for d in decks if c["claim_id"] in (d.get("claims") or [])]
    # The same independent-verification lines the decks' result slides carry, here whole and
    # beside the claim (presentation_provenance.md, "Independent verification"), with the audit
    # result each is copied from.
    # A declared-bound check of an evidence artifact is on the claim too (contract 0.1.53, "Which
    # qualifying checks are on a claim": its observed reports every quantity the bound names); it
    # carries the manifest's whole `bound` beside the record.
    stale = (AV_CLAIMS.get(c["claim_id"]) or {}).get("statistics") == "STALE"
    rec["independent_verification"] = [
        dict(v, kind="statistics", source=f"audit/statistics/{c['claim_id']}/audit.yaml")
        for v in claim_lines(WS, c["claim_id"], stale=stale)]
    for aid in evidence_ids(c):
        a_stale = (AV_SUBJECTS.get(aid) or {}).get("transformation") == "STALE"
        rec["independent_verification"] += [
            dict(v, source=f"audit/transforms/{aid}/audit.yaml",
                 bound_source=f"the manifest of {aid}, operation.steps[{v['step']}].nondeterminism.bound")
            for v in bound_lines(WS, aid, [c["claim_id"]], stale=a_stale, name=SHORT_NAMES.get(aid))]
    claim_recs.append(rec)

if DRY:
    for c in claim_recs:
        print(f"  bundle: {c['claim_id']}: {len(c['independent_verification'])} verification line(s)")
    print(f"dry run, review bundle: {sum(len(c['independent_verification']) for c in claim_recs)} "
          f"independent-verification lines beside {sum(1 for c in claim_recs if c['independent_verification'])} "
          f"of {len(claim_recs)} claims; nothing written.")
    raise SystemExit(0)

bundle = {
    "bundle": f"{PROJECT_NAME} agent review bundle",
    "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S%z"),
    "generated_by": "presentations/build/build_review_bundle.py",
    "inputs": {"audit_view_snapshot": {
        "path": AV_SNAPSHOT.name, "taken_at": AV_TAKEN_AT,
        "sha256": hashlib.sha256(AV_SNAPSHOT.read_bytes()).hexdigest()}},
    "contract_version": claims_doc.get("contract_version"),
    "contract_lock_version": str(_lock["contract"]["version"]),
    "claims_updated_at": claims_doc.get("updated_at"),
    "produced_by": {
        "agent_architecture": "An analysis agent (Claude, run as Claude Code inside a pinned Apptainer image) wrote and ran every script and wrote the claims and the figures; a separate Presenter agent writes the slides, building them through the analysis agent's build scripts from those claims and figures. Both work under a human who set the questions, reviewed each figure and slide, and ruled on wording and level of claim. The analysis agent's rules are in the workspace (CLAUDE.md).",
        "writing_skills": WRITING_SKILLS,
        "skills_collection_commit": SKILLS_COMMIT,
    },
    "how_to_use": [
        "Every sentence here is copied from a claim, a manifest, a README, a decision, a question or the independent scientific context review; this bundle states no finding of its own and resolves no disagreement between those sources.",
        "Start at `claims`: each entry carries its statement, its interpretation, its conditions, the artifacts and figures it cites with those subjects' own assumptions and limitations, its audit status and the context review's rating.",
        "`subjects` holds every artifact and figure with its declared steps and its characterization tables; a table of at most 120 rows is carried whole, a larger one by its shape, header and path.",
        "`decisions` constrain what may be concluded and are the place to look before calling a choice arbitrary.",
        f"`design` is the one fact that limits every claim: {DESIGN['summary']}",
    ],
    "design": {k: DESIGN[k] for k in ("samples_per_condition", "conditions", "consequence", "platform")},
    "claims": claim_recs,
    "subjects": subjects,
    "decisions": decisions,
    "open_questions": questions,
    "scientific_context_review": {
        "reviewed_at": review.get("reviewed_at"),
        "summary": review.get("summary"),
        "limitations": review.get("limitations"),
        "n_assessments": len(review.get("assessments") or []),
    },
    "audit_status": audits,
    "decks": decks,
}

(OUT_DIR / "review_bundle.json").write_text(json.dumps(bundle, indent=1, default=str) + "\n")


# ------------------------------------------------------------------ markdown
def para(x):
    return " ".join(str(x).split()) if x else ""


L = []
a = L.append
a(f"# Agent review bundle: {PROJECT_NAME}")
a("")
a(f"Generated {bundle['generated_at']} by `presentations/build/build_review_bundle.py`. "
  f"Project pinned to contract {bundle['contract_lock_version']} (contract.lock.yaml); claims file written under "
  f"contract v{str(bundle['contract_version']).lstrip('v')} and updated {bundle['claims_updated_at']}.")
a("")
a(para(bundle["produced_by"]["agent_architecture"]) +
  f" The analysis agent's prose follows the declared, shared writing skills "
  f"{' and '.join(bundle['produced_by']['writing_skills'])}, skills collection commit "
  f"{SKILLS_COMMIT if SKILLS_COMMIT == SKILLS_COMMIT_UNAVAILABLE else SKILLS_COMMIT[:12]}.")
a("")
a("Every sentence below is copied from a claim, a manifest, a README, a decision, a question "
  "or the independent scientific context review. This bundle states no finding of its own, "
  "resolves no disagreement between those sources, and asks nothing of the reader.")
a("")
a("## The design, which limits every claim")
a("")
a(para(bundle["design"]["consequence"]))
a("")
a(f"Conditions: {', '.join(bundle['design']['conditions'])}; {DESIGN['summary']} "
  f"{bundle['design']['platform']}")
a("")
a("## Claims")
a("")
for c in claim_recs:
    a(f"### {c['claim_id']} ({c.get('importance')}, {c.get('kind')}, {c.get('status')})")
    a("")
    a(f"**Statement.** {para(c.get('statement'))}")
    if c.get("interpretation"):
        a("")
        a(f"**Interpretation.** {para(c['interpretation'])}")
    if c.get("conditions"):
        a("")
        a("**Conditions.**")
        for x in c["conditions"]:
            a(f"- {para(x)}")
    if c.get("statistic"):
        a("")
        a(f"**Statistic.** {para(json.dumps(c['statistic'], default=str))}")
    if c.get("depends_on"):
        a("")
        a(f"**Depends on.** {', '.join(c['depends_on'])}")
    a("")
    a("**Evidence.**")
    for e in c["evidence_resolved"]:
        a(f"- `{e['id']}` ({e.get('role')}) {para(e.get('locator'))}"
          + ("" if e["subject_exists"] else "  **[subject not found]**"))
    scr = c.get("scientific_context_review")
    if scr:
        a("")
        a(f"**Context review.** relation `{scr.get('relation')}`, support `{scr.get('support')}`. "
          f"{para(scr.get('statement'))}")
        if scr.get("alternatives"):
            a("")
            a("Alternatives the review records:")
            for x in scr["alternatives"]:
                a(f"- {para(x)}")
    if c.get("independent_verification"):
        a("")
        a("**Independent verification.**")
        for v in c["independent_verification"]:
            a("")
            a(f"`{v['check_id']}` ({v['method']}; copied from `{v['source']}`):")
            a("")
            for ln in v["entry"]:
                a(f"> {ln}  ")
            a("")
            a(f"The audit record's own wording: {para(v['record'].get('description'))}")
            if v.get("kind") == "bound":
                a("")
                a(f"Expected, in the record: {para(v['record'].get('expected'))}")
                a("")
                a(f"Observed, in the record: {para(v['record'].get('observed'))}")
                a("")
                a(f"The bound as declared ({v['bound_source']}): {para(v['bound'])}")
    if c.get("audit_status"):
        a("")
        a("**Audit.** " + ", ".join(f"{k} {v['status']} ({v['note']})" for k, v in sorted(c["audit_status"].items())))
    a(f"\n**Shown in decks.** {', '.join(c['in_decks']) if c['in_decks'] else 'none'}")
    a("")
a("## Subjects, with their own assumptions and limitations")
a("")
for sid, s in subjects.items():
    a(f"### {sid} - {para(s.get('name'))}")
    a("")
    a(f"`{s['dir']}`, from `{s.get('script')}`, method status `{s.get('method_status')}`.")
    if s.get("operation_description"):
        a("")
        a(f"**What was done.** {para(s['operation_description'])}")
    if s.get("question"):
        a("")
        a(f"**Question.** {para(s['question'])}")
    if s.get("rationale"):
        a("")
        a(f"**Why.** {para(s['rationale'])}")
    if s.get("assumptions"):
        a("")
        a("**Assumptions.**")
        for x in s["assumptions"]:
            a(f"- {para(x)}")
    if s.get("limitations"):
        a("")
        a("**Limitations.**")
        for x in s["limitations"]:
            a(f"- {para(x)}")
    if s.get("characterization"):
        a("")
        a("**Tables.** " + ", ".join(
            f"`{k}` ({v['n_rows']} rows{', truncated in JSON' if v.get('truncated') else ''})"
            for k, v in s["characterization"].items()))
    a("")
a("## Decisions that constrain the work")
a("")
for d in decisions:
    a(f"### {d['date']} - {d['title']}")
    a("")
    for k in ("question", "decision", "rationale", "numbers", "consequence"):
        if d["fields"].get(k):
            a(f"**{k.capitalize()}.** {d['fields'][k]}")
            a("")
a("## Open questions")
a("")
for q in questions:
    a(f"### {q['id']}. {q['title']}")
    a("")
    a(para(q["body"]))
    a("")
a("## The independent scientific context review")
a("")
a(f"Reviewed {review.get('reviewed_at')}, {bundle['scientific_context_review']['n_assessments']} assessments.")
a("")
a(para(review.get("summary")))
a("")
(OUT_DIR / "review_bundle.md").write_text("\n".join(L) + "\n")

n_tables = sum(len(s.get("characterization") or {}) for s in subjects.values())
(OUT_DIR / "README.md").write_text("\n".join([
    "# Agent review bundle",
    "",
    "`review_bundle.json` and `review_bundle.md` hold the same content in two shapes: the JSON",
    "for an agent that will query it, the Markdown for one that will read it end to end. Both",
    "are built by `python3 presentations/build/build_review_bundle.py` and are never edited by hand.",
    "",
    "## What is in it",
    "",
    f"- every one of the {len(claim_recs)} claims, with its statement, interpretation, conditions,",
    "  statistic, the subjects it cites resolved to their own assumptions and limitations, its",
    "  audit status, the independent-verification lines on it (one per PASS check by",
    "  independent_recompute, direct_calculation or source_implication, never same_implementation,",
    "  in its statistics audit or, where the checked step declares a bound in its manifest and the",
    "  check reports a measured value for every quantity that bound names, in the transformation",
    "  audit of an artifact it cites; contract 0.1.53),",
    "  the independent context review's rating, and which decks show it;",
    f"- every one of the {len(subjects)} artifacts and figures, with its declared steps, its",
    f"  assumptions, its limitations and its characterization tables ({n_tables} tables; one of at",
    f"  most {MAX_TABLE_ROWS} rows is carried whole, a larger one by shape, header and path);",
    f"- the {len(decisions)} durable decisions, each with the question it answers and its rationale;",
    f"- the {len(questions)} open questions;",
    "- the scientific context review's summary and per-claim assessments;",
    "- every audit result's status, and the full text of any check that is not PASS, as of",
    f"  {AV_TAKEN_AT}: the build reads `audit_view.py --yaml` once and writes what it read to",
    "  `audit_view_snapshot.yaml`, which `review_bundle.json` names under `inputs` with that time",
    "  and its checksum.",
    "",
    "## What is not in it, on purpose",
    "",
    "- **No finding of its own.** Every sentence is copied from a claim, a manifest, a README, a",
    "  decision, a question or the context review, and the JSON records where each came from.",
    "- **No resolution of disagreements.** Where two sources differ, both are present, because a",
    "  disagreement is what a reviewer should see rather than what a build step should settle.",
    "- **No prompts.** The bundle asks the reviewer nothing and suggests nothing to doubt; a",
    "  prompt of that kind would shape the review it exists to serve.",
    "- **No data objects.** The `.rds` and `.csv` primary objects are not copied; each subject's",
    "  directory and output checksum are given so they can be read where they live.",
    "",
    "## What a reviewer should know before starting",
    "",
    DESIGN["reviewer_note"],
    "",
]) + "\n")

print(f"wrote {OUT_DIR/'review_bundle.json'} ({len(claim_recs)} claims, {len(subjects)} subjects, "
      f"{n_tables} tables, {len(decisions)} decisions, {len(questions)} questions), "
      f"{OUT_DIR/'review_bundle.md'} and {OUT_DIR/'README.md'}")
