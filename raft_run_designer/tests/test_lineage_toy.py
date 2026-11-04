"""What Nextflow 26.04.6's lineage (`lineage { enabled = true }`) records, and what its checksum
covers. Runs tests/nextflow_toys/lineage/main.nf under the release's own Nextflow, in one launch
directory, the way raft run launches from logs/.
Run: python3 -m unittest discover -s tests

Skipped when the release is not reachable. Set RAFT_RELEASE to test another release.
"""
import json
import os
import pathlib
import subprocess
import tempfile
import unittest

REPO = pathlib.Path(__file__).resolve().parents[1]
TOY = REPO / "tests" / "nextflow_toys" / "lineage" / "main.nf"
RELEASE = pathlib.Path(os.environ.get(
    "RAFT_RELEASE", "/proj/bgvincentlab/users/dbortone/agent_work/analysis_agent_def/shared_resources/workflows/versions/v0.1.4"))
VENV_BIN = RELEASE / "env" / "venv" / "bin"
# Scratch lives outside the tests' folder, which is read-only where the shared code is
# installed (/agent_lib/tests); RRD_TEST_SCRATCH names another place.
SCRATCH = (pathlib.Path(os.environ.get("RRD_TEST_SCRATCH") or tempfile.gettempdir()) / "raft_run_designer_tests")


@unittest.skipUnless((VENV_BIN / "nextflow").exists() and (VENV_BIN / "java").exists(),
                     f"no nextflow and java in {VENV_BIN}")
class Lineage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        SCRATCH.mkdir(exist_ok=True)
        cls.tmp = tempfile.TemporaryDirectory(dir=SCRATCH, prefix="test_lineage.")
        cls.dir = d = pathlib.Path(cls.tmp.name)
        (d / "lineage.config").write_text("lineage {\n  enabled = true\n}\n")
        (d / "in1.txt").write_text("hello\n")
        (d / "sub").mkdir()
        (d / "sub" / "in1.txt").write_text("hello\n")  # the same content at another path
        cls.env = {k: v for k, v in os.environ.items()
                   if k not in ("JAVA_HOME", "NXF_JAVA_HOME", "NXF_VER")}
        cls.env.update(PATH=f"{VENV_BIN}:{cls.env.get('PATH', '/usr/bin:/bin')}",
                       NXF_HOME=str(d / "nxf_home"), NXF_OFFLINE="true")
        cls.run_toy("in1.txt")
        cls.run_toy("in1.txt", "-resume")  # the same task again, cached
        cls.run_toy("sub/in1.txt")

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    @classmethod
    def run_toy(cls, inp, *args):
        proc = subprocess.run(["nextflow", "-q", "run", str(TOY), "-c", "lineage.config",
                               "--inp", inp, "--out", "pub", *args],
                              cwd=cls.dir, env=cls.env, capture_output=True, text=True, timeout=600)
        assert proc.returncode == 0, proc.stdout + proc.stderr

    def records(self, kind):
        out = []
        for f in (self.dir / ".lineage").rglob(".data.json"):
            rec = json.loads(f.read_text())
            if rec["kind"] == kind:
                out.append(rec["spec"])
        return out

    def test_store_is_the_hidden_lineage_directory_of_the_launch_directory(self):
        self.assertTrue((self.dir / ".lineage").is_dir())
        self.assertEqual(len(self.records("WorkflowRun")), 3)

    def test_a_cached_task_gets_no_record_of_its_own(self):
        self.assertEqual(len(self.records("TaskRun")), 2)  # three runs, two tasks executed

    def test_the_file_record_names_the_work_file_not_the_published_link(self):
        paths = [r["path"] for r in self.records("FileOutput")]
        self.assertEqual(len(paths), 2)
        self.assertTrue(all("/work/" in p for p in paths), paths)
        self.assertTrue((self.dir / "pub" / "a.txt").is_symlink())

    def test_the_checksum_is_not_of_the_content(self):
        inputs = {i["path"].split("/lineage.")[-1]: i["checksum"] for t in self.records("TaskRun")
                  for p in t["input"] for i in p["value"]}
        sums = {c["value"] for c in inputs.values()}
        self.assertEqual(len(inputs), 2)
        self.assertEqual(len(sums), 2)  # two files, one content, two checksums
        self.assertEqual({(c["algorithm"], c["mode"]) for c in inputs.values()},
                         {("nextflow", "standard")})
        outs = {r["checksum"]["value"] for r in self.records("FileOutput")}
        self.assertEqual(len(outs), 2)  # both a.txt hold "hello"

    def test_the_lineage_command_reads_the_store_given_the_config(self):
        proc = subprocess.run(["nextflow", "-c", "lineage.config", "lineage", "list"],
                              cwd=self.dir, env=self.env, capture_output=True, text=True,
                              timeout=300)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(proc.stdout.count("lid://"), 3)


if __name__ == "__main__":
    unittest.main()
