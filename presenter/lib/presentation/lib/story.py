"""The order of a deck: the user's story, with each slide placed in one of its sections.

A deck's `story` in presentations/decks.json is the user's (PRE-U08): the deck's title, its
sections in order, the question each asks and the user's notes on each, all verbatim. Which
slide sits in which section, and what a section's divider slide says, are the Presenter's, in
slides.json's `sections` (one entry per story section, same ids, same order, each with the
ordered `slides` it holds: a figure ID, or the `id` of a context entry shown inside the section).

plan() checks the two against each other and returns the order the builder draws: one entry per
section, holding the items this deck shows. A slide that no section places goes into a final
"Additional results" section rather than being dropped or slipped into a section silently.

A deck may also carry a supplement (PRE-U19): slides.json's `supplement`, a section after the
story's sections that holds the figures a compressed section displaced, in the order they had.
It is not a section of the user's story and never changes one; a deck that shows none of its
figures shows no supplement.

Used by presentations/build/build_deck.py; tested by presentations/build/tests/test_story.py.
"""

EXTRA = {"id": "extra", "label": "Additional results", "title": "Additional results",
         "q": "Additional results",
         "ctx": "These results answer none of the questions of the sections above; they are shown here "
                "so that no result is dropped."}
SUPPLEMENT_ID = "S"


def plan(story, sections, shown_figs, all_figs, ctx_ids, supplement=None, all_ctx=None):
    """The deck's sections in order, each a dict of the story section's own keys (id, label,
    title, notes), the divider text from slides.json (q, ctx, gap) and `items`, a list of
    ("fig", figure id) or ("ctx", context id) for what this deck shows there.

    story       the deck's story from decks.json, or None (the figures' own order, no sections)
    sections    slides.json's `sections`
    shown_figs  figure IDs this deck shows, in slides.json order (after the audience filter)
    all_figs    every figure ID slides.json has, so a placement dropped by the audience filter
                is told apart from a typing error
    ctx_ids     ids of the context entries this deck shows, which a section may place
    supplement  slides.json's `supplement` (label, q, ctx, slides), or None
    all_ctx     ids of every context entry slides.json has, including those this deck leaves
                out; a placement of one this deck leaves out is skipped, not an error
    """
    all_ctx = set(all_ctx or ()) | set(ctx_ids)
    if not story:
        return [dict(id="", label="", title="", notes=[], q="", ctx="", items=[("fig", f) for f in shown_figs])]
    sids = [s["id"] for s in story["sections"]]
    if [s.get("id") for s in sections or []] != sids:
        raise ValueError(f"slides.json sections {[s.get('id') for s in sections or []]} do not match the "
                         f"story's sections {sids}, in the same order")
    shown, seen, out = set(shown_figs), {}, []

    def place(sid, slides):
        items = []
        for it in slides or []:
            if it in seen:
                raise ValueError(f"{it} is placed in section {seen[it]} and again in section {sid}")
            seen[it] = sid
            if it in ctx_ids:
                items.append(("ctx", it))
            elif it in shown:
                items.append(("fig", it))
            elif it not in all_figs and it not in all_ctx:
                raise ValueError(f"section {sid} places {it}, which slides.json has no slide for")
        return items

    for st, sl in zip(story["sections"], sections):
        items = place(st["id"], sl.get("slides"))
        out.append(dict(st, q=sl.get("q") or st["title"], ctx=sl.get("ctx", ""), gap=sl.get("gap", ""),
                        answer=sl.get("answer", ""),
                        items=items))
    if supplement:
        items = place(SUPPLEMENT_ID, supplement.get("slides"))
        if items:
            out.append(dict(id=SUPPLEMENT_ID, label=supplement.get("label", "Supplement"),
                            title=supplement["q"], notes=[], q=supplement["q"],
                            ctx=supplement.get("ctx", ""), gap="", items=items))
    extra = [f for f in shown_figs if f not in seen]
    if extra:
        out.append(dict(EXTRA, notes=[], gap="", items=[("fig", f) for f in extra]))
    return out


def deck_numbers(deck, slides_doc, all_figs, all_ctx):
    """figure id -> its number in another deck (decks.json entry `deck` with a `figures` list),
    computed from slides.json exactly as that deck's own build orders it: its audience's section
    overrides applied, its figures only, the context entries it omits left out (PRE-U18)."""
    aud = deck["audience"]
    secs = []
    for sec in slides_doc.get("sections") or []:
        sec = dict(sec)
        sec.update((sec.pop("audiences", None) or {}).get(aud) or {})
        secs.append(sec)
    shown = [x["figure"] for x in slides_doc["slides"] if deck.get("figures") is None or x["figure"] in deck["figures"]]
    ctx = {c["id"] for c in slides_doc.get("context") or [] if c.get("id")
           and not ((c.get("audiences") or {}).get(aud) or {}).get("omit")}
    p = plan(deck.get("story"), secs, shown, all_figs, ctx, supplement=slides_doc.get("supplement"), all_ctx=all_ctx)
    groups = ((slides_doc.get("audiences") or {}).get(aud) or {}).get("figure_groups")
    return number_figures(figure_order(p), groups)


def figure_order(plan_):
    """The figure IDs of a plan, in the order the deck numbers them (PRE-U18)."""
    return [x for sec in plan_ for kind, x in sec["items"] if kind == "fig"]


def number_figures(order, groups=None):
    """figure id -> its label in the deck: 1 to N in order (PRE-U18), except that the figures of a
    group share one number and are lettered in order, 9A, 9B, 9C (the user's revision brief of
    2026-10-14 splits one figure into three slides under one number). A group's members must sit
    next to each other in the order; a group none of whose figures the deck shows is skipped."""
    shown = set(order)
    lead = {}
    for g in groups or []:
        members = [f for f in g if f in shown]
        if not members:
            continue
        if members != g:
            raise ValueError(f"figure group {g}: the deck shows only {members}")
        at = [order.index(f) for f in g]
        if at != list(range(at[0], at[0] + len(g))):
            raise ValueError(f"figure group {g} is not consecutive in the deck's order")
        for k, f in enumerate(g):
            lead[f] = (g[0], "ABCDEFGH"[k])
    out, n = {}, 0
    for f in order:
        if f in lead and lead[f][0] != f:
            out[f] = f"{n}{lead[f][1]}"
            continue
        n += 1
        out[f] = f"{n}{lead[f][1]}" if f in lead else n
    return out


def subsections(plan_, sid):
    """The sections numbered under `sid` (3a and 3b under 3), in order."""
    return [s for s in plan_ if s["id"] != sid and s["id"].startswith(sid) and s["id"][len(sid):].isalpha()]
