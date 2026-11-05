"""The content identity of an artifact or figure: what an audit result is about.

    python3 tools/subject_identity.py <subject directory> [...]    # one line per subject: <id> <sha256>
    python3 tools/subject_identity.py <project or workspace> --all
    python3 tools/subject_identity.py <subject directory> --components   # <id> <component> <sha256>

The whole-subject identity is the SHA-256 of the subject's `manifest.yaml` with
its volatile fields removed, followed by its `README.md` without its environment
sentence. Volatile: `created_at`, every `modified_at` and `run_at`, and
`generated_by.environment` (host, container path, run time, session); in the
README, the line that repeats the environment (it begins "Run in container" or
"Rendered in container" and names the node). Everything else stays: the output and input checksums, the
script's and sourced files' checksums, the image record, the declared operation,
parameters and seed, the README text. A step that ran again and wrote the same
bytes with the same declarations has the same identity; a declaration fix, a
README edit, a new input or output, or a changed script gives a new one.

That is one hash for a subject the five audits read differently, so any edit to
any part of it staled all five results. The subject is therefore also hashed in
five parts, and a result records only the parts its own audit reads
(audit_contract.md, "Results and staleness"):

    content       what the subject holds and rests on: `inputs`, `output`,
                  `outputs`, `sources`, `sidecars`
    execution     how it was produced: `generated_by`, `software`
    declarations  what it says it is and did: the ids, `artifact_type`, `name`,
                  `status`, `operation` less its reasons, `population`, `filters`,
                  `transforms`, `plot`, `characterization`, and any manifest key
                  this module does not name
    reasons       why it was done that way: `operation.rationale`,
                  `operation.method_status`, `assumptions`, `limitations`,
                  `scientific_question`, `importance`, `manuscript_label`
    narrative     the `README.md`, without its environment sentence
    claims        the claims that concern this subject: every claim in
                  `claims.yaml` whose evidence names it, without the fields no
                  audit reads (`PRESENTATION_FIELDS`)

A manifest key this module does not name falls to `declarations`, which every
audit but the rationale verifier reads, so a key added later is never invisible
to a verifier that should see it.

`claims` is the one component that is not inside the subject's directory. It is
here because the rationale verifier asks whether the claims drawing on a subject
take from it what it was made for, and whether every finding its README states is
declared by a claim. That question is answered against `claims.yaml`, so an edit
there can turn its answer without touching the subject at all, and did: on
2026-09-29 the analysis rewrote three claims to close three rationale findings, the
verifier ran afterwards, and it skipped all three subjects because their own files
had not changed (D-115). Only the claims that concern the subject are hashed, so one
claim's edit does not stale every subject's result.

A claim's `short_name` is left out of that hash, as it is left out of the claim's own
block checksum (`audit_view.claim_block_sha256`): no audit reads it, and storing the
names made results stale that read nothing that had changed. From 0.1.53 to 0.1.62
the hash took each claim whole, and rationale results written then record that form:
57 in the Brudno project's copy in the one-folder-per-agent tree, 43 in Hess and 8 in
Dotti when this was measured. `components(..., legacy=True)` gives that older form,
and `audit_view.py` takes a recorded `claims` hash as current when it equals either
form. A result recorded in the older form therefore stays current until the claims
change, its short names included; its next audit records the current form.

`audit_view.py` shows a result as `STALE` when a component it recorded now
differs, or when the subject's output checksum does. A result that recorded
`identity_sha256` instead (contract 0.1.37 to 0.1.41) is compared whole; one with
neither (before 0.1.37) falls back to the `created_at` rule.
"""
import argparse
import hashlib
import re
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import paths  # noqa: E402

VOLATILE_KEYS = {"created_at", "modified_at", "run_at"}
# The README's environment sentence: the manifest's `generated_by.environment` in prose,
# node name included, so a rerun on another node rewrites it.
ENVIRONMENT_LINE = re.compile(r"^(Run|Rendered) in container ")


def readme_stable(text):
    """The README without its environment sentence, one line per line, no trailing newline."""
    return "\n".join(line for line in text.splitlines() if not ENVIRONMENT_LINE.match(line))


def strip_volatile(doc):
    """The manifest without its volatile fields, at any depth; `generated_by.environment` removed."""
    if isinstance(doc, dict):
        out = {}
        for k, v in doc.items():
            if k in VOLATILE_KEYS:
                continue
            if k == "generated_by" and isinstance(v, dict):
                v = {kk: vv for kk, vv in v.items() if kk != "environment"}
            out[k] = strip_volatile(v)
        return out
    if isinstance(doc, list):
        return [strip_volatile(x) for x in doc]
    return doc


def identity(subject_dir, legacy=False):
    """sha256 hex of the stripped manifest (YAML, keys sorted) and the README text; None without a manifest.
    legacy=True hashes the README whole, as results written under contract 0.1.37 and 0.1.38 did."""
    subject_dir = Path(subject_dir)
    mf = subject_dir / "manifest.yaml"
    if not mf.exists():
        return None
    manifest = yaml.safe_load(mf.read_text()) or {}
    h = hashlib.sha256()
    h.update(yaml.safe_dump(strip_volatile(manifest), sort_keys=True, allow_unicode=True).encode())
    h.update(b"\n--- README.md ---\n")
    readme = subject_dir / "README.md"
    if readme.exists():
        h.update(readme.read_bytes() if legacy else readme_stable(readme.read_text()).encode())
    return h.hexdigest()


COMPONENTS = ("content", "execution", "declarations", "reasons", "narrative", "claims")

# Fields of a claim that no audit reads, so changing one must not make a result stale.
# A short name is what a slide, a chart and a reply call the claim; adding 49 of them
# turned every claim's rationale and statistics columns STALE, which is a round of five
# auditors over work that had not changed (the CAR project's analysis agent, 2026-10-17).
PRESENTATION_FIELDS = ("short_name",)


def audited_claim(claim):
    """The claim without the fields in PRESENTATION_FIELDS."""
    return {k: v for k, v in claim.items() if k not in PRESENTATION_FIELDS}

# Which component each top-level manifest key belongs to. A key named in none of
# these falls to `declarations`.
CONTENT_KEYS = {"inputs", "output", "outputs", "sources", "sidecars"}
EXECUTION_KEYS = {"generated_by", "software"}
REASON_KEYS = {"assumptions", "limitations", "scientific_question", "importance", "manuscript_label"}
# `operation` is split: these subkeys are reasons, the rest are declarations.
OPERATION_REASON_KEYS = {"rationale", "method_status"}


def _hash_mapping(mapping):
    """sha256 hex of a mapping serialised as YAML with keys sorted; {} has a fixed hash."""
    return hashlib.sha256(
        yaml.safe_dump(mapping, sort_keys=True, allow_unicode=True).encode()
    ).hexdigest()


def claims_about(subject_dir, claims_file=None):
    """The claims that concern this subject, by claim_id: those whose `evidence` names it,
    and nothing else (`claims_contract.md`, "What a claim concerns"). A subject mentioned
    only in a claim's prose is not matched, so the identity does not move when a project
    changes how it writes a sentence. `claims_file` defaults to the workspace's
    `claims/claims.yaml`, two levels above the subject directory. Missing file: {}."""
    subject_dir = Path(subject_dir)
    if claims_file is None:
        claims_file = subject_dir.parents[1] / "claims" / "claims.yaml"
    claims_file = Path(claims_file)
    if not claims_file.exists():
        return {}
    try:
        doc = yaml.safe_load(claims_file.read_text()) or {}
    except (OSError, yaml.YAMLError):
        return {}
    sid = subject_id(subject_dir)
    out = {}
    for c in doc.get("claims") or []:
        cid = c.get("claim_id")
        if not cid:
            continue
        if any((e or {}).get("id") == sid for e in c.get("evidence") or []):
            out[cid] = c
    return out


def components(subject_dir, claims_file=None, legacy=False):
    """{component: sha256} for the six parts of a subject; None without a manifest.

    Every component is always hashed, an absent one as the empty mapping, so a key
    that appears later changes the component it belongs to and nothing else.
    legacy=True hashes each claim whole, presentation fields included, as results
    written under contract 0.1.53 to 0.1.62 recorded `claims`; no other component
    differs between the two forms.
    """
    subject_dir = Path(subject_dir)
    mf = subject_dir / "manifest.yaml"
    if not mf.exists():
        return None
    manifest = strip_volatile(yaml.safe_load(mf.read_text()) or {})
    buckets = {c: {} for c in COMPONENTS if c != "narrative"}
    for k, v in manifest.items():
        if k == "operation" and isinstance(v, dict):
            reasons = {kk: vv for kk, vv in v.items() if kk in OPERATION_REASON_KEYS}
            declared = {kk: vv for kk, vv in v.items() if kk not in OPERATION_REASON_KEYS}
            if reasons:
                buckets["reasons"]["operation"] = reasons
            if declared:
                buckets["declarations"]["operation"] = declared
        elif k in CONTENT_KEYS:
            buckets["content"][k] = v
        elif k in EXECUTION_KEYS:
            buckets["execution"][k] = v
        elif k in REASON_KEYS:
            buckets["reasons"][k] = v
        else:
            buckets["declarations"][k] = v
    out = {c: _hash_mapping(b) for c, b in buckets.items()}
    readme = subject_dir / "README.md"
    text = readme_stable(readme.read_text()) if readme.exists() else ""
    out["narrative"] = hashlib.sha256(text.encode()).hexdigest()
    about = claims_about(subject_dir, claims_file)
    if not legacy:
        about = {cid: audited_claim(c) for cid, c in about.items()}
    out["claims"] = _hash_mapping(about)
    return out


def subject_id(subject_dir):
    m = yaml.safe_load((Path(subject_dir) / "manifest.yaml").read_text()) or {}
    return m.get("artifact_id") or m.get("figure_id") or Path(subject_dir).name.split("_")[0]


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("paths", nargs="+", help="subject directories, or one project/workspace with --all")
    ap.add_argument("--all", action="store_true", help="every artifact and figure under the workspace")
    ap.add_argument("--components", action="store_true",
                    help="one line per component: <id> <component> <sha256>")
    a = ap.parse_args()
    dirs = []
    if a.all:
        ws = paths.workspace(a.paths[0])
        for sub in ("artifacts", "figures"):
            dirs += sorted(p.parent for p in (ws / sub).glob("*/manifest.yaml"))
        if not dirs:
            print(f"no artifact or figure manifest under {ws}", file=sys.stderr)
            sys.exit(1)
    else:
        dirs = [Path(p) for p in a.paths]
    rc = 0
    for d in dirs:
        if a.components:
            parts = components(d)
            if parts is None:
                print(f"{d}: no manifest.yaml", file=sys.stderr); rc = 1; continue
            for c in COMPONENTS:
                print(f"{subject_id(d)} {c} {parts[c]}")
            continue
        ident = identity(d)
        if ident is None:
            print(f"{d}: no manifest.yaml", file=sys.stderr); rc = 1; continue
        print(f"{subject_id(d)} {ident}")
    sys.exit(rc)


if __name__ == "__main__":
    main()
