#!/usr/bin/env python3
"""repoint_assembly.py: move an existing RAFT assembly to a new workflows release in place, so a
resumed run keeps the Nextflow cache of every task whose code did not change, and read the run
afterwards. This is the route the Meta-Agent made supported on 2026-10-20 (D-334); a rebuild from
nothing stays the fallback. The user runs this script on the host; it starts no Nextflow task.

    python3 repoint_assembly.py ROOT --project ID --release NEW --capture CAPTURE \\
        --params-config FILE --profile NAME [--nf-config FILE ...] [--checks-only] [--scratch DIR] \\
        [--record DIR]
    python3 repoint_assembly.py ROOT --project ID --report [--record DIR]

ROOT is the RAFT run directory (the one holding .raft.cfg, projects/, imgs/). NEW is the release
to move to (a workflows `versions/<version>/` directory with modules/ and env/venv/bin/raft).
CAPTURE is the provenance capture (tools/capture_run_provenance.sh) of the last run of the
assembly, the run whose cache the resume will reuse. --params-config is the parameter file
`raft update-parameters` writes into main.nf, and --profile and --nf-config are the profile and
the -c files of the launch line it prints.

Repoint mode, in this order. It stops at the first check that fails, and the assembly is then as
it was: checks 1 and 2 and the fresh setup change nothing in it, and a failure after the repoint
restores every file and git ref the record holds.

  0. Refuses to start unless: ROOT's .raft.cfg names a modules root other than NEW's; NEW has
     modules/ and its raft; the last run in the project's history ended (OK or ERR) and is the
     run CAPTURE describes; every module clone is clean and at the commit CAPTURE's modules.tsv
     records.
  1. Images: the SHA-256 of every image in CAPTURE's images_used.sha256 matches. A Nextflow task
     hash names a container by its name only, so an image replaced under the same name would be
     reused from the cache. On a mismatch it stops: forcing only that image's processes would mix
     two images in one run.
  2. Inputs: every row of CAPTURE's inputs.sha256.tsv still resolves to the same file with the same
     SHA-256. Every LENS process caches 'lenient' (path and size only), so a file changed in place
     at the same size would be reused. For each changed input it finds the tasks of the captured
     run that read it (a staged link to it, or its path in .command.sh) and writes
     force_rerun.config, one `cache = false` per process, which the launch line passes with -c.
     It stops if a changed input is missing, since the run would fail on it.
  -  Module differences, printed: for each clone, its commit now and the commit NEW gives for the
     same ref (a branch of that name in NEW, else the tag); for each clone that changes, process
     by process, which section changed and what the cache does with it; and the tasks of the
     captured run expected to rerun: a changed script, a forced input, a failure in the captured
     run, or an input made by a task that reruns. It stops on a change the task hash does not
     see: a top-level Groovy function a process script calls, or a file under templates/, bin/,
     lib/ or resources/.
  3. Fresh setup: in a scratch directory where no task runs (ROOT/repoint/<release>-<time>/
     fresh_setup unless --scratch), NEW's raft runs `raft setup` (answering its prompts with
     defaults and NEW's modules/), the `raft run ... --setup-only` line of the assembly's
     .raft/auto.raft, and `raft update-parameters` with --params-config. Then the assembly is
     repointed (step R below) and its main.nf and nextflow.config are compared with the fresh
     ones, the scratch path read as ROOT. On any difference it prints the difference, restores the
     assembly and stops, except for two kinds of line it explains and lists in
     fresh_diff_explained.tsv (explain_fresh_diff, added 2026-10-21 after the stop on lens_01):
     a main.nf parameter line only the repointed file holds whose name no module file reads
     outside a comment, and `params.use_sample_multipliers` true in an assembly that holds
     sample_multipliers.csv against false in the fresh setup, which holds none.
  R. The repoint, between the fresh setup and the comparison: the record of the state before it
     is written; every clone's origin is set to the same repository under NEW's modules/; a clone
     whose target differs fetches from it and checks out the target (on the branch where NEW has
     one, detached at the tag otherwise, as `git clone --branch` leaves a fresh clone); .raft.cfg
     names NEW's modules/; and NEW's raft runs `raft update-parameters` with --params-config.

  --checks-only runs step 0, checks 1 and 2 and the module differences, writes the record, and
  changes nothing in the assembly: no fresh setup, no repoint.

The verdict is the last line: `repointed`, `checked (nothing changed)`, or `STOPPED: <why>`, and
the exit status is 0, 0 or 1. When repointed, the line above it is the launch command, one line,
without -k so RAFT empties outputs/ and every cached task publishes again.

Report mode (--report), after the resumed run: reads the newest trace in the project's logs/
written after the repoint, and the record's expected.tsv. It prints each process with its counts
of cached, completed and failed tasks, and flags as WRONG any process whose script changed, or
that force_rerun.config forced, which the trace shows as CACHED. A process expected to stay cached
that ran again is listed, not flagged. Last line `N wrong`; exit 1 if any.

Everything the script finds is written under ROOT/repoint/<release>-<UTC time>/ (or --record):
about.tsv,
clones_before.tsv, refs_before/, files_before/, image_check.tsv, input_check.tsv,
module_changes.tsv, expected.tsv, force_rerun.config, fresh_diff.txt, fresh_diff_explained.tsv,
main_nf_update.diff.

--path-map HOST=LOCAL is for testing away from the host, as in provenance_hashes.py: a recorded
path starting HOST that does not exist here is read at LOCAL.

Written by the RAFT assistant on 2026-10-20 for the Meta-Agent's item of that day. Standard library
only; runs under Python 3.6 or later (the host's 3.9 and the releases' 3.9.25). Tested in the agent
image on a stand-in assembly and releases (tests/test_repoint_assembly.py); not yet run on the host.
"""
import argparse
import csv
import datetime
import difflib
import glob
import hashlib
import json
import os
import re
import shlex
import shutil
import subprocess
import sys

CHUNK = 1 << 20
# Directives Nextflow 26.04.6 leaves out of the task hash (TaskHasher.compute): a change in one
# of these alone keeps a task cached. container, ext, module, conda, spack and arch are hashed.
UNHASHED_DIRECTIVES = {
    "publishDir", "label", "cpus", "memory", "time", "disk", "queue", "clusterOptions",
    "errorStrategy", "maxRetries", "maxErrors", "maxForks", "maxSubmitAwait", "cache", "tag",
    "scratch", "stageInMode", "stageOutMode", "executor", "accelerator", "beforeScript",
    "afterScript", "containerOptions", "debug", "echo", "fair", "machineType", "penv", "pod",
    "resourceLabels", "resourceLimits", "storeDir", "array", "shell",
}
# Module files the task hash never reads but a task can run.
UNSEEN_DIRS = ("templates/", "bin/", "lib/", "resources/")
SECTION = re.compile(r"^\s*(input|output|when|script|shell|exec|stub):\s*(.*)$")
TOP_BLOCK = re.compile(r"^\s*(process|workflow)\s+(\w+)\s*\{")
TOP_DEF = re.compile(r"^\s*def\s+(?:[\w<>\[\], ]+\s+)?(\w+)\s*\(")


class Stop(Exception):
    """A check failed: the message says which and why."""


def say(text=""):
    print(text, flush=True)


# ---------------------------------------------------------------- paths

class Paths:
    """Recorded host paths in, local paths to read (only under --path-map)."""

    def __init__(self, pairs):
        self.pairs = []
        for p in pairs or []:
            host, _, local = p.partition("=")
            if not host or not local:
                sys.exit("repoint_assembly: --path-map wants HOST=LOCAL, got %r" % p)
            self.pairs.append((host.rstrip("/"), local.rstrip("/")))

    def local(self, path):
        if os.path.lexists(path):
            return path
        for host, local in self.pairs:
            if path == host or path.startswith(host + "/"):
                return local + path[len(host):]
        return path

    def host(self, path):
        for host, local in self.pairs:
            if path == local or path.startswith(local + "/"):
                return host + path[len(local):]
        return path

    def resolve(self, path):
        """Follow links, mapping each absolute target, to a local path (which may not exist)."""
        path = self.local(path)
        for _ in range(40):
            real = os.path.realpath(path)
            if os.path.exists(real):
                return real
            mapped = self.local(real)
            if mapped == real:
                return real
            path = mapped
        return path


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fo:
        while True:
            b = fo.read(CHUNK)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


# ---------------------------------------------------------------- commands

def run(cmd, cwd=None, env=None, stdin_text=None, check=True):
    proc = subprocess.run(cmd, cwd=cwd, env=env, universal_newlines=True,
                          input=stdin_text if stdin_text is not None else "",
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if check and proc.returncode != 0:
        raise Stop("this command failed (exit %d): %s\n%s" % (
            proc.returncode, " ".join(shlex.quote(c) for c in cmd), proc.stdout.strip()))
    return proc


def git(repo, *args, check=True):
    return run(["git", "-C", repo] + list(args), check=check).stdout.strip()


def raft_env(release):
    env = dict(os.environ)
    env["PATH"] = os.path.join(release, "env", "venv", "bin") + os.pathsep + env.get("PATH", "")
    env["VIRTUAL_ENV"] = os.path.join(release, "env", "venv")
    for k in ("JAVA_HOME", "NXF_JAVA_HOME", "NXF_VER"):
        env.pop(k, None)
    return env


def raft_bin(release):
    return os.path.join(release, "env", "venv", "bin", "raft")


# ---------------------------------------------------------------- git state of a clone

def clone_state(d):
    commit = git(d, "rev-parse", "HEAD")
    # Not --short: a tag of the same name makes git print heads/<branch>.
    head = git(d, "symbolic-ref", "-q", "HEAD", check=False)
    branch = head[len("refs/heads/"):] if head.startswith("refs/heads/") else None
    origin = git(d, "remote", "get-url", "origin", check=False) or ""
    dirty = git(d, "--no-optional-locks", "status", "--porcelain")
    refs = {}
    for line in git(d, "for-each-ref", "--format=%(objectname) %(refname)").splitlines():
        obj, _, ref = line.partition(" ")
        refs[ref] = obj
    return {"commit": commit, "branch": branch, "origin": origin, "dirty": dirty, "refs": refs}


def ref_names(d, state):
    """The ref RAFT cloned the module at: its branch, or the tags at a detached HEAD."""
    if state["branch"]:
        return [state["branch"]]
    return [t for t in git(d, "tag", "--points-at", "HEAD").splitlines() if t]


def target_in(repo, names):
    """(commit, branch or None, ref name) that `git clone --branch NAME repo` would check out."""
    for name in names:
        c = git(repo, "rev-parse", "-q", "--verify", "refs/heads/%s^{commit}" % name, check=False)
        if c:
            return c, name, name
    for name in names:
        c = git(repo, "rev-parse", "-q", "--verify", "refs/tags/%s^{commit}" % name, check=False)
        if c:
            return c, None, name
    return None, None, None


def restore_clone(d, before):
    """Put a clone's origin, refs and HEAD back as clone_state recorded them."""
    git(d, "remote", "set-url", "origin", before["origin"])
    now = clone_state(d)["refs"]
    for ref in now:
        if ref not in before["refs"]:
            git(d, "update-ref", "-d", ref)
    for ref, obj in before["refs"].items():
        git(d, "update-ref", ref, obj)
    git(d, "checkout", "-q", "-f", "--detach", before["commit"])
    if before["branch"]:
        # The branch ref is back at the commit; point HEAD at it by its full name, since a tag
        # of the same name would make a short name ambiguous.
        git(d, "symbolic-ref", "HEAD", "refs/heads/" + before["branch"])


# ---------------------------------------------------------------- Nextflow source

def scan_lines(text):
    """For each line: (brace depth at its start, whether it starts inside a string or comment).

    Reads Groovy as far as a module file needs: quoted and triple-quoted strings, line and block
    comments, escapes. A Python `def` or a brace inside a script string is not code."""
    out = []
    depth, state, i, n = 0, None, 0, len(text)
    line_start = True
    while i < n:
        if line_start:
            out.append((depth, state is not None and state != "//"))
            line_start = False
        ch = text[i]
        if ch == "\n":
            if state == "//":
                state = None
            line_start = True
            i += 1
            continue
        if state is None:
            if text.startswith("//", i):
                state = "//"; i += 2; continue
            if text.startswith("/*", i):
                state = "/*"; i += 2; continue
            for q in ('"""', "'''", '"', "'"):
                if text.startswith(q, i):
                    state = q; i += len(q); break
            else:
                if ch == "{":
                    depth += 1
                elif ch == "}":
                    depth -= 1
                i += 1
            continue
        if state == "//":
            i += 1
            continue
        if state == "/*":
            if text.startswith("*/", i):
                state = None; i += 2
            else:
                i += 1
            continue
        if ch == "\\":
            # An escape takes the next character, except a newline, which still starts a line.
            i += 1 if text.startswith("\n", i + 1) else 2
            continue
        if text.startswith(state, i):
            i += len(state)
            state = None
            continue
        i += 1
    if line_start:
        out.append((depth, state is not None and state != "//"))
    return out


def parse_nf(text):
    """{'process': {name: {section: text}}, 'workflow': {name: text}, 'def': {name: text},
    'aliases': {alias: name}} for one Nextflow file."""
    lines = text.split("\n")
    info = scan_lines(text)
    res = {"process": {}, "workflow": {}, "def": {}, "aliases": {}}
    i = 0
    while i < len(lines):
        depth, quoted = info[i]
        kind = name = None
        if depth == 0 and not quoted:
            m = TOP_BLOCK.match(lines[i])
            d = TOP_DEF.match(lines[i])
            if m:
                kind, name = m.group(1), m.group(2)
            elif d:
                kind, name = "def", d.group(1)
        if kind is None:
            i += 1
            continue
        j = i + 1
        while j < len(lines) and not (info[j][0] == 0 and not info[j][1]):
            j += 1
        # j is the first line back at depth 0; the closing brace is on the line before it.
        block = lines[i:j]
        if kind == "process":
            res["process"][name] = sections(block, info[i:j])
        else:
            res[kind][name] = "\n".join(block)
        i = j
    for body in re.findall(r"include\s*\{([^}]*)\}", strip_comments(text)):
        for item in re.split(r"[;\n]", body):
            m = re.match(r"\s*(\w+)\s+as\s+(\w+)\s*$", item)
            if m:
                res["aliases"][m.group(2)] = m.group(1)
    return res


def strip_comments(text):
    return re.sub(r"/\*.*?\*/", "", re.sub(r"//[^\n]*", "", text), flags=re.S)


def code_only(text):
    """The text with its line and block comments blanked and its strings kept, so a name found in
    the result is in code or in a string (a script), never only in a comment. Unlike
    strip_comments, a `//` inside a string (a URL) does not hide the rest of the line."""
    out, state, i, n = [], None, 0, len(text)
    while i < n:
        ch = text[i]
        if state == "//":
            if ch == "\n":
                state = None
                out.append(ch)
            i += 1
            continue
        if state == "/*":
            if text.startswith("*/", i):
                state = None
                i += 2
            else:
                if ch == "\n":
                    out.append(ch)
                i += 1
            continue
        if state is None:
            if text.startswith("//", i):
                state = "//"; i += 2; continue
            if text.startswith("/*", i):
                state = "/*"; i += 2; continue
            for q in ('"""', "'''", '"', "'"):
                if text.startswith(q, i):
                    state = q; out.append(q); i += len(q); break
            else:
                out.append(ch); i += 1
            continue
        if ch == "\\":
            out.append(text[i:i + 2]); i += 2
            continue
        if text.startswith(state, i):
            out.append(state); i += len(state); state = None
            continue
        out.append(ch); i += 1
    return "".join(out)


# A parameter line of main.nf as RAFT writes it: `params.<name> = <value>`, at the start of a line.
PARAM_LINE = re.compile(r"^(params\.\S+) = ")
# RAFT 1.5.2 writes this switch into nextflow.config with set_use_sample_multipliers() once the
# project holds inputs/metadata/sample_multipliers.csv, which `raft run` makes from the FASTQ sizes.
MULTIPLIER_LINE = re.compile(r"^params\.use_sample_multipliers = (true|false)$")


def explain_fresh_diff(f, mine, fresh, code_texts, assembly_csv, fresh_csv):
    """Split the difference between the repointed assembly's file f and the fresh setup's into
    lines explained as wiring no task reads, and lines not explained. Returns (explained,
    unexplained), each a list of (side, line, why); side is 'repointed only' or 'fresh only'.

    Explained, and nothing else:
    - main.nf, a parameter line only the repointed file holds, whose name no module file of the
      assembly reads outside a comment. `raft update-parameters` changes the value of a line that
      is there and never deletes one, so a parameter the old release declared and the new one
      dropped stays in a repointed main.nf; a task can only reach it through module code.
    - nextflow.config, `params.use_sample_multipliers` true in the assembly and false in the fresh
      setup, where the assembly holds sample_multipliers.csv and the fresh setup does not. RAFT
      sets it true when that file exists, and every `raft run` launch also passes
      workflow/.raft.sample-multipliers.config last, which sets it again, so it is run-time state
      of a launched assembly, not wiring the release writes."""
    a, b = mine.splitlines(), fresh.splitlines()
    explained, unexplained = [], []
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            continue
        old, new = a[i1:i2], b[j1:j2]
        if f == "main.nf" and tag == "delete":
            for line in old:
                m = PARAM_LINE.match(line)
                if m and not any(m.group(1)[len("params."):] in t for t in code_texts):
                    explained.append(("repointed only", line, "a parameter the release no longer declares; no module file reads %s" % m.group(1)))
                else:
                    unexplained.append(("repointed only", line, ""))
            continue
        if (f == "nextflow.config" and tag == "replace" and len(old) == 1 and len(new) == 1
                and MULTIPLIER_LINE.match(old[0]) and MULTIPLIER_LINE.match(new[0])
                and old[0].endswith("true") and new[0].endswith("false") and assembly_csv and not fresh_csv):
            why = ("RAFT's sample-multiplier switch: true once the assembly holds sample_multipliers.csv, which the fresh "
                   "setup does not; every launch passes .raft.sample-multipliers.config, which sets it true again")
            explained.append(("repointed only", old[0], why))
            explained.append(("fresh only", new[0], why))
            continue
        unexplained += [("repointed only", l, "") for l in old] + [("fresh only", l, "") for l in new]
    return explained, unexplained


def sections(block, info):
    """A process block split into directives, input, output, when, script, shell, exec, stub.
    A script string with no `script:` label above it counts as the script."""
    out = {"directives": []}
    cur = "directives"
    base = info[0][0]
    for line, (depth, quoted) in zip(block[1:], info[1:]):
        m = SECTION.match(line) if (depth == base + 1 and not quoted) else None
        if m:
            cur = m.group(1)
            out.setdefault(cur, [])
            if m.group(2).strip():
                out[cur].append(m.group(2))
            continue
        target = cur
        if cur == "directives" and (quoted or '"""' in line or "'''" in line):
            target = "script"
        out.setdefault(target, []).append(line)
    return {k: "\n".join(v).strip() for k, v in out.items()}


def directive_words(text):
    """The directive each line of a directives section belongs to, continuation lines included."""
    words, cur = [], None
    for line in text.split("\n"):
        m = re.match(r"\s*([A-Za-z_]\w*)\b", line)
        if m and not line.startswith((" " * 8, "\t\t")):
            cur = m.group(1)
        words.append((cur or "?", line))
    return words


def changed_directives(old, new):
    o, n = directive_words(old), directive_words(new)
    sm = difflib.SequenceMatcher(a=[l for _, l in o], b=[l for _, l in n], autojunk=False)
    changed = set()
    for tag, a1, a2, b1, b2 in sm.get_opcodes():
        if tag == "equal":
            continue
        # A blank line or a comment changes no directive.
        changed.update(w for w, l in o[a1:a2] if l.strip() and not l.strip().startswith(("//", "/*", "*")))
        changed.update(w for w, l in n[b1:b2] if l.strip() and not l.strip().startswith(("//", "/*", "*")))
    return changed - {"?"}


# ---------------------------------------------------------------- module differences

def repo_files(repo, commit):
    return set(git(repo, "ls-tree", "-r", "--name-only", commit).splitlines())


def show(repo, commit, path):
    """A file's content at a commit, or None. Read as bytes: a module can hold gzip or other
    binary files, and two different binaries must not decode to the same text."""
    p = subprocess.run(["git", "-C", repo, "show", "%s:%s" % (commit, path)],
                       stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    return p.stdout.decode("utf-8", "surrogateescape") if p.returncode == 0 else None


def module_changes(name, old_repo, old_commit, new_repo, new_commit):
    """Rows (module, file, kind, item, change, cache) for one module between its commit in the
    clone and its commit in the new release, and the alias table of the new tree."""
    new_files = repo_files(new_repo, new_commit)
    aliases = {}
    for f in sorted(new_files):
        if f.endswith(".nf"):
            aliases.update(parse_nf(show(new_repo, new_commit, f) or "")["aliases"])
    if old_commit == new_commit:
        return [], aliases
    new = {f: show(new_repo, new_commit, f) for f in new_files}
    old = {f: show(old_repo, old_commit, f) for f in repo_files(old_repo, old_commit)}
    rows = []
    for f in sorted(set(old) | set(new)):
        if old.get(f) != new.get(f):
            rows.extend(file_changes(name, f, old.get(f), new.get(f)))
    return rows, aliases


# ---------------------------------------------------------------- the captured run

def read_tsv(path):
    with open(path, newline="") as fo:
        return list(csv.DictReader(fo, delimiter="\t"))


def newest(paths):
    paths = [p for p in paths if os.path.isfile(p)]
    return max(paths, key=os.path.getmtime) if paths else None


def process_name(trace_name):
    return re.sub(r"\s+\(.*\)\s*$", "", trace_name).strip()


def task_dirs(work, rows):
    """{trace hash: task directory} for the rows of a trace."""
    out = {}
    for r in rows:
        h = r.get("hash", "")
        if "/" not in h:
            continue
        hits = glob.glob(os.path.join(work, h + "*"))
        if len(hits) == 1:
            out[h] = hits[0]
    return out


def staged_links(task):
    """Absolute targets of the links Nextflow staged in a task directory (two levels deep)."""
    out = []
    for top, dirs, files in os.walk(task):
        if top.count(os.sep) - task.count(os.sep) >= 2:
            dirs[:] = []
        for n in dirs + files:
            p = os.path.join(top, n)
            if os.path.islink(p):
                t = os.readlink(p)
                out.append(os.path.normpath(t if os.path.isabs(t) else os.path.join(top, t)))
        dirs[:] = [d for d in dirs if not os.path.islink(os.path.join(top, d))]
    return out


TASK_DIR = re.compile(r"/([0-9a-f]{2}/[0-9a-f]{30})(?=/|$)")


def task_key(path):
    """The task directory a path is in, as `ab/cdef...`, or None."""
    m = TASK_DIR.findall(path)
    return m[-1] if m else None


def under(path, root):
    return path == root or path.startswith(root.rstrip("/") + "/")


# ---------------------------------------------------------------- report helpers

def table(rows, header):
    rows = [tuple(str(c) for c in r) for r in rows]
    widths = [max(len(h), *(len(r[i]) for r in rows)) if rows else len(h) for i, h in enumerate(header)]
    fmt = "  ".join("%%-%ds" % w for w in widths[:-1]) + "  %s"
    say("  " + fmt % tuple(header))
    for r in rows:
        say("  " + fmt % r)


def write_tsv(path, header, rows):
    with open(path, "w") as fo:
        fo.write("\t".join(header) + "\n")
        for r in rows:
            fo.write("\t".join(str(c) for c in r) + "\n")


def unified(a, b, name_a, name_b):
    return "".join(difflib.unified_diff(a.splitlines(True), b.splitlines(True), name_a, name_b))


# ---------------------------------------------------------------- repoint mode

class Repoint:
    def __init__(self, args):
        self.a = args
        self.paths = Paths(args.path_map)
        self.root = os.path.abspath(args.root)
        self.project = args.project
        self.pdir = os.path.join(self.root, "projects", self.project)
        self.release = os.path.abspath(args.release)
        self.new_modules = os.path.join(self.release, "modules")
        self.capture = os.path.abspath(args.capture)
        self.cfg_path = os.path.join(self.root, ".raft.cfg")
        self.stamp = datetime.datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")
        self.record = os.path.abspath(args.record) if args.record else os.path.join(
            self.root, "repoint", "%s-%s" % (os.path.basename(self.release.rstrip("/")), self.stamp))
        self.scratch = os.path.abspath(args.scratch) if args.scratch else os.path.join(self.record, "fresh_setup")
        self.about = []
        self.changed = False

    def note(self, key, value):
        self.about.append((key, value))
        write_tsv(os.path.join(self.record, "about.tsv"), ("key", "value"), self.about)

    # step 0
    def preconditions(self):
        say("== Before any check: the assembly, the release and the capture")
        if not os.path.isfile(self.cfg_path):
            raise Stop("no .raft.cfg in %s" % self.root)
        with open(self.cfg_path) as fo:
            self.cfg = json.load(fo)
        self.old_modules_raw = self.cfg["nextflow_repos"]["nextflow_modules"]
        self.old_modules = self.old_modules_raw.rstrip("/")
        if not os.path.isdir(self.pdir):
            raise Stop("no project %s in %s" % (self.project, os.path.join(self.root, "projects")))
        if not os.path.isdir(self.new_modules) or not os.access(raft_bin(self.release), os.X_OK):
            raise Stop("%s has no modules/ or no env/venv/bin/raft: not a workflows release" % self.release)
        if os.path.exists(os.path.join(self.release, "INCOMPLETE")):
            raise Stop("%s holds INCOMPLETE: the release was not finished" % self.release)
        if os.path.realpath(self.old_modules) == os.path.realpath(self.new_modules):
            raise Stop(".raft.cfg already names %s: nothing to repoint" % self.new_modules)
        for f in ("about.tsv", "modules.tsv", "images_used.sha256", "inputs.sha256.tsv"):
            if not os.path.isfile(os.path.join(self.capture, f)):
                raise Stop("the capture %s has no %s" % (self.capture, f))
        about = dict((r["key"], r["value"]) for r in read_tsv_kv(os.path.join(self.capture, "about.tsv")))
        self.run_name = about.get("run_name", "")
        hist = os.path.join(self.pdir, "logs", ".nextflow", "history")
        if not os.path.isfile(hist):
            raise Stop("no run history at %s" % hist)
        with open(hist) as fo:
            last = [l for l in fo.read().splitlines() if l.strip()][-1].split("\t")
        if len(last) < 4 or last[3] not in ("OK", "ERR"):
            raise Stop("the last run in %s (%s) has not ended: status %r" % (hist, last[2] if len(last) > 2 else "?", last[3] if len(last) > 3 else ""))
        if last[2] != self.run_name:
            raise Stop("the last run is %s but the capture is of %s: capture the last run first" % (last[2], self.run_name))
        recorded = dict((r["module"], r["commit"]) for r in read_tsv(os.path.join(self.capture, "modules.tsv")))
        mods = os.path.join(self.pdir, "workflow", "modules")
        self.clones = {}
        for d in sorted(glob.glob(os.path.join(mods, "*", ""))):
            if not os.path.exists(os.path.join(d, ".git")):
                continue
            name = os.path.basename(d.rstrip("/"))
            st = clone_state(d)
            if st["dirty"]:
                raise Stop("module clone %s has uncommitted files:\n%s" % (name, st["dirty"]))
            if recorded.get(name) != st["commit"]:
                raise Stop("module clone %s is at %s, not at %s as the capture records" % (name, st["commit"][:7], (recorded.get(name) or "nothing")[:7]))
            if not under(st["origin"], self.old_modules):
                raise Stop("module clone %s has origin %s, outside the modules root %s" % (name, st["origin"], self.old_modules))
            self.clones[name] = (d, st)
        missing = sorted(set(recorded) - set(self.clones))
        if missing:
            raise Stop("the capture records module clones the assembly does not hold: %s" % ", ".join(missing))
        os.makedirs(self.record)
        self.note("started", datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"))
        for k, v in (("raft_root", self.root), ("project", self.project), ("modules_before", self.old_modules),
                     ("modules_after", self.new_modules), ("capture", self.capture), ("captured_run", self.run_name),
                     ("params_config", os.path.abspath(self.a.params_config))):
            self.note(k, v)
        say("  assembly %s, project %s, %d module clones, all clean and at the captured commits" % (self.root, self.project, len(self.clones)))
        say("  modules now %s" % self.old_modules)
        say("  modules to  %s" % self.new_modules)
        say("  captured run %s (%s); the last run in the history: yes" % (self.run_name, last[3]))
        say("  record: %s" % self.record)

    # check 1
    def check_images(self):
        say("\n== Check 1 of 3: every image the captured run used, by SHA-256")
        rows, bad = [], []
        with open(os.path.join(self.capture, "images_used.sha256")) as fo:
            for line in fo:
                if not line.strip():
                    continue
                want, path = line.rstrip("\n").split(None, 1)
                path = path.lstrip("*")
                local = self.paths.local(path)
                if not os.path.isfile(local):
                    got = "missing"
                else:
                    got = sha256(local)
                ok = got == want
                rows.append((path, want, got, "same" if ok else "DIFFERS"))
                if not ok:
                    bad.append(path)
        write_tsv(os.path.join(self.record, "image_check.tsv"), ("image", "sha256_recorded", "sha256_now", "result"), rows)
        say("  %d images read, %d the same, %d differ or are missing" % (len(rows), len(rows) - len(bad), len(bad)))
        for b in bad:
            say("  DIFFERS: %s" % b)
        self.note("check_images", "%d of %d same" % (len(rows) - len(bad), len(rows)))
        if bad:
            raise Stop("check 1: %d image(s) are not the bytes the cache was made with; a cached task would run one image and a new task another" % len(bad))

    def load_run(self):
        trace = newest(glob.glob(os.path.join(self.capture, "records", "trace-*.txt")))
        if trace is None:
            raise Stop("the capture %s holds no trace of its run" % self.capture)
        self.trace_rows = read_tsv(trace)
        self.say_trace = os.path.basename(trace)
        self.tasks = task_dirs(os.path.realpath(os.path.join(self.pdir, "work")), self.trace_rows)
        # Each staged link in each task directory: its target as written (a host path) and where
        # it resolves here.
        self.links = {h: [(t, self.paths.resolve(t)) for t in staged_links(d)] for h, d in self.tasks.items()}

    def readers(self, link, files):
        """Trace hashes of the tasks that read an input: a staged link to it, to a file in it or to
        a directory holding it, or its path in the task's .command.sh."""
        names = {link, self.paths.host(self.paths.resolve(link))} | set(files)
        local = {self.paths.resolve(n) for n in names}
        out = set()
        for h, targets in self.links.items():
            if any(under(n, raw) or under(raw, n) for raw, _ in targets for n in names) or \
                    any(under(n, res) or under(res, n) for _, res in targets for n in local):
                out.add(h)
                continue
            try:
                with open(os.path.join(self.tasks[h], ".command.sh"), errors="replace") as fo:
                    sh = fo.read()
            except OSError:
                continue
            if any(n in sh for n in names):
                out.add(h)
        return out

    # check 2
    def check_inputs(self):
        say("\n== Check 2 of 3: every declared input, by where it resolves and its SHA-256")
        rows, missing, seen = [], [], {}
        changed = {}  # link: [resolved files that changed]
        recorded = {}  # directory link: the files the capture recorded in it
        for r in read_tsv(os.path.join(self.capture, "inputs.sha256.tsv")):
            link, within, resolved, want = r["link"], r.get("file_within") or "-", r["resolved"], r["sha256"]
            now_target = self.paths.host(self.paths.resolve(link))
            if within == "-":
                expect_target = resolved
            else:
                expect_target = resolved[:-len(within)].rstrip("/") if resolved.endswith("/" + within) else os.path.dirname(resolved)
                recorded.setdefault(link, (expect_target, set()))[1].add(within)
            local = self.paths.local(resolved)
            if local not in seen:
                seen[local] = sha256(local) if os.path.isfile(local) else ("missing" if not os.path.lexists(local) else "unreadable")
            got = seen[local]
            if want in ("unreadable", "missing"):
                result = "not checked: the capture could not read it"
            elif now_target != expect_target:
                result = "MOVED: the link now resolves to %s" % now_target
                changed.setdefault(link, []).append(resolved)
            elif got in ("missing", "unreadable"):
                result = "MISSING"
                missing.append(resolved)
            elif got != want:
                result = "DIFFERS"
                changed.setdefault(link, []).append(resolved)
            else:
                result = "same"
            rows.append((link, within, resolved, want, got, result))
        # A file added to a directory input since the capture is a change too.
        for link, (target, files) in sorted(recorded.items()):
            local = self.paths.local(target)
            for top, _, names in os.walk(local, followlinks=True):
                for n in names:
                    rel = os.path.relpath(os.path.join(top, n), local)
                    if rel not in files:
                        rows.append((link, rel, os.path.join(target, rel), "-", "-", "ADDED since the capture"))
                        changed.setdefault(link, []).append(os.path.join(target, rel))
        write_tsv(os.path.join(self.record, "input_check.tsv"),
                  ("link", "file_within", "resolved", "sha256_recorded", "sha256_now", "result"), rows)
        same = sum(1 for r in rows if r[-1] == "same")
        n_changed = sum(len(v) for v in changed.values())
        say("  %d input files read (%d distinct), %d the same, %d changed (under %d links), %d missing" % (
            len(rows), len(seen), same, n_changed, len(changed), len(missing)))
        self.note("check_inputs", "%d of %d same, %d changed, %d missing" % (same, len(rows), n_changed, len(missing)))
        if missing:
            for m in missing:
                say("  MISSING: %s" % m)
            raise Stop("check 2: %d input file(s) are missing; the run would fail on them" % len(missing))
        self.forced = {}
        for link in sorted(changed):
            hs = self.readers(link, changed[link])
            procs = sorted({process_name(r["name"]) for r in self.trace_rows if r.get("hash") in hs})
            say("  CHANGED: %s (%d file(s); input_check.tsv lists them)" % (link, len(changed[link])))
            if procs:
                for p in procs:
                    say("    read by %s: forced to rerun" % p)
                    self.forced.setdefault(p, []).append(link)
            else:
                say("    read by no task of %s: no cached task depends on it" % self.run_name)
        self.overlay = None
        if self.forced:
            self.overlay = os.path.join(self.record, "force_rerun.config")
            with open(self.overlay, "w") as fo:
                fo.write("// Written by repoint_assembly.py: the processes of %s that read an input changed since\n"
                         "// its capture. With cache = false each reruns in a new work directory.\n" % self.run_name)
                fo.write("process {\n")
                for p in sorted(self.forced):
                    fo.write("    // reads %s\n" % ", ".join(self.forced[p]))
                    fo.write("    withName: '%s' { cache = false }\n" % p)
                fo.write("}\n")
            say("  wrote %s (%d processes)" % (self.overlay, len(self.forced)))
        else:
            say("  no input changed: no process is forced")

    # module differences
    def module_differences(self):
        say("\n== What differs between the two releases, module by module")
        self.targets, rows, aliases, clone_rows = {}, [], {}, []
        for name, (d, st) in sorted(self.clones.items()):
            rel = st["origin"][len(self.old_modules):].lstrip("/")
            new_repo = os.path.join(self.new_modules, rel)
            if not os.path.isdir(new_repo):
                raise Stop("module %s: %s does not exist in the new release" % (name, new_repo))
            names = ref_names(d, st)
            commit, branch, ref = target_in(new_repo, names)
            if commit is None:
                raise Stop("module %s: the new release has no branch or tag %s" % (name, " or ".join(names) or "(none: the clone is at no named ref)"))
            self.targets[name] = (new_repo, commit, branch)
            r, a = module_changes(name, d, st["commit"], new_repo, commit)
            rows.extend(r)
            aliases.update(a)
            same_state = commit == st["commit"] and branch == st["branch"]
            clone_rows.append((name, rel, st["commit"][:7], commit[:7], (branch and "branch " + branch) or "tag " + ref,
                               "same" if commit == st["commit"] else "CHANGES"))
            self.clones[name] = (d, st, same_state)
        self.aliases = aliases
        write_tsv(os.path.join(self.record, "module_changes.tsv"), ("module", "file", "kind", "item", "change", "cache"), rows)
        write_tsv(os.path.join(self.record, "clone_targets.tsv"), ("module", "repository", "commit_now", "commit_new", "ref", "result"), clone_rows)
        changing = [r for r in clone_rows if r[-1] == "CHANGES"]
        say("  %d clones; %d change commit, %d keep theirs (all %d listed in %s)" % (
            len(clone_rows), len(changing), len(clone_rows) - len(changing), len(clone_rows), os.path.join(self.record, "clone_targets.tsv")))
        if changing:
            table([r[:5] for r in changing], ("module", "repository", "now", "new", "checked out as"))
        if rows:
            say("\n  What changes inside the modules that change:")
            table([(r[0], r[2], r[3] if r[3] != "-" else r[1], r[4], r[5]) for r in rows], ("module", "kind", "name", "change", "what the cache does"))
        self.note("modules_changing", ",".join(r[0] for r in changing) or "none")
        self.module_rows = rows
        unseen = [r for r in rows if r[5].startswith("UNSEEN")]
        if unseen:
            raise Stop("a module change the task hash does not see: %s. A cached task would be reused although "
                       "what it runs changed; rebuild from nothing instead" % "; ".join("%s %s" % (r[0], r[3] if r[3] != "-" else r[1]) for r in unseen))

    def expected(self):
        say("\n== Which tasks of %s are expected to rerun (from %s and its work directories)" % (self.run_name, self.say_trace))
        by_proc = {}
        for r in self.module_rows:
            if r[2] == "process":
                by_proc[r[3]] = r[5]
        def defined(fq):
            simple = fq.split(":")[-1]
            return self.aliases.get(simple, simple)
        reason = {}
        for r in self.trace_rows:
            h, fq = r.get("hash", ""), process_name(r["name"])
            d = defined(fq)
            if r["status"] not in ("CACHED", "COMPLETED"):
                reason[h] = "failed or aborted in %s" % self.run_name
            elif by_proc.get(d, "").startswith("rerun"):
                reason[h] = by_proc[d]
            elif fq in self.forced or fq.split(":")[-1] in self.forced:
                reason[h] = "forced: reads a changed input"
        # Downstream: a task that stages a file from a rerun task's work directory reruns too.
        # A link written in host form and a task directory found here are compared by the task
        # directory's own name under work/: two hex digits, a slash, thirty more.
        key_of = {h: task_key(d + "/") for h, d in self.tasks.items()}
        grew = True
        while grew:
            grew = False
            seeds = {key_of[h] for h in reason if h in key_of}
            for h, targets in self.links.items():
                if h in reason:
                    continue
                if any(task_key(raw) in seeds or task_key(res) in seeds for raw, res in targets):
                    reason[h] = "reads the output of a task that reruns"
                    grew = True
        procs = {}
        for r in self.trace_rows:
            fq = process_name(r["name"])
            e = procs.setdefault(fq, {"tasks": 0, "rerun": 0, "why": set()})
            e["tasks"] += 1
            if r.get("hash") in reason:
                e["rerun"] += 1
                e["why"].add(reason[r["hash"]])
        rows = []
        for fq in sorted(procs):
            e = procs[fq]
            d = defined(fq)
            script_changed = by_proc.get(d, "") == "rerun: script changed"
            forced = fq in self.forced or fq.split(":")[-1] in self.forced
            expect = "rerun" if e["rerun"] == e["tasks"] else ("cached" if e["rerun"] == 0 else "some rerun")
            rows.append((fq, d, e["tasks"], e["rerun"], expect, "yes" if script_changed else "no",
                         "yes" if forced else "no", "; ".join(sorted(e["why"])) or "-"))
        new_procs = sorted(p for p, c in by_proc.items() if c == "runs")
        ran = {defined(fq) for fq in procs}
        for p in new_procs:
            if p not in ran:
                rows.append(("(new) " + p, p, 0, 0, "runs", "yes", "no", "new in the release"))
        for p, c in sorted(by_proc.items()):
            if c.startswith("rerun") and p not in ran and p not in new_procs:
                rows.append(("(did not run in %s) " % self.run_name + p, p, 0, 0, "runs", "yes" if c == "rerun: script changed" else "no", "no", c))
        write_tsv(os.path.join(self.record, "expected.tsv"),
                  ("process", "defined_as", "tasks", "tasks_rerun", "expected", "script_changed", "forced", "why"), rows)
        n_tasks = sum(r[2] for r in rows)
        n_rerun = sum(r[3] for r in rows)
        say("  %d of %d tasks expected to rerun; %d stay cached" % (n_rerun, n_tasks, n_tasks - n_rerun))
        table([(r[0].split(":")[-1] if not r[0].startswith("(") else r[0], r[3], r[2], r[7]) for r in rows if r[4] != "cached"],
              ("process", "rerun", "of", "why"))
        say("  (each process in full, cached ones included: %s)" % os.path.join(self.record, "expected.tsv"))
        say("  Counted over the tasks of %s only. A task that did not exist there (an arm whose input was empty,\n"
            "  a process new in the release) runs, and a cached task that takes its output reruns too; the report\n"
            "  mode lists those as ran again, not as a fault." % self.run_name)
        self.note("expected_rerun", "%d of %d tasks" % (n_rerun, n_tasks))

    # check 3, first half
    def fresh_setup(self):
        say("\n== Check 3 of 3, first half: a fresh setup of the new release, where no task runs")
        auto = os.path.join(self.pdir, ".raft", "auto.raft")
        setup_line = None
        if os.path.isfile(auto):
            with open(auto) as fo:
                for line in fo:
                    toks = shlex.split(line)
                    if toks[:2] == ["raft", "run"] and "--setup-only" in toks:
                        setup_line = toks
                        break
        if setup_line is None:
            raise Stop("check 3: %s has no `raft run ... --setup-only` line to replay" % auto)
        if os.path.exists(self.scratch):
            raise Stop("check 3: the scratch directory %s exists already" % self.scratch)
        os.makedirs(self.scratch)
        env = raft_env(self.release)
        raft = raft_bin(self.release)
        ots = self.cfg["nextflow_repos"].get("nextflow_ots", "")
        subs = ",".join(self.cfg.get("nextflow_subgroups", {}).get("nextflow_module_subgroups", []))
        # raft setup asks, in order: nine directories, a work root, the modules repository, the
        # workflow-configs repository, the module subgroups. An empty answer takes its default.
        answers = "\n" * 10 + "%s\n%s\n%s\n" % (self.new_modules, ots, subs)
        run([raft, "setup"], cwd=self.scratch, env=env, stdin_text=answers)
        with open(os.path.join(self.scratch, ".raft.cfg")) as fo:
            fcfg = json.load(fo)
        if (fcfg["nextflow_repos"].get("nextflow_modules", "").rstrip("/") != self.new_modules
                or not under(fcfg["filesystem"]["projects"], self.scratch)):
            raise Stop("check 3: raft setup did not take its answers (its prompts may have changed): %s" % os.path.join(self.scratch, ".raft.cfg"))
        cmd = [raft] + setup_line[1:]
        say("  in %s:" % self.scratch)
        say("  raft setup, then: %s" % " ".join(shlex.quote(c) for c in setup_line))
        run(cmd, cwd=self.scratch, env=env)
        up = [raft, "update-parameters", "--source-config", os.path.abspath(self.a.params_config), "--dest-project", self.project]
        say("  then: raft update-parameters --source-config %s --dest-project %s" % (os.path.abspath(self.a.params_config), self.project))
        run(up, cwd=self.scratch, env=env)
        for f in ("main.nf", "nextflow.config"):
            if not os.path.isfile(os.path.join(self.scratch, "projects", self.project, "workflow", f)):
                raise Stop("check 3: the fresh setup wrote no workflow/%s" % f)
        self.note("fresh_setup", self.scratch)
        say("  the fresh setup wrote main.nf and nextflow.config")

    # step R
    def save_before(self):
        before = os.path.join(self.record, "files_before")
        os.makedirs(os.path.join(before, "workflow"))
        os.makedirs(os.path.join(before, "raft"))
        os.makedirs(os.path.join(self.record, "refs_before"))
        shutil.copy2(self.cfg_path, os.path.join(before, "raft.cfg"))
        self.saved = {}
        for sub, dest in (("workflow", "workflow"), (".raft", "raft")):
            src = os.path.join(self.pdir, sub)
            names = sorted(n for n in os.listdir(src) if os.path.isfile(os.path.join(src, n)) and not os.path.islink(os.path.join(src, n)))
            self.saved[sub] = names
            for n in names:
                shutil.copy2(os.path.join(src, n), os.path.join(before, dest, n))
        rows = []
        for name, (d, st, _) in sorted(self.clones.items()):
            rows.append((name, d, st["commit"], st["branch"] or "-", st["origin"]))
            with open(os.path.join(self.record, "refs_before", name + ".refs"), "w") as fo:
                for ref, obj in sorted(st["refs"].items()):
                    fo.write("%s %s\n" % (obj, ref))
        write_tsv(os.path.join(self.record, "clones_before.tsv"), ("module", "clone", "commit", "branch", "origin"), rows)

    def repoint(self):
        say("\n== The repoint")
        self.save_before()
        self.changed = True
        self.main_before = read(os.path.join(self.pdir, "workflow", "main.nf"))
        moved = []
        for name, (d, st, same_state) in sorted(self.clones.items()):
            new_repo, commit, branch = self.targets[name]
            git(d, "remote", "set-url", "origin", new_repo)
            if same_state:
                continue
            git(d, "fetch", "-q", "--force", "--tags", "origin", "+refs/heads/*:refs/remotes/origin/*")
            if branch:
                git(d, "checkout", "-q", "-B", branch, commit)
                git(d, "branch", "-q", "--set-upstream-to", "origin/" + branch, branch)
            else:
                git(d, "checkout", "-q", "--detach", commit)
            now = clone_state(d)
            if now["commit"] != commit or now["branch"] != branch or now["dirty"]:
                raise Stop("module %s did not reach %s after checkout" % (name, commit[:7]))
            moved.append((name, st["commit"][:7], commit[:7], ("branch " + branch) if branch else "detached"))
        text = read(self.cfg_path)
        old = json.dumps(self.old_modules_raw)
        if text.count(old) != 1:
            raise Stop("%s names %s %d times, not once" % (self.cfg_path, old, text.count(old)))
        with open(self.cfg_path, "w") as fo:
            fo.write(text.replace(old, json.dumps(self.new_modules)))
        say("  origin of all %d clones now under %s (each the same repository path as before)" % (len(self.clones), self.new_modules))
        if moved:
            say("  checked out:")
            table(moved, ("module", "from", "to", "as"))
        say("  .raft.cfg names %s" % self.new_modules)
        run([raft_bin(self.release), "update-parameters", "--source-config", os.path.abspath(self.a.params_config),
             "--dest-project", self.project], cwd=self.root, env=raft_env(self.release))
        after = read(os.path.join(self.pdir, "workflow", "main.nf"))
        diff = unified(self.main_before, after, "main.nf before", "main.nf after")
        with open(os.path.join(self.record, "main_nf_update.diff"), "w") as fo:
            fo.write(diff)
        lines = [l for l in diff.splitlines() if l[:1] in "+-" and not l.startswith(("+++", "---"))]
        say("  raft update-parameters: %d line(s) of main.nf changed%s" % (len(lines), "" if lines else " (none)"))
        for l in lines:
            say("    " + l)
        self.note("repointed", datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"))

    # check 3, second half
    def compare_fresh(self):
        say("\n== Check 3 of 3, second half: the repointed assembly against the fresh setup")
        out, differ, explained_rows = [], [], []
        code_texts = []
        for p in sorted(glob.glob(os.path.join(self.pdir, "workflow", "modules", "**", "*.nf"), recursive=True)
                        + glob.glob(os.path.join(self.pdir, "workflow", "modules", "**", "*.config"), recursive=True)):
            if os.path.isfile(p):
                code_texts.append(code_only(read(p)))
        csv_name = os.path.join("inputs", "metadata", "sample_multipliers.csv")
        assembly_csv = os.path.isfile(os.path.join(self.pdir, csv_name))
        fresh_csv = os.path.isfile(os.path.join(self.scratch, "projects", self.project, csv_name))
        for f in ("main.nf", "nextflow.config"):
            fresh = read(os.path.join(self.scratch, "projects", self.project, "workflow", f))
            for s in sorted({self.scratch, os.path.realpath(self.scratch)}, key=len, reverse=True):
                fresh = fresh.replace(s, self.root)
            mine = read(os.path.join(self.pdir, "workflow", f))
            d = unified(mine, fresh, "repointed " + f, "fresh " + f)
            out.append(d)
            if not d:
                say("  %s: the same" % f)
                continue
            explained, unexplained = explain_fresh_diff(f, mine, fresh, code_texts, assembly_csv, fresh_csv)
            explained_rows += [(f, side, line, why) for side, line, why in explained]
            if unexplained:
                differ.append(f)
                say("  %s: DIFFERS" % f)
                say(d.rstrip("\n"))
                for side, line, _ in unexplained:
                    say("    not explained (%s): %s" % (side, line))
            else:
                say("  %s: differs only in %d line(s) no task reads:" % (f, len(explained)))
                for side, line, why in explained:
                    say("    %s: %s" % (side, line))
                    say("      %s" % why)
        with open(os.path.join(self.record, "fresh_diff.txt"), "w") as fo:
            fo.write("".join(out))
        write_tsv(os.path.join(self.record, "fresh_diff_explained.tsv"), ("file", "side", "line", "why"), explained_rows)
        if differ:
            self.note("check_fresh_setup", "differs: " + ",".join(differ))
        elif explained_rows:
            self.note("check_fresh_setup", "same but for %d explained line(s); fresh_diff_explained.tsv" % len(explained_rows))
        else:
            self.note("check_fresh_setup", "same")
        if differ:
            raise Stop("check 3: the new release's own setup writes a different %s; its wiring differs from the repointed "
                       "assembly's, so rebuild from nothing" % " and ".join(differ))

    def restore(self):
        say("\n== Restoring the assembly from %s" % self.record)
        before = os.path.join(self.record, "files_before")
        for name, (d, st, _) in sorted(self.clones.items()):
            restore_clone(d, st)
            now = clone_state(d)
            if now["commit"] != st["commit"] or now["branch"] != st["branch"] or now["origin"] != st["origin"]:
                say("  NOT RESTORED: module %s; clones_before.tsv holds its state" % name)
        shutil.copy2(os.path.join(before, "raft.cfg"), self.cfg_path)
        for sub, dest in (("workflow", "workflow"), (".raft", "raft")):
            src = os.path.join(self.pdir, sub)
            for n in os.listdir(src):
                p = os.path.join(src, n)
                if os.path.isfile(p) and not os.path.islink(p) and n not in self.saved[sub]:
                    os.remove(p)
            for n in self.saved[sub]:
                shutil.copy2(os.path.join(before, dest, n), os.path.join(src, n))
        say("  every clone's commit, branch, refs and origin, .raft.cfg, and the files of workflow/ and .raft/ are as before")
        self.note("restored", datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"))

    def launch_line(self):
        cs = [os.path.abspath(c) for c in (self.a.nf_config or [])]
        if self.overlay:
            cs.append(self.overlay)
        nf = " ".join("-c %s" % c for c in cs)
        line = "source %s && unset JAVA_HOME NXF_JAVA_HOME NXF_VER && cd %s && raft run --project-id %s --profile %s" % (
            shlex.quote(os.path.join(self.release, "env", "venv", "bin", "activate")), shlex.quote(self.root),
            self.project, self.a.profile)
        if nf:
            line += " --nf-params=%s" % shlex.quote(nf)
        return line

    def main(self):
        try:
            self.preconditions()
            self.check_images()
            self.load_run()
            self.check_inputs()
            self.module_differences()
            self.expected()
            if self.a.checks_only:
                self.note("verdict", "checked (nothing changed)")
                say("\nchecked (nothing changed): checks 1 and 2 passed; the fresh setup and the repoint were not run (--checks-only)")
                return 0
            self.fresh_setup()
            self.repoint()
            self.compare_fresh()
        except Stop as e:
            if self.changed:
                try:
                    self.restore()
                except Exception as r:  # noqa: BLE001
                    say("  RESTORE FAILED: %s; the record %s holds the state before" % (r, self.record))
            if os.path.isdir(self.record):
                self.note("verdict", "STOPPED: %s" % str(e).split("\n")[0])
            say("\nSTOPPED: %s" % e)
            return 1
        line = self.launch_line()
        self.note("launch", line)
        self.note("verdict", "repointed")
        say("\n== The launch, one line, from a compute node in the driver's allocation (not run here)")
        say(line)
        say("\nrepointed: images, inputs and the fresh setup all checked; record %s" % self.record)
        return 0


def read(path):
    with open(path) as fo:
        return fo.read()


def read_tsv_kv(path):
    rows = []
    with open(path) as fo:
        for line in fo:
            k, _, v = line.rstrip("\n").partition("\t")
            rows.append({"key": k, "value": v})
    return rows


# ---------------------------------------------------------------- report mode

def report(args):
    root = os.path.abspath(args.root)
    pdir = os.path.join(root, "projects", args.project)
    record = args.record or newest_dir(os.path.join(root, "repoint", "*"))
    if not record:
        say("STOPPED: no repoint record under %s" % os.path.join(root, "repoint"))
        return 2
    about = dict((r["key"], r["value"]) for r in read_tsv_kv(os.path.join(record, "about.tsv")))
    if "repointed" not in about or "restored" in about:
        say("STOPPED: the record %s is of a repoint that did not finish (verdict: %s)" % (record, about.get("verdict", "?")))
        return 2
    when = datetime.datetime.strptime(about["repointed"], "%Y-%m-%dT%H:%M:%SZ")
    cutoff = (when - datetime.datetime(1970, 1, 1)).total_seconds()
    traces = [t for t in glob.glob(os.path.join(pdir, "logs", "trace-*.txt")) if os.path.getmtime(t) > cutoff]
    trace = newest(traces)
    say("== The resumed run, read against %s" % record)
    if trace is None:
        say("STOPPED: no trace in %s written after the repoint (%s)" % (os.path.join(pdir, "logs"), about["repointed"]))
        return 2
    say("  trace %s" % trace)
    expected = {r["process"]: r for r in read_tsv(os.path.join(record, "expected.tsv"))}
    by_defined = {}
    for r in expected.values():
        by_defined.setdefault(r["defined_as"], []).append(r)
    counts = {}
    for r in read_tsv(trace):
        fq = process_name(r["name"])
        c = counts.setdefault(fq, {"CACHED": 0, "COMPLETED": 0, "FAILED": 0, "other": 0})
        c[r["status"] if r["status"] in c else "other"] += 1
    rows, wrong, reran = [], 0, []
    for fq in sorted(counts):
        c = counts[fq]
        e = expected.get(fq)
        if e is None:
            simple = fq.split(":")[-1]
            hits = by_defined.get(simple) or [x for x in expected.values() if x["process"].endswith(") " + simple)]
            e = hits[0] if hits else None
        must_rerun = e is not None and (e["script_changed"] == "yes" or e["forced"] == "yes")
        flag = ""
        if must_rerun and c["CACHED"]:
            flag = "WRONG: %s, yet %d task(s) cached" % ("script changed" if e["script_changed"] == "yes" else "forced", c["CACHED"])
            wrong += 1
        elif e is not None and e["expected"] == "cached" and c["COMPLETED"]:
            flag = "ran again, expected cached"
            reran.append(fq)
        rows.append((fq.split(":")[-1], c["CACHED"], c["COMPLETED"], c["FAILED"], flag or "-"))
    table(rows, ("process", "cached", "completed", "failed", "flag"))
    if reran:
        say("  %d process(es) ran again that were expected to stay cached; this costs time and is not a fault of the cache" % len(reran))
    say("%d wrong" % wrong)
    return 1 if wrong else 0


def newest_dir(pattern):
    ds = [d for d in glob.glob(pattern) if os.path.isdir(d) and os.path.isfile(os.path.join(d, "about.tsv"))]
    return max(ds, key=lambda d: os.path.basename(d).rsplit("-", 1)[-1]) if ds else None


# ---------------------------------------------------------------- per-file changes

def file_changes(name, f, o, n):
    rows = []
    if f.endswith(".config"):
        return [(name, f, "config", "-", "changed", "container names may change; the fresh-setup check compares nextflow.config")]
    if not f.endswith(".nf"):
        if f.startswith(UNSEEN_DIRS) or any("/%s" % u in f for u in UNSEEN_DIRS):
            return [(name, f, "file", "-", "changed", "UNSEEN: a task can run this file and the task hash does not read it")]
        return [(name, f, "file", "-", "changed", "not read by a task")]
    po, pn = parse_nf(o or ""), parse_nf(n or "")
    for proc in sorted(set(po["process"]) | set(pn["process"])):
        so, sn = po["process"].get(proc), pn["process"].get(proc)
        if so == sn:
            continue
        if so is None:
            rows.append((name, f, "process", proc, "new", "runs"))
            continue
        if sn is None:
            rows.append((name, f, "process", proc, "removed", "no longer runs"))
            continue
        secs = sorted(k for k in set(so) | set(sn) if so.get(k) != sn.get(k))
        words = changed_directives(so.get("directives", ""), sn.get("directives", "")) if "directives" in secs else set()
        if any(s in ("script", "shell", "exec") for s in secs):
            cache = "rerun: script changed"
        elif "input" in secs:
            cache = "rerun: input declaration changed"
        elif any(w not in UNHASHED_DIRECTIVES for w in words):
            cache = "rerun: directive %s changed" % ",".join(sorted(w for w in words if w not in UNHASHED_DIRECTIVES))
        elif "output" in secs:
            cache = "cached, unless an output it declares is missing from the cached task"
        else:
            cache = "cached, published again"
        shown = [s for s in secs if s != "directives"] + (["directives(%s)" % ",".join(sorted(words))] if words else [])
        rows.append((name, f, "process", proc, "sections changed: " + ",".join(shown), cache))
    for d in sorted(set(po["def"]) | set(pn["def"])):
        if po["def"].get(d) == pn["def"].get(d):
            continue
        callers = sorted(p for p, s in pn["process"].items()
                         if re.search(r"\b%s\s*\(" % re.escape(d),
                                      "\n".join(s.get(k, "") for k in ("script", "shell", "exec", "directives", "when"))))
        if callers:
            rows.append((name, f, "function", d, "changed", "UNSEEN: called by %s, whose task hash does not read it" % ",".join(callers)))
        else:
            rows.append((name, f, "function", d, "changed", "no process script calls it"))
    for w in sorted(set(po["workflow"]) | set(pn["workflow"])):
        if po["workflow"].get(w) != pn["workflow"].get(w):
            ch = "changed" if (w in po["workflow"] and w in pn["workflow"]) else ("new" if w not in po["workflow"] else "removed")
            rows.append((name, f, "workflow", w, ch, "wiring: reaches the hash through the inputs it passes"))
    return rows


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("root")
    p.add_argument("--project", required=True)
    p.add_argument("--release")
    p.add_argument("--capture")
    p.add_argument("--params-config")
    p.add_argument("--profile")
    p.add_argument("--nf-config", action="append")
    p.add_argument("--scratch")
    p.add_argument("--checks-only", action="store_true")
    p.add_argument("--report", action="store_true")
    p.add_argument("--record")
    p.add_argument("--path-map", action="append")
    a = p.parse_args(argv)
    if a.report:
        return report(a)
    need = [o for o in ("release", "capture", "params_config", "profile") if not getattr(a, o)]
    if need:
        p.error("repoint mode needs " + ", ".join("--" + o.replace("_", "-") for o in need))
    return Repoint(a).main()


if __name__ == "__main__":
    sys.exit(main())
