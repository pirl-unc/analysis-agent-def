# Data Artifact Contract

A data artifact is a scientifically meaningful derived data object that can be independently inspected and verified.

## One data object per artifact directory

Preferred structure:

```text
workspace/artifacts/<artifact_id>_<short_name>/
├── README.md
├── manifest.yaml
├── data.rds                  # or data.tsv.gz, data.csv, etc.
└── characterization/
    ├── summary.tsv           # optional but encouraged
    └── ...                   # small QC/characterization plots
```

A directory may contain small sidecars needed to interpret the primary object, but should not contain multiple unrelated primary derived datasets.

The data object is not repository content (`project_layout.md`); the manifest's checksum identifies it.

## Do not duplicate upstream data

Inputs are referenced by:

- artifact ID, when available;
- path;
- SHA-256 checksum;
- optional size and modification time.

Do not copy a large upstream matrix into each downstream artifact directory.

### A declared input must resolve

A `path` without a leading `/` is read from the manifest's own directory, as inputs have
always been declared (`project_layout.md`, `bindings.md`), and must resolve from there. A
path that resolves to nothing is not a declared input, whatever checksum is recorded
beside it: the manifest is refused (`tools/validate_project.py`). An absolute path is
checked wherever it is mounted; in a session that does not bind its location the check
records that the input is not visible, which is not a defect of the manifest.

### A declared input that is a kept download carries that download's origin record

Where a declared input resolves outside the workspace — a lab reference store, an
archive of an earlier project — its own directory, or an ancestor of it, holds a record
of where the file came from: a `BUILD.yaml`, a `provenance.yaml`, or a `README.md` that
names the source, the date it was fetched, and the command that would fetch it again. A
declared input with no such record in or above its directory is refused. The check runs
only where the location is mounted.

That record is right for something the project fetched and impossible for two kinds of
input the project cannot write beside: another project's read-only output, and a file
that arrived rather than being fetched, such as a collaborator's delivery or
correspondence, for which no command exists that would fetch it again. For those, the
second accepted form is a record in the reading workspace, `workspace/sources.yaml`: one
entry per location read, naming the location, what kind it is, where it came from, when
it was read or arrived, and every file declared from it by SHA-256. A file the entry
lists by the checksum its manifest declares is attributed; one the entry does not list,
or lists at another checksum, is refused as before. Nothing else is widened: a file the
project downloaded itself carries its origin record beside it, and an entry may not
stand in for one.

### An upstream artifact's manifest may be a declared input

A step that reads parameters an upstream artifact *declares* — its marker sets, its
thresholds — may declare that artifact's own `manifest.yaml` as an input, identified by
its SHA-256 like any other input. No manifest records its own checksum, so the lineage
check for such an input is satisfied by the producer's identity rather than by a listed
output (`audit_contract.md`, `lineage-<input>`), and a rerun of the producer that
changes only its run metadata — `created_at`, `run_at`, the host — does not make the
consumer stale.

A step may not read an upstream artifact's *data* this way. Data is read from the
declared outputs, which is what the outputs are for.

## `README.md` requirements

The README must make the artifact understandable without reading production code.

Include:

1. **Artifact ID and name**

**The `name` is the words everything calls it by.** It is not a title written once for
the README and forgotten: a reply, a legend, a slide, a chart's panel and an audit
result all take their words from it, so that one thing is described one way wherever a
reader meets it. Write a noun phrase of about three to eight words, specific enough to
tell this one from its neighbours, and keep it the same once it is written. The id
locates the thing; these words say what it is.
2. **Scientific purpose**
3. **Inputs**
   - artifact IDs / paths
   - checksums
4. **What was done**
   - transformation
   - filters
   - grouping
   - thresholds
   - parameters
5. **Why it was done**
6. **Method status**
   - standard method: yes/no
   - citation(s) when standard
   - rationale when nonstandard
7. **Output**
   - primary data file
   - dimensions
   - important group/sample counts
8. **Characterization**
   - summary of the resulting data
9. **Assumptions and limitations**

A finding the README states with a number or a direction (in "Why it was done", "Characterization" or anywhere else) is a claim `claims.yaml` declares with this artifact in its evidence; the README may leave claims out, but it may not state one the claims file does not hold, so that every finding a reader meets has an audit and a review (`claims_contract.md`; the same rule binds a presentation, `presentation_provenance.md`).
10. **Reproduction**
    - canonical script and invocation

## `manifest.yaml`

The manifest is the machine-readable form of the same provenance.

It must validate against `schemas/artifact-manifest.schema.yaml`.

## Declared steps

`operation.description` summarizes the operation for a reader. `operation.steps` lists every operation between the inputs and the output, in order, for the transformation verifier. The verifier checks each step by a route that does not rerun the generating code, so a step must say enough for that route to exist without reading the code: what was done (`kind`), the unit it was done on or within (`axis`), and the values that fix it (`parameters`).

```yaml
operation:
  description: Log-normalize the T-cell counts, then z-score each gene.
  steps:
    - kind: normalize
      description: Divide each cell's counts by its scran size factor.
      axis: per cell
      parameters: {size_factors: colData$sizeFactor}
    - kind: log
      description: log2 of the normalized counts plus 1.
      parameters: {base: 2, pseudocount: 1}
    - kind: standardize
      description: Center and scale each gene across all cells.
      axis: per gene across cells
      parameters: {sd: sample}
```

A step parameter whose key names a structural part of an object (`rowData`, `colData`, `metadata`, `reducedDims`, `assays`, `rownames`, `colnames`), and whose value is a list of names, must say in the key what the step did with them: `<slot>_kept`, `<slot>_dropped`, `<slot>_added`, `not_carried`, and so on. A bare key reads equally well as what was kept and as what was dropped, and the reader is the independent verifier, who has only the manifest. A17b declared `a17_rowdata` for the seven columns its extract step discards; the verifier read it as the columns to keep and failed the artifact with cause `defect` for behaving exactly as its manifest declared (D-88). The schema enforces this, and only for a list of names: a string that describes the slot, and a list of numbers, are not ambiguous in this way. An expectation belongs in the step's `description` and its `expected_invariant`, which is where a verifier must take it from; a parameter key is not an expectation.

The kinds, and the check each one gets, are listed in `audit_contract.md` under "Declared steps and independent checks". A `model` step whose fitted quantity selects features (a variance trend that picks highly variable genes, say) stores the fitted table under `characterization/`, one row per feature with the observed quantity, the fitted trend, and the residual or score the selection used, because no independent fit reproduces a trend's ranking closely enough to check the selection any other way. Use `other` only when no kind fits, and then give `expected_invariant`: what a reader could measure on the output to confirm the step. An artifact whose manifest has no `steps` is still valid, but the verifier records that as a `WARN` check and derives the steps from the description itself.

## When a transformation must become an artifact

A transformation should be promoted to a first-class artifact when any of these are true:

- it is reused by multiple downstream analyses or figures;
- it materially affects scientific interpretation;
- it defines an important biological population;
- it performs nontrivial aggregation, modeling, integration, correction, annotation, or inference;
- independent verification should be able to inspect its result directly.

Simple local view operations may remain in figure code if they are fully documented and are not scientifically consequential.

Examples include:

- simple declarative filtering for display;
- log transforms;
- z-scoring;
- ordering;
- faceting;
- unit conversion.

If a filter or transform changes the scientific population or conclusion, it should be an upstream artifact even if the operation itself is mathematically simple.

## Checksums

Use SHA-256 for persistent artifact identity.

The manifest checksum must refer to the exact file consumed or produced.
