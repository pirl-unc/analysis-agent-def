#!/usr/bin/env python3
"""Self-test for build_index.py: the two layouts, and the faults that keep an index
from being written.

The store holds two shapes. A resource that belongs to one assembly lives at
<species>/<assembly>/<kind>/<source>-<version>/; a resource that belongs to no species
lives at models/<kind>/<source>-<version>/ (D-146). What this test pins is that each
shape validates, that the two do not mix, and that a BUILD.yaml at any other depth is
reported rather than passed over.

This is the tracked source of that self-test. The copy the store runs is
`/references/bin/test_build_index.py`, beside the generator it tests. The store is in no
Git repository, so a change to either file is made here, committed, and then copied
there: the version that runs is one with a history behind it. `tools/build_index.py` is
kept byte-identical to the store's copy, so `diff` says whether that one has drifted;
these two copies of the self-test differ in the line above, where each finds the
generator in its own layout.

    python3 tests/test_build_index.py
"""
import pathlib
import sys
import tempfile

import yaml

SETUP = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SETUP / "tools"))
import build_index  # noqa: E402

FAILED = []


def expect(ok, what):
    print(("ok    " if ok else "FAIL  ") + what)
    if not ok:
        FAILED.append(what)


def record(**over):
    rec = {
        "species": "canis_lupus_familiaris", "assembly": "ROS_Cfam_1.0",
        "kind": "genome", "source": "ensembl", "version": 116,
        "date": "2026-10-07", "requested_by": "someone@example.org",
        "requested_for": {"project": "P", "step": "a step"},
        "files": [{"name": "a.fa", "sha256": "0" * 64, "size_bytes": 3}],
        "total_size_bytes": 3,
    }
    rec.update(over)
    return {k: v for k, v in rec.items() if v is not None}


def write(root, rel, rec):
    p = root / rel / "BUILD.yaml"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(yaml.safe_dump(rec, sort_keys=False))


def faults_for(rel, rec):
    """The faults build() reports for one build alone in a fresh store."""
    with tempfile.TemporaryDirectory() as d:
        root = pathlib.Path(d)
        write(root, rel, rec)
        _, rows, faults = build_index.build(root)
        return rows, faults


def main():
    # --- the species-keyed shape, unchanged ------------------------------------------
    rows, faults = faults_for("canis_lupus_familiaris/ROS_Cfam_1.0/genome/ensembl-116",
                              record())
    expect(not faults and len(rows) == 1, f"a species build validates: {faults}")
    expect(rows and rows[0]["species"] == "canis_lupus_familiaris"
           and rows[0]["assembly"] == "ROS_Cfam_1.0",
           "its row carries its species and assembly")

    # --- the species-agnostic shape ---------------------------------------------------
    agn = record(species=None, assembly=None, kind="mhc_model",
                 source="mhcflurry", version="20200611")
    rows, faults = faults_for("models/mhc_model/mhcflurry-20200611", agn)
    expect(not faults and len(rows) == 1,
           f"a build under models/ validates without species or assembly: {faults}")
    expect(rows and rows[0]["species"] == "" and rows[0]["assembly"] == ""
           and rows[0]["path"] == "models/mhc_model/mhcflurry-20200611",
           "its row leaves species and assembly empty and keeps its path")

    # --- the two shapes do not mix ----------------------------------------------------
    _, faults = faults_for("models/mhc_model/mhcflurry-20200611",
                           record(kind="mhc_model", source="mhcflurry", version="20200611"))
    expect(any("belongs to no species" in f for f in faults),
           "a build under models/ that states a species is refused")

    _, faults = faults_for("models/genome/ensembl-116",
                           record(species=None, assembly=None, kind="genome"))
    expect(any("species-keyed" in f for f in faults),
           "a species-keyed kind under models/ is refused")

    _, faults = faults_for("canis_lupus_familiaris/ROS_Cfam_1.0/mhc_model/mhcflurry-20200611",
                           record(kind="mhc_model", source="mhcflurry", version="20200611"))
    expect(any("belongs to no species" in f for f in faults),
           "a species-agnostic kind under a species is refused")

    # --- what the globs must not pass over --------------------------------------------
    _, faults = faults_for("canis_lupus_familiaris/ROS_Cfam_1.0/genome", record())
    expect(any("not at" in f for f in faults),
           "a BUILD.yaml too shallow for either shape is reported, not skipped")

    _, faults = faults_for("models/mhc_model/mhcflurry-20200611/affinity_predictor", agn)
    expect(any("not at" in f for f in faults),
           "a BUILD.yaml nested inside a build is reported, not skipped")

    # --- the kind list ----------------------------------------------------------------
    _, faults = faults_for("canis_lupus_familiaris/ROS_Cfam_1.0/lens_bundle/lab-abc1234",
                           record(kind="lens_bundle", source="lab", version="abc1234"))
    expect(not faults, f"lens_bundle is a kind the generator accepts (D-140): {faults}")

    _, faults = faults_for("canis_lupus_familiaris/ROS_Cfam_1.0/invented/x-1",
                           record(kind="invented", source="x", version=1))
    expect(any("is not one of" in f for f in faults),
           "a kind no decision added is refused")

    # --- one parent, or several (D-182) -----------------------------------------------
    bundle = "canis_lupus_familiaris/ROS_Cfam_1.0/lens_bundle/ensembl-116-107-1"
    p1 = {"path": "../../genome/ensembl-116/g.fa.gz", "sha256": "1" * 64}
    p2 = {"path": "../../annotation/ensembl-107/a.gtf.gz", "sha256": "2" * 64}
    two = dict(kind="lens_bundle", source="ensembl-116-107", version=1)

    rows, faults = faults_for("canis_lupus_familiaris/ROS_Cfam_1.0/index/x-1",
                              record(kind="index", source="x", version=1, parent=p1))
    expect(not faults and rows and rows[0]["parent"] == p1["path"],
           f"a single `parent` still validates, and its row names its path: {faults}")

    rows, faults = faults_for(bundle, record(**two, parents=[p1, p2]))
    expect(not faults and len(rows) == 1,
           f"a build with two `parents` validates: {faults}")
    expect(rows and rows[0]["parent"] == f"{p1['path']};{p2['path']}",
           "its row names every parent's path, in order, joined by ';'")

    _, faults = faults_for(bundle, record(**two, parent=p1, parents=[p1, p2]))
    expect(any("both parent and parents" in f for f in faults),
           "a record carrying both `parent` and `parents` is refused")

    _, faults = faults_for(bundle, record(**two, parents=p1))
    expect(any("parents is not a list" in f for f in faults),
           "`parents` that is not a list is refused")

    _, faults = faults_for(bundle, record(**two, parents=[]))
    expect(any("parents is empty" in f for f in faults),
           "an empty `parents` list is refused")

    _, faults = faults_for(bundle, record(**two, parents=[p1, {"path": p2["path"]}]))
    expect(any("parents[1]" in f and "no sha256" in f for f in faults),
           "a parent without a checksum is refused")

    _, faults = faults_for(bundle, record(**two, parents=[p1, "a path"]))
    expect(any("parents[1] is not a mapping" in f for f in faults),
           "a parent that is not a mapping is refused")

    # --- links name relative targets (inbox item of 2026-10-16) -----------------------
    with tempfile.TemporaryDirectory() as d:
        root = pathlib.Path(d)
        idx = "canis_lupus_familiaris/ROS_Cfam_1.0/index"
        write(root, f"{idx}/x-1", record(kind="index", source="x", version=1, parent=p1))
        (root / f"{idx}/y-1").mkdir()
        target = root / f"{idx}/y-1/g.fa"
        target.write_text(">1\nA\n")
        link = root / f"{idx}/x-1/g.fa"

        link.symlink_to(target)
        _, _, faults = build_index.build(root)
        expect(any("x-1/g.fa" in f and "absolute path" in f for f in faults),
               "an absolute link under a build is refused, even one that resolves")

        link.unlink()
        link.symlink_to("../y-1/g.fa")
        _, _, faults = build_index.build(root)
        expect(not faults, f"a relative link that resolves is accepted: {faults}")

        link.unlink()
        link.symlink_to("../y-1/missing.fa")
        _, _, faults = build_index.build(root)
        expect(any("does not resolve" in f for f in faults),
               "a relative link that does not resolve is refused")

        link.unlink()
        link.symlink_to("../../../../../outside.fa")
        _, _, faults = build_index.build(root)
        expect(any("leaves the store" in f for f in faults),
               "a relative link that leaves the store is refused")

        link.unlink()
        link.symlink_to(target)
        exempt = {f"{idx}/x-1": "superseded, kept as it is"}
        faults, skipped = build_index.link_check(root, exempt)
        expect(not faults, f"an exempt build's absolute link is not a fault: {faults}")
        expect(skipped == [f"{idx}/x-1: link check skipped (exempt: superseded, kept as it is)"],
               f"the exempt build is reported as skipped with its reason: {skipped}")

    expect(list(build_index.LINK_EXEMPT) == ["canis_lupus_familiaris/ROS_Cfam_1.0/index/faidict-1"],
           "faidict-1 is the one build exempt from the link check, by name")

    # --- the real store ----------------------------------------------------------------
    root = pathlib.Path("/references")
    if (root / "index.tsv").exists():
        _, rows, faults = build_index.build(root)
        expect(not faults, f"every build in {root} validates: {faults}")
        expect((root / "index.tsv").read_text() == build_index.build(root)[0],
               f"{root}/index.tsv matches the builds under it")

    print(f"\n{len(FAILED)} failure(s)" if FAILED else "\nall checks passed")
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main())
