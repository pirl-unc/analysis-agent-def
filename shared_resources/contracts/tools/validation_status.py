#!/usr/bin/env python3
"""Which implementations of a shared software repository a validation record covers.

    python3 validation_status.py <repository root or versions/vX.Y.Z> [--json]

For every record under validation/ (validation-record.schema.yaml), compares the
recorded sha256 of the implementation file with the file as it is now. A PASS
record whose checksum matches is `validated`; one whose file changed is
`changed_since_validation`; a FAIL record that nothing supersedes is `failing`.
Source files with no record at all are listed as `never_validated`; which files
count as sources is R/*.R, src/**/*.py and bin/* under the root. Exit code 0 when
every source file is validated, 1 otherwise, so a release step can require it.
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

import yaml


def sha256_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def source_files(root):
    files = sorted(root.glob("R/*.R")) + sorted(root.glob("src/**/*.py")) + sorted(p for p in root.glob("bin/*") if p.is_file())
    return [p for p in files if p.name != "__init__.py"]


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("root", type=Path)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    root = a.root.resolve()
    records = []
    for f in sorted((root / "validation").glob("*.yaml")):
        r = yaml.safe_load(f.read_text()) or {}
        if "record_id" in r:
            records.append(r)
    superseded = {r["supersedes"] for r in records if r.get("supersedes")}
    by_path = {}
    for r in records:
        if r["record_id"] in superseded:
            continue
        impl = r["implementation"]
        path = root / impl["path"]
        if not path.exists():
            state = "file_missing"
        elif r["result"] != "PASS":
            state = "failing"
        elif sha256_of(path) == impl["sha256"]:
            state = "validated"
        else:
            state = "changed_since_validation"
        by_path.setdefault(impl["path"], []).append({"record": r["record_id"], "state": state, "version": impl.get("version"),
                                                     "validated_by": r["validated_by"]["agent"], "date": r["validated_by"]["date"]})
    out = {"root": str(root), "implementations": {}}
    ok = True
    for p in source_files(root):
        rel = str(p.relative_to(root))
        recs = by_path.get(rel, [])
        states = {x["state"] for x in recs}
        state = "validated" if "validated" in states else ("changed_since_validation" if "changed_since_validation" in states
                 else ("failing" if "failing" in states else "never_validated"))
        ok = ok and state == "validated"
        out["implementations"][rel] = {"state": state, "records": recs}
    for rel in by_path:
        if rel not in out["implementations"]:
            out["implementations"][rel] = {"state": "file_missing", "records": by_path[rel]}
            ok = False
    if a.json:
        print(json.dumps(out, indent=1))
    else:
        for rel, v in out["implementations"].items():
            who = ", ".join(f"{x['record']} {x['state']} ({x['validated_by']} {x['date']})" for x in v["records"]) or "no record"
            print(f"{v['state']:26} {rel}: {who}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
