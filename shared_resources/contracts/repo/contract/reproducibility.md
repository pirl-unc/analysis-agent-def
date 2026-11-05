# Agent-Independent Reproducibility

A project may contain agent configuration, prompts, skills, and runtime state.

However, invoking an agent must not be required to regenerate the completed scientific analysis.

## Requirements

1. Canonical analysis scripts live under `workspace/scripts/`.
2. Their execution order is documented.
3. Every persistent scientific artifact identifies the canonical script that generated it.
4. Scripts use explicit inputs and outputs.
5. Manual interactive steps that affect scientific outputs must be eliminated or converted into documented deterministic code.
6. Randomized procedures must record seeds where reproducibility is meaningful.
7. Environment/container versions must be recorded sufficiently to recreate execution. The agent image is pinned in the project lock and named in each artifact's `generated_by.image`, with the checksum of the image's software record when the image writes one (`versioning.md`, "Its `image` section").
8. Workflow engines should orchestrate the canonical scripts rather than contain a second hidden implementation.

## Required execution styles

Every canonical script must run, with no edit, in each of these four ways:

1. by the analysis agent, as `Rscript` inside the pinned `agent_r` image, with the
   workspace bound at `/workspace`;
2. as a Slurm job on the host, `sbatch` running `apptainer exec <agent_r.sif> Rscript`
   on the host path of the script;
3. from a shell on the host, `apptainer exec <agent_r.sif> Rscript` on the host path;
4. in an interactive RStudio session on the host, with the script open and run in
   the editor, or sourced.

Workflow engines (Nextflow, RAFT, LENS, others) may orchestrate the same scripts. The
orchestration mechanism may differ, but the scientific implementation remains
canonical, and a workflow engine must not contain a second implementation.

## Path resolution

The same script runs at `/workspace/scripts/` in the container and at
`<host path>/workspace/scripts/` on the host, so a script must not find its
workspace through an environment variable, a fixed mount path, or the working
directory. It grounds every path on its own file location.

In R the mechanism is the lab's `housekeeping` package, part of the pinned
`agent_r` image:

```r
script_dir <- housekeeping::get_script_dir_path(sourced_file = FALSE)
workspace  <- dirname(script_dir)          # scripts live in workspace/scripts/
source(file.path(script_dir, "lib", "contract.R"))
```

`sourced_file = FALSE` is required: with the default `TRUE`, an `Rscript` run
returns the working directory, not the script's location. A script in a
subdirectory of `workspace/scripts/` climbs one more level. Shared helpers under
`workspace/scripts/lib/` take the workspace root as an argument or derive it the
same way; they never hard-code it. In Python the equivalent is
`pathlib.Path(__file__).resolve().parent`.

Artifacts, figures, and the source data are then addressed relative to
`workspace`. The source data are `file.path(workspace, "data")`: on the host a
symlink to the lab dataset directory, in a container a read-only bind at the
same path (`project_layout.md`, `bindings.md`). No script names a mount such as
`/data`.

## When a step runs again

A step is **current** when all of the following hold for every artifact and figure
its script produced: the output file exists and its checksum equals the manifest's;
every input and source the manifest lists still has the checksum the manifest
recorded; and the code is unchanged, that is, the script's checksum and the checksum
of every file it sourced equal the manifest's `generated_by.code`. A chain runner
skips a current step unless it is told to run everything; a step that is not current
runs, and because its output's checksum then changes, every step that reads from it
is no longer current and runs after it. `python3 tools/step_current.py <workspace>
<script>` makes this decision, prints the first reason a step is not current, and
exits 0 for current, 1 for not; `--all` lists every script the manifests name with
its state. A manifest without `generated_by.code` is never current, so the rule takes
effect only for outputs written after the code checksums were recorded.

The decision rests on the recorded checksums. Reading every large object to hash it
on every check would cost more than the steps it saves, so the tool trusts a recorded
checksum when the file's size and modification time are the ones the manifest
recorded beside it (`size_bytes`, `modified_at`), and hashes the file only when
either differs; `--verify` hashes everything. Every ordinary write changes the time,
so a changed file is hashed and found changed; an edit that keeps the size and is
put back to the old time is not caught here, and is the Reproducibility Audit's
business, which always hashes. A written-in identifier that the writer sets and
clears would not do: a write that bypasses the writer would leave it in place. Non-deterministic outputs (a PCA whose component signs depend on the
BLAS thread count) make a rerun's downstream steps run again; that is correct, and
the fix is in the step, not in the rule.

## Workflow provenance

When a workflow engine is used, capture as available:

- workflow engine and version;
- workflow/pipeline revision;
- process/task name;
- input identity;
- parameters;
- task hash/cache identity;
- container/image identity;
- software environment;
- exit status;
- output checksum.

The workflow provenance adapter should normalize those details into the project's manifest/audit vocabulary.

## Reproducibility test

A strong project should be able to start from the declared source inputs and regenerate the persistent analysis artifacts without using an LLM.

Existing outputs being correct is not sufficient if the current scripts can no longer reproduce them.

## Rerun environment

The Reproducibility Audit performs the test above. It never runs a script against
the production workspace: not with production artifacts as inputs, not with
production directories as outputs. The rerun happens in a **disposable clone** of
the project, and the clone's outputs are compared with production afterwards.

The clone:

- is a Git clone of the project repository at its HEAD; the manifests record
  code by checksum, not by commit, so a subject whose recorded script differs
  from the script on disk is a lineage finding, and a working tree with
  uncommitted analysis work earns a WARN on `PROJECT`, because nobody else could
  obtain that state;
- holds what the repository tracks, which is what a rerun cannot reproduce: the lock,
  the analysis agent's scripts, documents and claims. Every manifest, README,
  characterization table and data object is an output of the clone's own rerun,
  gitignored, and none of them comes from production;
- lives outside the project, at a scratch path, one clone per project, kept
  between sessions and bound read-write at `/rerun`: the run command resets its
  tracked files to production's HEAD and removes untracked files, keeping the
  gitignored outputs of the clone's own earlier reruns, so `run_chain.sh` there
  reruns only the steps that are not current; removing the directory forces a
  full rerun;
- sees the source data read-only at their host path, so its `workspace/data`
  resolves exactly as production's does;
- runs the scripts in the image the lock pins, following the project's documented
  run instructions as written;
- is never a production output and never bound into another agent, and holds
  nothing of production's: no data object is ever copied in.

The result records the clone under `rerun`: its path, the commit cloned, whether
the working tree was clean, the image, and when it was created. What the audit
keeps is the evidence, in its own subtree: the clone's manifests, the run logs, and
the comparison table.

### Comparison

The comparison answers whether the same code gives the same outputs, so it presupposes that the clone holds the same code. Before comparing anything, the verifier checks that the clone is at the commit this rerun records, and that the clone's copy of each subject's script and sourced files carries the checksums the production manifest records. Where a subject's script text differs, the clone is not running that subject, and its outputs say nothing about it: the comparison is `NOT_RUN` with `cause: unmeasurable`, never `FAIL`. A `FAIL` there would report a defect in the analysis for a difference the audit's own working copy introduced, which happened to A25 on 2026-09-25 (D-94).

For each artifact and figure, the clone's manifest is compared with production's:

1. every output's `sha256` equal: reproduced, bit for bit;
2. otherwise the data object read in both and equal, and the characterization
   tables equal (for a figure, the image equal pixel for pixel, or, where the
   renderer embeds a time or a path, equal after that field is removed):
   reproduced, with the reason the checksums differ recorded;
3. otherwise: not reproduced, a FAIL on that subject, with the first differing
   value or dimension named.

A declared seed makes 1 the expected outcome. When a script reaches only 2, the
outcome turns on what the subject declares. If its README or manifest names the
source of the nondeterminism and the bound the difference stays within, and the
observed difference is within that bound, it is `PASS` (reproduced; no `cause`; the
declared source and the observed maximum recorded) — a run that is content-equal to
the stated precision reproduces the analysis. A content-equal difference with no such
declaration, or one wider than the declared bound, earns a `WARN`: `cause: precision`
for a numeric tolerance, `cause: declaration` for an undeclared source.

### Image and software record

An image's software layer, not the image file, is what an artifact must have been
produced with (`versioning.md`). The verifier reads each artifact's
`generated_by.image` and compares it with the lock's `image`:

- same `software_sha256`: the environment matches, whatever the image version;
  a different image version is recorded on the subject and is not a finding;
- different `software_sha256`: the environment differs; the rerun above decides
  whether the result still reproduces, and its outcome is the finding;
- no `software_sha256` on the artifact (an image that wrote no software record):
  the verifier records that the environment cannot be compared by record and
  relies on the rerun alone; it is not a finding by itself.

The verifier never asks for a rerun of the production analysis because the image
version changed; a rerun of production is the user's decision.
