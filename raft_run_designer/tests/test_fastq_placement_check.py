"""Tests for tools/fastq_placement_check.py. Run: python3 -m unittest discover -s tests

The selection cases follow prepare_fastqs in modules/utilities/utilities.nf at lens-v1.9.2; the
last class holds the tool's read-token patterns equal to the assembly's, when it is reachable.
"""
import contextlib
import hashlib
import io
import os
import pathlib
import re
import sys
import tempfile
import unittest

REPO = pathlib.Path(__file__).resolve().parents[1]
# Scratch lives outside the tests' folder, which is read-only where the shared code is
# installed (/agent_lib/tests); RRD_TEST_SCRATCH names another place.
SCRATCH = (pathlib.Path(os.environ.get("RRD_TEST_SCRATCH") or tempfile.gettempdir()) / "raft_run_designer_tests")
SCRATCH.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(REPO / "tools"))
import fastq_placement_check as chk  # noqa: E402

ASSEMBLY_UTILITIES = pathlib.Path(os.environ.get(
    "LENS_ASSEMBLY", "/nonexistent/LENS_ASSEMBLY_unset")) / "workflow" / "modules" / "utilities" / "utilities.nf"
SHEET = ("Patient_Name\tRun_Name\tDataset\tFile_Prefix\tSequencing_Method\tNormal\tGroup\tAlleles\n"
         "9-15\tar-9-15\tHess_DH82_Neoantigen_2026\t9-15_S2_L001\tRNA-Seq\tFALSE\tclone\tDLA-88*508:01\n"
         "PN62\tar-PN62\tHess_DH82_Neoantigen_2026\tPN-62_S1_L001\tRNA-Seq\tFALSE\tclone\tDLA-88*34:01\n")
VENDOR = ["9-15_S2_L001_R1_001.fastq.gz", "9-15_S2_L001_R2_001.fastq.gz",
          "PN-62_S1_L001_R1_001.fastq.gz", "PN-62_S1_L001_R2_001.fastq.gz"]


class Placement(unittest.TestCase):
    def setUp(self):
        SCRATCH.mkdir(parents=True, exist_ok=True)
        self.tmp = tempfile.TemporaryDirectory(dir=SCRATCH, prefix="test_fastq_placement.")
        root = pathlib.Path(self.tmp.name)
        self.data = root / "datasets" / "NVS163A_Hess"
        self.data.mkdir(parents=True)
        for name in VENDOR:
            (self.data / name).write_bytes(name.encode())
        self.project = root / "raft" / "projects" / "lens_01" / "inputs" / "fastqs"
        self.raft = root / "raft" / "inputs" / "fastqs"
        self.project.mkdir(parents=True)
        self.raft.mkdir(parents=True)
        self.sheet = root / "samples.tsv"
        self.sheet.write_text(SHEET)
        self.mounts = root / "mounts.config"
        self.mounts.write_text("%s,%s\n" % (root / "raft" / "projects" / "lens_01", root / "raft"))

    def tearDown(self):
        self.tmp.cleanup()

    def link_all(self, into=None):
        for name in VENDOR:
            ((into or self.raft) / name).symlink_to(self.data / name)

    def run_check(self, *extra):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = chk.main(["--sheet", str(self.sheet), "--dir", str(self.project),
                             "--dir", str(self.raft), *extra])
        return code, out.getvalue()

    def test_vendor_names_linked_into_the_raft_directory_pass(self):
        self.link_all()
        code, out = self.run_check()
        self.assertEqual(code, 0, out)
        self.assertIn("LENS writes Hess_DH82_Neoantigen_2026-9-15-ar-9-15_1.fastq.gz", out)
        self.assertIn("LENS writes Hess_DH82_Neoantigen_2026-PN62-ar-PN62_2.fastq.gz", out)
        self.assertIn(str(self.data / "PN-62_S1_L001_R2_001.fastq.gz"), out)

    def test_nothing_placed_fails_each_row(self):
        code, out = self.run_check()
        self.assertEqual(code, 1)
        self.assertIn("9-15/ar-9-15: prefix 9-15_S2_L001: no file begins with this prefix", out)
        self.assertIn("2 failure(s)", out)

    def test_a_subset_left_beside_the_full_reads_is_ambiguous(self):
        self.link_all()
        (self.project / "9-15_S2_L001_1.fastq.gz").write_text("subset")
        (self.project / "9-15_S2_L001_2.fastq.gz").write_text("subset")
        code, out = self.run_check()
        self.assertEqual(code, 1)
        self.assertIn("LENS needs exactly one of each", out)
        self.assertIn("1 failure(s)", out)

    def test_the_subset_alone_passes(self):
        for prefix in ("9-15_S2_L001", "PN-62_S1_L001"):
            for read in (1, 2):
                (self.project / ("%s_%d.fastq.gz" % (prefix, read))).write_text("subset")
        code, out = self.run_check()
        self.assertEqual(code, 0, out)

    def test_a_link_that_does_not_resolve_is_named(self):
        self.link_all()
        (self.raft / "9-15_S2_L001_R1_001.fastq.gz").unlink()
        (self.raft / "9-15_S2_L001_R1_001.fastq.gz").symlink_to(self.data / "missing.fastq.gz")
        code, out = self.run_check()
        self.assertEqual(code, 1)
        self.assertIn("does not resolve; LENS would skip it without a word", out)

    def test_a_target_outside_mounts_config_fails(self):
        self.link_all()
        code, out = self.run_check("--mounts", str(self.mounts))
        self.assertEqual(code, 1)
        self.assertEqual(out.count("which mounts.config does not bind"), 4)
        self.mounts.write_text(self.mounts.read_text().strip() + ",%s\n" % self.data)
        code, out = self.run_check("--mounts", str(self.mounts))
        self.assertEqual(code, 0, out)

    def test_recorded_checksums_are_compared(self):
        self.link_all()
        record = pathlib.Path(self.tmp.name) / "clone.sha256"
        record.write_text("".join("%s  %s\n" % (hashlib.sha256(n.encode()).hexdigest(), n) for n in VENDOR))
        code, out = self.run_check("--sha256", str(record))
        self.assertEqual(code, 0, out)
        self.assertEqual(out.count("as recorded"), 4)
        (self.data / VENDOR[3]).write_bytes(b"changed")
        code, out = self.run_check("--sha256", str(record))
        self.assertEqual(code, 1)
        self.assertIn("PN-62_S1_L001_R2_001.fastq.gz does not have its recorded SHA-256", out)

    def test_a_prefix_that_names_another_rows_files_is_caught(self):
        self.link_all()
        self.sheet.write_text(SHEET.replace("PN-62_S1_L001", "9-15_S2_L001"))
        code, out = self.run_check()
        self.assertEqual(code, 1)
        self.assertIn("is also taken by 9-15/ar-9-15", out)

    def test_project_directory_wins_by_name(self):
        self.link_all()
        self.link_all(into=self.project)
        code, out = self.run_check()
        self.assertEqual(code, 0, out)
        self.assertNotIn(str(self.raft), out)


@unittest.skipUnless(ASSEMBLY_UTILITIES.is_file(), f"no assembled utilities.nf at {ASSEMBLY_UTILITIES}")
class SameRulesAsTheAssembly(unittest.TestCase):
    def test_read_patterns_equal_prepare_fastqs(self):
        text = ASSEMBLY_UTILITIES.read_text()
        block = text[text.index("read_patterns = ("):]
        block = block[:block.index("\n)\n")]
        theirs = [p.replace("\\$", "$") for p in re.findall(r"re\.compile\(r'([^']+)'\)", block)]
        self.assertEqual(theirs, [p.pattern for p in chk.READ_PATTERNS])
        self.assertIn("fastq_extensions = ('.fastq.gz', '.fq.gz', '.fastq', '.fq')", text)
        self.assertIn("for source_root in (proj_fq_dir, global_fq_dir):", text)


if __name__ == "__main__":
    unittest.main()
