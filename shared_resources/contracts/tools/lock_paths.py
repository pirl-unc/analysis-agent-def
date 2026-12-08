#!/usr/bin/env python3
"""Where a project's pinned tool or image is, from its lock's name and version alone.

A lock names a tool by its `version` and the image by its `name` and `version`
(versioning.md, "Project lock"); it writes no host path, because the store's location
belongs to the machine and moves with it. The location is read, in this order:

1. `AGENT_TOOLS`, which the launcher and the job system set in every container that
   binds the tool store, at the store's host path;
2. the machine's `system/config.yaml`, found by walking up from the project folder,
   whose `root:` holds `system/tools` and `meta/agent_def/shared_resources/images`:
   this is how a run on the host, outside any container, finds them;
3. the entry's own `path`, which a lock written before this rule still carries.

    python3 tools/lock_paths.py <project> tool <name>    # print the version directory
    python3 tools/lock_paths.py <project> image          # print the .sif
"""
import os
import sys
from pathlib import Path

import yaml

IMAGES = "meta/agent_def/shared_resources/images/versions"


def machine_root(project):
    """The work area a project folder sits in, from system/config.yaml above it."""
    for d in [Path(project).resolve(), *Path(project).resolve().parents]:
        config = d / "system" / "config.yaml"
        if config.is_file():
            root = str((yaml.safe_load(config.read_text()) or {}).get("root") or "").rstrip("/")
            return Path(root) if root else d
    return None


def read_lock(project):
    p = Path(project)
    lock = p if p.name == "contract.lock.yaml" else p / "contract.lock.yaml"
    return yaml.safe_load(lock.read_text()) or {}, lock.parent


def tool_dir(project, name, lock=None):
    """The version directory of tool `name` that the project's lock pins."""
    doc, project = (lock, Path(project)) if lock is not None else read_lock(project)
    entry = (doc.get("tools") or {}).get(name)
    if not entry or not entry.get("version"):
        raise KeyError(f"the lock pins no version of {name}")
    store = os.environ.get("AGENT_TOOLS")
    if not store:
        root = machine_root(project)
        store = str(root / "system" / "tools") if root else None
    if store and (Path(store) / name / "versions" / entry["version"]).is_dir():
        return Path(store) / name / "versions" / entry["version"]
    if entry.get("path") and Path(entry["path"]).name == entry["version"]:
        return Path(entry["path"])
    raise FileNotFoundError(f"{name} {entry['version']} is in no tool store this run can see "
                            f"(AGENT_TOOLS {'is ' + store if store else 'is unset'})")


def image_file(project, lock=None):
    """The .sif of the image the project's lock pins."""
    doc, project = (lock, Path(project)) if lock is not None else read_lock(project)
    image = doc.get("image") or {}
    name, version = image.get("name"), image.get("version")
    root = machine_root(project)
    if root and name and version:
        sif = root / IMAGES / version / f"{image.get('file') or name + '.sif'}"
        if sif.is_file():
            return sif
    if image.get("path"):
        return Path(image["path"])
    raise FileNotFoundError(f"image {name} {version} is in no image store this run can see")


if __name__ == "__main__":
    args = sys.argv[1:]
    if len(args) == 3 and args[1] == "tool":
        print(tool_dir(args[0], args[2]))
    elif len(args) == 2 and args[1] == "image":
        print(image_file(args[0]))
    else:
        sys.exit(__doc__)
