"""Tests for tools/dotti_mixcr4_trb_run.sh and tools/dotti_mixcr4_trb_check.py.
Run: python3 -m unittest discover -s tests

The script runs on a Longleaf login node, with Slurm, Apptainer and the MiXCR licence. Here it
runs against the real frozen v0.1.9 release and the real manifest, parameter file and profile in
projects/Dotti_B7H3CART_2026/, with RAFT's own commands and the release's Nextflow. What is not
real: `singularity`, `mixcr`, `fastqc` and `multiqc` are the stand-ins of
test_mixcr4_read_qc_host_test.py; the FASTQs are one-record stand-ins under the dataset's real
file names, so the input checksum step is skipped; the licence is a stand-in file, set by a second
parameter file; Nextflow's executor is local, under a profile of the same name, `longleaf`, with
RAFT's core cap lowered to this image's 2; and RAFT's dependency check is bypassed, since this
image has no Apptainer. Neither MiXCR, FastQC nor MultiQC runs, so these tests show the script's
steps and what RAFT assembles, not what the run finds.
"""
import csv
import gzip
import json
import os
import pathlib
import shutil
import stat
import subprocess
import sys
import tempfile
import threading
import time
import unittest

SETUP = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SETUP / "tests"))
sys.path.insert(0, str(SETUP / "tools"))
from test_mixcr4_read_qc_host_test import FASTQC, MIXCR, MULTIQC, SINGULARITY  # noqa: E402
import dotti_mixcr4_trb_check  # noqa: E402

SCRIPT = SETUP / "tools" / "dotti_mixcr4_trb_run.sh"
D = SETUP / "projects" / "Dotti_B7H3CART_2026"
RELEASE = pathlib.Path("/proj/bgvincentlab/users/dbortone/agent_work/analysis_agent_def/shared_resources/workflows/versions/v0.1.9")
TAG = r"^N{9}(R1:*) \ ^(UMI:N{12})N{10}(R2:*)"

LOCAL_PROFILE = """profiles {
  longleaf {
    process.executor = 'local'
    singularity.enabled = true
    executor { exitReadTimeout = '30 min' }
  }
}
"""


def _libraries():
    with open(D / "dotti_trb_libraries.tsv", encoding="utf8") as fo:
        return list(csv.DictReader(fo, delimiter="\t"))


class Harness:
    """A scratch directory with stand-in tools, FASTQs, a licence and the script's settings."""

    def __init__(self):
        self.tmp = tempfile.TemporaryDirectory(dir=str(SETUP / "scratch"))
        self.dir = pathlib.Path(self.tmp.name)
        self.bin = self.dir / "bin"
        self.bin.mkdir()
        self.calls = self.dir / "mixcr_calls.txt"
        for name, text in (("singularity", SINGULARITY), ("mixcr", MIXCR), ("fastqc", FASTQC), ("multiqc", MULTIQC)):
            path = self.bin / name
            path.write_text(text.replace("__LOG__", str(self.dir / "singularity.log"))
                            .replace("__CALLS__", str(self.calls))
                            .replace("__FASTQC__", str(self.dir / "fastqc.txt"))
                            .replace("__MULTIQC__", str(self.dir / "multiqc.txt")))
            path.chmod(path.stat().st_mode | stat.S_IXUSR)
        self.fastqs = self.dir / "dataset" / "fastqs"
        self.fastqs.mkdir(parents=True)
        for row in _libraries():
            for mate in ("R1", "R2"):
                with gzip.open(self.fastqs / f"{row['File_Prefix']}_{mate}_001.fastq.gz", "wt") as fo:
                    fo.write("@r\nACGT\n+\nIIII\n")
        lic_dir = self.dir / "licenses" / "mixcr"
        lic_dir.mkdir(parents=True)
        self.lic = lic_dir / "mi.license"
        self.lic.write_text("not a key\n")
        self.lic.chmod(0o600)
        lic_dir.chmod(0o2700)
        self.extra = self.dir / "licence.config"
        self.extra.write_text(f"params.immuno$manifest_to_mixcr4_umi_clonotypes$license_file = '{self.lic}'\n")
        self.profile = self.dir / "local.profile.config"
        self.profile.write_text(LOCAL_PROFILE)
        self.root = self.dir / "raft" / "mixcr4_trb_01"
        self.logs = self.dir / "run_logs"

    def run(self, **extra_env):
        env = dict(os.environ, PATH=f"{self.bin}:{os.environ['PATH']}", NXF_OFFLINE="true",
                   NXF_HOME=str(self.dir / "nxf_home"),
                   DOTTI_RUN_TEST_ROOT=str(self.root), DOTTI_RUN_TEST_FASTQS=str(self.fastqs),
                   DOTTI_RUN_TEST_LICENSE=str(self.lic), DOTTI_RUN_TEST_LOG_ROOT=str(self.logs),
                   DOTTI_RUN_TEST_PROFILE=str(self.profile), DOTTI_RUN_TEST_EXTRA_CONFIG=str(self.extra),
                   DOTTI_RUN_TEST_SKIP_INPUT_SHA="1", DOTTI_RUN_TEST_RAFT_GLOBAL="--bypass-dependencies",
                   DOTTI_RUN_TEST_RAFT_ARGS="--max-cpus 2 --max-mem 3.GB", **extra_env)
        return subprocess.run(["bash", str(SCRIPT)], capture_output=True, text=True, env=env, timeout=1500)

    def close(self):
        for path in self.dir.rglob("*"):
            if path.is_dir() and not path.is_symlink():
                path.chmod(path.stat().st_mode | stat.S_IWUSR | stat.S_IXUSR)
        self.tmp.cleanup()


@unittest.skipUnless(RELEASE.is_dir() and shutil.which("git"), "v0.1.9 is not bound")
class ProductionRunScript(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h = Harness()
        cls.first = cls.h.run()
        cls.second = cls.h.run()

    @classmethod
    def tearDownClass(cls):
        cls.h.close()

    def test_first_run_assembles_runs_checks_and_records_provenance(self):
        out = self.first.stdout + self.first.stderr
        self.assertEqual(self.first.returncode, 0, out[-4000:])
        for line in ("release " + str(RELEASE) + ": frozen",
                     "subworkflows/immuno 7f8056de1e03bff211cc822c082111d303f942ea",
                     "inputs: 14 FASTQs, SHA-256 as recorded",
                     "licence file mode 600, directory mode 2700",
                     "main.nf: the call raft add-step writes for manifest_to_mixcr4_umi_clonotypes; 10 parameters as set",
                     "project module mixcr bda46742259dfaf4c34a41079764b88bf5f701cf",
                     "mounts.config binds " + str(self.h.fastqs),
                     "== assembly finished", "libraries: 7 of 7 published",
                     "production check: as expected",
                     "dotti production run finished: " + str(self.h.root / "projects" / "mixcr4_trb_01")):
            self.assertIn(line, out)
        self.assertIn("[SUCCESS] completed=59 failed=0", out)
        self.assertTrue(list((self.h.root / "provenance" / "mixcr4_trb_01").glob("*/SHA256SUMS")))
        logs = list(self.h.logs.glob("*.log"))
        self.assertEqual(len(logs), 2)

    def test_raft_config_names_the_release_modules_and_the_dataset(self):
        cfg = json.loads((self.h.root / ".raft.cfg").read_text())
        self.assertEqual(cfg["nextflow_repos"]["nextflow_modules"], str(RELEASE / "modules"))
        self.assertEqual(cfg["filesystem"]["fastqs"], str(self.h.fastqs))

    def test_every_library_reaches_mixcr_with_the_commissioned_settings(self):
        aligns = [line.split() for line in self.h.calls.read_text().splitlines() if line.startswith("align ")]
        self.assertEqual(len(aligns), 7)
        text = self.h.calls.read_text()
        self.assertEqual(text.count("--tag-pattern " + TAG), 7)
        self.assertEqual(text.count("-p takara-mouse-rna-tcr-umi-smarseq"), 7)
        self.assertEqual(text.count("--save-reads"), 7)
        self.assertEqual(text.count("--export-productive-clones-only"), 7)
        names = {row["Patient_Name"] for row in _libraries()}
        for name in names:
            self.assertIn(f"dotti-{name}-ar-{name}_1.fastq.gz", text)

    def test_second_run_resumes_without_assembling_again(self):
        out = self.second.stdout + self.second.stderr
        self.assertEqual(self.second.returncode, 0, out[-4000:])
        self.assertIn("== assembly: already done", out)
        self.assertNotIn("== assembly in", out)
        self.assertIn("cached=59", out)


@unittest.skipUnless(RELEASE.is_dir(), "v0.1.9 is not bound")
class PartialAssembly(unittest.TestCase):
    def test_a_root_with_raft_cfg_and_no_marker_stops_before_raft_runs(self):
        h = Harness()
        try:
            h.root.mkdir(parents=True)
            (h.root / ".raft.cfg").write_text("{}\n")
            proc = h.run()
            out = proc.stdout + proc.stderr
            self.assertNotEqual(proc.returncode, 0)
            self.assertIn("STOP: " + str(h.root) + " holds a partial assembly", out)
            self.assertNotIn("== run started", out)
        finally:
            h.close()

    def test_a_group_readable_licence_stops_in_preflight(self):
        h = Harness()
        try:
            h.lic.chmod(0o640)
            proc = h.run()
            self.assertIn("STOP: the licence file grants access to group or other", proc.stdout + proc.stderr)
            self.assertFalse(h.root.exists())
        finally:
            h.close()


@unittest.skipUnless(RELEASE.is_dir(), "v0.1.9 is not bound")
class FailedLaunches(unittest.TestCase):
    """raft run exits 0 when Nextflow fails, so the script reads the launch's status itself."""

    def _wrap_mixcr(self, h, body):
        real = h.bin / "mixcr.standin"
        (h.bin / "mixcr").rename(real)
        wrapper = h.bin / "mixcr"
        wrapper.write_text("#!/bin/sh\n" + body + f'exec "{real}" "$@"\n')
        wrapper.chmod(0o755)

    def test_a_failed_nextflow_run_stops_without_the_finished_line(self):
        h = Harness()
        try:
            self._wrap_mixcr(h, 'if [ "$1" = assemble ]; then echo "stand-in assemble fails" >&2; exit 1; fi\n')
            proc = h.run()
            out = proc.stdout + proc.stderr
            self.assertNotEqual(proc.returncode, 0)
            self.assertRegex(out, r"STOP: Nextflow run \S+ ended with status ERR")
            self.assertNotIn("== check", out)
            self.assertNotIn("dotti production run finished", out)
        finally:
            h.close()

    def test_a_second_launch_while_the_first_runs_stops_and_the_first_finishes(self):
        h = Harness()
        try:
            gate = h.dir / "gate"
            gate.write_text("hold\n")
            waiting = h.dir / "waiting"
            self._wrap_mixcr(h, f'touch "{waiting}"\nwhile grep -q hold "{gate}"; do sleep 1; done\n')
            result = {}
            first = threading.Thread(target=lambda: result.update(first=h.run()))
            first.start()
            for _ in range(900):
                if waiting.exists():
                    break
                time.sleep(1)
            self.assertTrue(waiting.exists(), "the first launch never reached MiXCR")
            second = h.run()
            gate.write_text("go\n")
            first.join(1500)
            out2 = second.stdout + second.stderr
            self.assertNotEqual(second.returncode, 0)
            self.assertIn("STOP: another launch of this project is still running and holds its lock", out2)
            self.assertNotIn("dotti production run finished", out2)
            out1 = result["first"].stdout + result["first"].stderr
            self.assertEqual(result["first"].returncode, 0, out1[-3000:])
            self.assertIn("production check: as expected", out1)
            self.assertIn("dotti production run finished", out1)
        finally:
            h.close()


class Check(unittest.TestCase):
    def _tree(self, base, drop=None, mismatch=None):
        rows = _libraries()
        for row in rows:
            name = row["Patient_Name"]
            if name == drop:
                continue
            parts = ("dotti", name, row["Run_Name"])
            mixcr4 = base / "samples" / pathlib.Path(*parts) / "mixcr4"
            mixcr4.mkdir(parents=True)
            stem = f"dotti-{name}-{row['Run_Name']}"
            json.dump({"totalReadsProcessed": 5, "aligned": 3}, open(mixcr4 / f"{stem}.align.report.json", "w"))
            for kind, n in (("aligned", 3), ("not_aligned", 2)):
                for mate in ("R1", "R2"):
                    k = n + 1 if (name == mismatch and kind == "aligned" and mate == "R2") else n
                    with gzip.open(mixcr4 / f"{stem}.{kind}_{mate}.fastq.gz", "wt") as fo:
                        fo.write("@r\nA\n+\nI\n" * k)
            (mixcr4 / f"{stem}.vdjca").write_text("x")
            (mixcr4 / f"{stem}.clones_TRB.tsv").write_text("h\na\nb\n")
            qc = base / "qc" / pathlib.Path(*parts) / "fastqc"
            qc.mkdir(parents=True)
            for i in range(4):
                (qc / f"{i}_fastqc.zip").write_text("z")
        (base / "qc" / "multiqc").mkdir(parents=True)
        (base / "qc" / "multiqc" / "multiqc_report.html").write_text("m")

    def _check(self, **kw):
        with tempfile.TemporaryDirectory(dir=str(SETUP / "scratch")) as tmp:
            base = pathlib.Path(tmp)
            self._tree(base, **kw)
            proc = subprocess.run([sys.executable, str(SETUP / "tools" / "dotti_mixcr4_trb_check.py"),
                                   "--outputs", str(base), "--manifest", str(D / "dotti_trb_libraries.tsv")],
                                  capture_output=True, text=True)
        return proc

    def test_seven_complete_libraries_are_as_expected(self):
        proc = self._check()
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("libraries: 7 of 7 published", proc.stdout)
        self.assertEqual(proc.stdout.count("FastQC reports: 4 (4 expected)"), 7)
        self.assertIn("dotti-Xu_03_Hyb-ar-Xu_03_Hyb.clones_TRB.tsv: 2 clonotypes", proc.stdout)
        self.assertTrue(proc.stdout.endswith("production check: as expected\n"))

    def test_a_missing_library_is_not_as_expected(self):
        proc = self._check(drop="Xu_04")
        self.assertIn("libraries: 6 of 7 published", proc.stdout)
        self.assertIn("production check: NOT AS EXPECTED", proc.stdout)

    def test_exported_reads_that_disagree_with_the_report_are_a_mismatch(self):
        proc = self._check(mismatch="Xu_02")
        self.assertIn("aligned reads: report 3, aligned_R1 3, aligned_R2 4: MISMATCH", proc.stdout)
        self.assertIn("production check: NOT AS EXPECTED", proc.stdout)


if __name__ == "__main__":
    unittest.main()
