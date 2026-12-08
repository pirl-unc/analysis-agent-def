"""tools/lock_paths.py: a lock that names a tool and the image by version alone resolves on
the host, inside a container, and from a lock of the older form."""
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import lock_paths  # noqa: E402

HERE = Path(__file__).resolve().parents[1]


@pytest.fixture
def machine(tmp_path, monkeypatch):
    monkeypatch.delenv("AGENT_TOOLS", raising=False)
    root = tmp_path / "agent_work"
    project = root / "analyses" / "P"
    project.mkdir(parents=True)
    (root / "system").mkdir()
    (root / "system" / "config.yaml").write_text(f"root: {root}\n")
    (root / "system" / "tools" / "bcftools" / "versions" / "v1.24").mkdir(parents=True)
    images = root / lock_paths.IMAGES / "v0.1.22"
    images.mkdir(parents=True)
    (images / "agent_r.sif").write_text("")
    (project / "contract.lock.yaml").write_text(
        "tools:\n  bcftools: {version: v1.24}\n  old: {version: v2, path: /elsewhere/old/versions/v2}\n"
        "image: {name: agent_r, version: v0.1.22, file: agent_r.sif}\n")
    return root, project


def test_on_the_host_the_store_is_found_from_config_above_the_project(machine):
    root, project = machine
    assert lock_paths.tool_dir(project, "bcftools") == root / "system" / "tools" / "bcftools" / "versions" / "v1.24"


def test_the_image_is_found_by_its_version(machine):
    root, project = machine
    assert lock_paths.image_file(project) == root / lock_paths.IMAGES / "v0.1.22" / "agent_r.sif"


def test_a_lock_of_the_older_form_resolves_to_its_own_path(machine):
    _, project = machine
    assert lock_paths.tool_dir(project, "old") == Path("/elsewhere/old/versions/v2")


def test_inside_a_container_agent_tools_names_the_store(machine, tmp_path, monkeypatch):
    _, project = machine
    store = tmp_path / "moved_store"
    (store / "bcftools" / "versions" / "v1.24").mkdir(parents=True)
    monkeypatch.setenv("AGENT_TOOLS", str(store))
    assert lock_paths.tool_dir(project, "bcftools") == store / "bcftools" / "versions" / "v1.24"


def test_a_tool_the_lock_does_not_pin_is_refused(machine):
    _, project = machine
    with pytest.raises(KeyError):
        lock_paths.tool_dir(project, "samtools")


@pytest.mark.skipif(shutil.which("Rscript") is None, reason="no R here")
def test_the_r_resolver_gives_the_same_directory(machine):
    root, project = machine
    r = subprocess.run(["Rscript", "-e", f"source('{HERE}/tools/lock_paths.R'); "
                        f"cat(lock_tool_dir('{project}', 'bcftools'))"], capture_output=True, text=True)
    assert r.stdout.strip() == str(root / "system" / "tools" / "bcftools" / "versions" / "v1.24")
