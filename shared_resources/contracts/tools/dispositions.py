#!/usr/bin/env python3
"""The WARN findings a project has decided to accept (audit_contract.md, "The
project's dispositions").

`workspace/dispositions.yaml` is the project's, not an audit's. Nothing here
changes a check's status: a disposition is a second record laid beside the
auditor's, saying that the project has answered the finding and is not going to
act on it. The audit view reads it to tell a finding nobody has answered from one
somebody has; `validate_project.py` reads it to refuse one that does not match
what the audits actually hold.

A disposition is bound to the question its check asks, by the SHA-256 of the
check's `expected` text. Numbers in `observed` move between runs and the
disposition stands; a changed `expected` means the catalog entry is asking
something else, so the disposition has lapsed and is decided again.
"""
import datetime
import hashlib
import re
from pathlib import Path

import yaml

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
import paths  # noqa: E402

FILENAME = "dispositions.yaml"

# The audit subtree a disposition names, and the `audit_type` its results record.
SUBTREES = {
    "rationale": "rationale",
    "reproducibility": "reproducibility",
    "transforms": "transformation",
    "statistics": "statistics",
    "figures": "figure",
}

FIELDS = ("audit", "subject", "check_id", "question_sha256", "decided_by", "decided_at", "reason")


def question_sha256(expected):
    """The digest a disposition records: of the check's `expected` string as UTF-8,
    without a trailing newline."""
    return hashlib.sha256(str(expected or "").rstrip("\n").encode()).hexdigest()


def load(ws):
    """The entries in workspace/dispositions.yaml; [] when there is no such file."""
    path = Path(ws) / FILENAME
    if not path.exists():
        return []
    try:
        doc = yaml.safe_load(path.read_text()) or {}
    except yaml.YAMLError:
        return []
    return [_plain(d) for d in (doc.get("dispositions") or [])]


def checks(ws):
    """{(subtree, subject, check_id): check} for every check the audit subtrees hold."""
    out = {}
    # The subtree comes from the resolver rather than from the path: in a project with
    # one folder per agent every record sits in that agent's `output/`, so the folder
    # above a subject is named `output` and not after the audit.
    for subtree, directory in paths.audit_record_dirs(ws):
      for path in sorted(directory.glob("*/audit.yaml")):
        try:
            doc = yaml.safe_load(path.read_text()) or {}
        except yaml.YAMLError:
            continue
        for c in doc.get("checks") or []:
            if c.get("check_id"):
                out[(subtree, path.parent.name, c["check_id"])] = c
    return out


def accepted(ws):
    """{(audit_type, subject, check_id)} the project has disposed of, counting only the
    entries whose digest is still the question's. A lapsed entry accepts nothing."""
    live = checks(ws)
    out = set()
    for d in load(ws):
        key = (d.get("audit"), d.get("subject"), d.get("check_id"))
        check = live.get(key)
        if check is None or d.get("audit") not in SUBTREES:
            continue
        if check.get("status") != "WARN":
            continue
        if d.get("question_sha256") != question_sha256(check.get("expected")):
            continue
        out.add((SUBTREES[d["audit"]], d["subject"], d["check_id"]))
    return out


def _flat(text):
    """Text compared without regard to how it was wrapped: a reason folded by YAML and
    the same sentence wrapped in a README must count as the same words."""
    return re.sub(r"\s+", " ", str(text or "")).strip()


def _subject_limitations(ws, subject):
    """Where the subject states what it does not support, as (field name, text): an
    artifact's or figure's `limitations`, or a claim's `conditions`. None when there is
    no subject with that id."""
    ws = Path(ws)
    for sub in ("artifacts", "figures"):
        for mf in sorted((ws / sub).glob("*/manifest.yaml")):
            try:
                m = yaml.safe_load(mf.read_text()) or {}
            except yaml.YAMLError:
                continue
            if (m.get("artifact_id") or m.get("figure_id")) == subject:
                return "limitations", " ".join(m.get("limitations") or [])
    claims_file = ws / "claims" / "claims.yaml"
    if claims_file.exists():
        try:
            doc = yaml.safe_load(claims_file.read_text()) or {}
        except yaml.YAMLError:
            doc = {}
        for c in doc.get("claims") or []:
            if c.get("claim_id") == subject:
                conditions = c.get("conditions")
                return "conditions", (" ".join(conditions) if isinstance(conditions, list)
                                      else str(conditions or ""))
    return None


def _plain(value):
    """YAML reads an unquoted 2026-10-01 as a date; the schema speaks of strings. The
    file is not wrong for leaving the quotes off, so the dates are rendered before it
    is checked."""
    if isinstance(value, dict):
        return {k: _plain(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_plain(v) for v in value]
    if isinstance(value, (datetime.date, datetime.datetime)):
        return value.isoformat()
    return value


def _schema_problems(doc):
    """What the published schema rejects, where jsonschema is installed. The checks
    below do not repeat it: the schema holds the shape of the file (the digest's form,
    the subtree names, no stray keys) and this module holds what only the project's own
    audits can answer."""
    schema_path = Path(__file__).resolve().parents[1] / "schemas" / "dispositions.schema.yaml"
    try:
        from jsonschema import Draft202012Validator
    except ImportError:
        return []
    try:
        schema = yaml.safe_load(schema_path.read_text())
    except (OSError, yaml.YAMLError):
        return []
    return [f"{FILENAME}: {e.json_path} {e.message}"
            for e in sorted(Draft202012Validator(schema).iter_errors(_plain(doc)), key=lambda e: e.path)]


def problems(ws):
    """Everything wrong with the project's dispositions, one line each.

    A disposition that names nothing, accepts what may not be accepted, or whose reason
    the subject does not state is refused. One whose digest has moved is reported as
    lapsed: the question changed, so the decision is the user's to make again.
    """
    ws = Path(ws)
    out = []
    if not (ws / FILENAME).exists():
        return out
    try:
        doc = yaml.safe_load((ws / FILENAME).read_text()) or {}
    except yaml.YAMLError as exc:
        return [f"{FILENAME} is not readable as YAML: {exc}"]
    if not isinstance(doc, dict) or not isinstance(doc.get("dispositions"), list):
        return [f"{FILENAME} must hold a list under `dispositions`"]
    out += _schema_problems(doc)
    live = checks(ws)
    seen = set()
    for i, d in enumerate(_plain(doc["dispositions"])):
        where = f"{FILENAME}[{i}]"
        if not isinstance(d, dict):
            out.append(f"{where}: not a mapping")
            continue
        missing = [f for f in FIELDS if not d.get(f)]
        if missing:
            out.append(f"{where}: missing {', '.join(missing)}")
            continue
        where = f"{FILENAME} {d['audit']}/{d['subject']}/{d['check_id']}"
        if d["audit"] not in SUBTREES:
            out.append(f"{where}: `audit` is not one of {', '.join(SUBTREES)}")
            continue
        key = (d["audit"], d["subject"], d["check_id"])
        if key in seen:
            out.append(f"{where}: disposed of twice")
            continue
        seen.add(key)
        check = live.get(key)
        if check is None:
            out.append(f"{where}: no such check in the audit subtrees")
            continue
        if check.get("status") != "WARN":
            out.append(f"{where}: is {check.get('status')}, and only a WARN may be disposed of")
            continue
        stated = _subject_limitations(ws, d["subject"])
        if stated is None:
            out.append(f"{where}: no artifact, figure or claim with that id")
        elif _flat(d["reason"]) not in _flat(stated[1]):
            out.append(f"{where}: the reason is not stated in the subject's {stated[0]}")
        if d["question_sha256"] != question_sha256(check.get("expected")):
            out.append(f"{where}: lapsed, the check now asks a different question "
                       f"(current digest {question_sha256(check.get('expected'))})")
    return out
