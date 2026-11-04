#!/usr/bin/env python3
"""Build a synthetic read pair in the layout of Takara SMART-Seq Mouse TCR (with UMIs) libraries.

The pair tests MiXCR's UMI correction: a handful of mouse TRB molecules, each read a known
number of times, two of them also read once with an error in their UMI. MiXCR 4.7.0 folds
such a read into its molecule only when the error is likely given the molecule's reads and
the error base's quality (`mixcr_folds` below), so one error base is at Q15, which the
preset's settings fold, and the other at Q40, which they keep as a molecule. The layout is the one
the Meta-Agent's inbox item of 2026-10-26 gives for the Dotti_B7H3CART_2026 libraries:

* read 2: a 12-base UMI, `GTAC`, `GGG`, then the transcript from its 5' end (5' UTR,
  leader, V, D, J, C);
* read 1: 7 variable bases, `TT`, then the mouse TRBC primer `GGGTGGAGTCACATTTCTCAGATCC`
  and on into the transcript's reverse complement, from C back towards V.

Gene segments come from the mouse entry of a repseqio library (the JSON that MiXCR bundles,
`libraries/repseqio.v5.1.json` inside `mixcr.jar`), so MiXCR aligns the reads against the
same genes it calls. Every transcript uses TRBC2, the C gene whose start holds the primer.

    python3 make_takara_umi_pair.py --library repseqio.v5.1.json --out DIR

DIR must not exist yet. It receives `takara_umi_R1.fastq.gz`, `takara_umi_R2.fastq.gz` and
`expected_counts.tsv`, which states, for each clonotype, its genes, its CDR3, whether it is
productive, the reads, molecules and distinct UMIs built, its error read, and the molecule
count MiXCR's correction reports for it under the preset's settings. The output
is byte-identical from run to run.
"""
import argparse
import gzip
import itertools
import json
import math
import os
import random
import sys

UMI_LENGTH = 12
R2_LINKER = "GTAC" + "GGG"
R1_VARIABLE_LENGTH = 7
R1_SPACER_END = "TT"
TRBC_PRIMER = "GGGTGGAGTCACATTTCTCAGATCC"
READ_LENGTH = 301
SEED = 20261026
MOUSE_TAXON = 10090
C_GENE = "TRBC2*00"

# label, V, D, J, N before D, N after D, productive, reads per molecule.
CLONOTYPES = [
    ("A", "TRBV13-2*00", "TRBD1*00", "TRBJ2-7*00", "GG", "CC", True, [5, 4, 3]),
    ("B", "TRBV19*00", "TRBD2*00", "TRBJ1-1*00", "GG", "CC", True, [6, 2]),
    ("C", "TRBV5*00", "TRBD1*00", "TRBJ2-1*00", "GG", "C", True, [7]),
    ("D", "TRBV1*00", "TRBD2*00", "TRBJ2-5*00", "GG", "CC", False, [4, 4]),
]
# One extra read of a clonotype's first molecule, its UMI changed at one position, that base
# at the quality given; every other base is Q40. Label, UMI position (0-based), quality.
ERROR_READS = [("A", 6, 15), ("B", 6, 40)]
TOP_QUALITY = 40

# refineTagsAndSort's settings in the preset takara-mouse-rna-tcr-umi-smarseq (MiXCR 4.7.0).
CORRECTION_POWER = 0.001
BACKGROUND_SUBSTITUTION_RATE = 0.001
MIN_QUALITY = 12

COMPLEMENT = str.maketrans("ACGTN", "TGCAN")
CODONS = {
    "".join(c): aa
    for c, aa in zip(
        itertools.product("TCAG", repeat=3),
        "FFLLSSSSYY**CC*WLLLLPPPPHHQQRRRRIIIMTTTTNNKKSSRRVVVVAAAADDEEGGGG",
    )
}


class InputError(Exception):
    """A library the builder cannot use."""


def revcomp(s):
    return s.translate(COMPLEMENT)[::-1]


def translate(s):
    return "".join(CODONS.get(s[i:i + 3], "X") for i in range(0, len(s) - 2, 3))


class Library:
    """The mouse genes of a repseqio library, with their embedded sequence fragments."""

    def __init__(self, path):
        with open(path, encoding="utf8") as fo:
            entries = json.load(fo)
        mouse = [e for e in entries if e.get("taxonId") == MOUSE_TAXON]
        if len(mouse) != 1:
            raise InputError(f"{path}: {len(mouse)} entries for taxon {MOUSE_TAXON}, expected 1")
        self.fragments = mouse[0]["sequenceFragments"]
        self.genes = {g["name"]: g for g in mouse[0]["genes"]}

    def gene(self, name):
        if name not in self.genes:
            raise InputError(f"gene {name} is not in the mouse library")
        return self.genes[name]

    def span(self, name, begin, end):
        gene = self.gene(name)
        points = gene["anchorPoints"]
        a, b = points[begin], points[end]
        for f in self.fragments:
            if f["uri"] == gene["baseSequence"] and f["range"]["from"] <= a and b <= f["range"]["to"]:
                return f["sequence"][a - f["range"]["from"]:b - f["range"]["from"]].upper()
        raise InputError(f"{name}: no fragment holds {begin}..{end}")


def build_transcript(lib, v, d, j, n1, n2):
    """Return (transcript, CDR3 nucleotides, VDJ region from FR1 to the end of J)."""
    utr_leader = lib.span(v, "UTR5Begin", "VIntronBegin") + lib.span(v, "L2Begin", "FR1Begin")
    v_region = lib.span(v, "FR1Begin", "VEnd")
    v_cdr3 = lib.span(v, "CDR3Begin", "VEnd")
    d_seq = lib.span(d, "DBegin", "DEnd")
    j_cdr3 = lib.span(j, "JBegin", "FR4Begin")
    j_seq = lib.span(j, "JBegin", "FR4End")
    c_seq = lib.span(C_GENE, "CBegin", "CExon1End")
    vdj = v_region + n1 + d_seq + n2 + j_seq
    cdr3 = v_cdr3 + n1 + d_seq + n2 + j_cdr3
    return utr_leader + vdj + c_seq, cdr3, vdj


def productive(cdr3, vdj):
    return len(cdr3) % 3 == 0 and "*" not in translate(vdj)


def error_rate(quality):
    return 10 ** (-quality / 10)


def poisson_cdf(lam, k):
    return sum(math.exp(-lam) * lam ** i / math.factorial(i) for i in range(k + 1))


def critical_lambda():
    """The expected error count at which P(N <= 1) = 1 - correctionPower (MiXCR's Brent solve)."""
    lo, hi = 1e-6, 1.0
    for _ in range(100):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if poisson_cdf(mid, 1) > 1 - CORRECTION_POWER else (lo, mid)
    return lo


def mixcr_folds(parent_reads, variant_reads, quality):
    """Whether refineTagsAndSort folds a UMI one substitution from its parent into it.

    Read from MiXCR 4.7.0's corrector (obfuscated as com.milaboratory.o.gn in mixcr.jar):
    a parent of c reads searches neighbours at one substitution only if c times the worst
    error rate, background plus the error of a base at minQuality, reaches the critical
    expected count; a neighbour with no more reads than the parent is folded when
    lambda = c * (error rate of the neighbour's mean quality at that base + background) is at
    least that count and P(Poisson(lambda) <= neighbour reads) < 1 - correctionPower.
    """
    crit = critical_lambda()
    worst = min(1.0, BACKGROUND_SUBSTITUTION_RATE + error_rate(MIN_QUALITY))
    if parent_reads * worst < crit or variant_reads > parent_reads or quality < MIN_QUALITY:
        return False
    lam = parent_reads * (error_rate(quality) + BACKGROUND_SUBSTITUTION_RATE)
    return lam >= crit and poisson_cdf(lam, variant_reads) < 1 - CORRECTION_POWER


def make_umis(rng, count):
    """Return COUNT random UMIs, each at least 5 substitutions from every other."""
    umis = []
    while len(umis) < count:
        u = "".join(rng.choice("ACGT") for _ in range(UMI_LENGTH))
        if all(sum(a != b for a, b in zip(u, o)) >= 5 for o in umis):
            umis.append(u)
    return umis


def with_error(umi, position):
    old = umi[position]
    new = "A" if old != "A" else "C"
    return umi[:position] + new + umi[position + 1:]


def read_pair(rng, umi, transcript, error=None):
    primer_site = transcript.find(revcomp(TRBC_PRIMER))
    if primer_site < 0:
        raise InputError("the TRBC primer does not match the C gene's start")
    spacer = "".join(rng.choice("ACGT") for _ in range(R1_VARIABLE_LENGTH))
    r1 = spacer + R1_SPACER_END + revcomp(transcript[:primer_site + len(TRBC_PRIMER)])
    r2 = umi + R2_LINKER + transcript
    if len(r1) < READ_LENGTH or len(r2) < READ_LENGTH:
        raise InputError("a transcript is shorter than a read")
    q2 = [chr(33 + TOP_QUALITY)] * READ_LENGTH
    if error is not None:
        q2[error[0]] = chr(33 + error[1])
    return r1[:READ_LENGTH], r2[:READ_LENGTH], "".join(q2)


def build(library_path, out_dir):
    lib = Library(library_path)
    rng = random.Random(SEED)
    molecules = sum(len(c[7]) for c in CLONOTYPES)
    umis = iter(make_umis(rng, molecules))
    pairs, rows = [], []
    errors = {label: (position, quality) for label, position, quality in ERROR_READS}
    for label, v, d, j, n1, n2, want_productive, reads_per_molecule in CLONOTYPES:
        transcript, cdr3, vdj = build_transcript(lib, v, d, j, n1, n2)
        if productive(cdr3, vdj) != want_productive:
            raise InputError(f"clonotype {label}: productive is {not want_productive}, built to be {want_productive}")
        reads = 0
        for number, count in enumerate(reads_per_molecule):
            umi = next(umis)
            for _ in range(count):
                pairs.append((f"{label}_m{number + 1}", umi, transcript, None))
            reads += count
            if label in errors and number == 0:
                position, quality = errors[label]
                pairs.append((f"{label}_m1_umi_error", with_error(umi, position), transcript, errors[label]))
                reads += 1
        molecules = len(reads_per_molecule)
        umi_count = molecules + (1 if label in errors else 0)
        if label in errors:
            quality = errors[label][1]
            folds = mixcr_folds(reads_per_molecule[0], 1, quality)
            error_text = f"1 read of m1, UMI base {errors[label][0] + 1} at Q{quality}"
            parent, err_q = str(reads_per_molecule[0]), str(quality)
        else:
            folds, error_text, parent, err_q = True, "none", "", ""
        rows.append([label, v, d, j, cdr3, translate(cdr3), "yes" if want_productive else "no",
                     str(reads), str(molecules), str(umi_count), error_text, parent, err_q,
                     str(molecules if folds else umi_count)])
    rng.shuffle(pairs)

    os.makedirs(out_dir)
    r1_lines, r2_lines = [], []
    for index, (name, umi, transcript, error) in enumerate(pairs, start=1):
        r1, r2, q2 = read_pair(rng, umi, transcript, error)
        header = f"@synth:{index}:{name}"
        r1_lines += [f"{header} 1:N:0:1", r1, "+", chr(33 + TOP_QUALITY) * len(r1)]
        r2_lines += [f"{header} 2:N:0:1", r2, "+", q2]
    for name, lines in (("takara_umi_R1.fastq.gz", r1_lines), ("takara_umi_R2.fastq.gz", r2_lines)):
        with open(os.path.join(out_dir, name), "wb") as raw:
            with gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as gz:
                gz.write(("\n".join(lines) + "\n").encode("ascii"))
    with open(os.path.join(out_dir, "expected_counts.tsv"), "w", encoding="utf8") as fo:
        fo.write("clonotype\tv\td\tj\tcdr3_nt\tcdr3_aa\tproductive\treads\tmolecules\tumis\t"
                 "error_read\terror_parent_reads\terror_quality\tmixcr_molecules\n")
        for row in rows:
            fo.write("\t".join(row) + "\n")
    return rows


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--library", required=True, help="repseqio library JSON (from mixcr.jar)")
    parser.add_argument("--out", required=True, help="output directory, must not exist")
    args = parser.parse_args(argv)
    if os.path.exists(args.out):
        print(f"{args.out} exists; name a new directory", file=sys.stderr)
        return 2
    try:
        rows = build(args.library, args.out)
    except InputError as exc:
        print(f"cannot build: {exc}", file=sys.stderr)
        return 2
    for row in rows:
        print(f"{row[0]}: {row[5]}, productive {row[6]}, {row[7]} reads, {row[8]} molecules, "
              f"{row[9]} UMIs, error read: {row[10]}; MiXCR reports {row[13]} molecules")
    return 0


if __name__ == "__main__":
    sys.exit(main())
