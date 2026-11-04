"""Whether tools/repoint_assembly.py moves a stand-in RAFT assembly to a new release only when its
three checks pass, and leaves the assembly as it was when one fails.

The stand-ins: two workflows releases, each with modules/tools/alpha and modules/tools/beta (git
repositories with working trees, as a release holds them) and a stand-in raft in env/venv/bin
that does what the script asks of RAFT 1.5.2: `setup` (answers read from stdin), `run
--setup-only` (clones each module at lens-v1.9.2 and writes main.nf from the modules' params.txt
and nextflow.config from their .config files) and `update-parameters`. alpha is the same in both
releases, at a tag. beta is at a tag in the old release and on a branch one commit later in the
new one, where `align`'s script changes and `pub`'s publishDir changes. The assembly is made by
the old release's stand-in raft; its captured run has five tasks: prep (reads an input),
align (reads prep), report (reads align), pub and other. Each test builds its own copy.

Run: python3 -m unittest discover -s tests
"""
import hashlib
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

REPO = pathlib.Path(__file__).resolve().parents[1]
SCRIPT = REPO / "tools" / "repoint_assembly.py"
# Scratch lives outside the tests' folder, which is read-only where the shared code is
# installed (/agent_lib/tests); RRD_TEST_SCRATCH names another place.
SCRATCH = (pathlib.Path(os.environ.get("RRD_TEST_SCRATCH") or tempfile.gettempdir()) / "raft_run_designer_tests")
RELEASE_PY = pathlib.Path(
    "/proj/bgvincentlab/users/dbortone/agent_work/analysis_agent_def/shared_resources/workflows/versions/v0.1.4/env/python/bin/python3")
PY = str(RELEASE_PY) if os.access(str(RELEASE_PY), os.X_OK) else sys.executable

sys.path.insert(0, str(REPO / "tools"))
import repoint_assembly  # noqa: E402

STAND_IN_RAFT = r'''#!/usr/bin/env python3
import json, os, shlex, subprocess, sys
args = sys.argv[1:]
cwd = os.getcwd()
def opt(name):
    return args[args.index(name) + 1]
def log(pid):
    d = os.path.join(cfg()["filesystem"]["projects"], pid, ".raft")
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, "auto.raft"), "a") as fo:
        fo.write("raft " + " ".join(shlex.quote(a) for a in args) + "\n")
def cfg():
    with open(os.path.join(cwd, ".raft.cfg")) as fo:
        return json.load(fo)
if args[0] == "setup":
    answers = sys.stdin.read().split("\n")
    names = ["projects", "references", "fastqs", "bams", "vcfs", "counts", "imgs", "metadata", "shared"]
    fs = {n: (answers[i] or os.path.join(cwd, n)) for i, n in enumerate(names)}
    mods = answers[10] or "https://gitlab.com/x/modules"
    c = {"filesystem": fs, "nextflow_repos": {"nextflow_modules": mods, "nextflow_ots": answers[11] or "ots"},
         "nextflow_subgroups": {"nextflow_module_subgroups": ["tools"]}}
    with open(os.path.join(cwd, ".raft.cfg"), "w") as fo:
        json.dump(c, fo, indent=4)
    for p in fs.values():
        os.makedirs(p, exist_ok=True)
    print("Setup complete.")
elif args[0] == "run" and "--setup-only" in args:
    c = cfg(); pid = opt("--project-id")
    wf = os.path.join(c["filesystem"]["projects"], pid, "workflow")
    os.makedirs(os.path.join(wf, "modules"))
    root = c["nextflow_repos"]["nextflow_modules"]
    params, incl, conf = [], [], []
    for name in sorted(os.listdir(os.path.join(root, "tools"))):
        dest = os.path.join(wf, "modules", name)
        subprocess.run(["git", "clone", "-q", "--branch", "lens-v1.9.2", os.path.join(root, "tools", name), dest],
                       check=True, stderr=subprocess.DEVNULL)
        params += open(os.path.join(dest, "params.txt")).read().splitlines()
        incl.append("include { %s } from './modules/%s/%s.nf'" % (name, name, name))
        conf += open(os.path.join(dest, name + ".config")).read().splitlines()
    with open(os.path.join(wf, "main.nf"), "w") as fo:
        fo.write("\n".join(["/*Parameters*/", "params.project_identifier = '%s'" % pid] + params + ["/*Inclusions*/"] + incl) + "\n")
    with open(os.path.join(wf, "nextflow.config"), "w") as fo:
        fo.write('singularity {\n  cacheDir = "%s"\n}\n' % c["filesystem"]["imgs"] + "\n".join(conf) + "\n")
    log(pid)
elif args[0] == "update-parameters":
    c = cfg(); pid = opt("--dest-project")
    main = os.path.join(c["filesystem"]["projects"], pid, "workflow", "main.nf")
    lines = open(main).read().splitlines()
    for line in open(opt("--source-config")).read().splitlines():
        if not line.startswith("params."):
            continue
        key = line.split("=")[0].strip()
        hit = [i for i, l in enumerate(lines) if l.split("=")[0].strip() == key]
        if hit:
            lines[hit[0]] = line
    with open(main, "w") as fo:
        fo.write("\n".join(lines) + "\n")
    log(pid)
else:
    sys.exit("stand-in raft: unknown command %r" % args)
'''

BETA_NF = '''process align {
    label 'big'
    publishDir "${params.out}/align"

    input:
    path x

    output:
    path 'y'

    script:
    """
    python3 - <<EOF
def helper():
    return {1: 2}
EOF
    %(align)s
    """
}

def fmt(v) {
    return %(fmt)s
}

process pub {
    publishDir %(pub)s
    input:
    path x
    output:
    path 'z'
    script:
    """
    cp ${x} z ${fmt(x)}
    """
}
'''
ALPHA_NF = '''include { pub as pub2 } from '../beta/beta.nf'

process prep {
    input:
    path ref
    output:
    path 'p'
    script:
    """
    cat ${ref} > p
    """
}

process report {
    input:
    path y
    output:
    path 'r'
    script:
    """
    cp ${y} r
    """
}

process other {
    output:
    path 'o'
    script:
    """
    echo > o
    """
}
'''
BETA_OLD = {"align": "cat ${x} > y", "fmt": "v", "pub": '"${params.out}/pub"'}
BETA_NEW = {"align": "cat ${x} ${x} > y", "fmt": "v", "pub": '"${params.out}/pub2", mode: \'link\''}


def sh(*cmd, cwd=None, inp=None):
    env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t",
               GIT_COMMITTER_EMAIL="t@t")
    return subprocess.run(list(cmd), cwd=cwd, check=True, universal_newlines=True, input=inp,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env).stdout.strip()


def commit_all(repo, msg):
    sh("git", "-C", repo, "add", "-A")
    sh("git", "-C", repo, "commit", "-q", "-m", msg)
    return sh("git", "-C", repo, "rev-parse", "HEAD")


def sha(path):
    return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()


def hexdir(n):
    h = hashlib.md5(str(n).encode()).hexdigest()
    return h[:2], h[2:]


class Fixture:
    """Two releases, an assembly made from the old one, a captured run of five tasks."""

    def __init__(self, base, beta_new=None, beta_new_params=None, beta_old_params=None):
        self.base = pathlib.Path(base)
        self.src = self.base / "src"
        self.make_sources(beta_new or BETA_NEW, beta_new_params, beta_old_params)
        self.old = self.make_release("v_old", {"alpha": ("tag", self.a1), "beta": ("tag", self.b1)})
        self.new = self.make_release("v_new", {"alpha": ("tag", self.a1), "beta": ("branch", self.b2)})
        self.make_assembly()
        self.make_run()

    def make_sources(self, beta_new, beta_new_params, beta_old_params=None):
        for name in ("alpha", "beta"):
            d = self.src / name
            d.mkdir(parents=True)
            sh("git", "-c", "init.defaultBranch=main", "init", "-q", str(d))
        a = self.src / "alpha"
        (a / "alpha.nf").write_text(ALPHA_NF)
        (a / "params.txt").write_text("params.alpha$prep$opt = 'x'\n")
        # RAFT writes the sample-multiplier switch false at setup; the stand-in takes it from here.
        (a / "alpha.config").write_text("process { withName: 'prep' { container = 'alpha:1' } }\n"
                                        "params.use_sample_multipliers = false\n")
        self.a1 = commit_all(str(a), "alpha 1")
        sh("git", "-C", str(a), "tag", "lens-v1.9.2")
        b = self.src / "beta"
        (b / "beta.nf").write_text(BETA_NF % BETA_OLD)
        (b / "params.txt").write_text(beta_old_params or "params.beta$align$opt = 'a'\n")
        (b / "beta.config").write_text("process { withName: 'align' { container = 'beta:1' } }\n")
        (b / "README.md").write_text("beta\n")
        (b / "data.gz").write_bytes(b"\x1f\x8b\x08\x00binary")
        self.b1 = commit_all(str(b), "beta 1")
        sh("git", "-C", str(b), "tag", "lens-v1.9.2")
        (b / "beta.nf").write_text(BETA_NF % beta_new)
        (b / "data.gz").write_bytes(b"\x1f\x8b\x08\x00binarz")
        if beta_new_params or beta_old_params:
            (b / "params.txt").write_text(beta_new_params or "params.beta$align$opt = 'a'\n")
        self.b2 = commit_all(str(b), "beta 2")

    def make_release(self, version, refs):
        rel = self.base / "versions" / version
        (rel / "env" / "venv" / "bin").mkdir(parents=True)
        raft = rel / "env" / "venv" / "bin" / "raft"
        raft.write_text(STAND_IN_RAFT)
        raft.chmod(0o755)
        (rel / "env" / "venv" / "bin" / "activate").write_text("")
        for name, (kind, commit) in refs.items():
            dest = rel / "modules" / "tools" / name
            sh("git", "clone", "-q", str(self.src / name), str(dest))
            if kind == "branch":
                sh("git", "-C", str(dest), "branch", "lens-v1.9.2", commit)
        return rel

    def make_assembly(self):
        self.root = self.base / "raft" / "lens_01"
        self.root.mkdir(parents=True)
        fs = {n: str(self.root / n) for n in ("projects", "references", "imgs", "shared")}
        cfg = {"filesystem": fs,
               "nextflow_repos": {"nextflow_modules": str(self.old / "modules"), "nextflow_ots": "ots"},
               "nextflow_subgroups": {"nextflow_module_subgroups": ["tools"]}}
        (self.root / ".raft.cfg").write_text(json.dumps(cfg, indent=4))
        for p in fs.values():
            os.makedirs(p, exist_ok=True)
        raft = str(self.old / "env" / "venv" / "bin" / "raft")
        sh(raft, "run", "--project-id", "lens_01", "--workflow", "lens", "--manifest", "/x/samples.tsv",
           "--setup-only", "--skip-downloads", cwd=str(self.root))
        self.params = self.base / "lens.canine.config"
        self.params.write_text("params.alpha$prep$opt = 'canine'\n")
        sh(raft, "update-parameters", "--source-config", str(self.params), "--dest-project", "lens_01", cwd=str(self.root))
        self.pdir = self.root / "projects" / "lens_01"

    def make_run(self):
        p = self.pdir
        store = self.base / "store"
        (store / "db").mkdir(parents=True)
        (store / "ref.fa").write_text(">1\nACGT\n")
        (store / "db" / "a.bin").write_text("aaaa")
        (store / "db" / "b.bin").write_text("bbbb")
        (p / "references").mkdir()
        os.symlink(str(store / "ref.fa"), str(p / "references" / "ref.fa"))
        os.symlink(str(store / "db"), str(p / "references" / "db"))
        img = self.root / "imgs" / "beta-1.img"
        img.write_bytes(b"image-bytes")
        work = p / "work"
        names = ["wf:prep (a)", "wf:align (a)", "wf:report (a)", "wf:pub (a)", "wf:other (a)"]
        status = ["COMPLETED", "CACHED", "COMPLETED", "CACHED", "COMPLETED"]
        self.task = {}
        for i, n in enumerate(names):
            a, b = hexdir(i)
            d = work / a / b
            d.mkdir(parents=True)
            (d / ".command.sh").write_text("echo %s\n" % n)
            (d / ".command.run").write_text("singularity exec %s\n" % img)
            self.task[n.split(":")[1].split()[0]] = (a + "/" + b[:6], d)
        os.symlink(str(store / "ref.fa"), str(self.task["prep"][1] / "ref.fa"))
        (self.task["prep"][1] / "p").write_text("p")
        os.symlink(str(self.task["prep"][1] / "p"), str(self.task["align"][1] / "p"))
        (self.task["align"][1] / "y").write_text("y")
        os.symlink(str(self.task["align"][1] / "y"), str(self.task["report"][1] / "y"))
        os.symlink(str(store / "db"), str(self.task["pub"][1] / "db"))
        logs = p / "logs" / ".nextflow"
        logs.mkdir(parents=True)
        (logs / "history").write_text(
            "2026-10-19 20:52:21\t10m\tfake_run\tOK\tabc\tsess\tnextflow run main.nf\n")
        cap = self.root / "provenance" / "lens_01" / "fake_run-20261020T000000Z"
        (cap / "records").mkdir(parents=True)
        (cap / "about.tsv").write_text("run_name\tfake_run\nrun_status\tOK\n")
        rows = ["module\tcommit\torigin\tuncommitted_files"]
        for m in ("alpha", "beta"):
            d = str(p / "workflow" / "modules" / m)
            rows.append("%s\t%s\t%s\t0" % (m, sh("git", "-C", d, "rev-parse", "HEAD"),
                                           sh("git", "-C", d, "remote", "get-url", "origin")))
        (cap / "modules.tsv").write_text("\n".join(rows) + "\n")
        (cap / "images_used.sha256").write_text("%s  %s\n" % (sha(img), img))
        inp = ["link\tfile_within\tresolved\tbytes\tsha256",
               "%s\t-\t%s\t7\t%s" % (p / "references" / "ref.fa", store / "ref.fa", sha(store / "ref.fa"))]
        for f in ("a.bin", "b.bin"):
            inp.append("%s\t%s\t%s\t4\t%s" % (p / "references" / "db", f, store / "db" / f, sha(store / "db" / f)))
        (cap / "inputs.sha256.tsv").write_text("\n".join(inp) + "\n")
        trace = ["task_id\thash\tnative_id\tname\tstatus\texit"]
        for i, (n, s) in enumerate(zip(names, status)):
            trace.append("%d\t%s\t-\t%s\t%s\t0" % (i + 1, self.task[n.split(":")[1].split()[0]][0], n, s))
        (cap / "records" / "trace-20261019-1.txt").write_text("\n".join(trace) + "\n")
        self.capture = cap
        self.store = store

    def args(self, *extra):
        return [str(self.root), "--project", "lens_01", "--release", str(self.new), "--capture", str(self.capture),
                "--params-config", str(self.params), "--profile", "longleaf",
                "--nf-config", str(self.base / "overlay.config")] + list(extra)

    def run(self, *extra):
        return subprocess.run([PY, str(SCRIPT)] + self.args(*extra), universal_newlines=True,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT)

    def state(self):
        """Everything the repoint may change: clone commits, branches, refs, origins, and the files
        of .raft.cfg, workflow/ and .raft/."""
        out = {".raft.cfg": (self.root / ".raft.cfg").read_text()}
        for m in ("alpha", "beta"):
            d = str(self.pdir / "workflow" / "modules" / m)
            out[m] = (sh("git", "-C", d, "rev-parse", "HEAD"),
                      subprocess.run(["git", "-C", d, "symbolic-ref", "-q", "HEAD"], stdout=subprocess.PIPE,
                                     universal_newlines=True).stdout.strip(),
                      sh("git", "-C", d, "for-each-ref", "--format=%(objectname) %(refname)"),
                      sh("git", "-C", d, "remote", "get-url", "origin"),
                      sh("git", "-C", d, "status", "--porcelain"))
        for sub in ("workflow", ".raft"):
            for f in sorted((self.pdir / sub).iterdir()):
                if f.is_file():
                    out[sub + "/" + f.name] = f.read_text()
        return out


class RepointAssembly(unittest.TestCase):

    def setUp(self):
        SCRATCH.mkdir(exist_ok=True)
        self.tmp = tempfile.mkdtemp(dir=str(SCRATCH), prefix="test_repoint_")
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def fixture(self, **kw):
        return Fixture(self.tmp, **kw)

    def record(self, f):
        return sorted((f.root / "repoint").iterdir())[-1]

    def expected(self, f):
        rows = (self.record(f) / "expected.tsv").read_text().splitlines()
        head = rows[0].split("\t")
        return {r.split("\t")[0]: dict(zip(head, r.split("\t"))) for r in rows[1:]}

    def test_checks_only_reads_and_changes_nothing(self):
        f = self.fixture()
        before = f.state()
        p = f.run("--checks-only")
        self.assertEqual(p.returncode, 0, p.stdout)
        self.assertEqual(f.state(), before)
        self.assertIn("checked (nothing changed)", p.stdout.splitlines()[-1])
        self.assertIn("Check 1 of 3", p.stdout)
        self.assertIn("Check 2 of 3", p.stdout)
        e = self.expected(f)
        self.assertEqual(e["wf:align"]["why"], "rerun: script changed")
        self.assertEqual(e["wf:report"]["why"], "reads the output of a task that reruns")
        for proc in ("wf:prep", "wf:pub", "wf:other"):
            self.assertEqual(e[proc]["expected"], "cached", proc)
        changes = (self.record(f) / "module_changes.tsv").read_text()
        self.assertIn("pub\tsections changed: directives(publishDir)\tcached, published again", changes)
        self.assertIn("align\tsections changed: script\trerun: script changed", changes)
        self.assertNotIn("helper", changes)
        # A binary file in a module (lens_01's modules hold gzip files) is compared, not decoded.
        self.assertIn("data.gz\tfile\t-\tchanged\tnot read by a task", changes)

    def test_repoint_passes_all_three_checks(self):
        f = self.fixture()
        p = f.run()
        self.assertEqual(p.returncode, 0, p.stdout)
        lines = p.stdout.splitlines()
        self.assertTrue(lines[-1].startswith("repointed"), p.stdout)
        beta = str(f.pdir / "workflow" / "modules" / "beta")
        alpha = str(f.pdir / "workflow" / "modules" / "alpha")
        self.assertEqual(sh("git", "-C", beta, "rev-parse", "HEAD"), f.b2)
        self.assertEqual(sh("git", "-C", beta, "symbolic-ref", "HEAD"), "refs/heads/lens-v1.9.2")
        self.assertEqual(sh("git", "-C", alpha, "rev-parse", "HEAD"), f.a1)
        for d in (alpha, beta):
            self.assertTrue(sh("git", "-C", d, "remote", "get-url", "origin").startswith(str(f.new / "modules")))
        self.assertEqual(json.loads((f.root / ".raft.cfg").read_text())["nextflow_repos"]["nextflow_modules"],
                         str(f.new / "modules"))
        self.assertIn("params.alpha$prep$opt = 'canine'", (f.pdir / "workflow" / "main.nf").read_text())
        self.assertIn("main.nf: the same", p.stdout)
        self.assertIn("nextflow.config: the same", p.stdout)
        launch = lines[-3]
        self.assertTrue(launch.startswith("source "), p.stdout)
        self.assertIn("raft run --project-id lens_01 --profile longleaf", launch)
        self.assertNotIn(" -k", launch)
        self.assertNotIn("force_rerun", launch)
        # The fresh setup was made in the record's scratch directory, not in the assembly.
        self.assertTrue((self.record(f) / "fresh_setup" / "projects" / "lens_01" / "workflow" / "main.nf").is_file())

    def test_changed_image_stops_before_anything_changes(self):
        f = self.fixture()
        (f.root / "imgs" / "beta-1.img").write_bytes(b"image-bytez")
        before = f.state()
        p = f.run()
        self.assertEqual(p.returncode, 1, p.stdout)
        self.assertIn("STOPPED: check 1", p.stdout.splitlines()[-1])
        self.assertEqual(f.state(), before)
        self.assertFalse((self.record(f) / "fresh_setup").exists())

    def test_changed_input_forces_its_readers(self):
        f = self.fixture()
        (f.store / "ref.fa").write_text(">1\nACGA\n")
        p = f.run()
        self.assertEqual(p.returncode, 0, p.stdout)
        overlay = (self.record(f) / "force_rerun.config").read_text()
        self.assertIn("withName: 'wf:prep' { cache = false }", overlay)
        self.assertNotIn("wf:other", overlay)
        self.assertIn(str(self.record(f) / "force_rerun.config"), p.stdout.splitlines()[-3])
        e = self.expected(f)
        self.assertEqual(e["wf:prep"]["forced"], "yes")
        self.assertEqual(e["wf:report"]["expected"], "rerun")
        self.assertEqual(e["wf:other"]["expected"], "cached")

    def test_file_added_to_a_directory_input_forces_its_readers(self):
        f = self.fixture()
        (f.store / "db" / "c.bin").write_text("cccc")
        p = f.run("--checks-only")
        self.assertEqual(p.returncode, 0, p.stdout)
        self.assertIn("ADDED since the capture", (self.record(f) / "input_check.tsv").read_text())
        self.assertIn("withName: 'wf:pub'", (self.record(f) / "force_rerun.config").read_text())

    def test_missing_input_stops(self):
        f = self.fixture()
        (f.store / "ref.fa").unlink()
        p = f.run()
        self.assertEqual(p.returncode, 1, p.stdout)
        self.assertIn("STOPPED: check 2", p.stdout.splitlines()[-1])

    def test_fresh_setup_that_differs_stops_and_restores(self):
        f = self.fixture(beta_new_params="params.beta$align$opt = 'a'\nparams.beta$align$extra = 'b'\n")
        before = f.state()
        p = f.run()
        self.assertEqual(p.returncode, 1, p.stdout)
        self.assertIn("STOPPED: check 3", p.stdout.splitlines()[-1])
        self.assertIn("+params.beta$align$extra = 'b'", p.stdout)
        self.assertIn("Restoring the assembly", p.stdout)
        self.assertEqual(f.state(), before)
        self.assertIn("restored", (self.record(f) / "about.tsv").read_text())

    def test_parameter_the_new_release_dropped_and_no_module_reads_passes(self):
        # As lens_01 on 2026-10-21: v0.1.4 declared blastp_db_dir, v0.1.5 does not, and lens.nf
        # names it only in a comment. update-parameters leaves the line; nothing reads it.
        f = self.fixture(beta_old_params="params.beta$align$opt = 'a'\nparams.beta$align$gone = 'g'\n",
                         beta_new=dict(BETA_NEW, pub=BETA_NEW["pub"] + " // was params.beta$align$gone"))
        p = f.run()
        self.assertEqual(p.returncode, 0, p.stdout)
        self.assertTrue(p.stdout.splitlines()[-1].startswith("repointed"), p.stdout)
        self.assertIn("main.nf: differs only in 1 line(s) no task reads", p.stdout)
        self.assertIn("params.beta$align$gone = 'g'", (f.pdir / "workflow" / "main.nf").read_text())
        rows = (self.record(f) / "fresh_diff_explained.tsv").read_text()
        self.assertIn("main.nf\trepointed only\tparams.beta$align$gone = 'g'", rows)
        self.assertIn("same but for 1 explained line(s)", (self.record(f) / "about.tsv").read_text())

    def test_parameter_the_new_release_dropped_but_a_module_still_reads_stops(self):
        # A `//` inside a string must not hide the reference after it on the same line.
        f = self.fixture(beta_old_params="params.beta$align$opt = 'a'\nparams.beta$align$gone = 'g'\n",
                         beta_new=dict(BETA_NEW, align="curl http://x ${params.beta$align$gone} > y"))
        before = f.state()
        p = f.run()
        self.assertEqual(p.returncode, 1, p.stdout)
        self.assertIn("STOPPED: check 3", p.stdout.splitlines()[-1])
        self.assertIn("not explained (repointed only): params.beta$align$gone = 'g'", p.stdout)
        self.assertEqual(f.state(), before)

    def test_sample_multiplier_switch_set_by_a_launch_passes(self):
        # As lens_01: a launch made sample_multipliers.csv and set the switch true; the fresh
        # setup has no FASTQs, so neither.
        f = self.fixture()
        cfg = f.pdir / "workflow" / "nextflow.config"
        cfg.write_text(cfg.read_text().replace("params.use_sample_multipliers = false", "params.use_sample_multipliers = true"))
        (f.pdir / "inputs" / "metadata").mkdir(parents=True)
        (f.pdir / "inputs" / "metadata" / "sample_multipliers.csv").write_text("dataset,pat_name,run,multiplier\nd,p,r,1.05\n")
        p = f.run()
        self.assertEqual(p.returncode, 0, p.stdout)
        self.assertIn("nextflow.config: differs only in 2 line(s) no task reads", p.stdout)
        self.assertIn("params.use_sample_multipliers = true", cfg.read_text())

    def test_sample_multiplier_switch_without_the_csv_stops(self):
        f = self.fixture()
        cfg = f.pdir / "workflow" / "nextflow.config"
        cfg.write_text(cfg.read_text().replace("params.use_sample_multipliers = false", "params.use_sample_multipliers = true"))
        before = f.state()
        p = f.run()
        self.assertEqual(p.returncode, 1, p.stdout)
        self.assertIn("STOPPED: check 3", p.stdout.splitlines()[-1])
        self.assertIn("not explained (repointed only): params.use_sample_multipliers = true", p.stdout)
        self.assertEqual(f.state(), before)

    def test_function_a_script_calls_stops(self):
        f = self.fixture(beta_new=dict(BETA_OLD, fmt="v + 1"))
        before = f.state()
        p = f.run()
        self.assertEqual(p.returncode, 1, p.stdout)
        self.assertIn("task hash does not see", p.stdout.splitlines()[-1])
        self.assertIn("UNSEEN: called by pub", (self.record(f) / "module_changes.tsv").read_text())
        self.assertEqual(f.state(), before)

    def test_dirty_clone_stops(self):
        f = self.fixture()
        (f.pdir / "workflow" / "modules" / "beta" / "beta.nf").write_text("changed\n")
        p = f.run()
        self.assertEqual(p.returncode, 1, p.stdout)
        self.assertIn("uncommitted files", p.stdout)

    def test_capture_of_an_earlier_run_stops(self):
        f = self.fixture()
        with open(str(f.pdir / "logs" / ".nextflow" / "history"), "a") as fo:
            fo.write("2026-10-20 01:00:00\t1m\tlater_run\tOK\tabc\tsess2\tnextflow run main.nf\n")
        p = f.run()
        self.assertEqual(p.returncode, 1, p.stdout)
        self.assertIn("the last run is later_run but the capture is of fake_run", p.stdout)

    def test_running_run_stops(self):
        f = self.fixture()
        with open(str(f.pdir / "logs" / ".nextflow" / "history"), "a") as fo:
            fo.write("2026-10-20 01:00:00\t-\tfake_run\t-\tabc\tsess2\tnextflow run main.nf\n")
        p = f.run()
        self.assertEqual(p.returncode, 1, p.stdout)
        self.assertIn("has not ended", p.stdout)

    def test_report_flags_a_changed_script_shown_cached(self):
        f = self.fixture()
        self.assertEqual(f.run().returncode, 0)
        logs = f.pdir / "logs"
        def trace(align_status):
            t = logs / "trace-20261021-2.txt"
            t.write_text("task_id\thash\tname\tstatus\n1\tab/1\twf:prep (a)\tCACHED\n"
                         "2\tcd/2\twf:align (a)\t%s\n3\tef/3\twf:other (a)\tCOMPLETED\n" % align_status)
            os.utime(str(t), None)
        trace("CACHED")
        p = subprocess.run([PY, str(SCRIPT), str(f.root), "--project", "lens_01", "--report"],
                           universal_newlines=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        self.assertEqual(p.returncode, 1, p.stdout)
        self.assertIn("WRONG: script changed, yet 1 task(s) cached", p.stdout)
        self.assertEqual(p.stdout.splitlines()[-1], "1 wrong")
        trace("COMPLETED")
        p = subprocess.run([PY, str(SCRIPT), str(f.root), "--project", "lens_01", "--report"],
                           universal_newlines=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        self.assertEqual(p.returncode, 0, p.stdout)
        self.assertEqual(p.stdout.splitlines()[-1], "0 wrong")
        self.assertIn("ran again, expected cached", p.stdout)


class ParseNextflow(unittest.TestCase):

    def test_python_def_and_braces_inside_a_script_stay_in_the_process(self):
        parsed = repoint_assembly.parse_nf(BETA_NF % BETA_OLD)
        self.assertEqual(sorted(parsed["process"]), ["align", "pub"])
        self.assertEqual(sorted(parsed["def"]), ["fmt"])
        self.assertIn("def helper", parsed["process"]["align"]["script"])
        self.assertIn("publishDir", parsed["process"]["align"]["directives"])

    def test_backslash_at_the_end_of_a_script_line_keeps_the_line_count(self):
        text = 'process q {\n    script:\n    """\n    tool \\\n      --opt 1\n    """\n}\nprocess r {\n    script:\n    """\n    b\n    """\n}\n'
        parsed = repoint_assembly.parse_nf(text)
        self.assertEqual(sorted(parsed["process"]), ["q", "r"])
        self.assertIn("--opt 1", parsed["process"]["q"]["script"])

    def test_include_aliases(self):
        self.assertEqual(repoint_assembly.parse_nf(ALPHA_NF)["aliases"], {"pub2": "pub"})

    def test_code_only_blanks_comments_and_keeps_strings(self):
        text = 'a = "http://h/${params.k}" // params.c1\n/* params.c2 */ b = \'x\'\n'
        out = repoint_assembly.code_only(text)
        self.assertIn("params.k", out)
        self.assertNotIn("params.c1", out)
        self.assertNotIn("params.c2", out)
        self.assertEqual(out.count("\n"), 2)

    def test_unlabelled_script_counts_as_script(self):
        text = 'process q {\n    cpus 2\n    """\n    echo hi\n    """\n}\n'
        s = repoint_assembly.parse_nf(text)["process"]["q"]
        self.assertIn("echo hi", s["script"])
        self.assertNotIn("echo", s["directives"])


if __name__ == "__main__":
    unittest.main()
