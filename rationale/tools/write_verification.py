#!/usr/bin/env python3
"""Write and run one self-contained verification script per subject from a spec module.

    python3 tools/write_verification.py <project> <spec.py> [ID ...]

The spec module defines `SPEC`, a dict keyed by subject id, each entry a dict with:

    title        one line naming the subject
    groups       [(label, table relative to the subject dir, column, row key, expected), ...]
                 recounted by the script: a row key selects the row whose first column equals
                 it; key None sums the column; column None and key None sum every numeric cell
    checks       {entry: {status, method, claim, checked_by, observed[, cause]}}, one per
                 entry of the library's CATALOG, the pinned contract's rationale catalog
    fit_constraint  optional {parameter, forbidden, assumption_contains}: the design's
                 constraint on the method, read mechanically against the manifest (D-66).
                 When operation.parameters[parameter] is one of forbidden and one of the
                 artifact's own stated assumptions contains assumption_contains, the fit
                 check is forced to FAIL (cause defect) whatever its own claim says
    undeclared_findings  optional [{sentence, section}, ...]: finding sentences you judged,
                 reading the README, to state a result about the biology and not the
                 artifact's own construction (D-70). Each is checked against claims.yaml
                 mechanically; one that no claim citing the subject declares forces the
                 claims check to WARN (cause declaration), quoting it in observed
    claims_named  {claim_id: {quote, takes, within_purpose, reading}} for every claim that
                 names the subject in its text without listing it in its evidence; {} when
                 you found none. These claims are part of the subject's identity (D-115),
                 so the script records your reading of each and stops if the set of them
                 or a quoted passage changes. It is always emitted, so a regenerated
                 script cannot silently drop the check
    legend       {entry: {text, findings: [{sentence, declared_by, reading}, ...]}} for a
                 figure whose manifest has a `legend` block: one key per legend entry
                 ("preamble" and each panel ID), `text` the entry as it was read, and an
                 empty findings list for an entry that states no finding. Passed to
                 judge_legend(), which stops the script when the legend's entries change,
                 when an entry no longer holds the text recorded here, or when a quoted
                 sentence is not in its entry. A figure with a legend block and no `legend`
                 key stops the script, so a regenerated script cannot drop the reading
    quotes_not_in_text  [passage, ...]: single-quoted passages in the checks' `observed`
                 that are deliberately not in the project's current text (an earlier
                 wording, a paper, a run report). Every other single-quoted passage is
                 asserted against the current README, manifest, claims and docs before
                 anything is written, so a reworded subject stops the script
    limitations  [text, ...] added to the result

Each script lands at `<results>/<ID>/verification/audit_rationale.py` (`results_dir()`),
embeds its spec entry as literals, imports the helpers from the subtree's lib/ (never from
this repository), writes declarations.tsv, citations.tsv and groups.tsv beside itself, and
writes the subject's audit.yaml. The spec is checked first (one check per catalog
entry, each with its statements, and a cause when not PASS); a faulty spec writes no script.
An override below only ever raises a check's declared status, never lowers it. A recount
that misses its expected value turns the `groups` check into WARN (cause declaration) with the mismatch in `observed`; a declared `fit_constraint`
that the manifest violates turns the `fit` check into FAIL (cause defect) the same way, and a
declared `undeclared_finding` that claims.yaml does not cover turns the `claims` check into WARN
(cause declaration). The script is then run here so the result is written in the same step;
rerunning it later from the project alone gives the same result (audit_contract.md, "Audit
subtree layout").

A generated script refuses any command-line argument before it reads anything, because
running it writes a result; the lib's import refuses them too, for hand-written scripts.
"""
import importlib.util
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lib"))
from rationale_result import ENTRIES, results_dir  # noqa: E402

TEMPLATE = '''#!/usr/bin/env python3
"""Rationale audit of {SID}: {TITLE}

Reruns from the project alone: the helpers are imported from the audit subtree's
lib/ (<results>/lib, installed by tools/install_lib.py), never
from the auditor's own mount. It writes the evidence tables under verification/
(declarations.tsv, citations.tsv, groups.tsv) and the result audit.yaml.

The checks are the catalog's entries (audit_contract.md, "Catalogs", R), as the
library's CATALOG lists them. Each is three statements:
what must be true if the choice was justified, how it was checked, what was found.
"""
import sys
from pathlib import Path

if sys.argv[1:]:   # the script writes its subject's result when run; it takes no arguments
    sys.exit(f"{sys.argv[0]}: takes no arguments and writes a result when run; refused {sys.argv[1:]}")

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "lib"))

from rationale_result import Result, project_root_from, subject_dir_for, workspace_dir  # noqa: E402
from rationale_evidence import (assert_quotes, fit_violates_assumption,  # noqa: E402
                                 judge_claims_naming, judge_legend, load_doi_table, read_tsv,
                                 undeclared_findings, write_declarations, write_tsv)

SID = {SID_R}
ROOT = project_root_from(__file__)
SUBJECT = subject_dir_for(ROOT, SID)
OUT = HERE

# (label, table relative to the subject directory, column, row key or None, expected)
# A row key selects the row whose first column equals it; None sums the column.
GROUPS = {GROUPS_R}

CHECKS = {CHECKS_R}

# {parameter, forbidden, assumption_contains} or None: the design's constraint on the
# method (D-66), checked mechanically against the manifest regardless of the fit check's
# own declared status.
FIT_CONSTRAINT = {FIT_CONSTRAINT_R}

# [{sentence, section}, ...]: finding sentences judged, reading the README, to state a
# result about the biology (D-70), checked mechanically against claims.yaml regardless
# of the claims check's own declared status.
UNDECLARED_FINDINGS = {UNDECLARED_FINDINGS_R}

# {claim_id: {quote, takes, within_purpose, reading}}: the claims that name this subject in
# their text without citing it, part of the subject's identity (D-115), with the reading of
# each. judge_claims_naming() stops the script when the claims found are not these.
CLAIMS_NAMED = {CLAIMS_NAMED_R}

# {entry: {text, findings: [{sentence, declared_by, reading}, ...]}} or None: the reading of each
# entry of the figure's legend block (D-207), with the text that was read. judge_legend() stops the
# script when an entry is added, removed, or no longer holds the text recorded here.
LEGEND = {LEGEND_R}

# Single-quoted passages of the observations deliberately not in the project's current text
# (an earlier wording, a paper). Every other one is asserted before anything is written.
QUOTES_NOT_IN_TEXT = {QUOTES_NOT_IN_TEXT_R}

LIMITATIONS = {LIMITATIONS_R}


SEVERITY = {"PASS": 0, "NOT_RUN": 1, "WARN": 2, "FAIL": 3}


def worse(status, cause, new_status, new_cause):
    """The more severe of a declared (status, cause) and a mechanical override: an
    override raises a check's status and never lowers it."""
    return (new_status, new_cause) if SEVERITY[new_status] > SEVERITY[status] else (status, cause)


def numeric(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def count(table, column, key):
    rows = read_tsv(SUBJECT / table)
    if not rows:
        raise ValueError(f"{table}: no rows to count")
    first = list(rows[0].keys())[0]
    if key is None and column is None:   # every numeric cell after the first column
        return sum(x for r in rows for k, v in r.items() if k != first and (x := numeric(v)) is not None)
    if key is None:
        return sum(float(r[column]) for r in rows)
    hit = [r for r in rows if r[first] == key]
    if len(hit) != 1:
        raise ValueError(f"{table}: {len(hit)} rows with {first} == {key!r}")
    return float(hit[0][column])


def main():
    assert_quotes(ROOT, [c["observed"] for c in CHECKS.values()], QUOTES_NOT_IN_TEXT)
    write_declarations(SUBJECT, OUT, load_doi_table(HERE.parents[1] / "lib" / "crossref.tsv"))
    rows, mismatches = [], []
    for label, table, column, key, expected in GROUPS:
        got = count(table, column, key)
        ok = abs(got - float(expected)) < 1e-9
        rows.append((label, table, column, key or "sum", got, expected, ok))
        if not ok:
            mismatches.append(f"{label}: {got} (expected {expected})")
    write_tsv(OUT / "groups.tsv", ["label", "table", "column", "row", "computed", "expected", "match"], rows)

    res = Result(SID, ROOT)
    if GROUPS:   # the recount read the subject's own tables: their edit stales the result
        res.reads("content")
    evidence = ["verification/declarations.tsv", "verification/citations.tsv", "verification/groups.tsv"]
    steps = ["python3 verification/audit_rationale.py"]
    for entry, c in CHECKS.items():
        status, cause, observed = c["status"], c.get("cause"), c["observed"]
        if entry == "groups" and mismatches:
            status, cause = worse(status, cause, "WARN", "declaration")
            observed += " Recount did not match: " + "; ".join(mismatches) + "."
        elif entry == "groups" and GROUPS:
            observed += f" Recounted from the tables: {len(GROUPS)} of {len(GROUPS)} counts match (verification/groups.tsv)."
        elif entry == "fit" and FIT_CONSTRAINT:
            violated, detail = fit_violates_assumption(SUBJECT, **FIT_CONSTRAINT)
            if violated:
                status, cause = worse(status, cause, "FAIL", "defect")
                observed += " " + detail
        elif entry == "claims" and UNDECLARED_FINDINGS:
            found = undeclared_findings(SUBJECT, SID, workspace_dir(ROOT) / "claims" / "claims.yaml",
                                         UNDECLARED_FINDINGS)
            if found:
                status, cause = worse(status, cause, "WARN", "declaration")
                observed += " Undeclared in claims.yaml: " + "; ".join(f'"{f["sentence"]}"' for f in found) + "."
        res.check(entry, status, c["method"], claim=c["claim"], checked_by=c["checked_by"],
                  observed=observed, evidence=evidence, reproduction_steps=steps, cause=cause)
    judge_claims_naming(res, CLAIMS_NAMED)
    if LEGEND is not None or res.manifest.get("legend"):
        if LEGEND is None:
            raise ValueError(f"{SID}: the manifest has a legend block and the spec judged none; give the spec a "
                             "`legend` key with one entry per legend entry")
        judge_legend(res, LEGEND)
    for text in LIMITATIONS:
        res.limitation(text)
    out = res.write()
    print(f"{SID}: {res.doc['status']} -> {out}")


if __name__ == "__main__":
    main()
'''


def load_spec(path):
    spec = importlib.util.spec_from_file_location("rationale_spec", path)
    mod = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(Path(path).resolve().parent))
    spec.loader.exec_module(mod)
    return mod.SPEC


CHECK_KEYS = {"status", "method", "claim", "checked_by", "observed"}


def spec_problems(sid, entry):
    """What makes a spec entry unusable, checked before any script is written: one check
    per catalog entry and no others, each with its three statements, a status and
    method, and a cause when it is not PASS."""
    out = []
    checks = entry.get("checks") or {}
    missing, extra = [e for e in ENTRIES if e not in checks], [e for e in checks if e not in ENTRIES]
    if missing:
        out.append(f"{sid}: no check for {', '.join(missing)}; one check per catalog entry")
    if extra:
        out.append(f"{sid}: {', '.join(extra)} not in the catalog ({', '.join(ENTRIES)})")
    for e, c in checks.items():
        lacking = sorted(CHECK_KEYS - set(c))
        if lacking:
            out.append(f"{sid}: {e} lacks {', '.join(lacking)}")
        if c.get("status") not in ("PASS", "WARN", "FAIL", "NOT_RUN"):
            out.append(f"{sid}: {e} status {c.get('status')!r}")
        elif c["status"] != "PASS" and not c.get("cause"):
            out.append(f"{sid}: {e} is {c['status']} without a cause")
    if not entry.get("title"):
        out.append(f"{sid}: no title")
    return out


def render(sid, entry):
    return (TEMPLATE.replace("{SID}", sid).replace("{TITLE}", entry["title"])
            .replace("{SID_R}", repr(sid)).replace("{GROUPS_R}", repr(entry.get("groups", [])))
            .replace("{CHECKS_R}", repr(entry["checks"]))
            .replace("{FIT_CONSTRAINT_R}", repr(entry.get("fit_constraint")))
            .replace("{UNDECLARED_FINDINGS_R}", repr(entry.get("undeclared_findings", [])))
            .replace("{CLAIMS_NAMED_R}", repr(entry.get("claims_named", {})))
            .replace("{LEGEND_R}", repr(entry.get("legend")))
            .replace("{QUOTES_NOT_IN_TEXT_R}", repr(entry.get("quotes_not_in_text", [])))
            .replace("{LIMITATIONS_R}", repr(entry.get("limitations", []))))


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    project, spec_path, ids = Path(sys.argv[1]), sys.argv[2], sys.argv[3:]
    spec = load_spec(spec_path)
    subtree = results_dir(project)
    unknown = [sid for sid in ids if sid not in spec]
    problems = [f"{sid}: not in the spec" for sid in unknown]
    problems += [p for sid in (ids or list(spec)) if sid in spec for p in spec_problems(sid, spec[sid])]
    if problems:
        sys.exit("spec refused, no script written:\n  " + "\n  ".join(problems))
    failed = 0
    for sid in ids or list(spec):
        d = subtree / sid / "verification"
        d.mkdir(parents=True, exist_ok=True)
        script = d / "audit_rationale.py"
        script.write_text(render(sid, spec[sid]))
        r = subprocess.run([sys.executable, str(script)], capture_output=True, text=True)
        if r.returncode != 0:
            failed += 1
            print(f"{sid}: FAILED\n{r.stderr.strip()[-1500:]}")
        else:
            print(r.stdout.strip())
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
