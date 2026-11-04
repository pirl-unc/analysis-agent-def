#!/usr/bin/env python3
"""Self-test of lib/review_result.py, tools/list_claims.py and tools/validate_review.py
on a synthetic project.

Builds a project in a temporary directory with one figure, a lock and a claims
file with two stated claims and one withdrawn; writes a review, rewrites it in the
same review (no archive), writes it again as a later review (archived), checks
that a changed claims file calls for a new review, renders the Markdown, and
validates against the contract schema when one is bound. Ends with
`N expectation(s) failed`.
"""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "lib"))
import review_result as rr  # noqa: E402

# A contract with no resolver: the synthetic project keeps one workspace/ (test_paths.py covers both shapes).
_no_resolver = tempfile.TemporaryDirectory()
NO_RESOLVER = _no_resolver.name
os.environ["SCR_CONTRACT_DIR"] = NO_RESOLVER
rr.CONTRACT_DIR = Path(NO_RESOLVER)

failed = 0


def expect(cond, what):
    global failed
    print(("ok   " if cond else "FAIL ") + what)
    failed += 0 if cond else 1


def write_claims(ws, statement):
    (ws / "claims" / "claims.yaml").write_text(yaml.safe_dump({
        "contract_version": "0.1.36", "project": "t", "updated_at": "now",
        "claims": [
            {"claim_id": "C001", "status": "stated", "importance": "main", "kind": "inferential",
             "statement": statement, "interpretation": "in vivo generation leaves a cytotoxic state",
             "evidence": [{"id": "A20", "role": "statistic"}, {"id": "F20", "role": "display"}]},
            {"claim_id": "C002", "status": "stated", "importance": "supporting", "kind": "descriptive",
             "statement": "7,587 cells pass QC", "evidence": [{"id": "F20", "role": "display"}]},
            {"claim_id": "C003", "status": "withdrawn", "importance": "supporting", "kind": "descriptive",
             "statement": "withdrawn", "evidence": [{"id": "F20", "role": "display"}]},
        ]}, sort_keys=False))


def build(root):
    ws = root / "workspace"
    (root / "contract.lock.yaml").write_text(yaml.safe_dump({
        "contract": {"version": "v0.1.36", "commit": "0" * 40}, "skills": {"selected": ["writing-style"]},
        "image": {"name": "agent_r", "version": "v0.1.5", "sha256": "2" * 64, "path": "/x/agent_r.sif"}}))
    f = ws / "figures" / "F20_de"; f.mkdir(parents=True)
    (f / "figure.png").write_bytes(b"png")
    (f / "manifest.yaml").write_text(yaml.safe_dump({
        "figure_id": "F20", "name": "de", "outputs": [{"path": "figure.png", "sha256": rr.sha256_of(f / "figure.png")}]}))
    a = ws / "artifacts" / "A20_de_effect_sizes"; a.mkdir(parents=True)
    (a / "table.tsv").write_text("gene\tdiff\nCCL5\t0.41\n")
    (a / "manifest.yaml").write_text(yaml.safe_dump({
        "artifact_id": "A20", "name": "de", "output": {"path": "table.tsv", "sha256": rr.sha256_of(a / "table.tsv"), "format": "tsv"}}))
    a = ws / "artifacts" / "A17_t_states"; a.mkdir(parents=True)
    (a / "manifest.yaml").write_text(yaml.safe_dump({"artifact_id": "A17", "output": {"path": "data.rds", "sha256": "3" * 64, "format": "rds"}}))
    (ws / "claims").mkdir()
    write_claims(ws, "CCL5 is higher in Drydux than RT_expanded (difference 0.41, 95% CI 0.28 to 0.54)")
    lib = ws / "scientific_context" / "lib"; lib.mkdir(parents=True)
    (lib / "VERSION").write_text("abc1234 clean\n")
    return ws


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp); ws = build(root)
    sub = ws / "scientific_context"
    rv = rr.Review(root)
    expect(rv.doc["review_id"].startswith("SCR-") and rv.doc["figures"][0]["id"] == "F20" and rv.doc["figures"][0]["sha256"], "review id SCR-<date>; the cited figure recorded with its checksum")
    expect([r["id"] for r in rv.doc["artifacts"]] == ["A20"] and rv.doc["artifacts"][0]["sha256"] == rr.sha256_of(ws / "artifacts" / "A20_de_effect_sizes" / "table.tsv")
           and rv.doc["artifacts"][0]["path"] == "workspace/artifacts/A20_de_effect_sizes", "the cited artifact recorded with its path and its manifest's output checksum")
    rv.consulted("A17"); rv.consulted("A20")
    expect([(r["id"], r.get("sha256")) for r in rv.doc["artifacts"]][1:] == [("A17", "3" * 64)], "consulted() adds an artifact read beyond the citations, once")
    expect(rr.subject_record(root, "A99") == {"id": "A99", "path": "workspace/artifacts/A99_*"}, "an artifact with no directory is recorded without a checksum")
    expect(rv.unassessed() == ["C001", "C002"], "the stated claims are the ones to assess; the withdrawn one is not")
    try:
        rv.write(); expect(False, "an empty review is refused")
    except ValueError:
        expect(True, "an empty review is refused")
    (sub / "evidence").mkdir(parents=True, exist_ok=True)
    (sub / "evidence" / "C001_x2021.md").write_text("passage\n")
    rv.assess("C001", "extends", "data_supported", "The direction agrees with X 2021; the magnitude is larger.",
              alternatives=["depth matching"], references=[{"citation": "X et al. 2021", "identifier": "10.1/x", "relation": "supports", "evidence": "evidence/C001_x2021.md"}])
    rv.assess("C002", "consistent", "data_supported", "A count; background.")
    rv.summary("Two claims, both supported.")
    out = rv.write()
    doc = yaml.safe_load(out.read_text())
    expect([r["id"] for r in doc.get("artifacts", [])] == ["A20", "A17"], "review.yaml carries the artifacts consulted")
    expect(len(doc["assessments"]) == 2 and doc["assessments"][0]["claim"].startswith("CCL5"), "assessments carry the claim's statement as given")
    md = (sub / "review.md").read_text()
    expect("## C001: extends, data_supported" in md and "supports: X et al. 2021 (10.1/x)" in md, "review.md renders the assessments and references")
    expect(not rr.claims_changed(root), "claims_changed false right after writing")
    try:
        rv.assess("C001", "maybe", "data_supported", "x"); expect(False, "a relation outside the enum is refused")
    except ValueError:
        expect(True, "a relation outside the enum is refused")
    try:
        rv.assess("C003", "consistent", "data_supported", "x"); expect(False, "a withdrawn claim is not assessed")
    except ValueError:
        expect(True, "a withdrawn claim is not assessed")
    try:
        rv.assess("C002", "consistent", "data_supported", "First.\n\nPass note.\n\nPass note.")
        expect(False, "a statement that repeats a paragraph is refused")
    except ValueError as e:
        expect("repeats a paragraph" in str(e), "a statement that repeats a paragraph is refused")
    expect(rr.repeated_paragraphs("a\n\nb\n  \nc") == [] and rr.repeated_paragraphs("a\n\nb\n\na\n\na") == ["a"], "repeated_paragraphs finds each repeat once and none in distinct text")
    md = rr.render_markdown({**doc, "assessments": [{**doc["assessments"][0], "claim": "line one\nline two"}]})
    expect("> line one\n> line two" in md, "review.md quotes a multi-line claim on every line")
    # a figure without a manifest, or a manifest without outputs: no null checksum
    (ws / "figures" / "F21_bare").mkdir()
    (ws / "figures" / "F22_noout").mkdir(); (ws / "figures" / "F22_noout" / "manifest.yaml").write_text("figure_id: F22\n")
    recs = rr.figure_records(root, {"C9": {"evidence": [{"id": "F21"}, {"id": "F22"}, {"id": "F23"}]}})
    expect(all("sha256" not in r for r in recs) and [r["id"] for r in recs] == ["F21", "F22", "F23"], "a figure with no manifest, no outputs, or no directory is recorded without a null checksum")
    (ws / "figures" / "F22_noout" / "manifest.yaml").unlink(); (ws / "figures" / "F22_noout").rmdir(); (ws / "figures" / "F21_bare").rmdir()
    # interim rewrite: replaced, not archived
    rv2 = rr.Review(root); rv2.assess("C001", "consistent", "speculative", "revised"); rv2.assess("C002", "consistent", "data_supported", "x"); rv2.write()
    expect(not (sub / "superseded").exists(), "an interim rewrite of the same review is not archived")
    # a changed claims file: a new review
    write_claims(ws, "CCL5 is higher in Drydux than RT_expanded (difference 0.61, 95% CI 0.48 to 0.74)")
    expect(rr.claims_changed(root), "claims_changed true after the claims file changed")
    (sub / "lib" / "SESSION").write_text("2999-01-01T00:00:00+0000\n")
    ls = subprocess.run([sys.executable, str(HERE / "tools" / "list_claims.py"), str(root)], capture_output=True, text=True)
    expect(ls.returncode == 0 and "consistent!" in ls.stdout and "1 marked !" in ls.stdout, "list_claims.py marks the claim whose statement changed since the review with !")
    rv3 = rr.Review(root); rv3.assess("C001", "extends", "data_supported", "again"); rv3.assess("C002", "consistent", "data_supported", "x"); rv3.summary("s"); rv3.write()
    expect(rv3.doc["review_id"].endswith("-2") and any((sub / "superseded").glob("*.yaml")) and any((sub / "superseded").glob("*.md")), "an earlier review of the same day is archived, yaml and md, and the id takes a run suffix")
    # an unreadable lock: the contract identity can be supplied, and the error names the bind
    lock = root / "contract.lock.yaml"
    kept = lock.read_text(); lock.unlink()
    try:
        rr.Review(root); expect(False, "an unreadable lock raises an error naming the bind")
    except RuntimeError as e:
        expect("single-file bind" in str(e), "an unreadable lock raises an error naming the bind")
    script = sub / "evidence" / "write_review.py"; script.write_text("# builder\n")
    try:
        rr.project_root_from(script); expect(False, "project_root_from without a lock and without a fallback fails")
    except FileNotFoundError:
        expect(True, "project_root_from without a lock and without a fallback fails")
    expect(rr.project_root_from(script, fallback=root) == root.resolve(), "project_root_from takes the fallback root when the lock is unreadable")
    rv4 = rr.Review(root, contract={"version": "v0.1.36", "commit": "1" * 40})
    expect(rv4.doc["contract"] == {"version": "v0.1.36", "commit": "1" * 40}, "an overriding contract identity is taken as given")
    try:
        rr.Review(root, contract={"version": "v0.1.36"}); expect(False, "an overriding contract without a commit is refused")
    except ValueError:
        expect(True, "an overriding contract without a commit is refused")
    lock.write_text(kept)
    # validator and lister
    schema = Path("/contract/schemas/scientific-context-review.schema.yaml")
    if not schema.exists():
        alt = sorted(Path("/managed/agent_resources/contracts/versions").glob("*/schemas/scientific-context-review.schema.yaml"))
        schema = alt[-1] if alt else schema
    if schema.exists():
        v = subprocess.run([sys.executable, str(HERE / "tools" / "validate_review.py"), str(root), "--schema", str(schema)], capture_output=True, text=True)
        expect(v.returncode == 0, "validate_review.py accepts the review against the schema: " + (v.stdout + v.stderr).strip()[-200:])
        # a reference's evidence, named as evidence/<file> or as <file>, resolves under evidence/
        rv3b = rr.Review(root)
        rv3b.assess("C001", "extends", "data_supported", "cited", references=[
            {"citation": "X et al. 2021", "relation": "supports", "evidence": "evidence/C001_x2021.md"},
            {"citation": "Y et al. 2022", "relation": "background", "evidence": "C001_x2021.md"}])
        rv3b.assess("C002", "consistent", "data_supported", "x"); rv3b.summary("s"); rv3b.write()
        v = subprocess.run([sys.executable, str(HERE / "tools" / "validate_review.py"), str(root), "--schema", str(schema)], capture_output=True, text=True)
        expect(v.returncode == 0, "validate_review.py resolves evidence/<file> and <file> under evidence/: " + (v.stdout + v.stderr).strip()[-200:])
        rv3c = rr.Review(root)
        rv3c.assess("C001", "extends", "data_supported", "cited", references=[{"citation": "Z", "relation": "supports", "evidence": "evidence/missing.md"}])
        rv3c.assess("C002", "consistent", "data_supported", "x"); rv3c.write()
        v = subprocess.run([sys.executable, str(HERE / "tools" / "validate_review.py"), str(root), "--schema", str(schema)], capture_output=True, text=True)
        expect(v.returncode == 1 and "evidence/missing.md does not exist" in v.stdout, "validate_review.py rejects a reference whose evidence file is missing")
        rv4 = rr.Review(root); rv4.assess("C001", "extends", "data_supported", "only one"); rv4.write()
        v = subprocess.run([sys.executable, str(HERE / "tools" / "validate_review.py"), str(root), "--schema", str(schema)], capture_output=True, text=True)
        expect(v.returncode == 1 and "C002 has no assessment" in v.stdout, "validate_review.py rejects a review that misses a stated claim")

        def validate_edited(edit):
            """Write the good review rv3b, edit its YAML on disk, and validate."""
            rv3b.write()
            path = sub / "review.yaml"; d = yaml.safe_load(path.read_text()); edit(d)
            path.write_text(yaml.safe_dump(d, sort_keys=False))
            return subprocess.run([sys.executable, str(HERE / "tools" / "validate_review.py"), str(root), "--schema", str(schema)], capture_output=True, text=True)

        v = validate_edited(lambda d: d["claims_file"].update(sha256="0" * 64))
        expect(v.returncode == 1 and "earlier claims file" in v.stdout, "validate_review.py rejects a review of an earlier claims file")
        v = validate_edited(lambda d: d["assessments"][0].update(claim="an older text"))
        expect(v.returncode == 1 and "C001: `claim` is not the current statement" in v.stdout, "validate_review.py rejects an assessment quoting an earlier statement")
        v = validate_edited(lambda d: d.pop("artifacts"))
        expect(v.returncode == 1 and "A20 is cited by a stated claim but not recorded under artifacts" in v.stdout, "validate_review.py rejects a review that does not record a cited artifact")
        v = validate_edited(lambda d: d["contract"].update(version="v0.1.35"))
        expect(v.returncode == 1 and "is not the one the lock pins" in v.stdout, "validate_review.py rejects a contract other than the lock's")
        v = validate_edited(lambda d: d.update(summary="  "))
        expect(v.returncode == 1 and "summary is empty" in v.stdout, "validate_review.py rejects an empty summary")
        v = validate_edited(lambda d: d["assessments"][1].update(statement="A.\n\nNote.\n\nNote."))
        expect(v.returncode == 1 and "C002: statement repeats a paragraph" in v.stdout, "validate_review.py rejects a statement that repeats a paragraph")
        v = validate_edited(lambda d: d["assessments"].append(dict(d["assessments"][1])))
        expect(v.returncode == 1 and "C002 has 2 assessments" in v.stdout, "validate_review.py rejects two assessments of one claim")
        (sub / "outside.md").write_text("x\n")
        v = validate_edited(lambda d: d["assessments"][0]["references"][0].update(evidence="evidence/../outside.md"))
        expect(v.returncode == 1 and "lies outside evidence/" in v.stdout, "validate_review.py rejects evidence outside evidence/")
        (sub / "outside.md").unlink()
        rv3b.write()
    else:
        print("skip validate_review.py: no schema found")
    ls = subprocess.run([sys.executable, str(HERE / "tools" / "list_claims.py"), str(root)], capture_output=True, text=True)
    expect(ls.returncode == 0 and "2 stated claim(s)" in ls.stdout and "C003" not in ls.stdout, "list_claims.py lists the stated claims only")
    # the installer: lib copied with VERSION and SESSION; --keep-session keeps the session start
    (sub / "lib" / "SESSION").write_text("2000-01-01T00:00:00+0000\n")
    inst = subprocess.run([sys.executable, str(HERE / "tools" / "install_lib.py"), str(root), "--keep-session"], capture_output=True, text=True)
    expect(inst.returncode == 0 and (sub / "lib" / "review_result.py").read_bytes() == (HERE / "lib" / "review_result.py").read_bytes()
           and (sub / "lib" / "SESSION").read_text().startswith("2000-01-01"), "install_lib.py copies lib/ and --keep-session keeps SESSION")
    inst = subprocess.run([sys.executable, str(HERE / "tools" / "install_lib.py"), str(root)], capture_output=True, text=True)
    expect(inst.returncode == 0 and not (sub / "lib" / "SESSION").read_text().startswith("2000-01-01")
           and (sub / "lib" / "VERSION").read_text().split()[0] != "abc1234",
           "install_lib.py writes a new SESSION and records the commit in VERSION")

print(f"{failed} expectation(s) failed")
sys.exit(1 if failed else 0)
