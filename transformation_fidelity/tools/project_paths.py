#!/usr/bin/env python3
"""Where a project keeps its analysis and this auditor's results.

Usage:
  project_paths.py /project        # prints key<TAB>value, one line per key

resolve(project) asks the pinned contract, through the one call contract 0.1.61
and later provide, `paths.for_agent(project, "transforms")` in its
tools/paths.py. The answer holds `project`, `results`, `review`, `shape` and
`workspace`, every path absolute. A contract without tools/paths.py (0.1.55 to
0.1.59) has one layout, single-workspace, and resolve() answers with it:
workspace `<project>/workspace`, results `<project>/workspace/audit/transforms`.

A resolver that is there but whose answer cannot be read raises ResolverError
rather than fall back, because the fallback would name a folder the project does
not keep and a result written there would be invisible to every reader.

The contract directory is AUDIT_CONTRACT when set, else /contract.
"""

import importlib.util
import os
import sys
from pathlib import Path

AGENT = "transforms"
KEYS = ("project", "results", "review", "shape", "workspace")
PATH_KEYS = ("project", "results", "review", "workspace")


class ResolverError(RuntimeError):
    """The contract's tools/paths.py is present but gave no readable answer."""


def contract_dir(contract=None):
    return Path(contract or os.environ.get("AUDIT_CONTRACT") or "/contract")


def resolve(project, contract=None):
    project = Path(project)
    tool = contract_dir(contract) / "tools" / "paths.py"
    if not tool.is_file():
        workspace = project / "workspace"
        return {"project": str(project), "results": str(workspace / "audit" / "transforms"),
                "review": None, "shape": "single-workspace", "workspace": str(workspace)}
    try:
        # A module name of its own per file, so two contracts in one process do
        # not share the first one's cached `paths`.
        spec = importlib.util.spec_from_file_location(f"contract_paths_{abs(hash(str(tool)))}", tool)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        answer = module.for_agent(str(project), AGENT)
    except Exception as e:
        raise ResolverError(f"{tool}: for_agent({str(project)!r}, {AGENT!r}) failed: "
                            f"{type(e).__name__}: {e}") from e
    if not isinstance(answer, dict):
        raise ResolverError(f"{tool}: for_agent answered {type(answer).__name__}, not a mapping")
    # Contract 0.1.61 and later give Path objects, earlier ones strings; both are read as strings.
    answer = {k: os.fspath(v) if isinstance(v, os.PathLike) else v for k, v in answer.items()}
    missing = [k for k in KEYS if k not in answer]
    if missing:
        raise ResolverError(f"{tool}: the answer lacks {', '.join(missing)}")
    # The 0.1.61 resolver answers pathlib.Path values; take any path-like as its string.
    answer = {k: (os.fspath(v) if isinstance(v, os.PathLike) else v) for k, v in answer.items()}
    relative = [k for k in PATH_KEYS
                if not (isinstance(answer[k], str) and os.path.isabs(answer[k]))]
    if relative:
        raise ResolverError(f"{tool}: {', '.join(relative)} not an absolute path: "
                            + ", ".join(repr(answer[k]) for k in relative))
    return dict(answer)


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__.split("\n\n")[1])
    try:
        where = resolve(sys.argv[1])
    except ResolverError as e:
        sys.exit(str(e))
    for k in KEYS:
        print(f"{k}\t{'' if where[k] is None else where[k]}")


if __name__ == "__main__":
    main()
