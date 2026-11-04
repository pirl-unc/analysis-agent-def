# The DH82-L11 allele test in the pipeline: the recipe, with its holes named

Written 2026-10-17 by the RAFT assistant. Nothing here has been run. The standalone check
(`LAUNCH.md`, batch job 5330382) stands as its own evidence; this is the form the user chose to
close the schedule's allele test step: the same rows through the canine LENS run.

**No number from this test enters the Hess analysis while the run-provenance blocker (B5) is
open.** The Hess project's rules require every value it uses to keep its provenance
(`HESS-B03`), and a run does not yet record its own.

**State on 2026-10-17, evening.** The "Read this first" below describes v0.1.2 and v0.1.3. On
v0.1.4 the viral and fusion arms are passed by the overlay `lens.canine.ignore_errors.config`
with `fusion_tool = 'starfusion'` (the user's decision of 2026-10-17), and a shorter run on a
fifth of the reads has its own recipe: `docs/Hess_DH82_Neoantigen_2026.md`, section "The overlay
and `fusion_tool = 'starfusion'` are written; a short test run on a subset".

## Read this first

* **On v0.1.2 or v0.1.3 the test cannot reach the prediction stage.** The run stops at two stages that
  start before any peptide exists:
  * **the viral arm:** `star_index_virus` starts as soon as the run does,
    since its reference is its only input, and that reference is the marker
    `NO_CANINE_BUILD/virus_masked_hg38.fa`. The task fails and RAFT terminates the run
    (after up to three retries, if the task got as far as an exit status), while the dog
    genome's STAR index is still being built;
  * **the fusion arm:** with `fusion_tool = ''`, `procd_fqs_to_fusions`
    emits `''`, and `fusions_to_extracted_reads` refuses it ("Input tuple does not match
    tuple declaration"), which stops the run.
  * Both are specified (2026-10-10 and 2026-10-12) and neither is in the clone. **They must
    be made and released before the test can run.** I need nothing further to write them
    except the inbox item that commissions each (RAF-U11): the specifications are complete,
    and their tests (`nextflow -preview -with-dag`) run in my container.
* **The affinity threshold is set (500 nM, the user, 2026-10-17)** and no longer stops the run.
  See "The affinity threshold".
* **The three rows are now two.** After `f072885`, clone PN62's sheet spelling is
  `DLA-88*34:01`, the same string as the two-digit control. See "The input".

## The input

* **What the test reads:** the canine run itself, `lens_01`, on the sample sheet's two RNA
  rows and the supplied somatic variants. Nothing about the run is changed
  for the test.
* **How it reaches the prediction stage for both alleles.**
  `mhcflurry_make_input_file` tiles every 8- to 11-mer of each patient's peptides and writes
  one row per k-mer for each of that patient's alleles, the allele string as the sheet's
  `Alleles` column gives it (only `H-2-` is rewritten). Each clone has one allele, so one
  peptide surviving the arms upstream is enough to give that clone's allele rows.
* **The rows:**

  | Row | Patient (sheet) | Allele, as passed | Standalone check (job 5330382) |
  | --- | --- | --- | --- |
  | clone 9-15 | `9-15`, `ar-9-15` | `DLA-88*508:01` | scored, 1,000 of 1,000 |
  | clone PN62, which is also the two-digit control | `PN62`, `ar-PN62` | `DLA-88*34:01` | scored, 1,000 of 1,000 |

  * The IPD spelling `DLA-88*034:01` (DLA08097, the same molecule as PN62's row) is no longer
    in any input. A third row carrying it would fail its own `mhcflurry_predict` task by name
    and terminate the run, so it cannot share a run with the two rows above. If the user
    wants it shown in the pipeline, it needs a run of its own; the process-level test
    (`tests/test_canine_dla_filter.py` in the clone) already shows that failure with a
    stand-in predictor. Which of the two is the user's call.
* **Small input: the lever is the reads, and it saves less than it looks.**
  * The fixed cost is the STAR index of ROS_Cfam_1.0, which no input size reduces.
  * Subsampling each clone's FASTQ pair would cut `star_map` and salmon time. It also changes
    which transcripts pass the expression filter (`-p 50 --exclude-zeros`, a percentile of the
    run's own `quant.sf`), so the peptides predicted differ from a full-read run. For the
    allele question that does not matter; for reusing the run, it does.
  * My recommendation: the full reads. The test is then also the first canine run, and its
    cost over a subsample is two `star_map` tasks.
* **Holes, each named (RAF-B10):**
  1. **How the clone FASTQs reach `inputs/fastqs`.** They are extracted at
     `/proj/bgvincentlab/datasets/Hess_LINE1_2026/globus_downloads/rnaseq/NVS163A_Hess`
     (four files, sizes matching the Hess project's clone RNA-seq manifest (`A013`)). The
     lookup process (`utilities.nf`) wants
     `<fq_dir>/<prefix>_1.fastq.gz` and `_2.fastq.gz`; the files are named
     `<prefix>_R1_001.fastq.gz`. Whether a normalization step before it bridges that, I have
     not read. Not yet written.
  2. **Which supplied VCF, and its patient table.** The arm reads either the vendor's
     candidate VCF (`A007`) or a VCF called from the WES, under the supplied-VCF input
     contract; which one is the Hess project's and the user's.
     `params.lens$neos$supplied_som_vars` is not yet set in `lens.canine.config`.
  3. **Your Slurm profile's name,** in your `~/.nextflow/config`. I have not seen it.

## The launch, once the holes are filled

From the run directory, after the release that carries the viral-arm gate and the fusion-arm switch is
reassembled
(`raft_setup/REASSEMBLE.md`, with that release's version):

```
source /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/<release>/env/venv/bin/activate
unset JAVA_HOME NXF_JAVA_HOME NXF_VER
cd /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01
raft run --project-id lens_01 --profile <your Slurm profile>
```

* The driver runs for the whole run. Run it in a long batch job or a persistent session, not
  an interactive shell a dropped connection can end (the lesson of the first allele check
  launch).

## What a correct result looks like, field by field

The predictor publishes its table when its task completes, whatever happens after:
`/proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01/projects/lens_01/outputs/samples/Hess_DH82_Neoantigen_2026/<patient>/<run>/mhcflurry/Hess_DH82_Neoantigen_2026-<patient>-<run>.mhcflurry.version.csv`,
one per clone (`9-15/ar-9-15`, `PN62/ar-PN62`).

* **Line 1: `mhcflurry-predict --version`.** Expect MHCflurry 2.1.1, the image tag. No check
  has yet recorded what the image reports, so this line is the first record of it. Another
  version is a finding to report, not a failure of the test.
* **Line 2, the header:** `identifier,peptide,allele,n_flank,c_flank`, then MHCflurry's
  columns, among them `mhcflurry_affinity`, `mhcflurry_affinity_percentile`,
  `mhcflurry_processing_score`, `mhcflurry_presentation_score` and
  `mhcflurry_presentation_percentile`.
* **`allele`: every row exactly the sheet's string.** 9-15: `DLA-88*508:01`. PN62:
  `DLA-88*34:01`. Any other string in that column is a substitution: the allele that reached
  the predictor is not the one the sheet names.
* **`mhcflurry_affinity`: a number in every row,** in nM. `f83fccc` fails the task when any
  row is empty, so a published table with an empty cell means the stock module ran.
* **`mhcflurry_affinity_percentile`: a number in every row.** Both alleles have a percentile
  calibration in the 20200611 models, as the standalone check found.
* **The presentation columns: filled.** `--models` names `models_class1_presentation.20200611`.
* **Row count above zero for each clone.** The task's `.command.out` (in its work directory)
  says `Input file has peptides. Running MHCflurry!`.
* **The models used:** the task's `.command.sh` shows
  `--models mhcflurry-20200611` staged from the project's `references/`, and `--no-throw`.

**Not a pass, though it exits 0:** a table holding the version line and a header only, with
`.command.out` saying `Input file does not have peptides. Skipping MHCflurry!`. That says no
peptide reached the stage for that clone, which answers nothing about its allele. With
`f83fccc` in the run, a dropped allele no longer looks like this; under the stock module
(`d44024b`) it did, for every `DLA-` row.

## The failure that matters, as it now looks

With `f83fccc` in the release, an allele the predictor cannot score is a named failure:

* the task `mhcflurry_predict (Hess_DH82_Neoantigen_2026/<patient>/<run>)` exits 1;
* its `.command.err` holds one of:
  * `mhcflurry_predict: allele returned empty scores: <allele>`: MHCflurry does not know the
    name (what the IPD spelling did in the standalone check);
  * `mhcflurry_predict: allele removed by the dash filter: <allele>`: the prefix is not
    `HLA-`, `H2-` or `DLA-`, or a dash follows it;
  * `mhcflurry_predict: no mhcflurry_affinity column`: the predictor's output changed shape;
* RAFT retries the task up to three times, then terminates the run. `.nextflow.log` names
  the process, its tag and the exit status.

## The affinity threshold

* **Set to 500 nM by the user on 2026-10-17**, in `lens.canine.config`. It reaches a run at
  assembly (`raft update-parameters`), not through a release, so the reassembly in
  `raft_setup/REASSEMBLE.md` takes it.
* **The run no longer stops at `lenstools_annotate_pmhcs`.** With the empty value the first
  clone to reach that stage failed it (an `awk` syntax error), and RAFT's termination could
  kill the other clone's `mhcflurry_predict` before its table was written. With `500` the
  stage runs, so that race is gone.
* **The table this test reads is not filtered.** `*.mhcflurry.version.csv` is published when
  `mhcflurry_predict` completes, before `lenstools_annotate_pmhcs`. Every row MHCflurry scored
  is in it, whatever its affinity.
* **What the filter removes, downstream of the test.** `lenstools_annotate_pmhcs` keeps the rows
  whose MHCflurry affinity is below 500, strictly, in `*annot.pmhcs.hi_aff.tsv`, and every later
  stage reads only that table. The unfiltered `*annot.pmhcs.tsv` is written to the task's work
  directory, not published, and nothing reads it.
* **Still open for the affinity filter:** publishing that unfiltered annotated table as the run's own
  output (D-172). It needs the inbox item that commissions it and the user's choice of where it
  is published; my proposal is beside the filtered one, in
  `outputs/samples/<dataset>/<patient>/<run>/lenstools_annotate_pmhcs/`, its name ending
  `.all_pmhcs.tsv`. This test does not need it.
* **Skipping agretopicity for dog is the next stop.** It fails after the read-count stage, later
  than the prediction, so it does not affect this reading. A run that should also finish needs it.

## The cost

Estimates from the resource requests in the assembled `nextflow.config`, not measured; no
canine run has run.

* **STAR index of ROS_Cfam_1.0:** one task, 16 cores, 48 GB on the first attempt, up to 4 h
  allowed; likely 1 to 2 h.
* **STAR alignment:** one task per clone, 24 cores, 96 GB on the first attempt, up to 18 h
  allowed. Each clone has about 8.4 to 9.0 GB of compressed reads; likely 1 to 2 h each.
* **Everything else** (fastp, salmon, snpEff, the peptide arms, MHCflurry): small tasks,
  minutes to tens of minutes each.
* **Image pulls:** every image the run names, into `lens_01/imgs/`, once per run directory.
  MHCflurry alone is 2.0 GB compressed.
* **Wall time:** roughly 4 to 8 h if Slurm gives the large tasks nodes promptly, with up to
  three nodes busy at once (the index, then the two alignments).
* **Disk:** the STAR index (about 30 GB) and two coordinate-sorted BAMs, in the run's
  `work/` directory; plan for 100 GB.
* **The driver:** one core and a few GB for the whole wall time.
* **A subsample** cuts the two alignments to minutes and leaves the index and the pulls.

## The order from today to a finished test

Steps marked **(user)** are the user's; the rest are mine unless named.

1. Commit the release-script fix and this recipe. Done 2026-10-17.
2. **(user)** Cut `v0.1.3` from this repository's current commit and freeze it once it has
   finished (`raft_setup/REASSEMBLE.md`, "Before you start"). `v0.1.2` did not finish and
   cannot be assembled from. Worth doing now, although the test cannot run on it: it exercises
   the release's own Python and the reassembly before the test depends on them.
3. **(user)** Reassemble `lens_01` on `v0.1.3` (`raft_setup/REASSEMBLE.md`). It also applies the
   500 nM threshold. Then I check it.
4. **(project manager)** Commission the viral-arm gate and the fusion-arm switch, and the agretopicity
   skip if the run should finish.
   I then write each in the clone, test it, and update `clone_commits.tsv`.
5. **(Hess project and user)** Choose the supplied VCF and give the patient table; I set
   `supplied_som_vars` as the item states. I read how the FASTQs reach `inputs/fastqs` and
   write that step; **(user)** places them.
6. **(user)** Cut and freeze the release that carries those changes, and reassemble `lens_01` on it.
   Then I check it.
7. **(user)** Launch: the four lines of "The launch". I read the two tables against
   "What a correct result looks like" and report.
