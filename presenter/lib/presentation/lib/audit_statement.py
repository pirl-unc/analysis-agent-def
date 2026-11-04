"""The collaborators deck's one statement about its audits (PRE-U17, PRE-U20; contract 0.1.55, D-193).

A collaborators deck shows no audit status beside a result. In its place, one slide says that
every result the deck shows passed its audits, and names each shown claim that did not, in the
reader's words and with what is outstanding for it (PRE-U20):

* an accepted warning: what was accepted, by whom, when, and the recorded reason;
* a warning the project has neither accepted nor acted on;
* audits that ran before the analysis was last edited (STALE), so they must run again;
* an audit of the result's evidence that has not run (NOT_RUN), naming which.

Each case says whether anything was found wrong, so an unfinished audit is not read as a finding
against the result. Everything the statement asserts is read here from the audit view snapshot the
deck records in deck.yaml and from the project's dispositions.yaml; slides.json gives only the
reader's name for a result. A shown claim that failed an audit, or has no row in the audit view,
stops the build, because the deck would then say something the audit system does not.

Used by presentations/build/build_deck.py; tested by tests/presentation/test_audit_statement.py.
"""

AUDIT_NAMES = {"rationale": "rationale audit", "transformation": "transformation audit",
               "figure": "figure audit", "reproducibility": "reproducibility audit",
               "statistics": "statistics audit"}
# dispositions.yaml names an audit by its directory under workspace/audit/.
DISP_KIND = {"rationale": "rationale", "transformation": "transforms", "figure": "figures",
             "reproducibility": "reproducibility", "statistics": "statistics"}


def _and(xs):
    xs = list(xs)
    return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " and " + xs[-1]


def _count(lo, hi):
    """A span of counts, or the one number where the low and the high count are equal."""
    return str(lo) if lo == hi else f"{lo} to {hi}"


def _lower(name):
    """'Pathway enrichment' -> 'pathway enrichment'; 'QC filter' and 'T compartment' unchanged."""
    return name[0].lower() + name[1:] if len(name) > 1 and name[1].islower() else name


def _figures(nums):
    # A figure's label is its number, or its number and a letter where one figure is split over
    # several slides (9A, 9B, 9C); sort by the number, then the letter.
    nums = sorted(set(nums), key=lambda n: (int("".join(ch for ch in str(n) if ch.isdigit())), str(n)))
    return ("figure " if len(nums) == 1 else "figures ") + _and(str(n) for n in nums)


# The audit view's per-claim order of audits; the statement names them in this order.
AUDIT_ORDER = ["rationale", "transformation", "figure", "reproducibility", "statistics"]
# The cases PRE-U20 lists for a claim that neither passed nor rests only on accepted warnings, in
# the order the slide gives them.
OPEN_CASES = ("WARN", "STALE", "NOT_RUN")


def _audits(audits):
    """['rationale', 'statistics'] -> 'rationale and statistics audits'; ['figure'] -> 'figure audit'."""
    kinds = [AUDIT_NAMES.get(a, f"{a} audit").removesuffix(" audit") for a in sorted(audits, key=lambda a: (
        AUDIT_ORDER.index(a) if a in AUDIT_ORDER else len(AUDIT_ORDER), a))]
    return _and(kinds) + (" audit" if len(kinds) == 1 else " audits")


def _accepted(c, row, av_subjects, dispositions, problems):
    """The accepted findings a claim rests on: [(audit, subject, check, who, when, reason)]."""
    hits = []
    for e in row.get("evidence") or []:
        for audit, st in (av_subjects.get(e) or {}).items():
            if st != "ACCEPTED":
                continue
            ds = [d for d in dispositions
                  if d.get("subject") == e and d.get("audit") == DISP_KIND.get(audit, audit)]
            if not ds:
                problems.append(f"{c}: {e}'s {audit} audit is ACCEPTED but dispositions.yaml has no entry")
            hits += [(audit, e, d.get("check_id"), d.get("decided_by"), str(d.get("decided_at")),
                      " ".join(str(d.get("reason") or "").split())) for d in ds]
    return hits


def statement(claims, av_claims, av_subjects, dispositions, names, figures_of, short_names):
    """The statement's paragraphs: [lead, one paragraph per accepted warning, one per group of
    results with an open audit, what a warning means where several groups were warned, the note on
    other accepted warnings, the unrun checks].

    claims        the claim IDs the deck states
    av_claims     claim id -> its row of the audit view snapshot (overall, audits, evidence, checks,
                  unchecked)
    av_subjects   subject id -> its audits in the snapshot (audit name -> status)
    dispositions  the entries of dispositions.yaml
    names         claim id -> the reader's name for the result (slides.json `claim_names`)
    figures_of    claim id -> the deck's figure numbers on which it is stated
    short_names   subject id -> the short name the decks use for it

    Raises ValueError, naming each claim, when a shown claim failed an audit or has no row in the
    audit view, when a claim the slide names has no reader's name, or when an ACCEPTED claim has no
    disposition that accounts for it."""
    bad = [f"{c} is not in the audit view" if c not in av_claims else f"{c} is FAIL" for c in claims
           if c not in av_claims or av_claims[c].get("overall") == "FAIL"
           or "FAIL" in ((av_claims[c].get("audits") or {}).values())]
    if bad:
        raise ValueError("a claim the deck states failed an audit or has no audit record: " + "; ".join(bad))
    groups, problems = {}, []
    # case -> tuple of audits -> claims, for the results whose audits are unfinished or warned.
    open_ = {k: {} for k in OPEN_CASES}
    other_accepted = []
    for c in claims:
        row = av_claims[c]
        overall = row.get("overall")
        if overall == "PASS":
            continue
        if not names.get(c):
            problems.append(f"{c} is {overall} but slides.json's claim_names gives it no name")
            continue
        if overall == "ACCEPTED":
            hits = _accepted(c, row, av_subjects, dispositions, problems)
            if not hits:
                problems.append(f"{c} is ACCEPTED but none of its evidence carries an accepted finding")
                continue
            groups.setdefault(tuple(hits), []).append(c)
            continue
        audits = row.get("audits") or {}
        if overall == "not audited":
            open_["NOT_RUN"].setdefault(("*",), []).append(c)
            continue
        found = False
        for case in OPEN_CASES:
            hit = tuple(a for a in AUDIT_ORDER + sorted(set(audits) - set(AUDIT_ORDER)) if audits.get(a) == case)
            if hit:
                open_[case].setdefault(hit, []).append(c)
                found = True
        if not found:
            # The overall status is the worst of the audits, so an open claim names at least one.
            problems.append(f"{c} is {overall} but its row in the audit view names no audit with that status")
            continue
        if "ACCEPTED" in audits.values():
            other_accepted.append(c)
    if problems:
        raise ValueError("; ".join(problems))
    n = len(claims)
    named = {c for v in groups.values() for c in v} | {c for g in open_.values() for v in g.values() for c in v}
    warned = {c for v in open_["WARN"].values() for c in v}
    k = len(named)
    if not named:
        lead = f"Every result this deck shows, {n} in all, passed every audit run on it."
    elif not any(open_.values()):
        lead = (f"Every result this deck shows passed every audit run on it, except {k} of the {n} that rest on "
                f"a warning the project decided to accept. These are named below, with what was accepted and "
                f"by whom.")
    else:
        lead = (f"None of the {n} results this deck shows has yet passed every audit run on it. Each is named "
                f"below, with what is outstanding for it." if k == n else
                f"{k} of the {n} results this deck shows {'has' if k == 1 else 'have'} not yet passed every audit "
                f"run on {'it' if k == 1 else 'them'}, and the other {'one has' if n - k == 1 else f'{n - k} have'}. "
                f"Each of the {k} is named below, with what is outstanding for it.")
        if not warned:
            lead += " No audit that is current has found anything wrong with any of them."
    paras = [lead]

    def results(cl, sep=False):
        xs = [f"{names[c]} ({_figures(figures_of.get(c) or [])})" for c in cl]
        # A reader's name may hold a comma ("TRBV usage returns after CAR-T, TRBJ moves ..."), so a
        # list of three or more names, or of names with commas, is separated by semicolons.
        if sep and len(xs) > 1 and (len(xs) > 2 or any("," in x for x in xs)):
            return "; ".join(xs[:-1]) + "; and " + xs[-1]
        return _and(xs)

    for hits, cl in groups.items():
        for audit, subj, _check, who, when, reason in hits:
            sn = _lower(short_names.get(subj) or "analysis")
            paras.append(f"Accepted, not passed: {results(cl)}. Each rests on the {sn} analysis, whose "
                         f"{AUDIT_NAMES.get(audit, audit)} raised a warning: nothing was found wrong, but something "
                         f"falls short of the audit's standard. {who} accepted the warning "
                         f"on {when}, recording why: “{reason}”")
    # What a warning means is one sentence, written once however many groups of warned results the
    # slide names: with every result warned it was five copies of it, which put the slide over the
    # height its slot allows. One group keeps it in that group's own paragraph.
    warn_groups = list(open_["WARN"].items())
    warn_note = ("A warning says something falls short of the audit's standard, and the project has neither "
                 "accepted it nor changed the analysis in answer. The audit records in the project repository "
                 "say what falls short.")
    for audits, cl in warn_groups:
        one = len(cl) == 1
        paras.append(f"A warning not yet accepted or acted on: {results(cl, True)}. The {_audits(audits)} of "
                     f"{'this result' if one else 'these results'} raised a warning."
                     + (f" {warn_note}" if len(warn_groups) == 1 else ""))
    if len(warn_groups) > 1:
        paras.append(warn_note)
    for audits, cl in open_["STALE"].items():
        one, several = len(cl) == 1, len(audits) > 1
        # Whether some audit of these results is current, and none of those found a warning.
        current = any(st and st not in ("STALE", "NOT_RUN") for c in cl
                      for st in (av_claims[c].get("audits") or {}).values())
        clean = current and not (set(cl) & warned)
        paras.append(f"To be audited again: {results(cl, True)}. The analysis behind {'this result' if one else 'these results'} "
                     f"was edited after {'its' if one else 'their'} {_audits(audits)} ran, so "
                     f"{'those audits' if several else 'that audit'} must run again before {'it speaks' if not several else 'they speak'} "
                     f"for the analysis as it is now. A rerun that is due is not a finding against a result"
                     + (f"; {'its' if one else 'their'} other audits, which are current, found nothing wrong." if clean
                        else "."))
    for audits, cl in open_["NOT_RUN"].items():
        one = len(cl) == 1
        res = "this result" if one else "these results"
        if audits == ("*",):
            paras.append(f"Not yet audited: {results(cl, True)}. No audit has run yet on the evidence for {res}, so none "
                         f"has passed {'it' if one else 'them'} or found anything wrong.")
        else:
            several = len(audits) > 1
            paras.append(f"Not yet audited: {results(cl, True)}. The {_audits(audits)} {'have' if several else 'has'} not "
                         f"run yet on the evidence for {res}, so {'they have' if several else 'it has'} neither passed "
                         f"{'it' if one else 'them'} nor found anything wrong.")
    if other_accepted:
        m = len(other_accepted)
        paras.append(f"Of the results named above, {m} also {'rests' if m == 1 else 'rest'} on warnings that the "
                     f"project accepted from other audits. The full deck names each accepted warning, with who "
                     f"accepted it, when and why.")
    rows = [av_claims[c] for c in claims if isinstance(av_claims[c].get("checks"), int)]
    unrun = [r for r in rows if (r.get("unchecked") or 0) > 0]
    if unrun:
        lo, hi = min(r["unchecked"] for r in unrun), max(r["unchecked"] for r in unrun)
        clo, chi = min(r["checks"] for r in unrun), max(r["checks"] for r in unrun)
        share = f"all {n}" if len(unrun) == n else f"{len(unrun)} of the {n}"
        paras.append(f"Not every check could be run. For {share} results, the audits could not "
                     f"perform {_count(lo, hi)} of the {_count(clo, chi)} checks on that result's evidence; the audit "
                     f"records in the project repository list each one.")
    return paras
