"""Tests for build_star_index.sbatch and tools/import_star_index.py.

The job script runs with bash (its #SBATCH lines are comments) inside a stand-in setup and
reference root, with the STAR_INDEX_* variables pointing it at small stand-in files and a stand-in
image whose SHA-256 is pinned for the test. This image has no apptainer or STAR, so a stand-in
`apptainer` is first on PATH: its `STAR --version` prints a version, and its genomeGenerate writes
the files a STAR index holds, chrNameLength.txt from the FASTA it is given, and Log.out both in the
working directory and in the index, as STAR 2.7.10a does. As in test_build_lens_bundle_2.py, a
stand-in `sha256sum` that accepts only `sha256sum FILE...` is first on PATH, since the host's is
GNU and this image's is uutils. What is tested is what the script refuses, runs, removes, checks
and records, and what the import refuses and writes; whether the real STAR behaves so is shown
only by the host job.
"""

import contextlib
import hashlib
import io
import os
import shutil
import stat
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import yaml

SETUP = Path(__file__).resolve().parents[1]
SCRIPT = SETUP / "projects" / "Hess_DH82_Neoantigen_2026" / "star_index" / "build_star_index.sbatch"
sys.path.insert(0, str(SETUP / "tools"))
import import_star_index  # noqa: E402

GENOME_REL = "canis_lupus_familiaris/ROS_Cfam_1.0/index/rsamtools-2.22.0/Canis_lupus_familiaris.ROS_Cfam_1.0.dna.toplevel.fa"
FASTA = ">1 dna:chromosome\nACGTACGTAC\nGT\n>X dna:chromosome\nACGTA\n>JAAHUQ010000001.1 dna:scaffold\nAC\n"
FAI = "1\t12\t17\t10\t11\nX\t5\t44\t5\t6\nJAAHUQ010000001.1\t2\t80\t2\t3\n"
STORE_INDEX = Path("/references/bin/build_index.py")

FAKE_SHA256SUM = """#!/usr/bin/env python3
import hashlib, sys
for arg in sys.argv[1:]:
    if arg.startswith("-"):
        sys.exit(f"sha256sum stand-in: option {arg!r} is not relied on, since GNU and uutils differ")
for arg in sys.argv[1:]:
    with open(arg, "rb") as fo:
        print(f"{hashlib.sha256(fo.read()).hexdigest()}  {arg}")
"""

FAKE_APPTAINER = r'''#!/usr/bin/env python3
import os, sys
with open(os.environ["FAKE_LOG"], "a") as fo:
    fo.write(" ".join(sys.argv[1:]) + "\n")
args = sys.argv[1:]
if args == ["--version"]:
    print("apptainer version 0.0-stand-in")
    sys.exit(0)
assert args[0] == "exec", args
assert "--containall" in args and "--cleanenv" in args, args
i, pwd = 1, None
while args[i].startswith("--"):
    if args[i] in ("--bind", "--pwd"):
        if args[i] == "--pwd":
            pwd = args[i + 1]
        i += 2
    else:
        i += 1
img, cmd = os.path.basename(args[i]), args[i + 1:]
assert img == "star.img", img
if pwd:
    os.chdir(pwd)
if cmd == ["STAR", "--version"]:
    print(os.environ.get("FAKE_STAR_VERSION", "2.7.10a"))
elif cmd[:3] == ["STAR", "--runMode", "genomeGenerate"]:
    if os.environ.get("FAKE_STAR_FAIL"):
        sys.exit(102)
    d = cmd[cmd.index("--genomeDir") + 1]
    fa = cmd[cmd.index("--genomeFastaFiles") + 1]
    assert d == "index_files" and os.path.isdir(d), d
    assert os.path.islink(fa) and "/" not in fa, fa
    assert cmd[cmd.index("--runThreadN") + 1] == os.environ["EXPECT_THREADS"]
    names = []
    for line in open(fa):
        if line.startswith(">"):
            names.append([line[1:].split()[0], 0])
        else:
            names[-1][1] += len(line.strip())
    if os.environ.get("FAKE_DROP_LAST"):
        names = names[:-1]
    for n in ("Genome", "SA", "SAindex"):
        open(os.path.join(d, n), "w").write(n * 50)
    open(os.path.join(d, "chrName.txt"), "w").writelines(f"{n}\n" for n, _ in names)
    open(os.path.join(d, "chrLength.txt"), "w").writelines(f"{l}\n" for _, l in names)
    open(os.path.join(d, "chrStart.txt"), "w").write("0\n262144\n")
    open(os.path.join(d, "chrNameLength.txt"), "w").writelines(f"{n}\t{l}\n" for n, l in names)
    open(os.path.join(d, "genomeParameters.txt"), "w").write(
        "### STAR   --runMode genomeGenerate\nversionGenome\t2.7.4a\n")
    if os.environ.get("FAKE_EMPTY_SA"):
        open(os.path.join(d, "SA"), "w").close()
    open("Log.out", "w").write("log\n")
    open(os.path.join(d, "Log.out"), "w").write("log\n")
    print("genome generated")
else:
    sys.exit(f"stand-in apptainer: unexpected command {cmd}")
'''


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


class _Fixture(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        root = Path(self.tmp.name)
        self.setup = root / "setup"
        (self.setup / ".staging").mkdir(parents=True)
        self.refs = root / "refs"
        self.genome = self.refs / GENOME_REL
        self.genome.parent.mkdir(parents=True)
        self.genome.write_text(FASTA)
        Path(str(self.genome) + ".fai").write_text(FAI)
        (self.refs / "bin").mkdir()
        if STORE_INDEX.is_file():
            shutil.copy(STORE_INDEX, self.refs / "bin" / "build_index.py")
        self.image = root / "imgs" / "quay.io-biocontainers-star-2.7.10a--h9ee0642_0.img"
        self.image.parent.mkdir()
        self.image.write_text("stand-in image\n")
        self.bin = root / "bin"
        self.bin.mkdir()
        for name, text in (("apptainer", FAKE_APPTAINER), ("sha256sum", FAKE_SHA256SUM)):
            (self.bin / name).write_text(text)
            (self.bin / name).chmod(0o755)
        self.log = root / "apptainer.log"
        self.staging = self.setup / ".staging" / "index-star-2.7.10a"

    def tearDown(self):
        for p in Path(self.tmp.name).rglob("*"):
            if p.is_dir() and not p.is_symlink():
                p.chmod(0o755)
        self.tmp.cleanup()

    def run_job(self, **extra):
        env = {
            "PATH": f"{self.bin}:{os.environ['PATH']}",
            "HOME": self.tmp.name,
            "FAKE_LOG": str(self.log),
            "STAR_INDEX_SETUP": str(self.setup),
            "STAR_INDEX_REFS": str(self.refs),
            "STAR_INDEX_IMAGE": str(self.image),
            "STAR_INDEX_GENOME_SHA256": sha256(self.genome),
            "STAR_INDEX_IMAGE_SHA256": sha256(self.image),
            "SLURM_CPUS_PER_TASK": "16",
            "EXPECT_THREADS": "16",
            "SLURM_JOB_ID": "777",
        }
        env.update(extra)
        return subprocess.run(["bash", str(SCRIPT)], env=env, capture_output=True, text=True,
                              cwd=self.tmp.name)


class TestBuildJob(_Fixture):
    def test_stages_index_without_log_out_and_records_it(self):
        r = self.run_job()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn(f"star index: staged {self.staging}: 8 files", r.stdout)
        self.assertIn("3 sequences match the genome's .fai", r.stdout)
        idx = self.staging / "index_files"
        self.assertFalse((idx / "Log.out").exists())
        self.assertTrue((self.staging / "logs" / "star_Log.out").is_file())
        self.assertFalse((self.staging / "Canis_lupus_familiaris.ROS_Cfam_1.0.dna.toplevel.fa").exists())
        self.assertFalse(Path(str(self.staging) + ".incomplete").exists())
        sums = dict(reversed(line.split("  ", 1)) for line in (self.staging / "files.sha256").read_text().splitlines())
        self.assertEqual(sorted(sums), sorted("index_files/" + n for n in import_star_index.EXPECTED))
        for name, digest in sums.items():
            self.assertEqual(sha256(self.staging / name), digest)
        readme = (self.staging / "README.md").read_text()
        self.assertIn("--genomeDir index_files --genomeFastaFiles 'Canis_lupus_familiaris.ROS_Cfam_1.0.dna.toplevel.fa' --runThreadN 16", readme)
        self.assertIn("rm -f index_files/Log.out", readme)
        self.assertIn(f"| `quay.io/biocontainers/star:2.7.10a--h9ee0642_0` | `{self.image}` | `{sha256(self.image)}` | STAR 2.7.10a |", readme)
        self.assertIn("slurm_job_id: 777", (self.staging / "job.txt").read_text())
        self.assertIn(f"--bind {self.refs}:{self.refs}:ro", self.log.read_text())

    def test_refuses_existing_staging_and_changes_nothing(self):
        self.staging.mkdir()
        (self.staging / "keep").write_text("x")
        r = self.run_job()
        self.assertEqual(r.returncode, 2)
        self.assertIn("already exists", r.stderr)
        self.assertEqual(os.listdir(self.staging), ["keep"])
        self.assertFalse(self.log.exists())

    def test_refuses_leftover_incomplete(self):
        Path(str(self.staging) + ".incomplete").mkdir()
        r = self.run_job()
        self.assertEqual(r.returncode, 2)
        self.assertIn("left from a run that failed", r.stderr)

    def test_refuses_genome_of_another_checksum(self):
        r = self.run_job(STAR_INDEX_GENOME_SHA256="0" * 64)
        self.assertEqual(r.returncode, 2)
        self.assertIn("as its BUILD.yaml records", r.stderr)
        self.assertFalse(Path(str(self.staging) + ".incomplete").exists())

    def test_refuses_image_of_another_checksum(self):
        r = self.run_job(STAR_INDEX_IMAGE_SHA256="0" * 64)
        self.assertEqual(r.returncode, 2)
        self.assertIn(f"not {'0' * 64}", r.stderr)
        self.assertNotIn("genomeGenerate", self.log.read_text() if self.log.exists() else "")

    def test_refuses_another_star_version(self):
        r = self.run_job(FAKE_STAR_VERSION="2.7.11b")
        self.assertEqual(r.returncode, 2)
        self.assertIn("reports STAR '2.7.11b', not 2.7.10a", r.stderr)

    def test_star_failure_leaves_incomplete_for_inspection(self):
        r = self.run_job(FAKE_STAR_FAIL="1")
        self.assertEqual(r.returncode, 2)
        self.assertIn("this command failed", r.stderr)
        self.assertTrue(Path(str(self.staging) + ".incomplete").is_dir())
        self.assertFalse(self.staging.exists())

    def test_refuses_index_whose_sequences_differ_from_fai(self):
        r = self.run_job(FAKE_DROP_LAST="1")
        self.assertEqual(r.returncode, 2)
        self.assertIn("does not hold the names and lengths", r.stderr)
        self.assertFalse(self.staging.exists())

    def test_refuses_empty_index_file(self):
        r = self.run_job(FAKE_EMPTY_SA="1")
        self.assertEqual(r.returncode, 2)
        self.assertIn("index_files/SA is missing or empty", r.stderr)

    def test_threads_follow_slurm_allocation(self):
        r = self.run_job(SLURM_CPUS_PER_TASK="4", EXPECT_THREADS="4")
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_script_writes_its_host_paths_and_resources(self):
        text = SCRIPT.read_text()
        for line in ("#SBATCH --cpus-per-task=16", "#SBATCH --mem=48g", "#SBATCH --time=4:00:00",
                     "#SBATCH --output=/proj/bgvincentlab/users/dbortone/raft_assistant_agent/.staging/"):
            self.assertIn(line, text)
        self.assertIn("40add5042149ff612c6fbbb512227e82555fe8d50d58b98d5c09ccce696e114f", text)
        self.assertIn(import_star_index.IMAGE_SHA256, text)
        self.assertNotIn(chr(0x2014), text)


@unittest.skipUnless(STORE_INDEX.is_file(), "needs the store's build_index.py")
class TestImport(_Fixture):
    def setUp(self):
        super().setUp()
        r = self.run_job()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.orig = (import_star_index.PARENT_SHA256, import_star_index.IMAGE_SHA256)
        import_star_index.PARENT_SHA256 = sha256(self.genome)
        import_star_index.IMAGE_SHA256 = sha256(self.image)
        self.target = self.refs / import_star_index.BUILD_REL

    def tearDown(self):
        import_star_index.PARENT_SHA256, import_star_index.IMAGE_SHA256 = self.orig
        super().tearDown()

    def run_import(self, refusal=None):
        err = io.StringIO()
        with contextlib.redirect_stderr(err), contextlib.redirect_stdout(io.StringIO()):
            code = import_star_index.main(["--staging", str(self.staging), "--store", str(self.refs),
                                           "--date", "2026-10-20"])
        if refusal is not None:
            self.assertIn(refusal, err.getvalue())
        return code

    def test_imports_with_link_record_index_and_read_only(self):
        self.assertEqual(self.run_import(), 0)
        link = self.target / "Canis_lupus_familiaris.ROS_Cfam_1.0.dna.toplevel.fa"
        self.assertEqual(os.readlink(link), "../rsamtools-2.22.0/Canis_lupus_familiaris.ROS_Cfam_1.0.dna.toplevel.fa")
        self.assertEqual(link.read_text(), FASTA)
        rec = yaml.safe_load((self.target / "BUILD.yaml").read_text())
        self.assertEqual((rec["kind"], rec["source"], rec["version"]), ("index", "star", "2.7.10a"))
        self.assertEqual(rec["parent"]["sha256"], sha256(self.genome))
        self.assertEqual(len(rec["files"]), 8)
        self.assertEqual(rec["total_size_bytes"], sum(f["size_bytes"] for f in rec["files"]))
        self.assertEqual(rec["job"]["slurm_job_id"], "777")
        self.assertIn("--runThreadN 16", rec["commands"])
        for f in rec["files"]:
            self.assertEqual(sha256(self.target / f["name"]), f["sha256"])
            self.assertFalse(os.stat(self.target / f["name"]).st_mode & 0o222)
        self.assertFalse(os.stat(self.target / "index_files").st_mode & 0o222)
        self.assertFalse(os.stat(self.target).st_mode & 0o222)
        index = (self.refs / "index.tsv").read_text()
        self.assertIn("canis_lupus_familiaris/ROS_Cfam_1.0/index/star-2.7.10a\t", index)
        check = subprocess.run([sys.executable, str(self.refs / "bin" / "build_index.py"), "--root",
                                str(self.refs), "--check"], capture_output=True, text=True)
        self.assertEqual(check.returncode, 0, check.stdout + check.stderr)
        self.assertNotIn(chr(0x2014), (self.target / "BUILD.yaml").read_text() + (self.target / "README.md").read_text())

    def test_refuses_when_build_exists(self):
        self.target.mkdir(parents=True)
        self.assertEqual(self.run_import("exists already"), 1)
        self.assertEqual(os.listdir(self.target), [])

    def test_refuses_changed_staged_file(self):
        (self.staging / "index_files" / "SA").write_text("changed")
        self.assertEqual(self.run_import("index_files/SA has SHA-256"), 1)
        self.assertFalse(self.target.exists())

    def test_refuses_log_out_in_index(self):
        (self.staging / "index_files" / "Log.out").write_text("log\n")
        self.assertEqual(self.run_import("Log.out"), 1)
        self.assertFalse(self.target.exists())

    def test_refuses_sequences_that_differ_from_fai(self):
        fai = Path(str(self.genome) + ".fai")
        fai.write_text(FAI.replace("X\t5", "X\t6"))
        self.assertEqual(self.run_import("does not hold the names and lengths"), 1)
        self.assertFalse(self.target.exists())

    def test_refuses_parent_of_another_checksum(self):
        import_star_index.PARENT_SHA256 = "0" * 64
        self.assertEqual(self.run_import("not " + "0" * 64), 1)
        self.assertFalse(self.target.exists())

    def test_refuses_unfinished_staging(self):
        (self.staging / "job.txt").rename(self.staging / "job.txt.away")
        self.assertEqual(self.run_import("has no job.txt"), 1)
        self.assertFalse(self.target.exists())


if __name__ == "__main__":
    unittest.main()
