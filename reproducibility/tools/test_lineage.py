#!/usr/bin/env python3
"""Self-test of lib/lineage.py on a synthetic workspace. Ends with `N expectation(s) failed`.

Each expectation's text names the kind of error the check would catch.
"""
import hashlib
import sys
import tempfile
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "lib"))
import lineage as ln  # noqa: E402

failed = 0


def expect(cond, what):
    global failed
    print(("ok   " if cond else "FAIL ") + what)
    failed += 0 if cond else 1


def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()


with tempfile.TemporaryDirectory() as tmp:
    ws = Path(tmp) / "workspace"
    (ws / "scripts" / "lib").mkdir(parents=True)
    (ws / "scripts" / "01_a.R").write_text("a\n")
    (ws / "scripts" / "lib" / "contract.R").write_text("c\n")
    src = Path(tmp) / "dataset"
    src.mkdir()
    (src / "reads.txt").write_text("r\n")
    (ws / "data").symlink_to(src)
    (ws / "sources.yaml").write_text(f"files:\n- sha256: {sha('r' + chr(10))}\n")
    a1 = ws / "artifacts" / "A01_x"
    a2 = ws / "artifacts" / "A02_y"
    for d in (a1, a2):
        d.mkdir(parents=True)
    (a1 / "data.tsv").write_text("x\n")
    (a1 / "manifest.yaml").write_text(yaml.safe_dump({
        "inputs": [{"path": "../../data/reads.txt", "sha256": sha("r\n")},
                   {"path": "../../data/passed.txt", "sha256": sha("p\n")}],
        "output": {"path": "data.tsv", "sha256": sha("x\n")}}))
    m2 = {"inputs": [{"artifact_id": "A01", "path": "../A01_x/data.tsv", "sha256": sha("x\n")},
                     {"artifact_id": "A01", "path": "../A01_x/manifest.yaml",
                      "sha256": ln.sha256_file(a1 / "manifest.yaml")},
                     {"artifact_id": "A01", "path": "../../data/passed.txt", "sha256": sha("p\n")},
                     {"artifact_id": "A01", "path": "../A01_x/gone.tsv", "sha256": sha("g\n")}],
          "generated_by": {"script": "../../scripts/01_a.R",
                           "code": {"script_sha256": sha("a\n"),
                                    "sourced": [{"path": "lib/contract.R", "sha256": sha("old\n")}]},
                           "image": {"name": "agent_r", "version": "0.1.14", "software_sha256": "s1"}}}
    (src / "passed.txt").write_text("p\n")

    code = ln.code_record(m2, ws / "scripts")
    expect(code[0]["recorded"] == code[0]["actual"], "code_record: a script whose text is the recorded one reads as equal")
    expect(code[1]["file"] == "lib/contract.R" and code[1]["actual"] != code[1]["recorded"],
           "code_record: a sourced helper edited after the run is caught, not only the main script")
    expect(ln.code_record({"generated_by": {"script": "../../scripts/09_none.R", "code": {"script_sha256": "x"}}},
                          ws / "scripts")[0]["actual"] is None, "code_record: a recorded script missing from disk reads as absent")

    lock = {"image": {"name": "agent_r", "version": "0.1.15", "software_sha256": "s1"}}
    expect(ln.image_record(m2, lock)[0] == "same_software", "image_record: a new image version with the same software is not a difference")
    expect(ln.image_record(m2, {"image": {"software_sha256": "s2"}})[0] == "different_software", "image_record: different software is caught")
    expect(ln.image_record({"generated_by": {"image": {"name": "agent_r"}}}, lock)[0] == "no_software_record", "image_record: an image without a software record is told apart")
    expect(ln.image_record({"generated_by": {}}, lock)[0] == "no_image_record", "image_record: a manifest naming no image at all is caught")

    g = ln.input_lineage(m2, a2, ws)
    a01 = {r["path"]: r for r in g["A01"]}
    expect(a01["../A01_x/data.tsv"]["listed_output"] is True, "input_lineage: an input the upstream lists as its output passes")
    expect(a01["../A01_x/manifest.yaml"]["is_manifest"] is True, "input_lineage: an upstream manifest declared as input is recognised")
    r = a01["../../data/passed.txt"]
    expect(r["listed_output"] is False and r["listed_input"] is True,
           "input_lineage: a file attributed to an upstream that only read it is caught as not its output")
    expect(a01["../A01_x/gone.tsv"]["exists"] is False, "input_lineage: a declared input that no longer resolves is caught")
    g1 = ln.input_lineage(yaml.safe_load((a1 / "manifest.yaml").read_text()), a1, ws)
    d = {r["path"]: r for r in g1["data"]}
    expect(d["../../data/reads.txt"]["listed_output"] is True and d["../../data/passed.txt"]["listed_output"] is False,
           "input_lineage: a source file missing from sources.yaml is caught")
    (ws / "figures" / "F1").mkdir(parents=True)
    f = ln.input_lineage({"sources": [{"artifact_id": "A01", "path": "../../artifacts/A01_x/data.tsv",
                                       "sha256": sha("x\n")}]}, ws / "figures" / "F1", ws)
    expect(f.get("A01", [{}])[0].get("listed_output") is True, "input_lineage: a figure's `sources` is read as its inputs, not skipped")

    expect(ln.readme_difference("Run 2026-10-28T13:24:33+0000 on c0314 at /a/b/c.\nKeep 5.\n",
                                "Run 2026-10-29T01:00:00+0000 on c0401 at /x/y.\nKeep 5.\n") == [],
           "readme_difference: times, hosts and paths do not count as a stated difference")
    expect(ln.readme_difference("Keep libraries above 1M reads.\n", "Keep libraries above 2M reads.\n")[0][0] == 1,
           "readme_difference: a changed threshold in the prose is caught with its line")
    expect(ln.readme_difference("a\n", "a\nb\n") == [(2, None, "b")], "readme_difference: an added sentence is caught")
    dm = ln.manifest_difference({"created_at": "t1", "operation": {"steps": [{"parameters": {"depth": 1}}]}},
                                {"created_at": "t2", "operation": {"steps": [{"parameters": {"depth": 2}}]}})
    expect(dm == [("operation.steps[0].parameters.depth", 1, 2)], "manifest_difference: a changed parameter is caught by key; run metadata is not")

extra = {"output": {"path": "data.tsv", "sha256": "a"}, "additional_outputs": [{"path": "shift.tsv", "sha256": "b"}]}
expect([o["path"] for o in ln.declared_outputs(extra)] == ["data.tsv", "shift.tsv"],
       "declared_outputs: an output declared under additional_outputs is not passed over")
sys.path.insert(0, str(HERE / "tools"))
import compare_outputs  # noqa: E402
expect([o["path"] for o in compare_outputs.outputs(extra)] == ["data.tsv", "shift.tsv"],
       "compare_outputs.outputs: an output under additional_outputs is compared, not skipped")
pa = b"<< /CreationDate (D:20261028120000) /ModDate (D:20261028120000) /Producer (R 4.4) >>\nstream x"
pb = b"<< /CreationDate (D:20261029010101) /ModDate (D:20261029010101) /Producer (R 4.4) >>\nstream x"
expect(ln.strip_pdf_stamps(pa) == ln.strip_pdf_stamps(pb), "strip_pdf_stamps: two renders differing only in their stamped times compare equal")
expect(ln.strip_pdf_stamps(pa) != ln.strip_pdf_stamps(pb.replace(b"stream x", b"stream y")),
       "strip_pdf_stamps: a difference in the drawing itself is still caught")

print(f"{failed} expectation(s) failed")
sys.exit(1 if failed else 0)
