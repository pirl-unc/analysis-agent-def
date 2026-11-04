#!/usr/bin/env python3
"""Import the staged snpEff database of lens bundle ensembl-116-107-2 into the reference store.

build_lens_bundle_2.sh stages the database on the host in <setup>/.staging/
lens_bundle-ensembl-116-107-2 and checks it there against lens_01 run silly_kirch. This copies it
into <store>/canis_lupus_familiaris/ROS_Cfam_1.0/lens_bundle/ensembl-116-107-2/, writes BUILD.yaml
and README.md, verifies every checksum again after the copy, and regenerates the store's index
(RAF-M08). It refuses, before writing anything, when:

  - the staging directory is not complete (no README.md, or a .incomplete twin exists);
  - a staged file is missing from files.sha256, or one listed there is missing or differs;
  - a check file under check/<clone>/ does not show the ANN unchanged but for the version, every
    transcript in quant.sf, and the kept counts lens_bundle_2.env pins;
  - the build directory exists already (a build never changes, RAF-M09).

    python3 tools/import_lens_bundle_2.py [--staging DIR] [--store DIR] [--date YYYY-MM-DD] [--env FILE]

Prints the build's path, its files, the SHA-256 of snpEffectPredictor.bin and of BUILD.yaml, and
the index generator's own lines. Exits 0 when imported and the index check passes, 1 on a refusal
or a failed verification, 2 on a usage error.
"""
import argparse
import datetime
import hashlib
import os
import pathlib
import re
import shutil
import subprocess
import sys

import yaml

SETUP = pathlib.Path(__file__).resolve().parents[1]
ENV = SETUP / "projects" / "Hess_DH82_Neoantigen_2026" / "lens_bundle" / "lens_bundle_2.env"
BUILD_REL = "canis_lupus_familiaris/ROS_Cfam_1.0/lens_bundle/ensembl-116-107-2"
SUPERSEDED_REL = "canis_lupus_familiaris/ROS_Cfam_1.0/lens_bundle/ensembl-116-107-1"


class Refused(Exception):
    pass


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def read_env(path):
    values = {}
    for line in path.read_text().splitlines():
        m = re.match(r'^([A-Z0-9_]+)="(.*)"$', line)
        if m:
            values[m.group(1)] = m.group(2)
    return values


def read_sums(staging):
    sums = {}
    for line in (staging / "files.sha256").read_text().splitlines():
        digest, name = line.split("  ", 1)
        sums[name] = digest
    return sums


def verify_tree(directory, sums):
    found = sorted(p.relative_to(directory).as_posix() for p in directory.rglob("*") if p.is_file())
    if found != sorted(sums):
        raise Refused("%s holds %s, files.sha256 lists %s" % (directory, found, sorted(sums)))
    for name, digest in sums.items():
        got = sha256(directory / name)
        if got != digest:
            raise Refused("%s/%s has SHA-256 %s, not %s" % (directory, name, got, digest))


def verify_checks(staging, env):
    rows = []
    for clone in env["CHECK_CLONES"].split():
        key = clone.replace("-", "_")
        for part, kept in (("all", None), ("snvs", env["CHECK_%s_KEPT_SNVS" % key]),
                           ("indels", env["CHECK_%s_KEPT_INDELS" % key])):
            path = staging / "check" / clone / ("%s.txt" % part)
            if not path.is_file():
                raise Refused("no check file %s" % path)
            text = path.read_text()
            if "other than by the version: 0" not in text:
                raise Refused("%s: the ANN differs from silly_kirch's by more than the version" % path)
            if "NOT IN quant.sf" in text or "EXPECTED" in text:
                raise Refused("%s: the check did not pass" % path)
            m = re.search(r"transcripts named (\d+), in quant.sf as written (\d+)", text)
            if not m or m.group(1) != m.group(2):
                raise Refused("%s: not every transcript named is in quant.sf" % path)
            if kept is not None and ("kept positions %s\n" % kept) not in text:
                raise Refused("%s: does not keep %s positions" % (path, kept))
            rows += text.splitlines()
    return rows


def readme_section(text, heading, fence):
    m = re.search(r"## %s\n.*?```%s\n(.*?)```" % (re.escape(heading), fence), text, re.S)
    return m.group(1) if m else ""


class Literal(str):
    pass


class Dumper(yaml.SafeDumper):
    pass


Dumper.add_representer(Literal, lambda d, s: d.represent_scalar("tag:yaml.org,2002:str", s, style="|"))
Dumper.add_representer(str, lambda d, s: d.represent_scalar(
    "tag:yaml.org,2002:str", s, style=">" if len(s) > 90 else None))


def build_record(staging, env, files, check_rows, date):
    readme = (staging / "README.md").read_text()
    software = re.search(r"^\| `%s` \| `[^`]+` \| `([0-9a-f]{64})` \| ([^|]+) \|$" % re.escape(env["SNPEFF_IMAGE"]),
                         readme, re.M)
    when = re.search(r"^- (Started .*)$", readme, re.M)
    tools = re.search(r"^- (apptainer version .*)$", readme, re.M)
    summary = readme_section(readme, "The build's summary lines", "text").strip()
    return {
        "species": "canis_lupus_familiaris",
        "assembly": "ROS_Cfam_1.0",
        "kind": "lens_bundle",
        "source": "ensembl-116-107",
        "version": "2",
        "date": date,
        "requested_by": "dantebortone@gmail.com",
        "requested_for": {
            "project": "Hess_DH82_Neoantigen_2026",
            "step": ("The canine LENS run lens_01 on v0.1.4, its rerun after silly_kirch: the snpEff database "
                     "that annotates the supplied variants (params.lens$annotation$vcfs_to_annotd_snv_indel_filtd_vcfs"
                     "$annot_tool_ref), with transcript names that the SNV and indel expression filter can match "
                     "to Salmon's. The user's option (a) of 2026-10-19, requested through the Meta-Agent's inbox "
                     "item of 2026-10-19 (project-manager-Hess_DH82_Neoantigen_2026)."),
        },
        "supersedes": {
            "path": "../ensembl-116-107-1",
            "part": "snpeff/ROS_Cfam_1.0.107",
            "reason": ("ensembl-116-107-1's snpEff database names each transcript with its version "
                       "(ENSCAFT00845000212.1), because snpEff 5.4 appends the GTF's transcript_version to "
                       "transcript_id; Salmon names it ENSCAFT00845000212, from the gffread FASTA of the same "
                       "GTF; lenstools filter-expressed-variants compares the two as strings, so lens_01 run "
                       "silly_kirch (2026-10-19) kept no SNV and no indel. Only the snpEff database is "
                       "superseded: the GTF, both proteomes and both BEDs of ensembl-116-107-1 are unchanged "
                       "and are not copied here. ensembl-116-107-1 stays as it is; silly_kirch's provenance "
                       "names it."),
        },
        "parents": [
            {"path": "../../genome/ensembl-116/" + pathlib.PurePath(env["GENOME_FILE"]).name,
             "sha256": env["GENOME_SHA256"]},
            {"path": "../../annotation/ensembl-107/" + pathlib.PurePath(env["GTF_FILE"]).name,
             "sha256": env["GTF_SHA256"]},
        ],
        "parent_notes": ("In order: the Ensembl 116 genome (the database's sequence) and the Ensembl 107 "
                         "annotation (its gene models), the two parents of ensembl-116-107-1's database. The "
                         "host script checked both SHA-256 before it started, and that the decompressed "
                         "annotation is ensembl-116-107-1's GTF (%s)." % env["GTF_UNCOMPRESSED_SHA256"]),
        "commands": Literal(readme_section(readme, "Commands, as run", "bash")),
        "software": {
            "snpeff": {
                "image": env["SNPEFF_IMAGE"],
                "pulled_by_digest": env["SNPEFF_DIGEST"],
                "sif_sha256": software.group(1) if software else "not in the staging README",
                "reports": software.group(2).strip() if software else "not in the staging README",
                "snpeff_jar_sha256": env["SNPEFF_JAR_SHA256"],
            },
            "host_run": when.group(1) if when else "not in the staging README",
            "tools": tools.group(1) if tools else "not in the staging README",
            "staging": "the RAFT assistant's .staging/lens_bundle-ensembl-116-107-2 (gitignored), with its "
                       "README.md, image, logs and check outputs",
        },
        "derivation": {
            "genes_gtf": ("the 107 annotation decompressed, with ' transcript_version \"N\";' removed from "
                          "every line by sed (%s lines changed; columns 1 to 8 unchanged); SHA-256 %s; "
                          "removed after the build" % (env["GTF_TRANSCRIPT_VERSION_LINES"], env["GENES_GTF_SHA256"])),
            "snpeff": ("snpEff build -gtf22 -noCheckCds -noCheckProtein of genome ROS_Cfam_1.0.107 from that GTF "
                       "and the 116 FASTA, as ensembl-116-107-1's; the directory holds the snpEff.config the run "
                       "passes as -c ${ref}/snpEff.config"),
            "build_summary": Literal(summary + "\n") if summary else "not in the staging README",
        },
        "verification": [
            "every staged file's SHA-256 against the host run's files.sha256, in staging and again in this "
            "directory after the copy (%d of %d)" % (len(files), len(files)),
            Literal("silly_kirch's two supplied VCFs annotated on the host with this database by snpeff.nf's "
                    "command, then tools/snpeff_salmon_name_match.py: each record's ANN equals the run's own "
                    "(ensembl-116-107-1) with the version removed and nothing else changed; every transcript "
                    "named is a Name in the clone's quant.sf; the expression filter keeps the pinned "
                    "positions:\n" + "\n".join(check_rows) + "\n"),
        ],
        "files": files,
        "total_size_bytes": sum(f["size_bytes"] for f in files),
        "notes": ("Pass the database as snpeff/ROS_Cfam_1.0.107 (the directory's name is the genome name). "
                  "For lens_01 on v0.1.4 it reaches the run by raft load-reference --sub-dir ensembl-116-107-2 "
                  "and lens.canine.reference_rerun.v0_1_4.config. A later reassembly that loads by the bare "
                  "name ROS_Cfam_1.0.107 now finds two databases in the store and must name this one by path."),
    }


def import_bundle(staging, store, date, env_path=ENV):
    env = read_env(env_path)
    if not (staging / "README.md").is_file():
        raise Refused("%s has no README.md: the host run did not finish" % staging)
    if pathlib.Path(str(staging) + ".incomplete").exists():
        raise Refused("%s.incomplete exists: a host run failed there" % staging)
    target = store / BUILD_REL
    if target.exists():
        raise Refused("%s exists already; a build never changes (RAF-M09)" % target)
    if not (store / SUPERSEDED_REL / "BUILD.yaml").is_file():
        raise Refused("no %s/BUILD.yaml, the build this one supersedes" % (store / SUPERSEDED_REL))
    sums = read_sums(staging)
    verify_tree(staging / "bundle", sums)
    check_rows = verify_checks(staging, env)

    shutil.copytree(staging / "bundle", target)
    verify_tree(target, sums)
    files = [{"name": name, "sha256": sums[name], "size_bytes": (target / name).stat().st_size}
             for name in sorted(sums)]
    record = build_record(staging, env, files, check_rows, date)
    (target / "BUILD.yaml").write_text(yaml.dump(record, Dumper=Dumper, sort_keys=False, width=100,
                                                 allow_unicode=False))
    (target / "README.md").write_text(
        "# Canine LENS reference bundle ensembl-116-107-2 (ROS_Cfam_1.0)\n\n"
        "The snpEff database `snpeff/ROS_Cfam_1.0.107/` of the Hess_DH82_Neoantigen_2026 canine LENS run, "
        "built as ensembl-116-107-1's (Ensembl 107 genes on the Ensembl 116 genome) from a GTF with "
        "`transcript_version` removed, so its annotations name transcripts without a version, as Salmon does. "
        "It supersedes ensembl-116-107-1's database and nothing else: the GTF, the two proteomes and the two "
        "BEDs stay in ensembl-116-107-1. Built on the host by `build_lens_bundle_2.sh` (%s) and checked there "
        "against lens_01 run silly_kirch; imported on %s.\n\n"
        "`BUILD.yaml` beside this file is the record: the two parents and their SHA-256, the commands as run, "
        "the image by digest, the check's counts, and every file's size and SHA-256.\n" % (
            record["software"]["host_run"], date))
    out = subprocess.run([sys.executable, str(store / "bin" / "build_index.py"), "--root", str(store)],
                         capture_output=True, text=True)
    check = subprocess.run([sys.executable, str(store / "bin" / "build_index.py"), "--root", str(store), "--check"],
                           capture_output=True, text=True)
    print("imported %s: %d file(s), %d bytes" % (target, len(files), record["total_size_bytes"]))
    for f in files:
        print("  %s  %s" % (f["sha256"], f["name"]))
    print("BUILD.yaml SHA-256 %s" % sha256(target / "BUILD.yaml"))
    print((out.stdout + out.stderr).strip())
    print("build_index.py --check: exit %d" % check.returncode)
    return 0 if out.returncode == 0 and check.returncode == 0 else 1


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--staging", default=str(SETUP / ".staging" / "lens_bundle-ensembl-116-107-2"))
    parser.add_argument("--store", default="/references")
    parser.add_argument("--date", default=datetime.date.today().isoformat())
    parser.add_argument("--env", default=str(ENV), help="the pins of build_lens_bundle_2.sh")
    args = parser.parse_args(argv)
    try:
        date = datetime.date.fromisoformat(args.date)
    except ValueError:
        parser.error("--date %r is not YYYY-MM-DD" % args.date)
    try:
        return import_bundle(pathlib.Path(args.staging), pathlib.Path(args.store), date, pathlib.Path(args.env))
    except Refused as exc:
        print("import_lens_bundle_2: refused: %s" % exc, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
