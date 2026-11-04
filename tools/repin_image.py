#!/usr/bin/env python3
"""Move the agents and projects that run one image to one version of it.

An image version is named in more places than a project's lock, and a release
that reaches only some of them leaves agents split across two images:

  * each mounted project's contract.lock.yaml (`image:`), which is also what the
    auditors, Loki, the review and the presenter read to choose their image;
  * the run command of each agent that reads no lock, and of each project's own
    setup: IMAGE_VERSION in a DSB_README.md or in a run script beside it, or the
    version written into the path of the .sif it runs (image_names.py finds every
    mention, in either form);
  * the registry entry of each agent of the tree that reads no project lock,
    `image_version` in meta/agent_registry.yaml: its folder holds no run command at
    all, so a move that read only the files above left this agent and the Resource
    Audit on the old image while every project moved (2026-10-31);
  * the job system's mirror.yaml, which runs Git inside an image it names;
  * the job system's site.yaml, image_version of each agent with no project lock.
    Both are written in jobs/proposed/, the only part of the job system this agent
    writes, and reach the host at the job system's next release, which is the
    user's (D-103, D-105); until then the mirror and those agents' batch sessions
    keep the old image.

The same places pins.py counts, so what this writes is what that reports.

Which of them move together is the user's decision of D-144: `agent_base` is a
harness and decides no result, so it moves everywhere at once (`--image
agent_base`); `agent_r` is the software layer a result rests on, so a project
moves to a new one deliberately, by itself (`--image agent_r --only <project>`).
With neither flag everything moves, which is right only when that is what the
user asked for.

Dry run by default: it prints what it would change and changes nothing. --apply
writes, and refuses while any session is live, because an agent that is running
has the old image bound and a lock edited underneath it is a lock it never
reads (D-12). Loki's copies of a project are left alone: a copy's lock records
what an adversarial run used and is not an agent to move.

Usage: repin_image.py vX.Y.Z [--image agent_base|agent_r] [--only NAME] [--apply]
Exit status 1 when something blocks the move, 2 on a bad version.
"""
import argparse
import re
import subprocess
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import image_names  # noqa: E402
from project_files import project_file  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
VERSION_RE = re.compile(r"^v[0-9]+(\.[0-9]+)*$")


def setups_naming_a_version(meta_root, components, managed_root):
    """{setup path: agent name} for every setup whose run command may name one."""
    found = {meta_root: "Meta-Agent"}
    if components.exists():
        for c in (yaml.safe_load(components.read_text()) or {}).get("components", []):
            setup = c.get("setup")
            if setup and setup != "projects":
                found.setdefault((managed_root / setup).resolve(), c.get("name", setup))
    return found


def replace_version(text, version):
    """The same text with any images/versions/<v>/ segment moved to `version`."""
    return re.sub(r"(images/versions/)v[0-9][0-9.]*(/)", rf"\1{version}\2", text)


def plan(version, projects_yaml, resources, components, meta_root=ROOT,
         managed_root=Path("/managed")):
    """[(kind, name, path, current version, image file, change function)] and the skipped."""
    changes, skipped = [], []

    for project in yaml.safe_load(projects_yaml.read_text())["projects"]:
        lock_path = project_file(project["mount"], "contract.lock.yaml")
        try:
            lock = yaml.safe_load(lock_path.read_text()) or {}
        except OSError:
            skipped.append((project["name"], "not mounted here; repin it where it is"))
            continue
        image = lock.get("image") or {}
        if not image.get("path"):
            skipped.append((project["name"], "its lock pins no image path"))
            continue
        changes.append(("project", project["name"], lock_path, image.get("version"),
                        image.get("file", "agent_r.sif"),
                        _lock_writer(lock_path, image, version, resources)))

    setups = setups_naming_a_version(meta_root, components, managed_root)
    for project in yaml.safe_load(projects_yaml.read_text())["projects"]:
        setups.setdefault(Path(project["mount"]), project["name"])
    for setup, name in setups.items():
        for path in image_names.files_naming_a_version(setup):
            for sif, current in image_names.mentions(path.read_text()).items():
                changes.append(("run command", name, path, current, sif,
                                _mentions_writer(path, sif, version)))

    for path in image_names.registry_files(meta_root):
        text = path.read_text()
        for agent, (sif, current) in image_names.registry_mentions(text).items():
            changes.append(("registry", f"{agent} (agent_registry.yaml)", path, current, sif,
                            _registry_writer(path, agent, version)))

    mirror = resources / "jobs" / "proposed" / "mirror.yaml"
    if mirror.exists():
        text = mirror.read_text()
        m = re.search(r"images/versions/(v[0-9][0-9.]*)/", text)
        if m:
            changes.append(("job system", "mirror.yaml", mirror, m.group(1), "agent_base.sif",
                            _mirror_writer(mirror, version)))

    site = resources / "jobs" / "proposed" / "site.yaml"
    if site.exists():
        for agent, entry in ((yaml.safe_load(site.read_text()) or {}).get("agents") or {}).items():
            if entry.get("image_version"):
                changes.append(("job system", f"{agent} (site.yaml, at the next release)", site,
                                entry["image_version"], "agent_base.sif",
                                _site_writer(site, agent, version)))

    return changes, skipped


def _lock_writer(lock_path, image, version, resources):
    def write():
        sif = resources / "images" / "versions" / version / image["file"]
        host_path = replace_version(image["path"], version)
        subprocess.run([sys.executable,
                        str(resources / "images" / "repo" / "tools" / "pin_image.py"),
                        str(sif), str(lock_path), "--path", host_path], check=True)
    return write


def _mentions_writer(path, sif, version):
    """Move every version `path` names for `sif`, in either form (image_names.py)."""
    def write():
        text = image_names.rewrite(path.read_text(), sif, version)
        path.write_text(text)
        # The line that now names this image, not the first version line in the
        # file: a file naming two images has one for each, and printing the other
        # one looked like a failed write (2026-10-07).
        shown = [line.strip() for line in text.splitlines()
                 if f"versions/{version}/{sif}" in line]
        if not shown and image_names._line_belongs_to(text, sif):
            shown = [line.strip() for line in text.splitlines()
                     if line.startswith(f"IMAGE_VERSION={version}")]
        print(f"{path}: {sif} {shown[0] if shown else version}")
    return write


def _site_writer(path, agent, version):
    """The job system's site.yaml, where an agent's entry is written either as a
    block of indented lines or as one flow mapping.

    Two mistakes here were silent, both on 2026-10-07: a pattern for the block form
    matched nothing for the flow form, and a key looked for anywhere in the file
    found `paths:`'s own `resources:` before the agent of that name. Each wrote
    nothing and reported a move. So the search is scoped to the agents block, and
    the file is read back before the write is called done."""
    def write():
        lines = path.read_text().splitlines(keepends=True)
        start = next((i for i, line in enumerate(lines) if line.startswith("agents:")), None)
        if start is None:
            sys.exit(f"{path} has no agents block")
        end = next((i for i in range(start + 1, len(lines))
                    if lines[i].strip() and not lines[i].startswith((" ", "\t"))), len(lines))
        key = re.compile(rf"^  {re.escape(agent)}:")
        version_here = re.compile(r"(image_version: )v[0-9][0-9.]*")
        for i in range(start + 1, end):
            if not key.match(lines[i]):
                continue
            if version_here.search(lines[i]):               # one flow mapping
                lines[i] = version_here.sub(rf"\g<1>{version}", lines[i])
                break
            for j in range(i + 1, end):                     # or the entry's own lines
                if not lines[j].startswith("    "):
                    break
                if version_here.search(lines[j]):
                    lines[j] = version_here.sub(rf"\g<1>{version}", lines[j])
                    break
            break
        else:
            sys.exit(f"{path} has no entry for {agent} under agents:")
        path.write_text("".join(lines))
        wrote = (((yaml.safe_load(path.read_text()) or {}).get("agents") or {})
                 .get(agent) or {}).get("image_version")
        if wrote != version:
            sys.exit(f"{path}: {agent} still reads {wrote}, not {version}; nothing was written")
        print(f"{path}: {agent} image_version: {version}")
    return write


def _registry_writer(path, agent, version):
    """The tree's own registry, where an agent that reads no project lock names its
    image version. The entry's line is moved in place and the file read back, as the
    job system's site.yaml is: a write that reported a move and changed nothing was
    silent twice before (2026-10-07)."""
    def write():
        try:
            path.write_text(image_names.rewrite_registry(path.read_text(), agent, version))
        except KeyError as why:
            sys.exit(f"{path}: {why}")
        wrote = image_names.registry_mentions(path.read_text()).get(agent, (None, None))[1]
        if wrote != version:
            sys.exit(f"{path}: {agent} still reads {wrote}, not {version}; nothing was written")
        print(f"{path}: {agent} image_version: {version}")
    return write


def _mirror_writer(path, version):
    def write():
        path.write_text(replace_version(path.read_text(), version))
        print(f"{path}: images/versions/{version}/")
    return write


def unbuilt(changes, resources, version):
    """{image file: [who needs it]} for every image this move needs and nobody built.

    The two images are built by separate jobs and agent_r takes far longer, so one
    can be ready while the other is still running.
    """
    missing = {}
    for _kind, name, _path, _current, sif_name, _write in changes:
        if not (resources / "images" / "versions" / version / sif_name).exists():
            missing.setdefault(sif_name, []).append(name)
    return missing


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("version", help="the image version to move to, vX.Y.Z")
    ap.add_argument("--apply", action="store_true", help="write the change (default: dry run)")
    ap.add_argument("--only-built", action="store_true",
                    help="move what the built images cover and list the rest as waiting, "
                         "instead of refusing the whole move")
    ap.add_argument("--image", help="move only what runs this image, agent_base or agent_r; "
                                    "the harness image moves everywhere at once, an agent_r "
                                    "pin moves one project at a time (D-144)")
    ap.add_argument("--only", action="append", default=[], metavar="NAME",
                    help="move only these components, by project or component name; "
                         "repeat it for several")
    ap.add_argument("--projects", type=Path, default=ROOT / "docs/projects.yaml")
    ap.add_argument("--components", type=Path, default=ROOT / "docs/components.yaml")
    ap.add_argument("--resources", type=Path, default=Path("/managed/agent_resources"))
    ap.add_argument("--managed-root", type=Path, default=Path("/managed"),
                    help="where components.yaml's setup paths start (tests override it)")
    ap.add_argument("--meta-root", type=Path, default=ROOT,
                    help="this agent's own setup (tests override it)")
    args = ap.parse_args()

    if not VERSION_RE.match(args.version):
        sys.exit(f"{args.version} is not a version of the form vX.Y.Z")
    worktree = args.resources / "images" / "versions" / args.version
    if not worktree.is_dir():
        sys.exit(f"{worktree} does not exist; release the version first")

    changes, skipped = plan(args.version, args.projects, args.resources, args.components,
                            args.meta_root, args.managed_root)
    if args.image:
        want = args.image if args.image.endswith(".sif") else f"{args.image}.sif"
        changes = [c for c in changes if c[4] == want]
        if not changes:
            sys.exit(f"nothing here runs {want}")
    if args.only:
        wanted = [c for c in changes
                  if any(c[1] == name or c[1].startswith(f"{name} (") for name in args.only)]
        unmatched = [name for name in args.only
                     if not any(c[1] == name or c[1].startswith(f"{name} (") for c in changes)]
        if unmatched:
            sys.exit("no component here is named " + ", ".join(unmatched))
        changes = wanted

    missing = unbuilt(changes, args.resources, args.version)
    waiting = {n for who in missing.values() for n in who}

    print(f"Moving to image {args.version}:")
    for kind, name, path, current, sif, _write in changes:
        if name in waiting and args.only_built:
            state = "waits for its image"
        elif current == args.version:
            state = "already there"
        else:
            state = f"{current} -> {args.version}"
        print(f"  {kind:12} {name:22} {state}  ({path}: {sif})")
    for name, why in skipped:
        print(f"  SKIPPED      {name:22} {why}")
    print("  Loki's copies of a project keep the image their run used.")

    blocked = False
    for sif_name, who in missing.items():
        print(f"\nNOT BUILT: {args.resources / 'images' / 'versions' / args.version / sif_name}"
              f"\n  needed by: {', '.join(who)}")
        blocked = not args.only_built

    # The same components and projects files this run was given, so a run against a
    # fixture reads that fixture's setups and not this host's own live sessions.
    live = subprocess.run([sys.executable, str(HERE / "live_sessions.py"),
                           "--root", str(args.managed_root),
                           "--components", str(args.components),
                           "--projects", str(args.projects)],
                          capture_output=True, text=True)
    print("\n" + live.stdout.strip())
    if live.returncode == 1:
        print("A live session binds what this would change; let it finish and restart it.")
        blocked = True

    if not args.apply:
        print("\nDry run. Add --apply to write." if not blocked else "\nDry run, and blocked above.")
        return 1 if blocked else 0
    if blocked:
        print("\nRefusing to write while the above is unresolved.")
        return 1

    print()
    for _kind, name, _path, current, _sif, write in changes:
        if current != args.version and name not in waiting:
            write()
    if waiting:
        print("\nStill on the old image until theirs is built: " + ", ".join(sorted(waiting)))
    print("\nNow regenerate the state: python3 tools/system_state.py")
    return 0


if __name__ == "__main__":
    sys.exit(main())
