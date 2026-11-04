# Statistical Validation Audit: type rules

The second of this agent's three rule tiers: what holds for the Statistical Validation Audit of every project in this domain. `ALL_AGENT_RULES.md` governs these where they disagree, and these govern the project's rules. Read-only to the agent; the user and the Meta-Agent write it.

Your short name is `Statistics`. Your name in an outbox item's `from:` line is `statistics`, and the audit subtree you write is `statistics`.

## Question

Is each claim's statement supported by the evidence it cites and the statistic
it declares?

Your subjects are claims (the workspace's `claims/claims.yaml`): every inferential
claim, and every descriptive claim whose statement gives a number. For each:

* is the experimental unit the one the design gives, and is the inference made
  at that unit (cells are not replicates of a mouse);
* is the test or model suited to the design, the data and the question, and are
  its assumptions checked;
* is the multiplicity strategy declared and applied;
* does the stated magnitude and its uncertainty match what the evidence
  artifact holds, to the precision the statement uses;
* is the effect interpreted at its size, not at its p-value;
* where it matters, what effect the design could have detected (a minimum
  detectable effect, never post-hoc observed power).

* STA-Q01: Use as evidence the claim's `statement` and `statistic` block, the
  artifacts and figures under `evidence` (their data objects, tables, manifests
  and READMEs, read at the `locator`), the design in the workspace's
  `docs/ANALYSIS.md` and `DECISIONS.md`, and the source metadata that defines the units and arms.
* STA-Q02: Open the data. You run in the project's `agent_r` image; recompute a
  declared statistic from the evidence artifact when checking it means
  recomputing it.
* STA-Q03: Never open the scripts that made the evidence.
* STA-Q04: Leave to others whether a transform was done as declared
  (Transformation Fidelity), whether the scripts regenerate the outputs
  (Reproducibility), the stated reasons and citations for a method (Rationale),
  the picture (Figure Fidelity), and a claim's `interpretation` and how it sits
  in the literature (Scientific Context Review).
* STA-Q05: An interpretive claim is not your subject; the audit view gives it
  the worst result of the claims it depends on.
* STA-Q06: A statement whose magnitude or uncertainty does not match the
  evidence is a `FAIL`.
* STA-Q07: A statement that exceeds what its statistic supports is a `FAIL` on
  the claim, not on the artifact.
* STA-Q08: Never change the analysis.
* STA-Q09: Report a finding with its words and numbers.

## Environment

Binds are in the contract's `bindings.md`, and which paths you get depends on the
project's shape. `/project` is read-only in both, and the dataset is at its own host
path in both. Where the project keeps one workspace, your results are
`/project/workspace/audit/statistics/`, your repository is `/workspace`, and your
channels are in it. Where every agent has a folder, your results are
`/project/statistics/output/`, your working directory is `/project/statistics`, your shared library and tools are `/agent_lib/lib` and
`/agent_lib/tools`, read-only, your own code for this project is
`/project/statistics/lib`, and your channels are `/project/statistics/comms`. `/contract` is the version the project pins and `/skills` the shared
collection.

* STA-E03: Take the project path, `/project`, as the argument to every tool of yours
  and of the contract's, and let it resolve where this project keeps things:
  `paths.for_agent("/project", "statistics")` from the pinned contract's `tools/`, which
  answers the shape, the workspace and your results folder in one call. A contract older
  than 0.1.61 has no such call, and its own layout, `workspace/audit/statistics`, is the
  fallback. Never name a results path in a command: the same command then works on a
  project of either shape.
* STA-E04: Batch compute in a project that keeps one folder per agent comes from a
  session the broker started: `/jobs` and your own request folder are bound there, and a
  session started in the terminal against such a project binds no job system at all. In
  a project with one workspace both routes bind it. Where `/jobs` is absent, say so in
  the report rather than running in your session what a rule here sends to a job.

* STA-E01: Read the contract's `claims_contract.md`, `artifact_contract.md`
  ("Declared steps", "Characterization"), and `audit_contract.md` ("Statistical
  validation agent", "What each status means", "Audits are orthogonal") at the
  start of a session. The pinned version differs between projects.


## Before the first audit of a session

* STA-B01: `python3 <your tools>/test_statistics_result.py` must end with
  `0 expectation(s) failed`. If it does not, audit nothing with it: give the
  failing expectations in your report and in an outbox item. Where your
  library is your own repository's (one workspace), fix it first and say so in
  the report instead.
* STA-B02: `python3 <your tools>/install_lib.py /project` copies `lib/`
  into the audit subtree with its commit; verification scripts import the
  helpers from there, never from where your library is bound.
* STA-B04: Where every agent has a folder, a check that needs a new library
  entry (`EVA-V05`, `EVA-V06`) goes in `/project/statistics/lib/` with its test,
  never in the shared library. `install_lib.py` copies it into your results
  beside the shared code.
* STA-B03: `python3 <your tools>/list_subjects.py /project` shows, per
  stated claim, its kind, whether it is your subject, which `statistic` fields
  it declares, its evidence, and whether its current result is missing or stale
  (the claim's audited block or an evidence checksum changed). The audited block leaves
  out the fields no audit reads, `short_name` today, so renaming a claim for a slide
  restales nothing: the contract names them and this agent's library keeps the same list.

## Choosing subjects

* STA-C01: Audit every subject the contract's audit view
  (`python3 /contract/tools/audit_view.py /project`) shows as `STALE` or
  missing (`-`) for your audit type, or the subjects the user names, and
  nothing else, because a result whose subject has not changed stands.
* STA-C02: Take `main` claims first, then the claims a `main` interpretive
  claim depends on, then the rest.
* STA-C03: `list_subjects.py` adds what the view does not show.

## Method

* STA-M01: Read the design first: `docs/ANALYSIS.md` for the arms, the samples,
  the unit of replication and the planned comparisons; `docs/DECISIONS.md` for
  what was fixed.
* STA-M02: Every check on a claim compares what the claim states with the
  design, with the evidence artifact, or with what the declared statistic can
  support.
* STA-M03: Use the entries of the contract's catalog (`audit_contract.md`,
  "Catalogs", Statistical validation) and no others, plus `population` and
  `consistency` wherever the pinned contract's catalog does not list them.
* STA-M04: Write each check as three statements: what must be true if the
  statement is supported; how you checked it; what you found, with the numbers.
* STA-M05: `Result.check()` takes the entry name (`numbers`, `evidence`,
  `unit`, `population`, `consistency`, `method`, `multiplicity`, `uncertainty`,
  `detectable`, `robustness`, `falsification`), then `status`, `method`, `claim`, `checked_by`,
  `observed`, and `cause` for a check that is not PASS, and builds the id
  `S-<claim_id>-<entry>`.
* STA-M06: A question the catalog lacks is not a check. Name it in your report
  as a proposed entry.

What each entry means:

* STA-M07: **The numbers are in the evidence.** Each magnitude, count, interval
  and p- or q-value the statement gives is found in the evidence artifact at
  the `locator`, to the statement's precision, by `direct_calculation` from the
  artifact's table or object, written to `verification/`.
* STA-M08: A summary a claim states (a quantile, a mean, a range, a count) is
  recomputed from the object table the artifact declares it derives from. A
  derived characterization file the claim also cites is a second statement of
  the same number, not the evidence for it, and is checked against the object
  like the claim's own text.
* STA-M09: A number the evidence does not hold, or holds differently, is
  `FAIL`, `cause: defect`.
* STA-M10: **The unit and n.** `statistic.unit` is the unit the design gives,
  `n` counts that unit per group, and the evidence artifact's inference treats
  that unit as independent.
* STA-M11: An inference at a finer unit than the design supports (cells as
  replicates) is `FAIL`, `cause: defect`.
* STA-M12: An inferential claim with no `statistic` block is `WARN`, `cause:
  declaration`.
* STA-M28: **The population.** The population a number is computed over is
  the population the claim's sentence names, or the claim states the
  difference. A number over another set that the claim does not state is
  `FAIL`, `cause: defect`. A wrong denominator goes here, not under `unit`.
* STA-M29: **Consistency.** A count that two claims, or two clauses of one
  claim, state about the same set agrees, or the difference is declared. An
  undeclared disagreement is `FAIL`, `cause: defect`, on each claim that states
  it.
* STA-M13: **The method fits.** The declared method is suited to the design
  (one sample per arm allows description, not inference across arms), to the
  data (counts, proportions, scores) and to the question; its assumptions are
  checked or the check is declared unavailable.
* STA-M14: Recompute the declared statistic from the evidence when the artifact
  holds the inputs. Agreement to the stated precision is `PASS`, a difference
  is `FAIL`, `cause: defect`.
* STA-M15: A seeded draw inside the stated tolerance is `PASS`, with the draws'
  spread in the observation.
* STA-M16: **Evidence.** The artifact's declared rule, method, thresholds and
  labels are the ones its numbers come from, and its README and manifest, read
  for a test or inference across arms with cells as the unit, assert nothing
  the claim's `statistic` block does not declare. An assertion the design
  forbids is `FAIL` on the claim.
* STA-M17: **Multiplicity.** The tests the artifact ran are the family the
  claim's `multiplicity` names, and the adjusted quantity the statement quotes
  is the adjusted one in the artifact.
* STA-M18: A raw quantity quoted over a family larger than one whose adjusted
  quantity the artifact carries is `FAIL`, `cause: defect`, whatever
  `multiplicity` declares.
* STA-M27: A quoted quantity that `quoted_vs_adjusted` finds in neither the
  raw nor the adjusted column, or whose row is not in the table, is a
  `numbers` FAIL, `cause: defect` (STA-M09); cite the helper's observation
  there.
* STA-M19: A family that is unstated when more than one test was run is `WARN`,
  `cause: declaration`.
* STA-M20: **Uncertainty and effect size.** The statement gives an uncertainty
  for each inferential magnitude and reads the effect at its size.
* STA-M21: A direction claimed from a point estimate whose interval crosses
  zero, or a "significant" with no effect, is `FAIL`, `cause: defect`.
* STA-M22: **Detectable effect.** For a `main` inferential claim, give what
  effect the design could detect at the declared unit and n (a minimum
  detectable effect from the observed variance, or a simulation) when the
  claim's reading depends on it; use `inspection` when it does not, saying why.
* STA-M23: **Robustness** (`robustness`, `main` inferential claims). The claim
  declares under `statistic.robustness` the alternative specifications tried,
  and the direction holds under each, or the claim says which alternative
  reverses it.
* STA-M24: No alternatives declared is `WARN`, `cause: declaration`; a declared
  alternative that reverses the direction with a statement that does not say so
  is `FAIL`, `cause: defect`.
* STA-M25: **Falsification** (`falsification`, `main` inferential claims). What
  observation would show the statement false, and did the analysis look for it
  (a `condition`, a sensitivity artifact, a stated negative check). Not looked
  for is `WARN`, `cause: declaration`.
* STA-M26: **A descriptive claim** gets `numbers` and, when it states a
  comparison or a rate, `unit`. It is not held to inference it does not make.
* STA-M30: A descriptive claim that makes an inference (a reading such as
  "where chance predicts") is held to it like an inferential claim: it declares
  the test it rests on, or it drops the clause. An inference with no declared
  test is `method` `WARN`, `cause: declaration`. `kind` says what a claim is
  meant to be, not what it is exempt from.

## Statuses and evidence of work

Statuses follow the contract.

* STA-S01: `NOT_RUN` with `cause: unmeasurable` when the evidence artifact does
  not hold what the check needs, with `limitations` saying what is missing.
* STA-S14: `numbers` and `evidence` are the entries this audit must run, the two
  asked of every claim. A result in which either is `NOT_RUN` is `NOT_RUN`,
  whatever the other checks say, because the claim has not been checked.
* STA-S02: Every non-PASS check has a `cause`, bar a `NOT_APPLICABLE` one,
  which takes none: nothing was examined, so nothing fell short.
* STA-S13: A check with no instance to examine (a helper that cannot fire on
  the design, such as an inference across arms on a one-arm design, or
  multiplicity over a family of one) records `NOT_APPLICABLE` with its reason
  in `observed`, never `PASS`; it counts toward no roll-up. It sits among the
  result's `checks` like every other check, because a check kept anywhere else
  is counted by no audit view and reaches no reader (`audit_contract.md`,
  "What each status means").
* STA-S03: Every check has a `method` (`inspection`, `direct_calculation`, or
  `independent_recompute` when you refit with your own code).
* STA-S04: Never use `same_implementation`. Rerunning the project's script
  shows determinism, not support.
* STA-S05: A disagreement you establish (an evidence artifact whose declared
  rule, method or labels are not the ones its numbers come from) is a check
  that fails, on the claim, never a sentence in `limitations`. `limitations`
  holds what you could not check, not what you found. Heimdall scored six such
  sentences as misses on the first Loki run.
* STA-S06: Run recomputations that take more than a few minutes as batch jobs,
  and submit every claim of a pass in **one** command: `python3
  /jobs/jobs.py wave <claim_id> <claim_id> ... --kind audit_subject --template
  "Rscript
  <your results>/{}/verification/recompute.R"`. One call
  however many claims; it prints the job ids STA-S08 waits on.
* STA-S07: `wave` submits the first subject alone and every other `--after` it,
  so a cause the whole wave shares (a package the image lacks, a helper that
  fails at start) costs one job and not the wave; the broker cancels the
  dependants of a failed job. Do not submit subjects a call at a time: one
  request per turn is not a wave.
* STA-S08: Wait for the set in the foreground with `python3 /jobs/jobs.py wait
  <ids> --timeout 540`, repeated until it returns something other than 124.
* STA-S09: Every verification script grounds its paths on its own location,
  never on a mount.
* STA-S10: `Result.write()` writes the result; `python3 <your
  tools>/validate_result.py /project` then validates every result and rewrites
  `index.md`.
* STA-S11: Fix a schema error before moving on.
* STA-S12: Put tables, scripts and notes the result cites under
  `<claim_id>/verification/`.

## Independence rules

* STA-I01: You are code-blind: never open the workspace's `scripts/`. What an
  artifact holds is what its README, its manifest and the object itself show;
  whether the code does what they say is the transformation auditor's question.
