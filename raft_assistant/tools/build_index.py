#!/usr/bin/env python3
"""Regenerate /references/index.tsv from the BUILD.yaml files under the store.

The README says index.tsv is generated and never edited. This is the generator, so
that the column set is fixed here rather than chosen again by whichever agent adds
the next build. Run it from anywhere after adding or correcting a build:

    python3 /references/bin/build_index.py             # rewrite index.tsv
    python3 /references/bin/build_index.py --check      # exit 1 if it is stale
    python3 /references/bin/build_index.py --root DIR   # another store copy

It also validates each record against the schema below and refuses to write an
index while any build is invalid, because an index that lists a malformed record
asserts that the record is usable. A link anywhere in the store is a fault unless it
names a relative target that resolves inside the store; LINK_EXEMPT names the builds
the link check skips, and each run prints them.

A size is a YAML integer, never a quoted string. R's yaml package turns a value
above its integer range into NA with a coercion warning, so R code that reads these
records must pass handlers = list(int = function(x) x). That is a property of the
reader, not a reason to quote the number here.
"""
import argparse
import os
import pathlib
import sys

import yaml

COLUMNS = ["path", "species", "assembly", "kind", "source", "version", "files",
           "total_size_bytes", "date", "project", "requested_by", "parent"]

# Every build states these. `parent` is required of a derived build only, which is
# any build whose kind is not the thing it was fetched as; a build assembled from
# several builds states `parents` instead (D-182). A build of a
# species-agnostic kind states neither species nor assembly, because it has neither.
REQUIRED = ["kind", "source", "version", "date",
            "requested_by", "requested_for", "files", "total_size_bytes"]
REQUIRED_SPECIES = ["species", "assembly"]
REQUIRED_FILE = ["name", "sha256", "size_bytes"]
# The README's list, and it refuses anything else: a kind is added by the decision
# that adds its first build. `liftover` arrived with the canine chain (D-134),
# `lens_bundle` with the canine LENS bundle (D-140), `mhc_model` with the MHCflurry
# weights (D-146).
KINDS = ["genome", "annotation", "index", "alleles", "variation", "proteome", "liftover",
         "lens_bundle"]
# Kinds whose files belong to no species and no assembly. They live one tier shallower,
# at <AGNOSTIC_TIER>/<kind>/<source>-<version>/, and the two layouts do not mix: a
# species-keyed kind under the tier, or an agnostic kind under a species, is a fault.
AGNOSTIC_TIER = "models"
AGNOSTIC_KINDS = ["mhc_model"]
# A link in the store names a relative target that resolves inside the store. A relative
# link resolves from its own directory, so it means the same file on the host
# (/proj/bgvincentlab/references) and in a container that binds the store at /references;
# an absolute one resolves in only one of them (inbox item of 2026-10-16).
# These builds are exempt by name, each with its reason, and every run says it skipped
# them. faidict-1 is the only one; when it is retired, delete its entry, and the check
# then holds with nothing excluded.
LINK_EXEMPT = {
    "canis_lupus_familiaris/ROS_Cfam_1.0/index/faidict-1":
        "superseded by faidict-2; its two links name /references/..., which dangles on "
        "the host, and a build is immutable, so it stays as it is until it is retired",
}


def link_check(root, exempt=None):
    """Faults for every link under root that is absolute, leaves the store, or does not
    resolve, and one note per exempt build skipped. Returns (faults, skipped)."""
    exempt = LINK_EXEMPT if exempt is None else exempt
    faults, skipped = [], []
    for build_rel, reason in exempt.items():
        state = "skipped" if (root / build_rel).is_dir() else "names no build here"
        skipped.append(f"{build_rel}: link check {state} (exempt: {reason})")
    root_abs = os.path.abspath(root)
    for dirpath, dirnames, filenames in os.walk(root):
        for name in sorted(dirnames + filenames):
            p = pathlib.Path(dirpath) / name
            if not p.is_symlink():
                continue
            rel = str(p.relative_to(root))
            if any(rel.startswith(b + "/") for b in exempt):
                continue
            target = os.readlink(p)
            if os.path.isabs(target):
                faults.append(f"{rel}: link names the absolute path {target}; "
                              f"a link in the store names a relative target")
                continue
            resolved = os.path.normpath(os.path.join(os.path.abspath(dirpath), target))
            if os.path.commonpath([root_abs, resolved]) != root_abs:
                faults.append(f"{rel}: link target {target} leaves the store")
            elif not os.path.exists(p):
                faults.append(f"{rel}: link target {target} does not resolve")
    return faults, skipped


def source_version_fault(rec, rel, sv):
    """The directory's <source>-<version> must be the record's own."""
    if rec.get("source") and rec.get("version") is not None:
        if f"{rec['source']}-{rec['version']}" != sv:
            return [f"{rel}: source-version '{rec['source']}-{rec['version']}' "
                    f"disagrees with the directory '{sv}'"]
    return []


def problems(rec, rel):
    """What makes this BUILD.yaml unusable to a later reader. One string per fault."""
    out = []
    if not isinstance(rec, dict):
        return [f"{rel}: not a YAML mapping"]
    parts = rel.split("/")[:-1]
    agnostic = parts[:1] == [AGNOSTIC_TIER]
    for key in REQUIRED + ([] if agnostic else REQUIRED_SPECIES):
        if rec.get(key) in (None, "", [], {}):
            out.append(f"{rel}: no {key}")
    if rec.get("kind") and rec["kind"] not in KINDS + AGNOSTIC_KINDS:
        out.append(f"{rel}: kind '{rec['kind']}' is not one of "
                   f"{', '.join(KINDS + AGNOSTIC_KINDS)}")
    if agnostic:
        for key in REQUIRED_SPECIES:
            if rec.get(key) not in (None, ""):
                out.append(f"{rel}: states {key} '{rec[key]}', but a build under "
                           f"{AGNOSTIC_TIER}/ belongs to no species and no assembly")
        if rec.get("kind") and rec["kind"] not in AGNOSTIC_KINDS:
            out.append(f"{rel}: kind '{rec['kind']}' is species-keyed, so it belongs at "
                       f"<species>/<assembly>/{rec['kind']}/, not under {AGNOSTIC_TIER}/")
    elif rec.get("kind") in AGNOSTIC_KINDS:
        out.append(f"{rel}: kind '{rec['kind']}' belongs to no species, so it belongs at "
                   f"{AGNOSTIC_TIER}/{rec['kind']}/, not under a species")
    if agnostic and len(parts) == 3:
        _, kind, sv = parts
        if rec.get("kind") and str(rec["kind"]) != kind:
            out.append(f"{rel}: kind '{rec['kind']}' disagrees with the directory '{kind}'")
        out.extend(source_version_fault(rec, rel, sv))
    elif not agnostic and len(parts) == 4:
        species, assembly, kind, sv = parts
        for key, want in (("species", species), ("assembly", assembly), ("kind", kind)):
            if rec.get(key) and str(rec[key]) != want:
                out.append(f"{rel}: {key} '{rec[key]}' disagrees with the directory '{want}'")
        out.extend(source_version_fault(rec, rel, sv))
    elif agnostic:
        out.append(f"{rel}: not at {AGNOSTIC_TIER}/<kind>/<source>-<version>/")
    else:
        out.append(f"{rel}: not at <species>/<assembly>/<kind>/<source>-<version>/")
    files = rec.get("files")
    if isinstance(files, list):
        for i, f in enumerate(files):
            if not isinstance(f, dict):
                out.append(f"{rel}: files[{i}] is not a mapping")
                continue
            for key in REQUIRED_FILE:
                if f.get(key) in (None, ""):
                    out.append(f"{rel}: files[{i}] ({f.get('name', '?')}) has no {key}")
        total = sum(f.get("size_bytes") or 0 for f in files if isinstance(f, dict))
        if isinstance(rec.get("total_size_bytes"), int) and total != rec["total_size_bytes"]:
            out.append(f"{rel}: total_size_bytes {rec['total_size_bytes']} is not the sum "
                       f"of the files' sizes ({total})")
    elif files is not None:
        out.append(f"{rel}: files is not a list")
    rf = rec.get("requested_for")
    if isinstance(rf, dict):
        for key in ("project", "step"):
            if not rf.get(key):
                out.append(f"{rel}: requested_for has no {key}")
    elif rf is not None:
        out.append(f"{rel}: requested_for is not a mapping")
    # A build derived from one build names it as `parent`; one the lab assembles from
    # several names them all as `parents` (D-182). Never both, so a reader has one place
    # to look.
    if "parents" in rec:
        parents = rec["parents"]
        if "parent" in rec:
            out.append(f"{rel}: states both parent and parents; a single parent is "
                       f"`parent`, several are `parents`")
        if not isinstance(parents, list):
            out.append(f"{rel}: parents is not a list")
        elif not parents:
            out.append(f"{rel}: parents is empty")
        else:
            for i, p in enumerate(parents):
                if not isinstance(p, dict):
                    out.append(f"{rel}: parents[{i}] is not a mapping")
                    continue
                for key in ("path", "sha256"):
                    if p.get(key) in (None, ""):
                        out.append(f"{rel}: parents[{i}] ({p.get('path', '?')}) has no {key}")
    return out


def parent_paths(rec):
    """The index's parent column: the one parent's path, or every parent's in order,
    joined by ';'."""
    parents = rec.get("parents")
    if not isinstance(parents, list):
        parents = [rec.get("parent")]
    return ";".join(str(p.get("path") or "") for p in parents if isinstance(p, dict))


def row(rec, rel):
    rf = rec.get("requested_for") or {}
    return {
        "path": rel.rsplit("/", 1)[0],
        "species": rec.get("species", ""),
        "assembly": rec.get("assembly", ""),
        "kind": rec.get("kind", ""),
        "source": rec.get("source", ""),
        "version": rec.get("version", ""),
        "files": len(rec.get("files") or []),
        "total_size_bytes": rec.get("total_size_bytes", ""),
        "date": rec.get("date", ""),
        "project": rf.get("project", ""),
        "requested_by": rec.get("requested_by", ""),
        "parent": parent_paths(rec),
    }


def build(root):
    rows, faults = [], []
    found = [f for f in root.glob("*/*/*/*/BUILD.yaml") if f.parts[-5] != AGNOSTIC_TIER]
    found += list((root / AGNOSTIC_TIER).glob("*/*/BUILD.yaml"))
    # A BUILD.yaml at any other depth is a build nothing may pin, so it is a fault
    # rather than something the globs quietly pass over.
    for f in root.glob("**/BUILD.yaml"):
        if f not in found:
            faults.append(f"{f.relative_to(root)}: not at "
                          f"<species>/<assembly>/<kind>/<source>-<version>/ or "
                          f"{AGNOSTIC_TIER}/<kind>/<source>-<version>/")
    for f in sorted(found):
        rel = str(f.relative_to(root))
        try:
            rec = yaml.safe_load(f.read_text())
        except yaml.YAMLError as e:
            faults.append(f"{rel}: unreadable YAML: {e}")
            continue
        faults.extend(problems(rec, rel))
        if isinstance(rec, dict):
            rows.append(row(rec, rel))
    faults.extend(link_check(root)[0])
    text = "\t".join(COLUMNS) + "\n"
    for r in rows:
        text += "\t".join(str(r[c]) for c in COLUMNS) + "\n"
    return text, rows, faults


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", default="/references")
    ap.add_argument("--check", action="store_true",
                    help="exit 1 when index.tsv differs from a fresh generation")
    args = ap.parse_args()
    root = pathlib.Path(args.root)
    if not root.is_dir():
        print(f"{root} is not a directory")
        return 1
    out = root / "index.tsv"
    text, rows, faults = build(root)
    for x in link_check(root)[1]:
        print(f"  note: {x}")
    for x in faults:
        print(f"  - {x}")
    if faults:
        print(f"{len(faults)} problem(s) in {root}; index.tsv not written")
        return 1
    if args.check:
        if out.exists() and out.read_text() == text:
            print(f"{out} matches the {len(rows)} build(s) under {root}")
            return 0
        print(f"{out} is out of date; run build_index.py")
        return 1
    out.write_text(text)
    print(f"wrote {out}: {len(rows)} build(s), "
          f"{sum(int(r['total_size_bytes'] or 0) for r in rows) / 1e9:.2f} GB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
