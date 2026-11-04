"""Facts about the Scientific Context Review that slide text quotes, read from review.yaml at build time.

The context slides name the review they quote: its ID, the date it was written and how many
claims it assessed. A name kept by hand in slides.json goes stale silently whenever the review
is rewritten (contract/presentation_provenance.md, "Transparency"; presentation-citations
PCI-S01), and one did: the deck said 28 assessments of 2026-09-24 for a week after the review had
moved on. So slides.json writes these facts as placeholders, and the builder fills them:

    {review_id}     the review's review_id, e.g. SCR-20261001-2
    {review_date}   the date part of reviewed_at, e.g. 2026-10-01
    {review_n}      the number of assessments

A context entry may also carry `review_check`, the ratings its prose names, which the builder
compares with the review so that a sentence such as "the review rates six claims unclear" stops
the build when the review changes instead of going stale:

    "review_check": {"relation": {"unclear": ["C002", ...], "extends": [...]},
                     "all_data_supported": true}

Each relation listed must hold exactly the claims the review rates that way; all_data_supported
requires every assessment's support to be data_supported.

Used by presentations/build/build_deck.py; tested by presentations/build/tests/test_review_facts.py.
"""


def facts(review):
    """The placeholder values from a parsed review.yaml."""
    when = str(review.get("reviewed_at") or "")
    return {"review_id": str(review.get("review_id") or ""),
            "review_date": when[:10],
            "review_n": str(len(review.get("assessments") or []))}


def fill(text, values):
    """`text` with every {placeholder} of `values` replaced."""
    for k, v in values.items():
        text = text.replace("{" + k + "}", v)
    return text


def fill_all(node, values):
    """A copy of a slide-text structure with every string filled."""
    if isinstance(node, str):
        return fill(node, values)
    if isinstance(node, list):
        return [fill_all(v, values) for v in node]
    if isinstance(node, dict):
        return {k: fill_all(v, values) for k, v in node.items()}
    return node


def check(review, expect):
    """Problems between a context entry's `review_check` and the review; empty when they agree."""
    problems = []
    by_relation = {}
    for a in review.get("assessments") or []:
        by_relation.setdefault(a.get("relation"), set()).add(a.get("claim_id"))
    for rel, ids in (expect.get("relation") or {}).items():
        have = by_relation.get(rel, set())
        if set(ids) != have:
            extra = sorted(set(ids) - have)
            missing = sorted(have - set(ids))
            problems.append(f"the slide names {len(ids)} claim(s) the review rates {rel}, the review rates "
                            f"{len(have)}" + (f"; not rated {rel} now: {', '.join(extra)}" if extra else "")
                            + (f"; rated {rel} but not named: {', '.join(missing)}" if missing else ""))
    if expect.get("all_data_supported"):
        other = sorted(a.get("claim_id") for a in review.get("assessments") or []
                       if a.get("support") != "data_supported")
        if other:
            problems.append(f"the slide says every assessed claim is data_supported; not so for {', '.join(other)}")
    return problems
