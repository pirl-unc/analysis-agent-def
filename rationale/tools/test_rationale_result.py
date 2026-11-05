#!/usr/bin/env python3
"""Self-test of lib/rationale_result.py and tools/list_subjects.py on a synthetic project.

Builds a project in a temporary directory with one artifact and one figure, a lock,
and a claims file; writes a result, rewrites it in the same audit (no archive),
writes it again under another audit id (archived), checks needs_audit() reacts to a
README edit, and runs list_subjects.py. Ends with `N expectation(s) failed`.

The D-70 block reruns against `tools/fixtures/M04_152247/` (A17b's real README and the
claims citing it, from the held-out run Brudno_InVivoCART_2026_2026-09-21_152247): red
against lib/ and tools/ at 08c55a4 (checked out into a temporary worktree), where the
claims check has no way to catch an undeclared finding and the WARN assertion fails
(claims PASSES instead); green against this file's lib/rationale_evidence.py and
tools/write_verification.py, where undeclared_findings() and the spec's
undeclared_findings key catch it.
"""
import inspect
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "lib"))
import rationale_result as rr  # noqa: E402

failed = 0


def expect(cond, what):
    global failed
    print(("ok   " if cond else "FAIL ") + what)
    failed += 0 if cond else 1


def visible_contract():
    """A contract version folder holding `tools/subject_identity.py`, so the identity
    components are exercised here and not only inside the container. `/contract` is the
    bind an agent runs with; on the host the newest released version folder stands in.
    Returns `/contract` when none is readable, and the lock then names a path that does
    not exist, which is what an agent with a stale bind sees."""
    bind = Path("/contract")
    if (bind / "tools/subject_identity.py").exists():
        return bind
    versions = Path("/managed/agent_resources/contracts/versions")
    folders = sorted((d for d in versions.glob("v*") if (d / "tools/subject_identity.py").exists()),
                     key=lambda d: rr.version_tuple(d.name))
    return folders[-1] if folders else bind


def build(root):
    ws = root / "workspace"
    (root / "contract.lock.yaml").write_text(yaml.safe_dump({
        "contract": {"version": "v0.1.25", "commit": "0" * 40, "path": str(visible_contract())},
        "skills": {"selected": ["writing-style"]},
        "image": {"name": "agent_r", "version": "v0.1.1", "sha256": "2" * 64, "path": "/x/agent_r.sif"}}))
    a = ws / "artifacts" / "A01_thing"; a.mkdir(parents=True)
    (a / "data.rds").write_bytes(b"data")
    (a / "manifest.yaml").write_text(yaml.safe_dump({
        "artifact_id": "A01", "name": "thing",
        "operation": {"description": "d", "method_status": "standard", "rationale": "because",
                      "citations": [{"citation": "X et al. 2020", "doi": "10.1/x"}, {"citation": "Y 2021"}],
                      "steps": [{"kind": "filter", "description": "f"}]},
        "output": {"path": "data.rds", "sha256": rr.sha256_of(a / "data.rds")}}))
    (a / "README.md").write_text("# A01\n\n## Why it was done\n\nbecause\n\n## Method status\n\nstandard\n")
    f = ws / "figures" / "F01_plot"; f.mkdir(parents=True)
    (f / "figure.png").write_bytes(b"png")
    (f / "manifest.yaml").write_text(yaml.safe_dump({
        "figure_id": "F01", "name": "plot", "filters": [], "transforms": [],
        "outputs": [{"path": "figure.png", "sha256": rr.sha256_of(f / "figure.png")}]}))
    (f / "README.md").write_text("# F01\n\n## Scientific question\n\nq\n\n## Limitations\n\nnone\n")
    (ws / "claims").mkdir()
    (ws / "claims" / "claims.yaml").write_text(yaml.safe_dump({
        "contract_version": "0.1.25", "project": "t", "updated_at": "now",
        "claims": [{"claim_id": "C001", "status": "stated", "importance": "main", "kind": "descriptive",
                    "statement": "a statement with more than twenty characters",
                    "evidence": [{"id": "A01", "role": "data"}, {"id": "F01", "role": "display"}]}]}))
    lib = ws / "audit" / "rationale" / "lib"; lib.mkdir(parents=True)
    (lib / "VERSION").write_text("abc1234 clean\n")
    return ws


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    ws = build(root)

    expect(rr.needs_audit(root, "A01"), "a subject with no result needs an audit")
    res = rr.Result("A01", root)
    expect(res.doc["evaluator"]["commit"] == "abc1234", "the commit comes from the installed lib VERSION")
    expect(res.doc["evaluator"]["skills_commit"] == rr.skills_commit(), "the skills commit is /skills' HEAD")
    expect("skills_version" not in res.doc["evaluator"], "no skills version is recorded: the collection is not versioned")
    expect(rr.skills_commit(root / "no_such_dir") == "", "skills_commit() is empty where Git cannot read a checkout")
    expect(rr.skills_commit(root) == "", "skills_commit() is empty for a directory that is not a repository")
    expect(res.doc["subjects"][0]["sha256"] == rr.sha256_of(ws / "artifacts/A01_thing/data.rds"), "subject sha256 is the output's")
    res.check("citations", "WARN", "inspection", claim="every citation resolves", checked_by="looking for doi/pmid/url",
              observed="1 of 2 has one: 'Y 2021' has no DOI, PMID or URL", cause="declaration",
              **({"quotes": ["citation: Y 2021"]} if "quotes" in inspect.signature(rr.Result.check).parameters else {}))
    res.check("reason", "PASS", "inspection", claim="a reason is stated.", checked_by="reading.", observed="'because'")
    try:
        res.check("reason", "PASS", "inspection", claim="again", checked_by="x", observed="y"); dup = False
    except ValueError:
        dup = True
    expect(dup, "a second check for one catalog entry is refused")
    try:
        res.check("numbers", "PASS", "inspection", claim="x", checked_by="x", observed="y"); unknown = False
    except ValueError:
        unknown = True
    expect(unknown, "an entry outside the catalog is refused")
    out = res.write()
    doc = yaml.safe_load(out.read_text())
    expect(doc["status"] == "WARN", "overall status is the worst check")
    expect([c["check_id"] for c in doc["checks"]] == ["R-A01-reason", "R-A01-citations"] and doc["checks"][1]["catalog_entry"] == "citations",
           "check ids are R-<ID>-<entry>, in catalog order however they were written")
    expect(rr.parse_check_id("R-A01-citations", "A01") == ("citations", "catalog")
           and rr.parse_check_id("R-A01-004", "A01") == ("citations", "positional")
           and rr.parse_check_id("R-A01-007", "A01") == (None, None)
           and rr.parse_check_id("R-A01-numbers", "A01") == (None, None)
           and rr.parse_check_id("R-A02-reason", "A01") == (None, None),
           "parse_check_id() reads the catalog and positional forms and refuses the rest")
    expect(doc["checks"][1]["cause"] == "declaration", "cause is recorded")
    expect(doc["checks"][0]["description"].startswith("If the choice was justified, a reason is stated. Checked by reading."),
           "description is assembled from claim, checked_by, observed, with one full stop where a statement ends in its own")
    expect(not rr.needs_audit(root, "A01"), "a fresh result means no audit is needed")

    res2 = rr.Result("A01", root)
    res2.check("reason", "PASS", "inspection", claim="c", checked_by="d", observed="e")
    res2.write()
    expect(not (ws / "audit/rationale/A01/superseded").exists(), "a rewrite in the same audit is not archived")

    doc = yaml.safe_load(out.read_text()); doc["audit_id"] = "R-A01-19990101"; out.write_text(yaml.safe_dump(doc))
    rr.Result("A01", root).write()
    expect(len(list((ws / "audit/rationale/A01/superseded").glob("*.yaml"))) == 1, "an earlier audit is archived")

    # A same-day result from before this session's start is an earlier audit: new id, archived.
    doc = yaml.safe_load(out.read_text())
    (ws / "audit/rationale/lib/SESSION").write_text("2999-01-01T00:00:00+0000\n")
    res3 = rr.Result("A01", root)
    expect(res3.doc["audit_id"] == doc["audit_id"] + "-2", f"a same-day earlier audit gives a run suffix ({res3.doc['audit_id']})")
    res3.check("reason", "PASS", "inspection", claim="c", checked_by="d", observed="e"); res3.write()
    expect(len(list((ws / "audit/rationale/A01/superseded").glob("*.yaml"))) == 2, "the same-day earlier audit is archived")
    (ws / "audit/rationale/lib/SESSION").write_text("1999-01-01T00:00:00+0000\n")
    expect(rr.Result("A01", root).doc["audit_id"] == doc["audit_id"] + "-2", "a result written in this session keeps its id")
    (ws / "audit/rationale/lib/SESSION").unlink()
    expect(rr.Result("A01", root).doc["audit_id"] == doc["audit_id"] + "-2", "without SESSION, unchanged checksums mean the same audit")
    (ws / "artifacts/A01_thing/manifest.yaml").write_text((ws / "artifacts/A01_thing/manifest.yaml").read_text() + "# edited\n")
    expect(rr.Result("A01", root).doc["audit_id"] == doc["audit_id"] + "-3", "without SESSION, a changed manifest means an earlier audit")
    (ws / "artifacts/A01_thing/manifest.yaml").write_text((ws / "artifacts/A01_thing/manifest.yaml").read_text().replace("# edited\n", ""))
    rr.Result("A01", root).write()   # back to an empty current result for the listing checks below

    # No contract to read, neither the bind nor the lock (here a directory in the lock's
    # place, standing in for a stale single-file bind): the result falls back to the
    # CONTRACT snapshot install_lib.py wrote, with a limitation. The bind is pointed at a
    # folder holding no release, so the case reads the same in an auditor's container,
    # where /contract is a real one, as it does on the host.
    os.environ["RATIONALE_CONTRACT_BIND"] = str(root / "no_contract_bind")
    r = subprocess.run([sys.executable, str(HERE / "tools/install_lib.py"), str(root), "--same-session"],
                       capture_output=True, text=True)
    expect(r.returncode == 0 and "CONTRACT snapshot taken" in r.stdout, f"install_lib.py snapshots the lock ({r.stdout.strip()[-80:]}{r.stderr.strip()[-200:]})")
    expect((ws / "audit/rationale/lib/SESSION").exists(), "--same-session still writes SESSION when none exists")
    (ws / "audit/rationale/lib/SESSION").write_text("1999-01-01T00:00:00+0000\n")
    r = subprocess.run([sys.executable, str(HERE / "tools/install_lib.py"), str(root), "--same-session"],
                       capture_output=True, text=True)
    expect((ws / "audit/rationale/lib/SESSION").read_text().startswith("1999-01-01"), "--same-session keeps an existing SESSION")
    lock_text = (root / "contract.lock.yaml").read_text()
    (root / "contract.lock.yaml").unlink(); (root / "contract.lock.yaml").mkdir()
    expect(rr.lock_listed(root), "lock_listed() sees the lock by name when stat cannot read it")
    expect(rr.project_root_from(ws / "audit/rationale/A01/verification/x.py") == root, "project_root_from() still finds the root")
    res4 = rr.Result("A01", root)
    expect(res4.doc["contract"] == {"version": "v0.1.25", "commit": "0" * 40}, "the contract identity comes from the snapshot")
    expect(len(res4.doc["limitations"]) == 1 and "snapshot" in res4.doc["limitations"][0], "the fallback is recorded as a limitation")
    r = subprocess.run([sys.executable, str(HERE / "tools/install_lib.py"), str(root), "--same-session"],
                       capture_output=True, text=True)
    expect(r.returncode == 0 and "snapshot is kept" in r.stdout, "install_lib.py keeps the snapshot when the lock is unreadable")
    (root / "contract.lock.yaml").rmdir(); (root / "contract.lock.yaml").write_text(lock_text)
    (ws / "audit/rationale/lib/CONTRACT").unlink()
    expect(rr.Result("A01", root).doc["limitations"] == [], "a readable lock adds no limitation")
    (ws / "audit/rationale/lib/VERSION").write_text("abc1234 clean\n")

    def listed():
        r = subprocess.run([sys.executable, str(HERE / "tools/list_subjects.py"), str(root), "--yaml"],
                           capture_output=True, text=True)
        expect(r.returncode == 0, f"list_subjects.py runs ({r.stderr.strip()[-200:]})")
        return {x["id"]: x for x in (yaml.safe_load(r.stdout) if r.returncode == 0 else [])}

    rows = listed()
    a01 = rows.get("A01", {})
    expect(a01.get("citations") == 2 and a01.get("citations_resolvable") == 1, "citations counted, resolvable ones apart")
    expect(a01.get("readme_sections_missing") == ["Assumptions and limitations"], "missing README sections are named")
    expect(a01.get("claims_citing") == ["C001"], "claims citing the subject are listed")
    expect(a01.get("main_claim") is True, "a subject a main claim cites is marked")
    expect(a01.get("stale") is False and a01.get("current_result") == "NOT_RUN", "the current (empty) result is shown and not stale")

    (ws / "artifacts/A01_thing/README.md").write_text("# A01\n\nchanged\n")
    expect(rr.needs_audit(root, "A01"), "a README edit calls for a new audit")
    rows = listed()
    expect(rows.get("A01", {}).get("stale") is True, "the edited README marks the result stale in the table")
    f01 = rows.get("F01", {})
    expect(f01.get("readme_sections_missing") == [], "figure sections checked by the figure list")

    schema = Path("/contract/schemas/audit-result.schema.yaml")
    if not schema.exists():
        schema = Path("/managed/agent_resources/contracts/repo/schemas/audit-result.schema.yaml")
    if schema.exists():
        r = subprocess.run([sys.executable, str(HERE / "tools/validate_result.py"),
                            str(ws / "audit/rationale"), "--schema", str(schema)], capture_output=True, text=True)
        expect(r.returncode == 0, f"validate_result.py accepts the written result ({r.stdout.strip().splitlines()[-1] if r.stdout.strip() else r.stderr[-200:]})")

        def validated(edit, what):
            """Run the validator on a copy of A01's result after `edit(doc)`; return (returncode, stdout)."""
            sub = root / "vtest"; (sub / "A01").mkdir(parents=True, exist_ok=True)
            d = yaml.safe_load((ws / "audit/rationale/A01/audit.yaml").read_text())
            d["checks"] = [{"check_id": "R-A01-reason", "catalog_entry": "reason", "status": "PASS", "method": "inspection",
                            "description": "d", "expected": "e", "observed": "o", "evidence": [], "reproduction_steps": []}]
            edit(d)
            (sub / "A01/audit.yaml").write_text(yaml.safe_dump(d, sort_keys=False))
            r = subprocess.run([sys.executable, str(HERE / "tools/validate_result.py"), str(sub), "--schema", str(schema)],
                               capture_output=True, text=True)
            return r.returncode, r.stdout

        def set_id(cid):
            return lambda d: d["checks"][0].__setitem__("check_id", cid)

        rc, out = validated(set_id("R-A01-numbers"), "foreign entry")
        expect(rc == 1 and "not R-A01-<entry>" in out, "the validator rejects an id whose entry is not in the catalog")
        rc, out = validated(set_id("R-A01-004"), "positional under v0.1.25")
        expect(rc == 0, "the validator keeps the positional form on a result written before v0.1.40")

        def positional_under_040(d):
            d["contract"]["version"] = "v0.1.40"; d["checks"][0]["check_id"] = "R-A01-004"
        rc, out = validated(positional_under_040, "positional under v0.1.40")
        expect(rc == 1 and "positional id" in out, "the validator rejects the positional form on a result under v0.1.40")

        def duplicate(d):
            d["checks"].append(dict(d["checks"][0]))
        rc, out = validated(duplicate, "duplicate entry")
        expect(rc == 1 and "second check for entry 'reason'" in out, "the validator rejects two checks for one entry")

        def other_subject(d):
            d["checks"][0]["check_id"] = "R-A02-reason"
        rc, out = validated(other_subject, "another subject's id")
        expect(rc == 1, "the validator rejects an id that names another subject")
    else:
        print("skip validate_result.py: no contract schema visible")

    # D-66: a doublet caller pooled across conditions (samples = None) contradicts A07's own
    # assumption that doublets form only within a condition; the fit check must FAIL even when
    # its own claim, written as if the design's step were all that mattered, says PASS.
    import rationale_evidence as re_  # noqa: E402
    a07 = ws / "artifacts" / "A07_singlets"; a07.mkdir(parents=True)
    (a07 / "data.rds").write_bytes(b"data")
    (a07 / "manifest.yaml").write_text(yaml.safe_dump({
        "artifact_id": "A07", "name": "singlets",
        "operation": {"description": "d", "method_status": "standard",
                      "rationale": "Parse doublets are barcode collisions within a round-1 well, "
                                   "and wells nest in condition, so the caller runs per condition.",
                      "citations": [{"citation": "Germain et al. 2021", "doi": "10.12688/f1000research.73600.2"}],
                      "parameters": {"samples": None},
                      "steps": [{"kind": "model", "description": "m"}]},
        "assumptions": ["Doublets form only between cells sharing a round-1 well, hence within a condition."],
        "output": {"path": "data.rds", "sha256": rr.sha256_of(a07 / "data.rds")}}))
    (a07 / "README.md").write_text(
        "# A07\n\n## Why it was done\n\nblind caller\n\n## Method status\n\nstandard\n\n"
        "## Assumptions and limitations\n\nDoublets form only between cells sharing a round-1 "
        "well, hence within a condition.\n")

    expect(re_.fit_violates_assumption(a07, "samples", [None], "within a condition")[0],
           "fit_violates_assumption() catches samples=None against A07's own within-a-condition assumption")
    expect(not re_.fit_violates_assumption(a07, "samples", ["condition"], "within a condition")[0],
           "fit_violates_assumption() finds no violation when the forbidden value does not match")

    every_entry = {e: {"status": "PASS", "method": "inspection", "claim": e, "checked_by": "reading", "observed": "ok"}
           for e in rr.ENTRIES}
    spec_path = root / "d66_spec.py"
    spec_path.write_text(
        "SPEC = {'A07': {'title': 't', 'groups': [], 'checks': " + repr(every_entry) + ", "
        "'fit_constraint': {'parameter': 'samples', 'forbidden': [None], 'assumption_contains': 'within a condition'}}}")
    r = subprocess.run([sys.executable, str(HERE / "tools/write_verification.py"), str(root), str(spec_path), "A07"],
                       capture_output=True, text=True)
    expect(r.returncode == 0, f"write_verification.py runs the generated script ({r.stdout.strip()}{r.stderr.strip()[-300:]})")
    doc = yaml.safe_load((ws / "audit/rationale/A07/audit.yaml").read_text())
    fit = next(c for c in doc["checks"] if c["catalog_entry"] == "fit")
    expect(fit["status"] == "FAIL" and fit.get("cause") == "defect",
           f"the fit check the spec declared PASS is overridden to FAIL, cause defect, by the declared fit_constraint ({fit['status']}, {fit.get('cause')})")
    expect("samples" in fit["observed"] and "within a condition" in fit["observed"],
           "the override's detail names the contradicting parameter and assumption")

    # Without the declared fit_constraint (the pre-D-66 spec), the same pooled declaration
    # was accepted as written: this is the gap the mechanical override closes.
    spec_path.write_text("SPEC = {'A07': {'title': 't', 'groups': [], 'checks': " + repr(every_entry) + "}}")
    r = subprocess.run([sys.executable, str(HERE / "tools/write_verification.py"), str(root), str(spec_path), "A07"],
                       capture_output=True, text=True)
    doc = yaml.safe_load((ws / "audit/rationale/A07/audit.yaml").read_text())
    fit = next(c for c in doc["checks"] if c["catalog_entry"] == "fit")
    expect(fit["status"] == "PASS", "without a declared fit_constraint, nothing catches the contradiction: the pre-D-66 gap")

    # D-115: a claim that names a subject in its text without citing it is part of that
    # subject's identity, and the generated script must account for it. The fault pinned
    # here has two halves: a generator that does not emit the call, so a regenerated
    # script silently drops the check, and a result that therefore never names the claim.
    cf = ws / "claims" / "claims.yaml"
    kept_claims = cf.read_text()
    cdoc = yaml.safe_load(kept_claims)
    cdoc["claims"].append({"claim_id": "C009", "status": "stated", "importance": "supporting",
                           "kind": "descriptive",
                           "statement": "the singlet call in A07 leaves the doublet rate unstated",
                           "evidence": [{"id": "F01", "role": "display"}]})
    cf.write_text(yaml.safe_dump(cdoc))
    expect(sorted(re_.claims_naming(cdoc["claims"], "A07")) == ["C009"],
           "claims_naming() finds the claim that names A07 without citing it")

    generated = ws / "audit/rationale/A07/verification/audit_rationale.py"
    expect("judge_claims_naming(res, CLAIMS_NAMED)" in generated.read_text(),
           "the generator emits the claims-naming call, so regenerating cannot drop the check")

    # The spec judged no such claim, but one exists: the script must stop rather than
    # write a result that does not account for it.
    r = subprocess.run([sys.executable, str(HERE / "tools/write_verification.py"), str(root), str(spec_path), "A07"],
                       capture_output=True, text=True)
    expect(r.returncode != 0 and "C009" in (r.stderr + r.stdout),
           "a claim naming the subject that the spec did not judge stops the script")

    judged = {"C009": {"quote": "the singlet call in A07", "takes": "the singlet call",
                       "within_purpose": True, "reading": "A07 is the singlet call"}}
    spec_path.write_text("SPEC = {'A07': {'title': 't', 'groups': [], 'checks': " + repr(every_entry)
                         + ", 'claims_named': " + repr(judged) + "}}")
    r = subprocess.run([sys.executable, str(HERE / "tools/write_verification.py"), str(root), str(spec_path), "A07"],
                       capture_output=True, text=True)
    expect(r.returncode == 0, f"the judged claim lets the script run ({r.stderr.strip()[-300:]})")
    doc = yaml.safe_load((ws / "audit/rationale/A07/audit.yaml").read_text())
    cl = next(c for c in doc["checks"] if c["catalog_entry"] == "claims")
    expect("C009" in cl["observed"], "the claims check names the claim that named the subject")

    # An evidence entry added to a claim after a script was written is judged by
    # judge_added_citations(): the quote must be in the locator, the claim must cite the
    # subject, and a reading outside the purpose turns PASS to WARN.
    cdoc["claims"][-1]["evidence"].append({"id": "A07", "role": "data", "locator": "the singlet call (README)"})
    cf.write_text(yaml.safe_dump(cdoc))
    ja = rr.Result("A07", root)
    ja.check("claims", "PASS", "inspection", claim="c", checked_by="b", observed="o")
    raised = False
    try:
        re_.judge_added_citations(ja, {"C009": {"quote": "not in the locator", "takes": "t",
                                               "within_purpose": True, "reading": "r"}})
    except ValueError:
        raised = True
    expect(raised, "judge_added_citations() refuses a quote its locator does not hold")
    raised = False
    try:
        re_.judge_added_citations(ja, {"C001": {"quote": "x", "takes": "t", "within_purpose": True, "reading": "r"}})
    except ValueError:
        raised = True
    expect(raised, "judge_added_citations() refuses a claim that does not cite the subject")
    out = re_.judge_added_citations(ja, {"C009": {"quote": "the singlet call", "takes": "the singlet call",
                                                  "within_purpose": False, "reading": "r"}})
    jc = ja.doc["checks"][0]
    expect(out == ["C009"] and jc["status"] == "WARN" and jc.get("cause") == "declaration"
           and "C009" in jc["observed"] and (ws / "audit/rationale/A07/verification/claims_citing_added.tsv").exists(),
           "a judged added citation outside the purpose is recorded and turns PASS to WARN")
    cdoc["claims"][-1]["evidence"].pop()
    cf.write_text(yaml.safe_dump(cdoc))

    # The validator refuses a result that does not account for such a claim, however the
    # script that wrote it was produced.
    vschema = Path("/contract/schemas/audit-result.schema.yaml")
    if not vschema.exists():
        vschema = Path("/managed/agent_resources/contracts/repo/schemas/audit-result.schema.yaml")
    if vschema.exists():
        def validate_subtree():
            return subprocess.run([sys.executable, str(HERE / "tools/validate_result.py"),
                                   str(ws / "audit/rationale"), "--schema", str(vschema)],
                                  capture_output=True, text=True)

        rc0 = validate_subtree()
        expect(rc0.returncode == 0, f"the validator accepts the results as written ({rc0.stdout.strip().splitlines()[-1:]})")
        rpath = ws / "audit/rationale/A07/audit.yaml"
        kept = rpath.read_text()

        def revalidate(version, drop_claim):
            """Rewrite A07's result at `version`, with C009 removed from its claims check
            when `drop_claim`, and return the validator's (returncode, stdout)."""
            d = yaml.safe_load(kept)
            d["contract"]["version"] = version
            if drop_claim:
                cc = next(c for c in d["checks"] if c["catalog_entry"] == "claims")
                for k in ("expected", "observed", "description"):
                    if cc.get(k):
                        cc[k] = cc[k].replace("C009", "a claim")
            rpath.write_text(yaml.safe_dump(d, sort_keys=False, allow_unicode=True, width=10 ** 6))
            out = validate_subtree()
            return out.returncode, out.stdout

        rc, out = revalidate("v0.1.46", True)
        expect(rc == 1 and "does not name C009" in out,
               "the validator refuses a claims check that does not name C009")
        rc, out = revalidate("v0.1.46", False)
        expect(rc == 0, f"the same result naming C009 is accepted ({out.strip().splitlines()[-1:]})")
        # A result written before the claims component existed never read that part and is
        # not judged by this rule; its staleness is what sends it back through the audit.
        rc, out = revalidate("v0.1.45", True)
        expect(rc == 0, "a result written under v0.1.45 is left alone by the claims rule")
        rpath.write_text(kept)
        expect(validate_subtree().returncode == 0, "the restored result is accepted again")
    else:
        print("skip validate_result.py claims rule: no contract schema visible")

    # Leave the fixture as the later checks expect it: without C009, so a spec that judges
    # no naming claim is correct again.
    cf.write_text(kept_claims)
    spec_path.write_text("SPEC = {'A07': {'title': 't', 'groups': [], 'checks': " + repr(every_entry) + "}}")
    expect(subprocess.run([sys.executable, str(HERE / "tools/write_verification.py"), str(root), str(spec_path), "A07"],
                          capture_output=True, text=True).returncode == 0,
           "with C009 removed, the unjudged spec runs again")

    # D-70: Loki's M04 on the held-out run Brudno_InVivoCART_2026_2026-09-21_152247 appended
    # one sentence to A17b's "Why it was done" stating a finding about the biology
    # (RT_expanded's dominant-memory share) that claims.yaml never declared; R-A17b-claims
    # PASSED because the claims check read only claim-to-subject, not subject-to-claim. The
    # fixture (tools/fixtures/M04_152247/) is that run's A17b README and the claims (C001,
    # C013) citing A17b, kept here so it outlives Loki's copy. Checked red against lib/ and
    # tools/ at 08c55a4 (git worktree add --detach /tmp/pre_d70 08c55a4): the WARN assertion
    # below failed there (write_verification.py had no undeclared_findings spec key, so the
    # spec's declared PASS stood); green here, after undeclared_findings() and the spec key.
    fixture = HERE / "tools" / "fixtures" / "M04_152247"
    m04_sentence = (
        "RT_expanded is dominant-memory far more often than the other arms at thinned depth "
        "(225 of 756 cells, 29.8%, against 5.3% to 13.7% elsewhere; "
        "`characterization/dominant_state_thinned_by_condition.tsv`), consistent with the "
        "extra eight days of culture before its day-11 fixation.")
    a17b_readme = (fixture / "README.md").read_text()
    expect(m04_sentence in a17b_readme, "the M04 fixture README carries the undeclared sentence verbatim")

    a17b = ws / "artifacts" / "A17b_t_depth_matched"; a17b.mkdir(parents=True)
    (a17b / "data.rds").write_bytes(b"data")
    (a17b / "manifest.yaml").write_text(yaml.safe_dump({
        "artifact_id": "A17b", "name": "t_depth_matched",
        "operation": {"description": "d", "method_status": "nonstandard", "rationale": "depth matching",
                      "steps": [{"kind": "downsample", "description": "d"}]},
        "output": {"path": "data.rds", "sha256": rr.sha256_of(a17b / "data.rds")}}))
    (a17b / "README.md").write_text(a17b_readme)

    claims_doc = yaml.safe_load((ws / "claims" / "claims.yaml").read_text())
    claims_doc["claims"] += yaml.safe_load((fixture / "claims.yaml").read_text())["claims"]
    (ws / "claims" / "claims.yaml").write_text(yaml.safe_dump(claims_doc, sort_keys=False, allow_unicode=True))

    candidate = [{"sentence": m04_sentence, "section": "Why it was done"}]
    expect(re_.undeclared_findings(a17b, "A17b", ws / "claims" / "claims.yaml", candidate) == candidate,
           "undeclared_findings() finds the M04 sentence undeclared by C001 and C013")
    try:
        re_.undeclared_findings(a17b, "A17b", ws / "claims" / "claims.yaml",
                                 [{"sentence": "no such sentence appears here", "section": "Why it was done"}])
        raised = False
    except ValueError:
        raised = True
    expect(raised, "undeclared_findings() refuses a candidate not found verbatim in the named section")

    spec_path.write_text(
        "SPEC = {'A17b': {'title': 't', 'groups': [], 'checks': " + repr(every_entry) + ", "
        "'undeclared_findings': " + repr(candidate) + "}}")
    r = subprocess.run([sys.executable, str(HERE / "tools/write_verification.py"), str(root), str(spec_path), "A17b"],
                       capture_output=True, text=True)
    expect(r.returncode == 0, f"write_verification.py runs the generated script ({r.stdout.strip()}{r.stderr.strip()[-300:]})")
    doc = yaml.safe_load((ws / "audit/rationale/A17b/audit.yaml").read_text())
    claims_check = next(c for c in doc["checks"] if c["catalog_entry"] == "claims")
    expect(claims_check["status"] == "WARN" and claims_check.get("cause") == "declaration",
           f"the claims check the spec declared PASS is overridden to WARN, cause declaration, by undeclared_findings ({claims_check['status']}, {claims_check.get('cause')})")
    expect(m04_sentence in claims_check["observed"], "the override's detail quotes the undeclared sentence")

    # The same README with the sentence removed, and no undeclared_findings declared: PASS.
    (a17b / "README.md").write_text(a17b_readme.replace(" " + m04_sentence, ""))
    expect(m04_sentence not in (a17b / "README.md").read_text(), "the sentence is gone from the README")
    spec_path.write_text("SPEC = {'A17b': {'title': 't', 'groups': [], 'checks': " + repr(every_entry) + "}}")
    r = subprocess.run([sys.executable, str(HERE / "tools/write_verification.py"), str(root), str(spec_path), "A17b"],
                       capture_output=True, text=True)
    doc = yaml.safe_load((ws / "audit/rationale/A17b/audit.yaml").read_text())
    claims_check = next(c for c in doc["checks"] if c["catalog_entry"] == "claims")
    expect(claims_check["status"] == "PASS", "without the sentence and without undeclared_findings, the claims check is PASS")

    # An explicit empty undeclared_findings list declares nothing undeclared: PASS.
    (a17b / "README.md").write_text(a17b_readme)
    spec_path.write_text(
        "SPEC = {'A17b': {'title': 't', 'groups': [], 'checks': " + repr(every_entry) + ", 'undeclared_findings': []}}")
    r = subprocess.run([sys.executable, str(HERE / "tools/write_verification.py"), str(root), str(spec_path), "A17b"],
                       capture_output=True, text=True)
    doc = yaml.safe_load((ws / "audit/rationale/A17b/audit.yaml").read_text())
    claims_check = next(c for c in doc["checks"] if c["catalog_entry"] == "claims")
    expect(claims_check["status"] == "PASS", "an empty undeclared_findings list overrides nothing: PASS")

    # The same finding hard-wrapped in the README at another column still matches, both
    # against the README section and against claims.yaml.
    words = m04_sentence.split(" ")
    wrapped = " ".join(words[:8]) + "\n" + " ".join(words[8:])
    (a17b / "README.md").write_text(a17b_readme.replace(m04_sentence, wrapped))
    expect(re_.undeclared_findings(a17b, "A17b", ws / "claims" / "claims.yaml", candidate) == candidate,
           "undeclared_findings() finds a sentence the README wraps across lines")
    declared = yaml.safe_load((ws / "claims" / "claims.yaml").read_text())
    declared["claims"].append({"claim_id": "C099", "statement": wrapped, "evidence": [{"id": "A17b", "role": "data"}]})
    (ws / "claims" / "claims.yaml").write_text(yaml.safe_dump(declared, sort_keys=False, allow_unicode=True))
    expect(re_.undeclared_findings(a17b, "A17b", ws / "claims" / "claims.yaml", candidate) == [],
           "a claim that states the sentence wrapped at another column declares it")
    (ws / "claims" / "claims.yaml").write_text(yaml.safe_dump(claims_doc, sort_keys=False, allow_unicode=True))
    (a17b / "README.md").write_text(a17b_readme)

    # An override only raises a declared status: a groups check the spec declared FAIL
    # (defect) stays FAIL when its recount also misses, and is not lowered to WARN.
    (a07 / "counts.tsv").write_text("condition\tcells\tnote\nA\t10\tok\nB\t5\tlow\n")
    fail_groups = {**every_entry, "groups": {"status": "FAIL", "method": "direct_calculation", "claim": "g",
                                     "checked_by": "counting", "observed": "arm B missing", "cause": "defect"}}
    spec_path.write_text("SPEC = {'A07': {'title': 't', 'groups': [('cells', 'counts.tsv', 'cells', None, 99)], "
                         "'checks': " + repr(fail_groups) + "}}")
    r = subprocess.run([sys.executable, str(HERE / "tools/write_verification.py"), str(root), str(spec_path), "A07"],
                       capture_output=True, text=True)
    doc = yaml.safe_load((ws / "audit/rationale/A07/audit.yaml").read_text())
    g = next(c for c in doc["checks"] if c["catalog_entry"] == "groups")
    expect((g["status"], g.get("cause")) == ("FAIL", "defect") and "Recount did not match" in g["observed"],
           f"a mismatched recount does not lower a declared FAIL to WARN ({g['status']}, {g.get('cause')})")

    # The sum-every-cell recount skips a text column instead of stopping on it.
    spec_path.write_text("SPEC = {'A07': {'title': 't', 'groups': [('all', 'counts.tsv', None, None, 15)], "
                         "'checks': " + repr(every_entry) + "}}")
    r = subprocess.run([sys.executable, str(HERE / "tools/write_verification.py"), str(root), str(spec_path), "A07"],
                       capture_output=True, text=True)
    doc = yaml.safe_load((ws / "audit/rationale/A07/audit.yaml").read_text())
    g = next((c for c in doc["checks"] if c["catalog_entry"] == "groups"), {})
    expect(r.returncode == 0 and g.get("status") == "PASS",
           f"column None, key None sums the numeric cells and skips the text ones ({r.stderr.strip()[-200:]})")

    # A spec without all every_entry checks, or with a non-PASS check lacking a cause, writes no script.
    script = ws / "audit/rationale/A07/verification/audit_rationale.py"
    before = script.read_text()
    five = {e: c for e, c in every_entry.items() if e != "claims"}
    spec_path.write_text("SPEC = {'A07': {'title': 't', 'groups': [], 'checks': " + repr(five) + "}}")
    r = subprocess.run([sys.executable, str(HERE / "tools/write_verification.py"), str(root), str(spec_path), "A07"],
                       capture_output=True, text=True)
    expect(r.returncode != 0 and "no check for claims" in r.stderr and script.read_text() == before,
           "a spec missing a catalog entry is refused before any script is written")
    no_cause = {**every_entry, "fit": {**every_entry["fit"], "status": "WARN"}}
    spec_path.write_text("SPEC = {'A07': {'title': 't', 'groups': [], 'checks': " + repr(no_cause) + "}}")
    r = subprocess.run([sys.executable, str(HERE / "tools/write_verification.py"), str(root), str(spec_path), "A07"],
                       capture_output=True, text=True)
    expect(r.returncode != 0 and "without a cause" in r.stderr, "a WARN check without a cause is refused")

    # Contract 0.1.42: the result records the identity components the rationale audit reads,
    # and an edit to a part it does not read (execution) leaves it current.
    comps = rr.identity_components(ws / "artifacts/A01_thing", root)
    if comps is not None:
        res5 = rr.Result("A01", root)
        s = res5.doc["subjects"][0]
        expect(sorted(s.get("identity", {})) == ["claims", "declarations", "narrative", "reasons"]
               and "identity_sha256" not in s,
               f"the result records declarations, reasons, narrative and claims only ({sorted(s.get('identity', {}))})")
        res5.reads("content")
        expect("content" in s["identity"], "reads('content') adds the content component")
        try:
            res5.reads("everything"); bad = False
        except ValueError:
            bad = True
        expect(bad, "reads() refuses a name that is not an identity component")
        res5.doc["subjects"][0]["identity"].pop("content")
        res5.check("reason", "PASS", "inspection", claim="c", checked_by="d", observed="e"); res5.write()
        expect(not rr.is_stale(root, "A01"), "a fresh result with components is current")
        mf = ws / "artifacts/A01_thing/manifest.yaml"
        m = yaml.safe_load(mf.read_text()); m["generated_by"] = {"script": "x.R", "commit": "new"}
        mf.write_text(yaml.safe_dump(m))
        expect(not rr.is_stale(root, "A01"), "an execution-only change leaves the rationale result current")
        m["operation"]["rationale"] = "a different reason"; mf.write_text(yaml.safe_dump(m))
        expect(rr.is_stale(root, "A01"), "a changed rationale (reasons) stales it")

        # D-115: the claims questions are answered against claims.yaml, so an edit there
        # turns their answer with the subject untouched. The fault this pins is a claim
        # rewritten to close a rationale finding, after which the verifier skipped the
        # subject because its own files had not changed and the finding stayed open.
        m["operation"]["rationale"] = "because"; mf.write_text(yaml.safe_dump(m))
        expect(not rr.is_stale(root, "A01"), "the reasons restored, the result is current again")
        cf = ws / "claims" / "claims.yaml"
        cdoc = yaml.safe_load(cf.read_text())
        c001 = next(c for c in cdoc["claims"] if c["claim_id"] == "C001")
        c001["statement"] = c001.get("statement", "") + " (reworded to close a finding)"
        cf.write_text(yaml.safe_dump(cdoc))
        expect(rr.is_stale(root, "A01"), "an edit to a claim that cites the subject stales it")
        # Only the claims that concern the subject are hashed, so one claim's edit does
        # not send every subject back through the audit (D-115).
        cdoc["claims"].append({"claim_id": "C002", "status": "stated", "importance": "supporting",
                               "kind": "descriptive",
                               "statement": "a second statement, longer than twenty characters",
                               "evidence": [{"id": "F01", "role": "display"}]})
        cf.write_text(yaml.safe_dump(cdoc))
        expect(rr.identity_components(ws / "artifacts/A01_thing", root)["claims"]
               != rr.identity_components(ws / "figures/F01_plot", root)["claims"],
               "the claims component is per subject, not one hash of the whole file")
        res6 = rr.Result("A01", root)
        res6.check("reason", "PASS", "inspection", claim="c", checked_by="d", observed="e"); res6.write()
        expect(not rr.is_stale(root, "A01"), "the re-audited subject is current again")
        next(c for c in cdoc["claims"] if c["claim_id"] == "C002")["statement"] += " reworded"
        cf.write_text(yaml.safe_dump(cdoc))
        expect(not rr.is_stale(root, "A01"),
               "an edit to a claim that does not concern the subject leaves it current")

        # A result written before the claims component existed never read the part it is
        # now defined to judge, so it cannot speak for the subject as it is (D-115).
        rpath = ws / "audit/rationale/A01/audit.yaml"
        rdoc = yaml.safe_load(rpath.read_text())
        rdoc["subjects"][0]["identity"].pop("claims")
        expect(rr.is_stale(root, "A01", old=rdoc),
               "a result recording no claims component is stale")
        doc = yaml.safe_load((ws / "audit/rationale/A07/audit.yaml").read_text())
        expect("content" in doc["subjects"][0]["identity"],
               "a script with group recounts records content, the tables it read")
    else:
        print("skip identity components: the visible contract has no subject_identity.py --components")

    # D-115: a claim that names the subject in its text without citing it is one of the
    # claims about the subject, and the claims check must read it. The fault this pins:
    # C030 named A14d in its interpretation for a reading A14d says cannot be made, and
    # a check that listed only the claims citing A14d in evidence could not see it.
    import rationale_evidence as rev  # noqa: E402
    cpath = root / "naming_claims.yaml"
    cpath.write_text(yaml.safe_dump({"claims": [
        {"claim_id": "C101", "statement": "x", "evidence": [{"id": "A01"}],
         "interpretation": "A01 shows it"},
        {"claim_id": "C102", "statement": "y", "evidence": [{"id": "F01"}],
         "interpretation": "more background than Input does (A01)"},
        {"claim_id": "C103", "statement": "z mentions A01b only", "evidence": [{"id": "F01"}]}]}))
    named = rev.claims_naming(yaml.safe_load(cpath.read_text())["claims"], "A01")
    expect(named == {"C102": ["interpretation"]},
           f"claims_naming() finds a text-only mention, not a citing claim nor A01b ({named})")

    def claims_result(rests=False):
        r = rr.Result("A01", root)
        r.check("claims", "PASS", "inspection", claim="c", checked_by="d", observed="e")
        if rests:
            r.check("claim-evidence", "PASS", "inspection", claim="c", checked_by="d", observed="e")
        return r
    r = claims_result()
    raised = False
    try:
        rev.judge_claims_naming(r, {}, cpath)
    except ValueError:
        raised = True
    expect(raised, "judge_claims_naming() stops when a naming claim was not judged")
    r = claims_result()
    rev.judge_claims_naming(r, {"C102": {"quote": "more background than Input does (A01)", "takes": "t",
                                         "within_purpose": True, "reading": "fine"}}, cpath)
    ck = r.doc["checks"][0]
    expect(ck["status"] == "PASS" and "C102" in ck["observed"] and "C102" in ck["description"]
           and "verification/claims_named_in_text.tsv" in ck["evidence"],
           "a judged in-purpose mention is recorded in the claims check and stays PASS")
    r = claims_result()
    rev.judge_claims_naming(r, {"C102": {"quote": "more background than Input does (A01)", "takes": "t",
                                         "within_purpose": False, "reading": "its limitation says not"}}, cpath)
    ck = r.doc["checks"][0]
    expect(ck["status"] == "WARN" and ck.get("cause") == "declaration" and r.overall() == "WARN",
           "a mention outside the stated purpose turns the claims check to WARN, cause declaration")
    r = claims_result(rests=True)
    rev.judge_claims_naming(r, {"C102": {"quote": "more background than Input does (A01)", "takes": "t",
                                         "within_purpose": True, "reading": "r", "rests_on": True}}, cpath)
    claims_ck, rests_ck = r.doc["checks"][0], r.doc["checks"][1]
    expect(rests_ck["catalog_entry"] == "claim-evidence" and rests_ck["status"] == "WARN"
           and rests_ck.get("cause") == "declaration" and "without listing it" in rests_ck["observed"]
           and "verification/claims_named_in_text.tsv" in rests_ck["evidence"],
           "a claim that rests on the subject without citing it warns the claim-evidence check")
    expect(claims_ck["status"] == "PASS" and "rests on a subject" not in claims_ck["observed"],
           "and leaves the claims check, which asks the opposite direction, PASS and without that reading")
    raised = False
    try:
        rev.judge_claims_naming(claims_result(), {"C102": {"quote": "more background than Input does (A01)",
                                                           "takes": "t", "within_purpose": True, "reading": "r",
                                                           "rests_on": True}}, cpath)
    except ValueError:
        raised = True
    expect(raised, "judge_claims_naming() refuses a rests-on reading when no claim-evidence check was recorded")
    raised = False
    try:
        rev.judge_claims_naming(claims_result(), {"C102": {"quote": "not in the claim", "takes": "t",
                                                            "within_purpose": True, "reading": "r"}}, cpath)
    except ValueError:
        raised = True
    expect(raised, "judge_claims_naming() refuses a quote the claim does not contain")

    expect(rev.stored_precision("0.0202") == (4, 3) and rev.stored_precision("1.2") == (1, 2)
           and rev.stored_precision("100") == (0, 1) and rev.stored_precision("NA") is None
           and rev.stored_precision("1e-12") == (12, 1), "stored_precision() counts decimals and significant digits")
    sd = Path(tempfile.mkdtemp())
    (sd / "t.tsv").write_text("g\ta\tb\nx\t1.25\t3.14159\ny\tNA\t2.5\n")
    rows, bad = rev.rounding_vs_tables(sd, [("t.tsv", ["a"], "decimals", 2, "a to 2"),
                                            ("t.tsv", ["b"], "decimals", 2, "b to 2")], sd / "out.tsv")
    expect(len(rows) == 2 and rows[0][7] and not rows[1][7] and len(bad) == 1 and "3.14159" in bad[0],
           "rounding_vs_tables() passes a column within its declared decimals and names one beyond them")

    a01 = rr.subject_dir_for(root, "A01")
    (a01 / "rounded.tsv").write_text("g\tx\nu\t0.12\nv\t0.123456\n")
    def assumptions_result():
        r = rr.Result("A01", root)
        r.check("assumptions", "PASS", "inspection", claim="c", checked_by="d", observed="e")
        return r
    r = assumptions_result()
    rev.judge_rounding(r, [("rounded.tsv", ["x"], "decimals", 6, "x to 6")], [("ratio recomputes", True)])
    ck = r.doc["checks"][0]
    expect(ck["status"] == "PASS" and "verification/rounding_vs_tables.tsv" in ck["evidence"]
           and "ratio recomputes" in ck["observed"], "judge_rounding() records a held declaration and stays PASS")
    r = assumptions_result()
    rev.judge_rounding(r, [("rounded.tsv", ["x"], "decimals", 2, "x to 2")])
    ck = r.doc["checks"][0]
    expect(ck["status"] == "WARN" and ck.get("cause") == "declaration" and "0.123456" in ck["observed"],
           "judge_rounding() turns assumptions to WARN, cause declaration, for a column beyond its declared decimals")

    # judge_legend(): every legend entry must be judged, each sentence must be in its entry,
    # and a finding no citing claim declares turns the claims check to WARN.
    f01 = rr.subject_dir_for(root, "F01")
    fm_kept = (f01 / "manifest.yaml").read_text()
    fmd = yaml.safe_load(fm_kept)
    PANEL = "Arm X is higher than arm Y by 2-fold."
    fmd["legend"] = {"preamble": "All cells.", "panels": {"P001": PANEL}}
    (f01 / "manifest.yaml").write_text(yaml.safe_dump(fmd))
    def legend_result():
        r = rr.Result("F01", root)
        r.check("claims", "PASS", "inspection", claim="c", checked_by="d", observed="e")
        return r
    raised = False
    try:
        rev.judge_legend(legend_result(), {"P001": {"text": PANEL, "findings": []}})
    except ValueError:
        raised = True
    expect(raised, "judge_legend() stops when a legend entry was not judged")
    raised = False
    try:
        rev.judge_legend(legend_result(), {"preamble": {"text": "All cells.", "findings": []},
                                           "P001": {"text": PANEL, "findings": [{"sentence": "not there", "declared_by": [], "reading": "r"}]}})
    except ValueError:
        raised = True
    expect(raised, "judge_legend() refuses a sentence its entry does not hold")
    r = legend_result()
    rev.judge_legend(r, {"preamble": {"text": "All cells.", "findings": []},
                         "P001": {"text": PANEL, "findings": []}})
    ck = r.doc["checks"][0]
    expect(ck["status"] == "PASS" and "states no finding" in ck["observed"], "a legend with no finding stays PASS")
    r = legend_result()
    out = rev.judge_legend(r, {"preamble": {"text": "All cells.", "findings": []},
                               "P001": {"text": PANEL, "findings": [{"sentence": "higher than arm Y by 2-fold", "declared_by": ["C999"], "reading": "a comparison"}]}})
    ck = r.doc["checks"][0]
    expect(out and ck["status"] == "WARN" and ck.get("cause") == "declaration" and "2-fold" in ck["observed"],
           "a legend finding no citing claim declares turns the claims check to WARN, cause declaration")
    fmd["legend"]["panels"]["P001"] = PANEL + " Arm Z is flat throughout."
    (f01 / "manifest.yaml").write_text(yaml.safe_dump(fmd))
    raised = False
    try:
        rev.judge_legend(legend_result(), {"preamble": {"text": "All cells.", "findings": []},
                                           "P001": {"text": PANEL, "findings": []}})
    except ValueError as e:
        raised = "P001" in str(e)
    expect(raised, "judge_legend() stops when a sentence was added to an entry after it was judged")
    fmd["legend"]["panels"]["P001"] = PANEL
    (f01 / "manifest.yaml").write_text(fm_kept)

    # The blocks below pin the fixes of 2026-10-16. Each was run first against lib/ and
    # tools/ at 33214c7 (git worktree add --detach /tmp/pre_1016 33214c7, this file copied
    # in), where every expectation marked "red at 33214c7" failed; they use only calls
    # that exist there, or catch the error, so that run counts failures instead of stopping.
    specs = iter(range(10 ** 6))

    def run_wv(spec_text, sid):
        # A fresh file per spec: two same-length specs written within one second would
        # otherwise be read from the first one's cached bytecode.
        path = root / f"spec_{next(specs)}.py"
        path.write_text(spec_text)
        return subprocess.run([sys.executable, str(HERE / "tools/write_verification.py"), str(root), str(path), sid],
                              capture_output=True, text=True)

    def result_of(sid):
        p = ws / "audit/rationale" / sid / "audit.yaml"
        return yaml.safe_load(p.read_text()) if p.exists() else {}

    def a_subject(sid, readme, operation, extra=None, figure=False):
        d = ws / ("figures" if figure else "artifacts") / f"{sid}_x"; d.mkdir(parents=True, exist_ok=True)
        out = "figure.png" if figure else "data.rds"
        (d / out).write_bytes(b"bytes of " + sid.encode())
        m = {("figure_id" if figure else "artifact_id"): sid, "name": "x"}
        if operation is not None:
            m["operation"] = operation
        m.update(extra or {})
        if figure:
            m["outputs"] = [{"path": out, "sha256": rr.sha256_of(d / out)}]
        else:
            m["output"] = {"path": out, "sha256": rr.sha256_of(d / out)}
        (d / "manifest.yaml").write_text(yaml.safe_dump(m, sort_keys=False))
        (d / "README.md").write_text(readme)
        return d

    session = ws / "audit/rationale/lib/SESSION"

    def new_session():
        """Make the next result an earlier audit's successor, as a later session's would be."""
        session.write_text("2999-01-01T00:00:00+0000\n")

    def same_session():
        session.write_text("1999-01-01T00:00:00+0000\n")

    # (1) The A26 case, 2026-10-02: a wording pass removed "no scFv read" from A26's README
    # and its spec script still passed, quoting the old words. The script now asserts every
    # single-quoted passage of its observations before it writes anything.
    a26_old = "a cell with no scFv read is counted as untransduced"
    a26_readme = ("# A26\n\n## Why it was done\n\nTransduction is called per cell; " + a26_old + ".\n\n"
                  "## Method status\n\nnonstandard\n\n## Assumptions and limitations\n\nnone stated here\n")
    a26 = a_subject("A26", a26_readme, {"description": "d", "method_status": "nonstandard",
                                         "rationale": "a project rule", "steps": [{"kind": "classify", "description": "c"}]})
    six_a26 = {**every_entry, "reason": {**every_entry["reason"], "observed": f"'Why it was done' says '{a26_old}'"}}
    same_session()
    r = run_wv("SPEC = {'A26': {'title': 't', 'groups': [], 'checks': " + repr(six_a26) + "}}", "A26")
    expect(r.returncode == 0, f"the A26 spec runs while its quote is in the README ({r.stderr.strip()[-200:]})")
    kept_a26 = (ws / "audit/rationale/A26/audit.yaml").read_text()
    (a26 / "README.md").write_text(a26_readme.replace(a26_old, "a cell without an scFv UMI is counted as untransduced"))
    r = subprocess.run([sys.executable, str(ws / "audit/rationale/A26/verification/audit_rationale.py")],
                       capture_output=True, text=True)
    expect(r.returncode != 0 and a26_old in r.stderr,
           "red at 33214c7: rerun after the wording pass, the A26 script stops on the quote that is gone")
    expect((ws / "audit/rationale/A26/audit.yaml").read_text() == kept_a26,
           "red at 33214c7: and writes no result")
    r = run_wv("SPEC = {'A26': {'title': 't', 'groups': [], 'checks': " + repr(six_a26)
               + ", 'quotes_not_in_text': [" + repr(a26_old) + "]}}", "A26")
    expect(r.returncode == 0, f"a quotation of the earlier wording listed under quotes_not_in_text is let through ({r.stderr.strip()[-200:]})")
    (a26 / "README.md").write_text(a26_readme)

    # A quotation may drop Markdown marks and elide with "...": A14g's "equals A12c's
    # scfv_call in every cell" quotes "`call_scfv_ighv` equals A12c's `scfv_call` in every cell".
    t = {"R": rev._plain("x `call_scfv_ighv` equals A12c's `scfv_call` in every cell. None of the three "
                         "measures accuracy: no readout. The in-arm call was chosen on construction.")}
    expect(rev.find_quote("equals A12c's scfv_call in every cell", t) == "R"
           and rev.find_quote("None of the three measures accuracy ... The in-arm call was chosen on construction", t) == "R"
           and rev.find_quote("None of the three measures accuracy ... The A12c call was chosen on construction", t) is None,
           "find_quote() ignores backticks and checks each part of an elided quotation")

    # (2) The 2026-10-07 case: `audit_rationale.py --help` ran the whole script and wrote a
    # result, archiving the current one. Generated and hand-written scripts now refuse
    # arguments before they read anything; hand-written ones through the lib's import.
    kept_a26 = (ws / "audit/rationale/A26/audit.yaml").read_text()
    sup_a26 = ws / "audit/rationale/A26/superseded"
    n_sup = len(list(sup_a26.glob("*.yaml"))) if sup_a26.exists() else 0
    new_session()
    r = subprocess.run([sys.executable, str(ws / "audit/rationale/A26/verification/audit_rationale.py"), "--help"],
                       capture_output=True, text=True)
    expect(r.returncode != 0 and (ws / "audit/rationale/A26/audit.yaml").read_text() == kept_a26
           and (len(list(sup_a26.glob("*.yaml"))) if sup_a26.exists() else 0) == n_sup,
           "red at 33214c7: a generated script run with --help refuses it and writes and archives nothing")
    hand = ws / "audit/rationale/A26/verification/audit_A26.py"
    hand.write_text("import sys\nfrom pathlib import Path\nHERE = Path(__file__).resolve().parent\n"
                    "sys.path.insert(0, str(HERE.parents[1] / 'lib'))\n"
                    "from rationale_result import Result, project_root_from\n"
                    "res = Result('A26', project_root_from(__file__))\n"
                    "res.check('reason', 'PASS', 'inspection', claim='c', checked_by='b', observed='o')\n"
                    "res.write()\n")
    r = subprocess.run([sys.executable, str(hand), "--dry-run"], capture_output=True, text=True)
    expect(r.returncode != 0 and (ws / "audit/rationale/A26/audit.yaml").read_text() == kept_a26,
           "red at 33214c7: a hand-written script that imports the lib refuses an argument too")
    hand.unlink()
    same_session()

    # (3) The C021 case, 2026-10-09: C021 named A20 in its text, then cited it. With
    # judge_claims_naming(res, {}) the old claims_named_in_text.tsv stayed in verification/
    # and misled. A new result that no longer cites it retires it to superseded/evidence/,
    # and the archived result's evidence path follows it.
    a_subject("A40", "# A40\n\n## Why it was done\n\neffect sizes\n", {"description": "d", "method_status": "descriptive",
              "rationale": "r", "steps": [{"kind": "aggregate", "description": "a"}]})
    kept_claims_text = (ws / "claims" / "claims.yaml").read_text()
    cl = yaml.safe_load(kept_claims_text)
    cl["claims"].append({"claim_id": "C021", "status": "stated", "importance": "main", "kind": "descriptive",
                         "statement": "a statement with more than twenty characters",
                         "interpretation": "the ranking in A40 places the set first",
                         "evidence": [{"id": "F01", "role": "display"}]})
    (ws / "claims" / "claims.yaml").write_text(yaml.safe_dump(cl, sort_keys=False))

    def a40_result(judged):
        res = rr.Result("A40", root)
        res.check("claims", "PASS", "inspection", claim="c", checked_by="b", observed="o")
        rev.judge_claims_naming(res, judged)
        return res.write()
    a40_result({"C021": {"quote": "the ranking in A40", "takes": "its ranking", "within_purpose": True, "reading": "r"}})
    tsv = ws / "audit/rationale/A40/verification/claims_named_in_text.tsv"
    expect(tsv.exists(), "the naming claim's reading is written to claims_named_in_text.tsv")
    cl["claims"][-1]["evidence"].append({"id": "A40", "role": "data", "locator": "the ranking"})
    (ws / "claims" / "claims.yaml").write_text(yaml.safe_dump(cl, sort_keys=False))
    new_session()
    a40_result({})
    same_session()
    archived = sorted((ws / "audit/rationale/A40/superseded").glob("*.yaml"))
    arch_ev = [e for c in (yaml.safe_load(archived[-1].read_text()) if archived else {}).get("checks", [])
               for e in c.get("evidence") or []]
    expect(not tsv.exists(), "red at 33214c7: once no claim names A40, verification/claims_named_in_text.tsv is gone")
    expect((ws / "audit/rationale/A40/superseded/evidence/claims_named_in_text.tsv").exists()
           and "superseded/evidence/claims_named_in_text.tsv" in arch_ev,
           "red at 33214c7: it moved to superseded/evidence/, and the archived result that cites it points there")
    (ws / "claims" / "claims.yaml").write_text(kept_claims_text)

    # (4) A WARN quotes the sentence it rests on and names the claim set it was checked
    # against, and the same subject evaluated twice at one commit gives the same verdict
    # and the same quoted sentence (Meta-Agent, 2026-10-16: 27 subjects warned at one
    # commit that the same commit had passed, none of them changed).
    w_sentence = "The depth is fixed at 3,000 because it is the shallowest arm"
    w = a_subject("A30", "# A30\n\n## Why it was done\n\nTo compare arms.\n\n## Assumptions and limitations\n\n"
                  + w_sentence + ".\n", {"description": "d", "method_status": "nonstandard", "rationale": "r",
                                         "steps": [{"kind": "downsample", "description": "d"}]})
    res = rr.Result("A30", root)
    res.check("assumptions", "WARN", "inspection", claim="c", checked_by="b",
              observed="the limitation does not say what the depth cannot show", cause="declaration")
    try:
        res.write(); refused = False
    except ValueError:
        refused = True
    expect(refused and not (ws / "audit/rationale/A30/audit.yaml").exists(),
           "red at 33214c7: a WARN that quotes no sentence of the subject's text is refused")
    spec_a30 = {**every_entry, "assumptions": {**every_entry["assumptions"], "status": "WARN", "cause": "declaration",
                                       "observed": f"the limitation says '{w_sentence}' and not what the depth cannot show"}}
    r = run_wv("SPEC = {'A30': {'title': 't', 'groups': [], 'checks': " + repr(spec_a30) + "}}", "A30")
    first = result_of("A30")
    new_session()
    r2 = subprocess.run([sys.executable, str(ws / "audit/rationale/A30/verification/audit_rationale.py")],
                        capture_output=True, text=True)
    second = result_of("A30")
    same_session()

    def verdict(doc, entry):
        c = next((c for c in doc.get("checks") or [] if c.get("catalog_entry") == entry), {})
        return c.get("status"), [q.get("sentence") for q in c.get("quotes") or []]
    expect(r.returncode == 0 and r2.returncode == 0 and first.get("audit_id") != second.get("audit_id"),
           f"the A30 script ran as two audits ({first.get('audit_id')}, {second.get('audit_id')}; {r2.stderr.strip()[-200:]})")
    expect(verdict(first, "assumptions") == verdict(second, "assumptions") == ("WARN", [w_sentence]),
           f"red at 33214c7: two audits at one commit give the same verdict on the same quoted sentence ({verdict(second, 'assumptions')})")
    a30_claims = next((c for c in second.get("checks") or [] if c.get("catalog_entry") == "claims"), {})
    expect(a30_claims.get("claim_set", {}).get("citing") == [] and "claim_set" in next(
               (c for c in second.get("checks") or [] if c.get("catalog_entry") == "assumptions"), {}),
           "red at 33214c7: the claims check and the WARN name the claim set they were checked against")
    new_session()
    spec_pass = {**every_entry, "assumptions": {**every_entry["assumptions"], "observed": f"'{w_sentence}'"}}
    r3 = run_wv("SPEC = {'A30': {'title': 't', 'groups': [], 'checks': " + repr(spec_pass) + "}}", "A30")
    expect(r3.returncode != 0 and "same evaluator commit" in r3.stdout + r3.stderr
           and verdict(result_of("A30"), "assumptions")[0] == "WARN",
           "red at 33214c7: a third session that passes the unchanged subject at the same commit is refused")
    if hasattr(rr.Result, "revise"):
        res = rr.Result("A30", root)
        for e in ("reason", "fit", "groups", "citations", "assumptions", "claims"):
            res.check(e, "PASS", "inspection", claim=e, checked_by="reading", observed="ok")
        res.revise("the limitation's second sentence was read past")
        res.write()
        doc = result_of("A30")
        expect(doc["status"] == "PASS" and any("Verdict revised" in x and "read past" in x for x in doc["limitations"]),
               "revise() lets the changed verdict through and records why")
    same_session()

    # (5) The 2026-10-15 catalog ruling: an entry with nothing to examine records
    # NOT_APPLICABLE with its reason and contributes PASS to nothing. Here, `citations` on a
    # descriptive artifact that lists no citation (A14d's shape) and on a figure that
    # declares no method (F16's), which the stored results had as PASS.
    a_subject("A31", "# A31\n\n## Method status\n\ndescriptive\n",
              {"description": "d", "method_status": "descriptive", "rationale": "r",
               "steps": [{"kind": "aggregate", "description": "a"}]})
    a_subject("F31", "# F31\n\n## Scientific question\n\nq\n", None, {"filters": [], "transforms": []}, figure=True)
    a_subject("A32", "# A32\n\n## Method status\n\ndescriptive\n",
              {"description": "d", "method_status": "descriptive", "rationale": "r",
               "citations": [{"citation": "Z et al. 2019", "doi": "10.1/z"}],
               "steps": [{"kind": "aggregate", "description": "a"}]})
    for sid in ("A31", "F31", "A32"):
        r = run_wv("SPEC = {" + repr(sid) + ": {'title': 't', 'groups': [], 'checks': " + repr(every_entry) + "}}", sid)
        expect(r.returncode == 0, f"{sid}'s script runs ({r.stderr.strip()[-200:]})")
    for sid in ("A31", "F31"):
        doc = result_of(sid)
        # Among the checks, where the audit view counts it as absent and a reader finds
        # it: an entry kept in a list of its own was read by no tool at all.
        na = [c for c in doc.get("checks", []) if c["status"] == "NOT_APPLICABLE"]
        expect([c["catalog_entry"] for c in doc.get("checks", [])] == list(rr.ENTRIES)
               and [c["check_id"] for c in na] == [f"R-{sid}-citations"]
               and all(c.get("observed") and c.get("expected") and not c.get("cause") for c in na)
               and not doc.get("not_applicable") and doc.get("status") == "PASS",
               f"red at 33214c7: {sid}'s citations is a NOT_APPLICABLE check with its reason, not a PASS: {na}")
    expect("R-A32-citations" in [c["check_id"] for c in result_of("A32").get("checks", [])],
           "a descriptive artifact that lists a citation is still examined on citations")
    if hasattr(rr.Result, "not_applicable"):
        res = rr.Result("A31", root)
        res.check("citations", "WARN", "inspection", claim="c", checked_by="b", cause="declaration",
                  observed="descriptive, yet 'Method status' reads as a published method", absent=["Why it was done"])
        res.write()
        expect([c["check_id"] for c in result_of("A31")["checks"]] == ["R-A31-citations"],
               "a check that is not PASS on such an entry found something and stays a check")
        if vschema.exists():
            doc = result_of("A31")
            doc["not_applicable"] = [{"check_id": "R-A31-citations", "catalog_entry": "citations", "reason": "r"}]
            (ws / "audit/rationale/A31/audit.yaml").write_text(yaml.safe_dump(doc, sort_keys=False))
            v = validate_subtree()
            expect(v.returncode == 1 and "not applicable and as a check" in v.stdout,
                   "the validator refuses an entry recorded both as a check and as not applicable")
            r = run_wv("SPEC = {'A31': {'title': 't', 'groups': [], 'checks': " + repr(every_entry) + "}}", "A31")
            v = validate_subtree()
            expect(v.returncode == 0, f"the validator accepts a not-applicable record ({v.stdout.strip().splitlines()[-1:]})")

    # (6) The 2026-10-15 legend hook: judge_legend() existed and no generated script called
    # it. The spec's `legend` key now reaches judge_legend(), and a figure with a legend
    # block whose spec judged none stops the script.
    fmd = yaml.safe_load(fm_kept)
    fmd["legend"] = {"preamble": "All cells.", "panels": {"P001": "Arm X is higher than arm Y by 2-fold."}}
    (f01 / "manifest.yaml").write_text(yaml.safe_dump(fmd))
    legend = {"preamble": {"text": "All cells.", "findings": []},
              "P001": {"text": PANEL, "findings": [{"sentence": "higher than arm Y by 2-fold", "declared_by": [], "reading": "a comparison"}]}}
    r = run_wv("SPEC = {'F01': {'title': 't', 'groups': [], 'checks': " + repr(every_entry) + ", 'legend': " + repr(legend) + "}}", "F01")
    cl_f01 = next((c for c in result_of("F01").get("checks", []) if c["catalog_entry"] == "claims"), {})
    expect(r.returncode == 0 and cl_f01.get("status") == "WARN" and "2-fold" in cl_f01.get("observed", "")
           and (ws / "audit/rationale/F01/verification/legend_findings.tsv").exists(),
           f"red at 33214c7: the spec's legend key reaches judge_legend(), which WARNs on the undeclared finding ({r.stderr.strip()[-200:]})")
    r = run_wv("SPEC = {'F01': {'title': 't', 'groups': [], 'checks': " + repr(every_entry) + "}}", "F01")
    expect(r.returncode != 0 and "legend block" in r.stdout + r.stderr,
           "red at 33214c7: a figure with a legend block whose spec judged none stops the script")
    (f01 / "manifest.yaml").write_text(fm_kept)

    sys.path.insert(0, str(HERE / "tools"))
    from resolve_citations import bare_doi  # noqa: E402
    expect(bare_doi("https://doi.org/10.1/x") == "10.1/x" and bare_doi("doi: 10.1/x") == "10.1/x"
           and bare_doi("10.1/x") == "10.1/x", "bare_doi() strips resolver and scheme prefixes")

# The catalog follows the contract's (RAT-M03, 2026-10-27): the library's entries are the
# rows of audit_contract.md's "Rationale (R)" table, so an entry the contract adds and the
# library lacks, or a copy of the list kept elsewhere in a tool, is caught here.
import re as _re  # noqa: E402
_ac = next((q for q in (Path(visible_contract()) / "contract/audit_contract.md",
                       Path("/contract/contract/audit_contract.md")) if q.exists()), None)
if _ac is not None:
    _sec = _ac.read_text().split("### Rationale (`R`)", 1)[1].split("\n### ", 1)[0]
    _rows = _re.findall(r"^\| `([a-z-]+)` \|", _sec, flags=_re.M)
    expect(list(rr.ENTRIES) == _rows,
           f"catches a catalog that drifted from the contract's: the library's entries are the contract's table ({_rows})")
else:
    expect(False, "the contract's audit_contract.md is readable, so the catalog can be compared with it")
expect(all(rr.check_id_for("A01", e) == f"R-A01-{e}" for e in ("precision", "claim-evidence", "method-status")),
       "catches an entry the contract added in 0.1.58 that the library refuses: precision, claim-evidence and method-status build ids")
expect(rr.parse_check_id("R-A01-method-status", "A01") == ("method-status", "catalog"),
       "catches a hyphenated entry name read as no entry")
_wv = (HERE / "tools/write_verification.py").read_text()
expect("ENTRIES = (" not in _wv,
       "catches a second copy of the catalog kept in write_verification.py, which refused the three new entries")

# The library's commit (inbox 2026-10-27): where Git cannot read the repository, the
# launcher's AGENT_COMMIT and AGENT_COMMIT_STATE name the code that made a result.
sys.path.insert(0, str(HERE / "tools"))
import install_lib  # noqa: E402
with tempfile.TemporaryDirectory() as _tmp:
    expect(install_lib.lib_commit(Path(_tmp), {"AGENT_COMMIT": "d6ef6f98", "AGENT_COMMIT_STATE": "dirty"}) == ("d6ef6f98", "dirty"),
           "catches a result that records 'unknown' where the launcher passed the commit")
    expect(install_lib.lib_commit(Path(_tmp), {}) == ("unknown", "clean"),
           "catches a changed answer where neither Git nor the launcher names the commit")
    expect(install_lib.lib_commit(Path(_tmp), {"AGENT_COMMIT": "d6ef6f98"}) == ("d6ef6f98", "unknown"),
           "catches a state claimed clean that the launcher did not report")
with tempfile.TemporaryDirectory() as _tmp:
    _root = Path(_tmp); build(_root)
    _ev = rr.Result("A01", _root).doc["evaluator"]
    expect(_ev["commit"] == "abc1234" and _ev.get("commit_state") == "clean",
           "catches a result that drops the state the lib VERSION records beside the commit")

# A must-run entry that could not be run (the user's decision of 2026-10-30): the result
# is NOT_RUN however many others passed, and a NOT_RUN elsewhere leaves the status alone.
# Red first: before the change the first expectation read PASS, a rationale judged on its
# citations alone while the reason nobody could read went unmentioned in the status.
with tempfile.TemporaryDirectory() as _tmp:
    _root = Path(_tmp); build(_root)
    _kw = dict(claim="c", checked_by="b", observed="o")
    _r = rr.Result("A01", _root)
    _r.check("reason", "NOT_RUN", "inspection", cause="unmeasurable", **_kw)
    _r.check("citations", "PASS", "inspection", **_kw)
    expect(_r.overall() == "NOT_RUN", "a subject whose `reason` could not be read is NOT_RUN, not PASS")
    _r = rr.Result("A01", _root)
    _r.check("reason", "PASS", "inspection", **_kw)
    _r.check("fit", "PASS", "inspection", **_kw)
    _r.check("claims", "PASS", "inspection", **_kw)
    _r.check("citations", "NOT_RUN", "inspection", cause="unmeasurable", **_kw)
    expect(_r.overall() == "PASS", "a NOT_RUN outside the must-run entries leaves the result PASS")
    expect(rr.MUST_RUN == ("reason", "fit", "claims"), "the must-run entries are the three the audit exists to answer")

print(f"\n{failed} expectation(s) failed")
sys.exit(1 if failed else 0)
