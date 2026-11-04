"""Whether projects/Hess_DH82_Neoantigen_2026/lens.canine.bwa_index_resources.config gives the dog
bwa-mem2 index 80 GB, 16 cores and 8 h on every attempt over the v0.1.4 label request, and sets
Nextflow's exit-read timeout to 30 min. Runs tests/nextflow_toys/bwa_index_resources/main.nf, whose
one task fails on its first attempt, under the release's own Nextflow with the local executor, with
and without the overlay given by -c, and reads each attempt's request from the trace.
Run: python3 -m unittest discover -s tests

Skipped when the release is not reachable. Set RAFT_RELEASE to test another release.
"""
import os
import pathlib
import re
import subprocess
import tempfile
import unittest

REPO = pathlib.Path(__file__).resolve().parents[1]
TOY = REPO / "tests" / "nextflow_toys" / "bwa_index_resources"
OVERLAY = (REPO / "projects" / "Hess_DH82_Neoantigen_2026"
           / "lens.canine.bwa_index_resources.config")
RELEASE = pathlib.Path(os.environ.get(
    "RAFT_RELEASE", "/proj/bgvincentlab/users/dbortone/agent_work/analysis_agent_def/shared_resources/workflows/versions/v0.1.4"))
VENV_BIN = RELEASE / "env" / "venv" / "bin"
SCRATCH = REPO / "scratch"


class OverlayText(unittest.TestCase):
    def test_no_em_dash(self):
        self.assertNotIn(chr(0x2014), OVERLAY.read_text())

    def test_path_holds_no_space(self):
        # RAFT splits --nf-params on spaces.
        self.assertNotIn(" ", str(OVERLAY).replace(str(REPO), ""))

    def test_selects_bwa_mem2_index_only(self):
        self.assertEqual(re.findall(r"withName: '([^']+)'", OVERLAY.read_text()),
                         ["bwa_mem2_index"])


@unittest.skipUnless((VENV_BIN / "nextflow").exists() and (VENV_BIN / "java").exists(),
                     f"no nextflow and java in {VENV_BIN}")
class BwaIndexResourcesOverlay(unittest.TestCase):
    def setUp(self):
        SCRATCH.mkdir(exist_ok=True)
        self.tmp = tempfile.TemporaryDirectory(dir=SCRATCH, prefix="test_bwa_index_resources.")
        self.env = {k: v for k, v in os.environ.items()
                    if k not in ("JAVA_HOME", "NXF_JAVA_HOME", "NXF_VER")}
        self.env.update(PATH=f"{VENV_BIN}:{self.env.get('PATH', '/usr/bin:/bin')}",
                        NXF_HOME=str(pathlib.Path(self.tmp.name) / "nxf_home"),
                        NXF_OFFLINE="true")

    def tearDown(self):
        self.tmp.cleanup()

    def run_toy(self, *args):
        """Run the toy; return (exit code, output, [(attempt, cpus, memory, time)])."""
        run_dir = pathlib.Path(tempfile.mkdtemp(dir=self.tmp.name))
        proc = subprocess.run(
            ["nextflow", "-q", "run", str(TOY / "main.nf"), "-with-trace", "trace.txt", *args],
            cwd=run_dir, env=self.env, capture_output=True, text=True, timeout=900)
        rows = []
        trace = run_dir / "trace.txt"
        if trace.exists():
            lines = trace.read_text().splitlines()
            head = lines[0].split("\t")
            for line in lines[1:]:
                row = dict(zip(head, line.split("\t")))
                rows.append((row["attempt"], row["cpus"], row["memory"], row["time"]))
        log = run_dir / ".nextflow.log"
        text = proc.stdout + proc.stderr + (log.read_text(errors="replace") if log.exists() else "")
        return proc.returncode, text, sorted(rows)

    def test_without_overlay_the_label_request_applies(self):
        code, text, rows = self.run_toy()
        self.assertEqual(code, 0, text[-3000:])
        self.assertEqual(rows, [("1", "16", "48 GB", "4h"), ("2", "32", "66 GB", "8h")])

    def test_with_overlay_every_attempt_takes_80_gb_16_cores_8_h(self):
        code, text, rows = self.run_toy("-c", str(OVERLAY))
        self.assertEqual(code, 0, text[-3000:])
        self.assertEqual(rows, [("1", "16", "80 GB", "8h"), ("2", "16", "80 GB", "8h")])
        self.assertNotRegex(text, r"Unrecognized config option '[^']*exitReadTimeout")

    def test_overlay_sets_exit_read_timeout_without_a_config_warning(self):
        proc = subprocess.run(
            ["nextflow", "-c", str(OVERLAY), "config", str(TOY)],
            cwd=self.tmp.name, env=self.env, capture_output=True, text=True, timeout=300)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertRegex(proc.stdout, r"exitReadTimeout = '30 min'")
        self.assertNotIn("exitReadTimeout", proc.stderr)


if __name__ == "__main__":
    unittest.main()
