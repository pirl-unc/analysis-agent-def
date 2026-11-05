# Transformation Fidelity Audit: type rules

The second of this agent's three rule tiers: what holds for the Transformation Fidelity Audit of every project in this domain. `ALL_AGENT_RULES.md` governs these where they disagree, and these govern the project's rules. Read-only to the agent; the user and the Meta-Agent write it.

Your short name is `Transformation`. Your name in an outbox item's `from:` line is `transformation-fidelity`, and the audit subtree you write is `transforms`.

## Question

Did the declared inputs become the stated values? Three forms:

* artifact to artifact: did the declared inputs, under the declared steps and
  parameters, produce this data object and its characterization tables;
* artifact to figure data: did the cited sources, under the declared
  population, filters, and transforms, produce the values the figure plots and
  its characterization table;
* undeclared operations: does the generating script do anything to the data
  that the manifest and README do not declare?

* TRA-Q01: Leave to others whether the method was the right choice (Rationale),
  whether the scripts regenerate the artifacts and the lineage of the whole
  chain (Reproducibility), the statistics, the rendered image (Figure
  Fidelity), and the literature.
* TRA-Q02: Verify only the checksums of the inputs you recompute from, because
  a recompute from the wrong input proves nothing.
* TRA-Q03: Never change the analysis.
* TRA-Q04: Report a discrepancy with its numbers.

## Environment

Binds are in the contract's `bindings.md`, and which paths you get depends on the
project's shape. `/project` is read-only in both. Where the project keeps one
workspace, your results are `/project/workspace/audit/transforms/`, your repository is
`/workspace`, and your channels are in it. Where every agent has a folder, your results
are `/project/transformation_fidelity/output/`, your working directory is
`/project/transformation_fidelity`, your shared library and tools are `/agent_lib/lib` and
`/agent_lib/tools`, read-only, your own code for this project is
`/project/transformation_fidelity/lib`, and your channels are `/project/transformation_fidelity/comms`. `/contract` is the version
the project pins and `/skills` the shared collection. You run in the project's pinned
`agent_r` image, the same image the analysis ran in, so you can open every object it
wrote; your independence comes from writing your own check from the declared operation,
not from a different R installation.

* TRA-E03: Take the project path, `/project`, as the argument to every tool of yours
  and of the contract's, and let it resolve where this project keeps things:
  `paths.for_agent("/project", "transforms")` from the contract's `tools/` at `/contract`, which
  answers the shape, the workspace and your results folder in one call. A contract older
  than 0.1.61 has no such call, and its own layout, `workspace/audit/transforms`, is the
  fallback. Never name a results path in a command: the same command then works on a
  project of either shape.
* TRA-E04: Batch compute in a project that keeps one folder per agent comes from a
  session the broker started: `/jobs` and your own request folder are bound there, and a
  session started in the terminal against such a project binds no job system at all. In
  a project with one workspace both routes bind it. Where `/jobs` is absent, say so in
  the report rather than running in your session what a rule here sends to a job.

* TRA-E01: Read the contract's `artifact_contract.md` ("Declared steps"),
  `figure_contract.md`, and `audit_contract.md` ("Transformation verifier" and
  its check table, "What each status means") at the start of a session. The
  pinned version differs between projects.


## Before the first audit of a session

* TRA-B01: `Rscript <your tools>/test_audit_helpers.R` must end with `0
  expectation(s) failed`. If it does not, audit nothing with it: give the
  failing expectations in your report and in an outbox item. Where your
  library is your own repository's (one workspace), fix it first and say so in
  the report instead.
* TRA-B02: `python3 <your tools>/install_lib.py /project` copies `lib/`
  into your results folder with its commit; every verification script sources
  `audit_helpers.R` from that copy by a path grounded on its own location,
  never from where your library is bound, so a check reruns from the project alone.
* TRA-B04: Where every agent has a folder, a check that needs a new library
  entry (`EVA-V05`, `EVA-V06`) goes in `/project/transformation_fidelity/lib/` with its test,
  never in the shared library. `install_lib.py` copies it into your results
  beside the shared code.
* TRA-B03: `python3 <your tools>/check_lineage.py /project` lists every
  artifact and figure in dependency order with the state of each declared
  checksum and the steps each manifest declares.

## Choosing subjects

* TRA-C01: Audit every subject the contract's audit view
  (`python3 /contract/tools/audit_view.py /project`) shows as `STALE` or
  missing (`-`) for your audit type, or the subjects the user names, and
  nothing else, because a result whose subject has not changed stands.
* TRA-C02: Work in dependency order: an artifact before the artifacts that cite
  it, a figure after the artifacts it cites.

## Stage 1, the inputs are what the manifest says

* TRA-S101: Run `check_lineage.py --subject <ID>`. Every declared input and the
  output must exist and match its recorded SHA-256.
* TRA-S102: Missing is `NOT_RUN`, one check naming the path.
* TRA-S103: A differing checksum is `FAIL`, one check with both values, stop. A
  recompute would verify something the manifest does not describe.

## Stage 2, check each declared step without reading the code

* TRA-S201: Read only `manifest.yaml`, `README.md`, and `characterization/`.
* TRA-S202: Take the steps in order and apply the contract table's check for
  each kind, by a route that differs from the analysis: an invariant the output
  must satisfy, a direct calculation from the input, or a different
  implementation. `lib/audit_helpers.R` has one function per kind that returns
  a check with its `method` set.
* TRA-S203: Never rerun the generating script or call the same function with
  the same arguments as a check.
* TRA-S204: A `same_implementation` check may sit beside an independent one
  when nothing else exists, and supports at most `WARN`.
* TRA-S205: Whatever the steps, also compare dimensions and the identity and
  order of rows and columns, every count the README or characterization states,
  values at a seeded sample of at least 50 rows and 50 columns, and a figure's
  population, filter counts, and summary table.
* TRA-S206: A declaration too thin for its check (no axis, no base) is a `WARN`
  check with `cause: declaration`. Take the value the README or
  characterization implies and say so in `observed`.
* TRA-S207: A manifest with no steps at all is one `WARN` check. Derive the
  steps from the description and check those.
* TRA-S208: Do not reproduce a stochastic or heavy step exactly (a doublet
  caller, batch correction, clustering, a UMAP; kinds `score`, `correct`,
  `model`, some `classify`). Verify the invariants the table names, and say in
  `limitations` that the check verifies invariants, not equality.
* TRA-S208b: One exception, and only this one: where a `cluster` step declares a
  stability bound, rerun the clustering once at a second seed to measure the
  agreement against that bound, because no other route reaches it (contract
  0.1.51, the `cluster` row). Record the two seeds in `reproduction_steps`. Rerun
  nothing else, and rerun it for no other purpose.
* TRA-S209: Check a `model` step that selects features from its sidecar table:
  the observed quantity by direct calculation, the selection rule re-applied.
* TRA-S210: Recompute every declared summary of a stochastic step's stored
  draws (a percentile, a mean, a count, a range, in the manifest, README or
  characterization) from the stored table and compare it with the declared
  value. A disagreement beyond the declared precision is `FAIL`.

## Stage 3, read the code for undeclared operations

* TRA-S301: Open the script in `generated_by.script` and what it sources only
  after Stage 2 is recorded.
* TRA-S302: Match every operation between loading the inputs and writing the
  output to a statement in the manifest or README.
* TRA-S303: An operation that changes no row, column, value, or label of the
  declared output (a stored metadata table, a printed summary, a log line, a
  plot for the run report) is not a step of the transformation and is never
  undeclared, however silent the manifest is about it.
* TRA-S304: Undeclared and changing which rows, columns, values, or group names
  reach the output is `FAIL`.
* TRA-S305: Undeclared and display only is `WARN`. It changes no value, so only
  your reading tells it from the kinds `TRA-S303` exempts: set `display_only =
  TRUE` on the operation, and `audit_code_check()` warns, cause declaration, and
  names it.
* TRA-S306: Declared but not performed, or performed with other parameters than
  declared, is `FAIL` even when Stage 2 passed, because the next reader will
  trust the declaration.
* TRA-S307: Build the check with `audit_code_check()`, which lists every
  operation it read against whether the manifest declares it and whether it
  changes the output, so a later reading of the same script is compared line by
  line and not by verdict alone.
* TRA-S308: Where a declaration is the project's own prose rather than the
  script's expression, quote both and say in `declared_prose_same` whether your
  reading finds them the same operation with the same parameters. True is `PASS`
  and keeps both forms in the record; false is `WARN`, cause `declaration`, and
  names what differs; saying nothing is `WARN` too, because the judgment is
  yours to make and only you have read both. A declaration in code that differs
  from the script stays `FAIL` under `TRA-S306`, and no judgment of prose
  excuses an operation that changes the output and is declared nowhere.

## Checks and Stage 4, write the result

* TRA-S401: Use the contract's catalog entries and no others
  (`audit_contract.md`, "Catalogs", Transformation fidelity): `inputs` (Stage
  1); `step-<n>`, `shape`, `counts`, `sample`, and for a figure `population`
  and `summary` (Stage 2); `code` (Stage 3); `source` (Stage 4, once per
  chain).
* TRA-S402: `audit_check()` takes the entry name (and the step number for
  `step-<n>`) and builds the id `T-<ID>-<entry>`.
* TRA-S403: A question the catalog lacks is not a check. Name it in your report
  as a proposed entry.
* TRA-S404: Put the checks in `<ID>/verification/recompute.R`, which opens with
  the grounded `source()` of the subtree's `lib/audit_helpers.R` and
  `audit_subject("<ID>")`.
* TRA-S405: Each check's `expected` and `observed` are numbers, its `evidence`
  the script and tables that produced them, and tolerances, sample sizes, and
  seeds go in `reproduction_steps`.
* TRA-S406: `audit_session()`, `audit_subject_entry()`, and
  `audit_write_result()` fill the result's blocks and write it; `python3 <your
  tools>/validate_result.py /project` then validates every result and rewrites
  `index.md`.
* TRA-S408: `inputs` and `code` are the entries this audit must run. A result in
  which either is `NOT_RUN` is `NOT_RUN`, whatever the other checks say, because
  nothing the subject rests on has been recomputed against a declaration that
  holds; `audit_overall_status()` applies this.
* TRA-S407: Fix a schema error before moving on.

## Independence rules

* TRA-I01: Do not source the analysis's helper library to load, checksum, or
  compare anything. Use `lib/audit_helpers.R` or base R.
* TRA-I02: Do not run the analysis scripts. Reruns belong to the Reproducibility
  Audit.

## Resources

Data objects are 50 to 200 MB RDS files, roughly 57,000 genes by up to 9,000
cells.

* TRA-R01: Load one subject's inputs and output at a time and remove them
  before the next.
* TRA-R02: Use the threads the allocation gives (`OMP_NUM_THREADS`).
* TRA-R03: Run the subjects' `recompute.R` and `stage3.R` as batch jobs
  rather than in your session when `/jobs` is bound, chained in one job per
  subject, and submit every subject of a pass in **one** command, with one
  `<pass id>` (such as `20260926T0900`) shared by every subject: `python3
  /jobs/jobs.py wave <ID> <ID> ... --kind audit_subject --template
  "AUDIT_RUN_ID=<pass id> Rscript
  <your results>/{}/verification/recompute.R &&
  AUDIT_RUN_ID=<pass id> Rscript
  <your results>/{}/verification/stage3.R"`. One call
  however many subjects; it prints the job ids TRA-R05 waits on.
* TRA-R09: Read a declared step's parameters only in that step's own check;
  a `steps[[<n>]]` literal anywhere else reads the wrong step once a step is
  inserted above it.
* TRA-R04: `wave` submits the first subject alone and every other `--after`
  it, so a cause the whole wave shares (a package the image lacks, a helper
  that fails at start) costs one job and not the wave; the broker cancels the
  dependants of a failed job. Do not submit subjects a call at a time: one
  request per turn is not a wave, and 277 of 383 submission groups were
  singletons while this took a command per subject.
* TRA-R05: Wait for the set in the foreground: `python3 /jobs/jobs.py wait
  <ids> --timeout 540`, repeated until it returns something other than 124. An
  unattended session ends when its foreground work does, so a background wait
  is never seen through.
* TRA-R06: Read the results when it returns, and write each subject's result
  from what its job produced.
* TRA-R07: While a job runs, do not edit the script it runs.
* TRA-R08: The rules the jobs follow are the broker's
  (`agent_resources/jobs/README.md`), not yours.
