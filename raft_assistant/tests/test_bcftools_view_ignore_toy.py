"""Whether lens.canine.bcftools_view_ignore.v0_1_4.config lets the lens_01 run on v0.1.4 pass
bcftools_view, which fails on every attempt for a run whose variants are supplied, and nothing else.
Runs tests/nextflow_toys/bcftools_view_ignore/main.nf, a toy with the assembly's bcftools_view
script line, its join of somatic with germline variants and RAFT's generic error strategy, under
the release's own Nextflow, with the overlay given by -c after main.nf as raft run gives
--nf-params.
Run: python3 -m unittest discover -s tests

Skipped when the release is not reachable. Set RAFT_RELEASE to test another release, and
LENS_ASSEMBLY for the checks against another assembled project.
"""
import os
import pathlib
import re
import subprocess
import tempfile
import unittest

REPO = pathlib.Path(__file__).resolve().parents[1]
TOY = REPO / "tests" / "nextflow_toys" / "bcftools_view_ignore"
OVERLAY = (REPO / "projects" / "Hess_DH82_Neoantigen_2026"
           / "lens.canine.bcftools_view_ignore.v0_1_4.config")
RELEASE = pathlib.Path(os.environ.get(
    "RAFT_RELEASE", "/proj/bgvincentlab/users/dbortone/agent_work/analysis_agent_def/shared_resources/workflows/versions/v0.1.4"))
ASSEMBLY = pathlib.Path(os.environ.get("LENS_ASSEMBLY", "/project/raft/lens_01/projects/lens_01"))
MODULES = ASSEMBLY / "workflow" / "modules"
VENV_BIN = RELEASE / "env" / "venv" / "bin"
SCRATCH = REPO / "scratch"
# The script line of bcftools_view in the assembly, as the toy copies it.
GREP_LINE = "tumor_run=`echo ${run} | sed 's/\\\\+/\\\\n/g' | grep ^ad-`"


class OverlayText(unittest.TestCase):
    def test_holds_the_one_selector_and_nothing_else(self):
        body = [row.strip() for row in OVERLAY.read_text().splitlines()
                if row.strip() and not row.lstrip().startswith("//")]
        self.assertEqual(body, ["process {",
                                "withName: 'bcftools_view' { errorStrategy = 'ignore' }", "}"])

    def test_no_em_dash_and_no_space_in_path(self):
        self.assertNotIn(chr(0x2014), OVERLAY.read_text())
        self.assertNotIn(chr(0x2014), (TOY / "main.nf").read_text())
        self.assertNotIn(" ", str(OVERLAY).replace(str(REPO), ""))


@unittest.skipUnless(MODULES.is_dir(), f"no assembled modules at {MODULES}")
class ToyMatchesTheAssembly(unittest.TestCase):
    def test_toy_has_the_assembly_script_line(self):
        self.assertIn(GREP_LINE, (MODULES / "bcftools" / "bcftools.nf").read_text())
        self.assertIn(GREP_LINE, (TOY / "main.nf").read_text())

    def test_bcftools_view_is_one_process_called_only_by_the_tumour_variant_merge(self):
        names, callers = [], set()
        for nf in MODULES.rglob("*.nf"):
            if "tests" in nf.relative_to(MODULES).parts:
                continue
            text = nf.read_text(errors="replace")
            names += re.findall(r"^process (\w+) \{", text, re.M)
            names += re.findall(r"^include \{ \w+ as (\w+) \}", text, re.M)
            if re.search(r"^\s+bcftools_view\(", text, re.M):
                callers.add(nf.relative_to(MODULES).as_posix())
        self.assertEqual(names.count("bcftools_view"), 1)
        self.assertEqual(callers, {"seq_variation/seq_variation.nf"})

    def test_the_tumour_variant_join_is_an_inner_join(self):
        text = (MODULES / "subjoin" / "subjoin.nf").read_text()
        join_run = text.split("workflow join_run {", 1)[1].split("\n}", 1)[0]
        self.assertIn(".combine(addition, by: [0, 2])", join_run)
        self.assertNotIn("remainder", join_run)

    def test_rna_indel_realignment_is_off(self):
        config = (REPO / "projects" / "Hess_DH82_Neoantigen_2026" / "lens.canine.config").read_text()
        self.assertIn('params.lens$alignment$alns_to_rna_procd_alns$indel_realign_tool = ""', config)


@unittest.skipUnless((VENV_BIN / "nextflow").exists() and (VENV_BIN / "java").exists(),
                     f"no nextflow and java in {VENV_BIN}")
class BcftoolsViewOverlay(unittest.TestCase):
    def setUp(self):
        SCRATCH.mkdir(exist_ok=True)
        self.tmp = tempfile.TemporaryDirectory(dir=SCRATCH, prefix="test_bcftools_view.")
        self.home = pathlib.Path(self.tmp.name) / "nxf_home"

    def tearDown(self):
        self.tmp.cleanup()

    def run_toy(self, *args, run_dir=None):
        """Run the toy; return (exit code, output, [(name, status)], run directory)."""
        run_dir = run_dir or pathlib.Path(tempfile.mkdtemp(dir=self.tmp.name))
        env = {k: v for k, v in os.environ.items()
               if k not in ("JAVA_HOME", "NXF_JAVA_HOME", "NXF_VER")}
        env.update(PATH=f"{VENV_BIN}:{env.get('PATH', '/usr/bin:/bin')}",
                   NXF_HOME=str(self.home), NXF_OFFLINE="true")
        trace = run_dir / "trace.txt"
        if trace.exists():
            trace.unlink()
        proc = subprocess.run(
            ["nextflow", "-q", "run", str(TOY / "main.nf"), "-with-trace", "trace.txt", *args],
            cwd=run_dir, env=env, capture_output=True, text=True, timeout=900)
        tasks = []
        if trace.exists():
            rows = trace.read_text().splitlines()
            head = rows[0].split("\t")
            name, status = head.index("name"), head.index("status")
            tasks = [(r.split("\t")[name], r.split("\t")[status]) for r in rows[1:]]
        log = run_dir / ".nextflow.log"
        log_text = log.read_text(errors="replace") if log.exists() else ""
        return proc.returncode, proc.stdout + proc.stderr + log_text, tasks, run_dir

    @staticmethod
    def count(tasks, process, status=None):
        return sum((t == process or t.startswith(process + " ") or (":" + process) in t)
                   and (status is None or s == status) for t, s in tasks)

    def test_without_overlay_bcftools_view_is_retried_and_ends_the_run(self):
        code, out, tasks, run_dir = self.run_toy()
        self.assertNotEqual(code, 0)
        self.assertIn("bcftools_view", out)
        # One clone's four attempts end the run; the other clone's may be fewer by then.
        self.assertGreaterEqual(self.count(tasks, "bcftools_view", "FAILED"), 4, tasks)
        # The task stops at the grep line: bcftools itself is never reached.
        errs = [p.read_text() for p in run_dir.glob("work/*/*/.command.err")]
        self.assertTrue(errs)
        self.assertFalse(any("bcftools" in e for e in errs), errs)

    def test_with_overlay_each_bcftools_view_fails_once_and_both_clones_are_predicted(self):
        code, out, tasks, _ = self.run_toy("-c", str(OVERLAY))
        self.assertEqual(code, 0, out)
        self.assertEqual(self.count(tasks, "bcftools_view", "FAILED"), 2, tasks)
        self.assertIn("PREDICTED ar-9-15 from 1 supplied record(s)", out)
        self.assertIn("PREDICTED ar-PN62 from 1 supplied record(s)", out)
        # Nothing reaches the merge, as nothing would with an empty germline side anyway.
        self.assertEqual(self.count(tasks, "normalize_vcf_formats"), 0, tasks)
        self.assertNotIn("TUMOR_VARS ar-", out)
        self.assertIn("SELF ar-9-15 vcf=no", out)
        self.assertIn("SELF ar-PN62 vcf=no", out)

    def test_resume_with_the_overlay_added_keeps_finished_tasks(self):
        code, _, tasks, run_dir = self.run_toy()
        self.assertNotEqual(code, 0)
        self.assertEqual(self.count(tasks, "supplied_som_vars_to_tumor_vcf", "COMPLETED"), 2)
        code, out, tasks, _ = self.run_toy("-resume", "-c", str(OVERLAY), run_dir=run_dir)
        self.assertEqual(code, 0, out)
        self.assertEqual(self.count(tasks, "supplied_som_vars_to_tumor_vcf", "CACHED"), 2, tasks)
        self.assertIn("PREDICTED ar-9-15", out)


if __name__ == "__main__":
    unittest.main()
