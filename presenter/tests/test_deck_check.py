import os
import sys

import yaml

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
import deck_check  # noqa: E402


def _project(tmp_path, checks, claims=("C001",), audit_at="2026-01-01T00:00:00+0000"):
    ws = tmp_path / "workspace"
    stats = ws / "audit" / "statistics" / "C001"
    stats.mkdir(parents=True)
    checks = [dict({"check_id": f"S-C001-{i}"}, **c) for i, c in enumerate(checks)]
    (stats / "audit.yaml").write_text(yaml.safe_dump({"evaluated_at": audit_at, "checks": checks}))
    deck = ws / "presentations" / "d"
    deck.mkdir(parents=True)
    (deck / "deck.yaml").write_text(yaml.safe_dump({"claims": list(claims)}))
    (deck / "d.pptx").write_text("")
    return str(ws), str(deck)


def _run(ws, deck, text, statuses=None, bundle_offset=0):
    built = os.path.getmtime(os.path.join(deck, "deck.yaml"))
    return deck_check.check_deck(ws, deck, {"C001": "PASS"} if statuses is None else statuses, None,
                                 built + bundle_offset, text_of=lambda _: text,
                                 slides_of=lambda _: [("Audits", ["Every result passed."])])


def test_qualifying_counts_only_passing_independent_methods(tmp_path):
    ws, _ = _project(tmp_path, [
        {"method": "independent_recompute", "status": "PASS"},
        {"method": "direct_calculation", "status": "PASS"},
        {"method": "source_implication", "status": "WARN"},
        {"method": "same_implementation", "status": "PASS"},
        {"method": "inspection", "status": "PASS"},
    ])
    assert deck_check.statistics_check_ids(ws, "C001") == ["S-C001-0", "S-C001-1"]
    assert deck_check.statistics_check_ids(ws, "C999") == []


def test_missing_verification_lines_flagged(tmp_path):
    ws, deck = _project(tmp_path, [{"method": "independent_recompute", "status": "PASS"}])
    problems, _ = _run(ws, deck, "a result slide")
    assert any("PRE-M04" in p for p in problems)
    problems, _ = _run(ws, deck, deck_check.LINE + " by checking:\nChecked: x\nCompared with: y\n"
                                  "Audit: S-C001-0, independent recomputation: PASS.")
    assert problems == []


def test_verification_entry_cut_short_flagged(tmp_path):
    """The CAR deck clipped entries with an ellipsis to force them onto one line."""
    ws, deck = _project(tmp_path, [{"method": "independent_recompute", "status": "PASS"}])
    entry = deck_check.LINE + " by checking:\nChecked: the module mean\nCompared with: raw co…\nAudit: S-C001-0, PASS"
    problems, _ = _run(ws, deck, entry)
    assert any("ellipsis" in p for p in problems)
    whole = entry.replace("raw co…", "raw per-cell counts")
    problems, notes = _run(ws, deck, whole + "\na title that was clipp…")
    assert problems == [] and any("PRE-M08" in n for n in notes)


def test_auditors_own_elided_quotation_is_not_a_cut(tmp_path):
    """C046's statistics audit quotes the statement as 'lies below the straight line ... by 35.64';
    the entry copies that, and only an ellipsis the audit record lacks is a cut."""
    quote = "read against the statement's 'lies below the straight line ... by 35.64 ... (34.20 to 36.93)' and the rest"
    ws, deck = _project(tmp_path, [{"method": "independent_recompute", "status": "PASS", "description": quote}])
    entry = deck_check.LINE + " by checking:\nChecked: " + quote + "\nCompared with: y\nAudit: S-C001-0, PASS"
    problems, _ = _run(ws, deck, entry)
    assert problems == []
    problems, _ = _run(ws, deck, entry.replace("straight line ... by", "straight ... by"))
    assert any("ellipsis" in p for p in problems)


def test_non_pass_claim_noted(tmp_path):
    ws, deck = _project(tmp_path, [])
    _, notes = _run(ws, deck, "", statuses={"C001": "FAIL"})
    assert notes and "FAIL" in notes[0]
    _, notes = _run(ws, deck, "", statuses={})
    assert "missing from audit view" in notes[0]


def test_pass_resting_on_unaudited_evidence_noted(tmp_path):
    view = {"subjects": [{"subject": "A01", "audits": {"transformation": "PASS"}},
                         {"subject": "A02", "audits": {"transformation": None, "figure": None}}],
            "claims": [{"claim_id": "C001", "overall": "PASS", "evidence": ["A01", "A02"]},
                       {"claim_id": "C002", "overall": "not audited", "evidence": ["A02"]},
                       {"claim_id": "C003", "overall": "PASS", "evidence": ["A01"]}]}
    unaudited = deck_check.unaudited_evidence(view)
    assert unaudited == {"C001": ["A02"]}
    ws, deck = _project(tmp_path, [])
    built = os.path.getmtime(os.path.join(deck, "deck.yaml"))
    _, notes = deck_check.check_deck(ws, deck, {"C001": "PASS"}, None, built,
                                     text_of=lambda _: "", unaudited=unaudited)
    assert len(notes) == 1 and "A02" in notes[0] and "PASS" in notes[0]


def test_bundle_from_another_pass_flagged(tmp_path):
    ws, deck = _project(tmp_path, [])
    problems, _ = _run(ws, deck, "", bundle_offset=-3600)
    assert any("PRE-M03" in p for p in problems)


VIEW = {"claims": [{"claim_id": "C001", "audits": {"statistics": "PASS"}, "overall": "PASS"}],
        "subjects": [{"subject": "F01", "audits": {"figure": "PASS"}}]}


def _current_deck(tmp_path):
    """A deck whose deck.yaml records its three inputs (contract 0.1.54) as they now stand."""
    ws, deck = _project(tmp_path, [])
    root = tmp_path / "workspace"
    (root / "claims").mkdir(exist_ok=True)
    (root / "claims" / "claims.yaml").write_text("claims: []\n")
    fig = root / "figures" / "F01_thing"
    fig.mkdir(parents=True)
    (fig / "manifest.yaml").write_text("figure_id: F01\n")
    (tmp_path / "workspace" / "presentations" / "d" / "audit_view_snapshot.yaml").write_text(yaml.safe_dump(VIEW))
    sha = lambda p: deck_check._sha256(str(p))
    d = os.path.join(deck, "deck.yaml")
    with open(d, "w") as f:
        yaml.safe_dump({"claims": ["C001"], "figures": ["F01"], "inputs": {
            "audit_view_snapshot": {"path": "audit_view_snapshot.yaml", "sha256": sha(os.path.join(deck, "audit_view_snapshot.yaml"))},
            "claims_file": {"path": "../../claims/claims.yaml", "sha256": sha(root / "claims" / "claims.yaml")},
            "figures": [{"id": "F01", "sha256": sha(fig / "manifest.yaml")}]}}, f)
    return ws, deck, root


def _currency(ws, deck, view):
    built = os.path.getmtime(os.path.join(deck, "deck.yaml"))
    return deck_check.check_deck(ws, deck, {"C001": "PASS"}, view, built, text_of=lambda _: "")[0]


def test_reaudit_confirming_statuses_leaves_deck_current(tmp_path):
    """Contract 0.1.54: a newer audit result that changes no status is not a reason to rebuild."""
    ws, deck, root = _current_deck(tmp_path)
    (root / "audit" / "statistics" / "C001" / "audit.yaml").write_text("evaluated_at: '2999-01-01T00:00:00+0000'\n")
    assert _currency(ws, deck, VIEW) == []


def test_changed_status_claims_or_figure_makes_deck_stale(tmp_path):
    ws, deck, root = _current_deck(tmp_path)
    moved = {"claims": [dict(VIEW["claims"][0], overall="WARN")], "subjects": VIEW["subjects"]}
    assert any("claim C001" in p and "PRE-B04" in p for p in _currency(ws, deck, moved))
    (root / "claims" / "claims.yaml").write_text("claims: []\n# edited\n")
    assert any("claims.yaml has changed" in p for p in _currency(ws, deck, VIEW))
    (root / "figures" / "F01_thing" / "manifest.yaml").write_text("figure_id: F01\nnew: 1\n")
    assert any("F01's manifest.yaml has changed" in p for p in _currency(ws, deck, VIEW))


def test_deck_without_recorded_inputs_cannot_be_read_current(tmp_path):
    ws, deck = _project(tmp_path, [])
    assert any("records no inputs.audit_view_snapshot, inputs.claims_file, inputs.figures" in p
               for p in _currency(ws, deck, VIEW))


def test_collaborators_deck_must_show_no_check(tmp_path):
    """PRE-U11: the collaborators deck leaves every independent check out, so none is expected
    and any entry, count or description of one is flagged."""
    ws, deck = _project(tmp_path, [{"method": "independent_recompute", "status": "PASS"}])
    (tmp_path / "workspace" / "presentations" / "d" / "deck.yaml").write_text(
        yaml.safe_dump({"audience": "collaborators", "claims": ["C001"]}))
    problems, _ = _run(ws, deck, "a result slide\nOne manufacturing sample per arm, so independent replication is needed")
    assert problems == []
    for shown in [deck_check.LINE + " by checking:", "Independent verification: 1 check in the statistics audit of C001",
                  "What is an independent check?  An audit check that reached the result"]:
        problems, _ = _run(ws, deck, "a result slide\n" + shown)
        assert any("PRE-U11" in p for p in problems), shown


def _bounded(tmp_path, ws, observed_bound=True):
    """Claim C001 cites A90, whose step 2 declares nondeterminism.bound; its transformation audit
    holds a check of that step, a check of an unbounded step and a non-step check."""
    root = tmp_path / "workspace"
    (root / "claims").mkdir(exist_ok=True)
    (root / "claims" / "claims.yaml").write_text(yaml.safe_dump({"claims": [
        {"claim_id": "C001", "evidence": [{"id": "A90"}, {"id": "F90"}]}]}))
    a = root / "artifacts" / "A90_thing"
    a.mkdir(parents=True)
    (a / "manifest.yaml").write_text(yaml.safe_dump({"artifact_id": "A90", "operation": {"steps": [
        {"kind": "normalize"},
        {"kind": "cluster", "nondeterminism": {"bound": "adjusted Rand index between two seeds at least 0.6."}},
        {"kind": "cluster", "nondeterminism": {"bound": "neighbour agreement at least 0.9. Between seeds: "
                                                         "adjusted Rand index at least 0.6."}},
        {"kind": "aggregate", "nondeterminism": {"bound": "value equal between two runs byte for byte."}},
        {"kind": "embed", "nondeterminism": {"bound": "a bound on some quantity no rule names, at least 0.5."}}]}}))
    t = root / "audit" / "transforms" / "A90"
    t.mkdir(parents=True)
    (t / "audit.yaml").write_text(yaml.safe_dump({"evaluated_at": "2026-01-01T00:00:00+0000", "checks": [
        {"check_id": "T-A90-step-1", "status": "PASS", "method": "independent_recompute", "expected": "declared bound"},
        {"check_id": "T-A90-step-2", "status": "PASS", "method": "independent_recompute",
         "expected": "ARI >= 0.60 (declared bound)",
         "observed": "12 clusters; seed-stability ARI 0.81" if observed_bound else "12 clusters"},
        {"check_id": "T-A90-step-3", "status": "PASS", "method": "independent_recompute",
         "expected": "fraction agreeing >= 0.900 (declared bound); ARI >= 0.60",
         "observed": "0.95 of 500 sampled units agree with their neighbourhood's plurality label"},
        {"check_id": "T-A90-step-4", "status": "PASS", "method": "direct_calculation",
         "expected": "equal to the rounded recomputation (the declared bound)", "observed": "max |diff| 0"},
        {"check_id": "T-A90-step-5", "status": "PASS", "method": "independent_recompute",
         "expected": "the declared bound", "observed": "value 0.7"},
        {"check_id": "T-A90-shape", "status": "PASS", "method": "direct_calculation", "expected": "bound"}]}))


def _entry(cid):
    return f"{deck_check.LINE} by checking:\nChecked: x\nCompared with: y\nAudit: {cid}, independent recomputation: PASS."


def test_declared_bound_check_is_on_the_claim(tmp_path):
    """Contract 0.1.52: a transformation check of an evidence artifact is on the claim when the
    step it checks declares nondeterminism.bound and it measured that bound; no other is."""
    ws, deck = _project(tmp_path, [{"method": "independent_recompute", "status": "PASS"}])
    _bounded(tmp_path, ws)
    assert deck_check.bound_check_ids(ws, "A90") == ["T-A90-step-2"]
    assert deck_check.checks_on_claims(ws, ["C001"]) == {"S-C001-0", "T-A90-step-2"}
    problems, _ = _run(ws, deck, _entry("S-C001-0"))
    assert any("T-A90-step-2" in p and "no entry" in p for p in problems), problems
    problems, _ = _run(ws, deck, _entry("S-C001-0") + "\n" + _entry("T-A90-step-2"))
    assert problems == [], problems
    problems, _ = _run(ws, deck, _entry("S-C001-0") + "\n" + _entry("T-A90-step-2") + "\n" + _entry("T-A90-shape"))
    assert any("does not put" in p and "T-A90-shape" in p for p in problems), problems


def test_bound_not_measured_is_not_on_the_claim(tmp_path):
    ws, _ = _project(tmp_path, [])
    _bounded(tmp_path, ws, observed_bound=False)
    assert deck_check.bound_check_ids(ws, "A90") == []


def test_bound_qualifies_only_when_every_quantity_is_measured(tmp_path):
    """Contract 0.1.53: step 3's check measured one of its bound's two quantities, step 4's bound is
    equality between two runs, which no transformation check measures, and step 5's bound names no
    quantity a rule can recognise; none is on the claim."""
    ws, _ = _project(tmp_path, [])
    _bounded(tmp_path, ws)
    assert deck_check.bound_check_ids(ws, "A90") == ["T-A90-step-2"]
    assert deck_check.bound_measured("neighbour agreement at least 0.9. Between seeds: adjusted Rand index at least 0.6.",
                                     "0.98 of 500 sampled units agree; seed-stability ARI 0.715 (seed 100: 13 clusters)")


def _collab(tmp_path, names=None):
    ws = tmp_path / "workspace"
    deck = ws / "presentations" / "c"
    deck.mkdir(parents=True)
    (deck / "slides.json").write_text(__import__("json").dumps({"claim_names": names or {}}))
    (deck / "deck.yaml").write_text(yaml.safe_dump({"audience": "collaborators", "claims": ["C001", "C003"],
                                                    "slide_text": "slides.json"}))
    (deck / "c.pptx").write_text("")
    return str(ws), str(deck)


def _run_collab(ws, deck, slides, statuses):
    built = os.path.getmtime(os.path.join(deck, "deck.yaml"))
    return deck_check.check_deck(ws, deck, statuses, None, built, text_of=lambda _: "",
                                 slides_of=lambda _: slides)


def test_collaborators_deck_carries_no_chain(tmp_path):
    ws, deck = _collab(tmp_path, {"C003": "the interferon gene sets"})
    clean = [("Title", ["T"]), ("Figure 1 F29", ["CD8A and HSPA1A rise"]),
             ("Audits", ["Every result passed every audit, except the interferon gene sets: ACCEPTED"])]
    statuses = {"C001": "PASS", "C003": "ACCEPTED"}
    problems, notes = _run_collab(ws, deck, clean, statuses)
    assert problems == [] and any("audit slide must name it" in n for n in notes)
    dirty = clean + [("Figure 2 F12", ["as A12c calls (C017): PASS"]), ("Provenance 1 F29", ["x"])]
    problems, _ = _run_collab(ws, deck, dirty, statuses)
    assert any("A12c" in p and "C017" in p for p in problems)
    assert any("audit status beside a result" in p for p in problems)
    assert any("processing chain" in p for p in problems)


def test_collaborators_deck_limits_and_audit_statement(tmp_path):
    ws, deck = _collab(tmp_path, {"C003": "the interferon gene sets"})
    figs = [(f"Figure {k} {page}F{k:02d}", ["x"]) for k in range(1, 12) for page in ("text ", "")]
    problems, _ = _run_collab(ws, deck, figs + [("Audits", ["nothing named"])],
                              {"C001": "WARN", "C003": "ACCEPTED"})
    assert any("11 figures" in p for p in problems)
    assert any("C001 is WARN" in p for p in problems)
    assert any("C003 is ACCEPTED but the audit slide does not name it" in p for p in problems)
    problems, _ = _run_collab(ws, deck, figs[:3], {"C001": "PASS", "C003": "PASS"})
    assert any("0 audit-statement slides" in p for p in problems)
    # Ten figures on twenty pages are within the cap.
    problems, _ = _run_collab(ws, deck, figs[:20] + [("Audits", ["x"])], {"C001": "PASS", "C003": "PASS"})
    assert not any("figures, more than" in p for p in problems)


def test_the_audits_are_read_from_each_auditors_own_folder(tmp_path):
    # In a project with one folder per agent no audit is under the workspace: read from there, every
    # entry a full deck shows was reported as a check the contract does not put on its claims.
    ws = tmp_path / "analysis" / "output"
    ws.mkdir(parents=True)
    stats = tmp_path / "statistics" / "output" / "C001"
    stats.mkdir(parents=True)
    (stats / "audit.yaml").write_text(yaml.safe_dump({"checks": [
        {"check_id": "S-C001-numbers", "method": "direct_calculation", "status": "PASS", "observed": "12 of 12"}]}))
    assert deck_check.statistics_check_ids(str(ws), "C001") == ["S-C001-numbers"]
    assert "12 of 12" in deck_check.audit_texts(str(ws))


def test_a_deck_set_to_leave_the_audit_slide_out(tmp_path):
    ws, deck = _collab(tmp_path, {"C003": "the interferon gene sets"})
    held = yaml.safe_load(open(os.path.join(deck, "deck.yaml")))
    held["audit_statement_slide"] = False
    yaml.safe_dump(held, open(os.path.join(deck, "deck.yaml"), "w"))
    figs = [("Figure 1 text F01", ["x"]), ("Figure 1 F01", ["x"])]
    problems, notes = _run_collab(ws, deck, figs, {"C001": "WARN", "C003": "ACCEPTED"})
    assert not any("audit-statement slides" in p or "audit slide" in p for p in problems)
    assert any("companion document names it" in n for n in notes)
    # The slide coming back, and a failed claim, are each still refused.
    problems, _ = _run_collab(ws, deck, figs + [("Audits", ["x"])], {"C001": "PASS", "C003": "PASS"})
    assert any("1 audit-statement slides, not none" in p for p in problems)
    problems, _ = _run_collab(ws, deck, figs, {"C001": "FAIL", "C003": "PASS"})
    assert any("C001 is FAIL" in p for p in problems)


def test_a_figure_split_over_lettered_slides_counts_once(tmp_path):
    # The user's figure 9 over three slides, 9A to 9C (2026-10-14): ten numbered figures on twelve.
    ws, deck = _collab(tmp_path)
    figs = [(f"Figure {k} {page}F{k:02d}", ["x"]) for k in list(range(1, 9)) + [10] for page in ("text ", "")]
    figs += [(f"Figure 9{x} {page}F3{n}", ["x"]) for n, x in enumerate("ABC") for page in ("text ", "")]
    problems, _ = _run_collab(ws, deck, figs + [("Audits", ["x"])], {"C001": "PASS", "C003": "PASS"})
    assert not any("figures, more than" in p for p in problems)


# Retired vocabulary in the slide text the Presenter writes (PRE-M12). On 2026-10-03 and 2026-10-05
# searches by hand for retired terms missed places and were reported in two separate outbox items;
# the terms are now read from the project's own rules and searched for every time.
CLAUDE_MD = '''
* BRU-G05: Call per-cell depth "unique UMIs" in every reader-facing text:
  claims, captions, figure labels, documents and slides. Never "UMI counts",
  "read counts" or a bare "counts" (the user's decision, 2026-09-28).
* BRU-G06: Call the cells of the T-cell compartment "T cells" in every
  reader-facing text. Never "lymphocytes", "white blood cells", "immune cells"
  or "the T compartment" for them (the user's decision, 2026-10-06).
* BRU-G07: Call the gene-by-gene comparison of arms (A20, F20) a "gene-level
  expression effect-size analysis" in every reader-facing text. Never
  "differential expression" or "DE": there is one manufacturing sample per arm,
  so it is not replicated inference (the user's decision, 2026-10-06). Stored
  names (`20_de.R`, `A20_de_effect_sizes`, `F20_de`) stay.
* BRU-G08: Never name data, an analysis step or a group of cells by its
  artifact ID in reader-facing text.
'''


def test_retired_terms_read_from_the_project_rules():
    terms, unchecked = deck_check.retired_terms(CLAUDE_MD)
    assert [t for _, t in terms] == ["UMI counts", "read counts", "lymphocytes", "white blood cells",
                                     "immune cells", "the T compartment", "differential expression", "DE"]
    assert terms[0][0] == "BRU-G05" and terms[-1][0] == "BRU-G07"
    # A bare word cannot be told from its legitimate uses by a program; it is reported, not searched.
    assert unchecked == [("BRU-G05", "counts")]


def test_retired_term_in_slide_text_flagged():
    terms, _ = deck_check.retired_terms(CLAUDE_MD)
    slides = {"slides": [{"figure": "F20", "q": "Which genes differ between arms?",
                          "answer": "A differential expression analysis of lymphocytes.",
                          "methods": ["DE by arm; cells with 3,000 UMI counts or more."],
                          "legend_cut": {"P001": ["immune cells"]}}],
              "context": [{"q": "Q", "blocks": [["What is known?", "Immune cells are counted."]]}]}
    found = deck_check.vocabulary_problems(slides, terms)
    joined = "\n".join(found)
    assert "'differential expression'" in joined and "'lymphocytes'" in joined
    assert "'DE'" in joined and "'UMI counts'" in joined and "'immune cells'" in joined
    assert "slides[0].answer" in joined and "context[0].blocks[0][1]" in joined
    # legend_cut holds spans deleted from the manifest's own legend: quoted text, not slide text.
    assert "legend_cut" not in joined


def test_permitted_forms_not_flagged():
    terms, _ = deck_check.retired_terms(CLAUDE_MD)
    slides = {"slides": [{"q": "Which genes differ?", "answer": "A gene-level expression effect-size analysis "
                          "(20_de.R); deeper cells; unique UMIs; DEPTH; IDE; the T cells."}]}
    assert deck_check.vocabulary_problems(slides, terms) == []


def _pack(tmp_path, texts, claims):
    from pptx import Presentation
    ws = tmp_path / "workspace"
    (ws / "claims").mkdir(parents=True)
    (ws / "claims" / "claims.yaml").write_text("claims: []\n")
    pack = ws / "presentations" / "p"
    pack.mkdir(parents=True)
    prs = Presentation()
    sl = prs.slides.add_slide(prs.slide_layouts[6])
    for k, t in enumerate(texts):
        sl.shapes.add_textbox(0, k * 100000, 100000, 100000).text_frame.text = t
    prs.save(str(pack / "p.pptx"))
    inputs = {"figures": []}
    if claims:
        inputs["claims_file"] = {"path": "../../claims/claims.yaml",
                                 "sha256": deck_check._sha256(str(ws / "claims" / "claims.yaml"))}
    (pack / "pack.yaml").write_text(yaml.safe_dump({"claims": list(claims), "inputs": inputs}))
    return str(ws), str(pack), ws


def test_a_pack_may_name_the_claims_it_records_and_nothing_else(tmp_path):
    ws, pack, root = _pack(tmp_path, ["Claim C002 (status stated; audits: PASS).", "A006 holds; C009 too."], ["C002"])
    problems = deck_check.check_pack(ws, pack)
    assert len(problems) == 1 and "A006" in problems[0] and "C009" in problems[0] and "C002" not in problems[0]
    (root / "claims" / "claims.yaml").write_text("claims: [changed]\n")
    assert any("not current" in p for p in deck_check.check_pack(ws, pack))


def test_a_pack_without_claims_still_shows_no_claim_and_no_status(tmp_path):
    ws, pack, _ = _pack(tmp_path, ["Claim C002 (audits: PASS)."], [])
    problems = deck_check.check_pack(ws, pack)
    assert any("C002" in p for p in problems) and any("audit status" in p for p in problems)
