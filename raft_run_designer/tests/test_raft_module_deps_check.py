"""Tests for tools/raft_module_deps_check.py. Run: python3 -m unittest discover -s tests"""
import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "tools"))
import raft_module_deps_check as chk  # noqa: E402


class RaftDependencyParse(unittest.TestCase):
    def test_sibling_module_is_its_name(self):
        line = "include { samtools_index } from '../samtools/samtools.nf'\n"
        self.assertEqual(chk.raft_dependency(line), "samtools")

    def test_subdirectory_of_own_module_reads_as_a_module(self):
        # The line in lens f3bada5 that stopped the 2026-10-17 assembly.
        line = "include { supplied_som_vars_to_vcfs } from './canine/supplied_som_vars.nf'\n"
        self.assertEqual(chk.raft_dependency(line), "canine")

    def test_subdirectory_through_own_name_reads_as_own_module(self):
        line = "include { supplied_som_vars_to_vcfs } from '../lens/canine/supplied_som_vars.nf'\n"
        self.assertEqual(chk.raft_dependency(line), "lens")

    def test_file_beside_the_module_is_skipped(self):
        self.assertIsNone(chk.raft_dependency("include { x } from './helpers.nf'\n"))

    def test_comment_and_indented_include_are_not_read(self):
        self.assertIsNone(chk.raft_dependency("// include { x } from '../a/a.nf'\n"))
        self.assertIsNone(chk.raft_dependency("  include { x } from '../a/a.nf'\n"))


class Walk(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def module(self, subgroup, name, *includes):
        d = self.root / subgroup / name
        d.mkdir(parents=True)
        (d / f"{name}.nf").write_text("".join(f"include {{ s }} from '{i}'\n" for i in includes))
        return d

    def test_complete_release_passes(self):
        self.module("workflows", "lens", "../somatic/somatic.nf", "../lens/canine/sub.nf")
        self.module("subworkflows", "somatic", "../samtools/samtools.nf")
        self.module("tools", "samtools")
        reached, missing = chk.walk(str(self.root), ["lens"])
        self.assertEqual(sorted(reached), ["lens", "samtools", "somatic"])
        self.assertEqual(missing, {})
        self.assertEqual(chk.main([str(self.root), "lens"]), 0)

    def test_name_no_release_holds_fails_with_its_line(self):
        self.module("workflows", "lens", "../samtools/samtools.nf", "./canine/sub.nf")
        self.module("tools", "samtools")
        _, missing = chk.walk(str(self.root), ["lens"])
        self.assertEqual(missing, {"canine": ["workflows/lens/lens.nf:2"]})
        self.assertEqual(chk.main([str(self.root), "lens"]), 1)

    def test_missing_start_module_fails(self):
        self.assertEqual(chk.main([str(self.root), "lens"]), 1)


if __name__ == "__main__":
    unittest.main()
