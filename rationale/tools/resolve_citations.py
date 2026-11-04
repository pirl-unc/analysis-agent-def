#!/usr/bin/env python3
"""Resolve every DOI the project's artifact manifests cite through Crossref, into the
rationale results folder's `lib/crossref.tsv`, the table `rationale_evidence.load_doi_table()` reads
when a verification script writes its `citations.tsv`.

Usage:
  resolve_citations.py <project> [--mailto ADDRESS]

One row per DOI: doi, resolution (`resolved` or `unresolved: <reason>`), title, container,
year, first_author, cited_by (artifact IDs). Needs network; without it every row is
`unresolved` and the citation checks that need the paper are NOT_RUN, cause unmeasurable.
"""
import argparse
import csv
import json
import sys
import re
import time
import urllib.parse
import urllib.request
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lib"))
from rationale_result import results_dir, workspace_dir  # noqa: E402


def cited_dois(project):
    dois = {}
    for m in sorted((workspace_dir(project) / "artifacts").glob("*/manifest.yaml")):
        d = yaml.safe_load(m.read_text()) or {}
        for c in (d.get("operation") or {}).get("citations") or []:
            if c.get("doi"):
                dois.setdefault(c["doi"], []).append(d.get("artifact_id", m.parent.name))
    return dois


def bare_doi(doi):
    """The DOI without a resolver or scheme prefix (`https://doi.org/`, `doi:`), as Crossref
    expects it; the manifest's own spelling stays the table's key."""
    return re.sub(r"^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)", "", str(doi).strip(), flags=re.I)


def resolve(doi, mailto=None, timeout=20):
    url = "https://api.crossref.org/works/" + urllib.parse.quote(bare_doi(doi), safe="/")
    agent = "rationale-audit/1.0" + (f" (mailto:{mailto})" if mailto else "")
    req = urllib.request.Request(url, headers={"User-Agent": agent})
    j = json.load(urllib.request.urlopen(req, timeout=timeout))["message"]
    return {
        # Crossref titles can carry markup and line breaks (edgeR's: "<tt>edgeR</tt>\n: ..."),
        # which split a TSV row; keep one line of plain text.
        "title": " ".join(re.sub(r"<[^>]+>", "", (j.get("title") or [""])[0]).split()),
        "container": " ".join((j.get("container-title") or [""])[0].split()),
        "year": (j.get("issued", {}).get("date-parts") or [[""]])[0][0],
        "first_author": (j.get("author") or [{}])[0].get("family", ""),
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("project")
    ap.add_argument("--mailto", default=None, help="contact address for Crossref's polite pool")
    a = ap.parse_args()
    out = results_dir(a.project) / "lib" / "crossref.tsv"
    out.parent.mkdir(parents=True, exist_ok=True)
    rows = []
    for doi, ids in cited_dois(a.project).items():
        try:
            r = resolve(doi, a.mailto)
            rows.append([doi, "resolved", r["title"], r["container"], r["year"], r["first_author"], ",".join(ids)])
        except Exception as e:  # network, 404, malformed DOI
            rows.append([doi, "unresolved: " + str(e)[:80], "", "", "", "", ",".join(ids)])
        time.sleep(0.3)
    with open(out, "w", newline="") as f:
        w = csv.writer(f, delimiter="\t")
        w.writerow(["doi", "resolution", "title", "container", "year", "first_author", "cited_by"])
        w.writerows(rows)
    n_ok = sum(1 for r in rows if r[1] == "resolved")
    print(f"{n_ok} of {len(rows)} DOI(s) resolved; wrote {out}")
    for r in rows:
        print(f"  {r[0]:<36} {r[1]:<10} {r[2][:70]}  [{r[6]}]")
    return 0 if n_ok == len(rows) else 1


if __name__ == "__main__":
    sys.exit(main())
