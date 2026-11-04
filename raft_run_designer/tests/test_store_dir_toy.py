"""When a second canine LENS run reuses the dog genome's STAR index, rather than building it again.
Runs tests/nextflow_toys/store_dir/main.nf, a toy whose star_index carries the cache, storeDir,
input and output declarations of modules/star/star.nf in the v0.1.4 assembly, under the release's
own Nextflow. Each run is in a directory of its own, with its own work directory and no -resume,
as a second raft run in a new assembly would be.
Run: python3 -m unittest discover -s tests

Skipped when the release is not reachable. Set RAFT_RELEASE to test another release, and
LENS_ASSEMBLY for the declaration check against another assembled project.
"""
import os
import pathlib
import re
import stat
import subprocess
import tempfile
import unittest

REPO = pathlib.Path(__file__).resolve().parents[1]
TOY = REPO / "tests" / "nextflow_toys" / "store_dir" / "main.nf"
RELEASE = pathlib.Path(os.environ.get(
    "RAFT_RELEASE", "/proj/bgvincentlab/users/dbortone/agent_work/analysis_agent_def/shared_resources/workflows/versions/v0.1.4"))
ASSEMBLY_STAR = pathlib.Path(os.environ.get(
    "LENS_ASSEMBLY", "/nonexistent/LENS_ASSEMBLY_unset")) / "workflow" / "modules" / "star" / "star.nf"
VENV_BIN = RELEASE / "env" / "venv" / "bin"
# Scratch lives outside the tests' folder, which is read-only where the shared code is
# installed (/agent_lib/tests); RRD_TEST_SCRATCH names another place.
SCRATCH = (pathlib.Path(os.environ.get("RRD_TEST_SCRATCH") or tempfile.gettempdir()) / "raft_run_designer_tests")
GENOME = "Canis_lupus_familiaris.ROS_Cfam_1.0.dna.toplevel.fa"


def process_block(text, name):
    start = text.index(f"process {name} {{")
    return text[start:text.index("\n}\n", start)]


def declarations(block):
    """The lines that decide caching and storage: cache, storeDir, and the input and output lines."""
    keep = re.compile(r"^\s*(cache |storeDir|path |val |tuple )")
    return [line.strip() for line in block.splitlines() if keep.match(line)]


class ToyMatchesTheAssembly(unittest.TestCase):
    @unittest.skipUnless(ASSEMBLY_STAR.is_file(), f"no assembled star.nf at {ASSEMBLY_STAR}")
    def test_star_index_declarations_equal_the_assembly(self):
        real = declarations(process_block(ASSEMBLY_STAR.read_text(), "star_index"))
        toy = declarations(process_block(TOY.read_text(), "star_index"))
        self.assertEqual(toy, real)
        self.assertIn('storeDir({ "${params.shared_dir}/${fa}/star_index" })', real)

    def test_no_em_dash(self):
        self.assertNotIn(chr(0x2014), TOY.read_text())


@unittest.skipUnless((VENV_BIN / "nextflow").exists() and (VENV_BIN / "java").exists(),
                     f"no nextflow and java in {VENV_BIN}")
class StoreDirReuse(unittest.TestCase):
    def setUp(self):
        SCRATCH.mkdir(exist_ok=True)
        self.tmp = tempfile.TemporaryDirectory(dir=SCRATCH, prefix="test_store_dir.")
        self.root = pathlib.Path(self.tmp.name)
        self.genome = self.root / "refs" / GENOME
        self.genome.parent.mkdir()
        self.genome.write_text(">1\nACGT\n")
        self.reads = self.root / "reads.fq"
        self.reads.write_text("@r\nA\n+\nI\n")

    def tearDown(self):
        for path in self.root.rglob("*"):
            if not path.is_symlink():
                path.chmod(path.stat().st_mode | stat.S_IWUSR)
        self.tmp.cleanup()

    def run_toy(self, shared, *args):
        """Run the toy in a new directory; return (tasks that ran, what star_map read)."""
        run_dir = pathlib.Path(tempfile.mkdtemp(dir=self.root, prefix="run."))
        env = {k: v for k, v in os.environ.items()
               if k not in ("JAVA_HOME", "NXF_JAVA_HOME", "NXF_VER")}
        env.update(PATH=f"{VENV_BIN}:{env.get('PATH', '/usr/bin:/bin')}",
                   NXF_HOME=str(self.root / "nxf_home"), NXF_OFFLINE="true")
        proc = subprocess.run(
            ["nextflow", "-q", "run", str(TOY), "-with-trace", "trace.txt",
             "--shared_dir", str(shared), "--genome", str(self.genome), "--reads", str(self.reads),
             *args],
            cwd=run_dir, env=env, capture_output=True, text=True, timeout=900)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        rows = (run_dir / "trace.txt").read_text().splitlines()
        col = rows[0].split("\t").index("name")
        tasks = [row.split("\t")[col].split(" ")[0] for row in rows[1:]]
        aligned = next(run_dir.glob("work/*/*/aligned.txt")).read_text()
        return tasks, aligned

    def test_second_run_elsewhere_reuses_without_resume_whatever_else_changed(self):
        shared = self.root / "shared"
        tasks, first = self.run_toy(shared)
        self.assertEqual(tasks, ["star_index", "star_map"])
        overlay = self.root / "overlay.config"
        overlay.write_text("process { withName: 'star_index_virus' { errorStrategy = 'ignore' } }\n")
        tasks, second = self.run_toy(shared, "--star_index_parameters", "--sjdbOverhang 99",
                                     "-c", str(overlay))
        self.assertEqual(tasks, ["star_map"])
        self.assertEqual(second, first)
        self.assertIn("parameters: \n", second)  # the new index parameters were never applied

    def test_a_changed_genome_under_the_same_name_reads_the_stale_index(self):
        shared = self.root / "shared"
        self.run_toy(shared)
        self.genome.write_text(">1\nTTTT\n")
        tasks, aligned = self.run_toy(shared)
        self.assertEqual(tasks, ["star_map"])
        self.assertIn("ACGT", aligned)
        self.assertNotIn("TTTT", aligned)

    def test_another_shared_dir_builds_again(self):
        self.run_toy(self.root / "shared_a")
        tasks, _ = self.run_toy(self.root / "shared_b")
        self.assertEqual(tasks, ["star_index", "star_map"])

    def test_a_link_to_a_read_only_store_build_is_read_and_not_written(self):
        build = self.root / "store" / "index" / "star-2.7.10a"
        (build / "index_files").mkdir(parents=True)
        (build / "index_files" / "SA").write_text(">1\nFROM_THE_STORE\n")
        (build / "index_files" / "genomeParameters.txt").write_text("x\n")
        (build / GENOME).symlink_to(self.genome)
        before = sorted(str(p.relative_to(build)) for p in build.rglob("*"))
        for path in [build, build / "index_files", *(build / "index_files").iterdir()]:
            path.chmod(path.stat().st_mode & ~(stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH))
        shared = self.root / "shared"
        (shared / GENOME).mkdir(parents=True)
        (shared / GENOME / "star_index").symlink_to(os.path.relpath(build, shared / GENOME))
        tasks, aligned = self.run_toy(shared)
        self.assertEqual(tasks, ["star_map"])
        self.assertIn("FROM_THE_STORE", aligned)
        self.assertEqual(sorted(str(p.relative_to(build)) for p in build.rglob("*")), before)

    def test_without_the_stored_genome_entry_it_builds_again(self):
        shared = self.root / "shared"
        (shared / GENOME / "star_index" / "index_files").mkdir(parents=True)
        (shared / GENOME / "star_index" / "index_files" / "SA").write_text("partial\n")
        tasks, aligned = self.run_toy(shared)
        self.assertEqual(tasks, ["star_index", "star_map"])
        self.assertIn("ACGT", aligned)

    def test_an_incomplete_index_beside_the_genome_entry_is_taken_as_it_is(self):
        shared = self.root / "shared"
        (shared / GENOME / "star_index" / "index_files").mkdir(parents=True)
        (shared / GENOME / "star_index" / "index_files" / "SA").write_text("one file of many\n")
        (shared / GENOME / "star_index" / GENOME).symlink_to(self.genome)
        tasks, aligned = self.run_toy(shared)
        self.assertEqual(tasks, ["star_map"])
        self.assertEqual(aligned, "one file of many\n")


if __name__ == "__main__":
    unittest.main()
