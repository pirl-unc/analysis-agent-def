#!/usr/bin/env python3
"""Which session of an agent may change which paths in that agent's folder.

Several sessions of one agent write one folder at once, and binds cannot keep them
apart, because binds are fixed when a container starts. So a session takes the paths
it is about to change, changes them, and gives them back.

    checkouts.py take PATH [PATH ...] --why "what the change is"
    checkouts.py take PATH [PATH ...] --job JOB --why "..."   hold them for a running job
    checkouts.py release PATH [PATH ...]
    checkouts.py release --all
    checkouts.py list
    checkouts.py commit -m MESSAGE [--state] [PATH ...]       an agent that commits for itself
    checkouts.py gate                                         Git's pre-commit hook runs this

A hold is one row in `comms/checkouts/<holder>.yaml` in the agent's folder. The folder
`comms/checkouts/` existing is what turns this on for an agent. `inbox.py --install`
copies this file beside its hook, so an agent that does not bind this folder has it.

`take` either gets every path or gets none, and never waits, so two sessions cannot
deadlock. It refuses the whole folder, a folder of more than MAX_FILES files, and a
session holding more than MAX_HELD files.

A hold ends when it is released, when `commit` commits it, or when its holder is gone.
A session is gone when the job its slot claim records has left the Slurm queue, read
from the snapshot the host writes to the job system's `queue.yaml`, because `squeue`
does not reach a container. A snapshot too old to trust, or none, leaves every hold in
place. How long a session has been quiet is never asked.

The holder is `AGENT_SLOT`, which the launcher sets. A session the broker started has
none and is the primary, which holds the agent's first slot.
"""
import argparse
import datetime as dt
import fnmatch
import os
import pathlib
import subprocess
import sys
import time

import yaml

MAX_FILES = 20        # the most files one folder may hold under a single path
MAX_HELD = 40         # the most files one session may hold at once
MUTEX_STALE = 30      # seconds after which a left-behind mutex is taken over
SNAPSHOT_FRESH = 300  # seconds the job system's queue snapshot is trusted for
RECENT_SECONDS = 3600  # how long a released path still counts as this session's work
NO_JOB_STALE = 7200   # a hold that records no job ends after this; see `gone`
GIT_TRIES = 30

# Paths this mechanism leaves alone: runtime channels, scratch, the session's own reply
# draft, and the digests, none of which two sessions write under one name. A digest is
# named for the one session it is written from, so two writers never meet on a file, and
# the folder grows past the per-path limit below as an agent accumulates sessions. The
# one roll-up over them is not here: it is a single file rewritten whole at a sleep, and
# a sleep takes it.
FREE = ("comms/", "scratch/", ".trash/", "__pycache__/", ".git/", "claude_home/",
        "digests/")
FREE_FILES = (".style_draft.md",)
# Folders the check for an unheld shell write does not walk: `FREE`, and what a read-only
# bind already protects.
UNWALKED = {".git", "comms", "scratch", ".trash", "__pycache__", "claude_home", "versions",
            "spool", "state", "release", "proposed", "node_modules", ".cache"}
# Paths only the primary may take: what a release, a lock edit or a job submission writes.
PRIMARY_ONLY = ("*/contract.lock.yaml", "contract.lock.yaml", "agent_def/shared_resources/*/release*")
QUEUE_FILES = ("/managed/agent_resources/jobs/queue.yaml", "/jobs/queue.yaml")
STATE_FILES = ("docs/system_state.yaml", "docs/system_state.md")


def tree() -> pathlib.Path:
    """The agent's folder as this session binds it."""
    return pathlib.Path(os.environ.get("AGENT_SHARED_TREE")
                        or os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd())


def store(root=None) -> pathlib.Path:
    return (root or tree()) / "comms" / "checkouts"


def enabled(root=None) -> bool:
    return store(root).is_dir()


def holder() -> str:
    return os.environ.get("AGENT_SLOT") or "primary"


def job_id() -> str:
    return os.environ.get("AGENT_SLOT_JOB") or os.environ.get("SLURM_JOB_ID") or ""


class Mutex:
    """One writer of the hold files at a time: an exclusive create, which NFS keeps atomic
    and `flock` does not reliably do across nodes."""

    def __init__(self, root):
        self.path = store(root) / ".mutex"

    def __enter__(self):
        deadline = time.time() + MUTEX_STALE + 10
        while True:
            try:
                os.close(os.open(str(self.path), os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o644))
                return self
            except FileExistsError:
                try:
                    if time.time() - self.path.stat().st_mtime > MUTEX_STALE:
                        os.unlink(self.path)
                        continue
                except OSError:
                    continue
            if time.time() > deadline:
                sys.exit(f"could not take {self.path}: it is not going stale; look at it")
            time.sleep(0.05)

    def __exit__(self, *exc):
        try:
            os.unlink(self.path)
        except OSError:
            pass


def relative(path, root=None) -> str:
    """`path` relative to the agent's folder, or None when it lies outside it. A relative
    path is read from that folder, because a clone's own working directory is elsewhere."""
    root = pathlib.Path(root or tree())
    p = pathlib.Path(os.path.normpath(str(root / path)))
    try:
        rel = p.relative_to(root)
    except ValueError:
        return None
    return str(rel)


def is_free(rel: str) -> bool:
    return rel in FREE_FILES or any(rel == f.rstrip("/") or rel.startswith(f) for f in FREE)


def overlaps(a: str, b: str) -> bool:
    """Whether two paths name any file in common: the same path, or one inside the other."""
    return a == b or a.startswith(b.rstrip("/") + "/") or b.startswith(a.rstrip("/") + "/")


def load_all(root=None) -> dict:
    """{holder: its hold document} for every hold file."""
    out = {}
    for f in sorted(store(root).glob("*.yaml")):
        try:
            doc = yaml.safe_load(f.read_text()) or {}
        except (OSError, ValueError, yaml.YAMLError):
            doc = {}
        doc.setdefault("holds", [])
        doc.setdefault("recent", {})
        out[f.stem] = doc
    return out


def save(name: str, doc: dict, root=None) -> None:
    f = store(root) / f"{name}.yaml"
    if not doc.get("holds") and not doc.get("recent"):
        try:
            os.unlink(f)
        except OSError:
            pass
        return
    tmp = f.with_suffix(f".tmp.{os.getpid()}")
    tmp.write_text(yaml.safe_dump(doc, sort_keys=False))
    os.replace(tmp, f)


def snapshot(queue_file=None):
    """The queue the host last wrote, as ({job id: name}, the time it was taken), or None
    when there is none or it is too old to say that a job has gone."""
    names = [queue_file] if queue_file else (
        [os.environ["AGENT_QUEUE_FILE"]] if os.environ.get("AGENT_QUEUE_FILE") else QUEUE_FILES)
    for name in names:
        try:
            doc = yaml.safe_load(pathlib.Path(name).read_text()) or {}
            # The stamp carries its own offset, and the host writes UTC. Reading it as
            # local time and correcting by this machine's zone is right only for a UTC
            # stamp: any other offset came out wrong by the zone, which made a fresh
            # snapshot read as hours old and left every hold in place.
            taken = dt.datetime.strptime(doc["taken_at"], "%Y-%m-%dT%H:%M:%S%z").timestamp()
        except (OSError, ValueError, KeyError, TypeError, yaml.YAMLError):
            continue
        if time.time() - taken > SNAPSHOT_FRESH:
            return None
        return {str(j.get("id")): str(j.get("name")) for j in doc.get("jobs") or []}, taken
    return None


def gone(name: str, doc: dict, root, snap) -> bool:
    """Whether this holder has left. Only a snapshot taken after the hold can say so: a
    job submitted a moment ago is not in the one written before it.

    A hold that records no job is the one case with no evidence either way: every session
    the launcher starts runs under a Slurm job and records it, so a hold without one came
    from a session started another way. Such a hold ends after `NO_JOB_STALE`, because a
    session that is not running must not keep a path from one that is, and the age is the
    only thing left to read.
    """
    if snap is None or not doc.get("holds"):
        return False
    jobs, taken = snap
    if any(float(h.get("at") or 0) >= taken for h in doc["holds"]):
        return False
    if name.startswith("job-"):
        return name[4:] not in jobs and name[4:] not in jobs.values()
    held_by = str(doc.get("job_id") or "")
    if not held_by:
        return all(time.time() - float(h.get("at") or 0) > NO_JOB_STALE
                   for h in doc["holds"])
    return held_by not in jobs


def prune(root=None, queue_file=None) -> dict:
    """The holds in force, with those of a departed holder dropped and old `recent` rows
    expired. The caller holds the mutex."""
    docs = load_all(root)
    snap = snapshot(queue_file)
    now = time.time()
    for name, doc in docs.items():
        if gone(name, doc, root, snap):
            doc["holds"] = []
        keep = {p: t for p, t in doc["recent"].items() if now - float(t) < RECENT_SECONDS}
        doc["recent"] = keep
        save(name, doc, root)
    return docs


def conflict(rel: str, docs: dict, me: str):
    """The hold of another holder this path overlaps, as (holder, hold), or None."""
    for name, doc in docs.items():
        if name == me:
            continue
        for h in doc["holds"]:
            if overlaps(rel, h["path"]):
                return name, h
    return None


def count_files(rel: str, root) -> int:
    p = pathlib.Path(root) / rel
    if not p.exists() or p.is_file():
        return 1
    n = 0
    for _, dirs, files in os.walk(p):
        dirs[:] = [d for d in dirs if d not in (".git", "__pycache__")]
        n += len(files)
    return n


def reason_refused(rel: str, root, me: str):
    """Why this path may not be taken at all, or None."""
    if rel in ("", ".") or rel is None:
        return "the whole folder cannot be checked out"
    if is_free(rel):
        return "this path needs no check-out"
    if me != "primary" and any(fnmatch.fnmatch(rel, g) for g in PRIMARY_ONLY):
        return "a release, a lock edit and a job submission stay with the primary"
    n = count_files(rel, root)
    if n > MAX_FILES:
        return f"it holds {n} files and a check-out covers at most {MAX_FILES}: name the files"
    return None


def take(paths, why, job=None, root=None, queue_file=None):
    root = root or tree()
    me = holder()
    if not (why or "").strip():
        return 2, "take needs --why: the other sessions read it to know what is in hand"
    rels = [relative(p, root) for p in paths]
    for p, rel in zip(paths, rels):
        if rel is None:
            return 2, f"{p} is outside {root}, so no check-out covers it"
        why_not = reason_refused(rel, root, me)
        if why_not:
            return 2, f"refused {rel}: {why_not}"
    target = f"job-{job}" if job else me
    with Mutex(root):
        docs = prune(root, queue_file)
        if job:
            snap = snapshot(queue_file)
            if me != "primary":
                return 2, "only the primary submits a job, so only it holds paths for one"
            if not snap or (job not in snap[0] and job not in snap[0].values()):
                return 2, f"job {job} is not in the queue yet: keep these as your own until it is"
        for rel in rels:
            hit = conflict(rel, docs, me)
            if hit:
                name, h = hit
                return 3, (f"{rel} is not free: {name} holds {h['path']} for: {h['why']}. "
                           "Nothing was taken. Work on something else, or write to that "
                           "session's inbox.")
        mine = docs.get(target) or {"holds": [], "recent": {}}
        mine["job_id"] = job or job_id()
        own = docs.get(me) or {"holds": [], "recent": {}}
        if job:
            # A hold moves to the job whole; it does not stay with the session too.
            own["holds"] = [h for h in own["holds"] if not any(overlaps(h["path"], r) for r in rels)]
            save(me, own, root)
        else:
            have = sum(count_files(h["path"], root) for h in mine["holds"])
            add = sum(count_files(r, root) for r in rels)
            if have + add > MAX_HELD:
                return 2, (f"that would hold {have + add} files, over the limit of {MAX_HELD}: "
                           "release what is finished first")
        held = {h["path"] for h in mine["holds"]}
        for rel in rels:
            if rel not in held:
                mine["holds"].append({"path": rel, "why": why.strip(), "at": time.time()})
        save(target, mine, root)
    return 0, "taken: " + ", ".join(rels)


def release(paths, everything=False, root=None, queue_file=None):
    root = root or tree()
    me = holder()
    with Mutex(root):
        docs = prune(root, queue_file)
        doc = docs.get(me)
        if not doc or not doc["holds"]:
            return 0, "this session holds nothing"
        rels = [h["path"] for h in doc["holds"]] if everything else [relative(p, root) for p in paths]
        kept, done = [], []
        for h in doc["holds"]:
            if any(r is not None and overlaps(h["path"], r) for r in rels):
                done.append(h["path"])
                doc["recent"][h["path"]] = time.time()
            else:
                kept.append(h)
        doc["holds"] = kept
        save(me, doc, root)
    return 0, ("released: " + ", ".join(done)) if done else "none of those were held here"


def holds_of(rel: str, docs: dict, me=None):
    """Whether `me` may change this path: a job's hold counts against its own session."""
    for h in (docs.get(me or holder()) or {}).get("holds", []):
        if overlaps(rel, h["path"]) and (rel == h["path"] or rel.startswith(h["path"].rstrip("/") + "/")):
            return True
    return False


def allowed(rel: str, root=None, queue_file=None):
    """None when this session may change this path, or the sentence saying why not."""
    if rel is None or is_free(rel):
        return None
    docs = load_all(root)
    me = holder()
    if holds_of(rel, docs, me):
        return None
    hit = conflict(rel, docs, me)
    if hit:
        name, h = hit
        return f"{rel} is held by {name} for: {h['why']}"
    return (f"{rel} is not checked out. Run: python3 {tool_path()} take {rel} "
            '--why "what the change is"')


def tool_path() -> str:
    return str(pathlib.Path(__file__).resolve())


def git(root, *args, env=None):
    return subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, env=env)


def git_retry(root, *args):
    """A Git command that waits its turn: every session of the folder shares one index,
    and `index.lock` is held only for the moment each command takes."""
    for attempt in range(GIT_TRIES):
        r = git(root, *args)
        if r.returncode == 0 or "index.lock" not in (r.stderr or ""):
            return r
        time.sleep(min(0.1 * (attempt + 1), 1.0))
    return r


def expand(rel: str, root) -> list:
    """The changed files a held path covers, for the commit."""
    r = git(root, "status", "--porcelain", "--untracked-files=all", "--", rel)
    return [line[3:].strip('"') for line in r.stdout.splitlines() if line.strip()]


def commit(paths, message, state=False, root=None, queue_file=None):
    """Commit this session's held paths and nothing else, then give them back."""
    root = root or tree()
    me = holder()
    docs = load_all(root)
    held = [h["path"] for h in (docs.get(me) or {}).get("holds", [])]
    rels = [relative(p, root) for p in paths] if paths else held
    if not rels:
        return 2, "this session holds nothing to commit"
    for rel in rels:
        if rel is None or not holds_of(rel, docs, me):
            return 2, f"{rel} is not held by this session, so it is not committed"
    extra = []
    if state:
        code, text = take(list(STATE_FILES), "regenerating the system state for a commit",
                          root=root, queue_file=queue_file)
        if code:
            return code, text
        extra = list(STATE_FILES)
        run = subprocess.run([sys.executable, str(pathlib.Path(root) / "tools" / "system_state.py")],
                             capture_output=True, text=True, cwd=str(root))
        if run.returncode != 0:
            release(extra, root=root, queue_file=queue_file)
            return 1, "the system state did not regenerate: " + (run.stderr or run.stdout)[-400:]
    files = sorted({f for rel in rels + extra for f in expand(rel, root)})
    if not files:
        release(rels + extra, root=root, queue_file=queue_file)
        return 0, "nothing had changed; released the paths"
    add = git_retry(root, "add", "-A", "--", *files)
    if add.returncode != 0:
        return 1, "git add failed: " + add.stderr.strip()[:300]
    # A commit that names its paths leaves what another session has staged out of it.
    done = git_retry(root, "commit", "-q", "-m", message, "--", *files)
    if done.returncode != 0:
        return 1, "git commit failed: " + (done.stderr or done.stdout).strip()[:400]
    release(rels + extra, root=root, queue_file=queue_file)
    head = git(root, "rev-parse", "--short", "HEAD").stdout.strip()
    return 0, f"committed {len(files)} file(s) as {head} and released them"


def gate(root=None):
    """Git's pre-commit hook: refuse a staged file this session does not hold. A person
    on the host has no `AGENT_SESSION`, and commits as they always have."""
    root = root or tree()
    if not enabled(root) or not (os.environ.get("AGENT_SESSION") or os.environ.get("AGENT_SLOT")):
        return 0, ""
    r = git(root, "diff", "--cached", "--name-only", "--no-renames")
    docs = load_all(root)
    me = holder()
    bad = [f for f in r.stdout.splitlines()
           if f and not is_free(f) and not holds_of(f, docs, me)]
    if bad:
        return 1, ("refused: this session does not hold " + ", ".join(bad[:10])
                   + (" ..." if len(bad) > 10 else "")
                   + f". Commit with: python3 {tool_path()} commit -m MESSAGE")
    return 0, ""


def changed_since(marker: pathlib.Path, root) -> list:
    """Files in the folder newer than `marker`, skipping what `UNWALKED` names."""
    since = marker.stat().st_mtime
    out = []
    for base, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in UNWALKED]
        for name in files:
            f = pathlib.Path(base) / name
            try:
                if f.stat().st_mtime > since:
                    out.append(str(f.relative_to(root)))
            except OSError:
                pass
    return out


def unheld_writes(marker, root=None) -> list:
    """Of what changed while a shell command ran, what no session holds or just released."""
    root = pathlib.Path(root or tree())
    docs = load_all(root)
    out = []
    for rel in changed_since(pathlib.Path(marker), root):
        if is_free(rel):
            continue
        covered = False
        for doc in docs.values():
            for h in doc["holds"]:
                covered = covered or overlaps(rel, h["path"])
            for p in doc["recent"]:
                covered = covered or overlaps(rel, p)
        if not covered:
            out.append(rel)
    return out


def describe(root=None, queue_file=None) -> str:
    root = root or tree()
    with Mutex(root):
        docs = prune(root, queue_file)
    lines = []
    now = time.time()
    for name, doc in docs.items():
        for h in doc["holds"]:
            mins = int((now - float(h["at"])) / 60)
            lines.append(f"{name}: {h['path']} ({mins} min): {h['why']}")
    return "\n".join(lines) or "nothing is checked out"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    t = sub.add_parser("take")
    t.add_argument("paths", nargs="+")
    t.add_argument("--why", default="")
    t.add_argument("--job")
    r = sub.add_parser("release")
    r.add_argument("paths", nargs="*")
    r.add_argument("--all", action="store_true")
    sub.add_parser("list")
    c = sub.add_parser("commit")
    c.add_argument("paths", nargs="*")
    c.add_argument("-m", "--message", required=True)
    c.add_argument("--state", action="store_true")
    sub.add_parser("gate")
    # For the host, which has no session of its own: the holds of a holder that has gone
    # are dropped and what was dropped is named. Every command prunes, so this is the one
    # that does nothing else, and the broker runs it over each agent's folder before its
    # own commit reads the holds (ARC-CM25, ARC-CM26).
    pr = sub.add_parser("prune")
    pr.add_argument("--root", help="the agent's folder, for a run from outside it")
    pr.add_argument("--queue", help="the queue snapshot to read, for a check")
    a = ap.parse_args(argv)
    if getattr(a, "root", None):
        os.environ["AGENT_SHARED_TREE"] = a.root

    if not enabled():
        if a.cmd == "gate":
            return 0
        print(f"check-outs are not on for {tree()}: {store()} does not exist", file=sys.stderr)
        return 2
    if a.cmd == "take":
        code, text = take(a.paths, a.why, a.job)
    elif a.cmd == "release":
        if not a.paths and not a.all:
            ap.error("release needs paths or --all")
        code, text = release(a.paths, a.all)
    elif a.cmd == "list":
        code, text = 0, describe()
    elif a.cmd == "commit":
        code, text = commit(a.paths, a.message, a.state)
    elif a.cmd == "prune":
        with Mutex(None):
            before = {n: [h["path"] for h in d.get("holds") or []]
                      for n, d in load_all().items()}
            after = {n: [h["path"] for h in d.get("holds") or []]
                     for n, d in prune(queue_file=a.queue).items()}
        dropped = {n: sorted(set(before.get(n, [])) - set(after.get(n, [])))
                   for n in before}
        dropped = {n: v for n, v in dropped.items() if v}
        code = 0
        text = ("\n".join(f"{n} has gone; released: {', '.join(v)}"
                           for n, v in sorted(dropped.items()))
                or "every hold is a holder that is still here")
    else:
        code, text = gate()
    if text:
        print(text, file=sys.stderr if code else sys.stdout)
    return code


if __name__ == "__main__":
    sys.exit(main())
