#!/usr/bin/env python3
"""Where this audit reads and writes in a project, as the pinned contract answers it.

A project has one of two shapes (the contract's `project_layout.md`): one
`workspace/` with this audit's results under `workspace/audit/figures/`, or a folder
per agent, with the results in this agent's own `output/` and the analysis's
workspace in another agent's. Contract 0.1.61 and later answer for one agent in one
call, `tools/paths.py`'s `for_agent(project, agent)`; this module makes that call and
nothing else:

    from figure_paths import resolve
    where = resolve("/project")            # the figures audit
    where["results"], where["workspace"]   # absolute Paths
    resolve("/project", "transforms")      # another audit's results, for `upstream`

When the pinned contract has no `tools/paths.py`, the project keeps one workspace
(the older contracts' only layout) and the answer is built from it. When the
resolver is there but its answer cannot be read, `resolve()` raises: a fallback
would name a folder the project does not keep, and a result written there would be
invisible to every reader.
"""

import importlib.util
import os
from pathlib import Path

# The pinned contract, bound read-only. A test points it at a stand-in.
CONTRACT = Path("/contract")
# The keys every answer carries; `review` and `shape` are recorded but not used here.
KEYS = ("project", "results", "workspace")


def resolver(contract=None):
    """The contract's `paths` module, or None when the contract has no such tool."""
    tool = Path(contract or CONTRACT) / "tools" / "paths.py"
    if not tool.exists():
        return None
    spec = importlib.util.spec_from_file_location(f"contract_paths_{abs(hash(str(tool)))}", tool)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def resolve(project, agent="figures", contract=None):
    """{"project", "results", "workspace", "shape"} for `agent` in `project`, as Paths
    (shape as a string). Raises ValueError when the contract's resolver answers
    something other than a mapping with absolute paths for those keys."""
    project = Path(project).resolve()
    paths = resolver(contract)
    if paths is None:
        return {"project": project, "results": project / "workspace" / "audit" / agent,
                "workspace": project / "workspace", "shape": "single-workspace"}
    try:
        answer = paths.for_agent(str(project), agent)
    except Exception as e:
        raise ValueError(f"the contract's paths.for_agent({project}, {agent!r}) failed: {type(e).__name__}: {e}") from e
    if not isinstance(answer, dict):
        raise ValueError(f"the contract's paths.for_agent({project}, {agent!r}) answered {type(answer).__name__}, not a mapping")
    # Contract 0.1.61 and later give Path objects, earlier ones strings; either is read.
    bad = [k for k in KEYS if not isinstance(answer.get(k), (str, os.PathLike)) or not Path(answer[k]).is_absolute()]
    if bad:
        raise ValueError(f"the contract's paths.for_agent({project}, {agent!r}) gives no absolute path for {', '.join(bad)}: {answer}")
    out = {k: Path(answer[k]) for k in KEYS}
    out["shape"] = str(answer.get("shape", ""))
    return out


def results_dir(project, agent="figures", contract=None):
    return resolve(project, agent, contract)["results"]


def workspace_dir(project, contract=None):
    return resolve(project, "figures", contract)["workspace"]


if __name__ == "__main__":
    # `python3 figure_paths.py <project> [agent]` prints the answer, one key per line;
    # lib/figure_data.R reads the workspace from it.
    import sys
    if len(sys.argv) not in (2, 3):
        sys.exit(__doc__)
    for key, value in resolve(*sys.argv[1:3]).items():
        print(f"{key}\t{value}")
