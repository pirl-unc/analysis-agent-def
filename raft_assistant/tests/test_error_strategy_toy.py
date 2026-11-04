"""Whether the canine overlay, projects/Hess_DH82_Neoantigen_2026/lens.canine.ignore_errors.config,
lets a canine LENS run pass its viral and fusion arms and nothing else. Runs
tests/nextflow_toys/error_strategy/main.nf, a toy with the process names, aliases and input shapes
of v0.1.4 and the generic error strategy RAFT writes into an assembled project, under the release's
own Nextflow, with the overlay given by -c after main.nf as raft run gives --nf-params.
Run: python3 -m unittest discover -s tests

Skipped when the release is not reachable. Set RAFT_RELEASE to test another release, and
LENS_ASSEMBLY for the name checks against another assembled project.
"""
import os
import pathlib
import re
import subprocess
import tempfile
import unittest

REPO = pathlib.Path(__file__).resolve().parents[1]
TOY = REPO / "tests" / "nextflow_toys" / "error_strategy"
OVERLAY = REPO / "projects" / "Hess_DH82_Neoantigen_2026" / "lens.canine.ignore_errors.config"
# The v0.1.4 run's second overlay: the documented blastp line in a file of its own.
BLASTP_OVERLAY = (REPO / "projects" / "Hess_DH82_Neoantigen_2026"
                  / "lens.canine.blastp_ignore.v0_1_4.config")
RELEASE = pathlib.Path(os.environ.get(
    "RAFT_RELEASE", "/proj/bgvincentlab/users/dbortone/agent_work/analysis_agent_def/shared_resources/workflows/versions/v0.1.4"))
ASSEMBLY_MODULES = pathlib.Path(os.environ.get(
    "LENS_ASSEMBLY", "/project/raft/lens_01/projects/lens_01")) / "workflow" / "modules"
VENV_BIN = RELEASE / "env" / "venv" / "bin"
SCRATCH = REPO / "scratch"
# The one line the overlay's comment gives for agretopicity's blastp, uncommented.
BLASTP_LINE = re.compile(r"^//\s+(withName: 'blastp' \{ errorStrategy = 'ignore' \})$", re.M)


def selectors(text):
    return re.findall(r"withName: '([^']+)' \{ errorStrategy = 'ignore' \}", text)


def with_blastp_line(text):
    """The overlay with its documented blastp line added above the closing brace."""
    line = BLASTP_LINE.search(text).group(1)
    head, brace = text.rstrip().rsplit("}", 1)
    return f"{head}  {line}\n}}{brace}\n"


class OverlayText(unittest.TestCase):
    def test_names_the_two_tabled_arms_only(self):
        self.assertEqual(selectors(OVERLAY.read_text().split("process {", 1)[1]),
                         ["star_index_virus", "starfusion_mm"])

    def test_blastp_is_one_added_line(self):
        text = OVERLAY.read_text()
        self.assertIsNotNone(BLASTP_LINE.search(text))
        added = with_blastp_line(text)
        self.assertEqual(len(added.splitlines()), len(text.splitlines()) + 1)
        self.assertEqual(selectors(added.split("process {", 1)[1]),
                         ["star_index_virus", "starfusion_mm", "blastp"])

    def test_no_em_dash(self):
        self.assertNotIn(chr(0x2014), OVERLAY.read_text())
        self.assertNotIn(chr(0x2014), BLASTP_OVERLAY.read_text())

    def test_blastp_overlay_holds_the_documented_line_and_nothing_else(self):
        line = BLASTP_LINE.search(OVERLAY.read_text()).group(1)
        body = [row.strip() for row in BLASTP_OVERLAY.read_text().splitlines()
                if row.strip() and not row.lstrip().startswith("//")]
        self.assertEqual(body, ["process {", line, "}"])

    def test_overlay_paths_hold_no_space(self):
        # RAFT splits --nf-params on spaces.
        for path in (OVERLAY, BLASTP_OVERLAY):
            self.assertNotIn(" ", str(path).replace(str(REPO), ""))


@unittest.skipUnless(ASSEMBLY_MODULES.is_dir(), f"no assembled modules at {ASSEMBLY_MODULES}")
class OverlayNamesInTheAssembly(unittest.TestCase):
    """Each selector names exactly one process of the assembled run, by its name or its alias."""

    def names(self):
        found = []
        for nf in ASSEMBLY_MODULES.rglob("*.nf"):
            if "tests" in nf.relative_to(ASSEMBLY_MODULES).parts:
                continue
            text = nf.read_text(errors="replace")
            found += re.findall(r"^process (\w+) \{", text, re.M)
            found += re.findall(r"^include \{ \w+ as (\w+) \}", text, re.M)
        return found

    def test_each_selector_names_one_process(self):
        names = self.names()
        for name in selectors(with_blastp_line(OVERLAY.read_text())):
            self.assertEqual(names.count(name), 1, name)

    def test_the_virus_index_is_an_alias_of_the_genome_index(self):
        viral = (ASSEMBLY_MODULES / "viral" / "viral.nf").read_text()
        self.assertIn("include { star_index as star_index_virus } from '../star/star.nf'", viral)


@unittest.skipUnless((VENV_BIN / "nextflow").exists() and (VENV_BIN / "java").exists(),
                     f"no nextflow and java in {VENV_BIN}")
class ErrorStrategyOverlay(unittest.TestCase):
    def setUp(self):
        SCRATCH.mkdir(exist_ok=True)
        self.tmp = tempfile.TemporaryDirectory(dir=SCRATCH, prefix="test_error_strategy.")
        self.home = pathlib.Path(self.tmp.name) / "nxf_home"

    def tearDown(self):
        self.tmp.cleanup()

    def overlay_with_blastp(self):
        path = pathlib.Path(self.tmp.name) / "with_blastp.config"
        path.write_text(with_blastp_line(OVERLAY.read_text()))
        return str(path)

    def run_toy(self, *args):
        """Run the toy in a directory of its own; return (exit code, output, task names)."""
        run_dir = pathlib.Path(tempfile.mkdtemp(dir=self.tmp.name))
        for name in ("fq1", "fq2"):
            (run_dir / name).write_text("@r\nA\n+\nI\n")
        env = {k: v for k, v in os.environ.items()
               if k not in ("JAVA_HOME", "NXF_JAVA_HOME", "NXF_VER")}
        env.update(PATH=f"{VENV_BIN}:{env.get('PATH', '/usr/bin:/bin')}",
                   NXF_HOME=str(self.home), NXF_OFFLINE="true")
        proc = subprocess.run(
            ["nextflow", "-q", "run", str(TOY / "main.nf"), "-with-trace", "trace.txt", *args],
            cwd=run_dir, env=env, capture_output=True, text=True, timeout=900)
        trace = run_dir / "trace.txt"
        tasks = []
        if trace.exists():
            rows = trace.read_text().splitlines()
            col = rows[0].split("\t").index("name")
            tasks = [row.split("\t")[col] for row in rows[1:]]
        log = run_dir / ".nextflow.log"
        log_text = log.read_text(errors="replace") if log.exists() else ""
        return proc.returncode, proc.stdout + proc.stderr + log_text, tasks

    @staticmethod
    def count(tasks, process):
        return sum(t == process or t.startswith(process + " ") or (":" + process) in t
                   for t in tasks)

    def test_without_overlay_raft_retries_the_virus_index_then_ends_the_run(self):
        code, out, tasks = self.run_toy("--fusion_tool", "starfusion")
        self.assertNotEqual(code, 0)
        self.assertIn("terminated with an error exit status", out)
        # RAFT's generic strategy applies: a failing task is tried up to four times.
        self.assertGreater(max(self.count(tasks, "star_index_virus"),
                               self.count(tasks, "starfusion_mm")), 1, tasks)

    def test_overlay_alone_passes_both_arms_and_stops_at_blastp(self):
        code, out, tasks = self.run_toy("--fusion_tool", "starfusion", "-c", str(OVERLAY))
        self.assertNotEqual(code, 0)
        self.assertIn("blastp", out)
        # The ignored tasks ran once each: the selector outranks RAFT's retry.
        self.assertEqual(self.count(tasks, "star_index_virus"), 1, tasks)
        self.assertLessEqual(self.count(tasks, "starfusion_mm"), 2, tasks)

    def test_overlay_with_blastp_line_reaches_prediction_for_both_clones(self):
        code, out, tasks = self.run_toy("--fusion_tool", "starfusion",
                                        "-c", self.overlay_with_blastp())
        self.assertEqual(code, 0, out)
        self.assertIn("PREDICTED ar-1", out)
        self.assertIn("PREDICTED ar-2", out)
        # A match/no-match join, as the viral peptide join does, passes both groups on.
        self.assertIn("JOINED PN62 ar-1", out)
        self.assertIn("JOINED 9-15 ar-2", out)
        # Each failed task is recorded once; what reads its outputs starts no task.
        self.assertEqual(self.count(tasks, "star_index_virus"), 1, tasks)
        self.assertEqual(self.count(tasks, "starfusion_mm"), 2, tasks)
        self.assertEqual(self.count(tasks, "blastp"), 2, tasks)
        for downstream in ("star_map_virus", "fusions_to_extracted_reads", "report"):
            self.assertEqual(self.count(tasks, downstream), 0, (downstream, tasks))

    def test_two_overlays_as_the_v0_1_4_launch_gives_them_reach_prediction_for_both_clones(self):
        code, out, tasks = self.run_toy("--fusion_tool", "starfusion",
                                        "-c", str(OVERLAY), "-c", str(BLASTP_OVERLAY))
        self.assertEqual(code, 0, out)
        self.assertIn("PREDICTED ar-1", out)
        self.assertIn("PREDICTED ar-2", out)
        self.assertEqual(self.count(tasks, "star_index_virus"), 1, tasks)
        self.assertEqual(self.count(tasks, "starfusion_mm"), 2, tasks)
        self.assertEqual(self.count(tasks, "blastp"), 2, tasks)
        self.assertEqual(self.count(tasks, "report"), 0, tasks)

    def test_blastp_overlay_alone_does_not_pass_the_tabled_arms(self):
        # Without the first overlay RAFT's retry still applies to the viral and fusion arms, and
        # the run ends on them.
        code, out, tasks = self.run_toy("--fusion_tool", "starfusion", "-c", str(BLASTP_OVERLAY))
        self.assertNotEqual(code, 0)
        self.assertGreater(max(self.count(tasks, "star_index_virus"),
                               self.count(tasks, "starfusion_mm")), 1, tasks)

    def test_overlay_does_not_pass_a_failing_genome_index(self):
        # star_index_virus is an alias of star_index; the dog genome's own index must still end
        # the run when it fails.
        code, out, tasks = self.run_toy("--fusion_tool", "starfusion", "--genome_ok", "false",
                                        "-c", self.overlay_with_blastp())
        self.assertNotEqual(code, 0)
        self.assertGreater(self.count(tasks, "star_index"), 1, tasks)
        self.assertEqual(self.count(tasks, "mhcflurry_predict"), 0, tasks)

    def test_overlay_cannot_pass_a_fusion_tool_other_than_starfusion(self):
        # fusion_tool = '' (or any value whose branch leaves an output as '') emits the string ''
        # where a tuple channel is expected: the error is raised before any task exists, so no
        # error strategy reaches it. The toy takes that branch for any value without "starfusion";
        # "none" avoids how Nextflow reads `--x ''`. Under RAFT's dynamic errorStrategy the console
        # says only "Execution aborted due to an unexpected error"; .nextflow.log names the cause.
        code, out, tasks = self.run_toy("--fusion_tool", "none", "-c", self.overlay_with_blastp())
        self.assertNotEqual(code, 0)
        self.assertIn("Execution aborted due to an unexpected error", out)
        self.assertEqual(self.count(tasks, "fusions_to_extracted_reads"), 0, tasks)
        self.assertIn("Input tuple does not match tuple declaration in process "
                      "`fusions_to_extracted_reads`", out)


if __name__ == "__main__":
    unittest.main()
