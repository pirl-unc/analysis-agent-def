"""Tests for tools/check_assembled_project.py.

Each test builds a small stand-in for an assembled RAFT project in a temporary directory:
a `main.nf`, a canine parameter file, a lab store with one build, `references/` links and
module clones whose `.git` holds only `config` and `HEAD`, which is all the check reads.
Nothing here runs RAFT, git or Nextflow.
"""

import os
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import check_assembled_project as cap  # noqa: E402

MAIN_NF = """#!/usr/bin/env nextflow
/*Parameters*/
params.ref_dir = "${params.project_dir}/references"
params.lens$x$aln_ref = "${params.ref_dir}/dog.fa"
params.lens$x$tool = 'star'
params.lens$x$bed = "${params.ref_dir}/NO_CANINE_BUILD/hg38_exome.bed"
params.lens$x$second_pass$species = 'human'
"""
CONFIG = """# canine
params.lens$x$aln_ref = "${params.ref_dir}/dog.fa"
params.lens$x$bed = "${params.ref_dir}/NO_CANINE_BUILD/hg38_exome.bed"
"""


class Project:
    """A temporary assembled project, store and release modules root."""

    def __init__(self, tmp):
        self.tmp = Path(tmp)
        self.store = self.tmp / "store"
        self.modules_root = str(self.tmp / "release" / "modules")
        self.project = self.tmp / "raft" / "projects" / "hess"
        build = self.store / "canis_lupus_familiaris" / "ROS_Cfam_1.0" / "genome" / "x-1"
        build.mkdir(parents=True)
        (build / "dog.fa").write_text(">1\nACGT\n")
        (self.project / "workflow" / "modules").mkdir(parents=True)
        (self.project / "references").mkdir()
        os.symlink(build / "dog.fa", self.project / "references" / "dog.fa")
        self.write_main(MAIN_NF)
        self.config = self.tmp / "lens.canine.config"
        self.config.write_text(CONFIG)
        self.allowed = self.tmp / "allowed.tsv"
        self.allowed.write_text(
            "name\tvalue\tdecided_by\treason\n"
            "params.lens$x$second_pass$species\t'human'\tthe user, test\tinert\n")
        self.add_module("lens", f"{self.modules_root}/workflows/lens")
        (self.tmp / "release" / "README.md").write_text("# Workflows release\n")

    def write_main(self, text):
        (self.project / "workflow" / "main.nf").write_text(text)

    def add_module(self, name, origin, packed=False, released="a" * 40):
        """Adds a module clone at commit a...a and, when its origin is a path, the release
        repository it came from, checked out detached at `released`."""
        if origin.startswith("/"):
            release_git = Path(origin) / ".git"
            release_git.mkdir(parents=True, exist_ok=True)
            (release_git / "HEAD").write_text(released + "\n")
        git = self.project / "workflow" / "modules" / name / ".git"
        git.mkdir(parents=True)
        (git / "config").write_text(f'[core]\n\tbare = false\n[remote "origin"]\n\turl = {origin}\n')
        (git / "HEAD").write_text("ref: refs/heads/lens-v1.9.2\n")
        sha = "a" * 40
        if packed:
            (git / "packed-refs").write_text(f"# pack-refs\n{sha} refs/heads/lens-v1.9.2\n")
        else:
            (git / "refs" / "heads").mkdir(parents=True)
            (git / "refs" / "heads" / "lens-v1.9.2").write_text(sha + "\n")

    def run(self, allowed=True, expect=1, raft_references=None):
        return cap.check(str(self.project), str(self.config), str(self.store), self.modules_root,
                         str(self.allowed) if allowed else None, expect, raft_references)


class TestCheck(unittest.TestCase):
    def setUp(self):
        self._tmp = TemporaryDirectory()
        self.p = Project(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def codes(self, failures):
        return sorted(f.split(" ")[0] for f in failures)

    def test_clean_assembly_passes(self):
        failures, rows = self.p.run()
        self.assertEqual(failures, [])
        self.assertEqual(rows, [("lens", f"{self.p.modules_root}/workflows/lens", "a" * 40)])

    def test_main_reports_and_exits_nonzero(self):
        self.p.write_main(MAIN_NF.replace("'star'", "'seq2hla'"))
        argv = ["--project-dir", str(self.p.project), "--config", str(self.p.config),
                "--store-root", str(self.p.store), "--modules-root", self.p.modules_root,
                "--allowed", str(self.p.allowed), "--expect-modules", "1"]
        self.assertEqual(cap.main(argv), 1)

    def test_line_raft_skips_is_refused(self):
        self.p.config.write_text(CONFIG + 'params.lens$x$tool ="star"\n')
        self.assertEqual(self.codes(self.p.run()[0]), ["1"])

    def test_dropped_name_is_refused_including_a_second_space(self):
        self.p.config.write_text(CONFIG + "params.lens$x$tool  = 'star'\nparams.lens$gone = ''\n")
        failures = self.p.run()[0]
        self.assertEqual(self.codes(failures), ["2", "2"])
        self.assertIn("'params.lens$x$tool '", failures[0])

    def test_value_not_applied_is_refused(self):
        self.p.config.write_text(CONFIG + "params.lens$x$tool = 'bwa'\n")
        self.assertEqual(self.codes(self.p.run()[0]), ["3"])

    def test_human_value_needs_an_allowed_row(self):
        self.assertEqual(self.codes(self.p.run(allowed=False)[0]), ["4"])
        self.p.write_main(MAIN_NF.replace("'star'", "'optitype_dna'"))
        failures = self.p.run()[0]
        self.assertEqual(self.codes(failures), ["4"])
        self.assertIn("optitype_dna", failures[0])

    def test_canine_gencode_headers_proteome_is_not_a_human_finding(self):
        dog = "Canis_lupus_familiaris.ROS_Cfam_1.0.107.pep.all.gencode_headers.fa"
        self.assertIsNone(cap.HUMAN_RE.search(f'"${{params.ref_dir}}/{dog}"'))
        for human in ("gencode.v37.pc_translations.fa", "GENCODEv37", "Gencode_v37"):
            self.assertIsNotNone(cap.HUMAN_RE.search(human), human)

    def test_no_canine_build_value_is_not_a_human_finding(self):
        self.assertFalse(any("hg38_exome" in f for f in self.p.run()[0]))

    def test_allowed_row_without_decision_is_refused(self):
        self.p.allowed.write_text("name\tvalue\tdecided_by\treason\nparams.a\t'human'\t\tinert\n")
        with self.assertRaises(SystemExit):
            self.p.run()

    def test_reference_not_loaded_is_refused_once_per_file(self):
        self.p.write_main(MAIN_NF + 'params.lens$y$gtf = "${params.ref_dir}/dog.gtf"\n'
                          'params.lens$z$gtf = "${params.ref_dir}/dog.gtf"\n'
                          "params.lens$m = \"['mhcflurry': \\\"${params.ref_dir}/mhcflurry-1\\\"]\"\n")
        failures = self.p.run()[0]
        self.assertEqual(self.codes(failures), ["5", "5"])
        self.assertIn("dog.gtf (named by 2 parameter(s)", failures[0])
        self.assertIn("mhcflurry-1 ", failures[1])

    def test_reference_outside_store_or_human_or_not_a_link_is_refused(self):
        refs = self.p.project / "references"
        other = self.p.tmp / "elsewhere.fa"
        other.write_text("x")
        os.symlink(other, refs / "elsewhere.fa")
        human = self.p.store / "homo_sapiens" / "GRCh38" / "genome" / "x-1"
        human.mkdir(parents=True)
        (human / "h.fa").write_text("x")
        os.symlink(human / "h.fa", refs / "h.fa")
        (refs / "copied.fa").write_text("x")
        failures = self.p.run()[0]
        self.assertEqual(self.codes(failures), ["6", "6", "6"])
        self.assertTrue(any("not a link" in f and "copied.fa" in f for f in failures))
        self.assertTrue(any("a human build" in f for f in failures))
        self.assertTrue(any("outside the store" in f for f in failures))

    def test_raft_references_root_is_accepted_as_a_link_target(self):
        raft_refs = self.p.tmp / "raft" / "references"
        raft_refs.mkdir(parents=True)
        (raft_refs / "dummy_file").write_text("")
        os.symlink(raft_refs / "dummy_file", self.p.project / "references" / "dummy_file")
        self.assertEqual(self.codes(self.p.run()[0]), ["6"])
        self.assertEqual(self.p.run(raft_references=str(raft_refs))[0], [])

    def test_link_in_a_load_reference_sub_dir_is_checked_and_accepted(self):
        # v0.1.5: `raft load-reference --sub-dir ensembl-116-107-2` makes a plain directory
        # holding the link to lens bundle 2's snpEff database (2026-10-20).
        db = self.p.store / "canis_lupus_familiaris" / "ROS_Cfam_1.0" / "lens_bundle" / "b-2" / "snpeff" / "db"
        db.mkdir(parents=True)
        sub = self.p.project / "references" / "b-2"
        sub.mkdir()
        os.symlink(db, sub / "db")
        line = 'params.lens$x$annot_tool_ref = "${params.ref_dir}/b-2/db"\n'
        self.p.write_main(MAIN_NF + line)
        self.p.config.write_text(CONFIG + line)
        self.assertEqual(self.p.run()[0], [])

    def test_sub_dir_missing_the_named_link_or_holding_a_copy_is_refused(self):
        sub = self.p.project / "references" / "b-2"
        sub.mkdir()
        (sub / "copied").write_text("x")
        line = 'params.lens$x$annot_tool_ref = "${params.ref_dir}/b-2/db"\n'
        self.p.write_main(MAIN_NF + line)
        self.p.config.write_text(CONFIG + line)
        failures = self.p.run()[0]
        self.assertEqual(self.codes(failures), ["5", "6"])
        self.assertIn("not in references/: b-2/db", failures[0])
        self.assertIn("not a link into the store: references/b-2/copied", failures[1])

    def test_module_from_gitlab_and_wrong_count_are_refused(self):
        self.p.add_module("mhcflurry", "https://gitlab.com/reproducible-analyses-framework-and-tools/modules/tools/mhcflurry")
        failures = self.p.run(expect=1)[0]
        self.assertEqual(self.codes(failures), ["7", "7"])
        self.assertTrue(any("2 modules" in f for f in failures))
        self.assertTrue(any("not from the release: mhcflurry" in f for f in failures))

    def test_module_at_a_commit_other_than_the_release_checkout_is_refused(self):
        """RAFT clones at `lens-v1.9.2`; a release repository from the development clone that
        carried the tag alone gave the fork-point commit, not the release's (2026-10-17)."""
        self.p.add_module("mhcflurry", f"{self.p.modules_root}/tools/mhcflurry", released="f" * 40)
        failures = self.p.run(expect=2)[0]
        self.assertEqual(self.codes(failures), ["8"])
        self.assertIn(f"not the release's commit: mhcflurry at {'a' * 40}", failures[0])
        self.assertIn(f"at {'f' * 40}", failures[0])

    def test_release_repository_without_a_commit_is_refused(self):
        self.p.add_module("immuno", f"{self.p.modules_root}/subworkflows/immuno")
        (Path(self.p.modules_root) / "subworkflows" / "immuno" / ".git" / "HEAD").write_text("")
        failures = self.p.run(expect=2)[0]
        self.assertEqual(self.codes(failures), ["8"])
        self.assertIn("no readable commit: immuno", failures[0])

    def test_release_whose_cut_did_not_finish_is_refused(self):
        # v0.1.2 as frozen on 2026-10-17: the marker left in place and no record written.
        release = self.p.tmp / "release"
        (release / "INCOMPLETE").write_text("Release v0.1.2 is being built\n")
        (release / "README.md").unlink()
        failures = self.p.run()[0]
        self.assertEqual(self.codes(failures), ["9", "9"])
        self.assertIn("holds INCOMPLETE", failures[0])
        self.assertIn("has no README.md", failures[1])

    def test_commit_is_read_from_packed_refs(self):
        self.p.add_module("immuno", f"{self.p.modules_root}/subworkflows/immuno", packed=True)
        failures, rows = self.p.run(expect=2)
        self.assertEqual(failures, [])
        self.assertIn(("immuno", f"{self.p.modules_root}/subworkflows/immuno", "a" * 40), rows)

    def test_parser_matches_raft_1_5_2_rules(self):
        params, skipped = cap.raft_param_lines(
            "params.a = 1\nparams.b ? params.b : params.c = 2\nparams.d =3\n"
            "params.project_identifier = 'x'\nparams.e = '''one\ntwo'''\n# params.f = 4\n")
        self.assertEqual(params, {"params.a": "1", "params.e": "'''one\ntwo'''"})
        self.assertEqual(len(skipped), 3)


class TestRealConfig(unittest.TestCase):
    def test_canine_config_has_no_line_raft_skips(self):
        # A project's canine configuration, which no shared folder holds: RRD_CANINE_CONFIG names
        # it, by default the run designer's run setup in the project it serves.
        config = Path(os.environ.get("RRD_CANINE_CONFIG",
                                     "/project/raft_run_designer/output/run_setup/lens.canine.config"))
        if not config.exists():
            self.skipTest(f"no canine configuration at {config}")
        _, skipped = cap.raft_param_lines(config.read_text())
        self.assertEqual(skipped, [])


if __name__ == "__main__":
    unittest.main()
