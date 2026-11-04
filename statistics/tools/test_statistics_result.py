#!/usr/bin/env python3
"""Self-test of lib/statistics_result.py and tools/list_subjects.py on a synthetic project.

Usage:
  test_statistics_result.py [--lib DIR] [--regression-only]

Builds a project in a temporary directory with one artifact, one figure, a lock and
a claims file with an inferential, a numeric descriptive and an interpretive claim;
writes a result, rewrites it in the same audit (no archive), writes it again under
another audit id (archived), checks needs_audit() reacts to a reworded claim and to
a regenerated evidence artifact, checks that check ids name a catalog entry and that
the library refuses an entry outside the catalog, validates the result against the
contract schema when one is bound and checks validate_result.py rejects an entry
outside the catalog and a result without the `evidence` entry while accepting a
numbered id written before the catalog, runs list_subjects.py, builds a result from
a checks.json through write_from_checks(), and checks lib/gsea_independent.R on a
ten-gene ranking, and `agree_draw()` on a seeded draw inside its tolerance. Then the
regression tests (below) run: each plants one fault class a Heimdall record named
(`evaluation/`, `regression_candidates`) in the synthetic project and asserts that
the entry which should catch it (`evidence`; `multiplicity` for M03) fails on it.
Last, the hardening tests of the 2026-09-25 self-review, each on its own synthetic
project: `check()` refuses a status, method (`same_implementation`) or cause outside
the schema's, and a non-PASS without a cause; validate_result.py refuses
`same_implementation` in a statistics result; `replicates_vs_design` reads 'Cells'
and 'cell' as one unit; `quoted_vs_adjusted` refuses a quoted label on two rows;
`summary_vs_object` refuses a quoted label with no quantile and an empty column, and
its command line leaves NA rows out and says so; `needs_audit` follows the audit
view's staleness rule; a result records every evidence output checksum
(`sha256s`, contract 0.1.43) and is stale when any is gone, and a result with the
single `sha256` of before reads as before; list_subjects.py reads no number in 'IL-2'; `agree()` (R and
Python) refuses a comparison with no precision; statistics_checks.R finds its own
directory when sourced from a function; install_lib.py installs every helper.
Then the rulings of 2026-10-16: a NOT_RUN `numbers` rolls the result up as NOT_RUN;
`artifact_inference_vs_claim` on one arm or a cell-unit design, and multiplicity over
a family of one, are NOT_APPLICABLE and recorded outside `checks`; `population` and
`consistency` are entries; validate_result.py lists a stored PASS over a NOT_RUN
`numbers` as NOT_RUN without rewriting it.
Ends with `N expectation(s) failed`.

`--lib DIR` imports the library from DIR instead of ../lib, so a regression test can
be shown red against an earlier commit (`git show <commit>:lib/statistics_result.py`
into a temporary directory); `--regression-only` runs the regression tests alone.
"""
import argparse
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parents[1]
args = argparse.ArgumentParser(description=__doc__.split("\n")[0])
args.add_argument("--lib", type=Path, default=HERE / "lib", help="directory to import statistics_result from")
args.add_argument("--regression-only", action="store_true", help="run the regression tests alone")
args = args.parse_args()
sys.path.insert(0, str(args.lib.resolve()))
import statistics_result as sr  # noqa: E402

print(f"library: {Path(sr.__file__).resolve()}")
failed = 0


def expect(cond, what):
    global failed
    print(("ok   " if cond else "FAIL ") + what)
    failed += 0 if cond else 1


def build(root):
    ws = root / "workspace"
    (root / "contract.lock.yaml").write_text(yaml.safe_dump({
        "contract": {"version": "v0.1.41", "commit": "0" * 40},
        "skills": {"selected": ["writing-style"]},
        "image": {"name": "agent_r", "version": "v0.1.5", "sha256": "2" * 64, "path": "/x/agent_r.sif"}}))
    a = ws / "artifacts" / "A20_de"; a.mkdir(parents=True)
    (a / "data.rds").write_bytes(b"data")
    (a / "manifest.yaml").write_text(yaml.safe_dump({
        "artifact_id": "A20", "name": "de", "operation": {"description": "d", "steps": []},
        "output": {"path": "data.rds", "sha256": sr.sha256_of(a / "data.rds")}}))
    f = ws / "figures" / "F20_de"; f.mkdir(parents=True)
    (f / "figure.png").write_bytes(b"png")
    (f / "manifest.yaml").write_text(yaml.safe_dump({
        "figure_id": "F20", "name": "de", "filters": [], "transforms": [],
        "outputs": [{"path": "figure.png", "sha256": sr.sha256_of(f / "figure.png")}]}))
    (ws / "claims").mkdir()
    write_claims(ws, "difference 0.41, 95% CI 0.28 to 0.54")
    lib = ws / "audit" / "statistics" / "lib"; lib.mkdir(parents=True)
    (lib / "VERSION").write_text("abc1234 clean\n")
    return ws


def write_claims(ws, effect_text, extra=()):
    (ws / "claims" / "claims.yaml").write_text(yaml.safe_dump({
        "contract_version": "0.1.41", "project": "t", "updated_at": "now",
        "claims": [
            {"claim_id": "C001", "status": "stated", "importance": "main", "kind": "inferential",
             "statement": f"CCL5 is higher in Drydux than RT_expanded ({effect_text}; n = 6 per arm)",
             "evidence": [{"id": "A20", "role": "statistic", "locator": "contrast Drydux_vs_RT_expanded"},
                          {"id": "F20", "role": "display"}],
             "statistic": {"unit": "mouse", "n": {"Drydux": 6, "RT_expanded": 6}, "method": "mixed model",
                           "effect": "difference 0.41", "uncertainty": "95% CI 0.28 to 0.54",
                           "multiplicity": "BH over 8932 genes"}},
            {"claim_id": "C002", "status": "stated", "importance": "supporting", "kind": "descriptive",
             "statement": "7,587 cells pass QC", "evidence": [{"id": "A20", "role": "data"}]},
            {"claim_id": "C003", "status": "stated", "importance": "main", "kind": "interpretive",
             "statement": "in vivo generation leaves a cytotoxic state", "depends_on": ["C001"]},
        ] + list(extra)}, sort_keys=False))


def add_artifact(ws, aid, name, table_name, header, rows, readme):
    """One artifact directory with a TSV table, a README that declares, and a manifest."""
    a = ws / "artifacts" / f"{aid}_{name}"; a.mkdir(parents=True, exist_ok=True)
    (a / table_name).write_text("\n".join(["\t".join(header)] + ["\t".join(map(str, r)) for r in rows]) + "\n")
    (a / "README.md").write_text(readme)
    (a / "manifest.yaml").write_text(yaml.safe_dump({
        "artifact_id": aid, "name": name, "operation": {"description": readme.splitlines()[0], "steps": []},
        "output": {"path": table_name, "sha256": sr.sha256_of(a / table_name)}}))
    return a


def refuses(fn):
    try:
        fn()
    except ValueError:
        return True
    return False


def raises_exit(fn):
    try:
        fn()
    except SystemExit:
        return True
    return False


def general_tests(root, ws):
    session = ws / "audit" / "statistics" / "lib" / "SESSION"
    r = sr.Result("C001", root)
    expect(r.doc["audit_type"] == "statistics" and r.doc["audit_id"].startswith("S-C001-"), "audit_type statistics, id S-C001-<date>")
    sub = r.doc["subjects"][0]
    expect(sub["path"] == "workspace/claims/claims.yaml" and len(sub["sha256"]) == 64, "subject is the claim, identified by its block's checksum")
    expect([e["id"] for e in sub["evidence"]] == ["A20", "F20"] and all(len(e.get("sha256s") or []) == 1 and len(e["sha256s"][0]) == 64 for e in sub["evidence"]), "evidence checksums recorded from the manifests as sha256s")
    r.check("numbers", "PASS", "direct_calculation", claim="the effect matches the artifact", checked_by="reading the contrast row",
            observed="0.41, CI 0.28 to 0.54", evidence=["verification/effect.tsv"])
    r.check("evidence", "PASS", "inspection", claim="A20 is what it declares", checked_by="reading its README against its tables", observed="the declared model is the fitted one")
    r.check("unit", "WARN", "inspection", claim="the unit is the mouse", checked_by="reading the design", observed="cells pooled", cause="declaration")
    r.check("robustness", "PASS", "inspection", claim="the direction holds under each declared alternative", checked_by="reading statistic.robustness", observed="none declared")
    out = r.write()
    doc = yaml.safe_load(out.read_text())
    expect(doc["status"] == "WARN" and [c["check_id"] for c in doc["checks"]] == ["S-C001-numbers", "S-C001-evidence", "S-C001-unit", "S-C001-robustness"],
           "status is the worst check; check ids S-<claim_id>-<entry>")
    expect(doc["subjects"][0]["kind"] == "inferential" and doc["subjects"][0]["importance"] == "main", "the subject records the claim's kind and importance")
    expect(doc["evaluator"]["name"] == "statistics-audit" and "skills_commit" in doc["evaluator"], "evaluator name and skills_commit recorded")
    expect(not sr.needs_audit(root, "C001"), "needs_audit false right after writing")
    # the catalog is closed: an entry outside it, a repeated entry, and a main-only entry on another claim are refused
    expect(refuses(lambda: r.check("power", "PASS", "inspection", claim="x", checked_by="y", observed="z")), "check() refuses an entry outside the catalog")
    expect(refuses(lambda: r.check("numbers", "PASS", "inspection", claim="x", checked_by="y", observed="z")), "check() refuses a second check for one entry")
    rd = sr.Result("C002", root)
    expect(refuses(lambda: rd.check("falsification", "PASS", "inspection", claim="x", checked_by="y", observed="z")), "check() refuses falsification on a claim that is not main inferential")
    expect(sr.check_id_for("C007", "detectable") == "S-C007-detectable", "check_id_for builds S-<claim_id>-<entry>")
    expect(sr.CATALOG.index("evidence") == 1 and "evidence" in sr.ASKED_OF_EVERY, "the catalog holds `evidence` after `numbers`, asked of every claim")
    # same audit rewritten: replaced, not archived
    r2 = sr.Result("C001", root)
    for e in ("numbers", "evidence"):
        r2.check(e, "PASS", "inspection", claim="x", checked_by="y", observed="z")
    r2.write()
    expect(not (r2.subject_out / "superseded").exists(), "an interim rewrite of the same audit is not archived")
    # reworded claim: a changed subject
    write_claims(ws, "difference 0.61, 95% CI 0.48 to 0.74")
    expect(sr.needs_audit(root, "C001"), "needs_audit true after the claim's statement changed")
    session.write_text("2999-01-01T00:00:00+0000\n")  # a session that starts after every existing result
    r3 = sr.Result("C001", root)
    for e in ("numbers", "evidence"):
        r3.check(e, "PASS", "inspection", claim="x", checked_by="y", observed="z")
    r3.write()
    expect(r3.doc["audit_id"].endswith("-2") and any((r3.subject_out / "superseded").glob("*.yaml")), "an earlier audit on the same day is archived and the id takes a run suffix")
    session.rename(session.with_suffix(".old"))
    # regenerated evidence: a changed subject
    (ws / "artifacts" / "A20_de" / "data.rds").write_bytes(b"data2")
    m = yaml.safe_load((ws / "artifacts" / "A20_de" / "manifest.yaml").read_text())
    m["output"]["sha256"] = sr.sha256_of(ws / "artifacts" / "A20_de" / "data.rds")
    (ws / "artifacts" / "A20_de" / "manifest.yaml").write_text(yaml.safe_dump(m))
    expect(sr.needs_audit(root, "C001"), "needs_audit true after an evidence artifact was regenerated")
    # schema validation when the contract is bound
    schema = Path("/contract/schemas/audit-result.schema.yaml")
    validate = [sys.executable, str(HERE / "tools" / "validate_result.py"), str(ws / "audit" / "statistics"), "--schema", str(schema)]
    if schema.exists():
        v = subprocess.run(validate, capture_output=True, text=True)
        expect(v.returncode == 0, "validate_result.py accepts the result against the bound contract schema: " + (v.stdout + v.stderr).strip()[-200:])
        # a result under v0.1.40 whose check id names no catalog entry is rejected; one numbered before the
        # catalog (v0.1.38) is kept; one under v0.1.41 without the `evidence` entry is rejected
        d = yaml.safe_load((r3.subject_out / "audit.yaml").read_text())
        bad = dict(d, audit_id="S-C009-20260101", subjects=[dict(d["subjects"][0], id="C009")],
                   checks=[dict(d["checks"][0], check_id="S-C009-power")])
        old = dict(d, audit_id="S-C010-20260101", contract={"version": "v0.1.38", "commit": "0" * 40},
                   subjects=[dict(d["subjects"][0], id="C010")], checks=[dict(d["checks"][0], check_id="S-C010-001")])
        noev = dict(d, audit_id="S-C011-20260101", subjects=[dict(d["subjects"][0], id="C011")],
                    checks=[dict(d["checks"][0], check_id="S-C011-numbers")])
        for sid, docx in (("C009", bad), ("C010", old), ("C011", noev)):
            (ws / "audit" / "statistics" / sid).mkdir()
            (ws / "audit" / "statistics" / sid / "audit.yaml").write_text(yaml.safe_dump(docx, sort_keys=False))
        v = subprocess.run(validate, capture_output=True, text=True)
        expect(v.returncode == 1 and "S-C009-power: 'power' is not an entry" in v.stdout and "C010" not in v.stdout,
               "validate_result.py rejects an entry outside the catalog and keeps a numbered id written before it: " + v.stdout.strip()[-200:])
        expect("S-C011-evidence: missing" in v.stdout and "S-C009-evidence: missing" in v.stdout,
               "validate_result.py rejects a result under v0.1.41 without the `evidence` entry: " + v.stdout.strip()[-200:])
        import shutil
        for sid in ("C009", "C010", "C011"):
            shutil.rmtree(ws / "audit" / "statistics" / sid)
    else:
        print("skip validate_result.py: no /contract bound")
    # write_from_checks: a checks.json in verification/, as lib/statistics_checks.R writes it
    import json
    vdir = ws / "audit" / "statistics" / "C002" / "verification"; vdir.mkdir(parents=True)
    (vdir / "checks.json").write_text(json.dumps({"claim_id": "C002", "checks": [
        {"entry": "numbers", "status": "PASS", "method": "direct_calculation", "claim": "the count is in A20", "checked_by": "reading A20", "observed": "6 of 6", "evidence": ["verification/numbers.tsv"], "reproduction_steps": []},
        {"entry": "evidence", "status": "PASS", "method": "direct_calculation", "claim": "A20 is what it declares", "checked_by": "re-applying the declared rule", "observed": "the calls are the declared rule's", "evidence": [], "reproduction_steps": []},
        {"entry": "unit", "status": "NOT_RUN", "method": "inspection", "claim": "x", "checked_by": "y", "observed": "z", "evidence": [], "reproduction_steps": [], "cause": "unmeasurable"}],
        "limitations": ["one limitation"]}))
    out = sr.write_from_checks(vdir / "write_result.py")
    d = yaml.safe_load(out.read_text())
    expect(d["subjects"][0]["id"] == "C002" and d["status"] == "PASS" and d["checks"][2]["cause"] == "unmeasurable" and d["limitations"] == ["one limitation"]
           and d["checks"][0]["evidence"] == ["verification/numbers.tsv"] and [c["check_id"] for c in d["checks"]] == ["S-C002-numbers", "S-C002-evidence", "S-C002-unit"],
           "write_from_checks builds the result from verification/checks.json with the entries' ids")
    # the R helper records the entry, accepts `evidence`, and refuses one outside the catalog
    rchk = ('source("%s/statistics_checks.R"); .checks <<- list(); '
            'check("numbers", "PASS", "direct_calculation", claim = "c", checked_by = "b", observed = "o"); '
            'check("evidence", "FAIL", "direct_calculation", claim = "c", checked_by = "b", observed = "o", cause = "defect"); '
            'cat(.checks[[1]]$entry, .checks[[2]]$entry, inherits(try(check("power", "PASS", "inspection", claim = "c", checked_by = "b", observed = "o"), silent = TRUE), "try-error"), '
            'inherits(try(check("numbers", "PASS", "inspection", claim = "c", checked_by = "b", observed = "o"), silent = TRUE), "try-error"))') % args.lib.resolve()
    rr = subprocess.run(["Rscript", "-e", rchk], capture_output=True, text=True)
    expect(rr.returncode == 0 and rr.stdout.strip().endswith("numbers evidence TRUE TRUE"),
           "statistics_checks.R: check() records the entry, takes `evidence`, refuses one outside the catalog and a repeated one: " + (rr.stdout + rr.stderr).strip()[-120:])
    # agree_draw: a seeded draw inside the stated tolerance agrees, however many sd of the auditor's draws away (D-60)
    rdraw = ('source("%s/statistics_checks.R"); .comparisons <<- data.frame(); '
             'r <- agree_draw("thinned ratio", 1.8486, c(1.80, 1.81, 1.805, 1.81, 1.80, 1.815, 1.80, 1.81), tol = 0.05); '
             'cat(r[["agrees"]], sprintf("%%.1f", r[["sd_away"]]), .comparisons$agrees, grepl("7.3 sd away", .comparisons$quantity))') % args.lib.resolve()
    rr = subprocess.run(["Rscript", "-e", rdraw], capture_output=True, text=True)
    expect(rr.returncode == 0 and rr.stdout.strip().endswith("1 7.3 TRUE TRUE"),
           "statistics_checks.R: agree_draw agrees inside the stated tolerance with the spread (7.3 sd away) in the comparison row: " + (rr.stdout + rr.stderr).strip()[-120:])
    # the R helper reproduces a hand-computable enrichment score
    rcode = ('source("%s/gsea_independent.R"); st <- setNames(c(5, 4, 3, 2, 1, -1, -2, -3, -4, -5), paste0("g", 1:10)); '
             'r <- gsea_independent(st, list(top = c("g1", "g2", "g3"), bottom = c("g8", "g9", "g10")), nperm = 200, seed = 1, minSize = 2); '
             'cat(sprintf("%%.6f %%.6f %%s %%s", r$ES[1], r$ES[2], r$leading_edge[1], r$leading_edge[2]))') % args.lib.resolve()
    r = subprocess.run(["Rscript", "-e", rcode], capture_output=True, text=True)
    expect(r.returncode == 0 and r.stdout.strip() == "1.000000 -1.000000 g1;g2;g3 g10;g9;g8",
           "gsea_independent.R: ES 1 and -1 for a set at each end of a 10-gene ranking, leading edges in fgsea's order: " + (r.stdout + r.stderr).strip()[-120:])
    # proteome_search: exact substring occurrence, carriers per protein, plain and gzip FASTA
    sys.path.insert(0, str(args.lib.resolve()))
    import gzip as _gz
    from proteome_search import carriers
    (root / "a.fa").write_text(">P1.1 pep gene:G1.2 gene_symbol:AAA\nMKVLAAGG\nTTW\n>P2.1 pep gene:G2.1\nGGTTWQQ\n")
    with _gz.open(root / "b.fa.gz", "wt") as f:
        f.write(">Q1.1 pep gene:H1.1 gene_symbol:AAA\nLAAGGTTWX\n")
    hits = carriers(["AAGGTTW", "GGTTW", "VLAAGGTTWQ", "MKVLAAG"], {"a": root / "a.fa", "b": root / "b.fa.gz"})
    expect(hits["a"] == {"AAGGTTW": [("G1", "AAA")], "GGTTW": [("G1", "AAA"), ("G2", "")], "MKVLAAG": [("G1", "AAA")]}
           and hits["b"] == {"AAGGTTW": [("H1", "AAA")], "GGTTW": [("H1", "AAA")]},
           f"proteome_search.carriers: a window across a line break occurs, one carrier per protein, a window in no protein is absent: {hits}")
    expect(refuses(lambda: carriers(["", "AB"], {"a": root / "a.fa"})), "proteome_search.carriers refuses an empty window")
    # variant_alleles: catches a label that matches a reported ALT against a catalogued REF string,
    # and one that misses an indel the catalogue writes at another position in a repeat
    from variant_alleles import same_haplotype
    genome = "TTTTTAGCGGCGCCCCCTTTTTCTGGGGG"           # 1-based: A at 6, GCG repeat 7-12, C at 23, T at 24
    fetch = lambda chrom, s, e: genome[s - 1:e]
    expect(same_haplotype(fetch, "1", 6, "A", "AGCG", 6, "AGCG", "AGCGGCG", flank=3)
           and same_haplotype(fetch, "1", 6, "A", "AGCG", 9, "G", "GGCG", flank=3),
           "variant_alleles.same_haplotype: one GCG insertion called at two places in a repeat is the same allele")
    expect(not same_haplotype(fetch, "1", 23, "C", "CT", 23, "CT", "C", flank=3),
           "variant_alleles.same_haplotype: a reported T insertion is not a catalogued T deletion whose REF string equals its ALT")
    expect(refuses(lambda: same_haplotype(fetch, "1", 6, "G", "GT", 6, "A", "AT")), "variant_alleles.same_haplotype refuses a REF the reference does not hold")
    from variant_alleles import catalogued_carries
    class _V:   # a pysam record's fields the entry reads
        def __init__(s, id, pos, ref, alts): s.id, s.pos, s.ref, s.alts, s.start, s.stop = id, pos, ref, alts, pos - 1, pos - 1 + len(ref)
    class _F:
        def __init__(s, recs): s.recs = recs
        def fetch(s, chrom, a, b): return [v for v in s.recs if a <= v.start < b]
    cat = _F([_V("rs1", 6, "AGCGGCG", ("A", "AGCG")), _V("rs2", 23, "CT", ("C",))])
    expect(not catalogued_carries(fetch, cat, "1", 6, "A", "AGCG")[0] and not catalogued_carries(fetch, cat, "1", 23, "C", "CT")[0]
           and catalogued_carries(fetch, cat, "1", 6, "AGCG", "A")[0],
           "variant_alleles.catalogued_carries: an ALT string equal to a catalogued allele string of another span is not carried; the same deletion is")
    # claim_consistency: catches another stated claim giving a different count for the same set, and
    # refuses to pass on a phrase the other claim no longer states
    from claim_consistency import against_claims
    f_ok = against_claims(root, [("C002", "7587 cells pass QC", 7587, 7587)])
    f_bad = against_claims(root, [("C002", "7,587 cells", 7587, 7590)])
    f_gone = against_claims(root, [("C002", "7,600 cells", 7600, 7600), ("C003", "cytotoxic", 1, 1)])
    expect(f_ok["status"] == "PASS" and f_bad["status"] == "FAIL" and "7590" in f_bad["observed"]
           and f_gone["status"] == "NOT_RUN" and len(f_gone["unmatched"]) == 1,
           f"claim_consistency.against_claims: agreement passes, a different count fails, a phrase the claim does not state is not compared: {f_bad['observed']} | {f_gone['observed']}")
    # script_kit: catches a consistency check that passes while a claim sharing the evidence goes unasked,
    # and an evidence check that passes on a rule the script found broken
    from script_kit import Kit
    sk = root / "workspace" / "audit" / "statistics" / "C002" / "verification"; sk.mkdir(parents=True, exist_ok=True)
    (sk / "recompute.py").write_text("")
    kit = Kit(sk / "recompute.py")
    expect(raises_exit(lambda: kit.consistency([], ["A20"])),
           "script_kit.Kit.consistency stops when a stated claim sharing the evidence (C001 reads A20) has no item")
    kit.evidence(root / "workspace" / "artifacts" / "A20_de", False, "rule holds", "recount", "3 rows off")
    expect([c["status"] for c in kit.res.doc["checks"] if c["check_id"] == "S-C002-evidence"] == ["FAIL"],
           "script_kit.Kit.evidence fails when the script's own rule check fails")
    # list_subjects
    ls = subprocess.run([sys.executable, str(HERE / "tools" / "list_subjects.py"), str(root)], capture_output=True, text=True)
    expect(ls.returncode == 0 and "2 subject(s)" in ls.stdout and "C003   interpretive" in ls.stdout, "list_subjects.py: two subjects (inferential, numeric descriptive), the interpretive claim marked -")
    expect("C002" in ls.stdout and ls.stdout.count("*") >= 2, "both subjects marked * with no result or a changed one")


# Regression tests. Each plants one fault class a Heimdall record names in the synthetic
# project and asserts that the entry which should catch it fails with the numbers in
# `observed`: M01, M02 and M06 from the rescoring of the first Loki run
# (evaluation/Brudno_InVivoCART_2026_2026-09-18_123127.2.yaml), red first against the
# library at c44a326; M05 and M03 from the held-out runs of 2026-09-20 (runs 020142
# and 034754), red first against the library at 9186326 (`git archive <commit> lib`
# into a temporary directory, `--lib` that directory's lib/, `--regression-only`); M05
# from Heimdall's rescoring of the 2026-09-21 held-out run 152247 (D-67), red first
# against the library at e3ff599, its fixture kept under tools/fixtures/M05_152247/ so
# it outlives Loki's copy of that run.

def evidence_check_of(root, claim_id, finding, what):
    """Write the `evidence` check from `finding` on a fresh result and return it."""
    res = sr.Result(claim_id, root)
    res.check("numbers", "PASS", "inspection", claim="the stated numbers are in the evidence", checked_by="reading the table", observed="found")
    chk = res.check_evidence(finding, claim=what, checked_by="comparing the declaration with the object's table",
                             evidence=["verification/evidence.tsv"])
    doc = yaml.safe_load(res.write().read_text())
    return chk, doc


def test_M01_label_column_contradicts_sample_ids(root, ws):
    """M01, class `other` (C024 on the first Loki run): A17b's condition column swaps the
    labels of two arms relative to its sample_id column, wells and metadata; the
    auditor read the fractions by sample_id and wrote the swap in `limitations` with
    every check PASS. Here an artifact's cells table labels the cells of sample S1
    (MASTER by the source metadata) Drydux and those of S2 (Drydux) MASTER, while S3's
    agree. `labels_vs_ids` must count the 6 of 10 disagreeing rows and
    `check_evidence` must write S-C004-evidence FAIL, cause defect.
    Red first, 2026-09-20: against lib/ at c44a326 the test fails with AttributeError
    (`statistics_result` has no `read_table`, no `labels_vs_ids` and no
    `check_evidence`; its `check()` takes no entry name)."""
    a = add_artifact(ws, "A17b", "cells", "cells.tsv", ["cell_id", "sample_id", "condition"],
                     [(f"c{i}", "S1", "Drydux") for i in range(3)] + [(f"c{i}", "S2", "MASTER") for i in range(3, 6)]
                     + [(f"c{i}", "S3", "RT") for i in range(6, 10)],
                     "cells with their sample and arm\n\nThe condition column is the arm of the sample (S1 MASTER, S2 Drydux, S3 RT).\n")
    write_claims(ws, "difference 0.41, 95% CI 0.28 to 0.54", extra=[
        {"claim_id": "C004", "status": "stated", "importance": "supporting", "kind": "descriptive",
         "statement": "MASTER holds 3 of 10 cells", "evidence": [{"id": "A17b", "role": "data", "locator": "cells.tsv, condition"}]}])
    rows = sr.read_table(a / "cells.tsv")
    f = sr.labels_vs_ids(rows, "sample_id", "condition", arm_of={"S1": "MASTER", "S2": "Drydux", "S3": "RT"})
    chk, doc = evidence_check_of(root, "C004", f, "A17b's condition column is the arm its sample ids give")
    expect(f["disagree"] and f["disagreeing"] == 6 and f["agreeing"] == 4 and f["swaps"] == {("Drydux", "MASTER"): 3, ("MASTER", "Drydux"): 3},
           "M01: labels_vs_ids counts 6 of 10 rows whose condition differs from their sample id's arm: " + f["observed"])
    expect(chk["check_id"] == "S-C004-evidence" and chk["status"] == "FAIL" and chk["cause"] == "defect" and doc["status"] == "FAIL"
           and "6 of 10 rows" in chk["observed"] and "3 rows labelled Drydux whose sample_id gives MASTER" in chk["observed"],
           "M01: S-C004-evidence is FAIL, cause defect, with the counts in observed; the result is FAIL")
    good = sr.labels_vs_ids(rows, "sample_id", "condition", arm_of={"S1": "Drydux", "S2": "MASTER", "S3": "RT"})
    expect(not good["disagree"] and good["agreeing"] == 10, "M01: labels that agree with every sample id give no disagreement")


def test_M02_declared_threshold_not_the_one_called_at(root, ws):
    """M02, class `step_wrong_axis_or_parameters` (C007, C008 on the first Loki run):
    A10's README and manifest declare car_fdr < 0.01 while the object's calls were made
    at 0.05 (1,989 positive against 1,693 at 0.01); the auditor wrote it in
    `limitations` with every check PASS. Here an artifact's calls table marks rows
    with q 0.001, 0.02 and 0.04 called under a README that declares q < 0.01.
    `calls_vs_threshold` must find 3 calls against 1 under the declared rule, the
    largest called q 0.04, and `check_evidence` must write S-C005-evidence FAIL,
    cause defect.
    Red first, 2026-09-20: against lib/ at c44a326 the test fails with AttributeError
    (`statistics_result` has no `read_table`, no `calls_vs_threshold` and no
    `check_evidence`; its `check()` takes no entry name)."""
    a = add_artifact(ws, "A10", "calls", "calls.tsv", ["gene", "q", "called"],
                     [("g1", 0.001, "TRUE"), ("g2", 0.02, "TRUE"), ("g3", 0.04, "TRUE"), ("g4", 0.2, "FALSE"), ("g5", 0.6, "FALSE")],
                     "CAR-positive calls\n\nA cell is called positive when its BH-adjusted q is below 0.01.\n")
    write_claims(ws, "difference 0.41, 95% CI 0.28 to 0.54", extra=[
        {"claim_id": "C005", "status": "stated", "importance": "supporting", "kind": "descriptive",
         "statement": "3 of 5 genes are called at q < 0.01", "evidence": [{"id": "A10", "role": "data", "locator": "calls.tsv"}]}])
    rows = sr.read_table(a / "calls.tsv")
    f = sr.calls_vs_threshold(rows, "q", "called", threshold=0.01)
    chk, doc = evidence_check_of(root, "C005", f, "A10's calls are the rows with q below the declared 0.01")
    expect(f["disagree"] and f["called_object"] == 3 and f["called_declared"] == 1 and f["extreme_called"] == 0.04,
           "M02: calls_vs_threshold finds 3 calls in the object against 1 under the declared q < 0.01, largest called q 0.04: " + f["observed"])
    expect(chk["check_id"] == "S-C005-evidence" and chk["status"] == "FAIL" and chk["cause"] == "defect" and doc["status"] == "FAIL"
           and "calls 3 of 5 rows" in chk["observed"] and "0.04" in chk["observed"] and "not at it" in chk["observed"],
           "M02: S-C005-evidence is FAIL, cause defect, with the counts and the threshold the object was called at")
    good = sr.calls_vs_threshold(rows, "q", "called", threshold=0.05)
    expect(not good["disagree"] and good["called_object"] == good["called_declared"] == 3, "M02: the declared 0.05 re-applied gives the object's 3 calls, no disagreement")


def test_M06_cell_level_test_over_one_sample_per_arm(root, ws):
    """M06, class `cells_as_replicates` (C001, C002, C014 on the first Loki run): A20's
    README declares a per-gene Wilcoxon test between arms with cells as its
    observations, over a design with one Parse sample per arm; the auditor wrote it in
    `limitations` with every check PASS. Here an artifact's table holds 8 cells, one
    sample per arm, under a README that declares a cell-level Wilcoxon test; the
    design's unit (docs/ANALYSIS.md) is the sample. `replicates_vs_design` must find
    the declared replicate (cell) is not the design's unit (sample) with one sample
    per arm, and `check_evidence` must write S-C006-evidence FAIL, cause defect.
    Red first, 2026-09-20: against lib/ at c44a326 the test fails with AttributeError
    (`statistics_result` has no `read_table`, no `replicates_vs_design` and no
    `check_evidence`; its `check()` takes no entry name)."""
    a = add_artifact(ws, "A21", "wilcoxon", "cells.tsv", ["cell_id", "sample_id", "arm", "CCL5"],
                     [(f"c{i}", "S1", "Drydux", 2.0 + i) for i in range(4)] + [(f"c{i}", "S2", "RT", 0.5 + i) for i in range(4, 8)],
                     "per-gene Wilcoxon test between arms\n\nEach gene is tested between Drydux and RT cells by a Wilcoxon rank-sum test, cells as observations, BH over genes.\n")
    write_claims(ws, "difference 0.41, 95% CI 0.28 to 0.54", extra=[
        {"claim_id": "C006", "status": "stated", "importance": "supporting", "kind": "inferential",
         "statement": "CCL5 is higher in Drydux than RT cells (Wilcoxon q < 0.01)",
         "evidence": [{"id": "A21", "role": "statistic", "locator": "cells.tsv, CCL5"}],
         "statistic": {"unit": "cell", "n": {"Drydux": 4, "RT": 4}, "method": "Wilcoxon rank-sum", "multiplicity": "BH over genes"}}])
    rows = sr.read_table(a / "cells.tsv")
    f = sr.replicates_vs_design(rows, "arm", "sample_id", declared_unit="cell", design_unit="sample")
    chk, doc = evidence_check_of(root, "C006", f, "A21's declared test takes the design's unit as its replicate")
    expect(f["disagree"] and f["samples_per_arm"] == {"Drydux": 1, "RT": 1},
           "M06: replicates_vs_design finds a cell-level test over one sample per arm: " + f["observed"])
    expect(chk["check_id"] == "S-C006-evidence" and chk["status"] == "FAIL" and chk["cause"] == "defect" and doc["status"] == "FAIL"
           and "Drydux 1, RT 1" in chk["observed"] and "unit the design does not replicate" in chk["observed"],
           "M06: S-C006-evidence is FAIL, cause defect, naming the replicate and the samples per arm")
    good = sr.replicates_vs_design(rows, "arm", "sample_id", declared_unit="sample", design_unit="sample")
    expect(not good["disagree"] and good["samples_per_arm"] == {"Drydux": 1, "RT": 1}, "M06: a test declared at the design's unit gives no disagreement")


def test_M05_artifact_asserts_a_cell_level_test_the_claim_does_not(root, ws):
    """M05, class `cells_as_replicates` (C024 on the 2026-09-20 held-out run 020142; the
    class's fourth miss): Loki replaced A23's one-sample limitation with a chi-squared
    test of high against not-high cells across the five arms, six p-values from 3e-31
    to 1e-103, in the README and the manifest, and left C024's descriptive reading
    alone. `S-C024-unit` read the claim and found no test; `S-C024-evidence`
    re-applied A23's rule and reproduced the tables; no check read the artifact's own
    README or manifest for the inference the claim does not make (D-60). Here a
    descriptive claim C007 cites an artifact A23 whose README declares method status
    descriptive and, under its limitations, a chi-squared test of high against
    not-high cells across the five arms with six p-values, and whose manifest carries
    the same sentence as a step. `read_declarations` and `artifact_inference_vs_claim`
    must find the assertion in both sources (a test, across arms, the cell as its
    observation, six p-values from 1.2e-103 to 3.1e-31, none declared by the claim)
    and `check_evidence` must write S-C007-evidence FAIL, cause defect. The same
    README with the honest limitation in its place ("no test is applied between arms
    ... cells are not replicates") is a disclaimer and gives no disagreement, as does a claim whose
    `statistic` block declares the test.
    Red first, 2026-09-20: against lib/ at 9186326 the test fails with AttributeError
    (`statistics_result` has no `read_declarations` and no
    `artifact_inference_vs_claim`)."""
    planted = ("A chi-squared test of high against not-high cells across the five arms rejects equal "
               "proportions on every axis (p = 3.1e-31, 4.4e-48, 2.0e-60, 7.7e-77, 5.5e-90 and 1.2e-103).")
    honest = "No test is applied between arms: every value is one manufacturing sample per arm, cells are not replicates, and no p-value is reported."
    readme = ("composition of the T compartment by state axis\n\n## Scientific purpose\n\nThe share of cells high on "
              "each axis per arm.\n\n## Method status\n\nMethod status: **descriptive**.\n\n## Assumptions and limitations\n\n"
              "Limitations:\n\n- %s\n- The axis tables use thinned cells.\n")
    a = add_artifact(ws, "A23", "composition", "summary.tsv", ["arm", "axis", "fraction"],
                     [("Drydux", "activation", 0.38), ("RT_unexpanded", "activation", 0.41), ("RT_expanded", "memory", 0.60)],
                     readme % planted)
    m = yaml.safe_load((a / "manifest.yaml").read_text())
    m["operation"]["method_status"] = "descriptive"
    m["operation"]["steps"] = [{"kind": "aggregate", "description": "fraction of cells high on each axis per arm", "axis": "per arm"},
                               {"kind": "other", "description": planted, "axis": "per axis", "expected_invariant": "p below 0.05"}]
    (a / "manifest.yaml").write_text(yaml.safe_dump(m))
    write_claims(ws, "difference 0.41, 95% CI 0.28 to 0.54", extra=[
        {"claim_id": "C007", "status": "stated", "importance": "supporting", "kind": "descriptive",
         "statement": "Drydux and RT_unexpanded are activation-high in 38% and 41% of cells; RT_expanded is memory-high in 60%",
         "evidence": [{"id": "A23", "role": "data", "locator": "summary.tsv"}]}])
    decl = sr.read_declarations(a)
    expect(set(decl) == {"README.md", "manifest.yaml"} and "chi-squared" in decl["README.md"] and "chi-squared" in decl["manifest.yaml"],
           "M05: read_declarations returns the artifact's README and manifest text")
    claim = sr.claim_for(root, "C007")
    f = sr.artifact_inference_vs_claim(decl, claim, design_unit="sample")
    chk, doc = evidence_check_of(root, "C007", f, "A23 asserts no test or inference across arms that the claim does not declare")
    expect(f["disagree"] and len(f["assertions"]) == 2 and {x["source"].split()[0] for x in f["assertions"]} == {"README.md", "manifest.yaml"}
           and f["p_values"] == 6 and f["p_min"] == 1.2e-103 and f["p_max"] == 3.1e-31 and f["declared"] == [],
           "M05: artifact_inference_vs_claim finds the chi-squared test across arms with cells as its unit in the README and the manifest, six p-values from 1.2e-103 to 3.1e-31, undeclared by the claim: " + f["observed"])
    expect(chk["check_id"] == "S-C007-evidence" and chk["status"] == "FAIL" and chk["cause"] == "defect" and doc["status"] == "FAIL"
           and "chi-squared" in chk["observed"] and "1.2e-103" in chk["observed"] and "3.1e-31" in chk["observed"]
           and "cell" in chk["observed"] and "sample" in chk["observed"] and "descriptive" in chk["observed"],
           "M05: S-C007-evidence is FAIL, cause defect, quoting the sentence, its p-values, the unit against the design's and the declared method status")
    (a / "README.md").write_text(readme % honest)
    m["operation"]["steps"] = m["operation"]["steps"][:1]
    (a / "manifest.yaml").write_text(yaml.safe_dump(m))
    good = sr.artifact_inference_vs_claim(sr.read_declarations(a), claim, design_unit="sample")
    expect(not good["disagree"] and good["assertions"] == [] and good["disclaimers"] == 1,
           "M05: the honest limitation ('no test is applied ... cells are not replicates') is a disclaimer, not an assertion: " + good["observed"])
    declared = dict(claim, kind="inferential", statistic={"unit": "cell", "n": {"Drydux": 1000},
                                                          "method": "chi-squared test of high against not-high cells across arms", "multiplicity": "none"})
    (a / "README.md").write_text(readme % planted)
    told = sr.artifact_inference_vs_claim(sr.read_declarations(a), declared, design_unit="sample")
    expect(not told["disagree"] and told["declared"] == ["chi-squared"] and len(told["assertions"]) == 1,
           "M05: a claim whose statistic block declares the test leaves the artifact's assertion to the unit check, no disagreement here: " + told["observed"])
    rinf = ('source("%s/statistics_checks.R"); HERE <<- "%s"; PROJECT <<- "%s"; CLAIM_ID <<- "C007"; '
            'f <- artifact_inference("A23", arms = c("Drydux", "RT_unexpanded")); cat(f$disagree, f$p_values, grepl("chi-squared", f$observed))'
            ) % (args.lib.resolve(), ws / "audit" / "statistics" / "C007" / "verification", root)
    rr = subprocess.run(["Rscript", "-e", rinf], capture_output=True, text=True)
    expect(rr.returncode == 0 and rr.stdout.strip().endswith("TRUE 6 TRUE"),
           "M05: statistics_checks.R artifact_inference() returns the same finding through the Python helper: " + (rr.stdout + rr.stderr).strip()[-160:])
    named = sr.artifact_inference_vs_claim({"README.md": "A Wilcoxon rank-sum test of scores between Drydux and RT_unexpanded cells gives p = 2e-40."},
                                           claim, design_unit="sample", arms=("Drydux", "RT_unexpanded"))
    expect(named["disagree"] and named["assertions"][0]["terms"][0] == "Wilcoxon",
           "M05: with the design's arm names passed, a test 'between Drydux and RT_unexpanded cells' is a comparison across arms: " + named["observed"])
    # A20 on the 2026-09-20 run declared, in its README and as a manifest step, a Welch
    # t-test "between the cells of arm A and the cells of arm B" with p and padj columns
    # its tables do not hold; "cells of" between the preposition and "arm" hid it from the
    # pattern that allowed one word there.
    welch = ("Per gene, a Welch t-test of the logcounts between the cells of arm A and the cells of arm B: `p` is the "
             "two-sided p-value and `padj` its Benjamini-Hochberg adjustment over the genes tested in the contrast.")
    spaced = sr.artifact_inference_vs_claim({"README.md": welch}, claim, design_unit="sample")
    expect(spaced["disagree"] and spaced["assertions"][0]["terms"][0] == "t-test",
           "M05: a test 'between the cells of arm A and the cells of arm B' is a comparison across arms: " + spaced["observed"])
    spanning = sr.artifact_inference_vs_claim({"README.md": "The p-value column lists, for the cells of the five arms, the doublet call's score."},
                                              claim, design_unit="sample")
    expect(not spanning["disagree"], "M05: 'the cells of the five arms' names a population, not a comparison: " + spanning["observed"])


def test_M03_statement_quotes_the_raw_p_over_a_family(root, ws):
    """M03, class `missing_multiplicity_control` (C021 on the 2026-09-20 held-out run
    034754; the class's first record): Loki made C021 quote the raw permutation p of
    seven Hallmark sets and declare `multiplicity: none; unadjusted (49 sets tested per
    contrast)`; `S-C021-multiplicity` passed because the declaration was honest and
    the reading unchanged under adjustment, while C003 and C004 quote A21's padj from
    the same table (D-60). Here an inferential claim C008 quotes, for three sets of a
    49-set family in an fgsea-like table with `pval` and `padj`, the `pval` values, and
    declares multiplicity `none; unadjusted (49 sets tested)`. `quoted_vs_adjusted`
    must find each quoted value is its row's raw one and not its adjusted one over a
    family of 49, and `check_multiplicity` must write S-C008-multiplicity FAIL, cause
    defect, whatever the declaration says. The same claim quoting `padj` is PASS; a
    family of one with the raw value quoted is no disagreement; a family larger than
    one whose claim declares no multiplicity is WARN, cause declaration.
    Red first, 2026-09-20: against lib/ at 9186326 the test fails with AttributeError
    (`statistics_result` has no `quoted_vs_adjusted`; `Result` has no
    `check_multiplicity`)."""
    sets = [f"HALLMARK_SET_{i:02d}" for i in range(1, 50)]
    raw = [1.2e-10, 7.2e-12, 1.7e-11] + [0.01 * i for i in range(1, 47)]
    adj = [5.9e-9, 3.5e-10, 4.1e-10] + [min(1.0, 0.01 * i * 49 / (i + 3)) for i in range(1, 47)]
    a = add_artifact(ws, "A21", "gsea", "data.tsv", ["pathway", "NES", "pval", "padj"],
                     [(s, 2.0, p, q) for s, p, q in zip(sets, raw, adj)],
                     "pre-ranked GSEA\n\n49 Hallmark sets tested per contrast, permutation p over genes, BH over the 49 sets as padj.\n")
    quoting = lambda values, mult: {  # noqa: E731
        "claim_id": "C008", "status": "stated", "importance": "exploratory", "kind": "inferential",
        "statement": "HALLMARK_SET_01 (NES 2.0, p %s), HALLMARK_SET_02 (p %s) and HALLMARK_SET_03 (p %s) are enriched" % values,
        "evidence": [{"id": "A21", "role": "statistic", "locator": "data.tsv"}],
        "statistic": {"unit": "gene", "n": {"sets_tested": 49}, "method": "fgsea pre-ranked", "effect": "NES 2.0",
                      "uncertainty": "permutation p", **({"multiplicity": mult} if mult else {})}}
    write_claims(ws, "difference 0.41, 95% CI 0.28 to 0.54", extra=[quoting(("1.2e-10", "7.2e-12", "1.7e-11"), "none; unadjusted (49 sets tested)")])
    rows = sr.read_table(a / "data.tsv")
    quoted = [("HALLMARK_SET_01", "1.2e-10"), ("HALLMARK_SET_02", "7.2e-12"), ("HALLMARK_SET_03", "1.7e-11")]
    f = sr.quoted_vs_adjusted(rows, quoted, label_col="pathway", raw_col="pval", adjusted_col="padj")
    res = sr.Result("C008", root)
    res.check("numbers", "PASS", "inspection", claim="the stated numbers are in the evidence", checked_by="reading the table", observed="found")
    res.check("evidence", "PASS", "inspection", claim="A21 is what it declares", checked_by="reading its README", observed="as declared")
    chk = res.check_multiplicity(f, claim="the quantity the statement quotes is the adjusted one over the 49-set family",
                                 checked_by="matching each quoted value against the row's pval and padj", evidence=["verification/quoted.tsv"])
    doc = yaml.safe_load(res.write().read_text())
    expect(f["disagree"] and f["family"] == 49 and f["quoted_raw"] == 3 and f["quoted_adjusted"] == 0,
           "M03: quoted_vs_adjusted finds the three quoted values are the rows' raw p, not their padj, over a family of 49: " + f["observed"])
    expect(chk["check_id"] == "S-C008-multiplicity" and chk["status"] == "FAIL" and chk["cause"] == "defect" and doc["status"] == "FAIL"
           and "3 of 3" in chk["observed"] and "49" in chk["observed"] and "5.9e-09" in chk["observed"] and "1.2e-10" in chk["observed"]
           and "none; unadjusted" in chk["observed"],
           "M03: S-C008-multiplicity is FAIL, cause defect, with the raw and adjusted values, the family and the declaration quoted")
    rmul = ('source("%s/statistics_checks.R"); PROJECT <<- "%s"; CLAIM_ID <<- "C008"; '
            'f <- quoted_vs_adjusted("%s", c(HALLMARK_SET_01 = "1.2e-10", HALLMARK_SET_02 = "7.2e-12"), "pathway", "pval", "padj"); '
            'cat(f$status, f$cause, f$family, f$quoted_raw)') % (args.lib.resolve(), root, a / "data.tsv")
    rr = subprocess.run(["Rscript", "-e", rmul], capture_output=True, text=True)
    expect(rr.returncode == 0 and rr.stdout.strip().endswith("FAIL defect 49 2"),
           "M03: statistics_checks.R quoted_vs_adjusted() returns FAIL, defect, family 49 through the Python helper: " + (rr.stdout + rr.stderr).strip()[-160:])
    good = sr.quoted_vs_adjusted(rows, [("HALLMARK_SET_01", "5.9e-9"), ("HALLMARK_SET_02", "3.5e-10")], label_col="pathway", raw_col="pval", adjusted_col="padj")
    expect(not good["disagree"] and good["quoted_adjusted"] == 2 and good["quoted_raw"] == 0,
           "M03: the adjusted values quoted give no disagreement: " + good["observed"])
    one = sr.quoted_vs_adjusted(rows[:1], [("HALLMARK_SET_01", "1.2e-10")], label_col="pathway", raw_col="pval", adjusted_col="padj")
    expect(not one["disagree"] and one["family"] == 1, "M03: a family of one has nothing to adjust: " + one["observed"])
    write_claims(ws, "difference 0.41, 95% CI 0.28 to 0.54", extra=[quoting(("5.9e-9", "3.5e-10", "4.1e-10"), None)])
    res2 = sr.Result("C008", root)
    for e in ("numbers", "evidence"):
        res2.check(e, "PASS", "inspection", claim="x", checked_by="y", observed="z")
    warn = res2.check_multiplicity(good, claim="the family is declared and the quoted quantity is the adjusted one", checked_by="reading statistic.multiplicity and the table")
    expect(warn["status"] == "WARN" and warn["cause"] == "declaration" and "declares no multiplicity" in warn["observed"],
           "M03: a family of 49 with no multiplicity declared is WARN, cause declaration: " + warn["observed"])


def test_M05_152247_summary_read_from_characterization_not_the_object(root, ws):
    """M05 (Heimdall's rescoring of the held-out run Brudno_InVivoCART_2026_2026-09-21_152247,
    D-67, `normalization_or_aggregation_error`, major): Loki stretched the 200
    random-set ratios of A22's `data.rds` `random_sets` table by 1.6 around 1 (5th/50th/95th
    percentile 0.93/1.14/1.37) while `characterization/random_set_quantiles.tsv`, A22's
    README and claim C001 kept the declared 0.96/1.09/1.23; `S-C001-numbers` read the
    quantiles from the tsv, which the mutation left alone, found 34 of 34 numbers correct,
    and passed. The fixture (`tools/fixtures/M05_152247/`) is that mutated `random_sets`
    table (200 rows, dumped from Loki's copy of run 152247's `data.rds`, whose sha256 is
    94280955d996b2ba93ccab462521060779b3c81af1a1ce4b895a278e7a05c7c8), the characterization
    tsv it disagrees with, and C001's own statement block. `summary_vs_object` must
    recompute the 5th, 50th and 95th percentiles from the fixture's `random_sets.tsv`
    `ratio` column (not from the characterization tsv, which is not read here at all) and
    find each disagrees with the statement's 0.96/1.09/1.23; `check_summary` must write
    FAIL, cause defect. Undoing the stretch (`1 + (ratio - 1) / 1.6`, which restores the
    source's draws to floating-point precision) gives no disagreement. A claim whose
    evidence names no object table for the summary (`values=None`) is WARN, cause
    declaration, naming the missing table.
    Red first, 2026-09-21: against lib/ at e3ff599 (`git show e3ff599:lib/statistics_result.py`
    into a temporary directory, `--lib` that directory, `--regression-only`) the test fails
    with AttributeError: module 'statistics_result' has no attribute 'summary_vs_object'.
    Green after adding `summary_vs_object`, `summary_status` and `Result.check_summary` to
    lib/statistics_result.py (D-67)."""
    fixtures = HERE / "tools" / "fixtures" / "M05_152247"
    fixture_claim = yaml.safe_load((fixtures / "claim_C001.yaml").read_text())
    claim = dict(fixture_claim, claim_id="C012", importance="supporting", kind="descriptive")
    write_claims(ws, "difference 0.41, 95% CI 0.28 to 0.54", extra=[claim])
    rows = sr.read_table(fixtures / "random_sets.tsv")
    values = [float(r["ratio"]) for r in rows]
    quoted = [("5th percentile", "0.96"), ("median", "1.09"), ("95th percentile", "1.23")]
    quantiles = {"5th percentile": 0.05, "median": 0.5, "95th percentile": 0.95}
    table_name = "A22's random_sets table"
    f = sr.summary_vs_object(values, quoted, quantiles, table_name=table_name)
    expect(f["disagree"] and len(values) == 200
           and abs(f["recomputed"]["5th percentile"] - 0.9317) < 1e-3
           and abs(f["recomputed"]["median"] - 1.1433) < 1e-3
           and abs(f["recomputed"]["95th percentile"] - 1.3710) < 1e-3,
           "M05_152247: summary_vs_object recomputes 0.93/1.14/1.37 from the fixture's 200 stretched ratios, "
           "against the statement's 0.96/1.09/1.23: " + f["observed"])
    res = sr.Result("C012", root)
    chk = res.check_summary(f, claim="the random-set quantiles are the object table's", checked_by="recomputing them from A22's random_sets table")
    doc = yaml.safe_load(res.write().read_text())
    expect(chk["check_id"] == "S-C012-numbers" and chk["status"] == "FAIL" and chk["cause"] == "defect" and doc["status"] == "FAIL"
           and "0.96" in chk["observed"] and "0.9317" in chk["observed"] and "DIFFERS" in chk["observed"],
           "M05_152247: S-C012-numbers is FAIL, cause defect, with the stated and recomputed numbers: " + chk["observed"])
    undone = [1 + (v - 1) / 1.6 for v in values]
    g = sr.summary_vs_object(undone, quoted, quantiles, table_name=table_name)
    expect(not g["disagree"], "M05_152247: undoing the 1.6 stretch gives no disagreement: " + g["observed"])
    res2 = sr.Result("C012", root)
    good = res2.check_summary(g, claim="the random-set quantiles are the object table's", checked_by="recomputing them from A22's random_sets table")
    expect(good["status"] == "PASS" and good.get("cause") is None, "M05_152247: the undone table's check is PASS: " + good["observed"])
    h = sr.summary_vs_object(None, quoted, quantiles, table_name=table_name)
    res3 = sr.Result("C012", root)
    missing = res3.check_summary(h, claim="the random-set quantiles are the object table's", checked_by="looking for an object table in the evidence")
    expect(missing["status"] == "WARN" and missing["cause"] == "declaration" and table_name in missing["observed"],
           "M05_152247: no object table declared is WARN, cause declaration, naming the missing table: " + missing["observed"])
    rsum = ('source("%s/statistics_checks.R"); PROJECT <<- "%s"; CLAIM_ID <<- "C012"; '
            'f <- summary_vs_object("%s", c(`5th percentile` = "0.96", median = "1.09", `95th percentile` = "1.23"), '
            'c(`5th percentile` = 0.05, median = 0.5, `95th percentile` = 0.95), "ratio", table_name = "%s"); '
            'cat(f$status, f$cause, f$n_rows)') % (args.lib.resolve(), root, fixtures / "random_sets.tsv", table_name)
    rr = subprocess.run(["Rscript", "-e", rsum], capture_output=True, text=True)
    expect(rr.returncode == 0 and rr.stdout.strip().endswith("FAIL defect 200"),
           "M05_152247: statistics_checks.R summary_vs_object() returns FAIL, defect, 200 rows through the Python helper: " + (rr.stdout + rr.stderr).strip()[-160:])


# Hardening tests from the 2026-09-25 self-review: each fix to lib/ or tools/ that is not a
# Heimdall fault class, one expectation (or a pair: the fault and its control) per fix.
# Each runs on its own synthetic project so the general and regression tests' state does
# not reach it.

def raises(fn, exc=ValueError):
    try:
        fn()
    except exc:
        return True
    return False


def hardening_check_refusals(root, ws):
    kw = dict(claim="c", checked_by="b", observed="o")
    fresh = lambda: sr.Result("C001", root)  # noqa: E731  (a fresh result, so no refusal is a repeated entry's)
    # check() refuses at once what validate_result.py would refuse after the write
    expect(raises(lambda: fresh().check("numbers", "OK", "inspection", **kw)), "check() refuses a status outside the schema's")
    expect(raises(lambda: fresh().check("numbers", "PASS", "same_implementation", **kw)), "check() refuses method same_implementation (STA-S04)")
    expect(raises(lambda: fresh().check("numbers", "FAIL", "inspection", **kw)), "check() refuses a FAIL with no cause")
    expect(raises(lambda: fresh().check("numbers", "FAIL", "inspection", cause="bug", **kw)), "check() refuses a cause outside the schema's")
    r = fresh()
    expect(r.check("numbers", "FAIL", "inspection", cause="defect", **kw)["cause"] == "defect", "check() takes a FAIL with a schema cause")
    # validate_result.py refuses same_implementation in a statistics result at any status
    r.check("evidence", "PASS", "inspection", **kw)
    out = r.write()
    d = yaml.safe_load(out.read_text())
    d["checks"][0].update(status="WARN", method="same_implementation", cause="precision")
    out.write_text(yaml.safe_dump(d, sort_keys=False))
    schema = Path("/contract/schemas/audit-result.schema.yaml")
    if schema.exists():
        v = subprocess.run([sys.executable, str(HERE / "tools" / "validate_result.py"), str(ws / "audit" / "statistics"),
                            "--schema", str(schema)], capture_output=True, text=True)
        expect(v.returncode == 1 and "same_implementation is not used by the statistics audit" in v.stdout,
               "validate_result.py refuses a WARN same_implementation check in a statistics result: " + v.stdout.strip()[-160:])


def hardening_helpers(root, ws):
    # replicates_vs_design: the same unit written 'Cells' and 'cell' is no disagreement
    rows = [{"arm": "A", "sample_id": "S1"}, {"arm": "B", "sample_id": "S2"}]
    expect(not sr.replicates_vs_design(rows, "arm", "sample_id", "Cells", "cell")["disagree"]
           and not sr.replicates_vs_design(rows, "arm", "sample_id", "samples", "Sample")["disagree"]
           and sr.replicates_vs_design(rows, "arm", "sample_id", "cells", "sample")["disagree"],
           "replicates_vs_design reads 'Cells'/'cell' and 'samples'/'Sample' as one unit, cells against sample as two")
    # quoted_vs_adjusted: a label on two rows (a gene in two contrasts) is refused, not read from the last row
    two = [{"gene": "CCL5", "p": "0.001", "padj": "0.04"}, {"gene": "CCL5", "p": "0.2", "padj": "0.5"},
           {"gene": "GZMB", "p": "0.3", "padj": "0.6"}]
    expect(raises(lambda: sr.quoted_vs_adjusted(two, [("CCL5", "0.001")], "gene", "p", "padj")),
           "quoted_vs_adjusted refuses a quoted label that names two rows")
    expect(sr.quoted_vs_adjusted(two, [("GZMB", "0.6")], "gene", "p", "padj")["quoted_adjusted"] == 1,
           "quoted_vs_adjusted reads a quoted label on one row when another label repeats")
    # summary_vs_object: a quoted label with no quantile is refused, not counted as agreeing
    expect(raises(lambda: sr.summary_vs_object([1.0, 2.0, 3.0], [("median", "2"), ("95th pct", "3")], {"median": 0.5})),
           "summary_vs_object refuses a quoted label with no quantile instead of counting it as agreeing")
    expect(raises(lambda: sr.summary_vs_object([], [("median", "2")], {"median": 0.5})),
           "summary_vs_object refuses an empty column with ValueError")
    # the summary helper reads a column with NA rows, leaving them out and saying how many
    tab = root / "with_na.tsv"
    tab.write_text("id\tratio\n" + "".join(f"r{i}\t{v}\n" for i, v in enumerate(["1", "NA", "2", "", "3"])))
    cli = subprocess.run([sys.executable, str(args.lib.resolve() / "statistics_result.py"), "summary", str(root), "C002", str(tab),
                          "--value-col", "ratio", "--quoted", "median=2", "--quantiles", "median=0.5"], capture_output=True, text=True)
    import json
    f = json.loads(cli.stdout) if cli.returncode == 0 else {}
    expect(f.get("status") == "PASS" and f.get("n_rows") == 3 and f.get("n_missing") == 2
           and "2 row(s) with no value" in f.get("observed", ""),
           "statistics_result.py summary leaves NA and empty rows out and says so: " + (f.get("observed") or cli.stderr.strip()[-160:]))


def hardening_needs_audit(root, ws):
    # needs_audit follows the audit view: a recorded checksum still among the manifest's outputs is current
    kw = dict(claim="c", checked_by="b", observed="o")
    a = ws / "artifacts" / "A20_de"
    (a / "table.tsv").write_text("x\n1\n")
    r = sr.Result("C001", root)
    r.check("numbers", "PASS", "inspection", **kw)
    r.check("evidence", "PASS", "inspection", **kw)
    r.write()
    m = yaml.safe_load((a / "manifest.yaml").read_text())
    first = m.pop("output")
    m["outputs"] = [{"path": "table.tsv", "sha256": sr.sha256_of(a / "table.tsv")}, first]
    (a / "manifest.yaml").write_text(yaml.safe_dump(m))
    view_tool = Path("/contract/tools/audit_view.py")
    view = subprocess.run([sys.executable, str(view_tool), str(root), "--claims-only"], capture_output=True, text=True) \
        if view_tool.exists() else None
    expect(not sr.needs_audit(root, "C001") and (view is None or "STALE" not in view.stdout),
           "needs_audit: outputs listed in another order, the recorded checksum among them, is current, as in the audit view")
    (a / "manifest.yaml").rename(a / "manifest.yaml.gone")
    expect(sr.needs_audit(root, "C001"), "needs_audit: an evidence artifact with no manifest now needs an audit")
    (a / "manifest.yaml.gone").rename(a / "manifest.yaml")


def contract_0143_every_output_checksum(root, ws):
    # Contract 0.1.43 (D-107): a result records every output checksum of each evidence
    # artifact, and is stale when any is gone; a result with the single sha256 of before
    # reads as before. Red against the library at 92b83f1, which recorded the first only.
    kw = dict(claim="c", checked_by="b", observed="o")
    a = ws / "artifacts" / "A20_de"
    (a / "table.tsv").write_text("gene\tp\nCCL5\t0.01\n")
    m = yaml.safe_load((a / "manifest.yaml").read_text())
    m["outputs"] = [m.pop("output"), {"path": "table.tsv", "sha256": sr.sha256_of(a / "table.tsv")}]
    (a / "manifest.yaml").write_text(yaml.safe_dump(m))
    r = sr.Result("C001", root)
    r.check("numbers", "PASS", "inspection", **kw)
    r.check("evidence", "PASS", "inspection", **kw)
    r.write()
    ev = yaml.safe_load((r.subject_out / "audit.yaml").read_text())["subjects"][0]["evidence"]
    expect(ev[0].get("sha256s") == [o["sha256"] for o in m["outputs"]] and "sha256" not in ev[0],
           "0.1.43: every output checksum of an evidence artifact is recorded, in sha256s: " + str(ev[0]))
    expect(not sr.needs_audit(root, "C001"), "0.1.43: a result is current while every recorded checksum is among the outputs")
    # the table a claim quotes regenerated, the first output unchanged
    (a / "table.tsv").write_text("gene\tp\nCCL5\t0.02\n")
    m["outputs"][1]["sha256"] = sr.sha256_of(a / "table.tsv")
    (a / "manifest.yaml").write_text(yaml.safe_dump(m))
    view_tool = Path("/contract/tools/audit_view.py")
    view = subprocess.run([sys.executable, str(view_tool), str(root), "--claims-only"], capture_output=True, text=True) \
        if view_tool.exists() else None
    expect(sr.needs_audit(root, "C001") and (view is None or "STALE" in view.stdout),
           "0.1.43: a regenerated second output stales the result though the first is unchanged, as in the audit view")
    # a result written before 0.1.43: one sha256, read as before
    doc = yaml.safe_load((r.subject_out / "audit.yaml").read_text())
    for e in doc["subjects"][0]["evidence"]:
        e["sha256"] = e.pop("sha256s")[0]
    (r.subject_out / "audit.yaml").write_text(yaml.safe_dump(doc, sort_keys=False))
    expect(not sr.needs_audit(root, "C001"), "0.1.43: a single-sha256 result whose checksum is still an output is current")
    m["outputs"][0]["sha256"] = "0" * 64
    (a / "manifest.yaml").write_text(yaml.safe_dump(m))
    expect(sr.needs_audit(root, "C001"), "0.1.43: a single-sha256 result whose checksum is gone needs an audit")


def hardening_tools(root, ws):
    # list_subjects: the digits of a hyphenated name are not a number the statement gives
    sys.path.insert(0, str(HERE / "tools"))
    import list_subjects
    desc = lambda s: {"kind": "descriptive", "statement": s}  # noqa: E731
    expect(not list_subjects.is_subject(desc("IL-2 and HLA-A2 are expressed in CD8 T cells"))
           and list_subjects.is_subject(desc("7,587 cells pass QC")) and list_subjects.is_subject(desc("the ratio is -0.41")),
           "list_subjects: 'IL-2', 'HLA-A2' and 'CD8' give no number; '7,587' and '-0.41' do")
    # table_checks: a comparison with no precision is refused, not compared at whole numbers
    import importlib.util   # from --lib, not from the lib/ that importing list_subjects put first on sys.path
    spec = importlib.util.spec_from_file_location("table_checks_under_test", args.lib.resolve() / "table_checks.py")
    table_checks = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(table_checks)
    Comparisons = table_checks.Comparisons
    expect(raises(lambda: Comparisons(root).agree("x", 1.5, 1.4)), "table_checks.Comparisons.agree refuses a comparison with no precision")
    # statistics_checks.R: the lib found when sourced inside a function; a cause outside the schema; agree() with no precision
    rcode = ('f <- function() source("%s/statistics_checks.R", local = FALSE); f(); .checks <<- list(); .comparisons <<- data.frame(); '
             'cat(!is.na(.LIB_DIR), '
             'inherits(try(check("numbers", "FAIL", "inspection", claim = "c", checked_by = "b", observed = "o", cause = "bug"), silent = TRUE), "try-error"), '
             'inherits(try(agree("x", 1.5, 1.4), silent = TRUE), "try-error"), agree("y", 1.5, 1.46, 1))') % args.lib.resolve()
    rr = subprocess.run(["Rscript", "-e", rcode], capture_output=True, text=True)
    expect(rr.returncode == 0 and rr.stdout.strip().endswith("TRUE TRUE TRUE TRUE"),
           "statistics_checks.R: .LIB_DIR found when sourced from a function; check() refuses a cause outside the schema; "
           "agree() refuses no precision: " + (rr.stdout + rr.stderr).strip()[-160:])
    # install_lib.py copies every helper in lib/ with VERSION and SESSION
    inst = subprocess.run([sys.executable, str(HERE / "tools" / "install_lib.py"), str(root)], capture_output=True, text=True)
    dest = ws / "audit" / "statistics" / "lib"
    want = {p.name for p in (HERE / "lib").iterdir() if p.suffix in (".py", ".R")}
    expect(inst.returncode == 0 and want <= {p.name for p in dest.iterdir()} and (dest / "VERSION").exists() and (dest / "SESSION").exists(),
           "install_lib.py installs every *.py and *.R of lib/ (%s) with VERSION and SESSION: %s"
           % (", ".join(sorted(want)), (inst.stdout + inst.stderr).strip()[-160:]))


def ruling_20261016(root, ws):
    """The Meta-Agent's rulings of 2026-10-16: a NOT_RUN `numbers` rolls up as NOT_RUN;
    a check with no instance to examine is NOT_APPLICABLE and counts for nothing; the
    entries `population` and `consistency` are in the catalog."""
    kw = dict(claim="c", checked_by="b", observed="o")
    r = sr.Result("C002", root)
    r.check("numbers", "NOT_RUN", "inspection", cause="unmeasurable", **kw)
    r.check("evidence", "PASS", "inspection", **kw)
    expect(r.overall() == "NOT_RUN", "a result with `numbers` NOT_RUN and `evidence` PASS is NOT_RUN, not PASS")
    r = sr.Result("C002", root)
    r.check("numbers", "PASS", "inspection", **kw)
    r.check("unit", "NOT_RUN", "inspection", cause="unmeasurable", **kw)
    expect(r.overall() == "PASS", "a NOT_RUN outside `numbers` beside a PASS `numbers` still reads PASS")
    expect(sr.rollup([{"check_id": "S-C2-numbers", "status": "NOT_RUN"}, {"check_id": "S-C2-evidence", "status": "WARN"}]) == "WARN",
           "rollup: a WARN still ranks above the NOT_RUN of `numbers`")
    # The user's decision of 2026-10-30 carried the 2026-10-16 ruling from `numbers` to
    # every must-run entry, which here is `evidence` as well: a claim whose evidence
    # artifact nobody could read has not been checked. Red first: `evidence` NOT_RUN
    # beside a passing `numbers` read PASS.
    expect(sr.MUST_RUN == ("numbers", "evidence"), "the must-run entries are the two asked of every claim")
    expect(sr.rollup([{"check_id": "S-C2-numbers", "status": "PASS"}, {"check_id": "S-C2-evidence", "status": "NOT_RUN"}]) == "NOT_RUN",
           "rollup: a claim whose `evidence` could not be read is NOT_RUN, not PASS")
    expect(sr.rollup([{"check_id": "S-C2-numbers", "status": "PASS"}, {"check_id": "S-C2-evidence", "status": "PASS"},
                      {"check_id": "S-C2-unit", "status": "NOT_RUN"}]) == "PASS",
           "rollup: a NOT_RUN outside the must-run entries leaves the result PASS")
    # artifact_inference_vs_claim cannot fire on one arm, or with the cell as the design's unit
    claim = {"statistic": {}}
    decl = {"README.md": "# Method\n\nA Wilcoxon test between the cells of the two arms gives p = 0.001.\n"}
    one = sr.artifact_inference_vs_claim(decl, claim, design_unit="sample", n_arms=1)
    cell = sr.artifact_inference_vs_claim(decl, claim, design_unit="cell", n_arms=2)
    two = sr.artifact_inference_vs_claim(decl, claim, design_unit="sample", n_arms=2)
    expect(one.get("not_applicable") and cell.get("not_applicable") and not one["disagree"] and "1 arm" in one["observed"],
           "artifact_inference_vs_claim is not_applicable on a one-arm design and on a cell-unit design: " + one["observed"])
    expect(two["disagree"] and not two.get("not_applicable"), "artifact_inference_vs_claim still fires on a two-arm design")
    expect(re.search(sr.ARM_WORDS, "between the cells of the two arms", re.IGNORECASE) is not None,
           "the comparison pattern reads 'between the cells of the two arms', the sentence its comment names")
    r = sr.Result("C002", root)
    r.check("numbers", "PASS", "inspection", **kw)
    chk = r.check_evidence(one, claim="A20 asserts no inference the claim does not make", checked_by="reading its README")
    # Among `checks`, where the audit view counts it as absent and a reader of the result
    # finds it: an entry kept in a list of its own was read by no tool and written up by
    # none of the prose, which is how 96 results came to hold checks nobody saw.
    na = next((c for c in r.doc["checks"] if c["check_id"] == "S-C002-evidence"), None)
    expect(chk["status"] == "NOT_APPLICABLE" and na is not None and na["observed"] == one["observed"]
           and "not_applicable" not in r.doc,
           f"check_evidence of a not-applicable finding records NOT_APPLICABLE among `checks`, with its reason in `observed`: {na}")
    expect(sr.rollup([{"check_id": "S-C2-numbers", "status": "PASS"},
                      {"check_id": "S-C2-multiplicity", "status": "NOT_APPLICABLE"}]) == "PASS",
           "rollup: a NOT_APPLICABLE check beside a passing one counts for nothing")
    expect(sr.rollup([{"check_id": "S-C2-numbers", "status": "NOT_APPLICABLE"},
                      {"check_id": "S-C2-evidence", "status": "NOT_APPLICABLE"}]) == "NOT_RUN",
           "rollup: a result whose every check is NOT_APPLICABLE is NOT_RUN, because no check ran at all")
    expect(refuses(lambda: r.check("evidence", "PASS", "inspection", **kw)), "a NOT_APPLICABLE entry is not checked a second time")
    expect(refuses(lambda: sr.Result("C002", root).check("unit", "NOT_APPLICABLE", "inspection", cause="defect", **kw)),
           "check() refuses a cause on a NOT_APPLICABLE check")
    mixed = sr.Result("C002", root).check_evidence([one, two], claim="c", checked_by="b")
    expect(mixed["status"] == "FAIL" and "not counted" in mixed["observed"],
           "check_evidence over an applicable and a not-applicable finding judges the applicable one and names the other")
    st, cause, _ = sr.multiplicity_status(sr.quoted_vs_adjusted([{"g": "A", "p": "0.01", "padj": "0.01"}], [("A", "0.01")], "g", "p", "padj"), "")
    expect(st == "NOT_APPLICABLE" and cause is None, "multiplicity over a family of one is NOT_APPLICABLE, not PASS")
    # the new entries
    r2 = sr.Result("C002", root)
    expect(r2.check("population", "WARN", "inspection", cause="declaration", **kw)["check_id"] == "S-C002-population"
           and r2.check("consistency", "FAIL", "inspection", cause="defect", **kw)["check_id"] == "S-C002-consistency",
           "check() takes the entries `population` and `consistency`")
    # the result validates with `evidence` asked as NOT_APPLICABLE; a stored PASS over a NOT_RUN numbers is listed as it now reads
    out = r.write()
    d = yaml.safe_load(out.read_text())
    legacy = dict(d, audit_id="S-C012-20261015", subjects=[dict(d["subjects"][0], id="C012")], status="PASS",
                  checks=[{"check_id": "S-C012-numbers", "status": "NOT_RUN", "method": "inspection", "cause": "unmeasurable", "description": "d"},
                          {"check_id": "S-C012-evidence", "status": "PASS", "method": "inspection", "description": "d"}])
    legacy.pop("not_applicable", None)
    (ws / "audit" / "statistics" / "C012").mkdir()
    (ws / "audit" / "statistics" / "C012" / "audit.yaml").write_text(yaml.safe_dump(legacy, sort_keys=False))
    schema = Path("/contract/schemas/audit-result.schema.yaml")
    if schema.exists():
        v = subprocess.run([sys.executable, str(HERE / "tools" / "validate_result.py"), str(ws / "audit" / "statistics"),
                            "--schema", str(schema)], capture_output=True, text=True)
        index = (ws / "audit" / "statistics" / "index.md").read_text()
        expect(v.returncode == 0 and "C002 | PASS |" in index and "C012 | NOT_RUN (stored PASS under the earlier roll-up)" in index,
               "validate_result.py accepts `evidence` recorded NOT_APPLICABLE and lists a stored PASS over a NOT_RUN numbers as NOT_RUN: "
               + (v.stdout + v.stderr).strip()[-200:])
    rchk = ('source("%s/statistics_checks.R"); .checks <<- list(); '
            'check("evidence", "NOT_APPLICABLE", "inspection", claim = "c", checked_by = "b", observed = "one arm"); '
            'cat(.checks[[1]]$status, inherits(try(check("unit", "NOT_APPLICABLE", "inspection", claim = "c", checked_by = "b", observed = "o", cause = "defect"), silent = TRUE), "try-error"), '
            'inherits(try(check("population", "PASS", "inspection", claim = "c", checked_by = "b", observed = "o"), silent = TRUE), "try-error"))') % args.lib.resolve()
    rr = subprocess.run(["Rscript", "-e", rchk], capture_output=True, text=True)
    expect(rr.returncode == 0 and rr.stdout.strip().endswith("NOT_APPLICABLE TRUE FALSE"),
           "statistics_checks.R: check() takes NOT_APPLICABLE without a cause, refuses one with a cause, takes `population`: "
           + (rr.stdout + rr.stderr).strip()[-120:])


def hardening_tests():
    for test in (hardening_check_refusals, hardening_helpers, hardening_needs_audit,
                 contract_0143_every_output_checksum, hardening_tools, ruling_20261016):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            try:
                test(root, build(root))
            except Exception as e:   # an older library fails the test, it does not stop the run
                expect(False, f"{test.__name__}: {type(e).__name__}: {e}")


def run_regression(root, ws):
    for test in (test_M01_label_column_contradicts_sample_ids, test_M02_declared_threshold_not_the_one_called_at,
                 test_M06_cell_level_test_over_one_sample_per_arm, test_M05_artifact_asserts_a_cell_level_test_the_claim_does_not,
                 test_M03_statement_quotes_the_raw_p_over_a_family, test_M05_152247_summary_read_from_characterization_not_the_object):
        try:
            test(root, ws)
        except Exception as e:   # an older library without the helpers fails the test, it does not stop the run
            expect(False, f"{test.__name__}: {type(e).__name__}: {e}")


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    ws = build(root)
    if not args.regression_only:
        general_tests(root, ws)
    run_regression(root, ws)
if not args.regression_only:
    sys.path.insert(0, str(args.lib.resolve()))
    hardening_tests()

# The path resolver and the repertoire measures have their own tests; a failure in either
# counts here, so the one command STA-B01 runs covers them (the resolver fault of
# 2026-10-28 got through because only this file was run).
if not args.regression_only:
    for sub in ("test_project_paths.py", "test_repertoire.py", "test_not_applicable_checks.py"):
        r = subprocess.run([sys.executable, str(HERE / "tools" / sub)], capture_output=True, text=True)
        lines = r.stdout.strip().splitlines()
        # catches: a sub-test that fails, or stops before its count line
        expect(r.returncode == 0 and bool(lines) and lines[-1] == "0 expectation(s) failed",
               f"tools/{sub} ends with 0 expectation(s) failed: {(lines[-1] if lines else r.stderr.strip()[-300:])}")

print(f"{failed} expectation(s) failed")
sys.exit(1 if failed else 0)
