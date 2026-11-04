#!/usr/bin/env python3
"""Compare a clone's outputs with production's, artifact by artifact, by the contract's rule.

    python3 tools/compare_outputs.py <production project> <clone> [--out TABLE.tsv] [--yaml]

For every artifact and figure directory of production: the clone's directory of
the same name, and for every output the manifest lists (an artifact's `output`,
a figure's `outputs`), the production checksum the manifest records, the clone
file's checksum, and the outcome of the first stage of the contract's comparison
(reproducibility.md, "Comparison"):

    checksum_equal    the two files are bit for bit the same: reproduced
    differs           the checksums differ: the second stage (content) decides,
                      in R for a data object (lib/compare_rds.R) or by the tables
                      and, for a figure, the image; this tool does not decide it
    missing           the clone did not produce the file: not reproduced
    no_clone_manifest the clone has no manifest for the subject (the step did not run)
    not_rerun         the clone's file was not written at this commit and the clone's own
                      record does not show it was made from the inputs and code production's
                      manifest now records: it says nothing about this commit; force the step

The kept clone's tracked files are reset to production's HEAD, so a step the clone
did not rerun carries production's manifest, and its outputs, left by an earlier
rerun, match that manifest by construction: a resealed manifest makes a stale
picture "current" and checksum-equal (Meta-Agent inbox 2026-10-16). A subject's
clone outputs are therefore admitted only when the clone wrote its manifest at
this commit (it differs from the committed one), or when `--record` (by default
`clone_record.yaml` beside `--out`) holds the clone's own manifest basis (inputs,
sources, code, outputs) and file checksums from the rerun that made them, equal to
what the manifest records now. Each comparison updates the record for the subjects
the clone wrote.

The characterization tables beside each output, and the sidecars the manifest
records (`sidecars`: small files written beside the primary object that a
downstream step reads, each with its recorded checksum), are compared the same
way and listed too. The table is what the auditor reads before deciding each
subject; it never decides a status by itself.

Production and the clone are each resolved to their analysis workspace with
`repro_result.where()`: a clone has the shape of the project it is a clone of.
"""
import argparse
import hashlib
import subprocess
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lib"))
from repro_result import workspace_dir  # noqa: E402


def sha256_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def outputs(manifest):
    """`output`, or a figure's `outputs`, and any `additional_outputs` beside them (lineage.declared_outputs)."""
    outs = [manifest["output"]] if isinstance(manifest.get("output"), dict) else (manifest.get("outputs") or [])
    outs = list(outs) + list(manifest.get("additional_outputs") or [])
    return [o for o in outs if isinstance(o, dict) and o.get("path")]


def sidecars(manifest):
    return [s for s in (manifest.get("sidecars") or []) if isinstance(s, dict) and s.get("path")]


def basis(manifest):
    """What a manifest says its outputs were made from and are: inputs, sources, code, outputs."""
    pairs = lambda xs: sorted((str(x.get("artifact_id") or x.get("figure_id") or x.get("path") or ""), str(x.get("sha256") or ""))
                              for x in (xs or []) if isinstance(x, dict))
    code = (manifest.get("generated_by") or {}).get("code") or {}
    b = {"inputs": pairs(manifest.get("inputs")), "sources": pairs(manifest.get("sources")),
         "script_sha256": code.get("script_sha256"), "sourced": pairs(code.get("sourced")),
         "outputs": pairs(outputs(manifest)), "sidecars": pairs(sidecars(manifest))}
    return hashlib.sha256(yaml.safe_dump(b, sort_keys=True).encode()).hexdigest()


def clone_wrote(clone, manifest_path):
    """True when the clone's manifest differs from the one committed at its HEAD (a rerun wrote it)."""
    rel = manifest_path.relative_to(clone).as_posix()
    r = subprocess.run(["git", "-C", str(clone), "show", f"HEAD:{rel}"], capture_output=True)
    return r.returncode != 0 or r.stdout != manifest_path.read_bytes()


def compare(production, clone, record=None):
    rows = []
    clone = Path(clone).resolve()
    pws, cws = workspace_dir(production), workspace_dir(clone)
    rec = (yaml.safe_load(Path(record).read_text()) or {}) if record and Path(record).exists() else {}
    for sub in ("artifacts", "figures"):
        for pdir in sorted((pws / sub).glob("*")):
            if not pdir.is_dir() or not (pdir / "manifest.yaml").exists():
                continue
            sid = pdir.name.split("_")[0]
            cdir = cws / sub / pdir.name
            pm = yaml.safe_load((pdir / "manifest.yaml").read_text()) or {}
            if not (cdir / "manifest.yaml").exists():
                rows.append({"subject": sid, "kind": sub[:-1], "file": "manifest.yaml", "production_sha256": sha256_of(pdir / "manifest.yaml"),
                             "clone_sha256": None, "outcome": "no_clone_manifest"})
                continue
            cm = yaml.safe_load((cdir / "manifest.yaml").read_text()) or {}
            wrote, cbasis = clone_wrote(clone, cdir / "manifest.yaml"), basis(cm)
            files = [(o["path"], o.get("sha256")) for o in outputs(pm)]
            files += [(s["path"], s.get("sha256")) for s in sidecars(pm)]
            for t in sorted((pdir / "characterization").glob("*")) if (pdir / "characterization").is_dir() else []:
                if t.is_file():
                    files.append((f"characterization/{t.name}", None))
            shas = {rel: sha256_of(cdir / rel) if (cdir / rel).exists() else None for rel, _ in files}
            earlier = rec.get(pdir.name) or {}
            admitted = wrote or (earlier.get("basis") == cbasis and all(earlier.get("files", {}).get(rel) == c for rel, c in shas.items()))
            if wrote:
                rec[pdir.name] = {"basis": cbasis, "files": shas}
            for rel, recorded in files:
                pfile, cfile = pdir / rel, cdir / rel
                psha = recorded or (sha256_of(pfile) if pfile.exists() else None)
                csha = shas[rel]
                if csha is None:
                    outcome = "missing"
                elif not admitted:
                    outcome = "not_rerun"
                elif psha == csha:
                    outcome = "checksum_equal"
                else:
                    outcome = "differs"
                rows.append({"subject": sid, "kind": sub[:-1], "file": rel, "production_sha256": psha,
                             "clone_sha256": csha, "outcome": outcome,
                             "clone_size": cfile.stat().st_size if cfile.exists() else None,
                             "production_size": pfile.stat().st_size if pfile.exists() else None,
                             "script": (cm.get("generated_by") or {}).get("script")})
    if record:
        Path(record).parent.mkdir(parents=True, exist_ok=True)
        Path(record).write_text(yaml.safe_dump(rec, sort_keys=True))
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("production")
    ap.add_argument("clone")
    ap.add_argument("--out", type=Path, help="write the table as TSV here")
    ap.add_argument("--record", type=Path, help="the clone's own record of its reruns (default: clone_record.yaml beside --out)")
    ap.add_argument("--yaml", action="store_true")
    a = ap.parse_args()
    record = a.record or (a.out.parent / "clone_record.yaml" if a.out else None)
    rows = compare(a.production, a.clone, record=record)
    if a.yaml:
        print(yaml.safe_dump(rows, sort_keys=False))
    else:
        cols = ["subject", "kind", "file", "outcome", "production_sha256", "clone_sha256"]
        lines = ["\t".join(cols)] + ["\t".join(str(r.get(c) if r.get(c) is not None else "") for c in cols) for r in rows]
        text = "\n".join(lines) + "\n"
        if a.out:
            a.out.parent.mkdir(parents=True, exist_ok=True)
            a.out.write_text(text)
        print(text if not a.out else f"wrote {a.out}")
    by = {}
    for r in rows:
        by[r["outcome"]] = by.get(r["outcome"], 0) + 1
    subjects = {r["subject"] for r in rows}
    print(f"{len(subjects)} subject(s), {len(rows)} file(s): " + ", ".join(f"{k} {v}" for k, v in sorted(by.items())), file=sys.stderr)
    stale = sorted({(r["subject"], r.get("script") or "?") for r in rows if r["outcome"] == "not_rerun"})
    if stale:
        print("not_rerun: force these steps before comparing them: " + ", ".join(f"{s} ({p})" for s, p in stale), file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
