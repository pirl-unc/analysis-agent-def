#!/usr/bin/env python3
"""Read-only pre-report check of a project's decks, beside the contract's claims validator.

The validator (PRE-M06) checks that each deck's claims exist, its figures exist and its
numbers are in the cited tables. It does not check three things this agent's rules also
require before a deck is reported:

* PRE-Q04: a shown claim whose audit status is not PASS is listed, so its slide can be
  read for that status, and so is one whose status rests on older evidence while no audit
  has run on some of the evidence it cites.
* PRE-M04: the deck carries one "Independently verified observation" entry for every
  qualifying check on its claims, and no other. A check is on a claim (contract 0.1.53,
  presentation_provenance.md, "Which qualifying checks are on a claim", D-180, D-186) when it is
  a PASS check by a qualifying method in the claim's statistics audit, or in the transformation
  audit of an artifact the claim cites as evidence where the step it checks declares
  `nondeterminism.bound` in that artifact's manifest and the check's `observed` reports a
  measured value for every quantity that bound names. The set is
  computed here from the claims, the manifests and the audit files, independently of the
  deck builder, and compared with the check IDs on the entries' Audit lines: a missing ID and
  an ID the rule does not select are both flagged. An entry cut short with an ellipsis is
  flagged (PCI-V08); an ellipsis the audit record itself carries, as in an auditor's elided
  quotation, is not a cut. A `collaborators` deck shows none (PRE-U11, PCI-V11), so there any entry,
  count or mention of the checks is flagged.
* PRE-M08: an ellipsis anywhere else on a slide is listed, since it usually means text
  was clipped to fit.
* PRE-U16 / PRE-U17 (contract 0.1.55, D-193): a `collaborators` deck carries no trace of the
  chain. Its slides are read one by one, and an artifact, figure or claim ID in any text, an audit
  status on any slide but its one audit-statement slide (named "Audits"), a process, step or
  provenance slide, more than ten figures (each a text page and a figure page; 9A to 9C count as one), a missing or doubled audit slide, a shown claim
  that failed an audit or has no row in the audit view, and a shown claim short of PASS whose name
  (slides.json `claim_names`) the audit slide does not carry (PRE-U20) are each flagged. This repeats the builder's own
  read-back from the outside, so a builder change that drops it is caught.
* PRE-M12: the slide text the Presenter writes (slides.json and process.json, beside the first deck) uses none of the
  terms the project's `workspace/CLAUDE.md` retires. A retired term is a quoted phrase in a rule's
  `Never "..."` list (BRU-G05: Never "UMI counts", "read counts" or a bare "counts"); a bare word is
  listed as not searched, since a program cannot tell it from its permitted uses. Text the builder
  quotes from manifests (a legend, and `legend_cut`, which deletes from it) is out of scope, by the
  user's decision of 2026-10-06; the builder's vocabulary module rewrites it.
* PRE-M03 / PRE-B04: the review bundle was built in the same pass as the decks, and the deck
  is current (contract 0.1.54, "When a deck is current"): `deck.yaml` records under `inputs` the
  checksums of its audit view snapshot, of `claims.yaml` and of each figure's `manifest.yaml`,
  and each still holds, and every status in the snapshot still matches the audit view. A newer
  audit result alone is not a finding: a re-audit that confirms the deck's statuses leaves it
  current.

Usage: python3 tools/deck_check.py [/project]   (exit 1 if anything is flagged)
"""
import glob
import os
import re
import subprocess
import sys

import yaml

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                "lib", "presentation", "lib"))
from project import audit_dir_of, audit_record_dirs_of  # noqa: E402

QUALIFYING = {"independent_recompute", "direct_calculation", "source_implication"}
LINE = "Independently verified observation"
SAME_PASS_SECONDS = 600
# The audiences the contract shows no independent check (presentation_provenance.md, D-136), and
# the wording that would mention one: an entry, a result slide's count, a continuation page, the
# guide slide's description.
NO_CHECKS = {"collaborators"}
MENTION = re.compile(r"independent(ly verified observation| checks?\b| verification)", re.IGNORECASE)
# The entry form (presentation-citations PCI-V06): the heading line and three labelled lines.
ENTRY_LINES = 4
ELLIPSIS = lambda line: "…" in line or "..." in line
ELLIPSIS_AT = re.compile(r"…|\.\.\.")
# How much of a line on either side of an ellipsis must match an audit record's own text for the
# ellipsis to be the auditor's (a quotation elided with ' ... '), not a cut.
QUOTE_WINDOW = 25
# What a collaborators deck must not carry (PRE-U17), matched independently of the builder.
NO_CHAIN = {"collaborators"}
AUDIT_SLIDE = "Audits"
MAX_FIGURE_SLIDES = 10
# A figure split over several slides keeps one number with a letter (9A, 9B, 9C; the user's revision
# brief of 2026-10-14), and counts once.
FIGURE_PAGE = re.compile(r"^Figure (\d+)[A-Z]? ")
# Projects number artifacts and figures with two or three digits (A12c, A005); a hyphenated ID such as
# the requirement DH82-A01 is another kind (lib/presentation/lib/audience.py holds the same pattern).
ID_IN_TEXT = re.compile(r"(?<![\w-])(?:C\d{3,4}|A\d{2,3}[a-z]?|F\d{2,3}[a-z]?)\b")
# Every status the audit view gives a claim; anything else means the claim has no row in it.
STATUSES = ("PASS", "WARN", "FAIL", "ACCEPTED", "STALE", "NOT_RUN")
STATUS_IN_TEXT = re.compile(r"\b(?:PASS|WARN|FAIL|ACCEPTED|STALE|NOT_RUN)\b")
CHAIN_SLIDE = re.compile(r"^(?:Analysis \d+ process|Processing steps|Step \d+|Provenance |Appendix)")


def audit_view(project):
    """The contract's audit view as data (the one place staleness is defined)."""
    out = subprocess.run([sys.executable, "/contract/tools/audit_view.py", project, "--yaml"],
                         capture_output=True, text=True, check=True).stdout
    return yaml.safe_load(out)


def audit_claims(project, view=None):
    """claim_id -> overall status, from the contract's audit view."""
    view = view or audit_view(project)
    return {c["claim_id"]: c.get("overall", "-") for c in view.get("claims", [])}


def unaudited_evidence(view):
    """claim_id -> the evidence IDs no audit has run on, for claims the view rolls up to a status
    anyway. The view's overall status takes the audits that have run, so a claim whose new
    evidence has none can read PASS on its older evidence alone."""
    bare = {s["subject"] for s in view.get("subjects", []) if not any((s.get("audits") or {}).values())}
    return {c["claim_id"]: [e for e in c.get("evidence") or [] if e in bare]
            for c in view.get("claims", [])
            if c.get("overall") not in (None, "-", "not audited") and set(c.get("evidence") or []) & bare}


def _qualifies(c):
    return c.get("method") in QUALIFYING and c.get("status") == "PASS"


def statistics_check_ids(ws, claim_id):
    """IDs of the qualifying checks in the claim's own statistics audit."""
    path = os.path.join(audit_dir_of(ws, "statistics"), claim_id, "audit.yaml")
    if not os.path.exists(path):
        return []
    doc = yaml.safe_load(open(path)) or {}
    return [str(c.get("check_id")) for c in doc.get("checks") or [] if _qualifies(c)]


STEP_CHECK = re.compile(r"^T-(?P<aid>[A-Z]\d+[a-z]?)-step-(?P<n>\d+)$")
# Each quantity a declared bound can name: the words that name it in a manifest's bound, and the
# words that report a measured value of it in a check's `observed`. A bound naming none of these
# qualifies nothing (0.1.53: the audit measures the bound, or no entry). Run-to-run equality is
# listed so it is recognised as named; no transformation check reports two runs, so it never matches.
VALUE = r"(?:\d*\.\d+|\d+)"
BOUND_QUANTITIES = {
    "neighbour agreement": (r"neighbou?r agreement", VALUE + r" of \d+ sampled units agree"),
    "adjusted Rand index": (r"adjusted Rand index", r"\bARI\b[^;\d]*" + VALUE),
    "nearest-neighbour overlap": (r"nearest-neighbou?r overlap", r"\bmedian " + VALUE + r"\b[^;]*sampled units"),
    "equality between two runs": (r"\bequal between two runs", r"between (?:the )?two runs[^;]*?" + VALUE),
}


def bound_measured(bound, observed):
    """True when the bound names a known quantity and `observed` reports a value for each one it names."""
    bound, observed = " ".join(str(bound or "").split()), " ".join(str(observed or "").split())
    named = [seen for names, seen in BOUND_QUANTITIES.values() if re.search(names, bound, re.IGNORECASE)]
    return bool(named) and all(re.search(seen, observed, re.IGNORECASE) for seen in named)


def bounded_steps(ws, aid):
    """{step number (from 1, in operation.steps): bound text} for <aid>'s manifest steps that declare
    nondeterminism.bound."""
    for path in sorted(glob.glob(os.path.join(ws, "artifacts", f"{aid}_*", "manifest.yaml"))):
        m = yaml.safe_load(open(path)) or {}
        if m.get("artifact_id") != aid:
            continue
        steps = (m.get("operation") or {}).get("steps") if isinstance(m.get("operation"), dict) else None
        return {n: str(s["nondeterminism"]["bound"]) for n, s in enumerate(steps or [], 1)
                if isinstance(s, dict) and isinstance(s.get("nondeterminism"), dict)
                and str(s["nondeterminism"].get("bound") or "").strip()}
    return {}


def bound_check_ids(ws, aid):
    """IDs of the qualifying checks in <aid>'s transformation audit that measured a declared bound:
    a T-<aid>-step-<n> check of a step that declares one, whose `observed` reports a value for every
    quantity the bound names."""
    path = os.path.join(audit_dir_of(ws, "transforms"), aid, "audit.yaml")
    steps = bounded_steps(ws, aid)
    if not steps or not os.path.exists(path):
        return []
    out = []
    for c in (yaml.safe_load(open(path)) or {}).get("checks") or []:
        m = STEP_CHECK.match(str(c.get("check_id") or ""))
        if (m and m.group("aid") == aid and int(m.group("n")) in steps and _qualifies(c)
                and bound_measured(steps[int(m.group("n"))], c.get("observed"))):
            out.append(str(c["check_id"]))
    return out


def claim_evidence(ws):
    """claim_id -> the artifact IDs it lists in its evidence."""
    path = os.path.join(ws, "claims", "claims.yaml")
    doc = yaml.safe_load(open(path)) if os.path.exists(path) else {}
    return {c["claim_id"]: [str(e.get("id")) for e in c.get("evidence") or [] if str(e.get("id") or "").startswith("A")]
            for c in (doc or {}).get("claims") or []}


def checks_on_claims(ws, claims):
    """The IDs of every qualifying check on the given claims (contract 0.1.52)."""
    evidence = claim_evidence(ws)
    ids = []
    for cid in claims:
        ids += statistics_check_ids(ws, cid)
        for aid in evidence.get(cid, []):
            ids += bound_check_ids(ws, aid)
    return set(ids)


def entry_check_ids(lines):
    """The check IDs on the Audit lines of the verification entries in a deck's text."""
    ids = set()
    for i, line in enumerate(lines):
        if LINE in line:
            for ln in lines[i + 1:i + ENTRY_LINES]:
                if ln.startswith("Audit: "):
                    ids.add(ln[len("Audit: "):].split(",")[0].strip())
    return ids


def _sha256(path):
    import hashlib
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def view_statuses(doc):
    """Every status an audit view shows: each claim's per-audit statuses and overall, and each
    subject's per-audit statuses. What a deck carries, and so what its currency is read on."""
    doc = doc or {}
    out = {f"claim {c.get('claim_id')}": (c.get("audits"), c.get("overall")) for c in doc.get("claims") or []}
    out.update({f"subject {s.get('subject')}": s.get("audits") for s in doc.get("subjects") or []})
    return out


def figure_manifest(ws, fid):
    for path in sorted(glob.glob(os.path.join(ws, "figures", f"{fid}_*", "manifest.yaml"))):
        if os.path.basename(os.path.dirname(path)).split("_")[0] == fid:
            return path
    return None


def currency_problems(ws, deck_dir, deck, view):
    """Why the deck is not current (contract 0.1.54, "When a deck is current"), from what deck.yaml
    records under `inputs`: a missing record, a changed checksum, or a snapshot status the audit view
    no longer shows. Empty when the deck is current."""
    inputs, out = deck.get("inputs") or {}, []
    missing = [k for k in ("audit_view_snapshot", "claims_file", "figures") if k not in inputs]
    if missing:
        out.append(f"deck.yaml records no inputs.{', inputs.'.join(missing)}, so whether the deck is current "
                   "cannot be read (contract 0.1.54)")
    snap = inputs.get("audit_view_snapshot") or {}
    if snap:
        path = os.path.join(deck_dir, snap.get("path") or "")
        if not os.path.isfile(path) or _sha256(path) != snap.get("sha256"):
            out.append("the audit view snapshot does not match the checksum deck.yaml records")
        else:
            was, now = view_statuses(yaml.safe_load(open(path))), view_statuses(view)
            moved = sorted(k for k in set(was) | set(now) if was.get(k) != now.get(k))
            if moved:
                out.append(f"{len(moved)} status(es) on the slides no longer match the audit view: "
                           f"{', '.join(moved[:6])}{' ...' if len(moved) > 6 else ''}")
    cf = inputs.get("claims_file") or {}
    if cf:
        path = os.path.normpath(os.path.join(deck_dir, cf.get("path") or ""))
        if not os.path.isfile(path) or _sha256(path) != cf.get("sha256"):
            out.append("claims.yaml has changed since the build")
    if "figures" in inputs:
        recorded = {f.get("id"): f.get("sha256") for f in inputs.get("figures") or []}
        for fid in deck.get("figures") or []:
            path = figure_manifest(ws, fid)
            if fid not in recorded:
                out.append(f"{fid} is drawn but deck.yaml records no checksum for it")
            elif path is None or _sha256(path) != recorded[fid]:
                out.append(f"{fid}'s manifest.yaml has changed since the build")
    return [f"{p}; the deck is not current (PRE-B04: rebuild)" for p in out]


def slide_text(pptx_path):
    from pptx import Presentation
    return "\n".join(sh.text_frame.text for s in Presentation(pptx_path).slides
                     for sh in s.shapes if sh.has_text_frame)


def slides_of_pptx(pptx_path):
    """[(slide name, [texts])] of a deck, in order."""
    from pptx import Presentation
    return [(s.name, [sh.text_frame.text for sh in s.shapes if sh.has_text_frame])
            for s in Presentation(pptx_path).slides]


def claim_names(deck_dir, deck):
    """slides.json's `claim_names`, the reader's names the audit slide gives accepted claims."""
    path = os.path.normpath(os.path.join(deck_dir, deck.get("slide_text") or "slides.json"))
    if not os.path.isfile(path):
        return {}
    import json
    return (json.load(open(path)) or {}).get("claim_names") or {}


def chain_problems(slides, claims, statuses, names, with_audit_slide=True):
    """What a collaborators deck carries that it must not (PRE-U16, PRE-U17)."""
    out = []
    for name, texts in slides:
        if CHAIN_SLIDE.match(name):
            out.append(f"slide {name!r} belongs to the processing chain (PRE-U17)")
        for t in texts:
            ids = sorted(set(ID_IN_TEXT.findall(t)))
            if ids:
                out.append(f"slide {name!r} names {', '.join(ids)} (PRE-U17): {t[:100]!r}")
            if name != AUDIT_SLIDE and STATUS_IN_TEXT.search(t):
                out.append(f"slide {name!r} shows an audit status beside a result (PRE-U17): {t[:100]!r}")
    # A figure is a text page and a figure page ('Figure i text F..', 'Figure i F..'); the cap counts
    # figures, by their number (PRE-U16, the user's format of 2026-10-12).
    figs = len({m.group(1) for name, _ in slides for m in [FIGURE_PAGE.match(name)] if m})
    if figs > MAX_FIGURE_SLIDES:
        out.append(f"{figs} figures, more than {MAX_FIGURE_SLIDES} (PRE-U16)")
    audit = [texts for name, texts in slides if name == AUDIT_SLIDE]
    if len(audit) != (1 if with_audit_slide else 0):
        out.append(f"{len(audit)} audit-statement slides, not {'one' if with_audit_slide else 'none'} (PRE-U17)")
    said = " ".join(" ".join(t) for t in audit)
    for cid in claims:
        st = statuses.get(cid, "missing from audit view")
        # A failed audit, or no row at all, stops the build (PRE-U17); any other status short of PASS (an
        # accepted or open warning, audits due again, an audit not run) is built and named (PRE-U20).
        if st == "FAIL" or st not in STATUSES:
            out.append(f"{cid} is {st}: the deck cannot be built while a claim it states has failed an audit "
                       "or has no row in the audit view (PRE-U17)")
        elif with_audit_slide and st != "PASS" and (not names.get(cid) or names[cid] not in said):
            out.append(f"{cid} is {st} but the audit slide does not name it (PRE-U20)")
    return out


def audit_texts(ws):
    """Every string of every current audit record under workspace/audit, whitespace-normalized,
    joined: what an independent-verification entry copies from."""
    out = []

    def walk(x):
        if isinstance(x, str):
            out.append(" ".join(x.split()))
        elif isinstance(x, dict):
            for v in x.values():
                walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)
    for path in (p for _, d in audit_record_dirs_of(ws) for p in glob.glob(os.path.join(d, "*", "audit.yaml"))):
        try:
            walk(yaml.safe_load(open(path)))
        except (OSError, yaml.YAMLError):
            continue
    return "\n".join(out)


def cut_short(line, sources):
    """True when an entry line's ellipsis is a cut: the line ends in one, or the text around one
    is not in the audit records it copies (an auditor's own elided quotation is)."""
    line = " ".join(line.split())
    if line.endswith(("…", "...")):
        return True
    for m in ELLIPSIS_AT.finditer(line):
        window = line[max(0, m.start() - QUOTE_WINDOW):m.end() + QUOTE_WINDOW]
        if window not in sources:
            return True
    return False


def check_deck(ws, deck_dir, statuses, view, bundle_mtime, text_of=slide_text, unaudited=None,
               slides_of=slides_of_pptx):
    """Problems and notes for one deck directory holding deck.yaml and one .pptx. `view` is the
    audit view the deck's currency is read against; None skips that test."""
    problems, notes = [], []
    deck = yaml.safe_load(open(os.path.join(deck_dir, "deck.yaml")))
    built = os.path.getmtime(os.path.join(deck_dir, "deck.yaml"))
    claims = deck.get("claims") or []

    chainless = deck.get("audience") in NO_CHAIN
    for cid in claims:
        st = statuses.get(cid, "missing from audit view")
        if st != "PASS":
            notes.append(f"{cid} shown with status {st}; " + (("the audit slide must name it (PRE-U20)"
                                                                if deck.get("audit_statement_slide", True) is not False
                                                                else "the companion document names it (PRE-U24)")
                                                               if chainless
                         else "its slide must carry it (PRE-Q04)"))
        if (unaudited or {}).get(cid):
            notes.append(f"{cid} shown with status {st}, but no audit has run on its evidence "
                         f"{', '.join(unaudited[cid])}; its slide must say so (PRE-Q04)")

    pptx = sorted(glob.glob(os.path.join(deck_dir, "*.pptx")))
    if len(pptx) != 1:
        problems.append(f"expected one .pptx, found {len(pptx)}")
    else:
        text = text_of(pptx[0])
        found = text.count(LINE)
        if chainless:
            problems += chain_problems(slides_of(pptx[0]), claims, statuses, claim_names(deck_dir, deck),
                                       deck.get("audit_statement_slide", True) is not False)
        if deck.get("audience") in NO_CHECKS:
            shown = [ln for ln in text.splitlines() if MENTION.search(ln)]
            if shown:
                problems.append(f"{len(shown)} line(s) mention independent checks, which a {deck['audience']} deck "
                                f"does not show (PRE-U11): {shown[0][:120]!r}")
        else:
            expected, shown = checks_on_claims(ws, claims), entry_check_ids(text.splitlines())
            if found < len(expected):
                problems.append(f"{found} independent-verification entr(ies) on slides, "
                                f"{len(expected)} passing qualifying check(s) on its claims (PRE-M04)")
            if expected - shown:
                problems.append(f"qualifying check(s) on the deck's claims with no entry: "
                                f"{', '.join(sorted(expected - shown))} (PRE-M04)")
            if shown - expected:
                problems.append(f"entr(ies) for check(s) the contract's rule does not put on the deck's claims: "
                                f"{', '.join(sorted(shown - expected))} (PRE-M04)")
        lines, in_entry, sources = text.splitlines(), set(), None
        for i, line in enumerate(lines):
            if LINE in line:
                entry = range(i, min(i + ENTRY_LINES, len(lines)))
                in_entry.update(entry)
                marked = [j for j in entry if ELLIPSIS(lines[j])]
                if marked and sources is None:
                    sources = audit_texts(ws)
                if any(cut_short(lines[j], sources) for j in marked):
                    problems.append(f"an independent-verification entry is cut short with an ellipsis: "
                                    f"{' / '.join(lines[j] for j in entry)[:160]!r} (PRE-M04)")
        clipped = sum(1 for i, line in enumerate(lines) if i not in in_entry and ELLIPSIS(line))
        if clipped:
            notes.append(f"{clipped} other line(s) on the slides end in or contain an ellipsis; "
                         "check for clipped text (PRE-M08)")

    if bundle_mtime is None:
        problems.append("no agent review bundle (PRE-M03)")
    elif abs(bundle_mtime - built) > SAME_PASS_SECONDS:
        problems.append("review bundle and deck not built in the same pass (PRE-M03)")
    if view is not None:
        problems += currency_problems(ws, deck_dir, deck, view)
    return problems, notes


RULE = re.compile(r"^\* ([A-Z]+-[A-Z]+\d+):", re.MULTILINE)
NEVER = re.compile(r"\bNever ((?:(?:a bare )?\"[^\"]+\"(?:,\s*|\s+or\s+|\s+and\s+)?)+)")
QUOTED = re.compile(r"(a bare )?\"([^\"]+)\"")
# Keys of slides.json whose strings are not slide text the Presenter writes.
NOT_WRITTEN = {"legend_cut", "claims", "figure", "id", "omit", "reworded"}


def retired_terms(claude_md):
    """([(rule ID, term)], [(rule ID, bare word)]) from the `Never "..."` lists of a project's rules."""
    terms, unchecked = [], []
    starts = [(m.start(), m.group(1)) for m in RULE.finditer(claude_md)] + [(len(claude_md), None)]
    for (a, rid), (b, _) in zip(starts, starts[1:]):
        body = " ".join(claude_md[a:b].split())
        for m in NEVER.finditer(body):
            for q in QUOTED.finditer(m.group(1)):
                (unchecked if q.group(1) else terms).append((rid, q.group(2)))
    return terms, unchecked


def _term_pattern(term):
    # An all-capitals term (an abbreviation, "DE") is matched as written; any other in any case.
    flags = 0 if term.isupper() else re.IGNORECASE
    return re.compile(r"(?<![\w-])" + re.escape(term) + r"(?![\w-])", flags)


def vocabulary_problems(slides, terms):
    """Each place in the slide text (a slides.json document) that uses a retired term."""
    pats = [(rid, term, _term_pattern(term)) for rid, term in terms]
    out = []

    def walk(o, path):
        if isinstance(o, dict):
            for k, v in o.items():
                if k not in NOT_WRITTEN:
                    walk(v, f"{path}.{k}" if path else k)
        elif isinstance(o, list):
            for i, v in enumerate(o):
                walk(v, f"{path}[{i}]")
        elif isinstance(o, str):
            for rid, term, pat in pats:
                m = pat.search(o)
                if m:
                    s = max(0, m.start() - 30)
                    out.append(f"{path} uses '{term}', which {rid} retires: ...{o[s:m.end() + 30]}...")
    walk(slides, "")
    return out


def check_pack(ws, pack_dir):
    """Problems for one figure pack (pack.yaml and one .pptx; PRE-M14): like a collaborators deck it
    carries no ID, no audit status and no slide of the chain; no text is cut short; and it is current
    while each figure's manifest.yaml and README.md match the checksums pack.yaml records. A pack that
    shows the claims its figures support (pack.yaml `claims`) may name those claims and their audit
    status, and is current only while claims.yaml matches the checksum it records too."""
    pack = yaml.safe_load(open(os.path.join(pack_dir, "pack.yaml"))) or {}
    own_claims = set(pack.get("claims") or [])
    pptx = sorted(glob.glob(os.path.join(pack_dir, "*.pptx")))
    if len(pptx) != 1:
        return [f"{len(pptx)} .pptx files, not one"]
    out = []
    for name, texts in slides_of_pptx(pptx[0]):
        if CHAIN_SLIDE.match(name):
            out.append(f"slide {name!r} belongs to the processing chain")
        for t in texts:
            ids = sorted(set(ID_IN_TEXT.findall(t)) - own_claims)
            if ids:
                out.append(f"slide {name!r} names {', '.join(ids)}: {t[:100]!r}")
            if not own_claims and STATUS_IN_TEXT.search(t):
                out.append(f"slide {name!r} shows an audit status: {t[:100]!r}")
            for line in t.splitlines():
                if ELLIPSIS(line):
                    out.append(f"slide {name!r} has an ellipsis, which may be clipped text (PRE-M08): {line[:100]!r}")
    cf = (pack.get("inputs") or {}).get("claims_file")
    if own_claims and not cf:
        out.append("pack.yaml lists claims but records no claims_file checksum")
    elif cf and _sha256(os.path.normpath(os.path.join(pack_dir, cf["path"]))) != cf.get("sha256"):
        out.append("claims.yaml has changed since the build; the pack is not current")
    for f in (pack.get("inputs") or {}).get("figures") or []:
        d = figure_manifest(ws, f["id"])
        if d is None:
            out.append(f"{f['id']} is in pack.yaml but not under figures/")
            continue
        fig_dir = os.path.dirname(d)
        if _sha256(d) != f.get("sha256"):
            out.append(f"{f['id']}'s manifest.yaml has changed since the build; the pack is not current")
        if _sha256(os.path.join(fig_dir, "README.md")) != f.get("readme_sha256"):
            out.append(f"{f['id']}'s README.md has changed since the build; the pack is not current")
    return out


def main(project="/project"):
    # Where the analysis workspace is inside the project is the project's shape, which
    # the library resolves through the contract (lib/presentation/lib/project.py).
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(
        os.path.abspath(__file__))), "lib", "presentation", "lib"))
    from project import workspace_of, presentations_of
    ws = str(workspace_of(project))
    # The decks are the presenter's own folder where every agent has one, which is not
    # under that workspace: joined to it, this checked a folder holding no deck of the
    # project and reported every deck as missing.
    pres = str(presentations_of(project))
    bundle = os.path.join(pres, "agent_review", "review_bundle.json")
    bundle_mtime = os.path.getmtime(bundle) if os.path.exists(bundle) else None
    view = audit_view(project)
    statuses, unaudited = audit_claims(project, view), unaudited_evidence(view)
    flagged = False
    for deck_yaml in sorted(glob.glob(os.path.join(pres, "*", "deck.yaml"))):
        deck_dir = os.path.dirname(deck_yaml)
        problems, notes = check_deck(ws, deck_dir, statuses, view, bundle_mtime, unaudited=unaudited)
        print(f"{os.path.basename(deck_dir)}: {len(problems)} problem(s)")
        for p in problems:
            print(f"  PROBLEM {p}")
        for n in notes:
            print(f"  note    {n}")
        flagged |= bool(problems)
    for pack_yaml in sorted(glob.glob(os.path.join(pres, "*", "pack.yaml"))):
        problems = check_pack(ws, os.path.dirname(pack_yaml))
        print(f"{os.path.basename(os.path.dirname(pack_yaml))} (figure pack): {len(problems)} problem(s)")
        for p in problems:
            print(f"  PROBLEM {p}")
        flagged |= bool(problems)
    # The slide text and the process table are written once, beside the full deck, and a subset deck
    # is built from them; a figure pack has slide text of its own.
    claude_md = os.path.join(ws, "CLAUDE.md")
    texts = sorted(glob.glob(os.path.join(pres, "*", "slides.json")) + glob.glob(os.path.join(pres, "*", "process.json")))
    if os.path.exists(claude_md) and texts:
        import json
        terms, unchecked = retired_terms(open(claude_md).read())
        problems = [f"{os.path.basename(os.path.dirname(f))}/{os.path.basename(f)}: {p}"
                    for f in texts for p in vocabulary_problems(json.load(open(f)), terms)]
        print(f"slide text: {len(problems)} problem(s) against {len(terms)} retired term(s) in workspace/CLAUDE.md")
        for p in problems:
            print(f"  PROBLEM {p}")
        for rid, w in unchecked:
            print(f"  note    {rid} retires a bare \"{w}\"; not searched, since a program cannot tell it from its permitted uses")
        flagged |= bool(problems)
    return 1 if flagged else 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:2]))
