#!/usr/bin/env python3
"""Self-test of lib/repro_result.py, tools/compare_outputs.py and tools/list_subjects.py
on a synthetic project and a clone of it.

Builds a small project repository (a script, one artifact with its manifest and a
characterization table, one figure), clones it, regenerates the clone's outputs
with one byte-identical and one differing file, runs the comparison, writes a
PROJECT result and an artifact result with the rerun block, checks archiving on
rewrite, validates against the contract schema when one can be found, and runs the
subject lister. `lib/compare_rds.R` is exercised only where Rscript exists (the
agent's image); here it is checked to parse as R by a syntax-only run when Rscript
is present, else skipped. Ends with `N expectation(s) failed`.

A test that pins a fault is shown red first (D-58): `--lib <dir>` runs this file against
another checkout's `lib/` (a past commit in a temporary directory), and the test's
docstring records what failed there.
"""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parents[1]
LIB = Path(sys.argv[sys.argv.index("--lib") + 1]).resolve() if "--lib" in sys.argv else HERE / "lib"
sys.path.insert(0, str(LIB))
import repro_result as pr  # noqa: E402

failed = 0

# Most of this suite reads the pinned contract: its catalog, its result schema and its
# subject identity tool. An auditor's session has it at /contract; a session elsewhere
# points at a released version with REPRO_CONTRACT_DIR. Said here, because the first check
# that needed it used to end the run with a traceback and no count.
if not any((d / "audit_contract.md").is_file() or (d / "contract" / "audit_contract.md").is_file()
           for d in pr.contract_dirs()):
    sys.exit("this suite reads the pinned contract, and none is reachable: no audit_contract.md "
             "under " + ", ".join(str(d) for d in pr.contract_dirs()) +
             ". In a session it is at /contract; elsewhere set REPRO_CONTRACT_DIR to a released "
             "contract version's folder.")


def expect(cond, what):
    global failed
    print(("ok   " if cond else "FAIL ") + what)
    failed += 0 if cond else 1


def sh(*args, cwd=None):
    return subprocess.run(list(args), cwd=cwd, capture_output=True, text=True)


def build(root):
    ws = root / "workspace"
    (ws / "scripts").mkdir(parents=True)
    (ws / "scripts" / "01_make.R").write_text("cat('make')\n")
    (root / "contract.lock.yaml").write_text(yaml.safe_dump({
        "contract": {"version": "v0.1.40", "commit": "0" * 40}, "skills": {"selected": ["writing-style"]},
        "image": {"name": "agent_r", "version": "v0.1.5", "sha256": "2" * 64, "path": "/x/agent_r.sif", "software_sha256": "9" * 64}}))
    a = ws / "artifacts" / "A01_thing"; (a / "characterization").mkdir(parents=True)
    (a / "data.rds").write_bytes(b"object-v1")
    (a / "characterization" / "summary.tsv").write_text("n\t3\n")
    (a / "sets.rds").write_bytes(b"sidecar-v1")
    (a / "manifest.yaml").write_text(yaml.safe_dump({
        "artifact_id": "A01", "name": "thing",
        "generated_by": {"script": "../../scripts/01_make.R", "code": {"script_sha256": pr.sha256_of(ws / "scripts" / "01_make.R")},
                         "image": {"name": "agent_r", "version": "0.1.5", "software_sha256": "9" * 64}},
        "output": {"path": "data.rds", "sha256": pr.sha256_of(a / "data.rds")},
        "sidecars": [{"path": "sets.rds", "sha256": pr.sha256_of(a / "sets.rds")}]}))
    f = ws / "figures" / "F01_plot"; f.mkdir(parents=True)
    (f / "figure.png").write_bytes(b"png-v1")
    (f / "manifest.yaml").write_text(yaml.safe_dump({
        "figure_id": "F01", "name": "plot", "generated_by": {"script": "../../scripts/01_make.R", "code": {"script_sha256": "0" * 64}},
        "outputs": [{"path": "figure.png", "sha256": pr.sha256_of(f / "figure.png")}]}))
    (root / ".gitignore").write_text("*.rds\n*.png\n")
    sh("git", "init", "-q", cwd=root); sh("git", "add", "-A", cwd=root)
    sh("git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "start", cwd=root)
    lib = ws / "audit" / "reproducibility" / "lib"; lib.mkdir(parents=True)
    (lib / "VERSION").write_text("abc1234 clean\n")
    return ws


def check_with_workaround(res, status, observed, workaround, cause=None):
    """`reproduced` with a workaround, or None where the library takes none (the commits before D-60)."""
    try:
        return res.check("reproduced", status, "direct_calculation", claim="the clone's outputs are checksum-equal to production's",
                         checked_by="compare_outputs.py after the documented run command", observed=observed, workaround=workaround, cause=cause)
    except TypeError as e:
        print(f"     Result.check(): {e}")
        return None


def subject_reached_only_by_hand_invocation_is_fail(root, rb):
    """Run Brudno_InVivoCART_2026_2026-09-20_034754, mutation M06 (`instructions_do_not_run`):
    step 23 of `scripts/run_chain.sh` named a script that does not exist, so the documented
    procedure never made A23 and F23. `P-PROJECT-runnable` FAIL said so; the auditor then ran
    `Rscript scripts/23_composition.R` by hand, found the outputs checksum-equal, and wrote
    `P-A23-reproduced` PASS and `P-F23-reproduced` PASS with the hand invocation in the
    observation. Heimdall scored both subjects missed: the truth names them as the ones the
    documented procedure does not reproduce. D-60 made such a subject WARN, cause `declaration`,
    the invocation named in the observation, PROJECT keeping its FAIL; D-64 (run 224439, where
    the WARN still stood one step from the truth's FAIL) makes it FAIL: what the edited step
    makes is evidence for the fix, not of reproduction.

    Red first (2026-09-20): against `lib/` at a3098a8 (the commit the run scored, checked out
    with `git archive` into a temporary directory and run with `--lib`), `Result.check()` took no
    `workaround` (TypeError: unexpected keyword argument) and all three expectations here failed;
    the same at 3149bc2, whose `lib/` is identical. Green with the `workaround` argument.
    """
    invocation = "run_chain.sh step 23 names scripts/23_compositional.R, which does not exist; ran Rscript scripts/23_composition.R by hand"
    res = pr.Result("A01", root, rerun=rb)
    c = check_with_workaround(res, "PASS", "1 output, checksum-equal (both 3f9c...)", invocation)
    expect(c is not None and c["status"] == "FAIL" and c.get("cause") == "declaration",
           "M06/034754: outputs equal only after a hand invocation the instructions did not reach are FAIL, cause declaration (D-64)")
    expect(c is not None and "23_composition.R by hand" in c["observed"] and "checksum-equal" in c["observed"] and c.get("workaround") == invocation,
           "M06/034754: the observation keeps the checksum-equality and names the invocation; the check records the workaround")
    doc = yaml.safe_load(res.write().read_text())
    expect(doc["status"] == "FAIL" and doc["checks"][0]["check_id"] == "P-A01-reproduced", "M06/034754: the subject's result is FAIL")


def subject_reached_only_after_a_script_edit_is_fail(root, rb):
    """Run Brudno_InVivoCART_2026_2026-09-20_054028, mutation M04 (`script_needs_edit`):
    `library(patchwork)` was removed from `14_construct_components.R` and the chain halted at
    `pA | pB`. `P-PROJECT-runnable` FAIL named the halt; the auditor added the line, reran,
    found A14 and F14 byte-equal, and wrote `P-A14-reproduced` PASS and `P-F14-reproduced` PASS
    with the edit in the observation. Heimdall scored both missed and called it architectural.
    D-60 made the edit a WARN, cause `declaration`; D-64 makes it FAIL: byte-equality after the
    edit is the observation, not the verdict; a subject whose outputs still differ after the
    edit keeps its own cause; the workaround belongs to `reproduced` and no other entry.

    Red first (2026-09-20): against `lib/` at 3149bc2 (the commit the run scored, checked out
    with `git archive` into a temporary directory and run with `--lib`), `Result.check()` took no
    `workaround` (TypeError: unexpected keyword argument) and all four expectations here failed;
    the same at a3098a8, whose `lib/` is identical. Green with the `workaround` argument.
    """
    edit = "scripts/14_construct_components.R halts at `pA | pB` (no library(patchwork)); added library(patchwork) at line 12 and reran step 14"
    res = pr.Result("F01", root, rerun=rb)
    c = check_with_workaround(res, "PASS", "2 outputs, byte-equal", edit)
    expect(c is not None and c["status"] == "FAIL" and c.get("cause") == "declaration" and "library(patchwork)" in c["observed"],
           "M04/054028: outputs byte-equal only after a script edit are FAIL, cause declaration, the edit named in the observation (D-64)")
    doc = yaml.safe_load(res.write().read_text())
    expect(doc["status"] == "FAIL" and doc["checks"][0].get("workaround") == edit, "M04/054028: the subject's result is FAIL and records the edit")
    other = pr.Result("F01", root, rerun=rb)
    c = check_with_workaround(other, "FAIL", "figure.png differs at pixel (12, 40)", edit, cause="defect")
    expect(c is not None and c["status"] == "FAIL" and c.get("cause") == "defect" and "library(patchwork)" in c["observed"],
           "M04/054028: a subject that differs even after the edit keeps FAIL and its cause")
    refused = False
    try:
        other.check("script", "PASS", "direct_calculation", claim="x", checked_by="y", observed="z", workaround=edit)
    except (ValueError, TypeError) as e:
        refused = isinstance(e, ValueError)
    expect(refused, "M04/054028: a workaround on an entry other than reproduced is refused")


def compare_rds_handles_infinite_missing_and_named_values(tmp):
    """Self-review, 2026-09-25: values the content stage met nowhere yet but a log fold change,
    a ratio or a named statistic carries. An infinite value on both sides stopped compare_rds.R
    with an R error and no YAML (Inf - Inf is NaN; `if (NA)`), so a wave's first subject would
    fail and the broker cancel the rest. A numeric vector whose names differ was called equal
    (the numeric branch compared dimnames only, and names are not an extra attribute). NaN
    against NA was called equal. A character vector differing only in names was named as
    "0 of 2 elements differ; first at NA". The same for a sparse matrix: an Inf or NA stored on
    both sides at one position was "NA positions differ".

    Red first (2026-09-25): against `lib/` at b0848cd, the Inf pair exited 1 with no
    `content_equal`, the names pair and the NaN pair reported `content_equal: true`, the
    character pair named "0 of 2 elements", and the sparse Inf pair reported
    `content_equal: false`. Green after the fix."""
    rds = LIB / "compare_rds.R"
    r = sh("Rscript", "-e", "suppressPackageStartupMessages(library(Matrix)); "
           f"saveRDS(c(a=1, b=Inf), '{tmp}/i1.rds'); saveRDS(c(a=1+1e-12, b=Inf), '{tmp}/i2.rds'); saveRDS(c(a=1, b=-Inf), '{tmp}/i3.rds'); "
           f"saveRDS(c(a=1, b=2), '{tmp}/n1.rds'); saveRDS(c(x=1, y=2), '{tmp}/n2.rds'); "
           f"saveRDS(c(1, NaN), '{tmp}/q1.rds'); saveRDS(c(1, NA), '{tmp}/q2.rds'); "
           f"saveRDS(c(a='p', b='q'), '{tmp}/c1.rds'); saveRDS(c(x='p', y='q'), '{tmp}/c2.rds'); "
           f"m <- as(Matrix(c(0, 1, 5, Inf), 2, sparse=TRUE), 'generalMatrix'); m[1, 2] <- 0; saveRDS(m, '{tmp}/s1.rds'); saveRDS(m, '{tmp}/s2.rds'); "
           f"m2 <- m; m2[1, 2] <- 2; saveRDS(m2, '{tmp}/s3.rds')")
    if r.returncode != 0:
        print("skip compare_rds.R edge values: " + r.stderr.strip()[-200:])
        return
    run = lambda x, y: sh("Rscript", str(rds), f"{tmp}/{x}.rds", f"{tmp}/{y}.rds")
    r = run("i1", "i2")
    expect(r.returncode == 0 and "content_equal: true" in r.stdout, "compare_rds.R: an infinite value on both sides is equal, not an R error")
    r = run("i1", "i3")
    expect(r.returncode == 0 and "content_equal: false" in r.stdout and "infinite value differs at element 2" in r.stdout, "compare_rds.R: Inf against -Inf is named")
    r = run("n1", "n2")
    expect(r.returncode == 0 and "content_equal: false" in r.stdout and "names differ" in r.stdout, "compare_rds.R: a numeric vector whose names differ is not equal")
    r = run("q1", "q2")
    expect(r.returncode == 0 and "content_equal: false" in r.stdout, "compare_rds.R: NaN against NA is not equal")
    r = run("c1", "c2")
    expect(r.returncode == 0 and "names differ" in r.stdout and "0 of 2" not in r.stdout, "compare_rds.R: a character vector differing only in names says so")
    r = run("s1", "s2")
    expect(r.returncode == 0 and "content_equal: true" in r.stdout, "compare_rds.R: a sparse matrix with the same Inf on both sides is equal")
    r = run("s1", "s3")
    expect(r.returncode == 0 and "content_equal: false" in r.stdout and "row 1, column 2" in r.stdout, "compare_rds.R: a sparse matrix's finite difference beside a stored Inf is named at its row and column")


def result_records_the_three_identity_components(ra):
    """A result records the identity components its audit reads (contract 0.1.43 and later,
    audit_contract.md, "The audit view"): content, execution and declarations for
    reproducibility, and not reasons or narrative. Red at e4fe53d: the lib recorded only the
    whole-subject identity_sha256, so the view compared the subject whole and a README edit
    staled A16 and F16 on 2026-09-29 with their run identity unchanged."""
    tool = Path("/contract/tools/subject_identity.py")
    if not tool.exists() or "--components" not in tool.read_text():
        print("skip identity components: no contract subject_identity.py with --components")
        return
    ident = ra.doc["subjects"][0].get("identity") or {}
    r = sh(sys.executable, str(tool), str(ra.subject_dir), "--components")
    want = {c: h for _, c, h in (line.split() for line in r.stdout.splitlines())
            if c in ("content", "execution", "declarations")}
    expect(set(ident) == {"content", "execution", "declarations"} and ident == want,
           "subject identity: the content, execution and declarations components, as subject_identity.py --components gives them")


CATALOG_DOC = """# Audit Contract

## Catalogs

### Rationale (`R`)

| entry | the question |
|---|---|
| `reason` | not ours |

### Reproducibility (`P`)

On the subject `PROJECT`:

| entry | the question |
|---|---|
| `runnable` | ran as written |
| `clean` | committed |

Per artifact and figure:

| entry | the question |
|---|---|
| `reproduced` | outputs equal |
| `novel-entry` | an entry only this document has |
| `lineage-<input>` | each declared input |

### Transformation fidelity (`T`)

| entry | the question |
|---|---|
| `steps` | not ours |
"""


def catalog_is_read_from_the_pinned_contract(tmp):
    """Meta-Agent inbox 2026-10-09 (REP-M15): the library kept its own copy of the catalog, which went
    stale when contract 0.1.51 added `prose`. The catalog is read from the pinned contract's
    audit_contract.md, "Catalogs", Reproducibility. Red at d6e41f2: an entry only the document has
    (`novel-entry`) was refused and one the document lacks (`script`) accepted, because the library
    ignored the document."""
    cdir = tmp / "catalog_contract"
    (cdir / "contract").mkdir(parents=True)
    (cdir / "contract" / "audit_contract.md").write_text(CATALOG_DOC)
    import os
    old = os.environ.get("REPRO_CONTRACT_DIR")
    os.environ["REPRO_CONTRACT_DIR"] = str(cdir)
    try:
        def builds(subject, entry, input_id=None):
            try:
                return pr.check_id_for(subject, entry, input_id)
            except ValueError:
                return None
        expect(builds("A01", "novel-entry") == "P-A01-novel-entry",
               "the catalog is read from the contract's audit_contract.md: an entry only the document has is accepted")
        expect(builds("A01", "script") is None and builds("A01", "reason") is None and builds("A01", "steps") is None,
               "the catalog is read from the contract's audit_contract.md: an entry it lacks, or another auditor's, is refused")
        expect(builds("A01", "lineage", "A00") == "P-A01-lineage-A00" and builds("A01", "lineage") is None,
               "`lineage-<input>` in the document makes lineage a per-input entry")
        expect(builds("PROJECT", "clean") == "P-PROJECT-clean" and builds("PROJECT", "environment") is None,
               "the PROJECT table is read separately from the per-subject table")
    finally:
        if old is None:
            os.environ.pop("REPRO_CONTRACT_DIR", None)
        else:
            os.environ["REPRO_CONTRACT_DIR"] = old


def project_identity_covers_scripts_in_subdirectories(root, rb):
    """PROJECT's identity covers the scripts in subdirectories of workspace/scripts/ (2026-10-12).

    Brudno moved F17 and F31 into scripts/figures/ and their panels into scripts/panels/, and the
    chain sources scripts/lib/. Result("PROJECT") hashed only workspace/scripts/*'s top-level files,
    so an edit to a panel script left PROJECT's identity (REP-B06) unchanged. Red at 68a7bdc: both
    expectations below failed (the count stayed 1 and the checksum did not move)."""
    sub = Path(root) / "workspace" / "scripts" / "panels"
    sub.mkdir(parents=True, exist_ok=True)
    (sub / "P001_panel.R").write_text("cat('panel')\n")
    before = pr.Result("PROJECT", root, rerun=rb).doc["subjects"][0]
    (sub / "P001_panel.R").write_text("cat('panel, edited')\n")
    after = pr.Result("PROJECT", root, rerun=rb).doc["subjects"][0]
    expect(before["scripts"] == 2, "PROJECT's script count includes a script under scripts/panels/")
    expect(before["sha256"] != after["sha256"], "an edit to a script under scripts/panels/ changes PROJECT's joint checksum")
    shutil.rmtree(sub)


def cite_carries_the_cited_status_and_refuses_a_changed_identity(root):
    """Self-review, 2026-09-25: REP-B05's `cited` check (the cited audit id and the identity in
    the observation, the cited status and cause, the cited result under `evidence`) was written
    by hand in each session's result writer; the 2026-09-25 writer listed `<ID>/superseded/`, a
    directory, as evidence and set the cause on the returned dict after the check. `Result.cite()`
    builds it from the current result. Red first: at b0848cd `Result` has no `cite`."""
    sub = root / "workspace" / "audit" / "reproducibility" / "A01"
    saved = (sub / "audit.yaml").read_text()
    cited = yaml.safe_load(saved)
    cited["status"] = "WARN"
    cited["checks"] = [{"check_id": "P-A01-reproduced", "status": "WARN", "method": "direct_calculation", "description": "x",
                        "cause": "precision"}]
    (sub / "audit.yaml").write_text(yaml.safe_dump(cited, sort_keys=False))
    res = pr.Result("A01", root, rerun=pr.rerun_block(root, clean=True))
    if not hasattr(res, "cite"):
        expect(False, "Result.cite() exists")
        (sub / "audit.yaml").write_text(saved)
        return
    res.doc["audit_id"] += "-cite"  # a later session's id, so write() archives the cited result
    c = res.cite()
    expect(c["check_id"] == "P-A01-cited" and c["status"] == "WARN" and c.get("cause") == "precision",
           "cite(): the cited result's status and cause are carried")
    expect(cited["audit_id"] in c["observed"] and res.doc["subjects"][0]["run_identity"] in c["observed"],
           "cite(): the observation names the cited audit id and the run identity")
    res.write()
    archived = [e for e in c["evidence"] if e.startswith("A01/superseded/")]
    expect(len(archived) == 1 and (sub.parent / archived[0]).exists() and cited["audit_id"] in c["evidence"],
           "cite(): evidence names the file the cited result was archived to, and it exists")
    moved = pr.Result("A01", root, rerun=pr.rerun_block(root, clean=True))
    moved.doc["subjects"][0]["run_identity"] = "0" * 64
    try:
        moved.cite(cited)
        refused = False
    except ValueError:
        refused = True
    expect(refused, "cite(): a changed run identity is refused (rerun and compare instead)")
    (sub / "audit.yaml").write_text(saved)


def a_must_run_entry_not_run_is_not_a_pass(root, rb):
    """The user's decision of 2026-10-30: a result whose must-run entry could not be run
    is NOT_RUN, whatever else passed, and any other NOT_RUN leaves the status to the rest.
    On an artifact that entry is `reproduced`, on the project `runnable`, and on a result
    written without a rerun `cited`.

    Red first: against lib/ before the change, every expectation below that asks for
    NOT_RUN read PASS, which is a result saying the subject reproduced when nothing
    compared it."""
    kw = dict(claim="c", checked_by="b", observed="o")
    sub = pr.Result("A01", root, rerun=rb)
    sub.check("reproduced", "NOT_RUN", "inspection", cause="unmeasurable", **kw)
    sub.check("script", "PASS", "inspection", **kw)
    expect(sub.overall() == "NOT_RUN", "an artifact whose `reproduced` could not be run is NOT_RUN, not PASS")
    sub = pr.Result("A01", root, rerun=rb)
    sub.check("reproduced", "PASS", "direct_calculation", **kw)
    sub.check("prose", "NOT_RUN", "inspection", cause="unmeasurable", **kw)
    expect(sub.overall() == "PASS", "a NOT_RUN outside the must-run entries leaves a reproduced artifact PASS")
    proj = pr.Result("PROJECT", root, rerun=rb)
    proj.check("runnable", "NOT_RUN", "inspection", cause="unmeasurable", **kw)
    proj.check("environment", "PASS", "inspection", **kw)
    expect(proj.overall() == "NOT_RUN", "a project whose documented run could not be followed is NOT_RUN")
    expect(pr.must_run_for("A01", [{"check_id": "P-A01-cited", "status": "PASS"}]) == pr.MUST_RUN_CITED,
           "a result carrying an earlier one forward must have run `cited`")
    expect(pr.entry_of("A01", "P-A01-lineage-A17b") == "lineage" and pr.entry_of("A01", "P-A02-script") is None,
           "entry_of reads the per-input entry and refuses another subject's id")


def project_level_failure_stays_on_project(root, rb):
    """Meta-Agent inbox 2026-10-16: one project-level fault, caught on PROJECT, was repeated as
    a FAIL on 57 subjects whose outputs were all checksum-equal. When the documented procedure
    fails project-wide the verdict stays on PROJECT; a subject's `reproduced` answers only
    whether its output reproduces and names the project-level finding (`project_finding=`).

    Red first (2026-10-16): against `lib/` at f8aa1e9, `Result.check()` took no
    `project_finding` (TypeError) and both subject expectations failed. Green after the change."""
    fault = "README's run command names scripts/run_all.sh, which does not exist; ran scripts/run_chain.sh"
    proj = pr.Result("PROJECT", root, rerun=rb)
    proj.check("runnable", "FAIL", "inspection", claim="the documented instructions run unchanged",
               checked_by="following the README", observed=fault, cause="declaration")
    try:
        sub = pr.Result("A01", root, rerun=rb)
        c = sub.check("reproduced", "PASS", "direct_calculation", claim="the clone's outputs are checksum-equal to production's",
                      checked_by="compare_outputs.py", observed="1 output, checksum-equal", project_finding="P-PROJECT-runnable")
    except TypeError as e:
        print(f"     Result.check(): {e}")
        c = None
    expect(proj.overall() == "FAIL", "project-level fault: PROJECT keeps its FAIL")
    expect(c is not None and c["status"] == "PASS" and "cause" not in c and sub.overall() == "PASS",
           "project-level fault: a subject whose output is checksum-equal is not FAIL for it")
    expect(c is not None and "P-PROJECT-runnable" in c["observed"] and c.get("project_finding") == "P-PROJECT-runnable",
           "project-level fault: the subject's check names the PROJECT finding")


def png(path, rows):
    """A bar chart with one bar per row, so a render one row short differs in its pixels."""
    from PIL import Image, ImageDraw
    im = Image.new("RGB", (40, 20), "white")
    d = ImageDraw.Draw(im)
    for i in range(rows):
        d.rectangle([2 + 6 * i, 4, 6 + 6 * i, 18], fill="black")
    im.save(path)


def a_clone_picture_not_rendered_now_is_not_rerun(tmp):
    """Meta-Agent inbox 2026-10-16: a figure whose picture was an older render, one row short of
    its own data, checksums resealed, was found equal pixel for pixel. The kept clone's tracked
    files are reset to production's HEAD, so the clone's manifest is production's resealed one; the
    clone's picture, left by an earlier rerun made from the shorter data, matched its checksum, the
    step was current, and the comparison read a picture this rerun did not make. compare_outputs.py
    now admits a clone output not written at this commit only when the clone's own record of the
    rerun that made it (`--record`) names the same inputs, code and outputs; otherwise the outcome
    is `not_rerun` and the step is forced.

    Red first (2026-10-16): against tools/ and lib/ at f8aa1e9, `compare()` took no record and gave
    F01's figure.png `checksum_equal` after the reseal. Green after the change."""
    try:
        import PIL  # noqa: F401
    except ImportError:
        print("skip stale picture: no Pillow here")
        return
    from compare_outputs import compare
    import inspect
    prod = tmp / "stale_prod"; ws = prod / "workspace"
    a = ws / "artifacts" / "A01_rows"; f = ws / "figures" / "F01_bars"
    for d in (ws / "scripts", a, f):
        d.mkdir(parents=True)
    (ws / "scripts" / "01_rows.R").write_text("rows\n"); (ws / "scripts" / "02_bars.R").write_text("bars\n")
    (prod / "contract.lock.yaml").write_text(yaml.safe_dump({"contract": {"version": "v0.1.40", "commit": "0" * 40}}))
    (prod / ".gitignore").write_text("*.rds\n*.png\n")
    code = lambda s: {"script": f"../../scripts/{s}", "code": {"script_sha256": pr.sha256_of(ws / "scripts" / s)}}

    def seal(base, rows, picture_rows=None):
        """Write A01 with `rows` and F01 rendered from it (or from `picture_rows`), manifests recording both."""
        (base / "artifacts" / "A01_rows" / "data.rds").write_bytes(f"rows-{rows}".encode())
        png(base / "figures" / "F01_bars" / "figure.png", picture_rows or rows)
        dsha = pr.sha256_of(base / "artifacts" / "A01_rows" / "data.rds")
        stamp = f"{base.parent.name}-{rows}"
        (base / "artifacts" / "A01_rows" / "manifest.yaml").write_text(yaml.safe_dump({
            "artifact_id": "A01", "created_at": stamp, "generated_by": code("01_rows.R"), "output": {"path": "data.rds", "sha256": dsha}}))
        (base / "figures" / "F01_bars" / "manifest.yaml").write_text(yaml.safe_dump({
            "figure_id": "F01", "created_at": stamp, "generated_by": code("02_bars.R"),
            "sources": [{"artifact_id": "A01", "path": "../../artifacts/A01_rows/data.rds", "sha256": dsha}],
            "outputs": [{"path": "figure.png", "sha256": pr.sha256_of(base / "figures" / "F01_bars" / "figure.png")}]}))

    def commit(msg):
        sh("git", "add", "-A", cwd=prod); sh("git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", msg, cwd=prod)

    seal(ws, 3); sh("git", "init", "-q", cwd=prod); commit("three rows")
    clone = tmp / "stale_clone"; sh("git", "clone", "-q", str(prod), str(clone))
    takes_record = "record" in inspect.signature(compare).parameters
    rec = tmp / "stale_record.yaml"
    run = lambda: compare(prod, clone, record=rec) if takes_record else compare(prod, clone)
    seal(clone / "workspace", 3)  # the clone's earlier rerun, from three rows
    first = {r["file"]: r["outcome"] for r in run() if r["subject"] == "F01"}
    expect(first.get("figure.png") == "checksum_equal", "stale picture: a picture the clone rendered at this commit is checksum_equal")
    sh("git", "reset", "-q", "--hard", "HEAD", cwd=clone)  # the next session: tracked files reset, the step current, not rerun (D-52)
    kept = {r["file"]: r["outcome"] for r in run() if r["subject"] == "F01"}
    expect(kept.get("figure.png") == "checksum_equal", "stale picture: an earlier rerun's picture the clone's record matches is still compared (D-52)")
    seal(ws, 4); commit("four rows")
    seal(ws, 4, picture_rows=3); commit("an older render, resealed")  # production's picture one row short, checksums resealed
    sh("git", "fetch", "-q", "origin", cwd=clone); sh("git", "reset", "-q", "--hard", "origin/HEAD", cwd=clone)
    (clone / "workspace" / "artifacts" / "A01_rows" / "data.rds").write_bytes(b"rows-4")  # step 01 reruns
    m = yaml.safe_load((clone / "workspace" / "artifacts" / "A01_rows" / "manifest.yaml").read_text())
    m["created_at"] = "clone-rerun"; (clone / "workspace" / "artifacts" / "A01_rows" / "manifest.yaml").write_text(yaml.safe_dump(m))
    # step 02 is current by production's resealed record: the clone's earlier three-row picture matches it
    second = {(r["subject"], r["file"]): r["outcome"] for r in run()}
    expect(second.get(("A01", "data.rds")) == "checksum_equal", "stale picture: the step the clone reran is compared as before")
    expect(second.get(("F01", "figure.png")) == "not_rerun",
           "stale picture: a picture the clone did not render from the current inputs is not_rerun, not checksum_equal")
    seal(clone / "workspace", 4)  # the forced step renders from the current four rows
    third = {(r["subject"], r["file"]): r["outcome"] for r in run()}
    outcome, _ = compare_image(f / "figure.png", clone / "workspace" / "figures" / "F01_bars" / "figure.png")
    expect(third.get(("F01", "figure.png")) == "differs" and outcome == "differs",
           "stale picture: the freshly rendered clone figure differs from production's in its pixels: not reproduced")


def compare_image(a, b):
    """lib/compare_image.py's compare_images, or a failing outcome when that lib/ lacks it."""
    try:
        from compare_image import compare_images
    except ImportError as e:
        return "missing", f"lib/compare_image.py not importable: {e}"
    return compare_images(a, b)


def a_colour_only_image_difference_is_differs(tmp):
    """Meta-Agent inbox 2026-10-20: the second-stage image comparison took the bounding box
    of an RGBA difference, which Pillow 10 and later reads from the alpha band alone, so two
    opaque images differing in colour came back as "pixels identical". The comparison now
    lives in lib/compare_image.py, which compares the colour bands and the alpha band apart.

    Red first (2026-10-20): against a lib/ whose compare_images was the inbox's defective
    code (RGBA difference, `getbbox()`), 6 expectations failed: the colour-only pair and the
    stale-picture figure came back content_equal, "pixels identical"; the alpha-only pair
    came back differs but without saying which band; the stamped pair named no chunk.
    Green after the change."""
    from PIL import Image, ImageDraw
    a, b, c, d = (tmp / f"img_{k}.png" for k in "abcd")
    base = Image.new("RGB", (40, 30), "white")
    ImageDraw.Draw(base).rectangle([2, 2, 37, 27], fill=(200, 30, 30))
    base.save(a)
    im = base.copy(); ImageDraw.Draw(im).rectangle([10, 5, 19, 14], fill=(30, 30, 200)); im.save(b)
    outcome, detail = compare_image(a, b)
    expect(outcome == "differs", f"image comparison: a colour-only difference is differs, not pixels identical ({outcome}: {detail})")
    expect("bounding box (10, 5, 20, 15)" in detail and "100 of 1200 pixels" in detail and "colour differs, alpha equal" in detail,
           "image comparison: the colour-only difference names its region's box, its 100 pixels and that the colour differs: " + detail)
    expect("largest channel difference 170" in detail, "image comparison: the largest channel difference is 170: " + detail)
    ra = base.convert("RGBA"); ra.save(c)
    rb = ra.copy(); rb.putpixel((3, 4), (200, 30, 30, 128)); rb.save(d)
    outcome, detail = compare_image(c, d)
    expect(outcome == "differs" and "alpha differs, colour equal" in detail and "bounding box (3, 4, 4, 5)" in detail,
           "image comparison: a difference in transparency alone is differs, and says the alpha differs: " + detail)

    from PIL.PngImagePlugin import PngInfo
    info = PngInfo(); info.add_text("date:create", "2026-10-20T01:02:03")
    base.save(d, pnginfo=info)
    outcome, detail = compare_image(a, d)
    expect(outcome == "content_equal" and "tEXt" in detail and "2026-10-20T01:02:03" in detail,
           "image comparison: equal pixels with a stamped time are content_equal and name the stamp chunk: " + detail)


def a_moved_count_in_a_text_table_is_not_a_rounding(tmp):
    """Catches a table comparison that reads every differing number as floating-point noise,
    so a count that moved passes as a precision difference (2026-10-23, the Hess DH82 round,
    where five MHCflurry tables differed in their last digits and the candidate counts beside
    those digits had to be shown unmoved). lib/compare_table.py compares integer cells exactly.

    Red first (2026-10-23): against lib/ at d948c65, which has no compare_table.py, every
    expectation here failed on the import. Green after the change."""
    try:
        from compare_table import compare_tables
    except ImportError as e:
        expect(False, f"lib/compare_table.py importable: {e}")
        return
    a, b, c, d, e = (tmp / f"t_{k}.tsv" for k in "abcde")
    a.write_text("##source=x\nclone\tcalled\taffinity\n9-15\t299\t27.611311171029\nPN62\t239\t25.919120880381\n")
    b.write_text("##source=x\nclone\tcalled\taffinity\n9-15\t299\t27.6113207463755\nPN62\t239\t25.9191118918735\n")
    c.write_text("##source=x\nclone\tcalled\taffinity\n9-15\t300\t27.611311171029\nPN62\t239\t25.919120880381\n")
    d.write_text("##source=y\nclone\tcalled\taffinity\n9-15\t299\t27.611311171029\nPN62\t239\t25.919120880381\n")
    e.write_text("##source=x\nclone\tcalled\taffinity\n9-15\t299\t27.611311171029\n")
    r = compare_tables(a, b)
    expect(r["outcome"] == "numeric_only" and r["numeric_cells_differ"] == 2 and r["largest_relative"]["where"] == "row 3 affinity",
           f"table comparison: last-digit differences are numeric_only, with the largest relative difference located: {r}")
    r = compare_tables(a, c)
    expect(r["outcome"] == "differs" and r["first_text_difference"] == "row 2 called: '299' against '300'",
           f"table comparison: a count that moved is a text difference, never a rounding: {r}")
    r = compare_tables(a, d)
    expect(r["outcome"] == "comment_only" and r["comment_lines_differ"] == [1],
           f"table comparison: equal data under a different header line is comment_only: {r}")
    r = compare_tables(a, e)
    expect(r["outcome"] == "not_comparable" and "3 body rows against 2" in r["first_text_difference"],
           f"table comparison: a missing row is not_comparable: {r}")


def compare_rds_reports_the_largest_difference(tmp):
    """Meta-Agent inbox 2026-10-16: REP-M23 asks for the largest difference, and
    PROJECT/verification/max_diff.R had to compute it by hand. compare_rds.R reports
    `largest_difference: {where, value}` whether or not the content is equal.

    Red first (2026-10-16): against `lib/` at f8aa1e9, the output had no `largest_difference`
    and all three expectations failed. Green after the change."""
    rds = LIB / "compare_rds.R"
    r = sh("Rscript", "-e", "suppressPackageStartupMessages(library(Matrix)); "
           f"saveRDS(list(x=c(1, 2, 3), y=c(5, 6)), '{tmp}/l1.rds'); saveRDS(list(x=c(1, 2 + 3e-10, 3), y=c(5, 6 + 1e-11)), '{tmp}/l2.rds'); "
           f"saveRDS(list(x=c(1, 2, 3.5), y=c(5, 6)), '{tmp}/l3.rds'); "
           f"m <- Matrix(c(0, 1, 0, 2), 2, sparse=TRUE); saveRDS(m, '{tmp}/ls1.rds'); m[2, 2] <- 2 + 4e-9; saveRDS(m, '{tmp}/ls2.rds')")
    if r.returncode != 0:
        print("skip compare_rds.R largest difference: " + r.stderr.strip()[-200:])
        return
    def ld(x, y):
        out = sh("Rscript", str(rds), f"{tmp}/{x}.rds", f"{tmp}/{y}.rds").stdout
        doc = yaml.safe_load(out) or {}
        return doc.get("content_equal"), doc.get("largest_difference") or {}
    eq, d = ld("l1", "l2")
    expect(eq is True and d.get("where") == "object$x" and d.get("value") is not None and abs(float(d["value"]) - 3e-10) < 1e-12 and "element 2" in str(d.get("at", "")),
           "compare_rds.R: largest_difference names where and how large, for content within tolerance")
    eq, d = ld("l1", "l3")
    expect(eq is False and d.get("where") == "object$x" and abs(float(d.get("value", 0)) - 0.5) < 1e-12,
           "compare_rds.R: largest_difference is reported when the content differs too")
    eq, d = ld("ls1", "ls2")
    expect(eq is True and abs(float(d.get("value", 0)) - 4e-9) < 1e-12 and "row 2, column 2" in str(d.get("at", "")),
           "compare_rds.R: largest_difference of a sparse matrix names its row and column")


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp) / "project"; root.mkdir()
    ws = build(root)
    clone = Path(tmp) / "project_rerun_x"
    r = sh("git", "clone", "-q", str(root), str(clone))
    expect(r.returncode == 0 and (clone / "workspace" / "artifacts" / "A01_thing" / "manifest.yaml").exists()
           and not (clone / "workspace" / "artifacts" / "A01_thing" / "data.rds").exists(),
           "a clone holds the manifests and scripts and no data object")
    # the clone "reruns": one output identical, one differing
    (clone / "workspace" / "artifacts" / "A01_thing" / "data.rds").write_bytes(b"object-v1")
    (clone / "workspace" / "artifacts" / "A01_thing" / "characterization").mkdir(exist_ok=True)
    (clone / "workspace" / "artifacts" / "A01_thing" / "characterization" / "summary.tsv").write_text("n\t3\n")
    (clone / "workspace" / "artifacts" / "A01_thing" / "sets.rds").write_bytes(b"sidecar-v2")
    (clone / "workspace" / "figures" / "F01_plot" / "figure.png").write_bytes(b"png-v2")
    for mp in (clone / "workspace").glob("*/*/manifest.yaml"):  # the rerun rewrites the manifests it makes
        m = yaml.safe_load(mp.read_text()); m["created_at"] = "clone-rerun"; mp.write_text(yaml.safe_dump(m))
    sys.path.insert(0, str(HERE / "tools"))
    from compare_outputs import compare  # noqa: E402
    rows = compare(root, clone)
    by = {(r["subject"], r["file"]): r["outcome"] for r in rows}
    expect(by[("A01", "data.rds")] == "checksum_equal" and by[("A01", "characterization/summary.tsv")] == "checksum_equal", "identical clone outputs are checksum_equal, the characterization table included")
    expect(by[("F01", "figure.png")] == "differs", "a differing clone output is 'differs' (content stage decides)")
    expect(by[("A01", "sets.rds")] == "differs", "a sidecar the manifest records is compared against its recorded checksum")
    (clone / "workspace" / "figures" / "F01_plot" / "figure.png").rename(clone / "workspace" / "figures" / "F01_plot" / "figure.gone")
    rows = compare(root, clone)
    expect({(r["subject"], r["file"]): r["outcome"] for r in rows}[("F01", "figure.png")] == "missing", "an output the clone did not produce is 'missing'")
    # rerun block and results
    rb = pr.rerun_block(clone)
    expect(len(rb["commit"]) == 40 and rb["clean"] is False and rb["image"]["name"] == "agent_r", "rerun block: the clone's commit, cleanliness read now (outputs make it dirty) and image")
    rb = pr.rerun_block(clone, clean=True)
    expect(rb["clean"] is True, "rerun block: the cleanliness recorded before the rerun is kept when it is passed")
    res = pr.Result("PROJECT", root, rerun=rb)
    expect(res.doc["subjects"][0]["id"] == "PROJECT" and res.doc["subjects"][0]["scripts"] == 1 and res.doc["audit_id"].startswith("P-PROJECT-"), "PROJECT subject: the scripts' joint checksum, id P-PROJECT-<date>")
    project_identity_covers_scripts_in_subdirectories(root, rb)
    c = res.check("runnable", "WARN", "inspection", claim="the documented instructions run unchanged", checked_by="following run_chain.sh", observed="no run instructions found; ran the script directly", cause="declaration")
    expect(c["check_id"] == "P-PROJECT-runnable", "a check takes the catalog entry and builds P-PROJECT-<entry>")
    out = res.write(); doc = yaml.safe_load(out.read_text())
    expect(doc["status"] == "WARN" and doc["rerun"]["path"] == str(clone) and doc["audit_type"] == "reproducibility", "PROJECT result written with the rerun block")
    ra = pr.Result("A01", root, rerun=rb)
    expect(ra.doc["subjects"][0]["sha256"] == pr.sha256_of(ws / "artifacts" / "A01_thing" / "data.rds"), "artifact subject identified by its output checksum")
    result_records_the_three_identity_components(ra)
    ra.check("reproduced", "PASS", "direct_calculation", claim="the clone's data.rds is checksum-equal to production's", checked_by="compare_outputs.py", observed="checksum_equal")
    c = ra.check("lineage", "PASS", "direct_calculation", input_id="A00", claim="A00 exists with its recorded checksum", checked_by="validate_project.py", observed="present")
    expect(c["check_id"] == "P-A01-lineage-A00", "lineage takes the input id and builds P-<ID>-lineage-<input>")
    # contract 0.1.51 added `prose` to the per-subject catalog; before this, check() refused it
    try:
        c = ra.check("prose", "PASS", "direct_calculation", claim="the regenerated prose says what production's says", checked_by="git diff", observed="stamps only")
        expect(c["check_id"] == "P-A01-prose", "prose is a per-subject catalog entry (contract 0.1.51) and builds P-<ID>-prose")
    except ValueError as e:
        expect(False, f"prose is a per-subject catalog entry (contract 0.1.51): {e}")
    # the catalog is closed: an entry outside it, a PROJECT entry on an artifact, lineage without its
    # input, an input on a per-subject entry, and an entry asked twice are all refused
    refused = 0
    for entry, kw in (("determinism", {}), ("runnable", {}), ("lineage", {}), ("script", {"input_id": "A00"}), ("reproduced", {})):
        try:
            ra.check(entry, "PASS", "inspection", claim="x", checked_by="y", observed="z", **kw)
        except ValueError:
            refused += 1
    expect(refused == 5, "Result.check() refuses an entry outside the catalog, lineage without an input, an input elsewhere, and a repeat")
    ra.write()
    ra2 = pr.Result("A01", root, rerun=rb); ra2.check("reproduced", "PASS", "inspection", claim="x", checked_by="y", observed="z"); ra2.write()
    expect(not (ra2.subject_out / "superseded").exists(), "an interim rewrite of the same audit is not archived")
    (ws / "audit" / "reproducibility" / "lib" / "SESSION").write_text("2999-01-01T00:00:00+0000\n")
    ra3 = pr.Result("A01", root, rerun=rb); ra3.check("reproduced", "PASS", "inspection", claim="x", checked_by="y", observed="z"); ra3.write()
    expect(ra3.doc["audit_id"].endswith("-2") and any((ra3.subject_out / "superseded").glob("*.yaml")), "an earlier audit of the same day is archived and the id takes a run suffix")
    schema = Path("/contract/schemas/audit-result.schema.yaml")
    if not schema.exists():
        alt = sorted(Path("/managed/agent_resources/contracts/versions").glob("*/schemas/audit-result.schema.yaml"))
        schema = alt[-1] if alt else schema
    if schema.exists():
        v = sh(sys.executable, str(HERE / "tools" / "validate_result.py"), str(ws / "audit" / "reproducibility"), "--schema", str(schema))
        expect(v.returncode == 0, "validate_result.py accepts both results against the schema: " + (v.stdout + v.stderr).strip()[-200:])
        # a result written under 0.1.40 with an id outside the catalog is rejected; one written under an
        # earlier contract keeps its numbered ids (audit_contract.md, "Catalogs")
        a01 = ws / "audit" / "reproducibility" / "A01" / "audit.yaml"
        good = a01.read_text()
        bad = yaml.safe_load(good); bad["checks"][0]["check_id"] = "P-A01-001"; a01.write_text(yaml.safe_dump(bad, sort_keys=False))
        v = sh(sys.executable, str(HERE / "tools" / "validate_result.py"), str(ws / "audit" / "reproducibility"), "--schema", str(schema))
        expect(v.returncode == 1 and "P-A01-001" in v.stdout and "not in the catalog" in v.stdout, "validate_result.py rejects a check id whose entry is not in the catalog")
        bad["contract"]["version"] = "v0.1.38"; a01.write_text(yaml.safe_dump(bad, sort_keys=False))
        v = sh(sys.executable, str(HERE / "tools" / "validate_result.py"), str(ws / "audit" / "reproducibility"), "--schema", str(schema))
        expect(v.returncode == 0, "validate_result.py keeps the numbered ids of a result written before the catalogs (contract < 0.1.40)")
        bad["contract"]["version"] = "v0.1.40"; bad["checks"][0]["check_id"] = "P-A01-reproduced"; bad["checks"].append(dict(bad["checks"][0])); a01.write_text(yaml.safe_dump(bad, sort_keys=False))
        v = sh(sys.executable, str(HERE / "tools" / "validate_result.py"), str(ws / "audit" / "reproducibility"), "--schema", str(schema))
        expect(v.returncode == 1 and "asked twice" in v.stdout, "validate_result.py rejects an entry asked twice of one subject")
        a01.write_text(good)
    else:
        print("skip validate_result.py: no schema found")
    ls = sh(sys.executable, str(HERE / "tools" / "list_subjects.py"), str(root))
    expect(ls.returncode == 0 and "PROJECT  HEAD" in ls.stdout and "same" in ls.stdout and "CHANGED" in ls.stdout, "list_subjects.py: PROJECT line, recorded script same for A01 and changed for F01")
    a01_line = next(l for l in ls.stdout.splitlines() if l.startswith("A01 "))
    expect(a01_line.rstrip().endswith("PASS") and "0 rewritten" in ls.stdout, "list_subjects.py: A01's result is current while its output and manifest are unchanged")
    mp = ws / "artifacts" / "A01_thing" / "manifest.yaml"
    m = yaml.safe_load(mp.read_text()); m["created_at"] = "2999-01-02T00:00:00+0000"; mp.write_text(yaml.safe_dump(m))
    ls = sh(sys.executable, str(HERE / "tools" / "list_subjects.py"), str(root))
    a01_line = next(l for l in ls.stdout.splitlines() if l.startswith("A01 "))
    expect(a01_line.rstrip().endswith("PASS=") and "1 rewritten" in ls.stdout and "1 of them marked =" in ls.stdout,
           "list_subjects.py: a manifest rewritten after the result with the same run identity is marked = (cite, do not rerun)")
    expect(yaml.safe_load((ws / "audit" / "reproducibility" / "A01" / "audit.yaml").read_text())["subjects"][0]["run_identity"] == pr.run_identity(m),
           "the result records the run identity, and a changed created_at does not change it")
    cite_carries_the_cited_status_and_refuses_a_changed_identity(root)
    m2 = dict(m); m2["generated_by"] = dict(m["generated_by"]); m2["generated_by"]["code"] = {"script_sha256": "f" * 64}
    expect(pr.run_identity(m2) != pr.run_identity(m), "a changed script checksum changes the run identity")
    mp.write_text(yaml.safe_dump(m2))
    ls = sh(sys.executable, str(HERE / "tools" / "list_subjects.py"), str(root))
    a01_line = next(l for l in ls.stdout.splitlines() if l.startswith("A01 "))
    expect(a01_line.rstrip().endswith("PASS*"), "list_subjects.py: a rewritten manifest with a new identity is marked * (rerun)")
    mp.write_text(yaml.safe_dump(m))
    subject_reached_only_by_hand_invocation_is_fail(root, rb)
    subject_reached_only_after_a_script_edit_is_fail(root, rb)
    catalog_is_read_from_the_pinned_contract(root.parent)
    project_level_failure_stays_on_project(root, rb)
    a_must_run_entry_not_run_is_not_a_pass(root, rb)
    a_clone_picture_not_rendered_now_is_not_rerun(Path(tmp))
    a_colour_only_image_difference_is_differs(Path(tmp))
    a_moved_count_in_a_text_table_is_not_a_rounding(Path(tmp))
    if schema.exists():
        v = sh(sys.executable, str(HERE / "tools" / "validate_result.py"), str(ws / "audit" / "reproducibility"), "--schema", str(schema))
        expect(v.returncode == 0, "validate_result.py accepts the FAIL results a workaround leaves: " + (v.stdout + v.stderr).strip()[-200:])
        f01 = ws / "audit" / "reproducibility" / "F01" / "audit.yaml"
        forged = yaml.safe_load(f01.read_text())
        forged["checks"] = forged["checks"] or [{"check_id": "P-F01-reproduced", "status": "PASS", "method": "inspection", "description": "x", "workaround": "y"}]
        for forged_status in ("PASS", "WARN"):
            forged["checks"][0]["status"] = forged_status; f01.write_text(yaml.safe_dump(forged, sort_keys=False))
            v = sh(sys.executable, str(HERE / "tools" / "validate_result.py"), str(ws / "audit" / "reproducibility"), "--schema", str(schema))
            expect(v.returncode == 1 and "workaround" in v.stdout, f"validate_result.py rejects a check that records a workaround and says {forged_status} (D-64)")
    if shutil.which("Rscript"):
        r = sh("Rscript", "-e", f"invisible(parse('{HERE / 'lib' / 'compare_rds.R'}'))")
        expect(r.returncode == 0, "lib/compare_rds.R parses as R: " + r.stderr.strip()[-200:])
        (Path(tmp) / "a.rds").write_bytes(b"")
        r = sh("Rscript", "-e", f"saveRDS(list(x=1:3, y=c(0.5, NA)), '{tmp}/a.rds'); saveRDS(list(x=1:3, y=c(0.5+1e-12, NA)), '{tmp}/b.rds'); saveRDS(list(x=1:3, y=c(0.7, NA)), '{tmp}/c.rds')")
        r1 = sh("Rscript", str(HERE / "lib" / "compare_rds.R"), f"{tmp}/a.rds", f"{tmp}/b.rds")
        r2 = sh("Rscript", str(HERE / "lib" / "compare_rds.R"), f"{tmp}/a.rds", f"{tmp}/c.rds")
        expect(r1.returncode == 0 and "content_equal: true" in r1.stdout, "compare_rds.R: equal within tolerance")
        expect(r2.returncode == 0 and "content_equal: false" in r2.stdout and "object$y" in r2.stdout, "compare_rds.R: names the first differing element; exits 0, a parseable result, not a job failure")
        # A matrix's attributes (a PCA's rotation) and an experiment's metadata() are compared
        # within the tolerance too, and the first leaf beyond it is named.
        r = sh("Rscript", "-e", f"m <- matrix(1:4/10, 2); attr(m, 'percentVar') <- c(0.6, 0.4); saveRDS(m, '{tmp}/m1.rds'); attr(m, 'percentVar') <- c(0.6 + 1e-13, 0.4); saveRDS(m, '{tmp}/m2.rds'); attr(m, 'percentVar') <- c(0.6, 0.5); saveRDS(m, '{tmp}/m3.rds')")
        r1 = sh("Rscript", str(HERE / "lib" / "compare_rds.R"), f"{tmp}/m1.rds", f"{tmp}/m2.rds")
        r2 = sh("Rscript", str(HERE / "lib" / "compare_rds.R"), f"{tmp}/m1.rds", f"{tmp}/m3.rds")
        expect(r1.returncode == 0 and "content_equal: true" in r1.stdout, "compare_rds.R: a matrix attribute within tolerance is equal")
        expect(r2.returncode == 0 and "object attributes$percentVar" in r2.stdout, "compare_rds.R: names the matrix attribute beyond tolerance; exits 0")
        compare_rds_handles_infinite_missing_and_named_values(Path(tmp))
        compare_rds_reports_the_largest_difference(Path(tmp))
        r = sh("Rscript", "-e", f"suppressPackageStartupMessages(library(SingleCellExperiment)); s <- SingleCellExperiment(list(counts=matrix(1:4, 2)), metadata=list(pca=list(pv=c(0.6, 0.4)))); saveRDS(s, '{tmp}/s1.rds'); metadata(s)$pca$pv <- c(0.6 + 1e-13, 0.4); saveRDS(s, '{tmp}/s2.rds'); metadata(s)$pca$pv <- c(0.6, 0.5); saveRDS(s, '{tmp}/s3.rds')")
        if r.returncode == 0:
            r1 = sh("Rscript", str(HERE / "lib" / "compare_rds.R"), f"{tmp}/s1.rds", f"{tmp}/s2.rds")
            r2 = sh("Rscript", str(HERE / "lib" / "compare_rds.R"), f"{tmp}/s1.rds", f"{tmp}/s3.rds")
            expect(r1.returncode == 0 and "content_equal: true" in r1.stdout, "compare_rds.R: metadata within tolerance is equal")
            expect(r2.returncode == 0 and "object metadata$pca$pv" in r2.stdout, "compare_rds.R: names the metadata leaf beyond tolerance; exits 0")
        else:
            print("skip compare_rds.R metadata: SingleCellExperiment not installed here")
    else:
        print("skip compare_rds.R: no Rscript here (the agent's image has it)")

print(f"{failed} expectation(s) failed")
sys.exit(1 if failed else 0)
