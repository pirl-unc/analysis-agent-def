"""Tests for projects/Hess_DH82_Neoantigen_2026/lens_bundle/build_lens_bundle_2.sh.

The script runs on a temporary copy of its directory inside a stand-in setup, with its own
lens_bundle_2.env pinning small parent files under a stand-in reference root and small run
files under a stand-in work directory. This image has no apptainer or snpEff, so a stand-in
`apptainer` is first on PATH. Its `snpEff build` records each transcript of genes.gtf under the
name snpEff 5.4 gives it (transcript_id, with ".<transcript_version>" when the line carries
one), and its `snpEff ann` writes one ANN entry per record from that record, so a database
built from a GTF that still has transcript_version writes versioned names, as on 2026-10-12.
What is tested is what the script refuses, derives, removes, checks and records; whether the
real image pulls and the real snpEff behaves so is shown only by a host run.

As in test_build_lens_bundle.py, a stand-in `sha256sum` that accepts only `sha256sum FILE...`
is first on PATH, since the host's is GNU and this image's is uutils.
"""

import gzip
import hashlib
import os
import re
import shutil
import subprocess
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

SETUP = Path(__file__).resolve().parents[1]
BUNDLE_DIR = SETUP / "projects" / "Hess_DH82_Neoantigen_2026" / "lens_bundle"
RUN_BIND = Path("/project/raft/lens_01/projects/lens_01/work")

FAKE_SHA256SUM = """#!/usr/bin/env python3
import hashlib, sys
for arg in sys.argv[1:]:
    if arg.startswith("-"):
        sys.exit(f"sha256sum stand-in: option {arg!r} is not relied on, since GNU and uutils differ")
if len(sys.argv) < 2:
    sys.exit("sha256sum stand-in: no file operand")
for arg in sys.argv[1:]:
    with open(arg, "rb") as fo:
        print(f"{hashlib.sha256(fo.read()).hexdigest()}  {arg}")
"""

FAKE_APPTAINER = r'''#!/usr/bin/env python3
import os, re, sys
with open(os.environ["FAKE_LOG"], "a") as fo:
    fo.write(" ".join(sys.argv[1:]) + "\n")
args = sys.argv[1:]
if args == ["--version"]:
    print("apptainer version 0.0-stand-in")
    sys.exit(0)
if args[0] == "pull":
    with open(args[-2], "w") as fo:
        fo.write(args[-1] + "\n")
    sys.exit(0)
assert args[0] == "exec", args
i, pwd, env = 1, None, {}
while args[i].startswith("--"):
    if args[i] in ("--bind", "--pwd", "--env"):
        if args[i] == "--pwd":
            pwd = args[i + 1]
        if args[i] == "--env":
            k, v = args[i + 1].split("=", 1)
            env[k] = v
        i += 2
    else:
        i += 1
sif, cmd = os.path.basename(args[i]), args[i + 1:]
assert sif == "snpeff.sif", sif
if pwd:
    os.chdir(pwd)
if cmd[0] == "cat":
    sys.stdout.write(os.environ["FAKE_JAR"])
elif cmd[0] == "java":
    print('openjdk version "21.0.0" stand-in', file=sys.stderr)
elif cmd == ["snpEff", "-version"]:
    print("SnpEff\t5.4a\tstand-in")
elif cmd[0] == "snpEff" and cmd[1].startswith("-Xmx") and cmd[2] == "build":
    genome = cmd[cmd.index("-v") + 1]
    d = os.path.join(cmd[cmd.index("-dataDir") + 1], genome)
    assert open(cmd[cmd.index("-c") + 1]).read() == f"{genome}.genome : Canis lupus familiaris\n"
    assert os.path.getsize(os.path.join(d, "sequences.fa")), "sequences.fa empty"
    names = {}
    for line in open(os.path.join(d, "genes.gtf")):
        tid = re.search(r'transcript_id "([^"]+)";', line)
        if tid:
            ver = re.search(r'transcript_version "([^"]+)";', line)
            names[tid.group(1)] = tid.group(1) + ("." + ver.group(1) if ver else "")
    with open(os.path.join(d, "snpEffectPredictor.bin"), "w") as fo:
        fo.writelines(f"{k}\t{v}\n" for k, v in sorted(names.items()))
elif cmd[0] == "snpEff" and cmd[1] == "ann":
    assert env.get("_JAVA_OPTIONS", "").startswith("-Xmx"), env
    genome, vcf = cmd[2], cmd[3]
    assert "-noShiftHgvs" in cmd
    db = os.path.join(cmd[cmd.index("-dataDir") + 1], genome)
    names = dict(line.rstrip("\n").split("\t") for line in open(os.path.join(db, "snpEffectPredictor.bin")))
    open("snpEff_summary.html", "w").write("stats\n")
    for line in open(vcf):
        if line.startswith("#"):
            sys.stdout.write(line)
            continue
        f = line.rstrip("\n").split("\t")
        tx = re.search(r"TX=([^;]+)", f[7]).group(1)
        effect = re.search(r"EFF=([^;]+)", f[7]).group(1)
        name = names[tx] + os.environ.get("FAKE_ANN_SUFFIX", "")
        f[7] += f";ANN={f[4]}|{effect}|MODERATE|G|g1|transcript|{name}|protein_coding"
        print("\t".join(f))
else:
    sys.exit(f"stand-in apptainer: unexpected command {cmd}")
'''

GTF_LINES = [
    "#!genome-build ROS_Cfam_1.0",
    '1\tensembl\tgene\t1\t900\t.\t+\t.\tgene_id "G1"; gene_version "1"; gene_biotype "protein_coding";',
    '1\tensembl\ttranscript\t1\t900\t.\t+\t.\tgene_id "G1"; gene_version "1"; transcript_id "T1"; transcript_version "1"; transcript_biotype "protein_coding";',
    '1\tensembl\texon\t1\t900\t.\t+\t.\tgene_id "G1"; transcript_id "T1"; transcript_version "1"; exon_number "1";',
    '1\tensembl\ttranscript\t1\t900\t.\t+\t.\tgene_id "G1"; transcript_id "T4"; transcript_version "12"; transcript_biotype "protein_coding";',
]
VCF_HEADER = "##fileformat=VCFv4.2\n#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\n"
# Input records: SNV in T4 (expressed), SNV in T1 (not), indel in T4 (expressed).
RECORDS = [("10", "T4", "missense_variant", "A"), ("20", "T1", "missense_variant", "A"),
           ("30", "T4", "frameshift_variant", "AT")]
VERSIONED = {"T1": "T1.1", "T4": "T4.12"}
# log2(TPM + 1): 0, 0, 0, 4; the 75th percentile is 1, so only T4 is expressed.
QUANT = "Name\tLength\tEffectiveLength\tTPM\tNumReads\nT1\t9\t9\t0\t0\nT2\t9\t9\t0\t0\nT3\t9\t9\t0\t0\nT4\t9\t9\t15\t9\n"


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def vcf_line(pos, tx, effect, alt, ann=False):
    info = f"TX={tx};EFF={effect}"
    if ann:
        info += f";ANN={alt}|{effect}|MODERATE|G|g1|transcript|{VERSIONED[tx]}|protein_coding"
    return f"1\t{pos}\t.\tT\t{alt}\t.\tPASS\t{info}\n"


class _Fixture(unittest.TestCase):
    """A stand-in setup, reference root and run work directory, and the script run in them."""

    def setUp(self):
        self._tmp = TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        bindir = self.tmp / "bin"
        bindir.mkdir()
        for name, text in (("sha256sum", FAKE_SHA256SUM), ("apptainer", FAKE_APPTAINER)):
            (bindir / name).write_text(text)
            (bindir / name).chmod(0o755)
        self.log = self.tmp / "apptainer.log"
        self.jar = "stand-in jar\n"
        self.env = dict(os.environ, PATH=f"{bindir}:{os.environ['PATH']}", HOME=str(self.tmp),
                        FAKE_LOG=str(self.log), FAKE_JAR=self.jar)

        self.setup = self.tmp / "setup"
        self.here = self.setup / "projects" / "P" / "lens_bundle"
        self.here.mkdir(parents=True)
        (self.setup / ".staging").mkdir()
        (self.setup / "tools").mkdir()
        shutil.copy(SETUP / "tools" / "snpeff_salmon_name_match.py", self.setup / "tools")
        shutil.copy(BUNDLE_DIR / "build_lens_bundle_2.sh", self.here)
        self.staging = self.setup / ".staging" / "lens_bundle-ensembl-116-107-2"
        self.work = Path(f"{self.staging}.incomplete")

        self.refs = self.tmp / "references"
        self.genome = self.refs / "sp/asm/genome/e-116/genome.fa.gz"
        self.gtf = self.refs / "sp/asm/annotation/e-107/genes.gtf.gz"
        self.genome.parent.mkdir(parents=True)
        self.gtf.parent.mkdir(parents=True)
        self.genome.write_bytes(gzip.compress(b">1\nACGT\n"))
        self.gtf_text = "\n".join(GTF_LINES) + "\n"
        self.gtf.write_bytes(gzip.compress(self.gtf_text.encode()))

        self.runwork = self.tmp / "work"
        files = {
            "in/a.vcf": VCF_HEADER + "".join(vcf_line(*r) for r in RECORDS),
            "ann/a.annot.vcf": VCF_HEADER + "".join(vcf_line(*r, ann=True) for r in RECORDS),
            "snv/a.snvs.vcf": VCF_HEADER + "".join(vcf_line(*r, ann=True) for r in RECORDS[:2]),
            "ind/a.indels.vcf": VCF_HEADER + vcf_line(*RECORDS[2], ann=True),
            "q/a.quant.sf": QUANT,
        }
        for rel, text in files.items():
            (self.runwork / rel).parent.mkdir(parents=True, exist_ok=True)
            (self.runwork / rel).write_text(text)
        self.write_env()

    def tearDown(self):
        self._tmp.cleanup()

    def write_env(self, **override):
        real = (BUNDLE_DIR / "lens_bundle_2.env").read_text()
        stripped = re.sub(r' transcript_version "[0-9][0-9]*";', "", self.gtf_text)
        values = dict(
            GENOME_FILE="sp/asm/genome/e-116/genome.fa.gz", GENOME_SHA256=sha256(self.genome),
            GTF_FILE="sp/asm/annotation/e-107/genes.gtf.gz", GTF_SHA256=sha256(self.gtf),
            GTF_UNCOMPRESSED_SHA256=hashlib.sha256(self.gtf_text.encode()).hexdigest(),
            GTF_TRANSCRIPT_VERSION_LINES="3",
            GENES_GTF_SHA256=hashlib.sha256(stripped.encode()).hexdigest(),
            SNPEFF_JAR_SHA256=hashlib.sha256(self.jar.encode()).hexdigest(),
            CHECK_WORK=str(self.runwork), CHECK_CLONES="9-15",
            CHECK_9_15_INPUT="in/a.vcf", CHECK_9_15_ANNOT="ann/a.annot.vcf",
            CHECK_9_15_SNVS="snv/a.snvs.vcf", CHECK_9_15_INDELS="ind/a.indels.vcf",
            CHECK_9_15_QUANT="q/a.quant.sf", CHECK_9_15_KEPT_SNVS="1", CHECK_9_15_KEPT_INDELS="1")
        values.update(override)
        for key, value in values.items():
            real, n = re.subn(rf'^{key}=".*"$', f'{key}="{value}"', real, flags=re.M)
            self.assertEqual(n, 1, key)
        (self.here / "lens_bundle_2.env").write_text(real)

    def run_script(self, *args, **env):
        return subprocess.run(["bash", str(self.here / "build_lens_bundle_2.sh"), *args],
                              env=dict(self.env, **env), capture_output=True, text=True)

    def assert_refused(self, result, message):
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertIn(message, result.stderr)
        self.assertFalse(self.staging.exists())



class BuildLensBundle2Test(_Fixture):
    def test_stages_the_database_and_its_record(self):
        result = self.run_script(str(self.refs))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("the check passed for 9-15", result.stdout)
        self.assertFalse(self.work.exists())
        db = self.staging / "bundle" / "snpeff" / "ROS_Cfam_1.0.107"
        # Built from the GTF without transcript_version: names carry no version.
        self.assertEqual((db / "snpEffectPredictor.bin").read_text(), "T1\tT1\nT4\tT4\n")
        self.assertEqual((db / "snpEff.config").read_text(), "ROS_Cfam_1.0.107.genome : Canis lupus familiaris\n")
        # The intermediates are gone; only the database is staged.
        self.assertFalse((db / "genes.gtf").exists())
        self.assertFalse((db / "sequences.fa").exists())
        self.assertFalse((self.staging / "tmp").exists())
        staged = sorted(p.relative_to(self.staging / "bundle").as_posix()
                        for p in (self.staging / "bundle").rglob("*") if p.is_file())
        self.assertEqual(staged, ["snpeff/ROS_Cfam_1.0.107/snpEff.config",
                                  "snpeff/ROS_Cfam_1.0.107/snpEffectPredictor.bin"])
        sums = (self.staging / "files.sha256").read_text().splitlines()
        self.assertEqual(len(sums), 2)
        for line in sums:
            digest, name = line.split("  ", 1)
            self.assertEqual(digest, sha256(self.staging / "bundle" / name))
        readme = (self.staging / "README.md").read_text()
        for text in ("9-15 snvs: kept positions 1", "9-15 indels: kept positions 1",
                     "9-15 all: records whose ANN differs", "other than by the version: 0",
                     "removed from 3 of its 5 lines", "## Commands, as run"):
            self.assertIn(text, readme)
        self.assertNotIn("—", readme)
        # The run's files were read, not written.
        self.assertEqual((self.runwork / "ann/a.annot.vcf").read_text().count("T4.12"), 2)

    def test_annotates_as_snpeff_nf_does_from_inside_check(self):
        self.assertEqual(self.run_script(str(self.refs)).returncode, 0)
        ann = [line for line in self.log.read_text().splitlines() if " ann " in line][0]
        self.assertIn("--env _JAVA_OPTIONS=-Xmx16g", ann)
        self.assertIn("snpEff ann ROS_Cfam_1.0.107 supplied_som_vars.vcf -noShiftHgvs -c", ann)
        self.assertTrue((self.staging / "check" / "9-15" / "snpEff_summary.html").exists())
        self.assertFalse((self.staging / "snpEff_summary.html").exists())

    def test_a_database_that_still_writes_versions_fails_the_check(self):
        # As though snpEff took the version from somewhere other than transcript_version.
        result = self.run_script(str(self.refs), FAKE_ANN_SUFFIX=".1")
        self.assert_refused(result, "this command failed")
        out = (self.work / "check/9-15/all.txt").read_text()
        self.assertIn("in quant.sf as written 0", out)
        self.assertIn("other than by the version: 3", out)

    def test_refuses_a_gtf_that_keeps_transcript_version(self):
        # A sed that changes nothing.
        real_sed = shutil.which("sed")
        bindir = self.tmp / "bin"
        (bindir / "sed").write_text(f"#!/bin/sh\nexec {real_sed} 's/^$//' \"$2\"\n")
        (bindir / "sed").chmod(0o755)
        result = self.run_script(str(self.refs))
        self.assert_refused(result, "still has transcript_version on 3 lines")

    def test_the_check_fails_when_the_filter_would_keep_other_counts(self):
        self.write_env(CHECK_9_15_KEPT_SNVS="2")
        result = self.run_script(str(self.refs))
        self.assert_refused(result, "this command failed")
        self.assertIn("EXPECTED 2 kept positions", (self.work / "check/9-15/snvs.txt").read_text())

    def test_the_check_fails_when_the_annotation_changes_beyond_the_name(self):
        old = self.runwork / "ann/a.annot.vcf"
        old.write_text(old.read_text().replace("frameshift_variant|", "inframe_deletion|", 1).replace(
            "EFF=frameshift_variant;ANN", "EFF=frameshift_variant;ANN"))
        result = self.run_script(str(self.refs))
        self.assert_refused(result, "this command failed")
        self.assertIn("other than by the version: 1", (self.work / "check/9-15/all.txt").read_text())

    def test_refuses_a_parent_with_another_checksum(self):
        self.write_env(GTF_SHA256="0" * 64)
        self.assert_refused(self.run_script(str(self.refs)), "not " + "0" * 64 + " as its BUILD.yaml records")
        self.assertFalse(self.work.exists())

    def test_refuses_an_annotation_that_is_not_the_bundles_gtf(self):
        self.write_env(GTF_UNCOMPRESSED_SHA256="1" * 64)
        self.assert_refused(self.run_script(str(self.refs)), "is not the GTF of ensembl-116-107-1")

    def test_refuses_another_count_of_versioned_lines(self):
        self.write_env(GTF_TRANSCRIPT_VERSION_LINES="4")
        self.assert_refused(self.run_script(str(self.refs)), "3 lines with transcript_version, not 4")

    def test_refuses_a_stripped_gtf_with_another_checksum(self):
        self.write_env(GENES_GTF_SHA256="2" * 64)
        self.assert_refused(self.run_script(str(self.refs)), "not " + "2" * 64 + " as the RAFT assistant's sed gave")

    def test_refuses_a_missing_run_file(self):
        self.write_env(CHECK_9_15_QUANT="q/missing.sf")
        self.assert_refused(self.run_script(str(self.refs)), "no run file")
        self.assertFalse(self.work.exists())

    def test_refuses_another_jar(self):
        self.write_env(SNPEFF_JAR_SHA256="3" * 64)
        self.assert_refused(self.run_script(str(self.refs)), "holds snpEff.jar with SHA-256")

    def test_refuses_to_overwrite_a_staged_bundle_or_a_failed_one(self):
        self.staging.mkdir()
        self.assertIn("already exists", self.run_script(str(self.refs)).stderr)
        self.staging.rmdir()
        self.work.mkdir()
        self.assertIn("is left from a run that failed", self.run_script(str(self.refs)).stderr)

    def test_refuses_a_relative_root(self):
        self.assert_refused(self.run_script("references"), "is not an absolute path")


class PinnedEnvTest(unittest.TestCase):
    """The real lens_bundle_2.env against the store and the run, where they are bound."""

    def env(self):
        values = {}
        for line in (BUNDLE_DIR / "lens_bundle_2.env").read_text().splitlines():
            m = re.match(r'^([A-Z0-9_]+)="(.*)"$', line)
            if m:
                values[m.group(1)] = m.group(2)
        return values

    @unittest.skipUnless(RUN_BIND.is_dir(), "lens_01 run directory not bound")
    def test_every_run_file_named_exists(self):
        values = self.env()
        host = "/proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01/projects/lens_01/work"
        self.assertEqual(values["CHECK_WORK"], host)
        for clone in values["CHECK_CLONES"].split():
            for kind in ("INPUT", "ANNOT", "SNVS", "INDELS", "QUANT"):
                rel = values[f"CHECK_{clone.replace('-', '_')}_{kind}"]
                self.assertTrue((RUN_BIND / rel).is_file(), rel)
                self.assertIn(clone, rel)

    @unittest.skipUnless(Path("/references/README.md").is_file(), "reference store not bound")
    def test_parents_match_the_store(self):
        values = self.env()
        self.assertEqual(sha256(Path("/references") / values["GTF_FILE"]), values["GTF_SHA256"])
        bundle_gtf = Path("/references/canis_lupus_familiaris/ROS_Cfam_1.0/lens_bundle/ensembl-116-107-1/"
                          "Canis_lupus_familiaris.ROS_Cfam_1.0.107.gtf")
        build = (bundle_gtf.parent / "BUILD.yaml").read_text()
        self.assertIn(values["GTF_UNCOMPRESSED_SHA256"], build)
        self.assertIn(values["GENOME_SHA256"], build)
        self.assertIn(values["SNPEFF_DIGEST"].split(":")[1], build)
        self.assertIn(values["SNPEFF_JAR_SHA256"], build)


if __name__ == "__main__":
    unittest.main()


class ImportLensBundle2Test(_Fixture):
    """tools/import_lens_bundle_2.py on what the stand-in host run staged, into a stand-in store
    that holds the store's own build_index.py and a record for ensembl-116-107-1."""

    def setUp(self):
        super().setUp()
        result = self.run_script(str(self.refs))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.store = self.tmp / "store"
        (self.store / "bin").mkdir(parents=True)
        shutil.copy(Path("/references/bin/build_index.py") if Path("/references/bin/build_index.py").is_file()
                    else SETUP / "missing", self.store / "bin")
        old = self.store / "canis_lupus_familiaris/ROS_Cfam_1.0/lens_bundle/ensembl-116-107-1"
        old.mkdir(parents=True)
        (old / "f.txt").write_text("x\n")
        (old / "BUILD.yaml").write_text(
            "species: canis_lupus_familiaris\nassembly: ROS_Cfam_1.0\nkind: lens_bundle\n"
            "source: ensembl-116-107\nversion: '1'\ndate: 2026-10-12\nrequested_by: u\n"
            "requested_for: {project: P, step: s}\nparents:\n- {path: a, sha256: b}\n"
            f"files:\n- {{name: f.txt, sha256: {sha256(old / 'f.txt')}, size_bytes: 2}}\ntotal_size_bytes: 2\n")
        self.target = self.store / "canis_lupus_familiaris/ROS_Cfam_1.0/lens_bundle/ensembl-116-107-2"

    def importer(self, *args):
        return subprocess.run(
            ["python3", str(SETUP / "tools" / "import_lens_bundle_2.py"), "--staging", str(self.staging),
             "--store", str(self.store), "--date", "2026-10-20", "--env", str(self.here / "lens_bundle_2.env"),
             *args], capture_output=True, text=True)

    @unittest.skipUnless(Path("/references/bin/build_index.py").is_file(), "reference store not bound")
    def test_imports_writes_the_record_and_the_index_passes(self):
        result = self.importer()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("2 file(s)", result.stdout)
        self.assertIn("build_index.py --check: exit 0", result.stdout)
        import yaml
        rec = yaml.safe_load((self.target / "BUILD.yaml").read_text())
        self.assertEqual((rec["source"], rec["version"], str(rec["date"])), ("ensembl-116-107", "2", "2026-10-20"))
        self.assertEqual(rec["supersedes"]["path"], "../ensembl-116-107-1")
        self.assertEqual([f["name"] for f in rec["files"]],
                         ["snpeff/ROS_Cfam_1.0.107/snpEff.config", "snpeff/ROS_Cfam_1.0.107/snpEffectPredictor.bin"])
        for f in rec["files"]:
            self.assertEqual(f["sha256"], sha256(self.target / f["name"]))
        self.assertIn("9-15 snvs: kept positions 1", rec["verification"][1])
        self.assertIn("snpEff ann", rec["commands"])
        self.assertIn("ensembl-116-107-2", (self.store / "index.tsv").read_text())
        self.assertNotIn("—", (self.target / "BUILD.yaml").read_text() + (self.target / "README.md").read_text())

    def test_refuses_a_build_that_exists(self):
        self.target.mkdir(parents=True)
        result = self.importer()
        self.assertEqual(result.returncode, 1)
        self.assertIn("exists already", result.stderr)

    def test_refuses_a_staged_file_that_changed(self):
        (self.staging / "bundle/snpeff/ROS_Cfam_1.0.107/snpEff.config").write_text("other\n")
        result = self.importer()
        self.assertEqual(result.returncode, 1)
        self.assertIn("has SHA-256", result.stderr)
        self.assertFalse(self.target.exists())

    def test_refuses_a_check_that_did_not_pass(self):
        path = self.staging / "check/9-15/snvs.txt"
        path.write_text(path.read_text().replace("kept positions 1", "kept positions 0"))
        result = self.importer()
        self.assertEqual(result.returncode, 1)
        self.assertIn("does not keep 1 positions", result.stderr)
        self.assertFalse(self.target.exists())
