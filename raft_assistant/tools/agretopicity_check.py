#!/usr/bin/env python3
"""Check the agretopicity columns of a finished canine LENS run against the run's own files.

The canine agretopicity (lens 0f20456, immuno d1f066b; the user's definition of 2026-10-17,
and the self-peptide convention of 2026-10-19 in the immuno commit after it) takes the counterpart of a mutant peptide from the SNV arm's germline window and writes
counterpart_nM / (counterpart_nM + mutant_nM). This check recomputes, for every row of each
base report under a patient directory, what those columns must hold, from the report's own
affinity columns and the SNV windows the run published beside it:

1. a COMPUTED row's proportion equals counterpart_nM / (counterpart_nM + mutant_nM) from the
   two affinities written beside it, and lies between 0 and 1;
2. its mutant affinity is the report's own affinity column for that predictor;
3. its counterpart is the germline window at the offset where the peptide sits in the mutant
   window. The windows are found by variant_coords and transcript_id, which the pipeline does
   not use (it keys on the variant MD5), so this is a second derivation, not a re-reading;
4. where the counterpart is the peptide itself, the two affinities are equal and the
   proportion is 0.5: the counterpart pass and the mutant pass scored the same peptide
   against the same allele;
5. an SNV row whose windows give one counterpart has no status saying it has none;
6. a row from any other antigen source but the self-antigen ones holds 1 and
   BY_CONVENTION_NO_COUNTERPART_<source>;
7. every other row holds NA with one of the statuses the step writes;
8. a cancer-testis or self-antigen row (CTA/SELF, CTA, SELF, SELF-ANTIGEN) is its own
   counterpart: SELF_PEPTIDE, 0.5, both affinities the report's own; or NA with
   MUTANT_SCORE_MISSING or SCORE_NOT_POSITIVE when the report has no usable affinity.

It does not re-run MHCflurry, so an affinity is checked only against the run's other numbers
(4), never against the predictor.

    python3 tools/agretopicity_check.py PATIENT_DIR [PATIENT_DIR ...]

PATIENT_DIR is a run's outputs/samples/<dataset>/<patient> directory. Each *.base_report.tsv
below it is checked against every *.mt_aa.fa and *.wt_aa.fa below it. Prints the rows
checked, the count of each status, and each finding (up to ten per check), then
"N finding(s)". Exits 0 with none, 1 with any, 2 on a usage error. Reads only.
"""
import math
import pathlib
import re
import sys

TOOLS = (("mhcflurry", re.compile(r"^mhcflurry.*[-.]aff$")), ("netmhcpan", re.compile(r"^netmhcpan.*[-.]aff_nm$")))
NA_STATUSES = {"SNV_WINDOW_MISSING", "PEPTIDE_NOT_IN_SNV_WINDOW", "SNV_WINDOW_LENGTH_MISMATCH",
               "COUNTERPART_AMBIGUOUS", "MUTANT_SCORE_MISSING", "COUNTERPART_SCORE_MISSING",
               "SCORE_NOT_POSITIVE"}
SELF_SOURCES = {"CTA/SELF", "CTA", "SELF", "SELF-ANTIGEN"}
NO_COUNTERPART_FOUND = {"SNV_WINDOW_MISSING", "PEPTIDE_NOT_IN_SNV_WINDOW", "SNV_WINDOW_LENGTH_MISMATCH",
                        "COUNTERPART_AMBIGUOUS"}
EXAMPLES = 10


def number(text):
    try:
        value = float(text)
    except (TypeError, ValueError):
        return None
    return value if math.isfinite(value) else None


def close(a, b, rel=1e-9):
    return a is not None and b is not None and math.isclose(a, b, rel_tol=rel, abs_tol=1e-12)


def source_class(source):
    return re.sub("[^A-Za-z0-9]+", "_", source).strip("_").upper() or "UNKNOWN"


def read_windows(path, coords_key, transcript_key):
    """{(variant_coords, transcript_id): [sequence, ...]} from one SNV window FASTA."""
    windows = {}
    key = None
    with open(path) as handle:
        for line in handle:
            line = line.strip()
            if line.startswith(">"):
                key = None
            elif line.startswith(";"):
                fields = dict(f.split(":", 1) for f in line[1:].split() if ":" in f)
                key = (fields.get(coords_key, ""), fields.get(transcript_key, ""))
            elif line and key is not None:
                windows.setdefault(key, []).append(line)
                key = None
    return windows


def counterparts(peptide, mutants, germlines):
    found = set()
    for mutant in mutants:
        for germline in germlines:
            if len(mutant) != len(germline):
                continue
            for start in range(len(mutant) - len(peptide) + 1):
                if mutant[start:start + len(peptide)] == peptide:
                    found.add(germline[start:start + len(peptide)])
    return found


def read_report(path):
    with open(path) as handle:
        lines = [line.rstrip("\r\n") for line in handle if line.strip()]
    if not lines:
        return [], []
    header = lines[0].split("\t")
    return header, [dict(zip(header, line.split("\t"))) for line in lines[1:]]


class Findings:
    def __init__(self):
        self.by_check = {}

    def add(self, check, text):
        self.by_check.setdefault(check, []).append(text)

    def total(self):
        return sum(len(v) for v in self.by_check.values())

    def print(self):
        for check, texts in sorted(self.by_check.items()):
            print(f"  finding, check {check}: {len(texts)} row(s)")
            for text in texts[:EXAMPLES]:
                print(f"    {text}")


def check_report(report, mutant_windows, germline_windows, findings):
    header, rows = read_report(report)
    tools = []
    for tool, pattern in TOOLS:
        own = [c for c in header if pattern.search(c) and "_agreto_" not in c]
        if f"{tool}_agreto_proportion" in header:
            if len(own) != 1:
                findings.add(2, f"{report.name}: {tool} has {len(own)} affinity columns of its own: {own}")
                continue
            tools.append((tool, own[0]))
    if not tools:
        findings.add(0, f"{report.name}: no <tool>_agreto_proportion column")
    counts = {}
    for n, row in enumerate(rows, start=2):
        where = f"{report.name} line {n} ({row.get('peptide')}, {row.get('allele')})"
        source = row.get("antigen_source", "")
        peptide = row.get("peptide", "")
        written = row.get("agreto_counterpart_peptide", "NA")
        derived = None
        if source.upper() == "SNV":
            key = (row.get("variant_coords", ""), row.get("transcript_id", ""))
            derived = counterparts(peptide, mutant_windows.get(key, []), germline_windows.get(key, []))
        for tool, own_column in tools:
            status = row.get(f"{tool}_agreto_status", "")
            value = row.get(f"{tool}_agreto_proportion", "")
            mutant = number(row.get(f"{tool}_agreto_mutant_aff_nm"))
            counterpart = number(row.get(f"{tool}_agreto_counterpart_aff_nm"))
            counts[status] = counts.get(status, 0) + 1
            if source.upper() in SELF_SOURCES:
                own = number(row.get(own_column))
                if status == "SELF_PEPTIDE":
                    if not (written == peptide and close(number(value), 0.5) and own and own > 0
                            and close(mutant, own) and close(counterpart, own)):
                        findings.add(8, f"{where}: SELF_PEPTIDE with counterpart {written}, value {value}, "
                                        f"affinities {mutant} and {counterpart}, the report's {own}")
                elif status in ("MUTANT_SCORE_MISSING", "SCORE_NOT_POSITIVE"):
                    if value != "NA" or (own is not None and own > 0):
                        findings.add(8, f"{where}: {status} with value {value}, the report's {own_column} {own}")
                else:
                    findings.add(8, f"{where}: source {source} holds {value}, {status}")
                continue
            if source.upper() != "SNV":
                if not (number(value) == 1.0 and status == "BY_CONVENTION_NO_COUNTERPART_" + source_class(source)):
                    findings.add(6, f"{where}: source {source} holds {value}, {status}")
                continue
            if status == "COMPUTED":
                p = number(value)
                if not (p is not None and 0 < p < 1 and mutant and counterpart
                        and close(p, counterpart / (counterpart + mutant))):
                    findings.add(1, f"{where}: {value} from counterpart {counterpart} and mutant {mutant}")
                if not close(mutant, number(row.get(own_column))):
                    findings.add(2, f"{where}: mutant {mutant}, the report's {own_column} {row.get(own_column)}")
                if len(derived) == 1 and written not in derived:
                    findings.add(3, f"{where}: counterpart {written}, the windows give {sorted(derived)[0]}")
                elif len(derived) != 1:
                    findings.add(3, f"{where}: counterpart {written}, the windows give {sorted(derived) or 'none'}")
                if written == peptide and not (close(mutant, counterpart, 1e-6) and close(p, 0.5, 1e-6)):
                    findings.add(4, f"{where}: counterpart is the peptide, affinities {counterpart} and {mutant}")
            elif status in NA_STATUSES:
                if value != "NA":
                    findings.add(7, f"{where}: {status} with value {value}")
                if status in NO_COUNTERPART_FOUND and len(derived) == 1:
                    findings.add(5, f"{where}: {status}, the windows give {sorted(derived)[0]}")
            else:
                findings.add(7, f"{where}: status '{status}' is not one the step writes")
    print(f"{report}: {len(rows)} row(s); " + ", ".join(f"{k} {v}" for k, v in sorted(counts.items())))


def main(argv):
    if not argv or any(a.startswith("-") for a in argv):
        print(__doc__.split("\n\n")[-2].strip(), file=sys.stderr)
        return 2
    findings = Findings()
    for arg in argv:
        root = pathlib.Path(arg)
        if not root.is_dir():
            print(f"agretopicity check: {root} is not a directory", file=sys.stderr)
            return 2
        mutant_windows, germline_windows = {}, {}
        for path in sorted(root.rglob("*.mt_aa.fa")):
            for k, v in read_windows(path, "variant_coords", "transcript_id").items():
                mutant_windows.setdefault(k, []).extend(v)
        for path in sorted(root.rglob("*.wt_aa.fa")):
            for k, v in read_windows(path, "VARIANT_POS", "TRANSCRIPT").items():
                germline_windows.setdefault(k, []).extend(v)
        reports = sorted(root.rglob("*.base_report.tsv"))
        if not reports:
            findings.add(0, f"{root}: no *.base_report.tsv below it")
        for report in reports:
            check_report(report, mutant_windows, germline_windows, findings)
    findings.print()
    print(f"{findings.total()} finding(s)")
    return 1 if findings.total() else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
