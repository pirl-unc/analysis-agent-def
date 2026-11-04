#!/usr/bin/env python3
"""Compare the transcript names a snpEff annotation writes with the names Salmon counted.

The canine LENS expression filter (lenstools filter-expressed-variants, lenstools at
v0.1.4: var_utils.py filter_vcf_by_expression, rna_utils.py get_expressed_txs) keeps a
variant when the transcript of one of its ANN entries (field 6) is, as a string, the Name of
a quant.sf row whose log2(metric + 1) is at or above the percentile threshold of every row.
On lens_01 run silly_kirch the snpEff database of lens bundle ensembl-116-107-1 wrote
ENSCAFT00845000212.1 where Salmon wrote ENSCAFT00845000212, and the filter kept nothing.

For each clone this reads the records the filter reads (the SnpSift output, --records),
takes their ANN from --annotated (the same file by default, or a re-annotation of the same
variants with another database), and prints:

  records, positions        what the filter is given; it counts positions (CHROM, POS)
  transcripts named         distinct ANN transcripts of those records (Feature_Type
                            "transcript"; an intergenic entry names two genes, never a
                            quant.sf row, and is left out of this count only)
  in quant.sf as written    how many of them are a quant.sf Name exactly
  threshold                 the filter's own, computed as numpy.percentile does (linear)
  kept positions            what filter-expressed-variants would keep

With --compare OLD, each record's ANN in --annotated must equal its ANN in OLD with the
version suffix removed from every transcript; the count of records that differ is printed,
so a database that changes anything but the names is caught.

--strip-version removes a trailing .<digits> from each ANN transcript before comparing: what
the filter would keep had the database written names without the version.

    python3 snpeff_salmon_name_match.py --records SFILT.vcf --quant quant.sf
        [--annotated ANNOT.vcf] [--compare OLD_ANNOT.vcf] [--strip-version]
        [--percentile 75] [--metric TPM] [--label NAME] [--expect-kept N]

Exits 0, or 1 when --expect-kept is given and not met, when --compare finds a difference, or
when a transcript named is missing from quant.sf; 2 on a usage error. Standard library only,
Python 3.6 or later, so it runs with the host's python3. Reads only.
"""
import argparse
import gzip
import math
import re
import sys

VERSION = re.compile(r"\.[0-9]+$")


def open_text(path):
    if path.endswith(".gz"):
        return gzip.open(path, "rt")
    return open(path)


def read_vcf(path):
    """Return {(CHROM, POS, REF, ALT): ANN string or ''} in file order."""
    records = {}
    with open_text(path) as handle:
        for line in handle:
            if line.startswith("#"):
                continue
            fields = line.rstrip("\r\n").split("\t")
            if len(fields) < 8:
                raise SystemExit("snpeff_salmon_name_match: %s: a record with fewer than 8 columns" % path)
            ann = ""
            for item in fields[7].split(";"):
                if item.startswith("ANN="):
                    ann = item[4:]
            records[(fields[0], fields[1], fields[3], fields[4])] = ann
    return records


def transcripts(ann, strip):
    """Return [(feature ID, is a transcript)] for each ANN entry, as the filter reads field 6."""
    names = []
    for entry in ann.split(",") if ann else []:
        effects = entry.split("|")
        if len(effects) > 6:
            name = VERSION.sub("", effects[6]) if strip else effects[6]
            names.append((name, effects[5] == "transcript"))
    return names


def strip_ann(ann):
    out = []
    for entry in ann.split(",") if ann else []:
        effects = entry.split("|")
        if len(effects) > 6:
            effects[6] = VERSION.sub("", effects[6])
        out.append("|".join(effects))
    return ",".join(out)


def read_quant(path, metric):
    names, values = [], []
    with open(path) as handle:
        header = handle.readline().rstrip("\r\n").split("\t")
        if "Name" not in header or metric not in header:
            raise SystemExit("snpeff_salmon_name_match: %s has no Name or %s column" % (path, metric))
        name_col, metric_col = header.index("Name"), header.index(metric)
        for line in handle:
            if not line.strip():
                continue
            fields = line.rstrip("\r\n").split("\t")
            names.append(fields[name_col])
            values.append(math.log2(float(fields[metric_col]) + 1))
    if not values:
        raise SystemExit("snpeff_salmon_name_match: %s has no rows" % path)
    return names, values


def percentile(values, q):
    """numpy.percentile(values, q) with its default linear method."""
    ordered = sorted(values)
    index = (len(ordered) - 1) * q / 100.0
    lo = int(math.floor(index))
    hi = min(lo + 1, len(ordered) - 1)
    fraction = index - lo
    if fraction == 0:
        return ordered[lo]
    return ordered[lo] + (ordered[hi] - ordered[lo]) * fraction


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--records", required=True, help="the VCF the filter reads (SnpSift output)")
    parser.add_argument("--quant", required=True, help="the clone's Salmon quant.sf")
    parser.add_argument("--annotated", help="VCF whose ANN is used for those records (default: --records)")
    parser.add_argument("--compare", help="an earlier annotation; its ANN without versions must equal --annotated's")
    parser.add_argument("--strip-version", action="store_true", help="remove .<digits> from ANN transcripts")
    parser.add_argument("--percentile", type=float, default=75.0)
    parser.add_argument("--metric", default="TPM")
    parser.add_argument("--label", default="")
    parser.add_argument("--expect-kept", type=int, help="exit 1 unless this many positions are kept")
    args = parser.parse_args(argv)

    wanted = read_vcf(args.records)
    annotated = read_vcf(args.annotated) if args.annotated else wanted
    missing = [key for key in wanted if key not in annotated]
    if missing:
        raise SystemExit("snpeff_salmon_name_match: %d record(s) of %s are not in %s, first %s"
                         % (len(missing), args.records, args.annotated, ":".join(missing[0])))
    names, values = read_quant(args.quant, args.metric)
    quant_names = set(names)
    threshold = percentile(values, args.percentile)
    expressed = set(name for name, value in zip(names, values) if value >= threshold)

    named = set()
    kept = set()
    for key in wanted:
        for transcript, is_transcript in transcripts(annotated[key], args.strip_version):
            if is_transcript:
                named.add(transcript)
            if transcript in expressed:
                kept.add(key[:2])
    found = named & quant_names
    positions = set(key[:2] for key in wanted)

    status = 0
    label = args.label + ": " if args.label else ""
    print("%srecords %d, positions %d" % (label, len(wanted), len(positions)))
    print("%stranscripts named %d, in quant.sf as written %d" % (label, len(named), len(found)))
    print("%sthreshold %r (log2(%s + 1), percentile %g), expressed transcripts %d"
          % (label, threshold, args.metric, args.percentile, len(expressed)))
    print("%skept positions %d" % (label, len(kept)))
    if named - quant_names:
        status = 1
        print("%sNOT IN quant.sf: %d, first %s" % (label, len(named - quant_names), sorted(named - quant_names)[0]))
    if args.compare:
        old = read_vcf(args.compare)
        differ = [key for key in wanted if strip_ann(old.get(key, "")) != annotated[key]]
        print("%srecords whose ANN differs from %s other than by the version: %d"
              % (label, args.compare, len(differ)))
        if differ:
            status = 1
    if args.expect_kept is not None and len(kept) != args.expect_kept:
        status = 1
        print("%sEXPECTED %d kept positions" % (label, args.expect_kept))
    return status


if __name__ == "__main__":
    sys.exit(main())
