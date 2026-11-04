"""Tests for tools/subset_fastq_pair.py. Run: python3 -m unittest discover -s tests"""
import gzip
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest

SETUP = pathlib.Path(__file__).resolve().parents[1]
# Scratch lives outside the tests' folder, which is read-only where the shared code is
# installed (/agent_lib/tests); RRD_TEST_SCRATCH names another place.
SCRATCH = (pathlib.Path(os.environ.get("RRD_TEST_SCRATCH") or tempfile.gettempdir()) / "raft_run_designer_tests")
SCRATCH.mkdir(parents=True, exist_ok=True)
TOOL = SETUP / "tools" / "subset_fastq_pair.py"


def write_pair(directory, n, r2_names=None, r2_n=None):
    paths = [directory / "in_R1.fastq.gz", directory / "in_R2.fastq.gz"]
    names2 = r2_names or [f"M:1:{i}" for i in range(r2_n if r2_n is not None else n)]
    with gzip.open(paths[0], "wt") as fo:
        for i in range(n):
            fo.write(f"@M:1:{i} 1:N:0:1\nACGT{i % 10}\n+\nIIIII\n")
    with gzip.open(paths[1], "wt") as fo:
        for i, name in enumerate(names2):
            fo.write(f"@{name} 2:N:0:1\nTTTT{i % 10}\n+\nIIIII\n")
    return paths


class SubsetTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=str(SCRATCH))
        self.dir = pathlib.Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def run_tool(self, r1, r2, every, pairs, name="sub"):
        return subprocess.run([sys.executable, str(TOOL), "--r1", str(r1), "--r2", str(r2),
                               "--every", str(every), "--pairs", str(pairs),
                               "--out-dir", str(self.dir / "out"), "--name", name],
                              capture_output=True, text=True)

    def names(self, path):
        with gzip.open(path, "rt") as fo:
            return [line.split()[0][1:] for i, line in enumerate(fo) if i % 4 == 0]

    def test_takes_every_kth_pair_from_the_first_and_keeps_the_pairs_together(self):
        r1, r2 = write_pair(self.dir, 25)
        proc = self.run_tool(r1, r2, 10, 100)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        expected = ["M:1:0", "M:1:10", "M:1:20"]
        self.assertEqual(self.names(self.dir / "out" / "sub_R1.fastq.gz"), expected)
        self.assertEqual(self.names(self.dir / "out" / "sub_R2.fastq.gz"), expected)
        self.assertEqual(proc.stdout.count("\t3 pairs\tsha256 "), 2)

    def test_stops_at_the_pair_count(self):
        r1, r2 = write_pair(self.dir, 100)
        proc = self.run_tool(r1, r2, 3, 5)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(self.names(self.dir / "out" / "sub_R1.fastq.gz"),
                         ["M:1:0", "M:1:3", "M:1:6", "M:1:9", "M:1:12"])

    def test_same_input_gives_the_same_bytes(self):
        r1, r2 = write_pair(self.dir, 30)
        first = self.run_tool(r1, r2, 2, 10).stdout
        second = self.run_tool(r1, r2, 2, 10).stdout
        self.assertEqual(first, second)

    def test_records_are_copied_whole(self):
        r1, r2 = write_pair(self.dir, 5)
        self.run_tool(r1, r2, 1, 5)
        with gzip.open(r1, "rt") as a, gzip.open(self.dir / "out" / "sub_R1.fastq.gz", "rt") as b:
            self.assertEqual(a.read(), b.read())

    def test_stops_when_read_names_differ(self):
        r1, r2 = write_pair(self.dir, 5, r2_names=["M:1:0", "M:1:1", "M:1:X", "M:1:3", "M:1:4"])
        proc = self.run_tool(r1, r2, 1, 5)
        self.assertEqual(proc.returncode, 2)
        self.assertIn("pair 3: read names differ", proc.stderr)

    def test_stops_when_one_file_ends_early(self):
        for r2_n, message in ((3, "ends before"), (7, "ends before")):
            with self.subTest(r2_n=r2_n):
                r1, r2 = write_pair(self.dir, 5, r2_n=r2_n)
                proc = self.run_tool(r1, r2, 1, 100)
                self.assertEqual(proc.returncode, 2, proc.stdout)
                self.assertIn(message, proc.stderr)


if __name__ == "__main__":
    unittest.main()
