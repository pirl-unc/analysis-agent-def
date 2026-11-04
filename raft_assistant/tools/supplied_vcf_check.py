#!/usr/bin/env python3
"""Check a supplied VCF against the input contract of requirement 13's entry point.

The contract is stated rule by rule in docs/Hess_DH82_Neoantigen_2026.md, section
"The supplied VCF's input contract". Each rule below carries its number there (SV01 to
SV12). The file is refused if any rule fails; every failure is reported, each with up to
five example records, so one pass shows everything that needs doing to the file.

    python3 tools/supplied_vcf_check.py VCF GENOME.fa [--known-fai NAME=OTHER.fa.fai ...]
                                        [--known-fasta NAME=OTHER.fa ...]
    python3 tools/supplied_vcf_check.py --supplied-tsv TSV --manifest samples.tsv GENOME.fa
    python3 tools/supplied_vcf_check.py --supplied-tsv TSV --manifest samples.tsv --table-only

GENOME.fa is the run's genome, uncompressed: for a canine run, ROS_Cfam_1.0. Its .fai is
read from beside it; where there is none, the FASTA is indexed in memory, which reads it
once. --known-fai names another assembly's index, so that a file whose contig
lengths match it is refused with that assembly's name (for example CanFam3.1).
--known-fasta does the same from the records: where a REF is not ROS_Cfam_1.0's, it is
read from the other assembly too, and a file whose refused REFs are mostly that
assembly's is refused with its name, whether or not it has ##contig lines. With
--supplied-tsv, the TSV that names one VCF per patient is checked against the manifest
(SV11, SV12) and then each VCF it names; --table-only stops after the table, and needs no
GENOME.fa.

The canine LENS copy runs a copy of this file, byte for byte, at its supplied-VCF entry
point (requirement 13): the table once with --table-only, then each patient's VCF as staged
for the task. tests/test_supplied_vcf_check.py holds the two equal.

Exits 0 when everything passes, 1 when anything is refused, 2 on a usage error. Reads
its inputs and writes nothing. This is the executable form of the contract.
"""
import argparse
import csv
import gzip
import re
import sys

EXAMPLES = 5
REF_RE = re.compile(r"^[ACGTN]+$")
ALT_RE = re.compile(r"^[ACGT]+$")
CONTIG_RE = re.compile(r"^##contig=<(.*)>$")
DNA_RUN_RE = re.compile(r"^(ad|nd)[-_]")
# The tumour RNA run a supplied VCF is keyed to, by the pattern lens.nf uses for it.
RNA_RUN_RE = re.compile(r"^ar[-_]")


def index_fasta(path):
    """Return the index read_fai would, computed from the FASTA itself."""
    index = {}
    name = None
    with open(path, "rb") as fo:
        offset = 0
        for line in fo:
            if line.startswith(b">"):
                name = line[1:].split()[0].decode("ascii")
                index[name] = [0, offset + len(line), 0, 0]
            elif name is not None and line.strip():
                entry = index[name]
                if entry[2] == 0:
                    entry[2], entry[3] = len(line.rstrip(b"\r\n")), len(line)
                entry[0] += len(line.rstrip(b"\r\n"))
            offset += len(line)
    return {k: tuple(v) for k, v in index.items()}


def read_fai(path):
    """Return {name: (length, offset, line_bases, line_bytes)} from a FASTA index."""
    index = {}
    with open(path, encoding="utf8") as fo:
        for line in fo:
            if line.strip():
                name, length, offset, lbases, lbytes = line.rstrip("\n").split("\t")[:5]
                index[name] = (int(length), int(offset), int(lbases), int(lbytes))
    return index


class Fasta:
    """Random access to an uncompressed, indexed FASTA."""

    def __init__(self, path):
        try:
            self.index = read_fai(path + ".fai")
        except FileNotFoundError:
            self.index = index_fasta(path)
        self.fo = open(path, "rb")

    def fetch(self, name, start, length):
        """Return `length` bases of `name` from 1-based `start`, upper case."""
        _, offset, lbases, lbytes = self.index[name]
        out = []
        pos = start - 1
        while len(out) < length:
            line, col = divmod(pos, lbases)
            self.fo.seek(offset + line * lbytes + col)
            take = min(lbases - col, length - len(out))
            out.extend(self.fo.read(take).decode("ascii"))
            pos += take
        return "".join(out).upper()

    def close(self):
        self.fo.close()


def parse_contig(line):
    """Return (ID, length or None) from a ##contig header line."""
    m = CONTIG_RE.match(line)
    if not m:
        return None, None
    fields = dict(kv.split("=", 1) for kv in re.findall(r'(\w+=(?:"[^"]*"|[^,]*))', m.group(1)))
    length = fields.get("length")
    return fields.get("ID"), int(length) if length and length.isdigit() else None


class Report:
    """Failures by rule, each with a count and up to EXAMPLES examples."""

    def __init__(self):
        self.rules = {}

    def fail(self, rule, example):
        count, examples = self.rules.get(rule, (0, []))
        if len(examples) < EXAMPLES:
            examples.append(example)
        self.rules[rule] = (count + 1, examples)

    def lines(self):
        for rule in sorted(self.rules):
            count, examples = self.rules[rule]
            yield f"{rule}: {count} failing; " + "; ".join(examples)


def opener(path):
    with open(path, "rb") as fo:
        magic = fo.read(2)
    return gzip.open(path, "rt", encoding="utf8") if magic == b"\x1f\x8b" else open(path, encoding="utf8")


def normalized(ref, alt):
    """True when a biallelic record is parsimonious and left-aligned (Tan et al. 2015)."""
    if ref[-1] == alt[-1]:
        return False
    return not (len(ref) >= 2 and len(alt) >= 2 and ref[0] == alt[0])


def check_vcf(path, fasta, known=None, known_fasta=None):
    """Check one VCF against the contract; return a Report."""
    rep = Report()
    known = known or {}
    known_fasta = known_fasta or {}
    ref_mismatch, ref_other = 0, dict.fromkeys(known_fasta, 0)
    try:
        fo = opener(path)
        first = fo.readline()
    except (OSError, UnicodeDecodeError) as exc:
        rep.fail("SV01 file", f"cannot be read as text or gzip: {exc}")
        return rep
    with fo:
        if not first.startswith("##fileformat=VCFv4."):
            rep.fail("SV01 file", f"first line is not ##fileformat=VCFv4.x: {first.strip()[:60]!r}")
            return rep
        contigs, columns = {}, None
        for line in fo:
            if line.startswith("##"):
                cid, length = parse_contig(line.rstrip("\n"))
                if cid is not None:
                    contigs[cid] = length
                continue
            if line.startswith("#CHROM"):
                columns = line.rstrip("\n").split("\t")
            break
        if columns is None or columns[:8] != ["#CHROM", "POS", "ID", "REF", "ALT", "QUAL", "FILTER", "INFO"]:
            rep.fail("SV01 file", "no #CHROM header line with the eight fixed columns")
            return rep
        samples = columns[9:]
        if len(columns) == 9:
            rep.fail("SV02 samples", "a FORMAT column with no sample column")
        if len(samples) > 1:
            rep.fail("SV02 samples", f"{len(samples)} sample columns ({', '.join(samples[:4])}); "
                                     "subset the tumour sample first (bcftools view -s)")

        # SV03: the declared assembly, by ##contig lengths. A known other assembly is named
        # first, so it survives the cap on examples.
        for name, fai in known.items():
            same = [c for c, n in contigs.items() if n is not None and c in fai and fai[c][0] == n
                    and not (c in fasta.index and fasta.index[c][0] == n)]
            if same:
                rep.fail("SV03 assembly (declared)",
                         f"the ##contig lengths of {len(same)} contigs ({', '.join(same[:3])}…) are {name}'s: "
                         f"this file is on {name}, not ROS_Cfam_1.0; lift it in the project that owns it")
        declared_lengths_checked = set()
        for cid, length in contigs.items():
            if cid not in fasta.index:
                rep.fail("SV03 assembly (declared)", f"##contig {cid} is not a ROS_Cfam_1.0 sequence name")
            elif length is None:
                rep.fail("SV03 assembly (declared)", f"##contig {cid} has no length")
            elif length != fasta.index[cid][0]:
                rep.fail("SV03 assembly (declared)",
                         f"##contig {cid} length {length}, ROS_Cfam_1.0 {fasta.index[cid][0]}")
            declared_lengths_checked.add(cid)

        seen_ids, seen_vars, done_contigs = set(), set(), set()
        last_chrom, last_pos = None, 0
        for n, line in enumerate(fo, start=1):
            f = line.rstrip("\n").split("\t")
            if len(f) != len(columns):
                rep.fail("SV01 file", f"record {n} has {len(f)} columns, header has {len(columns)}")
                continue
            chrom, pos_s, vid, ref, alt, _, filt = f[:7]
            where = f"{chrom}:{pos_s} {vid}"
            pos = int(pos_s) if pos_s.isdigit() else 0

            # SV07: order and duplicates.
            if chrom != last_chrom:
                if chrom in done_contigs:
                    rep.fail("SV07 order", f"{where}: contig {chrom} appears again after another contig")
                if last_chrom is not None:
                    done_contigs.add(last_chrom)
                last_chrom, last_pos = chrom, 0
            elif pos < last_pos:
                rep.fail("SV07 order", f"{where}: position below the previous record's {last_pos}")
            last_pos = pos
            key = (chrom, pos, ref, alt)
            if key in seen_vars:
                rep.fail("SV07 order", f"{where}: the same variant twice")
            seen_vars.add(key)

            # SV08: a unique ID on every record.
            if vid == "." or ";" in vid:
                rep.fail("SV08 ID", f"{where}: no usable ID")
            elif vid in seen_ids:
                rep.fail("SV08 ID", f"{where}: ID used twice")
            seen_ids.add(vid)

            # SV09: no filtered record.
            if filt not in ("PASS", "."):
                rep.fail("SV09 FILTER", f"{where}: FILTER {filt}")

            # SV05: one simple ALT allele.
            if "," in alt:
                rep.fail("SV05 alleles", f"{where}: {alt.count(',') + 1} ALT alleles; split them (bcftools norm -m-)")
                continue
            if not REF_RE.match(ref) or not ALT_RE.match(alt) or ref == alt:
                rep.fail("SV05 alleles", f"{where}: REF {ref[:20]} ALT {alt[:20]} is not a sequence change")
                continue

            # SV03 and SV04: the contig exists, is declared, and REF is ROS_Cfam_1.0's.
            if chrom not in fasta.index:
                rep.fail("SV04 assembly (content)", f"{where}: {chrom} is not a ROS_Cfam_1.0 sequence name")
                continue
            if chrom not in declared_lengths_checked:
                rep.fail("SV03 assembly (declared)", f"{where}: contig {chrom} has no ##contig line")
                declared_lengths_checked.add(chrom)
            length = fasta.index[chrom][0]
            if pos < 1 or pos + len(ref) - 1 > length:
                rep.fail("SV04 assembly (content)", f"{where}: past the end of {chrom} ({length})")
                continue
            found = fasta.fetch(chrom, pos, len(ref))
            if found != ref:
                rep.fail("SV04 assembly (content)", f"{where}: REF {ref[:20]}, ROS_Cfam_1.0 has {found[:20]}")
                ref_mismatch += 1
                for name, other in known_fasta.items():
                    olen = other.index.get(chrom, (0,))[0]
                    if pos + len(ref) - 1 <= olen and other.fetch(chrom, pos, len(ref)) == ref:
                        ref_other[name] += 1
                continue

            # SV06: parsimonious and left-aligned.
            if not normalized(ref, alt):
                rep.fail("SV06 normalization", f"{where}: {ref}>{alt} is not trimmed and left-aligned "
                                               "(bcftools norm -f ROS_Cfam_1.0)")

            # SV10: the one sample, if there is one, carries the ALT allele.
            if len(samples) == 1:
                keys = f[8].split(":")
                gt = f[9].split(":")[0] if keys[0] == "GT" else None
                if gt is None:
                    rep.fail("SV10 genotype", f"{where}: FORMAT does not start with GT")
                elif "1" not in re.split(r"[/|]", gt):
                    rep.fail("SV10 genotype", f"{where}: GT {gt} does not carry the ALT allele")
    # A known other assembly that explains most of the refused REFs is named, ahead of the
    # per-record examples: "(by name)" sorts before "(content)".
    for name, hits in ref_other.items():
        if ref_mismatch and hits * 2 > ref_mismatch:
            rep.fail("SV04 assembly (by name)",
                     f"{hits} of the {ref_mismatch} records whose REF is not ROS_Cfam_1.0's match {name}: "
                     f"this file is on {name}, not ROS_Cfam_1.0; lift it in the project that owns it")
    return rep


def check_supplied_tsv(path, manifest):
    """Check the patient-to-VCF TSV against the manifest (SV11, SV12); return (Report, rows)."""
    rep = Report()
    with open(manifest, encoding="utf8", newline="") as fo:
        manifest_rows = list(csv.DictReader(fo, delimiter="\t"))
    patients = {r["Patient_Name"] for r in manifest_rows}
    rna_runs = {r["Patient_Name"] for r in manifest_rows if RNA_RUN_RE.match(r.get("Run_Name") or "")}
    # SV12: a supplied VCF skips alns_to_som_vars for the whole run, so no patient may
    # have a pair to call from: a tumour DNA run (ad-) and a normal DNA run (nd-), which
    # the stage pairs by run name.
    dna = {}
    for r in manifest_rows:
        kind = DNA_RUN_RE.match(r.get("Run_Name") or "")
        if kind:
            dna.setdefault(r["Patient_Name"], {}).setdefault(kind.group(1), r["Run_Name"])
    for p, kinds in sorted(dna.items()):
        if "ad" in kinds and "nd" in kinds:
            rep.fail("SV12 no DNA pair",
                     f"{p} has a tumour DNA run ({kinds['ad']}) and a normal DNA run ({kinds['nd']}): "
                     "a supplied VCF skips somatic calling, which would have a pair to call from")
    with open(path, encoding="utf8", newline="") as fo:
        reader = csv.DictReader(fo, delimiter="\t")
        if reader.fieldnames != ["Patient_Name", "VCF"]:
            rep.fail("SV11 patients", f"columns are {reader.fieldnames}, not Patient_Name and VCF")
            return rep, []
        rows = list(reader)
    seen = set()
    for r in rows:
        p = r["Patient_Name"]
        if p not in patients:
            rep.fail("SV11 patients", f"{p} is not a Patient_Name in the manifest")
        elif p not in rna_runs:
            # The supplied variants are keyed to the patient's tumour RNA run (step 5):
            # the expression filter joins them to that run's quantifications.
            rep.fail("SV11 patients", f"{p} has no tumour RNA run (ar-) in the manifest to key its VCF to")
        if p in seen:
            rep.fail("SV11 patients", f"{p} has two rows")
        seen.add(p)
        if not r["VCF"].startswith("/"):
            rep.fail("SV11 patients", f"{p}: VCF path {r['VCF']} is not absolute")
    return rep, rows


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("vcf", nargs="?")
    ap.add_argument("fasta", nargs="?")
    ap.add_argument("--known-fai", action="append", default=[], metavar="NAME=PATH")
    ap.add_argument("--known-fasta", action="append", default=[], metavar="NAME=PATH")
    ap.add_argument("--supplied-tsv")
    ap.add_argument("--manifest")
    ap.add_argument("--table-only", action="store_true")
    args = ap.parse_args(argv)
    # With one positional argument it is the genome, unless --table-only takes none.
    if args.vcf and not args.fasta and not args.table_only:
        args.vcf, args.fasta = None, args.vcf
    if (bool(args.supplied_tsv) != bool(args.manifest) or bool(args.vcf) == bool(args.supplied_tsv)
            or args.table_only != (not args.fasta) or (args.table_only and not args.supplied_tsv)):
        ap.print_usage(sys.stderr)
        print("give VCF GENOME.fa, or --supplied-tsv with --manifest and either GENOME.fa or "
              "--table-only", file=sys.stderr)
        return 2
    if args.table_only:
        rep, _ = check_supplied_tsv(args.supplied_tsv, args.manifest)
        for line in rep.lines():
            print(f"supplied-VCF table refused: {args.supplied_tsv}: {line}")
        if not rep.rules:
            print(f"supplied-VCF table accepted: {args.supplied_tsv}")
        return 1 if rep.rules else 0
    known = {}
    for item in args.known_fai:
        name, _, path = item.partition("=")
        known[name] = read_fai(path)
    known_fasta = {}
    for item in args.known_fasta:
        name, _, path = item.partition("=")
        known_fasta[name] = Fasta(path)

    fasta = Fasta(args.fasta)
    refused = False
    try:
        if args.supplied_tsv:
            rep, rows = check_supplied_tsv(args.supplied_tsv, args.manifest)
            targets = [(r["Patient_Name"], r["VCF"]) for r in rows]
            for line in rep.lines():
                print(f"supplied-VCF table refused: {args.supplied_tsv}: {line}")
                refused = True
        else:
            targets = [(None, args.vcf)]
        for patient, vcf in targets:
            label = f"{vcf} (patient {patient})" if patient else vcf
            rep = check_vcf(vcf, fasta, known, known_fasta)
            for line in rep.lines():
                print(f"supplied VCF refused: {label}: {line}")
            if rep.rules:
                refused = True
            else:
                print(f"supplied VCF accepted: {label}. Somatic status not tested: every record is "
                      "taken as a variant of this patient's tumour.")
    finally:
        fasta.close()
        for other in known_fasta.values():
            other.close()
    return 1 if refused else 0


if __name__ == "__main__":
    sys.exit(main())
