"""Tests for tools/mhcflurry_allele_check.py. Run: python3 -m unittest discover -s tests

MHCflurry is not in this image, so the library is replaced by FakeBackend and
`mhcflurry-predict` by a small script. The allele names and pseudosequences below are
the ones models_class1_presentation.20200611 holds for the two DLA-88 alleles.
"""
import ast
import csv
import os
import pathlib
import stat
import sys
import tempfile
import textwrap
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "tools"))
import mhcflurry_allele_check as chk  # noqa: E402

SEQ_508 = "YYATYGEKVETVYVDTLYGITYDRDYTWAVWNYTWYX"
SEQ_34 = "YYAMYGEKVETLYVDTLYGITYDSDYTRADLNYTWYX"
SUPPORTED = ["DLA-88*34:01", "DLA-88*508:01", "HLA-A*02:01"]

FAKE_PREDICT = textwrap.dedent(f"""\
    #!{sys.executable}
    import csv, sys
    args = sys.argv[1:]
    if "--list-supported-alleles" in args:
        print("\\n".join({SUPPORTED!r}))
        sys.exit(0)
    rows = list(csv.DictReader(open(args[0])))
    known = rows and rows[0]["allele"] in ("DLA-88*508:01", "DLA-88*34:01")
    if not known and "--no-throw" not in args:
        print("ValueError: Unsupported alleles", file=sys.stderr)
        sys.exit(1)
    print("argv: " + " ".join(args))
    out = args[args.index("--out") + 1]
    with open(out, "w") as fo:
        fo.write("identifier,peptide,allele,mhcflurry_affinity\\n")
        for r in rows:
            fo.write(f"{{r['identifier']}},{{r['peptide']}},{{r['allele']}},{{'1.0' if known else ''}}\\n")
    """)


class FakeBackend:
    def __init__(self, models_dir):
        self.supported_alleles = list(SUPPORTED)
        self.seqs = {"DLA-88*34:01": SEQ_34, "DLA-88*508:01": SEQ_508, "HLA-A*02:01": "Y" * 37}

    def normalize(self, spelling):
        table = {"DLA-88*508:01": "DLA-88*508:01", "DLA-88*034:01": "DLA-88*34:01",
                 "DLA-88*34:01": "DLA-88*34:01"}
        if spelling in table:
            return table[spelling], ""
        return None, f"ValueError: cannot parse {spelling}"

    def pseudosequence(self, name):
        return self.seqs.get(name)

    def names_with_pseudosequence(self, sequence):
        return sorted(n for n, s in self.seqs.items() if s == sequence)

    def calibrated(self, name):
        return name.startswith("DLA")


class ReadPeptides(unittest.TestCase):
    def write(self, text):
        fo = tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False)
        fo.write(text)
        fo.close()
        self.addCleanup(os.unlink, fo.name)
        return fo.name

    def test_reads_in_order(self):
        self.assertEqual(chk.read_peptides(self.write("MFLAAMATIAK\nSIINFEKL\n")),
                         ["MFLAAMATIAK", "SIINFEKL"])

    def test_refuses_blank_line(self):
        with self.assertRaisesRegex(chk.InputError, "blank line"):
            chk.read_peptides(self.write("SIINFEKL\n\nSIINFEKL\n"))

    def test_refuses_lower_case_and_nonstandard(self):
        with self.assertRaisesRegex(chk.InputError, "outside the 20"):
            chk.read_peptides(self.write("siinfekl\n"))
        with self.assertRaisesRegex(chk.InputError, "'X'"):
            chk.read_peptides(self.write("SIINXEKL\n"))

    def test_refuses_empty_file(self):
        with self.assertRaisesRegex(chk.InputError, "no peptides"):
            chk.read_peptides(self.write(""))


class ParseAlleles(unittest.TestCase):
    def test_pairs(self):
        self.assertEqual(chk.parse_alleles(["9-15_ipd=DLA-88*508:01"]), [("9-15_ipd", "DLA-88*508:01")])

    def test_refuses_duplicate_bad_and_missing(self):
        with self.assertRaisesRegex(chk.InputError, "twice"):
            chk.parse_alleles(["a=X", "a=Y"])
        with self.assertRaisesRegex(chk.InputError, "LABEL=SPELLING"):
            chk.parse_alleles(["DLA-88*508:01"])
        with self.assertRaisesRegex(chk.InputError, "label may hold"):
            chk.parse_alleles(["a/b=X"])
        with self.assertRaisesRegex(chk.InputError, "no --allele"):
            chk.parse_alleles([])


class ForkPointFilter(unittest.TestCase):
    """The module strips '*' from the supported list, so only a spelling without '*' survives."""

    def test_spelling_with_star_is_dropped(self):
        self.assertFalse(chk.survives_fork_point_filter("DLA-88*508:01", SUPPORTED))

    def test_spelling_without_star_survives(self):
        self.assertTrue(chk.survives_fork_point_filter("DLA-88508:01", SUPPORTED))
        self.assertTrue(chk.survives_fork_point_filter("DLA-8834:01", SUPPORTED))

    def test_ipd_three_digit_spelling_of_034_is_dropped(self):
        self.assertFalse(chk.survives_fork_point_filter("DLA-88034:01", SUPPORTED))

    def test_pattern_is_anchored_at_end(self):
        self.assertFalse(chk.survives_fork_point_filter("DLA-88508:011", SUPPORTED))


class LensV192Filter(unittest.TestCase):
    """lens-v1.9.2 protects HLA- and H2-, then drops every row that still holds a '-'."""

    def test_every_dla_spelling_is_dropped(self):
        for spelling in ("DLA-88*508:01", "DLA-88508:01", "DLA-88*034:01", "DLA-88034:01",
                         "DLA-88*34:01", "DLA-8834:01"):
            self.assertFalse(chk.survives_lens_v1_9_2_filter(spelling), spelling)

    def test_human_and_mouse_spellings_survive(self):
        self.assertTrue(chk.survives_lens_v1_9_2_filter("HLA-A*02:01"))
        self.assertTrue(chk.survives_lens_v1_9_2_filter("H2-Kb"))

    def test_a_dash_elsewhere_in_the_row_drops_it(self):
        self.assertFalse(chk.survives_lens_v1_9_2_filter("HLA-A*02:01", identifier="pep-1"))
        self.assertFalse(chk.survives_lens_v1_9_2_filter("H-2-Kb"))


class Run(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = pathlib.Path(self.tmp.name)
        self.peptides = self.dir / "peptides.txt"
        self.peptides.write_text("MFLAAMATIAK\nSIINFEKL\n")
        self.predict = self.dir / "fake-predict"
        self.predict.write_text(FAKE_PREDICT)
        self.predict.chmod(self.predict.stat().st_mode | stat.S_IXUSR)
        self.alleles = [("9-15_ipd", "DLA-88*508:01"), ("PN62_ipd", "DLA-88*034:01"),
                        ("PN62_bad", "DLA-88*999:99")]

    def run_check(self, out, module="fork-point"):
        return chk.run(self.dir, self.peptides, out, self.alleles,
                       backend_factory=FakeBackend, predict_command=str(self.predict),
                       module=module)

    def test_writes_representation_and_keeps_every_output(self):
        out = self.dir / "result"
        self.run_check(out)
        with open(out / "allele_representation.tsv") as fo:
            rows = {r["label"]: r for r in csv.DictReader(fo, delimiter="\t")}
        self.assertEqual(rows["9-15_ipd"]["normalized_name"], "DLA-88*508:01")
        self.assertEqual(rows["9-15_ipd"]["pseudosequence"], SEQ_508)
        self.assertEqual(rows["9-15_ipd"]["survives_fork_point_module_filter"], "FALSE")
        self.assertEqual(rows["9-15_ipd"]["survives_lens_v1_9_2_module_filter"], "FALSE")
        self.assertEqual(rows["PN62_ipd"]["normalized_name"], "DLA-88*34:01")
        self.assertEqual(rows["PN62_ipd"]["supported"], "TRUE")
        self.assertEqual(rows["PN62_bad"]["supported"], "FALSE")
        self.assertIn("cannot parse", rows["PN62_bad"]["normalize_error"])
        self.assertEqual(rows["PN62_bad"]["predict_exit_status"], "1")
        self.assertEqual(rows["9-15_ipd"]["predict_exit_status"], "0")
        self.assertEqual((out / "supported_alleles.txt").read_text().split(), SUPPORTED)
        for label, _ in self.alleles:
            self.assertTrue((out / "predictions" / f"{label}.input.csv").exists())
            self.assertTrue((out / "predictions" / f"{label}.log").exists())
        with open(out / "predictions" / "9-15_ipd.csv") as fo:
            self.assertEqual(len(list(csv.DictReader(fo))), 2)
        self.assertTrue((out / "versions.tsv").read_text().startswith("distribution\tversion\n"))

    def test_fork_point_module_layout(self):
        out = self.dir / "result"
        self.run_check(out)
        with open(out / "predictions" / "9-15_ipd.input.csv") as fo:
            self.assertEqual(fo.readline(), "identifier,peptide,allele\n")
        self.assertNotIn("--no-throw", (out / "predictions" / "9-15_ipd.log").read_text())

    def test_lens_v1_9_2_module_layout(self):
        out = self.dir / "result"
        self.run_check(out, module="lens-v1.9.2")
        with open(out / "predictions" / "9-15_ipd.input.csv") as fo:
            self.assertEqual(fo.readline(), "identifier,peptide,allele,n_flank,c_flank\n")
            self.assertEqual(fo.readline(), "check_0001,MFLAAMATIAK,DLA-88*508:01,,\n")
        self.assertIn("--no-throw", (out / "predictions" / "9-15_ipd.log").read_text())
        with open(out / "allele_representation.tsv") as fo:
            rows = {r["label"]: r for r in csv.DictReader(fo, delimiter="\t")}
        # --no-throw: an allele MHCflurry cannot use exits 0 with empty scores.
        self.assertEqual(rows["PN62_bad"]["predict_exit_status"], "0")
        with open(out / "predictions" / "PN62_bad.csv") as fo:
            self.assertEqual({r["mhcflurry_affinity"] for r in csv.DictReader(fo)}, {""})

    def test_refuses_unknown_module(self):
        with self.assertRaisesRegex(chk.InputError, "--module"):
            self.run_check(self.dir / "r3", module="lens-v1.9.3")

    def test_refuses_existing_output_directory(self):
        out = self.dir / "result"
        out.mkdir()
        with self.assertRaises(FileExistsError):
            self.run_check(out)

    def test_refuses_list_that_differs_from_library(self):
        class Other(FakeBackend):
            def __init__(self, models_dir):
                super().__init__(models_dir)
                self.supported_alleles = ["HLA-A*02:01"]
        with self.assertRaisesRegex(chk.InputError, "differ"):
            chk.run(self.dir, self.peptides, self.dir / "r2", self.alleles,
                    backend_factory=Other, predict_command=str(self.predict))


class RunsInBothImages(unittest.TestCase):
    """The tool runs in the MHCflurry images, not in this image's Python.

    Their configurations, read from Docker Hub on 2026-10-08, install Miniconda
    py39_4.12.0 (spvensko/mhcflurry:2.0.6, the fork point) and py310_23.3.1-0
    (spvensko/mhcflurry:2.1.1, lens-v1.9.2). So the tool must be Python 3.9.
    `ast.parse` with feature_version rejects most later syntax; it does not catch a
    standard-library call added after 3.9.
    """

    def test_parses_as_python_3_9(self):
        source = pathlib.Path(chk.__file__).read_text(encoding="utf8")
        ast.parse(source, feature_version=(3, 9))


if __name__ == "__main__":
    unittest.main()
