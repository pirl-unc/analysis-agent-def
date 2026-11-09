#!/usr/bin/env python3
"""Print the audit picture of a project: one row per claim, one row per subject.

    python3 tools/audit_view.py <project or workspace> [--yaml] [--claims-only]

Nothing is stored. The view is a join of what the audit subtrees already hold
(every audit subtree's <subject>/audit.yaml, wherever the project's shape puts it:
tools/paths.py) with the workspace's claims/
claims.yaml and the current manifests, computed when asked (audit_contract.md,
"The audit view").

A result is shown as STALE when the part of the subject its own audit reads
changed after the audit: its current output checksum differs from the one the
result recorded, or one of the identity components the result listed
(subject_identity.py: content, execution, declarations, reasons, narrative,
claims) now has a different hash. It is STALE too when it omits a component its
audit type must record (the schema's minimum for that type): the audit was
redefined to read something the result never looked at, so the result cannot
speak for the subject as it is. A result that recorded a single identity_sha256 is compared
whole, and one that recorded neither is STALE when the manifest's created_at is
later than the result's evaluated_at. A STALE result says nothing about the
subject as it is now. STALE ranks below ACCEPTED, so a claim whose evidence
changed cannot show PASS or ACCEPTED.

A claim the project no longer states (`status` other than `stated`: superseded or
withdrawn) is never STALE. Its row stays, with its result as it was evaluated, and
the summary names it. Superseding a claim edits its own block, which otherwise made
its result stale at once and left every reader asking for an audit nobody would run:
the auditors list only stated claims.

A result whose checks are PASS but for ones that are closed by the auditor's own
rules or disposed of by the project (workspace/dispositions.yaml) is shown as
ACCEPTED, which ranks between STALE and PASS: the shortfall is still on the row,
and it is not work the analysis owes.

Per claim, for each audit type: the worst status among the claim's evidence
subjects (artifacts and figures) that have a result of that type; for the
statistics audit, the claim's own result; "-" where nothing has run. An
interpretive claim takes the worst row of the claims it depends on. Overall is
the worst status present; a claim with no result at all is "not audited".
"""
import argparse
import datetime
import re
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dispositions  # noqa: E402
import paths  # noqa: E402
from subject_identity import COMPONENTS, audited_claim, components, identity  # noqa: E402

ORDER = {"FAIL": 0, "WARN": 1, "NOT_RUN": 2, "STALE": 3, "ACCEPTED": 4, "PASS": 5}

# The checks each audit must run on a subject, from audit_contract.md, "A result's
# status from its checks". A NOT_RUN among them is the audit not having been performed,
# so this view does not let a closed finding or a disposition lift such a row the way it
# lifts a mark the picture cannot show.
MUST_RUN = {
    "rationale": ("reason", "fit", "claims"),
    "reproducibility": ("runnable", "reproduced", "cited"),
    "transformation": ("inputs", "code"),
    "statistics": ("numbers", "evidence"),
    "figure": ("inputs", "axes", "groups", "words"),
}


def must_run(audit_type, check_id):
    """True when this check id names one of its audit's must-run entries. The id is
    `<letter>-<subject>-<entry>` and the entry may carry an item after it
    (`F-F21-axes-B`, `P-A20-lineage-A17b`, `T-A02-step-3`), so the entry is read up to
    the next hyphen."""
    parts = str(check_id or "").split("-")
    if len(parts) < 3:
        return False
    return parts[2] in MUST_RUN.get(audit_type, ())


def _instant(stamp):
    """A recorded stamp as an instant, or None where it cannot be read.

    A stamp with no offset is read as UTC: that is what every stamp written before an
    agent image carried a timezone is, and the stamps that carry one say so.
    """
    s = str(stamp or "").strip().replace("Z", "+00:00")
    if not s:
        return None
    m = re.search(r"([+-])(\d{2})(\d{2})$", s)
    if m:                                  # +0000, which fromisoformat wants as +00:00
        s = s[:m.start()] + f"{m.group(1)}{m.group(2)}:{m.group(3)}"
    try:
        d = datetime.datetime.fromisoformat(s)
    except ValueError:
        return None
    return d if d.tzinfo else d.replace(tzinfo=datetime.timezone.utc)


def written_after(created, evaluated):
    """Whether the manifest was written after the result was evaluated, as instants.

    Comparing the two as text is right only while every stamp carries the same offset.
    An agent container that keeps local time writes -0400, and "09:00:00-0400" reads as
    earlier than "12:00:00+0000" by text although it is an hour later, which would leave
    a result reading current over a manifest written after it. Where either stamp cannot
    be read, the text comparison stands, so nothing becomes less strict than it was.
    """
    c, e = _instant(created), _instant(evaluated)
    if c is None or e is None:
        return str(created) > str(evaluated)
    return c > e

# {subject_id: (checks that could not be run, checks attempted)}, filled by load_results.
unmeasurable = {}
# Check ids the auditor marked `closed`: not PASS, and not the analysis's to answer
# (audit_contract.md, "What each status means"). The status grid still shows the
# shortfall; this names the checks so a reader is not sent to fix one of them.
closed_checks = []
# Claims whose result is kept as evaluated because the project no longer states them.
superseded_claims = []
# Check ids the project disposed of: a WARN the user accepted rather than acted on
# (audit_contract.md, "The project's dispositions"). Named for the same reason.
disposed_checks = []
# {path: what went wrong} for every file this view could not read. A result, a manifest
# or a claims file that will not parse used to be skipped in silence, so the subject it
# records read as one no auditor had reached, which is the one reading that asks for
# nothing. Keyed by path, so a second pass over the same project records it once.
unreadable = {}
TYPES = ["rationale", "reproducibility", "transformation", "statistics", "figure"]


def minimum_components(schema_path=None):
    """{audit_type: {component, ...}} the result schema requires of a result that records
    an identity at all. The schema is the one statement of what each audit's role reads;
    reading it here keeps the view from drifting from it."""
    schema_path = Path(schema_path or Path(__file__).resolve().parents[1] / "schemas" / "audit-result.schema.yaml")
    try:
        schema = yaml.safe_load(schema_path.read_text()) or {}
    except (OSError, yaml.YAMLError) as e:
        # With no schema every result passes the components check, so say which file
        # was not read rather than reporting a project as recording what it must.
        unreadable[str(schema_path)] = f"result schema: {type(e).__name__}: {e}"
        return {}
    out = {}
    for rule in schema.get("allOf") or []:
        want = (((rule.get("if") or {}).get("properties") or {}).get("audit_type") or {}).get("const")
        req = ((((((rule.get("then") or {}).get("properties") or {}).get("subjects") or {})
                 .get("items") or {}).get("properties") or {}).get("identity") or {}).get("required")
        if want and req:
            out[want] = set(req)
    return out


MINIMUM_COMPONENTS = minimum_components()


def worst(statuses):
    statuses = [s for s in statuses if s in ORDER]
    return min(statuses, key=ORDER.get) if statuses else None


def current_subjects(ws):
    """{subject_id: (output sha256s, created_at, (identity, legacy identity), components)} from every manifest."""
    out = {}
    for sub in ("artifacts", "figures"):
        for mf in sorted((ws / sub).glob("*/manifest.yaml")):
            try:
                m = yaml.safe_load(mf.read_text()) or {}
            except yaml.YAMLError as e:
                unreadable[str(mf)] = f"manifest: {type(e).__name__}: {e}"
                continue
            sid = m.get("artifact_id") or m.get("figure_id") or mf.parent.name.split("_")[0]
            outs = [m["output"]] if isinstance(m.get("output"), dict) else (m.get("outputs") or [])
            # Both identities: the current one and the 0.1.37/0.1.38 one that hashed the README
            # whole, so results recorded before 0.1.39 stay current until the subject changes.
            # Both forms of the claims component too: the current one, without the
            # claims' short names, and the 0.1.53 to 0.1.62 one that hashed each claim
            # whole, so results recorded in that form stay current until the claims change.
            parts = components(mf.parent) or {}
            if parts:
                parts["claims_legacy"] = components(mf.parent, legacy=True)["claims"]
            out[sid] = ({o.get("sha256") for o in outs if isinstance(o, dict) and o.get("sha256")},
                        str(m.get("created_at") or ""),
                        (identity(mf.parent), identity(mf.parent, legacy=True)),
                        parts)
    return out


def claim_block_sha256(claim):
    """The checksum of a claim's own block, as the statistics audit records it
    (audit_contract.md, "Statistical validation agent"), over everything in it but the
    presentation-only fields (subject_identity.PRESENTATION_FIELDS)."""
    import hashlib
    audited = audited_claim(claim)
    return hashlib.sha256(yaml.safe_dump(audited, sort_keys=True, allow_unicode=True).encode()).hexdigest()


def load_results(ws):
    """{audit_type: {subject_id: status}} from every audit subtree's audit.yaml files.

    A result records the sha256 of each subject it checked, its content identity
    (tools/subject_identity.py) and when it was evaluated. Where the subject's
    manifest now lists a different output checksum, or its identity differs from
    the recorded one, the status is STALE. A result that recorded no identity is
    STALE when the manifest was written after the evaluation (the rule before
    contract 0.1.37).
    """
    current = current_subjects(ws)
    claims_file = ws / "claims" / "claims.yaml"
    try:
        blocks = ((yaml.safe_load(claims_file.read_text()) or {}).get("claims") or []) if claims_file.exists() else []
        claims_now = {c.get("claim_id"): claim_block_sha256(c) for c in blocks}
        claims_state = {c.get("claim_id"): (c.get("status") or "stated") for c in blocks}
    except yaml.YAMLError as e:
        unreadable[str(claims_file)] = f"claims: {type(e).__name__}: {e}"
        claims_now = {}
        claims_state = {}
    out = {t: {} for t in TYPES}
    unmeasurable.clear()
    superseded_claims.clear()
    closed_checks.clear()
    disposed_checks.clear()
    accepted = dispositions.accepted(ws)
    for path in sorted(r for _, d in paths.audit_record_dirs(ws)
                       for r in d.glob("*/audit.yaml")):
        try:
            doc = yaml.safe_load(path.read_text()) or {}
        except yaml.YAMLError as e:
            unreadable[str(path)] = f"result: {type(e).__name__}: {e}"
            continue
        t = doc.get("audit_type")
        if t in out:
            evaluated = str(doc.get("evaluated_at") or "")
            checks = doc.get("checks") or []
            not_run = sum(1 for c in checks if c.get("status") == "NOT_RUN")
            closed_checks.extend(c.get("check_id") for c in checks
                                 if c.get("closed") and c.get("status") != "PASS")
            for s in doc.get("subjects") or []:
                settled = {c.get("check_id") for c in checks
                           if c.get("closed") and c.get("status") != "PASS"}
                settled |= {cid for (at, sid2, cid) in accepted
                            if at == t and sid2 == s.get("id")}
                disposed_checks.extend(cid for (at, sid2, cid) in accepted
                                       if at == t and sid2 == s.get("id"))
                if checks and s.get("id"):
                    # How much of the subject this audit could not check. A NOT_RUN check
                    # is recorded and ranks above nothing, so without this the reader
                    # cannot tell a fully checked subject from a mostly unchecked one.
                    a, b = unmeasurable.get(s["id"], (0, 0))
                    unmeasurable[s["id"]] = (a + not_run, b + len(checks))
                sid, sha = s.get("id"), s.get("sha256")
                status = doc.get("status")
                if settled and status != "PASS":
                    # A finding the auditor's rules closed or the project disposed of is
                    # not work the analysis owes, so it does not hold the row below the
                    # status the remaining checks justify. Nothing it answered is erased:
                    # the check keeps its own status, and both are named under the grid.
                    # A NOT_RUN the auditor could not measure is already reported in
                    # the unchecked column, so it does not stand in for an open finding
                    # here: without this, a subject whose only finding its own rules
                    # closed read NOT_RUN, as F14c and F14d did (D-127).
                    effective = worst([
                        "ACCEPTED" if (c.get("check_id") in settled
                                       or (c.get("status") == "NOT_RUN"
                                           and c.get("cause") == "unmeasurable"
                                           and not must_run(t, c.get("check_id"))))
                        else c.get("status") for c in checks])
                    if effective and ORDER.get(effective, -1) > ORDER.get(status, -1):
                        status = effective
                if sid in current:
                    shas, created, ident, parts = current[sid]
                    recorded_parts = s.get("identity") or {}
                    recorded_ident = s.get("identity_sha256")
                    if sha and shas and sha not in shas:
                        status = "STALE"
                    elif recorded_parts:
                        # Only the components this audit read: an edit to a part it
                        # never looked at leaves its result current.
                        if any(parts.get(c) != recorded_parts[c]
                               and not (c == "claims"
                                        and parts.get("claims_legacy") == recorded_parts[c])
                               for c in COMPONENTS if c in recorded_parts):
                            status = "STALE"
                        # A component the audit's role now requires, that this result
                        # never recorded, was not read when it was written (D-115).
                        elif MINIMUM_COMPONENTS.get(t, set()) - set(recorded_parts):
                            status = "STALE"
                    elif recorded_ident:
                        if ident and recorded_ident not in ident:
                            status = "STALE"
                    elif created and evaluated and written_after(created, evaluated):
                        status = "STALE"
                elif t == "statistics" and sid in claims_now and claims_state.get(sid) != "stated":
                    # A claim the project no longer states is owed no audit, so its result
                    # is kept as it was evaluated rather than marked stale. Superseding a
                    # claim changes its block (status, superseded_by), which otherwise made
                    # every loop pass read these rows as work nobody would ever do: the
                    # auditors list only stated claims, and a superseded claim's old
                    # verification script no longer runs against the rewritten artifact.
                    superseded_claims.append(sid)
                elif t == "statistics" and sid in claims_now:
                    # A claim subject: stale when the claim's block was reworded or
                    # any evidence artifact it recorded has a different output now.
                    if sha and sha != claims_now[sid]:
                        status = "STALE"
                    for e in s.get("evidence") or []:
                        recorded = list(e.get("sha256s") or []) + ([e["sha256"]] if e.get("sha256") else [])
                        if e.get("id") in current and any(h not in current[e["id"]][0] for h in recorded):
                            status = "STALE"
                out[t][sid] = status
    return out


def claim_rows(claims, results):
    rows = {}
    for c in claims:
        cid = c.get("claim_id")
        ev = [e.get("id") for e in (c.get("evidence") or [])]
        row = {"claim_id": cid, "importance": c.get("importance"), "kind": c.get("kind"),
               "status": c.get("status"), "evidence": ev, "audits": {}}
        # A claim the project no longer states is owed no audit at all, so its
        # statistics cell says so rather than showing the "-" that means a
        # subject nobody has audited yet: three superseded claims sent every
        # statistics session to the same rows (statistics, 2026-10-15).
        unstated = (c.get("status") or "stated") != "stated"
        for t in TYPES:
            if t == "statistics":
                row["audits"][t] = results[t].get(cid) or ("n/a" if unstated
                                                           else None)
            else:
                row["audits"][t] = worst([results[t].get(e) for e in ev])
        rows[cid] = row
    # Interpretive claims inherit the worst row of what they depend on. Only
    # interpretive ones: the contract says so, and a descriptive claim that
    # merely cites another was taking that claim's FAIL into its own column, so
    # a reader could not tell a claim whose numbers are wrong from one that
    # cites a claim whose numbers are wrong (statistics, 2026-10-15).
    for c in claims:
        deps = c.get("depends_on") or []
        if deps and (c.get("kind") or "").lower() == "interpretive":
            row = rows[c["claim_id"]]
            for t in TYPES:
                own = row["audits"][t]
                rolled = worst([own] + [rows[d]["audits"][t] for d in deps
                                        if d in rows])
                if rolled != own:
                    # the claim's own status is kept beside the rolled-up one,
                    # so the roll-up adds a fact and erases none
                    row.setdefault("own", {})[t] = own
                row["audits"][t] = rolled
    for row in rows.values():
        # A superseded claim that was audited while it was stated keeps that
        # result, as it was evaluated (test_audit_view_superseded). Only one
        # with no result at all reads "n/a": it is owed no audit, so "-" and
        # "not audited" would both send an auditor to it.
        unaudited = all(v in (None, "n/a") for v in row["audits"].values())
        if (row.get("status") or "stated") != "stated" and unaudited:
            row["overall"] = "n/a"
        else:
            row["overall"] = worst(row["audits"].values()) or "not audited"
        nr = sum(unmeasurable.get(e, (0, 0))[0] for e in row["evidence"])
        total = sum(unmeasurable.get(e, (0, 0))[1] for e in row["evidence"])
        row["unchecked"] = nr
        row["checks"] = total
    return list(rows.values())


def subject_rows(ws, results):
    ids = sorted({d.name.split("_")[0] for sub in ("artifacts", "figures")
                  for d in (ws / sub).glob("*") if d.is_dir()},
                 key=lambda s: (s[0], int("".join(ch for ch in s[1:] if ch.isdigit()) or 0), s))
    rows = []
    for s in ids:
        nr, total = unmeasurable.get(s, (0, 0))
        rows.append({"subject": s, "audits": {t: results[t].get(s) for t in TYPES},
                     "unchecked": nr, "checks": total})
    return rows


def fmt(s):
    return s if s else "-"


def unchk(row):
    """How many of the checks made on this row could not be run, as n/total. A NOT_RUN
    check is recorded and ranks above nothing, so a subject whose relevant check could
    not be performed otherwise reads exactly like one that was checked throughout."""
    nr, total = row.get("unchecked", 0), row.get("checks", 0)
    return f"{nr}/{total}" if total else "-"


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("project", type=Path)
    ap.add_argument("--yaml", action="store_true")
    ap.add_argument("--claims-only", action="store_true")
    args = ap.parse_args()
    # The workspace comes from the resolver, so a project root works in either shape:
    # in a project with one folder per agent the analysis agent's workspace is its
    # output/ folder, which no rule of thumb about `workspace/` finds (the Rationale
    # Audit's item of 2026-10-27, after this read 0 subjects where 66 results sat).
    ws = paths.workspace(args.project)
    results = load_results(ws)
    claims_file = ws / "claims" / "claims.yaml"
    claims = (yaml.safe_load(claims_file.read_text()) or {}).get("claims", []) if claims_file.exists() else []
    crows = claim_rows(claims, results)
    srows = subject_rows(ws, results)
    if args.yaml:
        # The YAML carries what the text summary names, so a reader of the view does not
        # have to parse prose or repeat the contract's own rules: which findings the
        # project has accepted, which the auditor's own rules close, and which claims it
        # no longer states. A tool that counts open work reads these rather than deciding
        # for itself what a finding is (D-127, and the loop's impasse of 2026-10-14).
        print(yaml.safe_dump({"claims": crows, "subjects": srows,
                              "accepted_checks": sorted(set(disposed_checks)),
                              "closed_checks": sorted(set(closed_checks)),
                              "superseded_claims": sorted(set(superseded_claims)),
                              # The files this view could not read, so a tool that counts
                              # open work knows the rows rest on less than the project holds.
                              "unreadable": dict(sorted(unreadable.items()))},
                             sort_keys=False))
        return 2 if unreadable else 0
    head = (f"{'claim':<6} {'imp':<11} {'kind':<12} " + " ".join(f"{t[:9]:<9}" for t in TYPES)
            + " overall      unchk evidence")
    print(head)
    for r in crows:
        print(f"{r['claim_id']:<6} {r['importance']:<11} {r['kind']:<12} "
              + " ".join(f"{fmt(r['audits'][t]):<9}" for t in TYPES)
              + f" {r['overall']:<12} {unchk(r):<5} {', '.join(r['evidence'])}")
    if not claims:
        print("(no claims.yaml)")
    if not args.claims_only:
        print()
        print(f"{'subject':<8} " + " ".join(f"{t[:9]:<9}" for t in TYPES) + " unchk")
        for r in srows:
            print(f"{r['subject']:<8} " + " ".join(f"{fmt(r['audits'][t]):<9}" for t in TYPES)
                  + f" {unchk(r)}")
    n = sum(1 for r in crows if r["overall"] != "not audited")
    nr = sum(v[0] for v in unmeasurable.values())
    total = sum(v[1] for v in unmeasurable.values())
    print(f"\n{len(crows)} claim(s), {n} with at least one audit; {len(srows)} subject(s); "
          f"results found: " + ", ".join(f"{t} {len(results[t])}" for t in TYPES if results[t]))
    if superseded_claims:
        print(f"superseded: {len(sorted(set(superseded_claims)))} claim(s) the project no longer "
              f"states, shown as evaluated and owed no audit: {', '.join(sorted(set(superseded_claims)))}")
    if total:
        print(f"unchk: checks that could not be run, {nr} of {total} "
              f"({100 * nr / total:.0f}%) across all subjects")
    if closed_checks:
        print(f"closed: {len(closed_checks)} finding(s) the auditor's own rules close, "
              f"not the analysis's to answer: " + ", ".join(sorted(set(closed_checks))))
    if disposed_checks:
        print(f"accepted: {len(set(disposed_checks))} finding(s) the project has decided to "
              f"accept (dispositions.yaml): " + ", ".join(sorted(set(disposed_checks))))
    if unreadable:
        # Last, and with a non-zero status, because every row above was built without
        # these files: a subject whose result will not parse reads in the grid exactly
        # like one no auditor has reached.
        print(f"\nunreadable: {len(unreadable)} file(s) this view could not read, so nothing "
              f"they record is in the rows above:")
        for path, why in sorted(unreadable.items()):
            print(f"  {path}: {why}")
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
