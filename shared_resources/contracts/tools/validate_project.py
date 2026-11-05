#!/usr/bin/env python3
"""Check a project's layout and the dispositions it records.

    python3 tools/validate_project.py <project>
    python3 tools/validate_project.py <project> --digest <subtree> <subject> <check_id>

The second form prints the digest of a check's question, which is what a
disposition records (audit_contract.md, "The project's dispositions"), so the
entry is written by copying it rather than by computing it.
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import declared_inputs  # noqa: E402
import dispositions  # noqa: E402
import paths  # noqa: E402


# The lock is at the project root in either shape; every other required or reserved
# location is resolved from the shape the project has (tools/paths.py), so this tool
# checks a project with one workspace and a project with one folder per agent without
# being told which it was given.
# Each is in the project's meta_data/ folder, or at the root in a project that has not
# moved it there (contract/project_layout.md, "Required project locations").
REQUIRED_AT_ROOT = ["contract.lock.yaml"]


def required_directories(project):
    """The directories a project must have before analysis begins."""
    ws = paths.workspace(project)
    return [ws, ws / "scripts"]


def reserved_directories(project):
    """The directories whose meaning is defined, which need not exist until first use."""
    ws = paths.workspace(project)
    out = [ws / name for name in ("artifacts", "figures", "claims", "docs", "references")]
    out += [paths.owned_dir(project, name)
            for name in ("presentations", "schedule", "pipeline")]
    out += [paths.audit_dir(project, subtree) for subtree in paths.SUBTREE_AGENT]
    out.append(paths.review_dir(project))
    return out


def main():
    parser = argparse.ArgumentParser(
        description="Check the minimum Analysis Agent Contract project layout."
    )
    parser.add_argument("project")
    parser.add_argument(
        "--digest",
        nargs=3,
        metavar=("SUBTREE", "SUBJECT", "CHECK_ID"),
        help="print the digest of that check's question and exit",
    )
    args = parser.parse_args()

    given = Path(args.project).resolve()
    # A session may mount the workspace and not the project root above it, and the
    # root is where the lock and the layout live. Given a workspace, the checks that
    # read the workspace run and the root's are named as not run, rather than the
    # root's paths being reported missing (the Hess analysis agent, 2026-10-20).
    shape, project, workspace = paths.resolve(given)
    given_workspace = project != given

    if args.digest:
        check = dispositions.checks(workspace).get(tuple(args.digest))
        if check is None:
            raise SystemExit(f"no check {'/'.join(args.digest)} in {workspace}/audit")
        if check.get("status") != "WARN":
            print(f"note: this check is {check.get('status')}; only a WARN may be disposed of")
        print(dispositions.question_sha256(check.get("expected")))
        return

    missing = []
    invalid = []

    def named(path):
        """The path as a reader of this project would write it."""
        try:
            return str(path.relative_to(project))
        except ValueError:
            return str(path)

    for relative_path in REQUIRED_AT_ROOT:
        if given_workspace:
            break
        if not ((project / relative_path).exists()
                or (project / "meta_data" / relative_path).exists()):
            missing.append(relative_path)

    for path in required_directories(given if given_workspace else project):
        if not given_workspace and not path.exists():
            missing.append(named(path))
        elif path.exists() and not path.is_dir():
            invalid.append(f"{named(path)} exists but is not a directory")

    for path in reserved_directories(given if given_workspace else project):
        if path.exists() and not path.is_dir():
            invalid.append(
                f"{named(path)} is reserved as a directory but is not a directory"
            )

    disposition_problems = dispositions.problems(workspace)
    input_problems = declared_inputs.problems(workspace)
    input_notes = declared_inputs.notes(workspace)

    if given_workspace:
        print(f"{project} is a workspace, not a project root: the lock and the "
              f"project layout were not checked. Name the project root to check them.")

    if missing:
        print("Missing required project paths:")
        for relative_path in missing:
            print(f"  - {relative_path}")

    if invalid:
        print("Invalid project path types:")
        for message in invalid:
            print(f"  - {message}")

    if disposition_problems:
        print("Dispositions:")
        for message in disposition_problems:
            print(f"  - {message}")

    if input_problems:
        print("Declared inputs:")
        for message in input_problems:
            print(f"  - {message}")

    if input_notes:
        print(f"Declared inputs not visible in this session: {len(input_notes)}")
        for message in input_notes[:5]:
            print(f"  - {message}")
        if len(input_notes) > 5:
            print(f"  - ... and {len(input_notes) - 5} more")

    if missing or invalid or disposition_problems or input_problems:
        raise SystemExit(1)

    n = len(dispositions.load(workspace))
    what = ("has no disposition or declared-input problem" if given_workspace
            else "has the minimum required project layout")
    print(f"PASS {project} {what}"
          + (f"; {n} disposition(s) current." if n else "."))


if __name__ == "__main__":
    main()
