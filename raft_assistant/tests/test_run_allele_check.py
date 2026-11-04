"""Tests for the allele check's host scripts in projects/Hess_DH82_Neoantigen_2026/allele_check/:
pull_image.sh (step 1), run_allele_check.sh (step 2) and allele_check.sbatch, which runs both.

The scripts run on a temporary copy of the setup with its own allele_check.env, a fake model
directory and a stand-in `apptainer` whose `build` writes a small file and whose `exec` writes
only versions.tsv. Nothing here fetches an image or runs MHCflurry; what is tested is what the
scripts refuse, create and record, including when they are ended by a signal.

The script runs on the host, whose `sha256sum` is GNU coreutils; this image's is uutils. The
two disagree on `sha256sum --check` of a list with blank lines (2026-10-08), so these tests
put a stand-in `sha256sum` first on PATH that accepts only `sha256sum FILE...`, the one form
both implementations treat the same way. A script that relies on any other form fails here.
The same holds for `df`: the stand-in accepts only `df -P -k DIR`.
"""

import hashlib
import os
import shutil
import signal
import stat
import subprocess
import time
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

SETUP = Path(__file__).resolve().parents[1]
CHECK_DIR = SETUP / "projects" / "Hess_DH82_Neoantigen_2026" / "allele_check"

IMAGE = "docker://spvensko/mhcflurry@sha256:" + "a" * 64

FAKE_APPTAINER = """#!/usr/bin/env bash
# Stand-in. build: log its arguments and environment, write the image file.
# exec: log its arguments, find the directory bound at /out and write the version table there.
# FAKE_APPTAINER_HANG=1 makes either one wait, as a long pull or prediction does.
if [[ "${1:-}" == --version ]]; then echo "apptainer version test"; exit 0; fi
if [[ "${1:-}" == build && "${2:-}" == --help ]]; then
  [[ -n "${FAKE_APPTAINER_NO_SQUASH_ARGS:-}" ]] || echo "  --mksquashfs-args string"
  exit 0
fi
if [[ -n "${FAKE_APPTAINER_HANG:-}" ]]; then
  : >"$FAKE_APPTAINER_LOG.started"
  exec sleep 30
fi
if [[ "${1:-}" == build ]]; then
  [[ -n "${FAKE_APPTAINER_FAIL:-}" ]] && { echo "FATAL: no space left on device"; exit 255; }
  { printf 'build'; printf ' [%s]' "${@:2}"; echo
    echo "APPTAINER_CACHEDIR=$APPTAINER_CACHEDIR"; echo "APPTAINER_TMPDIR=$APPTAINER_TMPDIR"
  } >>"$FAKE_APPTAINER_LOG"
  echo "image built from ${@: -1}" >"${@: -2:1}"
  exit 0
fi
echo "exec [$*]" >>"$FAKE_APPTAINER_LOG"
[[ -n "${FAKE_APPTAINER_EXEC_STATUS:-}" ]] && exit "$FAKE_APPTAINER_EXEC_STATUS"
out=""
while (( $# )); do
  if [[ "$1" == --bind && "${2:-}" == *:/out ]]; then out="${2%:/out}"; fi
  shift
done
mkdir -p "$out/result"
printf 'package\\tversion\\nmhcflurry\\t2.1.1\\n' >"$out/result/versions.tsv"
"""

# Stand-in: hash each FILE as both implementations print it; refuse every option.
FAKE_SHA256SUM = """#!/usr/bin/env python3
import hashlib, sys
for arg in sys.argv[1:]:
    if arg.startswith("-"):
        sys.exit(f"sha256sum stand-in: option {arg!r} is not relied on, since GNU and uutils differ")
for arg in sys.argv[1:]:
    with open(arg, "rb") as fo:
        print(f"{hashlib.sha256(fo.read()).hexdigest()}  {arg}")
"""

# Stand-in: `df -P -k DIR` only, reporting FAKE_DF_AVAIL_KB free (default 100 GB).
FAKE_DF = """#!/usr/bin/env bash
if [[ $# -ne 3 || "$1" != -P || "$2" != -k ]]; then
  echo "df stand-in: only 'df -P -k DIR' is relied on, got: $*" >&2; exit 64
fi
[[ -d "$3" ]] || { echo "df: $3: No such file or directory" >&2; exit 1; }
echo "Filesystem 1024-blocks Used Available Capacity Mounted on"
echo "fake 999999999 1 ${FAKE_DF_AVAIL_KB:-104857600} 1% /"
"""


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


class RunAlleleCheckTest(unittest.TestCase):
    def setUp(self):
        self._tmp = TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        setup = self.tmp / "setup"
        self.check = setup / "projects" / "P" / "allele_check"
        (self.check / "versions").mkdir(parents=True)
        self.setup = setup
        for name in ("run_allele_check.sh", "pull_image.sh", "image_sif.sh", "allele_check.sbatch"):
            shutil.copy(CHECK_DIR / name, self.check)
        # The real version file with a test image, so nothing here names a real pull.
        version_env = (CHECK_DIR / "versions" / "lens-v1.9.2.env").read_text()
        real_image = "docker://spvensko/mhcflurry@sha256:958ab01e15c5648e8c4c8667ad483b6ec528122f6ffcef1a3e49bda95e9a279b"
        self.assertIn(real_image, version_env)
        (self.check / "versions" / "lens-v1.9.2.env").write_text(version_env.replace(real_image, IMAGE))
        self.apptainer_root = self.tmp / "apptainer"
        self.apptainer_root.mkdir()
        self.sif = self.apptainer_root / "images" / f"mhcflurry_{'a' * 64}.sif"
        self.apptainer_log = self.tmp / "apptainer.log"
        (setup / "tools").mkdir()
        (setup / "tools" / "mhcflurry_allele_check.py").write_text("# stand-in\n")

        self.models = self.tmp / "models"
        (self.models / "affinity_predictor").mkdir(parents=True)
        (self.models / "info.txt").write_text("models\n")
        (self.models / "affinity_predictor" / "manifest.csv").write_text("model_name\n")
        self.peptides = self.tmp / "peptides.txt"
        self.peptides.write_text("SIINFEKLL\nYLQPRTFLL\n")
        (self.tmp / "run").mkdir()
        self.out_root = self.tmp / "run" / "allele_checks"

        bindir = self.tmp / "bin"
        bindir.mkdir()
        (bindir / "apptainer").write_text(FAKE_APPTAINER)
        (bindir / "apptainer").chmod(0o755)
        (bindir / "sha256sum").write_text(FAKE_SHA256SUM)
        (bindir / "sha256sum").chmod(0o755)
        (bindir / "df").write_text(FAKE_DF)
        (bindir / "df").chmod(0o755)
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("SLURM_")}
        self.env.update(PATH=f"{bindir}:{os.environ['PATH']}", FAKE_APPTAINER_LOG=str(self.apptainer_log))

    def tearDown(self):
        # Each check's directory is made read-only; give write back so it can be removed.
        for root, dirs, files in os.walk(self.tmp):
            for name in dirs + files:
                path = Path(root) / name
                if not path.is_symlink():
                    path.chmod(path.stat().st_mode | stat.S_IWUSR)
        self._tmp.cleanup()

    def write_env(self, peptides_sha256=None, out_root=None, pins=None, apptainer_root=None):
        # As in allele_check.env, the pin block's first and last lines are empty.
        if pins is None:
            pins = "\n".join(f"{sha256(self.models / name)}  {name}"
                             for name in ("info.txt", "affinity_predictor/manifest.csv"))
        (self.check / "allele_check.env").write_text(
            f'ALLELE_CHECK_PEPTIDES="{self.peptides}"\n'
            f'ALLELE_CHECK_PEPTIDES_SHA256="{peptides_sha256 or sha256(self.peptides)}"\n'
            f'MHCFLURRY_MODELS_DIR="{self.models}"\n'
            f'ALLELE_CHECK_OUT_ROOT="{out_root or self.out_root}"\n'
            f'MHCFLURRY_MODEL_PINS="\n{pins}\n"\n'
            'ALLELE_CHECK_ALLELES=("a=DLA-88*508:01")\n'
            f'ALLELE_CHECK_APPTAINER_ROOT="{apptainer_root or self.apptainer_root}"\n'
            'ALLELE_CHECK_APPTAINER_CACHEDIR="$ALLELE_CHECK_APPTAINER_ROOT/cache"\n'
            'ALLELE_CHECK_APPTAINER_TMPDIR="$ALLELE_CHECK_APPTAINER_ROOT/tmp"\n'
            'ALLELE_CHECK_IMAGE_DIR="$ALLELE_CHECK_APPTAINER_ROOT/images"\n'
            'ALLELE_CHECK_MIN_FREE_GB_CACHE=4\n'
            'ALLELE_CHECK_MIN_FREE_GB_TMP=10\n'
            'ALLELE_CHECK_MIN_FREE_GB_IMAGES=4\n'
            'ALLELE_CHECK_SQUASHFS_MEM="4G"\n'
        )

    def run_pull(self, **extra_env):
        return subprocess.run(["bash", str(self.check / "pull_image.sh")],
                              env=dict(self.env, **extra_env), capture_output=True, text=True)

    def pulled(self):
        """Build the stand-in image, as step 1 does."""
        result = self.run_pull()
        self.assertEqual(result.returncode, 0, result.stderr)

    def wait_for(self, path):
        for _ in range(200):
            if path.exists():
                return
            time.sleep(0.05)
        self.fail(f"{path} never appeared")

    def run_until_hung_then_term(self, script):
        proc = subprocess.Popen(["bash", str(self.check / script)],
                                env=dict(self.env, FAKE_APPTAINER_HANG="1"),
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.wait_for(Path(f"{self.apptainer_log}.started"))
        proc.send_signal(signal.SIGTERM)
        proc.communicate(timeout=20)
        return proc.returncode

    def pull_record(self):
        (path,) = self.sif.parent.glob("*.pull_*.record.tsv")
        rows = path.read_text().splitlines()[1:]
        return dict(row.split("\t", 1) for row in rows if not row.startswith("free_kb_at_start\t"))

    def run_check(self):
        return subprocess.run(["bash", str(self.check / "run_allele_check.sh")],
                              env=self.env, capture_output=True, text=True)

    def record(self):
        (run_dir,) = self.out_root.iterdir()
        rows = (run_dir / "record.tsv").read_text().splitlines()[1:]
        return dict(row.split("\t", 1) for row in rows if not row.startswith("allele\t"))

    def test_creates_output_root_and_records_verified_peptides(self):
        self.write_env()
        self.pulled()
        result = self.run_check()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(self.out_root.is_dir())
        record = self.record()
        self.assertEqual(record["peptides_sha256"], sha256(self.peptides))
        self.assertEqual(record["peptides_sha256_verified"], "TRUE")
        self.assertEqual(record["mhcflurry_version_matches"], "TRUE")

    def test_existing_output_root_is_used(self):
        self.out_root.mkdir()
        self.write_env()
        self.pulled()
        result = self.run_check()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(len(list(self.out_root.iterdir())), 1)

    def test_refuses_peptides_with_another_checksum(self):
        self.write_env(peptides_sha256="0" * 64)
        result = self.run_check()
        self.assertEqual(result.returncode, 2)
        self.assertIn("SHA-256", result.stderr)
        self.assertFalse(self.out_root.exists())

    def test_refuses_output_root_whose_parent_is_missing(self):
        root = self.tmp / "missing" / "allele_checks"
        self.write_env(out_root=root)
        result = self.run_check()
        self.assertEqual(result.returncode, 2)
        self.assertFalse((self.tmp / "missing").exists())

    def test_refuses_while_a_value_is_empty(self):
        self.write_env()
        env_file = self.check / "allele_check.env"
        env_file.write_text(env_file.read_text().replace(
            f'ALLELE_CHECK_PEPTIDES_SHA256="{sha256(self.peptides)}"',
            'ALLELE_CHECK_PEPTIDES_SHA256=""'))
        result = self.run_check()
        self.assertEqual(result.returncode, 2)
        self.assertIn("ALLELE_CHECK_PEPTIDES_SHA256", result.stderr)

    def test_accepts_pin_block_with_blank_lines_and_records_it_verified(self):
        self.write_env()
        self.pulled()
        result = self.run_check()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.record()["models_pins_verified"], "TRUE")

    def test_refuses_model_file_with_another_checksum(self):
        self.write_env()
        (self.models / "affinity_predictor" / "manifest.csv").write_text("changed\n")
        result = self.run_check()
        self.assertEqual(result.returncode, 2)
        self.assertIn("affinity_predictor/manifest.csv has SHA-256", result.stderr)
        self.assertFalse(self.out_root.exists())

    def test_refuses_missing_model_file(self):
        self.write_env()
        (self.models / "info.txt").rename(self.tmp / "info.txt.moved")
        result = self.run_check()
        self.assertEqual(result.returncode, 2)
        self.assertIn("no info.txt", result.stderr)
        self.assertFalse(self.out_root.exists())

    def test_refuses_pin_block_that_names_no_file(self):
        self.write_env(pins="")
        result = self.run_check()
        self.assertEqual(result.returncode, 2)
        self.assertIn("names no file", result.stderr)
        self.assertFalse(self.out_root.exists())

    # Step 2 runs only the pulled image, after verifying it.

    def test_refuses_when_image_not_pulled(self):
        self.write_env()
        result = self.run_check()
        self.assertEqual(result.returncode, 2)
        self.assertIn("run pull_image.sh lens-v1.9.2 first", result.stderr)
        self.assertFalse(self.out_root.exists())

    def test_refuses_pulled_image_with_another_checksum(self):
        self.write_env()
        self.pulled()
        self.sif.write_text("changed\n")
        result = self.run_check()
        self.assertEqual(result.returncode, 2)
        self.assertIn("record.tsv says", result.stderr)
        self.assertFalse(self.out_root.exists())

    def test_runs_the_sif_and_records_it_and_its_pull(self):
        self.write_env()
        self.pulled()
        result = self.run_check()
        self.assertEqual(result.returncode, 0, result.stderr)
        record = self.record()
        self.assertEqual(record["image_sif"], str(self.sif))
        self.assertEqual(record["image_sif_sha256"], sha256(self.sif))
        self.assertEqual(record["exit_status"], "0")
        self.assertEqual(record["ended_by"], "exit")
        self.assertIn("ended_at", record)
        self.assertEqual(record["slurm_job_id"], "none")
        (run_dir,) = self.out_root.iterdir()
        self.assertEqual((run_dir / "image_pull_record.tsv").read_text(),
                         Path(f"{self.sif}.record.tsv").read_text())
        execs = [l for l in self.apptainer_log.read_text().splitlines() if l.startswith("exec")]
        self.assertEqual(len(execs), 1)
        self.assertIn(str(self.sif), execs[0])
        self.assertNotIn("docker://", execs[0])

    def test_failed_container_is_recorded_and_directory_made_read_only(self):
        self.write_env()
        self.pulled()
        self.env["FAKE_APPTAINER_EXEC_STATUS"] = "7"
        result = self.run_check()
        self.assertEqual(result.returncode, 7)
        record = self.record()
        self.assertEqual(record["container_exit_status"], "7")
        self.assertEqual(record["exit_status"], "7")
        (run_dir,) = self.out_root.iterdir()
        self.assertFalse(os.access(run_dir, os.W_OK))

    def test_sigterm_during_container_records_the_end(self):
        self.write_env()
        self.pulled()
        self.assertEqual(self.run_until_hung_then_term("run_allele_check.sh"), 143)
        record = self.record()
        self.assertIn("container_started_at", record)
        self.assertEqual(record["ended_by"], "signal TERM")
        self.assertEqual(record["exit_status"], "143")
        self.assertIn("ended_at", record)
        (run_dir,) = self.out_root.iterdir()
        self.assertFalse(os.access(run_dir, os.W_OK))

    # Step 1, pull_image.sh.

    def test_pull_builds_sif_with_set_cache_tmp_and_squashfs_cap(self):
        self.write_env()
        result = self.run_pull()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(self.sif.is_file())
        self.assertFalse(Path(f"{self.sif}.partial").exists())
        log = self.apptainer_log.read_text()
        self.assertIn(f"APPTAINER_CACHEDIR={self.apptainer_root}/cache", log)
        self.assertIn(f"APPTAINER_TMPDIR={self.apptainer_root}/tmp", log)
        self.assertIn("[--mksquashfs-args] [-mem 4G -processors ", log)
        self.assertIn(f"[{self.sif}.partial] [{IMAGE}]", log)
        record = self.pull_record()
        self.assertEqual(record["sif_sha256"], sha256(self.sif))
        self.assertEqual(record["exit_status"], "0")
        (attempt,) = self.sif.parent.glob("*.pull_*.record.tsv")
        self.assertEqual(Path(f"{self.sif}.record.tsv").read_text(), attempt.read_text())

    def test_pull_passes_slurm_cpus_to_mksquashfs_and_records_the_job(self):
        self.write_env()
        result = self.run_pull(SLURM_CPUS_PER_TASK="4", SLURM_JOB_ID="123")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("[-mem 4G -processors 4]", self.apptainer_log.read_text())
        self.assertEqual(self.pull_record()["slurm_job_id"], "123")

    def test_pull_without_squashfs_args_records_no_cap(self):
        self.write_env()
        result = self.run_pull(FAKE_APPTAINER_NO_SQUASH_ARGS="1")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn("--mksquashfs-args", self.apptainer_log.read_text())
        self.assertTrue(self.pull_record()["mksquashfs_args"].startswith("none"))

    def test_second_pull_verifies_and_builds_nothing(self):
        self.write_env()
        self.pulled()
        self.apptainer_log.rename(self.tmp / "first_pull.log")
        result = self.run_pull()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("already pulled", result.stdout)
        self.assertFalse(self.apptainer_log.exists())

    def test_pull_refuses_changed_sif(self):
        self.write_env()
        self.pulled()
        self.sif.write_text("changed\n")
        result = self.run_pull()
        self.assertEqual(result.returncode, 2)
        self.assertIn("move both aside", result.stderr)

    def test_pull_refuses_when_space_is_short(self):
        self.write_env()
        result = self.run_pull(FAKE_DF_AVAIL_KB=str(5 * 1024 * 1024))
        self.assertEqual(result.returncode, 2)
        self.assertIn("tmp (", result.stderr)
        self.assertIn("10 GB needed", result.stderr)
        self.assertNotIn("cache (", result.stderr)
        self.assertFalse(self.apptainer_log.exists())
        self.assertEqual(list(self.sif.parent.iterdir()), [])

    def test_pull_refuses_missing_apptainer_root(self):
        missing = self.tmp / "no_such_root"
        self.write_env(apptainer_root=missing)
        result = self.run_pull()
        self.assertEqual(result.returncode, 2)
        self.assertIn("no directory", result.stderr)
        self.assertFalse(missing.exists())

    def test_failed_build_is_recorded_and_leaves_no_sif(self):
        self.write_env()
        result = self.run_pull(FAKE_APPTAINER_FAIL="1")
        self.assertEqual(result.returncode, 255)
        self.assertFalse(self.sif.exists())
        self.assertFalse(Path(f"{self.sif}.record.tsv").exists())
        record = self.pull_record()
        self.assertEqual(record["build_exit_status"], "255")
        self.assertEqual(record["exit_status"], "255")
        self.assertIn("ended_at", record)

    def test_sigterm_during_pull_records_the_end(self):
        self.write_env()
        self.assertEqual(self.run_until_hung_then_term("pull_image.sh"), 143)
        record = self.pull_record()
        self.assertIn("build_started_at", record)
        self.assertEqual(record["ended_by"], "signal TERM")
        self.assertEqual(record["exit_status"], "143")
        self.assertFalse(self.sif.exists())

    # allele_check.sbatch: both steps, found from the directory the job was submitted from.

    def test_batch_script_refuses_another_submit_directory(self):
        self.write_env()
        result = subprocess.run(["bash", str(self.check / "allele_check.sbatch")],
                                env=dict(self.env, SLURM_SUBMIT_DIR=str(self.tmp)),
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 2)
        self.assertIn("submit from the setup directory", result.stderr)

    def test_batch_script_runs_both_steps_and_a_retry_skips_the_pull(self):
        self.write_env()
        # The test setup's check is projects/P; the batch script names the real project.
        real = self.setup / "projects" / "Hess_DH82_Neoantigen_2026" / "allele_check"
        shutil.copytree(self.check, real)
        batch = ["bash", str(real / "allele_check.sbatch")]
        env = dict(self.env, SLURM_SUBMIT_DIR=str(self.setup))
        first = subprocess.run(batch, env=env, capture_output=True, text=True)
        self.assertEqual(first.returncode, 0, first.stderr)
        self.assertIn("image pulled", first.stdout)
        time.sleep(1.1)   # a check directory is named by its start second
        second = subprocess.run(batch, env=env, capture_output=True, text=True)
        self.assertEqual(second.returncode, 0, second.stderr)
        self.assertIn("already pulled", second.stdout)
        builds = [l for l in self.apptainer_log.read_text().splitlines() if l.startswith("build")]
        self.assertEqual(len(builds), 1)
        self.assertEqual(len(list(self.out_root.iterdir())), 2)

    def test_batch_script_states_its_resources(self):
        text = (CHECK_DIR / "allele_check.sbatch").read_text()
        for line in ("#SBATCH --cpus-per-task=4", "#SBATCH --mem=16G", "#SBATCH --time=01:00:00",
                     "#SBATCH --output=/proj/bgvincentlab/users/dbortone/analyses/"
                     "Hess_DH82_Neoantigen_2026/raft/allele_checks/slurm-%j.out"):
            self.assertIn(line, text)


if __name__ == "__main__":
    unittest.main()
