#!/usr/bin/env python3
"""Evidence tables a rationale verification script writes beside its result.

The audit reads text: a subject's README sections, its manifest's `operation` block,
and the works its citations name. These helpers turn that reading into the small
tables a result cites under `<ID>/verification/`, so a reader can see what the
auditor saw without opening the subject.

    from rationale_evidence import readme_sections, write_declarations, write_tsv
    secs = readme_sections(subject_dir / "README.md")     # {"Why it was done": "...", ...}
    write_declarations(subject_dir, out_dir, doi_table)   # declarations.tsv, citations.tsv
    write_tsv(out_dir / "groups.tsv", ["arm", "readme", "design"], rows)
"""
import csv
import hashlib
import re
from pathlib import Path

import yaml

from rationale_result import workspace_dir

ARTIFACT_SECTIONS = ["Scientific purpose", "Why it was done", "Method status", "Assumptions and limitations"]
FIGURE_SECTIONS = ["Scientific question", "Limitations"]


def readme_sections(readme_path):
    """The README's `##` sections as {heading: body text}. A subject with no README has
    no sections, so a missing file is {} rather than an error (the contract's own
    subject_identity treats an absent README as empty)."""
    p = Path(readme_path)
    if not p.exists():
        return {}
    text = p.read_text()
    out, name, buf = {}, None, []
    for line in text.splitlines():
        m = re.match(r"^##+\s+(.+?)\s*$", line)
        if m:
            if name is not None:
                out[name] = "\n".join(buf).strip()
            name, buf = m.group(1).strip(), []
        else:
            buf.append(line)
    if name is not None:
        out[name] = "\n".join(buf).strip()
    return out


def write_tsv(path, header, rows):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="") as f:
        w = csv.writer(f, delimiter="\t")
        w.writerow(header)
        for r in rows:
            w.writerow(list(r))
    return path


def read_tsv(path):
    with open(path) as f:
        return list(csv.DictReader(f, delimiter="\t"))


def write_declarations(subject_dir, out_dir, doi_table=None):
    """Write `declarations.tsv` (method status, rationale length, which README sections
    exist and how long they are) and `citations.tsv` (each citation with its DOI, PMID
    or URL and, when `doi_table` maps a DOI to a resolved title, that title).
    Returns (declarations rows, citation rows)."""
    subject_dir, out_dir = Path(subject_dir), Path(out_dir)
    manifest = yaml.safe_load((subject_dir / "manifest.yaml").read_text()) or {}
    kind = "figure" if "figure_id" in manifest else "artifact"
    op = manifest.get("operation") or {}
    secs = readme_sections(subject_dir / "README.md")
    want = FIGURE_SECTIONS if kind == "figure" else ARTIFACT_SECTIONS
    rows = [("kind", kind),
            ("method_status", op.get("method_status", "") if kind == "artifact" else "figure"),
            ("rationale_chars", len((op.get("rationale") or "").strip())),
            ("declared_steps", len(op.get("steps") or []) if kind == "artifact"
             else len(manifest.get("filters") or []) + len(manifest.get("transforms") or []))]
    for s in want:
        rows.append((f"section:{s}", len(secs[s]) if s in secs else "missing"))
    write_tsv(out_dir / "declarations.tsv", ["field", "value"], rows)
    cites = []
    for c in op.get("citations") or []:
        key = c.get("doi") or c.get("pmid") or c.get("url") or ""
        resolved = (doi_table or {}).get(c.get("doi") or "", "")
        cites.append((c.get("id", ""), key, resolved, (c.get("citation") or "").replace("\n", " ")))
    write_tsv(out_dir / "citations.tsv", ["id", "doi_pmid_url", "resolved_title", "citation"], cites)
    return rows, cites


def fit_violates_assumption(subject_dir, parameter, forbidden, assumption_contains):
    """True, detail when the manifest's `operation.parameters[parameter]` is one of
    `forbidden` while one of the artifact's own stated assumptions (the manifest's
    `assumptions`, or the README's "Assumptions and limitations" where the manifest
    has none) contains `assumption_contains`: the declared method is run under a
    grouping or parameter that the artifact's own assumption forbids, so the method
    does not fit regardless of what the check's own claim says (D-66). detail is ""
    when there is no violation."""
    subject_dir = Path(subject_dir)
    manifest = yaml.safe_load((subject_dir / "manifest.yaml").read_text()) or {}
    value = ((manifest.get("operation") or {}).get("parameters") or {}).get(parameter)
    assumptions = "\n".join(manifest.get("assumptions") or [])
    if not assumptions:
        assumptions = readme_sections(subject_dir / "README.md").get("Assumptions and limitations", "")
    if value not in forbidden or assumption_contains.lower() not in assumptions.lower():
        return False, ""
    return True, (f"parameter '{parameter}' = {value!r} contradicts the artifact's own assumption "
                  f"containing {assumption_contains!r}: \"{assumptions.strip()}\"")


def squash(text):
    """Text with every run of whitespace, line breaks included, as one space: a README or
    claim hard-wrapped at another column still contains the same sentence."""
    return " ".join(str(text).split())


# A quoted passage shorter than this is a term or a value, not a sentence a check rests on.
QUOTE_MIN = 12
# A single-quoted passage: an opening quote not inside a word, then text in which an
# apostrophe may stand inside a word ("fgsea's"), up to a quote not followed by a letter.
_SINGLE = re.compile(r"(?<![\w'])'((?:[^'\n]|'(?=\w))+?)'(?![\w])")
_DOUBLE = re.compile(r'(?<![\w"])"([^"\n]+?)"(?![\w])')


def quoted_passages(text, double=False):
    """The single-quoted passages of `text` (and double-quoted ones when `double`), at
    least QUOTE_MIN characters, squashed, in order of appearance and without repeats."""
    found = [(m.start(), m.group(1)) for m in _SINGLE.finditer(str(text))]
    if double:
        found += [(m.start(), m.group(1)) for m in _DOUBLE.finditer(str(text))]
    out = []
    for _, p in sorted(found):
        p = squash(p)
        if len(p) >= QUOTE_MIN and p not in out:
            out.append(p)
    return out


def _strings(node):
    """Every string scalar of a parsed YAML document, in document order."""
    if isinstance(node, dict):
        for k, v in node.items():
            yield from _strings(k)
            yield from _strings(v)
    elif isinstance(node, list):
        for v in node:
            yield from _strings(v)
    elif node is not None and not isinstance(node, bool):
        yield str(node)


def _yaml_text(path):
    """A YAML file's raw text and its string scalars, squashed, so a passage quoted from a
    folded or quoted scalar is found however the file wraps or escapes it."""
    raw = Path(path).read_text()
    try:
        values = " | ".join(squash(s) for s in _strings(yaml.safe_load(raw)))
    except yaml.YAMLError:
        values = ""
    return _plain(raw) + " | " + _plain(values)


def subject_texts(project_root, subject_dir):
    """{source: text, squashed and without Markdown marks (`_plain()`)} a check on the subject may quote: its README and manifest,
    the claims file, and the design documents (`docs/*.md`), relative to the workspace."""
    ws = workspace_dir(project_root)
    subject_dir = Path(subject_dir)
    rel = subject_dir.relative_to(ws)
    out = {f"{rel}/manifest.yaml": _yaml_text(subject_dir / "manifest.yaml")}
    readme = subject_dir / "README.md"
    if readme.exists():                       # a subject may have only a manifest (no README)
        out[f"{rel}/README.md"] = _plain(readme.read_text())
    claims = ws / "claims" / "claims.yaml"
    if claims.exists():
        out["claims/claims.yaml"] = _yaml_text(claims)
    for doc in sorted((ws / "docs").glob("*.md")):
        out[f"docs/{doc.name}"] = _plain(doc.read_text())
    return out


def project_texts(project_root):
    """{source: squashed text} for every subject's README and manifest, the claims file and
    the design documents: everything a verification script's observation may quote from
    the project as it is now."""
    ws = workspace_dir(project_root)
    out = {}
    for sub in ("artifacts", "figures"):
        for d in sorted((ws / sub).glob("*_*")):
            if (d / "README.md").is_file() and (d / "manifest.yaml").is_file():
                out.update(subject_texts(project_root, d))
    return out


def _plain(text):
    """Text without Markdown code and emphasis marks, which a quotation may drop."""
    return squash(str(text).replace("`", "").replace("**", ""))


def find_quote(passage, texts):
    """The first source in `texts` holding `passage`, or None. A YAML-escaped '' counts as
    ', Markdown backticks and bold marks are ignored, and a passage elided with "..." is
    found when each part of at least QUOTE_MIN characters is in the same source. `texts`
    is as subject_texts() gives it, already without Markdown marks."""
    parts = [p.strip() for p in re.split(r"\.\.\.|…", _plain(passage))]
    parts = [p for p in parts if len(p) >= QUOTE_MIN] or [_plain(passage)]
    for source, text in texts.items():
        if all(p in text or p.replace("'", "''") in text for p in parts):
            return source
    return None


def stale_quotes(observations, texts, exempt=()):
    """The single-quoted passages of `observations` (a list of texts) that no source in
    `texts` holds and that `exempt` does not list: quotations of wording the project no
    longer has."""
    exempt = {squash(e) for e in exempt}
    out = []
    for obs in observations:
        for p in quoted_passages(obs):
            if p not in exempt and p not in out and find_quote(p, texts) is None:
                out.append(p)
    return out


def assert_quotes(project_root, observations, exempt=()):
    """Stop, naming each one, when an observation quotes a passage the project's current
    text no longer holds (`stale_quotes()` against `project_texts()`). A verification script
    calls it before it writes anything, so a wording pass cannot leave a result quoting
    words that are gone."""
    stale = stale_quotes(observations, project_texts(project_root), exempt)
    if stale:
        raise ValueError(f"{len(stale)} quoted passage(s) are not in the project's current README, manifest, "
                         "claims or docs; re-read the subject and update the observation, or list a deliberate "
                         "quotation of other text under quotes_not_in_text: "
                         + "; ".join(repr(s) for s in stale))


def undeclared_findings(subject_dir, subject_id, claims_path, candidates):
    """From `candidates` ({"sentence", "section"}), the finding sentences you judged, on
    reading the subject's README, to state a result about the biology rather than the
    artifact's own construction, return those that no claim declares: a claim in
    `claims_path` whose evidence names `subject_id`, and whose `statement` or `stated_in`
    contains the sentence (D-70). Raises if a candidate sentence is not found verbatim in
    the README's own section, so the caller quotes text that is there. Both
    comparisons ignore how the text is wrapped (`squash()`)."""
    subject_dir = Path(subject_dir)
    secs = readme_sections(subject_dir / "README.md")
    claims = yaml.safe_load(Path(claims_path).read_text()).get("claims") or []
    citing = [c for c in claims if any(e.get("id") == subject_id for e in c.get("evidence") or [])]
    declared_text = squash(" ".join((c.get("statement") or "") + " " + " ".join(c.get("stated_in") or [])
                              for c in citing))
    out = []
    for cand in candidates:
        sentence, section = cand["sentence"], cand.get("section", "")
        if squash(sentence) not in squash(secs.get(section, "")):
            raise ValueError(f"candidate finding sentence not found in README section {section!r}: {sentence!r}")
        if squash(sentence) not in declared_text:
            out.append(cand)
    return out


def claims_naming(claims, subject_id):
    """{claim_id: [top-level fields]} for every claim that names `subject_id` in its text
    but does not list it in its evidence. From contract 0.1.46 to 0.1.52 these were part
    of the `claims` identity component; from 0.1.53 that component is evidence-only
    (D-184) and this is the only place such a claim is found, so the `claims` check can
    say what it reads off the subject. The word boundary is the contract tool's, so A14
    is not found inside A14c."""
    named = re.compile(rf"\b{re.escape(subject_id)}\b")
    out = {}
    for c in claims:
        if any((e or {}).get("id") == subject_id for e in c.get("evidence") or []):
            continue
        fields = [k for k, v in c.items() if k != "claim_id"
                  and named.search(yaml.safe_dump(v, sort_keys=True, allow_unicode=True))]
        if fields:
            out[c["claim_id"]] = fields
    return out


def judge_claims_naming(res, judged, claims_path=None):
    """Record in the result's `claims` check the claims that name the subject in their
    text without citing it (`claims_naming()`), with your reading of each.

    `judged` is {claim_id: {"quote": a passage of the claim that names the subject,
    "takes": what the claim takes from the subject, "within_purpose": True or False,
    "reading": why, and optionally "rests_on": True when the claim rests on the subject,
    that is takes a value or statistic from it}}; pass {} when you expect none. Raises
    unless the claims found are exactly the ones judged and each quote is in its claim,
    so a claim added or reworded since the script was written stops the script. Writes
    `verification/claims_named_in_text.tsv`, appends the reading to the check's
    observation, and turns a PASS to WARN, cause declaration, for a claim that takes
    from the subject something its stated purpose does not cover (RAT-M18) and for a
    claim that rests on the subject without listing it in its evidence, which
    claims_contract.md ("What a claim concerns") requires it to do, which goes on the
    `claim-evidence` check rather than on `claims`, so that check has to be recorded before
    this is called; it never lowers a status. Call it after both checks and before
    `write()`."""
    sid = res.subject_id
    claims_path = Path(claims_path or workspace_dir(res.project_root) / "claims" / "claims.yaml")
    claims = yaml.safe_load(claims_path.read_text()).get("claims") or []
    found = claims_naming(claims, sid)
    if set(found) != set(judged):
        raise ValueError(f"{sid}: claims naming it in text without citing it are {sorted(found)}, "
                         f"judged {sorted(judged)}; re-read them")
    by_id = {c["claim_id"]: c for c in claims}
    rows, parts, outside, uncited = [], [], [], []
    for cid in sorted(judged):
        j = judged[cid]
        text = squash(" ".join(yaml.safe_dump(by_id[cid][f], sort_keys=True, allow_unicode=True, width=10**6)
                               for f in found[cid]))
        if squash(j["quote"]) not in text and squash(j["quote"]).replace("'", "''") not in text:
            raise ValueError(f"{sid}: quote not found in {cid} ({', '.join(found[cid])}): {j['quote']!r}")
        rows.append([cid, by_id[cid].get("importance", ""), ",".join(found[cid]), squash(j["quote"]),
                     j["takes"], str(bool(j["within_purpose"])), j["reading"]])
        parts.append(f"{cid} ({', '.join(found[cid])}): '{squash(j['quote'])}'; it takes {j['takes']}; "
                     f"{'within' if j['within_purpose'] else 'outside'} the subject's stated purpose: {j['reading']}")
        if not j["within_purpose"]:
            outside.append(cid)
        if j.get("rests_on"):
            uncited.append(cid)
    if rows:
        write_tsv(res.subject_out / "verification" / "claims_named_in_text.tsv",
                  ["claim_id", "importance", "fields naming the subject", "quote", "what it takes",
                   "within stated purpose", "reading"], rows)
    check = next(c for c in res.doc["checks"] if c["catalog_entry"] == "claims")
    # A claim that rests on the subject without listing it has its own catalog entry,
    # `claim-evidence`; the `claims` check asks the opposite direction, so that reading goes
    # on that check and not on this one.
    rests = next((c for c in res.doc["checks"] if c["catalog_entry"] == "claim-evidence"), None)
    if uncited and rests is None:
        raise ValueError(f"{sid}: {', '.join(uncited)} rest(s) on the subject without listing it in "
                         "evidence, which is the `claim-evidence` check's question; record that check "
                         "before calling this, since the reading belongs on it and not on `claims`")
    if parts:
        note = (f" Claims that name {sid} in their text without listing it in their evidence "
                f"(verification/claims_named_in_text.tsv): "
                + " ".join(parts) + ".")
    else:
        note = f" No claim names {sid} in its text without listing it in its evidence."
    if outside:
        note += (f" {', '.join(outside)} take{'s' if len(outside) == 1 else ''} from {sid} something its stated "
                 "purpose does not cover (RAT-M18).")
        if check["status"] == "PASS":
            check["status"], check["cause"] = "WARN", "declaration"
    if uncited:
        rests_note = (f" {', '.join(uncited)} rest{'s' if len(uncited) == 1 else ''} on {sid} without listing it "
                      "in its evidence, which claims_contract.md asks of a claim that rests on a subject "
                      "('A claim that rests on a subject therefore names it in `evidence`').")
        if rests["status"] == "PASS":
            rests["status"], rests["cause"] = "WARN", "declaration"
    def ended(text):
        text = text.rstrip()
        return text if text.endswith((".", "!", "?")) else text + "."
    check["observed"] = ended(check["observed"]) + note
    check["description"] = ended(check["description"]) + note
    if parts and "verification/claims_named_in_text.tsv" not in check["evidence"]:
        check["evidence"].append("verification/claims_named_in_text.tsv")
    if uncited:
        rests["observed"] = ended(rests["observed"]) + rests_note
        rests["description"] = ended(rests["description"]) + rests_note
        if "verification/claims_named_in_text.tsv" not in rests["evidence"]:
            rests["evidence"].append("verification/claims_named_in_text.tsv")
    return outside + [c for c in uncited if c not in outside]


def judge_added_citations(res, judged, claims_path=None):
    """Record in the result's `claims` check the claims that now list the subject in their
    evidence but that the check's own reading was written before (an evidence entry added
    to a claim after the script was written), with your reading of each.

    `judged` is {claim_id: {"quote": a passage of the claim's evidence locator for this
    subject, "takes": what the claim takes from the subject, "within_purpose": True or
    False, "reading": why}}. Raises unless each claim lists the subject in its evidence,
    each quote is in that entry's locator, and every `characterization/...` file the
    locator names is in the subject directory, so a locator reworded since the script was
    written stops the script. Writes `verification/claims_citing_added.tsv`, appends the
    reading to the check's observation, and turns a PASS to WARN, cause declaration, for a
    claim that takes from the subject something its stated purpose does not cover
    (RAT-M18); it never lowers a status. Call it after the `claims` check and before
    `write()`."""
    sid = res.subject_id
    claims_path = Path(claims_path or workspace_dir(res.project_root) / "claims" / "claims.yaml")
    by_id = {c["claim_id"]: c for c in yaml.safe_load(claims_path.read_text()).get("claims") or []}
    rows, parts, outside = [], [], []
    for cid in sorted(judged):
        j = judged[cid]
        entries = [e for e in (by_id.get(cid) or {}).get("evidence") or [] if (e or {}).get("id") == sid]
        if not entries:
            raise ValueError(f"{sid}: {cid} does not list {sid} in its evidence")
        locator = squash(" ".join(str(e.get("locator") or "") for e in entries))
        if squash(j["quote"]) not in locator:
            raise ValueError(f"{sid}: quote not found in {cid}'s locator for {sid}: {j['quote']!r} (locator: {locator!r})")
        missing = [f for f in re.findall(r"characterization/[\w.\-]+\.(?:tsv|csv|txt)", locator)
                   if not (res.subject_dir / f).exists()]
        if missing:
            raise ValueError(f"{sid}: {cid}'s locator names files {sid} does not ship: {missing}")
        roles = ",".join(sorted({e.get("role", "") for e in entries}))
        rows.append([cid, by_id[cid].get("importance", ""), by_id[cid].get("kind", ""), roles, locator,
                     j["takes"], str(bool(j["within_purpose"])), j["reading"]])
        parts.append(f"{cid} ({by_id[cid].get('kind', '')}, role {roles}; locator '{squash(j['quote'])}'): "
                     f"it takes {j['takes']}; {'within' if j['within_purpose'] else 'outside'} the subject's "
                     f"stated purpose: {j['reading']}")
        if not j["within_purpose"]:
            outside.append(cid)
    check = next(c for c in res.doc["checks"] if c["catalog_entry"] == "claims")
    if not parts:
        return outside
    write_tsv(res.subject_out / "verification" / "claims_citing_added.tsv",
              ["claim_id", "importance", "kind", "role", "locator", "what it takes", "within stated purpose",
               "reading"], rows)
    note = (f" Claims that list {sid} in their evidence since an entry was added to them "
            f"(verification/claims_citing_added.tsv): " + " ".join(p.rstrip(".") + "." for p in parts))
    if outside:
        note += (f" {', '.join(outside)} take{'s' if len(outside) == 1 else ''} from {sid} something its stated "
                 "purpose does not cover (RAT-M18).")
        if check["status"] == "PASS":
            check["status"], check["cause"] = "WARN", "declaration"
    def ended(text):
        text = text.rstrip()
        return text if text.endswith((".", "!", "?")) else text + "."
    check["observed"] = ended(check["observed"]) + note
    check["description"] = ended(check["description"]) + note
    if "verification/claims_citing_added.tsv" not in check["evidence"]:
        check["evidence"].append("verification/claims_citing_added.tsv")
    return outside


def _entries(keys):
    """'entry A' or 'entries A and B', for a message about legend entries."""
    ks = sorted(keys)
    return ("entry " if len(ks) == 1 else "entries ") + (ks[0] if len(ks) == 1
                                                         else ", ".join(ks[:-1]) + " and " + ks[-1])


def _as_judged(judged_entry, text):
    """Is a legend entry still the text that was judged? Whitespace is closed up on both sides,
    because a legend rewrapped at another column says the same thing."""
    if "text" in judged_entry:
        return squash(judged_entry["text"]) == squash(text)
    return hashlib.sha256(squash(text).encode()).hexdigest() == str(judged_entry["sha256"]).lower()


def judge_legend(res, judged, claims_path=None):
    """Record in the result's `claims` check your reading of the figure's `legend` block
    (the manifest's preamble and one entry per panel ID, which the README renders, D-207)
    for findings the README states (D-70).

    `judged` is {key: {"text": the entry as you read it, "findings": [finding, ...]}} with one
    key for every legend entry, "preamble" and each panel ID, and an empty findings list for an
    entry you read as stating no finding. A finding is {"sentence": text of that entry,
    "declared_by": [claim IDs], "reading": why}. `"sha256"` may stand in place of `"text"`,
    holding the digest of the entry with its whitespace closed up. Raises unless the keys are
    exactly the legend's, each entry's text is the text judged here, and each sentence is in its
    entry, so an entry whose wording changed after it was judged stops the script rather than
    passing on a reading of the text it used to hold. A finding declared by no claim, or
    only by claims that do not list the figure in their evidence, turns a PASS to WARN,
    cause declaration, quoting the sentence (RAT-M19); it never lowers a status. Writes
    `verification/legend_findings.tsv`. Call it after the `claims` check and before
    `write()`."""
    sid = res.subject_id
    legend = res.manifest.get("legend") or {}
    if isinstance(legend, str):   # a legend written as one text, with no panels: its only entry is the preamble
        legend = {"preamble": legend}
    entries = dict(legend.get("panels") or {})
    if legend.get("preamble"):
        entries["preamble"] = legend["preamble"]
    if set(judged) != set(entries):
        raise ValueError(f"{sid}: legend entries are {sorted(entries)}, judged {sorted(judged)}; re-read the legend")
    bare = [k for k, v in judged.items() if not isinstance(v, dict) or not ({"text", "sha256"} & set(v))]
    if bare:
        raise ValueError(f"{sid}: legend {_entries(bare)} judged as findings alone. Judge each entry as "
                         "{'text': the entry as you read it, 'findings': [...]}, so an entry edited after it "
                         "was judged stops this script instead of passing on the old wording")
    changed = [k for k in sorted(entries) if not _as_judged(judged[k], entries[k])]
    if changed:
        raise ValueError(f"{sid}: legend {_entries(changed)} no longer hold the text judged here; read "
                         f"{'it' if len(changed) == 1 else 'them'} again and write what the legend now states")
    claims_path = Path(claims_path or workspace_dir(res.project_root) / "claims" / "claims.yaml")
    by_id = {c["claim_id"]: c for c in yaml.safe_load(claims_path.read_text()).get("claims") or []}
    rows, parts, undeclared = [], [], []
    for key in sorted(entries, key=lambda k: (k != "preamble", k)):
        for f in judged[key].get("findings") or []:
            if squash(f["sentence"]) not in squash(entries[key]):
                raise ValueError(f"{sid}: sentence not in legend entry {key}: {f['sentence']!r}")
            citing = [c for c in f.get("declared_by") or []
                      if any((e or {}).get("id") == sid for e in (by_id.get(c) or {}).get("evidence") or [])]
            if not citing:
                undeclared.append(f"{key}: '{squash(f['sentence'])}'")
            rows.append([key, squash(f["sentence"]), ",".join(f.get("declared_by") or []), ",".join(citing),
                         f["reading"]])
            parts.append(f"{key} '{squash(f['sentence'])}' ({'declared by ' + ', '.join(citing) if citing else 'declared by no claim citing ' + sid}: {f['reading'].rstrip('.')})")
    write_tsv(res.subject_out / "verification" / "legend_findings.tsv",
              ["legend entry", "sentence", "claims named", "claims citing the subject", "reading"], rows)
    check = next(c for c in res.doc["checks"] if c["catalog_entry"] == "claims")
    if parts:
        note = (f" The manifest's legend block ({len(entries)} entries, rendered in the README's 'Legend'; "
                f"verification/legend_findings.tsv) states these findings: " + "; ".join(parts) + ".")
    else:
        note = (f" The manifest's legend block ({len(entries)} entries, rendered in the README's 'Legend') was read "
                "entry by entry; it states no finding about the biology, only what is drawn and how.")
    if undeclared:
        note += (" A legend finding no claim citing " + sid + " declares (RAT-M19): " + "; ".join(undeclared) + ".")
        if check["status"] == "PASS":
            check["status"], check["cause"] = "WARN", "declaration"
    def ended(text):
        text = text.rstrip()
        return text if text.endswith((".", "!", "?")) else text + "."
    check["observed"] = ended(check["observed"]) + note
    check["description"] = ended(check["description"]) + note
    if "verification/legend_findings.tsv" not in check["evidence"]:
        check["evidence"].append("verification/legend_findings.tsv")
    return undeclared


def stored_precision(value):
    """(decimal places, significant digits) of a number as a table stores it, or None
    for NA, TRUE/FALSE and text. Trailing zeros a writer drops do not count."""
    from decimal import Decimal, InvalidOperation
    v = str(value).strip()
    if v in ("", "NA", "NaN", "Inf", "-Inf", "TRUE", "FALSE"):
        return None
    try:
        t = Decimal(v).normalize().as_tuple()
    except InvalidOperation:
        return None
    if not isinstance(t.exponent, int):
        return None
    digits = len(t.digits) if any(t.digits) else 1
    return max(0, -t.exponent), digits


def rounding_vs_tables(subject_dir, spec, out_path):
    """Compare each declared rounding with what the stored table holds.

    `spec` is a list of (table, columns, rule, n, declared): `table` a TSV path relative to
    the subject directory, `columns` the columns the declaration names, `rule` "decimals"
    or "significant", `n` the declared count, `declared` the sentence quoted. A column
    holds its declaration when no stored value carries more than `n` decimal places (or
    significant digits). Writes one row per column to `out_path` and returns
    (rows, mismatches), each mismatch a one-line description with the offending value."""
    subject_dir = Path(subject_dir)
    rows, bad = [], []
    for table, columns, rule, n, declared in spec:
        data = read_tsv(subject_dir / table)
        for col in columns:
            if not data or col not in data[0]:
                raise ValueError(f"{table} has no column {col!r}")
            vals = [(r[col], stored_precision(r[col])) for r in data]
            vals = [(v, p) for v, p in vals if p is not None]
            k = 0 if rule == "decimals" else 1
            worst = max(vals, key=lambda x: x[1][k]) if vals else ("", (0, 0))
            ok = worst[1][k] <= n
            rows.append((table, col, rule, n, len(vals), worst[1][k], worst[0], ok, declared))
            if not ok:
                bad.append(f"{table} {col}: declared {n} {rule}, stored {worst[0]} ({worst[1][k]})")
    write_tsv(out_path, ["table", "column", "rule", "declared", "values", "max_stored", "example",
                         "holds", "declaration"], rows)
    return rows, bad


def judge_rounding(res, spec, derived=()):
    """Record in the result's `assumptions` check whether the roundings the subject's
    steps declare are what its stored tables hold (`rounding_vs_tables()`), and any
    value the subject declares it computes from rounded numbers.

    `spec` is the (table, columns, rule, n, declared) list `rounding_vs_tables()` takes;
    `derived` is a list of (sentence, holds) the script established for values computed
    from rounded numbers. Writes `verification/rounding_vs_tables.tsv`, appends the
    reading to the check's observation, and turns a PASS to WARN, cause declaration,
    when a stored column carries more digits than declared or a derived value does not
    hold; it never lowers a status. Call it after the `assumptions` check and before
    `write()`."""
    from rationale_result import subject_dir_for
    sid = res.subject_id
    out = res.subject_out / "verification" / "rounding_vs_tables.tsv"
    rows, bad = rounding_vs_tables(subject_dir_for(res.project_root, sid), spec, out)
    failed = [t for t, ok in derived if not ok]
    tables = sorted({r[0].split("/")[-1] for r in rows})
    note = (f" Rounding declared in the steps (verification/rounding_vs_tables.tsv): {len(rows)} declared "
            f"column(s) in {len(tables)} stored table(s) ({', '.join(tables)}); "
            + (f"{len(bad)} carry more digits than declared: " + "; ".join(bad) + "."
               if bad else "every one holds no value with more digits than its declaration states."))
    if derived:
        note += " " + " ".join(t.rstrip(".") + "." for t, _ in derived)
    check = next(c for c in res.doc["checks"] if c["catalog_entry"] == "assumptions")
    def ended(text):
        text = text.rstrip()
        return text if text.endswith((".", "!", "?")) else text + "."
    check["observed"] = ended(check["observed"]) + note
    check["description"] = ended(check["description"]) + note
    if "verification/rounding_vs_tables.tsv" not in check["evidence"]:
        check["evidence"].append("verification/rounding_vs_tables.tsv")
    if (bad or failed) and check["status"] == "PASS":
        check["status"], check["cause"] = "WARN", "declaration"
    return bad, failed


def load_doi_table(path):
    """{doi: title} from a TSV with `doi` and `title` columns (the session's Crossref table)."""
    p = Path(path)
    if not p.exists():
        return {}
    return {r["doi"]: r["title"] for r in read_tsv(p) if r.get("resolution") == "resolved"}
