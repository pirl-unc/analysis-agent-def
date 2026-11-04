"""Whether tools/capture_run_provenance.sh keeps what a fake RAFT run writes and records what it
does not: a project with one git module clone, a workflow configuration clone, two Nextflow logs,
a history, a lineage store with a FileOutput and a WorkflowRun record, a task wrapper naming a SIF
image whose bytes an Apptainer cache entry also holds, a -c file, a reference link to a file and
one to a directory, and an outputs/ holding one real file, one link into work/ and one link to a
directory in work/. The script must leave the project unchanged. The checksums are computed by
tools/provenance_hashes.py, which the script calls; the tests run it under the v0.1.4 release's
Python 3.9 where that is readable, as the host does, and under the image's python3 otherwise.
Run: python3 -m unittest discover -s tests
"""
import hashlib
import json
import os
import pathlib
import struct
import subprocess
import tempfile
import unittest

REPO = pathlib.Path(__file__).resolve().parents[1]
SCRIPT = REPO / "tools" / "capture_run_provenance.sh"
# Scratch lives outside the tests' folder, which is read-only where the shared code is
# installed (/agent_lib/tests); RRD_TEST_SCRATCH names another place.
SCRATCH = (pathlib.Path(os.environ.get("RRD_TEST_SCRATCH") or tempfile.gettempdir()) / "raft_run_designer_tests")

LOG = """Oct-17 19:39:13.929 [main] DEBUG nextflow.cli.Launcher - $> nextflow run main.nf -c {cfg} -profile longleaf -resume
Oct-17 19:39:14.186 [main] DEBUG nextflow.cli.CmdRun - N E X T F L O W  ~  version 26.04.6
  Runtime: Groovy 4.0.31 on OpenJDK 64-Bit Server VM 21.0.12.1+1-LTS
Oct-17 19:39:22.688 [main] DEBUG nextflow.Session - Run name: {name}
"""


RELEASE_PY = pathlib.Path(
    "/proj/bgvincentlab/users/dbortone/agent_work/analysis_agent_def/shared_resources/workflows/versions/v0.1.4/env/python/bin/python3")
REGISTRY = "sha256:" + "ab" * 32


def sha(path):
    return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()


def fake_sif(reference):
    """A SIF with a definition-file descriptor and a partition descriptor, as Apptainer writes."""
    deffile = ("bootstrap: docker\nfrom: %s\n\n" % reference).encode()
    descoff, ndesc = 4096, 2
    dataoff = descoff + 585 * ndesc
    head = b"#!/usr/bin/env run-singularity\n".ljust(32, b"\0") + b"SIF_MAGIC\0" + b"01\0" + b"02\0"
    head += b"\0" * 16
    head += struct.pack("<qqqqqqqq", 0, 0, 0, ndesc, descoff, 585 * ndesc, dataoff, len(deffile) + 4)
    def desc(typ, off, length):
        d = struct.pack("<iBIIIqqq", typ, 1, 1, 0, 0, off, length, length)
        return d.ljust(585, b"\0")
    body = desc(0x4001, dataoff, len(deffile)) + desc(0x4004, dataoff + len(deffile), 4)
    return head.ljust(descoff, b"\0") + body + deffile + b"root"


def tree(root):
    return sorted((str(p.relative_to(root)), p.is_symlink() or p.stat().st_mtime_ns)
                  for p in root.rglob("*"))


class CaptureRunProvenance(unittest.TestCase):
    def setUp(self):
        SCRATCH.mkdir(exist_ok=True)
        self._tmp = tempfile.TemporaryDirectory(dir=SCRATCH)
        tmp = pathlib.Path(self._tmp.name)
        self.root = root = tmp / "raft"
        p = root / "projects" / "lens_01"
        logs = p / "logs"
        (logs / ".nextflow").mkdir(parents=True)
        (logs / ".lineage" / "abc").mkdir(parents=True)
        (logs / ".lineage" / "abc" / ".data.json").write_text('{"kind":"TaskRun"}')
        self.cfg = tmp / "overlay.config"
        self.cfg.write_text("lineage { enabled = true }\n")
        (logs / ".nextflow.log").write_text(LOG.format(cfg=self.cfg, name="berserk_snyder"))
        (logs / ".nextflow.log.1").write_text(LOG.format(cfg=self.cfg, name="big_euclid"))
        (logs / ".nextflow" / "history").write_text(
            "2026-10-17 19:20:55\t17m 9s\tbig_euclid\tERR\t238fd67691\tbc83\tnextflow run\n"
            "2026-10-17 19:39:24\t-\tberserk_snyder\t-\t238fd67691\tbc83\tnextflow run\n")
        (logs / "trace-1.txt").write_text("task_id\n")
        (p / ".raft").mkdir()
        (p / ".raft" / "raft_version").write_text("RAFT v1.5.2 (commit f006cdb)\n")
        mod = p / "workflow" / "modules" / "lens"
        mod.mkdir(parents=True)
        (p / "workflow" / "main.nf").write_text("workflow {}\n")
        git = ["git", "-C", str(mod), "-c", "user.name=t", "-c", "user.email=t@t"]
        subprocess.run(git[:3] + ["init", "-q"], check=True)
        (mod / "lens.nf").write_text("x\n")
        subprocess.run(git + ["add", "."], check=True)
        subprocess.run(git + ["commit", "-qm", "m"], check=True)
        subprocess.run(git + ["remote", "add", "origin", "/release/modules/lens"], check=True)
        self.commit = subprocess.run(git[:3] + ["rev-parse", "HEAD"], capture_output=True,
                                     text=True, check=True).stdout.strip()
        (root / "imgs").mkdir()
        self.img = root / "imgs" / "star.img"
        self.img.write_bytes(fake_sif("quay.io/biocontainers/star:2.7.10a--h9ee0642_0"))
        self.img2 = root / "imgs" / "mhcflurry.img"
        self.img2.write_bytes(fake_sif("spvensko/mhcflurry@" + REGISTRY))
        self.cache = tmp / "apptainer_cache"
        (self.cache / "cache" / "oci-tmp").mkdir(parents=True)
        self.cache_name = "cd" * 32
        (self.cache / "cache" / "oci-tmp" / self.cache_name).write_bytes(self.img.read_bytes())
        (self.cache / "cache" / "oci-tmp" / ("ef" * 32)).write_bytes(b"other image")
        cfgclone = p / "lens-human-fastqs"
        cfgclone.mkdir()
        cgit = ["git", "-C", str(cfgclone), "-c", "user.name=t", "-c", "user.email=t@t"]
        subprocess.run(cgit[:3] + ["init", "-q"], check=True)
        (cfgclone / "nextflow.config").write_text("params {}\n")
        subprocess.run(cgit + ["add", "."], check=True)
        subprocess.run(cgit + ["commit", "-qm", "m"], check=True)
        subprocess.run(cgit + ["remote", "add", "origin", "https://gitlab.com/x/lens-human-fastqs.git"],
                       check=True)
        self.cfg_commit = subprocess.run(cgit[:3] + ["rev-parse", "HEAD"], capture_output=True,
                                         text=True, check=True).stdout.strip()
        task = p / "work" / "2d" / "03dba8"
        task.mkdir(parents=True)
        (task / ".command.run").write_text(
            f'singularity exec -B /x "{self.img}" /bin/bash -c "x"\nsingularity exec {self.img2} y\n')
        (task / "out.txt").write_text("published\n")
        (task / "tables").mkdir()
        (task / "tables" / "a.csv").write_text("a\n")
        (p / "references").mkdir()
        (p / "references" / "genome.fa").symlink_to(tmp / "genome.fa")
        (tmp / "genome.fa").write_text(">1\nACGT\n")
        (tmp / "snpeff").mkdir()
        (tmp / "snpeff" / "snpEffectPredictor.bin").write_bytes(b"db")
        (p / "references" / "ROS_Cfam_1.0.107").symlink_to(tmp / "snpeff")
        (p / "references" / "gone.fa").symlink_to(tmp / "gone.fa")
        out = p / "outputs" / "samples"
        out.mkdir(parents=True)
        (out / "real.tsv").write_text("real\n")
        (out / "linked.txt").symlink_to(task / "out.txt")
        (out / "tables").symlink_to(task / "tables")
        lin = logs / ".lineage"
        (lin / "abc#output").mkdir()
        (lin / "wf").mkdir()
        (lin / "abc" / "out.txt").mkdir()
        (lin / "abc" / "out.txt" / ".data.json").write_text(json.dumps({
            "kind": "FileOutput", "spec": {"path": str(task / "out.txt"), "size": 10,
                                            "checksum": {"value": "f00", "algorithm": "nextflow"},
                                            "workflowRun": "lid://wf"}}))
        (lin / "abc" / ".data.json").write_text(json.dumps({
            "kind": "TaskRun", "spec": {"workflowRun": "lid://wf", "input": [
                {"type": "path", "name": "db", "value": [
                    {"path": "file://" + str(p / "references" / "ROS_Cfam_1.0.107"),
                     "checksum": {"value": "d1r", "algorithm": "nextflow"}}]}]}}))
        (lin / "wf" / ".data.json").write_text(json.dumps({
            "kind": "WorkflowRun", "spec": {"name": "berserk_snyder", "workflow": {"scriptFiles": [
                {"path": "workflow/main.nf", "checksum": {"value": "9a9", "algorithm": "nextflow"}}]}}}))
        self.project = p
        self.dest_root = tmp / "prov"

    def tearDown(self):
        self._tmp.cleanup()

    def run_script(self, *extra):
        env = dict(os.environ, PROVENANCE_ROOT=str(self.dest_root), APPTAINER_CACHEDIR=str(self.cache))
        env.pop("SINGULARITY_CACHEDIR", None)
        env["PYTHON"] = str(RELEASE_PY) if RELEASE_PY.exists() else "python3"
        out = subprocess.run(["bash", str(SCRIPT), str(self.root), "lens_01", *extra], env=env,
                             capture_output=True, text=True, check=False)
        self.assertEqual(out.returncode, 0, out.stderr)
        (dest,) = (self.dest_root / "lens_01").iterdir()
        return out, dest

    def test_names_the_last_run_and_its_status(self):
        out, dest = self.run_script()
        self.assertTrue(dest.name.startswith("berserk_snyder-"))
        about = dict(line.split("\t", 1) for line in (dest / "about.tsv").read_text().splitlines())
        self.assertEqual(about["run_status"], "-")
        self.assertEqual(about["raft_version"], "RAFT v1.5.2 (commit f006cdb)")
        self.assertEqual(about["outputs_hashed"], "no")
        self.assertFalse((dest / "outputs.tsv").exists())
        self.assertIn("lineage kept", out.stdout)

    def test_records_each_module_commit_and_origin(self):
        _, dest = self.run_script()
        self.assertIn(f"lens\t{self.commit}\t/release/modules/lens\t0",
                      (dest / "modules.tsv").read_text())

    def test_keeps_every_log_and_reads_versions_from_each(self):
        _, dest = self.run_script()
        self.assertTrue((dest / "nextflow_logs" / ".nextflow.log.1").is_file())
        versions = (dest / "nextflow_versions.tsv").read_text()
        for name in ("berserk_snyder", "big_euclid"):
            self.assertIn(f"{name}\t26.04.6\tGroovy 4.0.31 on OpenJDK 64-Bit Server VM 21.0.12.1+1-LTS",
                          versions)

    def test_keeps_records_lineage_and_raft_state(self):
        _, dest = self.run_script()
        rec = dest / "records"
        self.assertTrue((rec / "nextflow_dir" / "history").is_file())
        self.assertTrue((rec / "trace-1.txt").is_file())
        self.assertTrue((rec / "raft" / "raft_version").is_file())
        listing = subprocess.run(["tar", "-tf", str(rec / "lineage.tar")], capture_output=True,
                                 text=True, check=True).stdout
        self.assertIn(".lineage/abc/.data.json", listing)

    def test_copies_and_hashes_each_c_file_and_the_assembled_workflow(self):
        _, dest = self.run_script()
        self.assertTrue((dest / "config" / "1.overlay.config").is_file())
        sums = (dest / "config.sha256").read_text()
        self.assertIn(f"{sha(self.cfg)}  {self.cfg}", sums)
        self.assertIn(sha(self.project / "workflow" / "main.nf"), sums)

    def test_hashes_the_images_the_tasks_name(self):
        _, dest = self.run_script()
        self.assertEqual((dest / "images_used.sha256").read_text(),
                         f"{sha(self.img2)}  {self.img2}\n{sha(self.img)}  {self.img}\n")
        self.assertIn(f"star.img\t{self.img.stat().st_size}\t", (dest / "images_on_disk.tsv").read_text())
        self.assertFalse((dest / ".images_named").exists())

    def test_records_each_image_reference_and_every_digest_available(self):
        _, dest = self.run_script()
        rows = (dest / "images.tsv").read_text().splitlines()
        self.assertEqual(rows[0], "image\tbytes\tsha256\tpulled_from\treference_digest\tapptainer_cache_entry")
        self.assertIn(f"{self.img}\t{self.img.stat().st_size}\t{sha(self.img)}\t"
                      f"quay.io/biocontainers/star:2.7.10a--h9ee0642_0\t-\t{self.cache_name}", rows)
        self.assertIn(f"{self.img2}\t{self.img2.stat().st_size}\t{sha(self.img2)}\t"
                      f"spvensko/mhcflurry@{REGISTRY}\t{REGISTRY}\t-", rows)
        self.assertIn(f"{self.cache}\tpresent", (dest / "images_cache_searched.txt").read_text())

    def test_records_the_workflow_configuration_clone_commit(self):
        _, dest = self.run_script()
        rows = (dest / "workflow_configs.tsv").read_text()
        self.assertIn(f"lens-human-fastqs\t{self.cfg_commit}\thttps://gitlab.com/x/lens-human-fastqs.git\t0",
                      rows)
        self.assertNotIn("\nworkflow\t", rows)

    def test_records_where_input_links_resolve_even_when_dangling(self):
        _, dest = self.run_script()
        self.assertIn("references/genome.fa\t", (dest / "inputs_links.tsv").read_text())

    def test_hashes_every_file_an_input_link_reaches(self):
        _, dest = self.run_script()
        rows = (dest / "inputs.sha256.tsv").read_text()
        tmp = self.root.parent
        self.assertIn(f"{self.project}/references/genome.fa\t-\t{tmp}/genome.fa\t8\t"
                      f"{sha(tmp / 'genome.fa')}", rows)
        self.assertIn(f"{self.project}/references/ROS_Cfam_1.0.107\tsnpEffectPredictor.bin\t"
                      f"{tmp}/snpeff/snpEffectPredictor.bin\t2\t{hashlib.sha256(b'db').hexdigest()}", rows)
        self.assertIn(f"{self.project}/references/gone.fa\t-\t{tmp}/gone.fa\t-\tmissing", rows)

    def test_puts_a_content_checksum_beside_each_lineage_checksum(self):
        _, dest = self.run_script()
        rows = (dest / "lineage_sha256.tsv").read_text().splitlines()
        out = self.project / "work" / "2d" / "03dba8" / "out.txt"
        self.assertIn(f"abc/out.txt\tFileOutput\tberserk_snyder\t{out}\t-\tf00\t10\t10\t{sha(out)}", rows)
        self.assertIn(f"wf\tWorkflowRun\tberserk_snyder\t{self.project}/workflow/main.nf\t-\t9a9\t-\t12\t"
                      f"{sha(self.project / 'workflow' / 'main.nf')}", rows)
        self.assertIn(f"abc\tTaskRun\tberserk_snyder\t{self.project}/references/ROS_Cfam_1.0.107\t"
                      f"snpEffectPredictor.bin\td1r\t-\t2\t{hashlib.sha256(b'db').hexdigest()}", rows)

    def test_path_map_reads_locally_and_writes_host_paths(self):
        local = self.root.parent
        host = "/proj/host_form"
        (self.project / "references" / "far.fa").symlink_to(host + "/genome.fa")
        env = dict(os.environ, PROVENANCE_ROOT=str(self.dest_root), APPTAINER_CACHEDIR=str(self.cache),
                   PROVENANCE_PATH_MAP=f"{host}={local}",
                   PYTHON=str(RELEASE_PY) if RELEASE_PY.exists() else "python3")
        out = subprocess.run(["bash", str(SCRIPT), str(self.root), "lens_01"], env=env,
                             capture_output=True, text=True, check=False)
        self.assertEqual(out.returncode, 0, out.stderr)
        (dest,) = (self.dest_root / "lens_01").iterdir()
        self.assertIn(f"{host}/raft/projects/lens_01/references/far.fa\t-\t{host}/genome.fa\t8\t"
                      f"{sha(local / 'genome.fa')}",
                      (dest / "inputs.sha256.tsv").read_text())

    def test_outputs_only_on_request_with_link_kind_and_content_checksum(self):
        _, dest = self.run_script("--outputs")
        rows = (dest / "outputs.tsv").read_text()
        target = self.project / "work" / "2d" / "03dba8"
        self.assertIn(f"outputs/samples/linked.txt\tlink\t{target}/out.txt\t{target}/out.txt\t10\t"
                      f"{hashlib.sha256(b'published' + bytes([10])).hexdigest()}", rows)
        self.assertIn(f"outputs/samples/tables/a.csv\tlink/dir\t{target}/tables\t{target}/tables/a.csv\t2\t"
                      f"{hashlib.sha256(b'a' + bytes([10])).hexdigest()}", rows)
        self.assertIn("outputs/samples/real.tsv\tfile\t-\t", rows)

    def test_hashes_alignments_published_by_hard_link(self):
        # From v0.1.5 a run publishes each RNA run's STAR alignments into outputs/ as hard links
        # to its work/ files (the user, 2026-10-20): ordinary files, which must be hashed by content.
        task = self.project / "work" / "cc" / "e75c22"
        task.mkdir(parents=True)
        bam = task / "D-P1-ar-P1.star_aligned.sorted.bam"
        bam.write_bytes(b"BAM\1" * 1000)
        folder = self.project / "outputs" / "samples" / "D" / "P1" / "ar-P1" / "star_alignments"
        folder.mkdir(parents=True)
        os.link(bam, folder / bam.name)
        self.assertEqual(os.stat(folder / bam.name).st_nlink, 2)
        _, dest = self.run_script("--outputs")
        rows = (dest / "outputs.tsv").read_text()
        self.assertIn(f"outputs/samples/D/P1/ar-P1/star_alignments/{bam.name}\tfile\t-\t"
                      f"{folder / bam.name}\t4000\t{sha(bam)}", rows)
        self.assertEqual(os.stat(bam).st_nlink, 2)

    def test_manifest_covers_every_file(self):
        _, dest = self.run_script()
        check = subprocess.run(["sha256sum", "-c", "--quiet", "SHA256SUMS"], cwd=dest,
                               capture_output=True, text=True, check=False)
        self.assertEqual(check.returncode, 0, check.stdout + check.stderr)
        listed = len((dest / "SHA256SUMS").read_text().splitlines())
        self.assertEqual(listed, sum(1 for f in dest.rglob("*") if f.is_file()) - 1)

    def test_leaves_the_project_unchanged(self):
        before = tree(self.project)
        self.run_script("--outputs")
        self.assertEqual(tree(self.project), before)

    def test_refuses_a_project_without_history(self):
        (self.project / "logs" / ".nextflow" / "history").unlink()
        out = subprocess.run(["bash", str(SCRIPT), str(self.root), "lens_01"],
                             env=dict(os.environ, PROVENANCE_ROOT=str(self.dest_root)),
                             capture_output=True, text=True, check=False)
        self.assertEqual(out.returncode, 2)
        self.assertIn("no run history", out.stderr)


if __name__ == "__main__":
    unittest.main()
