#!/usr/bin/env python3
"""NOT_APPLICABLE ranks as absent: it counts toward no roll-up.

A check with no instance to examine is not a finding and not a pass. Four
auditors each worked around its absence from the schema by keeping such checks
outside `checks`, where the audit view could not see them; now that the status
exists, they go back into `checks` and the view must still not let them move a
status. That is what these pin.
"""
import importlib.util
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location(
    "audit_view", HERE.parent / "tools" / "audit_view.py")
av = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(av)

FAILED = []


def expect(cond, what):
    print(("ok   " if cond else "FAIL ") + what)
    if not cond:
        FAILED.append(what)


def main():
    expect(av.worst(["PASS", "NOT_APPLICABLE"]) == "PASS",
           "a not-applicable check beside a pass leaves the roll-up at PASS")
    expect(av.worst(["NOT_APPLICABLE", "WARN"]) == "WARN",
           "it does not soften a warning")
    expect(av.worst(["NOT_APPLICABLE", "FAIL"]) == "FAIL",
           "it does not soften a failure")
    expect(av.worst(["NOT_APPLICABLE"]) is None,
           "a subject whose every check is not applicable has nothing to audit, "
           "which is not the same as having been audited")
    expect("NOT_APPLICABLE" not in av.ORDER,
           "it is outside the ranking, so no future comparison can give it one")
    expect(av.worst(["NOT_RUN", "PASS"]) == "NOT_RUN",
           "NOT_RUN still ranks, because could-not-look is a finding about the "
           "audit and nothing-to-look-at is not")

    if FAILED:
        print(f"\n{len(FAILED)} failed")
        return 1
    print("\nall passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
