#!/usr/bin/env python3
"""Build and write the Scientific Context Review's report in the contract's
`scientific-context-review` schema: `review.yaml`, its prose twin `review.md`,
and the archive of the report it replaces.

A review is not an audit: it carries no status. It relates each stated claim to
the literature (`relation`), says whether the data shown support it or it is
speculation (`support`), gives the reasoning, the alternatives left open, and the
references with their relation to the claim, each pointing at a record under
`evidence/`. It records the figures and the artifacts the stated claims cite, each
with its manifest's output checksum; `consulted()` adds one read beyond those.

Where the review goes comes from the project, through the contract (`locate()`):
`workspace/scientific_context/` in a project with one workspace, and
`science_context/output/` in a project with a folder per agent. A script finds its
project from its own location, never from a mount:

    from review_result import project_root_from, Review
    root = project_root_from(__file__)      # <results>/evidence/x.py
    rv = Review(root)
    rv.assess("C003", relation="extends", support="data_supported",
              statement="The direction agrees with ...; the magnitude is larger than ... reported.",
              alternatives=["Depth-matching removes ..."],
              references=[{"citation": "X et al. 2021, J Immunol", "identifier": "10.4049/...",
                           "relation": "supports", "evidence": "evidence/C003_x2021.md"}])
    rv.summary("...")
    rv.write()

`write()` archives the current `review.yaml` under `superseded/<reviewed_at>.yaml`
when its `review_id` differs (an earlier review), and replaces it when the id is
the same (an interim state of this review). The id is `SCR-<date>`, with a run
suffix when a review of the same day predates the session start that
`lib/SESSION` records (written by tools/install_lib.py).
"""

import datetime as dt
import functools
import hashlib
import importlib.util
import os
import re
import sys
from pathlib import Path

import yaml

SUBTREE = "scientific_context"   # the fallback results folder, under workspace/
AGENT = "review"                 # this reviewer's name in the contract's paths.for_agent
# The contract the project pins, bound at /contract; SCR_CONTRACT_DIR replaces it (tests, host reruns).
CONTRACT_DIR = Path(os.environ.get("SCR_CONTRACT_DIR", "/contract"))
EVALUATOR = "scientific-context-review"
RELATIONS = ("consistent", "extends", "inconsistent", "novel", "unclear")
SUPPORT = ("data_supported", "speculative")
REF_RELATIONS = ("supports", "contradicts", "background")


def locate(project_root, contract_dir=None):
    """{project, results, workspace, shape, ...}: where this reviewer reads and writes, as
    absolute paths. `results` is the folder the review goes to; `workspace` holds the
    claims, figures, artifacts and docs.

    Contract 0.1.61 and later answer through `tools/paths.py`, with the one call
    `paths.for_agent(project, "review")`. An older contract (0.1.55 to 0.1.59) has no
    such tool and keeps one workspace/, with this review in workspace/scientific_context/:
    that layout is the fallback. When the resolver is there but its answer cannot be
    read, this raises RuntimeError rather than fall back, because the fallback would
    name a folder the project does not keep.
    """
    return dict(_locate(str(Path(project_root).resolve()), str(contract_dir or CONTRACT_DIR)))


@functools.lru_cache(maxsize=None)
def _locate(project, contract_dir):
    resolver = Path(contract_dir) / "tools" / "paths.py"
    if not resolver.exists():
        ws = Path(project) / "workspace"
        return {"project": project, "results": str(ws / SUBTREE), "review": str(ws / SUBTREE),
                "shape": "single-workspace", "workspace": str(ws)}
    try:
        spec = importlib.util.spec_from_file_location(f"_contract_paths_{abs(hash(str(resolver)))}", resolver)
        module = importlib.util.module_from_spec(spec)
        sys.path.insert(0, str(resolver.parent))
        try:
            spec.loader.exec_module(module)
        finally:
            sys.path.remove(str(resolver.parent))
        where = dict(module.for_agent(project, AGENT))
        # Contract 0.1.61 and later give Path objects, earlier ones strings; both are read as strings.
        where = {k: os.fspath(v) if isinstance(v, os.PathLike) else v for k, v in where.items()}
        for key in ("results", "workspace"):
            if not isinstance(where.get(key), str) or not os.path.isabs(where[key]):
                raise ValueError(f"`{key}` is {where.get(key)!r}, not an absolute path")
    except Exception as e:
        raise RuntimeError(f"{resolver}: paths.for_agent({project!r}, {AGENT!r}) gave no readable answer "
                           f"({type(e).__name__}: {e}); not falling back to workspace/{SUBTREE}") from e
    where.setdefault("project", project)
    return where


def results_dir(project_root):
    """The folder this review is written to."""
    return Path(locate(project_root)["results"])


def workspace_dir(project_root):
    """The folder holding claims/, figures/, artifacts/ and docs/."""
    return Path(locate(project_root)["workspace"])


def project_relative(project_root, path):
    """`path` as the review records it: relative to the project root."""
    return os.path.relpath(path, locate(project_root)["project"])


def project_root_from(script_path, fallback=None):
    """The project root for a script under the results folder (evidence/).

    The root is the directory holding `contract.lock.yaml`. That file is bound into the
    container on its own, so the bind goes stale when the host rewrites it and the file
    then appears absent; `fallback` names the root to use in that case, and the script
    must lie under it.
    """
    p = Path(script_path).resolve()
    for parent in p.parents:
        if (parent / "contract.lock.yaml").exists():
            return parent
    if fallback is not None:
        root = Path(fallback).resolve()
        if root in p.parents:
            return root
        raise FileNotFoundError(f"{p} is not under the fallback root {root}")
    raise FileNotFoundError(f"no contract.lock.yaml above {p}")


def lib_dir_from(project_root):
    return results_dir(project_root) / "lib"


def sha256_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def claims_path(project_root):
    return workspace_dir(project_root) / "claims" / "claims.yaml"


def load_claims(project_root):
    """{claim_id: claim} for every claim in claims.yaml, whatever its status."""
    doc = yaml.safe_load(claims_path(project_root).read_text()) or {}
    return {c["claim_id"]: c for c in doc.get("claims") or []}


def subject_dir_for(project_root, subject_id):
    """The artifact or figure directory whose name starts with `<ID>_`."""
    ws = workspace_dir(project_root)
    hits = [d for sub in ("artifacts", "figures") for d in (ws / sub).glob(f"{subject_id}_*") if d.is_dir()]
    if len(hits) != 1:
        raise FileNotFoundError(f"{len(hits)} directories named {subject_id}_* under {ws}/artifacts and figures")
    return hits[0]


def output_sha256(manifest):
    """The output checksum a manifest gives: an artifact's `output`, a figure's first `outputs`."""
    out = manifest.get("output")
    if not isinstance(out, dict):
        out = (manifest.get("outputs") or [{}])[0] or {}
    sha = out.get("sha256")
    return str(sha) if sha else None


def subject_record(project_root, subject_id):
    """{id, path, sha256} for one figure or artifact, as consulted.

    `sha256` is left out when the directory, its manifest or its output checksum is
    missing: the schema types it as a string, so a null would make the report invalid.
    """
    try:
        d = subject_dir_for(project_root, subject_id)
    except FileNotFoundError:
        where = "figures" if subject_id.startswith("F") else "artifacts"
        return {"id": subject_id, "path": f"{project_relative(project_root, workspace_dir(project_root))}/{where}/{subject_id}_*"}
    rec = {"id": subject_id, "path": project_relative(project_root, d)}
    manifest = d / "manifest.yaml"
    m = (yaml.safe_load(manifest.read_text()) or {}) if manifest.exists() else {}
    sha = output_sha256(m)
    if sha:
        rec["sha256"] = sha
    return rec


def subject_records(project_root, claims, prefix):
    """[{id, path, sha256}] for every subject whose id starts with `prefix` ("F" figures,
    "A" artifacts) that a stated claim cites, in the order first cited."""
    out, seen = [], set()
    for c in claims.values():
        if c.get("status", "stated") != "stated":
            continue
        for e in c.get("evidence") or []:
            sid = e.get("id", "")
            if sid.startswith(prefix) and sid not in seen:
                seen.add(sid)
                out.append(subject_record(project_root, sid))
    return out


def figure_records(project_root, claims):
    return subject_records(project_root, claims, "F")


def artifact_records(project_root, claims):
    """The artifacts the stated claims cite, with each manifest's output checksum (contract 0.1.43)."""
    return subject_records(project_root, claims, "A")


def repeated_paragraphs(text):
    """Paragraphs (blank-line separated) that occur more than once in `text`."""
    seen, dup = set(), []
    for p in (x.strip() for x in re.split(r"\n\s*\n", text or "")):
        if p and p in seen and p not in dup:
            dup.append(p)
        seen.add(p)
    return dup


def skills_commit():
    """HEAD of the skills checkout bound at /skills, read from its .git files; '' when absent."""
    git = Path("/skills/.git")
    try:
        head = (git / "HEAD").read_text().strip()
        if head.startswith("ref: "):
            ref = git / head[5:]
            if ref.exists():
                return ref.read_text().strip()
            packed = git / "packed-refs"
            for line in packed.read_text().splitlines() if packed.exists() else []:
                if line.endswith(" " + head[5:]):
                    return line.split()[0]
            return ""
        return head
    except OSError:
        return ""


def current_review(project_root):
    path = results_dir(project_root) / "review.yaml"
    return yaml.safe_load(path.read_text()) if path.exists() else None


def claims_changed(project_root):
    """True when claims.yaml differs from the file the current review recorded, or none exists."""
    old = current_review(project_root)
    if not old:
        return True
    return (old.get("claims_file") or {}).get("sha256") != sha256_of(claims_path(project_root))


def read_lock(project_root):
    """The project's lock. Raises RuntimeError naming the bind when it cannot be read.

    `contract.lock.yaml` is bound into the container as a single file, so a rewrite of
    it on the host leaves the bind stale (OSError 116) for the rest of the session: the
    file can be read at session start and not later. The caller then passes the contract
    identity to `Review(..., contract=...)` from what it read earlier.
    """
    path = Path(project_root) / "contract.lock.yaml"
    try:
        return yaml.safe_load(path.read_text())
    except OSError as e:
        raise RuntimeError(
            f"{path} cannot be read ({e.strerror or e}); a single-file bind goes stale when the "
            "host file is rewritten. Pass Review(..., contract={'version': ..., 'commit': ...}) "
            "with the identity read earlier in the session, and say so in the report."
        ) from e


def contract_block(lock=None, contract=None):
    """The contract a review records: the release this session has bound.

    No lock pins a contract: every project reads the newest release, so the version and
    commit come from the release bound at `/contract`, which is the contract this review
    interpreted. A lock that does name one, as a copy made for an adversarial run can, is
    the fallback. A contract the caller names outright is recorded as given and does not
    come through here.
    """
    folder = Path(contract) if contract else CONTRACT_DIR
    read = lambda name: (folder / name).read_text().strip() if (folder / name).exists() else ""
    version, commit = read("VERSION"), read("RELEASE_COMMIT")
    named = (lock or {}).get("contract") or {}
    version = version or str(named.get("version") or "")
    commit = commit or str(named.get("commit") or "")
    if version and not version.startswith("v"):
        version = f"v{version}"
    return {"version": version, "commit": commit}


class Review:
    def __init__(self, project_root, evaluator_name=EVALUATOR, contract=None):
        self.project_root = Path(project_root)
        self.out_dir = results_dir(self.project_root)
        if contract is None:
            lock = read_lock(self.project_root)
        else:
            missing = [k for k in ("version", "commit") if not contract.get(k)]
            if missing:
                raise ValueError(f"an overriding contract needs {missing}")
            lock = {"contract": dict(contract)}
        version_file = lib_dir_from(self.project_root) / "VERSION"
        commit = version_file.read_text().split()[0] if version_file.exists() else "unknown"
        self.claims = load_claims(self.project_root)
        self.doc = {
            "review_id": self._review_id(),
            "reviewed_at": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S+0000"),
            "evaluator": {"name": evaluator_name, "commit": commit, "skills_commit": skills_commit()},
            "contract": dict(contract) if contract else contract_block(lock),
            "claims_file": {"path": project_relative(self.project_root, claims_path(self.project_root)), "sha256": sha256_of(claims_path(self.project_root))},
            "artifacts": artifact_records(self.project_root, self.claims),
            "figures": figure_records(self.project_root, self.claims),
            "assessments": [],
            "summary": "",
            "limitations": [],
        }

    def _review_id(self):
        base = f"SCR-{dt.datetime.now(dt.timezone.utc):%Y%m%d}"
        old = current_review(self.project_root)
        old_id = str((old or {}).get("review_id", ""))
        if not old or not old_id.startswith(base):
            return base
        session = lib_dir_from(self.project_root) / "SESSION"
        if session.exists() and str(old.get("reviewed_at", "")) >= session.read_text().split()[0]:
            return old_id  # an interim state of this session's review
        if not session.exists() and (old.get("claims_file") or {}).get("sha256") == sha256_of(claims_path(self.project_root)):
            return old_id
        m = re.fullmatch(re.escape(base) + r"(?:-(\d+))?", old_id)
        n = int(m.group(1)) + 1 if m and m.group(1) else 2
        return f"{base}-{n}"

    def assess(self, claim_id, relation, support, statement, alternatives=(), references=()):
        if claim_id not in self.claims:
            raise KeyError(f"{claim_id} is not in claims.yaml")
        status = self.claims[claim_id].get("status", "stated")
        if status != "stated":
            raise ValueError(f"{claim_id} is {status}; a withdrawn or superseded claim is not assessed")
        dup = repeated_paragraphs(statement)
        if dup:
            raise ValueError(f"{claim_id}: the statement repeats a paragraph ({len(dup)}), "
                             f"first {dup[0][:80]!r}; a carried-forward statement was appended twice")
        if relation not in RELATIONS:
            raise ValueError(f"relation must be one of {RELATIONS}, not {relation!r}")
        if support not in SUPPORT:
            raise ValueError(f"support must be one of {SUPPORT}, not {support!r}")
        for r in references:
            if r.get("relation") not in REF_RELATIONS or not r.get("citation"):
                raise ValueError(f"a reference needs a citation and a relation in {REF_RELATIONS}: {r}")
        entry = {
            "claim_id": claim_id,
            "claim": str(self.claims[claim_id].get("statement", "")).strip(),
            "relation": relation,
            "support": support,
            "statement": statement,
            "alternatives": list(alternatives),
            "references": [dict(r) for r in references],
        }
        self.doc["assessments"] = [a for a in self.doc["assessments"] if a["claim_id"] != claim_id] + [entry]
        return entry

    def consulted(self, subject_id):
        """Record a figure or artifact read beyond those the claims cite, such as a figure's
        source artifact; a subject already recorded is left as it is."""
        key = "figures" if subject_id.startswith("F") else "artifacts"
        if all(r["id"] != subject_id for r in self.doc[key]):
            self.doc[key].append(subject_record(self.project_root, subject_id))

    def summary(self, text):
        self.doc["summary"] = text

    def limitation(self, text):
        self.doc["limitations"].append(text)

    def unassessed(self):
        """Stated claims the review has not assessed yet."""
        done = {a["claim_id"] for a in self.doc["assessments"]}
        return [cid for cid, c in self.claims.items() if c.get("status", "stated") == "stated" and cid not in done]

    def write(self):
        if not self.doc["assessments"]:
            raise ValueError("a review with no assessment is not written")
        self.out_dir.mkdir(parents=True, exist_ok=True)
        (self.out_dir / "evidence").mkdir(exist_ok=True)
        out = self.out_dir / "review.yaml"
        if out.exists():
            old = yaml.safe_load(out.read_text()) or {}
            if old.get("review_id") != self.doc["review_id"]:
                sup = self.out_dir / "superseded"
                sup.mkdir(exist_ok=True)
                stem = str(old.get("reviewed_at", "previous"))
                target, k = sup / f"{stem}.yaml", 1
                while target.exists():
                    k += 1
                    target = sup / f"{stem}-{k}.yaml"
                out.rename(target)
                md = self.out_dir / "review.md"
                if md.exists():
                    md.rename(sup / f"{stem}{'' if k == 1 else '-' + str(k)}.md")
        out.write_text(yaml.safe_dump(self.doc, sort_keys=False, allow_unicode=True, width=100))
        (self.out_dir / "review.md").write_text(render_markdown(self.doc))
        return out


def render_markdown(doc):
    """The report as prose for the reader, from the same document."""
    lines = [f"# Scientific Context Review {doc['review_id']}", "",
             f"Reviewed {doc['reviewed_at']}; contract {doc['contract']['version']}; "
             f"claims file `{doc['claims_file']['path']}` at {doc['claims_file']['sha256'][:12]}.", "",
             "## Summary", "", doc.get("summary", "").strip(), ""]
    counts = {}
    for a in doc["assessments"]:
        counts[a["relation"]] = counts.get(a["relation"], 0) + 1
    lines += ["| Claim | Relation to prior work | Support |", "|---|---|---|"]
    for a in sorted(doc["assessments"], key=lambda a: a["claim_id"]):
        lines.append(f"| {a['claim_id']} | {a['relation']} | {a['support']} |")
    lines += ["", "Relations: " + ", ".join(f"{k} {v}" for k, v in sorted(counts.items())) + ".", ""]
    for a in sorted(doc["assessments"], key=lambda a: a["claim_id"]):
        quote = [f"> {x}".rstrip() for x in a["claim"].splitlines()] or [">"]
        lines += [f"## {a['claim_id']}: {a['relation']}, {a['support']}", ""] + quote + ["", a["statement"].strip(), ""]
        if a.get("alternatives"):
            lines += ["Alternatives left open:", ""] + [f"- {x}" for x in a["alternatives"]] + [""]
        if a.get("references"):
            lines += ["References:", ""]
            for r in a["references"]:
                ident = f" ({r['identifier']})" if r.get("identifier") else ""
                ev = f"; `{r['evidence']}`" if r.get("evidence") else ""
                lines.append(f"- {r['relation']}: {r['citation']}{ident}{ev}")
            lines.append("")
    if doc.get("limitations"):
        lines += ["## Limitations", ""] + [f"- {x}" for x in doc["limitations"]] + [""]
    return "\n".join(lines)
