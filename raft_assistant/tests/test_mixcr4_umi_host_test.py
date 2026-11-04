"""Tests for tools/mixcr4_umi_host_test.sh. Run: python3 -m unittest discover -s tests

The script runs on a Longleaf login node, with Slurm, Apptainer and the MiXCR licence.
Here, Slurm and Apptainer are stand-ins and Nextflow runs tasks locally
(MIXCR4_TEST_EXECUTOR=local): `srun` runs its command directly; `singularity` writes an
empty image for `pull`, makes each file bound `:ro` read-only, as the bind would, and
runs the task's command on the host for `exec`. `mixcr` is a stand-in that writes the
reports and a clonotype table with the counts MiXCR's UMI correction gives on the pair; like MiXCR
4.7.0 under Java 17, it first creates <user.home>/.mi, with user.home from -Duser.home or
else from a read-only stand-in for the passwd home, never from HOME. `module` is a
stand-in only where a test supplies one through MIXCR4_TEST_MODULE_INIT. The
development clone and the release are the real ones, read-only to the test. MiXCR is not
run, so these tests show the script's steps, not what MiXCR counts.
"""
import os
import pathlib
import shutil
import stat
import subprocess
import tempfile
import unittest

SETUP = pathlib.Path(__file__).resolve().parents[1]
SCRIPT = SETUP / "tools" / "mixcr4_umi_host_test.sh"
RELEASE = pathlib.Path("/proj/bgvincentlab/users/dbortone/agent_work/analysis_agent_def/shared_resources/workflows/versions/v0.1.6")
DEV = pathlib.Path("/proj/bgvincentlab/users/dbortone/workflows_dev/repo/modules")

SRUN = """#!/bin/sh
while [ "$1" != bash ]; do shift; done
exec "$@"
"""

SINGULARITY = r"""#!/usr/bin/env python3
import os, sys
args = sys.argv[1:]
with open('__LOG__', 'a') as fo:
    fo.write(' '.join(args) + '\n')
if args[0] == 'pull':
    open(args[args.index('--name') + 1], 'w').close(); sys.exit(0)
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

MIXCR = r"""#!/usr/bin/env python3
import os, sys
args = sys.argv[1:]
homes = [a[len('-Duser.home='):] for a in args if a.startswith('-Duser.home=')]
user_home = homes[-1] if homes else '__PASSWD_HOME__'
try:
    os.makedirs(os.path.join(user_home, '.mi'), exist_ok=True)
except OSError:
    sys.exit('java.nio.file.FileSystemException: ' + user_home + ': Read-only file system')
with open('__HOMES__', 'a') as fo:
    fo.write(user_home + '\n')
def opt(name):
    return args[args.index(name) + 1] if name in args else None
for name in ('--report', '--json-report'):
    if opt(name):
        text = 'MiXCR version: 4.7.0 (stand-in)\n' if args[0] == 'align' else ''
        if args[0] == 'refineTagsAndSort':
            text += 'Number of corrected UMIs: 1\n'
        open(opt(name), 'w').write(text)
out = args[-1]
if args[0] == 'exportClones':
    rows = [['cloneId', 'readCount', 'uniqueMoleculeCount', 'aaSeqCDR3'],
            ['0', '13', '3', 'CASGDGGTGGPSYEQYF'],
            ['1', '9', '3', 'CASSIGGTGGAPNTEVFF'],
            ['2', '7', '1', 'CASSQEGDRGPNYAEQFF']]
    open(out, 'w').write(''.join('\t'.join(r) + '\n' for r in rows))
else:
    open(out, 'w').write('stand-in\n')
"""


@unittest.skipUnless(RELEASE.is_dir() and DEV.is_dir(), "the release or the development clone is not bound")
class HostTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=str(SETUP / "scratch"))
        self.dir = pathlib.Path(self.tmp.name)
        self.bin = self.dir / "bin"
        self.bin.mkdir()
        self.log = self.dir / "singularity.log"
        self.homes = self.dir / "homes.txt"
        self.passwd_home = self.dir / "nas_home"
        self.passwd_home.mkdir()
        self.passwd_home.chmod(0o555)
        for name, text in (("srun", SRUN), ("singularity", SINGULARITY), ("mixcr", MIXCR)):
            path = self.bin / name
            path.write_text(text.replace("__LOG__", str(self.log)).replace("__HOMES__", str(self.homes))
                            .replace("__PASSWD_HOME__", str(self.passwd_home)))
            path.chmod(path.stat().st_mode | stat.S_IXUSR)
        self.lic_dir = self.dir / "licenses" / "mixcr"
        self.lic_dir.mkdir(parents=True)
        self.lic = self.lic_dir / "mi.license"
        self.lic.write_text("not a key\n")
        self.lic.chmod(0o600)
        self.lic_dir.chmod(0o700)

    def tearDown(self):
        self.passwd_home.chmod(0o755)
        for path in self.dir.rglob("*"):
            if path.is_file() and not path.is_symlink():
                path.chmod(0o600)
        self.tmp.cleanup()

    def run_script(self, **extra):
        env = {k: v for k, v in os.environ.items() if not k.startswith(("NXF_", "JAVA_HOME"))}
        env.update(PATH=f"{self.bin}:{env['PATH']}", MIXCR4_TEST_LICENSE=str(self.lic),
                   MIXCR4_TEST_OUT_ROOT=str(self.dir / "out"), MIXCR4_TEST_EXECUTOR="local",
                   MIXCR4_TEST_SRUN=str(self.bin / "srun"))
        env.update(extra)
        return subprocess.run(["bash", str(SCRIPT)], capture_output=True, text=True, env=env)

    def move_runtime_out_of_path(self):
        runtime = self.dir / "apptainer_module_bin"
        runtime.mkdir()
        (self.bin / "singularity").rename(runtime / "singularity")
        return runtime

    def test_runs_both_cases_and_reports_the_comparison(self):
        proc = self.run_script()
        out = proc.stdout + proc.stderr
        self.assertEqual(proc.returncode, 0, out)
        self.assertIn("licence file mode 600, directory mode 700", out)
        self.assertIn("tools/mixcr ", out)
        self.assertIn("== result preset", out)
        self.assertIn("== result skip9", out)
        self.assertEqual(out.count(", as predicted ("), 4, out)
        self.assertNotIn("NOT AS PREDICTED", out)
        self.assertIn("MiXCR version: 4.7.0", out)
        self.assertIn("Number of corrected UMIs: 1", out)
        self.assertIn("host test finished:", out)
        self.assertNotIn("not a key", out)
        logs = list((self.dir / "out").glob("*.log"))
        self.assertEqual(len(logs), 1)
        self.assertIn("host test finished:", logs[0].read_text())
        pulls = [l for l in self.log.read_text().splitlines() if l.startswith("pull")]
        self.assertTrue(pulls and all("mixcr@sha256:f4d4e5f5" in l for l in pulls))
        self.assertIn("container runtime ", out)
        self.assertNotIn("loading the apptainer module", out)

    def test_every_mixcr_call_gets_a_home_inside_its_own_task(self):
        proc = self.run_script()
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        homes = self.homes.read_text().splitlines()
        self.assertEqual(len(homes), 8)
        self.assertEqual(len(set(homes)), 8)
        for home in homes:
            self.assertTrue(home.endswith("/.mixcr4_home"), home)
            self.assertIn("/work/", home)
        self.assertEqual(list(self.passwd_home.iterdir()), [])

    def test_loads_the_apptainer_module_when_singularity_is_absent(self):
        runtime = self.move_runtime_out_of_path()
        init = self.dir / "lmod_init.sh"
        init.write_text('module() { if [ "$1 $2" = "load apptainer" ]; then '
                        f'export PATH="{runtime}:$PATH"; else return 1; fi; }}\n')
        proc = self.run_script(MIXCR4_TEST_MODULE_INIT=str(init))
        out = proc.stdout + proc.stderr
        self.assertEqual(proc.returncode, 0, out)
        self.assertIn("loading the apptainer module: singularity is not on PATH", out)
        self.assertIn(f"container runtime {runtime}/singularity: apptainer version", out)
        self.assertEqual(out.count(", as predicted ("), 4, out)
        self.assertNotIn("NOT AS PREDICTED", out)

    def test_stops_before_nextflow_when_no_runtime_can_be_found(self):
        self.move_runtime_out_of_path()
        proc = self.run_script()
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("STOP: no singularity command, and no module provided one; "
                      "run: module load apptainer/1.5.0", proc.stdout)
        self.assertNotIn("== run", proc.stdout)
        self.assertNotIn("N E X T F L O W", proc.stdout)
        self.assertEqual([p.suffix for p in (self.dir / "out").iterdir()], [".log"])

    def test_skip9_passes_its_tag_pattern_and_preset_passes_none(self):
        proc = self.run_script()
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        runs = [r for r in (self.dir / "out").iterdir() if r.is_dir()]
        self.assertEqual(len([r for r in runs if r.name != "imgs"]), 1)
        run = [r for r in runs if r.name != "imgs"][0]
        scripts = {case: "".join(p.read_text() for p in (run / case).glob("work/*/*/.command.sh")
                                 if "mixcr align" in p.read_text())
                   for case in ("preset", "skip9")}
        self.assertIn(r"--tag-pattern '^N{9}(R1:*) \ ^(UMI:N{12})N{10}(R2:*)'", scripts["skip9"])
        self.assertNotIn("--tag-pattern", scripts["preset"])

    def test_stops_on_a_licence_readable_by_others(self):
        self.lic.chmod(0o644)
        proc = self.run_script()
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("STOP: the licence file grants access to group or other", proc.stdout)
        self.assertEqual([p.suffix for p in (self.dir / "out").iterdir()], [".log"])

    def test_passes_a_setgid_directory_that_grants_group_and_other_nothing(self):
        # The case that stopped the user on 2026-10-26: /proj directories inherit setgid.
        self.lic_dir.chmod(0o2700)
        proc = self.run_script()
        out = proc.stdout + proc.stderr
        self.assertEqual(proc.returncode, 0, out)
        self.assertIn("licence file mode 600, directory mode 2700", out)
        self.assertNotIn("STOP", out)

    def test_stops_on_a_directory_that_grants_group_or_other_any_access(self):
        for mode in (0o2750, 0o2710, 0o701, 0o704, 0o770):
            with self.subTest(mode=oct(mode)):
                shutil.rmtree(self.dir / "out", ignore_errors=True)
                self.lic_dir.chmod(mode)
                proc = self.run_script()
                self.assertNotEqual(proc.returncode, 0)
                self.assertIn(f"directory mode {mode:o}", proc.stdout)
                self.assertIn("STOP: the licence directory grants access to group or other", proc.stdout)
                self.assertEqual([p.suffix for p in (self.dir / "out").iterdir()], [".log"])


if __name__ == "__main__":
    unittest.main()
