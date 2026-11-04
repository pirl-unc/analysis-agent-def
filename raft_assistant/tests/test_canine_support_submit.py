"""Whether tools/canine_support_submit.sh sends each canine-support branch as recorded and nothing
else: against two stand-in repositories of the group, each a bare "GitLab" repository holding the
fork-point tag lens-v1.9.2 and a development clone of it with one canine commit on canine-support.
Push must land each branch at its recorded commit, never force, and send nothing when any branch
is not at its recorded commit; bundle must write bundles a clone at the fork point can fetch the
branch from. Neither form may change the development clone.
Run: python3 -m unittest discover -s tests
"""
import hashlib
import os
import pathlib
import subprocess
import tempfile
import unittest

REPO = pathlib.Path(__file__).resolve().parents[1]
SCRIPT = REPO / "tools" / "canine_support_submit.sh"
SCRATCH = REPO / "scratch"
GROUP = "reproducible-analyses-framework-and-tools"
REPOS = [f"{GROUP}/modules/tools/star", f"{GROUP}/modules/subworkflows/immuno"]


class SubmitTest(unittest.TestCase):

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(dir=SCRATCH)
        self.tmp = pathlib.Path(self._tmp.name)
        self.env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@x", GIT_COMMITTER_NAME="t",
                        GIT_COMMITTER_EMAIL="t@x", GIT_CONFIG_GLOBAL="/dev/null", GIT_CONFIG_NOSYSTEM="1")
        self.gitlab = self.tmp / "gitlab"
        self.dev = self.tmp / "dev"
        self.fork, self.canine = {}, {}
        for repo in REPOS:
            seed = self.tmp / "seed" / repo
            seed.mkdir(parents=True)
            self.git(seed, "init", "--quiet", "-b", "stable")
            (seed / "main.nf").write_text("// stock\n")
            self.git(seed, "add", "main.nf")
            self.git(seed, "commit", "--quiet", "-m", "stock")
            self.git(seed, "tag", "lens-v1.9.2")
            self.fork[repo] = self.git(seed, "rev-parse", "HEAD")
            bare = self.gitlab / f"{repo}.git"
            bare.parent.mkdir(parents=True, exist_ok=True)
            self.git(self.tmp, "clone", "--quiet", "--bare", str(seed), str(bare))
            clone = self.dev / repo[len(GROUP) + 1:]
            clone.parent.mkdir(parents=True, exist_ok=True)
            self.git(self.tmp, "clone", "--quiet", str(bare), str(clone))
            self.git(clone, "checkout", "--quiet", "-b", "canine-lens-v1.9.2")
            (clone / "main.nf").write_text("// canine\n")
            self.git(clone, "commit", "--quiet", "-am", "canine")
            self.git(clone, "branch", "canine-support")
            self.canine[repo] = self.git(clone, "rev-parse", "HEAD")
        self.table = self.tmp / "table.tsv"
        self.write_table(self.canine)
        self.env.update(CANINE_SUPPORT_TABLE=str(self.table), DEV_CLONE_DIR=str(self.dev),
                        GITLAB_URL=f"file://{self.gitlab}")

    def tearDown(self):
        self._tmp.cleanup()

    def git(self, cwd, *args):
        return subprocess.run(["git", "-C", str(cwd), *args], env=self.env, check=True,
                              capture_output=True, text=True).stdout.strip()

    def write_table(self, commits):
        self.table.write_text("repository\tcommit\n" + "".join(f"{r}\t{commits[r]}\n" for r in REPOS))

    def run_script(self, *args):
        return subprocess.run(["bash", str(SCRIPT), *args], env=self.env, capture_output=True, text=True)

    def upstream_branch(self, repo):
        return self.git(self.gitlab / f"{repo}.git", "for-each-ref", "--format=%(objectname)",
                        "refs/heads/canine-support")

    def dev_refs(self):
        return {r: self.git(self.dev / r[len(GROUP) + 1:], "for-each-ref") for r in REPOS}

    def test_push_lands_each_branch_at_its_commit_and_again_sends_nothing(self):
        before = self.dev_refs()
        result = self.run_script("push")
        self.assertEqual(result.returncode, 0, result.stderr)
        for repo in REPOS:
            self.assertEqual(self.upstream_branch(repo), self.canine[repo])
            self.assertIn(f"OK {repo}: canine-support is at {self.canine[repo]} on GitLab", result.stdout)
        self.assertIn("pushed: 2 of 2 repositories, branch canine-support", result.stdout)
        again = self.run_script("push")
        self.assertEqual(again.returncode, 0, again.stderr)
        self.assertIn("Everything up-to-date", again.stderr)
        self.assertEqual(self.dev_refs(), before)

    def test_a_branch_not_at_its_recorded_commit_sends_nothing(self):
        moved = dict(self.canine, **{REPOS[1]: self.fork[REPOS[1]]})
        self.write_table(moved)
        result = self.run_script("push")
        self.assertEqual(result.returncode, 2)
        self.assertIn(f"{REPOS[1]}: canine-support is at {self.canine[REPOS[1]]}, not at {self.fork[REPOS[1]]}",
                      result.stderr)
        for repo in REPOS:
            self.assertEqual(self.upstream_branch(repo), "")

    def test_push_never_forces_over_another_canine_support_upstream(self):
        seed = self.tmp / "seed" / REPOS[0]
        (seed / "main.nf").write_text("// someone else's canine-support\n")
        self.git(seed, "commit", "--quiet", "-am", "diverged")
        other = self.git(seed, "rev-parse", "HEAD")
        self.git(seed, "push", "--quiet", str(self.gitlab / f"{REPOS[0]}.git"), "HEAD:refs/heads/canine-support")
        result = self.run_script("push")
        self.assertEqual(result.returncode, 2)
        self.assertIn(f"FAILED {REPOS[0]}: the push was refused", result.stderr)
        self.assertIn("1 of 2 repositories not pushed", result.stderr)
        self.assertEqual(self.upstream_branch(REPOS[0]), other)
        self.assertEqual(self.upstream_branch(REPOS[1]), self.canine[REPOS[1]])

    def test_bundles_give_a_fork_point_clone_the_branch(self):
        before = self.dev_refs()
        out = self.tmp / "out"
        result = self.run_script("bundle", str(out))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse((self.tmp / "out.incomplete").exists())
        sums = (out / "SHA256SUMS").read_text().splitlines()
        self.assertEqual(len(sums), 2)
        for line in sums:
            digest, name = line.split("  ")
            self.assertEqual(hashlib.sha256((out / name).read_bytes()).hexdigest(), digest)
        for repo in REPOS:
            name = repo[len(GROUP) + 1:].replace("/", "_") + ".canine-support.bundle"
            self.assertIn(f"OK {name}: canine-support at {self.canine[repo]}", result.stdout)
            maintainer = self.tmp / "maintainer" / name
            self.git(self.tmp, "clone", "--quiet", str(self.gitlab / f"{repo}.git"), str(maintainer))
            self.git(maintainer, "fetch", "--quiet", str(out / name), "canine-support:canine-support")
            self.assertEqual(self.git(maintainer, "rev-parse", "canine-support"), self.canine[repo])
        self.assertEqual(self.dev_refs(), before)

    def test_bundle_refuses_a_directory_that_exists(self):
        (self.tmp / "out").mkdir()
        result = self.run_script("bundle", str(self.tmp / "out"))
        self.assertEqual(result.returncode, 2)
        self.assertIn("already exists", result.stderr)


if __name__ == "__main__":
    unittest.main()
