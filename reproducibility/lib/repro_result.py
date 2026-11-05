#!/usr/bin/env python3
"""Build and write one reproducibility `audit.yaml` in the contract's audit-result schema.

Two kinds of subject (audit_contract.md, "Reproducibility verifier"):

- `PROJECT`: runnability. Could someone else run the analysis from the code and
  the documented instructions? Its checks record each point where the
  instructions were insufficient.
- an artifact or figure ID: reproduction. The clone's output compared with
  production by the contract's rule (checksum-equal; else content-equal with the
  reason; else not reproduced).

Every result carries a `rerun` block naming the clone: its path as the auditor
saw it, the commit cloned, whether the working tree was clean, the image, and
when the clone was made (reproducibility.md, "Rerun environment").

Checks are the contract's catalog entries (audit_contract.md, "Catalogs",
Reproducibility) and no others, read from the pinned contract's document
(`catalog()`; this library keeps no copy of the list). `Result.check()` takes the entry name, and the
input id for `lineage`, and builds the id `P-<ID>-<entry>`; an entry outside the
catalog, or one asked twice of a subject, is an error. Each check is three
statements: what must be true if the analysis is reproducible (`claim`), how it
was checked (`checked_by`), what was found (`observed`).

The comparison presupposes the clone holds the same code (reproducibility.md,
"Comparison"), so `clone-commit` and `clone-script` are written before any
`reproduced` check, never after:

- `clone-commit` (PROJECT, once per pass): the commit `git -C /rerun rev-parse
  HEAD` gives is the one this result's `rerun.commit` records. Any other commit
  is FAIL on the audit's own setup, and every `reproduced` check of that pass is
  NOT_RUN.
- `clone-script` (per subject): the clone's copy of the script and every sourced
  file the production manifest's `generated_by.code` records carries those same
  checksums. Where one differs, this entry is WARN, cause `declaration`, naming
  the differing file, and the subject's `reproduced` is NOT_RUN, cause
  `unmeasurable` (never FAIL: a clone running different text is not running the
  subject under test) (D-94).

A subject whose outputs the clone produced only after the verifier edited a
script or invoked a step the documented procedure did not reach is not
reproduced by the documented procedure, whatever the checksums say: `reproduced`
takes `workaround=` naming the edit or the invocation, and the check is then
FAIL, cause `declaration` unless the caller gives another, with the checksum
outcome and the workaround in the observation (D-64; D-60 had it WARN). What
the edited script makes is evidence for the fix, not of reproduction.
`PROJECT`'s `runnable` records the same insufficiency as its own finding.

A fault of the documented procedure as a whole is a verdict on `PROJECT` alone: each
subject's `reproduced` takes `project_finding=` naming the PROJECT check and keeps the
status its own comparison gives (Meta-Agent inbox 2026-10-16).

    from repro_result import project_root_from, Result, rerun_block
    root = project_root_from(__file__)      # <results>/A20/verification/x.py; results_dir(root) is <results>
    res = Result("A20", root, rerun=rerun_block("/rerun", clean=True))   # clean: the status recorded before the rerun
    res.check("reproduced", "PASS", "direct_calculation",
              claim="the clone's data.rds has the checksum production's manifest records",
              checked_by="sha256 of the clone's artifacts/A20_de/data.rds against /project's manifest",
              observed="both 3f9c...; 1 output, checksum-equal")          # id P-A20-reproduced
    res.check("lineage", "PASS", "direct_calculation", input_id="A17b", ...)   # id P-A20-lineage-A17b
    res.write()
    # outputs equal, but only after a step the instructions lack: FAIL, cause declaration
    Result("A23", root, rerun=...).check("reproduced", "PASS", "direct_calculation", ..., observed="checksum-equal",
              workaround="run_chain.sh step 23 names a script that does not exist; ran Rscript scripts/23_composition.R by hand")

A subject list_subjects.py marks `=` (regenerated with the run identity its current result
recorded) is not rerun: `Result(ID, root, rerun=...).cite()` writes its one `cited` check from
that result (REP-B05) and refuses when the identity changed.

Audit ids are `P-<ID>-<date>`; a result written before the session start in
`lib/SESSION` (tools/install_lib.py) is an earlier audit, archived on rewrite
with a run suffix on the new id. Results written under a contract before 0.1.40,
which introduced the catalogs, keep their numbered check ids.
"""

import datetime as dt
import hashlib
import os
import re
import subprocess
import sys
from pathlib import Path

import yaml

SUBTREE = "reproducibility"
EVALUATOR = "reproducibility-audit"
PREFIX = "P"
PROJECT_SUBJECT = "PROJECT"

# The contract's catalog for this auditor is read from the pinned contract's audit_contract.md,
# "Catalogs", Reproducibility, and not kept here: a copy here went stale when 0.1.51 added
# `prose` (Meta-Agent inbox 2026-10-09; REP-M15). An entry written `name-<input>` there is asked
# once per declared input and carries the input id (`lineage`). `clone-commit` and `clone-script`
# must be written before `reproduced`, never after (D-94).
CATALOG_HEADING = "### Reproducibility (`P`)"
_catalog_cache = {}


def lock_file(root):
    """The project's lock under `root`: the bound copy at the root, or the tracked one in
    `meta_data/`, which is all a clone holds. The root file a launch leaves is empty, so
    it counts only when it holds something."""
    bound = Path(root) / "contract.lock.yaml"
    if bound.is_file() and bound.stat().st_size:
        return bound
    tracked = Path(root) / "meta_data" / "contract.lock.yaml"
    return tracked if tracked.is_file() else bound


def contract_dirs(project_root="/project"):
    """Where the pinned contract may be: $REPRO_CONTRACT_DIR, then the /contract bind, then the
    `contract.path` of the project's lock."""
    import os
    dirs = []
    if os.environ.get("REPRO_CONTRACT_DIR"):
        dirs.append(Path(os.environ["REPRO_CONTRACT_DIR"]))
    dirs.append(Path("/contract"))
    lock = lock_file(project_root)
    if lock.exists():
        path = ((yaml.safe_load(lock.read_text()) or {}).get("contract") or {}).get("path")
        if path:
            dirs.append(Path(path))
    return dirs


# Where this agent's results and the analysis workspace are, for a project of either shape
# (the contract's project_layout.md): one `workspace/` with the results under
# `workspace/audit/reproducibility`, or one folder per agent with the results in this agent's
# `output/`. Contract 0.1.61 and later answer it in one call, `tools/paths.py`'s
# `for_agent(project, agent)`; nothing else is asked (Meta-Agent inbox 2026-10-28).
AGENT = "reproducibility"
_where_cache = {}


def pinned_contract_dir(project_root):
    """The one contract the project pins: the first of contract_dirs() that exists."""
    return next((d for d in contract_dirs(project_root) if d.is_dir()), None)


def where(project_root):
    """{project, results, workspace, shape, ...} for `project_root`, every path absolute.

    The pinned contract's `tools/paths.py` answers when it has one. A contract without that
    tool (0.1.60 and earlier) keeps one workspace, so the answer is that layout. A resolver
    whose answer cannot be read raises instead of falling back: the fallback would name a
    folder the project does not keep, and a result written there would be read by no one."""
    import importlib.util
    project = Path(project_root).resolve()
    contract = pinned_contract_dir(project)
    tool = contract / "tools" / "paths.py" if contract else None
    if not tool or not tool.exists():
        return {"project": str(project), "shape": "single-workspace",
                "workspace": str(project / "workspace"),
                "results": str(project / "workspace" / "audit" / AGENT)}
    key = (str(project), str(tool), tool.stat().st_mtime_ns)
    if key not in _where_cache:
        spec = importlib.util.spec_from_file_location(f"contract_paths_{len(_where_cache)}", tool)
        module = importlib.util.module_from_spec(spec)
        sys.path.insert(0, str(tool.parent))
        try:
            spec.loader.exec_module(module)
            answer = module.for_agent(str(project), AGENT)
        except Exception as e:
            raise RuntimeError(f"{tool}: for_agent({str(project)!r}, {AGENT!r}) failed: {e}") from e
        finally:
            sys.path.remove(str(tool.parent))
        # paths.py gives Path objects (0.1.61) or strings; either is read, and strings are kept.
        if not isinstance(answer, dict) or not all(
                isinstance(answer.get(k), (str, os.PathLike)) and Path(answer[k]).is_absolute()
                for k in ("results", "workspace")):
            raise RuntimeError(f"{tool}: for_agent({str(project)!r}, {AGENT!r}) gave {answer!r}, "
                               "not absolute `results` and `workspace` paths")
        _where_cache[key] = {k: os.fspath(v) if isinstance(v, os.PathLike) else v
                             for k, v in answer.items()}
    return dict(_where_cache[key])


def results_dir(project_root):
    """This agent's results folder in the project: `workspace/audit/reproducibility` or `reproducibility/output`."""
    return Path(where(project_root)["results"])


def workspace_dir(project_root):
    """The analysis agent's workspace (artifacts/, figures/, scripts/): `workspace` or `analysis/output`."""
    return Path(where(project_root)["workspace"])


def catalog_document():
    for d in contract_dirs():
        for doc in (d / "contract" / "audit_contract.md", d / "audit_contract.md"):
            if doc.exists():
                return doc
    raise FileNotFoundError("no audit_contract.md under " + ", ".join(map(str, contract_dirs())) +
                            "; the catalog is read from the pinned contract (REP-M15)")


def parse_catalog(text):
    """{"PROJECT": entries, "subject": entries, "per_item": entries} from the Reproducibility
    section: the table after "On the subject `PROJECT`" and the one after "Per artifact and figure"."""
    if CATALOG_HEADING not in text:
        raise ValueError(f"audit_contract.md has no {CATALOG_HEADING!r} section")
    section = text.split(CATALOG_HEADING, 1)[1]
    section = re.split(r"\n#{1,3} ", section, maxsplit=1)[0]
    tables = {"PROJECT": [], "subject": []}
    per_item = []
    current = None
    for line in section.splitlines():
        if line.startswith("On the subject `PROJECT`"):
            current = "PROJECT"
        elif line.startswith("Per artifact and figure"):
            current = "subject"
        m = re.match(r"\|\s*`([^`]+)`\s*\|", line)
        if current and m:
            entry = m.group(1)
            if entry.endswith("-<input>"):
                entry = entry[:-len("-<input>")]
                per_item.append(entry)
            tables[current].append(entry)
    if not tables["PROJECT"] or not tables["subject"]:
        raise ValueError("audit_contract.md's Reproducibility catalog has no PROJECT or per-subject table")
    return {"PROJECT": tuple(tables["PROJECT"]), "subject": tuple(tables["subject"]), "per_item": tuple(per_item)}


def catalog():
    doc = catalog_document()
    key = (str(doc), doc.stat().st_mtime_ns)
    if key not in _catalog_cache:
        _catalog_cache[key] = parse_catalog(doc.read_text())
    return _catalog_cache[key]


CATALOG_SINCE = (0, 1, 40)
# The one check a workaround changes: outputs obtained only after an edit or a hand invocation
# are FAIL, cause declaration unless another is given (D-64).
WORKAROUND_ENTRY = "reproduced"


def catalog_for(subject_id):
    return catalog()["PROJECT" if subject_id == PROJECT_SUBJECT else "subject"]


def check_id_for(subject_id, entry, input_id=None):
    """`P-<subject>-<entry>`, or `P-<subject>-lineage-<input>`; ValueError outside the catalog."""
    entries = catalog_for(subject_id)
    if entry not in entries:
        raise ValueError(f"{entry!r} is not a catalog entry for {subject_id}; the catalog is {', '.join(entries)}. "
                         "A question the catalog lacks is a proposed entry in the report, not a check")
    per_item = catalog()["per_item"]
    if entry in per_item and not input_id:
        raise ValueError(f"{entry!r} is asked once per declared input and needs input_id")
    if entry not in per_item and input_id:
        raise ValueError(f"{entry!r} is asked once per subject and takes no input_id")
    return f"{PREFIX}-{subject_id}-{entry}" + (f"-{input_id}" if input_id else "")


# The entries this audit must run on a subject it reports on. On the project it is
# `runnable`: a documented run that could not be followed leaves everything else
# unverified. On an artifact or figure it is `reproduced`, the comparison of the clone's
# output with production, or `cited` where the result is the one check that carries an
# earlier result forward. A result whose must-run entry could not be run is NOT_RUN
# however many others passed (audit_contract.md, "A result's status from its checks";
# the user's decision of 2026-10-30); any other NOT_RUN is recorded with its cause and
# leaves the status to the rest.
MUST_RUN_PROJECT = ("runnable",)
MUST_RUN_SUBJECT = ("reproduced",)
MUST_RUN_CITED = ("cited",)


def entry_of(subject_id, check_id):
    """The catalog entry a check id names, or None: `P-A20-script` is `script`, and
    `P-A20-lineage-A17b` is `lineage`, the entry asked once per declared input."""
    head = f"{PREFIX}-{subject_id}-"
    if not str(check_id).startswith(head):
        return None
    rest = str(check_id)[len(head):]
    if rest in catalog_for(subject_id):
        return rest
    for per_item in catalog()["per_item"]:
        if rest.startswith(per_item + "-"):
            return per_item
    return None


def must_run_for(subject_id, checks):
    """The entries a result of this subject must have run. A result that holds the
    `cited` check is the one written without a rerun, so `cited` is what it must have."""
    if subject_id == PROJECT_SUBJECT:
        return MUST_RUN_PROJECT
    if any(entry_of(subject_id, c.get("check_id")) == "cited" for c in checks):
        return MUST_RUN_CITED
    return MUST_RUN_SUBJECT


def check_id_problem(subject_id, check_id):
    """Why `check_id` is not a catalog id for `subject_id`, or None when it is."""
    head = f"{PREFIX}-{subject_id}-"
    if not str(check_id).startswith(head):
        return f"{check_id}: a check id is {head}<entry>"
    rest = str(check_id)[len(head):]
    entries = catalog_for(subject_id)
    per_items = catalog()["per_item"]
    if rest in entries and rest not in per_items:
        return None
    for per_item in per_items:
        if per_item in entries and rest.startswith(per_item + "-") and len(rest) > len(per_item) + 1:
            return None
    return f"{check_id}: {rest!r} is not in the catalog for {subject_id} ({', '.join(entries)})"


def contract_version_tuple(version):
    return tuple(int(x) for x in str(version or "0").lstrip("v").split(".") if x.isdigit())


def project_root_from(script_path):
    """The project root for a script under the results folder's <ID>/verification/."""
    p = Path(script_path).resolve()
    for parent in p.parents:
        if (parent / "contract.lock.yaml").exists():
            return parent
    raise FileNotFoundError(f"no contract.lock.yaml above {p}")


def lib_dir_from(project_root):
    return results_dir(project_root) / "lib"


def identity_sha256(subject_dir, project_root):
    """The subject's content identity, as the contract's tools/subject_identity.py
    (0.1.37 and later) computes it: the manifest without its volatile fields, then
    the README. The audit view marks a result STALE when this changes, and not
    when the manifest was merely rewritten. None when the pinned contract has no
    such tool; the view then falls back to the created_at rule."""
    # Every place the pinned contract may be, which is the one list `contract_dirs`
    # keeps: a session has it at /contract, and a check run outside the agent's own
    # container has it wherever `REPRO_CONTRACT_DIR` says.
    for base in contract_dirs(project_root):
        tool = base / "tools" / "subject_identity.py"
        if tool.exists():
            r = subprocess.run([sys.executable, str(tool), str(subject_dir)], capture_output=True, text=True)
            if r.returncode == 0 and r.stdout.split():
                return r.stdout.split()[-1]
    return None


REPRO_COMPONENTS = ("content", "execution", "declarations")


def identity_components(subject_dir, project_root):
    """{content, execution, declarations}: the identity components the reproducibility
    audit reads, as the contract's `tools/subject_identity.py --components` (0.1.43 and
    later) computes them. The audit view then stales the result only when one of these
    changes, not on a README edit or a reworded rationale. None when the pinned contract's
    tool has no components; the result then keeps only identity_sha256."""
    for base in contract_dirs(project_root):
        tool = base / "tools" / "subject_identity.py"
        if tool.exists() and "--components" in tool.read_text():
            r = subprocess.run([sys.executable, str(tool), str(subject_dir), "--components"],
                               capture_output=True, text=True)
            if r.returncode == 0:
                parts = {c: h for _, c, h in (line.split() for line in r.stdout.splitlines() if line.strip())}
                if all(c in parts for c in REPRO_COMPONENTS):
                    return {c: parts[c] for c in REPRO_COMPONENTS}
    return None


def sha256_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def subject_dir_for(project_root, subject_id):
    """The artifact or figure directory whose name starts with `<ID>_`."""
    ws = workspace_dir(project_root)
    hits = [d for sub in ("artifacts", "figures") for d in (ws / sub).glob(f"{subject_id}_*") if d.is_dir()]
    if len(hits) != 1:
        raise FileNotFoundError(f"{len(hits)} directories named {subject_id}_* under {ws}/artifacts and figures")
    return hits[0]


def run_identity(manifest):
    """sha256 of what a rerun of this subject depends on and produces: the inputs'
    checksums, the outputs' checksums, the script's and sourced files' checksums,
    the image record (name, version, software_sha256), the declared parameters
    and the seed. Not the times, the host or the container path: a subject rerun
    on another day with the same identity is the same reproduction, and its
    result can cite the earlier one instead of running again (D-50)."""
    gb = manifest.get("generated_by") or {}
    code = gb.get("code") or {}
    img = gb.get("image") or {}
    ident = {
        "inputs": sorted((str(i.get("artifact_id") or i.get("figure_id") or i.get("path") or ""), str(i.get("sha256") or ""))
                         for i in (manifest.get("inputs") or []) if isinstance(i, dict)),
        "outputs": sorted((str(o.get("path") or ""), str(o.get("sha256") or "")) for o in manifest_outputs(manifest)),
        "script_sha256": code.get("script_sha256"),
        "sourced": sorted((str(x.get("path")), str(x.get("sha256"))) for x in (code.get("sourced") or []) if isinstance(x, dict)),
        "image": {k: img.get(k) for k in ("name", "version", "software_sha256")},
        "parameters": (manifest.get("operation") or {}).get("parameters"),
        "random_seed": gb.get("random_seed"),
    }
    return hashlib.sha256(yaml.safe_dump(ident, sort_keys=True, default_flow_style=False).encode()).hexdigest()


def manifest_outputs(manifest):
    """[{path, sha256}] for an artifact's `output` or a figure's `outputs`."""
    outs = [manifest["output"]] if isinstance(manifest.get("output"), dict) else (manifest.get("outputs") or [])
    return [o for o in outs if isinstance(o, dict)]


def git(path, *args):
    r = subprocess.run(["git", "-C", str(path), *args], capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else None


def rerun_block(clone_path, image=None, clean=None):
    """The `rerun` block for a result: what the clone is, read from the clone itself.

    `clean` is whether the working tree was clean when the clone was made, before the
    rerun. Pass it from the git status recorded at the start of the session: a rerun
    rewrites the manifests and READMEs the repository tracks, so the status read after
    it is never clean and says nothing about the state that was cloned. When it is not
    given, the status is read now."""
    clone = Path(clone_path)
    lock_path = lock_file(clone)
    lock = (yaml.safe_load(lock_path.read_text()) or {}) if lock_path.exists() else {}
    img = image or (lock.get("image") or {})
    if clean is None:
        status = git(clone, "status", "--short")
        clean = (status == "") if status is not None else None
    return {
        "path": str(clone),
        "commit": git(clone, "rev-parse", "HEAD") or "unknown",
        "clean": clean,
        "image": {k: img.get(k) for k in ("name", "version", "sha256", "software_sha256") if img.get(k)} if isinstance(img, dict) else img,
        "created_at": dt.datetime.fromtimestamp(clone.stat().st_mtime, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S+0000") if clone.exists() else None,
    }


def skills_commit():
    """HEAD of the skills checkout bound at /skills, read from its .git files; '' when absent."""
    git_dir = Path("/skills/.git")
    try:
        head = (git_dir / "HEAD").read_text().strip()
        if head.startswith("ref: "):
            ref = git_dir / head[5:]
            if ref.exists():
                return ref.read_text().strip()
            packed = git_dir / "packed-refs"
            for line in packed.read_text().splitlines() if packed.exists() else []:
                if line.endswith(" " + head[5:]):
                    return line.split()[0]
            return ""
        return head
    except OSError:
        return ""


def contract_block(lock=None, contract=None):
    """The contract a result records: the release this session has bound.

    No lock pins a contract: every project reads the newest release, so the version and
    commit come from the release bound at `/contract`, which is the contract this
    evaluation interpreted. A lock that does name one, as a copy made for an adversarial
    run can, is the fallback.
    """
    folder = Path(contract) if contract else contract_dirs()[0]
    read = lambda name: (folder / name).read_text().strip() if (folder / name).exists() else ""
    version, commit = read("VERSION"), read("RELEASE_COMMIT")
    named = (lock or {}).get("contract") or {}
    version = version or str(named.get("version") or "")
    commit = commit or str(named.get("commit") or "")
    if version and not version.startswith("v"):
        version = f"v{version}"
    return {"version": version, "commit": commit}


class Result:
    def __init__(self, subject_id, project_root, rerun, evaluator_name=EVALUATOR):
        self.project_root = Path(project_root).resolve()
        self.subject_id = subject_id
        self.subtree = results_dir(self.project_root)
        self.subject_out = self.subtree / subject_id
        lock = yaml.safe_load((self.project_root / "contract.lock.yaml").read_text())
        version_file = lib_dir_from(self.project_root) / "VERSION"
        commit = version_file.read_text().split()[0] if version_file.exists() else "unknown"
        if subject_id == PROJECT_SUBJECT:
            # The project as a whole: its identity is the lock and the scripts' checksums, those in
            # subdirectories (lib/, figures/, panels/) included, each named by its path under scripts/.
            root = workspace_dir(self.project_root) / "scripts"
            scripts = sorted(p for p in root.rglob("*") if p.is_file()
                             and not any(part.startswith(".") or part == "__pycache__"
                                         for part in p.relative_to(root).parts))
            h = hashlib.sha256()
            for p in scripts:
                h.update(p.relative_to(root).as_posix().encode()); h.update(sha256_of(p).encode())
            subject = {"id": PROJECT_SUBJECT, "path": root.relative_to(self.project_root).as_posix(),
                       "sha256": h.hexdigest(), "scripts": len(scripts),
                       "lock_sha256": sha256_of(self.project_root / "contract.lock.yaml")}
        else:
            self.subject_dir = subject_dir_for(self.project_root, subject_id)
            manifest = yaml.safe_load((self.subject_dir / "manifest.yaml").read_text())
            outs = manifest_outputs(manifest)
            subject = {"id": subject_id,
                       "path": str(self.subject_dir.relative_to(self.project_root)),
                       "sha256": outs[0].get("sha256", "") if outs else "",
                       "manifest_sha256": sha256_of(self.subject_dir / "manifest.yaml"),
                       "run_identity": run_identity(manifest),
                       "generated_by_commit": ((manifest.get("generated_by") or {}).get("code") or {}).get("commit")
                                              or (manifest.get("generated_by") or {}).get("commit")}
            # Where the pinned contract has no subject_identity.py there is no whole-subject
            # identity, and the key is left out: the result schema asks for a string, so a
            # null would make the result invalid, and the audit view falls back to created_at.
            whole = identity_sha256(self.subject_dir, self.project_root)
            if whole:
                subject["identity_sha256"] = whole
            components = identity_components(self.subject_dir, self.project_root)
            if components:
                subject["identity"] = components
        self.doc = {
            "audit_id": self._audit_id(),
            "audit_type": "reproducibility",
            "evaluated_at": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S+0000"),
            "evaluator": {"name": evaluator_name, "commit": commit, "skills_commit": skills_commit()},
            "contract": contract_block(lock),
            "subjects": [subject],
            "rerun": dict(rerun),
            "status": "NOT_RUN",
            "checks": [],
            "limitations": [],
        }

    def _audit_id(self):
        base = f"{PREFIX}-{self.subject_id}-{dt.datetime.now(dt.timezone.utc):%Y%m%d}"
        old = current_result(self.project_root, self.subject_id)
        old_id = str((old or {}).get("audit_id", ""))
        if not old or not old_id.startswith(base):
            return base
        session = lib_dir_from(self.project_root) / "SESSION"
        if session.exists() and str(old.get("evaluated_at", "")) >= session.read_text().split()[0]:
            return old_id
        if not session.exists():
            return old_id
        m = re.fullmatch(re.escape(base) + r"(?:-(\d+))?", old_id)
        n = int(m.group(1)) + 1 if m and m.group(1) else 2
        return f"{base}-{n}"

    def check(self, entry, status, method, claim, checked_by, observed, evidence=(), reproduction_steps=(),
              cause=None, input_id=None, workaround=None, project_finding=None):
        """One catalog check: `entry` names the catalog entry, `input_id` the declared input for `lineage`.

        `workaround`, on `reproduced` only, names the edit to a script or the invocation the
        documented procedure did not reach by which alone the clone's outputs were obtained.
        Equal outputs after it are the observation, not the verdict: the check is FAIL, cause
        `declaration` unless the caller gives one (outputs that differ even so keep their
        cause), and the observation names the workaround (D-64).

        `project_finding`, on `reproduced` only, names the PROJECT check that records a fault of
        the documented procedure as a whole (a run command that does not exist, an environment
        variable the README omits). The verdict on that fault stays on PROJECT; this check keeps
        the status its own comparison gives and names the finding in its observation, so one
        project-level fault is not repeated as a FAIL on every subject (Meta-Agent inbox
        2026-10-16). A fault only this subject's step has is a `workaround`."""
        check_id = check_id_for(self.subject_id, entry, input_id)
        if any(c["check_id"] == check_id for c in self.doc["checks"]):
            raise ValueError(f"{check_id} is already in this result; an entry is asked once per subject")
        if workaround:
            if entry != WORKAROUND_ENTRY:
                raise ValueError(f"workaround belongs to {WORKAROUND_ENTRY!r}, the check whose verdict it changes, not {entry!r}")
            observed = f"{observed}; obtained only by a step the documented procedure does not include: {workaround}"
            status = "FAIL"
            cause = cause or "declaration"
        if project_finding:
            if entry != WORKAROUND_ENTRY:
                raise ValueError(f"project_finding belongs to {WORKAROUND_ENTRY!r}, not {entry!r}")
            if not str(project_finding).startswith(f"{PREFIX}-{PROJECT_SUBJECT}-"):
                raise ValueError(f"project_finding names a {PREFIX}-{PROJECT_SUBJECT}- check, not {project_finding!r}")
            observed = (f"{observed}; the documented procedure's project-wide fault is {project_finding}, "
                        "recorded on PROJECT and not repeated here")
        entry = {
            "check_id": check_id,
            "status": status,
            "method": method,
            "description": f"If the analysis is reproducible, {claim}. Checked by {checked_by}. Observed: {observed}",
            "expected": claim,
            "observed": observed,
            "evidence": list(evidence),
            "reproduction_steps": list(reproduction_steps),
        }
        if cause:
            entry["cause"] = cause
        if workaround:
            entry["workaround"] = workaround
        if project_finding:
            entry["project_finding"] = project_finding
        self.doc["checks"].append(entry)
        return entry

    def cite(self, cited=None):
        """The one check of a result written without a rerun (REP-B04, REP-B05): the subject was
        regenerated with the run identity the current result recorded, so that result's finding
        stands. `cited` defaults to the current `audit.yaml`. The check is `cited`, with the cited
        result's status and the cause of its first non-PASS check, an observation that names the
        cited audit id and the identity, and the file `write()` archives the cited result to under
        `evidence`. A changed identity is a ValueError: that subject is rerun and compared, not
        cited."""
        cited = cited if cited is not None else current_result(self.project_root, self.subject_id)
        if not cited:
            raise ValueError(f"{self.subject_id} has no current result to cite")
        old_ident = ((cited.get("subjects") or [{}])[0] or {}).get("run_identity")
        new_ident = self.doc["subjects"][0].get("run_identity")
        if not old_ident or old_ident != new_ident:
            raise ValueError(f"{self.subject_id}: run identity {str(new_ident)[:16]} is not the cited result's "
                             f"{str(old_ident)[:16]}; rerun and compare instead of citing")
        status = cited.get("status", "NOT_RUN")
        cause = None
        if status != "PASS":
            order = {"FAIL": 0, "WARN": 1, "NOT_RUN": 2}
            worst = sorted((c for c in cited.get("checks") or [] if c.get("status") != "PASS"),
                           key=lambda c: order.get(c.get("status"), 3))
            cause = next((c.get("cause") for c in worst if c.get("cause")), None)
            if not cause:
                raise ValueError(f"{cited.get('audit_id')} is {status} and records no cause to carry")
        audit_id = cited.get("audit_id")
        observed = (f"run identity {new_ident} is the one {audit_id} recorded: inputs, outputs, script and "
                    f"sourced code, image record, parameters and seed unchanged; {audit_id} is {status}"
                    + (f", cause {cause}" if cause else "") + "; not rerun and not compared")
        evidence = [str(self._archive_target(cited).relative_to(self.subtree))] if self._archive_target(cited) else []
        return self.check("cited", status, "direct_calculation",
                          claim=f"the subject's run identity is unchanged from {audit_id}, so that result's finding stands",
                          checked_by="repro_result.run_identity() of the current manifest against the run_identity "
                                     f"{audit_id} recorded",
                          observed=observed, evidence=evidence + [audit_id], cause=cause)

    def _archive_target(self, old):
        """Where `write()` moves the current result `old` when this result replaces it, or None."""
        if not old or old.get("audit_id") == self.doc["audit_id"]:
            return None
        sup = self.subject_out / "superseded"
        stem = str(old.get("evaluated_at", "previous"))
        target, k = sup / f"{stem}.yaml", 1
        while target.exists():
            k += 1
            target = sup / f"{stem}-{k}.yaml"
        return target

    def limitation(self, text):
        self.doc["limitations"].append(text)

    def overall(self):
        """The worst check status, with a must-run entry that could not be run making the
        result NOT_RUN however many others passed (`must_run_for`)."""
        checks = self.doc["checks"]
        st = [c["status"] for c in checks]
        if "FAIL" in st:
            return "FAIL"
        if "WARN" in st:
            return "WARN"
        must_run = must_run_for(self.subject_id, checks)
        blocked = any(c["status"] == "NOT_RUN"
                      and entry_of(self.subject_id, c.get("check_id")) in must_run
                      for c in checks)
        if not st or all(s == "NOT_RUN" for s in st) or blocked:
            return "NOT_RUN"
        return "PASS"

    def write(self):
        self.doc["status"] = self.overall()
        self.subject_out.mkdir(parents=True, exist_ok=True)
        out = self.subject_out / "audit.yaml"
        if out.exists():
            target = self._archive_target(yaml.safe_load(out.read_text()) or {})
            if target:
                target.parent.mkdir(exist_ok=True)
                out.rename(target)
        out.write_text(yaml.safe_dump(self.doc, sort_keys=False, allow_unicode=True, width=100))
        return out


def current_result(project_root, subject_id):
    path = results_dir(project_root) / subject_id / "audit.yaml"
    return yaml.safe_load(path.read_text()) if path.exists() else None
