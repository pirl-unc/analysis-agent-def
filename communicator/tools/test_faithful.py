#!/usr/bin/env python3
"""Checks for the two-way comparison between an audit result and its written-up text.

What they pin is the one failure that would mislead a reader rather than read badly:
a measurement, an identifier or a negation that the result states and the written text
drops. They also pin the honest sentences the check must not refuse, which is where a
count over words would have failed and presence does not.
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import faithful as f

FAILED = []


def expect(cond, what):
    print(("ok    " if cond else "FAIL  ") + what)
    if not cond:
        FAILED.append(what)


def result(**over):
    r = {
        "audit_id": "transforms-A014-20261101",
        "status": "WARN",
        # Every result names its subject here, which is what makes a stored name usable
        # in the reader's passage: the name of the thing the audit was of.
        "subjects": [{"id": "A014", "path": "output/artifacts/A014/data.tsv", "sha256": "ab"}],
        "limitations": ["the counts layer was read at one threshold only"],
        "checks": [
            {"check_id": "inputs", "status": "PASS",
             "expected": "every input the step declares is recorded with its checksum",
             "observed": "all 9 declared inputs are recorded, and 9 checksums match"},
            {"check_id": "code", "status": "WARN",
             "expected": "the recorded code reproduces the artifact",
             "observed": "the rerun matched within a tolerance of 0.5 per cent, which the "
                         "figure's own limitations state"},
            {"check_id": "rounding", "status": "FAIL",
             "expected": "the table's rounding matches the artifact",
             "observed": "11 subjects are not rounded as the artifact rounds them"},
        ],
    }
    r.update(over)
    return r


def main():
    full = {
        "checks": {
            "inputs": "All nine declared inputs are recorded, and all 9 checksums match.",
            "code": "The rerun matched within a tolerance of 0.5 per cent, which the figure's "
                    "own limitations already state.",
            "rounding": "Eleven subjects are not rounded the way the artifact rounds them.",
        },
        "limitations": ["The counts layer was read at only one threshold."],
    }
    expect(f.check_pass(result(), full) == [],
           "a write-up that keeps every number, negation and scope word passes both ways")

    dropped = {"checks": dict(full["checks"], rounding="Eleven subjects are rounded "
                                                       "differently from the artifact."),
               "limitations": full["limitations"]}
    out = f.check_pass(result(), dropped)
    expect(any("negation" in o for o in out),
           f"a dropped negation is caught, because the finding then reads as its opposite: {out}")

    lost_number = {"checks": dict(full["checks"], rounding="Some subjects are not rounded "
                                                           "as the artifact rounds them."),
                   "limitations": full["limitations"]}
    out = f.check_pass(result(), lost_number)
    expect(any("number(s) the result states and the text drops" in o and "11" in o for o in out),
           f"a dropped measurement is caught: {out}")

    invented = {"checks": dict(full["checks"],
                               inputs="All nine declared inputs are recorded, and 9 checksums "
                                      "match across 3 runs."),
                "limitations": full["limitations"]}
    out = f.check_pass(result(), invented)
    expect(any("the text states and the result does not" in o for o in out),
           f"a number the result never held is caught: {out}")

    scope = {"checks": dict(full["checks"], code="The rerun matched the artifact."),
             "limitations": full["limitations"]}
    out = f.check_pass(result(), scope)
    expect(any("scope word" in o for o in out),
           f"dropping the tolerance that bounds a result is caught: {out}")

    status = {"checks": dict(full["checks"], rounding="Eleven subjects are not rounded as the "
                                                      "artifact rounds them, so the check is PASS."),
              "limitations": full["limitations"]}
    out = f.check_pass(result(), status)
    expect(any("names the status PASS" in o for o in out),
           f"a status word that contradicts the check is caught: {out}")

    missing = {"checks": {"inputs": full["checks"]["inputs"]}, "limitations": full["limitations"]}
    out = f.check_pass(result(), missing)
    expect(sum("reaches no reader" in o for o in out) == 2,
           f"a finding written up nowhere is caught, one line per finding: {out}")

    unknown = {"checks": dict(full["checks"], provenance="Something else entirely."),
               "limitations": full["limitations"]}
    out = f.check_pass(result(), unknown)
    expect(any("the result does not hold" in o for o in out),
           f"a write-up of a check the result lacks is caught: {out}")

    neither = {"checks": dict(full["checks"],
                              rounding="Eleven subjects are rounded neither as the artifact "
                                       "rounds them nor as the table claims."),
               "limitations": full["limitations"]}
    expect(f.check_pass(result(), neither) == [],
           "a negation carried by neither and nor is accepted, where a word count would refuse it")

    summary_ok = dict(full, summary="The step's inputs are recorded and 9 checksums match; "
                                    "11 subjects are not rounded as the artifact rounds them, "
                                    "and the rerun matched within 0.5 per cent.")
    expect(f.check_pass(result(), summary_ok) == [],
           "a summary drawn from every check passes")

    summary_bad = dict(full, summary="Everything reproduced and the result is PASS.")
    out = f.check_pass(result(), summary_bad)
    expect(any("names the status PASS" in o for o in out),
           f"a summary claiming a status the result does not carry is caught: {out}")

    # The passage written for a reader who is shown no identifiers: a selection, as the
    # summary is, with the audience rule that it names none of them and names each
    # subject by the name the project stores for it.
    names = {"A014": "Per-library TRB diversity on molecule counts",
             "A020": "Pairwise TRB repertoire overlap between libraries"}
    reader_ok = dict(full, for_readers=(
        "The rounding of the per-library TRB diversity on molecule counts differs from the "
        "artifact for 11 subjects, and the rerun matched within 0.5 per cent."))
    expect(f.check_pass(result(), reader_ok, names) == [],
           f"a reader's passage that adds nothing and names no identifier passes: "
           f"{f.check_pass(result(), reader_ok, names)}")

    reader_id = dict(full, for_readers="A014 is not rounded as the artifact rounds it for 11 subjects.")
    out = f.check_pass(result(), reader_id, names)
    expect(any("shown none" in o for o in out),
           f"an identifier in that passage is caught: {out}")

    reader_other = dict(full, for_readers=(
        "The pairwise TRB repertoire overlap between libraries is not rounded as the "
        "artifact rounds it for 11 subjects."))
    out = f.check_pass(result(), reader_other, names)
    expect(any("A020" in o and "names A020 nowhere" in o for o in out),
           f"a subject the result never names is caught by its stored name: {out}")

    # One stored name on two subjects of different kinds: the figure the result is of and the
    # table it draws. Naming it is a fault only where the result names neither.
    shared = dict(names, F005="Preparation comparison of the parental sample",
                  A010="Preparation comparison of the parental sample")
    f005 = result(subjects=[{"id": "F005", "path": "output/figures/F005/figure.png", "sha256": "ab"}])
    reader_shared = dict(full, for_readers=(
        "The preparation comparison of the parental sample is not rounded as the artifact "
        "rounds it for 11 subjects."))
    out = f.check_pass(f005, reader_shared, shared)
    expect(not any("nowhere" in o for o in out),
           f"a name the result's own subject carries passes although another kind stores it too: {out}")
    out = f.check_pass(result(), reader_shared, shared)
    expect(any("A010" in o and "F005" in o and "none of them" in o for o in out),
           f"the same name is caught where the result names neither subject that carries it: {out}")

    # A stored name holding a scope word: the passage must use the name as stored, so the words
    # inside it are not read as the writer scoping what the result found.
    scoped = {"C005": "Hybrid yields more clonotypes despite fewer reads"}
    # A result holding no scope word of its own, so one in the passage is the writer's unless a
    # stored name put it there. The scope check reads presence over the whole result, so the
    # fixture above, whose limitations say "only", could not tell the two apart.
    c005 = {"status": "WARN",
            "subjects": [{"id": "C005", "path": "output/claims/claims.yaml", "sha256": "ab"}],
            "checks": [{"check_id": "support", "status": "WARN",
                        "expected": "the table supports the claim as stated",
                        "observed": "the table does not support it as stated"}]}
    written_c005 = {"checks": {"support": "The table does not support the claim as stated."}}
    out = f.check_pass(c005, dict(written_c005, for_readers=(
        "Hybrid yields more clonotypes despite fewer reads is not supported as stated.")), scoped)
    expect(not any("scope word" in o for o in out),
           f"a scope word inside a stored name is not read as the writer's own: {out}")
    out = f.check_pass(c005, dict(written_c005, for_readers=(
        "Only part of the claim is not supported as stated.")), scoped)
    expect(any("scope word" in o for o in out),
           f"a scope word the writer added is still caught: {out}")

    reader_number = dict(full, for_readers="The rounding differs for 12 subjects.")
    out = f.check_pass(result(), reader_number, names)
    expect(any("the text states and the result does not" in o for o in out),
           f"a number the result does not state is caught in that passage: {out}")

    reader_status = dict(full, for_readers="Everything checked out and the result is PASS.")
    out = f.check_pass(result(), reader_status, names)
    expect(any("names the status PASS" in o for o in out),
           f"a status the result does not carry is caught in that passage: {out}")

    expect(f.check_pass(result(), dict(full, for_readers=""), names) == [],
           "a file with no reader's passage is read as before")

    print()
    if FAILED:
        print(f"{len(FAILED)} check(s) failed")
        return 1
    print("every check passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
