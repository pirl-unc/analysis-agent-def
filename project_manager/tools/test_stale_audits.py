#!/usr/bin/env python3
"""Self-test for stale_audits.py.

What it pins are the two mistakes the tool exists to prevent: a claim's row carries
a STALE for an audit whose subject rows show nothing, so reading only the subject
rows dispatches too few audits (2026-10-07, twice); and a project no audit has
evaluated has nothing stale, so reading only for staleness called it current
(2026-10-08, Hess_DH82_Neoantigen_2026).

    python3 /agent_lib/tools/test_stale_audits.py
"""
import pathlib
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import manager_paths as mp  # noqa: E402
import stale_audits as sa

FAILED = []


def expect(ok, what):
    print(("ok    " if ok else "FAIL  ") + what)
    if not ok:
        FAILED.append(what)


def main():
    # The failure this tool exists to prevent: the subject rows look clean for an
    # audit that does not evaluate subjects, while the claim rows are stale for it.
    view = {
        "claims": [{"claim_id": "C038", "audits": {"rationale": "PASS", "statistics": "STALE"}}],
        "subjects": [{"subject": "A28", "audits": {"rationale": "PASS", "statistics": None}}],
    }
    s, closed = sa.stale(view)
    expect(s == {"statistics": ["C038 (STALE)"]} and closed == {},
           f"a claim row's STALE is found where the subject row shows nothing: {s}")

    # Both kinds of row contribute, and each audit is named once with its rows.
    view2 = {
        "claims": [{"claim_id": "C01", "audits": {"rationale": "STALE"}}],
        "subjects": [{"subject": "A01", "audits": {"rationale": "STALE", "figure": "PASS"}}],
    }
    s, _ = sa.stale(view2)
    expect(s == {"rationale": ["C01 (STALE)", "A01 (STALE)"]},
           f"a claim row and a subject row are reported together: {s}")

    # A column name maps to the agent the request goes to.
    cols = {"rationale": "STALE", "reproducibility": "STALE", "transformation": "STALE",
            "statistics": "STALE", "figure": "STALE"}
    s, _ = sa.stale({"subjects": [{"subject": "A01", "audits": cols}]})
    expect(sorted(s) == ["figure_fidelity", "rationale", "reproducibility", "statistics",
                         "transformation_fidelity"],
           f"every column maps to its agent's name: {sorted(s)}")

    # PASS, ACCEPTED, WARN and an audit that does not apply are not work to dispatch.
    s, _ = sa.stale({"subjects": [{"subject": "A01", "audits": {
        "rationale": "PASS", "reproducibility": "ACCEPTED", "transformation": "WARN",
        "statistics": None, "figure": "-"}}]})
    expect(s == {}, f"only STALE and NOT_RUN are dispatched, not WARN or PASS: {s}")

    # NOT_RUN on a subject the view says the auditor's rules close is the known
    # audit_view.py defect, not work; anything not named there stays reported.
    closed_line = ("closed: 2 finding(s) the auditor's own rules close, not the analysis's "
                   "to answer: F-F14c-points-D, F-F14d-points-D")
    view3 = {"subjects": [{"subject": "F14c", "audits": {"figure": "NOT_RUN"}},
                          {"subject": "F20", "audits": {"figure": "NOT_RUN"}}]}
    s, closed = sa.stale(view3, closed_line)
    expect(s == {"figure_fidelity": ["F20 (NOT_RUN)"]}
           and closed == {"figure_fidelity": ["F14c (NOT_RUN)"]},
           f"a closed finding is set aside and an open NOT_RUN is kept: {s}, {closed}")
    s, closed = sa.stale(view3, "")
    expect(len(s.get("figure_fidelity", [])) == 2 and closed == {},
           "with no closed line readable, both stay reported, which errs towards auditing")

    # The second failure: a project no audit has ever evaluated. Every column is null
    # on every row, nothing is stale, and the tool used to call that current.
    nulls = {"rationale": None, "reproducibility": None, "transformation": None,
             "statistics": None, "figure": None}
    view4 = {"claims": [{"claim_id": "C001", "audits": dict(nulls)}],
             "subjects": [{"subject": "A001", "audits": dict(nulls)}]}
    s, _ = sa.stale(view4)
    never, known = sa.unaudited(view4)
    expect(s == {}, f"a never-audited project has nothing stale, which is why it was missed: {s}")
    expect(sorted(never) == ["figure_fidelity", "rationale", "reproducibility", "statistics",
                             "transformation_fidelity"]
           and never["rationale"] == ["C001 (never audited)", "A001 (never audited)"]
           and known is False,
           f"every audit is named for a project with no results, both kinds of row: {never}")

    # A null column on a row other audits have evaluated means that audit does not
    # apply there. It is not a never-audited row, and the figure audit is not
    # dispatched for a claim it does not evaluate.
    view5 = {"claims": [{"claim_id": "C001", "audits": {"rationale": "PASS", "figure": None}},
                        {"claim_id": "C002", "audits": {"rationale": None, "figure": None}}],
             "subjects": [{"subject": "A001", "audits": {"rationale": "PASS"}}]}
    never, known = sa.unaudited(view5)
    expect(never == {"rationale": ["C002 (never audited)"]} and known is True,
           f"only the row null in every column is never audited, and applicability is read: {never}")

    # A row with no audits key at all is not a never-audited row: there is nothing to
    # dispatch against, and inventing work from a missing field would be a false alarm.
    expect(sa.unaudited({"claims": [{"claim_id": "C001"}]}) == ({}, True),
           "a row carrying no audits field at all reports nothing")

    # The contract is the one this session binds, not a version searched for among
    # the releases: a manager reads its project by the contract its agents read it by.
    # A contract folder with no audit view is a project this tool cannot read at all,
    # which is reported rather than guessed around.
    with tempfile.TemporaryDirectory() as d:
        contract = pathlib.Path(d) / "contract"
        (contract / "tools").mkdir(parents=True)
        expect(sa.view_rows(pathlib.Path(d), contract) is None,
               "a contract folder with no audit_view.py reads no view")
        expect(sa.view_rows(pathlib.Path(d), None) is None,
               "and no contract at all reads no view")

    # The fourth failure: a project whose audit round the user has held until the
    # analysis is final. Listing its rows reads as work owed, which is how the
    # same round was offered to him twice in one evening (D-275). The hold is in the
    # project's own registry, which is what a manager's session can read, and the
    # tool names it, dispatches nothing, and exits 0 rather than reporting that no
    # view could be read.
    import contextlib
    import io
    with tempfile.TemporaryDirectory() as d:
        proj = pathlib.Path(d)
        (proj / "meta_data").mkdir()
        (proj / "meta_data" / "agent_registry.yaml").write_text(
            "short: hess\naudits: when_final\nagents:\n  - name: rationale\n"
            "    short: rationale\n")
        expect(mp.audits_held(proj) is True, "the hold is read from the project's own registry")
        argv = sys.argv
        buf = io.StringIO()
        sys.argv = ["stale_audits.py", "--project", str(proj)]
        with contextlib.redirect_stdout(buf):
            rc = sa.main()
        sys.argv = argv
        said = buf.getvalue()
        expect(rc == 0 and "held until the analysis is final" in said,
               f"a held project is named as held and exits 0: {said.strip()!r} ({rc})")
        expect("row(s)" not in said and "NOT DISPATCHABLE" not in said,
               "and none of its rows is listed")
        buf = io.StringIO()
        sys.argv = ["stale_audits.py", "--project", str(proj), "--names"]
        with contextlib.redirect_stdout(buf):
            sa.main()
        sys.argv = argv
        expect(buf.getvalue().strip() == "", "and it names no agent to dispatch")

        # A project with no hold in its registry is not held.
        (proj / "meta_data" / "agent_registry.yaml").write_text("short: hess\n")
        expect(mp.audits_held(proj) is False,
               "a project whose registry says nothing about audits is not held")

    print(f"\n{len(FAILED)} failure(s)" if FAILED else "\nall checks passed")
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main())
