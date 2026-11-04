#!/usr/bin/env python3
"""Checks of judge_legend() on a figure whose manifest `legend` is one text rather than a
{preamble, panels} block (the Dotti figures; the contract's figure schema does not fix the
shape), and on an entry whose wording changed after it was judged. Run beside
test_rationale_result.py; ends with "N expectation(s) failed"."""
import sys
import tempfile
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "lib"))
from rationale_evidence import judge_legend  # noqa: E402

failed = 0


def expect(cond, what):
    global failed
    print(("ok   " if cond else "FAIL ") + what)
    failed += 0 if cond else 1


class Stub:
    """The parts of a Result judge_legend() reads: subject id, manifest, output folder, checks."""
    def __init__(self, out, legend):
        self.subject_id, self.project_root, self.subject_out = "F01", out, out / "F01"
        self.manifest = {"figure_id": "F01", "legend": legend}
        self.doc = {"checks": [{"catalog_entry": "claims", "status": "PASS", "observed": "read",
                                "description": "read", "evidence": []}]}


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    claims = root / "claims.yaml"
    claims.write_text(yaml.safe_dump({"claims": [{"claim_id": "C001", "evidence": [{"id": "F01"}]}]}))
    text = "Arm X against arm Y. Arm X is higher than arm Y by 2-fold."

    def judged(declared_by=("C001",), entry=text, findings=None):
        """The preamble judged, with the text it was read as holding."""
        if findings is None:
            findings = [{"sentence": "higher than arm Y by 2-fold", "declared_by": list(declared_by),
                         "reading": "a comparison"}]
        return {"preamble": {"text": entry, "findings": findings}}

    res = Stub(root, text)
    raised = None
    try:
        judge_legend(res, judged(declared_by=()), claims)
    except Exception as e:  # noqa: BLE001
        raised = e
    check = res.doc["checks"][0]
    expect(raised is None and check["status"] == "WARN" and "2-fold" in check["observed"],
           f"catches a text legend that stops the script instead of being read as its preamble ({raised!r})")

    res = Stub(root, text)
    judge_legend(res, judged(), claims)
    expect(res.doc["checks"][0]["status"] == "PASS",
           "catches a declared finding in a text legend turned into a WARN")

    res = Stub(root, text)
    try:
        judge_legend(res, {"preamble": {"text": text, "findings": []}, "A": {"text": "x", "findings": []}}, claims)
        refused = False
    except ValueError:
        refused = True
    expect(refused, "catches a reading of panels a text legend does not have")

    # A sentence added to an entry after it was judged: the keys are unchanged, so only the text
    # tells the script that what it judged is no longer what the legend says.
    grown = text + " Arm Z is flat throughout."
    res = Stub(root, grown)
    try:
        judge_legend(res, judged(), claims)
        refused = False
    except ValueError as e:
        refused = "preamble" in str(e)
    expect(refused, "catches a sentence added to a legend entry after the entry was judged")

    res = Stub(root, grown)
    try:
        judge_legend(res, judged(entry=grown), claims)
        reread = res.doc["checks"][0]["status"] == "PASS"
    except ValueError:
        reread = False
    expect(reread, "catches a re-read entry still being refused once its new text is judged")

    # The digest of the entry, whitespace closed up, stands in place of the text.
    import hashlib
    digest = hashlib.sha256(" ".join(text.split()).encode()).hexdigest()
    res = Stub(root, text.replace(". ", ".\n"))
    try:
        judge_legend(res, {"preamble": {"sha256": digest, "findings": []}}, claims)
        by_digest = True
    except ValueError:
        by_digest = False
    expect(by_digest, "catches a digest of the entry, or a rewrapped entry, being refused")

    res = Stub(root, text)
    try:
        judge_legend(res, {"preamble": [{"sentence": "higher than arm Y by 2-fold", "declared_by": ["C001"],
                                         "reading": "a comparison"}]}, claims)
        refused = False
    except ValueError as e:
        refused = "findings alone" in str(e)
    expect(refused, "catches an entry judged as findings alone, with no text to compare")

print(f"\n{failed} expectation(s) failed")
sys.exit(1 if failed else 0)
