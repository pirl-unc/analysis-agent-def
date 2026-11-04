#!/usr/bin/env python3
"""Where a check with nothing to examine is written, and what it carries.

    python3 tools/test_not_applicable_checks.py

A NOT_APPLICABLE check goes among the result's `checks`, because a check kept anywhere
else is counted by no audit view and reaches no reader (audit_contract.md, "What each
status means"). These run the Python library alone: tools/test_statistics_result.py
covers the same ground and needs Rscript, which this audit's image has and the
Meta-Agent's has not, so this file is what can be run wherever the library is read.
"""
import pathlib, sys, tempfile, yaml

HERE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "lib"))
import statistics_result as sr

failed = []
def expect(cond, what):
    print(("ok    " if cond else "FAIL  ") + what)
    if not cond:
        failed.append(what)

# The roll-up, which needs no project on disk.
expect(sr.rollup([{"check_id": "S-C1-numbers", "status": "PASS"},
                  {"check_id": "S-C1-multiplicity", "status": "NOT_APPLICABLE"}]) == "PASS",
       "a NOT_APPLICABLE check beside a passing one counts for nothing")
expect(sr.rollup([{"check_id": "S-C1-numbers", "status": "NOT_APPLICABLE"},
                  {"check_id": "S-C1-evidence", "status": "NOT_APPLICABLE"}]) == "NOT_RUN",
       "a result whose every check is NOT_APPLICABLE is NOT_RUN: no check ran at all")
expect(sr.rollup([{"check_id": "S-C1-numbers", "status": "NOT_APPLICABLE"},
                  {"check_id": "S-C1-evidence", "status": "FAIL"}]) == "FAIL",
       "a FAIL beside a NOT_APPLICABLE is still FAIL")

# A result on a fixture project, far enough for check() to write.
tmp = pathlib.Path(tempfile.mkdtemp())
ws = tmp / "workspace"
(ws / "claims").mkdir(parents=True)
(ws / "audit" / "statistics").mkdir(parents=True)
(tmp / "contract.lock.yaml").write_text(yaml.safe_dump(
    {"contract": {"version": "0.1.67", "commit": "deadbee"}}))
(ws / "claims" / "claims.yaml").write_text(yaml.safe_dump({
    "contract_version": "0.1.67", "project": "Fixture", "claims": [
        {"claim_id": "C001", "status": "stated", "importance": "supporting", "kind": "descriptive",
         "short_name": "A fixture claim", "statement": "The fixture holds.", "evidence": []}]}))

r = sr.Result("C001", tmp)
item = r.check("multiplicity", sr.NOT_APPLICABLE, "inspection", claim="the family of tests is declared",
               checked_by="reading the statement", observed="no test is run or quoted")
expect(item in r.doc["checks"] and "not_applicable" not in r.doc,
       "check() writes a NOT_APPLICABLE check among `checks` and keeps no list of its own")
expect(item.get("observed") == "no test is run or quoted" and item.get("expected")
       and item.get("description") and "cause" not in item,
       f"it carries its reason in `observed`, its question in `expected`, a description, and no cause: {item}")
r.check("numbers", "PASS", "inspection", claim="c", checked_by="b", observed="o")
r.check("evidence", "PASS", "inspection", claim="c", checked_by="b", observed="o")
expect(r.overall() == "PASS", f"the result rolls up as PASS over the two checks that ran: {r.overall()}")
out = r.write()
doc = yaml.safe_load(pathlib.Path(out).read_text())
expect("not_applicable" not in doc and
       [c["check_id"] for c in doc["checks"]].count("S-C001-multiplicity") == 1,
       f"the written result holds the check and no second list: {sorted(doc)}")

# The contract's own schema, which is what every reader of a result validates against.
schema = next((p for p in (pathlib.Path("/contract/schemas/audit-result.schema.yaml"),
                           pathlib.Path("/managed/agent_resources/contracts/versions/v0.1.67/schemas/audit-result.schema.yaml"))
               if p.exists()), None)
sch = yaml.safe_load(schema.read_text()) if schema else {}
props = ((sch.get("properties") or {}).get("checks") or {}).get("items") or {}
expect("NOT_APPLICABLE" in (((props.get("properties") or {}).get("status") or {}).get("enum") or []),
       "the pinned schema takes NOT_APPLICABLE as a check's status, which is what the old list worked around")
need = set(props.get("required") or [])
expect(need <= set(item), f"and the written check carries every field the schema requires ({sorted(need)})")

# The validator every reader of a result runs over the subtree.
sys.path.insert(0, str(HERE / "tools"))
import validate_result as vr

base = {"contract": {"version": "0.1.67"}, "subjects": [{"id": "C001"}],
        "checks": [dict(item)]}
expect(vr.contract_problems(base) == [],
       f"the validator accepts a NOT_APPLICABLE check with no cause: {vr.contract_problems(base)}")
with_cause = {**base, "checks": [dict(item, cause="unmeasurable")]}
expect(len(vr.contract_problems(with_cause)) == 1,
       "and refuses one that records a cause, because nothing was examined to fall short")
no_reason = {**base, "checks": [dict(item, observed="")]}
expect(len(vr.contract_problems(no_reason)) == 1,
       "and refuses one whose `observed` does not say why the entry has nothing to examine")
stored = {**base, "checks": [], "not_applicable": [dict(item, reason=item["observed"])]}
expect(vr.contract_problems(stored) == [],
       "a result written before the change keeps its own list, which the validator still reads")

print()
# The wording test_statistics_result.py's sub-run looks for in the last line.
print(f"{len(failed)} expectation(s) failed")
sys.exit(1 if failed else 0)
