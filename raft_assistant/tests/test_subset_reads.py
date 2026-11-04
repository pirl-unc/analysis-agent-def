"""Tests for projects/Hess_DH82_Neoantigen_2026/raft_setup/subset_reads.sh, on small gzipped FASTQ
pairs named as the clone files are, in a source directory given by SUBSET_SOURCE_DIR.

The script runs on the host, whose sha256sum is GNU coreutils; this image's is uutils. A stand-in
sha256sum first on PATH accepts only `sha256sum FILE...`, the form the two treat alike.
Run: python3 -m unittest discover -s tests
"""
import csv
import gzip
import os
import pathlib
import subprocess
import tempfile
import unittest

REPO = pathlib.Path(__file__).resolve().parents[1]
SCRIPT = REPO / "projects" / "Hess_DH82_Neoantigen_2026" / "raft_setup" / "subset_reads.sh"
SHEET = REPO / "projects" / "Hess_DH82_Neoantigen_2026" / "samples.tsv"
SCRATCH = REPO / "scratch"
STRICT_SHA256SUM = """#!/usr/bin/env bash
for a in "$@"; do case "$a" in -*) echo "stand-in sha256sum: option $a refused" >&2; exit 64;; esac; done
exec /usr/bin/sha256sum "$@"
"""


def prefixes():
    with SHEET.open() as fh:
        return [row["File_Prefix"] for row in csv.DictReader(fh, delimiter="\t")]


def fastq(n, read, start=0):
    return "".join(f"@A00600:254:H5W5NDSX5:1:1101:{i}:1000 {read}:N:0:TT\nACGT\n+\nFFFF\n"
                   for i in range(start, start + n))


class SubsetReads(unittest.TestCase):
    def setUp(self):
        SCRATCH.mkdir(exist_ok=True)
        self.tmp = tempfile.TemporaryDirectory(dir=SCRATCH, prefix="test_subset_reads.")
        root = pathlib.Path(self.tmp.name)
        self.src, self.dest, self.bin = root / "src", root / "dest", root / "bin"
        for d in (self.src, self.dest, self.bin):
            d.mkdir()
        (self.bin / "sha256sum").write_text(STRICT_SHA256SUM)
        (self.bin / "sha256sum").chmod(0o755)

    def tearDown(self):
        self.tmp.cleanup()

    def write_source(self, n=10, r2_start=0):
        for prefix in prefixes():
            for read, start in ((1, 0), (2, r2_start)):
                with gzip.open(self.src / f"{prefix}_R{read}_001.fastq.gz", "wt") as fh:
                    fh.write(fastq(n, read, start))

    def run_script(self, *args):
        env = dict(os.environ, SUBSET_SOURCE_DIR=str(self.src),
                   PATH=f"{self.bin}:{os.environ.get('PATH', '/usr/bin:/bin')}")
        return subprocess.run(["bash", str(SCRIPT), *args], env=env,
                              capture_output=True, text=True, timeout=120)

    def test_writes_each_pair_under_the_lookup_names(self):
        self.write_source(n=10)
        proc = self.run_script("3", str(self.dest))
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(len(prefixes()), 2)
        for prefix in prefixes():
            for read in (1, 2):
                with gzip.open(self.dest / f"{prefix}_{read}.fastq.gz", "rt") as fh:
                    self.assertEqual(fh.read(), fastq(3, read))
        record = (self.dest / "SUBSET_RECORD.tsv").read_text()
        self.assertIn("read_pairs\t3\n", record)
        self.assertEqual(record.count("\nsha256\t"), 4)
        self.assertFalse(list(self.dest.glob("*.partial")))

    def test_refuses_a_source_shorter_than_the_count(self):
        self.write_source(n=2)
        proc = self.run_script("3", str(self.dest))
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("has 8 lines, not 12", proc.stderr)
        self.assertFalse(list(self.dest.glob("*.fastq.gz")))

    def test_refuses_mates_that_name_different_reads(self):
        self.write_source(n=10, r2_start=1)
        proc = self.run_script("3", str(self.dest))
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("do not name the same reads", proc.stderr)
        self.assertFalse((self.dest / "SUBSET_RECORD.tsv").exists())

    def test_refuses_to_overwrite(self):
        self.write_source(n=10)
        existing = self.dest / f"{prefixes()[1]}_2.fastq.gz"
        existing.write_text("kept")
        proc = self.run_script("3", str(self.dest))
        self.assertEqual(proc.returncode, 2)
        self.assertIn("exists; move it aside first", proc.stderr)
        self.assertEqual(existing.read_text(), "kept")
        self.assertEqual(sorted(p.name for p in self.dest.iterdir()), [existing.name])

    def test_refuses_bad_arguments(self):
        self.write_source()
        for args in ((), ("0", str(self.dest)), ("3x", str(self.dest)),
                     ("3", str(self.dest / "missing"))):
            proc = self.run_script(*args)
            self.assertEqual(proc.returncode, 2, (args, proc.stderr))


if __name__ == "__main__":
    unittest.main()
