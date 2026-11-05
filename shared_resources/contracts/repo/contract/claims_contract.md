# Claims Contract

A claim is a statement the analysis makes about the data: a population, a
comparison, a direction, a magnitude, and its uncertainty, in words a reader can
test. Artifacts and figures are evidence; a claim is what the evidence is said to
show. Every audit that judges the science, and every review of it, works on claims,
so the claims are declared once, with stable IDs, in one file.

## `workspace/claims/claims.yaml`

The analysis agent writes `workspace/claims/claims.yaml`, validated by
`schemas/claims.schema.yaml`. It composes the file from the artifacts the claims
cite: no script generates it, and no one outside the analysis agent writes it. The
file is part of the canonical analysis, so a reader who has the artifacts, the
figures, and this file has every claim the project makes and where each comes from.

```yaml
contract_version: 0.1.22
project: <project name>
updated_at: <ISO 8601>
claims:
  - claim_id: C001
    status: stated
    importance: main
    kind: inferential
    short_name: CCL5 higher in the Drydux arm
    statement: >-
      Depth-matched T cells from the Drydux arm express CCL5 at a higher mean
      log-count than the RT-expanded arm (difference 0.41, 95% CI 0.28 to 0.54;
      n = 6 mice per arm), with the same sign in 5 of 5 T-cell states tested.
    interpretation: >-
      In vivo generation leaves a more cytotoxic transcriptional state at day 14.
    evidence:
      - id: A20
        role: statistic
        locator: contrast Drydux_vs_RT_expanded, gene CCL5
      - id: F20
        role: display
    statistic:
      unit: mouse
      n: {Drydux: 6, RT_expanded: 6}
      method: mixed model on pseudobulk log-counts, arm as fixed effect
      effect: difference in mean log-count 0.41
      uncertainty: 95% CI 0.28 to 0.54
      multiplicity: Benjamini-Hochberg over 8932 genes, q = 0.003
    stated_in:
      - figures/F20_de/README.md, Scientific question
      - docs/ANALYSIS.md, Findings
```

### Fields

- `claim_id`: `C` followed by at least three digits, unique within the project and
  never reused. A claim that is withdrawn or replaced keeps its ID with
  `status: withdrawn` or `status: superseded` and `superseded_by`; the audits and
  the review that cited it stay readable.
- `status`: `stated`, `withdrawn`, or `superseded`.
- `importance`: `main`, `supporting`, or `exploratory`. Main claims are the ones the
  project would put in an abstract.
- `kind`: `descriptive` (a number or pattern with no inference), `inferential` (a
  test or model supports it), or `interpretive` (a reading of other claims, with no
  evidence of its own beyond the claims it lists).
- `short_name` (optional until the release that requires it): the few words this
  claim is called by, everywhere it is named. A reply, a legend, a slide, a chart's
  panel and an audit result all take these words, so that one thing is described one
  way wherever a reader meets it. Write a noun phrase of about three to eight words,
  not a sentence and not a restatement of the claim: "CCL5 higher in the Drydux arm",
  not "C001" and not the statement trimmed. Something that renders a claim and finds
  no `short_name` falls back to the trimmed statement and says it did. No audit reads
  it, so it is outside a claim's audited identity: adding or rewording one leaves every
  audit result standing, a statistics result on the claim and a rationale result on a
  subject the claim cites alike (`subject_identity.py`, `PRESENTATION_FIELDS`).
- `statement`: the claim, precise enough to be false. It names the population, the
  comparison, the direction, the magnitude, and the uncertainty, with the numbers.
  No interpretation here.
- `interpretation` (optional): what the statement is taken to mean. The Scientific
  Context Review judges this against the literature; the Statistical Validation
  Audit judges only the statement.
- `conditions` (optional): assumptions the claim depends on, each one sentence.
- `evidence`: the artifacts and figures the claim rests on, by ID. `role` is
  `statistic` (the artifact holds the test or model), `data` (the artifact holds the
  values), or `display` (the figure shows them). `locator` says where in the
  artifact to look. Every ID must exist under `workspace/artifacts/` or
  `workspace/figures/`; checksums are not repeated here, because the manifests
  carry them. An interpretive claim lists the claims it rests on under `depends_on`
  instead.
- `statistic`: required for an inferential claim. `unit` is the experimental unit
  the inference treats as independent; `n` is the count per group; `method`,
  `effect`, `uncertainty`, and `multiplicity` say what was done, in words a
  statistician can check against the artifact. `robustness`, required for a
  `main` inferential claim, lists the alternative defensible specifications the
  analysis tried (another threshold, normalization, model or test), each with
  the effect it gave and whether the claimed direction held, so a reader sees
  whether the claim depends on the choice made; two agents given one dataset
  and opposite aims reach opposite conclusions with defensible choices, and the
  alternatives are the evidence against that. The Statistical Validation Audit
  asks of every `main` inferential claim whether the direction holds across
  them (`robustness`) and what observation would falsify the statement and
  whether it was looked for (`falsification`); an analysis answers the second
  in `conditions` or in the claim's `stated_in` prose.
- `stated_in`: where the claim appears in prose (a README section, a state
  document, a presentation), so a reader can find each statement of it.

## What a claim concerns

A claim concerns a subject through its `evidence`: the artifacts and figures it names
there, and nothing else. A subject mentioned only in the claim's prose — by a short name,
a figure's title, a step's nickname — is not a subject of that claim, and no evaluator
matches one that way. The reason is that the contract would otherwise depend on how a
project writes its documents, and a renamed step in `ANALYSIS.md` would silently change
which audits a claim rolls up.

A claim that rests on a subject therefore names it in `evidence`, even when its prose
already mentions it.

## Who reads it

- The **Statistical Validation Audit** takes claims as its subjects: one result per
  inferential or numeric descriptive claim, under the statistics audit subtree's
  `<claim_id>/` (`project_layout.md` for where that subtree is in each project shape),
  answering whether the statement is supported by the evidence and the statistic
  it declares.
- The **Scientific Context Review** assesses claims, not figures: one assessment
  per stated claim, keyed by `claim_id`, judging the statement and its
  interpretation against the literature.
- The **audit view** (`tools/audit_view.py`) prints one row per claim, rolling
  the artifact- and figure-level audit statuses up through the evidence the claim
  cites, beside one row per subject (`audit_contract.md`). Nothing is stored.
- **Loki** may plant a claim fault (a statement its evidence does not support, an
  evidence ID pointing at the wrong artifact, a magnitude that does not match the
  artifact) and **Heimdall** scores whether the Statistical Validation Audit
  caught it.

## Validation

`python3 tools/validate_claims.py <project or workspace>` (the analysis agent, which binds only its workspace, passes `/workspace`; an auditor passes `/project`) validates the file against the schema,
checks that every `claim_id` is unique and every evidence ID and `depends_on` ID
exists, that an inferential claim declares a `statistic`, and that a `main`
inferential claim declares `statistic.robustness`.
