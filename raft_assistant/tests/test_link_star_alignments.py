"""Whether projects/Hess_DH82_Neoantigen_2026/star_alignments/link_star_alignments.sh keeps
silly_kirch's alignments as hard links with verified checksums: on a stand-in RAFT root whose
work/ holds the eight files of the table at their task directories, with stand-in contents and a
table rewritten to their sizes and checksums. Also checks the real table against the real run
directory, read-only, where that is bound (sizes only; the checksums were taken from it).
Run: python3 -m unittest discover -s tests
"""
import csv
import hashlib
import importlib.util
import os
import pathlib
import shutil
import subprocess
import tempfile
import unittest

REPO = pathlib.Path(__file__).resolve().parents[1]
DIR = REPO / "projects" / "Hess_DH82_Neoantigen_2026" / "star_alignments"
SCRIPT = DIR / "link_star_alignments.sh"
TABLE = DIR / "star_alignments.silly_kirch.tsv"
SCRATCH = REPO / "scratch"
RUN = pathlib.Path("/project/raft/lens_01")
CONTRACT_INPUTS = pathlib.Path("/contract/tools/declared_inputs.py")


def rows():
    with open(TABLE) as fh:
        return list(csv.DictReader(fh, delimiter="\t"))


class StandIn(unittest.TestCase):
    def setUp(self):
        SCRATCH.mkdir(exist_ok=True)
        self.tmp = pathlib.Path(tempfile.mkdtemp(dir=SCRATCH, prefix="star_links_"))
        self.root = self.tmp / "lens_01"
        self.here = self.tmp / "script"
        self.here.mkdir()
        shutil.copy(SCRIPT, self.here / SCRIPT.name)
        out = []
        for i, r in enumerate(rows()):
            src = self.root / "projects" / "lens_01" / "work" / r["work_dir"] / r["file"]
            src.parent.mkdir(parents=True, exist_ok=True)
            data = ("%s %s %d\n" % (r["clone"], r["file"], i)).encode()
            if not src.exists():
                src.write_bytes(data)
            data = src.read_bytes()
            out.append(dict(r, size=str(len(data)), sha256=hashlib.sha256(data).hexdigest()))
        with open(self.here / TABLE.name, "w") as fh:
            w = csv.DictWriter(fh, fieldnames=list(out[0]), delimiter="\t", lineterminator="\n")
            w.writeheader()
            w.writerows(out)
        self.rows = out

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def run_script(self, *args):
        args = args or (str(self.root),)
        return subprocess.run(["bash", str(self.here / SCRIPT.name), *args],
                              capture_output=True, text=True)

    def store(self):
        return self.root / "star_alignments.silly_kirch"

    def test_links_every_file_and_verifies(self):
        p = self.run_script()
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("8 files in", p.stdout)
        self.assertIn("SHA-256 verified", p.stdout)
        dest = self.root / "star_alignments.silly_kirch"
        for r in self.rows:
            src = self.root / "projects" / "lens_01" / "work" / r["work_dir"] / r["file"]
            self.assertEqual(os.stat(dest / r["name"]).st_ino, os.stat(src).st_ino, r["name"])
            self.assertFalse((dest / r["name"]).is_symlink())
        self.assertEqual(len((dest / "SHA256SUMS").read_text().splitlines()), 8)
        self.assertEqual(len((dest / "SOURCES.tsv").read_text().splitlines()), 9)

    def test_junction_tables_get_the_clone_in_their_name(self):
        self.assertEqual(self.run_script().returncode, 0)
        dest = self.root / "star_alignments.silly_kirch"
        self.assertTrue((dest / "Hess_DH82_Neoantigen_2026-9-15-ar-9-15.SJ.out.tab").exists())
        self.assertTrue((dest / "Hess_DH82_Neoantigen_2026-PN62-ar-PN62.SJ.out.tab").exists())

    def test_link_survives_removal_of_work(self):
        self.assertEqual(self.run_script().returncode, 0)
        shutil.rmtree(self.root / "projects" / "lens_01" / "work")
        p = subprocess.run(["sha256sum", "-c", "SHA256SUMS"], cwd=self.root / "star_alignments.silly_kirch",
                           capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)

    def test_second_run_keeps_the_links(self):
        self.assertEqual(self.run_script().returncode, 0)
        p = self.run_script()
        self.assertEqual(p.returncode, 0, p.stderr)

    def test_refuses_a_different_file_in_the_way(self):
        dest = self.root / "star_alignments.silly_kirch"
        dest.mkdir()
        (dest / self.rows[0]["name"]).write_text("other\n")
        p = self.run_script()
        self.assertEqual(p.returncode, 2)
        self.assertIn("is not a hard link", p.stderr)

    def test_refuses_a_missing_source_before_making_anything(self):
        r = self.rows[-1]
        (self.root / "projects" / "lens_01" / "work" / r["work_dir"] / r["file"]).unlink()
        p = self.run_script()
        self.assertEqual(p.returncode, 2)
        self.assertFalse((self.root / "star_alignments.silly_kirch").exists())

    def test_refuses_a_changed_size(self):
        r = self.rows[0]
        with open(self.root / "projects" / "lens_01" / "work" / r["work_dir"] / r["file"], "ab") as fh:
            fh.write(b"x")
        p = self.run_script()
        self.assertEqual(p.returncode, 2)
        self.assertIn("not the file silly_kirch wrote", p.stderr)

    def test_fails_on_a_wrong_checksum(self):
        r = self.rows[0]
        src = self.root / "projects" / "lens_01" / "work" / r["work_dir"] / r["file"]
        data = bytearray(src.read_bytes())
        data[0] ^= 1
        src.write_bytes(bytes(data))
        p = self.run_script()
        self.assertEqual(p.returncode, 2)
        self.assertIn("checksum does not match", p.stderr)

    def test_build_writes_the_origin_record(self):
        p = self.run_script()
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("README.md written", p.stdout)
        text = (self.store() / "README.md").read_text()
        self.assertIn("run `silly_kirch` of project `lens_01`", text)
        self.assertIn("release `v0.1.4`", text)
        self.assertIn("RAFT v1.5.2", text)
        self.assertIn("Nextflow 26.04.6", text)
        self.assertIn("quay.io/biocontainers/star:2.7.10a--h9ee0642_0", text)
        self.assertIn("quay.io/biocontainers/samtools:1.21--h96c455f_1", text)
        self.assertIn("hard link", text)
        self.assertIn("link_star_alignments.sh /proj/bgvincentlab/users/dbortone/analyses/"
                      "Hess_DH82_Neoantigen_2026/raft/lens_01\n", text)
        self.assertIn("Store made:", text)
        self.assertIn("`SHA256SUMS`", text)
        self.assertIn("`SOURCES.tsv`", text)
        self.assertNotIn(chr(0x2014), text)
        self.assertNotIn("$", text)

    @unittest.skipUnless(CONTRACT_INPUTS.is_file(), "contract not bound")
    def test_contract_finds_the_origin_record_for_each_alignment(self):
        spec = importlib.util.spec_from_file_location("declared_inputs", CONTRACT_INPUTS)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        self.assertEqual(self.run_script().returncode, 0)
        for r in self.rows:
            found = mod.origin_record(self.store() / r["name"])
            self.assertIsNotNone(found, r["name"])
            self.assertEqual(pathlib.Path(found).parent, self.store())

    def test_readme_only_writes_the_record_and_leaves_the_rest(self):
        self.assertEqual(self.run_script().returncode, 0)
        (self.store() / "README.md").rename(self.tmp / "README.md.first")
        before = {f.name: (os.stat(f).st_ino, os.stat(f).st_mtime_ns) for f in self.store().iterdir()}
        p = self.run_script("--readme-only", str(self.root))
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("8 files and SHA256SUMS left as they were", p.stdout)
        after = {f.name: (os.stat(f).st_ino, os.stat(f).st_mtime_ns) for f in self.store().iterdir()}
        self.assertEqual(set(after) - set(before), {"README.md"})
        for name, stamp in before.items():
            self.assertEqual(after[name], stamp, name)

    def test_readme_only_needs_no_work_directory(self):
        self.assertEqual(self.run_script().returncode, 0)
        (self.root / "projects").rename(self.tmp / "projects.aside")
        p = self.run_script("--readme-only", str(self.root))
        self.assertEqual(p.returncode, 0, p.stderr)

    def test_readme_only_refuses_a_file_not_the_recorded_inode(self):
        self.assertEqual(self.run_script().returncode, 0)
        name = self.rows[0]["name"]
        data = (self.store() / name).read_bytes()
        (self.store() / name).rename(self.tmp / "aside")
        (self.store() / name).write_bytes(data)
        p = self.run_script("--readme-only", str(self.root))
        self.assertEqual(p.returncode, 2)
        self.assertIn("the one SOURCES.tsv records", p.stderr)

    def test_readme_only_refuses_a_checksum_file_unlike_the_table(self):
        self.assertEqual(self.run_script().returncode, 0)
        sums = self.store() / "SHA256SUMS"
        sums.write_text(sums.read_text().replace(self.rows[0]["sha256"], "0" * 64))
        p = self.run_script("--readme-only", str(self.root))
        self.assertEqual(p.returncode, 2)
        self.assertIn("SHA256SUMS does not hold", p.stderr)

    def test_readme_only_refuses_a_directory_without_the_store_files(self):
        p = self.run_script("--readme-only", str(self.root))
        self.assertEqual(p.returncode, 2)
        self.assertIn("not a store this script made", p.stderr)

    def test_store_moved_back_into_a_new_root_keeps_its_links_and_checksums(self):
        # The v0.1.5 recipe's part 3: move the root aside, make a new root, move the store back.
        self.assertEqual(self.run_script().returncode, 0)
        old = self.tmp / "lens_01.v0.1.4-assembly-20261017"
        self.root.rename(old)
        self.root.mkdir()
        (old / "star_alignments.silly_kirch").rename(self.store())
        for r in self.rows:
            src = old / "projects" / "lens_01" / "work" / r["work_dir"] / r["file"]
            self.assertEqual(os.stat(self.store() / r["name"]).st_ino, os.stat(src).st_ino)
        p = subprocess.run(["sha256sum", "-c", "SHA256SUMS"], cwd=self.store(), capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        # A rebuild names the moved root and the store's path, and keeps every link.
        p = self.run_script(str(old), str(self.store()))
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertFalse((old / "star_alignments.silly_kirch").exists())
        self.assertIn("**Source:** the RAFT run directory `%s`" % old, (self.store() / "README.md").read_text())


@unittest.skipUnless((RUN / "projects" / "lens_01" / "work").is_dir(), "run directory not bound")
class RealTable(unittest.TestCase):
    def test_every_source_is_a_regular_file_of_the_recorded_size(self):
        for r in rows():
            src = RUN / "projects" / "lens_01" / "work" / r["work_dir"] / r["file"]
            self.assertFalse(src.is_symlink(), src)
            self.assertEqual(src.stat().st_size, int(r["size"]), src)

    def test_index_is_of_the_bam_linked_beside_it(self):
        for r in rows():
            if r["task"] != "samtools_index_rna":
                continue
            src = RUN / "projects" / "lens_01" / "work" / r["work_dir"] / r["file"][:-4]
            self.assertTrue(src.is_symlink())
            bam = [b for b in rows() if b["name"] == r["name"][:-4]][0]
            self.assertTrue(os.readlink(src).endswith("/%s/%s" % (bam["work_dir"], bam["file"])))


if __name__ == "__main__":
    unittest.main()
