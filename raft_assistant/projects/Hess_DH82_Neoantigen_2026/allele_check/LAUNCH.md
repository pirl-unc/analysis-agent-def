# Launching the DH82-L11 allele test

Written 2026-10-17 by the RAFT assistant, for the user to run on the host; revised the same
day after the first launch was killed (next section). Launching is the user's: this agent
starts no workflow run and submits no job (RAF-B01). The compute is the one the user authorised on 2026-10-16: this test only, no
full canine run.

## The command: one batch job

Submit from the setup directory, on a login node; the job's node must reach Docker Hub:

```bash
cd /proj/bgvincentlab/users/dbortone/raft_assistant_agent && sbatch projects/Hess_DH82_Neoantigen_2026/allele_check/allele_check.sbatch lens-v1.9.2
```

* **It runs as a batch job, so a dropped connection cannot end it.** The job asks for 1 node,
  4 cores, 16 GB and 1 hour. Slurm's own accounting then records how it ended.
* **The job runs two steps.**
  1. `pull_image.sh` builds the pinned image into a SIF under
     `/work/users/d/b/dbortone/apptainer/images/`, or verifies the SIF and returns at once if an
     earlier job built it.
  2. `run_allele_check.sh` runs the check on that SIF and never fetches or converts anything.
* **A retry repeats only what did not finish.** Once the pull has succeeded, every later job
  skips it.
* **Submit from the setup directory.** Slurm runs a copy of the batch file, so the job finds
  the two scripts from the directory it was submitted from, and refuses to start elsewhere.
* **The job's log is**
  `/proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/allele_checks/slurm-<job id>.out`.
* **Run it after the commit that adds this revision.** Both records hold the scripts'
  SHA-256s, and `record.tsv` the setup commit and the number of uncommitted changes; 0 means
  the check ran the committed code.
* **Do not run the `fork-point` version.** It runs MHCflurry 2.0.6, which no run uses any more.
* **Shown to work on the host (RAF-AM01) by batch job 5330382.** It ran from setup commit
  `fe862c6` with no uncommitted changes, on `c130402`, and ended `exit 0` at 02:20:35 UTC; its
  directory is `allele_checks/20261017T021749Z_lens-v1.9.2/`. See "Reading the result".

## The first launch was killed while converting the image (2026-10-17)

Job directory `allele_checks/20261017T010012Z_lens-v1.9.2/`, host `c0301.ll.unc.edu`, setup
commit `9b13a9f` with no uncommitted changes; the three script checksums in its record match
that commit.

* **It passed every input check.** The peptide file and the seven model files matched their
  pins.
* **The shell running the script was killed; apptainer did not just fail.** The old script
  recorded `exit_status` after any non-zero exit of apptainer. The record has none, so the
  shell itself died.
* **It died as mksquashfs started.** `console.log` ends at 21:09:17 Eastern with
  `INFO: Creating SIF file...`, the step in which mksquashfs writes the image.
  * Fetching took at most 32 seconds (start 21:00:12, first extraction line 21:00:44).
  * Extracting took eight and a half minutes, under `/work/users/d/b/dbortone/apptainer/tmp`,
    a file system without extended attributes.
* **Lack of space is unlikely.** A full cache or build temp makes mksquashfs or apptainer
  fail with `FATAL:` and a non-zero exit, which the script would have recorded.
* **Two causes fit; Slurm's accounting tells them apart.**
  * **Memory (the more likely).** mksquashfs sizes its caches at 25% of the node's physical
    memory by default, not of the job's limit (mksquashfs(1), squashfs-tools 4.6; the host's
    version was not read). Longleaf's Slurm kills the whole job step, the shell included,
    when the step exceeds its memory limit (help.rc.unc.edu/oom). The recipe asked for 8 GB
    and predicted under 4 GB without counting mksquashfs: that prediction was mine and wrong.
  * **The interactive session ending.** A dropped connection, the allocation's time limit or
    Ctrl-C ends the shell the same way.
* **The sacct command that decides it**, run on the host (times are Eastern):

  ```bash
  sacct -u dbortone -S 2026-10-16T20:55:00 -E 2026-10-17T06:00:00 -o JobID%22,JobName%18,State%16,ExitCode,Start,End,Elapsed,Timelimit,ReqMem,MaxRSS,NodeList
  ```

  Read the row whose `NodeList` is `c0301` and whose `Start` is at or before 21:00:12:

  | `State` of the job or step | Cause |
  | --- | --- |
  | `OUT_OF_MEMORY`, `MaxRSS` near `ReqMem` | memory during mksquashfs |
  | `TIMEOUT` | the allocation's time limit |
  | `CANCELLED`, `FAILED` or `COMPLETED`, ending soon after 21:09 | the session ended: connection, Ctrl-C or `exit` |

* **The new job removes each cause.**
  * mksquashfs is capped at 4 GB (`--mksquashfs-args "-mem 4G"`) inside a 16 GB job.
  * The job is a batch job.
  * The cache, the build temp and the image directory are named and their free space checked
    before the pull starts.
  * Both scripts write `exit_status`, `ended_by` and `ended_at` when they are ended by SIGHUP,
    SIGINT or SIGTERM. Only SIGKILL, which is how Slurm ends a job that exceeds its memory,
    leaves no end. For that case the record holds `slurm_job_id`, the node's memory and the
    job's cgroup memory limit, so the sacct line above can be narrowed to `-j <slurm_job_id>`.
* **The killed launch left files the user may want to remove.** The build temp
  `/work/users/d/b/dbortone/apptainer/tmp/build-temp-513627197/` (several GB, if apptainer did
  not get to clean it) counts against the space check. With no apptainer build running:
  `rm -rf /work/users/d/b/dbortone/apptainer/tmp/build-temp-513627197`.
* **The killed run's directory is still writable.** The old script made it read-only only at
  its end, which it never reached. The new job writes a new directory and never touches it.

## The input: already built and placed

Nothing needs to be written before the command runs. Every path is in `allele_check.env`.

| What | Host path | Checked 2026-10-17 |
| --- | --- | --- |
| Peptides: the Hess project's artifact `A016` | `/proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/workspace/artifacts/A016_allele_check_peptides/allele_check_peptides.txt` | SHA-256 `fc453377…efa216` matches the pin; 1,000 lines, all nine residues |
| MHCflurry models, `models_class1_presentation.20200611` | `/proj/bgvincentlab/references/models/mhc_model/mhcflurry-20200611` | all seven pinned files match; `allele_sequences.csv` lists `DLA-88*508:01` and `DLA-88*34:01` |
| Image `spvensko/mhcflurry:2.1.1`, pinned by digest | `docker://spvensko/mhcflurry@sha256:958ab01e…9a279b` | Docker Hub still resolves the tag `2.1.1` to this digest |
| Output root | `/proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/allele_checks` | exists: the first launch created it |
| Apptainer root: `cache/`, `tmp/`, `images/` | `/work/users/d/b/dbortone/apptainer` | exists: the first launch's build temp was `tmp/` under it. `pull_image.sh` creates `cache/` and `images/` |

* **`pull_image.sh` refuses to start (exit 2, nothing built)** if `apptainer` is missing, if the
  apptainer root does not exist, or if `cache/` has under 4 GB free, `tmp/` under 10 GB or
  `images/` under 4 GB. The minimums are predictions; `df` does not see a per-user quota.
* **`run_allele_check.sh` refuses to start (exit 2, nothing created)** if the peptide file or
  any pinned model file differs, if the SIF is missing, or if its SHA-256 differs from the
  pull's record.
* **The pull fetches into `cache/` again.** The first launch fetched into whatever cache the
  user's environment named; that took at most 32 seconds.

## What the test settles, and what it does not

**The question: does MHCflurry, called as the canine copy calls it, turn each sample-sheet
spelling into the name its model table holds?**

### It calls MHCflurry the way the canine run does

* **The same spelling reaches the predictor.** The sample sheet's `DLA-88*508:01` and
  `DLA-88*034:01` pass through `user_provided_alleles_to_std_mhc_alleles` (cuts names to two
  fields; these already have two) and `mhcflurry_make_input_file` (rewrites only `H-2-`)
  unchanged.
* **The canine filter lets all six spellings through.** `mhcflurry` `f83fccc` tests only the
  allele column and accepts the `DLA-` prefix. Its awk program, applied in the agent image to
  one row of each spelling, kept all six, exit 0.
* **The same predictor call.** The check runs `mhcflurry-predict INPUT --models DIR --out OUT
  --no-throw` on a five-column input (`identifier,peptide,allele,n_flank,c_flank`, flanks
  empty), as `mhcflurry_predict` does with the canine configuration's empty parameter string.
* **The same image and models**, with one difference about the image: see "The image pin".

### The spellings, and why these

The check tests six spellings, each separately. Three decide the question:

| Label | Spelling | Why |
| --- | --- | --- |
| `9-15_ipd` | `DLA-88*508:01` | what `samples.tsv` passes for clone 9-15 today |
| `PN62_ipd` | `DLA-88*034:01` | what `samples.tsv` passes for clone PN62 today: the spelling in question |
| `PN62_model` | `DLA-88*34:01` | the control: the model's own name. It separates "the name is not recognised" from "the model cannot score this molecule" |

* **The other three (`*_nostar`) are kept from the fork-point design**, whose filter let only
  star-less names through. They cost seconds, and keeping them leaves the tested
  configuration, whose checksum each record holds, unchanged. They are not needed to answer
  this question.
* **9-15 has no model-name control** because the model lists it under its own name.

### What it does not tell you

* **No number from it is a result.** The run-provenance blocker (B5) is open: a run records neither its workflows release
  nor its container digests, so no value from this test may enter the Hess analysis
  (`HESS-B03`). The scores exist only to show whether scores are produced. The output sits
  under `raft/`, which the Hess analysis agent can read as `DH82_LENS_RUN`; it is still not a
  result.
* **It does not run Nextflow or RAFT.** The canine filter and the stage's own failure checks
  are shown by reading and by the module's test, not by this check.
  * A RAFT-run form would need a workflows release that carries `mhcflurry` `f83fccc`. None
    does yet (`v0.1.0` and `v0.1.1` hold `d44024b`); cutting one is the user's.
* **Only nine-residue peptides.** The run predicts 8 to 11. How a name is normalised does not
  depend on peptide length.
* **The column `survives_lens_v1_9_2_module_filter` reads FALSE for all six, and that is what
  a run on today's release does.** It models the stock filter at `d44024b`, not the canine
  filter `f83fccc`. Both releases (`v0.1.0`, `v0.1.1`) hold `d44024b`, and `lens_01` is
  assembled on `v0.1.1`. See "Reading the result".

### The image pin

* **The check pins the image by digest; a run names it by tag only.** A run takes whatever
  `spvensko/mhcflurry:2.1.1` resolves to when it pulls.
* **Today the two are the same image.** Docker Hub returned digest `sha256:958ab01e…9a279b` for
  the tag on 2026-10-17, the digest the check pins (recorded 2026-10-07).
* **If the tag is re-pushed before a run, this result would not describe that run.** Nothing is
  changed here; whether to pin the run's image by digest is a separate decision.

## What a correct result looks like, per molecule

The check writes one directory per launch:
`/proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/allele_checks/<UTC start>_lens-v1.9.2/`,
made read-only at the end. The job log's last line names it: `allele check: exit 0; kept in …`.
Beside `record.tsv`, `image_pull_record.tsv` is the record of the pull that built the SIF the
check ran, with the SIF's SHA-256.

Read `result/allele_representation.tsv` (one row per label) and
`result/predictions/<label>.csv`:

```bash
column -t -s $'\t' <dir>/result/allele_representation.tsv
```

### Clone 9-15, `DLA-88*508:01`

* **Correct:** row `9-15_ipd` has `normalized_name` `DLA-88*508:01`, `supported` TRUE,
  `pseudosequence` `YYATYGEKVETVYVDTLYGITYDRDYTWAVWNYTWYX`, `percentile_calibrated` TRUE,
  `predict_exit_status` 0.
* **And** `predictions/9-15_ipd.csv` has 1,000 rows, each with a value in `mhcflurry_affinity`.

### Clone PN62, `DLA-88*034:01`

The control row `PN62_model` must first look like the 9-15 row above, with `normalized_name`
`DLA-88*34:01` and `pseudosequence` `YYAMYGEKVETLYVDTLYGITYDSDYTRADLNYTWYX`. If it does not, the
fault is in the image or the models, not the spelling.

Then row `PN62_ipd` shows one of four things:

| What `PN62_ipd` shows | What it means for the canine run |
| --- | --- |
| `normalized_name` `DLA-88*34:01`, `supported` TRUE, the `YYAMYG…` pseudosequence, 1,000 scored rows | the parser strips the leading zero; the configured spelling scores PN62 |
| `normalized_name` `DLA-88*034:01` (or another name), `supported` FALSE, `mhcflurry_affinity` empty | the name is not recognised; the run's `mhcflurry_predict` fails for PN62 with `allele returned empty scores: DLA-88*034:01` |
| `normalize_error` filled, `supported` FALSE | the parser rejects the spelling; the run fails the same way |
| `supported` TRUE but a pseudosequence other than `YYAMYG…` | the spelling maps to a different molecule: scores appear but are for the wrong allele. The silent case |

To count empty scores in one label's predictions:

```bash
awk -F, 'NR==1{for(i=1;i<=NF;i++)if($i=="mhcflurry_affinity")c=i;next} $c==""{n++} END{print n+0}' <dir>/result/predictions/PN62_ipd.csv
```

0 means every row was scored; 1,000 means none was.

### For both

* **`record.tsv`** should show `mhcflurry_version_found` 2.1.1 and `mhcflurry_version_matches`
  TRUE. FALSE means the image does not hold 2.1.1; the result still describes that image, which
  is the one a run pulls today.
* **`result/versions.tsv`** names the `mhcgnomes` version, the library that parses the names.

## Reading the result (2026-10-17)

The second launch (`20261017T014918Z`, interactive, setup `9b13a9f` with 3 uncommitted changes)
and the third (`20261017T021749Z`, batch job 5330382, setup `fe862c6`, none) wrote identical
`allele_representation.tsv` files. Read only; nothing was launched.

### The scores

| Label | `supported` | empty `mhcflurry_affinity` of 1,000 |
| --- | --- | --- |
| `9-15_ipd` | TRUE | 0 |
| `PN62_ipd` | FALSE (`normalized_name` `DLA-88*034:01`) | 1,000 |
| `PN62_model` (control) | TRUE, the `YYAMYG…` pseudosequence | 0 |

* **9-15's spelling scores; PN62's spelling is not recognised.** This is the second row of the
  four-outcome table for PN62. Both launches agree.

### The two filter columns describe two modules, neither of them the canine one

* **Neither column decides whether MHCflurry was called in the check.** The check runs
  `mhcflurry-predict` on every spelling and applies no filter. Each column is computed in Python
  by `tools/mhcflurry_allele_check.py` from one row with that spelling.
* **`survives_fork_point_module_filter`** models the 2026-10-06 fork point (module commits
  `4d8b1ae2`, `c3166bfc`): `grep -f` on the supported list with `*` removed. Only star-less
  spellings can pass. MHCflurry 2.0.6, which no run uses now.
* **`survives_lens_v1_9_2_module_filter`** models the stock `lens-v1.9.2` module (`d44024b`):
  protect `HLA-` and `H2-`, then `grep -v '-'` on the whole line. Every `DLA-` row is dropped.
* **Applied to the third launch's own input files**, 1,000 rows for each label:
  * the stock filter at `d44024b` kept 0 rows for every label;
  * the canine filter at `f83fccc` (its awk program, read from the development clone, run under
    `mawk` 1.3.4) kept all 1,000 for every label, exit 0.
* **The column name is the fault.** "lens_v1_9_2" names the upstream version the code models,
  not the canine copy on the same version. The tool is unchanged, so the checksum in each
  record still names the code that ran.

### What a canine run does with these spellings, by release

* **On `v0.1.1`, which `lens_01` is assembled on: no scores for either clone, exit 0.** The
  stock filter leaves a header-only file, the stage prints "Skipping MHCflurry!" and writes a
  header-only table. Neither name reaches MHCflurry.
* **On a release carrying `f83fccc`: 9-15 scores and PN62's task fails by name.** All rows pass
  the filter. MHCflurry returns empty scores for `DLA-88*034:01`, and the second awk program
  fails the task with `allele returned empty scores: DLA-88*034:01`.
* **So the test's result describes a run only on a release that carries `f83fccc`.** None does
  yet; cutting one is the user's (D-190).

## What it costs: a prediction, not a measurement

* **One batch job: 1 node, 4 cores, 16 GB, 1 hour limit.** No second node, no GPU.
* **The pull, once: 10 to 20 minutes, memory under 6 GB.**
  * Fetching 2,028,313,633 bytes of compressed layers (11 layers) took at most 32 seconds on
    the first launch.
  * Extracting took eight and a half minutes on the first launch, a measurement.
  * mksquashfs is capped at 4 GB of cache memory and 4 cores; its wall time was never
    measured, because the first launch was killed as it started.
  * Space: about 2 GB in `cache/`, the extracted image plus the squashfs in `tmp/` (6 to 8 GB,
    predicted), and the SIF in `images/` (about 2 GB, predicted). `tmp/` is emptied by
    apptainer when the build ends normally.
* **The check: estimated 3 to 10 minutes wall time, under 4 GB of memory.** MHCflurry
  loads the 20200611 models seven times (once to list alleles, once for the library, once per
  spelling) and scores 1,000 peptides per spelling. TensorFlow uses every core it can see.
* **Why 16 GB.** The 4 GB cap on mksquashfs plus apptainer's own use stays well under it, and
  the check's prediction is under 4 GB. Without the cap, mksquashfs could ask for a quarter of
  the node's memory, which is why the first launch's 8 GB was wrong. If the host's apptainer
  has no `--mksquashfs-args`, the pull record's `mksquashfs_args` says `none`; then the 16 GB
  holds only if a quarter of the node's memory (the record's `node_memory_total`) is under
  about 12 GB.
* **The records measure the wall time**: `started_at` and `ended_at` in each, and
  `build_started_at` and `build_ended_at` in the pull's. sacct's `MaxRSS` for the job is the
  memory measurement:
  `sacct -j <job id> -o JobID,State,ExitCode,Elapsed,ReqMem,MaxRSS`.

## How to tell it went wrong

| What you see | Where | What failed |
| --- | --- | --- |
| `allele check: not enough free space to pull`, exit 2 | job log | step 1 refused: the message names each short directory, its free space and what it needs |
| `allele check: …`, exit 2, no directory created | job log | an input refused before anything ran: the message names the file and both checksums, or the missing path |
| `allele check: apptainer build exited …` | job log; `images/*.pull_<start>.console.log` | the pull or conversion: network, quota, space. No SIF is made, so step 2 never starts |
| no `ended_at` in a record, job `State` `OUT_OF_MEMORY` | sacct, as above | memory: the job was killed. Read the pull record's `mksquashfs_args` and `node_memory_total` |
| `ended_by` `signal TERM`, job `State` `TIMEOUT` or `CANCELLED` | record; sacct | the 1 hour limit, or `scancel`: the record says which step was running |
| `FATAL:` from apptainer, nonzero exit, no `result/` | `console.log` | running the SIF: it was built and verified, so this is the container's runtime, not the pull |
| a Python traceback, exit 1 | `console.log` | the check's code in the image; a fault in my tool, to come back to me |
| `allele check: the library's supported alleles differ…`, exit 2 | `console.log` | the image's library and its `mhcflurry-predict` disagree; not a spelling result |
| `predict_exit_status` nonzero for a label | `allele_representation.tsv`, `predictions/<label>.log` | MHCflurry itself raised on that spelling despite `--no-throw`; in the run, the task would fail with MHCflurry's own error |
| exit 0, but empty `mhcflurry_affinity` for a label | `predictions/<label>.csv` | **the empty-table failure**: the name was not recognised. Read that label's `normalized_name` and `supported` for why |

* **The empty-table failure is not an exit status.** Under `--no-throw`, MHCflurry exits 0 and
  leaves the scores empty for a name it does not recognise. In the check, the empty cells are
  the only sign. In the canine run, `f83fccc` turns them into a failed task that names the
  allele. Before `f83fccc` (releases `v0.1.0`, `v0.1.1`) the upstream filter removed every
  `DLA-` row first and the stage wrote a header-only table, exit 0.
