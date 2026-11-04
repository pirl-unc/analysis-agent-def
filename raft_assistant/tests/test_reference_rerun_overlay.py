"""Whether lens.canine.reference_rerun.v0_1_4.config points the lens_01 rerun on v0.1.4 at the
unversioned snpEff database (lens bundle ensembl-116-107-2) and the four-dog self-filter proteome,
and whether -resume then reruns only what reads them.
Runs tests/nextflow_toys/reference_rerun/main.nf, a toy that sets the two parameters as the
assembly's main.nf does and reads them as lens.nf does, under the release's own Nextflow, with the
overlay given by -c as raft run gives --nf-params. The overlay's host paths are rewritten to the
toy's project directory for the toy run only.
Run: python3 -m unittest discover -s tests

Skipped where the release, the assembly or the store is not reachable.
"""
import os
import pathlib
import re
import subprocess
import tempfile
import unittest

REPO = pathlib.Path(__file__).resolve().parents[1]
TOY = REPO / "tests" / "nextflow_toys" / "reference_rerun"
PROJECT = REPO / "projects" / "Hess_DH82_Neoantigen_2026"
OVERLAY = PROJECT / "lens.canine.reference_rerun.v0_1_4.config"
RELEASE = pathlib.Path(os.environ.get(
    "RAFT_RELEASE", "/proj/bgvincentlab/users/dbortone/agent_work/analysis_agent_def/shared_resources/workflows/versions/v0.1.4"))
ASSEMBLY = pathlib.Path(os.environ.get("LENS_ASSEMBLY", "/project/raft/lens_01/projects/lens_01"))
VENV_BIN = RELEASE / "env" / "venv" / "bin"
SCRATCH = REPO / "scratch"
STORE = pathlib.Path("/references")
HOST_PROJECT = "/proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01/projects/lens_01"
SNPEFF_PARAM = "params.lens$annotation$vcfs_to_annotd_snv_indel_filtd_vcfs$annot_tool_ref"
PEP_PARAM = "params.lens$lenstools$lenstools_filter_mutant_peptides$pep_ref"
FOUR_DOG = ("Canis_lupus_familiaris.self_filter.ROS_Cfam_1.0-107.UU_Cfam_GSD_1.0-116."
            "Dog10K_Boxer_Tasha-116.Basenji_breed-1.1-116.pep.gencode_headers.fa")
FOUR_DOG_BUILD = STORE / "canis_lupus_familiaris/ROS_Cfam_1.0/proteome/ensembl-116-107-1"


def overlay_values():
    values = {}
    for row in OVERLAY.read_text().splitlines():
        if row.strip() and not row.lstrip().startswith("//"):
            m = re.fullmatch(r"(\S+) = '([^']*)'", row.strip())
            assert m, row
            values[m.group(1)] = m.group(2)
    return values


class OverlayText(unittest.TestCase):
    def test_sets_the_two_parameters_and_nothing_else(self):
        self.assertEqual(sorted(overlay_values()), sorted([SNPEFF_PARAM, PEP_PARAM]))

    def test_paths_are_the_links_load_reference_makes(self):
        values = overlay_values()
        self.assertEqual(values[SNPEFF_PARAM], f"{HOST_PROJECT}/references/ensembl-116-107-2/ROS_Cfam_1.0.107")
        self.assertEqual(values[PEP_PARAM], f"{HOST_PROJECT}/references/{FOUR_DOG}")

    def test_no_em_dash_and_no_space(self):
        self.assertNotIn(chr(0x2014), OVERLAY.read_text())
        self.assertNotIn(chr(0x2014), (TOY / "main.nf").read_text())
        for value in overlay_values().values():
            self.assertNotIn(" ", value)


@unittest.skipUnless((ASSEMBLY / "workflow" / "main.nf").is_file(), f"no assembly at {ASSEMBLY}")
class OverlayMatchesTheAssembly(unittest.TestCase):
    def test_main_nf_sets_both_parameters_once(self):
        text = (ASSEMBLY / "workflow" / "main.nf").read_text()
        self.assertEqual(text.count(SNPEFF_PARAM + " = "), 1)
        self.assertEqual(text.count(PEP_PARAM + " = "), 1)
        self.assertIn(SNPEFF_PARAM + ' = "${params.ref_dir}/ROS_Cfam_1.0.107"', text)
        self.assertIn('params.ref_dir = "${params.project_dir}/references"', text)

    def test_links_where_made_name_the_store_builds_the_overlay_reads(self):
        # Made by the rerun block's two load-reference lines (on the host, 2026-10-20 00:51 UTC).
        refs = ASSEMBLY / "references"
        host_store = "/proj/bgvincentlab/references/canis_lupus_familiaris/ROS_Cfam_1.0"
        snpeff = refs / "ensembl-116-107-2" / "ROS_Cfam_1.0.107"
        if snpeff.is_symlink():
            self.assertEqual(os.readlink(snpeff),
                             f"{host_store}/lens_bundle/ensembl-116-107-2/snpeff/ROS_Cfam_1.0.107")
        if (refs / FOUR_DOG).is_symlink():
            self.assertEqual(os.readlink(refs / FOUR_DOG), f"{host_store}/proteome/ensembl-116-107-1/{FOUR_DOG}")
        # silly_kirch's two links, which the rerun leaves as they are.
        self.assertIn("ensembl-116-107-1/snpeff/ROS_Cfam_1.0.107", os.readlink(refs / "ROS_Cfam_1.0.107"))


@unittest.skipUnless(FOUR_DOG_BUILD.is_dir(), "reference store not bound")
class FourDogBuild(unittest.TestCase):
    def test_the_file_is_in_its_build_once_in_the_store(self):
        self.assertTrue((FOUR_DOG_BUILD / FOUR_DOG).is_file())
        self.assertIn(FOUR_DOG, (FOUR_DOG_BUILD / "BUILD.yaml").read_text())
        found = [p for p in STORE.glob(f"**/{FOUR_DOG}")]
        self.assertEqual(found, [FOUR_DOG_BUILD / FOUR_DOG])


@unittest.skipUnless((VENV_BIN / "nextflow").exists() and (VENV_BIN / "java").exists(),
                     f"no nextflow and java in {VENV_BIN}")
class RerunToy(unittest.TestCase):
    def setUp(self):
        SCRATCH.mkdir(exist_ok=True)
        self.tmp = tempfile.TemporaryDirectory(dir=SCRATCH, prefix="test_reference_rerun.")
        root = pathlib.Path(self.tmp.name)
        self.home = root / "nxf_home"
        self.project = root / "lens_01"
        refs = self.project / "references"
        (refs / "ROS_Cfam_1.0.107").mkdir(parents=True)
        (refs / "ROS_Cfam_1.0.107" / "names.txt").write_text("ENSCAFT1.1\n")
        (refs / "ensembl-116-107-2" / "ROS_Cfam_1.0.107").mkdir(parents=True)
        (refs / "ensembl-116-107-2" / "ROS_Cfam_1.0.107" / "names.txt").write_text("ENSCAFT1\n")
        (refs / "three_dog.fa").write_text(">three dogs\n")
        (refs / FOUR_DOG).write_text(">four dogs\n")
        (self.project / "reads.txt").write_text("reads\n")
        (self.project / "vcf.txt").write_text("vcf\n")
        self.overlay = root / "overlay.config"
        self.overlay.write_text(OVERLAY.read_text().replace(HOST_PROJECT, str(self.project)))
        self.run_dir = root / "run"
        self.run_dir.mkdir()

    def tearDown(self):
        self.tmp.cleanup()

    def run_toy(self, *args):
        env = {k: v for k, v in os.environ.items() if k not in ("JAVA_HOME", "NXF_JAVA_HOME", "NXF_VER")}
        env.update(PATH=f"{VENV_BIN}:{env.get('PATH', '/usr/bin:/bin')}", NXF_HOME=str(self.home),
                   NXF_OFFLINE="true")
        trace = self.run_dir / "trace.txt"
        if trace.exists():
            trace.unlink()
        proc = subprocess.run(["nextflow", "-q", "run", str(TOY / "main.nf"), "-with-trace", "trace.txt",
                               "--project_dir", str(self.project), *args],
                              cwd=self.run_dir, env=env, capture_output=True, text=True, timeout=900)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        rows = trace.read_text().splitlines()
        head = rows[0].split("\t")
        return {r.split("\t")[head.index("name")]: r.split("\t")[head.index("status")] for r in rows[1:]}

    def test_without_the_overlay_the_run_reads_what_silly_kirch_read(self):
        self.run_toy()
        out = (self.project / "outputs" / "filtered.txt").read_text()
        self.assertIn("ENSCAFT1.1", out)
        self.assertIn("three dogs", out)

    def test_the_overlay_takes_precedence_over_main_nf(self):
        self.run_toy("-c", str(self.overlay))
        out = (self.project / "outputs" / "filtered.txt").read_text()
        self.assertIn("ENSCAFT1\n", out)
        self.assertNotIn("ENSCAFT1.1", out)
        self.assertIn("four dogs", out)
        self.assertNotIn("three dogs", out)

    def test_resume_with_the_overlay_reruns_only_what_reads_the_two_parameters(self):
        first = self.run_toy()
        self.assertEqual(set(first.values()), {"COMPLETED"})
        second = self.run_toy("-resume", "-c", str(self.overlay))
        self.assertEqual(second, {
            "star_map (1)": "CACHED", "salmon (1)": "CACHED",
            "snpeff_ann (1)": "COMPLETED", "filter_expressed_variants (1)": "COMPLETED",
            "filter_mutant_peptides (1)": "COMPLETED"})
        self.assertIn("four dogs", (self.project / "outputs" / "filtered.txt").read_text())
        # A third launch with the same overlay changes nothing.
        third = self.run_toy("-resume", "-c", str(self.overlay))
        self.assertEqual(set(third.values()), {"CACHED"})


if __name__ == "__main__":
    unittest.main()
