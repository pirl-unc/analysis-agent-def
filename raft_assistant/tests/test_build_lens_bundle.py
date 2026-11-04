"""Tests for projects/Hess_DH82_Neoantigen_2026/lens_bundle/build_lens_bundle.sh.

The script runs on a temporary copy of its directory inside a stand-in setup, with its own
lens_bundle.env pinning five small parent files under a stand-in reference root. This image
has no apptainer, bedtools or snpEff, so a stand-in `apptainer` is first on PATH: `pull`
writes the image file, and `exec` answers the commands the script runs inside an image,
including `bedtools merge` (done here in Python) and `snpEff build` (which writes a
placeholder database after checking its inputs are in place). What is tested is what the
script refuses, derives, removes and records; whether the real images pull and the real
tools run is shown only by a host run.

As in test_create_dev_clone.py, a stand-in `sha256sum` that accepts only
`sha256sum FILE...` is first on PATH, since the host's is GNU and this image's is uutils.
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
import os, sys
log = os.environ["FAKE_LOG"]
with open(log, "a") as fo:
    fo.write(" ".join(sys.argv[1:]) + "\n")
args = sys.argv[1:]
if args == ["--version"]:
    print("apptainer version 0.0-stand-in")
    sys.exit(0)
if args[0] == "pull":
    out, uri = args[-2], args[-1]
    if os.environ.get("FAKE_PULL_FAIL") and os.environ["FAKE_PULL_FAIL"] in uri:
        print("FATAL: stand-in pull failed", file=sys.stderr)
        sys.exit(255)
    with open(out, "w") as fo:
        fo.write("" if os.environ.get("FAKE_PULL_EMPTY") else uri + "\n")
    sys.exit(0)
assert args[0] == "exec", args
i = 1
while args[i].startswith("--"):
    i += 2 if args[i] in ("--bind", "--pwd") else 1
sif, cmd = os.path.basename(args[i]), args[i + 1:]
if cmd[0] == "bedtools":
    assert sif == "bedtools.sif", sif
    if cmd[1:] == ["--version"]:
        print(os.environ.get("FAKE_BEDTOOLS_VERSION", "bedtools v2.31.1"))
        sys.exit(0)
    assert cmd[1:3] == ["merge", "-i"], cmd
    merged = []
    for line in open(cmd[3]):
        c, s, e = line.rstrip("\n").split("\t")
        s, e = int(s), int(e)
        if merged and merged[-1][0] == c and s <= merged[-1][2]:
            merged[-1][2] = max(merged[-1][2], e)
        else:
            merged.append([c, s, e])
    for c, s, e in merged:
        print(f"{c}\t{s}\t{e}")
    sys.exit(0)
assert sif == "snpeff.sif", sif
if cmd[0] == "cat":
    sys.stdout.write(os.environ["FAKE_JAR"])
elif cmd[0] == "java":
    print('openjdk version "21.0.0" stand-in', file=sys.stderr)
elif cmd == ["snpEff", "-version"]:
    print("SnpEff\t5.4a\tstand-in")
else:
    assert cmd[0] == "snpEff" and "build" in cmd and "-gtf22" in cmd, cmd
    genome = cmd[cmd.index("-v") + 1]
    data = cmd[cmd.index("-dataDir") + 1]
    config = cmd[cmd.index("-c") + 1]
    d = os.path.join(data, genome)
    for need in ("genes.gtf", "sequences.fa"):
        if not os.path.getsize(os.path.join(d, need)):
            sys.exit(f"stand-in snpEff: {need} empty")
    assert open(config).read() == f"{genome}.genome : Canis lupus familiaris\n"
    if not os.environ.get("FAKE_SNPEFF_FAIL"):
        with open(os.path.join(d, "snpEffectPredictor.bin"), "w") as fo:
            fo.write("db\n")
'''

GTF_LINES = [
    "#!genome-build ROS_Cfam_1.0",
    '1\tensembl\tgene\t100\t900\t.\t+\t.\tgene_id "g1"; gene_biotype "protein_coding";',
    '1\tensembl\texon\t100\t200\t.\t+\t.\tgene_id "g1"; transcript_biotype "protein_coding";',
    '1\tensembl\texon\t150\t300\t.\t+\t.\tgene_id "g1"; transcript_biotype "protein_coding";',
    '1\tensembl\texon\t340\t400\t.\t+\t.\tgene_id "g1"; transcript_biotype "protein_coding";',
    '1\tensembl\texon\t10\t20\t.\t+\t.\tgene_id "g2"; transcript_biotype "protein_coding";',
    '2\tensembl\texon\t500\t600\t.\t-\t.\tgene_id "g3"; transcript_biotype "lncRNA";',
    'Y\tensembl\texon\t500\t600\t.\t-\t.\tgene_id "g4"; transcript_biotype "lncRNA";',
    'X\tensembl\texon\t1000\t1100\t.\t-\t.\tgene_id "g5"; transcript_biotype "protein_coding";',
]


# Three Ensembl pep.all records: one with a gene symbol, one without, one on two lines.
PEP_IN = (
    ">ENSCAFP00845000001.1 pep primary_assembly:ROS_Cfam_1.0:1:10:99:1 gene:ENSCAFG00845000001.2"
    " transcript:ENSCAFT00845000001.3 gene_biotype:protein_coding"
    " transcript_biotype:protein_coding gene_symbol:KDSR description:a gene [Source:x]\n"
    "MKTAYIAK\n"
    ">ENSCAFP00845000002.1 pep primary_assembly:ROS_Cfam_1.0:2:10:99:-1 gene:ENSCAFG00845000002.1"
    " transcript:ENSCAFT00845000002.1 gene_biotype:protein_coding transcript_biotype:protein_coding\n"
    "MSLLTEV\n"
    ">ENSCAFP00845000003.2 pep primary_assembly:ROS_Cfam_1.0:X:5:50:1 gene:ENSCAFG00845000003.1"
    " transcript:ENSCAFT00845000003.4 gene_biotype:protein_coding"
    " transcript_biotype:protein_coding gene_symbol:TRAV21\n"
    "MAAAAAAAAA\n"
    "GG\n"
)
PEP_OUT = (
    ">ENSCAFP00845000001.1|ENSCAFT00845000001|ENSCAFG00845000001|-|-|-|KDSR|8\n"
    "MKTAYIAK\n"
    ">ENSCAFP00845000002.1|ENSCAFT00845000002|ENSCAFG00845000002|-|-|-|ENSCAFG00845000002|7\n"
    "MSLLTEV\n"
    ">ENSCAFP00845000003.2|ENSCAFT00845000003|ENSCAFG00845000003|-|-|-|TRAV21|12\n"
    "MAAAAAAAAA\n"
    "GG\n"
)
PROTEOME_NAME = "Canis_lupus_familiaris.ROS_Cfam_1.0.107.pep.all.gencode_headers.fa"
SELF_FILTER_NAME = ("Canis_lupus_familiaris.self_filter.ROS_Cfam_1.0-107.UU_Cfam_GSD_1.0-116."
                    "Dog10K_Boxer_Tasha-116.pep.gencode_headers.fa")

# Two more dogs. GSD: one sequence the base holds (MKTAYIAK), one new. Tasha: the GSD's new
# sequence, the base's two-line sequence on one line, and one new with no symbol.
GSD_IN = (
    ">ENSCAFP00805000001.1 pep primary_assembly:UU_Cfam_GSD_1.0:1:1:9:1 gene:ENSCAFG00805000001.1"
    " transcript:ENSCAFT00805000001.1 gene_biotype:protein_coding gene_symbol:KDSR\n"
    "MKTAYIAK\n"
    ">ENSCAFP00805000002.1 pep primary_assembly:UU_Cfam_GSD_1.0:1:1:9:1 gene:ENSCAFG00805000002.1"
    " transcript:ENSCAFT00805000002.1 gene_biotype:protein_coding gene_symbol:ABC1\n"
    "MKTAYIAR\n"
)
TASHA_IN = (
    ">ENSCAFP00000000001.2 pep primary_assembly:Dog10K_Boxer_Tasha:1:1:9:1 gene:ENSCAFG00000000001.2"
    " transcript:ENSCAFT00000000001.2 gene_biotype:protein_coding gene_symbol:ABC1\n"
    "MKTAYIAR\n"
    ">ENSCAFP00000000002.2 pep primary_assembly:Dog10K_Boxer_Tasha:X:1:9:1 gene:ENSCAFG00000000002.2"
    " transcript:ENSCAFT00000000002.2 gene_biotype:protein_coding gene_symbol:TRAV21\n"
    "MAAAAAAAAAGG\n"
    ">ENSCAFP00000000003.1 pep primary_assembly:Dog10K_Boxer_Tasha:2:1:9:1 gene:ENSCAFG00000000003.1"
    " transcript:ENSCAFT00000000003.1 gene_biotype:protein_coding\n"
    "MSLLTEW\n"
)
SELF_FILTER_OUT = (
    PEP_OUT.replace(">ENSCAFP", ">ensembl-107:ROS_Cfam_1.0:ENSCAFP")
    + ">ensembl-116:UU_Cfam_GSD_1.0:ENSCAFP00805000002.1|ENSCAFT00805000002|ENSCAFG00805000002|-|-|-|ABC1|8\n"
    "MKTAYIAR\n"
    ">ensembl-116:Dog10K_Boxer_Tasha:ENSCAFP00000000003.1|ENSCAFT00000000003|ENSCAFG00000000003|-|-|-|ENSCAFG00000000003|7\n"
    "MSLLTEW\n"
)


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


class BuildLensBundleTest(unittest.TestCase):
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
        shutil.copy(BUNDLE_DIR / "build_lens_bundle.sh", self.here)
        shutil.copy(BUNDLE_DIR / "rewrite_pep_headers.awk", self.here)
        shutil.copy(BUNDLE_DIR / "combine_proteomes.awk", self.here)
        self.staging = self.setup / ".staging" / "lens_bundle-ensembl-116-107-1"
        self.work = Path(f"{self.staging}.incomplete")

        self.refs = self.tmp / "references"
        self.genome = self.refs / "sp/asm/genome/e-116/genome.fa.gz"
        self.gtf = self.refs / "sp/asm/annotation/e-107/genes.gtf.gz"
        self.proteome = self.refs / "sp/asm/proteome/e-107/pep.all.fa.gz"
        self.genome.parent.mkdir(parents=True)
        self.gtf.parent.mkdir(parents=True)
        self.proteome.parent.mkdir(parents=True)
        self.genome.write_bytes(gzip.compress(b">1\nACGT\n>X\nTTGA\n"))
        self.proteome.write_bytes(gzip.compress(PEP_IN.encode()))
        self.gsd = self.refs / "sp/gsd/proteome/e-116/gsd.pep.all.fa.gz"
        self.tasha = self.refs / "sp/tasha/proteome/e-116/tasha.pep.all.fa.gz"
        for path, text in ((self.gsd, GSD_IN), (self.tasha, TASHA_IN)):
            path.parent.mkdir(parents=True)
            path.write_bytes(gzip.compress(text.encode()))
        self.write_gtf(GTF_LINES)

    def tearDown(self):
        self._tmp.cleanup()

    def write_gtf(self, lines):
        self.gtf.write_bytes(gzip.compress(("\n".join(lines) + "\n").encode()))
        self.write_env()

    def write_env(self, **override):
        real = (BUNDLE_DIR / "lens_bundle.env").read_text()
        values = dict(
            GENOME_FILE="sp/asm/genome/e-116/genome.fa.gz", GENOME_SHA256=sha256(self.genome),
            GTF_FILE="sp/asm/annotation/e-107/genes.gtf.gz", GTF_SHA256=sha256(self.gtf),
            PROTEOME_FILE="sp/asm/proteome/e-107/pep.all.fa.gz",
            PROTEOME_SHA256=sha256(self.proteome),
            GSD_PROTEOME_FILE="sp/gsd/proteome/e-116/gsd.pep.all.fa.gz",
            GSD_PROTEOME_SHA256=sha256(self.gsd),
            TASHA_PROTEOME_FILE="sp/tasha/proteome/e-116/tasha.pep.all.fa.gz",
            TASHA_PROTEOME_SHA256=sha256(self.tasha),
            SNPEFF_JAR_SHA256=hashlib.sha256(self.jar.encode()).hexdigest())
        values.update(override)
        for key, value in values.items():
            real, n = re.subn(rf'^{key}=".*"$', f'{key}="{value}"', real, flags=re.M)
            self.assertEqual(n, 1, key)
        (self.here / "lens_bundle.env").write_text(real)

    def run_script(self, *args, **env):
        return subprocess.run(["bash", str(self.here / "build_lens_bundle.sh"), *args],
                              env=dict(self.env, **env), capture_output=True, text=True)

    def assert_refused(self, result, message):
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertIn(message, result.stderr)
        self.assertFalse(self.staging.exists())

    def test_stages_the_bundle_and_its_record(self):
        result = self.run_script(str(self.refs))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("7 files, GTF 4 contigs, exome BED 2 contigs", result.stdout)
        self.assertFalse(self.work.exists())
        bundle = self.staging / "bundle"
        gtf = bundle / "Canis_lupus_familiaris.ROS_Cfam_1.0.107.gtf"
        self.assertEqual(gtf.read_bytes(), gzip.decompress(self.gtf.read_bytes()))
        # Overlapping exons merge; lncRNA exons and the gene line are left out.
        self.assertEqual((bundle / "ROS_Cfam_1.0_exome.bed").read_text(),
                         "1\t9\t20\n1\t99\t300\n1\t339\t400\nX\t999\t1100\n")
        # The 50 bp flank: a start below 0 is 0, and flanks that now overlap merge.
        self.assertEqual((bundle / "ROS_Cfam_1.0_exome.50bpflank.bed").read_text(),
                         "1\t0\t450\nX\t949\t1150\n")
        db = bundle / "snpeff" / "ROS_Cfam_1.0.107"
        self.assertEqual(sorted(p.name for p in db.iterdir()),
                         ["snpEff.config", "snpEffectPredictor.bin"])
        self.assertEqual((db / "snpEff.config").read_text(),
                         "ROS_Cfam_1.0.107.genome : Canis lupus familiaris\n")
        self.assertFalse((self.staging / "tmp").exists())

        # The proteome: decompressed, headers in the GENCODE order, sequences unchanged.
        self.assertEqual((bundle / PROTEOME_NAME).read_text(), PEP_OUT)
        self.assertEqual((self.staging / "rewrite_pep_headers.awk").read_bytes(),
                         (BUNDLE_DIR / "rewrite_pep_headers.awk").read_bytes())

        # The self-filter proteome: the base whole, tagged; a later set's record dropped
        # when an earlier set holds its sequence, even split over lines there.
        self.assertEqual((bundle / SELF_FILTER_NAME).read_text(), SELF_FILTER_OUT)
        self.assertEqual((self.staging / "combine_proteomes.awk").read_bytes(),
                         (BUNDLE_DIR / "combine_proteomes.awk").read_bytes())
        self.assertFalse(list((self.staging).glob("tmp*")))

        sums = (self.staging / "files.sha256").read_text().splitlines()
        self.assertEqual(len(sums), 7)
        for line in sums:
            digest, name = line.split("  ", 1)
            self.assertEqual(digest, sha256(bundle / name), name)

        readme = (self.staging / "README.md").read_text()
        for expected in ("sha256:ffcd7aa5cd028e8156b8412cc4c88e4f7c4bfa44c4da24ac2737f82116940559",
                         "sha256:95525286868ec349363e5b7e890d159901c4509bfc46629b5bc9431f9592bb65",
                         "bedtools v2.31.1", "SnpEff\t5.4a", 'openjdk version "21.0.0"',
                         "snpEff heap: 16 GB", "GTF, `cut -f 1 | grep -v ^# | sort | uniq`: 4.",
                         "Exome BED, `cut -f 1 | sort | uniq`: 2.",
                         "-noCheckCds -noCheckProtein -c 'bundle/snpeff/ROS_Cfam_1.0.107/snpEff.config'",
                         "- Records: 3.", "`gene_symbol:`:\n  1 (D-210).",
                         f"| awk -f rewrite_pep_headers.awk > 'bundle/{PROTEOME_NAME}'",
                         "Records: 5.",
                         "| `ensembl-107:ROS_Cfam_1.0` | 3 | 1 | 3 | 0 |",
                         "| `ensembl-116:UU_Cfam_GSD_1.0` | 2 | 0 | 1 | 1 |",
                         "| `ensembl-116:Dog10K_Boxer_Tasha` | 3 | 1 | 1 | 2 |",
                         "awk -f combine_proteomes.awk tmp/pep_ros.fa tmp/pep_gsd.fa tmp/pep_tasha.fa",
                         "awk -v tag='ensembl-116:Dog10K_Boxer_Tasha' -f rewrite_pep_headers.awk"):
            self.assertIn(expected, readme)
        pulls = [l for l in self.log.read_text().splitlines() if l.startswith("pull")]
        self.assertEqual(pulls, [
            "pull --disable-cache images/bedtools.sif docker://quay.io/biocontainers/bedtools@sha256:ffcd7aa5cd028e8156b8412cc4c88e4f7c4bfa44c4da24ac2737f82116940559",
            "pull --disable-cache images/snpeff.sif docker://quay.io/biocontainers/snpeff@sha256:95525286868ec349363e5b7e890d159901c4509bfc46629b5bc9431f9592bb65"])

    def test_heap_comes_from_the_environment(self):
        result = self.run_script(str(self.refs), SNPEFF_XMX_GB="24")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("snpEff -Xmx24g build", (self.staging / "README.md").read_text())

    def test_refuses_a_parent_with_another_checksum(self):
        self.write_env(GTF_SHA256="0" * 64)
        self.assert_refused(self.run_script(str(self.refs)), "as its BUILD.yaml records")
        self.assertFalse(self.work.exists())

    def test_a_failed_pull_stops_and_leaves_the_work_directory(self):
        result = self.run_script(str(self.refs), FAKE_PULL_FAIL="snpeff")
        self.assert_refused(result, "this command failed")
        self.assertIn("is left for inspection", result.stderr)
        self.assertTrue(self.work.is_dir())
        again = self.run_script(str(self.refs))
        self.assert_refused(again, "is left from a run that failed")

    def test_refuses_an_empty_image(self):
        self.assert_refused(self.run_script(str(self.refs), FAKE_PULL_EMPTY="1"),
                            "images/bedtools.sif is empty or missing")

    def test_refuses_another_bedtools(self):
        self.assert_refused(self.run_script(str(self.refs), FAKE_BEDTOOLS_VERSION="bedtools v2.31.0"),
                            "not bedtools v2.31.1")

    def test_refuses_another_snpeff_jar(self):
        self.write_env(SNPEFF_JAR_SHA256="1" * 64)
        self.assert_refused(self.run_script(str(self.refs)), "holds snpEff.jar with SHA-256")

    def test_refuses_an_annotation_with_no_protein_coding_transcript(self):
        self.write_gtf([l.replace('"protein_coding"', '"lncRNA"') for l in GTF_LINES])
        self.assert_refused(self.run_script(str(self.refs)), "failed")

    def test_refuses_a_proteome_header_without_a_transcript(self):
        self.proteome.write_bytes(gzip.compress(PEP_IN.replace(
            " transcript:ENSCAFT00845000002.1", "").encode()))
        self.write_env()
        result = self.run_script(str(self.refs))
        self.assert_refused(result, "this command failed")
        log = (self.work / "logs" / "pep_header_rewrite.log").read_text()
        self.assertIn("no protein, transcript: or gene: field", log)

    def test_refuses_a_proteome_with_another_checksum(self):
        self.write_env(PROTEOME_SHA256="0" * 64)
        self.assert_refused(self.run_script(str(self.refs)), "as its BUILD.yaml records")

    def test_refuses_an_added_proteome_with_another_checksum(self):
        self.write_env(TASHA_PROTEOME_SHA256="0" * 64)
        self.assert_refused(self.run_script(str(self.refs)), "as its BUILD.yaml records")

    def test_refuses_a_header_two_sets_share(self):
        """lenstools keys proteins by the full header, so a repeated one would lose a protein."""
        self.tasha.write_bytes(gzip.compress(GSD_IN.replace("MKTAYIA", "WWWWWWW").encode()))
        self.write_env(GSD_TAG="ensembl-116:X", TASHA_TAG="ensembl-116:X")
        result = self.run_script(str(self.refs))
        self.assert_refused(result, "this command failed")
        log = (self.work / "logs" / "self_filter_combine.log").read_text()
        self.assertIn("header used twice", log)

    def test_refuses_a_missing_database(self):
        self.assert_refused(self.run_script(str(self.refs), FAKE_SNPEFF_FAIL="1"),
                            "snpEffectPredictor.bin is empty or missing")

    def test_refuses_an_existing_staging_directory(self):
        self.staging.mkdir()
        result = self.run_script(str(self.refs))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("already exists", result.stderr)

    def test_refuses_a_relative_reference_root(self):
        self.assert_refused(self.run_script("references"), "is not an absolute path")

    def test_the_pins_are_the_store_builds(self):
        """The real env's parent checksums are the ones the store's BUILD.yaml files record."""
        env = (BUNDLE_DIR / "lens_bundle.env").read_text()
        pins = dict(re.findall(r'^(\w+)="(.*)"$', env, flags=re.M))
        store = Path("/references")
        if not store.is_dir():
            self.skipTest("the reference root is not bound")
        for file_key, sha_key in (("GENOME_FILE", "GENOME_SHA256"), ("GTF_FILE", "GTF_SHA256"),
                                  ("PROTEOME_FILE", "PROTEOME_SHA256"),
                                  ("GSD_PROTEOME_FILE", "GSD_PROTEOME_SHA256"),
                                  ("TASHA_PROTEOME_FILE", "TASHA_PROTEOME_SHA256")):
            build = (store / pins[file_key]).parent / "BUILD.yaml"
            text = build.read_text()
            self.assertIn(f"name: {Path(pins[file_key]).name}", text)
            self.assertIn(f"sha256: {pins[sha_key]}", text)


if __name__ == "__main__":
    unittest.main()
