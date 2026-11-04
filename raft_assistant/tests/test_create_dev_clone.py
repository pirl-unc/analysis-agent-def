"""Tests for projects/Hess_DH82_Neoantigen_2026/dev_clone/create_dev_clone.sh.

The script runs on a temporary copy of its directory, with its own dev_clone.env, a
fork-point table of two rows and two local bare repositories standing in for the GitLab
group. As in the real table, each row names its repository with the group included.
Nothing here reaches gitlab.com; what is tested is what the script refuses, clones,
verifies and records. One test reads the real table and list, without cloning.

Release mode is tested with its own release.env, whose URLs are file:// URLs of stand-in
files: a RAFT wheel holding only a `raft` script and the Nextflow version it requires, a
Nextflow file, a JRE archive whose `java` prints a version, and a Python archive laid out
as python-build-standalone's `install_only` build (`python/bin/python3`,
`python/lib/python3.X/`). That archive holds a copy of this image's python executable and
a link to this image's standard library, so the interpreter it unpacks is a real one whose
prefix is inside the release, as the real build's is. pip reads a local directory of
stand-in wheels and never an index (PIP_NO_INDEX). The venv it builds is real, made by
that interpreter, in scratch/ rather than /tmp. What is tested is what the script
refuses, builds and records; that the real CPython 3.9.25 build, JRE and Nextflow run on
the host is shown only by a host run.

The script runs on the host, whose `sha256sum` is GNU coreutils; this image's is uutils.
As in test_run_allele_check.py, a stand-in `sha256sum` that accepts only
`sha256sum FILE...` is first on PATH, so a script that relies on any other form fails here.
"""

import base64
import hashlib
import io
import os
import platform
import re
import shutil
import subprocess
import sys
import sysconfig
import tarfile
import unittest
import zipfile
from pathlib import Path
from tempfile import TemporaryDirectory

SETUP = Path(__file__).resolve().parents[1]
CLONE_DIR = SETUP / "projects" / "Hess_DH82_Neoantigen_2026" / "dev_clone"

FAKE_SHA256SUM = """#!/usr/bin/env python3
import hashlib, sys
for arg in sys.argv[1:]:
    if arg.startswith("-"):
        sys.exit(f"sha256sum stand-in: option {arg!r} is not relied on, since GNU and uutils differ")
for arg in sys.argv[1:]:
    with open(arg, "rb") as fo:
        print(f"{hashlib.sha256(fo.read()).hexdigest()}  {arg}")
"""

HEADER = "role\trepository\tref\tref_kind\tcommit\tcommit_date\thow_a_run_reaches_it\tfirst_included_by\n"
GROUP = "grp"
REPOS = [f"{GROUP}/modules/tools/aaa", f"{GROUP}/workflow-configs/lens/lens-x"]
GIT_ENV = {
    "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t",
    "GIT_COMMITTER_EMAIL": "t@t", "GIT_CONFIG_NOSYSTEM": "1",
}


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def local(repo):
    """Where the clone puts a repository: its path inside the group."""
    return repo.removeprefix(f"{GROUP}/")


class CloneFixture(unittest.TestCase):
    """The stand-in group, table and script copy both modes run against; no tests."""

    TMP_ROOT = None

    def setUp(self):
        self._tmp = TemporaryDirectory(dir=self.TMP_ROOT)
        self.tmp = Path(self._tmp.name)
        bindir = self.tmp / "bin"
        bindir.mkdir()
        (bindir / "sha256sum").write_text(FAKE_SHA256SUM)
        (bindir / "sha256sum").chmod(0o755)
        self.env = dict(os.environ, PATH=f"{bindir}:{os.environ['PATH']}",
                        HOME=str(self.tmp), **GIT_ENV)

        # The stand-in group: each repository has a first commit (the fork point) under a
        # tag and a branch named lens-v1.9.2, and a later commit on its default branch.
        self.gitlab = self.tmp / "gitlab"
        self.commits = {}
        for repo in REPOS:
            src = self.tmp / "src" / repo
            src.mkdir(parents=True)
            self.git(src, "init", "--quiet", "--initial-branch=main")
            (src / "main.nf").write_text(f"// {repo}\n")
            self.git(src, "add", "main.nf")
            self.git(src, "commit", "--quiet", "-m", "fork point")
            self.commits[repo] = self.git(src, "rev-parse", "HEAD")
            self.git(src, "tag", "lens-v1.9.2")
            self.git(src, "branch", "lens-v1.9.2")
            (src / "main.nf").write_text(f"// {repo}, later\n")
            self.git(src, "commit", "--quiet", "-am", "later")
            bare = self.gitlab / f"{repo}.git"
            bare.parent.mkdir(parents=True, exist_ok=True)
            self.git(self.tmp, "clone", "--quiet", "--bare", str(src), str(bare))
            self.sources = self.tmp / "src"

        project = self.tmp / "setup" / "projects" / "P"
        self.here = project / "dev_clone"
        self.here.mkdir(parents=True)
        shutil.copy(CLONE_DIR / "create_dev_clone.sh", self.here)
        self.table = project / "fork_point.tsv"
        self.write_table()
        self.write_generated_list()
        (self.tmp / "host").mkdir()
        self.dest = self.tmp / "host" / "repo"

    def tearDown(self):
        self._tmp.cleanup()

    def git(self, cwd, *args):
        out = subprocess.run(["git", *args], cwd=cwd, env=self.env, check=True,
                             capture_output=True, text=True)
        return out.stdout.strip()

    def write_table(self, commits=None, pin=None):
        commits = commits or self.commits
        rows = "".join(
            f"module\t{r}\tlens-v1.9.2\ttag and branch\t{commits[r]}\t2026-09-11T10:07:33-04:00\tcloned\t-\n"
            for r in REPOS)
        self.table.write_text(HEADER + rows)
        (self.here / "dev_clone.env").write_text(
            'FORK_POINT_TABLE="../fork_point.tsv"\n'
            f'FORK_POINT_TABLE_SHA256="{pin or sha256(self.table)}"\n'
            f'GITLAB_URL="file://{self.gitlab}"\n'
            f'GITLAB_GROUP="{GROUP}"\n')

    def write_list(self, rows):
        (self.here / "repositories.tsv").write_text(
            "repository\twhy\n" + "".join(f"{r}\t{w}\n" for r, w in rows))

    def write_generated_list(self):
        result = self.run_script("--list")
        self.assertEqual(result.returncode, 0, result.stderr)
        (self.here / "repositories.tsv").write_text(result.stdout)

    def run_script(self, *args):
        return subprocess.run(["bash", str(self.here / "create_dev_clone.sh"), *args],
                              env=self.env, capture_output=True, text=True)

    def assertRefused(self, result, message):
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn(message, result.stderr)
        self.assertFalse(self.dest.exists())


class CreateDevCloneTest(CloneFixture):
    # What it creates

    def test_clones_each_repository_at_the_table_commit(self):
        result = self.run_script(str(self.dest))
        self.assertEqual(result.returncode, 0, result.stderr)
        for repo in REPOS:
            self.assertEqual(self.git(self.dest / local(repo), "rev-parse", "HEAD"), self.commits[repo])
            self.assertEqual(self.git(self.dest / local(repo), "status", "--porcelain"), "")
        self.assertFalse((self.dest / GROUP).exists())
        self.assertFalse(Path(f"{self.dest}.incomplete").exists())

    def test_an_edit_to_the_script_during_a_run_does_not_change_the_run(self):
        # The v0.1.2 cut, 2026-10-17: the script was rewritten while it ran. A git that
        # replaces the script on its first call stands in for that edit.
        shim = self.tmp / "editing_bin"
        shim.mkdir()
        script = self.here / "create_dev_clone.sh"
        (shim / "git").write_text(
            "#!/usr/bin/env bash\n"
            f"if [[ ! -e {shim}/edited ]]; then touch {shim}/edited; "
            f"printf 'echo edited text ran; exit 0\\n' > {script}; fi\n"
            f'exec {shutil.which("git")} "$@"\n')
        (shim / "git").chmod(0o755)
        env = dict(self.env, PATH=f"{shim}:{self.env['PATH']}")
        result = subprocess.run(["bash", str(script), str(self.dest)], env=env,
                                capture_output=True, text=True)
        self.assertTrue((shim / "edited").exists())
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn("edited text ran", result.stdout)
        self.assertTrue((self.dest / "README.md").is_file())

    def test_readme_records_source_reason_date_commands_and_commits(self):
        self.assertEqual(self.run_script(str(self.dest)).returncode, 0)
        readme = (self.dest / "README.md").read_text()
        self.assertIn(f"file://{self.gitlab}/{GROUP}", readme)
        self.assertIn(sha256(self.table), readme)
        self.assertIn(sha256(self.here / "create_dev_clone.sh"), readme)
        self.assertIn("## When", readme)
        for repo in REPOS:
            self.assertIn(f"`{repo}`: module: cloned", readme)
            self.assertIn(self.commits[repo], readme)
            self.assertIn(f"git clone --quiet --no-checkout file://{self.gitlab}/{repo}.git {local(repo)}", readme)
            self.assertIn(f"git -C {local(repo)} checkout --quiet --detach {self.commits[repo]}", readme)
        self.assertIn("at the table's commit", readme)

    def test_the_record_says_a_dev_clone_is_not_a_release(self):
        self.assertEqual(self.run_script(str(self.dest)).returncode, 0)
        readme = (self.dest / "README.md").read_text()
        self.assertTrue(readme.startswith("# Development clone of the lab's canine LENS\n"))
        self.assertIn("It is not a release", readme)
        self.assertFalse((self.dest / "env").exists())

    def test_recorded_commands_fetch_the_same_commits_again(self):
        self.assertEqual(self.run_script(str(self.dest)).returncode, 0)
        readme = (self.dest / "README.md").read_text()
        block = readme.split("```bash\n", 1)[1].split("```", 1)[0]
        again = self.tmp / "again"
        again.mkdir()
        subprocess.run(["bash", "-euo", "pipefail", "-c", block], cwd=again, env=self.env, check=True)
        for repo in REPOS:
            self.assertEqual(self.git(again / local(repo), "rev-parse", "HEAD"), self.commits[repo])

    def test_a_moved_branch_is_recorded_not_refused(self):
        repo = REPOS[0]
        self.git(self.gitlab / f"{repo}.git", "update-ref", "refs/heads/lens-v1.9.2",
                 self.git(self.gitlab / f"{repo}.git", "rev-parse", "main"))
        result = self.run_script(str(self.dest))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("moved, now at", (self.dest / "README.md").read_text())
        self.assertEqual(self.git(self.dest / local(repo), "rev-parse", "HEAD"), self.commits[repo])

    # The list is generated from the table

    def test_list_gives_every_table_row_in_order(self):
        result = self.run_script("--list")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout,
                         "repository\twhy\n" + "".join(f"{r}\tmodule: cloned\n" for r in REPOS))

    def test_the_committed_list_is_generated_from_the_committed_table(self):
        result = subprocess.run(["bash", str(CLONE_DIR / "create_dev_clone.sh"), "--list"],
                                env=self.env, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual((CLONE_DIR / "repositories.tsv").read_text(), result.stdout)
        rows = [line.split("\t")[1] for line in
                (CLONE_DIR.parent / "fork_point_lens-v1.9.2.tsv").read_text().splitlines()[1:]]
        self.assertEqual([line.split("\t")[0] for line in result.stdout.splitlines()[1:]], rows)

    # What it refuses before cloning anything

    def test_refuses_an_empty_repository_list(self):
        (self.here / "repositories.tsv").write_text("repository\twhy\n")
        self.assertRefused(self.run_script(str(self.dest)), "not configured yet")
        self.assertFalse(Path(f"{self.dest}.incomplete").exists())

    def test_refuses_a_table_with_another_checksum(self):
        self.write_table(pin="0" * 64)
        self.assertRefused(self.run_script(str(self.dest)), "not " + "0" * 64)

    def test_refuses_a_repository_not_in_the_table(self):
        self.write_list([(f"{GROUP}/modules/tools/zzz", "no row")])
        self.assertRefused(self.run_script(str(self.dest)), "not in the fork-point table")

    def test_refuses_a_repository_without_a_reason(self):
        (self.here / "repositories.tsv").write_text(f"repository\twhy\n{REPOS[0]}\n")
        self.assertRefused(self.run_script(str(self.dest)), "exactly one 'why' column")

    def test_refuses_a_path_that_climbs_out(self):
        self.write_list([(f"{GROUP}/modules/../../etc", "climb")])
        self.assertRefused(self.run_script(str(self.dest)), "is not a repository path")

    def test_refuses_a_repository_outside_the_group(self):
        self.write_list([(local(REPOS[0]), "module: cloned")])
        self.assertRefused(self.run_script(str(self.dest)), f"is not in the group {GROUP}")

    def test_refuses_a_list_that_is_not_the_table(self):
        self.write_list([(REPOS[0], "module: cloned")])
        self.assertRefused(self.run_script(str(self.dest)), "is not the list the fork-point table gives")
        self.assertFalse(Path(f"{self.dest}.incomplete").exists())

    def test_refuses_a_list_with_an_edited_reason(self):
        self.write_list([(r, "chosen by hand") for r in REPOS])
        self.assertRefused(self.run_script(str(self.dest)), "is not the list the fork-point table gives")

    def test_list_refuses_a_table_with_another_checksum(self):
        self.write_table(pin="0" * 64)
        result = self.run_script("--list")
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")

    def test_refuses_an_existing_directory(self):
        self.dest.mkdir()
        result = self.run_script(str(self.dest))
        self.assertEqual(result.returncode, 2)
        self.assertIn("already exists", result.stderr)
        self.assertEqual(list(self.dest.iterdir()), [])

    def test_refuses_a_relative_path(self):
        self.assertRefused(self.run_script("host/repo"), "not an absolute path")

    def test_refuses_a_missing_parent(self):
        self.dest = self.tmp / "nowhere" / "repo"
        self.assertRefused(self.run_script(str(self.dest)), "no directory")

    # What it refuses after cloning: the directory is never created without its record

    def test_refuses_a_tag_not_at_the_table_commit(self):
        repo = REPOS[1]
        other = self.git(self.gitlab / f"{repo}.git", "rev-parse", "main")
        self.write_table(commits={**self.commits, repo: other})
        self.write_generated_list()
        result = self.run_script(str(self.dest))
        self.assertRefused(result, f"{local(repo)}: tag lens-v1.9.2 is at {self.commits[repo]}, not the table's {other}")
        self.assertTrue(Path(f"{self.dest}.incomplete").is_dir())
        again = self.run_script(str(self.dest))
        self.assertRefused(again, "left from a run that failed")

    def test_a_failed_clone_leaves_no_directory_under_the_name(self):
        shutil.rmtree(self.gitlab / f"{REPOS[1]}.git")
        result = self.run_script(str(self.dest))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("is left for inspection", result.stderr)
        self.assertFalse(self.dest.exists())



def make_wheel(directory, name, version, files, requires=(), scripts=None, entry_points=None):
    """Writes a pure-Python wheel that pip will install, and returns its path."""
    dist = name.replace("-", "_")
    info = f"{dist}-{version}.dist-info"
    entries = dict(files)
    for script_name, body in (scripts or {}).items():
        entries[f"{dist}-{version}.data/scripts/{script_name}"] = body
    entries[f"{info}/METADATA"] = (f"Metadata-Version: 2.1\nName: {name}\nVersion: {version}\n"
                                   + "".join(f"Requires-Dist: {r}\n" for r in requires))
    entries[f"{info}/WHEEL"] = "Wheel-Version: 1.0\nGenerator: test\nRoot-Is-Purelib: true\nTag: py3-none-any\n"
    if entry_points:
        entries[f"{info}/entry_points.txt"] = entry_points
    record = []
    for path, body in entries.items():
        digest = base64.urlsafe_b64encode(hashlib.sha256(body.encode()).digest()).rstrip(b"=").decode()
        record.append(f"{path},sha256={digest},{len(body.encode())}")
    record.append(f"{info}/RECORD,,")
    entries[f"{info}/RECORD"] = "\n".join(record) + "\n"
    wheel = Path(directory) / f"{dist}-{version}-py3-none-any.whl"
    with zipfile.ZipFile(wheel, "w") as zf:
        for path, body in entries.items():
            info_ = zipfile.ZipInfo(path)
            info_.external_attr = 0o755 << 16 if "/scripts/" in path else 0o644 << 16
            zf.writestr(info_, body)
    return wheel


RAFT_WHEEL = "reproducible_analyses_framework_and_tools-1.5.2-py3-none-any.whl"
FAKE_JAVA = """#!/bin/sh
echo 'openjdk version "{version}" 2026-08-18 LTS' >&2
echo 'OpenJDK Runtime Environment Temurin-{version}+1 (build {version}+1-LTS)' >&2
"""


def make_python_archive(path):
    """Writes a stand-in python-build-standalone archive: a real interpreter whose prefix is
    the unpacked `python/` directory, and returns its path."""
    minor = f"python{sys.version_info.major}.{sys.version_info.minor}"
    with tarfile.open(path, "w:gz") as tf:
        for d in ("python", "python/bin", "python/lib"):
            member = tarfile.TarInfo(d)
            member.type, member.mode = tarfile.DIRTYPE, 0o755
            tf.addfile(member)
        tf.add(os.path.realpath(sys.executable), f"python/bin/{minor}")
        for name, target in (("python/bin/python3", minor),
                             (f"python/lib/{minor}", sysconfig.get_paths()["stdlib"])):
            member = tarfile.TarInfo(name)
            member.type, member.linkname = tarfile.SYMTYPE, target
            tf.addfile(member)
    return path


CONSTRAINTS = "# stand-in constraints\nnextflow==23.10.0\n"


class CreateReleaseTest(CloneFixture):
    """Release mode, against the same stand-in group with a raft row added."""

    # A real venv is too large for this image's 64 MB /tmp.
    TMP_ROOT = SETUP / "scratch"

    @classmethod
    def setUpClass(cls):
        cls._class_tmp = TemporaryDirectory(dir=cls.TMP_ROOT)
        cls.python = make_python_archive(
            Path(cls._class_tmp.name) / "cpython-3.9.25+20251031-x86_64-unknown-linux-gnu-install_only.tar.gz")

    @classmethod
    def tearDownClass(cls):
        cls._class_tmp.cleanup()

    def setUp(self):
        super().setUp()
        # The first repository stands in for RAFT: its row has role raft, tag v1.5.2 and
        # the wheel's SHA-256, as the real table's raft row has.
        self.git(self.gitlab / f"{REPOS[0]}.git", "tag", "v1.5.2", self.commits[REPOS[0]])
        pub = self.tmp / "pub"
        pub.mkdir()
        self.index = self.tmp / "index"
        self.index.mkdir()
        self.raft_wheel = make_wheel(
            pub, "reproducible-analyses-framework-and-tools", "1.5.2",
            {"raft/__init__.py": "",
             "raft/__main__.py": "def main():\n    print('stand-in raft 1.5.2')\n",
             "raft/utils.py": "RAFT_REQUIRED_NEXTFLOW_VERSION = '26.04.6'\nNEXTFLOW_MIN_JAVA_MAJOR = 17\n"},
            requires=["nextflow==23.10.0"],
            entry_points="[console_scripts]\nraft = raft.__main__:main\n")
        make_wheel(self.index, "nextflow", "23.10.0", {},
                   scripts={"nextflow": "#!/bin/sh\necho 'pip launcher 23.10.0'\n"})
        make_wheel(self.index, "setuptools", "80.0.0", {"setuptools_stand_in.py": ""})
        make_wheel(self.index, "wheel", "0.45.0", {"wheel_stand_in.py": ""})
        self.nextflow = pub / "nextflow-26.04.6-dist"
        self.nextflow.write_text("#!/bin/sh\necho 'nextflow version 26.04.6'\n")
        self.java = pub / "OpenJDK21U-jre_x64_linux_hotspot_21.0.12.1_1.tar.gz"
        self.write_java("21.0.12.1")
        self.write_release_table()
        self.write_release_env()
        (self.here / "release-constraints.txt").write_text(CONSTRAINTS)
        self.write_clone_table([])
        self.env.update(PIP_NO_INDEX="1", PIP_FIND_LINKS=str(self.index),
                        PIP_DISABLE_PIP_VERSION_CHECK="1", PIP_NO_CACHE_DIR="1")
        self.dest = self.tmp / "host" / "v0.1.1"

    def write_java(self, version):
        body = FAKE_JAVA.format(version=version).encode()
        with tarfile.open(self.java, "w:gz") as tf:
            top = tarfile.TarInfo(f"jdk-{version}+1-jre")
            top.type, top.mode = tarfile.DIRTYPE, 0o755
            tf.addfile(top)
            for d in ("bin",):
                member = tarfile.TarInfo(f"jdk-{version}+1-jre/{d}")
                member.type, member.mode = tarfile.DIRTYPE, 0o755
                tf.addfile(member)
            member = tarfile.TarInfo(f"jdk-{version}+1-jre/bin/java")
            member.size, member.mode = len(body), 0o755
            tf.addfile(member, io.BytesIO(body))

    def write_release_table(self, wheel_sha=None):
        wheel_sha = wheel_sha or sha256(self.raft_wheel)
        rows = (f"raft\t{REPOS[0]}\tv1.5.2\ttag\t{self.commits[REPOS[0]]}\t2026-09-17T13:06:42-04:00\t"
                f"PyPI 1.5.2 wheel (SHA-256 {wheel_sha}), built from this tag\t-\n"
                f"module\t{REPOS[1]}\tlens-v1.9.2\ttag and branch\t{self.commits[REPOS[1]]}\t"
                "2026-09-11T10:07:33-04:00\tcloned\t-\n")
        self.table.write_text(HEADER + rows)
        env = (self.here / "dev_clone.env").read_text().splitlines()
        env = [f'FORK_POINT_TABLE_SHA256="{sha256(self.table)}"' if l.startswith("FORK_POINT_TABLE_SHA256=") else l
               for l in env]
        (self.here / "dev_clone.env").write_text("\n".join(env) + "\n")
        self.write_generated_list()

    def write_release_env(self, **override):
        values = dict(
            RAFT_WHEEL_URL=f"file://{self.raft_wheel}",
            NEXTFLOW_VERSION="26.04.6",
            NEXTFLOW_URL=f"file://{self.nextflow}",
            NEXTFLOW_SHA256=sha256(self.nextflow),
            JAVA_VERSION="21.0.12.1",
            JAVA_URL=f"file://{self.java}",
            JAVA_SHA256=sha256(self.java),
            JAVA_ARCH=platform.machine(),
            PYTHON_VERSION=platform.python_version(),
            PYTHON_URL=f"file://{self.python}",
            PYTHON_SHA256=sha256(self.python),
            PYTHON_ARCH=platform.machine(),
            APPTAINER_EXPECTED="Apptainer 1.0 or later, as the apptainer command",
        )
        values.update(override)
        (self.here / "release.env").write_text("".join(f'{k}="{v}"\n' for k, v in values.items()))

    def write_clone_table(self, rows):
        (self.here / "clone_commits.tsv").write_text(
            "repository\tcommit\tbranch\twhy\n" + "".join("\t".join(r) + "\n" for r in rows))

    def make_dev_clone(self):
        """Creates a development clone with the script's dev mode, commits a canine change to
        the second repository on branch canine-x, and names that commit in clone_commits.tsv."""
        self.dev = self.tmp / "host" / "dev"
        result = self.run_script(str(self.dev))
        self.assertEqual(result.returncode, 0, result.stderr)
        with open(self.here / "dev_clone.env", "a") as fo:
            fo.write(f'DEV_CLONE_DIR="{self.dev}"\n')
        self.canine_repo = self.dev / local(REPOS[1])
        self.git(self.canine_repo, "checkout", "--quiet", "-b", "canine-x")
        (self.canine_repo / "main.nf").write_text("// canine\n")
        self.git(self.canine_repo, "commit", "--quiet", "-am", "canine change")
        self.canine = self.git(self.canine_repo, "rev-parse", "HEAD")
        self.write_clone_table([(REPOS[1], self.canine, "canine-x", "canine requirement 0")])

    def release(self, version="v0.1.1"):
        return self.run_script("--release", version, str(self.dest))

    def assertRefusedBeforeCreating(self, result, message):
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn(message, result.stderr)
        self.assertFalse(self.dest.exists())

    def assertRefusedIncomplete(self, result, message):
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn(message, result.stderr)
        self.assertTrue((self.dest / "INCOMPLETE").is_file())
        self.assertFalse((self.dest / "README.md").exists())
        again = self.release()
        self.assertEqual(again.returncode, 2)
        self.assertIn("already exists", again.stderr)

    # What it builds

    def test_builds_the_environment_inside_the_version_directory(self):
        result = self.release()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(f"chmod -R a-w {self.dest}", result.stdout)
        self.assertFalse((self.dest / "INCOMPLETE").exists())
        for repo in REPOS:
            self.assertEqual(self.git(self.dest / local(repo), "rev-parse", "HEAD"), self.commits[repo])
        venv = self.dest / "env" / "venv" / "bin"
        ran = subprocess.run([str(venv / "raft")], capture_output=True, text=True, check=True)
        self.assertEqual(ran.stdout, "stand-in raft 1.5.2\n")
        self.assertEqual(sha256(venv / "nextflow"), sha256(self.nextflow))
        self.assertTrue(os.access(venv / "nextflow", os.X_OK))
        self.assertEqual(os.readlink(venv / "java"), "../../java/bin/java")
        said = subprocess.run([str(venv / "java"), "-version"], capture_output=True, text=True, check=True)
        self.assertIn('"21.0.12.1"', said.stderr)
        self.assertEqual(sha256(self.dest / "env" / "wheels" / RAFT_WHEEL), sha256(self.raft_wheel))
        self.assertIn("reproducible-analyses-framework-and-tools==1.5.2",
                      (self.dest / "env" / "pip-freeze.txt").read_text())

    def test_the_venv_runs_on_the_release_python(self):
        self.assertEqual(self.release().returncode, 0)
        cfg = (self.dest / "env" / "venv" / "pyvenv.cfg").read_text()
        self.assertIn(f"home = {self.dest}/env/python/bin\n", cfg)
        ran = subprocess.run([str(self.dest / "env" / "venv" / "bin" / "python"), "-c",
                              "import sys; print(sys.base_prefix)"],
                             capture_output=True, text=True, check=True)
        self.assertEqual(os.path.realpath(ran.stdout.strip()), os.path.realpath(self.dest / "env" / "python"))
        self.assertEqual(sha256(self.dest / "env" / "downloads" / self.python.name), sha256(self.python))
        self.assertEqual((self.dest / "env" / "constraints.txt").read_text(), CONSTRAINTS)

    def test_the_record_says_which_release_it_is_and_what_it_holds(self):
        self.assertEqual(self.release().returncode, 0)
        readme = (self.dest / "README.md").read_text()
        self.assertTrue(readme.startswith("# Workflows release v0.1.1 of the lab's canine LENS\n"))
        self.assertNotIn("It is not a release", readme)
        self.assertNotIn("Development clone", readme)
        self.assertIn("- **Version:** `v0.1.1`.", readme)
        self.assertIn(f"--release v0.1.1 {self.dest}", readme)
        self.assertIn(f"chmod -R a-w {self.dest}", readme)
        self.assertIn("**Canine changes:** none.", readme)
        for value in (sha256(self.table), sha256(self.raft_wheel), sha256(self.nextflow), sha256(self.java),
                      sha256(self.here / "release.env"), sha256(self.here / "create_dev_clone.sh"),
                      sha256(self.python), sha256(self.here / "release-constraints.txt"),
                      f"file://{self.nextflow}", f"file://{self.java}", f"file://{self.raft_wheel}",
                      f"file://{self.python}", f"home = {self.dest}/env/python/bin",
                      f"{self.python.stat().st_size} bytes", "The user decided on 2026-10-10"):
            self.assertIn(value, readme)
        for wheel in self.index.iterdir():
            self.assertIn(f"| `{wheel.name}` | `{sha256(wheel)}` |", readme)
        self.assertIn("launcher script (SHA-256 `", readme)
        self.assertIn('openjdk version "21.0.12.1"', readme)
        self.assertIn("| `apptainer` | Apptainer 1.0 or later", readme)
        self.assertIn(f"Python {platform.python_version()}", readme)
        for repo in REPOS:
            self.assertIn(self.commits[repo], readme)
        self.assertIn("env/python/bin/python3 -m venv env/venv", readme)
        self.assertIn(f"tar -xzf env/downloads/{self.python.name} -C env/python --strip-components=1", readme)
        self.assertIn("-m pip install --quiet --no-index --find-links env/wheels --constraint env/constraints.txt", readme)
        self.assertIn(f"--output env/downloads/{self.python.name} file://{self.python}", readme)

    # What it refuses before creating anything

    def test_refuses_a_version_that_is_not_the_directory_name(self):
        self.assertRefusedBeforeCreating(self.release("v0.1.2"), "does not end in the version v0.1.2")

    def test_refuses_a_malformed_version(self):
        self.dest = self.tmp / "host" / "latest"
        self.assertRefusedBeforeCreating(self.release("latest"), "is not a release version")

    def test_refuses_another_architecture(self):
        self.write_release_env(JAVA_ARCH="aarch64")
        self.assertRefusedBeforeCreating(self.release(), "the pinned Java is for aarch64")

    def test_refuses_a_python_for_another_architecture(self):
        self.write_release_env(PYTHON_ARCH="aarch64")
        self.assertRefusedBeforeCreating(self.release(), "the pinned Python is for aarch64")

    def test_refuses_without_the_constraints_file(self):
        (self.here / "release-constraints.txt").rename(self.tmp / "release-constraints.moved")
        self.assertRefusedBeforeCreating(self.release(), "no release-constraints.txt beside the script")

    def test_refuses_a_wheel_url_of_another_version(self):
        self.write_release_env(RAFT_WHEEL_URL="file:///x/reproducible_analyses_framework_and_tools-1.5.1-py3-none-any.whl")
        self.assertRefusedBeforeCreating(self.release(), "not the wheel of version 1.5.2")

    def test_list_refuses_release(self):
        result = self.run_script("--release", "v0.1.1", "--list")
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")

    # What it refuses after creating the directory: left with INCOMPLETE, never a record

    def test_refuses_a_wheel_the_table_does_not_record(self):
        self.write_release_table(wheel_sha="1" * 64)
        self.assertRefusedIncomplete(self.release(), "not " + "1" * 64)

    def test_refuses_a_python_archive_with_another_checksum(self):
        self.write_release_env(PYTHON_SHA256="4" * 64)
        self.assertRefusedIncomplete(self.release(), "not " + "4" * 64)
        self.assertFalse((self.dest / "env" / "venv").exists())

    def test_refuses_a_python_that_reports_another_version(self):
        self.write_release_env(PYTHON_VERSION="3.9.25")
        self.assertRefusedIncomplete(self.release(), f"reports Python {platform.python_version()}, not 3.9.25")
        self.assertFalse((self.dest / "env" / "venv").exists())

    def test_refuses_a_venv_without_a_named_distribution(self):
        (self.here / "release-constraints.txt").write_text(CONSTRAINTS + "absent-dist==1.0\n")
        self.assertRefusedIncomplete(self.release(), "named but not installed: absent-dist==1.0")

    def test_refuses_a_venv_with_a_distribution_not_named(self):
        (self.here / "release-constraints.txt").write_text("# names nothing\n")
        self.assertRefusedIncomplete(self.release(), "installed but not named: nextflow==23.10.0")

    def test_refuses_a_nextflow_with_another_checksum(self):
        self.write_release_env(NEXTFLOW_SHA256="2" * 64)
        self.assertRefusedIncomplete(self.release(), "not " + "2" * 64)

    def test_refuses_a_java_archive_with_another_checksum(self):
        self.write_release_env(JAVA_SHA256="3" * 64)
        self.assertRefusedIncomplete(self.release(), "not " + "3" * 64)

    def test_refuses_a_nextflow_version_raft_does_not_run(self):
        self.write_release_env(NEXTFLOW_VERSION="26.04.5")
        self.assertRefusedIncomplete(self.release(), "requires Nextflow '26.04.6', and release.env pins 26.04.5")

    def test_refuses_a_java_that_reports_another_version(self):
        self.write_java("17.0.2")
        self.write_release_env()
        self.assertRefusedIncomplete(self.release(), "not version 21.0.12.1")

    # Repositories taken from the development clone (the user, 2026-10-12)

    def test_takes_named_repositories_from_the_clone_and_the_rest_from_gitlab(self):
        self.make_dev_clone()
        result = self.release()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("(1 from the development clone)", result.stdout)
        self.assertEqual(self.git(self.dest / local(REPOS[1]), "rev-parse", "HEAD"), self.canine)
        self.assertEqual((self.dest / local(REPOS[1]) / "main.nf").read_text(), "// canine\n")
        self.assertEqual(self.git(self.dest / local(REPOS[0]), "rev-parse", "HEAD"), self.commits[REPOS[0]])
        self.assertEqual(self.git(self.dest / local(REPOS[1]), "status", "--porcelain"), "")

    def test_a_module_cloned_as_raft_clones_it_is_at_the_clone_commit(self):
        """RAFT 1.5.2 loads a module with `git clone --branch lens-v1.9.2` from the release
        (modules.py, _clone_module_with_retry). With the tag alone that is the fork-point
        commit; the release's branch of the same name must win."""
        self.make_dev_clone()
        self.assertEqual(self.release().returncode, 0)
        for repo, wanted in ((REPOS[1], self.canine), (REPOS[0], self.commits[REPOS[0]])):
            assembled = self.tmp / "assembled" / local(repo)
            subprocess.run(["git", "clone", "--quiet", "--branch=lens-v1.9.2", str(self.dest / local(repo)),
                            str(assembled)], env=self.env, check=True, capture_output=True)
            self.assertEqual(self.git(assembled, "rev-parse", "HEAD"), wanted)
        canine = self.dest / local(REPOS[1])
        self.assertEqual(self.git(canine, "rev-parse", "refs/heads/lens-v1.9.2"), self.canine)
        self.assertEqual(self.git(canine, "rev-parse", "refs/tags/lens-v1.9.2^{commit}"), self.commits[REPOS[1]])
        self.assertFalse((self.dest / ".raft_clone_probe").exists())
        readme = (self.dest / "README.md").read_text()
        self.assertIn("branch named as its fork-point tag, at the clone\n  commit.", readme)
        self.assertIn(f"git -C {local(REPOS[1])} branch --quiet lens-v1.9.2 {self.canine}", readme)

    def test_without_the_branch_a_raft_clone_takes_the_fork_point(self):
        """The defect the branch fixes, shown on the release itself: the tag alone resolves
        to the fork-point commit."""
        self.make_dev_clone()
        self.assertEqual(self.release().returncode, 0)
        canine = self.dest / local(REPOS[1])
        self.git(canine, "branch", "--quiet", "-D", "lens-v1.9.2")
        assembled = self.tmp / "assembled"
        subprocess.run(["git", "clone", "--quiet", "--branch=lens-v1.9.2", str(canine), str(assembled)],
                       env=self.env, check=True, capture_output=True)
        self.assertEqual(self.git(assembled, "rev-parse", "HEAD"), self.commits[REPOS[1]])

    def test_the_record_gives_each_origin_and_states_the_clone_is_provenance(self):
        self.make_dev_clone()
        self.assertEqual(self.release().returncode, 0)
        readme = (self.dest / "README.md").read_text()
        self.assertIn("**Canine changes:** in 1 of 2 repositories", readme)
        self.assertNotIn("**Canine changes:** none.", readme)
        self.assertIn("## The development clone is part of this release's provenance", readme)
        self.assertIn("Keep the clone, with each commit below on a branch, for as long as this release is\n  pinned.", readme)
        self.assertIn(sha256(self.here / "clone_commits.tsv"), readme)
        self.assertIn(f"| `{REPOS[1]}` | `{self.canine}` | clone branch canine-x, at the commit | "
                      f"`{self.commits[REPOS[1]]}` (`lens-v1.9.2`) | canine requirement 0 |", readme)
        self.assertIn(f"| `{REPOS[1]}` | development clone, `file://{self.dev}/{local(REPOS[1])}` | `{self.canine}` | "
                      f"`lens-v1.9.2`, `{self.commits[REPOS[1]]}` |", readme)
        self.assertIn(f"| `{REPOS[0]}` | GitLab, `file://{self.gitlab}/{REPOS[0]}.git` | `{self.commits[REPOS[0]]}` | "
                      f"`v1.5.2`, `{self.commits[REPOS[0]]}` |", readme)
        self.assertIn(f"git clone --quiet --no-checkout file://{self.dev}/{local(REPOS[1])} {local(REPOS[1])}", readme)
        self.assertIn(f"git -C {local(REPOS[1])} checkout --quiet --detach {self.canine}", readme)

    def test_recorded_commands_fetch_the_clone_commit_again(self):
        self.make_dev_clone()
        self.assertEqual(self.release().returncode, 0)
        readme = (self.dest / "README.md").read_text()
        block = readme.split("```bash\n", 1)[1].split("```", 1)[0]
        again = self.tmp / "again"
        again.mkdir()
        subprocess.run(["bash", "-euo", "pipefail", "-c", block], cwd=again, env=self.env, check=True)
        self.assertEqual(self.git(again / local(REPOS[1]), "rev-parse", "HEAD"), self.canine)
        self.assertEqual(self.git(again / local(REPOS[0]), "rev-parse", "HEAD"), self.commits[REPOS[0]])

    def test_a_branch_ahead_and_a_dirty_repository_not_taken_are_not_refused(self):
        self.make_dev_clone()
        (self.canine_repo / "main.nf").write_text("// canine, later\n")
        self.git(self.canine_repo, "commit", "--quiet", "-am", "later")
        later = self.git(self.canine_repo, "rev-parse", "HEAD")
        (self.dev / local(REPOS[0]) / "untracked.txt").write_text("work in progress\n")
        result = self.release()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.git(self.dest / local(REPOS[1]), "rev-parse", "HEAD"), self.canine)
        self.assertIn(f"clone branch canine-x, ahead of the commit, at {later}", (self.dest / "README.md").read_text())

    def test_a_second_branch_at_the_clone_commit_changes_no_release(self):
        """The canine-support branch of each canine repository, made for the LENS maintainer
        at its canine-lens-v1.9.2 commit (RAF-U15, D-349), adds a name in the clone. A
        release cut with it holds the same commits, files and record as one cut without it,
        and a module cloned from it as RAFT clones one is the same."""
        self.make_dev_clone()
        cuts = {}
        for name, extra in (("before", False), ("after", True)):
            if extra:
                self.git(self.canine_repo, "branch", "canine-support", "canine-x")
            self.dest = self.tmp / name / "v0.1.1"
            self.dest.parent.mkdir()
            result = self.release()
            self.assertEqual(result.returncode, 0, result.stderr)
            canine = self.dest / local(REPOS[1])
            assembled = self.tmp / f"assembled-{name}"
            subprocess.run(["git", "clone", "--quiet", "--branch=lens-v1.9.2", str(canine), str(assembled)],
                           env=self.env, check=True, capture_output=True)
            readme = (self.dest / "README.md").read_text().replace(str(self.dest), "DEST")
            cuts[name] = dict(
                head=self.git(canine, "rev-parse", "HEAD"),
                tree=self.git(canine, "rev-parse", "HEAD^{tree}"),
                branch=self.git(canine, "rev-parse", "refs/heads/lens-v1.9.2"),
                tag=self.git(canine, "rev-parse", "refs/tags/lens-v1.9.2^{commit}"),
                local_branches=self.git(canine, "for-each-ref", "--format=%(refname)", "refs/heads"),
                assembled=self.git(assembled, "rev-parse", "HEAD"),
                assembled_refs=self.git(assembled, "for-each-ref", "--format=%(refname) %(objectname)"),
                record=[l for l in readme.splitlines() if not re.search(r"\d{4}-\d\d-\d\dT\d\d:\d\d", l)])
        self.assertEqual(cuts["before"], cuts["after"])
        self.assertEqual(cuts["after"]["assembled"], self.canine)
        # The one trace of the name: a remote-tracking ref in the release's copy, which a
        # clone of that copy does not receive.
        self.assertEqual(self.git(self.dest / local(REPOS[1]), "rev-parse", "refs/remotes/origin/canine-support"),
                         self.canine)

    def test_refuses_without_the_clone_table(self):
        (self.here / "clone_commits.tsv").rename(self.tmp / "clone_commits.moved")
        self.assertRefusedBeforeCreating(self.release(), "no clone_commits.tsv beside the script")

    def test_refuses_a_commit_missing_from_the_clone(self):
        self.make_dev_clone()
        self.write_clone_table([(REPOS[1], "1" * 40, "canine-x", "missing")])
        self.assertRefusedBeforeCreating(self.release(), f"commit {'1' * 40} is missing from the development clone")

    def test_refuses_a_branch_name_or_short_sha_in_place_of_a_commit(self):
        self.make_dev_clone()
        for named in ("canine-x", self.canine[:7]):
            self.write_clone_table([(REPOS[1], named, "canine-x", "by name")])
            self.assertRefusedBeforeCreating(self.release(), f"'{named}' is not a full commit SHA")

    def test_refuses_a_modified_file_in_a_repository_it_takes(self):
        self.make_dev_clone()
        (self.canine_repo / "main.nf").write_text("// canine, not committed\n")
        self.assertRefusedBeforeCreating(self.release(), "is not clean; a release is not cut while")

    def test_refuses_an_untracked_file_in_a_repository_it_takes(self):
        self.make_dev_clone()
        (self.canine_repo / "new.nf").write_text("// not committed\n")
        self.assertRefusedBeforeCreating(self.release(), "is not clean; a release is not cut while")

    def test_refuses_a_repository_named_twice(self):
        self.make_dev_clone()
        row = (REPOS[1], self.canine, "canine-x", "twice")
        self.write_clone_table([row, row])
        self.assertRefusedBeforeCreating(self.release(), f"clone_commits.tsv names {REPOS[1]} twice")

    def test_refuses_a_repository_the_table_does_not_name(self):
        self.make_dev_clone()
        self.write_clone_table([(f"{GROUP}/modules/tools/zzz", self.canine, "canine-x", "no row")])
        self.assertRefusedBeforeCreating(self.release(), "is not in the fork-point table")

    def test_refuses_a_commit_not_on_the_named_branch(self):
        self.make_dev_clone()
        self.git(self.canine_repo, "checkout", "--quiet", "-b", "other", self.commits[REPOS[1]])
        self.write_clone_table([(REPOS[1], self.canine, "other", "wrong branch")])
        self.assertRefusedBeforeCreating(self.release(), "is not on branch other")

    def test_refuses_a_branch_the_clone_does_not_have(self):
        self.make_dev_clone()
        self.write_clone_table([(REPOS[1], self.canine, "absent", "no branch")])
        self.assertRefusedBeforeCreating(self.release(), "has no branch absent")

    def test_refuses_a_commit_not_built_on_the_fork_point(self):
        self.make_dev_clone()
        self.git(self.canine_repo, "checkout", "--quiet", "--orphan", "unrelated")
        self.git(self.canine_repo, "commit", "--quiet", "-m", "unrelated")
        unrelated = self.git(self.canine_repo, "rev-parse", "HEAD")
        self.write_clone_table([(REPOS[1], unrelated, "unrelated", "unrelated")])
        self.assertRefusedBeforeCreating(self.release(), "does not descend from the fork-point table's commit")

    def test_refuses_clone_rows_without_a_clone_directory(self):
        self.make_dev_clone()
        env = (self.here / "dev_clone.env").read_text().splitlines()
        (self.here / "dev_clone.env").write_text(
            "\n".join(l for l in env if not l.startswith("DEV_CLONE_DIR=")) + "\n")
        self.assertRefusedBeforeCreating(self.release(), "sets no DEV_CLONE_DIR")


    # Repositories added beside the fork-point table (the Meta-Agent, 2026-10-27)

    ADDED = f"{GROUP}/modules/tools/qqq"

    def make_added_repository(self, clone_row=True, added_row=True):
        """An upstream repository the table does not name, with a branch versaraft, cloned
        into the development clone, with a change committed on canine-x there."""
        self.make_dev_clone()
        src = self.tmp / "src" / self.ADDED
        src.mkdir(parents=True)
        self.git(src, "init", "--quiet", "--initial-branch=versaraft")
        (src / "qqq.nf").write_text("// upstream\n")
        self.git(src, "add", "qqq.nf")
        self.git(src, "commit", "--quiet", "-m", "upstream")
        self.upstream = self.git(src, "rev-parse", "HEAD")
        bare = self.gitlab / f"{self.ADDED}.git"
        bare.parent.mkdir(parents=True, exist_ok=True)
        self.git(self.tmp, "clone", "--quiet", "--bare", str(src), str(bare))
        self.added_repo = self.dev / local(self.ADDED)
        self.git(self.tmp, "clone", "--quiet", str(bare), str(self.added_repo))
        self.git(self.added_repo, "checkout", "--quiet", "-b", "canine-x", self.upstream)
        (self.added_repo / "qqq.nf").write_text("// canine qqq\n")
        self.git(self.added_repo, "commit", "--quiet", "-am", "canine qqq")
        self.added_commit = self.git(self.added_repo, "rev-parse", "HEAD")
        rows = [(REPOS[1], self.canine, "canine-x", "canine requirement 0")]
        if clone_row:
            rows.append((self.ADDED, self.added_commit, "canine-x", "qqq change"))
        self.write_clone_table(rows)
        self.write_added_table([(self.ADDED, "versaraft", self.upstream, "lens-v1.9.2", "read QC")] if added_row else [])

    def write_added_table(self, rows):
        (self.here / "added_repositories.tsv").write_text(
            "repository\tupstream_branch\tupstream_commit\trelease_branch\twhy\n"
            + "".join("\t".join(r) + "\n" for r in rows))

    def test_takes_an_added_repository_from_the_clone_on_its_release_branch(self):
        self.make_added_repository()
        result = self.release()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("with 3 repositories (2 from the development clone)", result.stdout)
        added = self.dest / local(self.ADDED)
        self.assertEqual(self.git(added, "rev-parse", "HEAD"), self.added_commit)
        self.assertEqual(self.git(added, "rev-parse", "refs/heads/lens-v1.9.2"), self.added_commit)
        assembled = self.tmp / "assembled-added"
        subprocess.run(["git", "clone", "--quiet", "--branch=lens-v1.9.2", str(added), str(assembled)],
                       env=self.env, check=True, capture_output=True)
        self.assertEqual(self.git(assembled, "rev-parse", "HEAD"), self.added_commit)
        self.assertEqual(self.git(self.dest / local(REPOS[1]), "rev-parse", "HEAD"), self.canine)

    def test_the_record_names_each_added_repository_and_its_upstream(self):
        self.make_added_repository()
        self.assertEqual(self.release().returncode, 0)
        readme = (self.dest / "README.md").read_text()
        self.assertIn("## Repositories added beside the fork-point table", readme)
        self.assertIn(sha256(self.here / "added_repositories.tsv"), readme)
        self.assertIn(f"| `{self.ADDED}` | `versaraft`, `{self.upstream}` | `lens-v1.9.2`, at `{self.added_commit}` | qqq change |",
                      readme)
        self.assertIn(f"| `{self.ADDED}` | development clone, `file://{self.dev}/{local(self.ADDED)}` | `{self.added_commit}` | "
                      f"none: added beside the table, upstream `versaraft`, `{self.upstream}` |", readme)
        self.assertIn(f"`{self.upstream}` (upstream `versaraft`; not in the fork-point table)", readme)

    def test_without_the_added_table_nothing_is_added_and_the_record_says_nothing(self):
        self.make_dev_clone()
        self.assertEqual(self.release().returncode, 0)
        self.assertNotIn("added beside", (self.dest / "README.md").read_text())

    def test_refuses_an_added_repository_not_named_in_clone_commits(self):
        self.make_added_repository(clone_row=False)
        self.assertRefusedBeforeCreating(self.release(), "and clone_commits.tsv does not; an added repository comes")

    def test_refuses_an_added_repository_the_table_already_names(self):
        self.make_added_repository()
        self.write_added_table([(REPOS[1], "versaraft", self.upstream, "lens-v1.9.2", "twice")])
        self.assertRefusedBeforeCreating(self.release(), "is already in the fork-point table")

    def test_refuses_an_upstream_commit_not_on_the_upstream_branch(self):
        self.make_added_repository()
        self.write_added_table([(self.ADDED, "versaraft", self.added_commit, "lens-v1.9.2", "clone commit")])
        self.assertRefusedBeforeCreating(self.release(), f"the upstream commit {self.added_commit} is not on origin/versaraft")

    def test_refuses_an_upstream_branch_the_clone_does_not_track(self):
        self.make_added_repository()
        self.write_added_table([(self.ADDED, "absent", self.upstream, "lens-v1.9.2", "no branch")])
        self.assertRefusedBeforeCreating(self.release(), "has no remote-tracking branch origin/absent")

    def test_refuses_a_clone_commit_not_built_on_the_upstream_commit(self):
        self.make_added_repository()
        self.git(self.added_repo, "checkout", "--quiet", "--orphan", "unrelated")
        self.git(self.added_repo, "commit", "--quiet", "-m", "unrelated")
        unrelated = self.git(self.added_repo, "rev-parse", "HEAD")
        self.write_clone_table([(REPOS[1], self.canine, "canine-x", "canine requirement 0"),
                                (self.ADDED, unrelated, "unrelated", "unrelated")])
        self.assertRefusedBeforeCreating(self.release(), "does not descend from the upstream commit")

if __name__ == "__main__":
    unittest.main()
