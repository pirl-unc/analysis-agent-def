#!/usr/bin/env python3
"""Write a sequence dictionary build for a FASTA already in the lab reference store.

Picard and the GATK-style tools read a `.dict` beside the FASTA they are given, and
a reference build in the store is immutable, so the dictionary cannot be added to
the build that holds the FASTA. This writes a new build that holds the real `.dict`
and a symlink to the FASTA and its index, so one directory satisfies a tool that
expects all three together and the 2.4 GB of sequence is not copied (D-134).

    build_sequence_dict.py --fasta FILE --store DIR --species NAME \\
        --assembly NAME --name faidict-1 --project NAME --step TEXT

The `@SQ` lines come from the FASTA index, so they are the same names and lengths
Picard's CreateSequenceDictionary would write. `M5`, the checksum of each sequence,
is omitted: it is optional, the tools that need it say so, and computing it means
reading every base. A dictionary written by Picard itself is a separate build, and
a build is never edited.
"""
import argparse
import hashlib
import sys
from datetime import date
from pathlib import Path


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def dict_text(fai, fasta_name):
    lines = ["@HD\tVN:1.6"]
    for line in Path(fai).read_text().splitlines():
        if not line.strip():
            continue
        f = line.split("\t")
        lines.append(f"@SQ\tSN:{f[0]}\tLN:{f[1]}\tUR:file:{fasta_name}")
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--fasta", required=True, help="the FASTA inside its existing build")
    ap.add_argument("--store", required=True)
    ap.add_argument("--species", required=True)
    ap.add_argument("--assembly", required=True)
    ap.add_argument("--name", default="faidict-1", help="<source>-<version> for the new build")
    ap.add_argument("--project", required=True)
    ap.add_argument("--step", required=True)
    ap.add_argument("--requested-by", default="dantebortone@gmail.com")
    a = ap.parse_args()

    fasta = Path(a.fasta)
    fai = Path(str(fasta) + ".fai")
    for p in (fasta, fai):
        if not p.exists():
            print(f"{p} does not exist")
            return 1

    dest = Path(a.store) / a.species / a.assembly / "index" / a.name
    if (dest / "BUILD.yaml").exists():
        print(f"{dest} is already a build, and a build is immutable; nothing written")
        return 1
    dest.mkdir(parents=True)
    out = dest / (fasta.name.rsplit(".", 1)[0] + ".dict")
    out.write_text(dict_text(fai, fasta.name))
    for p in (fasta, fai):
        (dest / p.name).symlink_to(p)

    sequences = sum(1 for l in out.read_text().splitlines() if l.startswith("@SQ"))
    (dest / "BUILD.yaml").write_text(
        f"""species: {a.species}
assembly: {a.assembly}
kind: index
source: {a.name.rsplit('-', 1)[0]}
version: {a.name.rsplit('-', 1)[1]}
date: {date.today().isoformat()}
requested_by: {a.requested_by}
requested_for:
  project: {a.project}
  step: >-
    {a.step}
parent:
  path: {Path('..') / fasta.parent.name / fasta.name}
  sha256: {sha256(fasta)}
method: >-
  The @SQ lines are the names and lengths of the parent's FASTA index, so they are
  what Picard CreateSequenceDictionary would write. M5 is omitted: it is optional and
  computing it means reading every base. The FASTA and its index are symlinks to the
  parent build, because a tool reads the dictionary from the FASTA's own directory and
  a build is immutable, so the sequence is not copied.
sequences: {sequences}
files:
  - name: {out.name}
    sha256: {sha256(out)}
    size_bytes: {out.stat().st_size}
total_size_bytes: {out.stat().st_size}
""")
    print(f"wrote {dest}: {sequences} sequences")
    return 0


if __name__ == "__main__":
    sys.exit(main())
