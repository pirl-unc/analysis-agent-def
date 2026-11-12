# Figure Contract

Each important figure is a traceable scientific output.

Preferred structure:

```text
workspace/figures/<figure_id>_<short_name>/
├── README.md
├── manifest.yaml
├── <figure_id>_<short_name>.png
├── <figure_id>_<short_name>.pdf   # optional
└── characterization/
    ├── summary.tsv
    └── ...                    # simple plots/tables describing figure input
```

A plotting script normally lives in `workspace/scripts/` and is referenced from the manifest.

**The rendered image is named for the figure, and the manifest's `outputs` records that
name.** Every figure wrote `figure.png` until 2026-10-23, so figures downloaded into one
folder overwrote each other (the user, that date). The directory already carries the id
and the short name, so the same stem names the image, and nothing reads the file by a
fixed name: an audit, a deck and any other reader take the path from `outputs`. A project
that still writes `figure.png` records that path and is read the same way.

**The manifest's `name` is the words everything calls this figure by.** A reply, a
legend, a slide, a chart's panel and an audit result all take their words from it, so
that one figure is described one way wherever a reader meets it. Write a noun phrase of
about three to eight words, specific enough to tell this figure from its neighbours, and
keep it the same once it is written. The id locates the figure; these words say what it
shows.

## Figure README

Document:

- scientific question;
- source artifact IDs and checksums;
- exact population shown;
- figure-specific filters;
- figure-specific transforms;
- grouping/faceting/order;
- thresholds/exclusions;
- axis definitions and units;
- basic characterization of the exact input data;
- important limitations;
- canonical plotting script and invocation.

A finding the README states with a number or a direction is a claim `claims.yaml` declares with this figure in its evidence; the README may leave claims out but may not state one the claims file does not hold (`artifact_contract.md`, "README.md requirements").

The README describes the picture and the data behind it. It does not restate an
audit's result: it names no audit check ID and quotes no measurement an audit made.
An audit is rewritten whenever the subject changes, and its check IDs are the
auditor's to number, so a README that carries either goes out of date the next time
the subject is audited and must then be edited for a reason that has nothing to do
with the figure. Where the picture agrees with its data only within a tolerance,
that tolerance is the figure's own limitation, stated as a number and a reason, and
the audit reads it there.

## Panels and the legend

A figure's panels are declared in the manifest's `panels`, one entry each, with the panel's constant `panel_id` (`P001` upward, never reused and never renumbered when a panel moves) and the `letter` it is drawn with in this figure today (`A`, `B`, `C`). A figure of one panel declares that one panel and draws no letter.

The legend is the manifest's `legend`, written by the agent that drew the figure, for a reader:

```yaml
panels:
  - panel_id: P001
    letter: A
  - panel_id: P002
    letter: B
legend:
  preamble: >-
    TRB clonotype overlap between the seven libraries, over clonotypes keyed by V gene, J gene
    and amino acid CDR3 on UMI-deduplicated molecule counts.
  panels:
    P001: >-
      Morisita-Horn similarity for every pair of libraries, parental then Apobec, each
      pre-treatment, post-lymphodepletion and post-CAR-T.
    P002: >-
      The same pairs on Jaccard overlap of the shared clonotypes.
```

`legend.panels` holds one entry per panel, keyed by `panel_id`, and its keys are exactly the `panel_id` values of `panels`. A legend written as a single string, or keyed by letter, is not a legend of this contract: a letter moves when a panel moves, and the text has to follow the panel rather than the position.

It is the one source of the figure's words. The figure's `README.md` renders it, a deck renders it on the figure's text page, and the figure rendering audit checks it against the picture and the data. A deck may shorten it for its audience and its page, and only by deleting, recording where it did so; nothing may be added that way, and a legend that cannot be shortened without losing a condition goes back to the agent that drew the figure.

## Figure-local operations

A figure may perform simple local operations if they are explicitly recorded.

Record each one as an entry of the manifest's `filters` or `transforms` with the same fields as an artifact step (`artifact_contract.md`, "Declared steps"): `kind`, `axis`, and `parameters` alongside the description. The transformation verifier checks figure-local operations by the same table as artifact steps.

An entry is an operation, so every entry has a `kind`. A figure with no local filter declares `filters: []`, and one with no local transform declares `transforms: []`; there is no entry that means "none".

A reusable or scientifically consequential transformation must be represented as an upstream data artifact.

Do not hide modeling, annotation, complex aggregation, batch correction, differential testing, or biologically important inclusion/exclusion decisions inside plotting code.

## Input characterization

For important figures, characterize the exact data entering the plot.

As applicable:

- number of cells/samples/donors per group;
- number of cells per donor/sample;
- inclusion/exclusion counts;
- library size / total counts;
- distribution of the plotted variable;
- before/after distribution for an important visualization transform;
- number of genes/features tested;
- major imbalance, outliers, or sparse groups.

Shared upstream characterization may be referenced rather than duplicated.

## Rendering verification

The figure manifest must provide enough information for a verifier to:

- locate the source artifact;
- independently reproduce selected plotted values;
- confirm labels/groups/facets;
- spot-check representative rendered point positions;
- check axes, ranges, thresholds, and exclusions.

Four things need declarations the verifier cannot recover from the picture, under `plot`:

- a histogram states its binning: `bins` or `bin_width`, the `origin` of the first bin, and the `closure` (`left` or `right`);
- a distribution mark (violin, box, density) states which summary it draws as `summary`: `median`, `mean`, or `none`; with `none`, the verifier can check the range and shape but not the centre, and records that check as `NOT_RUN` (`audit_contract.md`, "What each status means");
- a figure whose rendered title carries a number other than its ID (a manuscript figure number) records that text as `manuscript_label` at the top level of the manifest, so the picture can be paired with its record from the picture alone.
- a figure that draws several series on shared axes, where one series' marks can cover another's (points, markers, dots or lines of several groups; overlaid layers), states `draw_order`: the series from first drawn to last, so the last is on top (`draw_order: [Input, MASTER, Drydux]`), or `random permutation, seeded` when the marks are shuffled before drawing; per panel when panels differ. Without it, a mark under a coincident mark is unmeasurable and the verifier records that check as `NOT_RUN`.
