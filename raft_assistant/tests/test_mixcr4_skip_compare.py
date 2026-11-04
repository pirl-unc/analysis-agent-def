"""Tests for tools/mixcr4_skip_compare.py. Run: python3 -m unittest discover -s tests

The fixtures in data/mixcr4_skip_compare/ are MiXCR 4.7.0's own reports and tables from the
host test run 20261027T005547Z on the synthetic Takara pair (preset and skip9 cases).
"""
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

SETUP = pathlib.Path(__file__).resolve().parents[1]
TOOL = SETUP / "tools" / "mixcr4_skip_compare.py"
DATA = SETUP / "tests" / "data" / "mixcr4_skip_compare"
TABLE = "takara_umi-synthetic-ar-synthetic.clones_TRB.tsv"


class SkipCompareTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=str(SETUP / "scratch"))
        self.dir = pathlib.Path(self.tmp.name)
        for case in ("preset", "skip9"):
            shutil.copytree(DATA / case, self.dir / case)

    def tearDown(self):
        self.tmp.cleanup()

    def run_tool(self):
        return subprocess.run([sys.executable, str(TOOL), "--case", f"preset={self.dir / 'preset'}",
                               "--case", f"skip9={self.dir / 'skip9'}"], capture_output=True, text=True)

    def edit_table(self, case, edit):
        path = self.dir / case / TABLE
        lines = path.read_text().splitlines()
        path.write_text("\n".join(edit(lines)) + "\n")

    def test_reports_both_cases_from_mixcr_s_own_reports(self):
        proc = self.run_tool()
        self.assertEqual(proc.returncode, 0, proc.stderr)
        out = proc.stdout
        self.assertEqual(out.count("reads: 37; tag pattern matched: 37 (100.00%); aligned: 37 (100.00%)"), 2)
        self.assertIn("read 1 starts at base (0-based): 5 in 37", out)
        self.assertIn("read 1 starts at base (0-based): 9 in 37", out)
        self.assertEqual(out.count("UMIs: 10 in, 9 out, 1 directly corrected"), 2)
        self.assertEqual(out.count("table: 3 rows, 3 clonotypes (CDR3 nucleotides, V, J), 29 reads, 7 molecules; by chain: TRB 3"), 2)
        self.assertIn("shared clonotypes: 3; only in preset: 0 (0 molecules); only in skip9: 0 (0 molecules)", out)
        self.assertIn("shared with a different molecule count: 0\n", out)
        self.assertIn("  CASGDGGTGGPSYEQYF\tTRBV13-2*00\tTRBJ2-7*00\t3\t3", out)

    def test_names_the_clonotype_whose_molecules_differ_most(self):
        def change(lines):
            return [l.replace("\t13.0\t3\t", "\t13.0\t2\t") if "CASGDGGTGGPSYEQYF" in l else l for l in lines]
        self.edit_table("skip9", change)
        out = self.run_tool().stdout
        self.assertIn("shared with a different molecule count: 1; largest difference: "
                      "CASGDGGTGGPSYEQYF TRBV13-2*00 TRBJ2-7*00, 3 in preset, 2 in skip9", out)

    def test_counts_a_clonotype_present_in_one_case_only(self):
        self.edit_table("skip9", lambda lines: [l for l in lines if "CASSQEGDRGPNYAEQFF" not in l])
        out = self.run_tool().stdout
        self.assertIn("shared clonotypes: 2; only in preset: 1 (1 molecules); only in skip9: 0 (0 molecules)", out)
        self.assertIn("  CASSQEGDRGPNYAEQFF\tTRBV5*00\tTRBJ2-1*00\t1\tabsent", out)

    def test_sums_rows_that_share_cdr3_v_and_j(self):
        # 4.7.0 assembles by the whole V-D-J region, so one CDR3 can head two rows.
        def duplicate(lines):
            extra = [l for l in lines if "CASSQEGDRGPNYAEQFF" in l][0].split("\t")
            extra[1] = "9"
            return lines + ["\t".join(extra)]
        self.edit_table("preset", duplicate)
        out = self.run_tool().stdout
        self.assertIn("table: 4 rows, 3 clonotypes (CDR3 nucleotides, V, J), 36 reads, 8 molecules; by chain: TRB 3", out)
        self.assertIn("  CASSQEGDRGPNYAEQFF\tTRBV5*00\tTRBJ2-1*00\t2\t1", out)

    def test_stops_on_a_missing_report(self):
        (self.dir / "skip9" / "takara_umi-synthetic-ar-synthetic.refine.report.json").unlink()
        proc = self.run_tool()
        self.assertEqual(proc.returncode, 2)
        self.assertIn("expected one *.refine.report.json, found 0", proc.stderr)

    def test_stops_on_a_table_without_a_molecule_column(self):
        self.edit_table("preset", lambda lines: [lines[0].replace("uniqueMoleculeCount", "uniqueTags")] + lines[1:])
        proc = self.run_tool()
        self.assertEqual(proc.returncode, 2)
        self.assertIn("no molecule count column", proc.stderr)


    def test_reads_every_chain_s_table(self):
        # MiXCR splits the export by chain; the real Xu_01 subset gave TRB and TRA tables.
        trb = (self.dir / "preset" / TABLE).read_text().splitlines()
        row = trb[1].split("\t")
        row[0], row[4], row[6] = "TRA", "TGTGCAGCAAGTTTT", "CAASF"
        row[7], row[9] = "TRAV14-1*00", "TRAJ1*00"
        (self.dir / "preset" / TABLE.replace("TRB", "TRA")).write_text(trb[0] + "\n" + "\t".join(row) + "\n")
        proc = self.run_tool()
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("table: 4 rows, 4 clonotypes (CDR3 nucleotides, V, J), 42 reads, 10 molecules; by chain: TRA 1, TRB 3", proc.stdout)
        self.assertIn("shared clonotypes: 3; only in preset: 1 (3 molecules); only in skip9: 0 (0 molecules)", proc.stdout)

if __name__ == "__main__":
    unittest.main()
