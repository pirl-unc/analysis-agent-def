# Audit Contract

Audit agents evaluate a project; they do not contribute scientific production outputs.

## Project audit layout

Five subtrees, one per audit agent:

```text
rationale/  reproducibility/  transforms/  statistics/  figures/
```

Where they sit depends on the project's shape (`project_layout.md`). In a project with one workspace they are `project/workspace/audit/<subtree>/`; in a project with one folder per agent each one is that agent's own `project/<agent>/output/`. Either way they are inside the project, so that every output of a project, scientific or evaluative, sits in the one project folder, and each audit agent writes only its own subtree. `tools/paths.py` resolves the subtree's directory for a given project: an audit agent's own code calls `paths.for_agent("/project", "<subtree>")`, or runs `python3 /contract/tools/paths.py /project --agent <subtree> --yaml`, and uses the `results` and `workspace` it answers rather than naming a path. One auditor then serves projects of both shapes. A pinned contract older than 0.1.61 has no such call, and an auditor that must work against one falls back to that contract's own layout, `workspace/audit/<subtree>`.

The Scientific Context Review is not an audit. It writes its own folder, `workspace/scientific_context/` or `science_context/output/`, and is described in its own section below.

## Audit subtree layout

Inside its subtree an audit agent keeps one directory per subject, named by the subject's artifact or figure ID:

```text
<the subtree>/
├── index.md                 # one line per subject: ID, status, evaluated_at
└── <subject_id>/
    ├── audit.yaml           # current result, audit-result schema
    ├── verification/        # scripts and evidence tables the current result cites
    └── superseded/          # earlier audit.yaml files, named by evaluated_at
        └── evidence/        # files only superseded results cite
```

`audit.yaml` is always the current result for that subject. Evidence paths in the result are relative to the subject directory. The audit view reads each `audit.yaml`; it does not need the verification files.

A verification script under `verification/` reruns from the project alone: it grounds its paths on its own location and imports the auditor's helpers from the copy the auditor installs in its subtree (the subtree's own `lib/`, with the commit it was copied at), never from the auditor's own container path.

`superseded/` holds the results of earlier audits, one file per superseded result named by its `evaluated_at`. A result rewritten with the same `audit_id` during the same audit replaces `audit.yaml` without archiving it; interim states of one audit are not results. `verification/` holds only what the current result cites: when a new result stops citing a file that a superseded result cites, the file moves to `superseded/evidence/` and that superseded result's evidence path is changed to match, the one edit a superseded result takes; a file no result cites is removed.

The audit agent reads the project's `contract.lock.yaml` for the contract version and commit it records, and the launcher binds that same version at `/contract`.

The current audit-agent implementation is **not pinned by the project**. The audit result itself records:

- audit agent name;
- audit agent version and/or Git commit;
- contract version and commit interpreted;
- audit timestamp;
- exact subject artifacts/figures checked;
- checks performed;
- evidence;
- reproducible check steps;
- PASS/WARN/FAIL/NOT_RUN status;
- limitations;
- the status of any other audit whose result it read, under `upstream`.

## What each status means

`FAIL`: the subject is wrong in the respect checked. `WARN`: the subject is not wrong but something is short of the standard: a label, a declaration, or a value that agrees only within a wider tolerance the check states. `NOT_RUN`: the check could not be performed for the audit's own reasons, which include a claim the evidence cannot show (a summary the picture does not draw, a table that is missing); it is never a substitute for WARN, and never the consequence of another audit's verdict. `PASS`: the check held.

`NOT_APPLICABLE`: the check has no instance to examine. The subject does not have the thing the check is about, so nothing could pass or fail it: a figure with no error bars, checked for what its error bars represent; a table with no excluded rows, checked for how exclusions are recorded. It carries its reason like any other check, and it ranks as absent in the audit view: it counts toward no roll-up, it is neither a finding nor a pass, and a subject whose every check is `NOT_APPLICABLE` is reported as having nothing to audit rather than as audited.

`NOT_APPLICABLE` is not `NOT_RUN`. `NOT_RUN` says the auditor could not look. `NOT_APPLICABLE` says it looked and there was nothing of that kind there. An auditor that cannot tell the two apart records `NOT_RUN`, because being unable to look is the weaker claim.

A check may record `cause`, one of `defect` (the subject is wrong or short), `declaration` (the manifest or README does not say enough), `precision` (agreement within a stated wider tolerance), or `unmeasurable` (the evidence cannot show it), so a reader can count a defect apart from a limit of the evidence.

A check may record `closed: true`. It means the auditor's own rules declare this
finding terminal: the check is not PASS, nothing the analysis can do would change
that, and the analysis is not asked to answer it. The status, the cause and the
observation are unchanged, so a reader still sees the shortfall; only a tool that
counts the findings still open skips it. An auditor sets it only where one of its
own stated rules says the finding closes, and the observation states the tolerance
or limit reached. A `NOT_RUN` with `cause: unmeasurable` is already terminal by its
meaning and needs no flag.

### A result's status from its checks

A result's status is `FAIL` if any check failed, else `WARN` if any check warned, else `NOT_RUN` if a check the audit must run could not be run or if no check ran at all, else `PASS`. A `NOT_APPLICABLE` check is absent from this, as above.

Each audit names, in its own rules, the checks it must run on a subject of a given kind: the ones it exists to perform, without which nothing the subject rests on has been examined. A result whose must-run check is `NOT_RUN` is `NOT_RUN` however many other checks passed, because a reader who sees `PASS` takes it to mean the audit did its work. The transformation verifier's are `inputs` and `code`; the reproducibility verifier's are `runnable` on the project and `reproduced` on an artifact or figure, or `cited` on a result written without a rerun; the rationale verifier's are `reason`, `fit` and `claims`; the statistical validation agent's are `numbers` and `evidence`; the figure verifier's are `inputs`, `axes`, `groups` and `words`.

Any other `NOT_RUN` is recorded with its cause and leaves the result's status to the rest, so a mark the picture cannot show does not read as a figure nobody audited. The check itself stays in the result, where the audit view counts it, and the reader sees what was not measured.

## The project's dispositions

A `WARN` says the subject is not wrong. A project therefore meets findings that
are true, immaterial, and not worth changing the analysis for, and it needs a way
to say so once instead of answering the same one at every pass.
`workspace/dispositions.yaml` is where it says so. The file is the project's: no
audit agent reads it or writes it, and nothing in it changes a check's status, so
Loki's copies and Heimdall's scoring, which read statuses, are unaffected by it.

```yaml
dispositions:
  - audit: figures                  # rationale | reproducibility | transforms | statistics | figures
    subject: F14c
    check_id: F-F14c-points-D
    question_sha256: 9f2c0a...      # of the check's `expected` text, at the moment of deciding
    decided_by: user
    decided_at: 2026-10-01
    reason: >-
      Panel D is illustrative and no claim reads a value from it. Markers within
      8 px of the table are accepted at the precision this panel is drawn for.
```

- Only a `WARN` may be disposed of. A `FAIL` says the subject is wrong and is not
  the project's to accept; a `NOT_RUN` says the evidence could not answer the
  question, and accepting an answer nobody has is not a disposition but a
  limitation, which the subject states as one.
- The user decides. An agent writes the entry when the user has decided it, and
  never adds one on its own judgment; `decided_by` names the person.
- `question_sha256` is the SHA-256 of the check's `expected` string as UTF-8
  without a trailing newline: the question, not the finding. Numbers in
  `observed` move between runs and the disposition stands; a changed `expected`
  means the catalog is asking something else, and the disposition lapses and is
  decided again. A disposition therefore cannot be written ahead of a finding,
  and cannot swallow a later, different finding filed under the same check id.
- `reason` appears verbatim in the subject's `limitations`, or, where the subject
  is a claim, in its `conditions`. A shortfall the project decides to live with is
  a limitation of the science, and belongs where a reader of the science will meet
  it; wrapping and indentation are not compared.
- `validate_project.py` rejects a disposition naming a subject, a check, or a
  subtree that does not exist, one whose check is not `WARN`, one disposed of
  twice, one whose reason the subject does not state, and reports as lapsed one
  whose `question_sha256` is not the check's current digest.
  `--digest <subtree> <subject> <check_id>` prints a check's current digest, so
  the entry is written by copying it rather than by computing it.

A disposition and a `closed: true` check are the two ways a finding stops being
owed work, and they differ in who ended it: `closed` is the auditor's own rule
saying nothing the analysis can do would change the finding, and a disposition is
the project's decision not to act on one the auditor still asks. Neither changes
a status. An analysis is complete with respect to an audit when no check is
`FAIL` and every check short of `PASS` is closed or disposed of.

## Audits are orthogonal

Each audit answers its own question against the declared input to its own stage,
and its status never depends on another audit's verdict. An audit that reads
another audit's result (the figure verifier reads the transformation verifier's
status for the same figure) records what it read under `upstream`, keyed by the
other audit's type, with that audit's `status`, `audit_id`, and `evaluated_at`, and
still performs every check of its own. `NOT_RUN` means the audit could not perform
a check for its own reasons (a table it needs is missing, an image it cannot read),
never that an upstream audit failed. The audit view shows the statuses side by
side; a faithful picture of wrong numbers and a wrong picture of right numbers are
two different faults, and the record must show which one occurred.

## Audit roles

Typical roles:

### Rationale verifier
Checks where the analytical ideas came from: the stated reason for each analytical choice, whether the method fits the question and the design, whether sample and group definitions match the experimental design, method citations, and declared deviations and assumptions. It does not judge the statistics or recompute transformations.

### Reproducibility verifier
Asks whether someone else could run this analysis from the code and the instructions and get these outputs. It has three parts, in this order:

1. **Runnability.** In a disposable clone of the project (`reproducibility.md`, "Rerun environment"; binds in `bindings.md`), the verifier follows the project's documented run instructions as written, in the pinned image, without the analysis agent's session history. Every point where the instructions were insufficient is a finding: a package the image lacks, a path or environment variable the README does not state, an order the scripts do not document, a manual step, a script that needs an edit. The result for the subject `PROJECT` records these; `PASS` when the documented procedure ran unchanged, `WARN` when the verifier had to work something out and says what, `FAIL` when the analysis could not be run.
2. **Reproduction.** The clone's outputs are compared with production per artifact and figure by the contract's comparison rule; each is a subject with its own result.
3. **Lineage and execution identity.** Source identity, checksums, upstream/downstream links, declared samples present in the source; script revision, parameters, container, workflow revisions, task identity, caching. Deterministic lineage checks belong in `tools/validate_project.py`; the verifier interprets their result.

It never runs a script against the production workspace, and it never reads a production artifact as an input to a rerun.

The word "provenance" names the recorded metadata itself (the manifest's `generated_by`, `inputs`, and `environment` blocks and the README's rationale), not an audit role. The rationale verifier reads the part of it that records reasons; the reproducibility verifier reads the part that records data and execution.

### Transformation verifier
Checks whether declared inputs became the stated values as documented, with an independent implementation, direct calculation, or invariant. Its subjects are both artifacts (input artifact to output artifact) and figures (source artifact to the population shown, figure-local filters and transforms, and the input characterization). It also looks for operations the plotting or analysis code performs that the manifest and README do not declare. It does not judge the rendered image.

It starts from the declaration, not the code. An artifact declares its operations in `operation.steps`; a figure declares them in `filters` and `transforms`. The verifier takes each step's `kind`, `axis`, and `parameters` and applies the check for that kind from the table below. It does not rerun the generating script or call the same function with the same arguments: agreement with the same implementation shows that the code is deterministic, not that the declared operation was done. Every check records its `method`; a check with method `same_implementation` may not be the only check on a step, and by itself supports at most `WARN`. Beyond the declared steps it also asks, once per chain, what the source data must show if the output is right, and tests it there ("The source implication").

When a manifest has no `steps`, the verifier records one `WARN` check saying so, derives the steps from `operation.description` and the README, and checks those.

#### Declared steps and independent checks

| kind | the step must state | independent check |
|---|---|---|
| extract | the source object and what was taken from it | dimensions and identities match the source; spot-check values |
| filter | the rule and the unit it selects | output identities are a subset of the input's; re-evaluate the rule on the input and compare the kept set and its count |
| join | the keys and the join type | keys unique where they must be; row count follows from the join type; unmatched keys only where declared |
| reshape | the shape before and after | identities and totals preserved; spot-check entries |
| aggregate | the statistic and the grouping | recompute the statistic for sampled groups directly from the input |
| downsample | the target and the unit | every unit meets the target; every output entry is at most its input entry |
| normalize | the target or size factor and the unit | unit totals equal the target, or the output-to-input ratio is constant within each unit and equals the size factor |
| log | the base and the pseudocount | invert it: base to the output minus the pseudocount equals the input on sampled entries |
| standardize | the axis, and whether the sd uses n or n minus 1 | along the axis, mean 0 and sd 1 within tolerance; ranks along the axis unchanged |
| scale | the range or factor and the axis | output within the range; ratios or ranks along the axis preserved |
| score | the feature set and the scoring method | recompute with a different implementation; when none exists, the method's invariants (bounds, monotone in the set's expression) |
| classify | the rule or thresholds | re-apply the rule to the input for sampled units and compare the labels |
| correct | the covariate and the method | the covariate explains less of the output than of the input; an independent method where one exists |
| model | the model and the fitted quantity; when the fitted quantity selects features, the fitted table as a characterization sidecar (per feature: the observed quantity, the fitted trend, the residual or score used to select) | an independent fit or the model's invariants; for a selecting model, the observed quantity by direct calculation and the selection rule re-applied to the sidecar; otherwise `NOT_RUN` with the reason |
| embed | the input space, the number of dimensions, and the neighbourhood parameters | the embedding preserves the input's neighbourhoods: for a sample of units, the overlap between the k nearest neighbours in the input space and in the embedding meets the declared bound. Coordinates are not checked and an independent re-embedding is not required |
| cluster | the input space, the graph or distance it clusters on, and the number of groups obtained | the partition follows the input's own structure: for a sample of units, a unit's group is the group of most of its k nearest neighbours in the input space, at the declared bound; where the step declares a stability bound, the agreement between seeds meets it, which the verifier measures by rerunning the clustering once at a second seed: the one case where it reruns a stochastic step, because no other route reaches the bound. Labels are not checked and an independent clustering is not required |
| other | `expected_invariant` | the declared invariant |

Tolerances, sample sizes, and seeds used by a check are recorded in its `reproduction_steps`.

#### Steps whose result is not fixed by their inputs

An embedding, a clustering, a stochastic fit and a threaded decomposition do not give the same numbers twice unless something is held fixed, and the values they produce are not the thing the analysis relies on. Asking such a step for equality forces a project to buy determinism at a price the science does not need — pinning threads, rounding an input so a downstream method lands the same way — and when it cannot, the check falls to `NOT_RUN` and nothing is verified at all.

A step of this kind declares `nondeterminism`: the `source` of the variation, what it is `controlled_by` where anything is, and the `bound` within which two runs are the same result, stated in the terms its check uses. The verifier then checks the property the method actually guarantees, against that bound, rather than the values:

- an `embed` step is asked whether the embedding preserves the input's neighbourhoods, not where a point landed;
- a `cluster` step is asked whether a unit sits with its neighbours from the input space, and where a stability bound is declared, whether two seeds agree within it — the verifier may rerun the clustering once at a second seed for that bound alone — not whether a label is the same string;
- any other step may declare a bound, and a difference inside it is then `PASS`, with the declared source and the observed maximum recorded, exactly as the reproducibility comparison already treats a content-equal rerun (`reproducibility.md`, "Comparison").

A difference wider than the declared bound is a `WARN` with `cause: precision`; a step that varies and declares no `nondeterminism` at all is a `WARN` with `cause: declaration`. Neither is a `FAIL`, because the subject is not wrong in the respect checked: what is missing is the statement of how much variation the analysis tolerates, and that statement is the analysis's to make.

#### The source implication

Every check above compares a step with that step's own declared input, so the audit is a chain of local checks, and local correctness does not give global correctness. A declaration that is wrong in a self-consistent way, an input quietly exchanged for another, and an error introduced and then faithfully declared all pass every local check. The verifier therefore also asks, once per chain, what the source data must show if the output's values are right, and tests that against the source: if the artifact says x, the raw data must say y.

The check is `method: source_implication`, and it is bound by four rules.

- **It is directional.** Normalization, filtering and downsampling change magnitudes by design, so the property is a sign, an ordering, a rank or a bound, never an equality. The check states the property and its tolerance before it states the result.
- **The property is derived from the declared steps before the source is opened.** The verifier reasons from the declaration to what the source must show, records that expectation in `expected`, and only then reads the source. A property chosen after seeing the source is not a check and may not be recorded as one.
- **A declared step may legitimately break the property, and the verifier says which and why.** Normalizing by depth is meant to change which group is higher when depth differs between groups. Where the chain contains such a step, naming it and the direction it moves the property is a `PASS` of the declaration; it is not a finding against the subject, and the verifier does not ask for the step to be changed.
- **It runs per chain, not per step.** One check from the source to each artifact a claim rests on. Where no property survives the chain in a form the source can test, the check is `NOT_RUN` with `cause: unmeasurable` and the step that dissolves it named.

A `source` check that holds is the strongest statement the audit makes about a subject, because it was reached without the analysis's own intermediate objects. It is surfaced to the reader rather than left in the result (`presentation_provenance.md`, "Traceability and independent verification").

### Statistical validation agent
Its subjects are claims (`claims_contract.md`): every inferential claim and every descriptive claim that states a number, one result per claim under the statistics subtree's `<claim_id>/` with `subjects: [{id: C001}]`. For each it answers whether the statement is supported by the evidence artifacts and the statistic the claim declares: design, experimental unit, test/model appropriateness, assumptions, multiple-testing strategy, uncertainty, and detectable effect size/power where meaningful. A statement whose magnitude or uncertainty does not match the evidence artifact is a FAIL; a claim that exceeds what its statistic supports is a FAIL on that claim, not on the artifact.

Post-hoc observed power should not be used as a substitute for minimum detectable effect or prospective/simulation-based power.

A claim has no manifest, so its result carries the subject's identity itself: `subjects[0].sha256` is the SHA-256 of the claim's own block (the claim serialised as YAML with keys sorted, `yaml.safe_dump(claim, sort_keys=True, allow_unicode=True)`), and `subjects[0].evidence` lists each evidence artifact or figure with every output checksum its manifest gave at audit time, as `sha256s`. The audit view shows the result as `STALE` when the claim's block now has a different checksum or any recorded output checksum is no longer among its manifest's outputs, so a regenerated table a claim reads makes the result stale even when the artifact's first output is unchanged. A result written before 0.1.43 records one `sha256` per evidence item and is read the same way. A claim the project no longer states (`status` other than `stated`) is never `STALE`: superseding a claim edits its own block, and the audits evaluate stated claims only, so the result stays as it was evaluated, the row keeps it, and the view names the claim as superseded.

### Figure verifier
Checks that the rendered figure faithfully shows its declared plotting input: the characterization tables or, where no table holds the values, the source artifact after the declared filters and transforms. It checks labels, axes, units, legends, thresholds, representative numerical values, rendered locations, and agreement between caption, README, and image. It records the transformation verifier's status for the figure under `upstream` and audits the picture whether that status is PASS or FAIL. It does not recompute figure-local transforms; that is the transformation verifier's job. A value the picture cannot show — an individual mark's colour read against a colour bar where translucent marks overplot, a point hidden under a later one — is `NOT_RUN` with `cause: unmeasurable`, the same as a summary the picture does not draw; the verifier still checks what the picture can show (the labels, axes, legend, colour bar, and the distribution the marks form).

## Catalogs

An audit's checks are a fixed catalog: one entry per question, asked of every subject of its kind in every result, with a stable id, so a result can be compared with the last one and a finding seen to close or persist (the architecture's 4.6). An auditor that meets a question its catalog lacks does not add a check; it names the question in its report as a proposed entry. An entry is added here, by a recorded decision, and is then asked of every subject. A question that needs no judgment becomes a validator, not an entry.

A check id is `<letter>-<subject>-<entry>`: the auditor's letter (`R` rationale, `P` reproducibility, `T` transformation, `S` statistics, `F` figure), the subject id, the entry name. An entry asked once per declared step, panel or cited artifact carries that item after it: `T-A02-step-3` (the third declared step), `F-F21-axes-B` (panel B), `P-A20-lineage-A17b` (one input). A result writer takes the entry name and builds the id; a validator rejects an id whose entry is not in the auditor's catalog. Results written before an auditor adopted its catalog keep their ids; the audit view compares statuses, not ids.

### Rationale (`R`)

| entry | the question |
|---|---|
| `reason` | "Why it was done" and `operation.rationale` give a reason specific to this subject, not a restatement of what was done |
| `fit` | the method answers the subject's stated purpose and respects the design: the unit, the arms and samples, the comparisons it allows |
| `groups` | the groups, arms and samples the README and manifest name are the ones the design document and the source metadata define, with the same names and counts |
| `citations` | a `standard` method names a citation that describes the method, with the parameters used or the deviation declared; a `nonstandard` method gives a rationale; `descriptive` needs neither |
| `assumptions` | "Assumptions and limitations" names what the choice depends on and what it cannot show; a decision that constrains the subject is honoured or the departure stated |
| `claims` | every claim citing the subject rests on what the subject was made for, and every finding the subject's README states with a number or a direction is a claim `claims.yaml` declares with the subject in its evidence; an undeclared one is `WARN`, `cause: declaration`, quoting the sentence. A summary subject, whose purpose is to restate what other subjects found, is read against the subjects it summarises rather than against itself |
| `precision` | the roundings and the storage precision the steps declare are what the stored tables hold. It had been judged inside `assumptions`, where a reader looking for a precision finding would not search |
| `claim-evidence` | a claim that rests on the subject lists the subject in its evidence (`claims_contract.md`, "What a claim concerns"). It had been judged inside `claims`, which asks the opposite direction: that every finding stated here is a declared claim |
| `method-status` | the declared `descriptive`, `standard` or `nonstandard` status is what the steps actually do. On one project "standard" had been written to mean "routine" for eleven subjects, and `citations` warned on each because a standard method must name a citation |

### Reproducibility (`P`)

On the subject `PROJECT`:

| entry | the question |
|---|---|
| `runnable` | the documented run instructions ran as written in the clone, in the pinned image, with nothing remembered from a session; each insufficiency is named |
| `clean` | every tracked file of the project matches HEAD; uncommitted analysis work is a `WARN`. It covers scripts, documents and claims and says nothing about a manifest, a README or an output, which the comparison with the clone's rerun answers |
| `clone-commit` | the clone's checked-out commit is the one this result records as the rerun's; a clone at any other commit is a `FAIL` on the audit's own setup, and every `reproduced` check of that pass is `NOT_RUN` |
| `environment` | the image's software record matches the lock's |

Per artifact and figure:

| entry | the question |
|---|---|
| `reproduced` | the clone's outputs against production by the comparison rule (`reproducibility.md`): checksum-equal; content-equal within a declared bound; content-equal undeclared (`WARN`); not reproduced (`FAIL`) |
| `script` | the script and sourced files the manifest records have, on disk, the checksums it records |
| `prose` | the clone's regenerated `README.md` and manifest prose against production's, in what they say was done: the steps, filters, thresholds, parameters and characterization sentences. A difference in what is stated is `WARN` with `cause: declaration`, naming the file and the sentence; timestamps, hostnames and paths are not compared. A script that writes stale text fails here rather than passing `reproduced` while its documented procedure undoes a committed correction |
| `clone-script` | **in the clone**, the same script and sourced files have those same checksums. A clone running a different text is not running the subject under test, so where they differ this entry is `WARN` with `cause: declaration`, naming the differing file, and `reproduced` for that subject is `NOT_RUN` with `cause: unmeasurable` rather than `FAIL` |
| `image` | the artifact's `generated_by.image` software record matches the lock, or the difference is recorded |
| `lineage-<input>` | each declared input exists with its recorded checksum and its upstream manifest lists it as an output. Where the declared input is an upstream artifact's own `manifest.yaml` (`artifact_contract.md`), no manifest can list itself: the entry is satisfied instead by the producer's identity, and a producer rerun that changed only its run metadata leaves the consumer current |
| `cited` | the one check of a result written without a rerun: the subject's run identity is unchanged since the cited earlier result, whose status and cause this result carries |

### Transformation fidelity (`T`)

| entry | the question |
|---|---|
| `inputs` | every declared input and the output exist and match their recorded SHA-256 (Stage 1; a mismatch stops the audit of the subject) |
| `step-<n>` | the n-th declared step (an artifact's `operation.steps`, a figure's `filters` then `transforms`), checked by the route the table above assigns to its kind, by a method that is not the generating code |
| `shape` | dimensions, and the identity and order of rows and columns, are what the declaration and the characterization say |
| `counts` | every count the README or a characterization table states is recomputed from the object |
| `sample` | values at a seeded sample of at least 50 rows and 50 columns agree with an independent recomputation of the declared steps |
| `population` | a figure's plotted population and filter counts are what the cited sources give under the declared filters |
| `summary` | a figure's characterization table is recomputed from the plotted data |
| `code` | Stage 3: the generating script performs no operation the manifest and README do not declare, and every declared step with the declared parameters; an undeclared operation that changes what reaches the output is `FAIL`, a display-only one `WARN`, a declared step not performed `FAIL` |
| `precision` | every rounding or significant-figure precision at which an output column or a characterization table is stored is declared, by a step or by the README. An undeclared precision is `WARN` with `cause: declaration`; it had been filed under `code`, where nobody looking for a precision finding would think to search |
| `source` | Stage 4, once per chain: a property the source data must have if the output's values are right, derived from the declared steps before the source is opened, then tested against the source (see "The source implication") |

`<n>` is a position: inserting or removing a declared step renumbers every later `step-<n>`. A verifier reads a step's declaration only in that step's own check, and a result written before the change names its steps by the old positions.

### Statistical validation (`S`)

| entry | the question |
|---|---|
| `numbers` | each magnitude, count, interval and p- or q-value the statement gives is in the evidence at the locator, to the statement's precision |
| `evidence` | the evidence artifact is what it declares: its declared rule, method, thresholds and labels are the ones its numbers and objects come from (a README that declares FDR 0.01 over an object called at 0.05; a Wilcoxon test the tables do not hold; a label column that contradicts the sample ids). A disagreement established is `FAIL` on the claim, never a sentence in `limitations`, which holds what could not be checked |
| `unit` | `statistic.unit` is the design's unit, `n` counts it per group, and the evidence's inference treats it as independent |
| `method` | the declared method suits the design, the data and the question; its assumptions are checked or declared unavailable; a recomputation from the evidence agrees where the artifact holds the inputs |
| `multiplicity` | the family is declared and the quoted quantity is the adjusted one |
| `uncertainty` | every inferential magnitude carries an uncertainty and the effect is read at its size |
| `detectable` | for a `main` inferential claim whose reading depends on it, the effect the design could detect at the declared unit and n |
| `robustness` | for a `main` inferential claim, the direction holds across the alternative specifications the claim declares under `statistic.robustness` |
| `falsification` | for a `main` inferential claim, what observation would show the statement false, and whether the analysis looked for it |
| `population` | the statement's population is the one the evidence sampled, and the claim generalises no further than that: a statement about a cell line's behaviour read from one clone, or about a cohort read from the subset that passed a filter, says which it is |
| `consistency` | the claim does not contradict another stated claim it shares evidence with, and where two claims read the same artifact differently, the difference is declared rather than left for a reader to find |

A descriptive claim gets `numbers`, `evidence` and, when it compares or states a rate, `unit`; it is not held to inference it does not make. `robustness` and `falsification` are asked of `main` inferential claims only. `population` is asked of every claim that generalises beyond the rows it counts; `consistency` is asked of every claim that shares an evidence artifact with another.

### Figure fidelity (`F`)

| entry | the question |
|---|---|
| `inputs` | the rendered image the manifest's `outputs` names matches its recorded checksum and every cited source artifact matches its recorded checksum (a mismatch stops the audit of the figure) |
| `axes-<panel>` | the panel's axis labels, units, scale (linear or log) and range are as declared, and the calibration from the read ticks and the measured gridlines fits one axis |
| `groups-<panel>` | legend entries, facet labels and their order are the declared ones |
| `points-<panel>` | the extreme points of the panel and any labelled ones sit where the data put them, within 3 px |
| `distributions-<panel>` | each violin, box, density, histogram or bar has the range, median and quartiles (or height) the data give, within the picture's precision; a summary the picture does not draw or a value it cannot show is `NOT_RUN`, `cause: unmeasurable` |
| `lines-<panel>` | threshold lines and annotations sit at their declared values |
| `values-<panel>` | every number the picture prints, a table cell, a bar, tile or point label, a count in a strip or a key, is the declared value, formatted as declared |
| `colours-<panel>` | each mark's colour is the colour the declared scale gives its value, and the colour key's ticks sit at the values they label |
| `links-<panel>` | each band of a flow diagram joins the declared pair of nodes, with the thickness its declared count gives |
| `words` | caption, README and rendered content agree |

A figure with one panel uses the entry name without a panel.

A panel that draws no mark of an entry's kind is still checked, and the check states what was measured to show the absence, with its count. When the declaration has none of that kind either, the check is `PASS` for `lines` (the panel draws no undeclared line) and `NOT_APPLICABLE` for `points`, `distributions`, `values`, `colours` and `links` (the panel has no mark of that kind, so there is nothing that could be placed rightly or wrongly). When the declaration has a mark the picture does not draw, the check is `FAIL`. A mark the picture draws but cannot be measured, such as one colour among translucent overplotted marks, stays `NOT_RUN`, `cause: unmeasurable`: the auditor could not look, which is not the same as there being nothing to look at.

### The audit view
There is no aggregate audit and no stored aggregate. The picture across the audits is a join of what the subtrees already hold with `claims.yaml`, so it is computed when asked and never stored: `python3 tools/audit_view.py <project or workspace>` prints one row per claim and one row per subject.

A claim's row carries, per audit type, the worst status among the claim's evidence subjects that have a result of that type (rationale, reproducibility, transformation, figure), and for the statistics audit the claim's own result; "-" where nothing has run. An interpretive claim takes the worst row of the claims it depends on. Overall is the worst status present; a claim with no result at all is "not audited". A result whose checks are `PASS` but for ones that are closed or disposed of shows `ACCEPTED`, which ranks between `STALE` and `PASS`: the shortfall is still on the row, and it is not work the analysis owes. The subject rows show every audit's own status, so nothing is erased by the roll-up.

A file the view cannot read is named rather than skipped. A result, a manifest or `claims.yaml` that will not parse is listed at the end of the text output and under `unreadable` in `--yaml`, and the tool's exit status is 2: every row above it was built without that file, so a subject whose result will not parse would otherwise read in the grid exactly like one no auditor has reached. An empty result file is not this: it is valid YAML that records no status, which is a result still being written.

A result is about the subject as it was when checked. Every result records, per subject, the `sha256` of its output, `evaluated_at`, and the identity of the part of the subject its own audit reads.

The subject is hashed in six components (`tools/subject_identity.py --components`). Five are of the subject's own files, each the SHA-256 of that part of the manifest with `created_at`, every `modified_at` and `run_at` and `generated_by.environment` removed, or of the README without its environment sentence (the line beginning "Run in container" or "Rendered in container", which names the node); the sixth, `claims`, lies outside the directory and is described below the table:

| component | what it holds |
|---|---|
| `content` | `inputs`, `output`, `outputs`, `sources`, `sidecars` |
| `execution` | `generated_by`, `software` |
| `declarations` | the ids, `artifact_type`, `name`, `status`, `operation` less its reasons, `population`, `filters`, `transforms`, `plot`, `characterization`, and any manifest key the table does not name |
| `reasons` | `operation.rationale`, `operation.method_status`, `assumptions`, `limitations`, `scientific_question`, `importance`, `manuscript_label` |
| `narrative` | the `README.md` |
| `claims` | every claim in `claims.yaml` whose `evidence` names the subject, and no other: a claim that mentions the subject only in its prose does not concern it (`claims_contract.md`, "What a claim concerns"). Each claim is hashed without the fields no audit reads (`short_name`), as its own block checksum is |

A result records in `subjects[].identity` the components its audit read, and no others. The minimum per audit type, which the schema enforces, follows the role each audit has ("Audit roles"): the rationale verifier `declarations`, `reasons`, `narrative` and `claims`; the reproducibility verifier `content`, `execution` and `declarations`; the transformation verifier `content`, `execution`, `declarations` and `narrative`; the figure verifier `content`, `declarations` and `narrative`. An audit that reads more in a particular case records more than its minimum.

The transformation verifier records `execution` and `narrative` because its own catalog sends it to both: `code` reads the generating script and the README, and `counts` recomputes every count the README states (D-118). A script edited after a result was written, whose output bytes do not change, otherwise leaves that result showing `PASS` on a reading of a script that is no longer there.

`claims` is the one component that lies outside the subject's own directory. The rationale verifier asks whether the claims drawing on a subject take from it what it was made for, and whether every finding its README states is declared by a claim; those questions are answered against `claims.yaml`, so an edit there can turn the answer with the subject untouched. Only the claims that concern the subject are hashed, so one claim's edit does not stale every subject's result. A result written under 0.1.53 to 0.1.62 recorded each claim whole, short name included; the audit view takes that form as current too, until the claims change.

The view shows `STALE` when the subject changed in a way that audit would have seen: the checksum the subject's manifest lists now (`output.sha256` of an artifact, `outputs[].sha256` of a figure) differs from the recorded one, or one of the components the result listed now has a different hash. A step that ran again and wrote the same bytes with the same declarations keeps every component, so its results stay current and no audit repeats. An edit to a component a result did not list leaves that result current: a reworded rationale does not stale the reproducibility verifier's comparison, and a claim's edit does not stale the transformation verifier's arithmetic. An edit to a component a result did list stales it, and the result says nothing about the subject as it is now. A result that omits a component its audit type must record is `STALE` too: its audit has since been defined to read a part of the subject that result never looked at, so it cannot speak for the subject as it is.

A result that recorded `identity_sha256` instead (contract 0.1.37 to 0.1.41, one hash for the whole subject) is compared whole, and one that recorded neither (before 0.1.37) is `STALE` when the manifest's `created_at` is later than `evaluated_at`. `STALE` ranks below `ACCEPTED` and above `NOT_RUN`, so a claim whose evidence changed cannot show `PASS` or `ACCEPTED` until the audit runs again. The `audit.yaml` itself is not changed; it stays the current result of that audit type until the next one replaces it.

Anyone reads the view: the user on the host, the analysis agent at the start of a session, the meta agent in its generated state. No agent owns it and nothing has to be kept current.

## Scientific Context Review

The Scientific Context Review is not an audit. The audits above check the analysis against something verifiable: a declared step, a rerun, a manifest, a statistical assumption. Each has a right answer, so Loki can plant a fault and Heimdall can score whether it was caught. The review asks how the project's claims sit in the scientific record, which is expert judgment with no hidden truth. It is therefore kept apart from the audit machinery: it has its own directory, its own report shape, and no place in the audit view or in Loki/Heimdall scoring.

It takes the claims (`workspace/claims/claims.yaml`), the figures and artifacts each claim cites (with their manifests and READMEs), and the literature. It reads nothing from the audit agents or the audit view, so its reading of the science is independent of theirs. For each stated claim it distinguishes:

- consistent with prior work;
- consistent but extending prior work;
- inconsistent/surprising;
- potentially novel;
- unclear/mixed literature.

It separates data-supported claims from speculation, names alternative explanations, and does not claim novelty merely because a search found no precedent. Whether a claim's statement exceeds what the statistics support belongs to the statistical validation agent; the review judges whether the statement and its interpretation exceed what the literature supports.

It writes `workspace/scientific_context/`:

```text
workspace/scientific_context/
├── review.yaml              # current report, scientific-context-review schema
├── review.md                # the same report as prose for the reader
├── evidence/                # search records, citation lists, extracted passages
└── superseded/              # earlier reports, named by reviewed_at
```

The report records the reviewer's name and commit, the contract version and commit, the claims file reviewed with its checksum, the figures and artifacts consulted with their output checksums, one assessment per claim (keyed by `claim_id`) with its relation to prior work and the references behind it, and the review's limitations. The reviewer is not project-pinned.

The report stands beside the audits, not among them. The reader has two things: the audit view says whether the analysis is correct; the review says how the science holds up.

## Meta agent

The project meta agent is not an audit producer and not a reviewer.

It sees the whole project, contract, audit results, agent definitions/skills, and architecture. It may change a project's configuration (what it pins, mounts, and instructs its agents to do; see `bindings.md`), the shared resources, and the shared agent images, but never the scientific outputs, the audit results, or the review. Workflow-improvement findings that are not configuration changes are written **outside the project**.

Its job is to ask whether the overall analysis-and-verification system can be improved.

## Loki and Heimdall

Loki is an adversarial mutation agent.

It:

- starts from a clean project snapshot;
- creates a disposable copy or copy-on-write view;
- introduces plausible hidden faults;
- records the true mutations privately;
- exposes the mutated project to the same audit bindings used in production.

Heimdall compares audit findings with Loki's hidden mutation manifest.

Development mutations and held-out mutations should be kept separate so verifier improvement is not mistaken for memorization of the test suite.
