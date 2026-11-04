#!/usr/bin/env python3
"""What each artifact and figure says about its own reasoning, in one table.

    python3 tools/list_subjects.py <project> [--yaml]

For every artifact and figure: the manifest's `operation.method_status`, whether it
gives a `rationale`, how many `citations` it lists and how many carry a DOI, PMID or
URL; which of the README sections this audit reads are present ("Why it was
done", "Method status", "Assumptions and limitations"; for a figure "Scientific
question" and "Limitations"); how many claims in claims.yaml cite the subject; and
whether the current rationale result is stale (a part of the subject this audit
reads changed, `rationale_result.is_stale()`). The
audit starts from this table; every row still needs the agent's reading.
"""
import argparse
import re
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lib"))
from rationale_result import current_result, is_stale, workspace_dir  # noqa: E402

ARTIFACT_SECTIONS = ["Why it was done", "Method status", "Assumptions and limitations"]
FIGURE_SECTIONS = ["Scientific question", "Limitations"]


def sections(readme_text):
    return {m.group(1).strip() for m in re.finditer(r"^##+\s+(.+?)\s*$", readme_text, re.M)}


def subject_row(d, kind, claims):
    manifest = yaml.safe_load((d / "manifest.yaml").read_text()) or {}
    readme = (d / "README.md").read_text() if (d / "README.md").exists() else ""
    op = manifest.get("operation") or {}
    cites = op.get("citations") or []
    want = ARTIFACT_SECTIONS if kind == "artifact" else FIGURE_SECTIONS
    have = sections(readme)
    sid = d.name.split("_")[0]
    return {
        "id": sid,
        "kind": kind,
        "name": manifest.get("name", d.name),
        "method_status": op.get("method_status") if kind == "artifact" else "figure",
        "rationale_chars": len((op.get("rationale") or "").strip()),
        "citations": len(cites),
        "citations_resolvable": sum(1 for c in cites if any(c.get(k) for k in ("doi", "pmid", "url"))),
        "readme_sections_missing": [s for s in want if s not in have],
        "declared_steps": len(op.get("steps") or []) if kind == "artifact"
                          else len(manifest.get("filters") or []) + len(manifest.get("transforms") or []),
        "claims_citing": sorted(c["claim_id"] for c in claims
                                if any(e.get("id") == sid for e in (c.get("evidence") or []))),
        # cited by a claim of importance main, directly or through an interpretive claim's depends_on
        "main_claim": any(c.get("importance") == "main" and sid in evidence_ids(c, claims) for c in claims),
    }


def evidence_ids(claim, claims, seen=None):
    """Subject IDs a claim rests on: its evidence, plus the evidence of the claims it depends on."""
    seen = seen or set()
    ids = {e.get("id") for e in (claim.get("evidence") or [])}
    for dep in claim.get("depends_on") or []:
        if dep in seen:
            continue
        seen.add(dep)
        for c in claims:
            if c.get("claim_id") == dep:
                ids |= evidence_ids(c, claims, seen)
    return ids


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("project", type=Path)
    ap.add_argument("--yaml", action="store_true", help="print the rows as YAML")
    args = ap.parse_args()
    ws = workspace_dir(args.project)
    claims_file = ws / "claims" / "claims.yaml"
    claims = (yaml.safe_load(claims_file.read_text()) or {}).get("claims", []) if claims_file.exists() else []
    rows = []
    for sub, kind in (("artifacts", "artifact"), ("figures", "figure")):
        for d in sorted(p for p in (ws / sub).glob("*") if p.is_dir() and (p / "manifest.yaml").exists()):
            row = subject_row(d, kind, claims)
            old = current_result(args.project, row["id"])
            row["current_result"] = old["status"] if old else None
            row["stale"] = is_stale(args.project, row["id"], old)
            rows.append(row)
    if args.yaml:
        print(yaml.safe_dump(rows, sort_keys=False))
        return
    print(f"{'ID':<5} {'kind':<8} {'method':<14} {'rationale':>9} {'cites':>5} {'resolv':>6} {'steps':>5} "
          f"{'claims':>7} {'result':<8} {'missing README sections'}")
    for r in rows:
        print(f"{r['id']:<5} {r['kind']:<8} {str(r['method_status']):<14} {r['rationale_chars']:>9} "
              f"{r['citations']:>5} {r['citations_resolvable']:>6} {r['declared_steps']:>5} "
              f"{str(len(r['claims_citing'])) + ('M' if r['main_claim'] else ' '):>7} "
              f"{str(r['current_result'] or '-') + ('*' if r['stale'] else ''):<8} "
              f"{', '.join(r['readme_sections_missing']) or '-'}")
    print(f"\n{len(rows)} subject(s); * = no current result or a part this audit reads changed since it; "
          f"M = a main claim cites the subject, directly or through a claim it depends on; "
          f"{len(claims)} claim(s) in claims.yaml")


if __name__ == "__main__":
    main()
