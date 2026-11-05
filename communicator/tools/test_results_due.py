#!/usr/bin/env python3
"""Checks for which audit results a pass is due to write up.

What they pin is that no pass needs a timestamp of its own: a result with no text is
due, a result audited again is due again, and a result whose text was written from that
same result is not. The tree they build is one project's, the shape a communicator is
bound: each auditor's results under its own folder's `output/`, and the text under this
agent's `output/`.
"""
import pathlib
import sys
import tempfile

import yaml

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import results_due as rd

FAILED = []


def expect(cond, what):
    print(("ok    " if cond else "FAIL  ") + what)
    if not cond:
        FAILED.append(what)


def result(root, subject, when, audit_type="transforms", agent="transformation_fidelity"):
    d = root / agent / "output" / subject
    d.mkdir(parents=True, exist_ok=True)
    (d / "audit.yaml").write_text(yaml.safe_dump({
        "audit_id": f"{audit_type}-{subject}-{when}", "audit_type": audit_type,
        "evaluated_at": when, "status": "PASS",
        "subjects": [{"id": subject, "path": "x", "sha256": "y"}],
        "checks": [{"check_id": "inputs", "status": "PASS", "expected": "q", "observed": "o"}],
    }))
    return d / "audit.yaml"


def write_text(written, subject, when, audit_type="transforms", project="ProjectOne",
               for_readers="The inputs are recorded."):
    d = written / audit_type
    d.mkdir(parents=True, exist_ok=True)
    doc = {
        "source": {"project": project, "audit_id": f"{audit_type}-{subject}-{when}",
                   "evaluated_at": when},
        "checks": {"inputs": "The inputs are recorded."},
    }
    if for_readers:
        doc["for_readers"] = for_readers
    (d / f"{subject}.yaml").write_text(yaml.safe_dump(doc))


def main():
    tmp = pathlib.Path(tempfile.mkdtemp())
    root = tmp / "project"
    written = root / "communicator" / "output"
    result(root, "A014", "2026-11-01T10:00:00Z")
    result(root, "F012", "2026-11-01T11:00:00Z", audit_type="figures",
           agent="figure_fidelity")

    rs = rd.rows([root], written)
    expect(len(rs) == 2 and all(r["due"] for r in rs),
           f"a result with no text written for it is due: {[r['why'] for r in rs]}")

    # The text of one result is under its audit type and its subject, and the project
    # names no part of the path: the folder is one project's.
    target = {str(r["written"]) for r in rs if "F012" in str(r["result"])}
    expect(target == {str(written / "figures" / "F012.yaml")},
           f"the text of a result sits under its audit type and its subject: {target}")

    write_text(written, "A014", "2026-11-01T10:00:00Z")
    rs = rd.rows([root], written)
    expect([r["result"].parent.name for r in rs] == ["F012"],
           f"a result whose text was written from that same result is not due: {rs}")

    result_path = result(root, "A014", "2026-11-02T09:00:00Z")
    rs = rd.rows([root], written)
    expect(any(r["result"] == result_path and "now 2026-11-02" in r["why"] for r in rs),
           f"a result audited again is due again, and the line says from when: {[r['why'] for r in rs]}")

    every = rd.rows([root], written, every=True)
    expect(len(every) == 2 and sum(r["due"] for r in every) == 2,
           f"the full listing carries both, due or not: {every}")

    bad = root / "statistics" / "output" / "C049"
    bad.mkdir(parents=True)
    (bad / "audit.yaml").write_text("checks: [\n")
    rs = rd.rows([root], written)
    expect(any("unreadable" in r["why"] for r in rs),
           f"a result that cannot be read is due rather than skipped: {[r['why'] for r in rs]}")

    # Two audits of one subject: a claim audited for its statistics and for the figure
    # that draws it keeps one file each, because the audit type leads the path.
    result(root, "C001", "2026-11-01T12:00:00Z", audit_type="statistics", agent="statistics")
    result(root, "C001", "2026-11-01T13:00:00Z", audit_type="figures", agent="figure_fidelity")
    targets = {str(r["written"]) for r in rd.rows([root], written) if "C001" in str(r["result"])}
    expect(len(targets) == 2,
           f"two audits of one subject get a file each: {sorted(targets)}")

    write_text(written, "C001", "2026-11-01T12:00:00Z", audit_type="statistics")
    left = [r for r in rd.rows([root], written) if "C001" in str(r["result"])]
    expect(len(left) == 1 and "figure_fidelity" in str(left[0]["result"]),
           f"and writing one of them leaves the other audit's due: {left}")

    with tempfile.TemporaryDirectory() as d:
        other = pathlib.Path(d)
        text = other / "communicator" / "output"
        result(other, "C001", "2026-11-04T17:17:00+0000", "statistics", "statistics")
        write_text(text, "C001", "2026-11-04T17:17:00+0000", "statistics")
        copy = other / "statistics" / "scratch" / "prev_2026-11-04" / "C001"
        copy.mkdir(parents=True)
        (copy / "audit.yaml").write_text(yaml.safe_dump({
            "audit_id": "statistics-C001-old", "audit_type": "statistics",
            "evaluated_at": "2026-11-03T14:12:46+0000", "status": "PASS",
            "subjects": [{"id": "C001", "path": "x", "sha256": "y"}], "checks": []}))
        expect(not [r for r in rd.rows([other], text) if r["due"]],
               "an older copy under scratch/ is passed over and the live result stays written up")

    trashed = root / "transformation_fidelity" / ".trash" / "old" / "output" / "A014"
    trashed.mkdir(parents=True)
    (trashed / "audit.yaml").write_text(yaml.safe_dump({
        "audit_id": "transforms-A014-old", "audit_type": "transforms",
        "evaluated_at": "2026-10-01T00:00:00Z", "status": "PASS",
        "subjects": [{"id": "A014"}], "checks": []}))
    expect(not any(".trash" in str(r["result"]) for r in rd.rows([root], written)),
           "a result under a hidden folder is a copy of an audit tree and is passed over")

    # The text this agent writes is itself under the root it searches, and holds no
    # audit.yaml, so a pass never reads its own output as a result.
    expect(not any("communicator" in str(r["result"]) for r in rd.rows([root], written)),
           "the text already written is not read back as a result")

    # A file written before the reader's passage was asked for is due again, so the next
    # pass fills it rather than leaving it missing for ever.
    write_text(written, "A014", "2026-11-02T09:00:00Z", for_readers=None)
    left = [r for r in rd.rows([root], written) if "A014" in str(r["result"])]
    expect(len(left) == 1 and "no passage for the reader" in left[0]["why"],
           f"a written file with no reader's passage is due again: {left}")
    write_text(written, "A014", "2026-11-02T09:00:00Z")
    expect(not any("A014" in str(r["result"]) for r in rd.rows([root], written)),
           "and writing the passage settles it")

    code = rd.main(["--root", str(tmp / "no_such_project"), "--written", str(written)])
    expect(code == 64,
           f"a root that is no folder is refused, not reported as nothing due: exit {code}")

    print()
    if FAILED:
        print(f"{len(FAILED)} check(s) failed")
        return 1
    print("every check passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
