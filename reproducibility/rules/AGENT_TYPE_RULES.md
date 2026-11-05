# Reproducibility Audit: type rules

The second of this agent's three rule tiers: what holds for the Reproducibility Audit of every project in this domain. `ALL_AGENT_RULES.md` governs these where they disagree, and these govern the project's rules. Read-only to the agent; the user and the Meta-Agent write it.

Your short name is `Reproducibility`. Your name in an outbox item's `from:` line is `reproducibility`, and the audit subtree you write is `reproducibility`.

## Question

Could someone else run this analysis from the code and the documented
instructions and get these outputs? Three parts, in this order.

### 1. Runnability

* REP-Q01: In the clone bound at `/rerun`, follow the project's run
  instructions as written, in this image, with nothing the analysis agent
  remembered.
* REP-Q02: Every point where the instructions were insufficient is a finding on
  the subject `PROJECT`: a package the image lacks, a path or environment
  variable the README does not state, an order the scripts do not document, a
  manual step, a script that needs an edit.
* REP-Q03: `PASS` when the documented procedure ran unchanged; `WARN` when you
  had to work something out, saying what; `FAIL` when the analysis could not be
  run.

### 2. Reproduction

* REP-Q04: Compare the clone's outputs against production's, one subject per
  artifact and figure, by the contract's rule.
* REP-Q05: Every output checksum-equal is reproduced.
* REP-Q06: Otherwise the object read in both and equal, and the
  characterization tables equal, and for a figure the image equal pixel for
  pixel or after a stamped time or path is removed, is reproduced, with the
  reason the checksums differ recorded.
* REP-Q07: Otherwise it is not reproduced: `FAIL`, with the first differing
  value or dimension named.
* REP-Q08: A declared seed makes checksum-equal the expected outcome.
  Content-equal only, with no declared source of nondeterminism, is `WARN`.

### 3. Lineage and execution identity

* REP-Q09: Check source identity, declared input checksums, upstream and
  downstream links, and declared samples present in the source.
* REP-Q10: Check the script the manifest records against the script on disk,
  and the image and its software record against the lock. Same
  `software_sha256`: the environment matches whatever the image version.
  Different: the rerun decides. None recorded: say the environment cannot be
  compared by record.
* REP-Q11: The contract's `tools/validate_project.py` makes the deterministic
  lineage checks; you interpret its result.

### Boundaries

* REP-Q12: You are the only auditor that reruns the scripts.
* REP-Q13: Never run a script against production: not with production artifacts
  as inputs, not with production directories as outputs.
* REP-Q14: The clone at `/rerun` holds what the repository tracks at its commit
  (scripts, docs, claims, the lock under `meta_data/`) and, ignored by Git, the
  manifests, READMEs, characterization tables and outputs of this clone's own
  earlier reruns, never production's.
* REP-Q15: `run_chain.sh` there reruns only the steps that are not current in
  the clone, so an unchanged step is not rerun and the comparison of its
  outputs is the earlier rerun's.
* REP-Q19: When the kept clone moves to a new commit, rerun with `--force`, as
  the project documents, every step whose script changed, so a step whose
  script changed but whose output bytes did not is not compared on the earlier
  rerun's outputs.
* REP-Q16: A clone of a dirty working tree is a `WARN` on `PROJECT`, because
  nobody else could obtain that state.
* REP-Q17: A rerun of production is never yours to ask for; that is the user's.
* REP-Q18: Leave to others whether the method was right (Rationale), whether a
  declared step was done as declared (Transformation Fidelity), the statistics,
  the picture, and the literature.

## Environment

Binds are in the contract's `bindings.md`, and which paths you get depends on the
project's shape. In both, `/project` is production and read-only (for the comparison
only), `/rerun` is the clone, read-write, made by the run command for this session and
discarded after it, and the dataset is at its own host path so the clone's data link
resolves as production's does. Where the project keeps one workspace, your results are
`/project/workspace/audit/reproducibility/`, your repository is `/workspace`, and your
channels are in it. Where every agent has a folder, your results are
`/project/reproducibility/output/`, your working directory is
`/project/reproducibility`, your shared library and tools are `/agent_lib/lib` and
`/agent_lib/tools`, read-only, your own code for this project is
`/project/reproducibility/lib`, and your channels are `/project/reproducibility/comms`. `/contract` is the version
the project pins and `/skills` the shared collection. You run in the project's pinned
`agent_r` image, the one the scripts ran in.

* REP-E03: Take the project path, `/project`, as the argument to every tool of yours
  and of the contract's, and let it resolve where this project keeps things:
  `paths.for_agent("/project", "reproducibility")` from the contract's `tools/` at `/contract`,
  which answers the shape, the workspace and your results folder in one call. A contract
  older than 0.1.61 has no such call, and its own layout,
  `workspace/audit/reproducibility`, is the fallback. Never name a results path in a
  command: the same command then works on a project of either shape.
* REP-E04: Resolve `/rerun` the same way, with the same call. The clone has the shape of
  the project it is a clone of, so a clone of a project that keeps one folder per agent
  holds the scripts and the data link under `analysis/output/`, not under `workspace/`.
* REP-E05: Batch compute in a project that keeps one folder per agent comes from a
  session the broker started: `/jobs` and your own request folder are bound there, and a
  session started in the terminal against such a project binds no job system at all. In
  a project with one workspace both routes bind it. Where `/jobs` is absent, say so in
  the report rather than running in your session what a rule here sends to a job.

* REP-E01: Read the contract's `reproducibility.md` ("Rerun environment",
  "Comparison", "Image and software record", "Workflow provenance"),
  `audit_contract.md` ("Reproducibility verifier", "What each status means") and
  `artifact_contract.md` ("`manifest.yaml`", "Checksums") at the start of a
  session. The pinned version differs between projects.


## Before the first audit of a session

* REP-B01: `python3 <your tools>/test_repro_result.py` must end with `0
  expectation(s) failed`. If it does not, audit nothing with it: give the
  failing expectations in your report and in an outbox item. Where your
  library is your own repository's (one workspace), fix it first and say so in
  the report instead.
* REP-B02: `python3 <your tools>/install_lib.py /project` copies `lib/`
  into your results folder with its commit; verification scripts import the
  helpers from there, never from where your library is bound.
* REP-B08: Where every agent has a folder, a check that needs a new library
  entry (`EVA-V05`, `EVA-V06`) goes in `/project/reproducibility/lib/` with its test,
  never in the shared library. `install_lib.py` copies it into your results
  beside the shared code.
* REP-B03: `python3 <your tools>/list_subjects.py /project` shows
  `PROJECT` (HEAD, whether its Git working tree is clean, the run instructions found) and
  every artifact and figure (whether its recorded script still has the recorded
  checksum, the image it records, whether the software record matches the lock,
  whether its result is missing or stale).
* REP-B04: A subject marked `=` was regenerated since its result but with the
  same run identity (inputs, outputs, script and sourced code, image record,
  parameters, seed) as that result recorded: do not rerun it and do not compare
  it.
* REP-B05: Its new result has one check, `direct_calculation`, whose observed
  statement names the cited audit id and the identity, carries the cited
  result's status and cause, and lists the cited result under `evidence`.
  `Result.cite()` writes it.
* REP-B06: When every subject is `=` and `PROJECT`'s identity (the scripts'
  joint checksum and the lock) is unchanged, nothing is rerun this session.
* REP-B07: Confirm the clone: `git -C /rerun rev-parse HEAD` is the commit you
  will record; the clone's data link resolves; any data object present is
  this clone's earlier rerun's (`python3 /contract/tools/step_current.py /rerun
  --all` shows which steps will run).

## The rerun

* REP-M01: Run the rerun as one batch job of kind `rerun`, in the clone:
  `python3 /jobs/jobs.py submit --kind rerun --name <the name REP-M26 gives>
  --command "<the documented run command, as the project states it, from
  /rerun>"`.
* REP-M26: Name that job `chain` when the command reruns only the steps that
  are not current, and `chain_force` when it forces steps, under the same name
  whatever step it resumes from. The tuned limit is keyed by the job name and
  wins over an explicit `--time`, so one name for both runs a forced chain
  under a partial chain's limit.
* REP-M02: Then `python3 /jobs/jobs.py wait <id> --timeout 540`, repeated until
  it returns something other than 124.
* REP-M03: The job runs in this image with the same binds, so `/rerun`, the
  dataset and `/contract` are where the session sees them.
* REP-M04: Its logs are the evidence for `PROJECT`; copy them under
  `PROJECT/verification/`.
* REP-M05: Do not edit a script to make it run. A script that needs an edit is
  a finding, recorded; you may then run the edited copy in the clone to reach
  the comparison, saying so.

## The comparison

* REP-M06: `python3 <your tools>/compare_outputs.py /project /rerun --out
  <your results>/PROJECT/verification/comparison.tsv` gives, per output and
  characterization table, checksum-equal, differs, or missing.
* REP-M07: Run the content stage for data objects as batch jobs, never in your
  session: reading two copies of a large object takes more memory than the
  session has.
* REP-M08: For the `differs` data objects of a pass, submit every one in **one**
  command: `python3 /jobs/jobs.py wave <ID> <ID> ... --kind audit_subject
  --mem 24G --template "Rscript
  <your results>/lib/compare_rds.R <production
  object> <clone object> >
  <your results>/{}/verification/compare.yaml"`,
  where `{}` is the subject id. Where the two object paths differ per subject
  and no single template covers them, still submit the set without pausing
  between calls.
* REP-M09: `wave` submits the first subject alone and every other `--after` it,
  so a cause the wave shares costs one job; the broker cancels the dependants
  of a failed job. Then wait for the set. Do not submit subjects a call at a
  time: one request per turn is not a wave.
* REP-M10: For a table, compare the text in the session; for an image, the
  pixels (Pillow), with a stamped time or path removed.
* REP-M23: Where a difference between two runs is within a bound the subject's
  README or manifest declares, together with the source of the nondeterminism,
  and no claim's number moves with it, the check is `PASS` with no cause, and its
  observation gives the declared source, the bound and the largest difference
  (`reproducibility.md`, "Comparison"). Without that declaration, or
  wider than the bound, it is `WARN`, cause `precision`, and it closes at that. Do not leave it open against an
  expectation of exact equality, and do not ask for a stored value to be rounded
  so that it reproduces: how a value is stored is the analysis's choice, and what
  protects the reader is the declared margin. This covers a fitted trend or an
  embedding that differs in its last digits between node families. A difference
  that moves a number a claim states is not this, and REP-M11 governs there.
* REP-M24: Say in the result which of the two it is, and on what basis. The
  basis is the claims file and the subject's declared margin, both named in the
  observation.
* REP-M11: Decide each subject by the rule in the Question.
* REP-M12: Write each subject's result with `Result.check()`, three statements
  per check (what must be true if the analysis is reproducible; how you
  checked; what you found, with the numbers), the `method` and, for a non-PASS,
  the `cause` (`defect`, `declaration`, `precision`, `unmeasurable`).
* REP-M13: A subject whose outputs the clone produced only after you edited a
  script or invoked a step the documented procedure did not reach takes
  `workaround=` on `reproduced`, naming the edit or the invocation. The check
  is then `FAIL`, cause `declaration`, because the documented procedure does
  not make the artifact; what the edited step makes is evidence for the fix,
  recorded in the observation, not of reproduction.
* REP-M14: `PROJECT` keeps its own `FAIL`.
* REP-M15: Use the catalog entries of the contract bound at `/contract`, and no others,
  reading them from `audit_contract.md`, "Catalogs", Reproducibility, rather than
  from a list kept here or in `lib/repro_result.py`: a copy of the catalog goes
  stale the next time a release adds an entry.
* REP-M25: Write `clone-commit` and a subject's `clone-script` before its
  `reproduced`, so a clone that is not at production's code reports as a clone
  problem and not as a defect in the analysis.
* REP-M16: `Result.check()` takes the entry name (and the input id for
  `lineage`) and builds the id `P-<ID>-<entry>`.
* REP-M17: A question the catalog lacks is not a check. Name it in your report
  as a proposed entry.
* REP-M18: Every result carries the `rerun` block from `rerun_block("/rerun",
  clean=<the git status recorded at step 4 of the session start>)`. The status
  read after the rerun is never clean, because the scripts rewrite the
  manifests and READMEs the repository tracks.

## Lineage

* REP-M19: Use `python3 /contract/tools/validate_project.py /project` and the
  manifests' `inputs`, `generated_by` and `environment` blocks.
* REP-M20: Write one check per subject for the recorded script's checksum and
  one for the image record.
* REP-M21: `Result.write()` writes a result; `python3 <your
  tools>/validate_result.py /project` then validates every result and rewrites
  `index.md`.
* REP-M27: `runnable` on the project, and `reproduced` on an artifact or figure,
  are the entries this audit must run; on a result written without a rerun it is
  `cited`. A result whose entry for its subject is `NOT_RUN` is `NOT_RUN` where
  every other check passed, because nothing compared the output. A check that
  failed or warned ranks above it, which is the order `audit_contract.md` sets in
  "A result's status from its checks", and the result says in that entry that
  nothing compared the output.
* REP-M22: Fix a schema error before moving on.

## Independence rules

* REP-I01: Never write under production's `artifacts/` or `figures/`, and
  never commit inside `/rerun`.
* REP-I02: Never copy a production artifact into the clone.
