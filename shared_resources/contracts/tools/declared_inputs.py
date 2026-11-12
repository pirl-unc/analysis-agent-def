#!/usr/bin/env python3
"""Every artifact's and figure's declared inputs, checked against the contract.

Two rules of `artifact_contract.md`, "A declared input must resolve" and "A declared
input that is a kept download carries that download's origin record":

- a relative path, read from the manifest's own directory as inputs are always
  declared, must resolve;
- an input that resolves outside the workspace holds, in or above its directory, a
  record of where it came from (`BUILD.yaml`, `provenance.yaml`, or a `README.md`
  naming the source, the date and the command that would fetch it again), or is listed,
  at the checksum its manifest declares, in the reading workspace's `sources.yaml`,
  which is the second accepted form for another project's read-only output and for a
  delivery that arrived rather than being fetched.

Both are checked only where the location is visible. A session that does not bind a
reference store reports its inputs as not visible, which is not a defect of the
manifest: a narrower bind must not invent a finding (D-125).

An upstream artifact's own `manifest.yaml` is an admissible input and needs no origin
record: it lives in the workspace.
"""

from pathlib import Path

import yaml

ORIGIN_RECORDS = ("BUILD.yaml", "provenance.yaml", "README.md")
SOURCES_FILE = "sources.yaml"


def sources(workspace):
    """`sources.yaml`'s entries as {resolved file path: sha256}, or {} when it has none.

    The second accepted form of attribution: another project's read-only output and a
    delivery that arrived rather than being fetched cannot carry a record beside them,
    because no session can write into a store it does not own and nothing would fetch an
    email again. A location's entry names where it came from and lists every file
    declared from it by checksum (`artifact_contract.md`; approved by the user,
    2026-10-16, D-239).
    """
    path = Path(workspace) / SOURCES_FILE
    try:
        doc = yaml.safe_load(path.read_text()) or {}
    except (OSError, yaml.YAMLError):
        return {}
    listed = {}
    for entry in doc.get("sources") or []:
        if not isinstance(entry, dict):
            continue
        location = str(entry.get("location") or "")
        for f in entry.get("files") or []:
            if not isinstance(f, dict):
                continue
            raw, digest = str(f.get("path") or ""), str(f.get("sha256") or "")
            if not raw or not digest:
                continue
            # A relative location is the workspace's own name for the place, which is how
            # a project is required to reach one (a host path moves and is refused), so it
            # is resolved against the workspace. Resolving it against the process working
            # directory made every attributed input read as unattributed unless the
            # validator happened to be run from the workspace, while the other side of the
            # comparison resolves against the workspace it is given (the Hess analysis
            # agent, 2026-10-21). An absolute location is unchanged: pathlib takes the
            # absolute part.
            here = Path(raw) if raw.startswith("/") else Path(workspace) / location / raw
            listed[str(here.resolve())] = digest
    return listed


def manifests(workspace):
    """Every artifact and figure manifest under a workspace, in a stable order."""
    ws = Path(workspace)
    found = []
    for sub in ("artifacts", "figures"):
        found += sorted((ws / sub).glob("*/manifest.yaml"))
    return found


def declared(manifest_path):
    """The `inputs` entries of one manifest, each a dict, or [] when it has none."""
    try:
        doc = yaml.safe_load(Path(manifest_path).read_text()) or {}
    except (OSError, yaml.YAMLError):
        return []
    inputs = doc.get("inputs")
    if not isinstance(inputs, list):
        return []
    return [i for i in inputs if isinstance(i, dict)]


def origin_record(path):
    """The origin record in or above `path`, or None. The search stops at the
    filesystem root; a record anywhere above the file counts, because a reference store
    records a build once for the directory it wrote."""
    here = Path(path)
    if here.is_file():
        here = here.parent
    for directory in [here, *here.parents]:
        for name in ORIGIN_RECORDS:
            if (directory / name).is_file():
                return directory / name
    return None


def resolved_input(manifest, raw):
    """Where a declared input's path points: absolute as given, relative from the
    manifest's own directory, with symlinks followed (a project reaches its source data
    through the workspace's `data` link)."""
    base = Path(manifest).parent
    return (Path(raw) if raw.startswith("/") else (base / raw)).resolve()


def problems(workspace):
    """One message per declared input the contract refuses: a path inside the workspace
    that resolves to nothing, and a path outside it, visible here, with no origin record.
    A location this session does not bind is not a problem; `notes()` lists those, so a
    narrower bind cannot invent a finding (D-125)."""
    ws = Path(workspace).resolve()
    listed = sources(ws)
    out = []
    for manifest in manifests(ws):
        subject = manifest.parent.name
        for entry in declared(manifest):
            raw = str(entry.get("path") or "")
            if not raw:
                out.append(f"{subject}: a declared input has no path")
                continue
            resolved = resolved_input(manifest, raw)
            inside = is_inside(resolved, ws)
            if inside and not resolved.exists():
                out.append(f"{subject}: declared input {raw} resolves to nothing inside "
                           f"the workspace ({resolved})")
            elif not inside and resolved.exists() and origin_record(resolved) is None:
                recorded = listed.get(str(resolved))
                declared_digest = str(entry.get("sha256") or "")
                if recorded is None:
                    out.append(f"{subject}: declared input {raw} resolves outside the "
                               f"workspace ({resolved}) with no origin record in or "
                               f"above its directory and no entry in "
                               f"{SOURCES_FILE}")
                elif recorded != declared_digest:
                    out.append(f"{subject}: declared input {raw} is listed in "
                               f"{SOURCES_FILE} at {recorded[:12]}, and its manifest "
                               f"declares {declared_digest[:12] or 'no checksum'}")
    return out


def notes(workspace):
    """One message per declared input whose location this session cannot see."""
    ws = Path(workspace).resolve()
    out = []
    for manifest in manifests(ws):
        subject = manifest.parent.name
        for entry in declared(manifest):
            raw = str(entry.get("path") or "")
            if not raw:
                continue
            resolved = resolved_input(manifest, raw)
            if not is_inside(resolved, ws) and not resolved.exists():
                out.append(f"{subject}: declared input {raw} is not visible in this "
                           f"session ({resolved}); not checked")
    return out


def is_inside(path, workspace):
    """Whether `path` is the workspace or under it."""
    try:
        Path(path).relative_to(Path(workspace))
        return True
    except ValueError:
        return False
