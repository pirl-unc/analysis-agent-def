"""Independent-verification entries for the decks and the agent review bundle.

contract/presentation_provenance.md, "Traceability and independent verification": a result
slide shows, in full, every check on the claims it states that reached its observation without
the analysis's own code or intermediate objects, and the agent review bundle carries the same
checks beside the claim. Each check is one entry in the form of presentation-citations PCI-V06:

    Independently verified observation by checking:
    Checked: <the observation or quantity checked>
    Compared with: <the source evidence or independent calculation>
    Audit: <check identifier and recorded status>

The entries are read from the claim's statistics audit result, audit/statistics/<claim>/audit.yaml,
never typed: one per check with status PASS and a qualifying method. `same_implementation` never
qualifies (rerunning the generating code shows determinism, not correctness), nor does
`inspection`, and a check that failed or was incomplete is never an entry (PCI-V10).

What was checked is the check's `expected`; what it was compared with is the "Checked by" clause
of its `description` (the statistics auditor writes every description as "If the statement is
supported, <expected>. Checked by <how>. Observed: <what>"). A description without that clause
falls back to the check's evidence files, and failing those to the check id, so a qualifying check
is never dropped for its wording. Both halves are the audit record's own words (PCI-V02), with
the group names of READER_TERMS below replaced by the decks' labels (PCI-V09), and nothing here
shortens them: an entry is never cut short (PCI-V08). Where an entry does not fit
beside the result, the deck builder moves it to a linked continuation slide (PCI-V07).

Declared-bound checks (contract 0.1.52 and 0.1.53, presentation_provenance.md, "Which qualifying
checks are on a claim"; D-180, D-186). A check in the transformation audit of an artifact a claim
lists in its `evidence` is also on that claim when the step it checks declares a bound (the step's
entry in the artifact's manifest carries `nondeterminism.bound`) and the check's own `observed`
reports a measured value for every quantity that bound names. No other check on an evidence artifact
is. Read mechanically: the check's id is T-<artifact>-step-<n>, step n (counted from 1 in the
manifest's operation.steps) declares the bound, the check passed by a qualifying method, the bound
names at least one quantity of QUANTITIES below, and for each one it names the check's `observed`
holds that quantity's measured value. A bound that names no quantity in QUANTITIES qualifies nothing
until one is added for it: an entry must not say a bound was measured when no rule here can tell.
Such an entry names the bound (the clauses of the manifest's `bound` that name its quantities, in
its own words), the value the auditor measured (the check's `observed`, whole) and the date of the
audit (PCI-V06 form):

    Checked: The bound declared for the <kind> step (step <n>) of "<short name>": "<bound>".
    Compared with: The auditor's <method> of the step, which observed: <observed>.
    Audit: <check id>, <method>, in the transformation audit of <date> of "<short name>",
           evidence for <claims>: <status>.

The short name is the artifact's `stage` in the deck's process.json, the name its process slide
pairs with the ID (PRE-U13, PRE-U14).

Used by presentations/build/build_deck.py and presentations/build/build_review_bundle.py; tested by
presentations/build/tests/test_verification_lines.py on a synthetic audit result.
"""
import json
import re
from pathlib import Path

import yaml

from vocabulary import vocab

from project import audit_dir_of

QUALIFYING = ("independent_recompute", "direct_calculation", "source_implication")
HEADING = "Independently verified observation by checking:"
LABELS = ("Checked: ", "Compared with: ", "Audit: ")
METHOD_WORDS = {"independent_recompute": "independent recomputation",
                "direct_calculation": "direct calculation",
                "source_implication": "check against the source data"}
STALE_NOTE = "; this audit checked an earlier output of the analysis, and a re-audit is pending"
# The decks name each group of cells by the rule that selects it, one label per rule
# (scientific-presentation PRS-L01 to L03), and the audit records use older names for some of
# them. An entry may be reworded for the reader if its meaning, method, evidence and status are
# unchanged (PCI-V09), so these names, and only these, are replaced in the deck's wording; the
# review bundle keeps the record's own description beside every entry (PCI-V05).
READER_TERMS = [
    ("carrying/background split", "split into high-posterior and low-posterior groups"),
    ("carrying-group sizes", "high-posterior-group sizes"),
    ("the struck genes", "the removed genes"),
    ("struck genes", "removed genes"),
    ("background-rule spread", "spread under A10's test"),
    ("background rule:", "A10's test:"),
    ("carrying a scFv read", "with at least one scFv UMI"),
    ("scFv-detected under the production per-cell call", "model-called (A12c)"),
]


def for_reader(text):
    for old, new in READER_TERMS:
        text = text.replace(old, new)
    return vocab(text)


def _flat(text):
    return " ".join(str(text or "").split())


def _cap(text):
    return text[:1].upper() + text[1:]


def _what(check):
    """What was checked, from the record's `expected`, without the auditor's leading 'that'."""
    what = _flat(check.get("expected")).rstrip(". ")
    if not what:
        m = re.search(r"If the statement is supported,\s*(.*?)\.?\s*Checked by", _flat(check.get("description")))
        what = m.group(1) if m else _flat(check.get("description")).rstrip(". ")
    return _cap(re.sub(r"^that\s+", "", what, flags=re.I))


def _against(check):
    m = re.search(r"Checked by\s+(.*?)\s*(?:Observed:|$)", _flat(check.get("description")))
    if m and m.group(1).strip(" ."):
        return _cap(m.group(1).strip().rstrip(".").rstrip())
    ev = [str(e) for e in (check.get("evidence") or [])]
    return ", ".join(ev) if ev else f"The auditor's record of {check.get('check_id')}"


def _audit(check, claim_id, audit, stale):
    when = str((audit or {}).get("evaluated_at") or "")[:10]
    of = f" of {claim_id}" if claim_id else ""
    return (f"{check.get('check_id')}, {METHOD_WORDS[check.get('method')]}, in the statistics audit{of}"
            + (f" of {when}" if when else "") + f": {check.get('status')}" + (STALE_NOTE if stale else "") + ".")


def entry_lines(rec):
    """The four lines of one entry, whole: the heading and the three labelled lines."""
    return [HEADING, f"{LABELS[0]}{rec['what']}.", f"{LABELS[1]}{rec['against']}.", f"{LABELS[2]}{rec['audit']}"]


def verification_lines(audit, stale=False, claim_id=None):
    """[{check_id, method, status, what, against, audit, stale, record, entry, line}] for one statistics
    audit result (a parsed audit.yaml), in the result's own check order. `stale` marks every entry
    of a result that audit_view.py shows as STALE, so a check of an earlier output never reads as
    current. `record` is the check's own wording in the audit file, for the review bundle (PCI-V05);
    `entry` is the four lines of PCI-V06; `line` is the same entry on one line."""
    out = []
    for c in (audit or {}).get("checks") or []:
        if c.get("status") != "PASS" or c.get("method") not in QUALIFYING:
            continue
        rec = {"check_id": c.get("check_id"), "method": c.get("method"), "status": c.get("status"),
               "what": for_reader(_what(c)), "against": for_reader(_against(c)),
               "audit": _audit(c, claim_id, audit, stale),
               "stale": bool(stale),
               "record": {k: c.get(k) for k in ("expected", "description", "observed", "evidence")}}
        rec["entry"] = entry_lines(rec)
        rec["line"] = " ".join(rec["entry"])
        out.append(rec)
    return out


def claim_lines(ws, claim_id, stale=False):
    """The entries for one claim, from its statistics audit result; [] where the claim has no
    statistics audit (an interpretive claim) or the result is about another subject. Where that
    audit's results are is the project's own shape, resolved by `project.audit_dir_of`."""
    p = audit_dir_of(ws, "statistics") / claim_id / "audit.yaml"
    if not p.exists():
        return []
    audit = yaml.safe_load(p.read_text()) or {}
    if audit.get("audit_type") not in (None, "statistics"):
        return []
    if claim_id not in {s.get("id") for s in audit.get("subjects") or []}:
        return []
    return verification_lines(audit, stale=stale, claim_id=claim_id)


# ------------------------------------------------------------- declared-bound checks (0.1.52)
STEP_CHECK = re.compile(r"^T-(?P<aid>[A-Z]\d+[a-z]?)-step-(?P<n>\d+)$")
_NUM = r"(\d*\.\d+|\d+)"
# The quantities a declared bound can name: (name, how a manifest's bound names it, how a check's
# `observed` reports a measured value of it). The observed patterns are the transformation
# auditor's own phrasing. Run-to-run equality has no observed pattern a transformation check can
# match: the audit recomputes a step once and does not compare two runs of it (0.1.53).
QUANTITIES = [
    ("neighbour agreement", re.compile(r"neighbou?r agreement", re.I),
     re.compile(_NUM + r" of \d+ sampled units agree", re.I)),
    ("adjusted Rand index", re.compile(r"adjusted Rand index", re.I),
     re.compile(r"\bARI\b[^;\d]*" + _NUM)),
    ("nearest-neighbour overlap", re.compile(r"nearest-neighbou?r overlap", re.I),
     re.compile(r"\bmedian " + _NUM + r"\b[^;]*sampled units", re.I)),
    ("equality between two runs", re.compile(r"\bequal between two runs", re.I),
     re.compile(r"between (?:the )?two runs[^;]*?" + _NUM, re.I)),
]


def bound_quantities(bound):
    """The names of the QUANTITIES a declared bound names, in QUANTITIES order."""
    return [q for q, names, _ in QUANTITIES if names.search(_flat(bound))]


def measures_bound(bound, observed):
    """True when the bound names at least one known quantity and `observed` reports a measured value
    for every one it names (contract 0.1.53)."""
    named = [(q, seen) for q, names, seen in QUANTITIES if names.search(_flat(bound))]
    return bool(named) and all(seen.search(_flat(observed)) for _, seen in named)


def _manifest(ws, aid):
    for p in sorted((Path(ws) / "artifacts").glob(f"{aid}_*/manifest.yaml")):
        m = yaml.safe_load(p.read_text()) or {}
        if m.get("artifact_id") == aid:
            return m
    return {}


def declared_bounds(ws, aid):
    """{step number: (kind, bound text)} for every step of <aid>'s manifest that declares
    nondeterminism.bound, steps counted from 1 in operation.steps."""
    op = _manifest(ws, aid).get("operation") or {}
    steps = op.get("steps") if isinstance(op, dict) else None
    out = {}
    for n, s in enumerate(steps or [], 1):
        nd = (s or {}).get("nondeterminism") if isinstance(s, dict) else None
        if isinstance(nd, dict) and _flat(nd.get("bound")):
            out[n] = (str(s.get("kind") or "declared"), _flat(nd.get("bound")))
    return out


def bound_statement(bound):
    """The parts of a manifest's `bound` that state the bound: each clause (a sentence, or a part of
    one between semicolons) that names one of its quantities, outside the analysis's own
    "Measured ..." account, in the manifest's words without the code marks, each in its own
    quotation marks. A bound naming no known quantity is quoted by its first sentence. The rest is
    the analysis's own account of it, which the review bundle keeps."""
    sentences = re.split(r"(?<=\.)\s+(?=[A-Z])", _flat(bound))
    parts = [cl.strip().rstrip(". ") for sen in sentences if not sen.startswith("Measured")
             for cl in sen.split("; ") if bound_quantities(cl)]
    parts = [p.replace("`", "") for p in (parts or [sentences[0].rstrip(". ")])]
    return "\u201d and \u201c".join(parts)


def short_names(src_dir):
    """artifact id -> the short name its process slide pairs with the ID: process.json's `stage`, in
    `src_dir`, the folder whose slide text the deck is built from (lib/project.py slide_text_dir). A
    folder without a process table, such as a figure pack's, gives none."""
    try:
        proc = json.loads((Path(src_dir) / "process.json").read_text())
    except (OSError, ValueError):
        return {}
    return {k: v.get("stage") for k, v in proc.items() if not k.startswith("_") and isinstance(v, dict)}


def _claims_phrase(claims):
    cl = list(claims)
    return cl[0] if len(cl) == 1 else ", ".join(cl[:-1]) + " and " + cl[-1]


def bound_lines(ws, aid, claims=(), stale=False, name=None):
    """The declared-bound entries of evidence artifact <aid>, one per qualifying check of its
    transformation audit (audit/transforms/<aid>/audit.yaml) that the contract puts on a claim
    citing it; `claims` are the claims they are shown for, named in the Audit line. Same keys as
    verification_lines, plus kind "bound", the artifact, the step and the manifest's bound."""
    p = audit_dir_of(ws, "transforms") / aid / "audit.yaml"
    bounds = declared_bounds(ws, aid)
    if not p.exists() or not bounds:
        return []
    audit = yaml.safe_load(p.read_text()) or {}
    if audit.get("audit_type") not in (None, "transformation"):
        return []
    if aid not in {s.get("id") for s in audit.get("subjects") or []}:
        return []
    when = str(audit.get("evaluated_at") or "")[:10]
    label = f"\u201c{name or aid}\u201d"
    out = []
    for c in audit.get("checks") or []:
        m = STEP_CHECK.match(str(c.get("check_id") or ""))
        if not m or m.group("aid") != aid or int(m.group("n")) not in bounds:
            continue
        if c.get("status") != "PASS" or c.get("method") not in QUALIFYING:
            continue
        n = int(m.group("n"))
        kind, bound = bounds[n]
        if not measures_bound(bound, c.get("observed")):
            continue
        mw = METHOD_WORDS[c.get("method")]
        rec = {"check_id": c.get("check_id"), "method": c.get("method"), "status": c.get("status"),
               "kind": "bound", "artifact": aid, "step": n, "bound": bound, "claims": list(claims),
               "what": for_reader(f"The bound declared for the {kind} step (step {n}) of {label}: "
                                  f"\u201c{bound_statement(bound)}\u201d"),
               "against": for_reader(f"The auditor's {mw} of the step, which observed: "
                                     + _flat(c.get("observed")).rstrip(". ")),
               "audit": (f"{c.get('check_id')}, {mw}, in the transformation audit"
                         + (f" of {when}" if when else "") + f" of {label}"
                         + (f", evidence for {_claims_phrase(claims)}" if claims else "")
                         + f": {c.get('status')}" + (STALE_NOTE if stale else "") + "."),
               "stale": bool(stale),
               "record": {k: c.get(k) for k in ("expected", "description", "observed", "evidence")}}
        rec["entry"] = entry_lines(rec)
        rec["line"] = " ".join(rec["entry"])
        out.append(rec)
    return out


def evidence_ids(claim):
    """The artifact IDs a claim lists in its `evidence`, in its order (figures are not audited
    by the transformation audit)."""
    return [e.get("id") for e in claim.get("evidence") or [] if str(e.get("id") or "").startswith("A")]
