#!/usr/bin/env python3
"""The record checks of one artifact or figure: its code, its image, its declared inputs and
the prose its rerun rewrites (audit_contract.md, "Catalogs", Reproducibility: `script`,
`clone-script`, `image`, `lineage-<input>`, `prose`).

    from lineage import code_record, image_record, input_lineage, readme_difference, manifest_difference
    code_record(manifest, scripts_dir)          # [{file, recorded, actual}], one per script and sourced file
    image_record(manifest, lock)                # (outcome, detail)
    input_lineage(manifest, subject_dir, workspace)   # {input id: [one dict per declared file]}
    readme_difference(prod_text, clone_text)    # [(line no., production line, clone line)], normalised
    manifest_difference(prod, clone)            # [(key path, production value, clone value)], normalised
    strip_pdf_stamps(pdf_bytes)                 # the bytes with /CreationDate and /ModDate emptied
    declared_outputs(manifest)                  # output, outputs and additional_outputs

Each returns what it found and decides nothing: the verdict is the caller's, by its rules.

`code_record`: the manifest's `generated_by.code` records `script_sha256` and each
`sourced` file's `sha256`, sourced paths relative to the scripts directory; `actual` is
the file's checksum under `scripts_dir`, None where the file is absent. Run it on
production's scripts for `script` and on the clone's for `clone-script`.

`image_record` outcomes, as reproducibility.md "Image and software record" names them:
`same_software`, `different_software`, `no_software_record` (an image named without a
software checksum), `no_image_record` (no `generated_by.image` at all).

`input_lineage` reads `inputs` (an artifact) or `sources` (a figure). The id of an input
is its `artifact_id`, else `data` for a file under the workspace's `data/` (the source),
else `other`. For each file: whether it resolves, its recorded and actual checksum, and,
for an artifact id, whether that artifact's manifest lists a file at that checksum as an
output (`listed_output`), as an input (`listed_input`), or is the manifest itself
(`is_manifest`). For a `data` file, `listed_output` is whether `sources.yaml` lists the
checksum.

`readme_difference` and `manifest_difference` compare what the texts say was done. Before
comparing, ISO times, absolute paths, SHA-256 digests and cluster host names are replaced
by placeholders, because the contract does not compare them. The manifest keys a rerun
rewrites by nature (`created_at`, `inputs`, `sources`, `output`, `outputs`,
`additional_outputs`, `generated_by`) are left out; the checksums there are `reproduced`'s and `lineage`'s.
"""
import hashlib
import re
from pathlib import Path

import yaml

RUN_KEYS = {"created_at", "inputs", "sources", "output", "outputs", "additional_outputs", "generated_by"}
_NORMALISE = [
    (re.compile(r"\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}(:\d{2}(\.\d+)?)?(Z|[+-]\d{2}:?\d{2})?"), "<time>"),
    (re.compile(r"\b[0-9a-f]{64}\b"), "<sha256>"),
    (re.compile(r"(?<![\w.])/(?:[\w.+-]+/)*[\w.+-]+"), "<path>"),
    (re.compile(r"\b[a-z]{1,3}\d{3,5}(\.[\w.-]+)?\b"), "<host>"),
]


def sha256_file(path, _cache={}):
    p = Path(path).resolve()
    st = p.stat()
    key = (str(p), st.st_size, st.st_mtime_ns)
    if key not in _cache:
        h = hashlib.sha256()
        with open(p, "rb") as f:
            for block in iter(lambda: f.read(1 << 22), b""):
                h.update(block)
        _cache[key] = h.hexdigest()
    return _cache[key]


def _generated_by(manifest):
    return (manifest or {}).get("generated_by") or {}


def code_record(manifest, scripts_dir):
    gb = _generated_by(manifest)
    code = gb.get("code") or {}
    scripts_dir = Path(scripts_dir)
    rows = []
    script = Path(str(gb.get("script", ""))).name
    if script:
        rows.append((script, code.get("script_sha256")))
    rows += [(s.get("path"), s.get("sha256")) for s in code.get("sourced") or []]
    out = []
    for rel, recorded in rows:
        f = scripts_dir / rel
        out.append({"file": rel, "recorded": recorded, "actual": sha256_file(f) if f.is_file() else None})
    return out


def image_record(manifest, lock):
    img = _generated_by(manifest).get("image")
    want = (lock or {}).get("image") or {}
    if not img:
        return "no_image_record", (f"the manifest names no generated_by.image; the lock pins "
                                   f"{want.get('name')} {want.get('version')}")
    name = f"{img.get('name')} {img.get('version')}"
    if not img.get("software_sha256"):
        return "no_software_record", f"{name} without software_sha256; the lock pins {want.get('version')}"
    if img.get("software_sha256") == want.get("software_sha256"):
        return "same_software", (f"{name}, software_sha256 {img['software_sha256'][:12]}... equal to the "
                                 f"lock's ({want.get('name')} {want.get('version')})")
    return "different_software", (f"{name}, software_sha256 {img['software_sha256'][:12]}... against the "
                                  f"lock's {str(want.get('software_sha256'))[:12]}...")


def _artifact_dir(workspace, artifact_id):
    hits = sorted(Path(workspace, "artifacts").glob(f"{artifact_id}_*"))
    return hits[0] if hits else None


def _declared(manifest):
    return (manifest or {}).get("inputs") or (manifest or {}).get("sources") or []


def declared_outputs(m):
    """Every output a manifest declares: `output`, `outputs` and `additional_outputs`. The schema
    requires only `output`; a project that names its further outputs another way still declares
    them, and a check that read only `outputs` would pass over them unseen."""
    outs = [m["output"]] if isinstance(m.get("output"), dict) else []
    outs += list(m.get("outputs") or []) + list(m.get("additional_outputs") or [])
    return [o for o in outs if isinstance(o, dict) and o.get("path")]


def _out_shas(m):
    return {o.get("sha256") for o in declared_outputs(m)}


def _sources_shas(workspace):
    f = Path(workspace) / "sources.yaml"
    if not f.exists():
        return set()
    return set(re.findall(r"\b[0-9a-f]{64}\b", f.read_text()))


def input_lineage(manifest, subject_dir, workspace):
    subject_dir, workspace = Path(subject_dir), Path(workspace)
    data_root = (workspace / "data").resolve()
    sources = None
    groups = {}
    for i in _declared(manifest):
        path = subject_dir / str(i.get("path", ""))
        exists = path.exists()
        resolved = path.resolve() if exists else None
        aid = i.get("artifact_id")
        rec = {"path": i.get("path"), "exists": exists, "recorded": i.get("sha256"),
               "actual": sha256_file(path) if exists and path.is_file() else None,
               "listed_output": None, "listed_input": None, "is_manifest": False}
        if aid:
            up = _artifact_dir(workspace, aid)
            if up is not None and (up / "manifest.yaml").exists():
                um = yaml.safe_load((up / "manifest.yaml").read_text()) or {}
                rec["is_manifest"] = exists and resolved == (up / "manifest.yaml").resolve()
                rec["listed_output"] = i.get("sha256") in _out_shas(um)
                rec["listed_input"] = i.get("sha256") in {u.get("sha256") for u in _declared(um)}
            key = aid
        elif resolved is not None and (resolved == data_root or data_root in resolved.parents) \
                or str(i.get("path", "")).startswith("../../data/"):
            if sources is None:
                sources = _sources_shas(workspace)
            rec["listed_output"] = i.get("sha256") in sources
            key = "data"
        else:
            key = "other"
        groups.setdefault(key, []).append(rec)
    return groups


_PDF_STAMP = re.compile(rb"/(CreationDate|ModDate)\s*\((?:[^()\\]|\\.)*\)")


def strip_pdf_stamps(data):
    """A PDF's bytes with its /CreationDate and /ModDate values emptied, the times a renderer
    stamps (reproducibility.md, "Comparison"). Each value is replaced by `()`, so the comparison
    of the rest is not shifted by a time of another length; the xref offsets that follow then
    move together in both copies."""
    return _PDF_STAMP.sub(lambda m: b"/" + m.group(1) + b" ()", data)


def normalise(text):
    for pattern, placeholder in _NORMALISE:
        text = pattern.sub(placeholder, text)
    return text


def readme_difference(prod_text, clone_text):
    a = [normalise(x) for x in prod_text.splitlines()]
    b = [normalise(x) for x in clone_text.splitlines()]
    out = [(n + 1, x, y) for n, (x, y) in enumerate(zip(a, b)) if x != y]
    for n in range(min(len(a), len(b)), max(len(a), len(b))):
        out.append((n + 1, a[n] if n < len(a) else None, b[n] if n < len(b) else None))
    return out


def _walk(a, b, key, out):
    if isinstance(a, dict) and isinstance(b, dict):
        for k in list(a) + [k for k in b if k not in a]:
            _walk(a.get(k), b.get(k), f"{key}.{k}" if key else str(k), out)
    elif isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        for n, (x, y) in enumerate(zip(a, b)):
            _walk(x, y, f"{key}[{n}]", out)
    else:
        na = normalise(a) if isinstance(a, str) else a
        nb = normalise(b) if isinstance(b, str) else b
        if na != nb:
            out.append((key, a, b))


def manifest_difference(prod, clone):
    out = []
    _walk({k: v for k, v in (prod or {}).items() if k not in RUN_KEYS},
          {k: v for k, v in (clone or {}).items() if k not in RUN_KEYS}, "", out)
    return out
