#!/usr/bin/env python3
"""Write two derived reference builds for the canine liftover, into the lab store.

A UCSC liftOver chain names its contigs in UCSC's vocabulary on the source side and
the target assembly's own on the target side. The Ensembl FASTA files in the store
use Ensembl names. All three disagree, so Picard `LiftoverVcf` would refuse or lift
nothing (D-134). This writes:

  <assembly>/liftover/<source>-<version>/            the chain as published
  <assembly>/liftover/<source>-<version>-ensembl-names/   the same chain, renamed

The rename is by sequence length, read from the two FASTA indexes, and a contig
whose length matches no sequence or more than one is refused rather than guessed:
a wrong contig map would corrupt every lifted position silently. Every chain whose
either side cannot be translated is dropped, counted and named in BUILD.yaml.

    build_liftover_chain.py --chain FILE --source-fai FILE --target-fai FILE \\
        --store DIR --assembly ROS_Cfam_1.0 --species canis_lupus_familiaris \\
        --source-url URL --source-sha256 SHA --project NAME --step TEXT [--dry-run]

It writes no build when anything is refused, and it never overwrites a build that
exists, because a build is immutable.
"""
import argparse
import gzip
import hashlib
import shutil
import sys
from datetime import date
from pathlib import Path


def fai_lengths(path):
    """{name: length} from a .fai, and {length: [names]} to match by."""
    by_name, by_len = {}, {}
    for line in Path(path).read_text().splitlines():
        if not line.strip():
            continue
        f = line.split("\t")
        name, length = f[0], int(f[1])
        by_name[name] = length
        by_len.setdefault(length, []).append(name)
    return by_name, by_len


def candidates(name):
    """The index names a UCSC name could be, by UCSC's own conventions: `chr1` is
    `1`, and an unplaced `chrUn_JH373702` is the accession `JH373702`, which an
    index usually carries with a version suffix."""
    stems = [name]
    for prefix in ("chrUn_", "chr"):
        if name.startswith(prefix):
            stems.append(name[len(prefix):])
    out = []
    for stem in stems:
        out.append(stem)
        out.extend(f"{stem}.{v}" for v in (1, 2, 3))
    return out


def translate(name, length, by_len, by_name):
    """The target index's name for one chain contig, or a reason it has none.

    A candidate derived from the name is taken only when the lengths also agree, so
    the name proposes and the length decides. Where no name matches, a length that
    picks out exactly one sequence is enough; a length shared by several is refused
    rather than guessed, because a wrong contig map corrupts every lifted position
    without saying so."""
    for cand in candidates(name):
        if cand in by_name and by_name[cand] == length:
            return cand, None
    if name in by_name:
        return None, f"{name} is in the index at length {by_name[name]}, not {length}"
    hits = by_len.get(length) or []
    if len(hits) == 1:
        return hits[0], None
    if not hits:
        return None, f"{name} ({length} bases) matches no sequence in the index"
    return None, (f"{name} ({length} bases) matches no name and {len(hits)} lengths: "
                  f"{', '.join(sorted(hits))}")


def rename(chain_text, src, tgt):
    """The chain with both sides' contig names translated. Returns the new text,
    how many chain blocks were kept and dropped, and why each was dropped."""
    src_by_name, src_by_len = src
    tgt_by_name, tgt_by_len = tgt
    out, kept, dropped, reasons = [], 0, 0, {}
    keep = False
    for line in chain_text.splitlines():
        if line.startswith("chain"):
            f = line.split()
            # chain score tName tSize tStrand tStart tEnd qName qSize qStrand qStart qEnd id
            t_new, t_why = translate(f[2], int(f[3]), src_by_len, src_by_name)
            q_new, q_why = translate(f[7], int(f[8]), tgt_by_len, tgt_by_name)
            if t_new is None or q_new is None:
                keep = False
                dropped += 1
                why = t_why or q_why
                reasons[why] = reasons.get(why, 0) + 1
                continue
            keep = True
            kept += 1
            f[2], f[7] = t_new, q_new
            out.append(" ".join(f))
        elif keep:
            out.append(line)
    return "\n".join(out) + "\n", kept, dropped, reasons


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def build_yaml(fields, files):
    lines = []
    for k, v in fields.items():
        if isinstance(v, dict):
            lines.append(f"{k}:")
            for k2, v2 in v.items():
                lines.append(f"  {k2}: {v2}")
        else:
            lines.append(f"{k}: {v}")
    lines.append("files:")
    total = 0
    for p in files:
        size = p.stat().st_size
        total += size
        lines.append(f"  - name: {p.name}")
        lines.append(f"    sha256: {sha256(p)}")
        lines.append(f"    size_bytes: {size}")
    lines.append(f"total_size_bytes: {total}")
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--chain", required=True)
    ap.add_argument("--source-fai", required=True)
    ap.add_argument("--target-fai", required=True)
    ap.add_argument("--store", required=True)
    ap.add_argument("--species", required=True)
    ap.add_argument("--assembly", required=True)
    ap.add_argument("--source", default="ucsc")
    ap.add_argument("--version", default="canfam3")
    ap.add_argument("--source-url", required=True)
    ap.add_argument("--source-sha256", required=True)
    ap.add_argument("--project", required=True)
    ap.add_argument("--step", required=True)
    ap.add_argument("--requested-by", default="dantebortone@gmail.com")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    chain = Path(a.chain)
    got = sha256(chain)
    if got != a.source_sha256:
        print(f"the chain's sha256 is {got}, not the {a.source_sha256} given")
        return 1
    src = fai_lengths(a.source_fai)
    tgt = fai_lengths(a.target_fai)
    text = gzip.decompress(chain.read_bytes()).decode()
    renamed, kept, dropped, reasons = rename(text, src, tgt)
    print(f"{kept} chain(s) renamed, {dropped} dropped")
    for why, n in sorted(reasons.items(), key=lambda x: -x[1]):
        print(f"  - {n}x {why}")
    if not kept:
        print("nothing translated; no build written")
        return 1
    if a.dry_run:
        return 0

    root = Path(a.store) / a.species / a.assembly / "liftover"
    plain = root / f"{a.source}-{a.version}"
    named = root / f"{a.source}-{a.version}-ensembl-names"
    for d in (plain, named):
        if (d / "BUILD.yaml").exists():
            print(f"{d} is already a build, and a build is immutable; nothing written")
            return 1
    plain.mkdir(parents=True)
    shutil.copy2(chain, plain / chain.name)
    (plain / "BUILD.yaml").write_text(build_yaml({
        "species": a.species, "assembly": a.assembly, "kind": "liftover",
        "source": a.source, "version": a.version, "date": date.today().isoformat(),
        "requested_by": a.requested_by,
        "requested_for": {"project": a.project, "step": a.step},
        "url": a.source_url,
    }, [plain / chain.name]))

    named.mkdir(parents=True)
    out = named / chain.name.replace(".over.chain.gz", ".ensembl-names.over.chain.gz")
    out.write_bytes(gzip.compress(renamed.encode()))
    (named / "BUILD.yaml").write_text(build_yaml({
        "species": a.species, "assembly": a.assembly, "kind": "liftover",
        "source": a.source, "version": f"{a.version}-ensembl-names",
        "date": date.today().isoformat(), "requested_by": a.requested_by,
        "requested_for": {"project": a.project, "step": a.step},
        "parent": {"path": f"../{plain.name}/{chain.name}", "sha256": got},
        "renamed_by": "raft_assistant tools/build_liftover_chain.py",
        "method": ("both sides' contig names translated to the Ensembl FASTA indexes' "
                   "names by sequence length; a contig matching no sequence or more "
                   "than one is refused, and its chains dropped"),
        "chains_kept": kept, "chains_dropped": dropped,
    }, [out]))
    print(f"wrote {plain}")
    print(f"wrote {named}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
