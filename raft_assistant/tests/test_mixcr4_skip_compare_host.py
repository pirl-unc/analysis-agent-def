"""Tests for tools/mixcr4_skip_compare.sh. Run: python3 -m unittest discover -s tests

The script runs on a Longleaf login node, with Slurm, Apptainer and the MiXCR licence.
Here Nextflow runs tasks locally (MIXCR4_TEST_EXECUTOR=local) with the core cap lowered to
this image's 2 (the host keeps 4). `singularity` is a stand-in that makes each file bound
`:ro` read-only and runs the task's command on the host. `trim_galore` is a stand-in that
copies its input to the names Trim Galore writes, with a short trimming report. `mixcr` is
a stand-in that writes MiXCR 4.7.0's own reports from the synthetic host run
(tests/data/mixcr4_skip_compare/), the skip9 align report when it is given a tag pattern.
The release, v0.1.7, is the real frozen one. Neither MiXCR nor Trim Galore is run, so
these tests show the script's steps, not what either finds on real reads.
"""
import gzip
import hashlib
import os
import pathlib
import stat
import subprocess
import tempfile
import unittest

SETUP = pathlib.Path(__file__).resolve().parents[1]
SCRIPT = SETUP / "tools" / "mixcr4_skip_compare.sh"
RELEASE = pathlib.Path("/proj/bgvincentlab/users/dbortone/agent_work/analysis_agent_def/shared_resources/workflows/versions/v0.1.7")
DATA = SETUP / "tests" / "data" / "mixcr4_skip_compare"
NAME = "Xu_01_every10_200k"

SINGULARITY = r"""#!/usr/bin/env python3
import os, sys
args = sys.argv[1:]
with open('__LOG__', 'a') as fo:
    fo.write(' '.join(args) + '\n')
if args[0] == 'pull':
    open(args[args.index('--name') + 1] if '--name' in args else args[-2], 'w').close(); sys.exit(0)
if args[0] == '--version':
    print('apptainer version 1.3.0'); sys.exit(0)
rest = args[1:]
with_value = {'-B', '--bind', '--pwd', '-W', '--workdir', '--env', '--home', '-H'}
i = 0
while rest[i].startswith('-'):
    if rest[i] in ('-B', '--bind') and rest[i + 1].endswith(':ro'):
        path = rest[i + 1].split(':')[0]
        if os.path.isfile(path):
            os.chmod(path, 0o400)
    i += 2 if rest[i] in with_value else 1
os.execvp(rest[i + 1], rest[i + 1:])
"""

TRIM_GALORE = r"""#!/usr/bin/env python3
import shutil, sys
args = sys.argv[1:]
with open('__TRIMS__', 'a') as fo:
    fo.write(' '.join(args) + '\n')
base = args[args.index('--basename') + 1]
fqs = [a for a in args if a.endswith('.fastq.gz')]
for i, fq in enumerate(fqs, 1):
    shutil.copy(fq, f'{base}_val_{i}.fq.gz')
    open(f'{fq}_trimming_report.txt', 'w').write(
        'Total reads processed:                   1\nReads with adapters:                     0 (0.0%)\n')
open(f'{fqs[1]}_trimming_report.txt', 'a').write('Number of sequence pairs removed because at least one read was shorter than the length cutoff (20 bp): 0 (0.00%)\n')
"""

SRUN = """#!/bin/sh
while [ "$1" != singularity ]; do shift; done
exec "$@"
"""

FASTQC = r"""#!/usr/bin/env python3
import os, sys
args = sys.argv[1:]
out = args[args.index('-o') + 1]
for fq in [a for a in args if a.endswith('.fastq.gz')]:
    base = os.path.basename(fq)[:-len('.fastq.gz')]
    open(os.path.join(out, base + '_fastqc.zip'), 'w').write('stand-in\n')
"""

MULTIQC = r"""#!/usr/bin/env python3
import os, sys
args = sys.argv[1:]
with open('__MULTIQC__', 'a') as fo:
    fo.write(' '.join(args) + '\n')
out = args[args.index('-o') + 1]
os.makedirs(out, exist_ok=True)
open(os.path.join(out, 'multiqc_report.html'), 'w').write('stand-in\n')
"""

MIXCR = r"""#!/usr/bin/env python3
import os, shutil, sys
args = sys.argv[1:]
data = '__DATA__'
step = next(a for a in args if not a.startswith('-'))
def opt(name):
    return args[args.index(name) + 1] if name in args else None
with open('__CALLS__', 'a') as fo:
    fo.write(' '.join(args) + '\n')
case = 'skip9' if step == 'align' and '--tag-pattern' in args else 'preset'
kind = {'align': 'align', 'refineTagsAndSort': 'refine', 'assemble': 'assemble'}.get(step)
if kind and opt('--json-report'):
    shutil.copy(f'{data}/{case}/takara_umi-synthetic-ar-synthetic.{kind}.report.json', opt('--json-report'))
if opt('--report'):
    open(opt('--report'), 'w').write('Version: 4.7.0 (stand-in)\n')
for name in ('--not-aligned-R1', '--not-aligned-R2'):
    if opt(name):
        open(opt(name), 'w').write('not aligned\n')
if step == 'exportReads':
    vdjca = [a for a in args if a.endswith('.vdjca')][0]
    if 'saved-reads' not in open(vdjca).read():
        sys.exit("VDJCA file doesn't contain original reads (perform align action with -g / --save-reads option).")
    for path in args[-2:]:
        open(path, 'w').write('aligned\n')
    sys.exit(0)
out = args[-1]
if step == 'exportClones':
    shutil.copy(f'{data}/preset/takara_umi-synthetic-ar-synthetic.clones_TRB.tsv', out.replace('.tsv', '_TRB.tsv') if out.endswith('.tsv') else out)
else:
    saved = ' saved-reads' if step == 'align' and '--save-reads' in args else ''
    open(out, 'w').write('stand-in' + saved + '\n')
"""


@unittest.skipUnless(RELEASE.is_dir(), "release v0.1.7 is not bound")
class SkipCompareHostTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=str(SETUP / "scratch"))
        self.dir = pathlib.Path(self.tmp.name)
        self.bin = self.dir / "bin"
        self.bin.mkdir()
        self.log = self.dir / "singularity.log"
        self.calls = self.dir / "mixcr_calls.txt"
        self.trims = self.dir / "trim_galore_calls.txt"
        self.multiqc_calls = self.dir / "multiqc_calls.txt"
        for name, text in (("singularity", SINGULARITY), ("mixcr", MIXCR), ("trim_galore", TRIM_GALORE),
                           ("srun", SRUN), ("fastqc", FASTQC), ("multiqc", MULTIQC)):
            path = self.bin / name
            path.write_text(text.replace("__LOG__", str(self.log)).replace("__CALLS__", str(self.calls))
                            .replace("__DATA__", str(DATA)).replace("__TRIMS__", str(self.trims))
                            .replace("__MULTIQC__", str(self.multiqc_calls)))
            path.chmod(path.stat().st_mode | stat.S_IXUSR)
        self.lic_dir = self.dir / "licenses" / "mixcr"
        self.lic_dir.mkdir(parents=True)
        self.lic = self.lic_dir / "mi.license"
        self.lic.write_text("not a key\n")
        self.lic.chmod(0o600)
        self.lic_dir.chmod(0o2700)
        self.input = self.dir / "input"
        self.input.mkdir()
        self.sha = {}
        for mate in ("R1", "R2"):
            path = self.input / f"{NAME}_{mate}.fastq.gz"
            with gzip.open(path, "wt") as fo:
                fo.write(f"@M:1:0 {mate[1]}:N:0:1\nACGT\n+\nIIII\n")
            self.sha[mate] = hashlib.sha256(path.read_bytes()).hexdigest()

    def tearDown(self):
        for path in self.dir.rglob("*"):
            if path.is_file() and not path.is_symlink():
                path.chmod(0o600)
        self.tmp.cleanup()

    def run_script(self, **extra):
        env = {k: v for k, v in os.environ.items() if not k.startswith(("NXF_", "JAVA_HOME"))}
        env.update(PATH=f"{self.bin}:{env['PATH']}", MIXCR4_TEST_LICENSE=str(self.lic),
                   MIXCR4_TEST_OUT_ROOT=str(self.dir / "out"), MIXCR4_TEST_EXECUTOR="local", MIXCR4_TEST_CPUS="2",
                   MIXCR4_TEST_INPUT=str(self.input), MIXCR4_TEST_SRUN=str(self.bin / "srun"), MIXCR4_TEST_IMGS=str(self.dir / "imgs"),
                   MIXCR4_TEST_R1_SHA256=self.sha["R1"], MIXCR4_TEST_R2_SHA256=self.sha["R2"])
        env.update(extra)
        return subprocess.run(["bash", str(SCRIPT)], capture_output=True, text=True, env=env)

    def test_runs_both_cases_from_the_release_and_prints_the_comparison(self):
        proc = self.run_script()
        out = proc.stdout + proc.stderr
        self.assertEqual(proc.returncode, 0, out)
        self.assertIn("licence file mode 600, directory mode 2700", out)
        self.assertIn(f"input R1 {self.input}/{NAME}_R1.fastq.gz: SHA-256 as recorded", out)
        self.assertIn("release v0.1.7 tools/mixcr a2880fd8c69f53767fae0586b67b47c1d7b5edd1", out)
        self.assertIn("release v0.1.7 subworkflows/immuno b22c3faf4479a85fb21d7464ec8c7c4d41ac9962", out)
        for case in ("preset", "skip9", "skip9_trimmed"):
            self.assertIn(f"== run {case}: ", out)
            self.assertIn(f"== run {case} finished ", out)
        self.assertIn("read 1 starts at base (0-based): 5 in 37", out)
        self.assertIn("read 1 starts at base (0-based): 9 in 37", out)
        self.assertIn("== comparison: preset against skip9", out)
        self.assertIn("== comparison: skip9 against skip9_trimmed", out)
        self.assertIn("shared clonotypes: 3; only in preset: 0", out)
        self.assertIn("shared clonotypes: 3; only in skip9: 0", out)
        self.assertIn("== Trim Galore reports", out)
        self.assertIn("Reads with adapters:", out)
        self.assertIn("Number of sequence pairs removed", out)
        self.assertIn("skip comparison finished:", out)
        self.assertNotIn("not a key", out)
        logs = list((self.dir / "out").glob("*.log"))
        self.assertEqual(len(logs), 1)
        self.assertIn("skip comparison finished:", logs[0].read_text())

    def test_modules_come_from_the_release_not_the_development_clone(self):
        proc = self.run_script()
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        run = [r for r in (self.dir / "out").iterdir() if r.is_dir()][0]
        for name in ("mixcr", "immuno"):
            self.assertTrue(os.readlink(run / "modules" / name).startswith(str(RELEASE / "modules")))

    def test_only_the_skip9_cases_pass_a_tag_pattern_and_every_task_gets_the_caps(self):
        proc = self.run_script()
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        aligns = [l for l in self.calls.read_text().splitlines() if l.split()[-1].endswith(".vdjca")
                  and "align" in l.split()[:3]]
        self.assertEqual(len(aligns), 3, self.calls.read_text())
        tagged = [l for l in aligns if "--tag-pattern" in l]
        self.assertEqual(len(tagged), 2)
        for line in tagged:
            self.assertIn(r"^N{9}(R1:*) \ ^(UMI:N{12})N{10}(R2:*)", line)
        untagged = [l for l in aligns if "--tag-pattern" not in l][0]
        self.assertIn(f"{NAME}_R1.fastq.gz {NAME}_R2.fastq.gz", untagged)
        run = [r for r in (self.dir / "out").iterdir() if r.is_dir()][0]
        config = (run / "nextflow.config").read_text()
        for cap in ("-> 2 }", "-> 16.GB }", "-> 8.h }", "executor.exitReadTimeout = '30 min'", f"-B {self.input}"):
            self.assertIn(cap, config)

    def test_stops_before_nextflow_on_an_input_whose_checksum_differs(self):
        proc = self.run_script(MIXCR4_TEST_R2_SHA256="0" * 64)
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn(f"STOP: {self.input}/{NAME}_R2.fastq.gz has SHA-256 {self.sha['R2']}, not {'0' * 64}",
                      proc.stdout)
        self.assertNotIn("== run", proc.stdout)

    def test_stops_on_a_licence_readable_by_others(self):
        self.lic.chmod(0o644)
        proc = self.run_script()
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("STOP: the licence file grants access to group or other", proc.stdout)
        self.assertNotIn("== run", proc.stdout)

    def test_only_the_trimmed_case_runs_trim_galore_without_5_prime_clipping(self):
        proc = self.run_script()
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        trims = self.trims.read_text().splitlines()
        self.assertEqual(len(trims), 1, trims)
        self.assertIn("--paired", trims[0])
        self.assertNotIn("--clip", trims[0])
        self.assertNotIn("--three_prime_clip", trims[0])
        trimmed_align = [l for l in self.calls.read_text().splitlines()
                         if "align" in l.split()[:3] and "trimmed" in l]
        self.assertEqual(len(trimmed_align), 1)
        self.assertIn("dotti-Xu_01-ar-every10-200k_1.trimmed.fq.gz dotti-Xu_01-ar-every10-200k_2.trimmed.fq.gz",
                      trimmed_align[0])
        self.assertIn("--tag-pattern", trimmed_align[0])


    def test_keeps_mixcr_s_alignments_and_clones_beside_each_table(self):
        proc = self.run_script()
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        run = [r for r in (self.dir / "out").iterdir() if r.is_dir()][0]
        for case in ("preset", "skip9", "skip9_trimmed"):
            keep = run / case / "samps" / "dotti" / "Xu_01" / "ar-every10-200k" / "mixcr4"
            for name in ("dotti-Xu_01-ar-every10-200k.vdjca", "dotti-Xu_01-ar-every10-200k.refined.vdjca",
                         "dotti-Xu_01-ar-every10-200k.clns"):
                path = keep / name
                self.assertTrue(path.is_file() and not path.is_symlink(), path)
                self.assertIn(f"kept for further MiXCR runs: {path} (", proc.stdout)

    def test_exports_aligned_and_not_aligned_reads_and_runs_fastqc_and_multiqc(self):
        proc = self.run_script()
        out = proc.stdout + proc.stderr
        self.assertEqual(proc.returncode, 0, out)
        run = [r for r in (self.dir / "out").iterdir() if r.is_dir()][0]
        calls = self.calls.read_text().splitlines()
        aligns = [l for l in calls if "align" in l.split()[:3] and l.split()[-1].endswith(".vdjca")]
        for case in ("preset", "skip9", "skip9_trimmed"):
            keep = run / case / "samps" / "dotti" / "Xu_01" / "ar-every10-200k" / "mixcr4"
            for kind in ("aligned", "not_aligned"):
                for mate in ("R1", "R2"):
                    path = keep / f"{case}.{kind}_{mate}.fastq.gz"
                    self.assertTrue(path.is_file(), path)
                    self.assertTrue((run / "qc" / f"{case}.{kind}_{mate}_fastqc.zip").is_file())
            self.assertEqual(len([l for l in aligns if f"--not-aligned-R1 {case}.not_aligned_R1.fastq.gz" in l]), 1)
            self.assertEqual(len([l for l in aligns if f"--save-reads --not-aligned-R1 {case}." in l]), 1)
        exports = [l for l in calls if l.startswith("exportReads")]
        self.assertEqual(len(exports), 3)
        for line in exports:
            self.assertIn("-Duser.home=", line)
            self.assertIn("dotti-Xu_01-ar-every10-200k.vdjca ", line)
        binds = [l for l in self.log.read_text().splitlines() if "mixcr exportReads" in l]
        self.assertEqual(len(binds), 3)
        for line in binds:
            self.assertIn(f"-B {self.lic}:{self.lic}:ro", line)
            self.assertIn(f"--env MI_LICENSE_FILE={self.lic}", line)
        for mate in ("R1", "R2"):
            self.assertTrue((run / "qc" / f"{NAME}_{mate}_fastqc.zip").is_file())
        self.assertIn("FastQC reports: 14", out)
        self.assertTrue(list((run / "qc").glob("*trimming_report.txt")))
        self.assertIn(f"MultiQC report: {run}/qc/multiqc/multiqc_report.html", out)
        pulls = [l for l in self.log.read_text().splitlines() if l.startswith("pull") and "multiqc" in l]
        self.assertEqual(len(pulls), 1)
        self.assertIn("multiqc@sha256:ceace1ca5329886d92600c225d34a523020c163b1599403e44c8d895d2dfb2a2", pulls[0])

if __name__ == "__main__":
    unittest.main()
