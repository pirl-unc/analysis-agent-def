#!/usr/bin/env python3
"""The record checks and the content stage of one subject, written to records.yaml beside this file.

    python3 <results>/<ID>/verification/records.py [<clone root>]     # clone root defaults to /rerun

Kept here as tools/subject_records.py and copied into each subject's verification/ as records.py.

The subject is this script's grandparent directory's name. It reads production's manifest and
README, the scripts on disk in production and in the clone, the lock, the declared inputs, and
the clone's regenerated outputs, README and manifest, and records for each catalog entry what it
found (lib/lineage.py, lib/compare_table.py, lib/compare_image.py). It decides nothing: the
statuses are in audit.yaml.
"""
import sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
SUBJECT = HERE.parent.name
sys.path.insert(0, str(HERE.parent.parent / "lib"))
import lineage as ln  # noqa: E402
import repro_result as rr  # noqa: E402
from compare_image import compare_images  # noqa: E402
from compare_table import compare_tables  # noqa: E402

root = rr.project_root_from(__file__)
clone = Path(sys.argv[1] if len(sys.argv) > 1 else "/rerun")
# The clone is resolved as production is: a clone of a project that keeps one folder
# per agent has its scripts and outputs under analysis/output, so assuming workspace/
# finds neither its manifests nor its scripts.
pws, cws = rr.workspace_dir(root), rr.workspace_dir(clone)
pdir = rr.subject_dir_for(root, SUBJECT)
cdir = cws / pdir.parent.name / pdir.name
pm = yaml.safe_load((pdir / "manifest.yaml").read_text())
cm = yaml.safe_load((cdir / "manifest.yaml").read_text()) if (cdir / "manifest.yaml").exists() else None
lock = yaml.safe_load((root / "contract.lock.yaml").read_text())

out = {"subject": SUBJECT, "clone": str(clone), "clone_commit": rr.git(clone, "rev-parse", "HEAD")}
out["script"] = ln.code_record(pm, pws / "scripts")
out["clone_script"] = ln.code_record(pm, cws / "scripts")
out["image"] = dict(zip(("outcome", "detail"), ln.image_record(pm, lock)))
out["lineage"] = ln.input_lineage(pm, pdir, pws)
out["seed"] = (pm.get("generated_by") or {}).get("random_seed")

content = []
files = [o["path"] for o in ln.declared_outputs(pm)]
if (pdir / "characterization").is_dir():
    files += [f"characterization/{t.name}" for t in sorted((pdir / "characterization").iterdir()) if t.is_file()]
for rel in files:
    p, c = pdir / rel, cdir / rel
    row = {"file": rel, "production_sha256": rr.sha256_of(p) if p.exists() else None,
           "clone_sha256": rr.sha256_of(c) if c.exists() else None}
    if row["clone_sha256"] is None or row["production_sha256"] is None:
        row["outcome"] = "missing"
    elif row["clone_sha256"] == row["production_sha256"]:
        row["outcome"] = "checksum_equal"
    elif p.suffix.lower() in (".tsv", ".csv", ".txt"):
        row["table"] = compare_tables(p, c, sep="," if p.suffix.lower() == ".csv" else "\t")
        row["outcome"] = row["table"]["outcome"]
    elif p.suffix.lower() in (".png", ".jpg", ".jpeg", ".tif", ".tiff"):
        outcome, detail = compare_images(p, c)
        row.update(outcome=outcome, detail=detail)
    elif p.suffix.lower() == ".pdf":
        a, b = (ln.strip_pdf_stamps(x.read_bytes()) for x in (p, c))
        first = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
        row["outcome"] = "content_equal" if a == b else "differs"
        row["detail"] = ("equal after /CreationDate and /ModDate are removed" if a == b else
                         f"differs after /CreationDate and /ModDate are removed; first differing byte {first} "
                         f"of {len(a)} (production) and {len(b)} (clone)")
    else:
        row["outcome"] = "differs_unread"
    content.append(row)
out["content"] = content

if cm is not None:
    out["prose_readme"] = [list(d) for d in ln.readme_difference((pdir / "README.md").read_text(),
                                                                  (cdir / "README.md").read_text())]
    out["prose_manifest"] = [[k, str(a), str(b)] for k, a, b in ln.manifest_difference(pm, cm)]
(HERE / "records.yaml").write_text(yaml.safe_dump(out, sort_keys=False, width=120, allow_unicode=True))
print(f"{SUBJECT}: wrote {HERE / 'records.yaml'}")
