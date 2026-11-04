"""What each deck audience is shown of the independent checks.

contract/presentation_provenance.md (v0.1.50), "Traceability and independent verification": a
result slide of a `full` deck shows every qualifying check on its claims, in full; a
`collaborators` deck shows none of them: no verification entry, no count of checks on a result
slide, and no description of them on the guide slide (the user's decision, D-136; PRE-U11,
presentation-citations PCI-V11). Claim statuses, audit results and provenance stay on both decks,
and the agent review bundle keeps every check.

A collaborators deck also carries no trace of the processing chain (contract 0.1.55, D-193;
PRE-U17): no process, step or provenance slide, no artifact, figure or claim ID in its text, and no
audit status beside a result, only on the one slide that states what the audits found. It shows
at most ten figures (PRE-U16), each on a text page and a figure page. chain_traces() reads a built deck's slides for each of these.

Used by presentations/build/build_deck.py; tested by presentations/build/tests/test_audience.py.
"""
import re

# A `figure_pack` is a set of figures sent to a reader outside the project before its deck exists
# (PRE-M14): it states no claim and shows no check, and like a collaborators deck it carries no ID
# and no trace of the chain.
SHOWS_CHECKS = {"full": True, "collaborators": False, "figure_pack": False}

# Wording that names the independent checks or their entries. "Independent replication", the
# "independent Scientific Context Review" and "independently of reverse transcription" do not
# match: they are not the checks.
_MENTION = re.compile(r"independent(ly verified observation| checks?\b| verification)", re.IGNORECASE)


def shows_checks(audience):
    """Whether a deck for this audience shows the independent checks. An audience the contract
    does not name stops the build rather than defaulting either way."""
    if audience not in SHOWS_CHECKS:
        raise SystemExit(f"audience {audience!r} is not one of {', '.join(SHOWS_CHECKS)}; only for these is it "
                         "settled whether a deck shows the independent checks")
    return SHOWS_CHECKS[audience]


def check_mentions(texts):
    """The texts, of those given, that mention the independent checks."""
    return [t for t in texts if _MENTION.search(t)]


MAX_FIGURE_SLIDES = 10
# A collaborators deck's figure is two pages, 'Figure i text F..' and 'Figure i F..' (the user's
# format of 2026-10-12); PRE-U16's cap counts figures, so the pages are counted by figure number.
_FIGURE_PAGE = re.compile(r"^Figure (\d+) ")


def figure_count(slide_names):
    """How many figures a deck's pages show: the distinct numbers among slides named 'Figure i ...'."""
    return len({m.group(1) for n in slide_names for m in [_FIGURE_PAGE.match(n)] if m})
# An artifact (A12c, A005), figure (F14g, F001) or claim (C001) ID: projects number them with two or
# three digits. Gene names such as CD8A, HSPA1A or CD247 do not match: the ID must stand as a word of
# its own, and one joined by a hyphen, such as the requirement ID DH82-A01, is another kind of ID.
_ID = re.compile(r"(?<![\w-])(?:C\d{3,4}|A\d{2,3}[a-z]?|F\d{2,3}[a-z]?)\b")
_STATUS = re.compile(r"\b(?:PASS|WARN|FAIL|ACCEPTED|STALE|NOT_RUN)\b")
_CHAIN_SLIDES = re.compile(r"^(?:Analysis \d+ process|Processing steps|Step \d+|Provenance |Appendix)")


def chain_traces(slides, audit_slide, allow_ids=(), status_ok=False):
    """What a collaborators deck must not carry, from [(slide name, [texts])]: each ID, each audit
    status on a slide other than `audit_slide`, and each slide of the chain. Returns problems.

    A figure pack that shows the claims its figures support passes those claim IDs as `allow_ids` and
    `status_ok=True`: it names each claim with its audit status (lib/pack_claim.py), and still no
    artifact or figure ID and no other claim."""
    out = []
    allow_ids = set(allow_ids)
    for name, texts in slides:
        if _CHAIN_SLIDES.match(name):
            out.append(f"slide {name!r} belongs to the processing chain")
        for t in texts:
            for m in _ID.finditer(t):
                if m.group(0) in allow_ids:
                    continue
                out.append(f"slide {name!r} names {m.group(0)}: {t[:100]!r}")
            if name != audit_slide and not status_ok:
                for m in _STATUS.finditer(t):
                    out.append(f"slide {name!r} shows the status {m.group(0)}: {t[:100]!r}")
    return out
