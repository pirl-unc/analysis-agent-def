# The presenter's presentation library

`build_deck.py` and `build_review_bundle.py` build every deck, figure pack and agent review bundle the Scientific Presenter sends, for whichever project they are given as `--project ROOT` (PRE-B05, PRE-M14). A project holds only thin scripts in `workspace/presentations/build/` that call this library with its own root. The tests are in `/workspace/tests/presentation/`.

## What a project supplies

The input format a project writes is stated in the shared skill `deck-input-files` (`/skills/presentation/deck-input-files/SKILL.md`), and that skill is the record a project reads: the layout under `presentations/`, `decks.json` with its `project` block and story, where `slides.json` is read from and what a slide entry holds, `process.json`, a figure manifest's panels and legend, and the figure pack's shorter shape. The Meta-Agent holds the skill. This README does not restate it; where the library and the skill disagree, the presenter reports it to the Meta-Agent.

Until the skill is corrected, these are what the library reads that the skill, as of 2026-10-29, does not state:

- A story section in `decks.json` is `{id, label, title, notes}`: `label` heads its divider slide, `title` is the section's question, `notes` is a list of the user's notes (`lib/story.py`).
- `slides.json` for a `full` or `collaborators` deck also needs `subtitle`, `title_found`, `closing_q`, `closing_ctx`, `closing` (a list of `[question, answer]` pairs) and `closing_level`, and the top-level `claims` list (empty when the title and closing slides state none). `title` is needed only when the deck has no story.
- A slide entry's `panels` are lists, `[letter, question, results, answer]`, not objects; a one-panel figure has one entry whose letter is `""`. The entry also needs `ctx` (why the question is asked) and `limits` (what limits the answer, after the evidence) beside `q`, `answer` and `caveat`. The `caveat` is drawn on the text page after `limits`, and `answer` across the bottom of that page under both columns (PRE-U27); the figure page carries only the question and the figure (PRE-U21).
- `process.json` is one object keyed by artifact ID, each entry `{stage, summary, what: [...], why, approach, because, cite}`; `approach` is `Standard` (manifest `method_status: standard`), `Project choice` (`nonstandard` or `descriptive`) or `Standard summary` (`descriptive`), and every approach but `Standard` needs a `because`. The build asks for an entry for every artifact under `workspace/artifacts/`, not only those on the shown figures' chains. A collaborators deck with slide text of its own reads the full deck's `process.json` (`lib/project.py`, `process_dir`).
- The `project` block's `design` holds `summary`, `samples_per_condition`, `conditions`, `consequence`, `platform` and `reviewer_note` for the review bundle; `audit_scope_note` is the sentence after "A passed audit validates the stated analysis: that each number follows from the data as declared." on the collaborators deck's audit slide.
- The legend shape DIF-G01 gives is the one `lib/legend.py` reads (D-207, D-208). Contract 0.1.61 has no "Panels and the legend" section in `figure_contract.md`; a project pinned to it finds the shape only in the skill.

## Audiences

- `full`: everything, with the processing chain, provenance pages and independent checks.
- `collaborators`: the user's chosen figures, no ID, no chain, one audit-statement slide (PRE-U15 to PRE-U17). That slide names, in the reader's words, each shown result that did not pass: an accepted warning with who accepted it, when and why; a warning nobody has accepted or acted on; audits that must run again because the analysis changed after them; an audit that has not run (PRE-U20, `lib/audit_statement.py`). A failed audit, or a shown claim with no row in the audit view, stops the build. A deck's `audit_statement_slide: false` in `decks.json` leaves that one slide out and changes nothing else (PRE-U31).
- `figure_pack`: a set of figures for a reader outside the project before its deck exists (PRE-M14). It states no claim and reads no audit, and every word of a figure's two pages is read from the figure's `README.md` at build time (`lib/figure_readme.py`). The build writes `pack.yaml`, not `deck.yaml`, because the contract's claims validator reads every `deck.yaml` as a full or collaborators deck. A README in the contract's own shape, with no `Context and caveats` or `Question and answer`, is read too, and an entry that names its figure's `claim` shows that claim with its status (`lib/pack_claim.py`).

## Project wording

The library carries no project's wording. What a deck or bundle says about one project's design comes from the `project` block of that project's `decks.json`, and a build that needs a key the block lacks stops and names it (`lib/project.py`, `project_text`).

Until 2026-10-23 the library carried the Brudno CAR-T project's wording itself. That project's `decks.json` needs this block before its next build, with the words the library used to supply:

```json
"project": {
  "name": "Brudno in vivo CAR-T 2026",
  "design_note": "one manufacturing sample per arm, descriptive",
  "audit_scope_note": "It does not validate a biological mechanism or the accuracy of a per-cell call.",
  "design": {
    "summary": "one manufacturing sample per condition.",
    "samples_per_condition": 1,
    "conditions": ["Input", "Drydux_ab_v_N", "MASTER", "RT_expanded", "Drydux", "RT_unexpanded"],
    "consequence": "No uncertainty across biological samples can be estimated, so every condition-level result is descriptive. Condition-aligned sample handling, fixation, library preparation and capture move with the arm and no re-analysis of this dataset reaches them; robustness across analytical choices is evidence that a result is not an artefact of how it was computed, and no evidence that it generalises.",
    "platform": "Parse Evercode split-pool; the counts layer holds unnormalized integer UMI counts.",
    "reviewer_note": "The design has one manufacturing sample per condition. No uncertainty across biological samples can be estimated, so every condition-level result is descriptive, and condition-aligned sample handling, fixation, library preparation and capture move with the arm and are beyond the reach of any re-analysis of this dataset. Robustness across analytical choices, which this project reports at length, is evidence that a result is not an artefact of how it was computed and no evidence that it generalises."
  }
}
```

## Other changes of 2026-10-23 a Brudno build will show

- The independent-check pages say the entries' wording is "the audit record's, in this deck's vocabulary" instead of naming groups of cells.
- A figure's picture is the PNG its manifest lists among its outputs; `figure.png` is used only when the manifest lists none.
- The read-back for IDs finds three-digit artifact and figure IDs and four-digit claim IDs too, and skips a hyphenated ID such as `DH82-A01`.
