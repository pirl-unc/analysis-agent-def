#!/usr/bin/env python3
"""Whether a written-up audit result still says what the result said.

    faithful.py RESULT.yaml WRITTEN.yaml        # every check, both directions
    faithful.py RESULT.yaml WRITTEN.yaml --names names.tsv
    faithful.py RESULT.yaml WRITTEN.yaml --quiet

The communicator composes the prose a reader sees from an auditor's structured
result, and never writes into that result (a check's `expected` is hashed, and a
project's disposition is keyed to that hash, so rewording a question reopens every
finding filed against it: `audit_contract.md`, "The project's dispositions"). So the
written text sits in its own file and this reads the two together.

The comparison runs in both directions, because each catches a different fault:

  result -> text   a measurement, an identifier, a path or a negation dropped on the
                   way out, which reads as a clean result and is the one failure here
                   that misleads rather than merely reads badly.
  text -> result   a number, an identifier or a path that was never in the result,
                   which is a sentence nobody can trace.

Three things are compared per check, and the status words over the whole file:

  numbers       by value, with the words for nought to twenty and the round tens
                read as their digits, so composed prose may spell one out.
  identifiers   the shapes the writing skill's checker knows (`C049`, `COM-L06`,
                `A035`, `D-261`), and paths, which are tokens holding a slash.
  wording that  a negation on either side requires one on the other, and so does a
  changes what  scope word (`only`, `except`, `within`, `at most`). Presence, not a
  a fact means  count: prose composed from a field says "neither recorded nor cited"
                where the field said "not recorded and not cited", and a count would
                fail that honest sentence while presence holds the inversion.

A summary is read one way only, for what it adds: a summary that leaves a check out is
doing its job, while one that states a number no check holds is untraceable.

`for_readers`, the passage written for a reader who is shown no identifiers, is read the
same way and against three rules of its own: it names no identifier at all, every number
it states is one the result states, and every subject name in it belongs to a subject the
result names. The names come from `--names`, the `kind<TAB>id<TAB>name` rows
`subject_names.py` writes from the project, so the passage cannot attribute a finding to
another figure by calling it something the record never pointed at. Two subjects of
different kinds may be stored under one name, a figure and the table it draws among them,
so a name is a fault only where the result names none of the subjects that carry it. The
stored names are taken out of the passage before it is read for negations, scope words,
numbers and identifiers it adds, because the passage is required to use them as stored and
their wording is the project's. Without `--names` the passage is still read for what it
adds; the names it uses are neither checked nor taken out, and the run says so.

It also refuses an incomplete pass: a check whose status is not PASS and has no
written text at all, and a written entry naming a check the result does not hold.
"""
import argparse
import pathlib
import re
import sys

import yaml

STATUSES = ("NOT_APPLICABLE", "NOT_RUN", "PASS", "WARN", "FAIL")

# A negation on one side needs one on the other, whichever word carries it.
NEGATIONS = ("not", "no", "never", "cannot", "neither", "nor", "without",
             "none", "fails", "failed", "failing", "missing", "absent", "lacks",
             "lacking", "unable", "nothing")
# Words that bound what a fact covers. Dropping one widens the claim.
SCOPES = ("only", "except", "within", "at most", "at least", "fewer", "more",
          "up to", "partly", "some", "one of", "two of")

WORD_NUMBERS = {
    "nought": 0, "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
    "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11,
    "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15, "sixteen": 16,
    "seventeen": 17, "eighteen": 18, "nineteen": 19, "twenty": 20, "thirty": 30,
    "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70, "eighty": 80,
    "ninety": 90, "hundred": 100, "thousand": 1000,
}

ID = re.compile(r"""(?<![A-Za-z0-9_./-])(
      [A-Z]{2,6}-[A-Z]{0,2}\d{1,4}
    | [A-Z]-\d{1,4}
    | [A-Z]\d{1,4}[a-z]?
    )(?![A-Za-z0-9_/-])""", re.X)
PATH = re.compile(r"[A-Za-z0-9_.-]*/[A-Za-z0-9_./-]+")
NUMBER = re.compile(r"(?<![A-Za-z0-9_.-])\d+(?:\.\d+)?(?![A-Za-z0-9_.-])")


def numbers(text: str) -> set:
    """Every number the text states, by value, with a spelled-out number read as one."""
    bare = PATH.sub(" ", ID.sub(" ", text))
    out = {float(m) for m in NUMBER.findall(bare)}
    for word, value in WORD_NUMBERS.items():
        if re.search(rf"\b{word}\b", bare, re.I):
            out.add(float(value))
    return out


def ids(text: str) -> set:
    return set(ID.findall(PATH.sub(" ", text)))


def paths(text: str) -> set:
    return set(PATH.findall(text))


def has_any(text: str, words) -> bool:
    low = text.lower()
    return any(re.search(rf"(?<![a-z]){re.escape(w)}(?![a-z])", low) for w in words)


def statuses_in(text: str) -> set:
    return {s for s in STATUSES if re.search(rf"\b{s}\b", text)}


def read_names(path: pathlib.Path) -> dict:
    """{id: name} from `kind<TAB>id<TAB>name` rows, the shape subject_names.py writes."""
    out = {}
    for line in path.read_text(errors="replace").splitlines():
        parts = [p.strip() for p in line.split("\t")]
        if len(parts) >= 3 and parts[1] and parts[2]:
            out[parts[1]] = parts[2]
    return out


def without_names(text: str, names: dict | None) -> str:
    """The text with every stored name taken out, longest first.

    The reader's passage has to name each subject by the name the project stores for it, so a
    word inside one of those names is the project's wording and not the writer's: a claim stored
    as "Hybrid yields more clonotypes despite fewer reads" carries two scope words that the
    result behind it need not hold.
    """
    for name in sorted({n for n in (names or {}).values() if n}, key=len, reverse=True):
        text = re.sub(re.escape(name), " ", text, flags=re.I)
    return text


def ids_by_name(names: dict) -> dict:
    """{lowered name: (name as stored, [ids carrying it])}: one stored name may belong to
    subjects of two kinds, such as a figure and the table it draws."""
    out = {}
    for sid, name in names.items():
        out.setdefault(name.lower(), (name, []))[1].append(sid)
    return out


def reader_pass(result: dict, written: dict, names: dict | None) -> list:
    """Every fault in the passage written for a reader who is shown no identifiers.

    It is a selection of what the result holds, as the summary is, so nothing it leaves
    out is a fault and everything it adds is. The identifiers are the audience rule: a
    deck for collaborators carries none, so the passage names each subject by the name
    the project stores for it, and a name it uses has to be the name of a subject the
    result names.
    """
    text = str(written.get("for_readers") or "")
    if not text:
        return []
    checks = result.get("checks") or []
    whole = " ".join([source_of(c) for c in checks]
                     + [str(x) for x in (result.get("limitations") or [])])
    out = compare("for_readers", whole, without_names(text, names), None, both=False)
    named = ids(text)
    if named:
        out.append(f"for_readers: it names the identifier(s) {', '.join(sorted(named))}, "
                   f"and the reader it is written for is shown none")
    if names:
        held = ids(whole) | {str((s or {}).get("id")) for s in result.get("subjects") or []}
        low = text.lower()
        for key, (name, sids) in ids_by_name(names).items():
            # A name two subjects share is a fault only where the result names neither of them.
            if key in low and not (set(sids) & held):
                if len(sids) == 1:
                    out.append(f"for_readers: it names {name!r}, which is {sids[0]}, and the result "
                               f"names {sids[0]} nowhere")
                else:
                    which = " and ".join([", ".join(sids[:-1]), sids[-1]])
                    out.append(f"for_readers: it names {name!r}, which is {which}, and the result "
                               f"names none of them")
    status = str(result.get("status") or "")
    wrong = statuses_in(text) - ({status} if status else set())
    if wrong:
        out.append(f"for_readers: it names the status {', '.join(sorted(wrong))} where the "
                   f"result is {status}")
    return out


def source_of(check: dict) -> str:
    """The fields of a check the written prose is composed from."""
    return " ".join(str(check.get(k) or "") for k in ("expected", "observed", "description"))


def compare(where: str, source: str, text: str, status: str | None, both: bool = True) -> list:
    """Disagreements between a source field and the text written from it.

    `both` is false where the text is a selection rather than a rendering of the whole
    source, which is the summary: a summary that leaves a check out is doing its job, so
    only what it adds is a fault.
    """
    out = []
    for name, f in (("number", numbers), ("identifier", ids), ("path", paths)):
        lost = f(source) - f(text)
        added = f(text) - f(source)
        if lost and both:
            out.append(f"{where}: {name}(s) the result states and the text drops: "
                       f"{', '.join(sorted(str(x) for x in lost))}")
        if added:
            out.append(f"{where}: {name}(s) the text states and the result does not: "
                       f"{', '.join(sorted(str(x) for x in added))}")
    for name, words in (("negation", NEGATIONS), ("scope word", SCOPES)):
        if both and has_any(source, words) and not has_any(text, words):
            out.append(f"{where}: the result carries a {name} and the text carries none, "
                       f"so the text may say the opposite of what was found")
        if has_any(text, words) and not has_any(source, words):
            out.append(f"{where}: the text carries a {name} the result does not")
    if status:
        wrong = statuses_in(text) - {status}
        if wrong:
            out.append(f"{where}: the text names the status {', '.join(sorted(wrong))} "
                       f"where the check is {status}")
    return out


def check_pass(result: dict, written: dict, names: dict | None = None) -> list:
    """Every disagreement between a result and its written-up text."""
    out = []
    checks = {str(c.get("check_id")): c for c in result.get("checks") or []}
    texts = written.get("checks") or {}
    for cid, text in texts.items():
        if cid not in checks:
            out.append(f"check {cid}: the text writes up a check the result does not hold")
    for cid, check in checks.items():
        status = str(check.get("status") or "")
        text = str(texts.get(cid) or "")
        if not text:
            if status and status != "PASS":
                out.append(f"check {cid}: its status is {status} and the text writes it up "
                           f"nowhere, so a finding reaches no reader")
            continue
        out += compare(f"check {cid}", source_of(check), text, status or None)
    lim_src = " ".join(str(x) for x in (result.get("limitations") or []))
    lim_txt = " ".join(str(x) for x in (written.get("limitations") or []))
    if lim_src or lim_txt:
        out += compare("limitations", lim_src, lim_txt, None)
    summary = str(written.get("summary") or "")
    if summary:
        whole = " ".join([source_of(c) for c in checks.values()] + [lim_src])
        out += compare("summary", whole, summary, None, both=False)
        wrong = statuses_in(summary) - ({str(result.get("status"))} if result.get("status") else set())
        if wrong:
            out.append(f"summary: it names the status {', '.join(sorted(wrong))} where the "
                       f"result is {result.get('status')}")
    out += reader_pass(result, written, names)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("result", type=pathlib.Path)
    ap.add_argument("written", type=pathlib.Path)
    ap.add_argument("--names", type=pathlib.Path,
                    help="kind<TAB>id<TAB>name rows (subject_names.py), for the passage "
                         "written for a reader who is shown no identifiers")
    ap.add_argument("--quiet", action="store_true", help="print the count only")
    a = ap.parse_args(argv)
    result = yaml.safe_load(a.result.read_text(errors="replace")) or {}
    written = yaml.safe_load(a.written.read_text(errors="replace")) or {}
    names = read_names(a.names) if a.names else None
    found = check_pass(result, written, names)
    if written.get("for_readers") and not names and not a.quiet:
        print(f"{a.written}: the reader's passage was read for what it adds; give --names "
              f"to hold the names in it to the project's own")
    if a.quiet:
        print(f"{len(found)} disagreement(s)")
    elif found:
        print(f"{a.written}: {len(found)} place(s) the text and the result disagree")
        for f in found:
            print(f"  {f}")
    else:
        print(f"{a.written}: the text states what the result states, both ways")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
