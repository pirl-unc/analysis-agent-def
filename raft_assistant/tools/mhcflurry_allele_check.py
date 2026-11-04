#!/usr/bin/env python3
"""Show how an MHCflurry release represents named alleles, then predict a small input for each.

Runs inside the MHCflurry container a workflow uses, against the model directory that
workflow passes as `--models`. That container's Python is 3.9 (spvensko/mhcflurry:2.0.6)
or 3.10 (2.1.1), not the agent image's, so the script is kept to Python 3.9 and the
standard library. For each allele spelling given as LABEL=SPELLING it
records:

* the name MHCflurry normalizes the spelling to, or that it cannot parse it;
* whether that name is among the supported alleles of the model directory;
* the pseudosequence the model encodes it with, and every other model allele sharing it;
* whether the model has a percentile calibration for it;
* whether a row with that spelling survives the row filter of two versions of the LENS
  `mhcflurry_predict` process. Both drop rows without an error:
  * the fork point (module commits 4d8b1ae2 and c3166bfc) strips `*` from the supported
    list and drops every input row with no match;
  * `lens-v1.9.2` (module commit d44024bb) protects `HLA-` and `H2-`, then drops every
    input row that still contains a `-`.

It then runs `mhcflurry-predict` once per spelling, as the module named by --module runs
it, and keeps each output and log:
* `fork-point`: input columns `identifier,peptide,allele`;
* `lens-v1.9.2`: input columns `identifier,peptide,allele,n_flank,c_flank` with empty
  flanks, as `mhcflurry_make_input_file` writes them for a peptide without context, and
  `--no-throw`, so an allele MHCflurry cannot use gives empty scores and exit 0.
Whether an allele is supported is a result, not a failure: the exit status is 0 when
every step ran, 2 when an input is unusable.

    python3 mhcflurry_allele_check.py --module lens-v1.9.2 --models DIR --peptides FILE \\
        --out DIR --allele 9-15_ipd=DLA-88*508:01 --allele PN62_ipd=DLA-88*034:01 ...

FILE holds one peptide per line, upper-case one-letter codes of the 20 standard amino
acids, no header and no blank lines. --out must not exist yet. The script judges no
score: it establishes only whether, and how, each allele is represented.
"""
import argparse
import csv
import importlib.metadata
import pathlib
import re
import subprocess
import sys

AMINO_ACIDS = set("ACDEFGHIKLMNPQRSTVWY")
LABEL_RE = re.compile(r"^[A-Za-z0-9._-]+$")


class InputError(Exception):
    """An input the check cannot use."""


def read_peptides(path):
    """Return the peptides in FILE, in order; raise InputError on any line that is not one."""
    peptides = []
    with open(path, encoding="utf8") as fo:
        for number, line in enumerate(fo, start=1):
            peptide = line.rstrip("\n").rstrip("\r")
            if not peptide:
                raise InputError(f"{path}:{number}: blank line")
            bad = sorted(set(peptide) - AMINO_ACIDS)
            if bad:
                raise InputError(f"{path}:{number}: {peptide!r} holds {''.join(bad)!r}, "
                                 "outside the 20 standard one-letter codes")
            peptides.append(peptide)
    if not peptides:
        raise InputError(f"{path}: no peptides")
    return peptides


def parse_alleles(values):
    """Return [(label, spelling)] from LABEL=SPELLING strings; labels must be unique file-safe names."""
    pairs, seen = [], set()
    for value in values:
        label, sep, spelling = value.partition("=")
        if not sep or not spelling:
            raise InputError(f"--allele {value!r}: expected LABEL=SPELLING")
        if not LABEL_RE.match(label):
            raise InputError(f"--allele {value!r}: label may hold only letters, digits, '.', '_', '-'")
        if label in seen:
            raise InputError(f"--allele {value!r}: label {label!r} given twice")
        seen.add(label)
        pairs.append((label, spelling))
    if not pairs:
        raise InputError("no --allele given")
    return pairs


def _grep_pattern(supported_name):
    """The fork-point module's pattern for one supported name: '*' removed, '$' appended, as BRE."""
    stripped = supported_name.replace("*", "")
    # In a basic regular expression these names use only '.' as a metacharacter.
    return re.compile(re.escape(stripped).replace(r"\.", ".") + "$")


def survives_fork_point_filter(spelling, supported_alleles, identifier="x", peptide="SIINFEKL"):
    """True when an input row with this allele spelling passes the module's `grep -f supported_alleles`."""
    row = f"{identifier},{peptide},{spelling}"
    return any(_grep_pattern(name).search(row) for name in supported_alleles)


def survives_lens_v1_9_2_filter(spelling, identifier="x", peptide="SIINFEKL"):
    """True when an input row with this allele spelling passes the lens-v1.9.2 module's dash filter.

    The module runs: sed 's/HLA-/HLAPLACEHOLDER/g' | sed 's/H2-/H2PLACEHOLDER/g' | grep -v '-'.
    """
    row = f"{identifier},{peptide},{spelling},,"
    return "-" not in row.replace("HLA-", "HLAPLACEHOLDER").replace("H2-", "H2PLACEHOLDER")


# For each module version: the input header mhcflurry_make_input_file writes, and the
# extra arguments mhcflurry_predict passes.
MODULES = {
    "fork-point": (["identifier", "peptide", "allele"], []),
    "lens-v1.9.2": (["identifier", "peptide", "allele", "n_flank", "c_flank"], ["--no-throw"]),
}


def prediction_input_rows(peptides, spelling, module="fork-point"):
    """Rows of the input CSV the module's mhcflurry_make_input_file would write for one allele."""
    flanks = ("",) * (len(MODULES[module][0]) - 3)
    return [(f"check_{index:04d}", peptide, spelling) + flanks
            for index, peptide in enumerate(peptides, start=1)]


def write_tsv(path, header, rows):
    with open(path, "w", encoding="utf8", newline="") as fo:
        writer = csv.writer(fo, delimiter="\t", lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)


class MhcflurryBackend:
    """The parts of MHCflurry the check reads. Imported only inside the container."""

    def __init__(self, models_dir):
        from mhcflurry import Class1AffinityPredictor
        from mhcflurry.common import normalize_allele_name
        self._normalize = normalize_allele_name
        self.affinity = Class1AffinityPredictor.load(str(pathlib.Path(models_dir) / "affinity_predictor"))

    @property
    def supported_alleles(self):
        return list(self.affinity.supported_alleles)

    def normalize(self, spelling):
        try:
            return self._normalize(spelling, raise_on_error=True), ""
        except Exception as error:  # mhcgnomes raises several types
            return None, f"{type(error).__name__}: {error}"

    def pseudosequence(self, name):
        return (self.affinity.allele_to_sequence or {}).get(name)

    def names_with_pseudosequence(self, sequence):
        return sorted(n for n, s in (self.affinity.allele_to_sequence or {}).items() if s == sequence)

    def calibrated(self, name):
        return name in self.affinity.allele_to_percent_rank_transform


def installed_versions():
    """[(distribution, version)] for every installed Python distribution, sorted by name."""
    found = {}
    for dist in importlib.metadata.distributions():
        name = dist.metadata["Name"]
        if name:
            found[name.lower()] = dist.version
    return sorted(found.items())


def representation_rows(backend, alleles, supported):
    supported_set = set(supported)
    rows = []
    for label, spelling in alleles:
        normalized, error = backend.normalize(spelling)
        is_supported = normalized in supported_set if normalized else False
        sequence = backend.pseudosequence(normalized) if is_supported else None
        sharing = [n for n in backend.names_with_pseudosequence(sequence) if n != normalized] if sequence else []
        rows.append([
            label, spelling, normalized or "", error,
            str(is_supported).upper(),
            sequence or "",
            ",".join(sharing),
            str(backend.calibrated(normalized)).upper() if is_supported else "FALSE",
            str(survives_fork_point_filter(spelling, supported)).upper(),
            str(survives_lens_v1_9_2_filter(spelling)).upper(),
        ])
    return rows


REPRESENTATION_HEADER = [
    "label", "spelling", "normalized_name", "normalize_error", "supported",
    "pseudosequence", "other_model_alleles_with_this_pseudosequence",
    "percentile_calibrated", "survives_fork_point_module_filter",
    "survives_lens_v1_9_2_module_filter",
]


def run(models, peptides_path, out, alleles, backend_factory=MhcflurryBackend,
        predict_command="mhcflurry-predict", module="fork-point"):
    if module not in MODULES:
        raise InputError(f"--module {module!r}: expected one of {', '.join(MODULES)}")
    header, extra_args = MODULES[module]
    peptides = read_peptides(peptides_path)
    out = pathlib.Path(out)
    out.mkdir(parents=False, exist_ok=False)
    (out / "predictions").mkdir()

    write_tsv(out / "versions.tsv", ["distribution", "version"], installed_versions())

    # The list the module filters against comes from this exact command.
    listed = subprocess.run([predict_command, "--models", str(models), "--list-supported-alleles"],
                            capture_output=True, text=True, check=True).stdout
    (out / "supported_alleles.txt").write_text(listed, encoding="utf8")
    supported = [line for line in listed.splitlines() if line]

    backend = backend_factory(models)
    if sorted(backend.supported_alleles) != sorted(supported):
        raise InputError("the library's supported alleles differ from mhcflurry-predict's list")

    rows = representation_rows(backend, alleles, supported)

    exits = []
    for label, spelling in alleles:
        input_csv = out / "predictions" / f"{label}.input.csv"
        with open(input_csv, "w", encoding="utf8", newline="") as fo:
            writer = csv.writer(fo, lineterminator="\n")
            writer.writerow(header)
            writer.writerows(prediction_input_rows(peptides, spelling, module))
        command = [predict_command, str(input_csv), "--models", str(models),
                   "--out", str(out / "predictions" / f"{label}.csv")] + extra_args
        with open(out / "predictions" / f"{label}.log", "w", encoding="utf8") as log:
            log.write("$ " + " ".join(command) + "\n")
            log.flush()
            exits.append(subprocess.run(command, stdout=log, stderr=subprocess.STDOUT, check=False).returncode)

    for row, code in zip(rows, exits):
        row.append(str(code))
    write_tsv(out / "allele_representation.tsv", REPRESENTATION_HEADER + ["predict_exit_status"], rows)
    return rows


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--module", required=True, choices=sorted(MODULES),
                        help="which mhcflurry_predict process to run MHCflurry as")
    parser.add_argument("--models", required=True, help="MHCflurry presentation model directory")
    parser.add_argument("--peptides", required=True, help="one peptide per line")
    parser.add_argument("--out", required=True, help="output directory; must not exist")
    parser.add_argument("--allele", action="append", default=[], metavar="LABEL=SPELLING")
    args = parser.parse_args(argv)
    try:
        alleles = parse_alleles(args.allele)
        rows = run(args.models, args.peptides, args.out, alleles, module=args.module)
    except (InputError, FileExistsError, FileNotFoundError, subprocess.CalledProcessError) as error:
        print(f"allele check: {error}", file=sys.stderr)
        return 2
    for row in rows:
        print("\t".join(row))
    return 0


if __name__ == "__main__":
    sys.exit(main())
