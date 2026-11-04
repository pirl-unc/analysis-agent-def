#!/usr/bin/env python3
"""What repin_image.py must do, against a fixture tree: no real image, no real
agent. Run it with `python3 tools/test_repin_image.py`; it prints a line per
case and exits non-zero on the first failure.

The cases are the ways the move has gone wrong or could: a version nothing has
built, a lock whose host path must keep its shape, a run command that names the
version itself, the job system's mirror, and a project that is not mounted.
Since 2026-10-07 they also cover where else a version is named and who may be
left behind: a run script beside the DSB_README (this agent's own run command),
a version written into a .sif path with no IMAGE_VERSION line beside it (the
RAFT assistant's), --image for the harness image alone, and --only for the one
project that moves to a new R stack (D-144).
"""
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
TOOL = HERE / "repin_image.py"
PIN_IMAGE = Path("/managed/agent_resources/images/repo/tools/pin_image.py")

HOST = "/host/agent_resources/images/versions"


def fixture(root, built):
    """A tree with one mounted project, one unmounted one, two run commands, a
    mirror, and images/versions/v0.1.8 built or not.

    `built` is True for both images, "base" for agent_base alone (the state while
    the far longer agent_r job is still running), or False for neither."""
    resources = root / "agent_resources"
    versions = resources / "images" / "versions"
    for v in ("v0.1.5", "v0.1.8"):
        (versions / v).mkdir(parents=True)
        (versions / v / "VERSION").write_text(v.lstrip("v") + "\n")
    for name in (("agent_base", "agent_r") if built is True else
                 ("agent_base",) if built == "base" else ()):
        (versions / "v0.1.8" / f"{name}.sif").write_bytes(b"not really an image")
        (versions / "v0.1.8" / f"{name}.software.yaml").write_text("python: '3.13'\n")
    (resources / "images" / "repo" / "tools").mkdir(parents=True)
    (resources / "images" / "repo" / "tools" / "pin_image.py").write_text(PIN_IMAGE.read_text())

    project = root / "managed" / "projects" / "Fixture_Project"
    project.mkdir(parents=True)
    (project / "contract.lock.yaml").write_text(yaml.safe_dump({
        "contract": {"version": "v0.1.42"},
        "image": {"name": "agent_r", "version": "v0.1.5", "file": "agent_r.sif",
                  "sha256": "0" * 64, "path": f"{HOST}/v0.1.5/agent_r.sif",
                  "software_sha256": "1" * 64},
    }, sort_keys=False))

    projects_yaml = root / "projects.yaml"
    projects_yaml.write_text(yaml.safe_dump({"projects": [
        {"name": "Fixture_Project", "mount": str(project), "status": "active"},
        {"name": "Elsewhere_Project", "mount": str(root / "nowhere"), "status": "active"},
    ]}))

    heimdall = root / "managed" / "auditing_agents" / "heimdall"
    heimdall.mkdir(parents=True)
    (heimdall / "DSB_README.md").write_text(
        "# Heimdall\n\nIMAGE_VERSION=v0.1.5\nIMAGE=\"$RESOURCES/images/versions/$IMAGE_VERSION/agent_base.sif\"\n")
    # A run command that names the version in the .sif path and has no
    # IMAGE_VERSION line at all (the RAFT assistant's, 2026-10-07).
    raft = root / "managed" / "raft"
    raft.mkdir(parents=True)
    (raft / "DSB_README.md").write_text(
        f"| image | `{HOST}/v0.1.5/agent_base.sif` | |\n\nIMAGE={HOST}/v0.1.5/agent_base.sif\n")
    # This agent's own run command, which moved out of the DSB_README into a run
    # script beside it and was then read by neither tool for three releases.
    meta = root / "meta"
    meta.mkdir()
    (meta / "DSB_README.md").write_text("Same shape as README.md, with the real values.\n")
    (meta / "run_meta.sh").write_text(
        "IMAGE_VERSION=v0.1.5\nexec apptainer run \"$RESOURCES/images/versions/${IMAGE_VERSION}/agent_base.sif\"\n")
    # A project's own DSB_README names two images: its analysis agent's R image,
    # and the harness image one documented command runs.
    (project / "DSB_README.md").write_text(
        f"IMAGE_VERSION=v0.1.5\npin_image.py \"$R/images/versions/$IMAGE_VERSION/agent_r.sif\"\n"
        f"\napptainer exec {HOST}/v0.1.5/agent_base.sif bash release.sh\n")

    # An agent of the one-folder-per-agent tree names its image in its registry entry
    # and has no run command at all, so a move that read only the files above left it
    # behind while every project moved (2026-10-31). The comments are the file's
    # content: a rewrite that dropped them would lose why each bind is there.
    (meta / "agent_registry.yaml").write_text(
        "# The agents of this tree.\n"
        "agents:\n"
        "\n"
        "- name: resource_audit\n"
        "  type: resource_audit\n"
        "  image: agent_r                         # it draws its own charts\n"
        "  image_version: v0.1.5\n"
        "  needs_project: false\n"
        "\n"
        "- name: meta\n"
        "  type: meta\n"
        "  image: agent_base\n"
        "  image_version: v0.1.5\n"
        "\n"
        "- name: loki\n"
        "  type: loki\n"
        "  image: agent_r                         # it runs in the project's pinned image\n")

    components = root / "components.yaml"
    components.write_text(yaml.safe_dump({"components": [
        {"name": "Project Analysis Agent", "setup": "projects"},
        {"name": "Heimdall", "setup": "auditing_agents/heimdall"},
        {"name": "RAFT Assistant Agent", "setup": "raft"},
    ]}))

    (resources / "jobs" / "proposed").mkdir(parents=True)
    (resources / "jobs" / "proposed" / "mirror.yaml").write_text(
        f"image: {HOST}/v0.1.5/agent_base.sif\nremote: git@example.invalid:mirror.git\n")
    # An agent with no project lock takes its image from site.yaml, where an entry
    # is written either as one flow mapping or as a block of indented lines. The
    # paths block above it has a key of the same name as one of the agents, which
    # is the real file's shape and what a key searched for file-wide found first.
    (resources / "jobs" / "proposed" / "site.yaml").write_text(
        "paths:\n"
        "  resources: /host/agent_resources\n"
        "  token: /host/agent_resources/secrets/t\n"
        "agents:\n"
        "  rationale: {role: rationale, setup: /s/rationale, project: Fixture_Project}\n"
        "  raft: {role: raft, setup: /s/raft, image_version: v0.1.5}\n"
        "  heimdall:\n    role: heimdall\n    setup: /s/heimdall\n    image_version: v0.1.5\n"
        "  resources:\n    role: resources\n    setup: /s/resources\n    image_version: v0.1.5\n"
        "    lists:\n      watched: [Fixture_Project]\n")

    return dict(resources=resources, projects=projects_yaml, components=components,
                meta=meta, project=project, heimdall=heimdall, raft=raft,
                mirror=resources / "jobs" / "proposed" / "mirror.yaml",
                site=resources / "jobs" / "proposed" / "site.yaml", managed=root / "managed")


def run(f, *extra):
    return subprocess.run(
        [sys.executable, str(TOOL), "v0.1.8",
         "--projects", str(f["projects"]), "--components", str(f["components"]),
         "--resources", str(f["resources"]), "--managed-root", str(f["managed"]),
         "--meta-root", str(f["meta"]), *extra],
        capture_output=True, text=True)


def check(name, condition, detail=""):
    # str(): a case whose detail is the lock or the entry it checked, which several
    # are, crashed the printer instead of reporting the failure (2026-10-08).
    print(f"{'ok  ' if condition else 'FAIL'} {name}{'' if condition else ': ' + str(detail)}")
    if not condition:
        sys.exit(1)


def main():
    with tempfile.TemporaryDirectory() as tmp:
        f = fixture(Path(tmp) / "a", built=False)
        r = run(f)
        check("an unbuilt version blocks the move", r.returncode == 1, r.stdout)
        check("it names the image nobody built", "NOT BUILT" in r.stdout, r.stdout)
        r = run(f, "--apply")
        check("--apply refuses while it is unbuilt", r.returncode == 1, r.stdout)
        check("the lock is untouched",
              "v0.1.5" in (f["project"] / "contract.lock.yaml").read_text())

        f = fixture(Path(tmp) / "b", built=True)
        r = run(f)
        check("a built version plans the move", r.returncode == 0, r.stdout + r.stderr)
        check("the unmounted project is skipped, not failed",
              "SKIPPED      Elsewhere_Project" in r.stdout, r.stdout)
        check("a dry run writes nothing",
              "v0.1.5" in (f["project"] / "contract.lock.yaml").read_text())

        r = run(f, "--apply")
        check("--apply succeeds", r.returncode == 0, r.stdout + r.stderr)

        lock = yaml.safe_load((f["project"] / "contract.lock.yaml").read_text())
        check("the lock names the new version", lock["image"]["version"] == "v0.1.8", lock)
        check("the lock keeps the host path's shape",
              lock["image"]["path"] == f"{HOST}/v0.1.8/agent_r.sif", lock["image"]["path"])
        check("the lock's checksum is the new image's",
              lock["image"]["sha256"] != "0" * 64 and len(lock["image"]["sha256"]) == 64, lock)
        check("the lock keeps what it pins besides the image",
              lock["contract"]["version"] == "v0.1.42", lock)
        check("Heimdall's run command moves",
              "IMAGE_VERSION=v0.1.8" in (f["heimdall"] / "DSB_README.md").read_text())
        check("the rest of that run command is untouched",
              "$IMAGE_VERSION/agent_base.sif" in (f["heimdall"] / "DSB_README.md").read_text())
        check("this agent's own run command moves, in the script beside the README",
              "IMAGE_VERSION=v0.1.8" in (f["meta"] / "run_meta.sh").read_text(),
              (f["meta"] / "run_meta.sh").read_text())
        check("a version named in a .sif path moves, with no IMAGE_VERSION line",
              (f["raft"] / "DSB_README.md").read_text().count(f"{HOST}/v0.1.8/agent_base.sif") == 2,
              (f["raft"] / "DSB_README.md").read_text())
        check("the job system's mirror moves",
              f"{HOST}/v0.1.8/agent_base.sif" in f["mirror"].read_text())
        check("the mirror keeps its other keys", "remote:" in f["mirror"].read_text())
        site = yaml.safe_load(f["site"].read_text())["agents"]
        check("a site.yaml entry written as a block moves",
              site["heimdall"]["image_version"] == "v0.1.8", site["heimdall"])
        check("a site.yaml entry written as one flow mapping moves too",
              site["raft"]["image_version"] == "v0.1.8", site["raft"])
        check("an entry that names no image is left without one",
              "image_version" not in site["rationale"], site["rationale"])
        check("an agent whose name is also a key of the paths block moves",
              site["resources"]["image_version"] == "v0.1.8", site["resources"])
        check("that key in the paths block is untouched",
              yaml.safe_load(f["site"].read_text())["paths"]["resources"] == "/host/agent_resources")
        check("the entry keeps its other keys",
              site["resources"]["lists"] == {"watched": ["Fixture_Project"]}, site["resources"])

        reg = f["meta"] / "agent_registry.yaml"
        entries = {e["name"]: e for e in yaml.safe_load(reg.read_text())["agents"]}
        check("a tree agent's registry entry moves",
              entries["meta"]["image_version"] == "v0.1.8", entries["meta"])
        check("and so does the one that runs the R image",
              entries["resource_audit"]["image_version"] == "v0.1.8", entries["resource_audit"])
        check("an entry that names no version is left without one",
              "image_version" not in entries["loki"], entries["loki"])
        check("the registry keeps its comments",
              "# it draws its own charts" in reg.read_text(), reg.read_text())

        r = run(f)
        check("a second run has nothing to do",
              "already there" in r.stdout and r.returncode == 0, r.stdout)

        # The two images are built by separate jobs and agent_r takes far longer, so
        # one is ready while the other is still running (the v0.1.9 build, 2026-09-25).
        f = fixture(Path(tmp) / "c", built="base")
        r = run(f, "--only-built")
        check("--only-built plans the move with only one image built",
              r.returncode == 0 and "waits for its image" in r.stdout, r.stdout)
        r = run(f, "--only-built", "--apply")
        check("--only-built applies", r.returncode == 0, r.stdout + r.stderr)
        check("what runs in the built image moves",
              "IMAGE_VERSION=v0.1.8" in (f["heimdall"] / "DSB_README.md").read_text())
        lock = yaml.safe_load((f["project"] / "contract.lock.yaml").read_text())
        check("the lock whose image is unbuilt is left alone",
              lock["image"]["version"] == "v0.1.5", lock["image"])
        check("it says who is still waiting",
              "Still on the old image" in r.stdout and "Fixture_Project" in r.stdout, r.stdout)
        r = run(f)
        check("without --only-built the same state is still refused",
              r.returncode == 1 and "NOT BUILT" in r.stdout, r.stdout)
        # The harness image moves everywhere at once; an agent_r pin moves one
        # project at a time, because the R stack decides a result (D-144).
        f = fixture(Path(tmp) / "d", built=True)
        r = run(f, "--image", "agent_base", "--apply")
        check("--image moves what runs the harness image", r.returncode == 0, r.stdout + r.stderr)
        check("it moves the harness run commands",
              "IMAGE_VERSION=v0.1.8" in (f["heimdall"] / "DSB_README.md").read_text())
        check("it leaves the project's R image pinned where it was",
              yaml.safe_load((f["project"] / "contract.lock.yaml").read_text())
              ["image"]["version"] == "v0.1.5")
        entries = {e["name"]: e for e in
                   yaml.safe_load((f["meta"] / "agent_registry.yaml").read_text())["agents"]}
        check("--image moves the registry entry of the agent that runs that image",
              entries["meta"]["image_version"] == "v0.1.8", entries["meta"])
        check("and leaves the entry whose image is the other one",
              entries["resource_audit"]["image_version"] == "v0.1.5", entries["resource_audit"])
        readme = (f["project"] / "DSB_README.md").read_text()
        check("in a file naming two images it moves only the one asked for",
              "v0.1.8/agent_base.sif" in readme and "IMAGE_VERSION=v0.1.5" in readme, readme)

        f = fixture(Path(tmp) / "e", built=True)
        r = run(f, "--only", "Fixture_Project", "--apply")
        check("--only moves the one component named", r.returncode == 0, r.stdout + r.stderr)
        check("its lock moves",
              yaml.safe_load((f["project"] / "contract.lock.yaml").read_text())
              ["image"]["version"] == "v0.1.8")
        check("nothing else moves",
              "IMAGE_VERSION=v0.1.5" in (f["heimdall"] / "DSB_README.md").read_text())
        r = run(f, "--only", "Fixture_Projekt")
        check("--only refuses a name that matches nothing",
              r.returncode != 0 and "Fixture_Projekt" in r.stderr, r.stdout + r.stderr)

    print("all cases pass")
    return 0


if __name__ == "__main__":
    sys.exit(main())
