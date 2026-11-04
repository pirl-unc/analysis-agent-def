#!/usr/bin/env python3
"""Import the staged STAR 2.7.10a genome index of ROS_Cfam_1.0 into the reference store.

build_star_index.sbatch, a Slurm job the user submits, stages the index on the host in
<setup>/.staging/index-star-2.7.10a. This copies index_files/ into
<store>/canis_lupus_familiaris/ROS_Cfam_1.0/index/star-2.7.10a/, makes beside it the relative
link to the genome that LENS's index cache needs to count the index as present, writes BUILD.yaml
and README.md, verifies every checksum again after the copy, makes the build read-only, and
regenerates the store's index (RAF-M08). It refuses, before writing anything, when:

  - the staging directory is not complete (no README.md or job.txt, or a .incomplete twin exists);
  - a staged file is missing from files.sha256, or one listed there is missing or differs;
  - index_files/ holds a Log.out, or lacks a file every STAR index holds;
  - chrNameLength.txt does not hold the names and lengths of the parent genome's .fai;
  - the parent genome does not have the SHA-256 its build records;
  - the build directory exists already (a build never changes, RAF-M09).

    python3 tools/import_star_index.py [--staging DIR] [--store DIR] [--date YYYY-MM-DD]

Prints the build's path, its size, each file's SHA-256, the SHA-256 of BUILD.yaml and the index
generator's own lines. Exits 0 when imported and the index check passes, 1 on a refusal or a
failed verification, 2 on a usage error.
"""
import argparse
import datetime
import hashlib
import os
import pathlib
import re
import shutil
import stat
import subprocess
import sys

import yaml

SETUP = pathlib.Path(__file__).resolve().parents[1]
BUILD_REL = "canis_lupus_familiaris/ROS_Cfam_1.0/index/star-2.7.10a"
GENOME_NAME = "Canis_lupus_familiaris.ROS_Cfam_1.0.dna.toplevel.fa"
PARENT_REL = "../rsamtools-2.22.0/" + GENOME_NAME
PARENT_SHA256 = "40add5042149ff612c6fbbb512227e82555fe8d50d58b98d5c09ccce696e114f"
IMAGE_NAME = "quay.io/biocontainers/star:2.7.10a--h9ee0642_0"
IMAGE_SHA256 = "b2b614865a85c28774f7d424cf7942b2985de937618e731ba1ae86dfb7ee42a0"
EXPECTED = ["Genome", "SA", "SAindex", "chrName.txt", "chrLength.txt", "chrStart.txt",
            "chrNameLength.txt", "genomeParameters.txt"]


class Refused(Exception):
    pass


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def read_sums(staging):
    sums = {}
    for line in (staging / "files.sha256").read_text().splitlines():
        digest, name = line.split("  ", 1)
        sums[name] = digest
    return sums


def verify_tree(directory, sums):
    """directory holds index_files/ and exactly the files sums names, each with its SHA-256."""
    found = sorted(p.relative_to(directory).as_posix()
                   for p in (directory / "index_files").rglob("*") if p.is_file())
    if found != sorted(sums):
        raise Refused("%s/index_files holds %s, files.sha256 lists %s" % (directory, found, sorted(sums)))
    for name, digest in sums.items():
        got = sha256(directory / name)
        if got != digest:
            raise Refused("%s/%s has SHA-256 %s, not %s" % (directory, name, got, digest))


def verify_content(staging, genome):
    index = staging / "index_files"
    if (index / "Log.out").exists():
        raise Refused("%s/Log.out exists; the stage removes it, so a run's cache would differ" % index)
    for name in EXPECTED:
        if not (index / name).is_file() or (index / name).stat().st_size == 0:
            raise Refused("%s/%s is missing or empty" % (index, name))
    fai = [line.split("\t")[:2] for line in pathlib.Path(str(genome) + ".fai").read_text().splitlines()]
    names = [line.split("\t")[:2] for line in (index / "chrNameLength.txt").read_text().splitlines()]
    if fai != names:
        raise Refused("%s/chrNameLength.txt does not hold the names and lengths of %s.fai" % (index, genome))
    return len(names)


def staged_fields(staging):
    readme = (staging / "README.md").read_text()
    job = dict(line.split(": ", 1) for line in (staging / "job.txt").read_text().splitlines() if ": " in line)
    commands = re.search(r"## Commands, as run\n.*?```bash\n(.*?)```", readme, re.S)
    software = re.search(r"^\| `%s` \| `([^`]+)` \| `([0-9a-f]{64})` \| ([^|]+) \|$" % re.escape(IMAGE_NAME),
                         readme, re.M)
    if not commands or not software:
        raise Refused("%s/README.md lacks the commands or the image row the job writes" % staging)
    if software.group(2) != IMAGE_SHA256:
        raise Refused("the staged index was built with an image of SHA-256 %s, not %s"
                      % (software.group(2), IMAGE_SHA256))
    return commands.group(1), software.group(1), software.group(3).strip(), job


class Literal(str):
    pass


class Dumper(yaml.SafeDumper):
    pass


Dumper.add_representer(Literal, lambda d, s: d.represent_scalar("tag:yaml.org,2002:str", s, style="|"))
Dumper.add_representer(str, lambda d, s: d.represent_scalar(
    "tag:yaml.org,2002:str", s, style=">" if len(s) > 90 else None))


def build_record(files, sequences, commands, image_src, reports, job, date):
    total =sum(f["size_bytes"] for f in files)
    return {
        "species": "canis_lupus_familiaris",
        "assembly": "ROS_Cfam_1.0",
        "kind": "index",
        "source": "star",
        "version": "2.7.10a",
        "date": date,
        "requested_by": "dantebortone@gmail.com",
        "requested_for": {
            "project": "Hess_DH82_Neoantigen_2026",
            "step": ("The canine LENS run's RNA alignment: star_index then star_map in manifest_to_alns "
                     "(alignment.nf at lens-v1.9.2, included by lens.nf as manifest_to_rna_alns), so a run "
                     "reads this index from its cache instead of building it, 1 to 2 hours on 16 cores, "
                     "after each reassembly. The RAFT assistant's request of 2026-10-17, accepted by the user "
                     "on 2026-10-19; the Meta-Agent's inbox item of 2026-10-20."),
        },
        "parent": {"path": PARENT_REL, "sha256": PARENT_SHA256},
        "parent_notes": ("The uncompressed Ensembl 116 genome as index/rsamtools-2.22.0 holds it, the FASTA "
                         "every canine aln_ref names and index/bwa-0.7.19 was built from. The job checked its "
                         "SHA-256 before it started; the import checked it again."),
        "links": [{"name": GENOME_NAME, "target": PARENT_REL, "target_sha256": PARENT_SHA256}],
        "link_purpose": ("LENS's star_index keeps its index under <shared_dir>/<genome file name>/star_index "
                         "(storeDir) and counts it as present only when the genome's own name stands beside "
                         "index_files/. A run reaches this build through a link at that path, so the link is "
                         "part of the build. It is relative, so it resolves wherever the store is mounted."),
        "commands": Literal(commands),
        "software": {
            "star": {
                "image": IMAGE_NAME,
                "image_sha256": IMAGE_SHA256,
                "copied_from": image_src,
                "reports": reports,
                "named_by": ("label star_container in the assembly's workflow/nextflow.config, for star_index "
                             "and star_map, in every canine release so far (v0.1.0 to v0.1.4)"),
            },
            "staging": "the RAFT assistant's .staging/index-star-2.7.10a (gitignored), with README.md, "
                       "job.txt, the image and STAR's logs",
        },
        "parameters": ("none beyond the stage's own: the canine configuration's aln_tool_parameters has no "
                       "star_index entry. The annotation is not an input: star_map inserts the GTF's junctions "
                       "at mapping time (--sjdbGTFfile), so this index serves any annotation on this genome."),
        "job": job,
        "verification": [
            "the genome's SHA-256 against index/rsamtools-2.22.0/BUILD.yaml, by the job before STAR and by "
            "the import",
            "STAR in the image reports 2.7.10a",
            "index_files/ holds %s, none empty, and no Log.out" % ", ".join(EXPECTED),
            "chrNameLength.txt equals columns 1 and 2 of the genome's .fai: %d sequences" % sequences,
            "every file's SHA-256 against the job's files.sha256, in staging and again in this directory "
            "after the copy (%d of %d)" % (len(files), len(files)),
        ],
        "files": files,
        "total_size_bytes": total,
        "notes": ("Read-only: the files are mode 0444 and the directories 0555, so a run cannot write into "
                  "the build through its link. A run uses it by two lines in its run directory before launch: "
                  "mkdir -p shared/%s and a link shared/%s/star_index naming this directory by its host path, "
                  "then raft update-mounts --project-id <project> --dir shared. A release that moves "
                  "star_container to another STAR needs its own star-<version> build." % (GENOME_NAME, GENOME_NAME)),
    }


def make_read_only(target):
    for root, dirs, names in os.walk(target):
        for name in names:
            p = os.path.join(root, name)
            if not os.path.islink(p):
                os.chmod(p, stat.S_IRUSR | stat.S_IRGRP | stat.S_IROTH)
    for root, dirs, names in os.walk(target, topdown=False):
        os.chmod(root, 0o2555)


def import_index(staging, store, date):
    if pathlib.Path(str(staging) + ".incomplete").exists():
        raise Refused("%s.incomplete exists: a job failed there" % staging)
    for name in ("README.md", "job.txt", "files.sha256"):
        if not (staging / name).is_file():
            raise Refused("%s has no %s: the job did not finish" % (staging, name))
    target = store / BUILD_REL
    if target.exists():
        raise Refused("%s exists already; a build never changes (RAF-M09)" % target)
    genome = (target / PARENT_REL).resolve()
    if not genome.is_file():
        raise Refused("no parent genome %s" % genome)
    got = sha256(genome)
    if got != PARENT_SHA256:
        raise Refused("%s has SHA-256 %s, not %s" % (genome, got, PARENT_SHA256))
    sums = read_sums(staging)
    verify_tree(staging, sums)
    sequences = verify_content(staging, genome)
    commands, image_src, reports, job = staged_fields(staging)

    target.mkdir(parents=False)
    shutil.copytree(staging / "index_files", target / "index_files")
    verify_tree(target, sums)
    os.symlink(PARENT_REL, target / GENOME_NAME)
    if sha256(target / GENOME_NAME) != PARENT_SHA256:
        raise Refused("the link %s does not resolve to the parent" % (target / GENOME_NAME))
    files = [{"name": name, "sha256": sums[name], "size_bytes": (target / name).stat().st_size}
             for name in sorted(sums)]
    record = build_record(files, sequences, commands, image_src, reports, job, date)
    (target / "BUILD.yaml").write_text(yaml.dump(record, Dumper=Dumper, sort_keys=False, width=100,
                                                 allow_unicode=False))
    (target / "README.md").write_text(
        "# STAR 2.7.10a genome index of ROS_Cfam_1.0\n\n"
        "The index LENS's `star_index` would build from the Ensembl 116 genome, built once by the same "
        "command in the same image (`%s`), so canine runs read it instead of building it. `index_files/` "
        "is what STAR wrote, without `Log.out`; `%s` beside it is a relative link to the genome in "
        "`../rsamtools-2.22.0/`, which LENS's cache needs to count the index as present. Built by Slurm job "
        "%s on the host and imported on %s.\n\n"
        "`BUILD.yaml` beside this file is the record: the parent and its SHA-256, the command as run, the "
        "image by SHA-256, the job, the checks, and every file's size and SHA-256.\n"
        % (IMAGE_NAME, GENOME_NAME, job.get("slurm_job_id", "unknown"), date))
    out = subprocess.run([sys.executable, str(store / "bin" / "build_index.py"), "--root", str(store)],
                         capture_output=True, text=True)
    check = subprocess.run([sys.executable, str(store / "bin" / "build_index.py"), "--root", str(store), "--check"],
                           capture_output=True, text=True)
    make_read_only(target)
    print("imported %s: %d file(s), %d bytes (%.1f GB)" % (target, len(files), record["total_size_bytes"],
                                                          record["total_size_bytes"] / 1e9))
    for f in files:
        print("  %s  %s" % (f["sha256"], f["name"]))
    print("BUILD.yaml SHA-256 %s" % sha256(target / "BUILD.yaml"))
    print((out.stdout + out.stderr).strip())
    print("build_index.py --check: exit %d" % check.returncode)
    return 0 if out.returncode == 0 and check.returncode == 0 else 1


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--staging", default=str(SETUP / ".staging" / "index-star-2.7.10a"))
    parser.add_argument("--store", default="/references")
    parser.add_argument("--date", default=datetime.date.today().isoformat())
    args = parser.parse_args(argv)
    try:
        date = datetime.date.fromisoformat(args.date)
    except ValueError:
        parser.error("--date %r is not YYYY-MM-DD" % args.date)
    try:
        return import_index(pathlib.Path(args.staging), pathlib.Path(args.store), date)
    except Refused as exc:
        print("import_star_index: refused: %s" % exc, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
