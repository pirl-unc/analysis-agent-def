"""Tests for tools/mixcr4_read_qc_check.py. Run: python3 -m unittest discover -s tests"""
import gzip
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

SETUP = pathlib.Path(__file__).resolve().parents[1]
TOOL = SETUP / "tools" / "mixcr4_read_qc_check.py"
PREFIX = "dotti-Xu_01-ar-x"


def fastq(path, n):
    with gzip.open(path, "wt") as fo:
        for i in range(n):
            fo.write(f"@r{i}\nACGT\n+\nIIII\n")


class ReadQcCheckTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=str(SETUP / "scratch"))
        self.dir = pathlib.Path(self.tmp.name)
        self.mixcr4 = self.dir / "mixcr4"
        self.mixcr4.mkdir()
        self.qc = self.dir / "qc"
        (self.mixcr4 / f"{PREFIX}.align.report.json").write_text(json.dumps({"totalReadsProcessed": 10, "aligned": 6}))
        (self.mixcr4 / f"{PREFIX}.clones_TRB.tsv").write_text("cloneId\n")

    def tearDown(self):
        self.tmp.cleanup()

    def published_qc(self, aligned=6, not_aligned=4, zips=4, multiqc=True):
        for mate in ("R1", "R2"):
            fastq(self.mixcr4 / f"{PREFIX}.aligned_{mate}.fastq.gz", aligned)
            fastq(self.mixcr4 / f"{PREFIX}.not_aligned_{mate}.fastq.gz", not_aligned)
        (self.mixcr4 / f"{PREFIX}.vdjca").write_text("v")
        run = self.qc / "dotti" / "Xu_01" / "ar-x" / "fastqc"
        run.mkdir(parents=True)
        for i in range(zips):
            (run / f"f{i}_fastqc.zip").write_text("z")
        if multiqc:
            (self.qc / "multiqc").mkdir()
            (self.qc / "multiqc" / "multiqc_report.html").write_text("h")

    def run_tool(self, which):
        return subprocess.run([sys.executable, str(TOOL), "--mixcr4-dir", str(self.mixcr4), "--qc-dir", str(self.qc),
                               "--label", "case", which], capture_output=True, text=True)

    def test_qc_case_matches_the_report(self):
        self.published_qc()
        proc = self.run_tool("--expect-qc")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("aligned reads: report 6, aligned_R1 6, aligned_R2 6: match", proc.stdout)
        self.assertIn("not-aligned reads: report 4, not_aligned_R1 4, not_aligned_R2 4: match", proc.stdout)
        self.assertIn("FastQC reports: 4 (4 expected)", proc.stdout)
        self.assertIn("read QC check: as expected", proc.stdout)

    def test_a_count_that_differs_from_the_report_is_a_mismatch(self):
        self.published_qc(aligned=5)
        out = self.run_tool("--expect-qc").stdout
        self.assertIn("aligned reads: report 6, aligned_R1 5, aligned_R2 5: MISMATCH", out)
        self.assertIn("read QC check: NOT AS EXPECTED", out)

    def test_missing_multiqc_or_fastqc_is_not_as_expected(self):
        self.published_qc(zips=2, multiqc=False)
        out = self.run_tool("--expect-qc").stdout
        self.assertIn("FastQC reports: 2 (4 expected)", out)
        self.assertIn("MultiQC report: none", out)
        self.assertIn("read QC check: NOT AS EXPECTED", out)

    def test_off_case_with_nothing_extra_is_as_expected(self):
        proc = self.run_tool("--expect-off")
        self.assertIn("published beyond the table and reports: none", proc.stdout)
        self.assertIn("qc directory: absent", proc.stdout)
        self.assertIn("read QC check: as expected", proc.stdout)

    def test_off_case_with_a_published_vdjca_is_not_as_expected(self):
        (self.mixcr4 / f"{PREFIX}.vdjca").write_text("v")
        out = self.run_tool("--expect-off").stdout
        self.assertIn(f"published beyond the table and reports: {PREFIX}.vdjca", out)
        self.assertIn("read QC check: NOT AS EXPECTED", out)

    def test_a_qc_case_without_its_fastq_stops_with_status_2(self):
        proc = self.run_tool("--expect-qc")
        self.assertEqual(proc.returncode, 2)
        self.assertIn("expected one *.aligned_R1.fastq.gz, found 0", proc.stderr)


if __name__ == "__main__":
    unittest.main()
