"""Whether projects/Hess_DH82_Neoantigen_2026/dev_clone/take_self_utr_offset.sh moves the cut's
lenstools commit from db35832 to 3c8b2a8 and nothing else: on a local clone of the development
clone's lenstools module (so both commits are the real ones) and a copy of clone_commits.tsv.
Skipped where the development clone is not bound.
Run: python3 -m unittest discover -s tests
"""
import os
import pathlib
import shutil
import subprocess
import tempfile
import unittest

REPO = pathlib.Path(__file__).resolve().parents[1]
DIR = REPO / "projects" / "Hess_DH82_Neoantigen_2026" / "dev_clone"
SCRIPT = DIR / "take_self_utr_offset.sh"
SCRATCH = REPO / "scratch"
DEV = pathlib.Path("/proj/bgvincentlab/users/dbortone/workflows_dev/repo/modules/tools/lenstools")
OLD = "db3583284f1ca9e8cf774b817aff522bd533f3f4"
NEW = "3c8b2a8475ea4bcc2ca685e954a65b60fc77e7c8"
ROW = "reproducible-analyses-framework-and-tools/modules/tools/lenstools"


def git(*args, cwd):
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


@unittest.skipUnless((DEV / ".git").is_dir(), "the development clone is not bound here")
class TakeUtrOffset(unittest.TestCase):
    def setUp(self):
        SCRATCH.mkdir(exist_ok=True)
        self.tmp = pathlib.Path(tempfile.mkdtemp(dir=SCRATCH, prefix="take_utr_"))
        self.here = self.tmp / "dev_clone"
        self.here.mkdir()
        for f in ("take_self_utr_offset.sh", "dev_clone.env", "clone_commits.tsv"):
            shutil.copy(DIR / f, self.here / f)
        self.clone = self.tmp / "clone"
        self.lt = self.clone / "modules" / "tools" / "lenstools"
        self.lt.parent.mkdir(parents=True)
        subprocess.run(["git", "clone", "--quiet", "--branch", "canine-lens-v1.9.2", str(DEV), str(self.lt)],
                       check=True, capture_output=True)
        git("reset", "--quiet", "--hard", OLD, cwd=self.lt)
        self.table = self.here / "clone_commits.tsv"
        # The real table names 3c8b2a8 or a later lenstools commit since the user's yes on B44
        # (2026-10-20); put the lenstools row back to what it was before, so the script has its
        # change to make.
        rows = []
        for line in self.table.read_text().splitlines():
            f = line.split("\t")
            if f[0] == ROW:
                f[1] = OLD
                f[3] = f[3].split("; get_peptide_read_count adds")[0]
            rows.append("\t".join(f))
        self.table.write_text("\n".join(rows) + "\n")
        self.before = self.table.read_text()

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def run_script(self):
        env = dict(os.environ, TAKE_UTR_DEV_CLONE_DIR=str(self.clone))
        return subprocess.run(["bash", str(self.here / SCRIPT.name)], env=env, capture_output=True, text=True)

    def rows(self, text):
        return [line.split("\t") for line in text.splitlines()]

    def test_moves_branch_and_row(self):
        self.assertIn(f"\t{OLD}\t", self.before)
        r = self.run_script()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn(f"confirmation prints {NEW}", r.stdout)
        self.assertEqual(git("rev-parse", "refs/heads/canine-lens-v1.9.2", cwd=self.lt), NEW)
        self.assertEqual(git("rev-list", "--count", f"{OLD}..{NEW}", cwd=self.lt), "1")
        before, after = self.rows(self.before), self.rows(self.table.read_text())
        self.assertEqual(len(before), len(after))
        for b, a in zip(before, after):
            if b[0] == ROW:
                self.assertEqual(a[1], NEW)
                self.assertEqual(a[2], b[2])
                self.assertTrue(a[3].startswith(b[3]) and "(the user, 2026-10-20, B44)" in a[3])
            else:
                self.assertEqual(a, b)

    def test_second_run_changes_nothing(self):
        self.assertEqual(self.run_script().returncode, 0)
        once = self.table.read_text()
        r = self.run_script()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("already done", r.stdout)
        self.assertEqual(self.table.read_text(), once)

    def test_refuses_dirty_tree(self):
        (self.lt / "lenstools.nf").write_text("changed\n")
        r = self.run_script()
        self.assertEqual(r.returncode, 2)
        self.assertIn("is not clean", r.stderr)
        self.assertEqual(self.table.read_text(), self.before)
        self.assertEqual(git("rev-parse", "refs/heads/canine-lens-v1.9.2", cwd=self.lt), OLD)

    def test_refuses_moved_branch(self):
        git("-c", "user.name=t", "-c", "user.email=t@t", "commit", "--quiet", "--allow-empty", "-m", "other",
            cwd=self.lt)
        r = self.run_script()
        self.assertEqual(r.returncode, 2)
        self.assertIn("the clone changed", r.stderr)
        self.assertEqual(self.table.read_text(), self.before)

    def test_refuses_other_branch_checked_out(self):
        git("checkout", "--quiet", "-b", "elsewhere", cwd=self.lt)
        r = self.run_script()
        self.assertEqual(r.returncode, 2)
        self.assertIn("not canine-lens-v1.9.2", r.stderr)


if __name__ == "__main__":
    unittest.main()
