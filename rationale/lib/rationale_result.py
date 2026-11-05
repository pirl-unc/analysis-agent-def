#!/usr/bin/env python3
"""Build and write one rationale `audit.yaml` in the contract's audit-result schema.

A rationale check is written as three statements so a reader can follow it without
the auditor: what must be true of the subject's stated reasoning if the choice was
justified (`claim`), how it was checked (`checked_by`), and what was found with its
numbers or quotations (`observed`). `description` is assembled from the three;
`expected` holds the claim and `observed` the observation.

Paths are grounded on the calling script's location, never on a mount:

    from rationale_result import project_root_from, Result
    root = project_root_from(__file__)      # <results>/A20/verification/x.py, <results> = results_dir(root)
    res = Result("A20", root)
    res.check("reason", "PASS", "inspection",
              claim="the README states why descriptive effect sizes were used instead of a DE test",
              checked_by="reading 'Why it was done' and 'Method status' against the design in docs/ANALYSIS.md",
              observed="'no published DE method is applied because none is valid without replicates'; ANALYSIS.md section 3 gives one sample per arm",
              evidence=["verification/readme_sections.tsv"])
    res.write()

Every check names its entry in the catalog, `CATALOG` below: the questions the
audit asks of every subject, one per entry of the pinned contract's rationale catalog. The check id is the contract's `R-<ID>-<entry>`
(audit_contract.md, "Catalogs", v0.1.40), so that `R-A20-citations` is the citations
question in every result and a finding can be seen to close or persist from one
audit to the next. One check per entry; a question the catalog does not cover is
not a check but a proposed entry in the session report (D-50 in the Meta-Agent's
decisions). Results written before v0.1.40 carry the entry's catalog position
instead (`R-A20-004`) and keep that id; `parse_check_id()` reads both forms.

The subject's identity is its manifest's output checksum, as for every audit; the
README and manifest checksums are recorded too, because they are what this audit
reads. Under contract 0.1.42 and later the result also records the identity
components this audit reads (`declarations`, `reasons`, `narrative`, and `content`
when a script declares it through `reads()`), so the audit view stales it only for a
change this audit would have seen; `is_stale()` applies the same rule here.

The audit id is `R-<ID>-<date>`. Two audits of one subject on one day would share
it, and `write()` replaces a same-id result without archiving (the contract's rule
for interim states of one audit), so a result that predates the session start
recorded in `lib/SESSION` (written by tools/install_lib.py) is treated as an earlier
audit: the new id takes a run suffix (`R-A20-20260918-2`) and the old result is
archived. Without a SESSION file, an old result whose README and manifest checksums
differ from the subject's current ones is an earlier audit by the same rule.
"""

import datetime as dt
import hashlib
import os
import re
import subprocess
import sys
from pathlib import Path

import yaml

SUBTREE = "rationale"
EVALUATOR = "rationale-audit"
LOCK = "contract.lock.yaml"

# A verification script: <results>/<ID>/verification/<name>.py, where <results> is this
# audit's results folder (`results_dir()`), the folder that holds the installed lib/.
VERIFICATION_SCRIPT = re.compile(r"/[^/]+/verification/[^/]+\.py$")
# The one-workspace layout's form, for a script run beside a lib/ that is not installed.
LEGACY_VERIFICATION_SCRIPT = re.compile(r"/audit/rationale/[^/]+/verification/[^/]+\.py$")


def is_verification_script(path):
    """True for `<results>/<ID>/verification/<name>.py` beside this module's results
    folder, whichever shape the project has, and for the one-workspace path form."""
    p = Path(path).resolve()
    if LEGACY_VERIFICATION_SCRIPT.search(p.as_posix()):
        return True
    return bool(VERIFICATION_SCRIPT.search(p.as_posix())) and p.parents[2] == Path(__file__).resolve().parents[1]


def refuse_arguments(argv=None):
    """Exit before anything is read when a verification script is run with arguments.

    The scripts take none, and each one writes its subject's result when it runs: on
    2026-10-07 `audit_rationale.py --help` ran the whole audit and archived the current
    result as superseded. Every script imports this module first, so the refusal holds
    for scripts written by hand as well as by tools/write_verification.py."""
    argv = sys.argv if argv is None else argv
    if len(argv) > 1 and argv[0] and is_verification_script(argv[0]):
        sys.exit(f"{argv[0]}: a verification script takes no arguments and writes its subject's result "
                 f"when run; refused {' '.join(argv[1:])!r} before reading anything")


refuse_arguments()

# The catalog: (entry, what must be true if the choice was justified). The entry name is
# the check id's last part; the position orders the checks in a written result.
CATALOG = [
    ("reason", "a reason for the choice is stated, specific to this subject"),
    ("fit", "the method fits the stated purpose and the design"),
    ("groups", "the groups, arms and samples named match the design"),
    ("citations", "a standard method is cited and the citation describes it, with the parameters used or the deviation declared"),
    ("assumptions", "deviations from the cited method and the assumptions the choice depends on are declared"),
    ("claims", "the claims citing the subject rest on what it was made for"),
    # Added to the contract's catalog in 0.1.58 (audit_contract.md, "Rationale (R)").
    ("precision", "the roundings and the storage precision the steps declare are what the stored tables hold"),
    ("claim-evidence", "a claim that rests on the subject lists the subject in its evidence"),
    ("method-status", "the declared descriptive, standard or nonstandard status is what the steps actually do"),
]
ENTRIES = {e: i + 1 for i, (e, _) in enumerate(CATALOG)}
# What must be true of each entry if the choice was justified, which every check carries
# as its `expected`, a not-applicable one included.
QUESTION = dict(CATALOG)
NOT_APPLICABLE = "NOT_APPLICABLE"
# The entries this audit must run on every subject it reports on: why the subject was
# made, whether the method answers that purpose, and whether the claims citing it rest
# on what it was made for. A result that could not answer one of those has not judged
# the subject's rationale, whatever else passed, so it is NOT_RUN
# (audit_contract.md, "A result's status from its checks"; the user's decision of
# 2026-10-30). The other entries each depend on evidence a subject may not have, and a
# NOT_RUN there is recorded with its cause and leaves the status to the rest.
MUST_RUN = ("reason", "fit", "claims")
# Positional ids (`R-<ID>-004`) predate contract v0.1.40, when the catalog had these six.
POSITIONAL_ENTRIES = 6
# The contract version from which a check id names its entry rather than its position.
CATALOG_ID_VERSION = (0, 1, 40)

# The tables the library's judge_*() helpers write under verification/. One that a new
# result does not cite is retired at write(), whoever wrote the script (see _retire_evidence).
LIB_TABLES = ("claims_named_in_text.tsv", "claims_citing_added.tsv", "legend_findings.tsv",
              "rounding_vs_tables.tsv")

# The statuses a check may not hold without quoting the sentence it rests on.
QUOTED_STATUSES = ("WARN",)


def inapplicable(manifest):
    """{entry: reason} for the catalog entries that have nothing to examine on a subject
    with this manifest, so that a PASS there would be a PASS by construction.

    `citations` asks that a standard method name a citation that describes it and that a
    nonstandard one give a rationale; "descriptive needs neither" (audit_contract.md,
    "Catalogs"). A descriptive artifact that lists no citation, and a figure that declares
    no method status and lists no citation, give the entry nothing to examine. A subject
    that lists a citation is examined whatever its status, since a listed citation can
    fail to describe the method."""
    manifest = manifest or {}
    op = manifest.get("operation") or {}
    cited = bool(op.get("citations") or manifest.get("citations"))
    status = op.get("method_status")
    if cited:
        return {}
    if "figure_id" in manifest and not status:
        return {"citations": "the figure declares no method status and lists no citation, so the entry, which "
                             "asks whether a standard method names a citation that describes it, has no "
                             "method and no citation to examine"}
    if "figure_id" not in manifest and status == "descriptive":
        return {"citations": "operation.method_status is descriptive and no citation is listed; the catalog asks "
                             "neither a citation nor a rationale of a descriptive method ('descriptive needs "
                             "neither'), so the entry has nothing to examine"}
    return {}


def check_id_for(subject_id, entry):
    """The contract's check id for one catalog entry, `R-<ID>-<entry>`."""
    if entry not in ENTRIES:
        raise ValueError(f"check entry {entry!r} is not in the catalog: {', '.join(ENTRIES)}")
    return f"R-{subject_id}-{entry}"


def parse_check_id(check_id, subject_id):
    """(entry, form) for a check id of this subject: form is "catalog" for the
    contract's `R-<ID>-<entry>`, "positional" for the earlier `R-<ID>-<nnn>` whose
    number is the entry's catalog position; (None, None) when the id names no entry."""
    prefix = f"R-{subject_id}-"
    if not str(check_id).startswith(prefix):
        return None, None
    tail = str(check_id)[len(prefix):]
    if tail in ENTRIES:
        return tail, "catalog"
    if re.fullmatch(r"\d{3}", tail) and 1 <= int(tail) <= POSITIONAL_ENTRIES:
        return CATALOG[int(tail) - 1][0], "positional"
    return None, None


def version_tuple(version):
    """`v0.1.40` or `0.1.40` as (0, 1, 40), for comparison with CATALOG_ID_VERSION."""
    return tuple(int(x) for x in str(version or "0").lstrip("v").split(".") if x.isdigit())


def lock_listed(directory):
    """True when the directory lists the lock by name, readable or not.

    The lock is bound into the container as a single file; when the host replaces
    that file, the bind turns into a stale handle that stat() refuses, so
    `Path.exists()` is the wrong test for "this is the project root"."""
    try:
        return LOCK in os.listdir(directory)
    except OSError:
        return False


def project_root_from(script_path):
    """The project root for a script under <results>/<ID>/verification/: the nearest
    directory above it that lists the lock."""
    p = Path(script_path).resolve()
    for parent in p.parents:
        if lock_listed(parent):
            return parent
    raise FileNotFoundError(f"no {LOCK} above {p}")


# Where a project keeps its workspace and this audit's results. Contract 0.1.60 and later
# answer it with tools/paths.py for either shape (project_layout.md): one `workspace/` with
# the results under `workspace/audit/rationale`, or a folder per agent with the results in
# its `output/`. An older contract has only the first shape, and its layout is the fallback.
PATHS_TOOL = "paths.py"
FALLBACK_SHAPE = "single-workspace"
_PATHS = {}


def contract_bind():
    """The contract's bind in the container, `/contract`; RATIONALE_CONTRACT_BIND replaces
    it, so a test can stand for a contract without a resolver wherever it runs."""
    return Path(os.environ.get("RATIONALE_CONTRACT_BIND", "/contract"))


def paths_tool(project_root):
    """The contract's tools/paths.py, or None when the contract has none: the path a lock
    names first, where it names one, and then the bind."""
    try:
        lock = yaml.safe_load((Path(project_root) / LOCK).read_text()) or {}
    except (OSError, yaml.YAMLError):
        lock = {}
    dirs = []
    path = str((lock.get("contract") or {}).get("path") or "")
    if path:
        dirs.append(Path(path) / "tools")
    dirs.append(contract_bind() / "tools")
    return next((d / PATHS_TOOL for d in dirs if (d / PATHS_TOOL).is_file()), None)


def _answer_paths(answer, root):
    """(shape, workspace, results) from the resolver's answer, or None when the answer does
    not name both folders. The results folder is looked for under this audit's name, in an
    `agents` block or directly, so a resolver that answers for every agent is read too."""
    if answer is not None and not isinstance(answer, dict):
        answer = dict(answer._asdict()) if hasattr(answer, "_asdict") else getattr(answer, "__dict__", None)
    if not isinstance(answer, dict):
        return None
    names = (SUBTREE, EVALUATOR)
    blocks = [answer]
    for k in ("agents", "agent"):
        if isinstance(answer.get(k), dict):
            blocks.insert(0, next((answer[k][n] for n in names if isinstance(answer[k].get(n), dict)), answer[k]))
    results = None
    for block in blocks:
        for k in ("results", "results_dir", "output", "output_dir", "audit"):
            v = block.get(k)
            if isinstance(v, dict):
                v = next((v[n] for n in names if v.get(n)), None)
            elif k == "audit":
                v = None             # a bare `audit` path is every auditor's parent folder, not ours
            if isinstance(v, (str, Path)) and str(v):
                results = v
                break
        if results:
            break
    workspace = answer.get("workspace") or answer.get("workspace_dir")
    if not results or not isinstance(workspace, (str, Path)):
        return None
    absolute = lambda v: Path(v) if Path(v).is_absolute() else root / v  # noqa: E731
    return str(answer.get("shape") or ""), absolute(workspace), absolute(results)


def _ask_resolver(tool, root):
    """The resolver's answer for this audit: its function when the module offers one, else
    its command line, read as YAML (which JSON also is) or as `key value` lines."""
    import contextlib
    import importlib.util
    import inspect
    import io
    tried = []
    try:
        spec = importlib.util.spec_from_file_location("contract_paths", tool)
        mod = importlib.util.module_from_spec(spec)
        # A command-line tool without a __main__ guard parses this process's argv and
        # exits on import; that is a resolver to run as a command, not a failure.
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            spec.loader.exec_module(mod)
    except (Exception, SystemExit) as e:  # a resolver that cannot be imported may still run as a command
        mod, _ = None, tried.append(f"import: {e!r}")
    for name in ("resolve", "resolve_paths", "project_paths", "paths", "layout"):
        fn = getattr(mod, name, None) if mod else None
        if not callable(fn):
            continue
        try:
            n_params = len(inspect.signature(fn).parameters)
        except (TypeError, ValueError):
            n_params = 1
        for args in ([root, SUBTREE], [root]) if n_params >= 2 else ([root],):
            try:
                got = _answer_paths(fn(*args), root)
            except Exception as e:  # a signature this reader does not know: try the next form
                tried.append(f"{name}({len(args)} args): {e}")
                continue
            if got:
                return got
            tried.append(f"{name}({len(args)} args): answer names no workspace and results folder")
    for extra in (["--agent", SUBTREE, "--yaml"], ["--agent", SUBTREE], [SUBTREE, "--yaml"], [SUBTREE],
                  ["--yaml"], []):
        cmd = [sys.executable, str(tool), str(root), *extra]
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode != 0:
            tried.append(f"{' '.join(extra) or '(no flags)'}: exit {r.returncode}")
            continue
        try:
            answer = yaml.safe_load(r.stdout)
        except yaml.YAMLError:
            answer = None
        if not isinstance(answer, dict):
            answer = dict(line.split(None, 1) for line in r.stdout.splitlines() if len(line.split(None, 1)) == 2)
        got = _answer_paths(answer, root)
        if got:
            return got
        tried.append(f"{' '.join(extra) or '(no flags)'}: output names no workspace and results folder")
    raise RuntimeError(f"{tool} is the pinned contract's resolver, but no answer it gave names the workspace "
                       f"and the {SUBTREE} results folder for {root}; tried: {'; '.join(tried)}")


def project_paths(project_root):
    """{"shape", "workspace", "results", "resolver"} for this audit in the project, the
    folders as absolute paths: the contract's resolver's answer when the pinned contract
    has one, else the one-workspace layout (`resolver` None). A resolver whose answer
    cannot be read raises rather than falling back, since the fallback would name a folder
    the project does not keep."""
    root = Path(project_root).resolve()
    tool = paths_tool(root)
    key = (str(root), str(tool), str(contract_bind()))
    if key not in _PATHS:
        if tool is None:
            _PATHS[key] = {"shape": FALLBACK_SHAPE, "workspace": root / "workspace",
                           "results": root / "workspace" / "audit" / SUBTREE, "resolver": None}
        else:
            shape, workspace, results = _ask_resolver(tool, root)
            _PATHS[key] = {"shape": shape, "workspace": workspace, "results": results, "resolver": tool}
    return dict(_PATHS[key])


def workspace_dir(project_root):
    """The project's workspace: where artifacts/, figures/, claims/ and docs/ are."""
    return project_paths(project_root)["workspace"]


def results_dir(project_root):
    """This audit's results folder in the project: one `<ID>/` per subject, lib/, index.md."""
    return project_paths(project_root)["results"]


def lib_dir_from(project_root):
    return results_dir(project_root) / "lib"


def read_contract(project_root):
    """The contract a result records: the release bound at `/contract`, or the
    session-start snapshot when that release says nothing about itself.

    No lock pins a contract: every project reads the newest release, so the version and
    commit are read from the release this session bound, which is the contract the audit
    interpreted. A lock that does name one, as a copy made for an adversarial run can, is
    read next.

    Returns (block, note): note is None when the version was read from the release or the
    lock, otherwise the sentence to record as a limitation. tools/install_lib.py writes
    the snapshot, lib/CONTRACT, at session start; a result that falls back to it records
    the identity this session started under."""
    root = Path(project_root)
    bound = contract_bind()
    read = lambda name: (bound / name).read_text().strip() if (bound / name).exists() else ""
    version, commit = read("VERSION"), read("RELEASE_COMMIT")
    if not version:
        try:
            lock = yaml.safe_load((root / LOCK).read_text()) or {}
        except (OSError, yaml.YAMLError):
            lock = {}
        named = lock.get("contract") or {}
        version, commit = str(named.get("version") or ""), str(named.get("commit") or "")
    if version:
        return {"version": version if version.startswith("v") else f"v{version}",
                "commit": commit}, None
    snapshot = lib_dir_from(root) / "CONTRACT"
    if not snapshot.exists():
        raise FileNotFoundError(f"neither {bound} nor {root / LOCK} names a contract version "
                                f"and no {snapshot} snapshot exists")
    snap = yaml.safe_load(snapshot.read_text())
    block = {"version": str(snap["version"]), "commit": snap["commit"]}
    note = (f"neither the contract bound at {bound} nor {LOCK} named a version when this result "
            f"was written; the contract version and commit are the snapshot lib/CONTRACT that "
            f"tools/install_lib.py took at {snap.get('read_at', 'session start')}")
    return block, note


# The identity components the rationale verifier reads (audit_contract.md, "Results and
# staleness", 0.1.42): the declarations, the reasons, the README, and from 0.1.46 the
# claims that concern the subject, because the claims questions are answered against
# claims.yaml and an edit there turns their answer without touching the subject (D-115).
# A result records these and no others, unless it reads more (`Result.reads()`).
RATIONALE_COMPONENTS = ("declarations", "reasons", "narrative", "claims")


def identity_tools(project_root):
    """The contract's tools/subject_identity.py candidates: the /contract bind, then the
    lock's contract path (on the host, where /contract does not exist). An unreadable
    lock (stale bind) or a lock without a path leaves only /contract."""
    try:
        lock = yaml.safe_load((Path(project_root) / LOCK).read_text()) or {}
    except OSError:
        lock = {}
    dirs = [Path("/contract/tools")]
    path = str((lock.get("contract") or {}).get("path") or "")
    if path:
        dirs.append(Path(path) / "tools")
    return [d / "subject_identity.py" for d in dirs if (d / "subject_identity.py").exists()]


def identity_sha256(subject_dir, project_root):
    """The subject's content identity, as the contract's tools/subject_identity.py
    (0.1.37 and later) computes it: the manifest without its volatile fields, then
    the README. None when the pinned contract has no such tool; the view then falls
    back to the created_at rule."""
    for tool in identity_tools(project_root):
        r = subprocess.run([sys.executable, str(tool), str(subject_dir)], capture_output=True, text=True)
        if r.returncode == 0 and r.stdout.split():
            return r.stdout.split()[-1]
    return None


def identity_components(subject_dir, project_root):
    """{component: sha256} for the subject's six identity components, as the contract's
    `tools/subject_identity.py --components` (0.1.42 and later, `claims` from 0.1.46)
    gives them; None when the pinned contract's tool records fewer than this audit
    reads."""
    for tool in identity_tools(project_root):
        r = subprocess.run([sys.executable, str(tool), str(subject_dir), "--components"],
                           capture_output=True, text=True)
        if r.returncode != 0:
            continue
        out = {}
        for line in r.stdout.splitlines():
            parts = line.split()
            if len(parts) == 3:
                out[parts[1]] = parts[2]
        if all(c in out for c in RATIONALE_COMPONENTS):
            return out
    return None


def is_stale(project_root, subject_id, old=None):
    """True when the subject changed in a way this audit would have seen since its
    current result, or no result exists: the rule the contract's audit view applies
    (audit_contract.md, "Results and staleness"). The output checksum and the recorded
    identity components are compared when the result recorded them; a result without
    components is compared by its README and manifest checksums, which is stricter than
    the view's whole-identity rule and never misses a change."""
    old = current_result(project_root, subject_id) if old is None else old
    if not old:
        return True
    d = subject_dir_for(project_root, subject_id)
    s = (old.get("subjects") or [{}])[0]
    manifest = yaml.safe_load((d / "manifest.yaml").read_text()) or {}
    shas = [o.get("sha256") for o in ([manifest.get("output")] if manifest.get("output") else [])
            + list(manifest.get("outputs") or []) if o]
    if s.get("sha256") and shas and s["sha256"] not in shas:
        return True
    recorded = s.get("identity") or {}
    if recorded:
        now = identity_components(d, project_root)
        if now is not None:
            if any(now.get(c) != h for c, h in recorded.items()):
                return True
            # A component this audit's role now requires that the result never recorded:
            # it was written before the audit was defined to read that part, so it did
            # not read what it judged (D-115). The contract's audit view says the same.
            if set(RATIONALE_COMPONENTS) - set(recorded) and all(
                    c in (now or {}) for c in RATIONALE_COMPONENTS):
                return True
            return False
    readme_now = sha256_of(d / "README.md") if (d / "README.md").exists() else ""
    return (s.get("readme_sha256") != readme_now
            or s.get("manifest_sha256") != sha256_of(d / "manifest.yaml"))


def sha256_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def skills_commit(skills_dir="/skills"):
    """HEAD of the shared skills checkout, or "" when Git cannot read it.

    The collection is not versioned or pinned (contract v0.1.34), so the commit is
    the only identity a result can record for the skills it was written under."""
    try:
        out = subprocess.run(["git", "-C", str(skills_dir), "rev-parse", "HEAD"],
                             capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.SubprocessError):
        return ""
    return out.stdout.strip() if out.returncode == 0 else ""


def subject_dir_for(project_root, subject_id):
    """The artifact or figure directory whose name starts with `<ID>_`."""
    ws = workspace_dir(project_root)
    hits = [d for sub in ("artifacts", "figures") for d in (ws / sub).glob(f"{subject_id}_*") if d.is_dir()]
    if len(hits) != 1:
        raise FileNotFoundError(f"{len(hits)} directories named {subject_id}_* under {ws}/artifacts and figures")
    return hits[0]


class Result:
    def __init__(self, subject_id, project_root, evaluator_name=EVALUATOR):
        self.project_root = Path(project_root)
        self.subject_id = subject_id
        self.subtree = results_dir(self.project_root)
        self.subject_out = self.subtree / subject_id
        contract, contract_note = read_contract(self.project_root)
        version_file = lib_dir_from(self.project_root) / "VERSION"
        version = version_file.read_text().split() if version_file.exists() else []
        commit = version[0] if version else "unknown"
        commit_state = version[1] if len(version) > 1 else ""
        self.subject_dir = subject_dir_for(self.project_root, subject_id)
        self.manifest = yaml.safe_load((self.subject_dir / "manifest.yaml").read_text())
        outputs = self.manifest.get("outputs") or []
        output = self.manifest.get("output") or (outputs[0] if outputs else {})
        self._components = identity_components(self.subject_dir, self.project_root)
        subject = {"id": subject_id,
                   "path": str(self.subject_dir.relative_to(self.project_root)),
                   "sha256": output.get("sha256", ""),
                   "readme_sha256": sha256_of(self.subject_dir / "README.md")
                   if (self.subject_dir / "README.md").exists() else "",
                   "manifest_sha256": sha256_of(self.subject_dir / "manifest.yaml")}
        if self._components:
            # 0.1.42: only the parts this audit reads, so an execution-only rerun leaves it current.
            subject["identity"] = {c: self._components[c] for c in RATIONALE_COMPONENTS}
        else:
            # The pinned contract has no --components tool. Record the whole-subject
            # hash it does offer, and nothing at all when it offers neither: the
            # result schema takes a string here, not a null.
            whole = identity_sha256(self.subject_dir, self.project_root)
            if whole:
                subject["identity_sha256"] = whole
        self.doc = {
            "audit_id": self._audit_id(),
            "audit_type": "rationale",
            "evaluated_at": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S+0000"),
            "evaluator": {"name": evaluator_name, "commit": commit,
                          **({"commit_state": commit_state} if commit_state else {}),
                          "skills_commit": skills_commit()},
            "contract": contract,
            "subjects": [subject],
            "status": "NOT_RUN",
            "checks": [],
            "limitations": [contract_note] if contract_note else [],
        }
        self._revision = None

    def _audit_id(self):
        """`R-<ID>-<date>`, with a run suffix when today's existing result is an earlier audit."""
        base = f"R-{self.subject_id}-{dt.datetime.now(dt.timezone.utc):%Y%m%d}"
        old = current_result(self.project_root, self.subject_id)
        old_id = str((old or {}).get("audit_id", ""))
        if not old or not old_id.startswith(base):
            return base
        if self._same_audit(old):
            return old_id
        m = re.fullmatch(re.escape(base) + r"(?:-(\d+))?", old_id)
        n = int(m.group(1)) + 1 if m and m.group(1) else 2
        return f"{base}-{n}"

    def _same_audit(self, old):
        """True when `old` is an interim state of this session's audit, not an earlier one."""
        session = lib_dir_from(self.project_root) / "SESSION"
        if session.exists():
            return str(old.get("evaluated_at", "")) >= session.read_text().split()[0]
        s = (old.get("subjects") or [{}])[0]
        readme_now = sha256_of(self.subject_dir / "README.md") if (self.subject_dir / "README.md").exists() else ""
        return (s.get("readme_sha256") == readme_now
                and s.get("manifest_sha256") == sha256_of(self.subject_dir / "manifest.yaml"))

    def check(self, entry, status, method, claim, checked_by, observed, evidence=(), reproduction_steps=(), cause=None,
              quotes=None, absent=None):
        """One check per catalog entry (`reason`, `fit`, `groups`, `citations`,
        `assumptions`, `claims`); the check id is `R-<ID>-<entry>`. cause, for a
        check that is not PASS: defect, declaration, precision, or unmeasurable
        (audit_contract.md, "What each status means").

        A WARN rests on a sentence and quotes it. `quotes` lists the sentences (each found
        in the subject's README or manifest, the claims file or docs/); without it, the
        quoted passages of `observed` that those texts hold are taken. `absent` lists the
        README sections the finding is that the README lacks, for a WARN that rests on a
        missing section rather than on a sentence. write() refuses a WARN that quotes
        nothing it can find (see _ground_quotes)."""
        check_id = check_id_for(self.subject_id, entry)
        if any(c["check_id"] == check_id for c in self.doc["checks"]):
            raise ValueError(f"{check_id} is already written; one check per catalog entry")
        claim, checked_by = claim.strip().rstrip("."), checked_by.strip().rstrip(".")
        entry = {
            "check_id": check_id,
            "catalog_entry": entry,
            "status": status,
            "method": method,
            "description": f"If the choice was justified, {claim}. Checked by {checked_by}. Observed: {observed}",
            "expected": claim,
            "observed": observed,
            "evidence": list(evidence),
            "reproduction_steps": list(reproduction_steps),
        }
        if cause:
            entry["cause"] = cause
        if quotes is not None:
            entry["_quotes"] = [str(q) for q in quotes]
        if absent is not None:
            entry["_absent"] = [str(a) for a in absent]
        self.doc["checks"].append(entry)
        self.doc["checks"].sort(key=lambda c: ENTRIES[c["catalog_entry"]])
        return entry

    def not_applicable(self, entry, reason):
        """Record that a catalog entry has nothing to examine on this subject: a check of
        status NOT_APPLICABLE, with the reason in `observed`.

        It is neither a pass nor a failure and contributes to no roll-up, because a check
        with no instance to examine has examined nothing. It sits among `checks` all the
        same, where the audit view counts it as absent and a reader of the result finds
        it (audit_contract.md, "What each status means"); an entry kept in a list of its
        own is read by no tool. write() records the entries `inapplicable()` names this
        way when their check would otherwise be a PASS by construction."""
        check_id = check_id_for(self.subject_id, entry)
        if any(c["check_id"] == check_id for c in self.doc["checks"]):
            raise ValueError(f"{check_id} is already written as a check")
        if not str(reason).strip():
            raise ValueError(f"{check_id}: not applicable needs its reason")
        reason = str(reason).strip()
        self.doc["checks"].append({
            "check_id": check_id,
            "catalog_entry": entry,
            "status": NOT_APPLICABLE,
            "method": "inspection",
            "description": f"If the choice was justified, {QUESTION[entry]}. Nothing to examine: {reason}",
            "expected": QUESTION[entry],
            "observed": reason,
            "evidence": [],
            "reproduction_steps": [],
        })
        self.doc["checks"].sort(key=lambda c: ENTRIES[c["catalog_entry"]])

    def revise(self, reason):
        """Allow write() to give an unchanged subject, at the evaluator commit its current
        result was written at, a verdict other than that result's, and say why in the
        limitations. Without it write() refuses (see _verdict_changes)."""
        self._revision = str(reason).strip()

    def _apply_inapplicable(self):
        """A PASS on an entry `inapplicable()` names becomes NOT_APPLICABLE in place, with
        the reason in `observed` and the question it asked kept; a check that is not PASS
        on such an entry found something and stays as it is."""
        for entry, reason in inapplicable(self.manifest).items():
            check = next((c for c in self.doc["checks"] if c["catalog_entry"] == entry), None)
            if check is not None and check["status"] == "PASS":
                reason = str(reason).strip()
                check["status"] = NOT_APPLICABLE
                check["observed"] = reason
                # The catalog's own sentence reads as a question a reader can judge; the
                # check's `expected` is left exactly as it was written, because a
                # project's dispositions are keyed to the hash of that text.
                check["description"] = (f"If the choice was justified, {QUESTION[entry]}. "
                                        f"Nothing to examine: {reason}")
                check.pop("cause", None)

    def _claim_set(self):
        """The claims the claims file lists with this subject in their evidence, and the
        hash of that set (the `claims` identity component) when the contract gives one."""
        path = workspace_dir(self.project_root) / "claims" / "claims.yaml"
        claims = (yaml.safe_load(path.read_text()) or {}).get("claims") or [] if path.exists() else []
        citing = sorted(c["claim_id"] for c in claims
                        if any((e or {}).get("id") == self.subject_id for e in c.get("evidence") or []))
        out = {"citing": citing}
        if self._components and self._components.get("claims"):
            out["claims_sha256"] = self._components["claims"]
        return out

    def _ground_quotes(self):
        """Give each WARN the sentence it rests on, found in the current text, and each WARN
        and every `claims` and `assumptions` check the claim set it was checked against.

        Two sessions can then be compared: the same subject at one commit should give the
        same verdict resting on the same quoted sentence. A WARN that quotes nothing the
        subject's README or manifest, the claims file or docs/ holds, and names no README
        section it finds absent, is refused: a WARN that cannot quote its sentence is not
        a WARN."""
        from rationale_evidence import find_quote, quoted_passages, readme_sections, subject_texts
        texts = subject_texts(self.project_root, self.subject_dir)
        secs = readme_sections(self.subject_dir / "README.md")
        claim_set = None
        for c in self.doc["checks"]:
            given, absent = c.pop("_quotes", None), c.pop("_absent", None)
            if c["status"] in QUOTED_STATUSES:
                found = []
                for q in (given if given is not None else quoted_passages(c["observed"], double=True)):
                    source = find_quote(q, texts)
                    if source is None and given is not None:
                        raise ValueError(f"{c['check_id']}: quoted sentence not in the subject's README or "
                                         f"manifest, the claims file or docs/: {q!r}")
                    if source is not None:
                        found.append({"sentence": " ".join(q.split()), "source": source})
                for a in absent or []:
                    if secs.get(a, "").strip():
                        raise ValueError(f"{c['check_id']}: README section {a!r} is present, not absent")
                if not found and not absent:
                    raise ValueError(f"{c['check_id']} is {c['status']} but quotes no sentence of the subject's "
                                     "README or manifest, the claims file or docs/, and names no absent README "
                                     "section: quote the sentence it rests on")
                if found:
                    c["quotes"] = found
                if absent:
                    c["absent_sections"] = list(absent)
            if c["status"] in QUOTED_STATUSES or c["catalog_entry"] in ("claims", "assumptions"):
                claim_set = claim_set or self._claim_set()
                c["claim_set"] = dict(claim_set)

    def _unchanged_since(self, old):
        """True when `old` recorded the subject's identity and nothing in it has changed."""
        s = (old.get("subjects") or [{}])[0]
        recorded, now = s.get("identity") or {}, self._components or {}
        if not recorded or not now or s.get("sha256") != self.doc["subjects"][0].get("sha256"):
            return False
        return all(now.get(c) == h for c, h in recorded.items())

    def _verdict_changes(self, old):
        """[(check_id, before, after)] for each catalog entry whose verdict differs from
        `old`'s: the status (NOT_APPLICABLE for an entry recorded as such), and for a WARN
        in both, the quoted sentences when both recorded them."""
        def verdicts(doc):
            out = {}
            for c in doc.get("checks") or []:
                entry = c.get("catalog_entry") or parse_check_id(c.get("check_id"), self.subject_id)[0]
                out[entry] = (c.get("status"), tuple(q.get("sentence") for q in c.get("quotes") or []))
            # A result written before a not-applicable entry became a check keeps it in a
            # list of its own; it is read here so an earlier verdict still compares.
            for n in doc.get("not_applicable") or []:
                out[n.get("catalog_entry")] = (NOT_APPLICABLE, ())
            return out
        before, after = verdicts(old), verdicts(self.doc)
        changes = []
        for entry in [e for e in ENTRIES if e in before and e in after]:
            (s0, q0), (s1, q1) = before[entry], after[entry]
            if s0 != s1:
                changes.append((check_id_for(self.subject_id, entry), s0, s1))
            elif s1 in QUOTED_STATUSES and q0 and q1 and q0 != q1:
                changes.append((check_id_for(self.subject_id, entry), f"{s0} quoting {list(q0)}",
                                f"{s1} quoting {list(q1)}"))
        return changes

    def _check_stability(self, old):
        """An earlier audit of an unchanged subject gives the same verdict: at the same
        evaluator commit a change is refused unless revise() says why; at another commit it
        is written and listed in the limitations, so the drift is visible."""
        if not old or old.get("audit_id") == self.doc["audit_id"] or not self._unchanged_since(old):
            return
        changes = self._verdict_changes(old)
        if not changes:
            return
        listed = "; ".join(f"{cid} {a} -> {b}" for cid, a, b in changes)
        commit, old_commit = self.doc["evaluator"]["commit"], (old.get("evaluator") or {}).get("commit")
        if commit == old_commit and commit != "unknown":
            if not self._revision:
                raise ValueError(f"{self.subject_id} is unchanged since {old.get('audit_id')} at the same evaluator "
                                 f"commit {commit}, and the verdict differs: {listed}. Two sessions at one commit "
                                 "agree on an unchanged subject; call revise(reason) if the earlier verdict was wrong")
            self.limitation(f"Verdict revised on a subject unchanged since {old.get('audit_id')}, at the same "
                            f"evaluator commit {commit}: {listed}. Reason: {self._revision}")
        else:
            self.limitation(f"The subject is unchanged since {old.get('audit_id')} (evaluator commit {old_commit}); "
                            f"at evaluator commit {commit} the verdict differs: {listed}"
                            + (f". Reason: {self._revision}" if self._revision else ""))

    def _retire_evidence(self, old, archived):
        """Keep verification/ to what the new result cites (audit_contract.md, "Audit
        subtree layout"). A file the old result cited, or a table a judge_*() helper writes,
        that the new result does not cite moves to superseded/evidence/ when the archived
        result cites it, whose evidence path is changed to match; otherwise it is removed.
        This is what retires claims_named_in_text.tsv once no claim names the subject."""
        cited = {e for c in self.doc["checks"] for e in c.get("evidence") or []}
        old_cited = {e for c in (old or {}).get("checks") or [] for e in c.get("evidence") or []}
        candidates = {e for e in old_cited if e.startswith("verification/")}
        candidates |= {f"verification/{t}" for t in LIB_TABLES}
        moved = {}
        for rel in sorted(candidates - cited):
            f = self.subject_out / rel
            if not f.is_file():
                continue
            if archived is not None and rel in old_cited:
                dest_dir = self.subject_out / "superseded" / "evidence"
                dest_dir.mkdir(parents=True, exist_ok=True)
                dest = dest_dir / f.name
                if dest.exists() and dest.read_bytes() != f.read_bytes():
                    dest = dest_dir / f"{f.stem}.{old.get('evaluated_at', 'previous')}{f.suffix}"
                if dest.exists():
                    f.unlink()
                else:
                    f.rename(dest)
                moved[rel] = str(dest.relative_to(self.subject_out))
            else:
                f.unlink()
        # Every superseded result citing a moved file takes the new path, the one edit a
        # superseded result takes.
        for path in sorted((self.subject_out / "superseded").glob("*.yaml")) if moved else []:
            doc = yaml.safe_load(path.read_text()) or {}
            if not any(e in moved for c in doc.get("checks") or [] for e in c.get("evidence") or []):
                continue
            for c in doc.get("checks") or []:
                c["evidence"] = [moved.get(e, e) for e in c.get("evidence") or []]
            path.write_text(yaml.safe_dump(doc, sort_keys=False, allow_unicode=True, width=100))

    def reads(self, *components):
        """Record further identity components this audit read in this case, such as
        `content` when a `groups` recount reads the subject's own tables, so an edit to
        them stales the result (audit_contract.md, "Results and staleness")."""
        ident = self.doc["subjects"][0].get("identity")
        if ident is None:
            return
        for c in components:
            if c not in self._components:
                raise ValueError(f"{c!r} is not an identity component: {', '.join(self._components)}")
            ident[c] = self._components[c]

    def limitation(self, text):
        self.doc["limitations"].append(text)

    def overall(self):
        """The worst check status; a check with nothing to examine counts for nothing, so a
        subject whose every check is NOT_APPLICABLE is NOT_RUN rather than PASS. A
        `MUST_RUN` entry that could not be run makes the result NOT_RUN however many
        others passed."""
        st = [c["status"] for c in self.doc["checks"] if c["status"] != NOT_APPLICABLE]
        if "FAIL" in st:
            return "FAIL"
        if "WARN" in st:
            return "WARN"
        blocked = any(c["status"] == "NOT_RUN"
                      and parse_check_id(c["check_id"], self.subject_id)[0] in MUST_RUN
                      for c in self.doc["checks"])
        if not st or all(s == "NOT_RUN" for s in st) or blocked:
            return "NOT_RUN"
        return "PASS"

    def write(self):
        self._apply_inapplicable()
        self._ground_quotes()
        self.doc["status"] = self.overall()
        self.subject_out.mkdir(parents=True, exist_ok=True)
        out = self.subject_out / "audit.yaml"
        old, archived = None, None
        if out.exists():
            old = yaml.safe_load(out.read_text()) or {}
            self._check_stability(old)
            # An earlier audit is archived; an interim state of this audit (same
            # audit_id) is replaced (audit_contract.md, "Audit subtree layout").
            if old.get("audit_id") != self.doc["audit_id"]:
                sup = self.subject_out / "superseded"
                sup.mkdir(exist_ok=True)
                stem = str(old.get("evaluated_at", "previous"))
                target, k = sup / f"{stem}.yaml", 1
                while target.exists():   # two results within one second keep both files
                    k += 1
                    target = sup / f"{stem}-{k}.yaml"
                out.rename(target)
                archived = target
        self._retire_evidence(old, archived)
        out.write_text(yaml.safe_dump(self.doc, sort_keys=False, allow_unicode=True, width=100))
        return out


def current_result(project_root, subject_id):
    """The subject's current audit.yaml as a dict, or None."""
    path = results_dir(project_root) / subject_id / "audit.yaml"
    return yaml.safe_load(path.read_text()) if path.exists() else None


def needs_audit(project_root, subject_id):
    """True when the subject changed in a part this audit reads since the current result,
    or none exists (`is_stale()`)."""
    return is_stale(project_root, subject_id)
