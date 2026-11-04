"""Tests for tools/mixcr4_umi_check.py. Run: python3 -m unittest discover -s tests

The clonotype tables here are written by hand in the shape of a MiXCR 4 exportClones
table; MiXCR is not run. The expected counts are built by make_takara_umi_pair.py from the
library subset in data/.
"""
import contextlib
import io
import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "tools"))
import make_takara_umi_pair as mk  # noqa: E402
import mixcr4_umi_check as chk  # noqa: E402

LIBRARY = pathlib.Path(__file__).resolve().parent / "data" / "repseqio_v5_1_mouse_trb_subset.json"
HEADER = ["cloneId", "readCount", "uniqueMoleculeCount", "nSeqCDR3", "aaSeqCDR3", "bestVHit"]


class Check(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = pathlib.Path(self.tmp.name)
        mk.build(str(LIBRARY), str(self.dir / "pair"))
        self.expected = self.dir / "pair" / "expected_counts.tsv"

    def tearDown(self):
        self.tmp.cleanup()

    def run_check(self, rows, header=HEADER):
        table = self.dir / "t.tsv"
        table.write_text("\n".join("\t".join(r) for r in [header] + rows) + "\n")
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            code = chk.main(["--expected", str(self.expected), "--table", str(table), "--label", "L"])
        return code, out.getvalue()

    def test_counts_as_mixcr_predicts(self):
        code, out = self.run_check([
            ["0", "13", "3", "x", "CASGDGGTGGPSYEQYF", "TRBV13-2"],
            ["1", "9", "3", "x", "CASSIGGTGGAPNTEVFF", "TRBV19"],
            ["2", "7", "1", "x", "CASSQEGDRGPNYAEQFF", "TRBV5"],
        ])
        self.assertEqual(code, 0)
        self.assertIn("molecules as MiXCR's model predicts: 3 of 3 productive clonotypes", out)
        self.assertIn("UMI correction, clonotype A (error base Q15, parent of 5 reads): folded, "
                      "predicted folded, as predicted", out)
        self.assertIn("UMI correction, clonotype B (error base Q40, parent of 6 reads): not folded, "
                      "predicted not folded, as predicted", out)
        self.assertIn("non-productive clonotype in table: no", out)
        self.assertIn("header: cloneId | readCount | uniqueMoleculeCount", out)

    def test_an_unfolded_low_quality_error_is_flagged(self):
        _, out = self.run_check([["0", "13", "4", "x", "CASGDGGTGGPSYEQYF", "TRBV13-2"]])
        self.assertIn("clonotype A (error base Q15, parent of 5 reads): not folded, predicted folded, "
                      "NOT AS PREDICTED", out)
        self.assertIn("molecules as MiXCR's model predicts: 0 of 3", out)

    def test_a_folded_q40_error_is_flagged(self):
        _, out = self.run_check([["1", "9", "2", "x", "CASSIGGTGGAPNTEVFF", "TRBV19"]])
        self.assertIn("clonotype B (error base Q40, parent of 6 reads): folded, predicted not folded, "
                      "NOT AS PREDICTED", out)

    def test_a_clonotype_split_over_rows_is_summed(self):
        _, out = self.run_check([
            ["0", "10", "2", "x", "CASGDGGTGGPSYEQYF", "TRBV13-2"],
            ["1", "3", "1", "x", "CASGDGGTGGPSYEQYF", "TRBV13-2"],
        ])
        self.assertIn("clonotype A (error base Q15, parent of 5 reads): folded", out)

    def test_a_non_productive_row_is_reported(self):
        _, out = self.run_check([["0", "8", "2", "x", "CTCSAEGDWGGPTKTPST", "TRBV1"]])
        self.assertIn("non-productive clonotype in table: yes", out)

    def test_a_missing_molecule_column_names_the_header(self):
        code, out = self.run_check([["0", "13", "x", "CASGDGGTGGPSYEQYF"]],
                                   header=["cloneId", "readCount", "nSeqCDR3", "aaSeqCDR3"])
        self.assertEqual(code, 2)
        self.assertIn("0 columns for the molecule count; header: cloneId | readCount", out)


if __name__ == "__main__":
    unittest.main()
