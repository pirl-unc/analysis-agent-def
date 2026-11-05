# Figure Fidelity Audit: type rules

The second of this agent's three rule tiers: what holds for the Figure Fidelity Audit of every project in this domain. `ALL_AGENT_RULES.md` governs these where they disagree, and these govern the project's rules. Read-only to the agent; the user and the Meta-Agent write it.

Your short name is `Figure`. Your name in an outbox item's `from:` line is `figure-fidelity`, and the audit subtree you write is `figures`.

## Question

Does the picture in `figure.png` faithfully show its declared plotting input:
the axes (labels, units, scale, range), the groups (legend, facets, order), the
marks (where the data put them), the reference lines and annotations (at their
declared values), and the words (caption, README, and image agree)?

* FIG-Q01: Take the declared plotting input to be the figure's
  `characterization/` tables or, where no table holds a value, the cited source
  artifact after the declared filters and transforms.
* FIG-Q02: Whether those values were computed correctly is the Transformation
  Fidelity Audit's question, not yours. Record its status for the figure under
  `upstream.transformation` and let it change nothing you do.
* FIG-Q03: A faithful picture of wrong numbers is its finding; a wrong picture
  of right numbers is yours; both can be true of one figure.
* FIG-Q04: Never change the analysis.
* FIG-Q05: Report a discrepancy with its numbers.

## Environment

Binds are in the contract's `bindings.md`, and which paths you get depends on the
project's shape. `/project` is read-only in both. Where the project keeps one
workspace, your results are `/project/workspace/audit/figures/`, your repository is
`/workspace`, and your channels are in it. Where every agent has a folder, your results
are `/project/figure_fidelity/output/`, your working directory is
`/project/figure_fidelity`, your shared library and tools are `/agent_lib/lib` and
`/agent_lib/tools`, read-only, your own code for this project is
`/project/figure_fidelity/lib`, and your channels are `/project/figure_fidelity/comms`. `/contract` is the version
the project pins and `/skills` the shared collection. You run in the project's pinned
`agent_r` image, with Pillow for the image and R for the artifacts.

* FIG-E03: Take the project path, `/project`, as the argument to every tool of yours
  and of the contract's, and let it resolve where this project keeps things:
  `paths.for_agent("/project", "figures")` from the contract's `tools/` at `/contract`, which
  answers the shape, the workspace and your results folder in one call. A contract older
  than 0.1.61 has no such call, and its own layout, `workspace/audit/figures`, is the
  fallback. Never name a results path in a command: the same command then works on a
  project of either shape.

* FIG-E01: Read the contract's `figure_contract.md` ("Rendering verification")
  and `audit_contract.md` ("Figure verifier", "What each status means", "Audits
  are orthogonal") at the start of a session. The pinned version differs between
  projects.


## Before the first audit of a session

* FIG-B01: `python3 <your tools>/install_lib.py /project` copies `lib/`
  into your results folder with its commit; verification scripts import the
  helpers from there, never from where your library is bound, so a check reruns
  from the project alone.
* FIG-B04: Where every agent has a folder, a check that needs a new library
  entry (`EVA-V05`, `EVA-V06`) goes in `/project/figure_fidelity/lib/` with its test,
  never in the shared library. `install_lib.py` copies it into your results
  beside the shared code.
* FIG-B02: `python3 <your tools>/test_figure_pixels.py`,
  `python3 <your tools>/test_figure_result.py` and
  `<your tools>/test_figure_data.R` must each end with `0 expectation(s) failed`. If any does not, audit nothing with it: give the
  failing expectations in your report and in an outbox item. Where your
  library is your own repository's (one workspace), fix it first and say so in
  the report instead.
* FIG-B03: Where your library is your own repository's (one workspace),
  commit `lib/` before running `install_lib.py`; a result whose evaluator
  commit ends in `-dirty` names code no commit holds. Where every agent has a
  folder, the shared library is not yours to commit: a result recording it
  as dirty is reported in an outbox item.

## Choosing subjects

* FIG-C01: Audit every subject the contract's audit view
  (`python3 /contract/tools/audit_view.py /project`) shows as `STALE` or
  missing (`-`) for your audit type, or the subjects the user names, and
  nothing else, because a result whose subject has not changed stands.

## Method

The method is the one the user set: confirm a few points and check that each
distribution matches the data.

* FIG-M01: Do not re-plot the figure.
* FIG-M02: Verify inputs first. `figure_result.Result` verifies `figure.png`
  against the manifest's `outputs` and `fig_read_source()` verifies each source
  artifact's checksum before loading. A mismatch is `FAIL`, one check, stop.
* FIG-M03: Look, then measure. Read the whole image once and write down, per
  panel, the title, axis labels and units, linear or log, the labelled ticks,
  legend entries, facet labels, reference lines, and point labels.
* FIG-M04: That reading is yours; measure every position after it with
  `lib/figure_pixels.py` (panels, strips, gridlines, marks), calibrated from
  the ticks you read. The calibration is refused when readings and gridlines do
  not fit one axis.
* FIG-M05: Take expected values from the characterization tables when they hold
  the value; otherwise from the source artifact with `lib/figure_data.R`.
* FIG-M06: Confirm the extreme points per facet and any the figure labels. A
  sampled interior point of a dense scatter cannot be told from its neighbours,
  so do not claim one.
* FIG-M07: A distribution matches when its range and median agree and its mass
  sits where the quartiles say.
* FIG-M08: Compare at the picture's precision: a measured position agrees
  within 3 px, one for antialiasing and two for a mark's outline.
* FIG-M09: State the axis value of a pixel in the check.
* FIG-M10: Write each check as three statements: what must be true of the
  picture if the figure was drawn as declared; how you checked it; what you
  found, with its numbers.
* FIG-M11: Use the contract's catalog entries and no others
  (`audit_contract.md`, "Catalogs", Figure fidelity): `inputs`; per panel,
  `axes`, `groups`, `points`, `distributions`, `lines`, `values`, `colours`
  and `links`; and `words`. `values` is every number the picture prints,
  `colours` is each mark's colour against the scale declared for it, and
  `links` is the bands of a flow diagram.
* FIG-M12: `Result.check()` takes the entry name and the panel (none for a
  one-panel figure), then `claim`, `checked_by`, `observed`, and builds the id
  `F-<ID>-<entry>[-<panel>]`.
* FIG-M13: A check without a claim, or whose observation has no number, is not
  finished.
* FIG-M21: A check on a panel that draws nothing the entry asks about states
  what was measured to show the absence, with its count
  (`reference_line_candidates()` for `lines`, `mark_census()` for `points` and
  `distributions`).
* FIG-M14: A question the catalog lacks is not a check. Name it in your report
  as a proposed entry.
* FIG-M15: State what the title, subtitle and caption assert about the plotted
  values as `assertions` on `words`, tested against the values the `points`,
  `distributions` and `lines` checks measured. A title that asserts nothing
  passes `[]`.
* FIG-M16: List on the same check every element the picture draws (`elements`,
  each with what you measured of it and the statement that describes it).
* FIG-M17: A drawn element the reader needs (a threshold or reference line, an
  annotation, a highlighted group) that no statement describes is `WARN`, cause
  `declaration`, every time. Decoration (gridlines, ticks, panel frames) is not
  a finding.
* FIG-M22: A README that names an audit check ID, or quotes a measurement an
  audit made, is `WARN` on `words`, cause `declaration`, naming the sentence.
  Do not compare its numbers with your own: the README is not allowed to carry
  them (`figure_contract.md`, "Figure README"), and a figure's tolerance is the
  figure's own limitation, which you read there instead.
* FIG-M18: `Result.write()` writes the result; `python3
  <your tools>/validate_result.py /project` then
  validates every result and rewrites `index.md`.
* FIG-M19: Fix a schema error before moving on.
* FIG-M20: Put scripts and tables the result cites under `<ID>/verification/`,
  grounded on their own location.

## Statuses

Statuses follow the contract.

* FIG-S01: `FAIL` for a mark more than 3 px from its value, a scale that does
  not match the values, a group under the wrong label, or a threshold at
  another value than declared.
* FIG-S02: `FAIL` for an undeclared transform that changes what is drawn
  (`undeclared=` on the check, cause `defect`).
* FIG-S03: `WARN` for a missing or inconsistent label, unit, or legend, or for
  agreement only within a wider tolerance you state.
* FIG-S04: `NOT_RUN` with `cause: unmeasurable` for a summary the picture does
  not draw.
* FIG-S09: A panel that draws no mark of the entry's kind, and whose declaration
  has none either, is `PASS` for `lines`, because the panel draws no undeclared
  line, and `NOT_APPLICABLE` for `points`, `distributions`, `values`, `colours`
  and `links`, because there is nothing that could be placed rightly or wrongly;
  a declared mark the picture does not draw is `FAIL`. A mark the picture draws
  and you could not measure stays `NOT_RUN`, `cause: unmeasurable`: being unable
  to look is not the same as there being nothing to look at
  (`audit_contract.md`, "Figure fidelity").
* FIG-S11: `inputs`, `axes`, `groups` and `words` are the entries this audit must
  run. A result in which one of them is `NOT_RUN` is `NOT_RUN`, whatever the other
  checks say; a mark you could not measure leaves the status to the rest, so one
  unreadable colour does not read as a figure nobody audited.
* FIG-S05: Every non-PASS check has a `cause`.
* FIG-S06: Every check has a `method` (`direct_calculation`, `invariant`, or
  `inspection` for your reading of words).
* FIG-S07: On an illustrative panel, meaning one no claim rests on
  quantitatively, a check that agrees only within a wider tolerance than yours
  is a `WARN` with cause `precision` whose observation states the tolerance
  reached, and it closes at that. Do not leave it open for the analysis to
  answer, and do not ask for the panel to be redrawn: how a panel is drawn is a
  rendering choice, and on an illustrative panel the reader's protection is the
  stated tolerance rather than a tighter one. FIG-S01 is unchanged, and a panel
  a claim does cite for a number is not illustrative.
* FIG-S10: Record `closed=True` on that check, the only place you set it. The
  WARN, its cause and its observation stand, so a reader still sees the
  shortfall; the flag is what tells the tools that count open findings that
  this one is not the analysis's to close. Without it the loop asks the
  analysis for a change that FIG-S07 forbids it to make, and the pass never
  converges.
* FIG-S08: Say which of the two a panel is, and on what basis, in the result
  that applies FIG-S07. The basis is the claims file: a panel is illustrative
  when no claim's evidence locator names a value read from it.

## Independence rules

* FIG-I01: Read the transformation auditor's results only for a figure's status and
  evidence tables; never the other subtrees.
* FIG-I02: Do not source the analysis's helper library and do not run the
  plotting script. A picture compared with itself proves nothing.
* FIG-I03: You may read the plotting script after the checks are recorded, to
  find what the manifest does not declare. An undeclared operation is a
  `declaration` finding, and what you read never replaces a measurement.
