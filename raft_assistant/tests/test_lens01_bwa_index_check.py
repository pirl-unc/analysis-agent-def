"""Whether tools/lens01_bwa_index_check.sh runs end to end and prints its five sections, with
stand-ins for sacct and squeue that print their arguments, and a fake run project: two Nextflow
logs naming index submissions, one index task with .exitcode, one without, and one task that is
not an index.
Run: python3 -m unittest discover -s tests
"""
import os
import pathlib
import subprocess
import tempfile
import unittest

REPO = pathlib.Path(__file__).resolve().parents[1]
SCRIPT = REPO / "tools" / "lens01_bwa_index_check.sh"
SCRATCH = REPO / "scratch"

STUB = """#!/usr/bin/env bash
echo "{name} $*"
"""
SUBMIT = ("Oct-17 19:02:27.603 [Task submitter] DEBUG nextflow.executor.GridTaskHandler - [SLURM] "
          "submitted process manifest_to_lens:x:{proc} (Canis.fa) > jobId: {job}; workDir: /w\n")


class Lens01BwaIndexCheck(unittest.TestCase):
    def run_script(self):
        SCRATCH.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=SCRATCH) as tmp:
            tmp = pathlib.Path(tmp)
            bin_dir = tmp / "bin"
            bin_dir.mkdir()
            for name in ("sacct", "squeue"):
                stub = bin_dir / name
                stub.write_text(STUB.format(name=name))
                stub.chmod(0o755)
            proj = tmp / "lens_01"
            logs = proj / "logs"
            logs.mkdir(parents=True)
            (logs / ".nextflow.log").write_text(
                SUBMIT.format(proc="bwa_mem2_index", job="5449248")
                + SUBMIT.format(proc="samtools_faidx_process", job="5449250"))
            (logs / ".nextflow.log.1").write_text(
                SUBMIT.format(proc="bwa_mem2_index", job="5433477")
                + SUBMIT.format(proc="star_index", job="5435650"))
            tasks = {"f6/aaa": "bwa-mem2 index  Canis.fa", "2e/bbb": "STAR --runMode genomeGenerate",
                     "cf/ccc": "samtools faidx Canis.fa"}
            for rel, cmd in tasks.items():
                d = proj / "work" / rel
                d.mkdir(parents=True)
                (d / ".command.sh").write_text(cmd + "\n")
                (d / ".command.log").write_text("a\nbinary seq ticks = 1\n")
            (proj / "work" / "2e" / "bbb" / ".exitcode").write_text("143")
            env = dict(os.environ, PATH=f"{bin_dir}:{os.environ['PATH']}", LENS01_PROJECT=str(proj))
            return subprocess.run(["bash", str(SCRIPT)], env=env, capture_output=True,
                                  text=True, check=False)

    def test_prints_five_sections_and_exits_0(self):
        out = self.run_script()
        self.assertEqual(out.returncode, 0, out.stderr)
        for head in ("== 1.", "== 2.", "== 3.", "== 4.", "== 5."):
            self.assertIn(head, out.stdout)

    def test_asks_sacct_for_the_index_jobs_of_both_logs_only(self):
        out = self.run_script().stdout
        self.assertIn("sacct -j 5433477,5435650,5449248 ", out)

    def test_polls_the_queue_as_nextflow_does(self):
        self.assertIn("squeue --noheader -o %i %t -t all -p general -u", self.run_script().stdout)

    def test_lists_index_tasks_with_their_exitcode(self):
        out = self.run_script().stdout
        self.assertIn("f6/aaa  exitcode=none  last log line: binary seq ticks = 1", out)
        self.assertIn("2e/bbb  exitcode=143", out)
        self.assertNotIn("cf/ccc", out)


if __name__ == "__main__":
    unittest.main()
