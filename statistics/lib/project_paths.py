#!/usr/bin/env python3
"""Where this audit reads the analysis and writes its results, for the project it is given.

    from project_paths import for_project
    where = for_project("/project")     # {"project", "workspace", "results", "shape", ...}

A project has one of two shapes (the contract's `project_layout.md`): one `workspace/`
with this audit's results under `workspace/audit/statistics`, or one folder per agent,
with the analysis in `analysis/output` and this audit's results in `statistics/output`.
The contract answers which, in one call, from contract 0.1.61 on:
`paths.for_agent(project, "statistics")` in `<contract>/tools/paths.py`. Nothing else is
asked of the contract and no other layout is guessed.

* When the contract has no `tools/paths.py` (0.1.55, 0.1.58 and 0.1.59 have none), the
  answer is the older contract's own layout: `workspace/` and `workspace/audit/statistics`
  under the project, shape `single-workspace`.
* When the resolver is there but cannot be loaded, or its answer lacks an absolute
  `workspace` or `results`, this raises `PathsError`: a fallback would name a folder the
  project does not keep, and a result written there would be invisible to every reader.

The contract is the one bound at `/contract`, or the directory `CONTRACT_DIR` names (the
tests point it at a stand-in). `python3 project_paths.py <project>` prints the answer as
JSON, which is how `statistics_checks.R` reads it.
"""
import functools
import importlib.util
import json
import os
import sys
from pathlib import Path

AGENT = "statistics"
DEFAULT_CONTRACT = "/contract"
REQUIRED = ("workspace", "results")


class PathsError(RuntimeError):
    """The contract's resolver is present but gave no answer this audit can use."""


def contract_dir():
    return Path(os.environ.get("CONTRACT_DIR") or DEFAULT_CONTRACT)


def fallback(project):
    """The layout of a contract without a resolver: one workspace, results inside it."""
    project = Path(project).resolve()
    return {"project": str(project), "workspace": str(project / "workspace"),
            "results": str(project / "workspace" / "audit" / AGENT), "shape": "single-workspace",
            "resolved_by": "fallback: the contract has no tools/paths.py"}


def _load_resolver(tool):
    spec = importlib.util.spec_from_file_location("_contract_paths", tool)
    module = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(tool.parent))   # the resolver may import its sibling tools
    try:
        spec.loader.exec_module(module)
    finally:
        sys.path.remove(str(tool.parent))
    return module


def for_project(project, contract=None):
    """{"project", "workspace", "results", "shape", "resolved_by", ...}, every path absolute."""
    contract = Path(contract) if contract is not None else contract_dir()
    return dict(_resolve(str(Path(project).resolve()), str(contract)))


@functools.lru_cache(maxsize=None)
def _resolve(project, contract):
    """One answer per project and contract for the life of the process."""
    tool = Path(contract) / "tools" / "paths.py"
    if not tool.exists():
        return fallback(project)
    try:
        answer = _load_resolver(tool).for_agent(project, AGENT)
    except Exception as e:
        raise PathsError(f"{tool} is present but paths.for_agent({str(project)!r}, {AGENT!r}) failed: "
                         f"{type(e).__name__}: {e}") from e
    if not isinstance(answer, dict):
        raise PathsError(f"{tool}: paths.for_agent returned {type(answer).__name__}, not a mapping")
    # Contract 0.1.61 and later give Path objects, earlier ones strings; both are read as strings.
    answer = {k: os.fspath(v) if isinstance(v, os.PathLike) else v for k, v in answer.items()}
    bad = [k for k in REQUIRED if not (isinstance(answer.get(k), str) and os.path.isabs(answer[k]))]
    if bad:
        raise PathsError(f"{tool}: paths.for_agent gave no absolute path for {', '.join(bad)}: {answer!r}")
    answer["resolved_by"] = str(tool)
    return answer


def workspace_dir(project):
    return Path(for_project(project)["workspace"])


def results_dir(project):
    return Path(for_project(project)["results"])


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    print(json.dumps(for_project(sys.argv[1])))
