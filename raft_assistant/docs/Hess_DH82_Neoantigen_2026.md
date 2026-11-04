# Hess_DH82_Neoantigen_2026: canine LENS configuration decisions

The RAFT assistant's configuration decisions for this project's canine LENS run, each
with its reason (RAF-M04). No workflow has been run. Workflows releases `v0.1.0` and `v0.1.1`
exist; the cut of `v0.1.2` did not finish (section "v0.1.2 did not finish"). The standalone
allele check has been launched three times on the host: on 2026-10-08 it stopped at its model
check, on 2026-10-17 it was killed while converting its image, and batch job 5330382 finished
the same day (section "The allele check's two filter columns, read").

What is written, all under `projects/Hess_DH82_Neoantigen_2026/` of this repository:

| File | What it is | Decision |
| --- | --- | --- |
| `samples.tsv`, `SAMPLES.md` | The sample sheet, and the clone-to-file mapping beside it | 5 |
| `lens.canine.config` | The parameter file, against the fork point's human configuration | 4 |
| `allele_check/allele_check.sbatch`, `allele_check/pull_image.sh`, `allele_check/run_allele_check.sh`, `allele_check/image_sif.sh`, `allele_check/allele_check.env`, `allele_check/versions/*.env` | The small-input allele check: one batch job running two steps (build the image, run the check), their configuration, and one image pin per MHCflurry version | 6; section "The allele check's first launch was killed" |
| `allele_check/LAUNCH.md` | The recipe the user follows to launch the check as the `DH82-L11` test: command, inputs, expected result per molecule, cost, failure shapes | section "The DH82-L11 allele test: the launch recipe" |
| `fork_point_lens-v1.9.2.tsv` | The proposed fork-point table at LENS `lens-v1.9.2` and RAFT `v1.5.2`: 99 repositories, each with its commit and date | section "The fork point at lens-v1.9.2" |
| `dev_clone/create_dev_clone.sh`, `dev_clone/dev_clone.env`, `dev_clone/repositories.tsv` | The host script that creates the development clone of D-167 and its `README.md` in one action; its configuration; the repositories it clones: all 99 rows of the fork-point table, generated from it | sections "The development clone, prepared" and "The development clone holds the whole fork point" |
| `dev_clone/release.env`, `dev_clone/release-constraints.txt` | What `create_dev_clone.sh --release` fetches, by URL and SHA-256, the Python interpreter included; the version of every distribution the release's venv holds | sections "v0.1.1 carries the RAFT environment" and "v0.1.2 will carry its own Python" |
| `dev_clone/clone_commits.tsv` | The repositories a release takes from the development clone, each at a commit named by its SHA; `DEV_CLONE_DIR` in `dev_clone.env` names the clone | section "A release takes the canine repositories from the clone" |
| `raft_setup/.raft.cfg` | The RAFT configuration step 2 of the route of record should produce, with the release's `modules/` as the module root | section "The route of record" |

The check's code is `tools/mhcflurry_allele_check.py`, with its tests in
`tests/test_mhcflurry_allele_check.py`. The tests of `run_allele_check.sh` are in
`tests/test_run_allele_check.py`, and those of `create_dev_clone.sh` in
`tests/test_create_dev_clone.py`. The check run at the first assembly is
`tools/check_assembled_project.py`, tested in `tests/test_check_assembled_project.py`.
The check of a supplied somatic VCF, which the SNV and indel arm reads in place of its own
calling, is `tools/supplied_vcf_check.py`, tested in
`tests/test_supplied_vcf_check.py`.

**The fork point moved on 2026-10-07 (D-151)** to LENS `lens-v1.9.2` and RAFT `v1.5.2`.
The table below and the seven numbered decisions after it were written against the
2026-10-06 fork point and stay as they were. What the move changes is in three later sections: the proposed table,
the rebased requirements, and the re-pinned allele check. `lens.canine.config` was written
against `lens-human-fastqs` `56e7a09d`; its names were corrected against `lens-v1.9.2`
(`08065535`, `lens.nf` `93cf1d76`) on 2026-10-09, in "The route of record".

## Pinned versions this file is written against

There is no lock yet. The fork point the project recorded (`docs/DECISIONS.md`,
2026-10-06) is what the documentation below was read at:

| Repository | Commit | What was read |
| --- | --- | --- |
| `raft` | `c200b75fe1c50a8447cdc5686259e858426eac1e` (branch `v1.4.5`) | `docs/source/*.rst` and `src/raft.py` |
| `lens-human-fastqs` | `56e7a09d18688f195ae206c6cb480cb54ffde790` | `lens.human.json`, `lens.human.config` (SHA-256 `a8fa0430…2a03784`) |
| `lens-human-refs` | `dffe737f` | `human_refs.py`, `general_refs.py` |
| `lenstools` | `136a69002eab7c35113ad6b571b270601d5fdd29` (branch `lens-v1.8`) | `lenstools.py`, `src/metadata.py` |
| `nextflow/modules/tools/mhcflurry` | `4d8b1ae2` (`prod`) and `c3166bfc` (`v1.2-dev`, `versaraft`) | `mhcflurry.nf`, `mhcflurry.config` |
| `nextflow/modules/tools/lenstools` | `a107598a` (`v1.2-dev`, 2023-11-27) | `lenstools.nf` |
| MHCflurry | `2.0.6` (PyPI sdist, SHA-256 `06f68b39…ddc741`) | `predict_command.py`, `class1_affinity_predictor.py`, `common.py`, `downloads.yml` |
| MHCflurry models | `models_class1_presentation.20200611` (archive SHA-256 `6193efee…b7102e`) | `allele_sequences.csv`, `percent_ranks.csv`, `manifest.csv`, `info.txt` |
| `lens` module wiki | not versioned | `Reference-Files`, `Running-LENS`, `Description-of-report-columns`, read 2026-10-06 |

* The wiki has no version of its own. What it says may postdate the fork point.
* The `lens` module repository has no branch named `lens-v1.8`. `raft run-ots` asks
  for a branch with that name. Its public branches end at `v1.2-dev` and
  `versaraft` (2024-02-13).
* So the `lens` module code at the fork point has not been read. Statements about it
  come from the configuration and the wiki, not from the code.
* The tool modules have no `lens-v1.8` branch either. The mhcflurry and lenstools module
  commits above are the nearest readable ones before the fork point (2023-12-15), not
  commits the fork point is known to resolve.
  * The two mhcflurry commits differ only in how they pass `--models` and name the
    output.
  * Both name the image `docker://spvensko/mhcflurry:2.0.6`.
* The MHCflurry version is inferred, not read from a running tool.
  * The image tag says `2.0.6`.
  * The fork point's `general_refs.py` fetches `models_class1_presentation.20200611`,
    which is the default download of MHCflurry 2.0.6 (`downloads.yml`, release `2.0.0`).
  * Docker Hub reported the tag's digest on 2026-10-06 as
    `sha256:c2b100264bdcaa908d7a37c4d6ca582949ab274e7244fc1f4717a138a564cbdb`, pushed
    2022-11-14.
  * That the image holds MHCflurry 2.0.6 is unverified until the allele check records
    `versions.tsv`.

## Decision 1: the bundle pairs the Ensembl 107 annotation with the Ensembl 116 genome

* **Decision (2026-10-06):** the canine bundle uses:
  * the genome `canis_lupus_familiaris/ROS_Cfam_1.0/genome/ensembl-116`, with its
    index `index/rsamtools-2.22.0`;
  * the annotation `canis_lupus_familiaris/ROS_Cfam_1.0/annotation/ensembl-107`.

  It is not a single-release bundle, so the Hess project does not need to verify
  its VCF again.
* **Reason:**
  * The 280 records' reference alleles were verified against the release-116
    genome file.
  * If a release-107 genome were substituted, the VCF would sit on a file it was
    never checked against.
  * Both releases are the same assembly. The GTF header names
    `GCA_014441545.1` (ROS_Cfam_1.0), and the 116 FASTA headers name
    `ROS_Cfam_1.0`.
* **Check, run 2026-10-06** with
  `tools/gtf_seqregion_check.py` (exit 0):
  * GTF `Canis_lupus_familiaris.ROS_Cfam_1.0.107.gtf.gz` (SHA-256 `ce3a0ecf…46bd5`)
    against `Canis_lupus_familiaris.ROS_Cfam_1.0.dna.toplevel.fa.fai` (SHA-256
    `3405bc46…a31`).
  * The GTF names 146 sequence regions across 1,295,258 features. All 146 appear
    in the index under the same name.
  * No feature ends past its region's indexed length.
  * 230 indexed regions have no annotation. That is expected for scaffolds.
* **The limit of the check:** a GTF does not state region lengths. "Same length"
  is therefore checked only as "no feature runs past the end".
  * A stronger check needs the release-107 lengths, from either the
    release-107 FASTA index or the `##sequence-region` lines of the release-107
    GFF3.
  * Neither is in the store, and neither was fetched.
* **What follows from the pairing:**
  * Transcript identifiers stay at release 107 throughout. The LENS wiki says
    that the GTF, the snpEff database and any CTAT library must share one
    release.
  * So a snpEff database for this bundle is built from the 107 GTF and the 116
    FASTA. A distributed snpEff database at another release would not do.
  * The reference proteome (`pep.all`, release 107) matches the GTF.

## Decision 2: a run is not finished without its own provenance record

* **What RAFT records at `c200b75f`** (from `src/raft.py`):
  * `.raft/auto.raft` holds the `raft` commands. It excludes `run-workflow` and
    `run-ots`.
  * Module clones under `workflow/<module>/` keep their `.git`, but nothing
    writes their commit into a record.
  * Nextflow's `report`, `timeline`, `dag` and `trace` files are copied to
    `outputs/reports/`. The default trace fields have no container column, and
    `.nextflow.log` names images by tag, not by digest.
  * `package-project` writes MD5 sums, only when it is run, into a package
    outside the run's outputs.
* **So RAFT does not record the workflows release commit or the container
  digests in the run directory.** RAF-Q02 is not met by RAFT alone. Outbox item
  of 2026-10-06 on provenance.
* **Also from `src/raft.py`, relevant to treating a run as source data:**
  * `run-workflow` deletes the project's `outputs/` before every run unless
    `--keep-previous-outputs` is given.
  * It resumes by default.
  * It pins `NXF_VER=23.10.4`.

## Decision 3: where a run's outputs are, and what LENS does not keep

* **Layout (RAFT `docs/source/outputs.rst`):**
  * `outputs/reports/` holds the Nextflow reports.
  * `outputs/qc/` holds per-sample QC.
  * `outputs/samples/<Dataset>/<Patient_Name>/<Run_Name>/<tool>/` holds the
    sample-level outputs.
  * LENS adds `params.lens_out_dir = "${params.output_dir}/lens"`.
* **The sample-level folders hold symbolic links into `work/`.** A run is source
  data only while `work/` survives. Both `--clean-intermediates` and the
  `clean_work_files.sh` that `run-ots` installs break those links.
* **The human configuration does not meet the Hess project's needs.** As first
  recorded:
  * It runs `netmhcpan,netmhcstabpan,mhcflurry`.
  * Its documented report columns are one method's (`Aff(nM)`, `Score_BA`,
    `%Rank_BA`, `Score_EL`, `%Rank_EL`).
  * `lenstools_annotate_pmhcs` filters at `binding_affinity_threshold = 1000`.
  * It runs no NetCHOP, so processing is not a separate output.
  * Whether each tool's raw per-allele table is published under `samples/` is not
    documented, and the module code at the fork point was not readable.
  * This is a requirement on the fork. Outbox item of 2026-10-06 on outputs.
* **Narrowed 2026-10-06: the requirements on the fork now concern MHCflurry alone.**
  The user decided that only MHCflurry runs (decision 4). So the points on NetMHCpan
  `BA` and `EL` and on NetCHOP lapse. What remains, from code read at the nearest
  readable module commits:
  * **The raw table.** The mhcflurry module publishes `*.mhcflurry.csv` to
    `samples/<Dataset>/<Patient>/<Run>/mhcflurry/`.
    * Its affinity, affinity percentile, processing score and presentation columns
      are separate there. They are the columns `mhcflurry-predict` 2.0.6 writes.
    * NetCHOP was the processing predictor the earlier item asked about. Here,
      MHCflurry's own processing score is the only processing output.
  * **Rows can go missing.** The table holds only rows that survive the module's
    supported-allele filter, which drops other rows without an error (decision 6).
  * **The affinity filter has no off switch.** `lenstools_annotate_pmhcs` writes the
    full table and a `hi_aff` table filtered by `awk '$9 < threshold'`. No value turns
    that filter off.
  * **The STAR alignments.** No parameter at the fork point controls whether they are
    published.
  * Outbox item of 2026-10-06 on the fork's requirements for an MHCflurry-only run.

## Decision 4: the parameter file runs MHCflurry only, with no affinity row filter

* **The user's decisions (2026-10-06):**
  * Only MHCflurry runs. NetMHCpan, NetMHCstabpan and NetCHOP do not: the Hess project
    imports the NetMHCpan and NetCHOP results it was supplied (`DH82-C02`, `DH82-C03`).
  * No row is filtered on binding affinity.
  * The STAR alignments stay among the outputs.
* **What `lens.canine.config` changes from the fork point's `lens.human.config`,** and why:
  * `antigen_tool` is `mhcflurry`, in the pMHC stage and in the agretopicity stage. That
    is the user's decision.
  * The `antigen_garnish` entry is dropped from both `antigen_tool_ref_dir` maps. It
    served no predictor that runs.
  * **`binding_affinity_threshold` is empty, on purpose.**
    * No value disables the filter (decision 3).
    * With an empty value the `awk` line is a syntax error, so the process fails.
    * The alternative, a large number, would still drop every row whose column 9 is not
      numeric. It would also rest on column 9 being affinity, which is unverified when
      MHCflurry is the only predictor.
    * Failing is the only setting that cannot filter silently.
  * `mhc_caller_tool` is empty, not `seq2hla`. `seq2hla` types human HLA only.
  * **Every human reference is replaced.**
    * `${params.ref_dir}` is the canine LENS bundle, not yet imported (RAF-U10).
    * The genome and the GTF become the ROS_Cfam_1.0 files of decision 1.
    * Each reference the store has no canine build of becomes
      `NO_CANINE_BUILD/<human file name>`. That path cannot exist, so a stage that reads
      it fails and names what it lacked.
    * No other species' resource is substituted (RAF-M05).
* **Marked "requires the fork"** (the fork-point configuration exposes no setting for
  these):
  * known alleles in place of class I typing (Q10);
  * a canine value for each of the five `species` parameters;
  * a switch that turns off the affinity row filter;
  * publishing the STAR BAM and its index;
  * a fail-loudly allele filter in the mhcflurry process (decision 6).
* **Unchanged on purpose:** `peptide_lengths = '8,9,10,11'`, and every tool choice
  outside the predictors. Peptide lengths and which stages run belong to the Hess project
  and the user (RAF-B04).
* **What the missing canine builds rule out** (RAF-M05). The store holds the genome, the
  annotation and their indices. It holds none of the following, so these stages cannot
  run on what is there:

  | Stage | Missing for dog in the store |
  | --- | --- |
  | DNA alignment, somatic and germline calling, phasing, purity, copy number | exome BED, panel of normals, gnomAD allele frequencies, ExAC common sites, dbSNP. This run also has no DNA. |
  | Variant annotation (snpEff) | a snpEff database. Decision 1 says it is built from the 107 GTF and the 116 FASTA. |
  | SNV and indel neoantigens | the snpEff database above, and a protein FASTA (`pep.all` 107, which is not in the store) |
  | Splice neoantigens (NeoSplice) | a canine peptidome and a GFF3 |
  | Viral detection | a viral reference masked against the dog genome (the one named is masked against hg38), and the viral CDS FASTA |
  | Gene fusions (STAR-Fusion) | a CTAT library |
  | CTA and self-antigen neoantigens | a canine CTA gene list and expression table |
  | ERV neoantigens | gEVE and ERV score tables for dog. The 107 GTF also has no ERV records. |
  | Agretopicity | a BLAST database of the dog proteome (the one named, `antigen.garnish`, is human) |

  Each of these would be its own import request (RAF-M07), once the Hess project and the
  user decide that a stage runs.
* **Decided 2026-10-12** for fusions, CTA and self-antigens, ERVs, agretopicity and the
  protein FASTA: `pep.all` 107 is imported, and the other four are switched off. See "The
  five ungated stages, decided; and the run has no peptide source", after requirement 7.

## Decision 5: the sample sheet has one patient per clone

* **Written:** `samples.tsv`, with the mapping and its reasons in `SAMPLES.md` beside it.
* **One `Patient_Name` per clone,** because the alleles differ: `9-15` with
  DLA-88\*508:01 and `PN62` with DLA-88\*034:01 (the Hess project's `ANALYSIS.md`).
* **Two spellings of the second clone.** `File_Prefix` follows the archive (`PN-62_S1_L001`).
  `Patient_Name` and `Run_Name` follow the specification (`PN62`, `ar-PN62`).
* **`ar-` prefixes and no normal row.** DH82 has no matched normal.
* **A `Group` column, value `clone`.** Without one, `raft check-manifest` at `c200b75f`
  raises `UnboundLocalError`.
  * Run here on 2026-10-06 against RAFT's own `check_manifest`, with its third-party
    imports stubbed. The sheet with `Group` passes. The same sheet without it raises.
* **An `Alleles` column** with the IPD-MHC names. RAFT lists the column as optional. How
  the fork reads it requires the fork.
* **The FASTQ files are not extracted.** The sheet expects them in
  `${HESS_CLONE_FASTQ_DIR}`, the directory that directly holds the four files. Outbox item
  of 2026-10-06 on where they are extracted.
* **Where they go is decided (user, 2026-10-07, D-145):**
  `HESS_CLONE_FASTQ_DIR=/proj/bgvincentlab/datasets/Hess_LINE1_2026/globus_downloads/rnaseq/NVS163A_Hess`.
  * The archive is extracted in place, so `NVS163A_Hess/` sits beside it. The path has no
    space.
  * On 2026-10-07 the directory did not exist yet: the user runs the extraction by hand.
    The four files' SHA-256 are recorded in `SAMPLES.md` once they are there.

## Decision 6: the allele check runs before any full run, and tests six spellings

* **The finding, from reading.** MHCflurry 2.0.6 with the 20200611 models represents both
  alleles by name. The fork-point module drops the rows of either allele when the name
  is spelled the IPD way.

  | Allele | Listed in the model as | Pseudosequence (37 positions) | Percentile calibration |
  | --- | --- | --- | --- |
  | DLA-88\*508:01 (9-15) | `DLA-88*508:01` | `YYATYGEKVETVYVDTLYGITYDRDYTWAVWNYTWYX` | yes |
  | DLA-88\*034:01 (PN62) | `DLA-88*34:01` | `YYAMYGEKVETLYVDTLYGITYDSDYTRADLNYTWYX` | yes |

  * **The model lists DLA-88\*034:01 under a two-digit name.** `allele_sequences.csv` has
    no `DLA-88*034:01`. It has `DLA-88*34:01`.
    * IPD-MHC names no DLA-88 allele with a two-digit first field (`MHC_prot.fasta`,
      SHA-256 `72be2303…f0aa64`, the Hess project's file).
    * The model's `DLA-88*34:01` pseudosequence, without its final `X`, fits in order into
      `DLA-88*034:01` (DLA08097). It fits none of the other 138 DLA-88 sequences.
    * So `DLA-88*34:01` is very likely the model's name for DLA-88\*034:01. That is an
      inference from sequence, not a statement by MHCflurry.
  * **DLA-88\*508:01 is listed under its own name.** Its pseudosequence fits into
    DLA-88\*508:01 and DLA-88\*508:03 (DLA08116 and one other).
  * **Both pseudosequences end in `X`.** The model marks that position unknown for these
    alleles. The IPD entries are partial too: 181 and 182 residues.
  * **The model needs no sequence from the Hess project (`DH82-I06`) for either allele.**
    The model encodes both by its own pseudosequences. A sequence supplied with an allele
    would not be read by `mhcflurry-predict`.
  * **Whether MHCflurry's name parser maps the spelling `DLA-88*034:01` to
    `DLA-88*34:01` is unverified.** The parser is `mhcgnomes`, at the version the image
    holds. The check records it.
  * **The module drops rows silently.** The fork-point `mhcflurry_predict` process removes
    `*` from the supported list and keeps only input rows that end in a listed name.
    * With `DLA-88*508:01` or `DLA-88*034:01` as written in IPD, every row is dropped.
    * The same happens with `DLA-88034:01`.
    * Only `DLA-88508:01` and `DLA-8834:01` survive. Whether MHCflurry then parses those
      two spellings is what the check shows.
* **The check.** `allele_check/run_allele_check.sh`, one command on the host (RAF-U03).
  * It refuses to start until the peptide file, the model directory and the output root
    are named in `allele_check.env`. Outbox item of 2026-10-06 on the check's input.
  * **The model directory is filled (2026-10-07, D-146).** It is the reference store's
    build `models/mhc_model/mhcflurry-20200611`, host path
    `/proj/bgvincentlab/references/models/mhc_model/mhcflurry-20200611`.
    * It holds the 40 files of `models/` from the release archive (archive SHA-256
      `6193efee…b7102e`, verified), 204,453,272 bytes, plus its `BUILD.yaml`.
    * The seven pinned files agree with the checksums read on 2026-10-06, both in staging
      and in the store.
    * `models.sha256` in each check's record will also list `BUILD.yaml`. MHCflurry reads
      its models through `manifest.csv`, so the extra file is not read as a model.
    * The peptide file and the output root are still empty, so the check still refuses
      to start (run 2026-10-07, exit 2).
  * **Open for the full run:** LENS reads the weights at `${ref_dir}/mhcflurry`. This
    build's path is not that, and the store forbids a symlink that names a build without
    its version. How a workflows release reaches the build is not decided.
  * It verifies seven files of the model directory against the 20200611 release. Since
    2026-10-08 it hashes each file itself; see "The model check refused a correct
    directory on the host".
  * It runs `tools/mhcflurry_allele_check.py` in the image pinned by digest, for six
    spellings: each allele as IPD writes it and without `*`, plus `DLA-88*34:01` and
    `DLA-8834:01`.
  * For each spelling it records five things: the normalized name, whether it is
    supported, the pseudosequence, the calibration, and whether a row survives the
    module's filter. It then predicts the input with `mhcflurry-predict`, on an input CSV
    laid out as the module lays it out.
  * Output goes to `<output root>/<UTC start time>/`. The directory holds `record.tsv`
    (checksums of the scripts, the input and the models, the image, the exit status),
    `models.sha256`, `console.log` and `result/`. It is made read-only at the end.
  * It establishes only whether, and how, each allele is represented. It judges no score
    (RAF-B04).
* **Tested here:** the tool's 13 tests pass in this image, using a fake MHCflurry. The
  script's syntax check, its refusal while unconfigured, and the model-pin verification
  (against the release files, and against one altered file) were run here. Nothing ran
  in the MHCflurry image: `apptainer` is not reachable from this container.

## Decision 7: the provenance record, specified for the lab's launcher

**Not built (D-153, D-154; recorded 2026-10-08).** The user decided that nothing is built
beside RAFT: the launcher below is withdrawn before anything was built. Reproducibility
goes through RAFT's `package-project` and `load-project`, and the run's own clones under
`<project>/raft` are the record of the code that ran (D-152). Where RAFT records less than
this specification, the gap is recorded and reported upstream; see "Three questions on
reproducing a canine run through RAFT", question 1. The specification stays as the list
of what a run must record.

The user decided on 2026-10-06 that the launcher writes each run's record outside
`outputs/`, so that the next `run-workflow` cannot delete it. The launcher is the lab's
to write (RAF-B03). This is the specification.

### Where the record goes

* **One directory per launch:** `<run dir>/provenance/<run id>/`.
  * `<run dir>` is the directory that holds `outputs/`. For this project that is
    `<project>/raft`, the path in `DH82_LENS_RUN`.
  * `<run id>` is the UTC time the launcher started, as `YYYYMMDDTHHMMSSZ`, for example
    `20261012T091502Z`. Names in this form sort in time order and contain no colon. If
    the directory exists, the launcher refuses to start.
* **Nothing in RAFT at `c200b75f` touches `provenance/`.**
  * `run-workflow` deletes `outputs/`, and `run-ots` forces that deletion.
  * `load-project` replaces `metadata/` and `workflow/`.
  * `clean-project` deletes files inside `work/` task directories.
  * None of them names `provenance/`. The launcher must not either: it never deletes or
    rewrites a record.
* **The launcher creates the directory before Nextflow starts and completes it when
  Nextflow exits,** whether the run succeeded or not. When the record is complete, the
  launcher makes the directory read-only.

### What the record holds

| File | Written | Holds |
| --- | --- | --- |
| `record.start.json` | before Nextflow starts | `run_id`, start time, host, user; the launcher's path, version and SHA-256; the exact command; whether the run resumes |
| `release.tsv` | at start | the workflows release path and commit, and an empty `git status --porcelain` for it; the same for every module clone under `workflow/<module>/`; the RAFT commit; the Nextflow version (`NXF_VER`) and Java version |
| `params/` | at start | a verbatim copy of every parameter and configuration file passed, with its SHA-256, and the resolved configuration from `nextflow config -flat` |
| `inputs.sha256` | at start | the SHA-256 of every input file: each FASTQ, the sample sheet, every file under the reference bundle and the MHCflurry model directory, with symbolic links resolved. The format is `sha256sum`'s, so `sha256sum --check` verifies it. |
| `containers.tsv` | at end | one row per image used: the reference as configured, the digest it resolved to, and for Apptainer the cached `.sif` path and its SHA-256 |
| `processes.tsv` | at end | one row per task: process, tag, task hash, status (including `CACHED`, with the session it came from), exit code, container digest, the tool's version, and the SHA-256 of its command |
| `commands/<task hash>.sh` | at end | each task's `.command.sh`, which holds the tool's full command with every parameter filled in |
| `outputs.sha256` | at end | the SHA-256 of every file under `outputs/`, symbolic links resolved, by path relative to `outputs/` |
| `nextflow/` | at end | `.nextflow.log`, and the trace, report, timeline and DAG files |
| `record.end.json` | last | end time, Nextflow's exit status, and the SHA-256 of every other file in this directory |

* **The tool version needs the fork.** A task reports its tool's version only if the
  process writes it, as nf-core modules do with a `versions.yml`. The launcher collects
  it. The image digest alone does not name the tool's version.
* **`record.end.json` is what makes a record complete.** A directory without it is a run
  that was interrupted, or is still running.

### How a reader with read-only access to the run directory finds a run's record

* **For a run it knows by id:** read `<run dir>/provenance/<run id>/`. No index, link or
  other pointer is involved. A pointer that moves would be the moving symlink the
  reference store forbids.
* **For the outputs it is reading now:**
  1. When a run ends, the launcher writes `outputs/PROVENANCE_RUN_ID`. It is one line:
     the run id. It sits inside `outputs/` because it describes what `outputs/` holds
     now.
  2. The reader takes that id and opens that run's `outputs.sha256`.
  3. It checks the SHA-256 of each output file it uses against that list.
  4. A file whose checksum is not in the list was not produced by that run. The reader
     then searches the other records' `outputs.sha256`, newest first, by name. A file
     that no complete record lists has no provenance, and the reader does not admit it.
* **The record outlives the outputs.**
  * The next run may delete `outputs/`, and cleaning `work/` breaks the links in it.
  * The record survives both. The checksums of what a run produced stay readable.
  * So the Hess project takes its inputs, with their checksums, while the outputs
    exist. It cites the run id beside them.

## The new upstream line, measured 2026-10-07

A reading task: nothing was cloned, installed or downloaded into the lab's
installation, and the fork point above is unchanged. Everything below was read on
2026-10-07 from the GitLab API, from files at a named tag, and from PyPI.
`gitlab.com/reproducible-analyses-framework-and-tools` is called "the new group" here.
The fork point's group, `gitlab.com/landscape-of-effective-neoantigens-software`, is
called "the old group". The requirements item of 2026-10-06 stays as it was written.

### What exists in the new group

* **The new group holds separate projects, not the old ones moved.** Its `raft` is
  project 54603212 and the old group's is 34108198. Both groups are still readable.
* **Which fork-point commits the new group carries:**
  * `lenstools` `136a6900` is there, as branch `lens-v1.8`. `lens-v1.9.2` is 39 commits
    after it.
  * `raft` `c200b75f`, `lens-human-fastqs` `56e7a09d`, `lens-human-refs` `dffe737f` and
    `lens-human-bams` `0f1e1242` are not there (HTTP 404). They exist only in the old
    group.
* **`raft` releases:**

  | Ref | Kind | Commit | Date |
  | --- | --- | --- | --- |
  | `v1.5.1` | tag and branch | `3399bbca` | 2026-08-18 |
  | `v1.5.2` | tag | `f006cdba` | 2026-09-17 |
  | `v1.5.2` | branch (the default) | `861b061e` | 2026-09-17 |
  | `v1.5.3-dev` | branch | `116b00d0` | 2026-10-02 |

  * The `v1.5.2` branch is one commit past the tag, and that commit changes only
    `recipes/meta.yaml`.
  * Older branches: `v1.4` (2026-05-28), `v1.4.3`, `v1.4.2`, `v1.3`, `v1.2`, `v1.1.1`,
    `versaraft`. There is no `v1.4.5` branch in the new group.
* **RAFT on PyPI** (`reproducible-analyses-framework-and-tools`):
  * Releases 0.9.4 to 1.5.2, including 1.4.5 (2025-05-16) and 1.5.2 (2026-09-17). There is
    also a pre-release, `1.5.dev0`.
  * `pipx install reproducible-analyses-framework-and-tools` resolves today to 1.5.2,
    because pip skips pre-releases.
  * The 1.5.2 wheel has SHA-256 `fec6cca5…2b25`. Its twelve `raft/*.py` files that I
    compared are byte-identical to tag `v1.5.2`.
  * It requires Python ≥ 3.9 and pins `nextflow==23.10.0` (the PyPI wrapper package) and
    `gitpython==3.1.9`.
* **`lenstools` releases:** tags `lens-v1.9.2` (`5ee0b826`, 2026-09-03) and
  `lens-v1.9.3` (`188049c4`, 2026-09-14).
  * The `lens-v1.9.2` tag's commit message says "Updating to v1.9.1". Its branches
    `lens-v1.9.1` and `lens-v1.9.2` sit on the same commit.
  * Its default branch is `lens-v1.9.0` (`be5927c9`, 2026-08-06), which is older than
    both tags.
  * Development continues on `lens-v1.9.4-dev` (2026-10-05) and `lens-v1.10.0-dev`.
* **The LENS workflow repositories** (`modules/workflows/lens`, the `lens-human-*`
  configurations, and the tool modules) carry tags `lens-v1.9.2` and `lens-v1.9.3`, and a
  branch of the same name for each release.
  * `lens-v2.0.0-dev` was active on 2026-10-03.
  * `modules/workflows/lens` has a `lens-v1.8` branch (`0e986ed1`, 2025-12-03). The old
    group had none, so the code under that name is now readable. But that commit is dated
    after the fork point's `lenstools` commit, so it is not shown to be what the fork
    point ran.
* **There is a human and a mouse LENS configuration, and no canine one.**
* **Documentation:** `useraft.io/en/v1.5.2/` and `uselens.io/en/lens-v1.9.2/` both
  load. I read the `.rst` sources at the tags, not the rendered pages.

### The seven requirements of 2026-10-06, against `lens-v1.9.2` and RAFT `v1.5.2`

1. **Silent row drop in `mhcflurry_predict`: still present, by a different mechanism.**
   * Read at `modules/tools/mhcflurry` tag `lens-v1.9.2` (`d44024bb`).
   * The supported-allele `grep -f` filter is gone. In its place the process protects
     `HLA-` and `H2-`, then removes every input line that still contains a `-`
     (`grep -v '-'`).
   * A `DLA-88…` allele always contains `DLA-`, so every canine row is removed. Spelling
     the allele with or without `*` does not matter.
   * When no data row is left, the process writes a header-only table and succeeds.
   * `mhcflurry-predict` now runs with `--no-throw`, so an allele it cannot parse gives
     empty scores rather than an error.
   * The image is now `spvensko/mhcflurry:2.1.1`. The fork point named `2.0.6`. The model
     download is still `models_class1_presentation.20200611`.
   * So the allele check, which pins the 2.0.6 image and models the fork point's filter,
     tests the fork point and not `lens-v1.9.2`.
2. **No switch turns off the binding-affinity filter: still present, partly fixed.**
   * Read at `modules/tools/lenstools` tag `lens-v1.9.2` (`deba200c`) and
     `modules/workflows/lens` tag `lens-v1.9.2` (`93cf1d76`).
   * Fixed: the filter now finds its column by name, the column whose header contains
     `mhcflurry` and ends in `aff`. It no longer uses position 9.
   * Still present: no value turns the filter off.
   * Still present: the next stage reads the filtered `hi_aff` table (`lens.nf` lines
     994 and 999). Seven funnel wrappers (SNV, indel, splice, fusion, ERV, virus, CTA)
     also take the threshold.
   * The human default is now 500, not 1000.
3. **Known alleles in place of typing: provided for human and mouse; the canine path
   still needs the fork.**
   * `lens.nf` at `lens-v1.9.2` reads the manifest's `Alleles` column for `ar-` runs.
     Patients with alleles skip MHC typing.
   * RAFT `v1.5.2`'s `check-manifest` refuses the Hess sheet. It accepts exactly six
     HLA-A/B/C alleles, or two to three mouse `H-2` alleles. I ran its own
     `_normalize_hla_alleles` on `DLA-88*508:01`, `DLA-88*034:01` and `DLA-88508:01`, and
     each raised "must contain exactly 6 comma-separated HLA alleles".
   * `check-manifest` is a separate command; `run` does not call it. So this refusal
     does not by itself stop a run.
   * How `mhc_calls_to_consensus_alleles`, in the `immuno` module, passes the alleles on
     was not read.
   * Mouse support is the precedent for a canine fork. It needed three changes: a mouse
     branch in manifest validation, `H2-` protected in the mhcflurry dash filter, and
     `H-2-` rewritten to `H2-` for MHCflurry. A canine run needs the same three changes
     for `DLA-`.
4. **A canine value for each `species` parameter: still present.**
   * The configuration still has five `species` parameters.
   * In `lens.nf`, the splice, CTA and high-confidence-filter stages run only when the
     splice `species` matches a human pattern, or a human or mouse pattern. A canine value
     skips them, which matches what decision 4 already rules out.
   * The values the somatic, phasing, fusion and pMHC modules accept are in modules I did
     not read: could not read.
5. **Publish the STAR alignments: still present.**
   * At `modules/tools/star` tag `lens-v1.9.2`, `star_map` publishes only
     `*Log.final.out`, and only to QC. The `samples/` `publishDir` line is commented out.
   * Whether another process publishes the BAM was not read.
6. **Publish MHCflurry's raw table: published, in a changed form.**
   * The declared output, and so the published file, is `*.mhcflurry.version.csv`. Its
     first line is the `mhcflurry-predict --version` output, followed by the CSV.
   * It holds only rows that survived item 1, so for a canine run it holds none.
7. **`raft check-manifest` `UnboundLocalError` without `Group`: fixed at `v1.5.2`.**
   * At `f006cdba`, `groups` now defaults to `['thedefaultgroup']`. A missing `Group`
     column gives a warning, not an error.
   * The Hess sheet now fails `check-manifest` on `Alleles` instead (item 3).

### What a canine, MHCflurry-only run needs at `lens-v1.9.x`

* **Fewer configuration changes:** `antigen_tool` already defaults to `mhcflurry` in
  the human configuration. Known alleles are read from the manifest.
* **Code changes the fork still needs** (items 1 to 5): `DLA` in manifest validation,
  `DLA-` protected in the mhcflurry filter, a way to turn the affinity filter off, and
  publishing the STAR BAM. Each is a small change of the kind the mouse support already
  made.
* **Nothing in the `lens-v1.9.x` configuration exposes any of these as a parameter.** So
  "no code changes" is not available.

### The ~208 GB of shared references, and whether it can be declined

* **What it is** (RAFT `docs/source/shared-installations.rst` at `v1.5.2`): about
  128 GB of `references/homo_sapiens/`, mostly viral (~55 GB) and fusion (~48 GB); 51 GB
  of genome indices under `shared/`; 27 GB of container images under `imgs/`. All of it
  is human, for `lens`.
* **`raft setup` downloads nothing.** At `v1.5.2` (`utils.py`, `setup()`) it writes
  `.raft.cfg` and creates directories. It warns if Nextflow is missing.
* **What downloads it, and how selective it is:**
  * `raft run`, `raft run-ots` and `raft run-demo` download for one workflow, one
    version and one species. So does `raft download-refs`. The list comes from the
    workflow configuration's `.json`, for example `lens.human.fastqs.json` at
    `lens-v1.9.2`: 34 named references and two download scripts.
  * The scripts download everything they list. `lens-v1.9.2-general_refs.py` `main()`
    calls the MHCflurry, viral, `antigen.garnish`, BLAST and QC downloads in turn, with
    no argument to choose among them. So within one workflow and species the download
    is all-or-nothing.
  * There is no canine configuration, so for dog nothing is downloaded at all.
  * `--skip-downloads` on `run` and `run-ots` skips reference and FASTQ downloads.
  * Assembling a run by hand (`load-project`, `load-reference`, `run-workflow`)
    downloads nothing.
* **Pointing RAFT at an existing root:**
  * `.raft.cfg`'s `references` entry can name any directory.
  * `raft load-reference --file NAME` searches it recursively by file name. It then
    symlinks the file's real path into the project's `references/` and adds the path to
    `mounts.config`.
  * More than one match is an error, and `--sub-dir` does not resolve it.
  * So the lab's store could serve as RAFT's `references` root for a manual assembly,
    provided each file name it asks for is unique under the store.
  * But every download path writes into that same root (`wget` into it, and
    `references/.checksums`). Downloading into the lab's store would put unversioned
    files beside the builds and break the store's convention.
* **What a canine run would read:** none of the human set except the MHCflurry weights,
  which are species-independent. `general_refs.py` lays them out at
  `references/mhcflurry`.
* **What duplicates the lab's store:** the MHCflurry weights, now
  `models/mhc_model/mhcflurry-20200611`, and nothing else; the store holds no human
  builds.
* **For the two designs to coexist:**
  * the lab's store is never RAFT's download target. This is now rule RAF-U12 (D-162);
  * a canine run uses manual assembly or `--skip-downloads`, with `references` naming
    either a run-specific directory of links to versioned builds, or the store itself;
  * if the user later wants RAFT's human set for one shared install, it lives in its
    own directory outside the store. That is a storage decision for the user. RAFT
    offers no smaller human download than the whole set for a workflow and version.

### Whether a PyPI release changes the pinning design

**Decided (D-152; recorded 2026-10-08).** RAFT is pinned as the stock PyPI wheel, version
1.5.2 and its SHA-256. RAFT's code is not forked, and cloning by commit is not pursued.
What follows was my view before that decision; the decision took its first and third
points. Its second point, that the wheel does not pin the workflow, is answered by D-152
and closed in "A branch is not a pin" below.

* **A PyPI release is a better pin for RAFT itself than a commit.**
  * It is immutable on PyPI, and it carries a published SHA-256.
  * I checked that the code of 1.5.2 matches tag `v1.5.2`.
  * A `pipx install reproducible-analyses-framework-and-tools==1.5.2`, verified against
    that hash, is one fixed version of RAFT.
* **It does not pin the workflow.**
  * RAFT `v1.5.2` turns `--version 1.9.2` into the name `lens-v1.9.2`
    (`_resolve_ots_branch`). It clones that name with `branch=`, and the modules are
    cloned the same way.
  * For a name that is both a branch and a tag, `git clone --branch` takes the branch,
    and a branch can move.
  * So a run's workflow code is still pinned only by recording the commits it resolved,
    which is decision 7's `release.tsv`. Since D-152 and D-153 that record is the run's
    own clones, retained under `<project>/raft`, not a launcher's file.
* **D-109 can keep its shape:**
  * RAFT is pinned by PyPI version and hash.
  * LENS is pinned by commit in the lab's read-only workflows release (RAF-U11).
  * Building RAFT from source adds nothing that the published wheel and its hash do not
    already give.

## The fork point at lens-v1.9.2 and RAFT v1.5.2, proposed 2026-10-07

The user moved the fork point on 2026-10-07 (D-151). This is the table I propose. The
Hess project adopts it and records the superseding decision. Everything here was read
on 2026-10-07 from the GitLab API and `git ls-remote` on
`gitlab.com/reproducible-analyses-framework-and-tools`, from Docker Hub's registry, and
from PyPI. Nothing was cloned into the lab's install, installed, or downloaded into the
reference store.

### Which repositories a run pulls

* **The workflow configuration names one module, and RAFT pulls the rest by reading
  `include` lines.**
  * `lens.human.fastqs.json` at `lens-human-fastqs` tag `lens-v1.9.2` (`08065535`) lists
    `"modules": ["lens"]` and the steps `parse_immuno_manifest` (module `immuno`) and
    `manifest_to_lens` (module `lens`).
  * RAFT `v1.5.2` (`f006cdba`, `src/raft/ots.py` and `src/raft/modules.py`) clones each
    module with `branch=lens-v1.9.2`. It then reads every `include … from '../<dep>/…'`
    line of `<module>.nf` and clones `<dep>` the same way, until no new name appears
    (`recurs_load_modules`).
  * It looks for a module under `modules/` in the subgroups `tools`, `workflows`,
    `subworkflows`, `dataset-prep`, `Projects`, `Datasets`, in that order, and takes the
    first clone that succeeds.
* **I repeated that walk through the API.** I read each `<module>.nf` at `lens-v1.9.2`
  and applied RAFT's own parsing rule. Result: **95 module repositories**: 1 workflow
  (`lens`), 15 subworkflows and 79 tools.
  * Every one of the 95 has both a tag and a branch named `lens-v1.9.2`, and on
    2026-10-07 each tag and branch pair was on the same commit.
  * The subworkflows are found first under `modules/tools/<name>`. GitLab redirects
    those paths (HTTP 301) to `modules/subworkflows/<name>`, which is the same project.
    I confirmed this with `git ls-remote` for `lens`, `alignment` and `immuno`.
  * All 95 are cloned whichever arms run. `immuno` alone includes NetMHCpan, OptiType,
    seq2hla and 21 others.
  * The legacy group `reproducible-analyses-framework-and-tools/nextflow/modules` is not
    readable (HTTP 404), so no module falls back to it.
* **The walk is static.** It reads `include` lines as RAFT does. It did not run RAFT, so
  it cannot show a clone that fails for a reason the API does not reveal.

### The table

`projects/Hess_DH82_Neoantigen_2026/fork_point_lens-v1.9.2.tsv` holds all 99 rows: the
full commit, the commit date, how a run reaches each repository, and which module first
includes it. The repositories outside `modules/`:

| Repository | Ref | Commit | Commit date | How a run reaches it |
| --- | --- | --- | --- | --- |
| `raft` | tag `v1.5.2` | `f006cdbaa3dbbc791e104a7e15b8f8c4014d6798` | 2026-09-17 | the PyPI 1.5.2 wheel, SHA-256 `fec6cca5…2b25` |
| `raft` | branch `v1.5.2` | `861b061e69719c030cfa30cf3b96c148f1a56797` | 2026-09-17 | not used: one commit past the tag, `recipes/meta.yaml` only |
| `workflow-configs/lens/lens-human/lens-human-fastqs` | tag and branch `lens-v1.9.2` | `080655350dea1ba1c854b12c6712bb4ece92c816` | 2026-09-11 | cloned by `raft run-ots` |
| `workflow-configs/lens/lens-human/lens-human-refs` | tag and branch `lens-v1.9.2` | `6c3f28a3c83d6292d5e36cb81978ec3ce361d926` | 2026-09-11 | two download scripts fetched by URL at `/-/raw/lens-v1.9.2/`; not run for dog |
| `lenstools` | tag and branch `lens-v1.9.2` | `5ee0b826a2bbc696e582cfc1d7f61397c39ba188` | 2026-09-03 | not cloned: see below |
| `modules/workflows/lens` | tag and branch `lens-v1.9.2` | `93cf1d76661f5d18720237e462ccc3b83d0b8517` | 2026-09-11 | cloned by RAFT |

* The 94 other modules' commits are dated from 2026-08-27 to 2026-09-10.
* **`lenstools` reaches a run as container images, not as a clone.**
  * `modules/tools/lenstools` at `deba200c` names `spvensko/lenstools:1.9.2` and
    `spvensko/lenstools_r:1.9.2`.
  * The registry returned their digests on 2026-10-07:
    * `lenstools:1.9.2`:
      `sha256:917ac86f4f03bd477f98ddfdc8e8a56f34fff6a1f3c0fc77cd15c7bff5d74c11`, pushed
      2026-09-10;
    * `lenstools_r:1.9.2`:
      `sha256:e30b80963dbbd9db9976be86b5d2c687221c3e733fb9a4294b666dda20f15a38`, pushed
      2026-09-10.
  * The images do not record which `lenstools` commit they were built from. They were
    pushed a week after the tag's commit, whose message reads "Updating to v1.9.1". So
    the `lenstools` row tells you what source exists. It does not tell you what the
    images hold.
* **Container digests for the other modules were not resolved.** Only the MHCflurry and
  lenstools images were. Decision 7's `containers.tsv` records each digest when a run
  pulls it.

### The old table's repositories that have no counterpart here

The 2026-10-06 table (Hess `docs/DECISIONS.md`) named five repositories in
`landscape-of-effective-neoantigens-software`. Only one of the five commits carries over:

| Old table | In the new group |
| --- | --- |
| `raft` `v1.4.5` `c200b75f` | **no counterpart.** The commit is absent, and so is a `v1.4.5` branch. The new `raft` is a separate project (54603212). |
| `lenstools` `lens-v1.8` `136a6900` | **carries over.** Branch `lens-v1.8` is on the same commit. `lens-v1.9.2` is 39 commits after it. |
| `nextflow/workflows/lens/lens-human/lens-human-refs` `dffe737f` | **no counterpart.** The commit is absent. The repository's successor is `workflow-configs/lens/lens-human/lens-human-refs`. |
| `nextflow/workflows/lens/lens-human/lens-human-bams` `0f1e1242` | **no counterpart.** The commit is absent. Its successor has only `main` (`e04717e6`, 2024-02-15), `lens-v1.5-dev` and `lens-v1.5.1`, and no `lens-v1.9.2`. A FASTQ run does not use it. |
| `nextflow/workflows/lens/lens-human/lens-human-fastqs` `56e7a09d` | **no counterpart.** The commit is absent. The repository's successor is `workflow-configs/lens/lens-human/lens-human-fastqs`. |

The 2026-10-06 measurement could not read the module set. Its nearest readable
module commits (`mhcflurry` `4d8b1ae2` and `c3166bfc`, `lenstools` module `a107598a`)
are in the history of the new `modules/tools/` repositories. They are not on the
table, because the table lists what `lens-v1.9.2` resolves to.

### A branch is not a pin: what would close it (closed 2026-10-08; DH82-L09)

**Closed by D-151 to D-154.** The options below are kept as the record of what was
considered.

* **The fork point is `lens-v1.9.2` and RAFT `v1.5.2` (D-151).** Those are the names RAFT
  clones by.
* **The run's own clones are the record of what ran (D-152).** `<project>/raft` is retained
  as source data, so each module's `.git` under `workflow/modules/` names the commit a run
  used. A moved branch is not prevented. It shows as a different commit in that record.
* **RAFT is the stock PyPI wheel, 1.5.2 and its SHA-256 (D-152).** RAFT's code is not
  forked.
* **Nothing is built beside RAFT (D-153, D-154).** Where RAFT falls short, the gap is
  recorded and reported upstream.
* **What became of each option:**
  1. **Serve the modules from the lab's read-only workflows release:** not needed to pin
     the stock modules. My reading of D-152: a run records the commits it cloned rather
     than preventing a branch from moving, so the 94 stock modules are cloned from
     gitlab.com by branch as RAFT does. A module the lab changes still reaches a run from
     the lab's read-only release (RAF-U11); see "Three questions", question 2.
  2. **Refuse a run whose clones differ from the table:** withdrawn. It rested on the
     launcher, which D-153 withdrew before it was built.
  3. **Clone by commit in RAFT:** not pursued (D-152). RAFT's code is not forked. That a
     branch can move remains a gap in RAFT, recorded for upstream.

What follows is the section as it stood when it was open.

* **The problem.** RAFT `v1.5.2` clones the configuration and every module with
  `Repo.clone_from(…, branch="lens-v1.9.2")`. `git clone --branch` takes the branch when
  a branch and a tag share a name, and a branch can move. The PyPI version pins RAFT
  and nothing else.
* **What would close it**, any one of these. The choice is the user's:
  1. **Serve the modules from the lab's read-only workflows release (RAF-U11).**
     * `.raft.cfg`'s `nextflow_repos.nextflow_modules` is the first place RAFT looks
       for modules (`_get_module_repo_candidates`).
     * If it names a directory in the release that holds each repository with
       `lens-v1.9.2` at the table's commit, nothing can move that name.
     * Unverified: that RAFT's `pjoin(repo_root, subgroup, module)` clones from a local
       path as it does from a URL. GitPython accepts local paths, but I did not run it.
  2. **Refuse a run whose clones differ from the table.** The launcher compares each
     `workflow/modules/<m>` HEAD, and the configuration's, against the table before
     Nextflow starts. Decision 7's `release.tsv` already records these commits, so
     this adds one comparison. It detects movement but does not prevent it.
  3. **Clone by commit in RAFT.** This is a code change in RAFT, so it is the lab's
     fork of RAFT or upstream's to make. RAFT has no such option today.
* Option 2 can be added to option 1 or option 3.

## The canine requirements, rebased on lens-v1.9.2 and RAFT v1.5.2 (2026-10-07)

The 2026-10-06 requirements item stays as the record of the old fork point. This list
replaces it for the new baseline. The order follows severity. Each requirement names
the commit read, and the mouse precedent: what the `H2-` work changed, so the canine
change has a worked example.

1. **Every `DLA-` row is removed before MHCflurry, and the stage succeeds with an empty
   table.** This is worse than at the old fork point.
   * Read at `modules/tools/mhcflurry` `d44024bb` (`lens-v1.9.2`), `mhcflurry_predict`:
     `sed 's/HLA-/HLAPLACEHOLDER/g' | sed 's/H2-/H2PLACEHOLDER/g' | grep -v '-' | …`.
     The filter removes every input line that still contains a `-`.
   * Each DLA-88 spelling contains `DLA-`, so every canine row is removed.
     `wc -l` is then 1, and the process writes a header-only
     `*.mhcflurry.version.csv` and exits 0.
   * `mhcflurry-predict` runs with `--no-throw` (since `f6552bce`, 2026-07-09). So a
     spelling MHCflurry cannot parse gives empty scores and exit 0, not an error.
   * The filter tests the whole line. A `-` in the identifier column also removes the
     row.
   * **The identifier column cannot hold the patient name, the run name or the file
     prefix** (read 2026-10-08). So `9-15`, `ar-9-15` and `PN-62_S1_L001` cannot remove
     a row through that column.
     * Commits read, all at `lens-v1.9.2`: `modules/tools/mhcflurry` `d44024bb`,
       `subworkflows/immuno` `7657759e`, `subworkflows/neos` `10db6572`,
       `modules/workflows/lens` `93cf1d76`, `modules/tools/lenstools` `deba200c`, and
       `lenstools` `5ee0b826` (`src/pep_utils.py`).
     * **What the column holds.** `mhcflurry_make_input_file` (`mhcflurry.nf`, lines 76
       to 85 and 137) writes, as `identifier`, the first space-separated word of each
       FASTA header line, with `>` removed and `:` changed to `_`. It reads the header,
       then a comment line (for `pep_context`), then the sequence.
     * **What that word is on each of the three paths into the stage:**
       * First pass (`lens.nf` line 973): `combine_peptide_fastas` concatenates the arm
         FASTAs with `cat` and changes no header. Each arm's writer in `pep_utils.py`
         puts the first 15 hexadecimal characters of an MD5 sum alone on the header
         line: SNV (line 451), indel (lines 886 and 1120), ERV (line 1267), CTA/self
         (line 1361), virus (line 1394), fusion (line 1609). The sums are taken over
         variant coordinates, transcript and fusion IDs, ERV and virus IDs. Whatever
         went into them, a hexadecimal string has no `-`.
       * Second pass (line 1002, run only if its `antigen_tool` is set):
         `lenstools_multipass_filter_peps` (`lenstools.nf` line 4869) copies each kept
         header with `grep -A 1 <MD5>`, so the identifier is the same MD5.
       * Agretopicity (`immuno.nf` line 1188): `make_blastp_inp_file` (`lenstools.nf`
         line 2983) writes each mutant peptide as its own header, and
         `extract_matched_wt_peps` (`immuno.nf` line 1147) keeps BLAST's query column. So
         the identifier is the mutant peptide sequence.
     * **Where the names do appear:** in file names
       (`${dataset}-${pat_name}-${run}.mhcflurry_inp.tsv`), the process `tag` and the
       `publishDir` path. `grep -v '-'` reads the file's contents, not its name.
     * **What would change this answer:**
       * the splice arm, whose NeoSplice FASTA I did not read. `lens.nf` line 576 runs it
         only for a human or mouse `species`, so a canine run does not reach it;
       * a `lenstools` image built from other source than `5ee0b826`. The images do not
         record their commit (see "The table");
       * a canine change to any of the writers above.
     * **For the implementation's test:** an identifier is a 15-character hexadecimal
       string or a peptide of the 20 standard amino acids. A test row may still put a
       `-` outside the allele column, to show that the allele-column filter (D-169) keeps
       it.
     * This was read from source and not run. It extends "Three questions", question 3,
       which read the first pass only.
   * **Required:**
     * `DLA-` passes the filter;
     * the process fails and names the allele when any input row is removed, or when
       any allele returns empty scores;
     * alleles reach MHCflurry in the spelling the allele check shows to resolve to the
       intended pseudosequence.
   * **Mouse precedent:**
     * `f7f34aa3` (2024-11-08, "Updating for lens-v1.5-dev") added the `H2-` placeholder
       to this filter, beside the `HLA-` placeholder that `52cb229e` (2024-08-26) had
       added. The canine change is a third placeholder, for `DLA-`.
     * `c3166bfc` (2023-06-05, "Quick update to allow proper mouse allele
       nomenclature") made `mhcflurry_make_input_file` rewrite `H-2-` to `H2-`, the
       spelling MHCflurry parses.
       * The canine analogue would rewrite `DLA-88*034:01` to `DLA-88*34:01` if the
         check shows that MHCflurry does not map the IPD spelling itself.
     * `subworkflows/immuno` `7657759e`, line 592, maps `H2-` back to `H-2-` when it
       formats MHCflurry's output.
       * A canine rewrite needs the same reverse mapping. Otherwise the report names
         the allele by the model's spelling, not the IPD name in the sample sheet.
     * The mouse work never made the filter fail loudly. That part has no precedent.
2. **`raft check-manifest` refuses the Hess sheet's DLA alleles outright.** This is
   worse than at the old fork point.
   * Read at RAFT `f006cdba`, `src/raft/manifest.py`. `_normalize_hla_alleles` strips
     `*` from every allele. It sends any list without an `H-2`/`H2` prefix to the human
     branch, which requires exactly six alleles matching `^HLA-[ABC][0-9]{2}:[0-9]{2}$`.
     `DLA-88*508:01` and `DLA-88*034:01` each fail: "must contain exactly 6
     comma-separated HLA alleles".
   * LENS reads the same column for `ar-` runs without validating it:
     * `modules/tools/utilities` `86777275`, `check_manifest` lists `Alleles` as optional
       and checks no allele format;
     * `subworkflows/immuno` `7657759e`, `extract_alleles_from_manifest`, notes that it
       serves "non-human species".
   * So the refusal is RAFT's, in a command `raft run` does not call (2026-10-07
     measurement).
   * **Required:** a DLA branch in `_normalize_hla_alleles` that does two things:
     * it accepts the class I alleles a clone carries, one or more, under their IPD
       names;
     * it keeps the `*`, or the spelling MHCflurry receives is decided somewhere
       else.
   * **Mouse precedent:** RAFT `dfaf4153` (2026-08-06, "Several bug fixes to improve
     cryptic errors") added three things:
     * `MOUSE_ALLELE_PATTERN` and `MOUSE_PREFIX_PATTERN`;
     * `_normalize_mouse_alleles`, which accepts two or three alleles, one per locus;
     * a dispatch on the prefix before the human branch.

     The canine change is the same three parts for `DLA-`.
3. **No setting turns the binding-affinity row filter off.** Partly fixed; unchanged
   since the 2026-10-07 measurement.
   * Read at `modules/tools/lenstools` `deba200c`, `lenstools_annotate_pmhcs`:
     * fixed: the column is found by name, the header containing `mhcflurry` and ending
       in `aff`;
     * still present: `awk "$AWK_STRING"` keeps only rows below the threshold, and no
       value disables it.
   * `modules/workflows/lens` `93cf1d76`, lines 994 and 999: the next stages read
     `high_aff_annotated_pmhcs`, the filtered table. Seven more calls pass the same
     threshold (lines 1594 to 1664).
   * With the empty threshold in `lens.canine.config`, `AWK_STRING` ends in `< ` and
     `awk` fails. The process still fails rather than filters.
   * **Required:** a value that disables the filter, or later stages that read the full
     table.
   * **Mouse precedent: none.** `lens-mouse-fastqs` `04064b5d` filters at 500, as the
     human configuration does. The fork writes this change without a worked example.
4. **A canine value for each `species` parameter.** Still present.
   * Correction to the 2026-10-07 measurement: at `lens-human-fastqs` `08065535` there
     are **six** `species` parameters, not five. The sixth is
     `immuno$peps_and_alleles_to_antigen_stats_second_pass$species`.
   * Read at `modules/workflows/lens` `93cf1d76`:
     * the splice, CTA and high-confidence stages run only when the splice `species`
       matches a human pattern (lines 484, 701, 1264, 1325, 1383, 1450, 1657, 1668) or
       a human or mouse pattern (lines 576, 1136, 1360);
     * the match is a substring match (`=~`), so a canine value must contain none of
       `hs`, `Mm`, `mm10`, `human` or the other listed strings. `canis lupus
       familiaris` contains none of them.
   * **Mouse precedent:**
     * `lens-mouse-fastqs` `04064b5d` sets five of the six to mouse spellings (`mus
       musculus`, `Mus musculus`, `mouse`);
     * `lens.nf` adds the mouse pattern to three of the gates above.
     * The mouse configuration leaves `peps_and_alleles_to_antigen_stats_second_pass$species`
       as `human`. Why is answered below.
   * **The four modules and the sixth parameter, read 2026-10-08 (D-173).** Read from
     source through the GitLab API, not run: neither `raft` nor `nextflow` could be
     reached. On 2026-10-08 each `lens-v1.9.2` branch was still on the commit below.
     * **Commits read, all at `lens-v1.9.2`:** `subworkflows/somatic` `ddf1483f`,
       `subworkflows/seq_variation` `022aeae8`, `subworkflows/fusion` `3f0784a2`,
       `subworkflows/immuno` `7657759e`, `modules/workflows/lens` `93cf1d76`, and the
       tool modules that receive `species` from them: `gatk4` `3d841b80`, `varscan2`
       `a425839a`, `ref_utils` `af589417`, `starfusion` `84b972b1`, `blast` `02488fed`,
       `antigen.garnish` `a2487f66`. Configurations: `lens-mouse-fastqs` `04064b5d`
       (`lens.mouse.fastqs.config`) and `lens-human-fastqs` `08065535`
       (`lens.human.fastqs.config`).
     * **The strings tested** are the D-173 mirror of the mouse configuration:
       | Parameter (`lens.nf` line that passes it) | Mouse | Canine |
       | --- | --- | --- |
       | `somatic$alns_to_som_vars$species` (354) | `mus musculus` | `canis lupus familiaris` |
       | `seq_variation$make_phased_tumor_vars$species` (460) | `mus musculus` | `canis lupus familiaris` |
       | `splice$alns_to_splice_variants$species` (gates; 547, 586) | `mus musculus` | `canis lupus familiaris` |
       | `fusion$procd_fqs_to_fusions$species` (660) | `Mus musculus` | `Canis lupus familiaris` |
       | `immuno$peps_and_alleles_to_antigen_stats$species` (979, 1168) | `mouse` | `dog` |
       | `immuno$peps_and_alleles_to_antigen_stats_second_pass$species` (1008) | `human` | no mirror: see answer 1 |
     * **Every species test in this code is a Groovy `=~` find**, a substring match. I
       ran each pattern below on the three canine strings with Python's `re.search`,
       which finds the same match for these patterns. **None of the three strings matches
       any pattern.** The mouse strings match the mouse patterns, and `human` the human
       ones, as a control.
       * `[Hh]uman|hs|HS|[Hh]omo` and `[Mm]ouse|mm|MM|[Mm]us`: somatic, seq_variation,
         gatk4, varscan2;
       * `[Hh]uman|hg38|HG38|[Hh]omo sapiens|hs`: fusion, immuno, and the human gates of
         `lens.nf`;
       * the same plus `[Mm]ouse|mm10|mm39|GRCm39|[Mm]us musculus|Mm`: `lens.nf` lines
         576, 1136 and 1360.
       * `lupus` does not contain `mus`, and `familiaris` does not contain `mm`.
   * **Answer 1: the sixth parameter is not read in either reference configuration, and
     a canine value would change nothing at `lens-v1.9.2`.**
     * **The second pass runs only when its `antigen_tool` holds a letter** (`lens.nf`
       line 1001). Both the human (line 258) and the mouse (line 260) configurations set
       it to `''`, so `peps_and_alleles_to_antigen_stats_second_pass` is never called and
       its `species` is never read.
     * **If the second pass did run, `species` would reach antigen.garnish only.** In
       `peps_and_alleles_to_antigen_stats` (`immuno.nf` line 372), `species` is passed to
       `antigen_garnish_foreignness` (line 453) and `antigen_garnish_dissimilarity`
       (line 463), and to nothing else. Those run only when `antigen_tool` names them.
       They write `foreignness_score(db = '<species>')` or
       `dissimilarity_score(db = '<species>')` into an R script (`antigen.garnish.nf`
       lines 54, 111, 165, 215). Which `db` values antigen.garnish accepts I did not
       read: it is in the R package, not in these modules.
     * **Why mouse left it `human`: most likely it was copied unedited.** Blame on
       `lens.mouse.fastqs.config` shows the second-pass block added by `40770e46`
       (2026-05-11, "Updating config."). The block is identical, line for line, to the
       human configuration's (`08065535`, lines 257 to 262). The commit message gives no
       reason. This is an inference from the history, not a stated reason.
     * **For the canine configuration:** with the second pass off, the value is inert.
       D-173's mirror gives no canine spelling here, because mouse writes `human`. What
       to write in it is not mine to choose.
   * **Answer 2: what each module does with the canine strings.**
     * **somatic `ddf1483f`: rejects every canine string. A defect; the run fails.**
       * Accepts: a string matching `[Hh]uman|hs|HS|[Hh]omo` (sets `chrom_count = 25`)
         or `[Mm]ouse|mm|MM|[Mm]us` (sets 22). No `else` branch.
       * Where: `somatic.nf` lines 439 to 443, and the same `if` in the tools it calls,
         `gatk4.nf` lines 130 to 134 (`gatk_mutect2_matched`) and `varscan2.nf` lines 93
         to 97 (`varscan2_somatic_parallel`).
       * What happens to `canis lupus familiaris`: `chrom_count` is never assigned, and
         the next line that reads it fails. Those lines are `groupTuple(…, size:
         chrom_count)` at `gatk4.nf` 154 and 162, `somatic.nf` 445 and `varscan2.nf` 140
         and 180. They are reached when `som_var_caller` names `mutect2` (`somatic.nf`
         line 404) or `varscan2` (line 330). `lens.canine.config` names both. Strelka2
         does not read `species`.
       * The failure, inferred from Nextflow's legacy Groovy semantics and not run: a
         missing variable (`No such variable: chrom_count`) while Nextflow builds the
         workflow, before any task starts.
     * **seq_variation `022aeae8`: rejects every canine string. A defect; the run fails.**
       * Accepts the same two patterns, with the same 25 and 22 and no `else`
         (`seq_variation.nf` lines 229 to 233, `make_phased_tumor_vars`).
       * `chrom_count` is read at line 276, in the `whatshap` branch (line 255), which
         `lens.canine.config` selects. `make_phased_germline_vars` does not take
         `species`.
     * **A canine branch needs more than a spelling.** In both modules `chrom_count` must
       equal the number of contigs the stage scatters over: the lines of `chroms.list`,
       taken from the BED (`gatk4.nf`, `varscan2.nf`) or from the GTF
       (`seq_variation.nf` line 234; `ref_utils.nf` line 176). `groupTuple` with `size`
       emits only complete groups and, by Nextflow's documented default, drops an
       incomplete one without an error. So a wrong count loses variants silently. The
       count for the canine bundle depends on its BED and GTF, which are not imported.
       The counts the store's own GTF gives are in "The canine LENS bundle is not
       imported" below (146 for the GTF rule, 121 for the BED rule).
     * **fusion `3f0784a2`: accepts any string. Not a skip and not a failure.**
       * `fusion.nf` line 293, inside the `starfusion` branch: a string matching the
         human pattern runs `starfusion_hs`; **any other string runs `starfusion_mm`**.
         `Canis lupus familiaris` therefore runs the mouse process.
       * The two processes differ only in container label (`starfusion_container_hs` or
         `_mm`) and in `publishDir` (`_hs` publishes `*tsv` only; `_mm` publishes
         everything) (`starfusion.nf` lines 3 to 97). Which image `_mm` names is set
         outside the files read.
       * Whether the stage succeeds depends on the CTAT library in `fusion_ref`, not on
         the species string. The canine configuration has none (`NO_CANINE_BUILD`).
     * **immuno `7657759e`: `dog` runs, with one stage that fails unless a reference
       exists under that name.**
       * **First pass:** `dog` reaches antigen.garnish only (answer 1). The canine run is
         MHCflurry-only (decision 4), so it is not read there.
       * **HLA expression** (`immuno.nf` line 925) is gated on the **splice** `species`,
         passed at `lens.nf` line 547. `canis lupus familiaris` skips it, and `hla_ase`
         stays empty, as the comment at line 839 intends for non-human species.
       * **Agretopicity uses `dog` as a file name.** `lens.nf` line 1168 passes the
         first-pass `species` to `calculate_agretopicity`, which `lens.nf` runs without
         a gate. `blastp` (`immuno.nf` line 1181) runs `blastp -db ${species}.bdb` with
         `BLASTDB` set to `blastp_db_dir` (`blast.nf` lines 19 and 20). So `dog`
         requires a protein BLAST database named `dog.bdb` in that directory. Without
         it, blastp exits with an error and the stage fails. This is a reference fault,
         not a code defect: it names the file a canine build must provide (RAF-M05).
         The human and mouse configurations point `blastp_db_dir` at the antigen.garnish
         reference, which holds no canine database.
       * A binomial in this parameter would split at its spaces in the shell command, so
         blastp would fail on extra arguments. This is moot under D-173, which writes
         `dog` here.
     * **The splice, CTA and high-confidence gates in `lens.nf` `93cf1d76`: all skip.**
       `canis lupus familiaris` matches no pattern at lines 484, 576, 701, 1136, 1264,
       1325, 1360, 1383, 1450, 1657 and 1668. That is intended (D-173). At line 1136 the
       `else` branch builds the read-count channel without the splice counts, so the
       skip leaves nothing waiting.
   * **Where this stops.** somatic and seq_variation reject both canine strings, and so
     would any spelling outside the human and mouse patterns. As the item directs, I
     propose no third spelling. What these modules need is a canine branch whose
     chromosome count comes from the bundle (above). Choosing it is for a
     commissioning item.
   * **`lens.canine.config` names parameters that `lens.nf` `93cf1d76` does not read.**
     It was written on 2026-10-06 against the old fork point (`56e7a09d`). It sets
     `params.splice$alns_to_splice_variants$…` where `lens.nf` reads
     `params.lens$splice$…`. It sets `params.lens$immuno$calculate_agretopicity$peps_and_alleles_to_antigen_stats$species`,
     which `lens.nf` does not read. It has no `fusion$procd_fqs_to_fusions$species` and
     no second-pass block. Under D-173 nothing is written now. The rewrite against
     `lens-v1.9.2` should use the six names in the table above.
5. **Publish the STAR alignments.** Still present.
   * `modules/tools/star` `a8eb61e2`, `star_map`: the `samples/` `publishDir` is commented
     out (line 79). Only `*Log.final.out` goes to QC.
   * Newly read: `modules/tools/samtools` `fffe73b1`, `samtools_sort` and
     `samtools_index_process` have no `publishDir`. Neither does any line of
     `subworkflows/alignment` `e1231bb8` or `modules/workflows/lens` `93cf1d76`. So no
     process on the RNA alignment path publishes the BAM or its index.
   * **Mouse precedent: none.** The mouse configuration does not publish them either.

**Dropped:** the `raft check-manifest` `UnboundLocalError` without `Group`. It is fixed
at `f006cdba`: `groups` defaults to `['thedefaultgroup']`.

**Requirement 7 (2026-10-10): a canine run selects no viral detection stage.** Specified in
"Requirement 7: the canine copy gates the viral arm" below.

**Item 6 of 2026-10-06, the raw MHCflurry table, is published:**
`*.mhcflurry.version.csv`, a version line followed by the CSV. It needs no change of its
own. It holds no canine rows until requirement 1 is met.

## The allele check, re-pinned to lens-v1.9.2 (2026-10-07)

* **What changed:**
  * The default image is now the one `modules/tools/mhcflurry` `d44024bb` names,
    `spvensko/mhcflurry:2.1.1`. It is pinned by digest
    `sha256:958ab01e15c5648e8c4c8667ad483b6ec528122f6ffcef1a3e49bda95e9a279b`, which the
    registry returned on 2026-10-07 (pushed 2024-07-05).
  * The tool runs MHCflurry as the selected module version runs it:
    * for `lens-v1.9.2`, five input columns, `identifier,peptide,allele,n_flank,c_flank`,
      with the flanks empty, as `mhcflurry_make_input_file` writes them for a peptide
      without context, and `--no-throw`;
    * for `fork-point`, three columns and no `--no-throw`, as before.
  * `allele_representation.tsv` gains a column, `survives_lens_v1_9_2_module_filter`,
    beside the fork-point filter column. Both columns are written in every check.
  * Each check now records `version`, `module` and the SHA-256 of the version file.
    It also compares the `mhcflurry` version in `versions.tsv` with the expected one
    (`mhcflurry_version_matches`).
    * The version comparison is there because of how the image was built. It installs
      MHCflurry with `pip install -e` from a source checkout (its build history), so
      the tag `2.1.1` alone does not prove the version.
* **Unchanged:**
  * the six spellings;
  * the method: normalized name, support, pseudosequence, calibration, filter survival,
    then one prediction per spelling;
  * the model pins;
  * the refusal to start until `ALLELE_CHECK_PEPTIDES` and `ALLELE_CHECK_OUT_ROOT` are
    filled.
* **No second model build was imported.** MHCflurry 2.1.1 uses the same weights as the
  2.0.6 configuration:
  * the 2.1.1 sdist (PyPI, SHA-256 `5907a489…131ff8`) lists
    `models_class1_presentation.20200611` as its default presentation download
    (`downloads.yml`, current release `2.2.0`);
  * `lens-v1.9.2-general_refs.py` at `lens-human-refs` `6c3f28a3` downloads that
    archive;
  * so `models/mhc_model/mhcflurry-20200611` serves both versions.
* **The 2.0.6 configuration is kept, as `versions/fork-point.env`.** It costs one file of
  three settings, and it lets a result be compared across the two versions on the same
  peptides and models.
  * `run_allele_check.sh` with no argument runs `lens-v1.9.2`.
  * `run_allele_check.sh fork-point` runs 2.0.6.
  * Each check's directory is named `<UTC start>_<version>`.
* **What can already be said without running anything:** all six spellings fail the
  `lens-v1.9.2` filter, because each contains `DLA-`. The check still predicts each
  spelling directly. That shows what MHCflurry 2.1.1 does with the allele once the
  filter is fixed.
* **Tested here:**
  * The tool's 19 tests pass in this image, using a fake MHCflurry. Six of them are new:
    the dash filter, both input layouts, `--no-throw`, and refusal of an unknown
    version.
  * `run_allele_check.sh` was run three times unconfigured. With no argument and with
    `fork-point` it refused, exit 2. With an unknown version it refused and listed
    the two known ones.
  * It was run end to end, both versions, on a temporary copy that held filled paths,
    the store's model build and a stand-in `apptainer`:
    * the model pins verified;
    * each version's image, module and expected version reached the record;
    * a version mismatch was reported as `FALSE`.
  * Nothing ran in an MHCflurry image: `apptainer` is not reachable from this container.

## The allele check is configured (2026-10-07)

* **All three inputs are filled in `allele_check.env`.**
  * `ALLELE_CHECK_PEPTIDES`: the Hess project's artifact `A016_allele_check_peptides`,
    `allele_check_peptides.txt`, under the project's `workspace/artifacts/`.
    * The file is pinned by its SHA-256 in a new setting, `ALLELE_CHECK_PEPTIDES_SHA256`
      (`fc453377…efa216`). The script refuses to start if the file differs, and records
      `peptides_sha256_verified`.
    * Read here through the project's read-only bind: the SHA-256 matched; 1,000 lines;
      every line nine residues of the 20 standard amino acids; sorted; no duplicates.
  * `MHCFLURRY_MODELS_DIR`: unchanged, the store's `mhcflurry-20200611` build.
  * `ALLELE_CHECK_OUT_ROOT`: `<project>/raft/allele_checks`, the user's decision.
* **The script now creates `allele_checks/` on its first launch,** and only that level.
  * If `<project>/raft` does not exist, it refuses, so a mistyped path cannot create a
    directory tree.
  * Each check still writes `allele_checks/<UTC start time>_<version>/`. The version
    suffix is the one decision D-151's re-pinning added.
  * Nothing was created on the host from here. `<project>/raft` is not bound into this
    container.
* **An allele check shares the directory, but it is not a workflow run.** `<project>/raft`
  was established (D-140) as the run directory, the one that holds `outputs/`.
  * Of the RAFT `v1.5.2` commands that change files in a project, none deletes an
    unknown directory:
    * `run-workflow` deletes only `outputs/`;
    * `load-project` replaces only `inputs/` and `workflow/`;
    * `package-project` checksums `outputs/`, `inputs/`, `references/` and `workflow/`,
      and does not package `allele_checks/`.
  * `rename-project` rewrites the project id in every regular file under the project
    except `.git/` and `work/` (`_iter_renamable_project_files`). A check's directory is
    read-only, so a rename would fail on it rather than change a record. This applies
    only if `<project>/raft` is itself the RAFT project directory.
  * I do not propose a sibling directory. Moving the check elsewhere would need a new
    read-only bind into the Hess analysis agent, and the rename case above is the only
    interaction found.
* **Tested here:**
  * `tests/test_run_allele_check.py` is new: 5 tests that run the script on a temporary
    copy with a stand-in `apptainer`. They cover the root being created, an existing root,
    a wrong peptide checksum, a missing parent and an empty setting.
  * All 30 tests in `tests/` pass in this image.
  * The configured script, run here, refuses with exit 2, because the host path of the
    peptide file is not bound at that path in this container. On the host it is.

## Three questions on reproducing a canine run through RAFT (2026-10-07)

Read on 2026-10-07 at RAFT tag `v1.5.2` (`f006cdba`): `src/raft/project.py`,
`modules.py`, `workflow.py`, `ots.py`, `utils.py`, and `docs/source/reproducibility.rst`
and `rftpkg.rst`. Also read at tag `lens-v1.9.2`: `modules/tools/mhcflurry` `mhcflurry.nf`,
`subworkflows/immuno` `immuno.nf`, `modules/workflows/lens` `lens.nf`, and
`lenstools` `src/pep_utils.py`. Nothing was installed or run, and nothing was saved
outside `/tmp`.

The user decided (D-153) that nothing is built beside RAFT. So the provenance launcher of
decision 7 is not built. Its specification now serves as the list of what a run must
record and RAFT does not.

### 1. How a run is packaged and reloaded, and what the package leaves out

* **The user's position holds for the Nextflow module code.** The stock 1.5.2 wheel plus
  a package from `package-project` restores the `.nf` and `.config` code a run used.
  Three conditions apply:
  * The package must be made without `--no-git`. With `--no-git`, every dot-file in
    `workflow/` is left out, including each module's `.git/`.
  * It is restored with `raft load-project --rftpkg`, then run with `raft run-workflow`.
    Neither command clones or pulls a module. Rebuilding the project from
    `snapshot.raft` would clone again by branch name, and a branch can move.
  * It is run without `--nextflow-version`. RAFT 1.5.2 then sets `NXF_VER=26.04.6`
    (`RAFT_REQUIRED_NEXTFLOW_VERSION`).
* **How a package is made** (`package_project`):
  * a copy of `workflow/` (`main.nf`, `nextflow.config`, `mounts.config`, every module
    under `workflow/modules/` with its `.git/`);
  * the files under `inputs/metadata/` that are not symbolic links;
  * `snapshot.raft` from `.raft/auto.raft`, and the raw copy;
  * `raft_version` and `run_changelog`;
  * `checksums`: a JSON of MD5 sums over `outputs/`, `inputs/`, `references/` and
    `workflow/`, following symbolic links. Files whose names start with a dot are not
    listed.
* **How a package is loaded** (`load_project`): RAFT creates a new project, extracts the
  package into `.raft/`, replaces `inputs/` and `workflow/` with the packaged copies, keeps
  the destination's `mounts.config`, and rewrites the project id in `snapshot.raft` and
  `checksums`.
* **What the package leaves out:**

  | Left out | Effect on a rerun | Whose gap |
  | --- | --- | --- |
  | `outputs/` | Only MD5 sums are kept. `reproducibility.rst` says a package captures `outputs/`; `rftpkg.rst` and the code say it does not. | RAFT's documentation, upstream |
  | FASTQs and any input that is a symbolic link | Only MD5 sums are kept. The destination must supply the same files. | by design (`rftpkg.rst`, "Limitations") |
  | References | Only MD5 sums are kept. | by design |
  | Checksum verification on load | `load-project` copies `checksums` and never compares it with the files. A changed FASTQ or reference goes unnoticed. | RAFT's, upstream |
  | Container digests | `nextflow.config` names each image by tag. A tag can be pushed again, so the same package can run different tool code. | RAFT's, upstream |
  | The tools' own code | The module repositories hold the `.nf` wrappers. `lenstools`, MHCflurry and the other tools are inside the images, so they are pinned only as well as the image tag. | follows from the digest gap |
  | A record of module commits | Each commit can be read from `workflow/modules/<m>/.git`, but no file names them. `auto.raft` names branches. | RAFT's, upstream |
  | The Nextflow version a run used | RAFT sets it at run time, and `run_changelog` does not list it. Java's version is not recorded either. | RAFT's, upstream |
  | `work/` | Task scripts (`.command.sh`), cached-task history, and the targets of the links in `outputs/`. Excluded on purpose. | by design |
  | Profile, executor, `.raft.cfg` | Documented as not captured ("Limits worth knowing"). | by design |
  | Which run produced `outputs/` | A package is a snapshot of the project at packaging time, with no run identity. `run-workflow` deletes `outputs/` before every run. | RAFT's, upstream |

* **RAF-Q02 is therefore still not met by RAFT alone.** The parameters and module code are
  met. The container digests, the module commits (as a record), the Nextflow version and
  the verification of input checksums are not. Each row marked "upstream" is a candidate
  issue for RAFT.

### 2. The least the lab must host to get the canine modules into a run

**Superseded on 2026-10-09 by "The route of record" (D-187).** All 95 modules come from the
release through `.raft.cfg`, and the project is assembled by `raft run --setup-only`, not by
the commands below.

* **One Git repository for each module the lab changes, and nothing else.** For the
  MHCflurry requirement alone, that is one repository: `mhcflurry`.
* **How RAFT finds it** (`load_module`, `_get_module_repo_candidates`):
  * RAFT tries the repository roots in order: the `--repo` given to `load-module`, then
    `.raft.cfg`'s `nextflow_repos.nextflow_modules`, then the two gitlab.com groups.
  * Under each root it tries `<root>/<subgroup>/<module>` for each subgroup: `tools`,
    `Projects`, `Datasets`, `workflows`, `subworkflows`, `dataset-prep`.
  * It clones the first path that has the requested branch.
  * **A module already in `workflow/modules/` is skipped**, both by `load-module` and by
    the dependency walk (`recurs_load_modules`).
* **So the lab hosts `<root>/tools/mhcflurry`** inside the read-only workflows release
  (RAF-U11). It holds a branch at the canine commit. Naming the branch after that commit
  means the name cannot move in a read-only release.
* **The run is assembled by hand.** `raft run` needs a canine configuration repository
  found through the GitLab API (`_clone_ots_repo`), and none exists. In order:
  1. `raft init-project`
  2. `raft load-module -m mhcflurry --repo <root> --branches <canine branch>`
  3. `raft load-module -m lens --branches lens-v1.9.2`. The walk skips `mhcflurry`,
     because it is already loaded, and clones the other 94 modules from gitlab.com.
  4. `raft load-metadata`, `raft load-reference`, then `raft run-workflow`.
* **A risk in step 2.** RAFT does not stop when a path exists but lacks the branch. It
  goes on to the next root. If the lab's branch name is mistyped, RAFT clones upstream's
  `mhcflurry` and reports success.
  * Upstream would need to report a missing branch at a configured root as an error.
  * Until then, `workflow/modules/mhcflurry/.git` shows where the module came from and
    at which commit. The package keeps it.
* **Not verified by running:**
  * that GitPython clones from a local, read-only path as it does from a URL;
  * the exact flags each command needs.

  Both are for the user's first assembly on the host.
* **What a package then captures:** the canine `mhcflurry` code and its `.git/`, under
  `workflow/modules/`. This answers question 1's condition: the canine changes are in the
  package only because they were in `workflow/modules/` when it was made.
* **`lens.canine.config` is not rewritten yet.** The Hess project's `docs/DECISIONS.md`
  does not record the `lens-v1.9.2` table yet; it was read here on 2026-10-07.

### 3. Can the whole-line filter remove clone 9-15's rows once `DLA-` is allowed through?

* **No, not through the patient name.** The name `9-15` never appears in a line the
  filter reads.
* **What one line holds.** `mhcflurry_make_input_file` writes
  `identifier,peptide,allele,n_flank,c_flank`. `mhcflurry_predict` filters that file.
  * `identifier` is the first word of the FASTA header, with `:` changed to `_`. In
    `lenstools` `pep_utils.py`, each arm that reaches this stage writes that word as the
    first 15 hexadecimal characters of an MD5 sum: SNV, indel, fusion, ERV, CTA/self and
    virus. That word has no `-`.
  * `peptide` passes only if it is made of the 20 standard amino acids.
  * `allele` comes from `user_provided_alleles_to_std_mhc_alleles`. It writes only the
    manifest's `Alleles` values, cut to two fields. The patient name is in the file's name,
    not its contents. `DLA-88*508:01` stays as it is.
  * `n_flank` and `c_flank` are substrings of the `pep_context` sequence, or empty.
  * The patient and run names appear only in file names and the task tag.
* **What would change this answer:**
  * An allele name with a `-` beyond its protected prefix. No DLA-88 name has one.
  * A peptide FASTA from an arm that does not use `lenstools`' headers. The splice arm
    (NeoSplice) was not read. `lens.nf` gates it on a human `species`, so a canine run
    does not reach it.
  * A `lenstools` image that differs from the source. The images do not record their
    commit (see "The table").
* **The filter remains a defect.** It still deletes rows silently, and a non-standard
  identifier or allele could still trigger it. Requirement 1 stands as written: let `DLA-`
  through, and make the process fail when it removes a row.

## The model check refused a correct directory on the host (2026-10-08)

* **What happened.** The user ran `run_allele_check.sh` on the host on 2026-10-08. It
  refused the model directory, although all seven pinned files were correct.
  * The check piped `MHCFLURRY_MODEL_PINS` into `sha256sum --check --quiet --strict`. The
    pin block's first and last lines are empty.
  * The host's GNU `sha256sum` counts those lines as improperly formatted, and `--strict`
    makes that an error. This image's `sha256sum` (uutils coreutils; 0.8.0 then, 0.10.0 on
    2026-10-08) ignores them. So the check passed where I wrote it and failed where it runs.
  * The tests did not catch it: their pin block had the same empty lines, and they ran
    with this image's `sha256sum`.
* **The fix was made on the user's instruction (D-163), and I accept it.**
  * The script hashes each pinned file with `sha256sum FILE` and compares, as it already
    did for the peptide file. That form means the same in both implementations.
  * It names the file and both checksums on a mismatch, names a missing file, and refuses
    a pin block that names no file, which `--check` also refused.
  * The model directory, its path and the six allele spellings are unchanged (D-146).
* **Tests added here** (`tests/test_run_allele_check.py`, now 9 tests):
  * a stand-in `sha256sum`, first on PATH, that accepts only file operands and refuses any
    option, so the script cannot again rely on a form the two implementations differ on;
  * a pin block with empty first and last lines is accepted and recorded as verified;
  * a changed file, a missing file and an empty pin block are each refused, with nothing
    created.
  * Run against the script before the fix, 6 of the 9 fail. All 35 tests in `tests/` pass
    against the fixed script.
* **No record holds the script's checksum statically.** `record.tsv` computes it at run
  time, so there was nothing to re-pin.
* **The same sweep over my other tools:**
  * `tools/mhcflurry_allele_check.py` runs inside the MHCflurry images, not in this
    image's Python 3.14. Their configurations, read from Docker Hub on 2026-10-08 by the
    pinned digests, install Miniconda `py39_4.12.0` (2.0.6) and `py310_23.3.1-0` (2.1.1).
    Its standard-library calls all exist in 3.9. A new test parses it as Python 3.9.
  * `tools/gtf_seqregion_check.py` runs in this image, on reference files bound into it.
    Its environment is where it was tested.
  * The rest of `run_allele_check.sh` uses `cut`, `wc`, `sort -z`, `find -print0`,
    `xargs -0`, `date -u`, `chmod -R` and `awk -F'\t'` in forms GNU and uutils (and gawk
    and mawk) document alike. None of that part has run on the host yet: the host run of
    2026-10-08 stopped at the model check.
  * Each tool now says in its header where it runs.
* **The check is not shown to work until it passes on the host.** That is the user's next
  run of the one command. This is the third time an environment difference reached the
  host: the missing `--bind`, the absent `bzip2` (D-158), and this `sha256sum`.

## The development clone, prepared (2026-10-08)

The development clone of D-167 does not exist yet. Creating it is the user's act. This
section prepares it: a host script, a proposed bind and a proposed location. Nothing was
cloned, and no bind, path or job-system file was changed.

### The host script clones and records in one action

* **One command, naming a directory that does not exist yet:**
  `bash <setup>/projects/Hess_DH82_Neoantigen_2026/dev_clone/create_dev_clone.sh DIR`
* **What it reads:**
  * the fork-point table, refused unless its SHA-256 is
    `3ce1009c7d805aa5e88c4b27ca9c4bb62d0a4ff6d19242a499d730705eeeca5a`
    (`dev_clone.env`);
  * `repositories.tsv`: each repository to clone, as the table's `repository` column
    (superseded the same day: the list is now generated from the table; see "The
    development clone holds the whole fork point")
    names it, with the reason it is needed. Each must have exactly one row in the table,
    and that row's ref must be a tag.
* **What it does, for each repository:**
  * it clones `https://gitlab.com/reproducible-analyses-framework-and-tools/<repository>.git`
    (corrected the same day: the table's names already include the group, so this URL
    named the group twice; see "The development clone holds the whole fork point")
    into `DIR/<repository>` with `--no-checkout`;
  * it checks out the table's commit, detached.
* **What it verifies, refusing on any failure:**
  * HEAD is the table's commit;
  * the tag the table names resolves to that commit;
  * the working tree is clean.
  * The remote branch with the tag's name is recorded and not required. A moved branch
    does not change what was checked out.
* **What it writes:** `DIR/README.md`, holding what `download-provenance` requires:
  * the group URL and the table's name and SHA-256;
  * each repository's reason;
  * the start and end time, host, user, `git` version and the script's own SHA-256;
  * the commands exactly as run, relative to `DIR`, so they work again from inside it;
  * for each repository: the tag, commit, commit date, tree hash, number of tracked files,
    and where the branch was.
* **`DIR` never exists without its record.** The work happens in `DIR.incomplete`. That
  directory is renamed to `DIR` only after every repository passes and `README.md` is
  written. After a failure it is left for inspection, and the next run refuses to start
  until the user removes it.
* **Written for the host (D-163).**
  * It needs bash 4.4 or later.
  * `sha256sum` is called only as `sha256sum FILE`, and only the digest field is read.
  * It also uses `cut -d`, `wc -l`, `date -u +FORMAT`, `uname -n`, `awk -F'\t'`, and
    `mv` within one parent directory. GNU and uutils coreutils document these the same
    way.
  * Its `git` subcommands have all existed since git 1.8.5.
  * The script's header says all of this.
* **Tested here and not run on the host.**
  * `tests/test_create_dev_clone.py` has 14 tests. They use local bare repositories in
    place of the GitLab group, and a stand-in `sha256sum` that refuses every option.
  * They cover:
    * a successful clone;
    * the record's content;
    * rerunning the recorded commands, which reach the same commits;
    * a moved branch, which is recorded;
    * ten refusals. Two of them happen after cloning: a tag that is not at the table's
      commit, and a clone that fails.
  * All 49 tests in `tests/` pass in the image (2026-10-08).
  * The script is shown to work only by a host run, and it cannot run until
    `repositories.tsv` names a repository.

### The table does not name its host, and the item does not name its repositories

* **The table gives the ref, ref kind and full commit for every row.** That is all a clone
  needs except the host and the group.
  * The table's `repository` column is a path inside a group. The group comes from this
    document's measurement of 2026-10-07: `gitlab.com/reproducible-analyses-framework-and-tools`,
    read with the GitLab API and `git ls-remote`. It is written in `dev_clone.env`, and
    `README.md` records it. It was not taken from a default branch.
* **Which repositories to clone is not settled.**
  * The item asks for "the two public repositories" and names neither.
  * The five requirements, as read above, change code in about ten repositories:
    * requirement 1: `modules/tools/mhcflurry`, plus `subworkflows/immuno` if the
      allele spelling is rewritten (the reverse mapping, line 592);
    * requirement 2: `raft` (`src/raft/manifest.py`). D-152 says RAFT's code is not
      forked, and RAFT reaches a run as the PyPI wheel, so a clone of it would not
      reach a run;
    * requirement 3: `modules/tools/lenstools` or `modules/workflows/lens`, depending on
      what D-172 asks for;
    * requirement 4: `subworkflows/somatic`, `subworkflows/seq_variation`,
      `modules/tools/gatk4`, `modules/tools/varscan2`, and the canine configuration, whose
      base repository is `workflow-configs/lens/lens-human/lens-human-fastqs` or the mouse
      one;
    * requirement 5: `modules/tools/star`, and `modules/tools/samtools` for the index.
  * `repositories.tsv` is left with its header only. The script refuses to start until it
    names the repositories, each with the requirement it serves. Listing them is a row
    each.

### The bind, proposed

* **Host path:** `/proj/bgvincentlab/users/dbortone/agent_resources/workflows/repo`.
* **Container path:** `/workflows_repo`.
  * `/workflows` stays reserved for the pinned release, which is read-only.
  * Nothing a run reads names a path in the clone, so the clone does not need its host
    path inside the container, as the data locations do.
* **Mode:** read-write, `optional: true`, and no `prepare`.
  * The session starts, and says the clone is absent, until the user has created it.
  * The user places `.allow_agent_work` in it by hand, as for `/references`. Write
    permission is then granted by a deliberate act and taken back by removing one file.
* **`agents.yaml`, `raft` role:**
  * add a `workflows` path in `site.yaml`:
    `/proj/bgvincentlab/users/dbortone/agent_resources/workflows`;
  * add the bind `{src: "{workflows}/repo", dst: /workflows_repo, mode: rw, optional: true}`,
    with a comment: the development clone of D-167, this agent's alone; no other role
    binds it, and a run binds only `versions/<tag>`;
  * change the comment "No /workflows bind yet" so that it says the development side is
    bound and the release is not, because none exists yet.
* **`README.md`, "Binds" table:** a row for `/workflows_repo`: "the development clone of
  the canine LENS (D-167): authored here, never bound by a run", read-write. "What it
  owns" no longer says the clone has no host path.
* **`DSB_README.md`:**
  * a "development clone" row in the host-path table;
  * in the interactive command,
    `WORKFLOWS_REPO=$RESOURCES/workflows/repo` and
    `[ -d "$WORKFLOWS_REPO" ] && OPT+=(--bind "$WORKFLOWS_REPO:/workflows_repo:rw")`,
    beside the reference-root line. That matches the role's `optional: true`.

### Where the clone sits, proposed

**Not adopted (2026-10-12).** The clone goes in
`/proj/bgvincentlab/users/dbortone/workflows_dev/repo`, under the `workflows_dev` bind that
already exists. The proposal below is kept as a tidy for whenever the next job-system
release is cut; nothing waits for it.

* **`/proj/bgvincentlab/users/dbortone/agent_resources/workflows/repo`**, so the user runs
  `create_dev_clone.sh` with that path, after creating `.../agent_resources/workflows/`.
* **Why there:**
  * D-167 makes the development side and the released side one resource, the `workflows/`
    release of D-109: `repo/` for development and `versions/<tag>/` for what a run binds.
  * `agent_resources/` already holds the lab's other versioned resources in the same form:
    `skills/repo`, `jobs/repo` with `jobs/versions/`, `images/versions/`,
    `contracts/versions/`. A release cut from `repo/` then lands beside it in
    `versions/<tag>/`.
* **Not the reference root.** A workflows release names the builds it uses and does not
  hold them (RAF-U08).
* **Not this agent's setup directory.** A clone there would need no new bind, but it would
  put the lab's code inside one agent's Git repository and session state. The user cuts
  releases from it, so it belongs with the other shared resources.
* **Not the Hess project.** The canine copy serves every canine project, and a project's
  workspace is read-only to this agent.
* **Layout inside `repo/`:** each repository at its group path, for example
  `repo/modules/tools/mhcflurry`. That is the `<root>/<subgroup>/<module>` form RAFT looks
  for (question 2 of "Three questions"), so a release cut from `repo/modules` can be named
  as `.raft.cfg`'s `nextflow_repos.nextflow_modules`. Whether RAFT clones from a local path
  is still unverified (same question).

## The development clone holds the whole fork point (2026-10-08)

The Meta-Agent's item of 2026-10-08 settled which repositories the clone holds: every row
of the fork-point table, at the table's commit. Nothing was cloned. The script has **not
been run on the host**; the user runs its first pass (D-163).

### `repositories.tsv` is generated from the table

* **One command writes it:** `bash create_dev_clone.sh --list > repositories.tsv`.
  * It checks the table's SHA-256 against `dev_clone.env` first, as a clone does.
  * It prints one row per table row, in the table's order. The `why` column is the row's
    `role` and its `how_a_run_reaches_it`, as the table gives them.
  * The committed list has 99 rows, SHA-256
    `1393c9a1f82186f540ac96329cb808dda88da14ed98e4dd9883ab705473a503a`.
* **A clone refuses a list that is not that output**, byte for byte. A row added,
  dropped, reordered or with an edited reason is refused, with the command that
  regenerates it.
* **The earlier refusals are unchanged:** the table's checksum, exactly one table row per
  repository, a tag as the ref, a full commit hash, `DIR.incomplete` until everything
  passes, and `README.md` written in the same run.

### A defect fixed: the clone URL named the group twice

* **The table's `repository` column includes the group**, for example
  `reproducible-analyses-framework-and-tools/modules/tools/mhcflurry`. The earlier
  `dev_clone.env` described it as a path inside the group.
* **So the script, unchanged, would have failed on the host.** It cloned
  `${GITLAB_GROUP_URL}/<repository>.git`, which names the group twice, and it would have
  put each repository under an extra `reproducible-analyses-framework-and-tools/`
  directory, outside the accepted layout.
  * The tests did not catch it because their two-row table used names without a group.
* **Now:** `dev_clone.env` sets `GITLAB_URL="https://gitlab.com"` and
  `GITLAB_GROUP="reproducible-analyses-framework-and-tools"`.
  * Each repository is cloned from `${GITLAB_URL}/<repository>.git` into its path inside
    the group: `DIR/modules/tools/mhcflurry`, `DIR/raft`, `DIR/lenstools`.
  * A repository outside the group is refused.
  * The tests now use names with the group, as the real table has.
* **Tests:** `tests/test_create_dev_clone.py` has 20 tests, 6 of them new.
  * One reads the real table and the committed list and checks that the list is the
    table's `--list` output.
  * All 55 tests in `tests/` pass in the image (2026-10-08).
* **Script SHA-256:** `e9f0cb9631f3a36c025c3d4871fae63541209cd70f9489da50e12cc81c90a134`.

### Every row is a Git repository at its tag

* **Checked with `git ls-remote` on 2026-10-08, without cloning:** for all 99 rows, the
  table's tag exists at `gitlab.com/<repository>`. Each tag, peeled to its commit, is the
  table's commit.
* **The `raft` row is a Git repository too.** It names `raft` tag `v1.5.2` at `f006cdba`,
  the source the PyPI wheel was built from. The item expected this row to be the wheel,
  which is not a Git repository. The wheel is named only in the row's
  `how_a_run_reaches_it` column.
  * So the item's "report and stop" condition is not met by any row, and the list holds
    all 99.
  * A change made in the clone's `raft/` does not reach a run: a run gets RAFT from the
    wheel (D-152). The same holds for `lenstools/` (a run gets its images) and
    `workflow-configs/lens/lens-human/lens-human-refs/` (fetched by URL, not run for dog).
    They are in the clone because the clone is the whole pinned fork.

### Whether the full set changes how RAFT finds modules: not by the layout, unverified by a run

* **The modules sit where RAFT looks:** `DIR/modules/{tools,subworkflows,workflows}/<name>`.
  A release cut from the clone would name its `modules/` directory as `.raft.cfg`'s
  `nextflow_repos.nextflow_modules`.
* **The four other repositories sit outside `modules/`** (`raft/`, `lenstools/`,
  `workflow-configs/…`), so RAFT's module search does not reach them.
* **One difference from gitlab.com.** RAFT tries `modules/tools/<name>` first for a
  subworkflow. GitLab redirects that path to `modules/subworkflows/<name>`. A local
  directory has no redirect, so that first attempt fails, and RAFT tries the next
  subgroup ("Which repositories a run pulls"). This is read from RAFT's code, not run.
* **Still unverified:** that RAFT clones from a local path at all (question 2 of "Three
  questions").

## The canine LENS bundle is not built (2026-10-09)

The user decided on 2026-10-09 to build the bundle from the store's two ROS_Cfam_1.0 builds
(D-182). The Meta-Agent's item of that date asked for it as
`canis_lupus_familiaris/ROS_Cfam_1.0/lens_bundle/ensembl-116-107-1/`. **It is not built.
Nothing was written under `lens_bundle/`.**

**Built and imported on 2026-10-12:** see "The canine LENS bundle is in the store".

### What the bundle is to be, as decided

* **Parents:** genome `ROS_Cfam_1.0/genome/ensembl-116`, annotation
  `ROS_Cfam_1.0/annotation/ensembl-107`. This is the pairing of decision 1. The Hess VCF was
  verified against the release-116 genome.
* **Name:** source `ensembl-116-107`, version `1`. The user chose this name over `lab-1`
  because it names both parent releases.
* **Contents:**
  * the uncompressed release-107 GTF, copied into the bundle, so `chrom_count` is computed
    from the bundle itself (D-175);
  * the exome BED and its 50 bp flank, selecting `transcript_biotype "protein_coding"`;
  * the snpEff database, built from the 107 GTF and the 116 FASTA;
  * **added 2026-10-12 (D-210):** the readable proteome. It is the release-107 `pep.all`
    from the store, decompressed and with its headers rewritten into the GENCODE order
    lenstools reads. That makes the proteome build `ROS_Cfam_1.0/proteome/ensembl-107` a third
    parent. See "The canine bundle carries the readable proteome" below.
* **Not copied:** the ~2.4 GB genome FASTA. `BUILD.yaml` and the configuration name it at
  its store path.
* **Not part of it (D-175):** a CTAT library (fusion dropped) and `dog.bdb` (agretopicity
  skipped). No Mutect2 resources and no aligner indices.

### Why it stopped: the two tools cannot be reached

* **The software a run uses, read at `lens-v1.9.2`:** the run modules and the upstream
  mouse script name the same images.
  * `bedtools merge`: `quay.io/biocontainers/bedtools:2.31.1--h13024bc_3` (module
    `bedtools` `19a313fd`, `bedtools.config`).
  * `snpEff build -gtf22 -noCheckCds -noCheckProtein`:
    `quay.io/biocontainers/snpeff:5.4.0a--hdfd78af_0` (module `snpeff` `3f7ba987`,
    `snpeff.config`).
  * The mouse script is `lens-mouse-refs` `ca871aab`, `lens-v1.9.2-mouse_refs.py`,
    functions `download_exome_bed` and `download_snpeff_reference`.
* **Neither image can be run from this agent.** The image has no `bedtools`, `snpEff`,
  `java`, `apptainer` or `singularity`. The `raft` role's only job kind is `agent_session`,
  which runs in that same image, and a job cannot name another image.
* **The item said to stop in that case**, and not to install or substitute anything. The
  outbox item of 2026-10-09 proposes two ways to unblock it: a job kind that runs these
  images, or a host script the user runs.
* **No partial build was made.** A build is immutable. A directory holding only the GTF
  would take the name `ensembl-116-107-1` away from the complete bundle.
* **One fact the build must respect:** the `snpeff` module runs
  `snpEff ann ... -c ${ref}/snpEff.config`, so the bundle's database directory must hold
  its own `snpEff.config`, as the mouse script writes it.

### The store now accepts a build with two parents

* **`BUILD.yaml` may carry `parents: [{path, sha256}, ...]`.** `parent` stays valid for a
  single parent. A record carrying both is refused, as is an empty, non-list or
  checksum-less `parents`.
* **The index's `parent` column joins the parents' paths with `;`**, in order. The column
  set is unchanged.
* **Pinned in `/references/bin/test_build_index.py`.** Its 8 new expectations were run
  first, and 6 failed against the old generator. All 21 checks now pass, and
  `index.tsv --check` still matches the store's 10 builds.
* **`/references/README.md`** now says that a build assembled from several parents names
  the parent releases as its source and carries a lab counter as its version.

### Canine Mutect2 resources: what exists, and nothing imported

Looked for on 2026-10-09. Which arms need these is not mine to decide (RAF-B04).

* **How the pinned module uses them.** `gatk_mutect2_matched_by_chr` (`gatk4`, line 89)
  drops `-pon` and `--germline-resource` when it is given a `dummy_file`. So a matched
  tumor and normal run does not require either resource. `gatk_base_recalibrator` passes
  `--known-sites` with no such fallback.
* **Germline allele-frequency resource (gnomAD's role): no ROS_Cfam_1.0 file found.**
  * Ensembl's `release-116/variation/vcf/canis_lupus_familiaris/canis_lupus_familiaris.vcf.gz`
    (525,265,939 bytes) is on ROS_Cfam_1.0. Its header has no `AF` field. It holds only
    source flags (`dbSNP_151` remapped, `EVA_8`) and `TSA`. Mutect2 reads the frequency
    from `AF`, so this file cannot be its germline resource as it stands.
  * The Dog10K catalog (1,929 canids) is published as a VCF on UU_Cfam_GSD_1.0
    (CanFam4), not ROS_Cfam_1.0. I did not read whether it carries `AF`. Using it would need
    a liftover, which is a decision for whoever asks for it.
* **Panel of normals: none found published for dog.** It would be made from normal samples
  with GATK `CreateSomaticPanelOfNormals`.
* **dbSNP / known sites: the Ensembl VCF above fits that role.** It holds dbSNP 151
  remapped to ROS_Cfam_1.0 plus EVA. It is the candidate if base recalibration runs. It was
  not imported, because no request named it (RAF-M07).

### The contig counts `chrom_count` would read

The count is computed at run time from the bundle (D-175). No bundle exists, so these
counts come from the store's release-107 GTF
(`Canis_lupus_familiaris.ROS_Cfam_1.0.107.gtf.gz`, SHA-256 `ce3a0ecf…46bd5`). Each uses
the rule the module itself applies, read at the fork point. **They hold for a bundle only
if its GTF is this file unchanged, and its BED is derived from it as described below.**

| Stage | Module and rule | File it reads | Count |
| --- | --- | --- | --- |
| Phasing (`whatshap`) | `seq_variation` `022aeae8` line 234 calls `extract_chroms_from_gff` (`ref_utils` `af589417`): `cut -f 1 GTF \| grep -v ^# \| sort \| uniq` | the GTF | **146** |
| Mutect2 and VarScan2 | `gatk4` `3d841b80` line 135 and `varscan2` `a425839a` line 98 call `extract_chroms_from_bed`: `cut -f 1 BED \| sort \| uniq` | the exome BED | **121**, with Ensembl's attribute (below) |

* **146:** chromosomes 1 to 38, X and Y, and 106 unplaced scaffolds. The release-107 GTF
  has no `MT` records. This is the same 146 as decision 1's sequence-region check.
* **121:** the contigs that hold a protein-coding exon. These are chromosomes 1 to 38 and
  X, and 82 scaffolds. Y has none. The 50 bp flank does not change the contig set.
* **The upstream BED recipe gives 0 on this GTF.** The mouse script selects
  `transcript_type "protein_coding"`, which is GENCODE's attribute name. Ensembl's GTF
  writes `transcript_biotype`, and no line of the release-107 GTF contains
  `transcript_type "protein_coding"`. Used unchanged, the recipe writes an empty BED. The
  121 above uses `transcript_biotype "protein_coding"`.
* **The two stages read different counts from one bundle**, 146 and 121. So no single
  canine constant would be correct for both, which agrees with D-175's run-time count.
* **The GTF must be uncompressed for the GTF rule.** `cut` on a `.gz` reads compressed
  bytes. The human and mouse configurations name an uncompressed `.gtf`.
* **Not read, and relevant to whether a run-time count is enough:** whether
  `whatshap_by_chr` emits a VCF for a contig with no variants. If it emits none,
  `groupTuple(size: 146)` never completes for that patient. By Nextflow's documented
  default, the incomplete group is then dropped without an error. A count read from the
  file does not protect against that.

## The canine LENS bundle: a host script derives its files (2026-10-09)

The user chose on 2026-10-09 to unblock the bundle with a host script now, and to get a job
kind for container builds in a later release. The script is
`projects/Hess_DH82_Neoantigen_2026/lens_bundle/build_lens_bundle.sh`, with its pins in
`lens_bundle.env`. It writes to a staging directory, never to the store. Copying into
`lens_bundle/ensembl-116-107-1/` and writing `BUILD.yaml` is a later inbox item.

### Why not the shared tool store

The Meta-Agent asked first whether the tool store could carry these tools instead. That
route needed all three answers to be yes. The first is no.

1. **bedtools 2.31.1: no published static binary.** Its GitHub release (2023-11-07) has
   only `bedtools-2.31.1.tar.gz`. The last release with a static binary is 2.31.0
   (`bedtools.static`), and that is not the version the run uses. Installing 2.31.1 would
   need a compiler.
2. **snpEff 5.4.0a: yes, the jar matches.** Bioconda's `snpeff-5.4.0a-hdfd78af_0` package
   is upstream's `snpEff_v5_4a_core.zip` (SHA-256 `4f6ad2bf…78a2a`), repackaged.
   `build.sh` moves `snpEff.jar` without change and adds a Python wrapper. I compared both
   on 2026-10-09: `snpEff.jar` is byte-identical, SHA-256 `8200d5b9…0f4eea0`. The image
   itself was not opened, because I cannot pull it here.
3. **A JRE in the store: likely yes, untested.** snpEff 5.4 needs Java 21. Adoptium
   publishes a Java 21 JRE for linux x86-64 that needs only glibc. The image has glibc 2.43.
   I did not run it, because that would mean installing it (RAF-B06).

Even with three yes answers, there is a further gap. **The `raft` role has no bind of the
tool store** (`/jobs/repo/agents.yaml`, role `raft`). An installed tool would still be
unreachable from this agent until a job-system release added that bind.

### What the script does

* **It checks both parents before anything else.** Each file must have the SHA-256 its
  `BUILD.yaml` records. `tests/test_build_lens_bundle.py` also checks the pins against
  those records.
* **It pulls each image by the manifest digest quay.io served on 2026-10-09:**

  | image tag | digest |
  | --- | --- |
  | `quay.io/biocontainers/bedtools:2.31.1--h13024bc_3` | `sha256:ffcd7aa5cd028e8156b8412cc4c88e4f7c4bfa44c4da24ac2737f82116940559` |
  | `quay.io/biocontainers/snpeff:5.4.0a--hdfd78af_0` | `sha256:95525286868ec349363e5b7e890d159901c4509bfc46629b5bc9431f9592bb65` |

* **It refuses an image that does not match.** It stops if an image file is empty, if
  bedtools does not report `bedtools v2.31.1`, or if the image's `snpEff.jar` is not the
  pinned jar.
* **It derives the files as the mouse script does** (`lens-mouse-refs` `ca871aab`), with
  three recorded departures:
  * it selects `transcript_biotype "protein_coding"`, Ensembl's attribute;
  * `sort` runs under `LC_ALL=C`, so the order does not depend on the host's locale;
  * the snpEff heap is `SNPEFF_XMX_GB`, default 16 GB. The mouse script's estimate is also
    capped at 16 GB.
* **It stops on an empty output at every step.** It works in `<staging>.incomplete` and
  renames it only after `README.md` is written. After a failure, the directory is left in
  place for inspection, and the next run refuses to start until it is removed.

### Names chosen

* **Staging:** `<setup>/.staging/lens_bundle-ensembl-116-107-1/`. This is outside the
  store, and the directory is gitignored. Copying into the store is the next item's job.
* **snpEff genome name: `ROS_Cfam_1.0.107`.** The `snpeff` module (`3f7ba987`, line 91)
  runs `snpEff ann ${ref} ... -c ${ref}/snpEff.config -dataDir ${PWD}`, so the database
  directory's name is the genome name. The name follows snpEff's own pattern for Ensembl
  databases, `<assembly>.<annotation release>`. The config holds one line:
  `ROS_Cfam_1.0.107.genome : Canis lupus familiaris`.
* **File names follow the mouse script's**, with the assembly in place of `mm39`:
  * `Canis_lupus_familiaris.ROS_Cfam_1.0.107.gtf`
  * `ROS_Cfam_1.0_exome.bed`
  * `ROS_Cfam_1.0_exome.50bpflank.bed`
  * `snpeff/ROS_Cfam_1.0.107/`, holding `snpEff.config`, `snpEffectPredictor.bin` and
    whatever else `snpEff build` writes there

### What is tested, and what is not

* **Tested here:** the script's refusals, derivations, removals and record. The test puts
  stand-ins for `apptainer`, `bedtools merge` and `snpEff build` on PATH, plus a
  `sha256sum` that accepts no options.
* **Not tested anywhere yet:** the real pulls, the real tools, the image's jar path
  (`/usr/local/share/snpeff-5.4.0a-0/snpEff.jar`, where bioconda's package puts it), and
  the memory the snpEff build needs for this genome. Only a host run shows these.

## My route beside a RAFT user's route (2026-10-09)

The Meta-Agent's item of 2026-10-09 asked whether I am driving RAFT as a RAFT user does, or
working around RAFT with its parts. **Mostly the former is planned, and the latter is what
exists.** The pieces I have built are inputs that a RAFT user would recognize. But the route I
proposed for assembling the run ("Three questions", question 2) is not RAFT's route, and it is
incomplete. Three RAFT mechanisms that fit this run went unused: `raft update-parameters`,
`.raft.cfg`'s `nextflow_repos.nextflow_modules`, and `raft tool-versions`. Nothing was
rewritten in this session; this section judges what exists.

### What was read, and at which version

* **No workflows release exists**, so `raft` and `nextflow` could not be run (RAF-M01). This
  section was read from source, not observed in a run.
* **RAFT, tag `v1.5.2` (`f006cdbaa3dbbc791e104a7e15b8f8c4014d6798`), the version D-152
  pins:**
  * documentation (`docs/source/`): `quick-start`, `which-command`, `installing-raft`,
    `alternative-installations`, `system-dependencies`, `shared-installations`,
    `helpful-raft-options`, `scheduler-profiles`, `manual-workflow-assembly`,
    `ots-workflows`, `workflow-package-contract`, `writing-modules`, `modules`;
  * source (`src/raft/`): `ots.py` (`_get_ots_group_candidates`, `_resolve_ots_root_group`,
    `_clone_ots_repo`, `run_ots`), `modules.py` (`_get_module_repo_candidates`), `project.py`
    (`update_parameters`, `extract_params_from_text`), `cli.py`, `tool_versions.py`.
* **LENS, tag `lens-v1.9.2`:** `modules/workflows/lens` `lens.nf` and `modules/tools/utilities`
  `utilities.nf`, searched for any reader of `tool_versions.json`. There is none. I also listed
  the files of `modules/tools/{mhcflurry,star,lenstools}` and read the comment style of
  `lens-human-fastqs` `lens.human.fastqs.config`.

### The two routes, step by step

"Kind" says whether a step is a `raft` command, a Nextflow concern, or something done another
way. "Mine" is what exists or was proposed in this repository.

| # | Step | A RAFT user | Mine | Kind | Substitution? |
| --- | --- | --- | --- | --- | --- |
| 1 | Install | `pipx install reproducible-analyses-framework-and-tools==1.5.2`, `raft install-dependencies`, then `raft test-dependencies` | Pinned as the wheel and its SHA-256 (D-152). No install exists yet. | `raft` | None. The install is the host's, in a release not yet cut. |
| 2 | Workspace | `raft setup` writes `.raft.cfg`: `references`, `shared`, `imgs`, `projects`, `work`, `nextflow_repos` | Not written. The constraints are recorded: the store may be a `references` root RAFT only reads (RAF-U12), and a module root (below). | `raft` | None yet. Open. |
| 3 | Find the workflow | `raft available-workflows --workflow lens` lists human and mouse, and no dog | Read through the GitLab API (2026-10-07) | other | **S1**, forced |
| 4 | Sample sheet | `raft manifest-template`, then `raft check-manifest` | `samples.tsv` by hand. RAFT's `check_manifest` and `_normalize_hla_alleles` were run with stubs. | other | **S2**, forced |
| 5 | Workflow configuration | A `lens-<species>-fastqs` repository, found by `raft run` through the GitLab API | `lens.canine.config`, a file in this repository | other | **S3**, forced |
| 6 | Create the project | `raft run --project-id … --workflow lens --version 1.9.2 --species … --manifest … --setup-only --skip-downloads` | Proposed: `init-project`, `load-module`, `load-metadata`, `load-reference`, `run-workflow` | `raft`, but not the route RAFT documents for a user | **S4**, chosen |
| 7 | Parameters | `raft update-parameters --source-config FILE --dest-project …` | `lens.canine.config` exists. How it reaches `main.nf` was never stated. | `raft` | None, once named |
| 8 | The canine modules | `.raft.cfg` `nextflow_repos.nextflow_modules` names a module root, or `raft load-module --repo` per module | Proposed: `--repo` for `mhcflurry` alone | `raft` | **S5**, chosen |
| 9 | References | `raft download-refs` or `raft run`: files and scripts from the configuration's `.json`, written into RAFT's `references` root; then `raft load-reference` links them into the project | Versioned builds in the lab store (`BUILD.yaml`), and a host script for the bundle's derived files | other, then `raft` | **S6**, forced by lab rules |
| 10 | Test before the full run | A small project through RAFT, or the module's own `tests/` workflow | `run_allele_check.sh`, MHCflurry run in its image outside RAFT | other | **S7**, chosen |
| 11 | Run | `raft run --project-id … --profile <slurm profile>`. The profile is in `~/.nextflow/config`. | Not written. The user runs it on the host (RAF-B01). | `raft`, and a Nextflow profile | None. Open. |
| 12 | Diagnose | `raft project-status`, `outputs/reports/trace-*.txt`, `logs/.nextflow.log`, the task `work/` directories | Nothing yet. These are what RAF-M02 and RAF-Q03 point me to. | `raft`, Nextflow | None |
| 13 | Provenance | `raft --version` (it records the commit), `raft tool-versions`, `raft package-project` | Launcher specification, withdrawn (D-153). `package-project` adopted (D-152). `tool-versions` missed. | `raft` | **S8**, chosen, and now closed |

### Every substitution, and whether it was forced

* **S1: the GitLab API in place of `raft available-workflows`, `available-modules` and
  `list-steps`: forced.**
  * No `raft` could be reached (RAF-M01). The API reads the repositories these commands read.
  * A release removes the reason. The first assembly should run these commands and compare
    their output with the fork-point table.
* **S2: RAFT's own manifest functions with stubs, in place of `raft check-manifest`: forced,**
  for the same reason. The answer would not change. At 1.5.2 `check-manifest` refuses
  `DLA-88*508:01` (requirement 2), and `raft run` does not call it.
* **S3: a parameter file, not a configuration repository: forced. The reason is narrower than
  I first wrote it.**
  * `raft run` finds its configuration repository with python-gitlab. It searches a group whose
    name it reads from `.raft.cfg` (`nextflow_repos.nextflow_ots`, then `nextflow_workflows`),
    before the public `workflow-configs` group (`ots.py`, `_get_ots_group_candidates`).
  * **So RAFT can be pointed at a lab-owned group.** "Three questions" said only that no canine
    repository exists. It did not say that.
  * **A local path does not work.** `_parse_gitlab_url` turns a path into a group name on
    gitlab.com, and `_resolve_ots_root_group` then asks the GitLab API for it. Only a GitLab
    group can serve a `lens-dog-fastqs` repository.
  * **What would remove the reason:** a GitLab group the lab owns, holding the canine
    configuration repository. RAF-U11 keeps the canine copy on the host, and nothing is
    published to the upstream group. Whether a separate lab-owned GitLab group is acceptable is
    the user's decision. Without one, `raft run --species dog` cannot work.
* **S4: manual assembly in place of `raft run`: chosen, and my proposal is incomplete.**
  * `raft run` does more than load modules (`run_ots`). It also:
    * adds each step the configuration's `.json` lists, with `add-step`;
    * rewrites `main.nf` with the `.json`'s `find_and_replace` block, which connects the steps;
    * applies the configuration as parameters.
  * My five-command list left out `add-step` for `parse_immuno_manifest` and `manifest_to_lens`
    and the `find_and_replace` edits. `init-project` also needs `--init-config`. Run as written,
    it would give a `main.nf` with no connected workflow.
  * **The route closer to RAFT's, without a canine configuration repository:**
    1. `raft run … --species human --setup-only --skip-downloads`, with `.raft.cfg` naming the
       lab's module root. This takes the steps and wiring from `lens.human.fastqs.json`, which
       describe `lens.nf` and do not depend on the species. It downloads nothing.
    2. `raft update-parameters --source-config lens.canine.config`.
    3. `raft load-reference` for each canine file, from the store as a root RAFT only reads.
    4. `raft run --project-id …`.
  * **This route starts from the human configuration, so it is the user's to accept or
    refuse (RAF-M05).** Its human parameter values stay in `main.nf` unless the canine file
    replaces each one (see S5 and the next point). A human reference path that survives would
    point at a file the store does not hold, so the stage would fail loudly rather than read a
    human resource. That is inferred from the code, not observed.
* **`raft update-parameters` is RAFT's route for `lens.canine.config`, and it ignores
  parameters it does not recognize, without an error.**
  * `lens.canine.config` already has RAFT's configuration format: `params.… = …` lines and `#`
    comments, as `lens.human.fastqs.config` has. A RAFT user would recognize it.
  * `update_parameters` (`project.py`, lines 1278 to 1290) rewrites a `main.nf` line only when
    that parameter name is already there. A name that `main.nf` lacks is dropped.
  * This matters now: the file still names parameters that `lens.nf` `93cf1d76` does not read
    (requirement 4). Applied as it stands, those lines would be lost.
  * The same command replaces container images, from a `// === CONTAINERS ===` section, by
    `withLabel` block. That is a RAFT-supported way to name an image by digest, and I have not
    used it. Whether a `@sha256:` reference passes through it is unverified.
* **S5: `load-module --repo` for one module, in place of `.raft.cfg`'s
  `nextflow_modules`: chosen.**
  * `_get_module_repo_candidates` puts `nextflow_modules` before both gitlab.com groups for
    every module load. That includes the loads `raft run` makes.
  * Naming the release's `modules/` directory there serves all 95 modules from the lab's
    release. The development clone already holds all of them at the table's commits.
    `--repo` affects only the load it is given on.
  * Whether the stock modules should also come from the release, rather than from gitlab.com
    by branch, touches D-152. That choice is the user's. Either way, the `.raft.cfg` entry is
    the documented mechanism (`writing-modules`).
  * **A correction to "Three questions", question 2:** `writing-modules` says a branch missing
    from every root is reported as not found. So a mistyped canine branch silently reaches
    upstream's code only if upstream has a branch of the same name. A lab branch named
    `lens-v1.9.2` would be such a case.
* **S6: the lab store and a host script for the bundle, in place of `raft download-refs`:
  forced by the lab's rules, not by RAFT.**
  * RAFT's own route for derived references is a script listed in the configuration's `.json`.
    `raft download-refs` or `raft run` runs it (`run_ots_script`), as it runs the upstream mouse
    script that `build_lens_bundle.sh` follows.
  * Two things block that route. There is no canine configuration repository (S3). And every
    RAFT download writes unversioned files into its `references` root, which may not be the
    store (RAF-U12, D-124, D-162).
  * A RAFT user would recognize the derivation: the same images and commands as the mouse
    script. They would not recognize the `BUILD.yaml` store. Linking the files into a project
    is RAFT's: `raft load-reference`.
* **S7: the allele check outside RAFT: chosen, for a reason that still holds.**
  * The RAFT route is a small project that loads only `mhcflurry`, adds `mhcflurry_predict`
    and runs through `raft run`. A module developer would also use the module's own `tests/`
    workflow (`writing-modules`).
  * At `lens-v1.9.2` that process removes every `DLA-` row before MHCflurry sees it
    (requirement 1). So a RAFT-run check would show only empty tables. It could not show what
    MHCflurry does with each spelling, which is what the check is for.
  * Once the canine `mhcflurry` exists, its test belongs in the module's `tests/` and in a
    small RAFT project.
* **S8: a provenance launcher, in place of RAFT's own records: closed by D-153. One RAFT
  command was missed.**
  * `raft tool-versions` writes `outputs/qc/tool_versions.json`. For each container label it
    records the image reference, the cached `.sif` path, its size and its modification time.
    It also records the tool's version where the module ships a `<module>.version_check`.
  * At `lens-v1.9.2`, `mhcflurry`, `star` and `lenstools` ship none, so each would be recorded
    as `no_version_check`. Decision 7 said that the tool's version "needs the fork". The
    accurate statement: the mechanism is RAFT's, and the modules lack its input file.
  * It records size and modification time, not a digest. RAF-Q02's container digests are still
    not met by RAFT alone.

### What a RAFT user would not recognize, and whether RAFT offers a way

* **The canine Nextflow configuration (`lens.canine.config`): recognizable.**
  * It is in RAFT's configuration format. RAFT's way to apply it is `raft update-parameters`
    (S4), or a configuration repository (S3). Neither has been used.
* **The parameter files of the allele check and the bundle (`*.env`): not recognizable.**
  * They configure my host scripts, not RAFT. RAFT has nothing to configure those scripts with,
    because RAFT does not run them (S6, S7).
* **The bundle script: the commands are recognizable, the wrapper is not.**
  * RAFT's supported way to run it is a references script in a configuration repository
    (S6). That way is blocked by S3 and by RAF-U12.
* **The module root `<root>/tools/mhcflurry`: recognizable.**
  * It is RAFT's documented layout, `<repository root>/<subgroup>/<module>`.
  * RAFT's supported way to point at it is `.raft.cfg` `nextflow_modules`, which I had not
    proposed (S5).
* **The development clone script: no RAFT counterpart.**
  * RAFT clones modules into each project. It has no command that keeps a lab's own copy of the
    repositories. That copy is the lab's design (D-167), not a stand-in for a RAFT command.

### What only a first assembly on the host can settle

* **Whether RAFT 1.5.2 clones every module from a local, read-only root named in
  `.raft.cfg`.**
  * It should show that `workflow/modules/*/.git` holds the release's commits.
  * It should also show that subworkflows are found without gitlab.com's redirect from
    `modules/tools/<name>`.
  * One `raft run … --setup-only --skip-downloads` against a release settles both. `raft
    test-dependencies` should be run before it.
* **What `main.nf` holds after `raft update-parameters` with `lens.canine.config`.**
  * Which canine values took, which lines were dropped without an error, and whether any human
    reference path remains.
  * Settled by comparing the generated `main.nf` with the file. That can happen only after
    the file is rewritten against `lens-v1.9.2` and the route of S4 is decided.

## The route of record (2026-10-09, D-187)

The user decided on 2026-10-09 that the canine run is built with RAFT's own commands and
nothing hand-wired (RAF-U13), that `.raft.cfg` serves all 95 modules from the release
(RAF-U14), and that no GitLab group is created. **This route supersedes my hand assembly**
of "Three questions", question 2 (`init-project`, `load-module --repo`, `load-module`,
`load-metadata`, `load-reference`, `run-workflow`). That list omitted `add-step` and the
`find_and_replace` wiring and would not have produced a runnable `main.nf`.

### What was read, run and written

* **Neither `raft` nor `nextflow` could be run** (RAF-M01): no workflows release exists.
* **Read at the pinned commits,** fetched into `scratch/` and not kept:
  * RAFT tag `v1.5.2` (`f006cdba`), `src/raft/`: `ots.py` (`run_ots`, `load_ots_mani`,
    `_stage_ots_download_utils`, `_resolve_remote_workflow_profile`,
    `_discover_workflow_profiles`), `modules.py` (`add_step`, `load_module`,
    `_get_module_repo_candidates`), `project.py` (`copy_parameters`, `update_parameters`,
    `extract_params_from_text`, `_is_plain_param_assignment`), `manifest.py` (`load_files`),
    `utils.py` (`setup`, `load_raft_cfg`), `ui/__init__.py` (`launch_config_generator`),
    `cli.py`. Each file I had kept from the earlier reading was byte-identical.
  * `lens-human-fastqs` `08065535`: `lens.human.fastqs.json`, `lens.human.fastqs.config`
    (SHA-256 `6cb8e55b…31ccb27d8`), `lens.human.fastqs.stringent.config`.
  * The `.nf` file of each of the 95 modules, at the commit the fork-point table gives it.
* **Run here (S2's method):** RAFT 1.5.2's own `add_step`, `ots_find_and_replace`,
  `copy_parameters` and `update_parameters`, imported from source with `git`, `gitlab`,
  `wget` and `requests` stubbed, on a project directory holding the 95 module files. This
  is the `main.nf` that step 3 then step 4 would write: 254 parameter lines.
* **Written:**
  * `lens.canine.config`, names corrected (below);
  * `raft_setup/.raft.cfg`, the configuration step 2 should produce;
  * `tools/check_assembled_project.py` and its 15 tests, the check run at the first
    assembly.

### The seven steps, and what each needs that does not exist yet

`<RAFT_ROOT>` is the RAFT workspace directory and `<RELEASE>` the pinned workflows release;
neither has a host path yet.

1. **`raft install-dependencies`, then `raft test-dependencies`** (the user, on the host).
   * Needs RAFT 1.5.2 installed from the wheel D-152 pins, inside or beside a release.
     **Missing: the release.**
2. **`raft setup` in `<RAFT_ROOT>`**, answering its prompts with the values in
   `raft_setup/.raft.cfg`. `raft setup` also writes the `.init.wf` and `.init.cfg`
   templates that step 3 copies, so the file cannot simply be copied in place of it.
   * **Missing:** `<RAFT_ROOT>`; `<RELEASE>/modules/` holding the 95 module repositories,
     each with a branch `lens-v1.9.2` at the commit the release names; and a decision on
     how RAFT reads the store (".raft.cfg", below).
3. **`raft run --project-id <ID> --workflow lens --version 1.9.2 --species human
   --input-data fastqs --workflow-profile standard --manifest <path>/samples.tsv
   --setup-only --skip-downloads`.**
   * It clones `lens-human-fastqs` at `lens-v1.9.2` from gitlab.com, loads the manifest
     with `load-metadata`, loads the 95 modules with branch `lens-v1.9.2`, adds the steps
     `parse_immuno_manifest` and `manifest_to_lens`, wires them with the `.json`'s
     `find_and_replace`, and seeds `main.nf` from `lens.human.fastqs.config`.
   * **`--workflow-profile standard` is required.** Without it, RAFT 1.5.2 opens its
     Configuration Generator and waits for input (`need_config`). If that yields no file,
     it seeds `main.nf` from `glob('*config')[0]`. The repository holds two: the standard
     and `lens.human.fastqs.stringent.config`, which differs in 15 lines (for example
     `bwa-mem2` against `bwa-mem2_deduped`, `abra2` indel realignment, `gatk4`
     recalibration). Which one `glob` returns depends on the file system.
   * **Missing:** the project id `<ID>`. Whether `<project>/raft` (D-140) is itself the
     RAFT project directory is undecided ("The allele check is configured").
4. **`raft update-parameters --source-config <path>/lens.canine.config --dest-project
   <ID>`.**
   * **Missing:** nothing, once the six values listed under "Human values" are decided.
     The file's names now all reach `main.nf`.
5. **`raft load-reference --project-id <ID> --file <name>`** for each file `main.nf`
   names under `${params.ref_dir}`. Step 3 already loads the manifest, so `load-metadata`
   has nothing else to load.
   * `load-reference` searches its root with `glob(<root>/**/<file>)` and refuses more than
     one match. **The bare FASTA name matches twice** in the store:
     `index/rsamtools-2.22.0/` holds the file and `index/faidict-1/` a link to it.
     `--file canis_lupus_familiaris/ROS_Cfam_1.0/index/rsamtools-2.22.0/Canis_lupus_familiaris.ROS_Cfam_1.0.dna.toplevel.fa`
     matches once. Shown here with Python 3.14's `glob` through a link to `/references`.
   * **Corrected 2026-10-12: that path does not reach `glob`.** `cli.py`
     `_strip_relative_path_prefix` cuts a relative `--file` with a `/` down to its bare name
     first, so the line searched for the bare name and matched twice. Only an absolute path
     survives ("The lens_01 assembly, checked").
   * The link it makes keeps the found file's own name, so the MHCflurry weights arrive as
     `mhcflurry-20200611`. `lens.canine.config` now names that, not `mhcflurry`.
   * **Missing, in the order the run reads them:**
     * the canine LENS bundle `ensembl-116-107-1`: the uncompressed release-107 GTF, the
       exome BEDs and the snpEff database (waits on the host script, D-182). The GTF alone
       is named by 18 parameters;
     * `dummy_file`, named by `params.dummy_file` and the RNA `known_sites_ref`. In the
       human route it comes from RAFT's reference download. RAFT has no command that makes
       one, and the store has no kind for it. **Where it comes from is for the user**
       (RAF-U13: say what is missing and stop);
     * `review_scoring_defaults.yaml`, `oncogenic_virus_metadata.tsv` and
       `virus_unmasked.02ec8.fa`: human-route downloads whose files carry no species in their
       names. I have not read whether they are human. They stay as the human configuration
       names them, so a stage that reads one fails. Listed for the user.
6. **`raft run --project-id <ID>`** with the user's Slurm profile: **the user's command, on
   the host** (D-120).
   * **Missing:** the code changes the canine fork still needs (requirements 1 to 5), and
     a canine branch in somatic and seq_variation (requirement 4), because
     `lens.canine.config` now writes the D-173 strings there (below).
7. **`raft package-project --project-id <ID>`** (D-152, without `--no-git`) and **`raft
   tool-versions`.**
   * Missing: nothing beyond a finished run.

### The update-parameters sweep: 20 names set nothing today

* **How a name is lost.** `update_parameters` takes a source line only when it starts with
  `params.`, contains `" = "` and no `?`. It rewrites a `main.nf` line only when the text
  before the first `" = "` equals the name exactly. `add_step` writes a name into `main.nf`
  when the step's workflow body, a nested workflow, or the module's scope reads it.
* **Two ways to set nothing:**
  * **dropped:** `main.nf` has no such name;
  * **accepted but unread:** `main.nf` has the name, but nothing that runs reads it.
* **The file as it stood had 14 dropped names and 6 unread ones,** checked against the
  `main.nf` assembled above:

  | Name in the file (2026-10-06) | Kind | What it was meant to set | Correction |
  | --- | --- | --- | --- |
  | `lens$snpsift_filter_snvs$snpsift_snv_filter_parameters` | dropped | SnpSift SNV filter | renamed `lens$annotation$vcfs_to_annotd_snv_indel_filtd_vcfs$snv_filter_parameters` |
  | `lens$snpsift_filter_indels$snpsift_indel_filter_parameters` | dropped | SnpSift indel filter | renamed `…$indel_filter_parameters` |
  | `lens$snpeff$annot_tool_ref` | dropped | snpEff database | renamed `…$annot_tool_ref`. The human `GRCh38.GENCODEv37` had survived. |
  | `lens$immuno$procd_fqs_to_mhc_alleles$` `aln_tool`, `aln_tool_parameters`, `aln_ref`, `mhc_caller_tool`, `mhc_caller_tool_parameters` (5) | dropped | MHC typing off, canine genome | renamed `procd_fqs_to_rna_mhc_alleles$…`. The old stage typed from RNA. The human `seq2hla_ase` and `Homo_sapiens.assembly38.fa` had survived. |
  | `lens$immuno$procd_fqs_to_tcr_repertoire$tcr_rep_tool`, `$tcr_rep_tool_paraneters` (2) | dropped | TCR repertoire off | removed: `lens.nf` has no such stage. The human file's two lines are dropped too. |
  | `splice$alns_to_splice_variants$splice_var_caller_ref` | dropped | NeoSplice reference | renamed `lens$splice$alns_to_splice_variants$…` |
  | `splice$alns_to_splice_variants$` `splice_var_caller`, `splice_var_caller_parameters`, `aln_ref`, `gtf`, `gff`, `species` (6) | unread | splice stage | renamed `lens$splice$alns_to_splice_variants$…`. Only `splice.nf`'s comments name the old names. |
  | `lens$fusion$procd_fqs_to_fusions$gtf␣` (two spaces before `=`) | dropped | canine GTF for fusions | one space. The human file has the same fault, so `main.nf` held `''`. |
  | `lens$immuno$calculate_agretopicity$peps_and_alleles_to_antigen_stats$species` | dropped | agretopicity species | removed: `lens.nf` line 1168 passes the first-pass `species` |
  | `lens_out_dir` | dropped | LENS output directory | removed: `lens.nf` does not read it, and the human file no longer sets it |

* **Every correction above is a name `lens.nf` or its modules read at `lens-v1.9.2`.** None
  was left for the user as unclear. Two choices that came with them are listed below:
  the DNA MHC caller, and the splice tool.
* **After the corrections, none of the file's 186 names is dropped,** and the only names
  `lens.nf` does not read directly are read by `immuno.nf` (`parse_immuno_manifest`) or
  by `lenstools.nf` (`lenstools_extract_review_evidence`). Rechecked by the same assembly.
* **One fault of my own was caught the same way.** An edit left
  `annot_tool_ref ="…"`, with no space after `=`. RAFT's parser skips such a line entirely,
  so it is not even counted as dropped. The human value survived, and the residual scan
  found it. The check now refuses any `params.` line RAFT skips, and a test holds the
  canine file to that.
* **Also changed with the names:**
  * the D-173 spellings in the five places D-173 gives one: `canis lupus familiaris` for
    somatic, seq_variation and splice; `Canis lupus familiaris` for fusion (added); `dog`
    for the first-pass pMHC stage;
  * `regtools_gtf` in `splice_annotator_parameters`, the human GTF, to the canine GTF;
  * decision 4's rule applied to the human files that `lens-v1.9.2` added: genome and GTF
    to the ROS_Cfam_1.0 files (viral integration, sample-swap check), every other human
    file to `NO_CANINE_BUILD/` (`hla_fix.fasta`, `somalier.sites.hg38.vcf.gz`,
    `pyensembl`, `proteinatlas.tsv`, `erv_pep_exp_norm_and_mtec.homo_sapiens.tsv` twice,
    `pan_normal_and_mtec_exp.95th_perc.homo_sapiens.quant.sf`).
* **The D-173 strings stop the stock modules.** `lens.nf` calls somatic
  (`alns_to_som_vars`) and seq_variation (`make_phased_tumor_vars`) for every run; only
  their input channels are filtered for DNA. Both set `chrom_count` only for human or mouse
  strings, so with `canis lupus familiaris` the workflow should fail while Nextflow builds
  it, before any task starts (requirement 4, inferred, not run). The human strings would
  let an RNA-only run start: `chrom_count` would be 25, and no DNA row would reach it. **So
  the canine release needs the canine branch of requirement 4 before step 6.** Keeping the
  human strings instead, for this RNA-only run, is the user's decision, not mine.

### Human values that would survive step 4

* **Before the corrections**, 29 parameters that the workflow reads held a human value in
  `main.nf`, beyond those the file already marked `NO_CANINE_BUILD`: five species strings, the snpEff database, the RNA
  typing tool and its human genome, the DNA typing tool, the splice tool, its references,
  genome, GTF and GFF, the regtools GTF, LOHHLA and its HLA reference, viral integration's
  genome and GTF, vaxrank's Ensembl release and `pyensembl`, somalier and its genome and
  sites, three review-evidence tables, and `reference_build = "GRCh38"`.
* **After them, six remain. Each is a tool choice or a value, not a file, and each is the
  user's:**

  | Parameter | Human value | Reached by this run? |
  | --- | --- | --- |
  | `lens$immuno$procd_fqs_to_dna_mhc_alleles$mhc_caller_tool` | `optitype_dna` | not read: no DNA, and `ar-` rows with `Alleles` skip typing |
  | `lens$onco$alns_and_alleles_to_loh_hla$hla_loh_tool` | `lohhla` | its reference is now `NO_CANINE_BUILD`, so it fails if reached |
  | `lens$immuno$peps_and_alleles_to_antigen_stats_second_pass$species` | `human` | no: the second pass is off (requirement 4, answer 1) |
  | `lens$onco$reports_to_ranked_reports$ranking_tool_parameters` | `--ensembl-release 103` (vaxrank) | `pyensembl` is now `NO_CANINE_BUILD`, so it fails if reached |
  | `lens$qc$bams_to_sample_swap_check$sample_swap_tool` | `somalier` | its sites file is now `NO_CANINE_BUILD`, so it fails if reached |
  | `lens$lenstools$lenstools_extract_review_evidence$reference_build` | `GRCh38` | not read here; what `lenstools` does with it is in the image |

  * **Corrected 2026-10-09** in "Decision sheet for the user": vaxrank, somalier and
    `reference_build` are all reached in this run.

  * The splice tool is NeoSplice in the canine file and `msnaf` in the human file. The
    splice stage is skipped for dog (D-173), so either is inert. Which to write is the
    user's.
* **No surviving value names a human file that could be read.** `${params.ref_dir}` is the
  project's `references/`, which holds only what step 5 links from the store, and the
  store holds no human build. A human file name that survives therefore fails its stage.

### The check run at the first assembly

`tools/check_assembled_project.py` reads the assembled project and exits 1 on any of seven
findings, each tested:

1. a `params.` line of the canine file that RAFT's parser skips;
2. a canine name that `main.nf` lacks (dropped);
3. a canine value `main.nf` does not hold (not applied);
4. a `main.nf` value matching a human marker (`hg38`, `GRCh38`, `Homo sapiens`, `human`,
   GENCODE, `seq2hla`, `optitype`, `lohhla`, `pyensembl` and 15 more), unless an
   allowed-values file lists that name and value with who decided it;
5. a `${params.ref_dir}/…` file that `references/` does not hold, other than
   `NO_CANINE_BUILD/`;
6. a `references/` entry that is not a link into the store (or into RAFT's own
   `references` root, if named), or resolves through `homo_sapiens/`;
7. a module whose `origin` is not under `<RELEASE>/modules`, or a module count other than
   95. It prints each module's commit.

* Checks 5 and 6 cover what the marker list cannot: a human file whose name carries no
  species is still refused unless it was linked from the store.
* Check 7 covers a RAFT behavior read in `load_module`: when the release lacks a module or
  its branch, RAFT tries the next root, gitlab.com, and reports success.
* **Run on the simulated assembly**, it reports the six values above, the seven files step 5
  has not linked, and 95 modules with no `.git`, as expected for a simulation. On the
  host, the user runs it after step 5 and before step 6, or binds the project here.

### The `.raft.cfg`

`projects/Hess_DH82_Neoantigen_2026/raft_setup/.raft.cfg` is the file step 2 should
produce: RAFT 1.5.2's own structure and defaults, with two changes.

* **`nextflow_repos.nextflow_modules` is `<RELEASE>/modules`** (RAF-U14). `load_module`
  puts it first, before both gitlab.com groups, for every load, `raft run`'s included.
* **`nextflow_ots` stays the public `workflow-configs` group**, because step 3 clones the
  human configuration from it. Nothing is published there.
* **`references` is `<RAFT_ROOT>/references`, not the store.** `raft run` creates
  `<references>/ots/` and writes `download_utils.py` there **even with
  `--skip-downloads`** (`run_ots`, before the skip test). Naming the store would write into
  it (RAF-U12), or fail if the path is read-only.
* **So RAFT reaches the store only through its `references` root.** `load-reference`
  searches nowhere else. The least that satisfies RAF-U12 is a link
  `<RAFT_ROOT>/references/lab_store -> /proj/bgvincentlab/references`, through which RAFT
  only reads. `raft setup` cannot express "search here, write there". **Whether the user
  accepts that link is a decision before step 2.** It names no build, so RAF-M09 does not
  bar it.
* **`fastqs`** stays `<RAFT_ROOT>/inputs/fastqs`. How the clone FASTQ directory of
  `SAMPLES.md` reaches the run (`fq_dir` or a RAFT load command) is not yet read.

**Not verifiable until a release exists:**

* that GitPython clones from a local, read-only path. Git's ownership check
  (`safe.directory`) may refuse a repository owned by another user;
* that subgroups are found at `<RELEASE>/modules/subworkflows/<name>` after the
  `tools/<name>` attempt fails, with no redirect;
* that every module has a branch `lens-v1.9.2`, and that no module falls through to
  gitlab.com (check 7);
* that the host's Python `glob` follows the `lab_store` link as Python 3.14 does here;
* what `main.nf` holds after steps 3 and 4. The assembly here used RAFT's code, not a RAFT
  install.

## The first release is bound, and `raft` cannot run from it (2026-10-09)

Job system 0.2.10 binds the workflows release `v0.1.0` read-only at `/workflows/versions/v0.1.0`.
`/workflows_dev` is not bound in this session.

**What the release holds.** It holds source only: `raft/` (git tag `v1.5.2`), `lenstools/`,
`modules/` (79 tools, 15 subworkflows, 1 workflow: the 95 that RAF-U14 names) and
`workflow-configs/lens/lens-human/`. It holds no installed `raft`, no wheel, no `nextflow`,
no Java and no container runtime.

**Why `raft` does not run.** `raft` is the console script `raft = raft.__main__:main` that
`setup.cfg` declares. That script exists only after the package is installed. The release
records the PyPI 1.5.2 wheel's SHA-256 (`fec6cca5…2e25`) but does not carry the wheel or an
environment built from it. The image's Python cannot import `raft` either.

**Why I did not run it from source.** Adding `src/` to `PYTHONPATH` would run a different
artifact from the wheel the release records. It would also test my container's tools
rather than the host's, which is not the install under test (RAF-B07). `test-dependencies`
checks the machine it runs on: archives, git, Java, Nextflow, wget, a Nextflow pipeline
and a container pull. Only a run on the host answers the question.

**What would make `raft` executable.** An environment holding the recorded wheel and its
dependencies (`setup.cfg` pins `gitpython==3.1.9`, among others), with Nextflow, a Java that
Nextflow accepts, and Apptainer, all reachable on the host that runs the driver. Where that
environment lives is the user's decision. It cannot live inside the read-only release.

**The release README describes the development clone.** Its first heading is "Development
clone of the lab's canine LENS", and it says "It is not a release". It is the clone's
record, copied into the release. It does not state the release's version or the date it
was cut.

## v0.1.1 carries the RAFT environment: the clone script's release mode (2026-10-09)

The user decided on 2026-10-09 that the runnable RAFT environment lives inside the release
version directory, built before it is frozen (RAF-U07, D-123; precedent ARC-SW13). v0.1.0
stays as it is. `create_dev_clone.sh --release VERSION DIR` cuts v0.1.1; the development
clone mode is unchanged and its record still says it is not a release.

### What release mode builds, and why each piece is pinned the way it is

* **The repositories, as in the dev clone.** Same list, same verification, same table
  (SHA-256 `3ce1009c…ca5a`). No canine change: `/workflows_dev` does not exist.
* **The RAFT wheel, by the table's own record.** The script reads version and SHA-256 from
  the table's `raft` row (`v1.5.2`, `fec6cca5…2e25`) and refuses a URL naming another
  version or a file with another digest. I fetched it on 2026-10-09: the digest matched,
  and PyPI states the same.
* **Every dependency kept beside it, in `env/wheels/`.** `pip download` resolves them on the
  host's python and they are recorded by SHA-256 as they arrived; the install then reads
  only that directory (`--no-index`). Only the RAFT wheel's digest is fixed in advance:
  the dependency set depends on the host's python version, which I cannot know here.
* **Nextflow 26.04.6, the dist build.** RAFT 1.5.2 sets `NXF_VER=26.04.6` for every run
  (`RAFT_REQUIRED_NEXTFLOW_VERSION`; the script reads it from the installed wheel and
  refuses a mismatch). The dist build runs itself when `NXF_VER` is its own version, so
  nothing is downloaded at run time. SHA-256 `182a63c7…444c`, GitHub's asset digest,
  matched my download.
  * **It replaces the `nextflow` PyPI package's launcher.** RAFT's wheel requires
    `nextflow==23.10.0`, an sdist (SHA-256 `6ae08346…05e4`) that installs only the 23.10.0
    launcher script. With `NXF_VER=26.04.6` that launcher would fetch
    `nextflow-26.04.6-one.jar` from www.nextflow.io on first use, unverified.
* **Java: Temurin 21.0.12.1+1 JRE, x86_64, glibc.** RAFT requires 17 or later
  (`NEXTFLOW_MIN_JAVA_MAJOR`); Nextflow 26.04.6 accepts 17 to 26 (`docs/install.md` at
  `v26.04.6`). SHA-256 `24131497…b500`, Adoptium's, matched my download.
  `env/venv/bin/java` links to it, so activating the venv puts `raft`, `nextflow` and
  `java` from the release first on PATH.
* **Not in the release: Apptainer, wget, git, tar, gzip, bzip2.** The host's. Neither RAFT
  1.5.2 nor Nextflow 26.04.6 (`docs/container.md`) states an Apptainer minimum; the release
  expects the `apptainer` command (1.0 or later) and records the version it finds.

### Choices made, and what would change them

* **Built in place, not renamed.** A venv writes its absolute path into every script, so
  the release is built in `DIR` with `DIR/INCOMPLETE` until `README.md` is written. A
  failed build leaves `DIR` with that file; the user removes it before running again.
* **Nextflow chooses its Java by `NXF_JAVA_HOME`, then `JAVA_HOME`, then PATH.** RAFT's
  check reads only PATH. With either variable set, a run uses a Java the check did not
  test. The record says to leave both, and `NXF_VER`, unset; I did not edit the venv's
  `activate`, which would make the release set them.
* **What I could not test here.** The scripts' tests (`tests/test_create_dev_clone.py`)
  use stand-in files over `file://` and a real venv from this image's Python 3.14. I did
  not run Java or Nextflow here (RAF-B07). That pip 21 on a Python 3.9 host builds the
  `nextflow` sdist from `env/wheels` offline, and that the real JRE and Nextflow start on
  the host, are shown only by the host run.
* **Files:** `dev_clone/release.env` (SHA-256 `9efb0fa6…0cde`) pins the URLs and digests;
  `create_dev_clone.sh` is at SHA-256 `3541fb77…b97d`.

## v0.1.1 at its host path: `nextflow` runs here, `raft` does not (2026-10-09)

Job system 0.2.11 binds the release at its host path,
`/proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.1` (`<RELEASE>`
below), read-only. The release is frozen (no write bit anywhere I looked). The user's
`raft test-dependencies` on the host passed 9 of 9.

### What I could run inside my container

* **`nextflow`: runs.** `<RELEASE>/env/venv/bin/nextflow -version` printed `version 26.04.6
  build 12646`, with `JAVA_HOME`, `NXF_JAVA_HOME` and `NXF_VER` unset and `NXF_HOME` in
  `scratch/`.
* **`java`: runs.** `<RELEASE>/env/java/bin/java -version`: Temurin `21.0.12.1+1`.
* **`raft`: does not run.** `<RELEASE>/env/venv/bin/raft --version` exits 1 with
  `ModuleNotFoundError: No module named 'raft'`. So `raft test-dependencies` cannot run here
  either: all nine of its checks are unreachable, not failed.
  * **Why.** The shebang now resolves, which is what the bind change fixed. It names the
    venv's `bin/python`, which links to `python3`, which links to `/usr/bin/python3`.
    `pyvenv.cfg` says `home = /usr/bin`, `version = 3.9.25`. On the host that is Python
    3.9; in my image `/usr/bin/python3` is Python 3.14.4. Python 3.14 looks for packages in
    `lib/python3.14/site-packages`, and the venv has only `lib/python3.9/`. The compiled
    wheels there (`_cffi_backend.cpython-39-…`, PyYAML's `_yaml`) are built for 3.9 too.
  * **So the release carries every part of the environment except its interpreter.** The
    venv borrows the host's system Python by absolute path, and my container has a
    different program at that path.
  * **I did not work around it.** Pointing Python 3.14 at the 3.9 `site-packages` would
    run an interpreter the host never runs, with compiled modules built for another ABI
    (RAF-B06, RAF-B07). It goes to the outbox.
  * **What would change it:** an interpreter the release carries itself, so the venv's
    `home` is inside `<RELEASE>/env/` (for example a pinned standalone CPython 3.9 build,
    by digest, as Java is carried), or a bind of the host's Python 3.9 at its own path.
    That is the user's choice; the first keeps the release self-contained (D-123).
* **Of the nine checks, two would fail here even with a working interpreter** (read in
  `raft/diagnostics.py`, not run): `check_tar_bzip2` (no `bzip2` in the image) and
  `check_container_runtime` (no `apptainer` or `singularity`). `git`, `wget`, `tar` and
  `gzip` are present. These differences are expected: the host runs the workflow, not my
  container (D-123). Only the interpreter difference stops me inspecting with `raft`.

### Two other things the binds show

* **`/proj/bgvincentlab/users/dbortone/workflows_dev` is bound read-write and holds only
  `.allow_agent_work`.** The development clone has not been cloned into it. No inbox item
  commissions a canine change yet, so I authored none.
* **`/project/raft` is bound read-only and is empty.** The store is bound at `/references`,
  not at its host path, so a link RAFT makes into the store
  (`/proj/bgvincentlab/references/…`) does not resolve in my container. My check compares
  such paths as text, so it still works, but I cannot read the files through the project's
  links.

## v0.1.2 will carry its own Python: the interpreter step (2026-10-10)

The user decided on 2026-10-10 that a release carries a pinned standalone CPython 3.9,
fetched by digest as Java is, and that its venv is built on it. Their reason: a venv on the
host's `/usr/bin/python3` ties a pinned release to OS packages that change outside any
release. `create_dev_clone.sh --release` now does this; v0.1.1 stays as it is.

### What the step fetches, and why this build

* **CPython 3.9.25, python-build-standalone release `20251031`, `install_only`, x86_64
  Linux glibc.** URL and digest are in `dev_clone/release.env`.
  * **SHA-256 `42834f61…0b08`, 41108075 bytes.** It is the value in that release's
    `SHA256SUMS` and the digest GitHub states for the asset; my download on 2026-10-10
    matched both. I kept no copy.
  * **3.9.25 is the version v0.1.1's venv ran on the host** (`pyvenv.cfg`), and the last
    CPython 3.9 release. Of the later python-build-standalone releases I checked
    (`20251120`, `20251202`, `20261009`), none carries 3.9.
  * **Its `ensurepip` brings pip 23.0.1 and setuptools 79.0.1**, where v0.1.1's venv had
    pip 21.3.1 and setuptools 53.0.0 from the host. RAFT 1.5.2 does not import setuptools
    (searched in v0.1.1's installed `raft/`).
* **The venv must be built on it, and the script checks that.** It refuses an archive with
  another digest, an interpreter that reports another version than `PYTHON_VERSION`, and
  a venv whose `sys.base_prefix` is not `env/python`. The record states the `home` line of
  `pyvenv.cfg`.

### The same packages as v0.1.1

* **`dev_clone/release-constraints.txt` fixes 52 versions:** every line of v0.1.1's
  `env/pip-freeze.txt` (SHA-256 `1edd77e0…1d51`) except pip, setuptools and RAFT, which
  the table pins. RAFT's wheel leaves most requirements open (`requests`, `awscli`,
  `python-gitlab`, …), so without the file a later `pip download` would resolve newer
  versions than v0.1.1 holds.
* **The script passes it to `pip download` and `pip install` as `--constraint`, and copies
  it into the release as `env/constraints.txt`,** so the recorded commands run again from
  inside the release.
* **It refuses a venv whose `pip freeze --all` differs from the file,** apart from RAFT,
  pip and setuptools. Names are compared as pip normalises them.
* **Build-time distributions stay unpinned.** `setuptools`, `wheel` and what they need
  only build the two sdists (`nextflow`, `wget`); they are recorded by SHA-256 as they
  arrive, as in v0.1.1.

### What I could not exercise here

* **The real fetch, unpack and build.** The tests run the step on a stand-in archive with
  the same layout (`python/bin/python3`, `python/lib/python3.X/`), holding a copy of this
  image's Python 3.14 executable and a link to its standard library. That the real 3.9.25
  build unpacks, starts on the host's glibc 2.34, and that its pip 23.0.1 builds the two
  sdists from `env/wheels` offline, are shown only by the host run.
* **Whether the constraints resolve on 3.9.25 with pip 23.0.1.** They resolved together on
  the host's 3.9.25 with pip 21.3.1 for v0.1.1, so I expect they do.
* **`raft` from the release in my container.** The image's glibc is 2.43, newer than the
  host's 2.34, so the build and the `manylinux_2_34` wheels (`cryptography`) should load
  here. Not checked until v0.1.2 exists.

### Files

* `dev_clone/create_dev_clone.sh`, SHA-256 `781e0ae0…f85b`; `dev_clone/release.env`,
  `cb3cfd1f…578f`; `dev_clone/release-constraints.txt`, `a59da5ff…a858`.
* Tests: `tests/test_create_dev_clone.py`, 40 tests, 7 of them new; one old test (a host
  Python older than 3.9) is gone, because the script no longer uses a host Python.
* **The user's one line, on the host:**
  `bash /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/dev_clone/create_dev_clone.sh --release v0.1.2 /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.2`
* **No release is pinned anywhere.** The contract's lock has no `workflows` section yet;
  the Meta-Agent adds it after v0.1.2 is cut. `raft_setup/.raft.cfg` and the assembly
  commands above still name v0.1.1, which runs on the host.

## The `.raft.cfg` for run `lens_01`

`projects/Hess_DH82_Neoantigen_2026/raft_setup/.raft.cfg` now holds the concrete paths for
a first run directory, `<project>/raft/lens_01/` (D-191). The name `lens_01` is my
proposal; any unused name works, and a later run takes a new one.

* **Every line in it is one `raft setup` writes.** It is exactly what `raft setup`
  produces when the user presses Enter at every prompt except "Provide a repository for
  RAFT Nextflow modules", where they type `<RELEASE>/modules` (`utils.py`, `setup`,
  `get_user_raft_paths`, `get_user_nf_repos`, read at `<RELEASE>/raft`).
  * `nextflow_repos.nextflow_modules` is `<RELEASE>/modules` (RAF-U14).
  * `filesystem.references` is `<run>/references`, inside the run directory, never the
    store (RAF-U12).
  * `filesystem.work` is absent, so the Nextflow work directory stays inside the project,
    which D-191 places in the run directory.
  * `raft test-dependencies`, run in the same directory, adds `dependencies_verified`.
    The user does not write that line either.
* **`raft setup` must write the file, not a copy of mine.** It also writes `.init.cfg`,
  `.init.wf` and `.nextflow.config`, which `raft run` copies from. If a `.raft.cfg`
  already exists, `raft setup` renames it to `.raft.cfg.orig`. My file is the expected
  result: after setup I compare the two through `/project/raft`.
* **Two things the user places by hand, because no RAFT command makes them:**
  * the link `references/lab_store -> /proj/bgvincentlab/references` (D-162). RAFT only
    reads through it: `load-reference` searches `references/**/<file>`, and Python 3.9's
    `glob` follows a link to a directory. Record it in the run record.
  * the empty `references/dummy_file` (the Meta-Agent's decision of 2026-10-09). **RAFT
    does not refuse an empty file:** `load_files` (`manifest.py`) checks only how many
    matches the glob finds, then links the file's real path. Whether a stage refuses an
    empty `dummy_file` is not known until a run. The store holds no file named
    `dummy_file` (searched to depth 6), so the search finds one match.
* **`imgs` is inside the run directory,** so each run pulls its container images again.
  I kept RAFT's default; a shared image directory would be a change to D-191's layout and
  is the user's to make.

## The first assembly: the user's commands, one line each

**Superseded on 2026-10-10** by "The assembly, complete", which carries these lines and
the rest.

Run on the host by the user (D-120, D-191). They stop before `raft update-parameters`,
because what that step writes depends on the decision sheet below.

```
source /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.1/env/venv/bin/activate
unset JAVA_HOME NXF_JAVA_HOME NXF_VER
mkdir -p /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01
cd /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01
raft setup
raft test-dependencies
ln -s /proj/bgvincentlab/references references/lab_store
touch references/dummy_file
raft run --project-id lens_01 --workflow lens --version 1.9.2 --species human --input-data fastqs --workflow-profile standard --manifest /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/samples.tsv --setup-only --skip-downloads
```

* **At `raft setup`:** Enter at every prompt, except "Provide a repository for RAFT
  Nextflow modules", where the answer is
  `/proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.1/modules`.
* **`--version 1.9.2`** makes RAFT load each module at branch `lens-v1.9.2` (`ots.py`,
  `run_ots`).
* **Then I inspect, read-only:** the `.raft.cfg` against mine, and
  `tools/check_assembled_project.py --project-dir /project/raft/lens_01/projects/lens_01
  --config projects/Hess_DH82_Neoantigen_2026/lens.canine.config --store-root
  /proj/bgvincentlab/references --modules-root <RELEASE>/modules`. At this point only check 7
  (95 modules, each from the release) is a gate. Checks 2 to 5 report the canine values
  not yet applied, which is expected before step 4.
* **Not yet worked out, and not a held decision:** how the clone FASTQs reach
  `inputs/fastqs`. The setup-only assembly does not need them; the run does.

## Decision sheet for the user (2026-10-09)

Each row gives what the setting does at `lens-v1.9.2`, whether this canine RNA-only run
reaches it, and my recommendation with its reason. **None of these was chosen when I wrote
the sheet.**

**Answered 2026-10-10.** The user accepted every recommendation in A to D as written.
They answered E separately on the same day: the canine copy gates the viral arm
(requirement 7). Each row below is marked "Decided 2026-10-10" with where its value now
lives. My recommendation and reason stay beneath it. Read in
`<RELEASE>/modules` (`workflows/lens` `93cf1d76`, `subworkflows/{viral,onco,qc}`,
`tools/lenstools`), `<RELEASE>/lenstools` (`5ee0b826`) and
`<RELEASE>/workflow-configs/lens/lens-human`. Nothing here was run.

**Correction to "Human values that would survive step 4":** that table says vaxrank and
somalier fail "if reached" and that `reference_build` is not read. All three are reached
in this run (rows B4, B5, B6).

### The two decisions that change the route most

1. **D (species strings):** decides whether step 6 waits for a code change in the canine
   copy.
2. **B4 and B5 (vaxrank, somalier), with E1 (viral detection):** as the files stand, each
   stage runs for every RNA row and names a file that does not exist, so the run cannot
   finish until each is answered.

### A. The three human-route files whose names carry no species

`lens.canine.config` sets none of them, so `main.nf` keeps the human configuration's
`${params.ref_dir}/<file>`, and check 5 refuses the assembly until each is answered.

| File | Read by | Reached in this run? | Recommendation | Reason |
| --- | --- | --- | --- | --- |
| `review_scoring_defaults.yaml` (`lens$lenstools$lenstools_extract_review_evidence$config`) | `lenstools_review_lens_reports`, the review-evidence stage, called for every run (`lens.nf` 1520) | **Yes** (corrected below: not read by this RNA-only run) | **Decided 2026-10-10, as recommended.** Lives in: the run's `references/` (a copy, by the assembly commands), `lens.canine.config` (the value, written out), `raft_setup/references_placed_by_hand.tsv` (source and MD5). Copy `<RELEASE>/lenstools/src/review_scoring_defaults.yaml` into the run's `references/`, as `dummy_file` is placed, and record its checksum | It holds scoring settings, not species data. Upstream's `general_refs.py` (the species-independent script) fetches this exact path at tag `lens-v1.9.2`, and the release already holds that commit. **Its MD5 is `5ac7a73f…c4544d1a`, not the `c25015ac…dfbf1b` that `lens-human-refs/checksums.json` records**, so RAFT's own download would not match its own checksum. Which is right is not settled here |
| `oncogenic_virus_metadata.tsv` (`lens$viral$annotate_viruses$oncogenic_viral_metadata_tsv`) | `lenstools_add_viral_metadata` (`lens.nf` 1383) | **No** with the D-173 splice string: the stage runs only when the splice `species` matches human | **Decided 2026-10-10, as recommended.** Lives in: `lens.canine.config`. `${params.ref_dir}/NO_CANINE_BUILD/oncogenic_virus_metadata.tsv` | The stage is not selected. Upstream fetches it from `references/viral` branch `main`, which pins nothing, so nothing could be imported as a versioned build. The marker passes check 5 and makes the stage fail by name if a later choice selects it |
| `virus_unmasked.02ec8.fa` (inside `lens$viral$alns_to_viral_integrations$integration_ref`) | `alns_to_viral_integrations` (`lens.nf` 798 to 860) | **No**: it runs only when `integration_tool` is set, and the human value `""` survives | **Decided 2026-10-10, as recommended.** Lives in: `lens.canine.config`, inside `integration_ref`. `NO_CANINE_BUILD/virus_unmasked.02ec8.fa` | Same reasons: not selected, and upstream's source is an unpinned branch |

### B. The six human values that survive step 4

| Parameter | Human value | What it does | Reached? | Recommendation | Reason |
| --- | --- | --- | --- | --- | --- |
| B1 `lens$immuno$procd_fqs_to_dna_mhc_alleles$mhc_caller_tool` | `optitype_dna` | HLA typing from DNA | No: no DNA rows, and `Alleles` is given | **Decided 2026-10-10, as recommended.** Lives in: `raft_setup/allowed_values.tsv`. Leave it, listed in the allowed-values file | No task runs, so no value is more correct; changing it adds an untested line |
| B2 `lens$onco$alns_and_alleles_to_loh_hla$hla_loh_tool` | `lohhla` | HLA loss of heterozygosity, needs tumour DNA | No: runs only when the splice `species` matches human (`lens.nf` 701) | **Decided 2026-10-10, as recommended.** Lives in: `raft_setup/allowed_values.tsv`. Leave it, listed in the allowed-values file | Inert with the D-173 splice string. Its reference is already `NO_CANINE_BUILD/hla_fix.fasta` |
| B3 `lens$immuno$peps_and_alleles_to_antigen_stats_second_pass$species` | `human` | species for the second pMHC pass | No: that pass runs only when its `antigen_tool` is set, and it is `''` | **Decided 2026-10-10, as recommended.** Lives in: `lens.canine.config`. Set it to `dog`, the first-pass D-173 value | Costs nothing, and `main.nf` then holds no human species string that needs an exception |
| B4 `lens$onco$reports_to_ranked_reports$ranking_tool_parameters` | `--ensembl-release 103`, with `ranking_tool = 'vaxrank'` | vaxrank ranks the LENS report using MHCflurry and a `pyensembl` annotation | **Yes**: `ranking_tool` is not set by the canine file, so `vaxrank` survives and runs on every report (`onco.nf`, `lens.nf` 1495); `pyensembl` is `NO_CANINE_BUILD`, so the stage fails | **Decided 2026-10-10, as recommended; the user accepts the reports arrive unranked.** Lives in: `lens.canine.config`; the surviving `ranking_tool_parameters` in `raft_setup/allowed_values.tsv`. Set `ranking_tool = ''` | The store has no canine `pyensembl` cache, and vaxrank's Ensembl release was chosen for the human run. With `''`, `lens.nf` passes the unranked reports on (line 1501). This switches an arm off, so it is the user's (RAF-B04) |
| B5 `lens$qc$bams_to_sample_swap_check$sample_swap_tool` | `somalier` | sample-swap check against known SNP sites | **Yes**: `somalier_extract` runs on every BAM, `ar-` RNA rows included (`qc.nf`); its sites file is `NO_CANINE_BUILD`, so the stage fails | **Decided 2026-10-10, as recommended.** Lives in: `lens.canine.config`. Set it to `''` | No canine sites file exists, and with one sample per patient and no normal there is nothing to compare. `qc.nf` declares its outputs for an empty tool |
| B6 `lens$lenstools$lenstools_extract_review_evidence$reference_build` | `GRCh38` | a label written into each review-evidence record (`lenstools/src/metadata.py`) | **Yes**: the review stage runs for every run | **Decided 2026-10-10, as recommended.** Lives in: `lens.canine.config`. Set it to `ROS_Cfam_1.0` | It changes no computation, but `GRCh38` would mislabel every record of this run |

### C. The splice tool: NeoSplice in the canine file, `msnaf` in the human file

**Decided 2026-10-10, as recommended.** Lives in: `lens.canine.config` (the line is gone)
and `raft_setup/allowed_values.tsv` (`'msnaf'` matches the `snaf` marker of check 4). The
NeoSplice `splice_var_caller_parameters` and `splice_var_caller_ref` lines stay: the
decision named one line, and with the stage skipped both are inert.

* **Inert either way with the D-173 splice string.** `lens.nf` runs the splice stage only
  when `lens$splice$alns_to_splice_variants$species` matches human or mouse (line 576).
* **Recommendation: remove the NeoSplice line from `lens.canine.config`, so `main.nf` keeps
  upstream's `msnaf`.** A canine value suggests a configured, tested choice, and neither
  tool has a canine reference here. If the user ever selects the splice arm for dog, the
  tool is chosen then.

### D. The D-173 species strings against the human ones

**Decided 2026-10-10, as recommended:** the D-173 strings stay, and requirement 4's canine
branch is written with the other canine changes. No human string goes into the somatic or
seq_variation parameters. Lives in: `lens.canine.config` (unchanged), and the canine copy
once requirement 4 is commissioned and written.

* **D-173 strings (`canis lupus familiaris` in somatic and seq_variation):** somatic
  (`alns_to_som_vars`) and seq_variation (`make_phased_tumor_vars`) set `chrom_count` only
  for human or mouse strings. The workflow should then stop while Nextflow builds it,
  before any task starts (inferred, not run). **Cost: the canine branch of requirement 4
  must be written in the development clone and released before step 6.**
* **Human strings in those two parameters only:** the run starts, `chrom_count` is 25,
  and no DNA row reaches either stage. **Cost:** `main.nf` labels the run human in two
  places; check 4 needs two allowed-values entries; and a later run with DNA would use a
  human chromosome count without any error.
* **Human strings everywhere (splice, fusion, pMHC too): not a real option.** The human
  splice string turns on the splice, LOHHLA and viral-metadata stages, whose references
  are `NO_CANINE_BUILD`.
* **Recommendation: keep the D-173 strings and write requirement 4's canine branch with
  the other canine changes.** Step 6 already waits for a canine release: at `lens-v1.9.2`
  the stock MHCflurry stage removes every `DLA-` row (requirement 1), so a run of v0.1.1
  produces no predictions. The branch is small, and the contig counts it needs are
  already measured ("The contig counts `chrom_count` would read"). **What would change
  this:** if the user wants a smoke test of the stock release before any canine change,
  the human strings in those two parameters let it start.

### E. Found while writing the sheet: viral detection cannot be switched off

**Decided 2026-10-10: a gate in the canine copy** (requirement 7, below). No viral
reference is supplied, and the markers stay.

* **E1. `alns_to_viruses` runs for every `ar-` RNA row** (`lens.nf` 638, no species
  test). Its reference is `NO_CANINE_BUILD/virus_masked_hg38.fa`, so with
  `viral_workflow = 'virdetect'` it fails. `unaligned_fqs_to_virdetect_cds_counts` runs
  unconditionally too, on `NO_CANINE_BUILD/virus.cds.fa`.
* **Setting `viral_workflow = ''` does not help as far as I can read:** `alns_to_viruses`
  then invokes no process but still emits `star_map_virus.out`, which Nextflow refuses
  (inferred, not run).
* **So the viral arm needs either a viral reference for dog or a gate in the canine
  copy.** Decision 4 already lists viral detection as ruled out for dog; the fork
  requirements do not yet include the gate. Which is the user's; it blocks step 6, not
  anything earlier.

## Correction to row A1: this run does not read the review file (2026-10-10)

* **Row A1 says the review stage reads `review_scoring_defaults.yaml` in this run. It does
  not.** `lenstools_review_lens_reports` (`modules/tools/lenstools`, `lenstools.nf` line
  1276) branches the reports on the run name. Only runs matching `ad-|nd-` go to
  `lenstools_extract_review_evidence` and `lenstools_derive_review_flags`, which take the
  file. Every other run goes to `lenstools_review_rna_only`, which takes only
  `reference_build`. Both Hess runs are `ar-` only.
* **The decision is applied anyway, unchanged.** Check 5 still refuses an assembly whose
  `main.nf` names a file that `references/` does not hold, and a later run with DNA reads
  it. B6 (`reference_build`) is read by the RNA-only path, as the sheet said.

## Requirement 7: the canine copy gates the viral arm (2026-10-10)

The user chose on 2026-10-10 that the canine copy gates the viral arm, rather than
supplying a viral reference for dog. Their reasons:

* **Nothing exists to import in a pinnable form.** Upstream's viral references come from a
  `references/viral` branch that pins nothing, so not even the human files could be
  imported as a versioned build. A canine set would be a new versioned build, not a fetch.
* **The project asks no viral question.** A reference supplied only to let the stage run
  would put viral counts in the output. Nothing in the project asks for them, and a later
  reader could take them for a finding.
* **The canine copy needs a change anyway,** because the stock MHCflurry stage drops every
  `DLA-` row (requirement 1).

### Not written: the development clone holds no code

`/proj/bgvincentlab/users/dbortone/workflows_dev` is bound read-write and holds
`.allow_agent_work`, and nothing else. No repository has been cloned into it, so there is
no `lens.nf` to change. Cloning it is the user's host command (`create_dev_clone.sh`,
"The development clone, prepared"). **No canine change was written.** This is the
specification the next session applies once the clone exists.

### What the gate must do

Read at `modules/workflows/lens` `93cf1d76` (`lens.nf`), `subworkflows/viral`,
`subworkflows/neos`, `tools/lenstools` and `tools/subjoin` in release v0.1.1. Not run.

1. **A canine run calls neither `alns_to_viruses` nor
   `unaligned_fqs_to_virdetect_cds_counts`.** Today both are called without a test at
   `lens.nf` lines 638 and 649. Each starts `star_index_virus` on its reference even with
   no input rows, because the reference is its only input. So a gate on the input
   channel would not be enough: the calls themselves must be skipped.
2. **A human run is unchanged.** The stock calls stay in the other branch, word for word.
3. **The test is the splice `species` string,** the parameter every other species gate in
   `lens.nf` reads (lines 484, 576, 701 and others). The gate selects the canine branch
   when that string matches `[Cc]anis lupus familiaris`, the D-173 spelling. That leaves
   human and mouse on the stock branch.
   * **What would change this:** if the user wants an explicit switch instead, for example
     a new parameter for the viral arm, the gate reads that. That would add a name to
     `main.nf`, and the canine file would need to set it.
4. **The canine branch defines every channel the later code reads**, as `lens.nf` already
   does for the splice stage (lines 590 to 634). Nextflow refuses `alns_to_viruses.out`
   when that workflow was not called. In the canine branch:
   * `samtools_index_review_viral` is not called, and `review_viral_bams_and_bais` (line
     1518) is `Channel.empty()`;
   * `viruses_to_neos` (line 782) receives two empty channels in place of
     `unaligned_fqs_to_virdetect_cds_counts.out.viral_cds_counts` and `.viral_cds_alns`.
     It then starts no task: each of its processes takes a queue channel that is empty.
     Its outputs feed `join_run_match_no_match` (lines 899 and 952), `join_run` (line
     1051) and `lenstools_virus_funnel_wrapper` (line 1649), which all produce nothing
     from an empty side.
5. **Fail loudly, not silently.** The `NO_CANINE_BUILD/` markers in `lens.canine.config`
   stay as they are (`virus_masked_hg38.fa`, `virus.cds.fa`, and those of A2 and A3). If
   a later change takes a canine run down the stock branch, `star_index_virus` fails on a
   path that names the human file. The canine branch also writes one `log.info` line
   saying that the viral arm is not selected for this species, so the skip appears in
   `.nextflow.log`.
6. **Not used:** any viral reference, a canine parameter that names a human file, and
   `viral_workflow = ''`. With `''`, `alns_to_viruses` calls no process and still emits
   `star_map_virus.out`, which Nextflow refuses (read, not run). That reading stands.

### The two tests

* **Canine:** with the D-173 splice string, the workflow's DAG holds none of
  `alns_to_viruses:*`, `unaligned_fqs_to_virdetect_cds_counts:*` and
  `samtools_index_review_viral`.
* **Human:** with `homo sapiens`, it holds all three, as it does at `93cf1d76`.
* **How:** `nextflow run main.nf -preview -with-dag` on each parameter set, then a test
  that reads the process names from the DAG file. `-preview` builds the workflow without
  starting a task.
* **Where:**
  * **Neither test ran this session.** There is no clone to run them on.
  * **Expected to run in my container** once the clone exists. `nextflow` 26.04.6 and its
    Java run here from the release ("v0.1.1 at its host path"), and `-preview` needs no
    container and no input file. That is unverified until it runs.
  * **A real run of each direction needs the host.** That is step 6 for the canine one
    (D-120).

### What the gate does not cover

Each of these was read, not run.

* **A canine run with DNA would lose its reports at review.**
  * `lenstools_review_lens_reports` joins the viral BAMs with `join_run` (`lenstools.nf`
    line 1321). That is a `combine`, so an empty viral channel removes every `ad-`/`nd-`
    report, without an error.
  * `lenstools_extract_review_evidence` also stages the viral reference and its `.fai`
    for every such report, whether or not a viral BAM exists. So with a marker it fails
    by name.
  * **Neither applies to this project:** its runs are `ar-` only and take the RNA-only
    review path.
  * A DNA run of dog would need a change there too, and that change is not part of
    requirement 7.
* **Five more stages run without a gate on references that have no canine build.** In
  each, `lens.nf` calls the stage without a species test and passes it a
  `NO_CANINE_BUILD/` path:

  | Stage (`lens.nf` line) | Reference it is passed | On this run's path? |
  | --- | --- | --- |
  | `lenstools_filter_mutant_peptides` (1029) | `gencode.v37.pc_translations.fa`, and the CTA gene list | **yes**: every peptide passes through it before the report |
  | `selfs_to_neos`, CTA and self-antigens (752) | `cta_and_self_antigen.homo_sapiens.gene_list` | RNA rows |
  | `ervs_to_neos` (767) | `Hsap38.txt` (gEVE) | RNA rows |
  | `procd_fqs_to_fusions` with `starfusion` (654) | the CTAT library | RNA rows |
  | `calculate_agretopicity` (1164) | `antigen.garnish` as `blastp_db_dir`; it needs `dog.bdb` | every peptide |

  * Decision 4 already lists these arms as ruled out for dog (RAF-M05).
  * **What it did not say is that nothing switches them off.** I have not read inside each
    subworkflow whether a task actually starts.
  * Each is a choice like E: a canine reference, a gate in the canine copy, or (for
    fusion) `fusion_tool = ''`. **Which one is the user's** (RAF-B04). Until it is made,
    step 6 should fail at the first of them.
  * **Decided 2026-10-12;** see the next section, "The five ungated stages, decided".

### Whether this changes the assembly commands

**No.** The gate is code in the canine copy, and it reaches a run only through a release
the user cuts (D-190). `lens.canine.config` keeps its viral lines. Only the release path
in the commands changes, once a canine release exists.

## The five ungated stages, decided; and the run has no peptide source (2026-10-12)

The user decided the five stages of "What the gate does not cover" on 2026-10-12 (the
Meta-Agent's inbox item of that date). This section gives each decision, what it needs, and
what reading the code for it turned up. Read in release v0.1.1: `modules/workflows/lens`
`93cf1d76`, `subworkflows/{fusion,neos,immuno,seq_variation,somatic}`, `tools/lenstools`,
`tools/subjoin`, and `lenstools` `5ee0b826`. Two Nextflow behaviours were run, in toy
pipelines of a few lines each with the release's Nextflow 26.04.6, in my container
(not kept: `scratch/` is not committed); no LENS code ran.

| Stage | Decision (2026-10-12) | What it needs | Where |
| --- | --- | --- | --- |
| Gene fusions | Off, by `fusion_tool = ''` | `''` is not enough; requirement 8 makes it a switch | `lens.canine.config` (set), requirement 8 |
| CTA and self-antigens | Gated by species; no CTA list imported | Requirement 9, which also gives the peptide filter an empty CTA list | requirement 9 |
| ERVs | Gated by species | Requirement 10 | requirement 10 |
| Mutant-peptide filter | Runs, against the dog proteome | `pep.all` 107, imported; lenstools cannot read it as served | the store; "The proteome is imported" |
| Agretopicity | Gated; no `dog.bdb` | Requirement 11 | requirement 11 |

### Read this first: as decided, no stage produces a peptide

* **No antigen source of this run produces a peptide.**
  * Off by decision: CTA and self-antigens, ERVs and fusions (2026-10-12), viral
    (requirement 7).
  * Off by the D-173 splice string: splice neoantigens (`lens.nf` 576 runs them only for
    human or mouse).
  * SNV and indel neoantigens take their variants only from DNA. `alns_to_som_vars` reads
    `alns_to_dna_procd_alns`, fed by manifest rows whose method matches
    `dna|DNA|wes|WES|wxs|WXS|WGS|wgs` (`lens.nf` 301 to 356). The sheet has two RNA-Seq rows.
* **So MHCflurry, the peptide filter and the report receive no peptide.** Each group still
  reaches `combine_peptide_fastas` (`lens.nf` 970), carrying only `dummy_file`, which
  `join_run_base` puts in place of the empty CTA side (`subjoin.nf` 459 to 462). Whether the
  run then finishes with empty reports or fails on an empty input was not read to the end.
  Either way it predicts nothing.
* **The derived VCF has no way in.** `DH82-L01` asks for the spreadsheet-derived VCF to run
  through the canine LENS. At `lens-v1.9.2` nothing reads a supplied VCF:
  * `lens.nf` has no parameter that names one, and the release holds only the
    `lens-human-fastqs` configuration;
  * the SNV and indel arm (`som_vars_to_neos`, `neos.nf` 60 on) builds mutant transcripts
    from phased germline and tumour VCFs, which LENS derives from the `nd-` and `ad-` BAMs.
* **Each arm was switched off for a reason that stands.** What no earlier section said is
  that together they leave the run nothing to predict on. This is a configuration fault, not
  a pipeline defect. Resolving it is the user's (RAF-B04); the options are under "Tumour-only
  WES" below. Outbox item of 2026-10-12.

### The proteome is imported, and lenstools cannot read it as served

* **The build:** `canis_lupus_familiaris/ROS_Cfam_1.0/proteome/ensembl-107/`, with
  `BUILD.yaml` and a `README.md` that names it.
  * Source:
    `https://ftp.ensembl.org/pub/release-107/fasta/canis_lupus_familiaris/pep/Canis_lupus_familiaris.ROS_Cfam_1.0.pep.all.fa.gz`.
    Only `pep.all` was fetched, not the `pep.abinitio` file beside it.
  * 10,045,565 bytes, SHA-256
    `5da48671a3dcfed1cf08f74c04535f97bc993c685619cf025997afedfc2c9746`.
  * Ensembl's `CHECKSUMS` sum `10755 9811` matched in staging. `gzip -t` passed. The SHA-256
    was computed again on the copy in the store, and agrees with `BUILD.yaml`.
  * `index.tsv` regenerated (11 builds); `build_index.py --check` exits 0 and its self-test
    passes.
* **It fits the annotation of decision 1.** It holds 43,525 proteins. Their transcript
  identifiers, versions stripped, are exactly the 43,525 transcripts with a CDS in the 107
  GTF.
* **lenstools cannot read it as served, for two reasons** (`filter_peptides`,
  `pep_utils.py` 1734):
  1. **The headers.** For every protein, before any peptide is read, the code takes
     `header.split('|')[-2]` as the gene symbol; it also reads `[1]` as the transcript and
     `[2]` as the gene. That is the field order of GENCODE `pc_translations` headers. No
     Ensembl `pep.all` header contains `|` (0 of 43,525), so the first protein raises
     `IndexError` and the stage fails.
  2. **The compression.** The proteome is read with Biopython's `SeqIO.parse(path,
     'fasta')`, which reads text. The store keeps the file gzipped, as Ensembl serves it.
  * Read, not run: Biopython is not in my image. The header count was taken on the file.
* **Three ways to give the stage a readable file. Decided 2026-10-12: way 2 (D-210),** in
  "The canine bundle carries the readable proteome" below:
  1. **A derived store build:** uncompressed, headers rewritten into the GENCODE field order
     from the Ensembl fields `transcript:`, `gene:` and `gene_symbol:`. 6,291 proteins have
     no `gene_symbol:`, so the rewrite must say what goes in that field. It needs a request
     (RAF-M07), and names this build as its parent.
  2. **The same file inside the canine LENS bundle `ensembl-116-107-1`.** The bundle is not
     built yet, and its host script already derives the uncompressed 107 GTF (D-182).
     `${params.ref_dir}` is the bundle, so the stage would find the file the way it finds
     the GTF. It changes what the bundle holds, which D-182 decided.
  3. **A parser change in the canine `lenstools`.** The stage runs
     `python3 /opt/lenstools/lenstools.py` inside the lenstools image, so the change reaches
     a run only through a new image. It is the costliest of the three.
  * **My recommendation: 2.** It adds no new build to the store and no new image, and
    the bundle is where every other file under `${params.ref_dir}` comes from.
* **`lens.canine.config` keeps the marker for `pep_ref`,** with a comment, until a readable
  file exists. The SNV and indel `pep_ref` parameters keep theirs too: how those stages
  parse the proteome was not read, and no DNA row reaches them.

### The filter with a proteome and no CTA list

* **What the list does in the stock code.** The CTA genes are removed from the proteome
  before the search. A mutant peptide found only in a CTA protein is kept; one found in any
  other protein is removed. A `CTA/SELF` row gets the transcripts and genes that encode it.
* **With the marker, the stage fails on every report.** A `path` input that names a missing
  file is staged as a broken link, and the task fails (toy run: exit status 1).
* **With an empty list, it runs.** The code loads an empty set, so every protein is
  searched. With the CTA arm gated no `CTA/SELF` row exists, so the annotation branch is
  never taken.
* **What that changes for the user.** Without a list, a mutant peptide that also occurs in a
  cancer-testis protein is removed, where the human run keeps it. That follows from
  decision 1 (no CTA list), not from a new choice.
* **So the CTA argument needs its own gate,** in requirement 9: the canine branch passes
  `params.dummy_file`, the empty `references/dummy_file` the assembly already places.

### Fusion: `fusion_tool = ''` is not enough on its own

* **With `''`, `procd_fqs_to_fusions` calls no process and emits each of its outputs as the
  string `''`** it was initialised to (`fusion.nf` 229 to 237, emitted at 426 to 434).
* **Nextflow turns that string into a channel holding one item, `''`.** Toy run: the emitted
  object is a `DataflowVariable` and yields one empty string.
* **Two processes take that channel directly with a tuple input, and reject it:**
  `fusions_to_extracted_reads` (`lens.nf` 1106) and `starfusion_fusions_to_fusion_txs`
  (`seq_variation.nf` 429, inside `fusions_to_neos`). Toy run: "Input tuple does not match
  tuple declaration", and the run stops.
* **The same `''` also reaches `join_run`,** where `combine` appends it to every row (toy run:
  `[p, ar-1, d, ]`), and the fusion funnel.
* **So fusion needs a gate as well: requirement 8.** `fusion_tool = ''` is set in
  `lens.canine.config` now, as decided. Until the canine release carries requirement 8, a run
  fails at `fusions_to_extracted_reads`, where before it failed at STAR-Fusion's CTAT marker.

### ERV: nothing fails today, and the gate still does work

* **With this file's settings, no ERV task can fail.** `normal_control_quant` and
  `tpm_threshold` are `''`, so `ervs_to_neos` takes its third branch. That branch needs an
  `nr-` quantification through `.first()` (`neos.nf` 285 to 289). There is no `nr-` row, so
  no ERV filter task starts and the gEVE marker is never read.
* **But `samtools_coverage_erv` runs on every `ar-` transcriptome BAM** (`neos.nf` 258), for
  nothing.
* **A later canine run with a normal RNA row would reach the gEVE marker and fail.**
* Requirement 10 makes the skip explicit, as decided.

### Requirements 8 to 11, specified

Written as requirement 7 is: what the change must do, and its tests. None is written: the
development clone does not exist yet. It goes in
`/proj/bgvincentlab/users/dbortone/workflows_dev/repo` (below), and implementing these is a
later inbox item (RAF-U11).

**Common to 9, 10 and 11.** The test is the splice `species` string matching
`[Cc]anis lupus familiaris`, as in requirement 7. A human or mouse run takes the stock branch,
word for word. Each skipped call leaves one `log.info` line naming the arm and the reason.
Each `NO_CANINE_BUILD/` marker stays in `lens.canine.config`, so a later change that sends a
canine run down the stock branch fails by name.

#### Requirement 8: `fusion_tool = ''` turns the fusion arm off

* **Tests the tool, not the species.** The user chose the setting as the switch. A human run
  with `starfusion` is unchanged.
* **What it must do:** when `fusion_tool` is empty, `procd_fqs_to_fusions` emits
  `Channel.empty()` for each of its eight outputs in place of `''`. With a tool set, nothing
  changes.
* **What follows, read:** every consumer then receives an empty queue channel and starts no
  task. `fusions_to_neos` feeds `groups_fusions_peps_join_run`, a match/no-match join, so
  each group passes on without fusion peptides. The fusion funnel and the read-count joins are
  `combine`s, which yield nothing from an empty side.
* **Tests:**
  * a Nextflow test that includes the canine `procd_fqs_to_fusions`, calls it with `''` and
    one `ar-` row, and asserts that each output counts 0 and that a tuple-input process fed
    from `fusions` starts no task;
  * with `starfusion` and the human species, `-preview -with-dag` holds
    `procd_fqs_to_fusions:starfusion_hs`.
  * Both are expected to run in my container (no container image, no input data).

#### Requirement 9: CTA and self-antigens skipped for dog; the filter gets an empty CTA list

**Replaced on 2026-10-14.** The user switched the arm on. Requirement 9 as it now stands is in
"Requirement 9, rewritten: the cancer-testis arm runs on the lab's eight entries (2026-10-14)".
The text below is the off-gate as specified on 2026-10-12, kept as history; it is not to be written.

* **What it must do:**
  * In the canine branch, `selfs_to_neos` (`lens.nf` 752) is not called. Its three outputs
    become `Channel.empty()`:
    * `self_antigen_c1_nts` and `self_antigen_c1_peptides`, which feed `join_run_base` joins
      that pass each group on with `dummy_file` (`lens.nf` 885, 917);
    * `expressed_ctas`, read only by the CTA funnel, which already runs only for human
      (`lens.nf` 1652).
  * `lenstools_filter_mutant_peptides` (`lens.nf` 1029) receives `params.dummy_file` as its
    CTA list in the canine branch, and the stock parameter otherwise.
* **Today, without it:** `lenstools_filter_expressed_self_genes` starts for every `ar-` row
  and reads the CTA marker (`neos.nf` 346), so it fails.
* **Tests:**
  * canine `-preview -with-dag` holds no `selfs_to_neos:*`; human holds them;
  * `lenstools.py filter-peptides` on a three-protein proteome in the readable header form
    and an empty list: a peptide found in any protein is removed. This needs Biopython, so it
    runs in the lenstools image, not in mine.
  * Which file the filter was given is visible in each task's `.command.sh`. The first real
    run shows it (step 6, D-120).

#### Requirement 10: ERVs skipped for dog

* **What it must do:** in the canine branch, `ervs_to_neos` (`lens.nf` 767) is not called.
  `erv_c1_nts`, `erv_c1_peptides`, `funnel_info` and `covered_ervs` become
  `Channel.empty()`. The first two feed match/no-match joins (`lens.nf` 892, 924); the last
  two feed the ERV funnel, whose `join_run` yields nothing from an empty side.
* **Tests:** canine `-preview -with-dag` holds no `ervs_to_neos:*`, `samtools_coverage_erv`
  included; human holds them.

#### Requirement 11: agretopicity skipped for dog

* **What it must do:** in the canine branch, `calculate_agretopicity` (`lens.nf` 1164) is not
  called. The `.branch` at line 1175 reads `lenstools_combine_read_counts.out.pmhcs_with_read_counts`
  in its place.
* **What the report then lacks, read:** `add_agreto_metadata` appends
  `mhcflurry_agretopicity` and a status column (`metadata.py` 3585 to 3611, and its inline
  script). I found no column it removes, and no other reader of those columns in `lens.nf`,
  `lenstools.nf` or `lenstools/src`, except the run QC summary. That summary lists them as
  important and records a missing one as `MISSING_COLUMN` at level `INFO`
  (`lenstools.nf` 2212). So each run's QC summary itself says the column is absent.
* **Tests:** canine `-preview -with-dag` holds no `calculate_agretopicity:*`; human holds
  them.

### A DNA run's reports at review: a requirement only if a DNA path is chosen

* **Not a requirement of this run.** Its reports are `ar-` only and go to
  `lenstools_review_rna_only`, which joins nothing.
* **It becomes requirement 12 on the day the user chooses any DNA path,** and stays separate
  from requirement 7.
* **Requirements 7 and 8 widen it.** `lenstools_review_lens_reports` adds the STAR-Fusion
  predictions, the chimeric junctions and the viral BAMs to each `ad-`/`nd-` report, each by
  `join_run` (`lenstools.nf` 36 to 38, 1311 to 1324), which is a `combine`
  (`subjoin.nf` 368). Under requirements 7 and 8 all three are empty for dog, so every such
  report is removed at the first of them, without an error.
* **What it would have to do:**
  * keep a report that has no match in those three joins, as the `groups_*` joins do,
    filling the missing evidence with `params.dummy_file`;
  * give `lenstools_extract_review_evidence` `params.dummy_file` for the viral reference and
    its `.fai` when `has_viral` is false. Today it stages the reference for every report
    (`lenstools.nf` 1341 and 1342), so the marker fails it.
  * Whether the evidence extractor accepts a dummy fusion input was not read.

### Tumour-only WES: what it can and cannot drive

* **In stock LENS, tumour WES with no normal yields no somatic variant, so no SNV or indel
  peptide.** It can drive alignment and DNA QC, and nothing that reaches a report.
  * **Somatic calling needs a pair.** `alns_to_som_vars` joins each `ad-` BAM to its
    patient's `nd-` BAM with `norm_tumor_join_run`, a `combine` (`somatic.nf` 301). With no
    `nd-` row, no pair forms and no caller task starts.
  * **Germline calling and phasing read the normal.** `make_phased_germline_vars` keeps
    `-nd-` BAMs (`seq_variation.nf` 169). The SNV and indel arm needs the phased germline
    and tumour VCFs this produces.
  * **Even the parts that start would fail on markers.** `htslib_bgzip_ref(bed)`
    (`somatic.nf` 309) starts on the exome BED whatever the pairs, and that BED is a
    `NO_CANINE_BUILD` path. The panel of normals, gnomAD, ExAC and dbSNP are also absent for
    dog (decision 4).
  * Purity and copy number take the pair as well; read only at the call sites
    (`lens.nf` 664 to 686).
* **What would make the WES feed LENS.** Each is the user's choice, and none is small:
  1. **An entry point for a supplied VCF into the SNV and indel arm** (a new requirement). It
     serves the derived VCF now (`DH82-L01`) and a tumour-only call made outside LENS later.
     It must also say what replaces the phased germline VCF, which the arm reads from the
     normal; without one, the mutant transcript would be built on the reference sequence.
     That is a design choice for the user.
  2. **A tumour-only mode inside the canine somatic stage,** for example Mutect2 without a
     normal. Its germline filtering rests on a panel of normals and population allele
     frequencies, and dog has neither in the store. So its calls would keep germline
     variants that a matched normal would remove.
  3. **Neither.** The WES serves only the targeted follow-up of `DH82-F01` and `DH82-F05`,
    outside LENS.
* **What deferring the WES costs: nothing this configuration would otherwise produce.**
  * RNA-only, the run predicts nothing (above). The WES without a normal adds nothing to that
    unless option 1 or 2 is built.
  * Deferral does not avoid the real gap: some way for variants to enter the run. Option 1
    closes it for the derived VCF whether or not the WES is ever used.
  * What deferral does give up: the derived VCF's variants cannot be checked against reads
    the project holds. Whether that matters is the Hess project's (`DH82-F01`).
  * An RNA-only run that stays as decided gives the STAR alignments, expression and QC, with
    no prediction.

### Where the development clone goes

* **`/proj/bgvincentlab/users/dbortone/workflows_dev/repo`.** The user runs
  `create_dev_clone.sh` with that path; the command is with them. That directory is the
  `workflows_dev` bind, already read-write for me and already holding `.allow_agent_work`.
  The clone goes in `repo/` because the script refuses a destination that exists.
* **The proposal of "Where the clone sits, proposed" is not adopted.** Moving the clone to
  `agent_resources/workflows/repo` is a tidy for whenever the next job-system release is
  cut. Nothing waits for it.
* On 2026-10-12, `workflows_dev/` held only `.allow_agent_work`.

### What stands between here and step 6 (2026-10-12)

**Superseded later on 2026-10-12** by the list at the end of "A supplied VCF, the readable
proteome, the clone and the WES".

This replaces the 2026-10-10 list. Items that a later one depends on come first.

1. **Decide where this run's peptides come from.** The user's (RAF-B04). Without a decision,
   step 6 runs and predicts nothing. The options are 1 to 3 of "Tumour-only WES"; option 1
   adds a requirement to item 4.
2. **Clone the development clone** into `workflows_dev/repo`. The user, one command.
3. **Choose how the proteome reaches the stage in a readable form** (routes 1 to 3 of "The
   proteome is imported"). Then `pep_ref` names that file.
4. **Write the canine changes in the clone,** as inbox items commission them: requirements 1,
   3, 4, 5, 7, 8, 9, 10 and 11, and any that items 1 and 3 add. Requirement 2 is not on
   `raft run`'s path. Requirement 12 only with a DNA path.
5. **Build the canine LENS bundle `ensembl-116-107-1`** on the host (D-182); with route 2 of
   item 3, it also holds the proteome.
6. **Cut the canine release.** The user (D-190).
7. **Settle how the clone FASTQs reach `inputs/fastqs`.** Not yet read.
8. **Assemble on the canine release,** then my check.
9. **Step 6: `raft run --project-id lens_01`** with the user's Slurm profile (D-120).

## A supplied VCF, the readable proteome, the clone and the WES (2026-10-12, D-209, D-210)

Two Meta-Agent items of 2026-10-12 decided the peptide source (D-209) and the proteome's
route (D-210), reported the development clone, and gave the WES path. Code was read in the
development clone, which is the `lens-v1.9.2` fork point (verified below): `lens.nf`
`93cf1d76`, `neos.nf` `10db6572`, `seq_variation.nf` `022aeae8`, `somatic.nf` `ddf1483f`,
`subjoin.nf` `b2f233f8`, `lenstools.nf` `deba200c`, `lenstools` `5ee0b826`. No LENS code ran.

### Read this first

* **The WES is one sample of the DH82 line, not the two clones.** One pair of FASTQs,
  `VOR26040001_S5`, which VetOmics' report and the 2026-09-24 email describe as DH82. No
  normal, no capture kit. Inventory in `SAMPLES.md`. Outbox item, so the user hears it first.
* **The derived VCF cannot enter as it stands.** `A007` carries the vendor's annotation
  against CanFam3.1 transcripts, none of which is in the 107 GTF, and it has no sample
  column. Requirement 13 re-annotates it with LENS's own snpEff and gives it one.
* **A canine run fails today at the exome BED marker, whether or not it has DNA.**
  `alns_to_som_vars` is called unconditionally (`lens.nf` 344). Inside it,
  `htslib_bgzip_ref(bed)` (`somatic.nf` 309) starts on `params...alns_to_som_vars$bed`,
  which is the `NO_CANINE_BUILD/hg38_exome.bed` marker. Read, not run. This needs a decision
  (below, "What stands between here and step 6").
* **The development clone is sound: 99 of 99 repositories at the fork point.**

### The development clone: verified, 99 of 99

* **It finished.** `workflows_dev/repo/` exists and `repo.incomplete` does not. Its
  `README.md` records the run: 2026-10-12, 09:33:05Z to 09:35:30Z, on `c0301.ll.unc.edu` as
  `dbortone`, git 2.47.3.
* **It was made by the files in this repository.** The README records:
  * `create_dev_clone.sh` SHA-256 `781e0ae0…c099f85b`, the script as committed;
  * the fork-point table `3ce1009c…eeeca5a5`, as committed;
  * `repositories.tsv` `1393c9a1…3a503a`, as committed.
* **Every repository checked, not a sample.** For each of the 99 table rows:
  * HEAD equals the table's commit: 99 of 99;
  * the tree hash and the tracked-file count equal the README's record: 99 of 99;
  * `git status --porcelain` is empty: 99 of 99.
  * 99 `.git` directories; no mismatch to report.
* **So implementation is unblocked.** Not started this session. The first I would write is
  requirement 8 (fusion): specified, on the run's path, and testable here with
  `nextflow -preview`. Then 9, 10, 11 and 7. Requirement 13 waits on the germline choice
  below, and starts by reading the subjoin question it names.

### Requirement 13: a supplied VCF enters the SNV and indel arm (D-209)

Requirement 12 stays reserved for a DNA run's reports at review.

**What the arm reads, today.**

* `som_vars_to_neos` (`neos.nf` 60) takes, per patient:
  * the snpSift-filtered SNV or indel VCF;
  * the tumour phased VCF and the germline phased VCF;
  * the `ar-` transcript quantifications.
* **The expression filter matches annotation to quantification exactly.**
  `filter-expressed-variants` keeps a record only if field 7 of one of its `ANN` entries,
  the transcript, is among the expressed transcript IDs (`var_utils.py` 241 to 264).
* **A variant missing from the tumour phased VCF makes no peptide.**
  `lenstools_make_variant_specific_vcfs` (`lenstools.nf` 2649) reads each variant's GT and
  PS from the tumour phased VCF. For a variant found there, it takes from both phased VCFs
  the variant, every record sharing its PS, and every homozygous-alternate record on the
  chromosome. `bcftools consensus` then builds the tumour and the normal transcript.
* **The peptide code finds a protein by transcript**, in `pep_ref` header field [1]
  (`pep_utils.py` 128, 183). That is why the bundle's proteome strips the version there.

**What the supplied VCF lacks.** `A007`, `vetomics_candidates.ros_cfam_1_0.vcf`, 280 records:

* **No sample column**, so no GT and no PS.
* **The vendor's `ANN`, computed on CanFam3.1.** It names 262 distinct transcripts, and none
  is in the 107 GTF. Kept as delivered, every record would fail the expression filter, with
  no error.
  * `A017` holds the release-107 consequences, but as a table, not as `ANN`.

**What the change must do,** in the canine copy, with the human path unchanged:

1. **Read one new parameter** (proposed name: `params.lens$neos$supplied_som_vars`). It names
   a TSV with two columns, `Patient_Name` and the VCF's path. An empty value keeps the stock
   behaviour.
   * For Hess, both rows, `9-15` and `PN62`, would name `A007`.
   * The VCF is of the DH82 line. It does not show that each clone carries each variant, and
     the expression filter tests that the transcript is expressed, not that RNA reads carry
     the alternate allele.
2. **Prepare each VCF:**
   * remove `INFO/ANN`;
   * add one sample column for the patient's tumour, with GT as the germline option below
     sets it;
   * keep the `ID` (`DH82Vnnnn`) and the provenance `INFO` fields, so a peptide traces back
     to its spreadsheet row (`DH82-V06`).
3. **Annotate and filter it with the stock `vcfs_to_annotd_snv_indel_filtd_vcfs`**: snpEff
   with the bundle's `ROS_Cfam_1.0.107` database, then the configured snpSift filters. The
   consequences are then LENS's own, against release 107.
4. **Feed `snvs_to_neos` and `indels_to_neos`** the filtered VCFs, the tumour VCF and the
   germline VCF of the chosen option, in place of the DNA-derived channels. Only when the
   parameter is set.
5. **Join under a run name the subjoin network knows.** That network is built from the
   manifest alone (`subjoin_pat_net`, `subjoin.nf` 1 to 36).
   * Whether a run name with no manifest row can join was not read. It is the first thing to
     read.
   * If it cannot, the VCF has to enter as a manifest row. That changes `samples.tsv`, and is
     the user's choice.

**Tests:**

* canine `-preview -with-dag` with the parameter set: the DAG holds the snpEff annotation of
  the supplied VCF and no somatic caller; human: unchanged;
* a three-record toy VCF and a toy GTF through the preparation step: each record gets a
  sample column, no `ANN`, and its own `ID`;
* the real snpEff and lenstools steps run only in their images, so on the host (step 6).

### The phased germline VCF: three ways to fill it, none chosen

**Decided 2026-10-12 (D-211): A, header-only.** What that changes is in "Requirement 13
decided, its input contract, the bwa index, and further proteomes" below.

**What the arm does without one.** It cannot run with none: a missing file fails the task.
With an empty one (a header and a sample column):

* the normal transcript is the reference sequence;
* the tumour transcript is the reference plus the variant, and any homozygous supplied
  variant in the same transcript.

Each way below says what goes in the germline VCF, and the tumour VCF that goes with it.

| | What it uses | What the peptides are built on | Cost |
| --- | --- | --- | --- |
| **A** | nothing: a header-only germline VCF; tumour VCF = the supplied records, GT `0/1`, no PS | the reference sequence plus one supplied variant | one small process; no image, reference or compute |
| **B** | each clone's tumour RNA: call variants on the `ar-` STAR BAM, phase with WhatsHap on the RNA reads | each clone's own expressed sequence around the variant | a new canine subworkflow and its tests, about two sessions; hours of compute per clone |
| **C** | the WES: align it, call germline variants on it as if it were the normal, phase | the DH82 line's sequence around the variant | a DNA row, which is the user's undecided scope, and a `bwa-mem2` index the store lacks |

* **A: what it does to the peptides.** A peptide is wrong where a DH82 germline variant, or
  a second somatic one, lies inside its span: 33 nt for an 11-mer.
  * Then the predicted peptide may not exist in DH82, and the real one is missing.
  * Elsewhere it is the same peptide B or C would give.
  * GT `0/1` for every record keeps each peptide to one supplied variant. GT `1/1` where the
    reported allele fraction is near 1 would let homozygous neighbours in. That is a
    scientific choice and is not proposed.
* **B: what it does, and what it costs.**
  * It gives the sequence that is actually transcribed, and only where the expression filter
    looks anyway.
  * Calls on tumour RNA mix germline and somatic variants. Allelic imbalance and RNA editing
    add false ones.
  * The fork has `gatk_haplotypecaller` but no `SplitNCigarReads`, which GATK's RNA calling
    needs; that would be a new process and image.
  * Phasing on RNA reaches only as far as a read pair.
  * Requirement 4 (`chrom_count` for dog) is needed by `whatshap_by_chr`.
  * Not a LENS route: a canine addition.
* **C: what it does, and what it costs.**
  * It is closest to the stock design, but the WES is the line, not the clones.
  * Tumour DNA shows loss of heterozygosity: VetOmics reports 2,835 LOH events, and
    heterozygous germline sites are lost there.
  * The supplied variants must be removed from its germline calls. Otherwise each would sit
    in both transcripts, the two FASTAs compare equal, and the code deletes them
    (`lenstools.nf` 2732): no peptide.
  * It ties D-209 to the WES decision. Also needs an exome BED for calling, and aligning
    68.7 million pairs.
* **Not offered: population variants** (Ensembl 116's variation VCF). They are other dogs'
  alleles, not DH82's.
* **My proposal: A for the first run, B if the candidates justify it, C only with a DNA
  decision.**
  * A is the arm's own behaviour with an empty germline VCF, and costs nothing to run.
  * Its error is confined to candidates with a neighbouring variant in the peptide's span.
    The `DH82-F01` inspection of promising candidates reads exactly that region, and RNA
    reads show the neighbours.

### The canine bundle carries the readable proteome (D-210)

* **`build_lens_bundle.sh` now derives it,** from the store build
  `ROS_Cfam_1.0/proteome/ensembl-107`, whose SHA-256 it checks first, as for the other two
  parents. The store build is not changed.
  * File: `Canis_lupus_familiaris.ROS_Cfam_1.0.107.pep.all.gencode_headers.fa`. The name says
    the headers are not Ensembl's.
  * Steps: `gzip -dc`, then `awk -f rewrite_pep_headers.awk`. The awk program is copied in
    beside the staging record, so the command reruns from there.
* **The header rewrite, field by field** (GENCODE `pc_translations` order):

  | Field | Written | From the Ensembl header |
  | --- | --- | --- |
  | [0] | protein ID, with version | the first word |
  | [1] | transcript ID, version removed | `transcript:` |
  | [2] | gene ID, version removed | `gene:` |
  | [3], [4], [5] | `-` | nothing: Havana gene, Havana transcript, transcript name |
  | [6] | gene symbol; the gene ID of [2] where there is none (the user, D-210) | `gene_symbol:` |
  | [7] | protein length | the residues of the sequence lines |

  * **Why the versions go:** the SNV and indel code looks proteins up by [1], using the GTF's
    `transcript_id`, which Ensembl writes without a version. `filter-peptides` reads [1], [2]
    and [-2], which is [6].
  * The program refuses a header with no `transcript:` or `gene:`, a field holding `|`, and an
    empty input.
* **Run here on the real store file** (mawk 1.3.4):
  * 43,525 records; 6,291 take the gene ID as symbol;
  * every header has 8 fields;
  * the transcript set equals the 43,525 transcripts with a CDS in the 107 GTF;
  * sequence lines byte-identical to the source (equal MD5);
  * output 30,702,295 bytes, SHA-256 `25129ee5fbdec56b846056dfc36d87432a8928175d4c05863bc0228bccc124df`.
    The host run should give the same bytes; I compare at import.
* **At import, `BUILD.yaml` records the transformation:** the parent build and its SHA-256,
  the two commands, the awk program and its SHA-256, this field table, and the fallback count.
  Then the file can be regenerated from the store build alone.
* **The configuration names it.** All three `pep_ref` parameters in `lens.canine.config`
  (SNV, indel, peptide filter) now name this file. It is missing until the bundle is in the
  store, as the GTF is. The assembly gains one `load-reference` line (above).
* **Tests:** `test_build_lens_bundle.py` checks the rewrite on three records, one with no
  symbol and one on two lines, and refuses a header without a transcript and a proteome with
  the wrong checksum. `test_decision_sheet_applied.py` holds the three `pep_ref` values to the
  bundle's name. 113 tests pass.
* **Way 3 is the real fix, deferred.** The parser hard-codes a GENCODE layout, and the canine
  copy exists to remove human assumptions. It needs a new lenstools image to reach a run.
  **Raise it again when a lenstools image is cut for another reason.** It is listed under
  "Upstream behaviours" so it is not lost.

### The WES against real files: what it can drive, and deferral priced

The inventory is in `SAMPLES.md`. In short: one exome of the DH82 line, 68.7 million read
pairs of 101 bases, one lane, no normal, no kit named.

* **What it can drive, in LENS:**
  * with an `ad-` row, alignment and DNA QC, and nothing that reaches a report (stock somatic
    calling needs a normal: "Tumour-only WES" above);
  * with requirement 13 way C, the germline context of the peptides.
* **What it cannot:**
  * somatic calls without a normal, in stock LENS;
  * a tumour-only call that removes germline variants: dog has no panel of normals and no
    allele-frequency resource on ROS_Cfam_1.0;
  * anything per clone: the sample is the line.
* **What each missing canine reference would take.** None requested (RAF-M07).

  | Reference | What exists | What it would take |
  | --- | --- | --- |
  | `bwa-mem2` index of ROS_Cfam_1.0 | none in the store | built from the 116 FASTA; one large-memory job |
  | capture target BED | the kit is not named | the kit's name from VetOmics, then its BED; the bundle's coding-exon BED is a stand-in, not the targets |
  | known sites, for base recalibration | Ensembl 116 variation VCF (dbSNP 151 remapped, EVA; 525 MB) | an import request; optional |
  | panel of normals | none published for dog | normal dog exomes, then `CreateSomaticPanelOfNormals` |
  | germline allele frequencies | none on ROS_Cfam_1.0; Dog10K is on CanFam4 | a liftover, or none |

* **Recommendation, for the user to decide: defer the WES inside LENS.**
  * Run RNA plus the supplied VCF (D-209), with way A or B.
  * **What deferral costs:** the run cannot check the supplied variants against WES reads.
    `DH82-F01` then needs the WES aligned outside LENS for the promising candidates. That is
    one `bwa-mem2` index and one alignment, which can be done when candidates exist.
  * **What deferral gives up:** way C only.
  * **Worth asking VetOmics now, at no cost:** the capture kit, and whether they will send
    their own VCF or BAM.

### What stands between here and step 6 (2026-10-12, second list)

**Superseded later on 2026-10-12** by the third list, at the end of "The somatic stage is gated,
and the self-filter reads three dogs".

This replaces the list earlier today. The peptide source (D-209), the clone and the proteome's
route (D-210) are settled. Items a later one depends on come first.

1. **Choose how the germline VCF of requirement 13 is filled:** A, B or C above. The user.
   **Decided 2026-10-12: A (D-211).**
2. **Choose how the somatic stage gets past the exome BED marker.** The user, because
   decision 4 kept the marker on purpose. **Decided 2026-10-12: the gate (requirement 13,
   step 6).** Either:
   * name the bundle's `ROS_Cfam_1.0_exome.bed` (protein-coding exons, not a capture kit)
     at `alns_to_som_vars$bed`, a configuration change only; or
   * a gate in the canine copy that skips `alns_to_som_vars` with no DNA row, a new
     requirement.
   * Until then, step 6 stops there, before any peptide.
3. **Write the canine changes in the clone,** as inbox items commission them: requirements
   1, 3, 4, 5, 7, 8, 9, 10, 11 and 13, and the gate if item 2 chooses it. Requirement 13
   first reads whether a run with no manifest row can join.
4. **Build the canine LENS bundle on the host:** `build_lens_bundle.sh`, which now also writes
   the proteome. I verify the staged files and import them with `BUILD.yaml`.
5. **Cut the canine release.** The user (D-190).
6. **Settle how the clone FASTQs reach `inputs/fastqs`.** Not yet read.
7. **Assemble on the canine release,** then my check. With the bundle in the store, I expect
   no finding.
8. **Step 6: `raft run --project-id lens_01`** with the user's Slurm profile (D-120).

* The WES scope is not on this path. It stays the user's, deferred or not.

## Requirement 13 decided, its input contract, the bwa index, and further proteomes (2026-10-12, D-211)

Four Meta-Agent items of 2026-10-12. The user chose way A for requirement 13's germline VCF
(D-211). The supplied-VCF entry point gains a stated input contract and a check. A `bwa` index
of ROS_Cfam_1.0 is built in the store. Candidate proteomes for the self-filter are read, not
imported. No LENS code ran, and nothing was written in the development clone.

### Requirement 13: the germline VCF is header-only (D-211)

The section "The phased germline VCF: three ways to fill it" above stays as it was written. The
user chose A, so requirement 13 now reads:

* **Step 2, the tumour VCF:** every supplied record gets one sample column for the patient's
  tumour, GT `0/1`, no PS. Any sample column the supplied file carries is replaced: its GT is
  checked (SV10 below), not used.
* **Step 4, the germline VCF:** one small process writes a header-only VCF per patient: the
  same `##contig` lines and the same sample name as the tumour VCF, and no records. It needs
  no reference, image or compute beyond the process.
* **What the peptides are built on:** the ROS_Cfam_1.0 reference sequence plus one supplied
  variant. The normal transcript is the reference transcript.
* **No germline background.** With no matched normal, nothing in this project identifies a
  variant as germline. Stock LENS derives this file from a normal sample; here the file is
  empty, and the background the peptides are built on is the reference animal's sequence.
  **Germline variation is not accounted for.** A peptide that differs from the reference
  only by DH82's own germline alleles is not removed by this arm.
  * Where the requirement is implemented, the process, its output's name, and its comment
    say "header-only germline VCF (no normal)", not "germline background".
* **The exception is counted in the Hess project, not in LENS** (the user's condition). A
  second variant inside one peptide's span makes that peptide wrong under A.
  * Hess counted it: 19 of the 280 placed records, in 8 single-gene clusters, have another
    placed record within 33 nucleotides. The widest cluster spans 16 nt, inside the 24-nt
    window of an 8-mer, so peptide length does not change the set.
  * The canine copy carries no flag for it, and no LENS change is asked for.
  * Resolving the 19 needs reads spanning both sites. That is Hess's open question.
* **Still open: how the somatic stage gets past the exome BED marker.** It is with the user.
  Requirement 13 assumes neither answer: it adds channels into `snvs_to_neos` and
  `indels_to_neos` and does not touch `alns_to_som_vars`. Until that decision, a canine run
  still stops at `htslib_bgzip_ref` (`somatic.nf` 309), before any peptide.
  * **Update, same day:** a later Meta-Agent item decides it: gate `alns_to_som_vars` when
    there is no DNA to call from, and do not name the coding-exon BED. Applied in the next
    section, "The somatic stage is gated, as requirement 13's step 6".

### The supplied VCF's input contract

The two inputs the user wants to switch between, `A007` and a VCF called from the WES, differ
in assembly, normalization and somatic status. A bare parameter would read either one without
complaint. The contract names what a supplied VCF must be, and the check refuses a file that
is not, by rule, before the run spends anything.

**The contract, rule by rule.** Rule numbers are the check's.

| Rule | A supplied VCF must | Why the arm needs it |
| --- | --- | --- |
| SV01 file | be VCF 4.x, plain or gzip/bgzip; have the eight fixed columns; give every record as many columns as the header | `bcftools` and snpEff read it as VCF |
| SV02 samples | have no sample column, or exactly one. The sample's name is not read | the arm writes one tumour sample per patient (step 2); a tumour/normal pair would have to be subset first (`bcftools view -s`) |
| SV03 assembly, declared | carry a `##contig` line, with length, for every contig its records use; every `##contig` must be a ROS_Cfam_1.0 sequence name with ROS_Cfam_1.0's length | the header must say which assembly the file is on. A file whose lengths are CanFam3.1's is refused with that name |
| SV04 assembly, content | name contigs as Ensembl does (`1`, not `chr1`); keep every record inside its contig; give a REF equal to ROS_Cfam_1.0's bases at that position | the peptides are built on ROS_Cfam_1.0. If most refused REFs are CanFam3.1's bases, the file is refused as a CanFam3.1 file |
| SV05 alleles | have one ALT allele per record; REF and ALT plain sequence (`A`, `C`, `G`, `T`; `N` allowed in REF), different from each other; no symbolic allele, breakend or `*` | the arm builds one mutant transcript per record; a multi-allelic record is split first (`bcftools norm -m-`) |
| SV06 normalization | be parsimonious and left-aligned (Tan et al. 2015), as `bcftools norm -f ROS_Cfam_1.0` writes | an indel's position decides the mutant protein; the arm does not normalize |
| SV07 order | be sorted by contig and position, each contig in one block; hold no variant twice | indexing and the consequence step assume a sorted file |
| SV08 ID | give every record its own ID, not `.` | a peptide traces back to its source record (`DH82V0001` → spreadsheet row) by ID |
| SV09 FILTER | have FILTER `PASS` or `.` only | filtering belongs in the project that owns the file; the arm reads every record it is given |
| SV10 genotype | where it has a sample column: start FORMAT with GT, and carry the ALT allele in it | a record the file itself calls absent from the sample is not a candidate. The GT is then replaced (step 2) |
| SV11 patients | be named in the patient table, columns `Patient_Name` and `VCF`, one row per patient; each `Patient_Name` in the manifest; each path absolute | the arm joins by patient, not by the VCF's sample name |
| SV12 no DNA pair | come with a manifest in which no patient has both a tumour DNA run (`ad-`) and a normal DNA run (`nd-`). Added 2026-10-12 | a supplied VCF skips somatic calling for the whole run (step 6); with a pair there would be something to call from |

* **Fields the arm reads:** CHROM, POS, ID, REF, ALT and FILTER, all checked. QUAL is
  ignored. INFO is carried through unchanged except `INFO/ANN`, which is removed: LENS's
  own snpEff re-annotates against release 107 (step 3). The vendor's `ANN` is on CanFam3.1
  transcripts and would fail the expression filter silently.
* **Somatic status: assumed, not tested.** The arm takes every record as a variant of that
  patient's tumour. The contract states this; it cannot check it. Neither candidate input
  has a matched normal behind it, a known limitation of this project.
  * `A007` carries `SOMSTAT=candidate_unresolved`, and Hess found at least 89 of its 280
    records at a catalogued variant carrying the reported alternate allele.
  * A tumour-only WES call has the same problem from the other side: it holds DH82's
    germline variants as well as its somatic ones.
  * The check prints the assumption with every acceptance: "Somatic status not tested:
    every record is taken as a variant of this patient's tumour."
* **Not in the contract:** clone membership. A VCF of the DH82 line does not show that clone
  `9-15` or `PN62` carries each variant. The expression filter tests that the transcript is
  expressed, not that RNA reads carry the allele (step 1).

### The check: what it refuses, and what it says

`tools/supplied_vcf_check.py`, tested in `tests/test_supplied_vcf_check.py` (20 tests; 21 with
SV12). It
reads its inputs and writes nothing.

```
python3 tools/supplied_vcf_check.py --supplied-tsv TABLE --manifest samples.tsv ROS.fa \
    --known-fai CanFam3.1=CF3.fa.fai --known-fasta CanFam3.1=CF3.fa
```

* **It reports every failing rule in one pass,** each with its count and up to five
  examples, so one run shows everything a file needs. Exit 1 if anything is refused.
* **A CanFam3.1 file is refused saying so,** twice over:
  * by its header: "the `##contig` lengths of 39 contigs (1, 2, 3…) are CanFam3.1's: this
    file is on CanFam3.1, not ROS_Cfam_1.0; lift it in the project that owns it";
  * by its records, with or without `##contig` lines: "268 of the 268 records whose REF is
    not ROS_Cfam_1.0's match CanFam3.1: this file is on CanFam3.1, not ROS_Cfam_1.0".
    The name is given only when more than half of the refused REFs match.
* **Run on the real files** (store genomes `ROS_Cfam_1.0/index/rsamtools-2.22.0` and
  `CanFam3.1/index/rsamtools-2.22.0`):

  | File | Result |
  | --- | --- |
  | `A004` `vetomics_candidates.vcf` (CanFam3.1) | refused: SV03 and SV04 name CanFam3.1; 269 REFs differ from ROS_Cfam_1.0 |
  | the same with its `##contig` lines removed | refused: SV04 names CanFam3.1 (268 of 268) |
  | `A007` `vetomics_candidates.ros_cfam_1_0.vcf`, as it stands | **refused on SV03 only:** no `##contig` lines, so 38 contigs undeclared |
  | `A007` after `bcftools reheader --fai ROS.fa.fai` (bcftools 1.24) | accepted, all 280 records; only `##contig` lines added |

* **Where the check runs.** It is the contract in executable form and the oracle for the
  canine copy's own check. When requirement 13 is implemented, the entry point's first
  process applies the same rules and fails the run on a refusal, before snpEff. Until then
  I run this tool on the assembled project's patient table, at the check after assembly
  (step 7 of the list below).

**What each candidate input needs first**, in the project that owns it (the user: no
conversion in the canine copy):

* **`A007`: one header change.** Add the 376 `##contig` lines of ROS_Cfam_1.0
  (`bcftools reheader --fai`), as a new artifact or by Hess's `08_lift_candidates_to_ros_cfam.R`
  writing them. Every record already passes SV04 to SV10.
* **A WES-derived VCF** (not read: none exists). Expected, for GATK on the bwa index below:
  * SV03: passes if aligned to the same FASTA, because GATK writes `##contig` from the
    sequence dictionary.
  * SV02: passes for a tumour-only call (one sample); a tumour/normal call is subset first.
  * SV05, SV06: Mutect2 writes multi-allelic records, so `bcftools norm -m- -f ROS.fa`.
  * SV09: after `FilterMutectCalls`, keep `PASS` only (`bcftools view -f PASS`).
  * SV08: GATK writes ID `.`, so set stable IDs (`bcftools annotate --set-id`).
  * SV10: passes after the split.
  * Somatic status: a tumour-only call keeps germline variants. Stated, not fixed.

### Further canine proteomes for the self-filter: candidates, read, not imported

**How the filter uses a proteome** (lenstools `5ee0b826`, `pep_utils.py` 1734 to 1830). It
drops a mutant peptide that occurs as an exact substring of any protein in `pep_ref`.

* **Only the sequence matters for dog.** The header fields are read for the CTA exemption,
  whose list is empty, and to report the CTA/self-antigen arm, which requirement 9 skips.
* **Duplicate headers silently lose proteins.** The FASTA is loaded into a dict keyed by the
  full header.
* **Every added protein lengthens the scan.** Each distinct peptide is tested against every
  protein; three more sets roughly quadruple it. That is small for a few hundred peptides.
* **The filter's `pep_ref` is its own parameter**
  (`lenstools_filter_mutant_peptides$pep_ref`). An added set goes into a separate,
  combined bundle file named only there. The SNV and indel `pep_ref` keep ROS_Cfam_1.0
  alone, because they look proteins up by transcript.

**What was measured, and how.** An earlier session today fetched each candidate to
`scratch/` to read it. Nothing went into the store; the copies are now in
`.trash/2026-10-12_proteome_reading/` for the user to empty, not kept.

* **New 9-mers:** each set's distinct 9-mers that the base lacks. The base is the store's
  Ensembl 107 `pep.all`, 43,525 proteins, 10,968,830 distinct 9-mers.
* **One substitution:** the share of those new 9-mers that differ from some base 9-mer at
  exactly one residue. This is the polymorphism-like part. The rest comes from different
  gene models, isoforms, frames or assembly.
* **Control:** RefSeq's ROS_Cfam_1.0 set is the same dog as the base. Its 14.7% is what
  gene-model differences alone produce, with no second animal.
* 9-mers only. Other lengths were not counted.

**The candidates.** Protein count from the file; fetch size is the gzip file.

| Set | Assembly, accession | Dog | Proteins | Fetch | New 9-mers | One substitution |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| Ensembl 116 | UU_Cfam_GSD_1.0, GCA_011100685.1 | German Shepherd, Mischka, female | 45,108 | 9.8 MB | 635,974 | 25.8% |
| Ensembl 116 | Dog10K_Boxer_Tasha, GCA_000002285.4 | boxer, Tasha, female | 41,817 | 10.1 MB | 510,111 | 26.2% |
| Ensembl 104 | CanFam3.1, GCA_000002285.2 | boxer, Tasha (the same dog) | 45,094 | 10.5 MB | 1,025,723 | 20.2% |
| Ensembl 116 | UMICH_Zoey_3.1, GCA_005444595.1 | Great Dane, Zoey, female | 42,573 | 9.7 MB | 966,924 | 22.0% |
| Ensembl 116 | Basenji_breed-1.1, GCA_004886185.1 | Basenji (individual not confirmed here) | 42,651 | 9.7 MB | 1,012,508 | 22.5% |
| Ensembl 116 | ASM325472v1, GCA_003254725.1 | dingo, Sandy: *Canis lupus dingo*, not a domestic dog | 34,534 | 9.0 MB | 957,387 | not counted |
| Ensembl 116 | ROS_Cfam_1.0 | the base's Labrador | 43,525 | 9.6 MB | 159 | not counted |
| RefSeq | ROS_Cfam_1.0, GCF_014441545.1 | the base's Labrador | 66,768 | 9.6 MB | 1,118,443 | 14.7% (control) |
| RefSeq | UU_Cfam_GSD_1.0, GCF_011100685.1 | Mischka | 63,650 | 9.2 MB | 1,173,613 | 18.5% |
| RefSeq | CanFam3.1, GCF_000002285.3 | Tasha | 58,774 | 14.2 MB | 1,163,988 | not counted |
| UniProt 2026_03 | reference proteome UP000805418, built from Ensembl's ROS_Cfam_1.0 | the base's Labrador | 43,615 (857 Swiss-Prot) | 17.0 MB | 20,651 | not counted |
| UniProt 2026_03 | dog entries outside UP000805418 | various, unrecorded | 2,858 (all TrEMBL) | 0.44 MB | 57,311 | 28.8% |

* **Ensembl carries five further dog assemblies in release 116,** besides ROS_Cfam_1.0:
  German Shepherd, boxer, Great Dane, Basenji, and the dingo, filed as a separate species.
* **Two sets duplicate the base.** Ensembl 116 ROS_Cfam_1.0 keeps 42,917 of the 43,525
  proteins identical. UniProt's reference proteome is a re-issue of Ensembl's ROS_Cfam_1.0
  gene build.
* **CanFam3.1 and Dog10K_Boxer_Tasha are the same dog.** Taking both adds no third animal,
  and the two share 33,183 protein IDs.
* **RefSeq sets mostly add gene models, not other dogs.** The same-dog control adds 1.1
  million 9-mers at 14.7% one-substitution, about what RefSeq's GSD set adds.
* **A variation-expanded proteome is not practical here.** It needs Ensembl 116's variation
  VCF (525 MB) and a tool that applies missense alleles to proteins. Neither LENS nor the
  tool store has such a tool. It would also remove, by construction, exactly the peptides
  of catalogued alleles, which Hess already counts (89) without a proteome.
* **Beyond GSD and Tasha together** (878,183 new 9-mers between them): Basenji adds
  687,477, CanFam3.1 677,959, Great Dane 644,379, the UniProt outside set 43,307.
  CanFam3.1 adding that much beyond Tasha, the same dog, shows how much of any count is
  gene-model and assembly difference rather than another animal.

**My recommendation: two sets, in this order, with a third only if measured worthwhile.**

1. **Ensembl 116 UU_Cfam_GSD_1.0 (German Shepherd).** A second animal of another breed,
   annotated by the same Ensembl pipeline as the base, so its gene models differ least.
   25.8% of its new 9-mers are one substitution away, against 14.7% for the same-dog
   control. Same header grammar as the base.
2. **Ensembl 116 Dog10K_Boxer_Tasha (boxer).** A third animal, the highest one-substitution
   share (26.2%), and the fewest new 9-mers of any second dog. Prefer it to Ensembl 104
   CanFam3.1, which is the same dog on an older assembly and gene build (20.2%, twice the
   new 9-mers). The store's CanFam3.1 genome does not change this: it holds no CanFam3.1
   proteome, so either is one new fetch.
3. **Third, only if the first two measure as removing mostly noise:** Ensembl 116
   Basenji_breed-1.1, the most beyond the first two (687,477) and a distant breed lineage. Second
   choice: the 2,858 UniProt entries outside the reference proteome (28.8%, small), at the
   cost of a new header parser and unrecorded origins.

* **Not recommended:** Ensembl 116 ROS_Cfam_1.0 and UniProt UP000805418 (duplicates); the
  RefSeq sets (gene models); the dingo (not a domestic dog; whether it counts as canine
  under the user's rule is the user's call).
* Each import is a separate store build at `canis_lupus_familiaris/<assembly>/proteome/
  ensembl-116/`, against its own request (RAF-M07). A new assembly directory is created only
  for its proteome.

**What the bundle script would have to do, by header format.**

* **Ensembl (all recommended sets):** `rewrite_pep_headers.awk` applies as written. The
  headers carry `transcript:`, `gene:` and `gene_symbol:`, and none holds `|`. Two changes:
  * tag field [0] with the source, for example `ensembl-116:UU_Cfam_GSD_1.0:ENSCAFP…`, so no
    two headers in the combined file are equal;
  * expect more gene-ID fallbacks: 12,202 of 45,108 GSD proteins and 3,653 of 41,817 Tasha
    proteins have no symbol.
  * Then concatenate the base and each set into one file named only by the filter's
    `pep_ref`. Its `BUILD.yaml` lists every store build in `parents`, as D-210 requires.
* **RefSeq:** `>NP_… description [Canis lupus familiaris]` names no transcript, gene or
  symbol. A new rewrite writes the protein accession in [0] and [1], and `-` elsewhere. That
  is enough for dog, where only the sequence is read. Symbols would need the assembly's
  feature table, a second fetch.
* **UniProt:** `tr|ACC|NAME … GN=…` already holds `|`, which the awk refuses. A new rewrite
  reads the accession and `GN=`; there is no transcript.

**What the Hess project should measure, for each set added.** Each set makes the filter
strictly more aggressive, so measure what it removes.

* **Run the filter with the base alone, then with each set added in turn,** on the mutant
  peptides of the 275 protein-altering records. List the peptides each set removes that the
  base kept.
* **For each removed peptide, test three things:**
  * **Catalogue:** is its record one of the 89 at a catalogued variant with the reported
    allele? Compare the removed share to the 89 of 275 (32%) base rate. A set removing mostly
    catalogued records is removing germline-like candidates.
  * **Homology:** does it match the orthologous protein of the variant's own gene, at the
    homologous position, with the mutant residue? Then another dog carries that allele, a
    polymorphism. A match in a different gene is a chance or paralog match, and that removal
    is likely signal lost.
  * **Reads,** once the WES is aligned (`DH82-F01`): an allele fraction near 0.5 or 1 points
    to germline.
* **Removed, uncatalogued and matched outside the ortholog** is the estimate of real
  candidates lost. Decide on a set from that count.
* **Track the net effect in one table:** the candidate count with no filter, with the
  reference proteome (empty CTA list), and after each added set. The empty CTA list, the
  reference as "self", and each added set are separate tightenings of one filter; this table
  is the one place their sum shows.

### A bwa index of ROS_Cfam_1.0 is in the store

* **Where:** `canis_lupus_familiaris/ROS_Cfam_1.0/index/bwa-0.7.19/`, beside
  `rsamtools-2.22.0` and `faidict-1` in the same `<tool>-<version>` shape. Five files, 4.19 GB;
  the prefix is the FASTA's own name, so `bwa mem` takes
  `<that directory>/Canis_lupus_familiaris.ROS_Cfam_1.0.dna.toplevel.fa`.
* **Built from** the parent `../rsamtools-2.22.0/Canis_lupus_familiaris.ROS_Cfam_1.0.dna.toplevel.fa`
  (SHA-256 `40add504…6e114f`, recomputed before the build): the Ensembl 116 genome the canine
  configuration names at every `aln_ref`.
* **Made by** bwa 0.7.19-r1273 at `agent_resources/tools/bwa/versions/v0.7.19/bin/bwa`. The
  binary's SHA-256 matches that tool's own `BUILD.yaml` (tag v0.7.19, commit `b92993c1`).
  `bwa index -a bwtsw -p <prefix> <parent>`. The `BUILD.yaml` records the command, the tool's
  path, checksum and record, so the index can be remade from it alone.
* **Sized from bwa's own manual** (`bwa.1` of 0.7.19, "Memory Requirement" and "Speed"): 5 GB
  and 3 hours for the human genome with bwtsw, so about 4 GB and under 3 hours for 2.44 Gb.
  * **Where it ran:** in this session's own allocation (2 CPUs, 16 GB, 8 h). The raft role may
    submit only `agent_session` jobs (`agents.yaml` of job system 0.2.12), so the broker
    would refuse a separate build job.
  * **Took:** 52.6 min wall, 2,718 s CPU (single-threaded), peak RSS 3.35 GiB.
* **Verified:** every SHA-256 in staging and again in the store; `bwa mem` put three 100-base
  slices of the genome (1, X, 38) back at their own positions, MAPQ 60, 100M;
  `build_index.py` regenerated `index.tsv` (12 builds) and `--check` is clean.
* **Nothing else of the WES is mine.** Alignment, sorting, duplicate marking and inspection are
  the Hess analysis agent's. The table in "The WES against real files" above lists a
  `bwa-mem2` index as missing; a `bwa` index now exists instead, and it is not readable by
  `bwa-mem2`.

## The somatic stage is gated, and the self-filter reads three dogs (2026-10-12)

Two Meta-Agent items of 2026-10-12. The user decided the second half of the outbox item on
the germline VCF and the exome BED: **gate `alns_to_som_vars`, do not name the coding-exon
BED.** The user also chose two more proteomes for the mutant-peptide filter. Code was read in
the development clone at the fork point (`lens.nf` `93cf1d76`, `somatic.nf` `ddf1483f`, and
the `germline`, `onco`, `alignment` and `subjoin` modules at their table rows). No LENS code
ran, and nothing was written in the development clone.

### Read this first

* **The gate is requirement 13's step 6, not a requirement of its own.** One condition, one
  branch in `lens.nf`; either half alone leaves a run that is broken.
* **It is specified, not yet in the clone.** Its condition is requirement 13's parameter,
  which no code has yet. It goes in with requirement 13.
* **The run then skips only tasks that fail or do nothing.** Every output of the somatic
  stage is already empty when no patient has a DNA pair. What the gate removes are the tasks
  that start on a reference alone, three of them on `NO_CANINE_BUILD` markers.
* **A new constraint on requirement 13's step 5.** Reports whose run name matches `ad-|nd-`
  pass through three joins on DNA-derived outputs, which are empty here, and are dropped
  without an error. The supplied-VCF reports must carry the `ar-` run name.
* **Both proteomes are in the store,** and the bundle script builds the three-dog file. The
  ROS_Cfam_1.0 file of D-210 is unchanged, byte for byte.

### Requirement 13, step 6: skip somatic calling when the variants are supplied

**What the user decided, and why** (Meta-Agent item of 2026-10-12):

* The marker was kept so that a stage using a human reference fails loudly. On a stage that
  runs every time, a loud failure stops every canine run before a peptide.
* The bundle's `ROS_Cfam_1.0_exome.bed` lists protein-coding exons, not a capture kit's
  targets. Named at `alns_to_som_vars$bed`, it would sit under a label it does not fit.
* No configuration shortcut: the markers stay. The gate skips this stage only, on this
  condition only.

**One requirement, not two.** Requirement 13 says: take the supplied VCF. Step 6 says: do not
run somatic calling from BAMs. They are written as one requirement because:

* **They share one condition:** `params.lens$neos$supplied_som_vars` is set. That is the
  one fact, known when Nextflow builds the workflow, that says the variants come from
  elsewhere.
* **They are one branch in the code.** `manifest_to_lens` gets one `if` on that parameter.
  The canine branch both builds the supplied-VCF channels and leaves `alns_to_som_vars`
  uncalled.
* **Either half alone is a broken run:**
  * supplied VCF without the gate: the run stops at `htslib_bgzip_ref` (`somatic.nf` 309),
    as now;
  * gate without the supplied VCF: the run has no variant source and predicts nothing,
    without an error.

**The condition, stated in full.** The gate reads the parameter. The other half of the
user's condition, that there is no DNA to call from, is made true by refusal:

* **Nothing to call from means no DNA pair.** Somatic calling pairs each `-ad-` BAM with
  its patient's `-nd-` BAM (`norm_tumor_join_run`, `somatic.nf` 301). With no pair, no
  caller task starts.
* **So the supplied VCF's check refuses a manifest with a pair: rule SV12.** If any patient
  has both an `ad-` and an `nd-` run, the run fails before snpEff and names both runs.
  * In `tools/supplied_vcf_check.py` now, with its test. Run on Hess's `samples.tsv`: no rule
    fails (two `ar-` rows).
  * The entry point's own check applies the same rule when requirement 13 is implemented.
* **A tumour DNA row with no normal is allowed.** It has nothing to call from in stock LENS
  either. Its alignment and QC run as they do today.
* **What would change this:** if the user wants one run to both call from a DNA pair and
  take a supplied VCF, that needs a rule for combining the two sets of variants. Nobody has
  chosen one, so SV12 refuses the combination rather than dropping either set silently.

**What the canine branch does** (in addition to requirement 13's steps 1 to 5):

1. Does not call `alns_to_som_vars` (`lens.nf` 344).
2. Sets `som_vars = Channel.empty()`. Uses it at the three places that read
   `alns_to_som_vars.out.som_vars`: `som_vars_to_filtd_som_vars` (359) and the SNV and indel
   funnels (1586, 1599). Nextflow refuses `.out` of a workflow that was not called.
3. Writes one `log.info` line: somatic calling skipped, variants supplied by
   `supplied_som_vars`.
4. Leaves every `NO_CANINE_BUILD/` marker in `lens.canine.config`. A later change that sends a
   canine run down the stock branch fails by name.
5. A human or mouse run, or a canine run with the parameter empty, takes the stock branch,
   word for word.

**Wording, as for D-211.** The process comments and the `log.info` line say what is skipped
and why. They do not say that germline variation is accounted for. It is not: nothing in
this run separates germline from somatic variants (D-211).

### What the run does at that point, with a supplied VCF and no DNA rows

Read, not run. The `.collect()` behaviour was run in a toy pipeline with the release's
Nextflow 26.04.6.

**Skipped: the tasks that start today on a reference alone.** A process whose only inputs
are values starts once, whatever the BAM channels hold:

| Task in `alns_to_som_vars` (`somatic.nf` line) | Its input in `lens.canine.config` | Today |
| --- | --- | --- |
| `htslib_bgzip_ref` (309), then `htslib_tabix` (311) | `NO_CANINE_BUILD/hg38_exome.bed` | fails |
| `htslib_tabix_pon` (412) | `NO_CANINE_BUILD/1000g_pon.hg38.vcf.gz` | fails |
| `htslib_tabix_af` (414) | `NO_CANINE_BUILD/af-only-gnomad.hg38.vcf.gz` | fails |
| `gatk_index_feature_file` (448) | `NO_CANINE_BUILD/small_exac_common_3.hg38.vcf.gz` | fails |
| `make_ancillary_index_files` (319) | the ROS_Cfam_1.0 FASTA | runs, for nothing |
| `samtools_faidx` (337, VarScan2 branch) | the ROS_Cfam_1.0 FASTA | runs, for nothing |

* **Before any of these, the stage stops Nextflow building the workflow.** The Mutect2
  branch reads `chrom_count`, which no canine string sets (requirement 4; inferred, not
  run). With the gate, the somatic half of requirement 4 is off this run's path. A DNA run
  still needs it. The `seq_variation` half is still needed: `make_phased_tumor_vars` is
  called whatever the rows.
* **No caller task is lost.** With no DNA pair, Strelka2, Mutect2 and VarScan2 would start
  none.

**Still runs, as today:**

* `som_vars_to_filtd_som_vars`: only `somatic_filter_parameter_dump` (579), which writes
  the filter settings the SNV funnel reads.
* `som_vars_to_normd_som_vars`: only `samtools_faidx` on the ROS_Cfam_1.0 FASTA (604).
* `som_vars_to_union_som_vars`: no task.
* Germline calling: `make_ancillary_index_files` on the FASTA (`germline.nf` 196).
  `deepvariant` (215) starts no task: its BAM channel is empty, and its BED marker is staged
  only per task.
* DNA processing: none of its markers is read. Recalibration and realignment are off.
* Purity: `sequenza_gc_wiggle` (`onco.nf` 330) runs on the FASTA, a genome-wide GC track that
  nothing reads. It does not fail. It costs one task, and gating it is not part of this
  decision.
* Copy number: `cnvkit_guess_baits` (`onco.nf` 388) takes `.collect()` of the normal BAMs.
  `.collect()` of an empty channel emits nothing (toy run), so no task starts on its BED
  marker.

**Does anything downstream expect an output the skipped stage would have produced?**

* **Directly, only `som_vars`, at the three places above.** All three receive an empty
  channel today when there is no DNA pair. The gate gives them the same.
* **The variants then enter at annotation.** Requirement 13 feeds the prepared VCF into
  `vcfs_to_annotd_snv_indel_filtd_vcfs` (step 3), so `joint_vars` and everything after it
  carry the supplied records.
* **Three report joins read outputs that stay empty with no DNA**, gate or no gate:
  * CCF: `agretos_ccfs_join_run` (`lens.nf` 1181), from purity and copy number;
  * variant support: `reports_var_support_subjoin` (1192), from the somatic union;
  * RNA allele counts: `rna_bams_report_vcf_join_run` (1236), from the somatic union.
  * Each is `join_run`, a `combine` (`subjoin.nf` 375), so an empty side drops the report
    without an error.
* **They apply only to reports whose run name matches `ad-|nd-`.** The `.branch` at
  `lens.nf` 1177 sends every other report to `rna_only`, which skips all three.
* **So requirement 13's step 5 gains a constraint: the supplied-VCF reports carry the `ar-`
  run name.** For Hess they then take the same RNA-only path as today.
  * This sharpens step 5's open question, whether a run name without a manifest row can
    join. The `ar-` rows are in the manifest, so keying the supplied variants to the
    patient's `ar-` run may settle it. To be read when 13 is implemented.
  * **What is lost on that path:** CCF, the variant callers' support and the RNA allele
    counts at the variant. None exists for a supplied VCF without DNA.

**Test, when written:** canine `-preview -with-dag` with `supplied_som_vars` set holds no
`alns_to_som_vars:*` process; with it empty, and for human, it holds them. That needs an
assembled project. `/project/raft` is empty in this container today.

### Why the gate is not in the clone yet

* **Its condition is requirement 13's parameter,** and requirement 13 is specified, not
  implemented (D-211 was done as specification). On its own, the gate would add a parameter
  that skips somatic calling while nothing reads the VCF it names. A run that set it would
  predict nothing, which is the broken half described above.
* **Its test cannot run here yet.** `-preview` needs an assembled `main.nf`, and no assembly
  is visible at `/project/raft`.
* **What would change this:** an item that commissions requirement 13's implementation. The
  gate goes in the same commit.

### Two proteomes imported for the self-filter

Requested by the Meta-Agent item of 2026-10-12, as the user chose: Ensembl 116 German
Shepherd and boxer Tasha. Only `pep.all` was fetched for each; `pep.abinitio`, Basenji,
CanFam3.1 and the dingo were not.

| Build | Source | Proteins | File SHA-256 | Bytes | Ensembl `sum` |
| --- | --- | ---: | --- | ---: | --- |
| `canis_lupus_familiaris/UU_Cfam_GSD_1.0/proteome/ensembl-116/` | `release-116/fasta/canis_lupus_familiarisgsd/pep/Canis_lupus_familiarisgsd.UU_Cfam_GSD_1.0.pep.all.fa.gz` | 45,108 | `4fd4692f4235cd59315a7560d2b7eedc550eff36bcbed02394a7764f8dccd7a2` | 9,789,211 | `41579 9560` |
| `canis_lupus_familiaris/Dog10K_Boxer_Tasha/proteome/ensembl-116/` | `release-116/fasta/canis_lupus_familiarisboxer/pep/Canis_lupus_familiarisboxer.Dog10K_Boxer_Tasha.pep.all.fa.gz` | 41,817 | `1c70938d12862a381f388fdd0b8da8d95d923b30932563b41e6c42f37631842b` | 10,084,586 | `25542 9849` |

* **Verified:** Ensembl's published `sum` and the size in staging; `gzip -t`; the SHA-256
  again on the copy in the store. Each directory has `BUILD.yaml` and a `README.md` naming it.
  `build_index.py` regenerated `index.tsv` (14 builds); `--check` is clean, and its self-test
  passes.
* **What Ensembl says each is** (REST `info/genomes`, 2026-10-12):
  * German Shepherd: strain `german_shepherd`, `GCA_011100685.1`, gene build 2021-03.
  * Boxer: strain `boxer`, `GCA_000002285.4`, gene build 2020-10.
* **A correction made during the import.** My import command first wrote strain
  `german_shepherd` into the boxer record's `notes`, a quoting slip. I corrected that one
  word before the index was regenerated and before anything named the build. No other byte
  of either build was changed.
* **One observation on the boxer set, not a doubt about which dog it is.** Its identifiers
  are in `ENSCAFP000000…`, the range of Ensembl's CanFam3.1 gene build. The earlier reading
  found 33,183 protein IDs shared with Ensembl 104 CanFam3.1. The sequence is Tasha's
  reassembly. The gene models appear to be carried over from Tasha's older annotation, an
  inference from the identifiers. That fits the user's choice of it over CanFam3.1, and it
  explains why 73% of its records add no new sequence (below).

### What each header format needed

* **All three are Ensembl `pep.all` headers, and `rewrite_pep_headers.awk` reads each as
  written.** Measured on the store files:

  | Set | Records | `transcript:` and `gene:` | No `gene_symbol:` (gene ID used, D-210) | `\|` in a header |
  | --- | ---: | --- | ---: | ---: |
  | Ensembl 107 ROS_Cfam_1.0 | 43,525 | all | 6,291 | 0 |
  | Ensembl 116 UU_Cfam_GSD_1.0 | 45,108 | all | 12,202 | 0 |
  | Ensembl 116 Dog10K_Boxer_Tasha | 41,817 | all | 3,653 | 0 |

* **One change, for the combined file only: a source tag in field [0].** `-v tag=…` writes
  `ensembl-116:UU_Cfam_GSD_1.0:ENSCAFP…` in place of `ENSCAFP…`. Without the tag the
  program writes what it wrote before, so the D-210 file still has SHA-256 `25129ee5…124df`.
  * No protein, transcript or gene ID is shared between any two of the sets. The tag is for
    tracing a record to its set, and it keeps headers distinct if a later set does share
    IDs.
* **No set needed its own rule.** RefSeq or UniProt headers would have (see "Further canine
  proteomes"); neither was chosen.

### How duplicates are handled

* **The rule** (`combine_proteomes.awk`):
  * every ROS_Cfam_1.0 record is kept, so the reference dog's set is whole;
  * a German Shepherd or boxer record is dropped when its sequence, residue for residue, is
    already in an earlier set (ROS_Cfam_1.0, then German Shepherd);
  * within one set nothing is dropped, as the stock filter reads one set.
* **Why this rule:** the filter removes a peptide found as an exact substring of any
  protein, so only the set of sequences decides what it removes. Dropping exact repeats
  leaves that set unchanged and cuts the records the filter scans for each peptide.
* **What each set contributed:**

  | Set | Records | Kept | Dropped: sequence already in an earlier set |
  | --- | ---: | ---: | ---: |
  | Ensembl 107 ROS_Cfam_1.0 | 43,525 | 43,525 | 0 |
  | Ensembl 116 UU_Cfam_GSD_1.0 | 45,108 | 19,955 | 25,153 |
  | Ensembl 116 Dog10K_Boxer_Tasha | 41,817 | 11,101 | 30,716 |

* **It refuses a header used twice.** lenstools loads the FASTA into a dict keyed by the
  header, so a repeated header would lose a protein silently.

### The bundle's combined file

* **Name:** `Canis_lupus_familiaris.self_filter.ROS_Cfam_1.0-107.UU_Cfam_GSD_1.0-116.Dog10K_Boxer_Tasha-116.pep.gencode_headers.fa`.
* **Built here from the store files, with the programs as committed:** 74,581 records,
  58,750,983 bytes, SHA-256
  `978ccf3c1fc9a1c26ceebb9e807ed3a449fbce46b3a80da9fa9f00ddaa8ab8c2`.
  * Its sequences are exactly the union of the three sets' sequences: 73,827 distinct.
  * Every header has eight fields, and no two are equal.
  * The host run should give the same bytes; I compare at import.
* **It is read by the mutant-peptide filter only.** `lens.canine.config` names it at
  `lenstools_filter_mutant_peptides$pep_ref`. The SNV and indel `pep_ref` keep the ROS_Cfam_1.0
  file, which they search by transcript.
  * So the bundle carries two proteome files. The item's "one derived file built from three
    builds" is the self-filter's; the D-210 file stays for the SNV and indel stages.
  * The assembly gains a seventh `load-reference` line ("The assembly, complete").
* **The filter scans 74,581 records, 1.7 times the ROS_Cfam_1.0 set's 43,525.**
* **`build_lens_bundle.sh` now checks five parents** before it starts: the genome, the GTF
  and the three proteomes, each against its store `BUILD.yaml`. It copies both awk programs
  beside the staging record, records every command as run, and writes a table of the
  per-set counts into `README.md`.
* **At import, the bundle's `BUILD.yaml` names all five parents in `parents`**, the three
  proteomes among them, with the two programs, their SHA-256, the commands and the per-set
  counts. The combined file can then be regenerated from the store alone.
* **The store builds are untouched.** The combination exists only in the bundle.
* **Tests:** `test_build_lens_bundle.py` (16) adds two stand-in proteomes. Checked: a sequence
  the base holds on two lines is still recognised as a duplicate; the tags; the per-set
  table; a wrong checksum on an added parent; a header two sets share.
  `test_decision_sheet_applied.py` holds the filter's `pep_ref` to the combined file and the
  other two to the ROS_Cfam_1.0 file.

### The measurement is the Hess project's

* Each added set makes the filter remove more. That includes real somatic peptides, not only
  germline-like ones. The measurement in "What the Hess project should measure" is the
  Hess project's, and has been asked of it.
* Nothing here waits for it. It decides whether a third set (Basenji) is ever added.

### What stands between here and step 6 (2026-10-12, third list)

This replaces the second list. The somatic-stage decision is made, and the self-filter's
proteomes are in the store.

1. **Write the canine changes in the clone,** as inbox items commission them: requirements
   1, 3, 4, 5, 7, 8, 9, 10, 11 and 13. Requirement 13 includes the gate (step 6). It first
   reads whether its reports can be keyed to the patient's `ar-` run (step 5).
2. **Build the canine LENS bundle on the host:** `build_lens_bundle.sh`, which now also writes
   the self-filter file. Its two new parents are in the store. I verify and import.
3. **Cut the canine release.** The user (D-190).
4. **Settle how the clone FASTQs reach `inputs/fastqs`.** Not yet read.
5. **Assemble on the canine release** (seven `load-reference` lines), then my check.
6. **Step 6: `raft run --project-id lens_01`** with the user's Slurm profile (D-120).

## The assembly, complete (2026-10-10)

* **Run by the user on the host, one line each** (D-120, D-191).
* **These replace "The first assembly: the user's commands".** `raft update-parameters`
  is no longer waiting on a decision.
* **They assemble against v0.1.1,** the release that exists. That checks RAFT's assembly
  and the module source now. The canine run itself needs a canine release; the same lines
  then name that release's path.

```
source /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.1/env/venv/bin/activate
unset JAVA_HOME NXF_JAVA_HOME NXF_VER
mkdir -p /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01
cd /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01
raft setup
raft test-dependencies
ln -s /proj/bgvincentlab/references references/lab_store
touch references/dummy_file
cp /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.1/lenstools/src/review_scoring_defaults.yaml references/review_scoring_defaults.yaml
cp /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/workspace/artifacts/A026_cta_self_gene_list/cta_self_gene_list.txt references/cta_self_gene_list.txt
cp /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/raft_setup/references_placed_by_hand.tsv references_placed_by_hand.tsv
raft run --project-id lens_01 --workflow lens --version 1.9.2 --species human --input-data fastqs --workflow-profile standard --manifest /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/samples.tsv --setup-only --skip-downloads
raft update-parameters --source-config /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/lens.canine.config --dest-project lens_01
raft load-reference --project-id lens_01 --file /proj/bgvincentlab/references/canis_lupus_familiaris/ROS_Cfam_1.0/index/rsamtools-2.22.0/Canis_lupus_familiaris.ROS_Cfam_1.0.dna.toplevel.fa
raft load-reference --project-id lens_01 --file Canis_lupus_familiaris.ROS_Cfam_1.0.107.gtf
raft load-reference --project-id lens_01 --file Canis_lupus_familiaris.ROS_Cfam_1.0.107.pep.all.gencode_headers.fa
raft load-reference --project-id lens_01 --file Canis_lupus_familiaris.self_filter.ROS_Cfam_1.0-107.UU_Cfam_GSD_1.0-116.Dog10K_Boxer_Tasha-116.pep.gencode_headers.fa
raft load-reference --project-id lens_01 --file ROS_Cfam_1.0.107
raft load-reference --project-id lens_01 --file mhcflurry-20200611
raft load-reference --project-id lens_01 --file dummy_file
raft load-reference --project-id lens_01 --file review_scoring_defaults.yaml
raft load-reference --project-id lens_01 --file cta_self_gene_list.txt
```

* **The two `cta_self_gene_list.txt` lines were added 2026-10-15** (requirement 9, "Both CTA
  decisions"). They place the Hess project's A026 as `review_scoring_defaults.yaml` is placed.
  Its checksums are in `references_placed_by_hand.tsv`.

* **The genome line names the FASTA by its absolute path** (corrected 2026-10-12, "The lens_01
  assembly, checked"). The relative path this list gave until then cannot work: RAFT's CLI
  cuts a relative `--file` with a `/` down to its bare name, and the bare name matches twice.
* **At `raft setup`:** press Enter at every prompt except "Provide a repository for RAFT
  Nextflow modules". There, type
  `/proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.1/modules`.
* **The `ROS_Cfam_1.0.107` line was added 2026-10-16** for the snpEff database the variant
  annotation reads. `annot_tool_ref` named `NO_CANINE_BUILD/GRCh38.GENCODEv37` until then;
  it now names the bundle's `snpeff/ROS_Cfam_1.0.107` directory (decision 1: built from the
  107 GTF and the 116 FASTA), which the supplied-VCF run's SNV and indel arms need annotated.
  `load-reference` resolves the directory by its unique name, as it does `mhcflurry-20200611`.
* **The GTF line fails until the canine LENS bundle `ensembl-116-107-1` is in the store.**
  The store's annotation build holds only the `.gtf.gz`, so RAFT finds no match. **So does
  the proteome line** (added 2026-10-12, D-210): only the bundle holds that file. **So does
  the self-filter proteome line** (added 2026-10-12, later), and **the snpEff database line**
  (added 2026-10-16): the bundle holds all four. All other lines can run today.
* **The eight `load-reference` lines are every file `main.nf` names under
  `${params.ref_dir}` outside `NO_CANINE_BUILD/`,** counted from `lens.canine.config`
  together with the human values that survive it.
  * RAFT links each one under its own name. With the default `symlink` mode, it also adds
    the target to `mounts.config`.
  * The FASTA's `.fai` is not linked: no parameter names it. The RNA-only path reads none
    that I found.
* **`references_placed_by_hand.tsv`** goes into the run directory beside `.raft.cfg`. It
  records what no RAFT command placed: the store link, `dummy_file`, and the review file
  with its source and MD5 (decision A1).
* **Then I check the assembly, read-only, through `/project/raft`:**
  `python3 tools/check_assembled_project.py --project-dir /project/raft/lens_01/projects/lens_01 --config projects/Hess_DH82_Neoantigen_2026/lens.canine.config --store-root /proj/bgvincentlab/references --raft-references /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01/references --modules-root /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.1/modules --allowed projects/Hess_DH82_Neoantigen_2026/raft_setup/allowed_values.tsv`.
  * With the bundle absent, I expect four findings, the GTF, the two proteomes and the snpEff
    database (check 5).
  * **The bundle has been in the store since 2026-10-12** ("The canine LENS bundle is in the
    store"), so the GTF, proteome and snpEff lines now resolve and check 5 should report nothing.
  * Any other finding is a fault to read before step 6.
* **Not in this list:** how the clone FASTQs reach `inputs/fastqs`. The setup-only assembly
  does not need them; step 6 does.

## What stands between here and step 6 (2026-10-10)

**Superseded on 2026-10-12** by the list at the end of "The five ungated stages, decided".

In order. Each item that a later one depends on comes first.

1. **Clone the development clone.**
   * Who: the user, on the host.
   * What: `create_dev_clone.sh` in clone mode, into `workflows_dev`.
   * Cost: one command, and the time to clone the fork point's repositories.
   * Until it exists, no canine change can be written.
2. **Decide the five ungated stages of "What the gate does not cover".**
   * Who: the user.
   * The choices: a canine reference, a gate in the canine copy, or (fusion only) an empty
     tool.
   * Cost: a decision. Each gate chosen adds a requirement to item 3. Each reference chosen
     is an import request (RAF-M07).
   * **The peptide filter is on every peptide's path, so step 6 cannot finish without this
     decision.**
3. **Write the canine changes in the clone.**
   * Who: me, as inbox items commission them (RAF-U11).
   * What: requirements 1 (`DLA-` through the MHCflurry filter, failing loudly), 3 (the
     affinity filter switch), 4 (canine `chrom_count` in somatic and seq_variation), 5
     (publish the STAR BAM), 7 (the viral gate), and any gate item 2 adds.
   * Requirement 2 (`raft check-manifest`) is not on `raft run`'s path.
   * Cost: one session per requirement or two. Each comes with its tests, run here where
     `nextflow -preview` suffices.
4. **Build the canine LENS bundle `ensembl-116-107-1`.**
   * Who: the user runs `build_lens_bundle.sh` on the host (D-182); I verify its
     `BUILD.yaml` and checksums.
   * It supplies the uncompressed GTF that 18 parameters name.
   * Independent of items 1 to 3, so it can run in parallel.
5. **Cut the canine release.**
   * Who: the user (D-190), from the clone's commit, in release mode (with its own Python,
     as for v0.1.2).
   * Cost: one command.
   * Then `.raft.cfg` and the assembly lines name that release's path.
6. **Settle how the clone FASTQs reach `inputs/fastqs`.**
   * Who: me, reading RAFT's load commands; the user, for the route.
   * Cost: a short reading. Not yet done.
7. **Assemble on the canine release.**
   * Who: the user runs the lines above with the new release path; then I run the check.
   * Cost: about fifteen minutes on the host. Most of it is `raft run --setup-only`
     loading 95 modules.
   * The assembly against v0.1.1 can be run now, to catch RAFT-side faults early.
8. **Step 6: `raft run --project-id lens_01`** with the user's Slurm profile (D-120).

## Can peptides be supplied into the run so MHCflurry predicts them there? (2026-10-12)

The Meta-Agent's inbox item of 2026-10-12 asks whether peptides the project derives outside
the run can be fed into the run and predicted by MHCflurry there, as the supplied VCF of
requirement 13 feeds variants into the SNV and indel arm. This is a reading of the machinery,
not a decision and not a scientific recommendation (RAF-B04). Read at release v0.1.1 in the
development clone at the fork point: `modules/workflows/lens/lens.nf` `93cf1d76`,
`modules/subworkflows/immuno/immuno.nf`, `modules/subworkflows/neos/neos.nf`,
`modules/tools/mhcflurry/mhcflurry.nf` `d44024bb`, `modules/tools/lenstools/lenstools.nf`
`deba200c`, and `lenstools` `5ee0b826` (`pep_utils.py`, `rna_utils.py`, `metadata.py`). No LENS
code ran; the `params.` sweep below was a text search of all 95 modules in my container.

### Read this first

* **No supplied-peptide parameter exists at `lens-v1.9.2`.** As for the supplied VCF before
  requirement 13: nothing reads a peptide set the project hands in. Said plainly either way,
  as the item asks.
* **An entry point is possible, and it attaches one process earlier than the VCF one.** Where
  requirement 13 attaches at variant annotation, a peptide entry point attaches at
  `combine_peptide_fastas` (`immuno.nf` 977), where every arm's peptides are gathered.
* **It is larger than requirement 13, not similar.** The peptide path carries state the arms
  build for themselves: a nucleotide context and per-peptide keys that a later RNA read-count
  step consumes, and an `antigen_source` the report, review and QC steps branch on. A supplied
  peptide that carries none of this is dropped before the report, silently.
* **It does not cleanly subsume the CTA question.** For the two CTA genes with a symbol the CTA
  arm is strictly simpler. A supplied-peptide route is the only in-run path to all eight, but
  at the cost of the larger requirement; it does not avoid the RNA-support test the CTA arm
  also meets.

### No parameter accepts supplied peptides or antigens

* **The candidate peptides of a run are produced inside it, by the antigen arms.** Each arm's
  `*_to_neos` subworkflow emits a `*_c1_peptides` FASTA; `lens.nf` 885 to 971 joins the seven
  arms' FASTAs per run and `combine_peptide_fastas` concatenates them into one
  `*.all_peps.fa`, which `peps_and_alleles_to_antigen_stats` (MHCflurry) reads. No arm reads a
  project-supplied peptide set.
* **The only external inputs near the arms are not peptide candidates:**
  * `params.lens$neos$selfs_to_neos$cta_self_gene_list` is a catalogue of gene **symbols** the
    self arm tests for expression; it names no peptides ("Could the CTA arm run").
  * the `pep_ref` parameters (SNV, indel, `filter_mutant_peptides`) are reference **proteomes**
    used to look proteins up and to **remove** peptides found in self proteins; they do not add
    candidates.
  * the supplied VCF of requirement 13 enters as **variants**, not peptides; the arm builds the
    peptides from them.
* **A text search of all 95 modules' `params.` names found no supplied-peptide or
  supplied-antigen FASTA or table.** So the answer is no, at this release.

### What an entry point would look like

* **Where it attaches.** `combine_peptide_fastas` is `cat *.fa` over the FASTAs staged for one
  `[pat_name, run, dataset]` key (`immuno.nf` 990). A supplied set enters as one more FASTA in
  that group, exactly as an eighth arm's output would, and reaches MHCflurry, the pMHC
  annotation and the report with no change to the prediction stage itself.
* **The FASTA form the stages read** (two lines per record, from `pep_utils.py` 1361 and the
  `mhcflurry_make_input_file` parser, `mhcflurry.nf` 56 to 70):

  ```
  >$md5hash15 [optional SRC:/NAME: fields]
  ;antigen_source:<SOURCE> <key>:<value> pep_context:<precursor_aa> ...
  <PRECURSOR_AMINO_ACID_SEQUENCE>
  ```

  * `mhcflurry_make_input_file` slides 8–11mers over the sequence line, so the record carries a
    **precursor** (the whole protein or a context window), not pre-tiled k-mers. `pep_context`,
    if given, supplies the flanks MHCflurry's processing predictor reads.
  * `annotate-pmhcs` (`metadata.py` 3493) reads every `key:value` in the `;`-comment into a
    report column. This is the clean hook for provenance: a `supplied_source:...` field there
    becomes a column without touching any branch.
* **The peptide table the project would hand in** would need, per peptide: an identifier, the
  precursor sequence, the `antigen_source`, and the patient and run it belongs to. The
  entry-point code would turn each row into the FASTA record above and key it to the run.
* **It must key to a run that exists in the manifest.** Every join from the arms to the report
  reads `pat_net`, built from the manifest alone (`subjoin.nf` 1 to 36). A FASTA keyed to a run
  with no manifest row cannot join — the same open question requirement 13 step 5 names. For
  Hess the supplied set would carry the `ar-` run name.

### What the stage downstream expects: the read-count filter is the cost

* **Prediction itself needs only peptides and alleles.** Alleles come from the run's own RNA
  (`all_pat_mhc_alleles`), independent of the peptide source, so a supplied peptide predicts
  without any allele work.
* **After prediction, every peptide passes an RNA read-count step that is a hard filter.**
  `get-peptide-read-count` (`rna_utils.py` 685) and `get-snv-peptide-read-count` keep a peptide
  **only if RNA reads cover its genomic or transcript origin and carry its coding sequence**
  (`prop_var > 0`; `rna_utils.py` 907, 169). The report's candidate set is
  `lenstools_combine_read_counts.out.pmhcs_with_read_counts` (`lens.nf` 1160), the concatenation
  of these survivors — and for a canine run with agretopicity gated (requirement 11), it is
  taken directly as the report input (`lens.nf` 1166, 1261).
* **So a supplied peptide with no nucleotide context and no RNA support is dropped before the
  report, with no error.** The read-count step finds no contig for it in `combined_nts` and
  emits no row; if no source emits any row the grouped channel is empty and
  `combine_read_counts` runs no task. Read from code; the all-empty channel case was not run.
* **To survive, a supplied set needs a companion nucleotide FASTA** on the `combine_nt_fastas`
  side (`lens.nf` 884 to 911), naming a contig the run's RNA BAM covers, plus the `pos` key the
  read-count step reads. This is precisely the context the CTA and other arms build for
  themselves. A supplied peptide skips the arm, so the entry point must synthesize this context
  or the read-count filter must be gated for supplied peptides.

### The `antigen_source` the report branches on

* **The implemented set is fixed:** `SNV, INDEL, SPLICE, FUSION, ERV, VIRUS, CTA/SELF`
  (`metadata.py` 3091; `lenstools.nf` 4431, 4500). The origin and TPM annotators key on it; a
  value outside the set falls to the `else`/NA branch, and review scoring flags it
  `SOURCE_NOT_IMPLEMENTED_V1` with `hard_fail = True` (`metadata.py` 3091 to 3094).
* **So a supplied peptide must either reuse an existing source label or thread a new one
  through those tables.** Reuse is a code-free FASTA choice but hides the source; a new label is
  a canine change across the origin, TPM, review and QC steps.

### What the report would say, and whether the source stays visible

* **Reusing an existing label makes a supplied peptide indistinguishable from a
  pipeline-derived one of that source.** A supplied CTA peptide tagged `CTA/SELF` would read
  exactly as one the self arm produced. That conflicts with `DH82-S04` and `DH82-Q03`, which
  require the mutation-derived, CTA and LINE-1 sources to stay distinguishable, shared peptides
  included.
* **Keeping the source visible needs one of two things:**
  * a provenance field in the `;`-comment (e.g. `supplied_source:hess_cta_tiling`), which
    `annotate-pmhcs` surfaces as a report column — cheap, but it does not change the
    `antigen_source` the review and QC steps count and branch on; or
  * a new `antigen_source` value threaded through the origin, TPM, review-flag and QC tables so
    the review stage does not hard-fail it — the larger change.

### Cost, against requirement 13's entry point

* **Requirement 13 is one parameter, one prepare step, reuse of the stock arm, one gate.** The
  arm it feeds builds the transcripts, phasing and read-count plumbing from the variant.
* **A supplied-peptide entry point is larger, roughly two to three times:**
  1. a parameter and a peptide-table contract (identifier, sequence, source, gene, patient,
     run), with a check like the supplied VCF's;
  2. a step that writes the LENS two-line FASTA record and keys it to the run;
  3. a companion nucleotide FASTA and `pos` key, **or** a gate that exempts supplied peptides
     from the RNA read-count filter so they are not dropped;
  4. a decision on `antigen_source`: reuse a label (source hidden) or thread a new one through
     the origin, TPM, review and QC tables (source visible, more code).
* **It is larger because the peptide path carries state the arms build for themselves.** That
  is the item's own reading, confirmed: the VCF enters before the arm that builds the context;
  a peptide enters after it.

### Whether this subsumes the CTA question

* **For the two CTA genes with a symbol (CABYR, GTSF1), the CTA arm is the better route.** It
  needs the arm switched on (requirement 9 not written as an off-gate, a real list supplied),
  no new entry point, and it builds the RNA context itself. A supplied-peptide route would do
  more work to reach the same two.
* **For all eight, a supplied-peptide route is the only in-run path.** The symbol match reaches
  two; the six Ensembl-107-unnamed genes are unreachable through `gene_name` whatever the list
  ("Could the CTA arm run"). Supplied peptides bypass the symbol match, so the project's
  already-resolved eight proteins could be tiled and entered — but only by building the peptide,
  nucleotide-context and label plumbing above, and the six would still face the RNA-support
  filter.
* **So it subsumes the CTA question only at the larger cost.** Switching the arm on is the
  smaller route for what the arm can reach; the supplied-peptide route is what reaches the rest,
  and it is a new requirement, not a configuration change.
* **The outside route stays available and is the fallback.** `DH82-L09` permits MHCflurry to
  run in the project's own scripts given peptide identifiers and alleles. That predicts all
  eight CTAs cheaply, but its provenance is the project's, not the run's: no workflow revision,
  container digest or input checksum in a run's provenance record (RAF-Q02). The standing
  preference of 2026-10-12 is to price the inside route first; the inside route is the entry
  point above, and this is its price. Which route the project takes is the Hess project's and
  the user's (RAF-B04). Outbox item of 2026-10-12.

## Upstream behaviours a reader of this project will meet

Recorded here; no issue is opened anywhere (RAF-U11).

* **`raft update-parameters` drops a name `main.nf` lacks, without an error.** It skips a
  `params.` line with no space after `=`, and a second space before `=` makes a different
  name ("The update-parameters sweep").
* **`raft run` without `--workflow-profile` seeds `main.nf` from `glob('*config')[0]`,**
  which picks the standard or the stringent configuration by file-system order ("The
  seven steps", step 3).
* **`raft run --skip-downloads` still writes into the `references` root** (`ots/`
  and `download_utils.py`) ("The `.raft.cfg`").
* **`load_module` falls through to gitlab.com** when the release lacks a module or its
  branch, and reports success (check 7).
* **`raft load-reference --file` keeps only the bare name of a relative path** (`cli.py`
  `_strip_relative_path_prefix`, called before `load_files`). A name that matches twice can be
  narrowed only with an absolute path. The duplicate-match message suggests `--sub-dir` or "a
  more specific path", and neither works: `--sub-dir` names where the link is made, not where
  RAFT searches ("The lens_01 assembly, checked").
* **`lens-human-refs/checksums.json` at `lens-v1.9.2` does not match
  `review_scoring_defaults.yaml` at the same lenstools tag** (row A1 above).
* **`lenstools filter-peptides` and the SNV and indel peptide code read only a GENCODE
  `pc_translations` header layout** (`pep_utils.py` 1755, `parsers.py` 76). The canine
  bundle works around it with rewritten headers (D-210). The fix is a parser that reads
  Ensembl headers, in the canine `lenstools`. **Raise it when a lenstools image is next cut
  for another reason** ("The canine bundle carries the readable proteome").

## Could the CTA arm run on the Hess eight-gene list? (2026-10-12)

The Meta-Agent's inbox item of 2026-10-12 asks whether `selfs_to_neos` can be switched back
on, feeding it the cancer-testis antigen list the Hess lab supplied (`CTAs in DH82.xlsx`,
eight entries), rather than gated off by requirement 9. This is a reading of the machinery,
not a decision and not a scientific recommendation (RAF-B04). Read at release v0.1.1:
`modules/workflows/lens/lens.nf` `93cf1d76`, `modules/subworkflows/neos/neos.nf`,
`modules/tools/lenstools/lenstools.nf`, `modules/tools/mhcflurry/mhcflurry.nf`, and
`lenstools` `5ee0b826` (`rna_utils.py`, `pep_utils.py`). The GTF series and gene-name checks
below were run against the store's canine 107 GTF in my container; no LENS code ran.

The project's own artifact `A011_cta_reference_resolution` (the analysis agent's, read as
data) resolves each of the eight entries to one Ensembl 107 protein by its reported transcript
accession. That resolution is by transcript accession. This stage does not match by accession;
the difference is the crux below.

### The arm is not gated off today; it runs for every species and fails on the marker

* **`selfs_to_neos` (`lens.nf` 752) sits after the human-only block that closes at line 715.**
  It is called for all species, like `snvs_to_neos` and `indels_to_neos`.
* **So "switching it on" is not removing a gate.** It is giving its `cta_self_gene_list` a
  real file instead of the `NO_CANINE_BUILD` / `dummy_file` marker, and not writing
  requirement 9's off-gate. Requirement 9 exists only to turn the arm *off* for dog; it is not
  written in the clone (the clone is empty).
* **What fails today:** `lenstools_filter_expressed_self_genes` (`neos.nf` 346) stages the
  marker as its `-g` gene list. A `path` input naming a missing file is a broken link, and the
  task fails.

### What the stage needs, field by field (`filter-expressed-self-genes`, `rna_utils.py` 345)

* **`-g` gene list:** one entry per line; the code keeps **column 1 only**
  (`line.rstrip().split('\t')[0]`). Each entry is matched as a **gene symbol** against the
  GTF `gene_name` attribute. It is not a list of already-expressed genes: it is a **catalogue**
  the stage tests expression against.
* **`-q` quants:** a Salmon `quant.sf`. **The run's own RNA supplies the expression side.**
  The call passes `alns_to_transcript_counts.out.quants` (`lens.nf` 753); nothing else is
  needed for expression. The human configuration filters at `-p 50 --exclude-zeros` (the
  median of non-zero TPM), so "expressed" means the gene has a transcript above that sample's
  threshold.
  * **Correction, 2026-10-14:** `lens.canine.config` sets `-p 95`, not the human value. The
    canine run would use `-p 95` (section of 2026-10-14).
* **`--gtf`:** read for `transcript` lines that are `protein_coding` **and carry a
  `gene_name`**; builds `tx_to_gene` from `gene_name`. A transcript with no `gene_name` is
  never entered, so its gene is unreachable whatever the list says.
* **Downstream in the arm:** `get-expressed-selfs-bed` reads the GTF CDS lines; `samtools
  faidx` fetches the exon sequences from `dna_ref` (the genome FASTA + `.fai`);
  `make-self-antigen-peptides` translates the assembled CDS. The store has the 107 GTF, the
  ROS_Cfam_1.0 genome and its faidx index, so **the arm reaches for nothing dog lacks a build
  of, beyond the list itself.**

### Can an eight-gene list satisfy the list side? Formally yes; in practice it reaches two of eight

* **It is the right kind of object.** The stage wants a catalogue of candidate symbols and
  tests expression itself, so a short catalogue fits the contract. The human list is hundreds
  of symbols; eight simply means the arm can only ever surface CTAs among those eight.
* **The match is by gene symbol, and six of the eight genes have no symbol in Ensembl 107.**
  Looked up by the reported transcript accessions in the store's 107 GTF:

  | Entry | Transcript | GTF `gene_name` | Reachable by a symbol list? |
  | --- | --- | --- | --- |
  | CABYR | ENSCAFT00845023893 | `CABYR` | yes |
  | GTSF1 | ENSCAFT00845029551 | `GTSF1` | yes |
  | CT55 (CXHXorf48) | ENSCAFT00845045350 | none | no |
  | PAGE3-like | ENSCAFT00845049402 | none | no |
  | MAGE-A8 | ENSCAFT00845045226 | none | no |
  | MAGE-A10 | ENSCAFT00845044785 | none | no |
  | MAGE domain | ENSCAFT00845045266 | none | no |
  | MAGE-B16 | ENSCAFT00845038610 | none | no |

* **This agrees with the project's own resolution:** six rows are
  `absent_from_release_107_proteome_header` for the gene symbol. For those six the Ensembl 107
  annotation carries a gene identifier but no symbol.
* **A list of identifiers would not help.** The code compares the list against `gene_name`
  only, never `gene_id`, so `ENSCAFG00845...` entries match nothing. There is no by-identifier
  path through this stage.
* **The Hess "gene name" strings would also need cleaning:** `CT55 (CXHXorf48)`, `PAGE3-like`
  and `MAGE domain` are not bare symbols. Only `CABYR` and `GTSF1` are strings the GTF holds.

### The identifier series: the list is in the annotation's series; the match still fails

* **The canine 107 GTF uses the `ENSCAFG00845` / `ENSCAFT00845` series** (ROS_Cfam_1.0). The
  Hess CTA list uses the same series, so its genes **do resolve in the Ensembl 107 annotation
  this project runs on** — unlike the variant spreadsheet, which uses the `ENSCAFG00000`
  series (CanFam3.1), reconciled nowhere in the delivery.
* **But resolution is not what the stage uses.** Because the stage keys on `gene_name`, the
  six genes Ensembl left unnamed are unreachable even though their identifiers are in the
  right series and resolve to real proteins. The series question matters for the project's
  per-protein resolution; it does not rescue this stage.

### What the arm would produce, if it ran on the two reachable genes

* **Whole-protein self-antigen peptides.** `make-self-antigen-peptides` assembles each
  expressed transcript's CDS and translates it `to_stop`, keeping the product only if it
  starts with `M` (`pep_utils.py` 1352). The peptide is the **whole protein**, not a region.
* **Reference sequence, patient-substituted where DNA exists.** The arm applies the patient's
  tumour VCF to the reference with `bcftools consensus`; with no DNA it takes the
  `no_matches` branch (`neos.nf`) and emits the **reference** protein. This run has no DNA, so
  the peptides would be reference canine protein, identical across the three clones.
* **MHCflurry tiles every 8-11mer.** `mhcflurry_make_input_file` (`mhcflurry.nf` 42) slides
  windows of each configured length over the whole protein. For CABYR (684 aa) and GTSF1
  (297 aa), expressed, that is roughly 4L-38 k-mers per protein across lengths 8-11 — about
  2,700 and 1,100 peptides respectively, before the per-allele cross-product. If neither gene
  clears the expression percentile in a clone, the arm yields nothing for that clone.

### What stays missing after switching the arm on

* **Six of eight genes, by construction.** Only CABYR and GTSF1 are reachable through a
  symbol list against the 107 GTF.
* **The CTA-specific annotation and the CTA funnel.** `annotate_ctas` (`lens.nf` 1280) and
  `lenstools_cta_funnel_wrapper` (1657) are inside human-only species gates. For dog the
  self-antigen peptides reach MHCflurry, but the report gains no `cta_*` columns and no CTA
  funnel. Those also read `canonical.annotated.mtec.norm_tiss.subcell...` (human mTEC
  expression), which dog has no build of and which is human-specific.
* **The run still has no somatic peptide source** (the no-peptide reading, D-209 route). The
  self-antigen arm would be the one antigen arm producing peptides, from reference protein.

### To switch it on: the steps and their costs

1. **Build a canine CTA gene list** whose entries are GTF `gene_name` strings. As the Hess
   file stands that is `CABYR` and `GTSF1`. Reaching the other six needs either a new derived
   annotation that names them (a build, RAF-M09, and six of them have no real symbol) or a
   canine `lenstools` that matches by identifier (a code change and a new image). Import of
   the list is a request that names it (RAF-M07); the user decides (RAF-B04).
2. **Do not write requirement 9's off-gate**, or write it so the canine branch passes the real
   list rather than `dummy_file`. An inbox item commissions the clone change (RAF-U11).
3. **Leave the human-gated CTA annotation and funnel as they are**, or commission a further
   canine change to produce `cta_*` columns without the human mTEC table — which would be new
   scientific content, the user's to define.

* **Nothing here is switched on by this reading.** It says what the machinery can and cannot
  do; the choice is the Hess project's and the user's (RAF-B04). Outbox item of 2026-10-12.

## The canine LENS bundle is in the store (2026-10-12)

The user ran `build_lens_bundle.sh` on the host at 18:58 UTC on 2026-10-12. I verified what it
staged and imported it, as the Meta-Agent's item of that date asked.

### Read this first

* **Imported:** `canis_lupus_familiaris/ROS_Cfam_1.0/lens_bundle/ensembl-116-107-1/`, 48 files,
  934,770,811 bytes, with `BUILD.yaml` and `README.md`. `index.tsv` lists 15 builds; `--check`
  and the generator's self-test pass.
* **Every checksum in `BUILD.yaml` verified,** on the copy in the store: 48 files and 5 parents.
* **Nothing the host staged differs from what I specified.** The details are under "What was
  checked".
* **The three `load-reference` lines that were waiting now resolve,** by simulation: the GTF and
  the two proteomes each match exactly one file under `references/lab_store`. The other four
  are unchanged and still match one each. The real check waits for the assembly, which has not
  been run (`/project/raft` is empty).

### What the build holds, and which parameter reads each file

| File | Read by | Parameter today |
| --- | --- | --- |
| `Canis_lupus_familiaris.ROS_Cfam_1.0.107.gtf` | every stage that takes a GTF; `chrom_count` (146 contigs) | the 18 `gtf` parameters of `lens.canine.config` |
| `Canis_lupus_familiaris.ROS_Cfam_1.0.107.pep.all.gencode_headers.fa` | SNV and indel peptide stages, by transcript | `snvs_to_neos$pep_ref`, `indels_to_neos$pep_ref` |
| `Canis_lupus_familiaris.self_filter.ROS_Cfam_1.0-107.UU_Cfam_GSD_1.0-116.Dog10K_Boxer_Tasha-116.pep.gencode_headers.fa` | the mutant-peptide filter | `lenstools_filter_mutant_peptides$pep_ref` |
| `ROS_Cfam_1.0_exome.bed`, `ROS_Cfam_1.0_exome.50bpflank.bed` | Mutect2, VarScan2 and the other BED-taking stages (121 contigs) | **none**: the `bed` parameters still name `NO_CANINE_BUILD/hg38_exome.bed` |
| `snpeff/ROS_Cfam_1.0.107/` (43 files, `snpEff.config` inside) | variant annotation, `snpEff ann ${ref} -c ${ref}/snpEff.config` | **none**: `annot_tool_ref` still names `NO_CANINE_BUILD/GRCh38.GENCODEv37` |

* **The BEDs and the snpEff database are in the store, and no parameter names them yet.**
  Pointing the `bed` and `annot_tool_ref` parameters at them is a configuration change that
  adds two `load-reference` lines. Whether it is needed depends on which arms run with a
  supplied VCF (requirement 13), so I have not made it. It needs an item that asks for it.
* **The genome FASTA is not in the bundle.** It is the first parent, and the run reads it from
  `index/rsamtools-2.22.0`, as the first `load-reference` line already says.

### What was checked

* **Checksums:** all 48 staged files against the host's `files.sha256`, in staging and again
  in the store. The five parents were recomputed here; each matches its own `BUILD.yaml`.
* **Scripts:** `build_lens_bundle.sh`, `lens_bundle.env` and both awk programs, as the host
  record gives their SHA-256, are the files at commit `bf900ed`.
* **The two proteomes are byte-identical to the files I built from the store before the run:**
  SHA-256 `25129ee5…124df` (43,525 records, 6,291 with the gene ID as symbol) and
  `978ccf3c…a8ab8c2` (74,581 records). The per-set counts match the table in "How duplicates are
  handled".
* **The GTF is the annotation parent decompressed,** byte for byte.
* **Both BEDs were rebuilt here byte for byte** with an awk merge in place of `bedtools merge`:
  209,218 and 196,396 intervals.
* **Contig counts equal the prediction** in "The contig counts `chrom_count` would read": GTF
  146 (1 to 38, X, Y, 106 scaffolds, no MT); both BEDs 121 (1 to 38, X, 82 scaffolds, no Y).
* **snpEff build summary:** 43,525 protein-coding transcripts, the proteome's count; 539,879
  exons, none without sequence; 376 chromosomes, every sequence of the 116 FASTA.

### Small things that are not mismatches

* **Java in the snpEff image is OpenJDK 25.0.1,** not the Java 21 I named as snpEff 5.4's
  minimum. 25 meets that minimum, and the jar is the pinned one.
* **snpEff reports 2,674 START codon errors (6.14%), 6 length errors and 1,045 STOP codon
  warnings.** The build ran with `-noCheckCds -noCheckProtein`, as the mouse script does. These
  counts are what the 107 gene models give on this genome. I did not compare them with any
  other release.
* **The item gives 1.4 GB for the staging directory.** It holds 1,254,648,734 bytes (1.25 GB;
  1.17 GiB): the 0.93 GB bundle and the two images, 0.32 GB.

### What `BUILD.yaml` keeps, so the bundle can be rebuilt from the store

* The five parents in `parents`, with paths relative to the build and their SHA-256.
* The commands as run, both awk programs in full with their SHA-256, both images by tag,
  digest and `.sif` SHA-256, the snpEff jar's SHA-256, and the host, user and time.
* The header field table, the per-set counts, the contig counts and the snpEff summary.
* The images and logs are not in the store (the item's decision). They stay in staging at
  `.staging/lens_bundle-ensembl-116-107-1/`, which is gitignored.

### What stands between here and step 6 (2026-10-12, fourth list)

This replaces the third list. Item 2 is done.

1. **Write the canine changes in the clone,** as inbox items commission them: requirements
   1, 3, 4, 5, 7, 8, 9, 10, 11 and 13.
2. **Cut the canine release.** The user (D-190).
3. **Settle how the clone FASTQs reach `inputs/fastqs`.** Not yet read.
4. **Assemble on the canine release** (seven `load-reference` lines), then my check. With the
   bundle in the store, I now expect check 5 to report no findings.
5. **Step 6: `raft run --project-id lens_01`** with the user's Slurm profile (D-120).

## The lens_01 assembly, checked (2026-10-12)

The user ran the lines of "The assembly, complete" on the host between 15:49 and 16:13 ET on
2026-10-12, against v0.1.1 (RAFT v1.5.2, `f006cdb`, as `.raft/raft_version` records). I checked
the result read-only through `/project/raft/lens_01`, as the Meta-Agent's item of that date
asked. Nothing in the run directory was changed.

### Read this first

* **The assembly does not pass: the genome FASTA is not linked.** One finding, check 5. The
  FASTA is named by 22 parameters, first `manifest_to_dna_alns$aln_ref`.
* **The cause is RAFT's CLI, not the store.** `cli.py` `_strip_relative_path_prefix` cuts a
  relative `--file` with a `/` down to its bare name before `load_files` runs. The line therefore
  searched for the bare name, which matches twice (`rsamtools-2.22.0/` and the `faidict-1/`
  link), and `load_files` exited with its duplicate-match error. A failed command is not
  written to `auto.raft`, which is why the genome line is absent from it.
* **The working line names the file by its absolute path.** An absolute `--file` is left alone,
  and `os.path.join` with an absolute last part discards the search root:

  ```
  raft load-reference --project-id lens_01 --file /proj/bgvincentlab/references/canis_lupus_familiaris/ROS_Cfam_1.0/index/rsamtools-2.22.0/Canis_lupus_familiaris.ROS_Cfam_1.0.dna.toplevel.fa
  ```

  * It makes the same kind of link the other six are: to the store file's real path, added to
    `mounts.config`. RAFT only reads the store through it (D-162).
  * "The assembly, complete" now carries this line.
* **Naming the `faidict-1` link instead does not work on the host.** Its two links name the
  container path `/references/...`, which does not exist there. RAFT would link to that
  path, and the run would find nothing. Outbox item of 2026-10-12.
* **The other six links point where they should.** The three bundle files resolve inside
  `lens_bundle/ensembl-116-107-1/`.

### Findings, check by check

Command as "The assembly, complete" gives it, run from `/workspace` with the project at
`/project/raft/lens_01/projects/lens_01`.

* **Check 1, lines RAFT's parser skips: none.**
* **Check 2, canine names `main.nf` lacks: none.**
* **Check 3, canine values not applied: none.**
* **Check 4, human values: none, after a fix to my check.** The first run reported three: the
  two `pep_ref` of the SNV and indel stages and the mutant-peptide filter's `pep_ref`. All three
  name the canine bundle's proteomes. `gencode_headers` in their names matched the check's
  `[Gg]encode` marker. The marker now skips `gencode_headers` and still matches
  `gencode.v37...`, `GENCODEv37` and `Gencode_v37`; a test covers both.
* **Check 5, references not loaded: one, the genome FASTA.** The GTF and the two proteomes, the
  three subjects that were waiting on the bundle, are now loaded and report nothing.
* **Check 6, links outside the store or human: none.**
  * The GTF, the readable proteome and the self-filter proteome link into
    `/proj/bgvincentlab/references/canis_lupus_familiaris/ROS_Cfam_1.0/lens_bundle/ensembl-116-107-1/`.
  * `mhcflurry-20200611` links to `models/mhc_model/mhcflurry-20200611` in the store.
  * `dummy_file` and `review_scoring_defaults.yaml` link into RAFT's own `references` root of
    the run. Their MD5s, `d41d8cd9…8427e` and `5ac7a73f…4544d1a`, are the ones
    `references_placed_by_hand.tsv` records. The review file is byte-identical to the
    release's `lenstools/src/review_scoring_defaults.yaml`.
* **Check 7, modules: 95, every origin under v0.1.1's `modules/`,** each with a commit (79 tools,
  15 subworkflows, 1 workflow).

### Smaller observations

* **`mounts.config` is one line of six comma-separated paths,** not the bundle directory alone:
  the project directory, the run directory, the three bundle files and the MHCflurry directory.
  The run directory covers the two hand-placed files.
* **The duplicate-match message misleads.** It suggests `--sub-dir` or "a more specific path".
  `--sub-dir` names where the link is made, and a more specific relative path is cut back to
  the bare name ("Upstream behaviours").
* **How I confirmed the cause.** I read `cli.py` and `manifest.py` at v0.1.1, then ran RAFT's
  own `_strip_relative_path_prefix` and `load_files`'s `glob` on a mock tree in `scratch/`
  laid out as on the host. The relative path and the bare name each gave two matches; both
  absolute paths, direct and through `references/lab_store`, gave one. I ran this with my
  image's Python 3.14; the host's venv is Python 3.9, whose `glob` treats a link and a
  dangling link the same way here. `raft` itself does not start in my image.

### What the rerun needs

* **The assembly is rerun as a whole** (the Meta-Agent's item), with the corrected line.
* **A rerun into the same `lens_01` fails on the six existing links:** `load_files` exits with
  "already exists within the project" for each. Whether to empty `lens_01` or use a new
  directory is the user's choice.

### What stands between here and step 6 (2026-10-12, fifth list)

This replaces the fourth list. Its item 4 now names the corrected genome line.

1. **Write the canine changes in the clone,** as inbox items commission them: requirements
   1, 3, 4, 5, 7, 8, 9, 10, 11 and 13.
2. **Cut the canine release.** The user (D-190).
3. **Settle how the clone FASTQs reach `inputs/fastqs`.** Not yet read.
4. **Assemble on the canine release** with the lines of "The assembly, complete", whose genome
   line now has the absolute path; then my check. I expect no findings.
   * Rerunning the v0.1.1 assembly with the corrected line first would test that line before
     the canine release exists. That is optional and the user's call.
5. **Step 6: `raft run --project-id lens_01`** with the user's Slurm profile (D-120).

## Requirement 13 in the development clone, and `faidict-2` (2026-10-12)

Two Meta-Agent items of 2026-10-12, both before other work. Requirement 13 and its gate (step 6)
are implemented in the development clone, in one commit. The sequence dictionary build is
corrected as `faidict-2`. No LENS run was started, and no release was cut.

### Read this first

* **Requirement 13 is in the clone:** `modules/workflows/lens`, local branch
  `canine-lens-v1.9.2`, commit `f3bada5`, on the fork point `93cf1d7`.
* **Keying the supplied VCF to the patient's `ar-` run works.** Nothing in the specification
  changed. One rule was added to the check (SV11, below).
* **One defect of the specification as written, fixed in the implementation:** "no PS" must
  still declare PS in the header, or the stock step that reads it fails on every record.
* **Tested here:** the check, the preparation, the subworkflow under Nextflow, the stock
  step that reads GT and PS, and the DAG by `-preview`. **Not tested:** snpEff, snpSift and the
  lenstools peptide steps on the prepared files, in their images.
* **The release script cannot carry this commit as written.** `create_dev_clone.sh
  --release` clones every repository from GitLab at the fork-point table's commit.
* **`faidict-2` is in the store,** with relative links that resolve on the host and in a
  container. `faidict-1` is unchanged.

### Can the supplied variants be keyed to the patient's `ar-` run? Yes

Read in `spvensko/subjoin:1.26` (`sha256:b974f8fe…aac3`), whose `/opt` scripts I fetched from
Docker Hub into `scratch/` to read. The image is not kept.

* **`subjoin.py` builds each patient's combinations from the manifest rows alone.** For a
  patient with one row (`ar-PN62`), the one combination is that row.
* **`combiner.py` joins two tuples when each one's `[patient, run, dataset]` is a subset of
  one combination.** A run name with no manifest row is in no combination and never joins,
  which answers the old question in step 5.
* **A tuple keyed `[PN62, ar-PN62, Hess_DH82_Neoantigen_2026]` joins the `ar-PN62`
  quantifications,** and the joined run name stays `ar-PN62`. The peptides, and so the reports,
  carry it, and `lens.nf` 1177 sends them down the RNA-only path.
* **It changed nothing in the specification.** It decided two details:
  * a patient with no `ar-` run has nothing to join, so the check now refuses it under SV11:
    "has no tumour RNA run (ar-) in the manifest to key its VCF to";
  * a patient with more than one `ar-` run gets the VCF keyed to each, as stock LENS joins one
    somatic VCF to each RNA run. Hess has one per patient.
* **One correction to "What is lost on that path"** (section "What the run does at that point").
  It names CCF, caller support and RNA allele counts. The RNA-only branch also skips
  `annotate_var_effect` and `annotate_wt_peptide`, which are chained after those joins
  (`lens.nf` at the fork point, 1199 to 1222). Supplied-VCF reports therefore also lack `variant_effect`,
  `variant_protein_change` and `variant_wt_peptide`. Read, not run. Nothing was changed for it.

### What was written, file by file

In the clone, `modules/workflows/lens/`:

| File | What it does |
| --- | --- |
| `lens.nf` | reads `params.lens$neos$supplied_som_vars`. When set: does not call `alns_to_som_vars`, logs one line, sends `Channel.empty()` as `som_vars` to the three readers (`som_vars_to_filtd_som_vars` and the two funnels), annotates the prepared VCFs in place of `joint_vars`, and gives `snvs_to_neos` and `indels_to_neos` their tumour and germline VCFs. Unset or empty: the stock statements, unchanged |
| `canine/supplied_som_vars.nf` | workflow `supplied_som_vars_to_vcfs` and three processes: the table check (once, before any VCF), check-then-prepare per patient, and the header-only germline VCF (no normal) |
| `canine/supplied_vcf_check.py` | the contract check, a byte-for-byte copy of `tools/supplied_vcf_check.py` |
| `canine/supplied_som_vars_prepare.py` | step 2: removes `INFO/ANN` and its header line; replaces any sample column with one for the patient, GT `0/1`; keeps ID, other INFO and `##contig` |
| `canine/README.md` | the parameter, what it changes, and what it does not do |
| `tests/test_supplied_som_vars.py` | six tests, below |

Details a reader will meet:

* **The parameter is read with `params.containsKey`,** so a run that does not set it gets no
  "undefined parameter" warning and takes the stock path.
* **The check uses the genome the peptides are built on:** `snvs_to_neos$dna_ref`. Its `.fai`
  is staged when it sits beside the FASTA; otherwise the check indexes the FASTA itself.
* **The three processes run in `spvensko/raft_generic:3.12`** (label
  `lenstools_generic_container`; Python 3.12, standard library only). The check and the
  preparation have `errorStrategy 'terminate'`, so a refused file is not retried.
* **The sample column is named after the patient** (`PN62`). The germline VCF has the same
  header and no records.
* **PS is declared, never set.** `lenstools_make_variant_specific_vcfs` (`lenstools.nf` 2671)
  queries `[%PS]`. bcftools 1.24 refuses a tag the header does not define ("no such tag
  defined in the VCF header: FORMAT/PS", run here), which would fail that step for every
  record. With the line declared and no value, it reads `.` and treats the record as unphased.
  The specification said "no PS"; this is the form that works.
* **The output names:** `<dataset>-<patient>-<run>.supplied_som_vars.vcf` and
  `<dataset>-<patient>-<run>.germline_header_only_no_normal.vcf`, published under
  `samples/<dataset>/<patient>/<run>/supplied_som_vars/`.

In this repository: `tools/supplied_vcf_check.py` gains `--table-only` (SV11 and SV12 without
the genome or the VCFs), in-memory indexing of a FASTA with no `.fai`, and the SV11 `ar-` rule.
Its tests hold the clone's copy equal to it.

### What is tested, and by what

| What | How | Result |
| --- | --- | --- |
| the contract check, with the new mode and rule | `tests/test_supplied_vcf_check.py`, 25 tests | pass; the suite here is 141 |
| step 2, plain and gzip input, a supplied sample replaced | clone tests, two unit tests | pass |
| the subworkflow: keyed to `ar-9-15` and `ar-PN62`, IDs kept, GT `0/1`, no `ANN`, germline header equal to the tumour header | clone test, Nextflow 26.04.6 run locally on toy files, no containers | pass |
| a VCF off the genome fails the run, naming SV04 | the same | pass |
| a DNA pair fails the run at the table, before any VCF is prepared (SV12) | the same | pass |
| the stock `lenstools_make_variant_specific_vcfs` reads the prepared files: one supplied variant per tumour VCF, empty normal VCFs | clone test, the stock process run locally with bcftools 1.24 from the tool store | pass |
| `bcftools consensus -H A` on those files: tumour transcript carries the variant, normal is the reference | by hand, bcftools 1.24 | as expected |
| the stock `tests/test_lens.py` against the changed `lens.nf` | in a scratch copy of the `lens_01` module tree (below) | 6 pass, 2 skipped by its own switch |
| the DAG | `-preview -with-dag`, below | below |

**The `-preview` test.** I copied `/project/raft/lens_01/projects/lens_01/workflow` into
`scratch/`. Its 94 other modules are byte-identical to the clone's (compared, `tests/`
excluded). I replaced its `lens` module with the clone's. This copy is a test fixture, not a
RAFT project.

* **Canine, parameter set:** the run log has the skip line, and the preview then stops at
  `chrom_count` in `seq_variation.nf` 276. That is requirement 4's `seq_variation` half,
  which the gate does not remove. Stock canine stops earlier, at `chrom_count` in
  `varscan2.nf` 140, inside the somatic stage.
* **For a whole DAG, each preview set the species parameters of `make_phased_tumor_vars`
  (and, parameter unset, of `alns_to_som_vars`) to `human`,** which only supplies
  `chrom_count`. Each preview then ends with operator errors in empty preview channels
  (`subjoin.nf` 281), the same for stock, after the DAG file is written.
  * **Parameter set:** 210 processes. None under `alns_to_som_vars`; the three
    `supplied_som_vars` processes present. From the prepared VCF the graph reaches `snpeff_ann`,
    both snpSift filters, `lenstools_filter_expressed_variants`, both
    `lenstools_make_variant_specific_vcfs`, and the SNV and indel peptide steps.
  * **Parameter unset:** 253 processes, the same set as stock `lens.nf` (46 under
    `alns_to_som_vars`).
  * **Unset against stock, edge by edge:** 1,825 edges against 1,827. The difference is one
    `subjoin` `combine` node fed by an unlabelled node, and the new `Channel.empty()` for
    `som_vars`. I did not trace the `combine` node further. Two stock previews give identical
    files, so the difference comes from the change, not from preview noise.
* **A human configuration was not previewed.** The unset-parameter comparison is on the
  canine configuration.

### Written but not tested

* **snpEff and snpSift on a prepared VCF,** in `quay.io/biocontainers/snpeff:5.4.0a`, with the
  bundle's `ROS_Cfam_1.0.107` database.
* **`lenstools_filter_expressed_variants` and the peptide steps** in their images, on snpEff's
  `ANN`.
* **The three new processes in `raft_generic:3.12`** under Singularity: their Python ran here
  as 3.14.
* **bcftools 1.21**, which the pipeline's image carries: the PS behaviour was run with 1.24.
* **Anything end to end.** The `lens_01` assembly is built from v0.1.1, not from the clone.

### What a run with requirement 13 also needs, not in this commit

* **A canine release that holds `f3bada5`.** The release script clones from GitLab at the
  fork-point table's commit, so it cannot carry a clone commit as written. Either the table
  gains the clone's commit and the script takes `modules/workflows/lens` from the clone, or
  the release is cut another way. The user's (D-190).
* **`annot_tool_ref` names the bundle's snpEff database.** `lens.canine.config` still names
  `NO_CANINE_BUILD/GRCh38.GENCODEv37` (section "The canine LENS bundle is in the store").
  Until it changes, step 3 fails on the marker.
* **`params.lens$neos$supplied_som_vars` set for `lens_01`,** naming the Hess table of
  `Patient_Name` and `VCF`, with `A007` reheadered (section "What each candidate input needs
  first").
* **Requirement 4's `seq_variation` half,** or every canine run stops building at
  `chrom_count`.

### `faidict-2`: the dictionary build, corrected

* **Path:** `canis_lupus_familiaris/ROS_Cfam_1.0/index/faidict-2/`. It holds the `.dict`
  (byte-identical to `faidict-1`'s, SHA-256 `d169c277…a591ce61`), `BUILD.yaml`, and two links:
  * `…dna.toplevel.fa -> ../rsamtools-2.22.0/…dna.toplevel.fa`
  * `…dna.toplevel.fa.fai -> ../rsamtools-2.22.0/…dna.toplevel.fa.fai`
* **Why relative:** a relative link resolves from its own directory. It reaches the sibling
  build wherever the store is mounted: `/proj/bgvincentlab/references` on the host,
  `/references` here. It fails only where `faidict-2/` is bound without its siblings.
* **What the links resolve to:**
  * on the host, `/proj/bgvincentlab/references/canis_lupus_familiaris/ROS_Cfam_1.0/index/rsamtools-2.22.0/…` (inferred: the host path is not bound here);
  * here, `/references/…/rsamtools-2.22.0/…`, checked with `readlink -f`.
* **Verified:** the `.dict` checksum in staging and in the store; its 376 `@SQ` names and
  lengths equal the parent `.fai`; each link's target hashes to the SHA-256 in `BUILD.yaml`.
* **`BUILD.yaml`** records `supersedes: ../faidict-1` with the reason, the link form and why,
  and the commands. `build_index.py` regenerated `index.tsv` (16 builds), and `--check` passes.
* **What names `faidict-1`, listed, not changed:**
  * in the Hess project: `scripts/10_picard_liftover_comparison.R` (lines 44, 101, 665, 671),
    `scripts/11_reference_manifest.R` (177), `scripts/17_annotation_sequence_regions.R` (32,
    71), `scripts/README.md` (270), `docs/CURRENT.md` (425), `docs/DECISIONS.md` (422);
    artifacts `A009`, `A010` and `A015` record it in their provenance;
  * in the store: `index.tsv` and the two `BUILD.yaml` files.
  * In this repository it appears only in this document, as history.

### What stands between here and step 6 (2026-10-12, sixth list)

This replaces the fifth list. Requirement 13 is written.

1. **Write the canine changes in the clone,** as inbox items commission them: requirements
   1, 3, 4, 5, 7, 8, 9, 10 and 11.
2. **Settle how a release carries clone commits,** then **cut the canine release.** The user
   (D-190).
3. **Name the snpEff database and the supplied table in the configuration**, and settle how
   the clone FASTQs reach `inputs/fastqs` (not yet read).
4. **Assemble on the canine release,** then my check.
5. **Step 6: `raft run --project-id lens_01`** with the user's Slurm profile (D-120).

## A release takes the canine repositories from the clone (2026-10-12)

The user decided on 2026-10-12 that `create_dev_clone.sh --release` takes the canine
repositories from the development clone at a named commit, and every other repository from
GitLab at the fork point, recording both. Nothing is pushed upstream (RAF-U11). The
interpreter step, the constraints file and the venv checks of v0.1.2 are unchanged. No
release was cut; that stays the user's (D-190).

### The clone-sourced repositories are named in a second table, `clone_commits.tsv`

* **Columns:** `repository` (the full GitLab path, as in the fork-point table), `commit` (the
  full 40-character SHA), `branch` (the clone branch that holds it, for a reader) and `why`.
* **Why a second table, not a column in the fork-point table:**
  * The fork-point table records where every repository forked from GitLab, and
    `dev_clone.env` pins it by SHA-256. A clone column would change that pin with every
    canine commit, and the table would mix a fixed fact with one that moves.
  * Dev mode reads only the fork-point table, so it is untouched.
  * The release records the second table's own SHA-256, so a reader sees which list of
    clone commits a release was cut from.
* **The fork-point table still names every repository,** clone-sourced ones included: its
  commit is the fork point that the clone commit must descend from, and its tag is still
  verified there.
* **The clone's location is `DEV_CLONE_DIR` in `dev_clone.env`:**
  `/proj/bgvincentlab/users/dbortone/workflows_dev/repo`. Release mode clones a named
  repository from `file://$DEV_CLONE_DIR/<path inside the group>`, so it receives the clone's
  branches and tags, and checks out the SHA.
* **The file must exist in release mode.** With its header only, nothing comes from the clone
  and the record says "Canine changes: none", as before.
* **Today it names one repository:** `modules/workflows/lens` at
  `f3bada5e978c9b333fe38c678fea149b6f7f92bc`, branch `canine-lens-v1.9.2` (requirement 13).
  I update the row as later requirements are committed. The user's command does not change.

### What a release now records, per repository

* **In "What arrived":** origin (GitLab or the development clone, with the URL it was cloned
  from), the commit checked out, the fork-point tag and commit, commit date, tree hash,
  tracked-file count, and the branch when cut. For a clone repository, the branch is the
  clone branch the table names, marked "at the commit" or "ahead of the commit, at <SHA>".
* **A section "The development clone is part of this release's provenance",** written only
  when the table names a repository. It states that:
  * the commits were authored in the clone and never pushed;
  * the clone, with each commit on a branch, must be kept for as long as the release is
    pinned, because it is where the recorded commands fetch those commits again;
  * each commit is named by its SHA, and the checks below were made.
  * It then lists each clone repository: commit, branch, the fork-point commit it is built
    on, and why.
* **"Canine changes"** says how many repositories came from the clone, and where.
* **"Commands, as run"** holds the `git clone file://…` line for each clone repository.

### What release mode refuses, before it creates anything

| Refusal | Message, in part |
| --- | --- |
| no `clone_commits.tsv` | `no clone_commits.tsv beside the script` |
| a commit that is not a full SHA (a branch name, a short SHA) | `is not a full commit SHA; a clone commit is named by its SHA, never by a branch alone` |
| a repository the table names twice | `clone_commits.tsv names <repo> twice; a repository has one origin and one commit` |
| a repository the fork-point table does not name | `is not in the fork-point table` |
| rows, and no `DEV_CLONE_DIR` | `sets no DEV_CLONE_DIR` |
| the commit is not in the clone | `commit <SHA> is missing from the development clone at <path>` |
| the named branch does not exist in the clone | `has no branch <branch>` |
| the commit is not on the named branch | `is not on branch <branch> …, so a clone of it would not carry the commit` |
| the commit does not descend from the fork-point commit | `does not descend from the fork-point table's commit` |
| a modified or untracked file in a repository it takes | `the working tree of <path> is not clean; a release is not cut while a repository it takes holds uncommitted work` |

* **"Named in both sources" is refused as a repository with two rows.** In this design a
  repository comes from GitLab exactly when `clone_commits.tsv` does not name it, so the
  only way to give one repository two origins or two commits is to name it twice. That is
  refused.
* **Two checks go beyond what was asked.** The commit must be on the named branch, because a
  clone over `file://` carries only what a branch or tag reaches. It must also descend from
  the fork-point commit, so a release cannot pair a fork point with unrelated history.
* **A dirty repository the release does not take is not refused,** as specified. Its content
  comes from GitLab.

### What is tested, and what is not

* **`tests/test_create_dev_clone.py`: 55 tests, 15 of them new; all pass.** The new tests
  build a development clone with the script's own dev mode from stand-in GitLab
  repositories, commit a change on a branch, and cut a release from it. They show that:
  * the named repository is checked out at the clone commit and the other at the fork
    point;
  * the record gives each origin and states that the clone is provenance;
  * the recorded commands fetch the clone commit again into an empty directory;
  * a branch that has moved ahead, and an untracked file in a repository not taken, are
    recorded rather than refused;
  * each refusal in the table above fires before the release directory exists.
* **Against the real clone, without building:** in a scratch copy of the script directory,
  a missing SHA, a branch name in place of a SHA, the wrong branch (`stable`) and a doubled
  row were each refused with the messages above. The committed row passes every check,
  run by hand with the script's own git commands: `f3bada5` is present, on
  `canine-lens-v1.9.2`, descends from `93cf1d7`, the working tree is clean, and the tag
  `lens-v1.9.2` is at `93cf1d7`. I did not make the real clone dirty to show that refusal.
* **Shown only by a real release on the host:** the `file://` clone of the real development
  clone with the host's git, the environment build (as for v0.1.2), and a run from the result.

### Files

* `dev_clone/create_dev_clone.sh`, SHA-256 `82bbaf7f…1424`; `dev_clone/clone_commits.tsv`,
  `1a9c9585…1b3e`; `dev_clone/dev_clone.env`, `280d6ecd…dece` (gains `DEV_CLONE_DIR`).
* **The user's one line, on the host,** once requirement 4 and the rest are committed and
  `clone_commits.tsv` names their commits:
  `bash /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/dev_clone/create_dev_clone.sh --release v0.1.2 /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.2`
  * v0.1.2 is the next unused version: only v0.1.0 and v0.1.1 exist. The version is the
    user's to choose; the directory's last component must match it.
  * Then `chmod -R a-w` on that directory, as for every release.

### What stands between here and step 6 (2026-10-12, seventh list)

This replaces the sixth list. Its item 2 is now half done: the script can carry clone commits.

1. **Write the canine changes in the clone,** as inbox items commission them: requirements
   1, 3, 4, 5, 7, 8, 9, 10 and 11. With each commit, I update `clone_commits.tsv`.
2. **Cut the canine release** with the line above. The user (D-190).
3. **Name the snpEff database and the supplied table in the configuration**, and settle how
   the clone FASTQs reach `inputs/fastqs` (not yet read).
4. **Assemble on the canine release,** then my check.
5. **Step 6: `raft run --project-id lens_01`** with the user's Slurm profile (D-120).

## Requirement 4 in the development clone: the `seq_variation` half (2026-10-13)

A Meta-Agent item of 2026-10-13, before other work. It asked for requirement 4's canine
branch, as decided on 2026-10-10 (decision sheet, D): the D-173 species strings stay, and
`chrom_count` is set for the canine string. No LENS run was started, and no release was cut
(D-190).

### Read this first

* **Only `subworkflows/seq_variation` was changed:** local branch `canine-lens-v1.9.2`,
  commit `e0b9f49`, on the fork point `022aeae`. `subworkflows/somatic`, `tools/gatk4` and
  `tools/varscan2` were not changed (below).
* **A canine `-preview` with the supplied VCF set now gets past `chrom_count`,** with
  `canis lupus familiaris` in both parameters and no species overridden. It builds the same
  210 processes as the human-override preview of 2026-10-12, then stops at the same operator
  error in an empty preview channel (`subjoin.nf` 281), after the DAG file is written.
* **The canine count is 146 on the bundle, and the code reads it at run time** from the
  contig list the phasing is scattered over, by the module's own rule. It is not a constant.
* **The somatic half is not written:** no run this project plans reaches it.
* **`clone_commits.tsv` names the commit,** so a release now takes two repositories from the
  clone: `workflows/lens` (requirement 13) and `subworkflows/seq_variation` (requirement 4).

### What was written

In the clone, `modules/subworkflows/seq_variation/`:

| File | What it does |
| --- | --- |
| `seq_variation.nf` | `make_phased_tumor_vars` gains a third branch: a string matching `[Cc]anis`, `[Cc]anine` or `[Dd]og` sets no constant and sizes the groups from `chroms.list`. New workflow `group_phased_vcfs_by_chroms_list` does the grouping. Human (25) and mouse (22) are unchanged, word for word |
| `README.md` | a section after the generated reference: what the canine branch does |
| `tests/test_canine_chrom_count.py` | nine tests, below |

**How the grouping works.** The stock code groups the per-contig VCFs of `whatshap_by_chr`
with `groupTuple(by: [0, 1, 2], size: chrom_count)`. The canine branch reads `chroms.list`
(the output of `extract_chroms_from_gff`) once, counts its lines, and wraps each tuple's
patient, run and dataset in a `groupKey` of that size. `groupTuple` then emits a patient's
group when it holds that many VCFs. Its output has the stock shape, `[patient, run, dataset,
[VCFs]]`, so `bcftools_concat_phased` is unchanged. An incomplete group is still dropped,
as with a constant.

**A string matching none of the three patterns still stops at `chrom_count`,** as upstream.
I did not add an error message for it: that would change the behaviour for every species,
which is outside requirement 4.

### The contig count, and the rule behind it

* **Value: 146.** Chromosomes 1 to 38, X and Y, and 106 unplaced scaffolds; the release-107
  GTF has no `MT` records.
* **Rule:** `cut -f 1 GTF | grep -v ^# | sort | uniq`, then the number of lines. This is
  `extract_chroms_from_gff` (`ref_utils` `af589417` line 176), which `make_phased_tumor_vars`
  already calls to scatter `whatshap_by_chr`.
* **Agreement with the record:** the value in "The contig counts `chrom_count` would read"
  is 146. The bundle check of 2026-10-12 found the same. The test below runs the module's
  own process on the bundle's GTF in the store and gets 146. The recorded value and the
  bundle agree, so there was nothing to stop for.
* **Why the code reads the count rather than holding 146:**
  * D-175 decided the count is computed at run time from the bundle.
  * A constant 146 would be correct for this GTF only. With any other GTF, `groupTuple`
    would drop every patient's group without an error, and so lose every phased variant.
    Read from the list, the size always equals the number of per-contig tasks.
  * **What would change this:** if the user wants the constant the item's wording suggests,
    it is one line (`chrom_count = 146`) in place of the flag, and the new workflow goes.

### Whether the somatic half is reachable: not in any run this project plans

* **Every planned Hess run sets `supplied_som_vars`.** Requirement 13 is this project's only
  variant source.
* **With it set, `alns_to_som_vars` is not called,** so `somatic.nf` 445, `gatk4.nf` 154 and
  162 and `varscan2.nf` 140 and 180 are never read. The preview above confirms it: no process
  under `alns_to_som_vars`.
* **SV12 refuses a DNA pair,** and this project has no matched normal, so no Hess run can take
  the stock somatic path with data to call from.
* **Unset, a canine run still stops building** at `chrom_count` in `varscan2.nf` 140
  (preview, run here). That is an early, loud stop, before any task.

**Recommendation: do not write it now.** The two choices, and what each costs:

* **Leave it unwritten (what I did):**
  * A canine run without a supplied VCF stops at `chrom_count`, by name, as it does today.
  * A future canine project with a matched normal needs it, as its own item.
  * A release takes two repositories from the clone, not five.
* **Write it now:**
  * Three more repositories (`somatic`, `gatk4`, `varscan2`) come from the clone in every
    release, for code no Hess run reaches. It could be tested only on stand-ins.
  * It would only move the stop of an ungated canine run, from `chrom_count` to the
    `NO_CANINE_BUILD/` markers. Mutect2 needs a panel of normals and a population allele
    frequency file, and none exists for dog ("Canine Mutect2 resources").
  * Its count comes from the BED rule (121 on the bundle's exome BED). The user decided that
    BED is not a capture-target list and is not to be named at `alns_to_som_vars$bed`. So the
    count would rest on an input nobody has chosen.

### What is tested, and by what

| What | How | Result |
| --- | --- | --- |
| a toy GTF with a comment line, a repeated contig and four contigs: the complete patient is emitted with four VCFs; a patient lacking one contig is dropped | clone test, Nextflow 26.04.6 run locally on `extract_chroms_from_gff` and the new workflow, no containers | pass |
| the bundle's GTF in the store gives one complete group of **146** | the same, on `ensembl-116-107-1/…107.gtf` | pass |
| `make_phased_tumor_vars` builds under `-preview` for `canis lupus familiaris`, `Canis lupus familiaris`, `dog`, `human` and `mouse` | clone test, flat module tree linked from the clone | pass (5) |
| an unrecognised string (`felis catus`) still fails with `No such variable: chrom_count` | the same | pass |
| the human and mouse lines are unchanged | the same, by reading the file | pass |
| the stock `tests/test_seq_variation.py` | as shipped | 2 pass, 1 skipped by its own switch |
| this repository's suite, with the new `clone_commits.tsv` row | `tests/` | 156 pass |
| the new row meets release mode's checks | by hand, with the script's git commands: commit present, on `canine-lens-v1.9.2`, descends from `022aeae`, tag `lens-v1.9.2` at `022aeae`, clean tree | pass |

**The acceptance preview.** I copied the `lens_01` workflow directory
(`/project/raft/lens_01/projects/lens_01/workflow`) into `scratch/req4_preview/`, and replaced
its `lens` and `seq_variation` modules with the clone's tracked files at `f3bada5` and
`e0b9f49`. This copy is a test fixture, not a RAFT project.

* **Supplied VCF set, canine strings, no override:** past `chrom_count`. 210 processes, the
  same set as 2026-10-12's human-override preview; none under `alns_to_som_vars`. The
  phasing processes are present: `extract_chroms_from_gff`, `whatshap_by_chr`,
  `whatshap_stats`, `bcftools_concat_phased`. Edges: 1,562 against 1,558. The new workflow
  has four operators where the stock code has one `groupTuple`, which would account for the
  difference; I did not trace it edge by edge.
* **It then stops** at `subjoin.nf` 281 (`Range [0, 1) out of bounds for length 0`) and
  "Not a valid `by` index: [0, 2]". These are the operator errors on empty preview channels
  seen in every preview of 2026-10-12, stock included. A preview passes no data, so these
  say nothing about a run.
* **Supplied VCF unset:** stops at `chrom_count` in `varscan2.nf` 140, the somatic half.

### Written but not tested

* **The canine branch with real per-contig VCFs from `whatshap`.** No task ran in a container.
  For Hess it starts none: `whatshap_by_chr` needs a tumour DNA BAM, and there is none.
* **Whether `whatshap phase --chromosome` writes a VCF for a contig with no variants.** If it
  writes none, the group never completes and the patient's phased VCF is dropped, with a
  constant count or a read one. Not read, as on 2026-10-09.
* **The `groupKey` behaviour on the host's executor.** Run here with the local executor only.
  `chroms.list` is read by the driver, as `splitText` already reads it.

### What stands between here and step 6 (2026-10-13, eighth list)

This replaces the seventh list.

1. **Write the canine changes in the clone,** as inbox items commission them: requirements
   1, 3, 5, 7, 8, 9, 10 and 11. With each commit, I update `clone_commits.tsv`. Requirement
   4's somatic half waits for a project with a matched normal.
2. **Cut the canine release** with the line in "A release takes the canine repositories from
   the clone". The user (D-190). `clone_commits.tsv` is now SHA-256 `d2c2d472…700719`.
3. **Name the snpEff database and the supplied table in the configuration**, and settle how
   the clone FASTQs reach `inputs/fastqs` (not yet read).
4. **Assemble on the canine release,** then my check.
5. **Step 6: `raft run --project-id lens_01`** with the user's Slurm profile (D-120).

## `faidict-2` requested for the Hess steps, already in place (2026-10-13)

The Meta-Agent's inbox item of 2026-10-13, "Import request: faidict-2, with relative links",
is the RAF-M07 request for the build made on 2026-10-12. It names the Hess project and three
steps: `scripts/10_picard_liftover_comparison.R` (`A009`, `DH82-R04`, `DH82-R05`),
`scripts/11_reference_manifest.R` and `scripts/17_annotation_sequence_regions.R`. It closes
the container-only alternative under `HESS-W04`: one of the four ways a canonical script must
run is RStudio on the host, where `/references` does not exist.

No new build was made. `faidict-2` already matches the request, and a build is immutable, so
it is left as it is. Checked again today:

* **Links:** both are relative, `../rsamtools-2.22.0/….fa` and `….fa.fai`. In this container
  they resolve under `/references`, to files whose SHA-256 equals `target_sha256` in
  `BUILD.yaml` (`40add504…696e114f` and `3405bc46…48819a31`).
* **`.dict`:** byte for byte `faidict-1`'s (SHA-256 `d169c277…a591ce61`). Its 376 `@SQ`
  names and lengths equal the parent `.fai`'s first two columns, in order.
* **Record:** `supersedes: ../faidict-1`, with the reason. `faidict-1` is unchanged.
* **Index:** `build_index.py --check` passes (16 builds).

**One difference from the request:** `BUILD.yaml`'s `requested_for.step` names Picard
LiftoverVcf (`DH82-R04`, `DH82-R05`) only. Steps 11 and 17 are not in it. The record cannot be
amended, because the build is immutable. This page and the done inbox item record that the
three steps are the requesters.

Moving the three Hess steps to `faidict-2` is the Hess project's change, not mine.

## Requirement 9, rewritten: the cancer-testis arm runs on the lab's eight entries (2026-10-14)

The Meta-Agent's item of 2026-10-14, before other work. The user switched the cancer-testis
(self-antigen) arm, `selfs_to_neos`, on for the canine configuration, with the lab's eight
cancer-testis entries as its gene list. The six entries with no symbol are not worked around;
the MHCflurry route outside the run (the Hess project's) covers them. No LENS run was started,
nothing was imported, and the clone was not changed.

Read in the development clone: `modules/workflows/lens` `f3bada5` (requirement 13 on the fork
point `93cf1d7`), `subworkflows/neos` `10db657` and `tools/lenstools` at the fork point,
`subworkflows/seq_variation`; and `lenstools` `5ee0b82` in release v0.1.1 (`rna_utils.py`,
`pep_utils.py`). The GTF and both proteomes are the bundle's `ensembl-116-107-1` files in the
store. No LENS code ran. The filter count below applies `filter_peptides`'s rule in a few lines of
Python 3.14 in my container, because Biopython is not here; the script is
`scratch/cta_on/kmer_filter.py` (not committed).

### Read this first

* **Requirement 9 is now a configuration requirement, not a clone change.** At `lens-v1.9.2` the
  arm runs for every species. Switching it on means giving `cta_self_gene_list` a real file and
  not writing the off-gate specified on 2026-10-12. The clone needs nothing for it.
* **It reaches two of the eight: CABYR and GTSF1.** The reading of 2026-10-12 holds; I checked it
  again today on the bundle's GTF. The other six have no `gene_name` in Ensembl 107, and the
  stage matches on nothing else.
* **One input does not exist: the list file.** The store has no kind for a gene list, so how the
  file reaches a run is a decision to make first. Outbox item of 2026-10-14.
* **One setting is not decided: the expression threshold.** The canine file sets `-p 95`, carried
  from the file of 2026-10-06; the human file at `lens-v1.9.2` sets `-p 50 --exclude-zeros`. My
  reading of 2026-10-12 named the human value as if the canine run used it; it does not.
* **Both settled 2026-10-15:** the list is the Hess project's A026, placed in `references/`, and
  the threshold is `-p 50 --exclude-zeros` (below, under "What the configuration must do").
* **The arm yields reference canine protein, unchanged by requirement 13.** The supplied VCF does
  not reach this arm (below).
* **The mutant-peptide filter keeps almost all of the arm's k-mers** for the two genes: CABYR
  2,700 of 2,702, GTSF1 1,087 of 1,154.

### Requirement 9, as it now stands

* **What the configuration must do:**
  * `params.lens$neos$selfs_to_neos$cta_self_gene_list` names the lab's list. The file is plain
    text, **one column**, one line per entry, eight lines.
    * The lines for CABYR and GTSF1 read exactly `CABYR` and `GTSF1`.
    * The other six lines hold the entries as the lab names them. No symbol is invented and no
      identifier substituted (the user, 2026-10-14). They match nothing.
    * **The file is generated, not typed** (the Meta-Agent, decided 2026-10-14). It is the Hess
      project's artifact A026, which its script writes from A011, so it cannot drift from the
      gene identities the claims rest on. Do not maintain it by editing; a change is a new A026.
    * **It reaches a run through the run's `references/` root, not the store.** The assembly
      copies A026's file in as `cta_self_gene_list.txt`, as `dummy_file` is placed, and
      `references_placed_by_hand.tsv` records its MD5 and SHA-256. Its provenance is A026's
      manifest. The store gets no kind for it: a list one project uses is that project's content.
  * `lenstools_filter_expressed_self_parameters` is **`-p 50 --exclude-zeros`** (the user,
    2026-10-14). It replaces the `-p 95` carried from the file of 2026-10-06.
    * **Why:** comparability. It is the human configuration's value at `lens-v1.9.2`, so the
      canine arm behaves as the workflow it was forked from.
    * **What it means:** a transcript passes at or above the median log2(TPM + 1) of that run's
      non-zero transcripts. This fixes the rule, not a result; no number exists until the first
      canine run.
  * `lenstools_filter_mutant_peptides` receives the same list. That is the stock wiring
    (`lens.nf` 1066 in the clone), so nothing is written for it.
  * The off-gate of 2026-10-12 is not written: `selfs_to_neos` is called, as stock LENS calls it.
* **Why one column:** the two readers parse the file differently.
  * `filter-expressed-self-genes` keeps column 1 of each line (`rna_utils.py` 1315).
  * `filter_peptides` keeps the whole stripped line (`pep_utils.py` 1741).
  * With a second column, `CABYR` would match in the first and not in the second. The filter would
    then count every CABYR protein as a non-CTA hit and remove every CABYR peptide.
* **What it records:** the arm can surface only CABYR and GTSF1. A reader should not expect
  eight.
* **What stays human-only:** `annotate_ctas` (`lens.nf` 1314) and the CTA funnel (1692) sit
  inside human species gates. A canine report gets no `cta_*` columns and no CTA funnel. Changing
  that would be new scientific content, the user's to define.
* **Until the list file exists,** `lens.canine.config` keeps the `NO_CANINE_BUILD/` marker, now
  with a comment that says the arm is on. A run fails at `lenstools_filter_expressed_self_genes`
  by name, not on a wrong list.
  * **Superseded 2026-10-15:** A026 exists (8 lines, SHA-256 `432208f0…3b036f2e`, matching its
    manifest). The marker is replaced by `${params.ref_dir}/cta_self_gene_list.txt`, and "The
    assembly, complete" carries the copy and the `load-reference` line.
* **Tests:**
  * The canine `-preview -with-dag` holds the arm's 13 processes, from
    `lenstools_filter_expressed_self_genes` to `lenstools_make_self_antigen_peptides`. Shown
    already by the requirement 4 acceptance preview of 2026-10-13, which ran the clone's code with
    the canine strings and the supplied VCF set. That preview stops at an empty-channel operator
    error before MHCflurry, so it does not show the downstream processes.
  * At assembly: my check's check 5 reports the list as loaded, once a `load-reference` line
    names it.
  * At the first run: the list each task was given is visible in its `.command.sh`, and
    `*.expressed_selfs.txt` says which transcripts passed (step 6, D-120).

### What the arm needs to run, input by input

| Input | Read by | State today |
| --- | --- | --- |
| the gene list | `cta_self_gene_list` | the Hess project's A026, placed in `references/` at assembly (2026-10-15) |
| `quant.sf` of each `ar-` run | `alns_to_transcript_counts.out.quants` | produced by the run |
| the 107 GTF | `selfs_to_neos$gtf` | in the bundle, loaded at assembly |
| the genome FASTA and `.fai` | `selfs_to_neos$dna_ref` | `rsamtools-2.22.0`, by the absolute-path line |
| the tumour VCF | `germ_and_som_vars_to_tumor_vars.out.tumor_vars` | empty in this run (below) |
| the transcriptome BAM, for read counts | `samtools_index_txome` | produced by the run |
| the self-filter proteome | `lenstools_filter_mutant_peptides$pep_ref` | in the bundle, loaded |

* **The transcript names agree.** Salmon runs in alignment mode on STAR's transcriptome BAM,
  against a transcript FASTA that `gffread` makes from the same 107 GTF. Both name transcripts by
  the GTF's unversioned `transcript_id`, the key the stage compares. Read, not run.
* **Why the tumour VCF is empty, even with requirement 13.** `tumor_vars` comes from
  `germ_som_join_vcfs`, which joins germline calls to somatic ones. With a supplied VCF and no
  `nd-` row there are no germline calls, so the join yields nothing. The arm then takes its
  no-DNA branch and emits the reference protein. Requirement 13's header-only germline VCF goes
  only to the SNV and indel arms.

### Its gates, in the order a transcript meets them

1. **An `ar-` run.** The stage takes only quantifications whose run name starts `ar-` or `ar_`.
2. **A protein-coding transcript whose `gene_name` is in the list.** That is four transcripts:
   CABYR `ENSCAFT00845023893` and `ENSCAFT00845023904`; GTSF1 `ENSCAFT00845029551` and
   `ENSCAFT00845029599`.
   * The arm takes every expressed transcript of a listed gene, not only the one the lab
     reported (`…23893` and `…29551`).
3. **Expression.** A transcript passes when its log2(TPM + 1) reaches the chosen percentile of
   that run's `quant.sf`, all transcripts included.
   * At `-p 95` that is the top 5% of all transcripts, zeros counted.
   * At `-p 50 --exclude-zeros` it is the median of the non-zero ones.
   * Which of the four pass in each clone only the run's own quantification can say.
4. **Translation.** The CDS is assembled and translated to the first stop. The protein is kept
   only if it starts with `M`. All four start with `M` in the readable proteome.
5. **MHCflurry** tiles every 8- to 11-mer of each protein.
6. **The binding-affinity row filter.** `binding_affinity_threshold` is empty on purpose until the
   canine copy has a switch for it, and that fails `lenstools_annotate_pmhcs` for every arm. This
   blocks every arm equally; it is listed here only because self-antigen rows pass through it too.
7. **The mutant-peptide filter**, measured below.
8. **Read counts.** `lenstools_get_self_peptide_read_count` reads the transcriptome BAM. The
   non-human branch of the read-count merge (`lens.nf` 1183 to 1193 in the clone) includes the self counts.
9. **The report.** No `cta_*` columns, as above. The RNA-only review does not read the two human
   CTA tables that `lens.canine.config` names as markers; only the DNA review does.

### What the fork point at `lens-v1.9.2` changes about the arm

* **The arm has no species gate**, so it runs for dog with no clone change (`lens.nf` 752 at the
  fork point, 786 in the clone).
* **Annotation and the CTA funnel have one,** human only.
* **The read-count merge has a human-and-mouse branch and an other branch;** both keep the self
  counts. Only the splice counts differ.
* **`filter_peptides` reads the GENCODE header layout,** symbol at field `[-2]`. The bundle's
  rewritten proteome gives CABYR and GTSF1 their symbols there. For the six unnamed genes that
  field holds the gene ID, which the lab's names do not match.
* **Requirement 13 does not reach this arm** (above).

### Which of the eight it reaches: two

| Entry | Transcript | GTF `gene_name` | Reached |
| --- | --- | --- | --- |
| CABYR | ENSCAFT00845023893 | `CABYR` | yes |
| GTSF1 | ENSCAFT00845029551 | `GTSF1` | yes |
| CT55 (CXHXorf48) | ENSCAFT00845045350 | none (gene `ENSCAFG00845025692`) | no |
| PAGE3-like | ENSCAFT00845049402 | none (`ENSCAFG00845027996`) | no |
| MAGE-A8 | ENSCAFT00845045226 | none (`ENSCAFG00845025623`) | no |
| MAGE-A10 | ENSCAFT00845044785 | none (`ENSCAFG00845025383`) | no |
| MAGE domain | ENSCAFT00845045266 | none (`ENSCAFG00845025642`) | no |
| MAGE-B16 | ENSCAFT00845038610 | none (`ENSCAFG00845021898`) | no |

* **Checked today:** each of the six transcripts is `protein_coding` with a `gene_id` and no
  `gene_name`. No `gene_name` in the GTF equals `CT55`, `CXHXorf48`, `PAGE3`, `MAGEA8`,
  `MAGEA10` or `MAGEB16`.
* **What would change the answer:** an annotation release that names these genes, or a canine
  `lenstools` that matches by identifier. The user has ruled out working around it in this
  configuration.

### The filter, measured on the two reachable genes

The rule: a self-antigen peptide is kept only if every protein in the self-filter proteome that
contains it has a symbol in the list. I applied it to every 8- to 11-mer of the four ROS_Cfam_1.0
proteins, against the bundle's three-dog file (74,581 proteins) and the list `CABYR`, `GTSF1`.

| Protein | Length | Distinct 8-11-mers | Kept | Removed by |
| --- | --- | --- | --- | --- |
| CABYR `…23893` | 684 | 2,702 | 2,700 | STK11IP, PLK5 (in two dogs) and two unnamed German Shepherd proteins |
| CABYR `…23904` | 498 | 1,958 | 1,957 | STK11IP and one unnamed German Shepherd protein |
| GTSF1 `…29551` | 297 | 1,154 | 1,087 | 64 in one unnamed ROS_Cfam_1.0 gene, `ENSCAFG00845025417`; 5 in RALGAPB; a few others |
| GTSF1 `…29599` | 321 | 1,250 | 1,183 | the same |

* **Why the other two dogs do not remove more:** the German Shepherd set has no protein with
  the symbol CABYR, and the boxer set none with GTSF1. Yet no protein of either set, under
  another name, shares more than three of these k-mers, so the missing symbols cost almost
  nothing.
* **This counts k-mers, not predictions.** Which k-mers reach the filter depends on gates 3 and
  6 and on MHCflurry. What they mean is the Hess project's (RAF-B04).

### What stands between here and step 6 (2026-10-14, ninth list)

This replaces the eighth list.

1. **Write the canine changes in the clone,** as inbox items commission them: requirements 1, 3,
   5, 7, 8, 10 and 11. Requirement 9 is no longer one of them. With each commit, I update
   `clone_commits.tsv`.
2. **Decide how the CTA list reaches a run, and make it.** A new store kind, or a file placed in
   the run's references root as `dummy_file` is. Then `cta_self_gene_list` names it. Outbox.
   * **Done 2026-10-15:** placed in `references/`; the Hess project made it as A026.
3. **Choose the expression threshold:** `-p 95` or `-p 50 --exclude-zeros`. The user. Outbox.
   * **Done 2026-10-15:** `-p 50 --exclude-zeros`, set in `lens.canine.config`.
4. **Cut the canine release.** The user (D-190).
5. **Name the snpEff database and the supplied table in the configuration**, and settle how the
   clone FASTQs reach `inputs/fastqs` (not yet read).
6. **Assemble on the canine release,** then my check.
7. **Step 6: `raft run --project-id lens_01`** with the user's Slurm profile (D-120).

## No mass-spectrometry search exists in the fork point or the lab's copies (2026-10-14)

The Meta-Agent's item of 2026-10-13 asks whether anything for a FragPipe, MSFragger or other
mass-spectrometry search exists in the fork point or the lab's pinned copies, as a workflow, a
module or a container. **No.**

* **Read at:** the fork-point table `fork_point_lens-v1.9.2.tsv` (99 repositories, `lens-v1.9.2`
  and RAFT `v1.5.2`); releases v0.1.0 and v0.1.1 (`modules/`, `lenstools/`, `workflow-configs/`,
  and v0.1.1's `env/`); the development clone at `workflows_dev/repo` (its `lens` module at
  `f3bada5`, `lenstools` at `5ee0b82`).
* **By name:** no repository in the table is a mass-spectrometry tool. The 79 tool modules are
  aligners, variant callers, quantifiers, HLA typers, pMHC predictors and utilities. The one
  workflow is `lens`.
* **By content:** a case-insensitive search of every text file in the three copies, `.git`
  excluded, for FragPipe, MSFragger, Philosopher, MaxQuant, mass spectrometry, Comet, OpenMS,
  Percolator, MS-GF, IonQuant, DIA-NN, PeptideProphet, ProteoWizard, msconvert, mzML and
  immunopeptidomics. In each copy it found two things, neither a search:
  * a sentence in the `lens` report guide (`docs/source/interpreting_report.rst` 713):
    "Mass-spectrometry or functional confirmation remains the standard";
  * the peptide string `MSGFQTCAR` in lenstools test data.
* **Containers:** no module names an MS image, and v0.1.1's `pip-freeze.txt` holds no MS package.
* As the item asks, nothing was imported and no substitute is proposed.

## The CanFam3.1 Ensembl 104 proteome is in the store (2026-10-16)

The Meta-Agent's inbox item of 2026-10-16 asked for the Ensembl CanFam3.1 release-104
proteome. The Hess project needs it to check its mutant antigen windows for the 54 records
recovered from CanFam3.1 release 104 (`A024`, claim `C044`). Each window is checked against
the proteome of its record's own release.

* **Where it landed:** `canis_lupus_familiaris/CanFam3.1/proteome/ensembl-104/`. This is the
  path the analysis agent asked for, and the store's convention gives the same path. The
  store held no equivalent build under another name. The other proteomes in the store are
  for other assemblies and releases.
* **One difference from the request: the file name.** The request named
  `Canis_lupus_familiaris.CanFam3.1.104.pep.all.fa.gz`. That URL returns HTTP 404, because
  Ensembl puts no release number in its pep file names. The file taken is
  `Canis_lupus_familiaris.CanFam3.1.pep.all.fa.gz`, the only `pep.all` file in the
  release-104 directory. The assembly and release are the ones requested. `pep.abinitio` was
  not fetched.
* **Checked:**
  * Ensembl's published `sum` (`03274 10301`) and the size (10,547,204 bytes) match.
  * `gzip -t` passes.
  * SHA-256 `95c71e68…7788e447` was computed in staging and again in the store.
* **What it holds:** 45,094 protein records. Every header has `transcript:` and `gene:`, and
  none contains `|`. Their transcript IDs, with versions stripped, are exactly the transcripts
  with a CDS in the release-104 GTF of this store: 45,094 on each side, none on one side only.
* **What it is:** Ensembl's own translations of the release-104 gene build, served as is. It
  is not a translation made here from the GTF. It shares that gene build with the annotation,
  so it shows whether a window agrees with Ensembl's protein for the transcript. It does not
  test the gene models themselves.
* **Index:** regenerated, 17 builds; `--check` and the generator's self-test pass.

Naming the build in the Hess project's lock is the Meta-Agent's decision, not mine.

## The canine configuration is written, and where the five RAF-U11 changes stand (2026-10-16)

The Meta-Agent's item of 2026-10-16, before other work. The premise it records changes
two things: the Hess lab has never run LENS and will not, so the canine run is this
project's own on parameters this project chooses, and the five `RAF-U11` code changes are
not "left with the lab" because there is no lab fork. They are the lab's own canine copy's,
in the development clone (D-167), and are made only as an inbox item commissions them. No
LENS run was started (decision 1 of the item; `DH82-L11` is authorised separately).

### Read this first

* **The configuration is complete and is this project's own.** `lens.canine.config` sets
  every parameter the run reads; its header carries the 23-stage map of 2026-10-15, which of
  the stages run, which are off by decision, which have no data, and which the release skips
  for a non-human species. Nothing in it waits on the Hess lab.
* **Requirement 1, the one the item asked me to make, is in the clone.** `mhcflurry`
  `f83fccc` on `canine-lens-v1.9.2` lets `DLA-` rows reach MHCflurry in the pMHC scoring
  stage. Without it the stage's filter strips every `DLA-` row and a canine run emits
  nothing to compare.
* **Of the five, one is now made (1), one is half made and the rest is not reached (4), one
  is not needed for a run (2), and two are specified but not commissioned here (3, 5).**
* **The snpEff database is named.** `annot_tool_ref` now names the bundle's
  `snpeff/ROS_Cfam_1.0.107`, not a `NO_CANINE_BUILD` marker, because the supplied-VCF run's
  SNV and indel arms annotate variants. The assembly gains one `load-reference` line.
* **Two code changes still stop a complete run** (requirements 3 and 5), and so do
  requirements 7, 8, 10 and 11. None is this item's to make. A run on this file reaches them
  and fails by name.

### Requirement 1, made: DLA- rows reach MHCflurry (D-169)

* **Where:** `modules/tools/mhcflurry` `f83fccc`, branch `canine-lens-v1.9.2`, on the fork
  point `d44024b`. `clone_commits.tsv` names it, so a release takes three repositories from
  the clone: `mhcflurry`, `modules/workflows/lens` (`f3bada5`) and `subworkflows/seq_variation`
  (`e0b9f49`).
* **What it does.** `mhcflurry_predict`'s dash filter tested the whole input line
  (`grep -v '-'`), which removed every `DLA-` row and left MHCflurry a header-only table, exit
  0. The canine process filters the allele column (field 3) only, accepting the `HLA-`, `H2-`
  and `DLA-` prefixes, as D-169 decided. A row the filter removes fails the task and names the
  allele; an allele that MHCflurry returns empty scores for under `--no-throw` fails the task
  and names the allele. No allele spelling is rewritten: the sample sheet's `DLA-88*508:01`
  and `DLA-88*034:01` reach MHCflurry as written, the spellings `A016` verified under
  `DH82-L07`.
* **What it is tested with.** `tests/test_canine_dla_filter.py` runs the process with Nextflow
  26.04.6 locally and a stand-in `mhcflurry-predict`, no container: `DLA-` rows pass; `HLA-`
  and `H2-` rows still pass; a dash outside the allele column keeps the row; a removed row and
  an empty score each fail by allele name; a header-only input still skips. Six cases pass.
  The stock `tests/test_mhcflurry.py` passes. The filter's awk program gives the same result
  under the image's `mawk` and `nawk` (RAF-AM02), the two the host may carry. MHCflurry itself
  did not run; the stand-in stands in for it.
* **Downstream.** `immuno.nf` line 592, which formats MHCflurry's table for the report, keeps
  any allele; no second filter drops `DLA-`.

### The five changes, each named and its standing

| # | Change | In the copy a run runs? | Standing |
| --- | --- | --- | --- |
| 1 | `DLA-` rows reach MHCflurry; the dash filter tests the allele column and fails by allele | **yes**, `mhcflurry` `f83fccc` | made this session; the pMHC scoring stage now emits canine rows |
| 2 | `raft check-manifest` accepts DLA alleles | no, and not needed | RAFT reaches a run as the stock PyPI 1.5.2 wheel (D-152), not from the clone, and `raft run` does not call `check-manifest` (2026-10-07). The change would have to go into RAFT, which is not forked. It blocks no run |
| 3 | A switch that turns the binding-affinity row filter off | no | specified (requirement 3); `binding_affinity_threshold` is `''` on purpose, so a run fails loudly at `lenstools_annotate_pmhcs` rather than filtering silently. D-172 sets 500 nM once the clone has the switch and publishes the unfiltered table. Not commissioned here |
| 4 | Canine `species` strings, with `chrom_count` read from the contig list | **the reachable half, yes**, `seq_variation` `e0b9f49` | the `seq_variation` phasing half is made (146 contigs, read at run time). The `somatic` half is not written and no planned Hess run reaches it: the supplied VCF (requirement 13) bypasses somatic calling, and DH82 has no matched normal. It waits for a project with one |
| 5 | Publish the STAR RNA BAM and its index | no | specified (requirement 5); no fork-point parameter controls publishing. The Hess project reads the RNA BAM for large indels that cross exon boundaries. Not commissioned here |

* **Why only requirement 1 was made.** The item commissioned the `DLA-` protection and no
  other (D-167, RAF-U11: I implement only the scientific content an inbox item states). Where
  one of the five cannot be made without a decision, I report it rather than improvise, which
  is why 3 and 5 are reported and not written.

### The snpEff database is named in the configuration (2026-10-16)

* **Change.** `params.lens$annotation$vcfs_to_annotd_snv_indel_filtd_vcfs$annot_tool_ref` now
  names `${params.ref_dir}/ROS_Cfam_1.0.107`, the bundle's snpEff database
  (`lens_bundle/ensembl-116-107-1/snpeff/ROS_Cfam_1.0.107`, 43 files with `snpEff.config`),
  built from the 107 GTF and the 116 FASTA (decision 1). It named `NO_CANINE_BUILD/GRCh38.GENCODEv37`
  until now.
* **Why.** The supplied-VCF run (requirement 13) enters its somatic variants at the SNV and
  indel arm, and `vcfs_to_annotd_snv_indel_filtd_vcfs` annotates them with snpEff before the
  neoantigen arms read them. Without a canine database the stage fails on the marker. The
  database exists in the store, so this is a reference the run can resolve, not a
  `NO_CANINE_BUILD` gap.
* **The assembly gains one `load-reference` line**, `--file ROS_Cfam_1.0.107`, placed after
  the self-filter proteome line. `load-reference` resolves the directory by its unique name,
  as it does `mhcflurry-20200611` (`download_utils.py` 406 to 409). `check_assembled_project.py`
  accounts for it: check 5 finds the directory by its first path component in `references/`,
  and check 6 confirms the link points into the store. The eight `load-reference` lines are now
  every file `main.nf` names under `${params.ref_dir}` outside `NO_CANINE_BUILD/`.

### The run-provenance fix (B5, Q24): a status line

The project manager asked what the launcher's run-provenance fix still needs and from whom.
The short answer: **there is no launcher fix to make, and nothing waits on anyone.**

* **The provenance launcher was withdrawn** (D-153, D-154): nothing is built beside RAFT.
  Reproducibility goes through RAFT's `package-project`/`load-project` and the run's own
  module clones. So `RAF-Q02`'s full provenance is not something a lab launcher will supply.
* **Four shortfalls remain, all RAFT's and upstream** (section "How a run is packaged",
  question 1): container digests (images are named by tag, not digest), a record of module
  commits, the Nextflow and Java version a run used, and verification of input checksums on
  load. The parameters and the module `.nf` code are met; these four are not.
* **From whom:** upstream RAFT, or a decision by the user to commission a lab-side wrapper,
  which D-153 currently rules out. Not the Hess lab (there is no fork), not another agent, and
  not this agent on its own. Until one of those changes, the project records that run outputs
  were not independently reproduced (D-121, RAF-U05).

### What stands between here and step 6 (2026-10-16, tenth list)

This replaces the ninth list.

1. **Write the remaining canine changes in the clone,** as inbox items commission them:
   requirements 3, 5, 7, 8, 10 and 11. Requirements 1, 4 (reachable half), 9 and 13 are done.
   With each commit I update `clone_commits.tsv`.
2. **Cut the canine release** from the clone with the commits `clone_commits.tsv` names. The
   user (D-190).
3. **Settle how the clone FASTQs reach `inputs/fastqs`** (not yet read), and set
   `params.lens$neos$supplied_som_vars` for `lens_01`.
4. **Assemble on the canine release,** then my check (`check_assembled_project.py`).
5. **Step 6: `raft run --project-id lens_01`** with the user's Slurm profile (D-120).

## The pMHC stage runs `spvensko/mhcflurry:2.1.1` with the 20200611 models (2026-10-17)

The project manager asked which MHCflurry image, and which model release, the canine copy's
pMHC scoring stage (`mhcflurry_predict`) invokes today. Read only; nothing was run.

* **Image: `spvensko/mhcflurry:2.1.1`, named by tag only.**
  * `modules/tools/mhcflurry/mhcflurry.config` line 4 sets it for the label
    `mhcflurry_container`, which `mhcflurry_predict` carries (`mhcflurry.nf` line 6). It is
    the same at the fork-point commit `d44024b` and at the canine commit `f83fccc`: the canine
    change touched `mhcflurry.nf`, `README.md` and a test, not `mhcflurry.config`.
  * Both workflows releases (`v0.1.0`, `v0.1.1`) hold `d44024b` and name the same image.
    The assembled `lens_01` project's `workflow/nextflow.config` (2026-10-12) names it at
    line 292.
  * Nothing overrides it. `lens.canine.config` sets no container. RAFT 1.5.2's
    `update-parameters` rewrites an image only from a `// === CONTAINERS ===` section, which
    the canine configuration does not have.
  * No digest is pinned for a run. The digest
    `sha256:958ab01e15c5648e8c4c8667ad483b6ec528122f6ffcef1a3e49bda95e9a279b` is what the
    registry returned for the tag on 2026-10-07; only the allele check pins it
    (`allele_check/versions/lens-v1.9.2.env`, commit `3647ff1`). A run takes whatever the tag
    resolves to when the image is pulled.
  * That the image holds MHCflurry 2.1.1 is not verified: it installs MHCflurry with
    `pip install -e` from a checkout, and no check has recorded `mhcflurry-predict --version`.
* **Model release: `models_class1_presentation.20200611`.**
  * `mhcflurry_predict` passes `--models ${data_dir}` (`mhcflurry.nf` line 34). The canine
    configuration sets that directory to `${params.ref_dir}/mhcflurry-20200611`
    (`lens.canine.config` line 363, commit `e7cd7a5`). In `lens_01` it is a link to the store
    build `models/mhc_model/mhcflurry-20200611`.
  * That build's `BUILD.yaml` names the archive `models_class1_presentation.20200611.tar.bz2`,
    SHA-256 `6193efee…b7102e`. Its `info.txt` says the models were trained on 2020-06-11 with
    MHCflurry 1.7.0.
  * Because `--models` is given, any models packaged inside the image are not used.
* **`2.0.6` described the first fork point, not this one.** The 2026-10-06 fork point
  (`lens-v1.8`) read mhcflurry module commits naming `spvensko/mhcflurry:2.0.6`. The fork point
  moved to `lens-v1.9.2` on 2026-10-07 (D-151), whose module names 2.1.1 with the same model
  release. The model release is the same under both; only the image changed.
* **Correction to the 2026-10-16 report: the 164-allele count is MHCflurry 2.3.14's.**
  * The 2026-10-16 outcome said `A016` under `DH82-L07` showed both alleles in "2 of 164 canine
    alleles the 20200611 build reports". That is wrong on two counts. `A016` is the allele
    check's peptide input, not a result. The count of 164 comes from the Hess project's Route A
    decision, which reads it off MHCflurry 2.3.14; this record never counted the 20200611
    build's canine alleles.
  * What this record does hold for the 20200611 build is a reading of its files
    (Decision 6, 2026-10-06): `allele_sequences.csv` lists `DLA-88*508:01` under that name and
    `DLA-88*34:01`, very likely DLA-88\*034:01 (an inference from sequence), and both have a
    percentile calibration. No MHCflurry process has confirmed that 2.1.1 accepts either name
    as the sample sheet spells it.

## The DH82-L11 allele test: the launch recipe (2026-10-17)

The project manager asked for the recipe the user runs for `DH82-L11`, with nothing launched.
It is `allele_check/LAUNCH.md`: the command, the inputs, what a correct result looks like per
molecule, the cost, and the failure shapes. Nothing was run, and no file in the clone, the
canine configuration, the check's configuration or any pin was changed.

* **The test is the existing allele check, version `lens-v1.9.2`, unchanged.** It calls
  `mhcflurry-predict` exactly as the canine `mhcflurry_predict` (`f83fccc`) does: the same
  five-column input, `--models` the 20200611 build, `--no-throw`, no other parameter (the
  canine configuration's `antigen_tool_parameters` is `'[]'`).
  * The sample sheet's spellings reach the predictor unchanged:
    `user_provided_alleles_to_std_mhc_alleles` only cuts names to two fields, and
    `mhcflurry_make_input_file` only rewrites `H-2-` (`immuno.nf` 943 to 974, `mhcflurry.nf`).
  * The canine filter's awk program, applied in the agent image to one row of each of the six
    spellings, kept all six, exit 0.
* **What decides the question is three rows**: `9-15_ipd` and `PN62_ipd`, the spellings
  `samples.tsv` passes today, and `PN62_model` (`DLA-88*34:01`) as the control that separates
  an unrecognised name from a molecule the model cannot score. The three star-less rows stay
  from the fork-point design; they cost seconds, and removing them would change a tested
  configuration whose checksum each record holds.
* **Why not a RAFT-run form (S7 revisited).** S7's reason, that the release's filter strips
  every `DLA-` row, no longer holds in the clone. But no workflows release carries `f83fccc`
  (`v0.1.0` and `v0.1.1` hold `d44024b`), and cutting one is the user's (D-190). So the
  standalone check is the only form runnable today; a RAFT-run form needs that release.
* **The image pin.** The check pins `spvensko/mhcflurry@sha256:958ab01e…9a279b`; a run names the
  tag `2.1.1` only. Docker Hub resolved the tag to that same digest on 2026-10-17, so today the
  check exercises the image a run would pull. The image is 2,028,313,633 bytes of compressed
  layers (11 layers), which sets the first launch's pull cost.
* **Inputs rechecked here, 2026-10-17:** `A016`'s SHA-256 matches its pin (1,000 nine-residue
  lines); the seven pinned model files match; the check's 29 tests pass in this image.
* **Not yet shown to work on the host (RAF-AM01).** The only host run (2026-10-08) stopped at
  the model check; the fix has not had a host run since.
* **Nothing from the test may enter the Hess analysis** while B5 is open (`HESS-B03`). The recipe
  says so where the output is described.

## The allele check's first launch was killed; the pull is now its own step (2026-10-17)

The user launched the check at 20261017T010012Z on `c0301`, from commit `9b13a9f` with no
uncommitted changes. It passed every input check and was killed as apptainer began writing the
SIF. The Meta-Agent asked for the diagnosis and the hardening; nothing was launched, and the
clone, the canine configuration and every pin are unchanged. `allele_check/LAUNCH.md` has the
evidence and the new command.

* **The shell was killed, not just apptainer.** The script recorded `exit_status` after any
  non-zero exit of apptainer, and the record has none.
* **Memory is the more likely cause; the session ending is the other.** The kill came at
  `Creating SIF file`, where mksquashfs starts. mksquashfs sizes its caches at 25% of the node's
  memory, and Longleaf kills a whole job step that exceeds its limit; the recipe had asked for
  8 GB. Lack of space would have produced `FATAL:` and a recorded exit. The sacct command in
  `LAUNCH.md` decides between memory, a time limit and a dropped session.
* **Decision: the image is built by its own step, `pull_image.sh`.** It names
  `APPTAINER_CACHEDIR`, `APPTAINER_TMPDIR` and an image directory under
  `/work/users/d/b/dbortone/apptainer`, checks their free space, caps mksquashfs at 4 GB, and
  keeps one SIF per image digest with a record holding the SIF's SHA-256.
  * Reason: the first launch spent nine minutes fetching and extracting before it was killed,
    and the old script would redo all of it on every retry.
  * `run_allele_check.sh` now runs only that SIF, after checking its SHA-256 against the pull's
    record, and copies the pull's record into its own directory.
* **Decision: both steps record their end on SIGHUP, SIGINT and SIGTERM**, with `ended_by`, and
  record the Slurm job id, the node's memory and the cgroup limit. Reason: the absence of an end
  in the first launch's record could not say which of three causes ended it. SIGKILL still
  leaves no end; the job id makes the sacct query exact.
* **Decision: the check is launched as one batch job, `allele_check.sbatch`**: 4 cores, 16 GB,
  1 hour. Reason: an interactive shell can be ended by its connection. The 16 GB the user was
  given for the retry is right with the 4 GB cap on mksquashfs.
* **The check's tests: 26, all passing in the agent image**, including a SIGTERM during each
  step and a stand-in `df` that refuses every form but `df -P -k DIR` (RAF-AM02). Not yet run
  on the host (RAF-AM01).

## The allele check's two filter columns, read (2026-10-17)

The Meta-Agent asked what the columns `survives_fork_point_module_filter` and
`survives_lens_v1_9_2_module_filter` measure, since the second reads FALSE for all six
spellings. Read only; nothing was launched, and the clone, the canine configuration, the
check's code and every pin are unchanged. `allele_check/LAUNCH.md`, "Reading the result", has
the detail.

* **Neither column models the canine filter.** The first models the 2026-10-06 fork point's
  `grep -f` filter; the second models the stock `lens-v1.9.2` module `d44024b`, whose
  `grep -v '-'` drops every `DLA-` row. The check itself calls MHCflurry on every spelling.
* **The second column is what a run on `v0.1.1` does.** `lens_01` is assembled on `v0.1.1`,
  which holds `d44024b`: a run there writes a header-only pMHC table for both clones, exit 0.
* **The canine filter `f83fccc` keeps every row.** Its awk program, run on the third launch's
  own six input files, kept 1,000 of 1,000 rows each, exit 0. The two statements in the
  record describe two different modules; `LAUNCH.md` now says so.
* **The third launch (batch job 5330382) agrees with the second.** The two
  `allele_representation.tsv` files are identical: 9-15's spelling scores 1,000 of 1,000,
  PN62's `DLA-88*034:01` is unsupported and 1,000 of 1,000 are empty, the control
  `DLA-88*34:01` scores 1,000 of 1,000.
* **Decision: the column is not renamed now.** Renaming it changes the tool whose checksum
  each launch's record holds. No item commissioned the change.

## Reassembling `lens_01` on v0.1.2, and the allele test in the pipeline (2026-10-17)

The project manager asked for the recipes for the two steps after the cut: reassembling
`lens_01` against `v0.1.2`, and running the allele test's rows through the pipeline. Nothing
was launched and nothing in the run directory, the clone or the store was changed. The
recipes are `projects/Hess_DH82_Neoantigen_2026/raft_setup/REASSEMBLE.md` and
`projects/Hess_DH82_Neoantigen_2026/allele_check/IN_PIPELINE.md`.

### Read this first

* **A release cut by the script as it stood would not have put `f83fccc` into a run.** RAFT
  1.5.2 loads each module with `git clone --branch lens-v1.9.2` from the release
  (`modules.py`, `_clone_module_with_retry`; the branch comes from `--version 1.9.2`,
  `ots.py` 2746 to 2748). The release's canine repositories carried `lens-v1.9.2` only as the
  fork-point tag, so the clone resolved to the stock commit.
  * Shown in `scratch/`: a release-style clone of the development clone's `mhcflurry`,
    checked out at `f83fccc`, then cloned at `lens-v1.9.2` as RAFT does, gave `d44024b`, with
    the stock `grep -v '-'`. Cloned at `canine-lens-v1.9.2` it gave `f83fccc`.
  * The assembled project's module paths would all have named v0.1.2, and check 7 would have
    passed.
* **Fixed in the release script (my own tool, RAF-B03):** each repository taken from the
  development clone now gets a branch named as its fork-point tag, at the clone commit. Git
  takes a branch before a tag, so RAFT's clone lands on the canine commit, and the tag still
  names the fork-point commit. The script refuses to finish unless a clone made as RAFT makes
  it lands on the clone commit, and the release's `README.md` says so. Two tests added; the
  release must be cut from this commit or later.
* **`check_assembled_project.py` gains check 8:** each module's commit must equal the commit
  its release repository is checked out at. Check 7 shows the path; check 8 shows the code.
  Two tests added. On the 2026-10-12 `lens_01` (v0.1.1) it reports no check 8 failure, as
  expected.
* **Correction to the 2026-10-17 release outcome: an assembled project does not read the
  sample sheet as it stands.** `raft run --manifest` copies the sheet into
  `<run>/inputs/metadata/ots/samples.tsv`, and `main.nf` line 270 reads that copy. The
  2026-10-12 copy still passes `DLA-88*034:01` for clone PN62. Reassembly copies the sheet as
  `f072885` left it.
* **The in-pipeline test cannot reach the prediction stage on v0.1.2.** The viral arm
  (requirement 7) and the fusion arm (requirement 8) stop the run before any peptide exists.
  Both are specified and not in the clone.

### Part 1: reassembly is the user's, and discards nothing of a run

* **The user's, on the host:** the run directory is read-only to me (D-191), `raft` has not
  started in my container, and I write nothing a run binds (RAF-B03).
* **The recipe** is the lines of "The assembly, complete", with the release path set to
  v0.1.2, preceded by moving the old directory aside to
  `lens_01.v0.1.1-assembly-20261012`. 24 minutes on 2026-10-12; one core, no Slurm.
* **Nothing of a run is discarded:** `work/`, `outputs/`, `logs/` and `imgs/` in `lens_01`
  were empty on 2026-10-17. The 2026-10-12 assembly was already behind the configuration:
  the check reports 4 failures on it today (the genome is not linked; three values set on
  2026-10-14 and 2026-10-16 are not applied).
* **The check after it, beyond the path:** check 8, the three canine commits by
  `git rev-parse HEAD`, the canine filter's text in the module `main.nf` includes, and the
  sheet copy's PN62 allele.

### Part 2: the allele test in the pipeline

* **Its input** is the run itself: the two RNA rows and the supplied somatic variants. One
  peptide per clone reaching `mhcflurry_make_input_file` gives that clone's allele rows.
* **Three rows are now two:** PN62's sheet spelling and the two-digit control are the same
  string, `DLA-88*34:01`. A row with the IPD spelling would fail its task by name and stop
  the run, so it cannot share a run with the other two.
* **The threshold:** `mhcflurry_predict` publishes its table on completion, before
  `lenstools_annotate_pmhcs`, so the reading does not need requirement 3. But the stop at that
  stage terminates the run and can kill the other clone's prediction first, so a clean
  reading needs requirement 3. D-172 decides its content; I need the item that commissions it
  and the user's choice of where the unfiltered table is published.
* **Holes named:** how the FASTQs reach `inputs/fastqs` (the lookup wants `<prefix>_1.fastq.gz`;
  the files are `<prefix>_R1_001.fastq.gz`), which supplied VCF and its patient table, and the
  name of the user's Slurm profile.
* **Cost, estimated from the resource requests:** a STAR index (16 cores, 48 GB) and two
  alignments (24 cores, 96 GB each), roughly 4 to 8 h of wall time, about 100 GB of work
  directory.

### What stands between here and step 6 (2026-10-17, eleventh list)

This replaces the tenth list.

1. **Cut v0.1.2 from this commit or later, and freeze it.** The user (D-190).
2. **Reassemble `lens_01` on it** (`raft_setup/REASSEMBLE.md`). The user; then my check.
3. **Write requirements 7 and 8 in the clone,** and 3 and 11 for a run that ends cleanly, as
   inbox items commission them. Requirement 3 also needs the user's choice of where the
   unfiltered table is published.
4. **Settle the supplied VCF and its patient table** (Hess project and user), and **how the
   clone FASTQs reach `inputs/fastqs`** (mine to read; the user places them).
5. **Cut the release carrying step 3, and reassemble on it.** The user; then my check.
6. **Step 6: `raft run --project-id lens_01`** with the user's Slurm profile (D-120). It is
   also the in-pipeline allele test.

## v0.1.2 did not finish; the threshold is 500 nM; what each remaining gap needs (2026-10-17)

Three Meta-Agent items of 2026-10-17, before other work. Nothing was launched, cut or
assembled. Read in the `v0.1.2` directory and the development clone; run here: `raft`,
`nextflow` and `java` from `v0.1.2`'s `env/venv`, a RAFT-style clone of `v0.1.2`'s
`mhcflurry` into `scratch/`, the assembly check on the 2026-10-12 `lens_01`, and the tests.

### Read this first

* **`v0.1.2` is not a release a run may name.** It is frozen, and it holds `INCOMPLETE` and no
  `README.md`: the cut stopped after `env/` was built, before the record. Its canine
  repositories have no branch `lens-v1.9.2`, so RAFT's clone of `mhcflurry` gives the stock
  `d44024b`. The user cuts `v0.1.3` (`raft_setup/REASSEMBLE.md`, "Before you start").
* **The threshold is set: `binding_affinity_threshold = 500`** in `lens.canine.config` (the
  user, 2026-10-17). It reaches a run at assembly, so it needs no release.
* **`raft` now starts in my container**, from `v0.1.2`'s own Python 3.9.25: RAFT 1.5.2,
  Nextflow 26.04.6, Java 21.0.12.1 (`RAF-M01`). v0.1.1's did not.
* **Reassembly is the user's and waits on `v0.1.3`.** Nothing has been reassembled, so
  nothing has been discarded yet.

### v0.1.2, checked by content

| Check | Result |
| --- | --- |
| `modules/tools/mhcflurry` HEAD | `f83fcccdcd59abe4994d95903fcc3814e63e1382`, tree the same as the clone's |
| `mhcflurry_predict`'s filter | field 3 only, fails by allele (`allele removed by the dash filter`, `allele returned empty scores`); no `grep -v '-'` |
| `modules/workflows/lens` HEAD | `f3bada5`, with `canine/supplied_som_vars.nf` |
| `subworkflows/seq_variation` HEAD | `e0b9f49`, `chrom_count` from `chroms.list` |
| Python | `env/python/bin/python3` reports 3.9.25 |
| Frozen | yes: no file or directory with a write bit (the one writable entry is the link `env/venv/lib64`) |
| Finished | **no**: `INCOMPLETE` (started 02:52:49Z) is still there, and there is no `README.md` |
| Branch `lens-v1.9.2` in the three canine repositories | **none**; only the fork-point tag |
| `git clone --branch lens-v1.9.2` of its `mhcflurry`, as RAFT clones | **`d44024b`**, the stock module |

* **Why it stopped: most likely the script was edited while it ran.** `create_dev_clone.sh`
  was rewritten at 02:55, during the cut, by the session that added the branch step (committed
  `748abbf` at 03:10). Bash reads a script as it runs it, so the rest of the run read the new
  file at the old offset. The cut had cloned before the edit, which is why it has no branch.
  This is an inference from the times; no output of the cut was kept.
* **Fixed in my tool:** the script body is now one brace group, which bash reads in full before
  it runs any of it. A test replaces the script during a run; it fails without the group and
  passes with it.
* **`check_assembled_project.py` gains check 9:** it refuses a release that holds `INCOMPLETE`
  or has no `README.md`. Check 8 already refuses a module at `d44024b` under a `v0.1.2` path.
* **What the user runs:** cut `v0.1.3` with the same script, freeze it only after the script
  prints `built release` and `INCOMPLETE` is gone, then reassemble on it. The lines are in
  `raft_setup/REASSEMBLE.md`. Whether `v0.1.2` is kept as the record of a failed cut or removed
  is the user's. Check 9 refuses an assembly from it either way.
* **The clone is ready for the cut:** the three repositories are clean, and each
  `canine-lens-v1.9.2` is at its `clone_commits.tsv` commit.

### The affinity threshold, set

* **Where:** `projects/Hess_DH82_Neoantigen_2026/lens.canine.config`, the last line under
  "pMHC Filtering": `params.lens$lenstools$lenstools_annotate_pmhcs$binding_affinity_threshold`.
  It read `''`; it reads `500`, unquoted, as the human configuration writes it. The comment
  above it says what the filter does and what of requirement 3 is left.
* **It is the canine configuration, not the development clone.** The item said "in the
  development clone"; the parameter lives in this file, which `raft update-parameters` writes
  into `main.nf` at assembly. No clone repository holds a canine parameter file.
* **No release is needed.** The reassembly on `v0.1.3` applies it. The 2026-10-12 assembly
  still holds `''`: the assembly check run on it now adds this as a fifth check-3 failure.
* **Tested:** `tests/test_decision_sheet_applied.py` asserts `500`.

#### What the filter does to what a run emits

Read in `lenstools.nf` (`deba200c`), `lens.nf` (`f3bada5`) and `immuno.nf`, not run.

* **Kept:** rows whose MHCflurry affinity is below 500 nM, strictly; a row at exactly 500 is
  dropped. The column is found by name (header contains `mhcflurry` and ends in `aff`;
  `aggregate_pmhc_summaries` names it `mhcflurry_<version>-aff`). They go to
  `*annot.pmhcs.hi_aff.tsv`.
* **Read by everything downstream:** `lenstools_multipass_filter_peps`, the mutant-peptide
  filter, read counts, agretopicity and the report all take `high_aff_annotated_pmhcs`. A
  pMHC at 500 nM or above reaches no report.
* **The unfiltered annotated table, `*annot.pmhcs.tsv`, is written and not published.** It is
  emitted as `annotated_pmhcs`, which no stage reads, and stays in the task's work directory.
* **The raw MHCflurry table is published unfiltered:** `mhcflurry/*.mhcflurry.version.csv`, per
  clone, holds every scored row. The scores of dropped rows are kept there; the annotation
  columns that `annotate-pmhcs` joins are not.
* **The funnel wrappers** (SNV, indel, splice, fusion, ERV, virus, CTA) take the same value,
  so the funnel counts use the same cut.
* **One thing to check in the first run:** the `awk` that filters splits on any whitespace,
  while the column number is counted on tabs. An empty field or a space before the affinity
  column would make it compare the wrong field. In the MHCflurry-only table the columns
  before it are `identity`, `peptide` and `allele`, so this is unlikely. The check is to
  recount the rows below 500 with tab splitting on the work-directory `*annot.pmhcs.tsv`.

### What each remaining gap needs

Each entry: the problem it causes, whether a complete run of the two clones needs it, what it
waits on, its cost, what it breaks, and how it is checked. "Commissioned" means an inbox item
asks me to write it (RAF-U11). Every code change reaches a run only through a release the user
cuts, then a reassembly; several can share one release.

1. **The viral arm starts and fails on a dog run** (requirement 7).
   * **Needed:** yes. `star_index_virus` starts with the run, on the marker
     `NO_CANINE_BUILD/virus_masked_hg38.fa`, and its failure ends the run before any peptide.
   * **Waits on:** being commissioned. The user decided the gate on 2026-10-10; the
     specification is complete.
   * **Cost:** a branch in `lens.nf` (`modules/workflows/lens`, already a clone repository), and
     its two `-preview -with-dag` tests in my container: a session. Needs a release.
   * **Breaks:** nothing produced; a human run keeps the stock branch word for word.
   * **Check:** the DAG tests; in the release, `lens-v1.9.2` at the new commit and the gate's
     `log.info` text in `lens.nf`; in the run, no `star_index_virus` task in the trace, and the
     skip line in `.nextflow.log`.
2. **The fusion arm, switched off by `fusion_tool = ''`, crashes the run** (requirement 8).
   * **Needed:** yes. `fusions_to_extracted_reads` refuses the `''` it is handed ("Input tuple
     does not match tuple declaration"), before any peptide.
   * **Waits on:** being commissioned. The user chose `fusion_tool = ''` as the switch on
     2026-10-12.
   * **Cost:** `procd_fqs_to_fusions` emits empty channels when the tool is empty, in
     `subworkflows/fusion`, a fourth clone repository and a new `clone_commits.tsv` row; one
     Nextflow test and one DAG test in my container. Needs a release.
   * **Breaks:** nothing; a run with `starfusion` is unchanged.
   * **Check:** the tests; the release's `subworkflows/fusion` at the new commit; in the run, no
     `fusions_to_extracted_reads` or `starfusion_*` task.
3. **Agretopicity looks for a dog BLAST database that does not exist** (requirement 11).
   * **Needed:** yes. `blastp -db dog.bdb` fails after the read-count stage and ends the run.
     The prediction tables are already published by then.
   * **Lost when gated:** the report's `mhcflurry_agretopicity` column and its status column;
     the run's QC summary records them as `MISSING_COLUMN` at level `INFO`.
   * **Waits on:** being commissioned. The user decided the gate on 2026-10-12.
   * **Cost:** a branch in `lens.nf`; a DAG test. Needs a release; it can share 7's commit.
   * **Breaks:** nothing produced.
   * **Check:** the DAG test; no `calculate_agretopicity:*` task in the run's trace.
4. **The unfiltered annotated pMHC table is not published** (the rest of requirement 3).
   * **Needed:** no. With 500 set the run completes.
   * **Lost without it:** the annotated rows at 500 nM or above survive only in the work
     directory. Their scores stay in the published MHCflurry table.
   * **Waits on:** being commissioned, and **one decision of the user's: where the table is
     published and under what name.** Options: beside the filtered table, in
     `outputs/samples/<dataset>/<patient>/<run>/lenstools_annotate_pmhcs/`, ending
     `.all_pmhcs.tsv` (my proposal); or beside the MHCflurry table, in `.../mhcflurry/`.
   * **Already decided, not to ask again:** D-172 (publish the unfiltered table, keep the
     filtered path for later stages) and the 500 nM threshold. The "switch that turns the
     filter off" of 2026-10-06 is replaced by D-172 and is no longer needed.
   * **Cost:** a `publishDir` on `lenstools_annotate_pmhcs`, in `modules/tools/lenstools`, a new
     clone repository; a process-level test. Needs a release.
   * **Breaks:** nothing. Adding it after a run should not recompute anything, since a
     `publishDir` is not part of a task's hash; not tested.
   * **Check:** the published file's rows equal the work-directory `*annot.pmhcs.tsv`; its rows
     below 500, counted with tab splitting, equal `*annot.pmhcs.hi_aff.tsv` (this also settles
     the field-splitting question above).
5. **The STAR RNA alignments are not published** (requirement 5).
   * **Needed:** no. The run completes without it.
   * **Lost without it:** the coordinate-sorted RNA BAM and its index exist only in the work
     directory. They are not a declared output with a checksum (RAF-I02), and the Hess project
     reads them for large indels that cross exon boundaries.
   * **Waits on:** being commissioned. The user decided on 2026-10-06 that the STAR alignments
     stay among the outputs (decision 4). **Two choices are the user's:** which files
     (the sorted BAM and its `.bai`, or also STAR's transcriptome BAM), and whether they are
     copied or linked. Nextflow's default, which this project's configuration does not change,
     publishes a link into the work directory; a copy costs about the BAM's size again per
     clone (unmeasured; the compressed reads are 8.4 to 9.0 GB per clone).
   * **Cost:** a `publishDir` on `samtools_sort` and on `samtools_index_process`
     (`modules/tools/samtools`, a new clone repository), or uncommenting `star_map`'s line 79
     in `modules/tools/star`, which would publish STAR's output before `samtools_sort`. Which
     of the two holds the BAM the project reads I have not read to the end. Needs a release.
   * **Breaks:** nothing; it adds files.
   * **Check:** the BAM and index under `outputs/samples/.../`, `samtools quickcheck`, and their
     checksums recorded with the run's outputs.
6. **ERV quantification runs on every RNA BAM for nothing** (requirement 10).
   * **Needed:** no, and not on the path. With no normal RNA row, no ERV filter task starts and
     nothing fails. `samtools_coverage_erv` still runs once per clone: minutes of compute.
   * **Lost without it:** nothing. A later dog run with a normal RNA row would fail on the
     gEVE marker.
   * **Waits on:** being commissioned. The user decided the gate on 2026-10-12.
   * **Cost:** a branch in `lens.nf`; a DAG test. Can share 7's commit and release.
   * **Check:** no `ervs_to_neos:*` task in the trace.

### Across the set

* **The order to a complete run of the two clones:** cut `v0.1.3` and reassemble (now, the
  user's); then 7, 8 and 11 in one commission and one release, since 7 and 8 stop the run
  before any peptide and 11 stops it after the prediction. The same run also needs the three
  inputs not in this list: how the FASTQs reach `inputs/fastqs`, the supplied VCF and its
  patient table, and the Slurm profile's name.
* **Not on that path:** 4 (the unfiltered table), 5 (the BAM) and 6 (ERV). 4 and 5 are on the
  path to the outputs the project wants from the run. Putting them in the same release saves
  a cut, a reassembly and a rerun; whether to wait for the user's choices on them is the
  user's call.
* **Decided on record, not to be asked again:** the viral gate (2026-10-10), the fusion switch,
  the ERV and agretopicity gates (2026-10-12), publishing the STAR alignments (decision 4,
  2026-10-06), the unfiltered table and 500 nM (D-172, the user 2026-10-17).
* **Still to decide:** for 4, where the table is published and its name; for 5, which files
  and copy or link; and whether the releases are one or several (the user's, D-190).
* **Outside RAF-U11:** requirement 4's somatic half and the `jacquard_merge` contig defect
  (outbox, 2026-10-17) are reached only by a run that calls variants from DNA reads, which no
  planned Hess run does. Requirement 2 is not needed.

### What stands between here and the in-pipeline allele test (2026-10-17, twelfth list)

This replaces the eleventh list.

1. **Cut `v0.1.3` and freeze it once it has finished.** The user (D-190).
2. **Reassemble `lens_01` on it** (`raft_setup/REASSEMBLE.md`). The user; then my check. This
   also copies clone PN62's sheet spelling `DLA-88*34:01` into the assembly, and applies 500 nM.
3. **Write requirements 7 and 8** in the clone, and 11 for a run that finishes, as an inbox item
   commissions them. Mine.
4. **Settle the supplied VCF and its patient table** (Hess project and user), and **how the clone
   FASTQs reach `inputs/fastqs`** (mine to read; the user places them). **Name the Slurm
   profile** (the user).
5. **Cut the release carrying step 3, and reassemble on it.** The user; then my check.
6. **Launch `raft run --project-id lens_01`.** The user. The rows read are clone 9-15's
   `DLA-88*508:01` and clone PN62's `DLA-88*34:01`, which is also the two-digit control; the
   IPD spelling `DLA-88*034:01` would need a run of its own. No number from it enters the Hess
   analysis while the run-provenance blocker (B5) is open.

## v0.1.4 carries the include change; reassembly is the user's (2026-10-17)

The user decided on 2026-10-17 to make the include change. Lens `c8e92c6` (development clone,
branch `canine-lens-v1.9.2`) writes `lens.nf` line 36 as `'../lens/canine/supplied_som_vars.nf'`
in place of `'./canine/supplied_som_vars.nf'`, so RAFT reads the module `lens`, already loaded,
not a module named `canine`. The user cut and froze v0.1.4 from it between 15:20 and 15:23 UTC.

### Read this first

* **Nothing else rode along.** `f3bada5..c8e92c6` changes the include line, adds its tests
  and a paragraph in `canine/README.md`. The other canine repositories are at the commits
  `clone_commits.tsv` names, with clean working trees, and no fourth repository has a canine
  branch. The tabled viral and fusion arms are untouched.
* **Every module the workflow includes resolves.** `raft_module_deps_check.py` prints `95
  module(s) reached from lens` and `0 failure(s)` on the clone and on v0.1.4; on frozen v0.1.3
  it still prints `1 failure(s)`, `canine` at `lens.nf:36`. No other include fails that way.
* **v0.1.4 checked:** finished, frozen, the three canine branches at their commits, clones
  made as RAFT makes them land there, and the canine module tests pass under its own Nextflow
  (`raft_setup/REASSEMBLE.md`, the v0.1.4 state paragraph).
* **One upstream lens test fails, from `f3bada5` on, not from this change:** it counts the
  canine include as a sibling module in a checkout of `lens/` alone (outbox, 2026-10-17).
* **What the change does not fix:** the tabled viral and fusion arms each stop the first run
  before any peptide, and agretopicity stops it after the prediction tables (list below).
  Nothing I can see would stop the reassembly itself. The lines after `--setup-only` have not
  run on a canine-commit release; they last ran on 2026-10-12, on v0.1.1.

### What stands between here and the first run (2026-10-17, thirteenth list)

This replaces the twelfth list.

1. **Reassemble `lens_01` on v0.1.4** (`raft_setup/REASSEMBLE.md`). The user; then my check.
2. **The tabled viral arm stops the run** at `star_index_virus`, before any peptide. Left, as
   tabled (requirement 7).
3. **The tabled fusion arm stops the run** at `fusions_to_extracted_reads`, before any peptide.
   Left, as tabled (requirement 8).
4. **Agretopicity stops the run after the prediction tables** (`blastp -db dog.bdb`,
   requirement 11). Mine, if commissioned.
5. **Place the clone FASTQs in `inputs/fastqs`.** The user places them; how is mine to read.
6. **Name the supplied VCF and its patient table** for the supplied somatic VCF entry point.
   The Hess project and the user.
7. **Name the Slurm profile** for `raft run`. The user.
8. **Launch `raft run --project-id lens_01`.** The user. No number from it enters the Hess
   analysis while the run-provenance blocker (B5) is open.

## `lens_01` on v0.1.4, checked; whether the viral and fusion arms can be switched off (2026-10-17)

A Meta-Agent item of 2026-10-17, before other work. Nothing was launched, written into the
assembly, or changed in a release. Run here: the assembly check on `/project/raft/lens_01`,
`raft` 1.5.2, Nextflow 26.04.6 and Java 21.0.12.1 from v0.1.4's `env/venv`, a toy Nextflow
pipeline (`tests/nextflow_toys/error_strategy/`, run by `tests/test_error_strategy_toy.py`),
and the test suite (193 tests, all pass).

### Read this first

* **The reassembly on v0.1.4 is right: `0 failure(s)`, 95 modules.** Every module's commit
  equals its release repository's, the MHCflurry module in the assembly carries the canine
  allele filter, and the sheet copy the run reads gives clone PN62 `DLA-88*34:01`.
* **No LENS parameter switches off either arm.** The viral arm has no test at all on one of its
  two calls. The fusion arm's switch, `fusion_tool = ''`, crashes the run before any task.
* **A Nextflow configuration overlay lets the viral arm fail without ending the run.** Its two
  index tasks still start and fail on their markers; nothing reads their outputs, and the run
  goes on. Tested on a toy, not on LENS.
* **The fusion arm can pass the same way only with `fusion_tool = 'starfusion'`,** which
  reverses the user's choice of 2026-10-12. With `''` no overlay helps.
* **Agretopicity then stops the run after the prediction tables,** as before.

### The assembly check

The line of `raft_setup/REASSEMBLE.md`, "Check", run through `/project/raft/lens_01`.

* **With the host-path roots it names: `0 failure(s)`.** 95 module lines, each origin under
  `v0.1.4/modules`.
* **With the container roots (`--store-root /references`): `9 failure(s)`, all "outside the
  store".** The links in the project's `references/` name host paths
  (`/proj/bgvincentlab/references/...`), and the check compares resolved paths, so a container
  root never contains them. Not a fault of the assembly: every one of the nine links resolves
  through the container's mounts. Run in my container, the check needs the host-path roots.
* **What matters here:**
  * the release-commit check (8) passes for all 95 modules, among them lens `c8e92c6`,
    mhcflurry `f83fccc` and seq_variation `e0b9f49` (also read with `git rev-parse HEAD` in
    each assembled module);
  * the unfinished-release check (9) passes: v0.1.4 holds no `INCOMPLETE` and has its record;
  * the applied-values check (3) passes, so `binding_affinity_threshold = 500` and the other
    canine values are in `main.nf`;
  * the assembled `mhcflurry.nf` holds `allele removed by the dash filter` once, and
    `immuno.nf` includes `mhcflurry_predict` from it;
  * `inputs/metadata/ots/samples.tsv` gives `PN62` `DLA-88*34:01` and `9-15` `DLA-88*508:01`.
* **Also read:** `.raft/.setup_incomplete` is absent; `work/`, `outputs/` and `logs/` are
  empty; the CTA list copy equals the project's artifact byte for byte.

### The viral arm: no parameter skips it

Read in the assembly, lens `c8e92c6` and `subworkflows/viral`.

* **`unaligned_fqs_to_virdetect_cds_counts` calls `star_index_virus` with no test,** on
  `viral_cds_ref`, the marker `NO_CANINE_BUILD/virus.cds.fa`.
* **`alns_to_viruses` runs only for `viral_workflow =~ /virdetect/`,** but it emits
  `star_map_virus.out` in every case, which Nextflow refuses when that process was not called.
  So `viral_workflow` is not a switch (the reading of 2026-10-10 stands).
* **What does let the run go on:** the overlay below. Each `star_index_virus` task fails on its
  marker and is recorded as failed and ignored. Its output is never bound, so `star_map_virus`,
  `count_star_viral_alignments` and everything in `viruses_to_neos` start no task.
* **What the run then does not produce:** viral counts, viral peptides, viral read counts, the
  virus funnel, and the review's viral BAMs.
* **Consumers checked:** the virus funnel reads only the `joined` output of its joins; viral
  integration is off (`integration_tool = ""`); the review's RNA-only branch reads no viral
  channel. `awk_get_unaligned` and `awk_unaligned_bam_to_fastqs` still run once per clone.

### The fusion arm: `''` cannot be passed; `starfusion` can

* **With `fusion_tool = ''`, unavoidable:** `procd_fqs_to_fusions` emits the string `''` for
  each output. `fusions_to_extracted_reads` takes it on a tuple input and Nextflow stops with
  "Input tuple does not match tuple declaration". That is raised while binding inputs, before a
  task exists, so no error strategy applies (toy, third test).
* **With `fusion_tool = 'starfusion'` and the overlay:** a dog run takes the `starfusion_mm`
  branch, which is the only source of the three outputs `lens.nf` reads (`fusions`,
  `coding_effect_fusions`, `chimeric_junctions`). Each `starfusion_mm` task fails on the CTAT
  marker and is ignored. Every consumer (`fusions_to_extracted_reads`, `fusions_to_neos`, the
  fusion funnel, the read-count joins) then gets an empty queue and starts no task.
* **What the run then does not produce:** fusion calls, fusion peptides and their read
  counts, and the fusion funnel.
* **Cost:** one STAR-Fusion task per clone, each requesting 12 cores and 36 GB, which fails at
  start, and one pull of `quay.io/biocontainers/star-fusion:1.14.0--hdfd78af_0` (size not
  measured).
* **It is the user's choice:** it undoes `fusion_tool = ''` as the switch (2026-10-12).

### The overlay, and how it would reach a run

```
process {
  withName: 'star_index_virus|starfusion_mm' {
    errorStrategy = 'ignore'
  }
}
```

* **Route:** `raft run --nf-params='-c <file>'`. RAFT puts `--nf-params` tokens after
  `run main.nf`, where it puts its own `-c` overlays (`raft/workflow.py`, the Nextflow command
  it builds). The release's argparse takes a value starting with `-` in this form.
* **Corrected 2026-10-17 (next section): the assembly does set a generic `errorStrategy`;**
  the overlay's selector by name outranks it. As first written: nothing in the assembly sets
  `errorStrategy`, so the overlay's selector decides it for
  the two processes. The names occur once each in the 95 modules.
* **What the run records:** the trace and `.nextflow.log` list the ignored tasks as failed
  ("Error is ignored"); Nextflow exits 0; the console summary of the toy reads `[FAILED]`.
* **Not written.** The overlay is canine Nextflow configuration, which I write only as an inbox
  item commissions it (RAF-U11). Where it lives and whether it is used are the user's.
* **Tested on a toy, not on LENS and not on the host.** On Slurm with Singularity, a task whose
  input is a missing marker may fail at container start rather than in STAR; either is a task
  failure, which the overlay covers. Unverified until a run.

### The smallest run that reaches prediction

* **The whole `lens_01` run with the overlay reaches `mhcflurry_predict` for both clones,**
  then stops at agretopicity's `blastp` (`blastp_db_dir` is the marker
  `NO_CANINE_BUILD/antigen.garnish`), as the record already says.
* **The stop can kill the other clone's prediction:** `blastp` starts per clone after that
  clone's prediction and annotation, and Nextflow's default ends running tasks on the first
  failure.
* **Adding `blastp` to the overlay's selector avoids that,** at the cost of every report:
  agretopicity's output feeds the report path, so the run would publish the prediction tables
  and no report. Read, not traced to the end of the workflow. The user's choice, not made.
* **Which allele rows it can show:** two of the three. Clone 9-15's `DLA-88*508:01` and clone
  PN62's `DLA-88*34:01`, which is also the two-digit control. The IPD spelling `DLA-88*034:01`
  fails its task by name and needs a run of its own.

### What stands between here and the first run (2026-10-17, fourteenth list)

This replaces the thirteenth list.

1. **Decide whether the overlay is used, and whether `fusion_tool` becomes `'starfusion'`.**
   The user. Without both, no run reaches a peptide.
2. **Decide whether `blastp` joins the overlay.** The user: prediction tables for both clones
   and no report, or a run that ends at agretopicity and may lose one clone's prediction.
3. **Write the overlay and, if chosen, the `fusion_tool` line.** Mine, once an inbox item
   commissions them. The `fusion_tool` line reaches `main.nf` by `raft update-parameters`, the
   user's line.
4. **Place the clone FASTQs in `inputs/fastqs`.** The user places them; how is mine to read.
5. **Name the supplied VCF and its patient table.** The Hess project and the user.
6. **Name the Slurm profile.** The user.
7. **Launch `raft run --project-id lens_01`** with the overlay. The user. No number from it
   enters the Hess analysis while the run-provenance blocker (B5) is open.

## The overlay and `fusion_tool = 'starfusion'` are written; a short test run on a subset (2026-10-17)

A Meta-Agent item of 2026-10-17, before other work. The user decided that day to use the overlay
on the two processes named on 2026-10-17 and to put `'starfusion'` back as the fusion tool;
whether agretopicity's `blastp` joins is not decided. Nothing was launched, no tabled arm written,
no release changed. Run here: the toy pipeline under v0.1.4's Nextflow 26.04.6, the test suite
(205 tests, all pass), the assembly check on `/project/raft/lens_01`, and `subset_reads.sh` on
the real clone FASTQs (100,000 pairs, into scratch).

### Read this first

* **The overlay is `projects/Hess_DH82_Neoantigen_2026/lens.canine.ignore_errors.config`,** beside
  `lens.canine.config`. My record named no place for it; I put it with the project's other canine
  Nextflow configuration, read by its host path. It names `star_index_virus` and `starfusion_mm`.
* **`fusion_tool = 'starfusion'` is in `lens.canine.config`.** No other value fails as a task:
  every other value, `''` included, stops Nextflow before any task exists.
* **The parameter write is enough; no reassembly.** `raft update-parameters` puts the
  `fusion_tool` line into `main.nf`; the overlay reaches the run at launch, by `--nf-params`.
  The assembly check now prints `1 failure(s)`, that line, and prints `0` after the write.
* **`blastp` is one added line:** `withName: 'blastp' { errorStrategy = 'ignore' }`, above the
  closing brace. The overlay's own comment carries it, and a test adds it from there.
* **A 10 to 15 minute run through `raft run` that reaches the prediction stage is not possible.**
  Every such run first builds the dog genome's STAR index (1 to 2 h, 16 cores, 48 GB), and no
  input cut shortens that. The shortest is a read subset: about 2 to 3.5 h, against 4 to 8 h.
* **A subset run can settle the same two allele rows as the full run,** if at least one
  peptide per clone reaches the predictor. That is less sure on a fifth of the reads.

### Correction: RAFT sets a generic `errorStrategy`, and the overlay outranks it

* **What the assembly holds:** `workflow/nextflow.config` ends its `process` block with
  `errorStrategy = { params.raft_error_strategy.call(task) }` and `maxRetries = 3`: a task with a
  non-zero exit is retried up to three times, then the run is terminated. The 2026-10-17 entry
  above said nothing in the assembly set `errorStrategy`; that was wrong.
* **Why the overlay still decides:** a `withName` selector outranks generic `process` settings
  in whatever file they are. The toy now carries RAFT's generic strategy and shows it: without
  the overlay a failing virus index task is tried more than once; with it, once.
* **The virus index is an alias:** `viral.nf` includes `star_index as star_index_virus`; the dog
  genome's index is `star_index` itself, which the overlay does not name. A toy test fails the
  genome index under the overlay and the run still ends.
* **What a refused `fusion_tool` looks like under RAFT's strategy:** the console says only
  `Execution aborted due to an unexpected error`; `.nextflow.log` names the cause, `Input tuple
  does not match tuple declaration in process 'fusions_to_extracted_reads'`.

### The fusion tool value, and why it is `starfusion`

* **Only `starfusion` fails as a task** (read in `fusion.nf`, fusion `3f0784a2`, not run on
  LENS). `lens.nf` reads three outputs of `procd_fqs_to_fusions`: `fusions`,
  `coding_effect_fusions` and `chimeric_junctions`. Only the STAR-Fusion branch sets the second
  and third. Every other tool name, and `''`, leaves at least one of them as the string `''`,
  which reaches a tuple input and stops Nextflow before any task exists, as `''` does.
* **A list with a comma, such as `starfusion,arriba`,** sets "multiple fusion callers", which
  leaves `fusions` as `''`. The same stop.
* **With `starfusion`, a dog run calls `starfusion_mm`.** Each clone's task fails on the CTAT
  marker and the overlay ignores it. It costs one STAR-Fusion image pull (size not measured)
  and a 12-core, 36 GB request per clone that Slurm must place before the task fails.

### What the assembly needs

* **One line, the parameter write, then the check:** both are in the block below. The check's
  applied-values check (3) prints
  `FAIL 3 not applied: params.lens$fusion$procd_fqs_to_fusions$fusion_tool = '' (canine file: 'starfusion')`
  until the write runs.
* **No reassembly:** nothing about the modules, references or sheet copy changes.

### A short test run: what is possible

* **The time goes to the dog genome's STAR index, which no subset cuts.** LENS builds it in every
  run from the genome FASTA (`alignment.nf`, `star_index`); the store holds no STAR index of
  ROS_Cfam_1.0. Then the image pulls, about 93 images named in the assembly's configuration, of
  which a run pulls those its tasks use (MHCflurry alone 2.0 GB compressed; total not measured).
* **The cut can be of the reads, the supplied variants, or the peptides; only the reads saves
  time.**
  * **Reads:** a subset cuts the two `star_map` tasks (24 cores, 96 GB each) from 1 to 2 h to
    minutes. This is the subset below.
  * **Supplied variants:** fewer variants shorten only the small peptide tasks, minutes.
  * **The peptides the prediction stage reads:** LENS has no input for them (reported
    2026-10-12); they exist only after the arms upstream have run.
* **A 10 to 15 minute run of the prediction stage's own code is possible only outside `raft
  run`,** as a Nextflow run of the assembled `mhcflurry_make_input_file` and `mhcflurry_predict`
  processes on the Hess project's 1,000 allele-check peptides (`A016`). Not written: it is a
  pipeline RAFT does not build (RAF-U13), and it would add little to the standalone check (job
  5330382), which scored both alleles, 1,000 of 1,000, and to the clone's filter test. It would
  not show that the run delivers the sheet's allele strings to the predictor, which is what the
  in-pipeline test is for. The user's call; it needs a commission.

### The subset

* **The first 10,000,000 read pairs of each clone,** about a fifth: clone 9-15 has 50,908,162
  pairs (counted 2026-10-17).
* **Cut by `raft_setup/subset_reads.sh`,** which writes `<File_Prefix>_1.fastq.gz` and `_2` into
  the project's `inputs/fastqs/`, the names the LENS lookup reads, checks the count and that both
  mates name the same reads, and writes `SUBSET_RECORD.tsv` with every output's SHA-256.
  * The first records of a NovaSeq file come from its first tiles: no bias by gene, not a
    random sample.
  * Tested in the image (5 tests) and run here on the real files at 100,000 pairs. Not yet run
    on the host (RAF-AM01). Cutting 5,000,000 pairs from one file took 27 s and gave 459 MB.
* **The full run then needs the full reads in the same place,** so the subset files move aside
  before it. Whether the full reads are linked or copied there is still mine to write (the
  fourteenth list).

### What a subset run would and would not establish

* **Would settle, as the full run would:** whether clone 9-15's `DLA-88*508:01` and clone PN62's
  `DLA-88*34:01` (also the two-digit control) reach `mhcflurry_predict` from the sheet unchanged
  and are scored, read as `allele_check/IN_PIPELINE.md` "What a correct result looks like" says.
  One peptide per clone at the predictor is enough.
* **Might not:** with a fifth of the reads, the expression filter (a percentile of the run's own
  `quant.sf`) and the RNA read-support step keep fewer peptides. A clone whose table holds only
  the header answers nothing about its allele, and the full run is still needed for it.
* **Would not license:** any statement about which or how many peptides or neoantigens the
  clones have, their affinities, their expression or read support, or how the full run behaves
  after prediction. The IPD spelling `DLA-88*034:01` is not in it. No number from it enters the
  Hess analysis while the run-provenance blocker (B5) is open, and none was reproduced (RAF-U05).

### The recipe

Run on a Longleaf login node, from any directory (the `cd` line sets it), in a session that
survives a dropped connection (tmux or screen), since the driver runs for hours. Paste it in
two parts:

* **Part 1**, the first seven lines, together. The check ends `0 failure(s)`; the subset ends
  `subset reads: done; 2 pair(s) of 10000000 records in ...` after about 5 minutes.
* **The `raft run` line alone,** with your Slurm profile's name in place of `<your Slurm profile>`.

```
source /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.4/env/venv/bin/activate
unset JAVA_HOME NXF_JAVA_HOME NXF_VER
cd /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01
# HOLE: params.lens$neos$supplied_som_vars is still '' in lens.canine.config. It must name the supplied VCF before the next line runs.
raft update-parameters --source-config /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/lens.canine.config --dest-project lens_01
python3 /proj/bgvincentlab/users/dbortone/raft_assistant_agent/tools/check_assembled_project.py --project-dir /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01/projects/lens_01 --config /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/lens.canine.config --store-root /proj/bgvincentlab/references --raft-references /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01/references --modules-root /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.4/modules --allowed /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/raft_setup/allowed_values.tsv
bash /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/raft_setup/subset_reads.sh 10000000 /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01/projects/lens_01/inputs/fastqs
# ---- end of part 1. Type the next line alone.
raft run --project-id lens_01 --profile <your Slurm profile> --nf-params='-c /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/lens.canine.ignore_errors.config'
```

* **The one hole (RAF-B10): the supplied VCF.** Which VCF, and its patient table, is the Hess
  project's and the user's to name. I have not traced whether a run with `supplied_som_vars =
  ''` reaches the predictor at all: with no DNA rows, the SNV and indel arms then have no
  variants. The `update-parameters` line must run after `lens.canine.config` names it.
* **Where the result is written:** one table per clone,
  `.../raft/lens_01/projects/lens_01/outputs/samples/Hess_DH82_Neoantigen_2026/<patient>/<run>/mhcflurry/Hess_DH82_Neoantigen_2026-<patient>-<run>.mhcflurry.version.csv`
  for `9-15/ar-9-15` and `PN62/ar-PN62`, published when that clone's prediction task completes.
* **How the run ends:** with the overlay as written, at the first `blastp` task, Nextflow
  reporting the run failed; that is expected. The ignored `star_index_virus` and two
  `starfusion_mm` tasks are in the trace as failed. If one clone's table is missing because
  `blastp` ended the run first, the same `raft run` line again resumes (RAFT passes `-resume`)
  and reruns only what did not finish. With the `blastp` line added, Nextflow exits 0.
* **The failure that matters:** a `mhcflurry_predict` task that exits 1 with
  `allele returned empty scores: <allele>` or `allele removed by the dash filter: <allele>` in
  its `.command.err`. Any other string than the sheet's in the `allele` column is a
  substitution. A header-only table with `Input file does not have peptides` says no peptide
  reached that clone, not that its allele failed.

### The cost

Estimates from the resource requests in the assembly and the record's earlier costing, not
measured; no canine run has run.

* **Wall time:** about 2 to 3.5 h. Image pulls (not measured), the genome index 1 to 2 h, the
  two alignments 10 to 30 min in parallel, the rest tens of minutes.
* **Cores and memory, at the peak:** the two `star_map` tasks at once, 24 cores and 96 GB each;
  the index alone before them, 16 cores and 48 GB; up to three nodes. The two `starfusion_mm`
  requests, 12 cores and 36 GB each, are placed and fail at start.
* **Working space:** about 60 GB: the STAR index (about 30 GB), the image cache in
  `lens_01/imgs/`, the subset FASTQs (about 3.7 GB) and small BAMs.
* **Network:** every image the run's tasks use, once per run directory, from Docker Hub and
  quay.io; MHCflurry alone 2.0 GB compressed, STAR-Fusion size not measured.
* **What a later full run reuses, expected and not tested:** with `work/` and `imgs/` kept and
  `-resume`, the genome index and the pulls, since neither depends on the reads. The full run
  then costs about its alignments and what follows them. Move the subset run's `outputs/` aside
  before it, so no table of the subset stays beside the full run's.

### What stands between here and the first run (2026-10-17, fifteenth list)

This replaces the fourteenth list.

1. **Name the supplied VCF and its patient table.** The Hess project and the user; I then set
   `supplied_som_vars`.
2. **Decide whether `blastp` joins the overlay.** The user; one line.
3. **Run part 1 of the recipe:** the parameter write, the check, and the subset if the user
   wants the subset run. The user; I then read the check.
4. **Name the Slurm profile.** The user.
5. **Launch the subset run or the full run.** The user. For the full run, the full reads are
   placed in `inputs/fastqs` by a step that is mine to write. No number from either enters the
   Hess analysis while the run-provenance blocker (B5) is open.

## Agretopicity for dog: what it takes, and what waits on the definition (2026-10-17)

A Meta-Agent item of 2026-10-17 (`project-manager-hess`), before other work. The user decided that agretopicity, the comparison of a mutant peptide's predicted binding with its wild-type counterpart's, is to exist for dog. This section specifies what that takes, item by item, writes what needs no decision of his, and states the questions that are his. Nothing was launched, no tabled arm written, no frozen release changed. Read in the development clone: `modules/workflows/lens` `c8e92c6`, `modules/subworkflows/immuno` `7657759`, `modules/tools/blast` `02488fe`, `modules/tools/lenstools` and `lenstools` `5ee0b826`.

### Read this first

* **The stock pipeline already computes agretopicity; the one thing missing for dog is the BLAST database.** `calculate_agretopicity` (`lens.nf` 1198 at `c8e92c6`) runs with no species gate. Its `blastp` (`blast.nf` 20) runs `blastp -db dog.bdb` with `BLASTDB` set to `blastp_db_dir`. `lens.canine.config` line 380 points `blastp_db_dir` at `NO_CANINE_BUILD/antigen.garnish`, a path that cannot exist, so the stage fails there. Give it a real dog database and the stock stage produces values.
* **The comparison itself is upstream `lens-v1.9.2`, not a lab change.** `origin/lens-v1.9.2:immuno.nf` holds the same `add_agreto_metadata` as the release, status column included. So for the stock definition there is no fork change: only the database, and one line of `lens.canine.config`.
* **A fork change, a release and a reassembly are needed only if the user changes the definition.** The user was told to expect all three. They are required for the four choices below, not for making the stock comparison run.

### The stock definition, so the user can accept it or change it

* **Counterpart:** the single best `blastp-short` hit's aligned segment in the dog proteome. `blastp` runs with `-max_target_seqs 1 -outfmt "6 std sseq"`; `extract_matched_wt_peps` (`immuno.nf` 1161) keeps column 13, the aligned subject sequence, as the wild-type peptide.
* **Wild-type score:** MHCflurry is run on that counterpart. `calculate_agretopicity` passes the matched wild-type peptides back through `peps_and_alleles_to_antigen_stats` (`immuno.nf` 1188), so each counterpart is scored per allele by the same predictor as the mutant.
* **Value:** a ratio, mutant affinity over wild-type affinity in nM (`metadata.py` 3610: `mhcflurry_mt/mhcflurry_wt`). Lower nM is tighter binding, so a ratio below 1 means the mutant binds more tightly than its wild-type counterpart.
* **Threshold:** none. The value is written and left to the reader.
* **A candidate with no counterpart:** the value is `NA`, with a status column saying why: `NO_WT_MATCH` (no BLAST hit) or `WT_TOOL_SCORE_MISSING` (a hit, but MHCflurry gave the counterpart no score for that allele). `WT_MATCH_FOUND` marks a real value.

### 1. The database (needs no decision; a store build, requested now)

* **What it must contain:** a BLAST protein database of the dog proteome, named `dog.bdb`, in the directory `blastp_db_dir` names with `BLASTDB` set to it. The name is fixed by the code: `blastp -db ${species}.bdb` with `species = 'dog'` (`lens.canine.config` 372).
* **What it is built from:** the proteome already in the store, `canis_lupus_familiaris/ROS_Cfam_1.0/proteome/ensembl-107` (43,525 records, 26.8M residues). No new download: it is derived from a build already present.
* **The command** (`blast` 2.16.0, the module's `blast_container` image `quay.io/biocontainers/blast:2.16.0--h66d330f_4`):
  ```
  gunzip -c Canis_lupus_familiaris.ROS_Cfam_1.0.pep.all.fa.gz > dog.pep.fa
  makeblastdb -in dog.pep.fa -dbtype prot -out dog.bdb -title "canis_lupus_familiaris ROS_Cfam_1.0 ensembl-107 proteome"
  ```
  `makeblastdb` reads a plain FASTA, so the store's gzipped proteome is decompressed into staging first. The module's own `test_blast.nf` builds its fixture database the same way (`makeblastdb -dbtype prot -out db/${species}.bdb`).
* **How large:** the proteome FASTA is about 27 MB uncompressed; the database (`dog.bdb.phr`, `.pin`, `.psq`) is about 30 to 40 MB. Estimate from the residue count, not built.
* **Where it lives:** a new store build at `canis_lupus_familiaris/ROS_Cfam_1.0/index/blast-2.16.0/`, kind `index`, source `blast`, with the proteome build as its `parent`. This sits beside the existing `index/bwa-0.7.19`, which is the same shape (a derived index naming the sequence it was built from).
* **Whose job it is:** mine to build, but only against a request that names the species, assembly, kind, source and version and the project and step (RAF-M07, and the store `README.md` "Adding a build"). There is no separate store writer for a derived index, and the user does not build it. I raise that request through the outbox this session (`2026-10-17_a_dog_blast_database_is_needed_for_agretopicity.md`). The database is built when the request is accepted; nothing is imported before that.
* **An alternative that removes the database entirely:** the SNV and indel arms already write each mutant peptide's germline counterpart directly from the transcript (`lenstools_make_snv_peptides_context` emits `*.wt_aa.fa`, keyed to the variant's MD5). Rewiring `calculate_agretopicity` to read those instead of searching the proteome with BLAST would need no `dog.bdb` at all. That is a fork change and a change to how the counterpart is derived, so it is the user's (question 1 below), not written here.

### 2. The code

* **For the stock definition: no fork change.** The code is upstream `lens-v1.9.2` and already in the release. One line of `lens.canine.config` changes, `blastp_db_dir`, from `NO_CANINE_BUILD/antigen.garnish` to `${params.ref_dir}/<the dog blast directory>`, once the build exists and `raft load-reference` links it. That file is a parameter file I own (RAF-B03), not the fork. I do not change it this session: the database does not yet exist, and a pointer at a path `raft load-reference` cannot link would break the subset-run recipe. The change is recorded here and applied when `dog.bdb` is in the store.
* **For any change to the definition: a fork change** in `modules/subworkflows/immuno` (`extract_matched_wt_peps`, `calculate_agretopicity`) and, for the value's form and direction, in `lenstools` `metadata.py` (`add_agreto_metadata`). I write it in the development clone against a commissioning item once the user answers, each answered choice a Nextflow parameter where the stock structure allows it (the counterpart rule and a threshold can be Nextflow parameters; the ratio-versus-difference form and the direction live in `add-agreto-metadata` and would be a parameter there, not in the Nextflow layer).
* **What the step emits per candidate:** today, two columns appended to the pMHC table, `mhcflurry_agretopicity` and `mhcflurry_agretopicity_status` (`metadata.py` 3585 to 3627). The mutant and wild-type peptide pair is in `*.mut_wt_peps.fa`; it is not a table column unless a fork change adds one.

### 3. The release and the reassembly

* **Stock definition:** no new release and no reassembly. The database is a store build; the config pointer is a `raft update-parameters` write, which the subset-run recipe already runs. Nothing already assembled or released is redone beyond that one parameter.
* **Changed definition:** a new canine release cut from the clone (as `v0.1.4` was), then a reassembly of `lens_01` on it, by `REASSEMBLE.md`. Nothing beyond the usual reassembly.

### 4. The verification

* **That the values are present:** each clone's pMHC table holds `mhcflurry_agretopicity` and `mhcflurry_agretopicity_status`, and the run QC summary stops recording them as `MISSING_COLUMN`.
* **That they are right, on a small input, without a full run:** take two or three dog peptides whose germline counterpart is known (a missense neoantigen peptide and its reference peptide). Run `blastp-short` against `dog.bdb` and confirm the matched segment is the reference peptide; run MHCflurry on both the mutant and the matched peptide; confirm the written ratio equals the mutant affinity over the wild-type affinity computed by hand. A peptide with no proteome match must come out `NA` with `NO_WT_MATCH`, not a value. This runs with the `blast` and `mhcflurry` images on a handful of peptides.
* **What I would check beyond presence:** a peptide identical to a proteome entry gives a ratio near 1; `WT_MATCH_FOUND` appears only when both the mutant and the counterpart have a score for the allele.

### 5. The cost

* **The database:** `makeblastdb` on 27 MB of protein, single-threaded, under a minute, about 40 MB written. Once, not per run.
* **Per run the step adds:** one `blastp` task per clone (`blast_container`, 2 CPU, about 3 GB, `blastp-short` on the few surviving peptides, seconds to minutes), and a second MHCflurry pass over the matched wild-type peptides (the `mhcflurry` image already pulled; a few peptides, minutes). Both are negligible against the dog genome's STAR index and the alignments.

### The questions that are the user's (stated, not answered)

The definition is a scientific choice (RAF-B04). Each is written so the implementation can make it a parameter where the stock structure allows; where it cannot, that is said.

* **Which wild-type counterpart, and how derived.** Stock takes the best `blastp-short` hit's aligned segment in the proteome. Alternatives: require a full-length, ungapped, same-length hit (a Nextflow parameter over the BLAST output); or take the germline peptide the SNV and indel arms already write (`*.wt_aa.fa`), which needs no BLAST and no `dog.bdb` but changes the step's structure (a fork change, not a parameter).
* **Ratio, difference, or both, and in which direction.** Stock is a ratio, mutant affinity over wild-type affinity (nM), so below 1 means the mutant binds more tightly. Changing this is in `add-agreto-metadata`, a parameter there.
* **Whether a threshold is applied, or the value is reported and left.** Stock reports it, no threshold. A threshold can be a Nextflow parameter over the written value.
* **What happens to a candidate whose counterpart cannot be derived.** Stock writes `NA` with `NO_WT_MATCH` or `WT_TOOL_SCORE_MISSING`. Whether such a candidate is dropped, kept, or flagged is the user's; keeping it with a status is the stock behaviour and can stay a parameter.

### What is written now, and what waits on which answer

* **Written this session:** this specification, and the outbox request for the dog BLAST database. No fork code: the comparison is undecided and is the user's.
* **Waiting on the four answers:** any fork change, its release and the reassembly. With the stock definition none of those is needed, only the database and the one-line config pointer.
* **Not changed, as the item directs:** the overlay (`lens.canine.ignore_errors.config`) and `fusion_tool = 'starfusion'` stay as the prior session left them. Once `dog.bdb` is in the store and `blastp_db_dir` points at it, `blastp` no longer fails and the overlay's optional `blastp` line is unnecessary; until then that line is the only way a run reaches the prediction tables without agretopicity.
* **The blocker stands:** no number from any run enters the Hess analysis while the run-provenance blocker (B5) is open (RAF-U05).

## Agretopicity as the user defined it: written in the clone; v0.1.5 and the reassembly are the user's (2026-10-17)

A Meta-Agent item of 2026-10-17 from `project-manager-hess`, before other work, carrying the user's four answers to the questions in the section above. Three differ from stock, so this is a canine LENS change (RAF-U11), written and tested in the development clone. Nothing was launched, no tabled arm written, no frozen release changed, nothing imported into the store.

### Read this first

* **Written: lens `0f20456` and immuno `d1f066b`, on branch `canine-lens-v1.9.2` of the development clone.** `dev_clone/clone_commits.tsv` names both (lens moved from `c8e92c6`; immuno is new, so the next release takes 4 repositories from the clone, not 3).
* **The dog BLAST protein database is no longer needed.** The counterpart comes from the SNV arm's own windows, no stage that runs for dog reads a BLAST database, and the outbox request for it is withdrawn (appended to `2026-10-17_a_dog_blast_protein_database_is_needed_for_agretopicity.md`).
* **The value is `mhcflurry_agreto_proportion` = counterpart_nM / (counterpart_nM + mutant_nM).** Both affinities are written beside it.
* **One question is open, and its answer belongs before the cut:** whether CTA and self-antigen peptides keep 1 by convention (section "Open: CTA and self-antigen peptides under the convention").
* **Next is the user's: cut and freeze v0.1.5, then reassemble `lens_01` on it.** The block is below. On v0.1.4, agretopicity still fails at `blastp`.
* **No number from any run enters the Hess analysis while the run-provenance blocker (B5) is open.**

### Where each decision landed

| The user's decision (2026-10-17) | Matches stock? | Where it is written |
| --- | --- | --- |
| The counterpart is the germline peptide the mutation displaced, from the arms' own files; no search, none invented | no | immuno `immuno.nf`: new process `extract_germline_counterparts`, new workflow `pmhcs_with_patient_snv_fastas`, `calculate_agretopicity` rewired; lens `lens.nf`: passes the SNV arm's FASTAs in place of `blastp_db_dir` |
| The value is a proportion, both affinities beside it | no | immuno `immuno.nf`: `add_agreto_metadata`, rewritten as inline Python run in the stock `lenstools` image |
| Reported; nothing is cut on it; the 500 nM cut stays the only one | yes | nothing changed: no filter reads the new columns, and `binding_affinity_threshold = 500` in `lens.canine.config` is untouched |
| No counterpart: the value 1, with a flag saying it is by convention and naming the class | no | immuno `immuno.nf`: `add_agreto_metadata`, status `BY_CONVENTION_NO_COUNTERPART_<antigen source>` |

* **Why the metadata step is in the workflow, not in lenstools.** The specification placed the value's form in `lenstools` `metadata.py`. That code reaches a run only inside the image `spvensko/lenstools:1.9.2`, which is built upstream and which I cannot rebuild (RAF-B06), so a change to `metadata.py` would never run. The stock step already ran inline Python in that image for its status column; the new step does the whole job that way and no longer calls `lenstools.py add-agreto-metadata`.
* **`lens.canine.config`: comments only.** The agretopicity lines now say `blastp_db_dir` is read through v0.1.4 only; its `NO_CANINE_BUILD` marker stays, so an older release still fails at `blastp` by name. No value changed.

### How the counterpart is found

* **From the SNV arm's windows.** `lenstools_make_snv_peptides_context` writes, per variant, the mutant window (`*.mt_aa.fa`) and the germline window (`*.wt_aa.fa`), both under the variant's MD5, which is the pMHC table's `identity`. A missense SNV leaves the two windows the same length, so the counterpart of a mutant peptide is the germline window at the offset where the peptide sits in the mutant window.
* **Only the SNV arm writes a germline window.** The indel arm writes none, and the CTA and self-antigen arm has no mutation. So every row whose antigen source is not SNV has no counterpart, and takes 1 by convention.
* **In this project the counterpart is the reference peptide.** The run has no normal and supplied somatic variants, so the germline VCF is header-only and each germline window is the ROS_Cfam_1.0 reference sequence at the variant (the canine `lens/canine/README.md`).
* **Each table is given its own patient's windows** by the channel's patient and dataset values, never by file name, since `9-15` contains `-`. A table whose patient has no SNV window gets none and still reaches the metadata step, by the stock `join_run_match_no_match` route, so no pMHC table is dropped.
* **Settled by me, not put to the user: an SNV row whose counterpart cannot be read is `NA`, not 1.** The convention rests on the counterpart not existing; for an SNV row it exists by construction, so failing to read it is a fault, and writing 1 would make a fault look like the most novel candidate. The status says which fault: `SNV_WINDOW_MISSING`, `PEPTIDE_NOT_IN_SNV_WINDOW`, `SNV_WINDOW_LENGTH_MISMATCH` or `COUNTERPART_AMBIGUOUS` (the peptide sits twice in its window over two different germline peptides).

### The value and its columns

* **The expression:** `<tool>_agreto_proportion = counterpart_nM / (counterpart_nM + mutant_nM)`, from the predicted affinities (IC50, nM, lower binds tighter). For dog, `<tool>` is `mhcflurry`, the only predictor run.
  * **Bounded:** between 0 and 1 for any two positive affinities.
  * **Direction:** 1 when the mutant binds far more tightly than its counterpart, 0.5 when they bind alike, 0 when the counterpart binds far more tightly.
  * **Monotone, and ordered as the ratio:** it equals `1 / (1 + r)` with `r = mutant_nM / counterpart_nM`, the stock ratio, so sorting by it descending is sorting by the ratio ascending.
  * **Defined at the extremes:** it tends to 1 as the counterpart's affinity grows without bound (a counterpart that does not bind), which is the value the convention gives a candidate with no counterpart. MHCflurry's affinities are always positive; a score that is not positive is written `NA` with `SCORE_NOT_POSITIVE`.
  * **One reading:** the mutant's share of the pair's combined binding strength, binding strength taken as 1/nM.
* **The columns, appended after the table's own:**

  | Column | Holds |
  | --- | --- |
  | `agreto_counterpart_peptide` | the germline counterpart, or `NA` |
  | `mhcflurry_agreto_mutant_aff_nm` | the mutant's affinity (nM), copied from the table's own MHCflurry affinity column |
  | `mhcflurry_agreto_counterpart_aff_nm` | the counterpart's affinity (nM), same predictor, same allele |
  | `mhcflurry_agreto_proportion` | the value |
  | `mhcflurry_agreto_status` | `COMPUTED`; `BY_CONVENTION_NO_COUNTERPART_<source>` (value 1); otherwise the reason it is `NA` |

* **The published ratio is one step away:** `mhcflurry_agreto_mutant_aff_nm / mhcflurry_agreto_counterpart_aff_nm`.
* **The stock names are not reused.** `mhcflurry_agretopicity` holds the ratio in stock LENS and its documentation reads it that way (below 1 means the mutant binds more tightly); the same name over a proportion would be read backwards. The new names contain neither stock name.

### The release and the reassembly

**Superseded on 2026-10-20** by the block in "The v0.1.5 pre-cut list finished, and the two prefix faults described for the user", which confirms seven repositories and loads the bundle-2 snpEff database and the four-dog self-filter. Do not run the block below.

Run on a Longleaf login node, no Slurm job, from any directory (the `cd` line sets it). It cuts v0.1.5 from the development clone, freezes it, moves the v0.1.4 assembly aside (nothing has run from it: its `work/`, `logs/`, `outputs/` and `tmp/` were empty on 2026-10-17, 20:00 UTC) and assembles `lens_01` on v0.1.5. **Paste it in the six parts the `#` lines mark:**

* **Part 1,** the cut and its four confirmations, together. Right: the cut's last two lines are `dev clone: built release v0.1.5 in ... (4 from the development clone) ...` and `dev clone: not frozen; freeze it with: ...`; the `ls` prints `No such file or directory`; the four `rev-parse` lines print `0f2045689fd0ad519583a44f74e798e32af6bfe7`, `f83fcccdcd59abe4994d95903fcc3814e63e1382`, `e0b9f499990344876c51b085129e60ae4170be69`, `d1f066b0686d5bbc4ae57464d59ee16b20f79dbf`. **If any differs, stop here** and send me the output: the freeze must not run on a release that did not finish.
* **Part 2,** the freeze and its count, together. Right: the `chmod` prints nothing, the `find` prints `0`.
* **Part 3,** the next five lines, together.
* **`raft setup` alone.** Press Enter at every prompt except "Provide a repository for RAFT Nextflow modules". There, type: `/proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.5/modules`
* **`raft test-dependencies` alone.** If it asks `Would you like RAFT to install them? [y/n]`, type `n`, stop, and send me its output. If it asks nothing, go on.
* **Part 6,** the rest, together. Right: the setup line reports the project set up; the parameter write and the nine reference loads print nothing.

```
bash /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/dev_clone/create_dev_clone.sh --release v0.1.5 /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.5
ls /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.5/INCOMPLETE
git -C /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.5/modules/workflows/lens rev-parse refs/heads/lens-v1.9.2
git -C /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.5/modules/tools/mhcflurry rev-parse refs/heads/lens-v1.9.2
git -C /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.5/modules/subworkflows/seq_variation rev-parse refs/heads/lens-v1.9.2
git -C /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.5/modules/subworkflows/immuno rev-parse refs/heads/lens-v1.9.2
# ---- end of part 1. Check its output, then part 2: the freeze.
chmod -R a-w /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.5
find /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.5 ! -type l -perm -u+w | wc -l
# ---- part 3: paste the next five lines together.
mv /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01 /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01.v0.1.4-assembly-20261017
source /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.5/env/venv/bin/activate
unset JAVA_HOME NXF_JAVA_HOME NXF_VER
mkdir -p /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01
cd /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01
# ---- type the next line alone and answer its prompts.
raft setup
# ---- type the next line alone.
raft test-dependencies
# ---- part 6: paste the rest together.
ln -s /proj/bgvincentlab/references references/lab_store
touch references/dummy_file
cp /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.5/lenstools/src/review_scoring_defaults.yaml references/review_scoring_defaults.yaml
cp /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/workspace/artifacts/A026_cta_self_gene_list/cta_self_gene_list.txt references/cta_self_gene_list.txt
cp /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/raft_setup/references_placed_by_hand.tsv references_placed_by_hand.tsv
raft run --project-id lens_01 --workflow lens --version 1.9.2 --species human --input-data fastqs --workflow-profile standard --manifest /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/samples.tsv --setup-only --skip-downloads
raft update-parameters --source-config /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/lens.canine.config --dest-project lens_01
raft load-reference --project-id lens_01 --file /proj/bgvincentlab/references/canis_lupus_familiaris/ROS_Cfam_1.0/index/rsamtools-2.22.0/Canis_lupus_familiaris.ROS_Cfam_1.0.dna.toplevel.fa
raft load-reference --project-id lens_01 --file Canis_lupus_familiaris.ROS_Cfam_1.0.107.gtf
raft load-reference --project-id lens_01 --file Canis_lupus_familiaris.ROS_Cfam_1.0.107.pep.all.gencode_headers.fa
raft load-reference --project-id lens_01 --file Canis_lupus_familiaris.self_filter.ROS_Cfam_1.0-107.UU_Cfam_GSD_1.0-116.Dog10K_Boxer_Tasha-116.pep.gencode_headers.fa
raft load-reference --project-id lens_01 --file ROS_Cfam_1.0.107
raft load-reference --project-id lens_01 --file mhcflurry-20200611
raft load-reference --project-id lens_01 --file dummy_file
raft load-reference --project-id lens_01 --file review_scoring_defaults.yaml
raft load-reference --project-id lens_01 --file cta_self_gene_list.txt
```

* **These are the v0.1.4 lines of `raft_setup/REASSEMBLE.md`** with v0.1.5 in every release path, the move naming the v0.1.4 assembly, and the cut's confirmations naming immuno as a fourth canine repository.
* **Checked here before handing it over:** the release script's own preflight on the four clone repositories (each commit present, on branch `canine-lens-v1.9.2`, descended from its fork-point commit, working tree clean) passes when run by hand; `raft_module_deps_check.py` on the clone prints `95 module(s) reached from lens` and `0 failure(s)`. The cut itself and the assembly have not run.
* **Then the assembly check,** its own line. Right: last line `0 failure(s)`; check 8 shows lens at `0f20456` and immuno at `d1f066b`.

  ```
  python3 /proj/bgvincentlab/users/dbortone/raft_assistant_agent/tools/check_assembled_project.py --project-dir /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01/projects/lens_01 --config /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/lens.canine.config --store-root /proj/bgvincentlab/references --raft-references /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01/references --modules-root /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.5/modules --allowed /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/raft_setup/allowed_values.tsv
  ```

* **And the code the assembly will run,** one line each: `grep -c '^process extract_germline_counterparts {' /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01/projects/lens_01/workflow/modules/immuno/immuno.nf` prints `1` (the v0.1.4 assembly prints `0`), and `grep -c 'snvs_to_neos.out.som_var_wt_fastas' /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01/projects/lens_01/workflow/modules/lens/lens.nf` prints `2`.
* **The failures that matter.** At the cut: `commit ... is not on branch canine-lens-v1.9.2` or `the working tree of ... is not clean`, which means the clone changed after this record. At the check: immuno at `7657759`, the fork-point commit, under a v0.1.5 path (check 8), which means the assembly took stock immuno and would fail at `blastp` again. In a run: an `extract_germline_counterparts` or `add_agreto_metadata` task that exits 1 with a line beginning `agretopicity:` in its `.command.err` (a table without `identity`, `peptide` or `antigen_source`; two affinity columns for one predictor; a row with no counterpart record). Send me the task directory.
* **The cost:** the v0.1.4 cut took about 3 minutes (15:20 to 15:23 UTC) and its reassembly about 7 (16:03 to 16:10 UTC); the 2026-10-12 assembly, one failed line included, took 24. One core and a few GB of memory on the login node. The network carries the 95 repositories the cut clones from gitlab.com (four of them from the clone on disk) and the `lens-human-fastqs` clone at assembly. About 2.2 GB of disk for the release, as v0.1.4 measures (`du -sh`, 2026-10-17).
* **After it, the subset run's recipe** (section "The overlay and `fusion_tool = 'starfusion'` are written", "The recipe") applies with v0.1.5 in place of v0.1.4 in its two release paths, and its supplied-VCF hole is still open. Its overlay's commented `blastp` line no longer matters: from v0.1.5 no `blastp` task runs, so a run is not ended there.

### What it invalidates

* **No result:** no canine run has run.
* **v0.1.4, for any run that is to reach agretopicity.** It stays frozen and unchanged; on it the stage still fails at `blastp`.
* **The v0.1.4 assembly of `lens_01`,** which the block moves aside, as a record.
* **The outbox request for the dog BLAST database,** withdrawn.
* **In the specification section above:** the stock definition stays as a record of what stock does; the four questions are answered; "for the stock definition there is no fork change" no longer describes what the run will do.
* **What will read the old names and find nothing:** the run QC summary lists `mhcflurry_agretopicity` and `mhcflurry_agretopicity_status` among its important columns and will record each as `MISSING_COLUMN` at level `INFO` (`lenstools.nf` in the `lenstools` module, not changed). The RAFT viewer's LENS layout shows an "Agretopicity" column keyed to `mhcflurry_agretopicity`, which will be empty. Neither filters or scores anything; no scoring code in `lenstools` reads either name.

### How the values are verified as right, not merely present

* **Here, on hand-worked inputs, under the release's Nextflow (26.04.6) and Python (3.9.25):** immuno `tests/test_canine_agretopicity.py`, 18 passed. It runs the two processes and the grouping workflow from the clone's `immuno.nf` on windows and scores whose proportions are worked by hand: 50 nM against 450 nM gives 0.9; for a second allele, 90 against 30 gives 0.25; equal affinities give 0.5; the ratio is recovered from the two affinity columns; INDEL and CTA rows hold 1 with their class; each of the six `NA` reasons; no row dropped and the table's own columns byte for byte unchanged; a patient named `9-15` gets only its own windows; a table with no windows and no scores keeps every row. Inverting the expression fails three of them (tried, then restored). The stock immuno tests pass (6, 3 skipped); the lens tests pass but for `test_lens_loaded_dependency_modules_exist`, the upstream test already reported in the outbox.
* **After a run, a second derivation: `tools/agretopicity_check.py`, one line per run.** It recomputes every row of each clone's base report from the report's own affinities and the SNV windows the run published beside it. It finds each window by `variant_coords` and `transcript_id`, which the pipeline does not use (it keys on the MD5), and checks the proportion against the two affinities, the mutant affinity against the report's own column, the counterpart against the windows, the convention rows, and that a counterpart equal to its own peptide carries the same affinity as the mutant pass gave that peptide. Its tests: 15 passed, among them one that runs the clone's real processes and finds 0 findings in their output. Right: `0 finding(s)`.

  ```
  python3 /proj/bgvincentlab/users/dbortone/raft_assistant_agent/tools/agretopicity_check.py /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01/projects/lens_01/outputs/samples/Hess_DH82_Neoantigen_2026/9-15 /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01/projects/lens_01/outputs/samples/Hess_DH82_Neoantigen_2026/PN62
  ```

* **Not tested, and why:** the whole `calculate_agretopicity` workflow has not run, because its joins call the `subjoin` container's scripts, which exist only in that image; a `-preview` of the assembled project stops in `varscan2.nf` before agretopicity, the same way on stock v0.1.4. MHCflurry is not re-run on any counterpart, so a counterpart's affinity is checked only against the run's own scoring of the same peptide, never against the predictor (RAF-B10: that step needs the `mhcflurry` image run on a handful of peptides).

### What it costs per run

* **Less than stock would have:** no `blastp` task. One small Python task per clone for the counterparts and one for the metadata (the `lenstools` image, already pulled for other steps), and one MHCflurry pass over the unique counterparts (the `mhcflurry` image, already pulled; a few peptides per clone, minutes). Negligible beside the dog genome's STAR index and the alignments.

### Open: CTA and self-antigen peptides under the convention

* **As written, a CTA or self-antigen peptide takes 1, flagged `BY_CONVENTION_NO_COUNTERPART_CTA`.** That follows the decision as stated: only the SNV arm writes a germline peptide, so these rows have no counterpart in the project's records.
* **For these peptides "no counterpart" does not mean novel.** The decision's reasoning is that a counterpart that does not exist does not bind. A CTA peptide is an unmutated self peptide: its germline peptide exists and is the peptide itself, which binds exactly as well. Sorted by the column, CTA peptides sit at the top beside frameshift peptides; only the flag tells them apart.
* **Two ways forward:** (a) keep 1 with the flag, as written; (b) give a CTA or self-antigen row the peptide itself as its counterpart, so it holds 0.5 with a status such as `SELF_PEPTIDE`, computed without a second prediction since both affinities are the mutant's own. INDEL rows keep 1 either way.
* **I would take (b),** because 1 asserts the largest possible binding advantage over germline for a peptide that differs from germline in nothing, and a reader who averages or thresholds the column without reading the flag gets that backwards. (b) is a new immuno commit and must come before the cut; (a) needs nothing.

### What stands between here and the first run (2026-10-17, sixteenth list)

This replaces the fifteenth list.

1. **Decide whether CTA and self-antigen peptides keep the value 1 by convention.** The user, before the cut, since the other answer is a code change (section "Open: CTA and self-antigen peptides under the convention").
2. **Cut and freeze v0.1.5, and reassemble `lens_01` on it.** The user, by the block above; I then read the assembly check.
3. **Name the supplied VCF and its patient table.** The Hess project and the user; I then set `supplied_som_vars`.
4. **Run part 1 of the subset recipe on v0.1.5:** the parameter write, the check, and the subset if wanted. The user.
5. **Name the Slurm profile.** The user.
6. **Launch the subset run or the full run.** The user. No number from either enters the Hess analysis while the run-provenance blocker (B5) is open.

Settled and no longer on the list: whether `blastp` joins the overlay (from v0.1.5 no `blastp` task runs).

## Reusing the dog genome index (2026-10-17)

A Meta-Agent item of 2026-10-17 (`project-manager-hess`), before other work. A reading, a toy test and a request; nothing was launched, built in the store or changed in a release. Read in the `lens_01` assembly on v0.1.4: `modules/star/star.nf`, `modules/alignment/alignment.nf`, `workflow/nextflow.config`, and RAFT 1.5.2's `workflow.py`. Tested: `tests/test_store_dir_toy.py`, 8 tests, under v0.1.4's Nextflow 26.04.6.

### Read this first

* **A second run reuses the index, and `-resume` has nothing to do with it.** `star_index` declares `storeDir({ "${params.shared_dir}/${fa}/star_index" })`: Nextflow moves the finished index out of the work directory into that directory, and any later run that finds it there skips the task. `raft run` sets `shared_dir` to the run directory's `shared/`.
* **What has to stay the same:** the `shared/` directory and the genome's file name. Nothing else is compared: not the work directory, not `-resume`, not the overlay given at launch, not the parameters written into the assembly, not even the genome's content.
* **What invalidates it:** a new `shared/` (each reassembly makes one), or a missing genome entry beside `index_files/`.
* **Tested on a toy with the assembly's declarations,** each run in a new directory without `-resume`: the second run skipped the index although the index parameters and the overlay changed. It also read the old index after the genome's content changed under the same name, which is the staleness risk.
* **The index belongs in the store,** built once and linked into each run directory's `shared/`. A run then reads it and writes nothing there (toy test on a read-only directory). Request: outbox, `2026-10-17_a_dog_star_genome_index_in_the_store_spares_every_run_its_build.md`.
* **Correction to "The cost" of the subset recipe (2026-10-17):** it said the genome index is reused "with `work/` and `imgs/` kept and `-resume`". The index is reused with `shared/` kept, with or without `-resume`; the images with `imgs/` kept, also with or without it.

### Within one run directory: the cache that decides it

* **The declaration** (`star.nf` 23): `storeDir({ "${params.shared_dir}/${fa}/star_index" })`, with `cache 'lenient'`, input `path fa` and `val parstr`, output `tuple path(fa), path("index_files/*")`.
* **Where it lands for `lens_01`:** `/proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01/shared/Canis_lupus_familiaris.ROS_Cfam_1.0.dna.toplevel.fa/star_index/`. RAFT adds `--shared_dir` with the run directory's `shared/` to every Nextflow command (`workflow.py`, `add_global_shared_dir`), unless `--nf-params` already names one.
* **How Nextflow decides:** before running the task it looks for the declared outputs under that directory. If they are there, it logs `[skipping] Stored process > star_index` and the trace has no `star_index` row. It hashes no input: storeDir is a permanent cache by location, unlike `-resume`, which is keyed by inputs and work directory.
* **The overlay and the assembly's parameters change nothing about it.** The overlay names `star_index_virus` and `starfusion_mm`, not `star_index`. The parameters reach `star_index` only as `parstr`, which the canine configuration leaves empty, and which the cache does not compare in any case.
* **Also cached this way, but not reached by a canine run:** the salmon index (the canine run quantifies from alignments) and the viral hybrid reference (integration is off). The virus index is the same process under the alias `star_index_virus`, keyed by `virus.cds.fa`; it fails on its marker every run and stores nothing.

### What was tested, and how

`tests/nextflow_toys/store_dir/main.nf` carries `star_index`'s cache, storeDir, input and output lines; a test holds them equal to the assembly's `star.nf`. Each run is in its own directory with its own work directory and no `-resume`, as a run in a new assembly would be.

| Case | Result |
| --- | --- |
| second run, same `shared/`, other index parameters, an extra `-c` overlay | index skipped; the old index read, its parameters unchanged |
| genome content changed under the same file name | index skipped; the stale index read |
| another `shared/` | built again |
| `shared/<genome>/star_index` a link to a read-only directory holding an index and the genome entry | index skipped; the linked index read; nothing written in it |
| `index_files/` present, the genome entry missing | built again, into the same place |
| genome entry present, `index_files/` holding one file of many | taken as it is |

### Across runs: what the store would change

* **The shape exists:** the store already holds `index/bwa-0.7.19` and `index/rsamtools-2.22.0` beside the genome, each naming its parent; a STAR index is `index/star-2.7.10a/` in the same way, holding `index_files/` and a relative link to the genome.
* **How a run reads it:** a link `shared/Canis_lupus_familiaris.ROS_Cfam_1.0.dna.toplevel.fa/star_index` to the store build, and `raft update-mounts --project-id lens_01 --dir shared` so the containers see it. `shared_dir` still names the run directory, so the store is never a place RAFT writes (RAF-U12).
* **What it saves:** 1 to 2 h of wall time and a 16-core, 48 GB job on this project's first run, on the first run after each reassembly (the v0.1.5 reassembly moves the v0.1.4 run directory aside with its `shared/`), and on the next dog project's first run; and 20 to 30 GB of disk per run directory.
* **What could make it wrong:** a run never notices a stale index. The annotation cannot make it stale (the GTF is applied at mapping, `--sjdbGTFfile` in `star_map`, `star.nf` 97). A different genome under the same file name, a release with another STAR, or `star_index` parameters in a future configuration could. The request lists the guards.
* **Without the store:** the index built by the first run stays in that run directory's `shared/` and serves every later run there. Carrying it into a new run directory by hand is possible but has to be repeated at every reassembly.

## The first full run of `lens_01`: the reads, the supplied VCF, the profile, the launch (2026-10-17)

A Meta-Agent item of 2026-10-17 (`project-manager-hess`), before other work: the user said to start the full run, so this writes everything before the launch line. Nothing was launched, no tabled arm written, no frozen release changed. The run is on v0.1.4, the assembly that exists; the user's four decisions on agretopicity are in a later release. Run here: the assembly check (`1 failure(s)`, the `fusion_tool` line, as expected), `nextflow config` on the assembly with the profile below, `tools/fastq_placement_check.py` on links to the real FASTQs (with RAFT's own `update_mounts_cfg` applied to a copy of `mounts.config`), the supplied-VCF check on three of the project's VCFs, and the SHA-256 of the four FASTQs. Tests: 18 new, all pass.

### Read this first

* **The FASTQs need no renaming.** LENS's first step, `prepare_fastqs`, accepts the vendor names (`_R1_001`, `_R2_001`) as they are. The four files are linked into the run directory's `inputs/fastqs/` under their own names, and `raft update-mounts` binds their directory into the containers. The record's earlier note that the lookup wants `<prefix>_1.fastq.gz` read only the step after it.
* **The supplied VCF is the one hole.** The project's lifted candidates (`A007`) are still refused by the contract on one rule: no `##contig` lines. The project's Picard lift of the same records (`A009`, `picard_lifted.vcf`) passes today, with the same 280 records at the same positions and alleles. Which one the run reads is the Hess project's and the user's.
* **No profile exists for this cluster, and `longleaf` is defined nowhere the assembly reads.** I wrote one, `raft_setup/longleaf.profile.config`, with partition `general` and Apptainer; the launch line names it, so the user writes nothing in his home directory.
* **Without a profile the run executes on the login node.** RAFT then caps resources at the login node's size and Nextflow uses its local executor.
* **On v0.1.4 agretopicity's `blastp` needs its line in the overlay** for both clones' prediction tables to be sure of publishing. Whether to add it is the user's; adding it costs every report.
* **This run produces no binding comparison of either kind,** stock or the user's (agretopicity fails on its marker, or is ignored).
* **The off-the-shelf workflow configuration is cloned from gitlab.com by branch,** not pinned by the release; today it is at the release's commit. A finding for the record (outbox).

### Part 1: the sequencing files

* **Which files:** the four in `/proj/bgvincentlab/datasets/Hess_LINE1_2026/globus_downloads/rnaseq/NVS163A_Hess/`, extracted there (they were not on 2026-10-07):

  | File | Bytes | SHA-256 |
  | --- | --- | --- |
  | `9-15_S2_L001_R1_001.fastq.gz` | 4,152,141,766 | `f82829f4263c63ead21485a95bf3dee091b2c699121f9b45490fd25bbffd98d7` |
  | `9-15_S2_L001_R2_001.fastq.gz` | 4,247,661,853 | `bc173ec8dd914cda25f6c0f2be5959360b5228553852acbff5d17da7968f20a0` |
  | `PN-62_S1_L001_R1_001.fastq.gz` | 4,428,527,643 | `f82769e0b8184da84c4a9cce9f8e45601648be401499bb1d4702220f6da75a6d` |
  | `PN-62_S1_L001_R2_001.fastq.gz` | 4,544,559,062 | `53e34744084b63d0c2859c38c9222d6a7f65d30580d1af19a9b44a0110887c61` |

  The checksums are in `projects/Hess_DH82_Neoantigen_2026/clone_fastqs.sha256` (computed 2026-10-17, in this container, from the read-only bind of the same path).
* **Where they go:** as links, under the same names, in `/proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01/inputs/fastqs/`, the directory RAFT's `.raft.cfg` names as `fastqs` and passes to the run as `global_fq_dir`. No copy: 17.4 GB stays in one place.
* **What LENS then does with them** (`prepare_fastqs`, `utilities.nf` at `lens-v1.9.2`): for each sheet row it collects every file whose name begins with the row's `File_Prefix`, first in the project's `projects/lens_01/inputs/fastqs/`, then in the directory above, reads what follows the prefix as the read token (`_R1_001` is one of its four patterns) and needs exactly one read 1 and one read 2. It writes `Hess_DH82_Neoantigen_2026-9-15-ar-9-15_1.fastq.gz` and `_2`, and `Hess_DH82_Neoantigen_2026-PN62-ar-PN62_1.fastq.gz` and `_2`, as links in the project's `inputs/fastqs/`, and `get_fastqs` reads those.
* **Why `raft update-mounts`:** the containers see only the paths in `projects/lens_01/workflow/mounts.config` and the task's own inputs. The FASTQ links resolve into the dataset directory, which is in neither, so without it `prepare_fastqs` finds four links that do not resolve, skips them without a word, and fails with `No FASTQ files were found for prefix`. `raft update-mounts --project-id lens_01 --dir inputs/fastqs` adds the directory each link resolves into, and nothing else (RAFT's `update_mounts_cfg`, run here on a copy: it added exactly `/proj/bgvincentlab/datasets/Hess_LINE1_2026/globus_downloads/rnaseq/NVS163A_Hess`).
* **What the directory looks like when it is right:** `inputs/fastqs/` holds those four links and nothing else beginning with either prefix; `projects/lens_01/inputs/fastqs/` is empty until the run fills it.
* **How the sheet's rows tie to the files, checked before the run:** `tools/fastq_placement_check.py` applies `prepare_fastqs`'s own rules (a test holds its patterns equal to the assembly's) to the sheet the run reads and both directories. It names a row that finds no file, finds two read 1 files, or takes another row's files; a link that does not resolve; a file whose directory `mounts.config` does not bind; and a file whose SHA-256 is not the recorded one. Run here on links to the real files: `4 failure(s)` before the mounts change, one per file outside the binds, and `0 failure(s)` after it, the checksums matching (52 s). Not yet run on the host (RAF-AM01). 10 tests.
* **What the subset changes:**
  * **The two must not share a directory.** The subset writes `9-15_S2_L001_1.fastq.gz` and the others into the project's `inputs/fastqs/`. With the full links in place too, each prefix finds two read 1 files and `prepare_fastqs` stops the run as ambiguous. The placement check names this.
  * **A full run after a subset run needs `--no-resume`.** `prepare_fastqs` and `get_fastqs` are cached on the sheet and on the directory paths as strings, not on the files, so a resumed run would reuse the subset's links and could align the subset again under the full run's name. Read in the declarations, not run. The genome index is still reused, since its cache does not depend on `-resume`.
  * **For this item, the full run:** no subset has been cut (the project's `inputs/fastqs/` is empty), so nothing has to move.

### Part 2: the supplied variant file and its patient table

* **What the run expects** (requirement 13, `lens/canine/supplied_som_vars.nf` in the assembly):
  * `params.lens$neos$supplied_som_vars` in `lens.canine.config` names a TSV, the patient table, with the header `Patient_Name<TAB>VCF` and one row per patient, the VCF given by its absolute host path;
  * for Hess, two rows, `9-15` and `PN62`, both naming the same VCF of the DH82 line;
  * the VCF passes the input contract, rules SV01 to SV12 (section "The supplied VCF's input contract"), which the run's first canine process applies to the table and each VCF before anything else reads them, and fails the run on a refusal.
* **Where they go:** the table is a parameter file, mine to write once the VCF is named: `projects/Hess_DH82_Neoantigen_2026/supplied_som_vars.tsv` in this setup. The VCF stays where it is in the Hess project; both reach the task containers as Nextflow inputs, which `autoMount` binds (read, not run).
* **What exists, checked here with `tools/supplied_vcf_check.py` against ROS_Cfam_1.0:**

  | Project file | Result |
  | --- | --- |
  | `A007` `vetomics_candidates.ros_cfam_1_0.vcf`, the project's lift | refused on SV03 only: no `##contig` lines, 38 contigs undeclared |
  | `A009` `picard_lifted.vcf`, Picard's lift of the same input | accepted, 280 records |
  | `A018` `bcftools_normalized.vcf` | refused: on CanFam3.1 |

* **`A009` holds `A007`'s content in another form.** Its record compares the two lifts: of 317 source records both place the same 280, at identical contig, position and alleles, and both decline the same 37. Read here: the two files' CHROM, POS, ID, REF and ALT columns are identical for all 280 records (`DH82V0001` onward), and `A009` carries the 376 `##contig` lines of ROS_Cfam_1.0. Their INFO fields differ: `A007` adds its own lift fields (`LIFTFROM`, `LIFTSRC` and others), which the arm carries through unchanged (step 2 removes only `INFO/ANN`).
* **Two ways to close the hole, the Hess project's and the user's:**
  * (a) the Hess project writes `A007` with the 376 `##contig` lines of ROS_Cfam_1.0 as a new artifact (`bcftools reheader --fai`), which the contract then accepts (shown 2026-10-12);
  * (b) the run reads `A009`'s `picard_lifted.vcf` as it is.
* **Not mine to choose:** which lift of the candidates the run reads is an input decision of the project (RAF-B04), and I write nothing into a project's artifacts (RAF-B05).
* **Named since (2026-10-17): (b), the Picard lift.** The table and the configuration line are written; see "The supplied VCF is the Picard lift: the patient table and the configuration line" below.

### Part 3: the profile

* **Where a profile is read from:** `raft run --profile X` passes `-profile X,raft_scaling` to Nextflow (RAFT adds `raft_scaling` itself). Nextflow looks for each name in every configuration it loads: `~/.nextflow/config`, the assembly's `workflow/nextflow.config`, and each `-c` file. A name defined in none of them stops the run before any task: `Unknown configuration profile: 'X'`.
* **Does `longleaf` exist? No.** The assembly's `workflow/nextflow.config` defines one profile, `raft_scaling`, which sets only sample multipliers. The off-the-shelf configuration clone (`lens-human-fastqs/`) defines none. The user has no `~/.nextflow/config`. The release defines none.
* **So I wrote one,** `projects/Hess_DH82_Neoantigen_2026/raft_setup/longleaf.profile.config`, given at launch by `-c` beside the overlay. Its comment gives the reason for each value:
  * `process.executor = 'slurm'`, `process.queue = 'general'` (the user's partition);
  * `singularity.enabled = true` (Apptainer is installed and provides the `singularity` command). The `singularity` scope, not `apptainer`, because the assembly's image cache, its binds (`mounts.config`) and `--no-home` are in that scope;
  * `singularity.pullTimeout = '2h'` (the default 20 min is short for the 2.0 GB MHCflurry image, converted on the login node);
  * `executor.queueSize = 50`, `executor.submitRateLimit = '20/1min'`.
* **Checked here:** `nextflow config` on the assembly with the overlay and this file, `-profile longleaf,raft_scaling`, resolves to executor `slurm`, queue `general`, `singularity.enabled = true`, the assembly's cache and binds, and the overlay's two selectors. Without the file it stops with `Unknown configuration profile: 'longleaf'`. Not run on the cluster.
* **Values I cannot know, and where the user finds each:**
  * **The Slurm account:** none is set, so Slurm uses the user's default association. `sacctmgr -n show assoc user=$USER format=account,partition` lists his accounts; only if it shows more than one for `general` does the profile need `clusterOptions = '--account=<that account>'`.
  * **Whether `singularity` is on the PATH of the compute nodes:** the launch block's `singularity --version` checks the login node, the nearest thing to run.
  * **The cluster's own limits on jobs per user:** `sacctmgr -n show assoc user=$USER format=maxjobs,maxsubmit`. A run of two clones keeps far fewer than 50 jobs in flight.
* **What happens with no profile at all:** RAFT finds no `~/.nextflow/config`, prints a box titled "No Nextflow profile was found" ("RAFT will continue with conservative local settings") and goes on without waiting. It caps every task at the login node's cores less one and memory less 4 GB, turns on Singularity, and Nextflow runs every task on the login node with its local executor (`workflow.py`, `run_workflow`, `_print_missing_nextflow_profile_warning` and `get_base_nf_cmd`; `nextflow config` with `raft_scaling` alone sets no executor). That is the failure to prevent: at the box, press Ctrl+C at once.
* **The off-the-shelf configuration is unpinned:** the assembly cloned `lens-human-fastqs` from gitlab.com at branch `lens-v1.9.2`, now at `080655350dea1ba1c854b12c6712bb4ece92c816`, the same commit v0.1.4 holds. RAFT 1.5.2 finds it only through the GitLab API, so no prompt answer pins it. It holds no profile. Outbox: `2026-10-17_the_workflow_configuration_clone_is_taken_from_gitlab_by_branch.md`.

### Part 4: the launch

Run on a Longleaf login node, in a session that survives a dropped connection (tmux or screen), from any directory (the `cd` line sets it). Paste it in two parts; the `#` lines mark them.

* **The hole first (RAF-B10):** the supplied VCF. Until the Hess project and the user name it (Part 2) and I write the table and the `supplied_som_vars` line, do not run part 1: its parameter write would carry the empty value.
* **Part 1,** together. Right: the parameter write and the four links print nothing; `update-mounts` adds one path to `mounts.config` (what it prints depends on RAFT's log level; the placement check confirms it); the assembly check ends `0 failure(s)`; the placement check ends `0 failure(s)` after about a minute, with four `as recorded` lines; `singularity --version` prints an Apptainer version.
* **The `raft run` line alone.**

```
source /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.4/env/venv/bin/activate
unset JAVA_HOME NXF_JAVA_HOME NXF_VER
cd /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01
# HOLE: params.lens$neos$supplied_som_vars is still '' in lens.canine.config. Stop here until it names the patient table.
raft update-parameters --source-config /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/lens.canine.config --dest-project lens_01
ln -s /proj/bgvincentlab/datasets/Hess_LINE1_2026/globus_downloads/rnaseq/NVS163A_Hess/9-15_S2_L001_R1_001.fastq.gz inputs/fastqs/9-15_S2_L001_R1_001.fastq.gz
ln -s /proj/bgvincentlab/datasets/Hess_LINE1_2026/globus_downloads/rnaseq/NVS163A_Hess/9-15_S2_L001_R2_001.fastq.gz inputs/fastqs/9-15_S2_L001_R2_001.fastq.gz
ln -s /proj/bgvincentlab/datasets/Hess_LINE1_2026/globus_downloads/rnaseq/NVS163A_Hess/PN-62_S1_L001_R1_001.fastq.gz inputs/fastqs/PN-62_S1_L001_R1_001.fastq.gz
ln -s /proj/bgvincentlab/datasets/Hess_LINE1_2026/globus_downloads/rnaseq/NVS163A_Hess/PN-62_S1_L001_R2_001.fastq.gz inputs/fastqs/PN-62_S1_L001_R2_001.fastq.gz
raft update-mounts --project-id lens_01 --dir inputs/fastqs
python3 /proj/bgvincentlab/users/dbortone/raft_assistant_agent/tools/check_assembled_project.py --project-dir /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01/projects/lens_01 --config /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/lens.canine.config --store-root /proj/bgvincentlab/references --raft-references /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01/references --modules-root /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.4/modules --allowed /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/raft_setup/allowed_values.tsv
python3 /proj/bgvincentlab/users/dbortone/raft_assistant_agent/tools/fastq_placement_check.py --sheet projects/lens_01/inputs/metadata/samples.tsv --dir projects/lens_01/inputs/fastqs --dir inputs/fastqs --mounts projects/lens_01/workflow/mounts.config --sha256 /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/clone_fastqs.sha256
singularity --version
# ---- end of part 1. Type the next line alone.
raft run --project-id lens_01 --profile longleaf --nf-params='-c /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/lens.canine.ignore_errors.config -c /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/raft_setup/longleaf.profile.config'
```

* **The overlay is the file written on 2026-10-17,** `lens.canine.ignore_errors.config`, as it stands: `star_index_virus` and `starfusion_mm`.
* **Agretopicity's line:** on v0.1.4 the stage is stock, and its `blastp` reads the marker `NO_CANINE_BUILD/antigen.garnish`. Without the overlay's `blastp` line the run ends at the first `blastp` task and may end the other clone's `mhcflurry_predict` before its table is written; with it, both tables are published, Nextflow exits 0, and no report is written. The line is in the overlay's own comment; adding it is the user's choice, open since the fifteenth list.
* **What this run does not produce, whatever is chosen:** no binding comparison of a mutant peptide with its counterpart, neither stock agretopicity nor the user's proportion. Nor viral or fusion results.
* **Where the result is written:** one table per clone, `.../raft/lens_01/projects/lens_01/outputs/samples/Hess_DH82_Neoantigen_2026/<patient>/<run>/mhcflurry/Hess_DH82_Neoantigen_2026-<patient>-<run>.mhcflurry.version.csv`, for `9-15/ar-9-15` and `PN62/ar-PN62`; the trace and reports under `projects/lens_01/outputs/reports/`, the Nextflow log at `projects/lens_01/logs/.nextflow.log`.
* **If it has to be launched again:** the same line resumes (RAFT passes `-resume`). Add `-k`, or RAFT empties `outputs/` before it starts.
* **The cost** (estimated from the resource requests, not measured; no canine run has run): 4 to 8 h of wall time; the genome index 16 cores and 48 GB for 1 to 2 h, then the two alignments at once, 24 cores and 96 GB each; up to three nodes; the two `starfusion_mm` requests, 12 cores and 36 GB each, placed and failed at start; about 100 GB of work directory plus 20 to 30 GB for the index in `shared/`; the images the tasks use, pulled once into `imgs/` (MHCflurry alone 2.0 GB compressed).

### What to watch in the first ten minutes

* **RAFT prints the Nextflow command first.** Right: it holds `-profile longleaf,raft_scaling` and both `-c` paths, and no `--max_cpus` or `--max_mem` (those mean RAFT took the no-profile route).
* **A box titled "No Nextflow profile was found": press Ctrl+C at once.** RAFT does not wait at it. The profile did not reach RAFT, and the run would execute on the login node.
* **Nextflow's progress block starts with the executor:** `executor >  slurm (n)`, and `projects/lens_01/logs/.nextflow.log` reads `[warm up] executor > slurm`. `local` in either means stop.
* **In a second window, `squeue -u $USER`** lists jobs named `nf-...` in partition `general`.
* **The first tasks:** `check_manifest`, `prepare_fastqs`, two `get_fastqs`, `supplied_som_vars_check_table`, then `star_index` (16 cores, held for 1 to 2 h) and the image pulls. `prepare_fastqs` should complete within minutes, and the project's `inputs/fastqs/` then holds the four `Hess_DH82_Neoantigen_2026-...` links.
* **The failures that mean stop,** each with the text that shows it:
  * `Unknown configuration profile: 'longleaf'`: the `-c` path to the profile is wrong;
  * `No FASTQ files were found for prefix` or `Paired FASTQs are ambiguous`: the placement; run the placement check again;
  * `supplied VCF refused`: the VCF or the table; the message names the rule;
  * `Failed to pull singularity image`: the network or the image cache;
  * an `sbatch` error naming the partition or the account: the profile's values.
* **What is expected and not a failure:** `star_index_virus` and the two `starfusion_mm` tasks recorded as failed and ignored.
* **The failure that matters later, at prediction:** a `mhcflurry_predict` task that exits 1 with `allele returned empty scores: <allele>` or `allele removed by the dash filter: <allele>` in its `.command.err`. A header-only table with `Input file does not have peptides` says no peptide reached that clone, not that its allele failed.

### What the run will and will not settle

* **The two allele rows: yes, if a peptide reaches each clone's predictor.** Whether clone 9-15's `DLA-88*508:01` and clone PN62's `DLA-88*34:01` reach `mhcflurry_predict` from the sheet unchanged and are scored, read as `allele_check/IN_PIPELINE.md` "What a correct result looks like" says. The IPD spelling `DLA-88*034:01` is not in it.
* **Whether the canine path runs end to end on real data up to prediction:** yes, as far as the run gets.
* **No number from it may be used while the run-provenance blocker (B5) is open:** not as a project input, a claim, a figure or a count of peptides, neoantigens, affinities or expression; and any later use states that it was not independently reproduced (RAF-U05).
* **Not settled by it:** agretopicity, viral and fusion results, and anything after prediction if `blastp` ends the run.

### What stands between here and the first run (2026-10-17, seventeenth list)

This replaces the sixteenth list for the run on v0.1.4.

1. **Name the supplied VCF:** `A007` with `##contig` lines as a new artifact, or `A009` as it is. The Hess project and the user; I then write the patient table and the `supplied_som_vars` line.
2. **Decide whether `blastp` joins the overlay for this run.** The user; one line.
3. **Run part 1 of the launch block.** The user; I then read the two checks if either fails.
4. **Launch.** The user, with the line above. No number from it enters the Hess analysis while the run-provenance blocker (B5) is open.
5. **Accept or refuse the request for the dog STAR index in the store.** The user; it changes nothing for this run if it comes later, since the run builds its own index into `shared/`.

Still open from the sixteenth list, for v0.1.5: whether CTA and self-antigen peptides keep the value 1 by convention, then the cut and the reassembly.

## The supplied VCF is the Picard lift: the patient table and the configuration line (2026-10-17)

A Meta-Agent item of 2026-10-17 (`project-manager-hess`), before other work. The user chose that day, in session, that the run reads the Picard `LiftoverVcf` output in the Hess project's liftover comparison artifact (`A009`, `picard_lifted.vcf`), not the project's chain-walk placement (`A007`) with `##contig` lines added. The reason, as the item gives it: the two placements agree on all 317 candidate records (the same 280 placed at identical contig, position and both alleles, the same 37 declined with reasons that correspond one to one), so nothing is lost, and the user prefers the established tool to code written in the project. Nothing was launched; no frozen release, no project artifact and no assembly parameter was changed.

### What is written

* **The patient table:** `projects/Hess_DH82_Neoantigen_2026/supplied_som_vars.tsv`, host path `/proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/supplied_som_vars.tsv`. Header `Patient_Name<TAB>VCF`; two rows, `9-15` and `PN62`, each naming the Picard lift by its absolute host path.
* **The configuration line,** in `lens.canine.config` under "Supplied Somatic Variants (requirement 13)", after the somatic calling section:

  ```
  params.lens$neos$supplied_som_vars = "/proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/supplied_som_vars.tsv"
  ```

  The assembled `main.nf` of `lens_01` holds this exact name, with `''` (line 59), so `raft update-parameters` writes it. Run here: the assembly check reports the name present and the value not yet applied, which is what it should say before part 1 of the launch block.
* **The checksum file:** `projects/Hess_DH82_Neoantigen_2026/supplied_vcf.sha256`, in `sha256sum -c` form, by the host path.

### The file's identity

| | |
| --- | --- |
| host path | `/proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/workspace/artifacts/A009_picard_liftover_comparison/picard_lifted.vcf` |
| SHA-256 | `9140513a9b2395641e001c3d28453fa370325e5bd1a257e6b1fae2bb93d0a40d` |
| size | 174,154 bytes, modified 2026-10-07 14:17:57 UTC |
| records | 280, on ROS_Cfam_1.0, with its 376 `##contig` lines |
| produced by | Picard 2.27.5 `LiftoverVcf`, the Hess project's `scripts/10_picard_liftover_comparison.R` |

* **The artifact's manifest records no checksum for this file.** It checksums its inputs and its one declared output, the comparison table `picard_a007_comparison.tsv`; `picard_lifted.vcf` is listed only by name. So the SHA-256 above, computed here on 2026-10-17 from the read-only bind of the project, is the only record of the content the run will read.
* **The contract check accepts it.** `tools/supplied_vcf_check.py` (the same bytes as the assembly's `canine/supplied_vcf_check.py`) on the table, with the container's path to the same file substituted, against `samples.tsv` and the store's ROS_Cfam_1.0 genome: the table accepted (SV11, SV12), and the VCF accepted for both patients, rules SV01 to SV10. The table as written, with the host paths, passes `--table-only`.

### How the file reaches the run: read in place

* **No copy and no link.** The table names the file at its own path. The run's first canine process, `supplied_som_vars_check_table`, takes the table as a Nextflow input, and `supplied_som_vars_to_tumor_vcf` takes the VCF as one (`file(vcf)` from the table's `VCF` column); Nextflow stages each into the task's work directory as a link, and the assembly's `autoMount = 'true'` binds the directory it resolves into.
* **So no `raft update-mounts` for it,** unlike the FASTQs. Those are found by `prepare_fastqs` walking a directory, which only the binds in `mounts.config` reach; the VCF is a declared input.
* **Before the launch, the checksum is verified on the host** (the new line in part 1 below), so the run reads the content recorded here, and the run's provenance record can name it.

### A frozen copy would be the safer input: recommended, the user's to accept

* **Why:** nothing pins the artifact's file. A rerun of the comparison step rewrites it, with the jar's and the reference's absolute paths in its header changed on any host that binds them elsewhere, and the manifest would not show the change because it does not checksum this file. A copy that nothing rewrites keeps the run's input recoverable after the run.
* **Where it would go:** `/proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/supplied_vcfs/A009_picard_lifted.vcf`, beside the run directories and not inside `lens_01`, so a v0.1.5 reassembly, which moves `lens_01` aside, leaves it where the table names it. Mode 444. The user writes it: that directory is read-only to me.
* **If the user accepts:** the user runs the three lines below on the Longleaf login node, from any directory; the last prints `.../A009_picard_lifted.vcf: OK`. I then change the two rows of the table to that path and the checksum file to match. The configuration line does not change, because it names the table, not the VCF.

  ```
  mkdir -p /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/supplied_vcfs
  install -m 444 /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/workspace/artifacts/A009_picard_liftover_comparison/picard_lifted.vcf /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/supplied_vcfs/A009_picard_lifted.vcf
  echo "9140513a9b2395641e001c3d28453fa370325e5bd1a257e6b1fae2bb93d0a40d  /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/supplied_vcfs/A009_picard_lifted.vcf" | sha256sum -c
  ```

  Not run (the path is read-only here).

### The release path changes nothing for the variant input

* **The supplied-VCF code is the same on both paths.** Between lens `c8e92c6` (in v0.1.4) and `0f20456` (the commit a v0.1.5 cut takes), `canine/supplied_som_vars.nf`, `supplied_som_vars_prepare.py` and `supplied_vcf_check.py` do not differ; the change is in `lens.nf` and `canine/README.md` (agretopicity), read with `git diff --stat` in the development clone.
* **The table and the VCF lie outside the run directory,** so a reassembly does not move them, and the configuration line reaches the new `main.nf` by the same parameter write.
* **One difference:** after a v0.1.5 reassembly, part 1 of the launch block is run against the new assembly, and the checksum line in it is run again there.

### Part 1 of the launch block, the hole closed

This replaces part 1 of the block in "The first full run of `lens_01`", Part 4. It runs on a Longleaf login node, in tmux or screen; the `cd` line sets the directory. Right: the checksum line prints `.../picard_lifted.vcf: OK`; the parameter write and the four links print nothing; the assembly check ends `0 failure(s)`; the placement check ends `0 failure(s)` with four `as recorded` lines; `singularity --version` prints an Apptainer version. The `raft run` line, the overlay's open `blastp` question, the cost and what to watch are unchanged.

```
source /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.4/env/venv/bin/activate
unset JAVA_HOME NXF_JAVA_HOME NXF_VER
cd /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01
sha256sum -c /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/supplied_vcf.sha256
raft update-parameters --source-config /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/lens.canine.config --dest-project lens_01
ln -s /proj/bgvincentlab/datasets/Hess_LINE1_2026/globus_downloads/rnaseq/NVS163A_Hess/9-15_S2_L001_R1_001.fastq.gz inputs/fastqs/9-15_S2_L001_R1_001.fastq.gz
ln -s /proj/bgvincentlab/datasets/Hess_LINE1_2026/globus_downloads/rnaseq/NVS163A_Hess/9-15_S2_L001_R2_001.fastq.gz inputs/fastqs/9-15_S2_L001_R2_001.fastq.gz
ln -s /proj/bgvincentlab/datasets/Hess_LINE1_2026/globus_downloads/rnaseq/NVS163A_Hess/PN-62_S1_L001_R1_001.fastq.gz inputs/fastqs/PN-62_S1_L001_R1_001.fastq.gz
ln -s /proj/bgvincentlab/datasets/Hess_LINE1_2026/globus_downloads/rnaseq/NVS163A_Hess/PN-62_S1_L001_R2_001.fastq.gz inputs/fastqs/PN-62_S1_L001_R2_001.fastq.gz
raft update-mounts --project-id lens_01 --dir inputs/fastqs
python3 /proj/bgvincentlab/users/dbortone/raft_assistant_agent/tools/check_assembled_project.py --project-dir /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01/projects/lens_01 --config /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/lens.canine.config --store-root /proj/bgvincentlab/references --raft-references /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01/references --modules-root /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.4/modules --allowed /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/raft_setup/allowed_values.tsv
python3 /proj/bgvincentlab/users/dbortone/raft_assistant_agent/tools/fastq_placement_check.py --sheet projects/lens_01/inputs/metadata/samples.tsv --dir projects/lens_01/inputs/fastqs --dir inputs/fastqs --mounts projects/lens_01/workflow/mounts.config --sha256 /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/clone_fastqs.sha256
singularity --version
```

* **If the checksum line prints `FAILED`:** stop. The Picard lift has changed since 2026-10-17; the run would read content no record names.
* **If the user accepts the frozen copy first,** the checksum line is the same command: the checksum file will by then name the copy.
* **Not run on the host** (RAF-AM01). Run here: the checksum on the same file through the read-only bind, `OK`.

### What stands between here and the first run (2026-10-17, eighteenth list)

This replaces the seventeenth list.

1. **Accept or decline the frozen copy of the Picard lift.** The user; either way the run can go, and declining leaves the table as it is.
2. **Decide whether `blastp` joins the overlay for this run.** The user; one line.
3. **Run part 1 of the launch block above.** The user; I then read the checks if any fails.
4. **Launch.** The user, with the `raft run` line of Part 4. No number from it enters the Hess analysis while the run-provenance blocker (B5) is open.
5. **Accept or refuse the request for the dog STAR index in the store.** The user; it changes nothing for this run if it comes later.

Still open for v0.1.5: whether CTA and self-antigen peptides keep the value 1 by convention, then the cut and the reassembly.

## The launch of the first full run on v0.1.4, in one block (2026-10-17)

A Meta-Agent item of 2026-10-17 (`project-manager-hess`), before other work. The user launches the first full run on the v0.1.4 assembly that exists rather than waiting for a v0.1.5 cut, accepting that the run publishes both clones' prediction tables and no comparison of a mutant peptide's predicted binding with its counterpart's. This section replaces, for that run, the launch block in "The first full run of `lens_01`" and the checks before the launch in "The supplied VCF is the Picard lift". Nothing was launched, no release cut, nothing frozen changed, nothing written into the shared reference store, and the parameter write stays in the user's block.

### What changed from the earlier blocks

* **The Picard lift's lines are folded in:** the checksum line of the Picard lift (`A009`, `picard_lifted.vcf`) and the parameter write that now carries the patient table.
* **The `blastp` line is now in the launch, as a second overlay.** On v0.1.4 both clones' prediction tables are published only if agretopicity's `blastp` tasks are ignored (the overlay's own comment, and the toy test). The user's acceptance of a run that publishes both tables is that outcome, so the launch passes the line, in a file of its own, `lens.canine.blastp_ignore.v0_1_4.config`, beside the first overlay. The first overlay (`lens.canine.ignore_errors.config`) is unchanged, so the v0.1.5 recipe that reads it is too. To launch without it, drop its `-c` from the `raft run` line; the run then ends at the first `blastp` task and may lose one clone's table.
* **Nothing in it depends on v0.1.5.** Every release path is v0.1.4; the parameter file's values are all names the v0.1.4 `main.nf` holds (the assembly check, run here, finds no parameter missing from it; it reports the patient table and `fusion_tool` as not yet applied, which the parameter write applies); the supplied-VCF code is the same on both releases; the profile names no release.

### The block

Run on a Longleaf login node, in tmux or screen so a dropped connection does not end the driver, from any directory (the `cd` line sets it). Two pieces:

* **The checks before the launch, pasted together** (every line above the `# ----` line). Right: the checksum line prints `.../picard_lifted.vcf: OK`; the parameter write and the four links print nothing; `update-mounts` prints at most a line; the assembly check ends `0 failure(s)`; the placement check ends `0 failure(s)` after about a minute, with four `as recorded` lines; `singularity --version` prints an Apptainer version. **If the checksum prints `FAILED` or either check reports a failure, stop** and send me the output.
* **The `raft run` line, typed alone.**

```
source /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.4/env/venv/bin/activate
unset JAVA_HOME NXF_JAVA_HOME NXF_VER
cd /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01
sha256sum -c /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/supplied_vcf.sha256
raft update-parameters --source-config /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/lens.canine.config --dest-project lens_01
ln -s /proj/bgvincentlab/datasets/Hess_LINE1_2026/globus_downloads/rnaseq/NVS163A_Hess/9-15_S2_L001_R1_001.fastq.gz inputs/fastqs/9-15_S2_L001_R1_001.fastq.gz
ln -s /proj/bgvincentlab/datasets/Hess_LINE1_2026/globus_downloads/rnaseq/NVS163A_Hess/9-15_S2_L001_R2_001.fastq.gz inputs/fastqs/9-15_S2_L001_R2_001.fastq.gz
ln -s /proj/bgvincentlab/datasets/Hess_LINE1_2026/globus_downloads/rnaseq/NVS163A_Hess/PN-62_S1_L001_R1_001.fastq.gz inputs/fastqs/PN-62_S1_L001_R1_001.fastq.gz
ln -s /proj/bgvincentlab/datasets/Hess_LINE1_2026/globus_downloads/rnaseq/NVS163A_Hess/PN-62_S1_L001_R2_001.fastq.gz inputs/fastqs/PN-62_S1_L001_R2_001.fastq.gz
raft update-mounts --project-id lens_01 --dir inputs/fastqs
python3 /proj/bgvincentlab/users/dbortone/raft_assistant_agent/tools/check_assembled_project.py --project-dir /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01/projects/lens_01 --config /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/lens.canine.config --store-root /proj/bgvincentlab/references --raft-references /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01/references --modules-root /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.4/modules --allowed /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/raft_setup/allowed_values.tsv
python3 /proj/bgvincentlab/users/dbortone/raft_assistant_agent/tools/fastq_placement_check.py --sheet projects/lens_01/inputs/metadata/samples.tsv --dir projects/lens_01/inputs/fastqs --dir inputs/fastqs --mounts projects/lens_01/workflow/mounts.config --sha256 /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/clone_fastqs.sha256
singularity --version
# ---- end of the checks pasted together. Read their output, then type the next line alone.
raft run --project-id lens_01 --profile longleaf --nf-params='-c /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/lens.canine.ignore_errors.config -c /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/lens.canine.blastp_ignore.v0_1_4.config -c /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/raft_setup/longleaf.profile.config'
```

* **Checked here, not on the host (RAF-AM01):** the run directory through its read-only bind is the v0.1.4 assembly (`.raft.cfg` names the v0.1.4 `modules/`), and its `work/`, `logs/`, `outputs/`, `shared/` and `inputs/fastqs/` are empty; the Picard lift's SHA-256 is the recorded one; the assembly check, with this container's paths for the run directory, reports the two parameters the write applies and nothing else of substance (its three reference-link lines come from reading host links through a container path). The toy run with both overlays given as this line gives them exits 0 with both clones' predictions and two ignored `blastp` tasks (`tests/test_error_strategy_toy.py`, 4 new tests; the suite, 227 tests, passes).
* **Where the result is written:** one MHCflurry table per clone, `/proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01/projects/lens_01/outputs/samples/Hess_DH82_Neoantigen_2026/<patient>/<run>/mhcflurry/Hess_DH82_Neoantigen_2026-<patient>-<run>.mhcflurry.version.csv`, for `9-15/ar-9-15` and `PN62/ar-PN62`; trace and reports in `projects/lens_01/outputs/reports/`; the Nextflow log at `projects/lens_01/logs/.nextflow.log`. A correct end: Nextflow exits 0, with `star_index_virus`, the two `starfusion_mm` and the two `blastp` tasks recorded as failed and ignored, and no report.
* **The cost** (estimated from the resource requests; no canine run has run): 4 to 8 h of wall time; the dog genome index 16 cores and 48 GB for 1 to 2 h, then the two alignments at once, 24 cores and 96 GB each; up to three nodes; about 100 GB of work directory plus 20 to 30 GB for the index in `shared/`; the images pulled once into `imgs/`.
* **If it has to be launched again:** the same line resumes (RAFT passes `-resume`); add `-k`, or RAFT empties `outputs/` first.

### The dog genome index: this run builds it

`shared/` of this run directory is empty, so `star_index` builds the STAR index of ROS_Cfam_1.0 before any alignment starts: one Slurm job of 16 cores and 48 GB for 1 to 2 h, during which the only other tasks are the short input steps and the image pulls. The index is stored in `shared/` and every later run in this run directory reuses it without `-resume` (section "Reusing the dog genome index"); the request for an index in the store would spare later run directories the build, and changes nothing for this run.

### What to watch in the first ten minutes, and the failure that means stop

As in the earlier block, with the variant input's two lines made specific:

* **RAFT prints the Nextflow command first.** Right: `-profile longleaf,raft_scaling` and all three `-c` paths, and no `--max_cpus` or `--max_mem`.
* **A box titled "No Nextflow profile was found": press Ctrl+C at once.** The run would execute on the login node.
* **`executor >  slurm (n)`** in the progress block, and `[warm up] executor > slurm` in `projects/lens_01/logs/.nextflow.log`. `local` in either means stop.
* **In a second window, `squeue -u $USER`** lists `nf-...` jobs in partition `general`.
* **The first tasks:** `check_manifest`, `prepare_fastqs`, two `get_fastqs`, `supplied_som_vars_check_table`, then `star_index`, held for the 1 to 2 h above, and the image pulls. The project's `inputs/fastqs/` then holds four `Hess_DH82_Neoantigen_2026-...` links.
* **The failures that mean stop:**
  * `Unknown configuration profile: 'longleaf'`: a `-c` path is wrong;
  * `No FASTQ files were found for prefix` or `Paired FASTQs are ambiguous`: the placement;
  * `supplied-VCF table refused` or `supplied VCF refused` in the `.command.err` of `supplied_som_vars_check_table`: the patient table or the Picard lift, with the rule named. Both passed here, so this means the file changed after its checksum line or the table was edited;
  * a missing-file error naming `picard_lifted.vcf` in a `supplied_som_vars_` task: the file did not reach the container, which `autoMount` should prevent; send me the task directory;
  * `Failed to pull singularity image`, or an `sbatch` error naming the partition or the account.
* **Expected and not a failure:** `star_index_virus`, the two `starfusion_mm` and, later, the two `blastp` tasks recorded as failed and ignored.
* **The failure that matters later, at prediction:** a `mhcflurry_predict` task that exits 1 with `allele returned empty scores: <allele>` or `allele removed by the dash filter: <allele>` in its `.command.err`.

### What this run will and will not settle

It will show whether clone 9-15's `DLA-88*508:01` and clone PN62's `DLA-88*34:01` reach `mhcflurry_predict` from the sample sheet unchanged and are scored, if a peptide from the Picard lift's 280 variants reaches each clone's predictor, and whether the canine path runs end to end on real data up to prediction; it will not give agretopicity in either definition, viral or fusion results, or a report; and while the run-provenance blocker (B5) is open no number from it enters the Hess analysis, as an input, a claim, a figure or a count, and any later use states that it was not independently reproduced (RAF-U05).

### What stands between here and the first run (2026-10-17, nineteenth list)

This replaces the eighteenth list for the run on v0.1.4.

1. **Run the checks before the launch, in the block above.** The user; I then read any check that fails.
2. **Launch, with the `raft run` line above.** The user.
3. **Accept or decline the frozen copy of the Picard lift.** The user; either way the run can go, and accepting changes the table's two rows and the checksum file, not the block.
4. **Accept or refuse the request for the dog STAR index in the store.** The user; nothing for this run.

Settled and no longer on the list: whether `blastp` joins this run (yes, by the second overlay, as the outcome the user accepted requires). Still open for v0.1.5, whose cut is the user's when he says: whether CTA and self-antigen peptides keep the value 1 by convention, then the cut and the reassembly.

## The first full run lost its index jobs to Nextflow's queue poll, not to memory (2026-10-17)

A Meta-Agent item of 2026-10-17 (`project-manager-hess`), before other work: the first full run on v0.1.4 showed the dog bwa-mem2 index "terminated for an unknown reason" and retried. Read in the run directory through its read-only bind, while it ran; nothing in it was touched. The user stopped that run at 23:19 UTC, relaunched it with the same command at 23:20, and stopped the relaunch with Ctrl+C at 23:32. Times below are UTC; the Nextflow log writes host time, four hours behind.

### Why the first attempt ended

* **Nextflow gave the job up while Slurm was still running it.** The first index attempt (Slurm job 5433477) started at 23:02:58. From 23:05:28 Nextflow's queue poll stopped listing it as running, and at 23:09:58, after its 270 s exit-read timeout with no `.exitcode`, Nextflow declared it lost and submitted the retry (5436870). The log records the poll at that moment as `Current queue status: (empty)`, when the run had at least two other jobs in Slurm (the sequence-dictionary job ran until 23:09:32, the STAR index job had been queued since 23:08:55). The job itself kept running: the user's `squeue` showed it at 7 min 46 s, and its `.command.log` ends `CANCELLED AT 2026-10-17T19:19:59 DUE to SIGNAL Terminated`, the user's stop, with `.exitcode` 143. Nextflow does not cancel a job it gives up, so for ten minutes two index builds ran.
* **The relaunch shows the same, on both long tasks.** The relaunch's bwa-mem2 index (5449248) and STAR index (5449249) started at 23:22:23 and 23:22:28, both dropped out of the poll at about 23:24:55, and both were declared lost at 23:29:23 and 23:29:33, again with an empty queue status, and retried. STAR at 48 GB is ample for this genome, and the first run's STAR job built its suffix array normally for nine minutes before the stop, so this is not a memory kill. Neither of the two has an `.exitcode`, so both were probably still running in Slurm when the relaunch was stopped.
* **The kind of fault:** resource (the scheduler's status as the driver's host sees it), not configuration, input or pipeline. Nextflow's poll is `squeue --noheader -o '%i %t' -t all -p general -u dbortone` (`SlurmExecutor.queueStatusCommand`, Nextflow master, read 2026-10-17; the run uses 26.04.6). It exited 0 with no lines for at least 4.5 min twice in 25 min. A failed `squeue` would have been logged and treated as "still running". Why it answers empty is not known here; `sacct` and `squeue` are not reachable from this container. What would change the answer: an accounting record showing 5433477 or 5449248 ended `OUT_OF_MEMORY` or `TIMEOUT` before the user's stop.
* **Peak memory is not yet known.** It is in the accounting record, which `tools/lens01_bwa_index_check.sh` prints on the host.

### Whether 48 GB is enough for the bwa-mem2 index

No. The bwa-mem2 2.3 README: indexing "Requires 28N GB memory where N is the size of the reference sequence". The dog toplevel FASTA is 2.40 billion bases (its `.pac` is 599,214,575 bytes at four bases a byte; bwa-mem2 prints `ref seq len = 4793716590`, both strands), so 28 x 2.40 = 67 GB. The assembly requests, for label `bwa_mem2_index` (`workflow/nextflow.config` line 1581 of the v0.1.4 assembly, generated by RAFT from the release), 30 GB + 18 GB per attempt: 48 GB on the first. On a retry RAFT's `raft_retry_mem` keeps the previous request unless the previous attempt exited 137 to 140 or 247, so a lost attempt (no exit code) is retried at 48 GB, and only an out-of-memory exit (137) raises it, to 84 GB with 48 cores and 12 h on the third attempt. No attempt so far reached the suffix-array allocation's peak before it was lost or cancelled.

### Whether the DNA alignment branch is needed in this run

* **Nothing in this run reads the bwa-mem2 index.** Its only readers are the bwa-mem2 alignment processes (`alignment.nf` lines 233 to 247 of the assembly), and the sample sheet has no DNA rows: both clones are RNA-Seq, and the somatic variants come from the supplied VCF.
* **What starts it:** `params.lens$alignment$manifest_to_dna_alns$aln_tool = "bwa-mem2"` (`lens.canine.config` line 77). `procd_fqs_to_alns` builds the index whenever the tool name matches `bwa-mem2`, from the reference alone, with or without reads.
* **Leaving it out is not a parameter change on v0.1.4.** With a tool name that matches no branch, the workflow's `alns` output stays the empty string it is initialised to, and `alns_to_dna_procd_alns` receives a string where it expects a channel. That is untested and likely to fail at the first operator. A clean skip needs a guard in the canine LENS (skip DNA alignment when the sheet has no DNA rows), which is a change to the development clone that an inbox item commissions and a release the user cuts.
* **What leaving it out would save:** one job of 16 cores and 48 to 80 GB for 1 to 3 h, and about 15 GB in `shared/`. Nothing in this run's outputs is lost. The index is kept by `storeDir` in `shared/Canis_lupus_familiaris.ROS_Cfam_1.0.dna.toplevel.fa/bwa_mem2_index/`, so once built it is reused by every later run in this run directory, DNA or not.

### What happens when attempts run out

`maxRetries = 3` (`params.raft_retry_max_retries`), so four attempts. `raft_error_strategy` returns `retry` for any non-zero or unknown exit, and the overlays name neither index process, so after the fourth failure Nextflow ends the whole run: it cancels the jobs it still tracks and exits non-zero. Jobs it had already given up are not cancelled. With the poll fault, every task running when the poll goes blank for 4.5 min is lost; at the relaunch's rate that is about 7.5 min per attempt, so the run would have ended about 30 min after launch, leaving up to three abandoned jobs of each index running until their 4 h limit.

### The overlay for the relaunch: `lens.canine.bwa_index_resources.config`

A third `-c` overlay in this repository, read at launch; no release, no change to anything frozen.

* **`executor.exitReadTimeout = '30 min'`**: Nextflow gives up a job only after 30 min unseen, against 270 s. A blank poll shorter than that costs nothing. A job that really vanished without an exit code (a node failure) is retried 30 min late. Slurm's own cancellation and time-limit kills write `.exitcode` (143 here), so they are seen at once.
* **`withName: 'bwa_mem2_index'`: 80 GB, 16 cores, 8 h on every attempt**: the documented 67 GB with about a fifth spare, and twice the label's 4 h, since the suffix array is built single-threaded on 4.8 billion characters. `withName` outranks the label, so RAFT's retry scaling no longer applies to this task.
* **Resources are not in a task's hash**, so `-resume` still reuses every finished task.
* **Tested** by `tests/test_bwa_index_resources_toy.py` under the release's Nextflow 26.04.6, local executor: without the overlay the toy's two attempts request 48 GB/16 cores/4 h and 66 GB/32 cores/8 h; with it, 80 GB/16 cores/8 h both times, and `nextflow config` shows `exitReadTimeout = '30 min'` with no unrecognised-option warning. Not on LENS, not on the host.

### The block

Run on a Longleaf login node, in tmux; the first line opens or re-enters the tmux session `lens01`. Two pieces:

* **The check and the cancellation, pasted together.** The check prints five sections. Section 2: the accounting record of every index job, in particular 5433477 and 5449248; `CANCELLED` with `MaxRSS` below 48 GB confirms the account above, `OUT_OF_MEMORY` would overturn it. Section 3 against section 4: Nextflow's poll against the full listing; if section 3 is empty while section 4 lists jobs, the poll fault is still present. The `scancel` line cancels the two jobs the relaunch gave up (5449248, 5449249); for a job that has already ended it prints `Invalid job id specified` and that is fine. Afterwards `squeue -u $USER` should list no `nf-` job.
* **The `raft run` line, typed alone**, once `squeue` shows no `nf-` job: the launch line of "The launch of the first full run on v0.1.4, in one block" with the new overlay as a third `-c`, before the profile.

```
tmux new -A -s lens01
source /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.4/env/venv/bin/activate
unset JAVA_HOME NXF_JAVA_HOME NXF_VER
cd /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01
bash /proj/bgvincentlab/users/dbortone/raft_assistant_agent/tools/lens01_bwa_index_check.sh
scancel 5449248 5449249
squeue -u $USER
# ---- end of the lines pasted together. Read their output, then type the next line alone.
raft run --project-id lens_01 --profile longleaf --nf-params='-c /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/lens.canine.ignore_errors.config -c /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/lens.canine.blastp_ignore.v0_1_4.config -c /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/lens.canine.bwa_index_resources.config -c /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/raft_setup/longleaf.profile.config'
```

* **Checked here:** the check script with stand-ins for `sacct` and `squeue`, on a fake run and, read-only, on the real run directory, where it finds the seven index jobs both logs name and lists the two task directories without `.exitcode` (`1e/b21ada...`, `fe/0b6287...`). Not yet run on the host (RAF-AM01). The suite, 252 tests, passes.
* **What a right relaunch shows:** RAFT prints the Nextflow command with four `-c` paths; the seven finished tasks show as `CACHED`; `bwa_mem2_index` runs as one job of 16 cores and 80 GB (`grep '^#SBATCH' work/<hash>/.command.run`: `--mem 81920M`, `-t 08:00:00`); `star_index` as one of 16 cores and 48 GB; neither is followed by `Execution is retried`. The bwa-mem2 index is right when `shared/Canis_lupus_familiaris.ROS_Cfam_1.0.dna.toplevel.fa/bwa_mem2_index/` holds `.0123`, `.amb`, `.ann`, `.bwt.2bit.64` and `.pac` beside the FASTA, and the STAR index when `shared/.../star_index/index_files/` holds `SA` and `Genome`.
* **The cost of the two index builds:** bwa-mem2, 16 cores and 80 GB for an estimated 1 to 3 h (no dog build has finished here); STAR, 16 cores and 48 GB, about 20 to 30 min (its suffix array was done at 9 min in the first run). Two nodes at most for this phase; the rest of the run is as in the launch section.
* **The failures that matter:**
  * `terminated for an unknown reason` again, now with `exitStatusReadTimeoutMillis: 1800000` in `.nextflow.log`, for a job `squeue -u $USER` still lists: the poll is blank for more than 30 min. Stop the run (Ctrl+C), cancel what `squeue` lists, and send me the check's output; the cause is then the cluster's, for Research Computing.
  * `.exitcode` 137 in the bwa-mem2 index's task directory, or `oom_kill` in its `.command.log`: 80 GB was not enough. Nextflow retries it at 80 GB, so stop and send me the check's output.

### What is lost by stopping

The index attempts' partial work is not reused: a task that did not finish leaves nothing `-resume` or `storeDir` picks up, so each index starts again from the FASTA (a few minutes of bwa-mem2 packing, nine minutes of STAR suffix array). The seven finished small tasks (FASTA indexes, sequence dictionaries) are reused.

### What stands between here and a finished index (2026-10-17, twentieth list)

1. **Run the check, cancel the two abandoned jobs, and relaunch with the third overlay.** The user.
2. **Whether a guard that skips DNA alignment for an RNA-only sheet goes into the canine LENS.** An inbox item and the user; not needed for this run.

## What a run keeps about itself without the framework's authors, and the capture for `lens_01` (2026-10-18)

Two Meta-Agent items of 2026-10-17 (`project-manager-hess`), both before other work: the restart after the SSH drop, which became "write no restart, correct the provenance setting", and the recipes for keeping what a run records. Read in the run directory through its read-only bind and tested on toy runs under the release's own Nextflow; nothing in the run was touched, stopped or relaunched by me. Times are UTC; the Nextflow log writes host time, four hours behind. Sources: Nextflow 26.04.6, the jar embedded in v0.1.4's `env/venv/bin/nextflow` (its lineage configuration classes, observer and publish code; the 26.04 documentation page for lineage returned 404 on 2026-10-17, so no web page was read); RAFT 1.5.2's `raft run --help` and `raft tool-versions --help` from the same release.

### Read this first

* **The lineage setting the user was given was right, and it took.** The relaunch of 23:38 (run `berserk_snyder`) wrote its lineage store at `projects/lens_01/logs/.lineage/`, a hidden directory, so a plain `ls` does not show it. The first record was written at 23:40:21, 68 s after launch; by 23:48 the store held records for the run and for both index tasks. A check made a minute in came before the first record.
* **The run now executing has no lineage.** The user relaunched at 00:03 (run `disturbed_joliot`) with the index overlay as the third `-c` and without `lineage.config`, so this run writes no lineage records. The `berserk_snyder` store stays on disk.
* **Lineage checksums are not checksums of content.** Nextflow 26.04.6 records each file's checksum as `algorithm: nextflow, mode: standard`, which is built from the file's path, size and modification time. Two files with the same bytes at two paths get two checksums. A content checksum (SHA-256) has to come from the project, which is what the capture script below does for outputs on request.
* **Nothing below needs a release.** The lineage setting is a `-c` file; the capture script is in this repository and only reads the run.
* **The relaunch of 23:38 left two jobs it had given up.** `berserk_snyder` declared the bwa-mem2 index (Slurm 5450481) and the STAR index (5450487) lost at 23:47:54 and 23:48:04, after its 270 s exit-read timeout with `Current queue status: (empty)`, and Nextflow does not cancel a job it gives up. 5450481 was still writing its log at 23:54. `squeue -u $USER` shows whether either is still running.

### 1. The setting that records each file's provenance

* **The entry**, in a file passed as one more `-c` on the `raft run` line (the file the user wrote, `/proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lineage.config`, is correct as it stands):

```
lineage {
  enabled = true
}
```

* **Where the records land:** `./.lineage` of the launch directory (the default, from the option's own description in 26.04.6), and `raft run` launches Nextflow from the project's `logs/`, so `/proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01/projects/lens_01/logs/.lineage/`. `lineage.store.location = '<path>'` puts it elsewhere; it is the only other lineage option in 26.04.6.
* **When it takes effect:** at launch only. Nextflow reads its configuration once, so it cannot be turned on in a run already executing.
* **What it records** (seen in `berserk_snyder`'s store and in the toy `tests/test_lineage_toy.py`):
  * **Per run (`WorkflowRun`):** the parameters, the resolved configuration, and every script file with its checksum. The repository and commit fields are empty, because RAFT runs a `main.nf` in the project, not a git repository. 98 KB for `lens_01`.
  * **Per task that executes in the run (`TaskRun`):** the process name, the script as run, the image file path (for example `.../lens_01/imgs/quay.io-biocontainers-star-2.7.10a--h9ee0642_0.img`), a checksum of the code, and each input with its checksum. 1 to 2 KB each.
  * **Per output file (`FileOutput`):** its path in `work/`, checksum, size and times, and the task that wrote it. A failed task gets a `TaskRun` and no file records.
* **What it does not record:**
  * **A task taken from the cache.** The observer has no hook for it, and the toy confirms it: a resumed run adds no task record. The seven small tasks of `lens_01` (FASTA indexes and sequence dictionaries) finished before lineage was first on, so they will have no record unless they run again.
  * **The published copy.** The record names the file in `work/`, not the link in `outputs/`.
  * **A content checksum,** as above. `process.cache = 'deep'` does not change the lineage checksum (toy).
* **How to read it back:** only with Nextflow, and only when given the configuration: `nextflow -c lineage.config lineage list` lists the runs, `nextflow -c lineage.config lineage view lid://<id>` prints a record, run from the directory that holds `.lineage/`. Without `-c` it answers `lineage store not loaded`. The records are JSON files (`.data.json`), so any JSON reader can read them; nothing outside Nextflow can recompute their checksums.
* **What it costs:** disk, about 100 KB per run plus 1 to 3 KB per task executed, a few MB for a full LENS run (estimated from the 487 KB `berserk_snyder` wrote for two tasks). Run time: the checksum reads file metadata, not file content, so it adds no reading of data; not measured on a LENS run. Publishing is unchanged.

### 2. What is written and thrown away, and the capture script that keeps it

`tools/capture_run_provenance.sh` reads a RAFT project and writes one new directory, `<raft root>/provenance/<project>/<run name>-<UTC time>/`, never into the project. It names the run on the last line of `logs/.nextflow/history`.

* **Module commits** (`modules.tsv`): each clone in `workflow/modules/` with its `HEAD`, its `origin` and its count of uncommitted files. For `lens_01`, 95 modules, each with its origin in `.../workflows/versions/v0.1.4/modules/`, none with uncommitted files.
* **Nextflow and Java versions** (`nextflow_versions.tsv`, `nextflow_logs/`): the header of each `logs/.nextflow.log*` gives `N E X T F L O W ~ version 26.04.6` (line 2) and `Runtime: Groovy 4.0.31 on OpenJDK 64-Bit Server VM 21.0.12.1+1-LTS`. Each `nextflow run` started in `logs/` (so each `raft run`) renames the log to `.nextflow.log.1` and onward and keeps nine old copies, so a run's log is deleted by the tenth run after it. `nextflow log` and `nextflow lineage` do not rotate it (toy, 26.04.6). The script copies every copy and reads the versions from each.
* **The per-run and per-task records** (`records/`): `logs/.nextflow/` (history and task database), the trace, report, timeline and DAG files, `logs/.lineage` as `lineage.tar`, and `.raft/` (`run_state.json`, `auto.raft`, `raft_version`).
* **The configuration** (`config/`, `config.sha256`): each `-c` file the current log's command line names, and the assembled `workflow/nextflow.config` and `main.nf`, copied and with their SHA-256.
* **The images** (`images_used.sha256`, `images_on_disk.tsv`): the SHA-256 of each image file a task wrapper (`work/*/*/.command.run`) names, and the size and time of every file in `imgs/`.
  * **What that is evidence of:** the exact bytes each task ran, under a file name that carries the registry tag (`quay.io-biocontainers-star-2.7.10a--h9ee0642_0.img`).
  * **What it is not:** the registry digest (Apptainer converted the image to a local file, which hashes differently), and anything about the source commit the image was built from.
  * **Images arrive as the run reaches each tool:** 7 files (1.1 GB) are on disk now, of the 92 images the v0.1.4 assembly's configuration names (not every arm runs here), so the capture has to run again after the run ends.
* **The inputs** (`inputs_links.tsv`): where each link in `references/` and `inputs/` resolves. The reference builds' own `BUILD.yaml` hold their SHA-256, and `projects/Hess_DH82_Neoantigen_2026/clone_fastqs.sha256` and `supplied_vcf.sha256` hold the reads' and the supplied VCF's.
* **The outputs, with `--outputs` only** (`outputs.tsv`): each file under `outputs/`, whether it is a link into `work/`, its target, and the SHA-256 of its content.
* **A manifest** (`SHA256SUMS`) of everything the capture wrote.
* **Checked here:** `tests/test_capture_run_provenance.py` on a fake run (11 tests, including that the project is unchanged afterwards, which caught `git status` rewriting a clone's index); and read-only on `lens_01` itself, into scratch: 34 s, 13 MB, 95 modules, 3 logs, 4 images named. Paths that exist only on the host showed as `unreadable` here. Not yet run on the host (RAF-AM01).

**Now, during the run, on a Longleaf login node, from any directory.** It takes about a minute and prints `capture_run_provenance: wrote /proj/.../raft/lens_01/provenance/lens_01/disturbed_joliot-<time>` and a count line ending `lineage absent`, which is right for this run:

```
bash /proj/bgvincentlab/users/dbortone/raft_assistant_agent/tools/capture_run_provenance.sh /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01 lens_01
```

**After the run ends, before any other `raft run`, in tmux**, because it reads every published output once, BAMs among them (minutes per 10 GB):

```
tmux new -A -s capture
bash /proj/bgvincentlab/users/dbortone/raft_assistant_agent/tools/capture_run_provenance.sh /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01 lens_01 --outputs
```

Costs: the capture without `--outputs` is about 13 MB and a minute, growing with the images (hashing reads each image once; a few GB when all are pulled). With `--outputs`, the time to read the outputs once and a few hundred bytes per output file.

### 3. The two ways a run loses what it produced

* **`raft run` deletes `outputs/` at the start of every run.** The flag that keeps it is `-k` (`--keep-previous-outputs`, "Do not remove previous run's outputs before running"). For the run executing now nothing needs doing until it ends: `outputs/` does not exist yet. After it ends, any later `raft run` on `lens_01` needs `-k`, or the outputs kept first as below.
* **Outputs are published as symbolic links into `work/`.** 217 of the 219 `publishDir` lines in v0.1.4's modules set no `mode`, and Nextflow's default is `symlink`; the toy's published file is a link too. Cleaning `work/` (by `raft clean`, or by hand) leaves `outputs/` dangling, and the lineage file records name the `work/` paths.
  * **Kept without a release, at no disk cost:** a tree of hard links to the link targets, which survives the removal of `work/` (toy, 2026-10-18). It needs `outputs/` and `work/` on one file system, which they are (both under `/proj/bgvincentlab`); otherwise `cp` stops with `Invalid cross-device link`, and `cp -rL` (a full copy, costing the outputs' size) is the fallback. On the host, after the run ends:

```
cp -rlL /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01/projects/lens_01/outputs /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01/outputs.disturbed_joliot
```

  * **Publishing real files needs a release.** Nextflow 26.04.6 has no setting for the default `publishDir` mode (its publish code reads only `NXF_PUBLISH_FAIL_ON_ERROR` from the environment), and a configuration override would have to restate the path of each of the 217 lines. The change belongs in the canine LENS modules (`mode: 'link'` costs no disk on one file system; `'copy'` costs the outputs' size), which is a development-clone change an inbox item commissions and a release the user cuts.

### 4. What is left for the framework's authors

A paragraph the user can send, as a user of RAFT and LENS:

> We run LENS through RAFT 1.5.2 and keep each run as source data, with a record of every module commit, every parameter, every input checksum and every container. Everything but one thing we can now keep ourselves: the source commit each LENS container image was built from (for example `spvensko/lenstools:1.9.2`). The tag names a release but not a commit, and nothing in the images, their configuration or RAFT records which source the image was built from, so we cannot show that the code inside an image is the code we read. Could the images carry it, for example as an OCI label (`org.opencontainers.image.revision`) or a file inside the image, and could the configuration name each image by digest as well as by tag? Either would let a user tie each task to the exact source that ran.

### What stands between here and a run whose provenance is complete (2026-10-18, twenty-first list)

1. **Run the capture now, and again with `--outputs` after the run ends.** The user.
2. **Pass `lineage.config` as one more `-c` on the next launch,** if per-file records are wanted for it. The user.
3. **Send the paragraph on image source commits.** The user.
4. **Whether the canine LENS publishes real files.** An inbox item and the user; needs a release.

## The Basenji proteome and the four-dog self-filter proteome (2026-10-18)

A Meta-Agent item of 2026-10-17 (raised by the Hess project manager), when convenient: the user put the Basenji proteome into this cohort's self-filter on 2026-10-17 and accepted the rerun. Two new builds in the reference store; nothing the live run reads was changed, and the three-dog file stays where it is.

### What was imported and built

| build | file | proteins | SHA-256 |
|---|---|---|---|
| `canis_lupus_familiaris/Basenji_breed-1.1/proteome/ensembl-116/` | `Canis_lupus_familiarisbasenji.Basenji_breed-1.1.pep.all.fa.gz` (9,668,522 bytes) | 42,651 | `a2eb373b2c99b8440d8458bd02d49acc81ecae997d5e31f56a1f25ef35735e54` |
| `canis_lupus_familiaris/ROS_Cfam_1.0/proteome/ensembl-116-107-1/` | `Canis_lupus_familiaris.self_filter.ROS_Cfam_1.0-107.UU_Cfam_GSD_1.0-116.Dog10K_Boxer_Tasha-116.Basenji_breed-1.1-116.pep.gencode_headers.fa` (78,805,880 bytes) | 96,987 | `36d438b922a0129d7a97bac07602e6bc87f13b8da83cc998bc366eeebcd660ab` |

* **The four-dog file's records by set:** ROS_Cfam_1.0 Ensembl 107, all 43,525; German Shepherd, 19,955 of 45,108; boxer Tasha, 11,101 of 41,817; Basenji, 22,406 of 42,651. A later set's protein is dropped when its sequence is already in an earlier set, so the filter removes exactly what the four sets together would.
* **Each build has its `BUILD.yaml` and `README.md`;** every checksum in both, the four parents' included, was verified after the copy into the store, and `/references/index.tsv` was regenerated (19 builds; `build_index.py --check` passes).

### Decisions taken here, and why

* **Basenji_breed-1.1 (GCA_004886185.1), Ensembl release 116.** It is the only Basenji assembly Ensembl annotates; 116 is the newest release (117 does not exist on 2026-10-18) and the one the German Shepherd and boxer Tasha sets came from. Only `pep.all` was fetched, as for the other sets.
* **The four-dog file is a build of its own, under `proteome`, not a new canine LENS bundle.** The three-dog file lives inside the bundle build `lens_bundle/ensembl-116-107-1`, and a build never changes, so a fourth set needs a new directory. A new bundle version would copy the bundle's 935 MB to change one file. A `proteome` build named by its parent releases and a lab counter (`ensembl-116-107-1`, as the store's convention for an assembled build has it, D-182) holds only the new file, under a kind the store already has. If the user would rather the rerun read every reference from one bundle, a bundle version 2 holding this same file is the alternative; the file and its checksum would not change.
* **Basenji is the fourth set, after the other three.** So the first 58,750,983 bytes of the four-dog file are the three-dog file exactly, and a reader comparing two results can see that the four-dog filter only adds proteins.

### Byte-reproducible from the four sets

* **The same commands gave the same SHA-256 three times** on 2026-10-18 (twice from the staged download, once from the store copies), in the agent image with mawk 1.3.4.
* **The same commands on the first three sets reproduce the three-dog file byte for byte** (`978ccf3c...`), which the user built on the host with the host's awk, so the build does not depend on which awk runs it.
* **The commands are in the build's `BUILD.yaml`;** they use `rewrite_pep_headers.awk` and `combine_proteomes.awk` in `projects/Hess_DH82_Neoantigen_2026/lens_bundle/`, unchanged since the three-dog build, with their SHA-256 recorded.

### What the rerun needs, not done here

* **`pep_ref` of the mutant-peptide filter has to name the new file,** where `lens.canine.config` line 430 names the three-dog file today, and the run's `references/` needs a link to the new build. That changes the configuration of a run, which the item kept off limits while the live run executes; it belongs to the rerun the manager schedules.

## The `lens_01` restart: the run stopped on its own at `bcftools_view`, not at the driver's limit (2026-10-18)

A Meta-Agent item of 2026-10-18 (`project-manager-Hess_DH82_Neoantigen_2026`), before other work: the driver of the first full run timed out; read how far the run got and write the restart block. Read in the run directory through its read-only bind (`logs/.nextflow.log` and `.nextflow.log.1`, `logs/.nextflow/history`, the trace files, the task directories); nothing in it was touched and nothing was launched. Times are UTC; the Nextflow log and Slurm write host time (EDT), four hours behind. Toolchain reached here: `raft` 1.5.2 (commit `f006cdb`) and `nextflow` 26.04.6 build 12646, both from the v0.1.4 release.

### Read this first

* **There were two launches, and the second one ended the run.** `disturbed_joliot` (00:03) stopped writing its log at 00:14:02 with no shutdown and no end line in `history`: killed without warning; the record cannot say by what. `extravagant_einstein` was launched at 00:46, with `lineage.config` already as a sixth `-c`; it is the run the user saw at 01:15.
* **`extravagant_einstein` ended by itself at 01:40:43, 54 min in, on a pipeline fault.** `bcftools_view` for clone 9-15 exited 1 on all four attempts, Nextflow aborted the run (`Session aborted`, `Execution complete -- Goodbye`) and `history` records it as `ERR`.
* **The driver's 8 h limit ended an idle shell, not the run.** Slurm job 5464714 is numbered between the run's own jobs of 00:04 (5455538) and 01:13 (5467899), so it is very likely the allocation that hosted the 00:46 launch (an inference from job numbers; the block's second `sacct` line confirms or refutes it); Nextflow had then exited about 6 h 20 min before the limit. The 15.0 GB peak was reached during the 54 min, close to the 16 GB allocation (see "The driver's allocation").
* **A plain resume would fail again at the same task**, about 30 to 60 min in, for both clones. One more `-c` overlay lets the run pass it without losing anything it could produce.

### How far the run got

* **Finished and kept for `-resume`** (60 tasks in `trace-20261017-74806232.txt`, plus the 7 cached index tasks): the dog genome STAR index and bwa-mem2 index (both in `shared/`, taken as stored; the bwa-mem2 job 5455538 of the 00:03 launch ran on after its driver died and exited 0 at 00:20 after 16 min); `check_manifest`, `prepare_fastqs`, four `get_fastqs`, both clones' `user_provided_alleles_to_std_mhc_alleles`, `supplied_som_vars_check_table`, both `supplied_som_vars_to_tumor_vcf` and their header-only germline VCFs, both `fastp` (5 min and 4 min 24 s), `gffread_make_tx_fa`, `lenstools_make_tx_table`, `sequenza_gc_wiggle_process`, the annotation of 9-15's supplied VCF and the indexes after it.
* **Running at the abort, and ended:** both `star_map` (Slurm 5470150 and 5470197, cancelled by Nextflow at 01:40:36 in their first mapping pass, exit 143) and both `snpeff_ann` (5470400 and 5470401, exit 0, but not recorded by Nextflow, so they run again).
* **Expected failures, ignored by the overlays:** both `star_index_virus` (exit 104, once each).
* **The failure on its own account:** `bcftools_view (Hess_DH82_Neoantigen_2026/9-15/ar-9-15)`, Slurm 5470663, 5470680, 5470731 and 5470745, exit 1 each; last task directory `work/29/62bd4a8d1d32b2d6a567aa88e6d4e5`. PN62's never started.
* **Nothing is left to cancel.** Every job either log names has an exit code, and the user's `squeue` lists nothing.

### Why `bcftools_view` fails, and why ignoring it costs nothing

* **The kind of fault: pipeline.** `bcftools_view` (`modules/bcftools/bcftools.nf`, line 742 of the assembly) takes the tumour run from the run name with ``tumor_run=`echo ${run} | sed 's/\+/\n/g' | grep ^ad-` ``: it expects a tumour DNA run. With supplied variants the run is the clone's RNA run (`ar-9-15`), `grep` matches nothing and exits 1, and under `bash -ue` the script stops there; `.command.err` holds only Apptainer's notices, no bcftools message. It would fail past that line too: the supplied VCF's sample column is `9-15`, not `Hess_DH82_Neoantigen_2026-9-15-<run>`.
* **Why the canine path reaches it:** `lens.nf` routes the supplied, annotated VCFs into `germ_and_som_vars_to_tumor_vars` as it would called variants, and both of that workflow's merge branches (`bcftools`, `jacquard_merge`) call `bcftools_view`. No parameter avoids it.
* **Its output is empty on this path anyway.** The merge joins somatic with germline VCFs through `join_run` (`subjoin.nf`), an inner join (`combine`), and the germline side is empty because no run is a DNA normal (`-nd-`). So `tumor_vars` is empty whether `bcftools_view` works or not.
* **Nothing the run needs reads `tumor_vars`.** The neoantigen arm reads the supplied tumour VCF and the header-only germline VCF directly (`lens.nf`, the block after "Canine requirement 13: with supplied variants"); `alns_to_rna_procd_alns` reads it only for `abra2_rna`, and `indel_realign_tool` is empty (`lens.canine.config` line 113); `alns_to_cnas` reads DNA alignments, of which there are none; `selfs_to_neos` takes a gene with no tumour VCF by its reference path, as it would with the empty `tumor_vars` of a working `bcftools_view`.
* **What would change this account:** a bcftools error in a `bcftools_view` task's `.command.err`, or a task reading `tumor_vars` that I have missed starting no task in the restart where it should.

### The fourth overlay: `lens.canine.bcftools_view_ignore.v0_1_4.config`

* **One line:** `withName: 'bcftools_view' { errorStrategy = 'ignore' }`. Each `bcftools_view` task runs once, is recorded as failed and ignored, and what reads its output starts no task. `bcftools_view` is one process in the assembly, called only by the tumour-variant merge. `errorStrategy` is not in a task's hash, so `-resume` keeps every finished task.
* **Tested:** `tests/test_bcftools_view_ignore_toy.py` (9 tests) on `tests/nextflow_toys/bcftools_view_ignore/`, a toy with the assembly's script line, the inner join and RAFT's retry strategy, under the release's Nextflow, local executor. Without the overlay the toy's `bcftools_view` fails four times at the `grep` line and ends the run; with it, it fails once per clone, both clones reach prediction from the supplied VCF, and a resume with the overlay added keeps the finished tasks. `nextflow config` on the real assembly with all six `-c` files and `-profile longleaf,raft_scaling` exits 0 and shows the four `withName` selectors, `exitReadTimeout = '30 min'` and `lineage.enabled = true`. Not on LENS and not on the host (RAF-AM01).
* **The fix that removes it** is a guard in the canine LENS that skips `germ_and_som_vars_to_tumor_vars` when variants are supplied: a development-clone change an inbox item commissions and a release the user cuts. Not for this run, which stays on v0.1.4.

### The driver's allocation

* **Partition `general`, 1 day, 8 cores, 32 GB, Java heap 24 GB.**
  * **Time:** what is left is both `star_map` (24 cores, 96 GB each), the RNA steps after them and prediction, plus the images not yet pulled; estimated 3 to 8 h, not measured. A limit far above that means the limit never decides the run's end; an unused allocation costs only its queue priority, and `exit` releases it. **What each partition allows was not read here** (Slurm is not reachable from this container). As I recall Research Computing's published limits, unchecked: `interact` 8 h, which fits the 8 h allocation and `run_raft.sh`'s `srun -p interact -t 8:00:00`; `general` 11 days. The block's `sinfo` line prints both before the allocation is asked for.
  * **Cores:** Apptainer converts each image on the driver's node, inside its allocation. On 2 cores the 00:46 launch spent 25 min on `raft_generic:3.12`, 39 min on `cloud-sdk-ps` and 20 min on `lenstools:1.9.2`, two at a time, with the tasks waiting. 14 images are on disk; MHCflurry's (2.0 GB compressed) is among those still to come.
  * **Memory:** the 15.0 GB peak on a 12 GB heap was about 3 GB above the heap, which fits Java's own overhead plus an image conversion running in the same allocation. 24 GB of heap plus that overhead fits 32 GB.
* **The heap is set by `NXF_OPTS`,** which the `nextflow` launcher reads; RAFT 1.5.2 does not set it.

### Why `sacct` showed no task jobs

`sacct -S` reads its time in the cluster's local time (EDT). `-S 2026-10-18T00:00` is 04:00 UTC, and every task job of the run had ended by 01:40 UTC (21:40 EDT on 2026-10-17); the driver appears because it ran until its limit. Slurm's own line in `star_map`'s log, `CANCELLED AT 2026-10-17T21:40:36`, is the cancellation Nextflow logged at 01:40:36 UTC. The jobs are named `nf-<process path>` (for example `nf-manifest_to_lens_germ_and_som_vars_to_tumor_vars_bcftools_view_(Hess_DH82_Neoantigen_2026_9-15_ar-9-15)`), so no name filter hides them. The block's `sacct` lines show them.

### The block

Run on a Longleaf login node; the first line opens or re-enters the tmux session `lens01`. Three pieces:

* **The checks, the capture and the allocation, pasted together.** Right: `squeue` lists no `nf-` job; `sinfo` prints `general` with a time limit of at least `1-00:00:00`; the first `sacct` prints about 70 (the 00:46 launch submitted 70 jobs), the second shows job 5464714 starting about 20:45 on 2026-10-17 and ending `TIMEOUT` about 04:45; the capture prints `capture_run_provenance: wrote .../provenance/lens_01/extravagant_einstein-<time>` and `run extravagant_einstein, status ERR` (tried here into scratch: 17 MB, 14 images, 6 `-c` files, lineage kept); `srun` gives a prompt on a compute node. If `squeue` lists `nf-` jobs, cancel them with `scancel` before going on. If `srun` answers `Requested time limit is invalid`, use `-t` at the limit `sinfo` printed.
* **The environment, pasted together at the compute node's prompt.** Prints nothing.
* **The `raft run` line, typed alone.** When Nextflow has exited and you have read its last lines, `exit` releases the allocation.

```
tmux new -A -s lens01
squeue -u $USER
sinfo -p general,interact -o '%P %l %c %m'
sacct -u $USER -S 2026-10-17T20:46 -E 2026-10-17T21:41 -X -o JobName%80 | grep -c nf-
sacct -j 5464714 -X -o JobID,JobName,Partition,Start,End,Elapsed,State
bash /proj/bgvincentlab/users/dbortone/raft_assistant_agent/tools/capture_run_provenance.sh /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01 lens_01
srun --pty -p general -t 1-00:00:00 --cpus-per-task=8 --mem=32g --job-name=lens01_driver bash
# ---- end of the login-node lines. At the compute node's prompt, paste the next four together.
source /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.4/env/venv/bin/activate
unset JAVA_HOME NXF_JAVA_HOME NXF_VER
export NXF_OPTS='-Xms1g -Xmx24g'
cd /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01
# ---- then type the next line alone.
raft run --project-id lens_01 --profile longleaf -k --nf-params='-c /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/lens.canine.ignore_errors.config -c /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/lens.canine.blastp_ignore.v0_1_4.config -c /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/lens.canine.bwa_index_resources.config -c /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/lens.canine.bcftools_view_ignore.v0_1_4.config -c /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/raft_setup/longleaf.profile.config -c /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lineage.config'
```

* **What it keeps from the 00:03 and 00:46 launches:** the three overlays, the profile, `-resume` (RAFT passes it), and `lineage.config`, which the 00:46 launch already carried. **What it adds:** the fourth overlay and `-k`, so RAFT keeps `outputs/` (it holds the links the 00:46 launch published).
* **The capture runs before the restart** because it names the run on the last line of `logs/.nextflow/history`, which the restart replaces. It does not need `--outputs` now: the outputs are partial and stay in place.

### What a correct start looks like, and the failures that mean stop

* **RAFT prints the Nextflow command first:** `-profile longleaf,raft_scaling`, `-resume`, and all six `-c` paths.
* **Within a minute, in `projects/lens_01/logs/.nextflow.log`:** ``Config settings `withName:bcftools_view` matches process manifest_to_lens:germ_and_som_vars_to_tumor_vars:bcftools_view``, and `[warm up] executor > slurm`.
* **Within a few minutes:** `[skipping] Stored process` for `star_index` and `bwa_mem2_index`; `Cached process` for `fastp`, `supplied_som_vars_to_tumor_vcf` and the rest of the 67 finished tasks; `star_map` submitted for both clones (its image is on disk), and `squeue -u $USER` lists `nf-` jobs in `general`.
* **Expected and not a failure:** `bcftools_view` for each clone `terminated with an error exit status (1) -- Error is ignored`, once each; later `starfusion_mm` and `blastp`, also ignored.
* **Stop (Ctrl+C) and send me the log if:**
  * `bcftools_view` shows `Execution is retried`: the fourth overlay did not take;
  * `fastp` or `supplied_som_vars_to_tumor_vcf` is `Submitted` rather than `Cached`: the cache was not found, and the run is starting again from the reads (not wrong, but an hour lost and a sign that something changed);
  * `Unknown configuration profile: 'longleaf'`, or a `-c` file not found;
  * `terminated for an unknown reason` for a job `squeue` still lists: the blank queue poll again, beyond 30 min.
* **A correct end** is as in "The launch of the first full run on v0.1.4, in one block": Nextflow exits 0; one MHCflurry table per clone under `projects/lens_01/outputs/samples/Hess_DH82_Neoantigen_2026/<patient>/<run>/mhcflurry/`; `star_index_virus`, the two `starfusion_mm`, the two `blastp` and the two `bcftools_view` recorded as failed and ignored; no report. Then `exit` the allocation, and run the capture with `--outputs` and the hard-link copy of `outputs/` from "What a run keeps about itself without the framework's authors".
* **The failure that matters later, at prediction:** a `mhcflurry_predict` task that exits 1 with `allele returned empty scores: <allele>` or `allele removed by the dash filter: <allele>`.

### Cost

The driver: 8 cores and 32 GB on one node for the length of the run (estimated 3 to 8 h), released by `exit`. The tasks: the two `star_map` jobs at once, 24 cores and 96 GB each, then small jobs; up to three nodes. Disk: the work directory grows by the alignments (tens of GB); the images still to pull, a few GB in `imgs/`.

### What stands between here and a finished run (2026-10-18, twenty-second list)

1. **Run the block.** The user.
2. **Whether the canine LENS skips the tumour-variant merge when variants are supplied.** An inbox item and the user; for a release after v0.1.4.

## The `lens_01` restart of 2026-10-19 started correctly and is mapping both clones (2026-10-19)

A Meta-Agent item of 2026-10-19 (`project-manager-Hess_DH82_Neoantigen_2026`), before other work: the user restarted `lens_01` with the block of the previous section; read how the restart is going. Read through the run directory's read-only bind (`/project/raft/lens_01/`, the host's `/proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01/`): `logs/.nextflow.log`, `logs/.nextflow/history`, `logs/trace-20261019-34200475.txt`, `logs/.lineage/` and the task directories. Nothing in it was touched; nothing was started or cancelled. Times are UTC; the Nextflow log writes EDT, four hours behind. Last read at 13:39:51 UTC. Toolchain reached here: `raft` 1.5.2 (commit `f006cdb`) and `nextflow` 26.04.6 build 12646, both from the v0.1.4 release.

### Read this first

* **The restart (run `silly_kirch`) started correctly on every sign the block named.** Launched 13:29:49, session id unchanged (`bc8339cc...`), so `-resume` found the cache.
* **The driver has 8 cores.** The log's header reads `CPUs: 8` on node `c151401`. Its memory line (`1006.9 GB`) is the node's, not the allocation's, so the log cannot confirm the 32 GB.
* **Both `star_map` tasks are running; nothing has failed on its own account.** Clone 9-15's was submitted at 13:30:36 and clone PN62's at 13:38:54.
* **PN62's `star_map` waited 8 min behind an image conversion, which is not a fault.** It went in 5 s after the STAR-Fusion image finished converting (13:30:31 to 13:38:49). Nextflow converts an image inside the thread that creates the task, so a conversion can hold back an unrelated task created after it on the same thread. The images still to come (MHCflurry's among them) can delay the run the same way.
* **Lineage records are being written.** A `WorkflowRun` record named `silly_kirch` and, by 13:37, 23 `TaskRun` records, one for each task that executed.

### The signs the block named, against the record

| sign | record | result |
|---|---|---|
| all six `-c` files found, profile resolved | log lines 11 to 25: six `User config file` and `Parsing config file` lines, `Applying config profile: longleaf,raft_scaling`, `Available config profiles: [raft_scaling, longleaf]`; no `Unknown configuration profile`, no missing file | right |
| `withName:bcftools_view` matches the process | log line 331, 13:30:21 | right |
| `bcftools_view` ignored once, not retried | 9-15 at 13:31:13 and PN62 at 13:36:34, exit 1, `Error is ignored`, once each; `retried` appears nowhere in the log | right |
| both genome indexes taken as stored | `[skipping] Stored process` for `star_index` and `bwa_mem2_index`, 13:30:30 | right |
| finished tasks cached, `fastp` and `supplied_som_vars_to_tumor_vcf` not submitted again | 69 `CACHED` in the trace, both `fastp` and both `supplied_som_vars_to_tumor_vcf` among them; neither appears as `Submitted` | right |
| `star_map` submitted for both clones | 9-15: Slurm 5674249, 13:30:36; PN62: 13:38:54 | right, PN62's 8 min late (see above) |
| no `terminated for an unknown reason` | none | right |

### How far it has got, at 13:39:51

* **Finished since the restart (19 tasks):** the `snpsift` SNV and indel filters for both clones; PN62's `htslib_bgzip_isec`, `extract_variant_annotations` and `bcftools_index_somatic` (which the 00:46 launch on 2026-10-18 never reached); the eight `file_combiner` joins of the tumour VCFs; and `lenstools_make_variant_specific_vcfs`, SNV and indel, for both clones.
* **Failed and ignored, all expected (6 tasks):** both `star_index_virus` (exit 104), both `bcftools_view` (exit 1), both `starfusion_mm` (exit 2).
* **Running:** both `star_map`. 9-15's STAR loaded the genome from 13:34 and began its first mapping pass at 13:38:39, 90.2% uniquely mapped in its first progress line. Each clone has about 50 million read pairs after `fastp` (100,450,980 and 106,818,484 reads), and the command runs two passes (`--twopassMode Basic`) with a coordinate-sorted BAM.
* **Failed on its own account:** none.

### What is left, and the time it needs

* **Left:** both `star_map` (two passes each); the sort and the RNA steps after it; the steps from the alignments to the peptide lists; the pull of each image not yet on disk (14 of them were on disk before the restart; STAR-Fusion and SnpSift have been added since); prediction with MHCflurry; `blastp`, which the overlay ignores.
* **Estimate: 2 to 6 h from 13:40, so finished by about 16:00 to 20:00 UTC.** This is not measured. STAR on 26 threads is commonly 10 to 20 min per pass for 50 million pairs, plus the sort, so about 30 to 90 min for each clone in parallel; the rest is the 3 to 8 h estimate of the previous section less the work now cached. The driver's 1-day limit ends at about 13:29 UTC on 2026-10-20, far beyond it.
* **What would change the estimate:** STAR's own `Log.progress.out` in each `star_map` task directory (`work/b9/23169af1fc7c2fc03f472957f0718b/` for 9-15, `work/99/f232ae0dc7a293e258befabe0fb3f4/` for PN62) prints reads per hour once mapping is under way.

### The files that show the run finished and published both clones' predictions

* **`projects/lens_01/logs/.nextflow/history`:** the `silly_kirch` line gains a duration and `OK` (the 00:46 launch's reads `ERR`).
* **`projects/lens_01/logs/.nextflow.log`:** ends with `Execution complete -- Goodbye`, with no `Session aborted` before it.
* **The two prediction tables:** `projects/lens_01/outputs/samples/Hess_DH82_Neoantigen_2026/9-15/ar-9-15/mhcflurry/` and `.../PN62/ar-PN62/mhcflurry/`, one MHCflurry table in each, published by `mhcflurry_predict`.
* **The ignored failures at the end:** `star_index_virus`, the two `starfusion_mm`, the two `bcftools_view`, and the two `blastp`, each recorded once as failed and ignored.
* **Then, as before:** `exit` the allocation; run the capture with `--outputs` and make the hard-link copy of `outputs/` (section "What a run keeps about itself without the framework's authors"). The hard-link copy's target directory should be named after this run, `outputs.silly_kirch`.

### What means stop

As in the previous section's list, unchanged: `Execution is retried` on `bcftools_view`; `terminated for an unknown reason` for a job `squeue` still lists; and, at prediction, a `mhcflurry_predict` task exiting 1 with `allele returned empty scores` or `allele removed by the dash filter`. A wait of several minutes with no new submissions while a `Pulling Singularity image` line has no matching `pull complete` line is image conversion, not a stall.

### What stands between here and a finished run (2026-10-19, twenty-third list)

1. **Let the run finish; nothing to run now.** The user.
2. **After it ends: `exit`, the capture with `--outputs`, the hard-link copy of `outputs/`.** The user.
3. **Whether the canine LENS skips the tumour-variant merge when variants are supplied.** An inbox item and the user; for a release after v0.1.4.

## Every major stage of the canine LENS run, in plain words, for the schedule (2026-10-19)

A Meta-Agent item of 2026-10-19 (`project-manager-Hess_DH82_Neoantigen_2026`), when convenient: map every major stage of `lens_01` for the schedule's chart. Read in the v0.1.4 release (lens `c8e92c6`, `lens.nf`, 1811 lines) and in the `lens_01` assembly's modules (`alignment`, `neos`, `immuno`, `viral`, `onco`), its `main.nf` for the values the canine configuration does not set, the four overlays, and the restart's trace (`logs/trace-20261019-34200475.txt`, read at 13:45 UTC). Nothing was run, started or changed; the schedule was read, not edited.

### Read this first

* **38 stages, grouped as `lens.nf` groups its calls; 17 do their work on this run, and the ERV arm starts and stops.** The others run on empty input, are switched off, are human-only, or fail on a `NO_CANINE_BUILD` marker and are ignored by an overlay.
* **On v0.1.4 the run ends at agretopicity.** Its `blastp` fails on the marker and the second overlay ignores it, so no stage after it starts a task: no report annotation, report, IGV evidence, review or funnels. The run's product is the two MHCflurry tables.
* **Eight stages that run or matter are on none of the nine schedule rows:** the sample-sheet intake, the supplied-variant intake, the variant-effect annotation, transcript quantification, tumour purity, copy number, the self-peptide filter and agretopicity.
* **Eight of the nine rows need a change; only read support is right as written.** Listed after the table.

### The stages, in the order the run reaches them

| # | Stage (subworkflow; plain name) | What it does | On this run | Waits on | Schedule row |
|---|---|---|---|---|---|
| 1 | `parse_immuno_manifest`, `manifest_to_raw_fqs`; sample sheet intake | Checks the sample sheet and links each run's FASTQ pair into the work area. | Runs: two RNA-Seq rows, clones 9-15 and PN62. | nothing | none |
| 2 | `supplied_som_vars_to_vcfs`; supplied variant intake | Canine stage. Reads the table naming one VCF per clone (the Picard lift of the candidate variants), checks it, and writes a tumour VCF with the clone as its sample (genotype 0/1, unphased) and a germline VCF with a header and no records. | Runs: variants are supplied, not called. Done for both clones. | 1 | none |
| 3 | `vcfs_to_annotd_snv_indel_filtd_vcfs`; variant effect annotation | snpEff gives each variant its effect on dog transcripts (Ensembl 107 database); SnpSift keeps missense SNVs and in-frame or frameshift indels, in separate VCFs. | Runs. Done for both clones. | 2 | none |
| 4 | `procd_fqs_to_rna_mhc_alleles`, `procd_fqs_to_dna_mhc_alleles`; allele typing from reads | Would infer class I alleles from reads with OptiType, seq2HLA or arcasHLA, all human HLA typers. | Empty input: both clones' alleles are in the sheet, the RNA typer is set to none, and there is no DNA row. | 8, 9 | class I typing |
| 5 | `mhc_calls_to_consensus_alleles`; allele standardisation | Writes the sheet's alleles (DLA-88*508:01 for 9-15, DLA-88*34:01 for PN62) in the form the predictor reads. For typed patients it would also build a consensus across typers and an HLA expression table. | Runs, only the standardisation step. Done for both clones. | 1 | class I typing |
| 6 | `star_index` (in `manifest_to_rna_alns`); dog STAR index | Builds STAR's index of the ROS_Cfam_1.0 genome with the Ensembl 107 genes. | Built on 2026-10-17, kept in `shared/`, taken as stored by the restart. | nothing | alignment |
| 7 | `bwa_mem2_index` (in `manifest_to_dna_alns`); dog BWA index | Builds bwa-mem2's index of the dog genome (80 GB, 16 cores, set by the third overlay). | Built and stored, though no DNA row uses it: the index starts from the reference, not from reads. | nothing | alignment |
| 8 | `manifest_to_rna_alns`; RNA alignment | fastp trims the reads; STAR aligns them to the dog genome in two passes, giving a sorted genome BAM, a transcriptome BAM and splice junctions. | Runs: about 50 million read pairs per clone after trimming; both STAR jobs running at 13:45 UTC. | 1, 6 | alignment |
| 9 | `manifest_to_dna_alns`, `alns_to_dna_procd_alns`; DNA alignment and processing | Would trim, align with bwa-mem2 and mark duplicates. | Empty input: no DNA row (the WES is not in the sheet). Only the genome dictionary and FASTA index tasks run. | 1, 7 | alignment |
| 10 | `alns_to_rna_procd_alns`; RNA BAM processing | Would mark duplicates, recalibrate base qualities and realign indels; the canine configuration switches all three off, so it only indexes each clone's BAM. | Runs. | 8 | alignment |
| 11 | `alns_to_transcript_counts`; transcript quantification | Salmon counts each clone's transcriptome BAM against dog transcript sequences (made by gffread from the Ensembl 107 GTF), giving TPM per transcript. Every expression filter below reads it. | Runs: transcript FASTA done; counting waits on STAR. | 8 | none |
| 12 | `alns_to_som_vars`, `som_vars_to_filtd_som_vars`, `som_vars_to_normd_som_vars`, `som_vars_to_union_som_vars`; somatic calling and merging | Would call somatic variants from tumour and normal DNA with Strelka2, Mutect2 and VarScan2, then filter, normalise and merge them into one VCF (Jacquard). | Calling skipped by the canine code because variants are supplied; the other three run on empty input. | 9 | variant calling and phasing |
| 13 | `alns_to_germ_vars`, `germ_vars_to_filtd_germ_vars`; germline calling | DeepVariant calls inherited variants from normal DNA, then filters them. | Empty input: no DNA normal. | 9 | variant calling and phasing |
| 14 | `germ_and_som_vars_to_tumor_vars`; tumour variant merge | Merges each patient's somatic and germline variants into one VCF. | Fails, ignored by the fourth overlay: `bcftools_view` expects a tumour DNA run in the run name and exits 1 for both clones. Its output would be empty anyway, with no germline side. | 3, 13 | variant calling and phasing |
| 15 | `make_phased_tumor_vars`, `make_phased_germline_vars`; variant phasing | WhatsHap decides which variants lie on the same chromosome copy, from DNA and RNA reads. | Empty input. The peptide arms read the unphased supplied tumour VCF and the empty germline VCF of stage 2 in its place. | 9, 10, 14 | variant calling and phasing |
| 16 | `quants_to_gene_signatures`; gene signatures | Scores immune gene-expression signatures. | Human-only. | 11 | RNA discovery |
| 17 | `alns_to_splice_variants` (and RegTools); splice neoantigens | Finds tumour splice junctions and their peptides. | Human or mouse only. | 8, 5 | RNA discovery |
| 18 | `alns_to_viruses`, `unaligned_fqs_to_virdetect_cds_counts`, `alns_to_viral_integrations`; viral detection | VirDetect maps the reads STAR left unaligned to human-virus genomes and counts reads per viral gene; integration finds insertion sites. | Viral arm tabled: both viral STAR indexes fail on their markers and are ignored by the first overlay; unaligned reads are still extracted per clone; integration is off. | 8 | RNA discovery |
| 19 | `procd_fqs_to_fusions`; fusion detection | STAR-Fusion finds gene fusions from chimeric reads, using a CTAT library. | Fusion arm tabled: no dog CTAT library; both `starfusion_mm` tasks fail on the marker and are ignored by the first overlay. | 8 | RNA discovery |
| 20 | `alns_to_tumor_purities`; tumour purity | Sequenza estimates tumour cell fraction and ploidy from a tumour and normal DNA pair. | Empty input: no DNA pair. Only its genome preparation (GC content of the dog genome) runs. | 9 | none |
| 21 | `alns_to_cnas`, `lenstools_calculate_ccf`; copy number and CCF | CNVkit calls copy number; LENS then gives each variant its cancer cell fraction. | Empty input. | 9, 15, 20 | none |
| 22 | `alns_and_alleles_to_hla_loh`; HLA loss | LOHHLA detects loss of an HLA allele in the tumour. | Human-only. | 9, 10, 5, 20 | annotation and report |
| 23 | `snvs_to_neos`; SNV peptides | Keeps missense SNVs in transcripts above the 75th expression percentile, builds the mutant and normal coding sequence, and cuts peptides around each change. | Runs: per-variant VCFs done for both clones; peptides wait on Salmon. | 2, 3, 11 | peptide generation |
| 24 | `indels_to_neos`; indel peptides | The same for in-frame and frameshift indels. | Runs, as stage 23. | 2, 3, 11 | peptide generation |
| 25 | `selfs_to_neos`; self-antigen peptides | Takes genes on the eight-entry cancer-testis list of your lab that are expressed above the 50th percentile, and cuts their proteins into peptides. | Runs (switched on by the user on 2026-10-14). | 11, 14 | peptide generation |
| 26 | `ervs_to_neos`; ERV peptides | Finds expressed endogenous retrovirus open reading frames (human gEVE list) and makes their peptides. | Runs coverage on each clone's transcriptome BAM, then stops: its filter needs a normal RNA row, which the sheet does not have. No ERV peptide. | 8, 11 | peptide generation |
| 27 | `viruses_to_neos`, `fusions_to_neos`; viral and fusion peptides | Make peptides from expressed viral genes and from fusion transcripts. | No input: stages 18 and 19 produced nothing. | 18, 19 | peptide generation |
| 28 | `combine_peptide_fastas`, `combine_nt_fastas`; peptide pooling | Joins each clone's peptides from every source into one FASTA, and their coding sequences into another for read support. | Runs. | 23 to 27 | peptide generation |
| 29 | `peps_and_alleles_to_antigen_stats`; MHCflurry prediction | MHCflurry 2.1.1 with the 20200611 models predicts binding affinity and presentation score of every 8 to 11-mer against each clone's allele. The canine filter keeps `DLA-` rows and fails by allele name if one is lost. | Runs. Its two tables are what this run delivers on v0.1.4. | 28, 5 | pMHC scoring |
| 30 | `aggregate_pmhc_summaries`, `lenstools_annotate_pmhcs`, `lenstools_multipass_filter_peps`; affinity cut | Collects the predictions into one table per clone and keeps pairs at or below 500 nM. | Runs. The second prediction pass is off. | 29 | pMHC scoring |
| 31 | `lenstools_filter_mutant_peptides`; self-peptide filter | Removes mutant peptides that also occur in a normal dog protein, keeping those found only in the eight cancer-testis proteins. | Runs, against three dog proteomes in this assembly: ROS_Cfam_1.0 (Ensembl 107), the German Shepherd UU_Cfam_GSD_1.0 and the Dog10K Boxer. The Basenji is not in it. | 30 | none |
| 32 | `lenstools_get_*_peptide_read_count`, `lenstools_combine_read_counts`; RNA read support | Counts the RNA reads carrying each peptide's coding sequence, source by source; the combine step waits until every source of a clone has finished. | Runs for SNV, indel and self peptides; ERV, viral and fusion counts are empty; splice is left out for dog. | 31, 28, 10, 8 | read support |
| 33 | `calculate_agretopicity`; agretopicity | Finds each mutant peptide's closest normal peptide with BLASTP and predicts its binding, for a mutant-to-normal comparison. | Fails, ignored by the second overlay: on v0.1.4 its BLAST database is the marker. No stage below starts a task. | 32, 5 | none |
| 34 | `annotate_*`, `lenstools_annotate_origin`, `lenstools_annotate_tpms` and their joins; report annotation | Adds variant support, effect, normal peptide, RNA allele counts, CCF, gene names, origin, TPM and HLA expression to each peptide row. | No task on v0.1.4. Past agretopicity, only gene, origin and TPM would apply: the variant columns are for reports with a DNA run, HLA expression for typed patients, and ERV, CTA, HLA loss and viral metadata for human. | 33, 21, 11, 5 | annotation and report |
| 35 | `lenstools_prioritize_peptides`, `reports_to_ranked_reports`, `lenstools_make_lens_report`, `lenstools_publish_base_report`; ranking and report | Scores and ranks the candidates and writes the LENS report. | No task on v0.1.4. Vaxrank ranking is off; the APPM assessment is human-only. | 34 | annotation and report |
| 36 | `lenstools_make_lens_bed`, `bam_subsetter`, `igv_reports`; IGV evidence | Cuts each clone's BAM to the candidate regions and builds IGV pages for them. | No task on v0.1.4. | 34, 10 | review and QC |
| 37 | `lenstools_review_lens_reports`, `lenstools_validate_lens_report`, `lenstools_summarize_lens_run_qc`, `lenstools_publish_reviewed_report`, `lenstools_multigroup_analysis`; review and validation | Gathers read evidence for each candidate, checks the report against its schema, writes the run QC summary, publishes the reviewed report and compares groups. | No task on v0.1.4. | 35, 10, 3, 18, 19, 20 | review and QC |
| 38 | `lenstools_*_funnel_wrapper`, `alns_to_sample_swap_check`, `lenstools_filter_high_confidence`; funnels and QC | Counts how many candidates each source keeps at each filter; checks for swapped samples; keeps high-confidence splice rows. | No task on v0.1.4. The CTA funnel and the high-confidence filter are human-only; the sample-swap check has no tool set. | 37 | review and QC |

Left out as minor: the joins (`*_join_run`), compression and index helpers, and the clean-up of intermediates, which is off (`clean_intermediates` unset).

### What the stage map shows wrong on the nine schedule rows

* **Alignment: the restart is no longer the user's to launch.** It was launched at 13:29:49 UTC on 2026-10-19 (run `silly_kirch`) and both STAR jobs are running.
* **Variant calling and phasing: this run calls and phases nothing.** Somatic calling is skipped, germline calling and both phasing steps get no input, and the tumour-variant merge fails and is ignored. Its input is the supplied VCF, not the alignments, and it does not wait on alignment: the intake and snpEff annotation finished before STAR did. Its real work is stages 2 and 3, which the row does not name.
* **RNA discovery: it delivers no peptide source for dog.** Viral and fusion fail on markers, and gene signatures are human-only. Splice discovery is human or mouse, not human-only. Transcript quantification, which every peptide arm needs, is on no row.
* **Class I typing: nothing is typed from reads.** The alleles come from the sheet and the stage only standardises them; it runs at the start, not after alignment, so its dependency on alignment is wrong.
* **Peptide generation:** it also waits on transcript quantification, and only SNVs, indels and self-antigens produce peptides; ERV stops for want of a normal RNA row.
* **pMHC scoring: the predictor list is wrong for v0.1.4, and the `DLA-` concern is closed.**
  * v0.1.4 can call netMHCpan, netCTLpan, netMHCstabpan, antigen.garnish, MHCflurry, HLApollo, pepsickle and DeepHLApan. It has no MHCnuggets branch, its HLAthena include is commented out, and no NetChop module exists. Only MHCflurry is configured.
  * The canine MHCflurry filter keeps `DLA-` rows (mhcflurry `f83fccc`, in this assembly), so "arrives empty unless the fork protects those rows" no longer holds.
  * The row does not name the 500 nM cut or the self-peptide filter that follow scoring.
* **Annotation and report, and review and QC: neither runs on v0.1.4.** Agretopicity sits between read support and annotation and is on no row; its failure stops everything after it. "The finished run, which the comparison reads" is, on v0.1.4, the two MHCflurry tables.
* **Read support is right as written.**

## The run's five blockers on the schedule, read against the restart (2026-10-19)

A Meta-Agent item of 2026-10-19 (`project-manager-Hess_DH82_Neoantigen_2026`), when convenient: the blockers section added to the stage-map item at 13:49 UTC, which the session that wrote the stage map did not answer. Read in the project's schedule (`/project/workspace/schedule/SCHEDULE.yaml`, under `blockers:`), in the run directory through its read-only bind (`logs/trace-20261019-34200475.txt`, `logs/.nextflow.log`, `outputs/`) and in this repository; last read at 14:13 UTC. Nothing was started, cancelled or changed, and the schedule was not edited. Stage numbers are those of the table in the previous section. Toolchain reached here: `raft` 1.5.2 (commit `f006cdb`) and `nextflow` 26.04.6 build 12646, both from the v0.1.4 release.

### Read this first

* **The restart (run `silly_kirch`) is past alignment with nothing failed on its own account.** Both `star_map` tasks finished (9-15 in 35 min, PN62 in 27 min 35 s), both sorts are done, and Salmon for 9-15 was submitted at 14:13. The six failures are the expected ones: both viral STAR indexes, both `bcftools_view`, both `starfusion_mm`, each ignored once.
* **None of the five blockers stops this run.** The viral arm, the fusion arm and agretopicity each fail and are ignored by an overlay; the run-provenance blocker and the unpublished tables never stopped a run.
* **Three hold what the run delivers:** the run-provenance blocker holds every use of the two MHCflurry tables; agretopicity holds every stage after read support; the unpublished-tables entry holds the pre-cut table, the alignments as files and ERV peptides.
* **Two are tabled and hold only empty stages:** the viral and fusion arms produce nothing and would have produced nothing for dog.
* **Text on the page is out of date in all five,** mostly where it still says a run stops; the two that matter are below.
  * **The open question in the run-provenance entry is answered:** the off-the-shelf workflow configuration is cloned from gitlab.com by branch and is not pinned (outbox, 2026-10-17); today it is at the release's commit.
  * **The agretopicity entry says in-frame indels have a counterpart on their shared flanks; the code written for v0.1.5 gives every indel row 1 by convention.**
* **Three things hold later runs and are on no blocker:** the tumour-variant merge failure, which every supplied-variant run on v0.1.4 or v0.1.5 meets; the four-dog self-filter, which this run does not use; and the provenance capture, which has never been run on the host.

### Run provenance (B5)

* **Still holds.** No value from this run enters the Hess analysis while it is open (`HESS-B03`, RAF-U05). It stops no task.
* **What it holds:** every use of the run's product, the two MHCflurry tables of stages 29 and 30, and of anything a later run publishes.
* **What clears it and who acts:**
  * **The user:** choose among waiting for upstream, a wrapper, or accepting outputs as not independently reproduced, as the entry says; and run the capture script now and with `--outputs` after the run ends.
  * **The framework's authors (upstream):** the commit each LENS image was built from, and images named by digest. The paragraph in "What a run keeps about itself without the framework's authors" is the user's to send.
  * **RAFT's authors (upstream), or a RAFT change carried in the release, which is the user's decision:** a pin for the off-the-shelf workflow configuration.
  * **RAFT, when an item asks:** the capture script does not yet record the off-the-shelf configuration's commit (`projects/lens_01/lens-human-fastqs`, `080655350dea...` on 2026-10-19). A two-line addition.
* **Out of date or wrong on the page:**
  * **"Records neither its workflows release":** each of the 95 module clones has its release path as `origin` (`.../workflows/versions/v0.1.4/modules/`), so the release is recorded, in the clones; the capture keeps it. Image digests are still recorded nowhere.
  * **The unchecked question is checked:** the assembly cloned `workflow-configs/lens/lens-human/lens-human-fastqs` from gitlab.com at branch `lens-v1.9.2`; RAFT 1.5.2 never reads the release's copy and cannot be pointed at a local one. It defines no profile, so it can change parameter values in a later assembly, not the Slurm profile. It belongs with the shortfalls, as the entry proposed.
  * **Lineage is on for this run:** `silly_kirch` carries `lineage.config`, and its store under `logs/.lineage/` holds 214 entries at 14:11. Its checksums are Nextflow's own hash of path, size and time, not of content.
* **Not on the page:** no capture has been run on the host. The run root has no `provenance/` directory, so the capture line of the restart block either was skipped or failed. Nothing is lost yet: five old Nextflow logs are on disk of the nine kept, and `history` keeps every launch. The line, unchanged from "What a run keeps about itself without the framework's authors", runs on a Longleaf login node from any directory, takes about a minute, and prints `capture_run_provenance: wrote .../provenance/lens_01/silly_kirch-<time>`:

```
bash /proj/bgvincentlab/users/dbortone/raft_assistant_agent/tools/capture_run_provenance.sh /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01 lens_01
```

### Unpublished tables and the ERV arm (B31)

* **Still holds, and stops no run.** Confirmed at 14:11: `outputs/` holds no BAM, though both sorted genome BAMs exist in `work/`.
* **What it holds:**
  * **The pre-cut table of predicted pairs:** stage 30, the 500 nM cut; the MHCflurry table of stage 29 keeps every row.
  * **The RNA alignments as files:** stages 8 and 10.
  * **ERV peptides:** stage 26.
* **What clears it and who acts:** the user's two decisions (where the unfiltered table goes; which alignments are published, copied or linked), then an inbox item to RAFT, a release the user cuts and a reassembly. For ERV, a dog ERV reference is a store build that does not exist, and a normal RNA control is a sample the project does not have.
* **Out of date or wrong on the page:**
  * **"There is no endogenous-retrovirus arm":** the stock arm is in the canine copy and starts. Read from the code, not yet seen in this run (no ERV task by 14:11): it measures RNA coverage and then stops, because its filter needs a normal RNA control (`normal_control_quant` is empty) and its reference list is the human gEVE list, set to the `NO_CANINE_BUILD` marker (`lens.canine.config` line 331). What dog lacks is that reference and a normal RNA row, not the arm.
  * **"Could be written into the same release the run-stopping gaps need":** that release is v0.1.5, written and waiting on the cut; the viral and fusion arms are tabled and not in it. Adding these changes now delays a cut that is ready.

### The viral arm (B34)

* **Still holds as tabled.** On this run both viral STAR index tasks failed (exit 104) and the first overlay (`lens.canine.ignore_errors.config`) ignored them.
* **What it holds:** stage 18, viral detection, and the viral half of stage 27; no viral counts reach stage 32. Unaligned reads are still extracted per clone. Both would be empty for dog even if written, since the viral references are of human viruses.
* **What clears it and who acts:** the user, by un-tabling it; then an inbox item to RAFT, a release and a reassembly. While it stays tabled, every run carries the first overlay.
* **Out of date or wrong on the page:** "a complete run of this project's samples stops and names the viral arm as missing" and "it also blocks the in-pipeline allele test" no longer hold: with the overlay a run passes it, and the restart reached both clones' variant files beyond it. "That reading has not landed" is contradicted later in the same entry: RAFT's reading landed on 2026-10-17 (it cannot be switched off by a parameter).

### The fusion arm (B35)

* **Still holds as tabled.** Both `starfusion_mm` tasks failed (exit 2) after the tool name was set back to `starfusion`, and the first overlay ignored them.
* **What it holds:** stage 19, fusion detection, and the fusion half of stage 27.
* **What clears it and who acts:** the same as the viral arm: the user un-tables it, RAFT writes it on an item, and a dog CTAT library would have to be a store build, which does not exist.
* **Out of date or wrong on the page:**
  * **"A complete run stops":** no longer, as for the viral arm, and the same "has not landed" sentence.
  * **The cost of keeping the tool name is now measured:** besides two failing tasks, the STAR-Fusion image took 8 min to convert on the driver (13:30:31 to 13:38:49 UTC), and PN62's `star_map` waited behind it.

### Agretopicity (B36)

* **Still holds.** On v0.1.4 its `blastp` fails on the `NO_CANINE_BUILD` marker and the second overlay ignores it.
* **What it holds:** stage 33 and every stage after it: report annotation, ranking and report, IGV evidence, review and validation, funnels and QC (stages 34 to 38). On v0.1.4 the run ends at read support.
* **What clears it and who acts:**
  1. **The user:** answer whether cancer-testis and self-antigen peptides take 1 by convention or themselves as counterpart (0.5); RAFT recommended the second.
  2. **RAFT:** one commit in the development clone if the answer is the second.
  3. **The user:** cut and freeze v0.1.5 (four repositories from the clone), reassemble `lens_01`, and run it. The reassembly moves the present run directory aside with its `shared/`, so the STAR index is rebuilt (1 to 2 h) unless the store gets a dog STAR index (outbox, 2026-10-17).
* **Out of date or wrong on the page:**
  * **"Runs: RAFT":** RAFT's part is done unless the convention answer needs the commit; the rest is the user's.
  * **"Where it stops a run":** with the overlay it stops no run; it stops every stage after it.
  * **In-frame indels:** the entry records that the 50 in-frame indel records have a counterpart on their shared flanks. The code in immuno `d1f066b` takes the counterpart only from the SNV arm's germline windows; the indel arm writes none, so every indel row takes 1 with the flag `BY_CONVENTION_NO_COUNTERPART_INDEL`. Either the record or the code has to change before v0.1.5 is cut, and which is the user's decision. A flank counterpart for in-frame indels would be a further change in the clone.
  * **"Deferred until after the first run":** the first run is the one executing now (`silly_kirch`), so the condition is close to met.

### Blockers the run has that are not on the page

* **The tumour-variant merge fails on every run with supplied variants.** `bcftools_view` expects a DNA tumour run; the fourth overlay lets this run pass it, and its output would be empty anyway. Lens `0f20456` does not change that path, so a v0.1.5 run needs the fourth overlay again unless the guard that skips the merge is commissioned and rides in the cut. Who acts: the user, by an item to RAFT before the cut, or by keeping the overlay. The schedule mentions it only in its prose log.
* **This run's self-filter uses three dog proteomes, not the four the user chose.** Stage 31 reads the three-dog file (`lens.canine.config` line 430). The four-dog file with the Basenji set is built (store build of 2026-10-18), and the rerun needs `pep_ref` pointed at it and a link in `references/`. That is written only inside the done Basenji entry (B39). Who acts: an inbox item to RAFT for the configuration line, applied at the v0.1.5 reassembly.
* **No capture has been run on the host,** under the run-provenance blocker above. Who acts: the user.
* **Considered and not a blocker: the DNA stages receive nothing.** The sample sheet has no whole-exome row, so stages 9, 12, 13, 15, 20 and 21 run on empty input. No stage that produces this run's tables waits on them: the variants are supplied. A WES row alone would not fill them either, because DH82 has no matched normal DNA. Whether the WES enters the run is a decision for the user and the analysis agent, and the schedule already records it on the alignment row.
* **Considered and not a blocker: image conversion delays.** The driver converts each image as the run reaches its tool; MHCflurry's is still to come. It delays tasks and fails none.

### What stands between here and a finished run (2026-10-19, twenty-fourth list)

1. **Let the run finish; then `exit`, the capture with `--outputs`, and the hard-link copy of `outputs/`.** The user.
2. **Whether in-frame indel rows keep 1 by convention or get a flank counterpart.** The user, before the v0.1.5 cut.
3. **The cancer-testis and self-antigen convention.** The user, before the cut.
4. **Whether the tumour-variant merge guard and the four-dog `pep_ref` ride in v0.1.5.** The user, by items to RAFT.
5. **Cut v0.1.5 and reassemble.** The user.

## The finished `lens_01` run (`silly_kirch`), its two MHCflurry tables and its provenance capture (2026-10-19)

A Meta-Agent item of 2026-10-19 (`project-manager-Hess_DH82_Neoantigen_2026`), before other work: the restart has ended and the user ran the capture on node c0308; read the finished run and the capture, for the schedule. Read through the run directory's read-only bind (`/project/raft/lens_01/`, the host's `/proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01/`): `projects/lens_01/logs/.nextflow/history`, `.nextflow.log`, `trace-20261019-34200475.txt`, the task directories, `outputs/`, and `provenance/lens_01/silly_kirch-20261019T144121Z/`. Nothing was started, cancelled, moved or changed, and the provenance folder was only read (`sha256sum -c` on its `SHA256SUMS`). Times are UTC; the Nextflow log and `history` write EDT, four hours behind. Toolchain reached here: `raft` 1.5.2 (commit `f006cdb`) and `nextflow` 26.04.6 build 12646, both from the v0.1.4 release. Stage numbers are those of the stage map above ("Every major stage of the canine LENS run").

### Read this first

* **The run finished OK at agretopicity, with the eight expected failures, each ignored once.** `history`: `silly_kirch`, `OK`, 1h 4m 12s; the log ends `Execution complete -- Goodbye` at 14:34:11, with no `Session aborted`, no retry and no `terminated for an unknown reason`.
* **Both MHCflurry tables are published, and no affinity column is empty.** 9-15: 5,106 rows, 81 at or below 500 nM, all DLA-88\*508:01. PN62: 3,856 rows, 151 at or below 500 nM, all DLA-88\*34:01.
* **No SNV or indel peptide reached prediction in either clone: every row is a cancer-testis self-antigen peptide.** The expression filter kept 0 of 150 SNVs and 0 of 58 indels per clone.
  * The cause is a transcript-name mismatch in the lab's dog lens bundle (`ensembl-116-107-1`): its snpEff database names transcripts with the version (`ENSCAFT00845000212.1`), Salmon without (`ENSCAFT00845000212`), and the filter compares exactly. A reference fault; outbox item of 2026-10-19.
* **The capture is consistent with the run but lacks the outputs' checksums,** because it ran without `--outputs`. The seventh `-c` file is `.raft.sample-multipliers.config`, which `raft run` adds itself.

### Whether the run finished as expected

* **End:** 14:34:11 UTC (`10:34:11.910` EDT in the log). Started 13:30:00 UTC by `history`. `WorkflowStats`: 97 succeeded, 69 cached, 8 failed, 8 ignored, 0 retries, 0 aborted; peak 53 CPUs and 208.5 GB across tasks.
* **Every failed task, all expected and ignored once:**

| task | clone | exit | error, from `.command.err` | ignored by |
|---|---|---|---|---|
| `alns_to_viruses:star_index_virus` | both (one task) | 104 | `could not open genomeFastaFile: virus_masked_hg38.fa` | `lens.canine.ignore_errors.config` |
| `unaligned_fqs_to_virdetect_cds_counts:star_index_virus` | both (one task) | 104 | the same, for `virus.cds.fa` | `lens.canine.ignore_errors.config` |
| `germ_and_som_vars_to_tumor_vars:bcftools_view` | 9-15 | 1 | expects a DNA tumour run in the run name (read 2026-10-18, not re-read) | `lens.canine.bcftools_view_ignore.v0_1_4.config` |
| the same | PN62 | 1 | the same | the same |
| `procd_fqs_to_fusions:starfusion_mm` | 9-15 | 2 | `cannot locate genome_lib_dir` (the human CTAT library) | `lens.canine.ignore_errors.config` |
| the same | PN62 | 2 | the same | the same |
| `calculate_agretopicity:blastp` | 9-15 | 3 | `BLAST Database error`: `BLASTDB=antigen.garnish` links to `references/NO_CANINE_BUILD/antigen.garnish` | `lens.canine.blastp_ignore.v0_1_4.config` |
| the same | PN62 | 3 | the same | the same |

### The two MHCflurry tables

The published file is `<clone>.mhcflurry.version.csv`: line 1 is `mhcflurry 2.1.1`, then the CSV with its header, byte-identical to the task's `mhcflurry.csv`. A reader has to skip line 1. The published path is a symbolic link into `work/`.

| | 9-15 | PN62 |
|---|---|---|
| published path (host) | `.../lens_01/projects/lens_01/outputs/samples/Hess_DH82_Neoantigen_2026/9-15/ar-9-15/mhcflurry/Hess_DH82_Neoantigen_2026-9-15-ar-9-15.mhcflurry.version.csv` | `.../PN62/ar-PN62/mhcflurry/Hess_DH82_Neoantigen_2026-PN62-ar-PN62.mhcflurry.version.csv` |
| link target | `work/8b/997e8a9c67c04950aaef85d6430573/` | `work/14/01bfcc79e117b23d8f96666cf6dbcd/` |
| SHA-256 of the target | `92bdc2e7cd66c32bd57059e3162a5443a43578c66156b08b1e22f228fe99cb5c` | `a098d0d58a770b8b94204c2781b73fc4dffbf36c8cff5e93e00ea178eb5a0693` |
| rows | 5,106 | 3,856 |
| rows at or below 500 nM | 81 | 151 |
| allele in the rows | DLA-88\*508:01, every row | DLA-88\*34:01, every row |
| empty affinity, affinity percentile, processing or presentation cells | none | none |
| distinct peptides | 3,968 | 3,856 |
| peptide lengths 8, 9, 10, 11 | 1,281, 1,278, 1,275, 1,272 | 967, 965, 963, 961 |
| source proteins | 3: CABYR and two GTSF1 transcripts | 2: CABYR and one GTSF1 transcript |

The task's own allele guards ran and passed: the dash filter removed no allele, and the empty-score check found none (`.exitcode` 0 for both).

### Stage by stage

"Nothing to do" means the stage got empty input, is switched off, or is human-only, so it ran no task or only reference helpers. "Never started" means the run ended before any of its tasks was created.

| # | stage | state on `silly_kirch` |
|---|---|---|
| 1 | sample sheet intake | finished (cached) |
| 2 | supplied variant intake | finished (cached), both clones |
| 3 | variant effect annotation | finished: snpEff cached, both SnpSift filters ran |
| 4 | allele typing from reads | nothing to do |
| 5 | allele standardisation | finished (cached) |
| 6 | dog STAR index | finished, taken as stored |
| 7 | dog BWA index | finished, taken as stored |
| 8 | RNA alignment | finished: fastp cached; `star_map` and its sort ran for both clones |
| 9 | DNA alignment and processing | nothing to do (index helpers only, cached) |
| 10 | RNA BAM processing | finished (indexing only) |
| 11 | transcript quantification | finished: `gffread` cached, Salmon ran for both clones |
| 12 | somatic calling and merging | nothing to do |
| 13 | germline calling | nothing to do |
| 14 | tumour variant merge | failed and ignored (`bcftools_view`, both clones) |
| 15 | variant phasing | nothing to do |
| 16 | gene signatures | nothing to do (human-only) |
| 17 | splice neoantigens | nothing to do; its read-count step in stage 32 ran on empty input |
| 18 | viral detection | failed and ignored (both `star_index_virus`); unaligned reads extracted for both clones |
| 19 | fusion detection | failed and ignored (`starfusion_mm`, both clones) |
| 20 | tumour purity | nothing to do (GC wiggle helper only, cached) |
| 21 | copy number and CCF | nothing to do |
| 22 | HLA loss | nothing to do |
| 23 | SNV peptides | ran and produced nothing: the expression filter kept 0 of 150 records per clone (below) |
| 24 | indel peptides | ran and produced nothing: 0 of 58 records per clone |
| 25 | self-antigen peptides | finished: 3 transcripts for 9-15, 2 for PN62 |
| 26 | ERV peptides | started and stopped as expected: coverage ran, no peptide |
| 27 | viral and fusion peptides | nothing to do |
| 28 | peptide pooling | finished: the pooled FASTA holds the self-antigen peptides only |
| 29 | MHCflurry prediction | finished, both clones |
| 30 | affinity cut | finished: 81 and 151 pairs kept |
| 31 | self-peptide filter | finished: 81 and 151 rows out |
| 32 | RNA read support | finished: self and ERV counts, empty splice counts, combine; 77 and 141 rows out |
| 33 | agretopicity | failed and ignored (`blastp`); its input file was made: 77 and 141 peptides |
| 34 to 38 | report annotation, ranking and report, IGV evidence, review and validation, funnels and QC | never started |

* **The run ended at agretopicity.** The last tasks submitted were the two `blastp` at 14:33:24 and 14:33:26; `Session await > all processes finished` follows at 14:34:04, and the trace has no task of stages 34 to 38.

### Why no SNV or indel passed the expression filter

* **What the run shows:** `lenstools filter-expressed-variants` for 9-15's SNVs logged `Expression Threshold: 2.383331981536431`, `# of expressed transcripts: 13834`, `# of filtered records: 0` (`work/6a/58787af067bd474d7939706f8d5613/.command.err`). The other three filter tasks wrote the same zero, and each output VCF is header only.
* **The mechanism:**
  * The filter keeps a record if the transcript of one of its `ANN` entries is among the expressed transcript names, compared as strings (`var_utils.py` 241 to 264, `rna_utils.py` 183 to 212, lenstools at v0.1.4).
  * The `ANN` entries name transcripts with a version suffix (`ENSCAFT00845000212.1`). They come from `snpEff ann ROS_Cfam_1.0.107` against the lens bundle's database (`/proj/bgvincentlab/references/canis_lupus_familiaris/ROS_Cfam_1.0/lens_bundle/ensembl-116-107-1/snpeff/ROS_Cfam_1.0.107`), built by snpEff 5.4.0a from the Ensembl 107 GTF, whose transcript lines carry `transcript_version "1"`.
  * Salmon's `quant.sf` names transcripts without it (`ENSCAFT00845000010`), from the `gffread` FASTA of the same GTF.
  * That snpEff 5.4 takes the version from `transcript_version` is inferred from the GTF and the output; the build log was not read.
* **Measured on the run's own files:** the 9-15 SNV VCF names 489 distinct transcripts; none is in `quant.sf` as written, all 489 are once the suffix is removed. With the suffix removed and each task's own threshold, the filter would keep 86 SNVs and 40 indels for 9-15, 87 and 40 for PN62. That count shows only that the names would then match, not what the arm would then produce.
* **Kind of fault:** a reference fault, in a build the lab made, met by an exact comparison in the pipeline. The run, its configuration and its resources are not at fault.
* **What would change this reading:** if the lenstools inside the image differed from the release copy read here. The run's zero and the zero reproduced here from the same files agree.
* **The routes, not taken here (no `v0.1.5` work in this session):** (a) a new bundle build, `ensembl-116-107-2`, superseding `-1`, whose snpEff database names transcripts without the version; (b) a canine lenstools change that removes the version before comparing. The outbox item recommends (a), since `pep_ref` is unversioned too. The choice is the user's.
* **What earlier sections missed:** "A supplied VCF, the readable proteome, the clone and the WES" (2026-10-12) recorded that the filter matches exactly; "Requirement 9, rewritten" (2026-10-14) checked Salmon against the GTF. Neither compared the names in LENS's own snpEff annotation with Salmon's.

### The provenance capture

* **Consistent with the run.** `about.tsv` names `silly_kirch`, `OK`, 1h 4m 12s, script revision `238fd6769103fbf39c0dbaa66a6b8bb3` and session `bc8339cc-fb37-4846-987b-22d2f540d694`, as `history` does. It was taken at 14:41:21, seven minutes after the end. Its `SHA256SUMS` (55 files) verifies. The nine configuration files it copied have the same SHA-256 as the files in place now. All 95 module clones name the v0.1.4 release's `modules/` as `origin` and have no uncommitted files. All 20 images on disk are among the 20 a task wrapper names.
* **The seventh `-c` file is `projects/lens_01/workflow/.raft.sample-multipliers.config`.** `raft run` adds it itself: in the `history` line it comes after `-with-timeline`, not among the six the block passed (the three overlays of 2026-10-17, the `bcftools_view` overlay, `longleaf.profile.config` and `lineage.config`).
* **What it records, against what it was built to record:** everything except `outputs.tsv`, because it ran without `--outputs` (`outputs_hashed no`).
* **What it still lacks:**
  * **Content checksums of the published outputs:** the user's line below.
  * **Image registry digests and the commit each image was built from:** `images_used.sha256` has the SHA-256 of each image file, which identifies the bytes that ran but not their source. Upstream's.
  * **The commit of the off-the-shelf workflow configuration clone** (`projects/lens_01/lens-human-fastqs`): not in the capture. Read here: `080655350dea1ba1c854b12c6712bb4ece92c816` (2026-09-11), with no uncommitted files. A two-line addition to the script, if an item asks.
  * **Content checksums of the inputs:** `inputs_links.tsv` records where each link in `references/` and `inputs/` resolves, not a checksum. The four FASTQs' SHA-256 are in this repository (`projects/Hess_DH82_Neoantigen_2026/clone_fastqs.sha256`), and each reference build's in its `BUILD.yaml`. The capture does not join them to the run.
  * **Lineage checksums are of path, size and time, not content** (2026-10-18). Unchanged.

### For the user: the two lines still to run for this run

Neither has been run here; the first has been run on the host without `--outputs`, the second never. On a Longleaf login node, from any directory. The first takes about a minute and prints `capture_run_provenance: wrote .../provenance/lens_01/silly_kirch-<time>`, a second capture folder beside the first, now with `outputs.tsv`:

```
bash /proj/bgvincentlab/users/dbortone/raft_assistant_agent/tools/capture_run_provenance.sh /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01 lens_01 --outputs
```

The second makes a tree of hard links to the link targets, which keeps the published files when `work/` is cleaned, at no disk cost. It prints nothing when it works; `Invalid cross-device link` means stop:

```
cp -rlL /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01/projects/lens_01/outputs /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01/outputs.silly_kirch
```

### What the project needs to know before the outputs are read

* **The tables hold no mutant peptide.** Every row is a CABYR or GTSF1 peptide, from the self-antigen arm (above).
* **The published file has a version line before the CSV header.**
* **The 9-15 table repeats peptides:** 5,106 rows, 3,968 distinct peptides. The difference, 1,138, is exactly the peptides the two GTSF1 transcripts share; PN62 has one GTSF1 transcript and no repeat.
* **The two clones' variants are one set:** 280 supplied records each, the same 150 SNVs and 58 indels after SnpSift.
* **Rows were lost at read support:** 81 and 151 pairs entered it; 77 and 141 came out.
* **The self-filter used three dog proteomes, not the four the user chose** (unchanged from the blockers section).
* **The outputs are links into `work/`** until the hard-link copy exists.

### What stands between here and a usable run (2026-10-19, twenty-fifth list)

1. **The capture with `--outputs` and the hard-link copy for `silly_kirch`.** The user.
2. **The transcript-name mismatch: which route, (a) a new bundle build or (b) a lenstools change.** The user, by an item to RAFT.
3. **Whether in-frame indel rows keep 1 by convention or get a flank counterpart.** The user, before the v0.1.5 cut.
4. **The cancer-testis and self-antigen convention.** The user, before the cut.
5. **Whether the tumour-variant merge guard and the four-dog `pep_ref` ride in v0.1.5.** The user, by items to RAFT.
6. **Cut v0.1.5 and reassemble.** The user.

## The dog bundle whose snpEff names drop the version, the self-peptide commit and the `lens_01` rerun block (2026-10-19)

A Meta-Agent item of 2026-10-19 (`project-manager-Hess_DH82_Neoantigen_2026`), before other work: the user chose option (a) for the transcript-name mismatch found in run `silly_kirch` (a new lens bundle whose snpEff database names transcripts without the version, no lenstools change), decided the self-peptide convention for agretopicity, and asked for everything between here and a rerun that makes mutation peptides. Read in the run directory through its read-only bind (the four expression-filter tasks, both `snpeff_ann` tasks, both Salmon tasks, the trace, `outputs/`), in the store and in the v0.1.4 release. Nothing in the run directory or the store was changed, nothing was launched. Toolchain reached here: `raft` 1.5.2 (commit `f006cdb`), `nextflow` 26.04.6 build 12646 and Java 21.0.12.1, all from the v0.1.4 release; this container has no `apptainer` and no snpEff.

### Read this first

* **The new bundle is not built yet: snpEff cannot run in this container.** The host script `build_lens_bundle_2.sh` builds and checks it on a compute node in about 15 to 25 min; one RAFT command then imports it into the store. The rerun cannot start before the import.
* **The bundle holds only the rebuilt snpEff database,** at `canis_lupus_familiaris/ROS_Cfam_1.0/lens_bundle/ensembl-116-107-2/snpeff/ROS_Cfam_1.0.107/`. The GTF, both proteomes and both BEDs do not change, so the rerun keeps reading them from `ensembl-116-107-1`, which stays as it is.
* **The self-peptide convention is committed in the development clone:** immuno `d9d7507`, on `canine-lens-v1.9.2`, 25 tests passing. It rides in v0.1.5; the rerun on v0.1.4 does not have it, because on v0.1.4 agretopicity still fails at `blastp` and is ignored.
* **The rerun block is written and tested as far as this container allows.** A fifth overlay points the two parameters at the new snpEff database and the four-dog self-filter proteome; `-resume` then reruns the variant annotation and everything after it, and keeps the alignments and Salmon.

### 1. Bundle `ensembl-116-107-2`: what it holds, and why only the database

* **How the names lose the version.** Ensembl's 107 GTF writes `transcript_id "ENSCAFT00845000212"; transcript_version "1";`, and snpEff 5.4 writes the transcript as `ENSCAFT00845000212.1`; gene IDs in the same ANN entries carry no version, and the GTF's `transcript_id` carries none. So the database is built from a copy of the GTF with ` transcript_version "N";` removed from each of its 1,264,137 lines that carry it (every line but the 31,121 gene lines), by the same `snpEff build -gtf22 -noCheckCds -noCheckProtein` from the same two parents and the same image as `ensembl-116-107-1`. Done here with GNU sed 4.9: same 1,295,263 lines, columns 1 to 8 unchanged, no `transcript_version` left, SHA-256 `d2a78ca4...293a685858`; the host script refuses another result.
* **That snpEff takes the version from `transcript_version` is inferred, not read in snpEff's source.** The host check decides it: if snpEff takes the version from anywhere else, the annotations still carry it and the check fails.
* **Only the database, for three reasons.** The other five files of `ensembl-116-107-1` are what the rerun must read unchanged, so that `-resume` keeps the tasks that read them. A copy would add 569 MB of identical bytes, the reason the Basenji proteome became a build of its own (2026-10-18). And `raft load-reference` finds a file by its bare name anywhere in the store, so a second copy of the GTF or the proteome would make every later bare-name load of them ambiguous; only `ROS_Cfam_1.0.107` becomes ambiguous now, and `raft_setup/REASSEMBLE.md` says so.
* **The check against `silly_kirch`, which the host script runs before it stages anything.** Each clone's supplied VCF is annotated with the new database by the command `snpeff.nf` runs, then `tools/snpeff_salmon_name_match.py` requires three things: every one of the 280 records has the ANN of the run's own annotation with the version removed and nothing else changed; every transcript named is a `Name` in the clone's `quant.sf`; and the expression filter, at the run's own 75th percentile, keeps 86 SNV and 40 indel positions for 9-15, and 87 and 40 for PN62.
* **Measured here on the run's own files with that tool:** it reproduces the filter's logged thresholds (2.383331981536431 for 9-15, 2.3041120403560593 for PN62) and its 0 kept; with the version removed it keeps 86, 40, 87 and 40; all 868 transcripts of the 280 records are in `quant.sf` once the version is removed, against 0 as written. One indel entry names an intergenic region (`ENSCAFG00845009346-ENSCAFG00845009385`), never a `quant.sf` row; the tool counts only transcript features as names.
* **Tested here, with stand-ins for `apptainer` and snpEff:** `tests/test_build_lens_bundle_2.py`, 20 tests, among them that a database that still writes versions fails the check, that a change beyond the name fails it, and that another kept count fails it; `tests/test_snpeff_salmon_name_match.py`, 13, four of them on the run's files. Not run on the host (RAF-AM01).

### 2. The host build, for the user

Run on a Longleaf login node; the first line opens or re-enters the tmux session `bundle2`, the second gives a prompt on a compute node, and the third, typed at that prompt, runs the build. It prints `lens bundle 2: staged /proj/bgvincentlab/users/dbortone/raft_assistant_agent/.staging/lens_bundle-ensembl-116-107-2: 2 files; the check passed for 9-15 PN62; record in .../README.md` when it worked. `exit` then releases the allocation.

```
tmux new -A -s bundle2
srun --pty -p general -t 2:00:00 --cpus-per-task=4 --mem=24g --job-name=lens_bundle_2 bash
bash /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/lens_bundle/build_lens_bundle_2.sh /proj/bgvincentlab/references
```

* **Cost:** one node, 4 cores, 24 GB (snpEff's heap is 16 GB, as for `ensembl-116-107-1`), about 15 to 25 min: the whole `ensembl-116-107-1` build took 9 min 32 s on c0307 on 2026-10-12, and this one adds two annotations of 280 records. Disk: about 3 GB at the peak in `.staging/`, of which the 2.4 GB decompressed genome and the 470 MB GTF copy are removed; the 0.4 GB database and the snpEff image stay. Network: one pull from quay.io.
* **The failures that matter:**
  * `the annotation has N lines with transcript_version, not 1264137`, or `has SHA-256 ..., not d2a78ca4...`: the GTF or the host's sed is not what was tested here. Send me the line.
  * `this command failed` on a `snpeff_salmon_name_match.py` line: the check failed. `.staging/lens_bundle-ensembl-116-107-2.incomplete/check/<clone>/all.txt`, `snvs.txt` and `indels.txt` say which part; `other than by the version: N` above 0, or `in quant.sf as written 0`, means snpEff kept the version some other way. Send me the three files.
  * `this command failed` on the `snpEff ... build` line: `logs/snpeff_build.log` in the same directory.
  * On any failure the `.incomplete` directory stays for reading, and the next run refuses to start until it is moved away.

### 3. The import into the store, for a RAFT session

`tools/import_lens_bundle_2.py`, run in the RAFT assistant's container, refuses unless the staged files match `files.sha256` and the three check files of each clone show the counts above; then it copies `bundle/` to `/references/canis_lupus_familiaris/ROS_Cfam_1.0/lens_bundle/ensembl-116-107-2/`, verifies every checksum again, writes `BUILD.yaml` (two parents, `supersedes: ../ensembl-116-107-1` for `snpeff/ROS_Cfam_1.0.107` only, the commands as run, the image by digest, the check's lines) and `README.md`, and regenerates `index.tsv` with `build_index.py`, then `--check`. It prints the build's path, each file's SHA-256, the SHA-256 of `BUILD.yaml` and the index's lines. Tested on what the stand-in host run stages, into a stand-in store with the store's own `build_index.py` (4 tests in `tests/test_build_lens_bundle_2.py`).

```
python3 /workspace/tools/import_lens_bundle_2.py
```

### 4. The self-peptide convention: immuno `d9d7507`

* **What it does.** A row whose `antigen_source` is `CTA/SELF` (or `CTA`, `SELF`, `SELF-ANTIGEN`, the labels lenstools' report counts as self antigens) gets the peptide itself as its counterpart, with the status `SELF_PEPTIDE`, and is left out of the counterpart FASTA, so no second prediction is made. The counterpart affinity is the row's own, and the proportion is 0.5. A self row with no usable affinity is `NA` with `MUTANT_SCORE_MISSING` or `SCORE_NOT_POSITIVE`. Indel rows and every other source keep 1 with `BY_CONVENTION_NO_COUNTERPART_<source>`, as `d1f066b` wrote.
* **Tested:** immuno `tests/test_canine_agretopicity.py`, 25 passed (18 before), under the release's Nextflow and Python 3.9.25; with the self-peptide branch disabled, 8 of them fail. The stock `tests/test_immuno.py`: 6 passed, 3 skipped. `dev_clone/clone_commits.tsv` names `d9d7507a42fc3869370679f1a1cc2486883941c8` for immuno.
* **The after-run check knows it:** `tools/agretopicity_check.py` has an eighth check (a self row is `SELF_PEPTIDE`, 0.5, both affinities the report's own, or `NA` with one of the two reasons); its 21 tests pass, among them the run of the clone's real processes, now with a `CTA/SELF` row.

### 5. The rerun of `lens_01` on v0.1.4

#### The fifth overlay: `lens.canine.reference_rerun.v0_1_4.config`

* **Two lines, both parameters of the assembly's `main.nf`:** `annot_tool_ref` of the variant annotation names `references/ensembl-116-107-2/ROS_Cfam_1.0.107`, and `pep_ref` of the mutant-peptide filter names the four-dog file (`...Dog10K_Boxer_Tasha-116.Basenji_breed-1.1-116.pep.gencode_headers.fa`, proteome build `ensembl-116-107-1` of 2026-10-18). This is the configuration entry and the references link that the four-dog item left unwritten (B39).
* **Why an overlay and not `lens.canine.config`:** the run reads the parameters assembled into its `main.nf` on 2026-10-17; a value set in a `-c` file takes precedence over `main.nf`'s own `params.x = ...` line, so no reassembly is needed.
* **The links are made by `raft load-reference`, which also adds each store path to the run's `mounts.config`,** so the containers can see it. The database goes under `--sub-dir ensembl-116-107-2`, so it keeps its directory name `ROS_Cfam_1.0.107`, which `snpeff.nf` passes to snpEff as the genome, and `silly_kirch`'s link to `ensembl-116-107-1` stays as the run read it. Tried here with RAFT 1.5.2 in a sandbox: both links made where the overlay names them, both store paths added to `mounts.config`, and a second load of the same file refused with `already exists within the project. Ignoring load request.`
* **Tested** (`tests/test_reference_rerun_overlay.py`, 9 tests): on a toy that sets and reads the two parameters as the assembly does, under the release's Nextflow, the overlay's values win over `main.nf`'s, and `-resume` with the overlay added reruns the annotation, the expression filter and the mutant-peptide filter while the two tasks that read neither stay `CACHED`. `nextflow config` on the real assembly with all seven `-c` files and `-profile longleaf,raft_scaling` exits 0 and shows both values. Not on LENS and not on the host (RAF-AM01).

#### The block

Superseded by the block in "The extended provenance capture and the revised `lens_01` rerun block" below, which moves both captures into the allocation and adds one after the rerun.

Run on a Longleaf login node, only after the import has printed its build path. Three pieces:

* **The checks, the capture of `silly_kirch` and its outputs, and the allocation, pasted together.** Right: `squeue` lists no `nf-` job; `ls` prints the `BUILD.yaml` path (if it answers `No such file or directory`, stop: the import has not been done); the capture prints `capture_run_provenance: wrote .../provenance/lens_01/silly_kirch-<time>` and `run silly_kirch, status OK`; `cp` prints nothing (`Invalid cross-device link` means stop); `srun` gives a prompt on a compute node.
* **The environment and the two links, pasted together at the compute node's prompt.** Right: the two `load-reference` lines print RAFT's banner and nothing else; `ls -l` prints two links, one to `.../lens_bundle/ensembl-116-107-2/snpeff/ROS_Cfam_1.0.107` and one to `.../proteome/ensembl-116-107-1/...Basenji_breed-1.1-116.pep.gencode_headers.fa`. `Cannot find` means the store path is wrong; `already exists within the project` on a second paste is harmless.
* **The `raft run` line, typed alone.** When Nextflow has exited and you have read its last lines, `exit` releases the allocation.

```
tmux new -A -s lens01
squeue -u $USER
ls /proj/bgvincentlab/references/canis_lupus_familiaris/ROS_Cfam_1.0/lens_bundle/ensembl-116-107-2/BUILD.yaml
bash /proj/bgvincentlab/users/dbortone/raft_assistant_agent/tools/capture_run_provenance.sh /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01 lens_01 --outputs
cp -rlL /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01/projects/lens_01/outputs /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01/outputs.silly_kirch
srun --pty -p general -t 1-00:00:00 --cpus-per-task=8 --mem=32g --job-name=lens01_driver bash
# ---- end of the login-node lines. At the compute node's prompt, paste the next seven together.
source /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.4/env/venv/bin/activate
unset JAVA_HOME NXF_JAVA_HOME NXF_VER
export NXF_OPTS='-Xms1g -Xmx24g'
cd /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01
raft load-reference --project-id lens_01 --file /proj/bgvincentlab/references/canis_lupus_familiaris/ROS_Cfam_1.0/lens_bundle/ensembl-116-107-2/snpeff/ROS_Cfam_1.0.107 --sub-dir ensembl-116-107-2
raft load-reference --project-id lens_01 --file /proj/bgvincentlab/references/canis_lupus_familiaris/ROS_Cfam_1.0/proteome/ensembl-116-107-1/Canis_lupus_familiaris.self_filter.ROS_Cfam_1.0-107.UU_Cfam_GSD_1.0-116.Dog10K_Boxer_Tasha-116.Basenji_breed-1.1-116.pep.gencode_headers.fa
ls -l projects/lens_01/references/ensembl-116-107-2/ROS_Cfam_1.0.107 projects/lens_01/references/Canis_lupus_familiaris.self_filter.ROS_Cfam_1.0-107.UU_Cfam_GSD_1.0-116.Dog10K_Boxer_Tasha-116.Basenji_breed-1.1-116.pep.gencode_headers.fa
# ---- then type the next line alone.
raft run --project-id lens_01 --profile longleaf -k --nf-params='-c /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/lens.canine.ignore_errors.config -c /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/lens.canine.blastp_ignore.v0_1_4.config -c /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/lens.canine.bwa_index_resources.config -c /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/lens.canine.bcftools_view_ignore.v0_1_4.config -c /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/lens.canine.reference_rerun.v0_1_4.config -c /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/raft_setup/longleaf.profile.config -c /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lineage.config'
```

* **What it keeps from the restart block of 2026-10-18:** the tmux line, the four overlays (the `bcftools_view` one of `b3450d9` among them), the profile, `lineage.config`, `-k` and the allocation. **What it adds:** the capture with `--outputs` and the hard-link copy `outputs.silly_kirch` first, since the capture names the run on the last line of `history`, which the rerun replaces, and the rerun republishes into `outputs/` over `silly_kirch`'s links; the two links; the fifth overlay.

#### What reruns and what comes from the cache

* **From the cache, as on `silly_kirch`:** the sample-sheet and supplied-variant intake, allele standardisation, both genome indexes (taken as stored), `fastp`, both `star_map` and their sorts, the BAM indexes, `gffread`, both Salmon counts, the ERV coverage, the self-antigen arm up to its peptides, the GC wiggle.
* **Run again because they read the new database or what it produced:** both `snpeff_ann` (about 1 min each), the four SnpSift filters, the variant-specific VCFs, the joins, and the four expression filters, which now keep 86, 40, 87 and 40 positions.
* **Run for the first time on this project, because the filter now passes something:** the SNV and indel peptide steps of stages 23 and 24 (`tx_list_to_norm_and_tumor_cds_fastas`, `lenstools_make_snv_peptides_context`, `lenstools_get_3prime_seq_bed`, `samtools_faidx_fetch_3prime`, `lenstools_make_indel_peptides_context`) and their read-support counts in stage 32. None of them has run on dog before, so these are where a new failure would come from.
* **Run again on the larger peptide pool:** peptide pooling, both MHCflurry predictions, the 500 nM cut, the mutant-peptide filter (now against four dog proteomes), the read-support combine, and agretopicity's input file.
* **Failed and ignored again, as on `silly_kirch`:** both `star_index_virus`, both `bcftools_view`, both `starfusion_mm` and both `blastp`. Nextflow reruns a failed task on every resume, so each appears once more, ignored once.
* **Time: estimated 30 to 90 min from the `raft run` line,** not measured. Every task after Salmon took 30 s to 2 min on `silly_kirch`, Slurm's queue wait included, and the chain from annotation to agretopicity is about 20 tasks deep; the new peptide and read-count steps are of the same kind. All 20 images are on disk, so no image conversion waits.
* **Cost:** the driver, 8 cores and 32 GB on one node for the length of the run, released by `exit`; then small tasks, MHCflurry's the largest, on up to two nodes at a time. Disk: tens of MB in `work/`.

#### What a correct run looks like

* **RAFT prints the Nextflow command first:** `-profile longleaf,raft_scaling`, `-resume`, and seven `-c` paths (the six above and `.raft.sample-multipliers.config`, which RAFT adds itself).
* **Within a few minutes, in `projects/lens_01/logs/.nextflow.log`:** `[skipping] Stored process` for `star_index` and `bwa_mem2_index`; `Cached process` for both `star_map` and both `salmon_aln_quant`; `Submitted process > ...snpeff_ann` for both clones.
* **Once the expression filters have run, the four published filter outputs hold 86, 40, 87 and 40 records.** This line, on the login node from any directory, prints one count per clone and kind:

  ```
  for c in 9-15 PN62; do for k in snvs indels; do echo "$c $k $(grep -vc '^#' /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01/projects/lens_01/outputs/samples/Hess_DH82_Neoantigen_2026/$c/ar-$c/lenstools_filter_expressed_variants/Hess_DH82_Neoantigen_2026-$c-ar-$c.supplied_som_vars.annot.sfilt.$k.expfilt.vcf)"; done; done
  ```

* **A correct end:** Nextflow exits 0; `history` gains a line with `OK`; the log ends `Execution complete -- Goodbye` with no `Session aborted`; the eight expected failures above, each ignored once; and each clone's MHCflurry table holds mutation peptides. This line prints each table's rows and distinct identifiers; `silly_kirch`'s were 5,106 rows and 3 identifiers for 9-15 and 3,856 and 2 for PN62, all self antigens, and each SNV or indel variant adds an identifier of its own:

  ```
  for c in 9-15 PN62; do f=/proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01/projects/lens_01/outputs/samples/Hess_DH82_Neoantigen_2026/$c/ar-$c/mhcflurry/Hess_DH82_Neoantigen_2026-$c-ar-$c.mhcflurry.version.csv; echo "$c $(tail -n +3 $f | wc -l) rows, $(tail -n +3 $f | cut -d, -f1 | sort -u | wc -l) identifiers"; done
  ```

* **Then, as after `silly_kirch`:** `exit`; the capture with `--outputs` for the new run, and a hard-link copy named after it.

#### What means stop

Press Ctrl+C and send me the log, or the task directory it names, if:

* **`snpeff_ann` is `Cached`:** the overlay did not take, and the run would repeat `silly_kirch`.
* **`star_map` or `salmon_aln_quant` is `Submitted`:** the cache was not found (not wrong, but an hour lost and a sign that something changed).
* **A filter output holds 0 records, or the count line prints 0:** the names still do not match.
* **A task of the SNV or indel arm, of read support or of pooling fails and shows `Execution is retried`:** a step that has never run on dog failed on its own account. Only the eight tasks above are ignored; RAFT retries any other and then ends the run.
* **`Unknown configuration profile: 'longleaf'`, a `-c` file not found, or `terminated for an unknown reason`** for a job `squeue` still lists.
* **At prediction, `mhcflurry_predict` exits 1** with `allele returned empty scores: <allele>` or `allele removed by the dash filter: <allele>`.

### Decisions taken here, and why

* **The bundle holds only the snpEff database;** "Bundle `ensembl-116-107-2`: what it holds" gives the three reasons. If the user wants a complete bundle, a version 3 holding the other five files as copies is the alternative; their checksums would not change.
* **The SnpSift and expression-filter checks run on the host, before staging,** so that a bundle the store receives has already been shown to give the counts the rerun is for.
* **`raft load-reference --sub-dir` and an overlay, not a hand-made link or a reassembly:** `load-reference` is RAFT's built-in for placing a reference and also binds it for the containers (RAF-U13); the overlay leaves the v0.1.4 assembly as `silly_kirch` ran it.

### What stands between here and a rerun that makes mutation peptides (2026-10-19, twenty-sixth list)

1. **Run the host build** ("The host build, for the user"). The user.
2. **Import the bundle** ("The import into the store, for a RAFT session"). RAFT, in a session the user or the Meta-Agent starts once the build has printed its `staged` line.
3. **Run the rerun block** ("The rerun of `lens_01` on v0.1.4"). The user.
4. **Whether in-frame indel rows keep 1 by convention or get a flank counterpart.** The user, before the v0.1.5 cut.
5. **Whether the tumour-variant merge guard rides in v0.1.5,** and whether the v0.1.5 reassembly takes the new database and the four-dog file as the rerun does. The user, by items to RAFT.
6. **Cut v0.1.5 and reassemble.** The user.

## The extended provenance capture and the revised `lens_01` rerun block (2026-10-19)

A Meta-Agent item of 2026-10-19 (`project-manager-Hess_DH82_Neoantigen_2026`), before other work: the user chose (B5, question Q24) to close every provenance gap that can be read on the host, and to carry the commit each image was built from as a stated limitation. Toolchain reached here: `raft` 1.5.2 (commit `f006cdb`); the release's `nextflow` launcher does not start here (`java: command not found`). Nothing was started, and the run directory was only read through its read-only bind.

### Read this first

* **`capture_run_provenance.sh` now records four of the five gaps in full and the fifth in part.** A new helper beside it, `tools/provenance_hashes.py`, reads every file once and writes the checksums.
* **Tested on `silly_kirch` here, with the capture written to scratch: 845 s, exit 0, its manifest verifies.** 2,063 distinct files were read. The host has not run it yet.
* **The rerun block now runs the capture twice inside the allocation:** once for `silly_kirch` before the rerun and once for the new run after it.

### The five gaps

* **Content checksums of the published outputs: closed.** `outputs.tsv` now follows each link to its file, expands a link to a directory into its files, and records the resolved path, size and SHA-256. `silly_kirch`: 1,258 files (4 real files, 54 links to files, 2 links to directories holding 1,200 files), none missing.
* **The workflow configuration clone's commit: closed.** `workflow_configs.tsv` lists each git clone directly in the project: `lens-human-fastqs` at `080655350dea1ba1c854b12c6712bb4ece92c816`, origin the RAFT GitLab group's `lens-human-fastqs.git`, no uncommitted files. It also lists `rftpkgs`, a repository RAFT creates with no commit (`none`).
* **Content checksums of the inputs: closed.** `inputs.sha256.tsv` holds the SHA-256 of every file a link in `references/` or `inputs/` reaches, directories expanded: 100 files, 38 GB, none missing. The four FASTQs' checksums equal those in `projects/Hess_DH82_Neoantigen_2026/clone_fastqs.sha256`.
* **Content checksums beside the lineage records: closed for every file that still exists.** `lineage_sha256.tsv` puts the SHA-256 now beside each checksum Nextflow's lineage store holds (FileOutput records, each TaskRun's path inputs, each WorkflowRun's script files), with the run that wrote the record. `silly_kirch`'s store: 2,385 rows across `berserk_snyder`, `extravagant_einstein` and `silly_kirch`. Ten are `missing`: eight are the `NO_CANINE_BUILD` placeholders, which never existed, and two name `supplied_som_vars.tsv` by its host path, which this image reaches by another path. On the host both of those resolve. A checksum taken now matches what the run read only if nothing has changed the file since, which the SHA-256 cannot show by itself; the recorded size beside the current size is the one cross-check the record allows.
* **Image digests: recorded in every form this host holds; the source commit cannot be read here.** Details in the next section.

### The forms of image digest available on the host

The contract's "container digest" can mean one of three things. The capture now records each one that exists, in `images.tsv`:

* **a. The SHA-256 of the image file that ran: all 20 images.** It names the exact bytes Apptainer executed, and nobody else can reproduce it from a registry: the conversion to SIF is done locally.
* **b. The registry digest the image was pulled by: 1 of 20.** Apptainer writes the reference it pulled into the SIF's definition-file section (`from:`). Only MHCflurry was pulled by digest: `spvensko/mhcflurry@sha256:958ab01e15c5648e8c4c8667ad483b6ec528122f6ffcef1a3e49bda95e9a279b`. The other 19 name a tag, such as `quay.io/biocontainers/star:2.7.10a--h9ee0642_0`, which the capture records as `pulled_from`.
* **c. The name of an Apptainer cache entry holding the same bytes: none found here.** Apptainer keeps a pulled SIF under `oci-tmp/`, named from the image digest it resolved at pull time. RAFT points `APPTAINER_CACHEDIR` at `imgs/` unless one is set already, and `imgs/` holds no cache. The host capture also searches `$APPTAINER_CACHEDIR`, `$SINGULARITY_CACHEDIR`, `~/.apptainer/cache` and `~/.singularity/cache`, and `images_cache_searched.txt` says which existed. Whether such a name is the registry's manifest digest has not been checked here: neither Apptainer nor a cache is reachable from this image.
* **Not recorded: the commit each image was built from.** Nothing in the SIF holds it. The `org.opencontainers.image.revision` label in three images is their base image's, not theirs: `micromamba-docker` for `lenstools`, Anaconda's `docker-images` for `mhcflurry` and `subjoin`. That stays the user's stated limitation.
* **Not recorded: a registry's digest for each tag today.** It would need the network, and a tag can be moved after a pull, so it would not prove which bytes ran.

### What the capture costs

* **About 15 minutes and no extra node.** 845 s here, four reading threads, for about 150 GB of distinct files: the lineage store's BAMs, the stored STAR index, the FASTQs and the reference builds. The capture directory itself is 26 MB.
* **It runs inside the driver's allocation** in the block below, so it does not load a login node.

### The revised block

Run from a Longleaf login node, after the import of bundle `ensembl-116-107-2` (done 2026-10-19 by this session; the `ls` line confirms it). Four pieces:

* **The login-node lines, pasted together.** Right: `squeue` lists no `nf-` job; `ls` prints the `BUILD.yaml` path (`No such file or directory` means stop); `srun` gives a prompt on a compute node.
* **The capture of `silly_kirch`, the hard-link copy, the environment and the two links, pasted together at the compute node's prompt.** The capture takes about 15 minutes and prints `capture_run_provenance: wrote /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01/provenance/lens_01/silly_kirch-<time>`, then `run silly_kirch, status OK; 95 modules; 20 images used; 7 -c files; lineage kept; 100 input files, 2385 lineage files and 1258 output files hashed; lens-human-fastqs rftpkgs clones`. `provenance_hashes.py failed` or a Python traceback means stop before `raft run`. `cp` prints nothing (`Invalid cross-device link` means stop). The two `load-reference` lines print RAFT's banner and nothing else; `ls -l` prints the two links.
* **The `raft run` line, typed alone.**
* **When Nextflow has exited and you have read its last lines, the second capture and the second hard-link copy, pasted together.** The capture names the new run, reads about as much again, and prints `run <new name>, status OK`. Then `exit` releases the allocation.

```
tmux new -A -s lens01
squeue -u $USER
ls /proj/bgvincentlab/references/canis_lupus_familiaris/ROS_Cfam_1.0/lens_bundle/ensembl-116-107-2/BUILD.yaml
srun --pty -p general -t 1-00:00:00 --cpus-per-task=8 --mem=32g --job-name=lens01_driver bash
# ---- end of the login-node lines. At the compute node's prompt, paste the next nine together.
bash /proj/bgvincentlab/users/dbortone/raft_assistant_agent/tools/capture_run_provenance.sh /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01 lens_01 --outputs
cp -rlL /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01/projects/lens_01/outputs /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01/outputs.silly_kirch
source /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.4/env/venv/bin/activate
unset JAVA_HOME NXF_JAVA_HOME NXF_VER
export NXF_OPTS='-Xms1g -Xmx24g'
cd /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01
raft load-reference --project-id lens_01 --file /proj/bgvincentlab/references/canis_lupus_familiaris/ROS_Cfam_1.0/lens_bundle/ensembl-116-107-2/snpeff/ROS_Cfam_1.0.107 --sub-dir ensembl-116-107-2
raft load-reference --project-id lens_01 --file /proj/bgvincentlab/references/canis_lupus_familiaris/ROS_Cfam_1.0/proteome/ensembl-116-107-1/Canis_lupus_familiaris.self_filter.ROS_Cfam_1.0-107.UU_Cfam_GSD_1.0-116.Dog10K_Boxer_Tasha-116.Basenji_breed-1.1-116.pep.gencode_headers.fa
ls -l projects/lens_01/references/ensembl-116-107-2/ROS_Cfam_1.0.107 projects/lens_01/references/Canis_lupus_familiaris.self_filter.ROS_Cfam_1.0-107.UU_Cfam_GSD_1.0-116.Dog10K_Boxer_Tasha-116.Basenji_breed-1.1-116.pep.gencode_headers.fa
# ---- then type the next line alone.
raft run --project-id lens_01 --profile longleaf -k --nf-params='-c /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/lens.canine.ignore_errors.config -c /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/lens.canine.blastp_ignore.v0_1_4.config -c /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/lens.canine.bwa_index_resources.config -c /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/lens.canine.bcftools_view_ignore.v0_1_4.config -c /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/lens.canine.reference_rerun.v0_1_4.config -c /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/raft_setup/longleaf.profile.config -c /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lineage.config'
# ---- when Nextflow has exited, paste the next two together, then type exit.
bash /proj/bgvincentlab/users/dbortone/raft_assistant_agent/tools/capture_run_provenance.sh /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01 lens_01 --outputs
cp -rlL /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01/projects/lens_01/outputs /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01/outputs.$(tail -n 1 /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01/projects/lens_01/logs/.nextflow/history | cut -f3)
```

* **What changed from the block of the bundle section:** the capture of `silly_kirch` and its hard-link copy moved from the login node into the allocation, ahead of `raft run`, because the capture now reads about 150 GB; a second capture and a hard-link copy named after the new run come after it. The checks, the links, the five overlays, the profile, `lineage.config`, `-k`, what reruns and what a correct run looks like are unchanged; "What reruns and what comes from the cache", "What a correct run looks like" and "What means stop" above still apply.
* **The allocation holds a day;** the captures add about half an hour to the 30 to 90 minutes estimated for the rerun.

### What stands between here and a rerun that makes mutation peptides (2026-10-19, twenty-seventh list)

1. **Run the revised block.** The user. An inbox item that arrived during this session, not yet done, asks for hard links to `silly_kirch`'s STAR alignments to be added to this block before the `raft run` line; a later RAFT session gives the block again with them.
2. **Say which form of image digest the contract's "container digest" means.** The user, reading the forms above.
3. **Whether in-frame indel rows keep 1 by convention or get a flank counterpart.** The user, before the v0.1.5 cut.
4. **Whether the tumour-variant merge guard rides in v0.1.5,** and whether the v0.1.5 reassembly takes the new database and the four-dog file as the rerun does. The user, by items to RAFT.
5. **Cut v0.1.5 and reassemble.** The user.

## The Ensembl release-116 dog variation file in the store (2026-10-19)

A Meta-Agent item of 2026-10-19 (`project-manager-Hess_DH82_Neoantigen_2026`): the user chose (B2, question Q22) to have step 09, the known-variation lookup, read a local Ensembl variation file instead of the REST service.

* **Imported: `/proj/bgvincentlab/references/canis_lupus_familiaris/ROS_Cfam_1.0/variation/ensembl-116/`.** `BUILD.yaml` and `README.md` beside the two files; the store's index regenerated (21 builds) and its check passes.
  * `canis_lupus_familiaris.vcf.gz`: 525,265,939 bytes, SHA-256 `28db0ff904e817c126f6f7512246b5a25d5a367fad94198b335940531f5d0a5f`, 54,413,281 records on 359 contigs.
  * `canis_lupus_familiaris.vcf.gz.csi`, Ensembl's own index: 1,364,230 bytes, SHA-256 `e56a794354dd5c368af7463cdbd6e516e55da8b524b367781f32325762972028`.
  * Ensembl's `sum` and block count (`26965 512956`, `28050 1333`) matched both files in staging, `gzip -t` passed, and the SHA-256 was computed again on the copies in the store.
* **The contig names match what step 09 reads: `1` to `38` and `X`, no `chr` prefix.** The lift audit of the lifted candidate VCF (`A007`, `characterization/lift_audit.tsv`) names its targets the same way in `Ensembl_Target`; all 38 contigs it uses are in the file. The VCF has no `##contig` header lines and no `MT` records.
* **The header confirms the release and assembly:** `source=ensembl;version=116`, reference `https://ftp.ensembl.org/pub/release-116/fasta/canis_lupus_familiaris/dna/`, the directory the ROS_Cfam_1.0 genome build in the store came from.
* **Only the short-variant VCF was fetched,** not the `incl_consequences` or structural-variant files beside it.

## The tumour-variant merge guard, the uncut pair table and the STAR alignments of `silly_kirch` (2026-10-20)

Three Meta-Agent items (`project-manager-Hess_DH82_Neoantigen_2026`), when convenient: the guard on the tumour-variant merge for v0.1.5 (the user, 2026-10-19), the STAR RNA alignments of `silly_kirch` kept as files by hard link (the user, 2026-10-19, B31), and the predicted pair table before the 500 nM cut published in v0.1.5 (the user, 2026-10-20, B31). Read in the run directory through its read-only bind (`logs/trace-20261019-34200475.txt`, the task directories), in the development clone and in the job system's `agents.yaml`. Nothing was launched, and nothing in the run directory or the store was changed. v0.1.5 was not cut. Toolchain reached here: `raft` 1.5.2 (commit `f006cdb`), `nextflow` 26.04.6 build 12646 and Java 21.0.12.1, all from the v0.1.4 release; this image has no `bcftools`, `samtools`, `rev` or `apptainer`.

### Read this first

* **The guard is committed in the development clone: seq_variation `ce32575`.** Supplied variants skip the tumour-variant merge without a task; variants that name a tumour DNA run are merged as before. 7 new tests pass, and the commit before the guard fails on lens_01's input in the control.
* **The uncut pair table is published in the development clone: lenstools module `7d348b1`,** as `<run>/mhcflurry/<dataset>-<patient>-<run>.annot.pmhcs.tsv`, by copy. Run here on `silly_kirch`'s own inputs, it reproduces that run's uncut table (5,106 and 3,856 pairs) and its cut table (81 and 151) byte for byte.
* **The lenstools module is a fifth repository the v0.1.5 cut takes from the clone.** `dev_clone/clone_commits.tsv` names it; the cut's checks (on the branch, descends from the fork point, clean tree) hold for all five.
* **The STAR alignments are kept by one script:** eight files, 10.4 GB, hard links into `star_alignments.silly_kirch/` beside `outputs.silly_kirch`, verified against SHA-256 taken here. It was written into the rerun block before `raft run`, but the user ran the rerun (`extravagant_faraday`, 00:52 UTC) from the earlier block while this was written; the alignments came from the cache untouched, so the script now runs as one line on its own. Not yet run on the host (RAF-AM01).
* **The analysis agent reads them at `/project_raft/lens_01/star_alignments.silly_kirch/`;** no bind is missing.

### 1. The tumour-variant merge guard: seq_variation `ce32575`

* **What it does.** `germ_and_som_vars_to_tumor_vars` sends to `bcftools_view` only the somatic VCFs whose run names a tumour DNA run, read as `bcftools_view` reads it: the run split on `+`, one part starting `ad-`. The others, which are the supplied variants keyed to `ar-9-15` and `ar-PN62`, start no merge task, and the Nextflow log says so per clone (`germ_and_som_vars_to_tumor_vars: Hess_DH82_Neoantigen_2026/9-15/ar-9-15 names no tumour DNA run (ad-); its tumour-variant merge is skipped`). Both merge tools (`bcftools`, `jacquard_merge`) take it.
* **What reads only its output is skipped with it:** `htslib_bgzip`, `bcftools_reheader_somatic`, `bcftools_index` and the rest of the merge start no task. `tumor_vars` is empty, as it was on `silly_kirch` when `bcftools_view` failed and was ignored (no DNA normal, so the germline side of the join is empty), so `alns_to_rna_procd_alns`, `make_phased_tumor_vars` and the self-antigen arm see what they saw then. The neoantigen arm reads the supplied tumour VCF directly (lens `f3bada5`), not `tumor_vars`.
* **With a tumour DNA run, unchanged:** the step runs, and a failure in it stops the run under RAFT's error strategy, because no overlay ignores it on v0.1.5.
* **Tested** (`tests/test_canine_tumor_variant_merge_guard.py` in seq_variation, 7 passed, Nextflow 26.04.6 locally, stand-ins for `bcftools`, `bgzip` and `rev`):
  * lens_01's shape (two clones, supplied VCFs on their RNA runs, no germline VCF), with each merge tool: exit 0, no task at all, `tumor_vars` empty, the log line for each clone;
  * the control: the commit before the guard (`e0b9f49`) on the same input fails at `bcftools_view`;
  * an `ad-` run (`nd-P1+ad-P1`): `bcftools_view` runs with `--samples D-P1-ad-P1`, and bgzip, reheader and index follow;
  * a run with both kinds: only the `ad-` run is merged;
  * an `ad-` run whose `bcftools_view` fails: the run stops, and nothing after it starts;
  * `ar-ad-P1`, a run whose name holds `ad-` but no part that starts with it: skipped, as `bcftools_view` would read it.
  * The other seq_variation tests: 9 and 2 passed; the stock runtime test is skipped here (needs Apptainer).
* **Whether a run configured like `lens_01` reaches the peptide steps without the overlay: shown for the merge subworkflow, not for the whole pipeline.** The tests run the clone's own `germ_and_som_vars_to_tumor_vars` on `lens_01`'s channels; no task fails and nothing reaches the neoantigen arm through it. That the arm then runs from the supplied VCF is lens `f3bada5`'s path, which `silly_kirch` ran. The whole pipeline on dog cannot run in this image (no Apptainer); the first v0.1.5 run is where it is seen, and the sign is in "The v0.1.5 launch notes".

### 2. The uncut pair table: lenstools module `7d348b1`

* **The table already existed in every run, unpublished.** `lenstools_annotate_pmhcs` joins each scored pair to its peptide's metadata from the pooled FASTA and writes `<dataset>-<patient>-<run>.annot.pmhcs.tsv`, then keeps the rows below `binding_affinity_threshold` in `.annot.pmhcs.hi_aff.tsv`, which every later stage reads. Only the cut table travelled on.
* **The change is one `publishDir` line:** pattern `*.annot.pmhcs.tsv`, mode `copy`, to the clone's `mhcflurry/` folder. The process script, the cut, and what the workflow reads are unchanged, and `publishDir` is not in a task's hash, so `-resume` keeps the task.
* **Name and path in a run's outputs:** `projects/lens_01/outputs/samples/Hess_DH82_Neoantigen_2026/<patient>/ar-<patient>/mhcflurry/Hess_DH82_Neoantigen_2026-<patient>-ar-<patient>.annot.pmhcs.tsv`, beside `...mhcflurry.version.csv`. The name is the one the stage itself gives the file.
  * "Beside each clone's MHCflurry table" is read as the same folder. If it meant beside that folder, the alternative is `<run>/lenstools_annotate_pmhcs/`, the workflow's folder-per-process naming; a change of one path.
* **Its columns:** `identity`, `peptide`, `allele`, the four MHCflurry scores with their percentiles, then `antigen_source`, `pep_context` and `transcript_id`. A pair above 500 nM is linked to its variant by `identity` and `pep_context`, and to its gene by `transcript_id`. Unlike the published MHCflurry file, it has no version line before the header.
* **Tested** (`tests/test_canine_uncut_pmhcs.py` in the lenstools module, 5 passed, Nextflow 26.04.6 locally; the image's `/opt/lenstools/lenstools.py` is replaced by the lenstools source beside the clone, `5ee0b82`, with its third-party imports stubbed, since `annotate-pmhcs` uses none):
  * every pair of the stage's input is published, with its transcript and source, as a regular file, not a link;
  * the cut table holds exactly the pairs below 500 nM and is not published beside it;
  * the process differs from the fork point (`deba200`) only by the `publishDir` line and its comment;
  * on `silly_kirch`'s own inputs (`aggregate_pmhc_summaries` and `combine_peptide_fastas` of both clones), the published table and the cut table equal the run's own byte for byte: 5,106 and 81 rows for 9-15, 3,856 and 151 for PN62. So the published table has every pair MHCflurry scored, and the source run here is the code the image ran for this step.
  * The stock `tests/test_lenstools.py`: 13 passed.

### 3. The STAR alignments of `silly_kirch` as files

* **The folder:** `/proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01/star_alignments.silly_kirch/`, beside `outputs.silly_kirch`.
* **The files, each a hard link to the file the named task wrote** (task directories from `trace-20261019-34200475.txt`, under `projects/lens_01/work/`):

| file in the folder | task, work directory | bytes | SHA-256 |
|---|---|---|---|
| `Hess_DH82_Neoantigen_2026-9-15-ar-9-15.star_aligned.sorted.bam` | `star_samtools_sort`, `cc/e75c22f24b22b669e0418b14e21f71` | 5,081,064,969 | `a61927103405f083f953fc19ed3ae76b9932c84b98e450b94788e2b8e6091037` |
| `Hess_DH82_Neoantigen_2026-9-15-ar-9-15.star_aligned.sorted.bam.bai` | `samtools_index_rna`, `fd/b9df45ad8245072f85dcec08cea79e` | 3,408,040 | `8246222c66e11d315c91f50bf866932412d09b9bbb70a8e866354ed5fbef41a4` |
| `Hess_DH82_Neoantigen_2026-9-15-ar-9-15.SJ.out.tab` | `star_map`, `b9/23169af1fc7c2fc03f472957f0718b` (`SJ.out.tab`) | 11,180,760 | `29b1007cfc5f5da7311cc6594cd96a50bf0606be77977670ee10d7dcbf900574` |
| `Hess_DH82_Neoantigen_2026-9-15-ar-9-15.Log.final.out` | `star_map`, the same | 2,035 | `8e6858ecf13045f7181abd75733f80f01cfd3f8795e2799dda63c1337b0cac2f` |
| `Hess_DH82_Neoantigen_2026-PN62-ar-PN62.star_aligned.sorted.bam` | `star_samtools_sort`, `af/9deb9498cbbb758bc0327cf4de2d1e` | 5,301,895,836 | `bf21cc7e47214687e9eb828b17935a2eafeee8335e98ec512f1c25d63ce7f641` |
| `Hess_DH82_Neoantigen_2026-PN62-ar-PN62.star_aligned.sorted.bam.bai` | `samtools_index_rna`, `f9/cd03073266d5169ac03c785f1151a8` | 3,185,688 | `2c18e9e98efaa478a0afc39e12fc4bae02fd73bbb73095b058f989d2f6ebc5e2` |
| `Hess_DH82_Neoantigen_2026-PN62-ar-PN62.SJ.out.tab` | `star_map`, `99/f232ae0dc7a293e258befabe0fb3f4` (`SJ.out.tab`) | 10,033,328 | `49079d2df35fa3a05e4ea2af7980ddabaee5b647ceefd2de176c2607276333bb` |
| `Hess_DH82_Neoantigen_2026-PN62-ar-PN62.Log.final.out` | `star_map`, the same | 2,035 | `20f793551340b9e915ede2d3e05f836c338a7aac9a29e05b488da43e02a04fd6` |

* **Why these files:**
  * **The BAM is the one every later step read:** `star_samtools_sort` re-sorts STAR's own `Aligned.sortedByCoord.out.bam` with `samtools sort` (the same reads, recompressed: 5.1 GB against 6.6 GB), and both index tasks index it. STAR's own BAM is not linked: it holds the same alignments and has no index.
  * **The index is `samtools_index_rna`'s;** `samtools_index_procd` made a byte-identical one. Both were written after the BAM, so a reader does not warn that the index is older.
  * **The junction file is STAR's `SJ.out.tab`,** each clone's splice junctions with their unique and multi-mapping read counts; the molecule-level check can read the EPB41L3 junctions from it without the BAM. It is renamed with the clone's prefix, since STAR names it alike for both. STAR wrote no chimeric junction file: the run did not ask for one.
  * **`Log.final.out`** is STAR's mapping summary, 2 kB each, kept so a reader can see the mapping rate without the run.
  * **Not linked:** the transcriptome BAMs (`Aligned.toTranscriptome.out.bam`, 9.0 GB for 9-15), which hold no intron-spanning alignment and are what Salmon read.
* **SHA-256 were taken here,** read from the task directories through the read-only bind; the extended provenance capture hashes `outputs/`, which holds no BAM, so it does not cover these. The script writes them as `SHA256SUMS` in the folder and checks every link against them with `sha256sum -c`, so a correct run on the host proves the folder holds the bytes measured here.
* **The script:** `projects/Hess_DH82_Neoantigen_2026/star_alignments/link_star_alignments.sh`, with its table `star_alignments.silly_kirch.tsv` beside it. It checks every source exists as a regular file of the recorded size before making anything, makes each link with `ln`, keeps a link that already names the same file on a second run and refuses any other file in the way, writes `SHA256SUMS` and `SOURCES.tsv` (each link's source in `work/` and its inode), then verifies. Tested here on a stand-in run (`tests/test_link_star_alignments.py`, 10 passed, two of them against the real run's sizes and links); not yet run on the host.
* **What the rerun can do to them: nothing.**
  * The rerun takes `star_map`, its sort and both index tasks from the cache (`-resume`), so their task directories are read and not written.
  * Had the cache missed, Nextflow would write new task directories and leave these as they are; Nextflow does not delete task directories, `cleanup` is not set, and the block does not pass `--delete-intermediates`, the only `raft run` option that cleans.
  * A hard link is a second name for the same file, so removing the `work/` entry later (by `raft clean --execute` or by hand) leaves the folder's file in place. Only a write into the file itself would change it, and no task writes into another task's output; `SHA256SUMS` would show it.
  * The v0.1.5 reassembly moves the whole `lens_01` directory aside under a new name; the folder moves with it, and its path changes to the new name.
* **The analysis agent reads the folder at `/project_raft/lens_01/star_alignments.silly_kirch/`.** Its role in the job system's `agents.yaml` binds `{project}/raft` there, read-only (D-191); the hard links are ordinary files, mode `rw-r--r--`. No bind is missing.
* **Publishing the alignments by copy in v0.1.5 is not written in the clone,** because it does not come free: `star_map` and `samtools_sort` live in the `star` and `samtools` modules, which would become a sixth and seventh repository the cut takes from the clone, and each run would copy about 10.4 GB into `outputs/`.

### 4. The rerun block of `lens_01` on v0.1.4, with the STAR alignments

**The rerun ran while this section was being written, from the block of 2026-10-19, so the link line now runs on its own.** Read at 01:11 UTC on 2026-10-20 through the read-only bind: the capture of `silly_kirch` (`provenance/lens_01/silly_kirch-20261020T002744Z`), `outputs.silly_kirch` (00:43), the two links (00:51), run `extravagant_faraday`, `OK` after 10 min 34 s (`history`), and its capture (`extravagant_faraday-20261020T010850Z`). Its trace (`trace-20261019-75142154.txt`) has `star_map`, `star_samtools_sort` and `samtools_index_rna` `CACHED` for both clones in the same task directories as the table above, and the eight files still have the recorded sizes, so the script applies unchanged. The run's results are not read here. On a Longleaf login node or in any allocation, from any directory; it takes about 2 to 5 minutes and prints eight `: OK` lines and `link_star_alignments: 8 files in /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01/star_alignments.silly_kirch, hard links into silly_kirch's work/, SHA-256 verified`:

```
bash /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/star_alignments/link_star_alignments.sh /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01
```

The combined block below is kept as written for the item, for a later rerun from the same state; it is no longer the next thing to run.

Run from a Longleaf login node; it replaces the block in "The extended provenance capture and the revised `lens_01` rerun block". Four pieces:

* **The login-node lines, pasted together.** Right: `squeue` lists no `nf-` job; `ls` prints the `BUILD.yaml` path (`No such file or directory` means stop); `srun` gives a prompt on a compute node.
* **The capture, the two hard-link steps, the environment and the two links, pasted together at the compute node's prompt.** The capture prints `capture_run_provenance: wrote .../provenance/lens_01/silly_kirch-<time>` and `run silly_kirch, status OK; ...` after about 15 minutes; `cp` prints nothing; the link script prints eight `: OK` lines and `link_star_alignments: 8 files in /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01/star_alignments.silly_kirch, hard links into silly_kirch's work/, SHA-256 verified` after about 2 to 5 minutes. Any line starting `link_star_alignments:` that does not end `SHA-256 verified` means stop before `raft run` and send me the line; the folder can stay as it is. The two `load-reference` lines print RAFT's banner and nothing else; `ls -l` prints the two links.
* **The `raft run` line, typed alone.**
* **When Nextflow has exited, the second capture and the second hard-link copy, pasted together; then `exit`.**

```
tmux new -A -s lens01
squeue -u $USER
ls /proj/bgvincentlab/references/canis_lupus_familiaris/ROS_Cfam_1.0/lens_bundle/ensembl-116-107-2/BUILD.yaml
srun --pty -p general -t 1-00:00:00 --cpus-per-task=8 --mem=32g --job-name=lens01_driver bash
# ---- end of the login-node lines. At the compute node's prompt, paste the next ten together.
bash /proj/bgvincentlab/users/dbortone/raft_assistant_agent/tools/capture_run_provenance.sh /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01 lens_01 --outputs
cp -rlL /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01/projects/lens_01/outputs /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01/outputs.silly_kirch
bash /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/star_alignments/link_star_alignments.sh /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01
source /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.4/env/venv/bin/activate
unset JAVA_HOME NXF_JAVA_HOME NXF_VER
export NXF_OPTS='-Xms1g -Xmx24g'
cd /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01
raft load-reference --project-id lens_01 --file /proj/bgvincentlab/references/canis_lupus_familiaris/ROS_Cfam_1.0/lens_bundle/ensembl-116-107-2/snpeff/ROS_Cfam_1.0.107 --sub-dir ensembl-116-107-2
raft load-reference --project-id lens_01 --file /proj/bgvincentlab/references/canis_lupus_familiaris/ROS_Cfam_1.0/proteome/ensembl-116-107-1/Canis_lupus_familiaris.self_filter.ROS_Cfam_1.0-107.UU_Cfam_GSD_1.0-116.Dog10K_Boxer_Tasha-116.Basenji_breed-1.1-116.pep.gencode_headers.fa
ls -l projects/lens_01/references/ensembl-116-107-2/ROS_Cfam_1.0.107 projects/lens_01/references/Canis_lupus_familiaris.self_filter.ROS_Cfam_1.0-107.UU_Cfam_GSD_1.0-116.Dog10K_Boxer_Tasha-116.Basenji_breed-1.1-116.pep.gencode_headers.fa
# ---- then type the next line alone.
raft run --project-id lens_01 --profile longleaf -k --nf-params='-c /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/lens.canine.ignore_errors.config -c /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/lens.canine.blastp_ignore.v0_1_4.config -c /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/lens.canine.bwa_index_resources.config -c /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/lens.canine.bcftools_view_ignore.v0_1_4.config -c /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/lens.canine.reference_rerun.v0_1_4.config -c /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/raft_setup/longleaf.profile.config -c /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lineage.config'
# ---- when Nextflow has exited, paste the next two together, then type exit.
bash /proj/bgvincentlab/users/dbortone/raft_assistant_agent/tools/capture_run_provenance.sh /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01 lens_01 --outputs
cp -rlL /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01/projects/lens_01/outputs /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01/outputs.$(tail -n 1 /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01/projects/lens_01/logs/.nextflow/history | cut -f3)
```

* **What changed from the block of 2026-10-19:** one line, the link script, after the hard-link copy of `outputs/` and before the environment. The overlays, the profile, `lineage.config`, the links and the `raft run` line are unchanged, the `bcftools_view` overlay among them (the user, 2026-10-19: runs on v0.1.4 keep it). "What reruns and what comes from the cache", "What a correct run looks like" and "What means stop" in the bundle section still apply.
* **A correct result in the folder:** `ls -l` of it lists the eight files with the sizes in the table, a link count of 2 or more, and `SHA256SUMS` and `SOURCES.tsv`. From any directory, `cd` into it and `sha256sum -c SHA256SUMS` prints eight `: OK` lines at any later time.
* **Cost of the added line:** no extra node or allocation; about 2 to 5 minutes inside the driver's allocation to read 10.4 GB; no disk, since a hard link copies nothing.

### 5. The v0.1.5 launch notes: which overlays a run keeps

* **Dropped: `lens.canine.bcftools_view_ignore.v0_1_4.config`.** seq_variation `ce32575` skips the merge for supplied variants, so no `bcftools_view` task exists to ignore.
* **Dropped: `lens.canine.blastp_ignore.v0_1_4.config`.** From lens `0f20456`, agretopicity takes the SNV arm's peptide FASTAs and runs no `blastp` (unchanged since 2026-10-17).
* **Kept: `lens.canine.ignore_errors.config`, for the viral and fusion arms.** Both stay tabled and nothing in the clone changes them, so on v0.1.5 `star_index_virus` (twice) and `starfusion_mm` (each clone) still fail on their `NO_CANINE_BUILD` references and must be ignored.
* **Kept: `lens.canine.bwa_index_resources.config`, `longleaf.profile.config` and `lineage.config`.** The first matters again because the reassembly moves the run directory aside with its `shared/`, so the bwa-mem2 index is built again.
* **Not decided: `lens.canine.reference_rerun.v0_1_4.config`.** On v0.1.5 its two values belong in `lens.canine.config` and the reassembly's `load-reference` lines, if the user wants the new snpEff database and the four-dog self-filter in v0.1.5 (the list below).
* **The `raft run` line on v0.1.5 is the v0.1.4 line with v0.1.5 in the `source` path and the two dropped `-c` files removed.** It is written in full with the reassembly block, once the open decisions below are settled.
* **The signs on the first v0.1.5 run:** `.nextflow.log` holds `germ_and_som_vars_to_tumor_vars: Hess_DH82_Neoantigen_2026/9-15/ar-9-15 names no tumour DNA run (ad-); its tumour-variant merge is skipped` and the same for PN62; the trace has no `bcftools_view` task; each clone's `mhcflurry/` folder holds `...annot.pmhcs.tsv` as a regular file with as many data rows as the MHCflurry table beside it. Stop and send me the log if `bcftools_view` appears in the trace for an `ar-` run.

### What stands between the development clone and a v0.1.5 cut (2026-10-20)

Written in the clone and named in `dev_clone/clone_commits.tsv`: lens `0f20456`, mhcflurry `f83fccc`, immuno `d9d7507`, seq_variation `ce32575`, lenstools module `7d348b1`.

1. **Whether in-frame indel rows keep 1 by convention or get a flank counterpart.** The user; a flank counterpart is a further commit in immuno.
2. **Whether v0.1.5 takes the new snpEff database and the four-dog self-filter as the rerun does.** The user, by an item to RAFT, which then writes them into `lens.canine.config` and the reassembly's lines.
3. **Whether publishing the STAR alignments by copy joins this cut.** The user; it adds the `star` and `samtools` modules to the cut and about 10.4 GB per run.
4. **Cut and freeze v0.1.5.** The user, by the block in "Agretopicity as the user defined it", with the lenstools module as a fifth repository in its confirmations (`raft_setup/REASSEMBLE.md` gives the five commits).
5. **Reassemble `lens_01` on v0.1.5, after tonight's rerun on v0.1.4 has ended.** The user; the reassembly moves the run directory aside.

## The `lens_01` rerun `extravagant_faraday` read from its record (2026-10-20)

A Meta-Agent item (`project-manager-Hess_DH82_Neoantigen_2026`), before other work: read how the rerun the user launched at 00:52 UTC went. Read at 01:25 to 01:50 UTC on 2026-10-20 through the read-only bind: `history`, `.nextflow.log`, `trace-20261019-75142154.txt`, the task directories, `references/`, `outputs.extravagant_faraday` and the capture `provenance/lens_01/extravagant_faraday-20261020T010850Z`. Nothing was changed and nothing was started. Toolchain reached here: `raft` 1.5.2 (commit `f006cdb`), `nextflow` 26.04.6 build 12646 and Java 21.0.12.1, all from the v0.1.4 release; this image has no `bcftools`, `rev` or `apptainer`. Host times in the record are EDT (UTC minus 4).

### Read this first

* **The run started as the block intended and finished OK:** `history` has `extravagant_faraday`, `OK`, 10 min 34 s; the log ends `Execution complete -- Goodbye` with no `Session aborted` and no `Execution is retried`.
* **The bundle-2 fix took:** the four expression filters keep 86 SNV and 40 indel positions for 9-15, and 87 and 40 for PN62.
* **No mutation peptide reached MHCflurry.** `combine_peptide_fastas`, both `mhcflurry_predict` and `lenstools_annotate_pmhcs` are `CACHED` in the task directories `silly_kirch` wrote. The tables are unchanged: 9-15 has 5,106 rows and 3 identifiers, PN62 has 3,856 rows and 2. All are self-antigen identifiers.
* **The cause is a fault in the pipeline itself:** `lenstools_make_variant_specific_tx_seqs` reads each transcript ID from a file name in a form that expects a version suffix, and dog IDs have none. The step therefore builds no variant transcript sequence, and the SNV and indel peptide steps never start. No `-c` file can change that; it needs a commissioned change in the lenstools module (outbox item of 2026-10-20).

### 1. Whether it started correctly

* **Both `raft load-reference` links exist and were read.**
  * `references/ensembl-116-107-2/ROS_Cfam_1.0.107` links to the bundle-2 snpEff database. Both `snpeff_ann` task directories link to it.
  * `references/Canis_lupus_familiaris.self_filter...Basenji_breed-1.1-116.pep.gencode_headers.fa` links to the four-dog proteome. Both `lenstools_filter_mutant_peptides` scripts name it.
  * Both links are dated 00:51 UTC.
* **The cache behaved as the block said:**
  * `Submitted process > ...snpeff_ann` for both clones;
  * `Cached process` for both `star_map` and both `salmon_aln_quant`;
  * `[skipping] Stored process` for `star_index` and `bwa_mem2_index`.
* **Configuration was found:** the log parses all seven `-c` files and `.raft.sample-multipliers.config`, and applies profile `longleaf,raft_scaling`.

### 2. How far it got

* **Trace totals:** 68 completed, 118 cached, 8 failed. The last task was submitted at 21:02:22 host time.
* **The eight failures are the eight expected ones, each ignored:** `star_index_virus` (twice, exit 104), `starfusion_mm` (each clone, exit 2), `bcftools_view` (each clone, exit 1) and `blastp` (each clone, exit 3).
* **Ran for the first time on this project:** in both arms, the variant-specific VCFs, the expressed-transcript BEDs, the exon FASTAs and `lenstools_make_variant_specific_tx_seqs`; in the indel arm, `lenstools_get_3prime_seq_bed` and `samtools_faidx_fetch_3prime`.
* **Expected to run, and absent from the trace:** `lenstools_make_snv_peptides_context`, `lenstools_make_indel_peptides_context` and the SNV and indel read counts.

### 3. The decisive sign: no mutation peptide

* Counted in `outputs.extravagant_faraday/.../mhcflurry/*.mhcflurry.version.csv`:
  * 9-15: 5,106 rows, identifiers `0e957807bc589b6`, `49d67e8617a90d0`, `f21ec804eb5a0c3`;
  * PN62: 3,856 rows, identifiers `0e957807bc589b6`, `49d67e8617a90d0`.
* These are `silly_kirch`'s tables. The task hashes `00/56bf12`, `6e/cde22e`, `8b/997e8a` and `14/01bfcc` are the same in both traces.

### 4. Why: the transcript-ID parse in `lenstools_make_variant_specific_tx_seqs`

* **The line:** `ENST=`echo ${i} | rev | cut -f 3,4 -d '.' | rev``, at `lenstools.nf` line 2718. It is the same at the fork point `deba200`, in the v0.1.4 release and in the clone's `7d348b1`.
  * On `PREFIX.exon_fas/PREFIX.ENST00000123.4.exons.fa`, a human name, it gives `ENST00000123.4`.
  * On the dog name `Hess_DH82_Neoantigen_2026-9-15-ar-9-15.exon_fas/Hess_DH82_Neoantigen_2026-9-15-ar-9-15.ENSCAFT00845000333.exons.fa`, it gives `exon_fas/Hess_DH82_Neoantigen_2026-9-15-ar-9-15.ENSCAFT00845000333`. The task's own `.command.out` prints that string.
* **What follows from it:**
  * the `awk` lookup in `tx_to_vcf.tsv` finds nothing, so no `bcftools consensus` runs and no `*tumor.fa` is written;
  * `all_var_tx_seqs/` is never made, and the output is `optional: true`, so the task succeeds and emits nothing;
  * `neos.nf` joins on that channel, so the peptide steps get no input and never start.
* **Counted from each task's own files:** as parsed, 0 transcripts match. By bare ID, every one matches: 82 of 82 SNV transcripts and 37 of 37 indel transcripts in each clone. The per-variant VCFs exist for 150 of 150 SNV positions and 58 of 58 indel positions in each clone.
* **Which kind of fault:** it is in the pipeline itself, not in the configuration, the references or the resources. Bundle 2 made snpEff's names match Salmon's, which is why the filter now keeps positions, and the step after the filter then exposed this parse. With bundle 1, the parse would have failed the same way.
* **The next step's matching suits the corrected names, as read in the code and not run:** `make-snv-peptides-context` indexes the FASTAs by the suffix `<transcript>_<CHROM>_<POS>.tumor.fa` (`pep_utils.py`, `_index_variant_tx_sequence_fastas`). The transcript there is snpEff's unversioned name.
* **A correction:** my outbox item of 2026-10-19 said unversioned names suit every step that reads them. It was wrong for this step.

### 5. What the user runs next, and what the run published

* **Nothing on this run.** The third script (capture and hard-link copy) was running when the item was written. `outputs.extravagant_faraday` exists (01:24 UTC), and so does the capture `extravagant_faraday-20261020T010850Z`. No rerun on v0.1.4 can get past the parse, so no rerun script is written.
* **What the run published that `silly_kirch` did not:** the four filter outputs, the variant-specific VCFs (`lenstools_make_variant_specific_vcfs/`) and the agretopicity input file from the larger pool. The MHCflurry tables and the pair table are `silly_kirch`'s.
* **The way forward is a commissioned change** to the lenstools module for v0.1.5: take the ID as the file name without the `<dataset>-<patient>-<run>.` prefix and the `.exons.fa` suffix. The outbox item says how it would be tested.

## The dog STAR genome index: the job script and the import (2026-10-20)

A Meta-Agent item (Bob), when convenient: the user accepted my request of 2026-10-17 for `canis_lupus_familiaris/ROS_Cfam_1.0/index/star-2.7.10a/`. The build job is the user's to submit; the import is mine once the job has staged the index. Nothing was submitted, nothing was written in the store, and no run was started.

### The job, for the user

* **Script:** `projects/Hess_DH82_Neoantigen_2026/star_index/build_star_index.sbatch`.
  * It refuses to start unless the genome (`index/rsamtools-2.22.0/...dna.toplevel.fa`) has SHA-256 `40add504...e114f`, and unless the STAR image copied from `lens_01/imgs/quay.io-biocontainers-star-2.7.10a--h9ee0642_0.img` has SHA-256 `b2b61486...42a0`, the image both runs mapped with.
  * It runs the stage's own command in that image: `mkdir -p index_files`, `STAR --runMode genomeGenerate --genomeDir index_files --genomeFastaFiles <genome> --runThreadN 16`, then `rm -f index_files/Log.out`.
  * It checks that STAR reports 2.7.10a, that the eight files of a STAR index are present and not empty, and that `chrNameLength.txt` equals the genome's `.fai` (376 sequences).
  * It writes `files.sha256`, `job.txt` and `README.md`.
  * It refuses if `.staging/index-star-2.7.10a` exists, or if a failed run's `.incomplete` is left.
* **Submit from a Longleaf login node, from any directory.** `sbatch` prints `Submitted batch job <N>` and returns at once:

```
sbatch /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/star_index/build_star_index.sbatch
```

* **A correct result:** the Slurm log `/proj/bgvincentlab/users/dbortone/raft_assistant_agent/.staging/index-star-2.7.10a.slurm-<N>.out` ends with `star index: staged /proj/bgvincentlab/users/dbortone/raft_assistant_agent/.staging/index-star-2.7.10a: 8 files, <bytes> bytes; STAR 2.7.10a; 376 sequences match the genome's .fai; record in .../README.md`.
* **Cost:** one job of 16 cores and 48 GB on `general`, with a 4 h limit. STAR's request is 1 to 2 h; this was estimated and not measured. Disk: about 20 to 30 GB in `.staging/`, also estimated from a human index.
* **The failures that matter:**
  * `has SHA-256 ..., not ...` on the genome or the image: the store or `lens_01/imgs/` is not what was checked here. If the v0.1.5 reassembly has already moved `lens_01` aside, the image is in the moved directory under the same name. Send me the line.
  * `this command failed` on the STAR line: `logs/star_stdout.txt` and `logs/star_Log.out` in `.staging/index-star-2.7.10a.incomplete/` say why. `.incomplete` must be moved away before the next submission.
  * `does not hold the names and lengths`: the index does not cover the genome as its `.fai` lists it.

### The import, for a RAFT session after the job

`tools/import_star_index.py` checks the staging directory again before it writes anything: every SHA-256, no `Log.out`, `chrNameLength.txt` against the `.fai`, the parent's SHA-256, and the image's SHA-256 in `README.md`. It then:

* copies `index_files/` into the build and makes the relative link `Canis_lupus_familiaris.ROS_Cfam_1.0.dna.toplevel.fa -> ../rsamtools-2.22.0/...` beside it;
* writes `BUILD.yaml` (parent, link, commands as run, image, the job's record, checks, files) and `README.md`;
* regenerates `index.tsv` and runs `--check`;
* makes the build read-only (files 0444, directories 2555).

It prints the measured size.

```
python3 /workspace/tools/import_star_index.py
```

* **Tested here:** `tests/test_build_star_index.py`, 18 passed, with stand-ins for `apptainer`, STAR and `sha256sum`.
  * The job script: it stages and records; it refuses an existing staging directory, a left `.incomplete`, a wrong genome, a wrong image, another STAR version, an empty index file and an index whose sequences differ from the `.fai`; a STAR failure leaves `.incomplete`.
  * The import: it writes the link, the record, the index row and read-only modes into a stand-in store with the store's own `build_index.py`, and each of its six refusals gives its own reason.
  * The stand-ins caught one fault before the host saw it: the first draft did not `mkdir -p index_files` as the stage does.
  * The script has not run on the host (RAF-AM01).

### For the next launch after the import: two lines in the new run directory

Run from `/proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01` after a reassembly, before `raft run`, with the release's venv active. The first line puts the build where the cache looks; the second binds the store paths it resolves into the task containers:

```
mkdir -p shared/Canis_lupus_familiaris.ROS_Cfam_1.0.dna.toplevel.fa && ln -s /proj/bgvincentlab/references/canis_lupus_familiaris/ROS_Cfam_1.0/index/star-2.7.10a shared/Canis_lupus_familiaris.ROS_Cfam_1.0.dna.toplevel.fa/star_index
raft update-mounts --project-id lens_01 --dir shared
```

The sign is `[skipping] Stored process > ...star_index` in `.nextflow.log`, and no `star_index` row in the trace. Do not run these lines in the current `lens_01`: its `shared/` already holds the index its runs built, and `ln -s` would put the link inside it.

### What stands between here and a v0.1.5 run that makes mutation peptides (2026-10-20)

1. **Commission the transcript-ID parse change in the lenstools module.** The user.
2. **Submit the STAR index job.** The user; then the import, by a RAFT session.
3. **The four decisions in "What stands between the development clone and a v0.1.5 cut".** The user.
4. **Cut v0.1.5 and reassemble `lens_01`.** The user.

## The transcript-ID parse and three GTF-attribute parses in the lenstools module (2026-10-20)

A Meta-Agent item (`project-manager-Hess_DH82_Neoantigen_2026`), before other work: the user authorised the one-line change to `lenstools_make_variant_specific_tx_seqs` for v0.1.5, asked for every other step the canine run executes to be searched for the same assumption, and asked for the rerun's files to be carried as far down the pipeline as this image allows. Read through the read-only bind (`trace-20261019-34200475.txt`, `trace-20261019-75142154.txt`, the task directories) and in the development clone. Nothing was launched, nothing in the run directory or the store was changed, and v0.1.5 was not cut. Toolchain reached here: `raft` 1.5.2 (commit `f006cdb`), `nextflow` 26.04.6 build 12646 and Java 21.0.12.1, all from the v0.1.4 release; `bcftools` 1.24 and `samtools` 1.24 from the lab's tool store (`agent_resources/tools`), which earlier sessions did not use; no `rev`, no `apptainer`, and no Python with Biopython, `cyvcf2` or `pysam`.

### Read this first

* **The authorised change is committed: lenstools module `b0dad83`.** On the inputs of `extravagant_faraday`'s four tasks, every transcript matches (82 SNV and 37 indel per clone) and the step emits `all_var_tx_seqs/`.
* **The search found three more steps the canine run executes that break on the dog GTF, and they are fixed in `db35832`.** Their cause is the same family: an Ensembl GTF gives bare IDs and carries each version as an attribute of its own (`gene_version`, `transcript_version`), so a parse that takes attributes by position reads `gene_version` where it means `transcript_id`.
  * **The 3′ tail keys** were `1:+` instead of `<transcript>:+`; the indel peptide step's frameshift lookup by transcript would raise `KeyError` and fail the task, which no v0.1.5 overlay ignores.
  * **The tx table** had no transcript ID and no gene name in any of its 55,335 rows; the report joins on it (`annotate_txs`).
  * **The indel read count** got a GTF in which it found no transcript, so its read window's upper bound was 0.
* **The rerun's files reach the SNV and indel peptide steps' inputs, and every lookup those steps make by ID or file name finds its target.** The steps themselves cannot run here (no Biopython, `cyvcf2` or `pysam`), so this run stopped before peptides and MHCflurry.
* **Two faults of another kind were found and are not fixed.** Both test a human or mouse prefix (`ENST`, `ENSMUST`, `chr`) rather than a version. One shifts a self-antigen's read-count window by its 5′ UTR (85 nt for one identifier in both clones). The other leaves the report's variant effect columns empty. An outbox item puts both to the user.
* **The lenstools module (`db35832`) is the only repository that changed;** the cut still takes five repositories, and all five pass its checks.

### 1. The transcript-ID parse: lenstools module `b0dad83`

* **The change:** `ENST=`basename ${i} .exons.fa`; ENST=${ENST#<dataset>-<patient>-<run>.}`, in place of `rev | cut -f 3,4 -d '.' | rev`.
  * **Why the known prefix, not "up to the first dot":** `lenstools_get_expressed_transcripts_bed` names each BED `<dataset>-<patient>-<run>.<transcript>.bed` from its own tuple and `samtools_faidx_fetch_folder` keeps the stem, so the prefix is known exactly; stripping to the first dot would break on a dataset or run name with a dot in it. This is the parse the user authorised.
  * **A versioned human ID** (`ENST00000123456.4`) comes out unchanged.
* **Tested** (`tests/test_canine_bare_transcript_ids.py` in the lenstools module, 7 passed, Nextflow 26.04.6 locally, `bcftools` 1.24; the step's container has 1.21):
  * an unversioned and a versioned ID in one task: both read whole, each with its tumour sequence carrying the SNV and its normal sequence unchanged;
  * the control, the module at `7d348b1`: only the versioned ID is built, and the task prints `exon_fas/D-P1-ar-P1.ENSCAFT00845000333`, the wrong parse;
  * the process differs from `7d348b1` only by this line, and the module from the fork point only by the canine changes (`tests/canine_edits.py` lists them by process);
  * on `extravagant_faraday`'s own inputs of all four tasks: every exon FASTA's transcript is parsed and found in the run's own `tx_to_vcf.tsv`, the step's `tx_to_vcf.tsv` equals the run's byte for byte, and `all_var_tx_seqs/` is emitted.

| clone, arm | exon FASTAs | transcripts matched | tumour/normal pairs built | transcripts with a pair |
|---|---|---|---|---|
| 9-15, SNV | 82 | 82 | 77 | 73 |
| PN62, SNV | 82 | 82 | 78 | 73 |
| 9-15, indel | 37 | 37 | 34 | 31 |
| PN62, indel | 37 | 37 | 34 | 31 |

* **Why fewer pairs than transcripts:** the step deletes a pair whose tumour and normal sequences are identical (`cmp`), which happens when the variant lies outside every CDS interval of that transcript.

### 2. The search, its hits and their verdicts

**What was searched:** every `.nf` file the lens workflow includes (96, by its `include` tree) and the lenstools Python source the lenstools processes call (`/opt/lenstools/lenstools.py` in the image; the source beside the clone is the same tree as the v0.1.4 release's copy). The patterns were `cut -d '.'` and other `cut` field counts, `split('.')`, `rsplit`, `partition('.')`, regexes on `\.[0-9]`, `sed` on `\.`, `versionless`, and positional reads of GTF attributes (`cut -f 9 | cut -f N -d ';'`, `split(';')[N]`). A process counts as executed when it is in either `lens_01` trace, or on the path from the variant transcript sequences to the report.

| where | what it does with an ID | executed on dog | bare dog IDs or the Ensembl GTF break it | done |
|---|---|---|---|---|
| `lenstools_make_variant_specific_tx_seqs` | `rev \| cut -f 3,4 -d '.' \| rev` expects a version | yes | yes: no transcript matches | fixed, `b0dad83` |
| `lenstools_get_3prime_seq_bed` | transcript as the 2nd `;` attribute | yes | yes: reads `gene_version` (`1:+`) | fixed, `db35832` |
| `lenstools_make_tx_table` | attributes 1, 2, 4 as gene, transcript, name | yes | yes: rows without transcript or name | fixed, `db35832` |
| `get_indel_peptide_read_count` (image Python, `rna_utils.py` 532) | transcript as `split(';')[1]` | yes, after the indel peptides | yes: window capped at 0 | fixed in its process, `db35832` |
| `get_peptide_read_count` (`rna_utils.py` 798, 857) | adds the 5′ UTR offset only if the ID matches `ENST\|ENSMUST` | yes (self antigens) | yes, by prefix, not version | not fixed: outbox |
| `extract_variant_annotations` (`lenstools.nf`) | keeps contigs starting `chr` and transcripts starting `ENST`/`ENSMUST` | yes | yes, by prefix: `annot.tsv` is header only in both runs | not fixed: outbox |
| `lenstools_make_tx_table`, versionless table | `sed 's/\..*\t/\t/'` strips a version | yes | no: nothing to strip | none |
| `parsers.py` 67, `metadata.py` 1425, `onco.py` 154 and 273, `rna_utils.py` 130 | `split('.')[0]` or `partition('.')[0]` strips a version | some | no: a bare ID is returned whole | none |
| `pep_utils._index_variant_tx_sequence_fastas`, the indel step's `glob` | match `<transcript>_<CHROM>_<POS>.{normal,tumor}.fa` | yes, from v0.1.5 | no: snpEff's bare names match the files the corrected step writes | none |
| `parsers.parse_fasta` (proteome lookup) | key is the 2nd `\|` field | yes | no: the field is the bare `ENSCAFT` ID | none |
| indel step, 3′ keys | `split(':')[0]` of the key | yes | no, once the keys name transcripts | none |
| `lenstools_cta_funnel` (QC count), `tximport_gene_symbol` | 2nd attribute; `cut -f 2,4 -d ';' \| grep ENST` | no: in neither trace | would miscount | none, not executed |
| `lenstools_get_fda_stats` | GTF version from the file name | no: not in the lens workflow | not applicable | none |
| ERV, viral, splice and `msnaf` parses (`metadata.py` 229, `misc.py`, `plots.py`, `pep_utils.py` 1190 to 1705, `snaf.nf`, `msnaf.nf`, `vaxrank.nf`) | ERV locus IDs, virus IDs, human/mouse splice IDs, file names | ERV arm yes, others no | no: not transcript, gene or protein IDs | none |
| `consensus_hla_alleles`, `bcftools_sort`, `bcftools_concat_phased`, `star_map`, `cnvkit_coverage` | allele or file names | some | no: no ID is parsed | none |

### 3. The three GTF-attribute parses: lenstools module `db35832`

* **`lenstools_get_3prime_seq_bed`:** `transcript_id` is read by its key (`grep -o 'transcript_id "[^"]*"'`).
* **`lenstools_make_tx_table`:** `gene_id`, `transcript_id` and `gene_name` are read by key and written in the order the stock `cut` gave; a gene with no name (16,010 of the dog GTF's 55,335 transcripts) is written with an empty name.
* **`lenstools_get_indel_peptide_read_count`:** its process moves `transcript_id` to the second attribute of each line of the GTF it passes. The parse itself is in the image's Python, which a module commit cannot change; this keeps the change in the clone.
* **On GENCODE input all three give the stock output byte for byte.**
* **Tested** (`tests/test_canine_ensembl_gtf_attributes.py`, 8 passed; the module at `7d348b1` as control):
  * toy GTFs of both layouts, for each process: the dog output is right, and each GENCODE line's output is as before;
  * on `extravagant_faraday`'s own 3′ inputs: all 37 keys per clone name their transcript, the coordinates and strands are the run's, and the BED is the run's byte for byte;
  * on the dog GTF the run read: the tx table has all 55,335 transcripts with their gene, 39,325 of them named; the run's own table has no transcript ID in any row;
  * the image's `get-indel-peptide-read-count`, run from the lenstools source with a `pysam` stand-in that records each fetch: for a variant at `1:1050` it now fetches `1:1043-1049`; on the stock GTF it fetched `1:1043-0`.
* **The module's whole suite: 33 passed** (13 stock, 5 for the uncut pair table, 7 and 8 above).

### 4. How far the rerun's files got

* **To the inputs of the SNV and indel peptide steps, and no further.** `scratch/tx_parse/peptide_inputs_check.py` (a one-off check, not kept in Git) runs the lenstools source's own variant extraction, FASTA index, GTF metadata and 3′ key parse on the rerun's files and the outputs of the corrected steps. Biopython and `cyvcf2` are replaced by a minimal VCF reader and the standard amino-acid table, so it checks every lookup by ID and file name, not the peptides.

| clone | SNV records expressed and in the proteome | with both FASTAs and every CDS | in-frame indel records, the same | with FASTA and CDS | frameshift records, the same | with FASTA, CDS and 3′ tail |
|---|---|---|---|---|---|---|
| 9-15 | 65 | 65 | 25 | 25 | 4 | 4 |
| PN62 | 67 | 67 | 26 | 26 | 3 | 3 |

* **With the stock 3′ keys, each of those 7 frameshift records would raise `KeyError`.**
* **The peptide steps and MHCflurry did not run here.** The steps need Biopython, `cyvcf2` and `pysam`, which no interpreter here has and which may not be installed (RAF-B06). With no new peptides, MHCflurry has nothing new to score. The first v0.1.5 run is where the peptides are first built.
* **What would show a fault there:** a failed `lenstools_make_snv_peptides_context` or `lenstools_make_indel_peptides_context` in the trace, or either step completing with an empty `*.mt_aa.fa` or `*.aa.fa`.

### 5. What stands before the v0.1.5 cut (2026-10-20, updated by the STAR alignments item the same day)

The cut takes seven repositories from the development clone, as `dev_clone/clone_commits.tsv` names them: lens `0f20456`, seq_variation `ce32575`, mhcflurry `f83fccc`, immuno `d9d7507`, lenstools module `db35832`, star module `286156a`, samtools module `9020848`. All seven are on `canine-lens-v1.9.2` at its tip, descend from their fork points, and have clean trees (checked 2026-10-20 with the cut's own four tests from `create_dev_clone.sh`).

This list is superseded by the one in "The v0.1.5 pre-cut list finished, and the two prefix faults described for the user (2026-10-20)", below.

1. **Write the bundle-2 snpEff database and the four-dog self-filter into `lens.canine.config` and the reassembly's `load-reference` lines.** RAFT, against the user's decisions of 2026-10-19 and 2026-10-17; written later the same day.
2. **Whether the two prefix faults join v0.1.5.** The user; see the outbox item of 2026-10-20.
3. **Cut and freeze v0.1.5 from the seven commits above.** The user.
4. **Reassemble `lens_01` on v0.1.5.** The user. The STAR index job and its import are needed before that run, not before the cut.

Settled since the last list, so off it: in-frame indel rows keep the value 1 with the no-counterpart flag (the user, 2026-10-19), so immuno needs no further commit; v0.1.5 takes bundle 2 and the four-dog self-filter (the user, 2026-10-19 and 2026-10-17); each run's STAR alignments are published in v0.1.5 by hard link, star `286156a` and samtools `9020848` (the user, 2026-10-20; next section).

## The STAR alignments published in v0.1.5, by hard link (2026-10-20)

A Meta-Agent item (`project-manager-Hess_DH82_Neoantigen_2026`), before other work: the user decided that v0.1.5 publishes every run's STAR alignments, by hard link if Nextflow's link mode works here, otherwise by copy, in the development clone, with the `star` and `samtools` modules joining the cut. Read in the development clone, in RAFT 1.5.2's source in the v0.1.4 release, and in the `lens_01` run directory through its read-only bind (`trace-20261019-34200475.txt`, the task directories, `outputs.silly_kirch`). Nothing was launched, nothing in the run directory or the store was changed, and v0.1.5 was not cut. Toolchain reached here: `raft` 1.5.2 (commit `f006cdb`), `nextflow` 26.04.6 build 12646 and Java 21.0.12.1, all from the v0.1.4 release; no `singularity` or `apptainer`.

### Read this first

* **Published by hard link, committed in the development clone: star module `286156a`, samtools module `9020848`.** Each RNA run gets `outputs/samples/<dataset>/<patient>/<run>/star_alignments/` with four files: the sorted genome BAM, its index, `SJ.out.tab` and `Log.final.out`, the set `link_star_alignments.sh` keeps.
* **Link mode works for a RAFT run on this host,** because RAFT puts `work/` and `outputs/` in the same project directory, on one filesystem. Nextflow does not fall back to copy across filesystems: the run stops with `Invalid cross-device link` (tried here).
* **One catch, handled in the change: `--delete-intermediates`.** It empties the work/ BAM in place, which empties every hard link to it. With intermediates cleaned, the four files are published by copy instead.
* **Hard-link publishing survives `raft run`'s clearing of `outputs/`.** Clearing removes names, not bytes; the `cp -rlL` copy after each run keeps working, still costs no disk, and keeps the files when `work/` is later removed.
* **The extended capture checksums the published files:** they are ordinary files in `outputs/`, hashed by content (new test, 17 passed).
* **From v0.1.5, `link_star_alignments.sh` is not needed.** It stays for `silly_kirch`, whose folder it made.
* **The cut takes seven repositories;** the pre-cut list in "What stands before the v0.1.5 cut" above is updated with them.

### 1. What is published, and from which task

| file in `<run>/star_alignments/` | written by (task name in the trace) | silly_kirch bytes, 9-15 |
|---|---|---|
| `<dataset>-<patient>-<run>.star_aligned.sorted.bam` | `...:procd_fqs_to_alns:star_samtools_sort` | 5,081,064,969 |
| `<dataset>-<patient>-<run>.star_aligned.sorted.bam.bai` | `manifest_to_lens:samtools_index_rna:samtools_index_process` | 3,408,040 |
| `<dataset>-<patient>-<run>.SJ.out.tab` | `...:procd_fqs_to_alns:star_map`, STAR's `SJ.out.tab`, renamed | 11,180,760 |
| `<dataset>-<patient>-<run>.Log.final.out` | the same `star_map` task | 2,035 |

* **For `lens_01`:** `projects/lens_01/outputs/samples/Hess_DH82_Neoantigen_2026/9-15/ar-9-15/star_alignments/` and the same for PN62, about 10.4 GB for both clones, none of it extra disk.
* **One folder per run, not one per process,** so the four files sit together as in `star_alignments.silly_kirch/`. The workflow's own habit is a folder per process (`<run>/star_map/`); that would be a change of path in three lines.
* **The `qc/` copy of `Log.final.out` that `star_map` already published is unchanged.**

### 2. How only these tasks publish

* **`star_map`, `samtools_sort_tagged` and `samtools_index_process` are shared.** `star_map` is also called by the fusion, viral, immuno and quantification subworkflows; `samtools_index_process` runs under every `samtools_index` alias (DNA, processed, transcriptome, viral); `samtools_index_procd` indexes the same BAM under the same name as `samtools_index_rna`.
* **Each `publishDir` tests the task's full name** (`task.process`, which carries every enclosing workflow): it must end `:procd_fqs_to_alns:star_map`, `:procd_fqs_to_alns:star_samtools_sort` or `:manifest_to_lens:samtools_index_rna:samtools_index_process`. Otherwise `saveAs` returns nothing, and nothing is published.
* **A refused task names its own work directory as the publish path.** Nextflow makes the publish folder even when nothing is published to it (tried here), so without this every DNA run would get an empty `star_alignments/`.
* **On `lens_01`'s trace (`silly_kirch`), the three tests select exactly six tasks:** `star_map`, `star_samtools_sort` and `samtools_index_rna` for each clone, and not `samtools_index_procd` or `samtools_index_txome`, which also ran.
* **`publishDir` is not part of a task's hash,** so `-resume` keeps these tasks cached.

### 3. Link or copy: what was tried

Tried with Nextflow 26.04.6 here, on a one-process workflow publishing with `mode: 'link'` (in `scratch/star_publish/`, not kept in Git):

* **Same filesystem:** the published file and the work file have the same inode, link count 2.
* **Work directory on another filesystem** (`-w /tmp/...`, outputs under `/workspace`): the run stops, `Failed to publish file ... [link]`, cause `Invalid cross-device link`. There is no fallback to copy.
  * **Why this does not arise for a RAFT run:** RAFT 1.5.2 passes `-w <projects>/<project>/work` (`workflow.py` line 2294) and publishes to `<projects>/<project>/outputs`, two directories of one project directory.
  * **Evidence on the host:** `link_star_alignments.sh` made hard links from `lens_01`'s `work/` into `star_alignments.silly_kirch/` (the index in `fd/b9df45...` has link count 2), and `cp -rlL` made hard links from `outputs/` into `outputs.silly_kirch` (link counts 2 and 3).
  * **Where it would arise:** a run whose `work/` is moved to another filesystem, for example by `NXF_WORK` or `-w` pointing at scratch storage. The sign is in "Signs on the first v0.1.5 run".
* **`--delete-intermediates`:** it sets `params.clean_intermediates`, and lens's `clean_rna_bams` then runs `clean_work_files.sh` on the sorted RNA BAM, which empties the file in place (`> $file`, then `truncate -s` to its old size, so it still shows its size). A hard link is the same file, so the published BAM would be emptied with it. When `params.clean_intermediates` reads true (`TRUE`, `true` or the boolean), the three `publishDir` lines use `copy`; otherwise `link`. `lens_01` sets it to `''` and its run lines do not pass the option, so its runs link.

### 4. `raft run`'s clearing of `outputs/`, and the kept copy

* **What RAFT does:** without `-k`, `raft run` deletes `projects/<project>/outputs` with `shutil.rmtree` before Nextflow starts (`workflow.py` line 2265). That deletes the names in `outputs/`, not the bytes: the work file still has its own name, and so does every kept copy.
* **What Nextflow does next:** a cached task is published again. Tried here: after `outputs/` was moved away, a resumed run linked the published file to the same work file again (link count 3, with the moved copy).
* **The `cp -rlL` copy after each run still works and still costs no disk.** It makes one more name for each published file; the BAM then has three names (work, `outputs/`, `outputs.<run>`). Deleting `work/` later (`raft clean --execute`, or by hand) leaves `outputs.<run>` whole. The disk is freed only when the last name goes, so `raft clean` frees nothing for a file a kept copy names.
* **What a kept copy does not survive: a write into the work file.** A later run in the same run directory with `--delete-intermediates` empties the cached BAM in `work/`, and with it the BAM in every earlier `outputs.<run>` and in `star_alignments.silly_kirch/`. Before such a run, copy those BAMs with `cp` without `-l`.
* **With `-k`, as `lens_01`'s run lines are written,** RAFT does not clear `outputs/`, and on `-resume` Nextflow does not replace a file that is already published for a cached task. Tried here with link and copy alike: a run that returns to an earlier cached task leaves the later task's file in `outputs/`. It does not arise for the STAR files, whose tasks stay cached between reruns, but it is why the `cp -rlL` copy, not `outputs/`, is a run's record.

### 5. The extended capture

* **The published files are hashed by content.** `capture_run_provenance.sh --outputs` walks `outputs/`; a hard link is an ordinary file there, listed in `outputs.tsv` as kind `file` with its size and SHA-256. New test `test_hashes_alignments_published_by_hard_link` in `tests/test_capture_run_provenance.py`: a BAM hard-linked from a task directory into `outputs/.../star_alignments/` gets its row with the work file's SHA-256, and the link is left as it was. 17 passed.
* **Cost:** about 10.4 GB more to read per capture of `lens_01`, about 70 s at 150 MB/s. The BAM is read twice, once as a lineage file and once as an output, since the helper keys by path.

### 6. Tests

* **star module `286156a`, `tests/test_canine_publish_star_alignments.py`, 11 passed,** Nextflow 26.04.6 locally, a STAR stand-in, the workflows around `star_map` named as lens names them:
  * both files published as hard links to the task's files, `SJ.out.tab` renamed;
  * the `qc/` copy of `Log.final.out` still published;
  * the fusion subworkflow's `star_map` publishes nothing and makes no folder;
  * copies for `TRUE`, `true` and the boolean; links for `''`, `FALSE` and the boolean false;
  * `star.nf` differs from the fork point by this one line;
  * the gate selects exactly the two alignment `star_map` tasks of `lens_01`'s trace.
* **samtools module `9020848`, `tests/test_canine_publish_star_alignments.py`, 8 passed,** with a samtools stand-in:
  * BAM and index published as hard links, the index being `samtools_index_rna`'s and not `samtools_index_procd`'s (by work directory, from `nextflow log`);
  * a DNA index task publishes nothing and makes no folder;
  * copies when intermediates are cleaned, and emptying the work BAM then leaves the published one whole; with a hard link it is emptied, which is why the mode switches;
  * `samtools.nf` differs from the fork point by these two lines, one in each process;
  * the gates select exactly the two `star_samtools_sort` and two `samtools_index_rna` tasks of `lens_01`'s trace.
* **Controls:** with each module at its fork point, the hard-link tests fail.
* **The stock module tests need `singularity`, which this image lacks:** `test_star.py` 2 failed and `test_samtools.py` 7 failed, each on `singularity: command not found`.
* **Not shown here:** the whole pipeline with these modules. It needs Apptainer; the first v0.1.5 run is where it is seen.

### 7. Signs on the first v0.1.5 run

* **Right:** each clone's `star_alignments/` holds the four files; `ls -li` shows each with link count 2 (3 after the `cp -rlL` copy), and the BAM has the inode of the BAM in its `star_samtools_sort` task directory. No other run folder has a `star_alignments/`.
* **The failure that matters:** `.nextflow.log` holds `Failed to publish file` with `[link]` and `Invalid cross-device link`, and the run has stopped. It means `work/` and `outputs/` are on different filesystems; send me the log. The remedy is to keep `work/` in the project directory, not to change the mode.
* **Also stop and send me the log** if a `star_alignments/` holds fewer than four files, or a file there has link count 1 on a run without `--delete-intermediates`.

## The v0.1.5 pre-cut list finished, and the two prefix faults described for the user (2026-10-20)

A Meta-Agent item (`project-manager-Hess_DH82_Neoantigen_2026`), before other work: write the two values the user has already decided (lens bundle `ensembl-116-107-2`'s snpEff database, the user's option (a) of 2026-10-19; the four-dog self-filter, the user's choice of 2026-10-17) into `lens.canine.config` and the reassembly's lines, and describe the two prefix faults so that the user can decide whether they go into v0.1.5 (hold B44 on the peptide stage). Read in the development clone, in the lenstools source beside it, and in the `lens_01` run directory through its read-only bind (both traces of 2026-10-19, the self-antigen read-count task directories, their BAMs). Nothing was launched, nothing in the run directory or the store was changed, and v0.1.5 was not cut. Toolchain reached here: `raft` 1.5.2 (commit `f006cdb`), `nextflow` 26.04.6 build 12646, Java 21.0.12.1 and Python 3.9.25, all from the v0.1.4 release; `samtools` 1.24 from the lab's tool store; no `apptainer`, `singularity` or snpEff.

### Read this first

* **Both decided values are in `lens.canine.config`, and the reassembly lines below load them.** RAFT's own `update-parameters`, run on a copy of the v0.1.4 `main.nf`, applies both, and every other value of the file still applies.
* **The self-antigen read-count fault matters on this run; I recommend it for v0.1.5.** For identifier `49d67e8617a90d0` the read window lies 85 nt upstream of the peptide in both clones. Its read-support numbers are wrong, and 7 of its peptide and allele pairs are dropped from the table agretopicity and the report read. It fails silently.
* **The fix is prepared and tested on a side branch, not on the cut's branch: lenstools module `3c8b2a8`.** It is not in the pre-cut list until the user says yes.
* **The variant-annotation fault does not touch this run; I recommend it for later.** Its only reader runs for samples with tumour or normal DNA, and `lens_01` is RNA only.
* **The search for the stripped-suffix assumption is finished.** Beyond the four parses already fixed and these two faults, it found no assumption in code this run executes.

### 1. The two decided values

* **snpEff's database:** `params.lens$annotation$vcfs_to_annotd_snv_indel_filtd_vcfs$annot_tool_ref = "${params.ref_dir}/ensembl-116-107-2/ROS_Cfam_1.0.107"`, in place of `${params.ref_dir}/ROS_Cfam_1.0.107` (bundle `ensembl-116-107-1`).
  * The reassembly loads it with `--sub-dir ensembl-116-107-2`, as the rerun `extravagant_faraday` did on the host at 00:51 UTC. The directory keeps the name `ROS_Cfam_1.0.107`, which `snpeff.nf` passes to snpEff as the genome, and the path in `main.nf` names the build.
  * A load by the bare name `ROS_Cfam_1.0.107` now finds two databases in the store and refuses, so the line names the store path.
* **The mutant-peptide filter's proteome:** `params.lens$lenstools$lenstools_filter_mutant_peptides$pep_ref` names `Canis_lupus_familiaris.self_filter.ROS_Cfam_1.0-107.UU_Cfam_GSD_1.0-116.Dog10K_Boxer_Tasha-116.Basenji_breed-1.1-116.pep.gencode_headers.fa`, in place of the three-dog file. It is loaded by its store path in proteome build `ensembl-116-107-1`.
  * The SNV and indel arms keep the Ensembl 107 proteome; the GTF, the genome and the MHCflurry weights are unchanged.
* **`lens.canine.reference_rerun.v0_1_4.config` is not given to a v0.1.5 run.** Its two values are now the file's own.
* **Tested:**
  * `tests/test_decision_sheet_applied.py`: the mutant-peptide filter names the four-dog file, the two arms the bundle's proteome, snpEff the bundle-2 database under its sub-directory; both files are builds in the store (each with its `BUILD.yaml`).
  * `tools/check_assembled_project.py` now reads a directory that `raft load-reference --sub-dir` made: each link inside it must lead into the store, and a value naming `<sub-dir>/<name>` must find that link. 2 new tests; 21 pass.
  * RAFT 1.5.2's `update_parameters`, run in `scratch/` on a copy of the v0.1.4 `main.nf` and `nextflow.config`, writes both new values, and the check's parser finds no value of the file unapplied.
  * `tests/test_reference_rerun_overlay.py`: 9 pass, unchanged. Together with the two tests above, 44 pass.
  * Not run: a reassembly on v0.1.5, which does not exist yet.

### 2. The self-antigen read-count fault

* **What it is.** `get_peptide_read_count` in the lenstools image's Python (`/opt/lenstools/src/rna_utils.py`, lines 798 and 857 in the source beside the clone, `5ee0b82`) adds a transcript's 5′ UTR length to the peptide's coordinates only `if re.match('ENST|ENSMUST', contig_id)`. The step that calls it is `lenstools_get_self_peptide_read_count` in the lenstools module (`lenstools.nf`).
  * **The assumption:** a transcript whose coordinates need the UTR offset has a human or mouse Ensembl ID.
  * **Why the offset is needed:** the peptide's coordinates count from the first base of the CDS (the self-antigen FASTA holds the CDS alone, starting `ATG`). The reads come from STAR's transcriptome BAM, whose coordinates count from the first base of the transcript. `ENSCAFT00845023893` is 2,235 nt in that BAM, with a CDS of 2,052 nt and `UTR_BUFFER:85`.
* **What it does on this run.**
  * **Reached:** yes, in every run so far. The self-antigen arm runs on both clones, and `lenstools_get_self_peptide_read_count` completed in `silly_kirch` and again in `extravagant_faraday`.
  * **Which transcripts:** only `49d67e8617a90d0` (`ENSCAFT00845023893`, `UTR_BUFFER:85`). The other two identifiers have `UTR_BUFFER:0`, so no offset is lost for them. The SNV and indel read counts call other functions and are not affected.
  * **What it gets wrong:** each window for `49d67e8617a90d0` lies 85 nt toward the 5′ end. Reads that cover the wrong window are counted, and only those that reach the peptide's coding sequence count as support. The median share of covering reads that carry the peptide's coding sequence is 0.30 (9-15) and 0.28 (PN62) as run, against 0.95 for both with the offset.
  * **What it drops:** the step writes a pair only when at least one covering read carries the peptide, and `lenstools_combine_read_counts` passes on only the pairs written. As run, the step keeps 59 of 62 pairs of `49d67e8617a90d0` in 9-15 and 116 of 124 in PN62. With the offset, it keeps 60 and 122. The 7 pairs lost to the offset are `MISSKPRLV` in 9-15, and `ISSKPRLVV`, `MISSKPRLV`, `VGSEKPLHL`, `SSKPRLVVPY`, `AVGSEKPLHL` and `KAVGSEKPLHL` in PN62. Agretopicity and the report read only the pairs passed on.
  * **Loud or silent:** silent. The task exits 0 and writes a well-formed table.
  * **How this was measured:** `scratch/utr_offset_20261020/recount.py` (one-off, not kept in Git) reimplements the step's branch with `samtools` 1.24 in place of `pysam`. On the task's own inputs it reproduces every row the step wrote and every row it dropped, in both clones (77 written and 4 dropped for 9-15; 141 and 10 for PN62). The tests below repeat this with the step's own code.
* **The change: lenstools module `3c8b2a8`,** on branch `canine-self-utr-offset-proposal`, one commit after `db35832`. The parse is in the image's Python, which a module commit cannot change, so the process changes how it calls that code.
  * The task copies `/opt/lenstools` into its work directory, changes the two lines to `re.match('ENST|ENSMUST|ENSCAFT', contig_id)`, and runs the copy.
  * It first counts the two lines, and stops with `the image's rna_utils.py holds N UTR-offset tests, not 2; the canine change does not apply to it` if the image holds another number. So an image other than the one read here fails by name rather than running unchanged.
  * **Size:** four code lines and a comment, in one process. Human and mouse IDs take the offset as before.
* **Tested** (`tests/test_canine_self_read_count_utr_offset.py` in the lenstools module, 5 passed, Nextflow 26.04.6 locally; `cp` and `python3` stand-ins put the lenstools source beside the clone where the image's Dockerfile puts it; the control is the module at `db35832`):
  * on a toy dog and human transcript with a 12-nt UTR: the dog window moves from bases 3 to 27 to 15 to 39 and the human window stays at 15 to 39; the patched copy differs from the source only by `|ENSCAFT` on the two lines;
  * the dog pair, dropped before, is now kept with its read, and the human pair is unchanged;
  * an image whose `rna_utils.py` holds the line once: the task stops with the message above and writes no table;
  * on `extravagant_faraday`'s own inputs for each clone, with a `pysam` stand-in that reads the run's BAM through `samtools`: the module at `db35832` gives the run's own `peptide_read_counts.self.tsv` byte for byte. The change keeps 60 and 122 pairs of `49d67e8617a90d0`, and leaves the other identifiers' rows identical.
  * The module's whole suite on the side branch: 38 passed (33 before, plus these 5).
* **What it adds to the cut:** no new repository and no new image. The lenstools module's commit moves from `db35832` to `3c8b2a8`. Its risk on the first v0.1.5 run is the guard: if the image's file differs from the source read here, `lenstools_get_self_peptide_read_count` fails, and no v0.1.5 overlay ignores it. The byte-for-byte reproduction above is evidence that the image runs this source.
* **If the user says yes:** I move `canine-lens-v1.9.2` to `3c8b2a8` (a fast-forward), name it in `dev_clone/clone_commits.tsv`, and the lenstools confirmation below then prints `3c8b2a8475ea4bcc2ca685e954a65b60fc77e7c8`.
* **Recommendation: into v0.1.5.** It changes this run's self-antigen read support and which of its pairs reach agretopicity and the report.

### 3. The variant-annotation fault

* **What it is.** `extract_variant_annotations` in the lenstools module (`lenstools.nf`, lines 4727 and 4736 at `db35832`) reads the annotated VCF line by line. It keeps a record only `if entry.startswith('chr')`, and an annotation only `if tx.startswith('ENST') or tx.startswith('ENSMUST')`.
  * **The assumption:** contigs are named `chr...` and transcripts are human or mouse Ensembl IDs. Dog contigs are `1` to `38` and `X`, and the transcripts are `ENSCAFT`, so every dog record is skipped. The `chr` test also serves to skip the VCF header, which starts `#`.
* **What it does on this run: nothing that reaches an output.**
  * The process runs on both clones and writes `annot.tsv` with its header and no rows, silently (`extract_variant_annotations` `COMPLETED` in both traces).
  * Its only reader is `annotate_var_effect`, which `lens.nf` reaches through `annotate_ccfs` and `annotate_var_support` on the branch for runs whose name holds `ad-` or `nd-`. An RNA-only run (`ar-` only) takes the other branch (`pmhcs_with_agretos.rna_only`) and skips all five of those annotation steps. This is the same in stock LENS for a human RNA-only run, so `lens_01`'s report will have no variant effect column whether or not this is changed.
  * **A correction:** the outbox item of 2026-10-20 said this would leave the report's variant effect columns empty on this run. That was wrong: the step that would fill them does not run for this project.
* **The change, if commissioned:** two lines, skipping lines that start `#` in place of requiring `chr`, and accepting `ENSCAFT`, tested on `extravagant_faraday`'s annotated VCFs. It would add nothing this run can show.
* **Recommendation: later,** with the first dog run that has a tumour or normal DNA sample, when its output is first read.

### 4. The search for the stripped-suffix assumption: finished

* **The search of session `20261020_015622_session`** (the table in "The search, its hits and their verdicts" above; that session wrote it and ended before reporting, and the next session committed it) looked for every form of version-suffix handling and positional GTF parse in the 96 `.nf` files the lens workflow includes and in the lenstools Python. Its findings:
  * four faults in code this run executes, all fixed: the transcript-ID parse (`b0dad83`) and the three GTF-attribute parses (`db35832`);
  * the two prefix faults above, found on the way;
  * two hits in steps neither trace holds (`lenstools_cta_funnel`, `tximport_gene_symbol`), which would miscount on dog and are not executed;
  * every other hit handles a bare ID correctly.
* **Added here, so that prefix tests are covered as well as suffixes:** every `ENST`, `ENSMUST` and `chr` test in the same files. Beyond the two faults, the hits are in steps neither trace holds: `jacquard_merge` and `bam_readcount` (`grep ^chr`), `lenstools_snv_funnel` and `lenstools_indel_funnel` (count `^chr` lines), `get_callable_bed`, `tximport_gene_symbol`, and the circos labels in `plots.py`. `rna_utils.py` line 724 tests `ENST|ENSMUST` only for a FASTA header without `UTR_BUFFER`, and every dog self-antigen header carries one.
  * The funnels need the somatic callers' own VCFs, which a run with supplied variants does not have. That is read from their inputs in `lens.nf`, not run.
* **Nothing else to record:** no further step this run executes assumes a version suffix, a `chr` contig or a human or mouse transcript prefix.

### 5. The v0.1.5 cut and the reassembly, for the user

**Superseded on 2026-10-20** by the blocks in "The first v0.1.5 run of `lens_01`: the recipe, and the STAR index job that did not stage", which confirm lenstools at `3c8b2a8` (the user's yes on B44) and add the launch with the FASTQ links this block leaves out. Do not run the block below.

Run on a Longleaf login node, no Slurm job, from any directory (the `cd` line sets it); open the tmux session first, since the reassembly took 24 minutes on 2026-10-12. Paste it in the parts the `#` lines mark:

* **Part 1, the cut and its eight confirmations, together.** The cut takes about 3 to 5 minutes (v0.1.4: 15:20 to 15:23 UTC on 2026-10-17); one core, a few GB; the network carries the 92 fork-point repositories from gitlab.com.
  * Right: the cut's last two lines are `dev clone: built release v0.1.5 in /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.5 with 99 repositories (7 from the development clone) and its environment; record in /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.5/README.md` and `dev clone: not frozen; freeze it with: chmod -R a-w /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.5`.
  * The `ls` prints `No such file or directory`.
  * The seven `rev-parse` lines print, in order: `0f2045689fd0ad519583a44f74e798e32af6bfe7`, `f83fcccdcd59abe4994d95903fcc3814e63e1382`, `ce32575ac9ec70d5ffffc15c7b1dcd1ddd655437`, `d9d7507a42fc3869370679f1a1cc2486883941c8`, `db3583284f1ca9e8cf774b817aff522bd533f3f4` (or `3c8b2a8475ea4bcc2ca685e954a65b60fc77e7c8` if the user takes the read-count change and I have moved the branch), `286156aa9d1a7498368f660e537e3751b6c1e3be`, `90208485fa96e044083d5f08109c507418e7be64`.
  * **If any differs, stop** and send me the output: the freeze must not run on a release that did not finish.
* **Part 2, the freeze and its count, together.** Right: the `chmod` prints nothing, the `find` prints `0`.
* **Part 3, the next five lines, together.** The first moves the v0.1.4 assembly aside with both runs, `outputs.silly_kirch`, `outputs.extravagant_faraday` and `star_alignments.silly_kirch` inside it; the analysis agent then reads the alignments at `/project_raft/lens_01.v0.1.4-assembly-20261017/star_alignments.silly_kirch/`.
* **`raft setup` alone.** Press Enter at every prompt except "Provide a repository for RAFT Nextflow modules". There, type: `/proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.5/modules`
* **`raft test-dependencies` alone.** If it asks `Would you like RAFT to install them? [y/n]`, type `n`, stop, and send me its output.
* **Part 6, the rest, together.** Right: the setup line reports the project set up; the parameter write and the nine reference loads print RAFT's banner and nothing else; `ls -l` prints the two new links.

```
tmux new -A -s v015
bash /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/dev_clone/create_dev_clone.sh --release v0.1.5 /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.5
ls /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.5/INCOMPLETE
git -C /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.5/modules/workflows/lens rev-parse refs/heads/lens-v1.9.2
git -C /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.5/modules/tools/mhcflurry rev-parse refs/heads/lens-v1.9.2
git -C /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.5/modules/subworkflows/seq_variation rev-parse refs/heads/lens-v1.9.2
git -C /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.5/modules/subworkflows/immuno rev-parse refs/heads/lens-v1.9.2
git -C /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.5/modules/tools/lenstools rev-parse refs/heads/lens-v1.9.2
git -C /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.5/modules/tools/star rev-parse refs/heads/lens-v1.9.2
git -C /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.5/modules/tools/samtools rev-parse refs/heads/lens-v1.9.2
# ---- end of part 1. Check its output, then part 2: the freeze.
chmod -R a-w /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.5
find /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.5 ! -type l -perm -u+w | wc -l
# ---- part 3: paste the next five lines together.
mv /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01 /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01.v0.1.4-assembly-20261017
source /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.5/env/venv/bin/activate
unset JAVA_HOME NXF_JAVA_HOME NXF_VER
mkdir -p /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01
cd /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01
# ---- type the next line alone and answer its prompts.
raft setup
# ---- type the next line alone.
raft test-dependencies
# ---- part 6: paste the rest together.
ln -s /proj/bgvincentlab/references references/lab_store
touch references/dummy_file
cp /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.5/lenstools/src/review_scoring_defaults.yaml references/review_scoring_defaults.yaml
cp /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/workspace/artifacts/A026_cta_self_gene_list/cta_self_gene_list.txt references/cta_self_gene_list.txt
cp /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/raft_setup/references_placed_by_hand.tsv references_placed_by_hand.tsv
raft run --project-id lens_01 --workflow lens --version 1.9.2 --species human --input-data fastqs --workflow-profile standard --manifest /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/samples.tsv --setup-only --skip-downloads
raft update-parameters --source-config /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/lens.canine.config --dest-project lens_01
raft load-reference --project-id lens_01 --file /proj/bgvincentlab/references/canis_lupus_familiaris/ROS_Cfam_1.0/index/rsamtools-2.22.0/Canis_lupus_familiaris.ROS_Cfam_1.0.dna.toplevel.fa
raft load-reference --project-id lens_01 --file Canis_lupus_familiaris.ROS_Cfam_1.0.107.gtf
raft load-reference --project-id lens_01 --file Canis_lupus_familiaris.ROS_Cfam_1.0.107.pep.all.gencode_headers.fa
raft load-reference --project-id lens_01 --file /proj/bgvincentlab/references/canis_lupus_familiaris/ROS_Cfam_1.0/proteome/ensembl-116-107-1/Canis_lupus_familiaris.self_filter.ROS_Cfam_1.0-107.UU_Cfam_GSD_1.0-116.Dog10K_Boxer_Tasha-116.Basenji_breed-1.1-116.pep.gencode_headers.fa
raft load-reference --project-id lens_01 --file /proj/bgvincentlab/references/canis_lupus_familiaris/ROS_Cfam_1.0/lens_bundle/ensembl-116-107-2/snpeff/ROS_Cfam_1.0.107 --sub-dir ensembl-116-107-2
raft load-reference --project-id lens_01 --file mhcflurry-20200611
raft load-reference --project-id lens_01 --file dummy_file
raft load-reference --project-id lens_01 --file review_scoring_defaults.yaml
raft load-reference --project-id lens_01 --file cta_self_gene_list.txt
ls -l projects/lens_01/references/ensembl-116-107-2/ROS_Cfam_1.0.107 projects/lens_01/references/Canis_lupus_familiaris.self_filter.ROS_Cfam_1.0-107.UU_Cfam_GSD_1.0-116.Dog10K_Boxer_Tasha-116.Basenji_breed-1.1-116.pep.gencode_headers.fa
```

* **What changed from the block of 2026-10-17** (in "Agretopicity as the user defined it"): the tmux line; three more confirmations (lenstools, star, samtools) and the seven commits they print; the two `load-reference` lines for the four-dog proteome and the bundle-2 database, each by its store path, in place of the three-dog file and the bare `ROS_Cfam_1.0.107`; and the closing `ls -l`. Everything else is as it was.
* **The two `load-reference` lines are the ones the rerun ran on the host** on 2026-10-20 at 00:51 UTC, and both links were read by that run's tasks.
* **Then the assembly check,** its own line. Right: last line `0 failure(s)`; check 8 shows each of the seven repositories at the commit above.

```
python3 /proj/bgvincentlab/users/dbortone/raft_assistant_agent/tools/check_assembled_project.py --project-dir /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01/projects/lens_01 --config /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/lens.canine.config --store-root /proj/bgvincentlab/references --raft-references /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01/references --modules-root /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.5/modules --allowed /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/raft_setup/allowed_values.tsv
```

* **The failures that matter:**
  * on the cut: `dev clone: stopped; ... it holds INCOMPLETE` or any `die` line naming a repository (for example `commit ... is not on branch canine-lens-v1.9.2`). Send me the line; the release directory is left for reading.
  * on `load-reference`: `already exists within the project. Ignoring load request.` means the old directory was not moved or a line ran twice; a refusal naming two matches means a bare name found two store builds.
  * on the check: a `3 not applied` line for `annot_tool_ref` or `pep_ref`, or a `5 not in references/` line for `ensembl-116-107-2/ROS_Cfam_1.0.107`.
* **Not run here:** the cut and the reassembly. The cut's preflight on the seven clone repositories was read in `create_dev_clone.sh`, not run; the release script itself is unchanged since v0.1.4.

### 6. What stands before the v0.1.5 cut (2026-10-20, the list as it stands)

The cut takes seven repositories from the development clone, as `dev_clone/clone_commits.tsv` names them: lens `0f20456`, seq_variation `ce32575`, mhcflurry `f83fccc`, immuno `d9d7507`, lenstools module `db35832`, star module `286156a`, samtools module `9020848`.

1. **Decide whether the self-antigen read-count change (lenstools module `3c8b2a8`) joins v0.1.5 (B44).** The user; I recommend it. If yes, I move the branch and `clone_commits.tsv` to it before the cut.
2. **Cut and freeze v0.1.5.** The user, by part 1 and part 2 above.
3. **Reassemble `lens_01` on v0.1.5.** The user, by the rest of the block. The STAR index job and its import are needed before the run, not before the cut.

Settled since the last list, so off it: the bundle-2 snpEff database and the four-dog self-filter are written into `lens.canine.config` and the reassembly lines (this section). The variant-annotation fault needs no decision before the cut if the user takes the recommendation to leave it for later, since it does not touch this run.

## The first v0.1.5 run of `lens_01`: the recipe, and the STAR index job that did not stage (2026-10-20)

**Superseded in part on 2026-10-20** by "The v0.1.5 cut, the in-place repoint and the resume of `lens_01`, as one recipe" below (the Meta-Agent's in-place route, D-334). The cut and the freeze are unchanged and repeated there; the move of `lens_01`, the fresh `raft setup` lines and the launch block here are not to be run.

Two Meta-Agent items (`project-manager-Hess_DH82_Neoantigen_2026`). The first: write what the user needs to cut v0.1.5 and launch the first `lens_01` run on it in one sitting, for either answer on the self-antigen read-count change (hold B44); and import the dog STAR genome index if the user's build job has staged it. The second, which arrived during the session, before other work: the user's answer on B44 is yes, so point the cut at lenstools `3c8b2a8`, run the module's suite on the cut branch, and write the recipe for that release. Read in `.staging/`, in the development clone, in the Hess project's `A009` through its read-only bind, in the store, and in the `lens_01` run directory through its read-only bind. Nothing was cut, launched, imported or deleted, and the run directory was not changed. In the development clone, only the lenstools module's branch `canine-lens-v1.9.2` moved, by the one commit the user chose. Toolchain reached here: `raft` 1.5.2 (commit `f006cdb`), `nextflow` 26.04.6 build 12646 and Java 21.0.12.1, all from the v0.1.4 release; `bcftools` 1.24 and `samtools` 1.24 from the lab's tool store, for the lenstools suite; no `apptainer` or `singularity`.

### Read this first

* **The STAR index job ran and did not stage, so nothing was imported.** STAR finished in 17 min (Slurm job 5828690); my job script then failed on its own line `mv Log.out logs/star_Log.out`, because STAR 2.7.10a had left its `Log.out` only in `index_files/`, which the line before had removed. The eight index files are complete and byte-identical to the index the `lens_01` runs built. Whether to rebuild is the user's.
* **The STAR index is not on the launch's path.** A v0.1.5 run builds its own STAR index in its new `shared/` in about the time it builds the bwa-mem2 index, which it builds anyway; the run does not wait on the store.
* **The reassembly block of "The v0.1.5 pre-cut list finished" leaves out the sequencing files.** It makes no `inputs/fastqs/` links and no `raft update-mounts`, so the run would stop at `prepare_fastqs` with `No FASTQ files were found for prefix`. The launch block below adds them.
* **The self-antigen read-count change is in the cut (the user's yes on B44).** The lenstools module's `canine-lens-v1.9.2` is fast-forwarded from `db35832` to `3c8b2a8`, and `dev_clone/clone_commits.tsv` names it; nothing else on the pre-cut list moved. The cut is one command, and its lenstools confirmation prints `3c8b2a8475ea4bcc2ca685e954a65b60fc77e7c8`. The move was made with `take_self_utr_offset.sh` (new), written for the user to run before the item with the answer arrived. The lenstools module's whole suite on the moved branch: 38 passed (17 min 41 s), and the working tree is clean after it.
* **Every input is in place.** The bundle-2 snpEff database, the four-dog self-filter, the Picard lift of the 280 placed candidates and the sample sheet with `DLA-88*34:01` for PN62 are each where the configuration names them.
* **One command reads the finished run sign by sign:** `tools/lens01_v015_signs.py` (new) prints `right`, `WRONG` or `not yet` for each of the signs below and ends `N wrong, M not yet`.

### 1. The inputs, and whether each is in place

| input | where the run reads it | in place |
|---|---|---|
| bundle 2's snpEff database | `lens.canine.config` line 203, `${params.ref_dir}/ensembl-116-107-2/ROS_Cfam_1.0.107`; loaded at reassembly from `/proj/bgvincentlab/references/canis_lupus_familiaris/ROS_Cfam_1.0/lens_bundle/ensembl-116-107-2/snpeff/ROS_Cfam_1.0.107` with `--sub-dir ensembl-116-107-2` | yes: the build has its `BUILD.yaml`; the v0.1.4 rerun read it on the host |
| the four-dog self-filter | `lens.canine.config` line 456, `Canis_lupus_familiaris.self_filter.ROS_Cfam_1.0-107.UU_Cfam_GSD_1.0-116.Dog10K_Boxer_Tasha-116.Basenji_breed-1.1-116.pep.gencode_headers.fa`; loaded from proteome build `ensembl-116-107-1` | yes: in the build with its `BUILD.yaml`; read on the host by the v0.1.4 rerun |
| the Picard lift of the 280 placed candidates | `lens.canine.config` line 162 names `supplied_som_vars.tsv` beside it, whose two rows (9-15, PN62) name `/proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/workspace/artifacts/A009_picard_liftover_comparison/picard_lifted.vcf` | yes: 280 records; SHA-256 `9140513a9b2395641e001c3d28453fa370325e5bd1a257e6b1fae2bb93d0a40d`, the one `supplied_vcf.sha256` records (read today) |
| the sample sheet | `projects/Hess_DH82_Neoantigen_2026/samples.tsv`, given to the reassembly's `--manifest` | yes: 9-15 `DLA-88*508:01`, PN62 `DLA-88*34:01`, both `RNA-Seq` |
| the four FASTQs | links in the new `lens_01/inputs/fastqs/`, made by the launch block | not yet: the reassembly makes a new, empty run directory; the launch block makes the links |
| the seven clone commits | `dev_clone/clone_commits.tsv` | yes: lenstools at `3c8b2a8` since today's move; every branch tip equals its row, every working tree clean (checked after the move) |

### 2. The cut and the reassembly

Run on a Longleaf login node, no Slurm job, from any directory. The cut takes about 3 to 5 minutes, the reassembly 7 to 24; one core and a few GB. Paste in the parts the `#` lines mark:

* **Part 1, the cut and its eight confirmations, together.** Right: the cut's last two lines are `dev clone: built release v0.1.5 in /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.5 with 99 repositories (7 from the development clone) and its environment; ...` and `dev clone: not frozen; ...`; the `ls` prints `No such file or directory`; the seven `rev-parse` lines print `0f2045689fd0ad519583a44f74e798e32af6bfe7`, `f83fcccdcd59abe4994d95903fcc3814e63e1382`, `ce32575ac9ec70d5ffffc15c7b1dcd1ddd655437`, `d9d7507a42fc3869370679f1a1cc2486883941c8`, `3c8b2a8475ea4bcc2ca685e954a65b60fc77e7c8`, `286156aa9d1a7498368f660e537e3751b6c1e3be`, `90208485fa96e044083d5f08109c507418e7be64`. If any differs, stop and send me the output.
* **Part 2, the freeze.** Right: `chmod` prints nothing, `find` prints `0`.
* **Part 3, seven lines together.** Right: the two `mv` lines print nothing and `wc -l` prints `11`. Then `raft setup` alone (Enter at every prompt except "Provide a repository for RAFT Nextflow modules", where you type `/proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.5/modules`); then `raft test-dependencies` alone (if it asks to install, type `n`, stop and send me its output).
* **Part 6, the rest, together.** Right: the setup line reports the project set up; the parameter write and the nine reference loads print RAFT's banner and nothing else; `ls -l` prints the two links.
* **Then the assembly check, its own line.** Right: last line `0 failure(s)`; check 8 shows each of the seven repositories at the commit above.

```
tmux new -A -s v015
# ---- part 1: paste the next eight lines together.
bash /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/dev_clone/create_dev_clone.sh --release v0.1.5 /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.5
ls /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.5/INCOMPLETE
git -C /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.5/modules/workflows/lens rev-parse refs/heads/lens-v1.9.2
git -C /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.5/modules/tools/mhcflurry rev-parse refs/heads/lens-v1.9.2
git -C /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.5/modules/subworkflows/seq_variation rev-parse refs/heads/lens-v1.9.2
git -C /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.5/modules/subworkflows/immuno rev-parse refs/heads/lens-v1.9.2
git -C /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.5/modules/tools/lenstools rev-parse refs/heads/lens-v1.9.2
git -C /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.5/modules/tools/star rev-parse refs/heads/lens-v1.9.2
git -C /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.5/modules/tools/samtools rev-parse refs/heads/lens-v1.9.2
# ---- end of part 1. Check its output, then part 2: the freeze.
chmod -R a-w /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.5
find /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.5 ! -type l -perm -u+w | wc -l
# ---- part 3: paste the next seven lines together.
mv /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01 /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01.v0.1.4-assembly-20261017
source /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.5/env/venv/bin/activate
unset JAVA_HOME NXF_JAVA_HOME NXF_VER
mkdir -p /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01
mv /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01.v0.1.4-assembly-20261017/star_alignments.silly_kirch /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01/star_alignments.silly_kirch
cd /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01
ls star_alignments.silly_kirch | wc -l
# ---- type the next line alone and answer its prompts.
raft setup
# ---- type the next line alone.
raft test-dependencies
# ---- part 6: paste the rest together.
ln -s /proj/bgvincentlab/references references/lab_store
touch references/dummy_file
cp /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.5/lenstools/src/review_scoring_defaults.yaml references/review_scoring_defaults.yaml
cp /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/workspace/artifacts/A026_cta_self_gene_list/cta_self_gene_list.txt references/cta_self_gene_list.txt
cp /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/raft_setup/references_placed_by_hand.tsv references_placed_by_hand.tsv
raft run --project-id lens_01 --workflow lens --version 1.9.2 --species human --input-data fastqs --workflow-profile standard --manifest /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/samples.tsv --setup-only --skip-downloads
raft update-parameters --source-config /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/lens.canine.config --dest-project lens_01
raft load-reference --project-id lens_01 --file /proj/bgvincentlab/references/canis_lupus_familiaris/ROS_Cfam_1.0/index/rsamtools-2.22.0/Canis_lupus_familiaris.ROS_Cfam_1.0.dna.toplevel.fa
raft load-reference --project-id lens_01 --file Canis_lupus_familiaris.ROS_Cfam_1.0.107.gtf
raft load-reference --project-id lens_01 --file Canis_lupus_familiaris.ROS_Cfam_1.0.107.pep.all.gencode_headers.fa
raft load-reference --project-id lens_01 --file /proj/bgvincentlab/references/canis_lupus_familiaris/ROS_Cfam_1.0/proteome/ensembl-116-107-1/Canis_lupus_familiaris.self_filter.ROS_Cfam_1.0-107.UU_Cfam_GSD_1.0-116.Dog10K_Boxer_Tasha-116.Basenji_breed-1.1-116.pep.gencode_headers.fa
raft load-reference --project-id lens_01 --file /proj/bgvincentlab/references/canis_lupus_familiaris/ROS_Cfam_1.0/lens_bundle/ensembl-116-107-2/snpeff/ROS_Cfam_1.0.107 --sub-dir ensembl-116-107-2
raft load-reference --project-id lens_01 --file mhcflurry-20200611
raft load-reference --project-id lens_01 --file dummy_file
raft load-reference --project-id lens_01 --file review_scoring_defaults.yaml
raft load-reference --project-id lens_01 --file cta_self_gene_list.txt
ls -l projects/lens_01/references/ensembl-116-107-2/ROS_Cfam_1.0.107 projects/lens_01/references/Canis_lupus_familiaris.self_filter.ROS_Cfam_1.0-107.UU_Cfam_GSD_1.0-116.Dog10K_Boxer_Tasha-116.Basenji_breed-1.1-116.pep.gencode_headers.fa
# ---- then the assembly check, alone.
python3 /proj/bgvincentlab/users/dbortone/raft_assistant_agent/tools/check_assembled_project.py --project-dir /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01/projects/lens_01 --config /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/lens.canine.config --store-root /proj/bgvincentlab/references --raft-references /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01/references --modules-root /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.5/modules --allowed /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/raft_setup/allowed_values.tsv
```

* **Revised on 2026-10-20 so the clone alignments keep their path:** part 3 is seven lines, not five; see "The clone alignments keep their path through the v0.1.5 reassembly" below. Part 3's `ls ... | wc -l` prints `11`: the eight alignment files, `SHA256SUMS`, `SOURCES.tsv` and `README.md`.
* **What changed from the block in "The v0.1.5 pre-cut list finished":** the lenstools confirmation now prints `3c8b2a8`, and the assembly check is placed inside the block; the lines themselves are unchanged. That block is superseded by this one.
* **How the branch was moved:** `dev_clone/take_self_utr_offset.sh`, run here at the user's answer. It refuses unless the lenstools module's tree is clean, `canine-lens-v1.9.2` is checked out and at `db35832` (or already at `3c8b2a8`); it fast-forwards the branch by the one commit (`git merge --ff-only`), writes `3c8b2a8` into the lenstools row of `clone_commits.tsv` with the reason added, and does nothing on a second run. Tested on a local clone of the development clone's lenstools module (`tests/test_take_self_utr_offset.py`, 5 passed). Run on the host it would now print `already done`.
* **One more failure is possible in the run, from this change:** `lenstools_get_self_peptide_read_count` stops with `the image's rna_utils.py holds N UTR-offset tests, not 2` if the image's file is not the source read on 2026-10-20. No overlay ignores it, so the run ends there. Send me the task directory.

### 3. The launch on v0.1.5

Run from a Longleaf login node after the assembly check has printed `0 failure(s)`. The first line opens or re-enters the tmux session; the run takes hours. Four pieces:

* **The login-node lines, pasted together.** Right: `squeue` lists no `nf-` job; `srun` gives a prompt on a compute node.
* **At the compute node's prompt, the next fifteen lines together.** Right: the four `ln` lines print nothing; `update-mounts` adds the FASTQ directory to `mounts.config`; `cp -l` prints nothing and `ls imgs | wc -l` prints `20`; the placement check ends `0 failure(s)` with four `as recorded` lines after about a minute; `grep -c` prints `1`; `singularity --version` prints an Apptainer version.
* **The `raft run` line, typed alone.**
* **When Nextflow has exited, the capture, the hard-link copy and the signs check, pasted together; then `exit`.** The capture prints `capture_run_provenance: wrote .../provenance/lens_01/<run>-<time>` and `run <run>, status OK; ...` after about 15 to 20 minutes; `cp` prints nothing; the signs check ends `0 wrong, 0 not yet`.

```
tmux new -A -s lens01
squeue -u $USER
srun --pty -p general -t 1-00:00:00 --cpus-per-task=8 --mem=32g --job-name=lens01_driver bash
# ---- end of the login-node lines. At the compute node's prompt, paste the next fifteen together.
source /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.5/env/venv/bin/activate
unset JAVA_HOME NXF_JAVA_HOME NXF_VER
export NXF_OPTS='-Xms1g -Xmx24g'
cd /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01
ln -s /proj/bgvincentlab/datasets/Hess_LINE1_2026/globus_downloads/rnaseq/NVS163A_Hess/9-15_S2_L001_R1_001.fastq.gz inputs/fastqs/9-15_S2_L001_R1_001.fastq.gz
ln -s /proj/bgvincentlab/datasets/Hess_LINE1_2026/globus_downloads/rnaseq/NVS163A_Hess/9-15_S2_L001_R2_001.fastq.gz inputs/fastqs/9-15_S2_L001_R2_001.fastq.gz
ln -s /proj/bgvincentlab/datasets/Hess_LINE1_2026/globus_downloads/rnaseq/NVS163A_Hess/PN-62_S1_L001_R1_001.fastq.gz inputs/fastqs/PN-62_S1_L001_R1_001.fastq.gz
ln -s /proj/bgvincentlab/datasets/Hess_LINE1_2026/globus_downloads/rnaseq/NVS163A_Hess/PN-62_S1_L001_R2_001.fastq.gz inputs/fastqs/PN-62_S1_L001_R2_001.fastq.gz
raft update-mounts --project-id lens_01 --dir inputs/fastqs
mkdir -p imgs
cp -l /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01.v0.1.4-assembly-20261017/imgs/*.img imgs/
ls imgs | wc -l
python3 /proj/bgvincentlab/users/dbortone/raft_assistant_agent/tools/fastq_placement_check.py --sheet projects/lens_01/inputs/metadata/samples.tsv --dir projects/lens_01/inputs/fastqs --dir inputs/fastqs --mounts projects/lens_01/workflow/mounts.config --sha256 /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/clone_fastqs.sha256
grep -c 'DLA-88\*34:01' projects/lens_01/inputs/metadata/samples.tsv
singularity --version
# ---- then type the next line alone.
raft run --project-id lens_01 --profile longleaf -k --nf-params='-c /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/lens.canine.ignore_errors.config -c /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/lens.canine.bwa_index_resources.config -c /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/raft_setup/longleaf.profile.config -c /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lineage.config'
# ---- when Nextflow has exited, paste the next three together, then type exit.
bash /proj/bgvincentlab/users/dbortone/raft_assistant_agent/tools/capture_run_provenance.sh /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01 lens_01 --outputs
cp -rlL /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01/projects/lens_01/outputs /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01/outputs.$(tail -n 1 /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01/projects/lens_01/logs/.nextflow/history | cut -f3)
python3 /proj/bgvincentlab/users/dbortone/raft_assistant_agent/tools/lens01_v015_signs.py /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01
```

* **Where each piece of the run's configuration enters:** the sample sheet and `lens.canine.config` at reassembly (`--manifest`, `update-parameters`), so they are in the new `main.nf`; the overlay (`lens.canine.ignore_errors.config`, for the viral and fusion arms), `lens.canine.bwa_index_resources.config` (the 80 GB bwa-mem2 index and the 30 min exit-read timeout), the profile (`longleaf.profile.config`) and `lineage.config` on the `raft run` line. Dropped from the v0.1.4 line, as "The v0.1.5 launch notes" said: the `bcftools_view` and `blastp` overlays and the `reference_rerun` overlay, whose two values are now `lens.canine.config`'s own.
* **The images are linked, not pulled again.** `cp -l` gives the new `imgs/` a second name for each of the 20 images the v0.1.4 runs used; it copies nothing. So the run uses the same image bytes as `silly_kirch` and `extravagant_faraday` (19 of the 20 were pulled by tag, and a tag can move) and waits on no conversion. Nextflow takes an image already in its cache directory by its file name; read, not run here. Leaving the line out costs only the pulls.
* **`-k` keeps RAFT from emptying `outputs/`;** on a new run directory there is nothing to empty, and the line stays the same for a relaunch, which resumes.
* **The STAR index:** the run builds it in `shared/` (16 cores, 48 GB, about 12 to 17 minutes) while it builds the bwa-mem2 index. The two `shared/` lines of "The dog STAR genome index" apply only once a store build exists; they are not in this block.

### 4. What a correct result looks like

`lens01_v015_signs.py` checks each of these and names the one that is wrong:

* **The run ended OK:** `history` gains a line with `OK`; `.nextflow.log` ends `Execution complete -- Goodbye`, with no `Session aborted` and no `Execution is retried`.
* **Only four tasks failed, each ignored once:** both `star_index_virus` and both `starfusion_mm`. No `bcftools_view` task and no `blastp` task exists, and the log holds `germ_and_som_vars_to_tumor_vars: Hess_DH82_Neoantigen_2026/9-15/ar-9-15 names no tumour DNA run (ad-); its tumour-variant merge is skipped` and the same for PN62.
* **The expression filters keep 86 SNV and 40 indel positions for 9-15, and 87 and 40 for PN62,** as on `extravagant_faraday`.
* **The mutation branches make peptides.** `lenstools_make_variant_specific_tx_seqs` writes `all_var_tx_seqs/` with 77 tumour/normal pairs (9-15, SNV), 78 (PN62, SNV) and 34 for each indel arm. These are what the corrected step built on `extravagant_faraday`'s inputs, where all 82 SNV and 37 indel transcripts per clone matched by bare ID; the pairs are fewer because a pair whose two sequences are identical is deleted. Then `lenstools_make_snv_peptides_context` and `lenstools_make_indel_peptides_context` complete for both clones.
* **The self-antigen read count keeps the 7 pairs the 5′ UTR offset restores.** For identifier `49d67e8617a90d0` (CABYR, `ENSCAFT00845023893`), the published `lenstools_get_self_peptide_read_count/<prefix>.peptide_read_counts.self.tsv` holds 60 pairs in 9-15 and 122 in PN62, against 59 and 116 on `extravagant_faraday`. Among them: `MISSKPRLV` in 9-15; `ISSKPRLVV`, `MISSKPRLV`, `VGSEKPLHL`, `SSKPRLVVPY`, `AVGSEKPLHL` and `KAVGSEKPLHL` in PN62. The other identifiers' rows are as before.
* **Each MHCflurry table holds more identifiers than `silly_kirch`'s,** whose 3 (9-15) and 2 (PN62) were all self antigens; each SNV or indel variant adds an identifier of its own. The uncut pair table `...annot.pmhcs.tsv` beside it is a regular file with the same number of rows.
* **The run reaches the report stage:** `lenstools_make_lens_report` completes for both clones. No canine run has reached it before, so this is where a new failure is likeliest.
* **The STAR alignments are published:** `outputs/samples/Hess_DH82_Neoantigen_2026/<clone>/ar-<clone>/star_alignments/` holds the sorted BAM, its index, `SJ.out.tab` and `Log.final.out`, each with link count 2 or more, and the BAM is the file in its `star_samtools_sort` task directory.
* **The provenance capture is written:** `provenance/lens_01/<run>-<time>/` with its `SHA256SUMS`, and the hard-link copy `outputs.<run>` beside `projects/`.
* **The signs check, tested:** `tests/test_lens01_v015_signs.py`, 12 passed under this image's Python and the release's Python 3.9.25. On a stand-in run it passes with every sign right and names each broken sign: a `bcftools_view` task, another failure, no transcript pair, self-antigen identifiers only, a self-antigen pair the offset should keep, a copy in place of a hard link, `Invalid cross-device link`, no report task, no capture (`not yet`). Read-only on `extravagant_faraday` it reproduces that run's numbers (86, 40, 87, 40; 5,106 rows and 3 identifiers; 3,856 and 2; 59 and 116 self-antigen pairs) and names its missing peptides and exactly the 7 pairs the stock code dropped. Not yet run on the host (RAF-AM01).

### 5. Time and cost

* **The cut, freeze and reassembly:** about 10 to 30 minutes on the login node, one core and a few GB; the network carries the 92 fork-point repositories from gitlab.com and the `lens-human-fastqs` clone.
* **The run: estimated 1.5 to 3 hours from the `raft run` line, not measured.** From the v0.1.4 runs: `fastp` 5 min per clone; both genome indexes in parallel, about 15 to 20 min (on 2026-10-17 STAR's index took 12 min and bwa-mem2's 16 min of writing); `star_map` 27 to 35 min per clone, in parallel; Salmon 3 to 4 min; then a chain of about 20 to 30 short tasks of 30 s to 2 min each, now including the peptide, read-support, agretopicity, annotation and report steps that have never run on dog.
* **The capture after it:** about 15 to 20 minutes inside the allocation (about 160 GB to read).
* **Cores, memory and nodes:** the driver holds 8 cores and 32 GB on one node for up to a day, released by `exit`. Its tasks: bwa-mem2 index 16 cores and 80 GB, STAR index 16 and 48 GB, each `star_map` 26 cores and 101 GB, at most two or three nodes at once (`silly_kirch` peaked at 53 CPUs and 208.5 GB across tasks).
* **Disk:** about 135 GB of `work/` and 39 GB of `shared/`, as the v0.1.4 run directory measures today; nothing for the images or the published alignments, which are hard links. The v0.1.4 run directory stays as it is beside it.

### 6. The failures that matter

Press Ctrl+C and send me the log or the task directory it names, if:

* **`Invalid cross-device link` with `Failed to publish file ... [link]`:** `work/` and `outputs/` are on different filesystems. The remedy is to keep `work/` in the project directory, not to change the publish mode. Nothing in this block moves `work/`.
* **A box titled "No Nextflow profile was found":** the profile did not reach RAFT, and the run would execute on the login node.
* **`No FASTQ files were found for prefix` or `Paired FASTQs are ambiguous`:** the links; run the placement check again.
* **`bcftools_view` in the trace for an `ar-` run:** the release does not carry seq_variation `ce32575`.
* **`Execution is retried` on any task of the SNV or indel arm, read support, pooling, agretopicity, annotation or the report:** a step that has never run on dog failed on its own account. Only the four tasks above are ignored; RAFT retries any other and then ends the run.
* **A peptide step that completes with an empty `*.mt_aa.fa` or `*.aa.fa`,** or `KeyError` in the indel peptide step: the 3′ keys or the transcript parse did not take.
* **`mhcflurry_predict` exits 1** with `allele returned empty scores: <allele>` or `allele removed by the dash filter: <allele>`.
* **`terminated for an unknown reason`** for a job `squeue` still lists.
* **The self-antigen read count's guard:** the message in "The cut and the reassembly" above.

### 7. The STAR index job: what it left, and why it stopped

* **Where:** `/proj/bgvincentlab/users/dbortone/raft_assistant_agent/.staging/index-star-2.7.10a.incomplete/`, with the Slurm log `index-star-2.7.10a.slurm-5828690.out` beside it. No `index-star-2.7.10a/` exists, so `tools/import_star_index.py` has nothing to import and was not run.
* **What the Slurm log says:** `mv: cannot stat 'Log.out': No such file or directory`, then `star index: this command failed (exit 1): mv Log.out logs/star_Log.out` and `star index: stopped; ... is left for inspection`.
* **STAR itself finished.** `logs/star_stdout.txt` ends `..... finished successfully` at 22:19:58 host time (02:19:58 UTC). `logs/time.txt`: 17 min 0 s wall, exit 0, peak RSS 26.3 GB on 16 threads.
* **The cause is in my job script, not in STAR or the input.** The script ran `rm -f index_files/Log.out` and then `mv Log.out logs/star_Log.out`. STAR 2.7.10a in `genomeGenerate` mode left its `Log.out` in `index_files/` and none in the working directory, so the first line removed the only copy and the second failed. The stand-in STAR of `tests/test_build_star_index.py` wrote `Log.out` in both places, which is why the tests passed (the case RAF-AM02 names). That STAR leaves none in the working directory is read from the result, not from STAR's source; the index the `lens_01` runs built also has no `Log.out`, which the stage removes the same way.
* **The index files are complete and are the run's own index, byte for byte.** All eight are present and not empty (26.1 GB in all: `SA` 19,669,614,240 bytes, `Genome` 2,467,037,184, `SAindex` 1,565,873,619). `chrNameLength.txt` equals the genome's `.fai` (376 sequences). Compared with `cmp` against `lens_01/shared/.../star_index/index_files/`: `Genome`, `SA`, `SAindex` and the four `chr*.txt` files are identical; `genomeParameters.txt` differs only in its first line, the command as STAR echoes it (`/usr/local/bin/STAR` in the job, `STAR` in the stage). The image copied in has the recorded SHA-256 `b2b614865a85c28774f7d424cf7942b2985de937618e731ba1ae86dfb7ee42a0`.
* **What was not written:** `files.sha256`, `job.txt`, `README.md`, and STAR's `Log.out`, which is gone. So the directory is not a staged build, and nothing in it was changed.
* **What a rebuild needs, if the user wants one:** one corrected line in the job script (move `index_files/Log.out` to `logs/star_Log.out` in place of removing it, and require no `Log.out` in the working directory), a stand-in test that writes it only in `index_files/`, moving `.incomplete` away, and the same `sbatch` line: 16 cores, 48 GB, about 20 minutes. Not written, as the item asked; an item to RAFT commissions it.
* **Two things about timing:** the job copies its STAR image from `lens_01/imgs/`. After the reassembly that path is the new run directory's, which holds the image again only once the launch block's `cp -l` has run. And the run in section 3 does not wait on this build.

### 8. What stands before the first v0.1.5 run that makes mutation peptides (2026-10-20)

0. **Write the clone alignments' README.** The user, by the one line in section 3 of "The clone alignments keep their path through the v0.1.5 reassembly"; it unblocks `A039` and does not wait on the cut.
1. **Cut, freeze and reassemble, then the assembly check.** The user, by section 2.
2. **Launch, then the capture, the copy and the signs check.** The user, by section 3.
3. **Whether to rebuild the dog STAR index for the store.** The user; not needed for this run.

Settled since the last list, so off it: the self-antigen read-count change joins v0.1.5 (the user, 2026-10-20, B44), and the branch is moved; the variant-annotation change stays out, for the first dog run with DNA.

## The clone alignments keep their path through the v0.1.5 reassembly, and their store gets its origin record (2026-10-20)

Two Meta-Agent items, both before other work. From `project-manager-Hess_DH82_Neoantigen_2026`: part 3 of the cut-and-reassembly block moved `lens_01` aside with the clone alignments inside it, and the analysis agent's clone-RNA phasing step (`A039`) declares four of those files at `/project_raft/lens_01/star_alignments.silly_kirch/`. From the Meta-Agent: the contract's validator refuses those four declared inputs because their directory has no origin record. Nothing was cut, moved, launched, linked or deleted; the store is bound read-only here, so its README is the user's one command below.

### Read this first

* **The store goes back to its own path one line after the new `lens_01` is made.** Part 3 of section 2 of "The first v0.1.5 run of `lens_01`" now runs `mv .../lens_01.v0.1.4-assembly-20261017/star_alignments.silly_kirch .../lens_01/star_alignments.silly_kirch` right after `mkdir -p .../lens_01`, so the four paths `A039` declares resolve again before `raft setup` starts. No project artifact changes, and the analysis agent changes nothing.
* **The files and their checksums do not change.** Both directories are on one filesystem, so `mv` renames: every file keeps its inode, its bytes and its link to the task file in `work/`, which now sits under `lens_01.v0.1.4-assembly-20261017/projects/lens_01/work/`. Tested on a stand-in (below).
* **The store's README is written by the script that makes the store.** `link_star_alignments.sh` writes `README.md` on every build, and `--readme-only` writes it into the existing store without touching the alignments, `SHA256SUMS` or `SOURCES.tsv`. The record lives in the store directory, which is where the files stay, so it is written once.
* **The user's one command, now, before or apart from the cut:** the line in "The README for the existing store", below.

### 1. Why the store goes back rather than to a new place

* **Moving it back changes no declared path.** The other answer, a store outside any run directory (for example `raft/star_alignments.silly_kirch/`), would need the analysis agent to rewrite four declared paths in `A039`'s manifest and record why; the item asked for the answer that changes no artifact.
* **`raft setup` does not mind the extra directory.** In RAFT 1.5.2 (`raft/src/raft/utils.py`, `setup`, read in the v0.1.4 release) it writes `.raft.cfg` and its own directories in the working directory and checks nothing else there.
* **Nothing of mine reads it by accident.** `capture_run_provenance.sh` walks `projects/lens_01/work/` and `outputs/`, and `lens01_v015_signs.py` reads `outputs/samples/.../star_alignments/`; neither looks at the RAFT root's top level.
* **What would change the answer:** the analysis agent wanting the store outside run directories for good. Then the move-back line would name that place, and `A039`'s manifest would change with it.

### 2. Exactly which lines changed in the block

* **Added after `mkdir -p .../raft/lens_01`:** `mv /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01.v0.1.4-assembly-20261017/star_alignments.silly_kirch /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01/star_alignments.silly_kirch`.
* **Added after `cd .../raft/lens_01`:** `ls star_alignments.silly_kirch | wc -l`, which prints `11` (eight alignment files, `SHA256SUMS`, `SOURCES.tsv`, `README.md`), or `10` if the README command below has not been run.
* **Changed:** the part 3 marker reads "paste the next seven lines together", not five. Every other line of parts 1 to 6 and the assembly check is as it was.
* **Superseded:** the sentence in "The v0.1.5 pre-cut list finished" saying the analysis agent then reads the alignments under `lens_01.v0.1.4-assembly-20261017/`. It reads them where it always has.

### 3. The README for the existing store

Run on a Longleaf login node, from any directory, before the cut or without it. It checks each file's inode and size against `SOURCES.tsv` and each checksum line against the table, reads no file's bytes, and writes only `README.md`; under a second. Right: `link_star_alignments: README.md written in /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01/star_alignments.silly_kirch; its 8 files and SHA256SUMS left as they were`.

```
bash /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/star_alignments/link_star_alignments.sh --readme-only /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01
```

* **Run here as far as a read-only bind allows:** on `/project/raft/lens_01`, every inode, size and checksum-line check passed, and the script stopped at the write with `Read-only file system`. Not yet run on the host (RAF-AM01).
* **What the README says:** the run (`silly_kirch`, its start, status, Nextflow session and script revision), the run's provenance capture (`provenance/lens_01/silly_kirch-20261020T002744Z/`), release `v0.1.4`, RAFT 1.5.2, Nextflow 26.04.6, the `star` and `samtools` module commits, the image each task ran in with the image file's SHA-256, when the store was made, the two commands that make it again (before and after the reassembly), that the files are hard links into the run's `work/`, and what `SHA256SUMS` and `SOURCES.tsv` hold. Every value is read from the capture and the task directories' `.command.run`. Not in those records, and said so in the README: the registry digest of either image.
* **The contract's check, after the command:** `python3 /contract/tools/validate_project.py /project/workspace` should name no origin-record problem for `A039`'s four alignment inputs. In this session it cannot say either way: the declared paths are `/project_raft/...`, not bound here, so it lists them as "not visible in this session; not checked". The test below runs the validator's own `origin_record` function on a stand-in store instead.

### 4. The script and its tests

* **`link_star_alignments.sh`:** writes `README.md` on every build; `--readme-only` for an existing store; an optional second argument names the store directory, for a rebuild after the reassembly (`<moved root> <lens_01/star_alignments.silly_kirch>`).
* **`tests/test_link_star_alignments.py`: 18 passed** (8 new). New: the build writes the record with the run, release, toolchain, images, rebuild command and the hard-link statement, and no em dash; the contract's `origin_record` finds it for each of the eight files, in the store's own directory; `--readme-only` adds `README.md` and leaves every other file's inode and modification time; it needs no `work/`; it refuses a file that is not the recorded inode, a checksum file unlike the table, and a directory the script did not make; and part 3's two moves, on a stand-in, keep every inode and every checksum, after which a rebuild with the two arguments keeps the links and names the moved root.

## Why the v0.1.5 recipe rebuilds `lens_01` from a fresh `raft setup`, and what keeping the Nextflow cache would take (2026-10-20)

A Meta-Agent item (`project-manager-Hess_DH82_Neoantigen_2026`), before other work. The user read the cut-and-launch recipe in "The first v0.1.5 run of `lens_01`" and asked why it starts from a fresh `raft setup`, which leaves the cache of `extravagant_faraday` behind. Read in RAFT 1.5.2's source in the v0.1.4 release, in the development clone, and in `lens_01` through its read-only bind (`history`, `trace-20261019-75142154.txt` of `extravagant_faraday`, the 95 module clones in `workflow/modules/`). Nothing was cut, moved, launched or deleted. Toolchain reached here: `raft` 1.5.2 (commit `f006cdb`), `nextflow` 26.04.6 build 12646 and Java 21.0.12.1, all from the v0.1.4 release; v0.1.5 is not cut, so its `raft` cannot be run.

### Read this first

* **The record gives no reason for the fresh setup.** It was carried over from the reassembly recipe of 2026-10-17 (`raft_setup/REASSEMBLE.md`), written when the v0.1.4 assembly's `work/` was still empty ("Nothing has run from the v0.1.4 assembly"). Once `silly_kirch` and `extravagant_faraday` had filled `work/`, I did not weigh what moving it aside costs. That was my omission.
* **Under the user's rule on RAFT's built-in commands, something does force it.** No RAFT command moves an existing assembly's modules to a new release, and hand-editing the module clones RAFT built is what the user's rule on built-in commands forbids (D-187, RAF-U13). The evidence is under "What stops v0.1.5 being applied" below.
* **More changes between the two runs than the lenstools commit.** Six of the seven canine repositories differ between the v0.1.4 assembly and v0.1.5; only mhcflurry is the same (the table under "What changes between" below).
* **An in-place update is possible only by hand,** so its recipe is not written. If the user makes an exception to the rule on built-in commands (D-187) for this assembly, I write it; "If the user allowed an in-place update" below says what it would rerun and what it would keep.
* **I recommend the fresh route.** It costs about 1 to 2.5 hours more wall time, and the run it gives is one release's code end to end from the FASTQs, with one release in its record ("The two routes side by side" below).

### 1. What stops v0.1.5 being applied to the existing assembly with RAFT's own commands

* **`raft load-module` skips a module already loaded.** `modules.py` line 539: `Module ... is already loaded into project ... Skipping...`. The dependency walk skips it the same way. So `raft run --setup-only` or `load-module` on the existing project leaves all 95 clones at their v0.1.4 commits.
* **`raft update-modules` pulls each module's checked-out branch from that clone's `origin`** (`update_modules`, `modules.py` lines 1236 to 1255). Two things stop it here:
  * **Every clone's `origin` is the v0.1.4 release's `modules/`,** which is frozen, so a pull finds nothing new. Pointing `origin` at v0.1.5 is a `git remote set-url` by hand in a clone RAFT made.
  * **92 of the 95 clones are on a detached HEAD**, at the `lens-v1.9.2` tag; only lens, seq_variation and mhcflurry, the three v0.1.4 took from the development clone, are on a branch. `update_modules` reads `repo.active_branch`, which raises `TypeError: HEAD is a detached symbolic reference` on such a clone (tried here with the release's GitPython on a clone made with `git clone --branch <tag>`). The function catches only `GitCommandError`, so the command stops at the first detached module.
* **What is missing in RAFT:** a way to reload or repoint the modules of an existing project, for example `update-modules` taking a module root and a branch, and handling a detached HEAD. Without it, the only route RAFT itself provides to an assembly on v0.1.5 is a new `raft setup` and `raft run --setup-only` under a `.raft.cfg` that names v0.1.5's `modules/`, which is what the recipe does.

### 2. What changes between `extravagant_faraday`'s assembly and v0.1.5

| repository | in the v0.1.4 assembly | in v0.1.5 | what changes for a task |
|---|---|---|---|
| lens | `c8e92c6` | `0f20456` | agretopicity takes the SNV arm's peptide FASTAs; workflow wiring only |
| seq_variation | `e0b9f49` | `ce32575` | `bcftools_view` is not called for runs without tumour DNA; workflow wiring only |
| immuno | `7657759` (fork point) | `d9d7507` | `extract_germline_counterparts` new; `add_agreto_metadata` changed; no `blastp` |
| lenstools module | `deba200` (fork point) | `3c8b2a8` | script changed in `lenstools_make_tx_table`, `lenstools_get_3prime_seq_bed`, `lenstools_make_variant_specific_tx_seqs`, `lenstools_get_indel_peptide_read_count`, `lenstools_get_self_peptide_read_count`; a `publishDir` added to `lenstools_annotate_pmhcs` |
| star module | `a8eb61e` (fork point) | `286156a` | a `publishDir` added to `star_map`; script unchanged |
| samtools module | `fffe73b` (fork point) | `9020848` | a `publishDir` added to `samtools_sort_tagged` and `samtools_index_process`; scripts unchanged |
| mhcflurry | `f83fccc` | `f83fccc` | none |

* **Read with a process-by-process comparison** of each module file at the two commits in the development clone (`scratch/proc_diff.py`, not kept in Git). No changed process adds a parameter the assembled `main.nf` lacks.
* **The parameters change too, but not in a way that touches the cache.** `lens.canine.config` now names the bundle-2 snpEff database and the four-dog self-filter that `extravagant_faraday` took from `lens.canine.reference_rerun.v0_1_4.config`; both resolve to the same paths in `lens_01/projects/lens_01/references/`.

### 3. If the user allowed an in-place update: what reruns and what stays cached

These are expected from the process changes above and Nextflow's task hash (script, inputs, container; not `publishDir`, as the STAR alignments item recorded). Read, not run.

* **Stays cached, about 150 of the 186 tasks:** everything up to and including `lenstools_make_variant_specific_vcfs`. That is the inputs, `fastp`, both genome indexes, `star_map`, the sort and the indexes, Salmon, `snpeff_ann` and the expression filters, and the self-antigen and cancer-testis peptide steps.
* **Republished from the cache:** the STAR alignments. `star_map`, `star_samtools_sort` and `samtools_index_rna` stay cached, and Nextflow publishes a cached task again (tried for the STAR alignments item), so `star_alignments/` would hold `silly_kirch`'s BAMs, the inodes `star_alignments.silly_kirch` already names.
* **Reruns:** `lenstools_make_variant_specific_tx_seqs` for both arms and clones, and everything after it: the peptide steps, `combine_peptide_fastas`, MHCflurry, the pair annotation and filters, the read counts (the self-antigen one with its own script change), agretopicity with its new steps, and the report stage, which has never run on dog. `lenstools_get_3prime_seq_bed` reruns with the indel arm's 3′ tail after it. `lenstools_make_tx_table` reruns in seconds; only the report stage reads it.
* **No longer runs:** `bcftools_view`, `make_blastp_inp_file` and `blastp`.
* **Time, estimated:** about 20 to 45 minutes from the `raft run` line. `extravagant_faraday`'s comparable chain took 10 min 34 s; MHCflurry took 1 to 2 min per clone on `silly_kirch` and will score more peptides; the report steps are new. Against this, the fresh route: 1.5 to 3 hours for the run ("Time and cost" in "The first v0.1.5 run of `lens_01`"), plus 7 to 24 minutes of reassembly. `silly_kirch` took 1 h 4 min with both genome indexes already built; a fresh run builds them again, about 15 to 20 minutes before `star_map` can start.
* **What the hand route would be:** in each of the six changed clones, fetch `lens-v1.9.2` from the v0.1.5 release and check it out; then `raft update-parameters` with `lens.canine.config`; then launch without `-k`, so RAFT clears `outputs/` and every cached task publishes again, and without the three v0.1.4 overlays. Not written as a block, for the reason under "What stops v0.1.5 being applied".

### 4. What the in-place route gives up

* **One release per run.** The user's decision on the canine LENS (D-167, RAF-U11) has a run use one pinned release. In place, `.raft.cfg` still names v0.1.4's `modules/`, 89 clones name v0.1.4 as `origin` and six name v0.1.5. The code would be v0.1.5's, since the 89 are the same fork-point commits in both, but the capture's module table would have to be read as two releases to say so.
* **A run of one release from the FASTQs.** About 150 of the tasks would come from `silly_kirch` and its four earlier launches, run under v0.1.4 with overlays v0.1.5 drops (`bcftools_view` and `blastp` ignored, the reference rerun). Their code is unchanged, so their outputs are expected to be the same; the fresh run is what shows it, and it is the first end-to-end run of the release that a later dog project would also use.
* **Not given up: the path the clone-RNA phasing step (`A039`) reads.** In place, nothing moves, so `star_alignments.silly_kirch/` stays where the phasing step declares it. The fresh recipe moves it back to the same path one line after making the new `lens_01`. Either way the four declared paths resolve.
* **Not given up: the earlier runs' outputs.** `outputs.silly_kirch` and `outputs.extravagant_faraday` are hard-link copies outside `projects/`, untouched by either route.

### 5. The two routes side by side

| | fresh `raft setup` (the recipe as written) | in place, by hand |
|---|---|---|
| allowed under the rule on built-in commands (D-187) | yes, RAFT's own commands | no: edits the module clones RAFT built |
| tasks rerun | all, about 186 | about 35, from the transcript-sequence step on |
| run time, estimated | 1.5 to 3 h, plus 7 to 24 min of reassembly | 20 to 45 min |
| compute | both genome indexes and two `star_map` tasks of 26 cores and 101 GB again | peptide, MHCflurry and report tasks only |
| disk | about 135 GB more `work/` and 39 GB more `shared/` | a few GB |
| provenance | one release, one assembly, one run from FASTQ | release split across clones; about 150 tasks from v0.1.4 launches |
| the phasing step's alignment paths (`A039`) | resolve (moved back in part 3) | resolve (nothing moves) |

* **Recommendation: the fresh route,** as written in "The first v0.1.5 run of `lens_01`". The in-place route saves about 1 to 2.5 hours of wall time and one round of index builds and alignment, and breaks the user's rule on built-in commands and a single-release record.
* **What would change it:** the user making an exception to the rule on built-in commands (D-187) for this assembly. Then I write the in-place block, with its checks, as a script the user runs by one command.

## Can a changed module be reused from the cache when `lens_01` is repointed in place to v0.1.5, and what guards it (2026-10-20)

A Meta-Agent item (Bob), before other work, following the user's reply to "Why the v0.1.5 recipe rebuilds `lens_01` from a fresh `raft setup`" above. It asks for the measurement that decides whether the in-place route is sound, not for a decision on the rule on built-in commands (D-187), which stays the Meta-Agent's. Nothing was cut, repointed, launched or deleted, and no Nextflow task was started: this is read in source and in `lens_01` through its read-only bind, not run. Toolchain reached here: `raft` 1.5.2 (commit `f006cdb`), `nextflow` 26.04.6 build 12646 and Java 21.0.12.1, all from the v0.1.4 release. Sources: Nextflow's `TaskHasher.groovy`, `TaskRun.groovy`, `TaskProcessor.groovy`, `DefaultContainerResolver.groovy` and `HashBuilder.java` at tag `v26.04.6` on GitHub, checked against the constant pool of `TaskHasher.class` in the jar embedded in v0.1.4's `env/venv/bin/nextflow` (the same methods, in the same order); the 95 module clones in `lens_01/projects/lens_01/workflow/modules/`; the v0.1.5 commits in the development clone; the trace `trace-20261019-75142154.txt` and capture `extravagant_faraday-20261020T010850Z` of `extravagant_faraday`. The comparison scripts are `scratch/nfhash_20261020/section_diff.py` and two inline scans, not kept in Git.

### Read this first

* **No changed module code can be reused from the cache in this run.** The task hash covers the text of each process's `script:` block and its container's name, and every process whose script differs between the assembly and v0.1.5 gets a new hash.
* **What can slip through is not code.** Two things can: a container image file replaced under the same name, and an input file changed in place at the same path and size. Both are checkable before the resume against checksums `extravagant_faraday`'s capture already holds.
* **The in-place route is sound on this measurement, with those two checks.** That answers only whether the route is safe. Whether the rule on built-in commands (D-187) allows it is still open.
* **One hole I cannot close without running something.** I cannot show that a fresh v0.1.5 assembly would write the same `nextflow.config` and `main.nf` as the repointed one, because that needs a `raft setup` ("Assembly files a repoint does not regenerate", below).

### 1. What the task hash covers, in Nextflow 26.04.6

* **The hash is built from these keys and no others** (`TaskHasher.compute()`, lines 49 to 130): the session ID; the fully qualified process name; `task.source`; the container fingerprint when containers are enabled; each input's name and value; `eval` output commands; the global variables and `task.ext.*` values the script references; the project `bin/` scripts the script names; and the `module`, `conda`, `spack` and `arch` directives. The cache mode decides how a file input is hashed.
* **`task.source` is the source text of the `script:` block,** set from the block itself (`TaskRun.groovy` line 886), or the template file's text when `template` is used (line 915). Groovy lines inside `script:` before the command string are part of it, as `star_map`'s `def gtf_proxy` is.
* **The container fingerprint is the image name, not its content.** `getContainerFingerprint()` returns `ContainerInfo.hashKey` (lines 737 to 740), and `DefaultContainerResolver` sets that to the resolved name string (lines 61 and 73). No digest and no file checksum enters the hash.
* **Directives other than `ext` are not hashed:** `publishDir`, `label`, `cpus`, `memory`, `cache`, `errorStrategy`, `when`. This is why `star_map`, `star_samtools_sort`, `samtools_index_rna` and `lenstools_annotate_pmhcs` stay cached while v0.1.5 adds a `publishDir` to each.
* **Every process this run executes declares `cache 'lenient'`.** That holds for all 53 of the 66 executed process names that are defined under their own name; the other 13 are aliases or are defined in `lens.nf`. In lenient mode a file input is hashed by path and size, without modification time or content (`HashBuilder.hashFileMetadata`, lines 403 to 425), and a directory input by its path and the directory entry's own size.

### 2. Which processes the repoint changes, and what the hash does with each

* **Only six of the 95 clones change, read again here.** In the assembly, 89 clones are at the commit the development clone's v0.1.5 branch holds. lens, seq_variation, immuno, lenstools, star and samtools differ. Every clone is clean (no uncommitted files) at the commit `extravagant_faraday`'s `modules.tsv` records.
* **None of the seven canine repositories' `.config` files changes,** so every container name the assembled `nextflow.config` takes from them is the same in v0.1.5.

| process (repository) | what changes | hash | on resume |
|---|---|---|---|
| `lenstools_make_variant_specific_tx_seqs`, `lenstools_get_3prime_seq_bed`, `lenstools_get_self_peptide_read_count`, `lenstools_make_tx_table` (lenstools) | `script:` | new | rerun |
| `lenstools_get_indel_peptide_read_count` (lenstools) | `script:` | new | runs; never ran before |
| `add_agreto_metadata` (immuno) | directives, inputs, `script:` | new | runs; never ran before |
| `extract_germline_counterparts` and the subworkflow `pmhcs_with_patient_snv_fastas` (immuno) | new | new | runs |
| `lenstools_annotate_pmhcs` (lenstools), `star_map` (star), `samtools_sort_tagged`, `samtools_index_process` (samtools) | `publishDir` only | same | cached, published again |
| `manifest_to_lens` (lens), `germ_and_som_vars_to_tumor_vars` (seq_variation), `calculate_agretopicity` (immuno) | workflow wiring | reaches the hash only through the inputs it passes and the process names it calls | the tasks downstream of a changed input rerun |

* **A rerun propagates downstream by path.** A rerun task writes to a new work directory, so every task that reads its outputs sees new input paths and gets a new hash.

### 3. Classes of change that could slip through, measured for this run

* **(a) An image replaced under the same name: can slip.** The hash sees `spvensko/lenstools:1.9.2`, not the file `lens_01/imgs/spvensko-lenstools-1.9.2.img` that Singularity runs from its cache directory. If that file were replaced, or deleted and pulled again from a tag that has moved, a cached task would be reused although the image differs. The code the lenstools, subjoin and virdetect steps run from inside their images (`/opt/lenstools/lenstools.py`, `/opt/combiner.py`, `/opt/virdetect/*.sh`) is image content, so it falls in this class too. No v0.1.5 change touches an image, so this happens only if `imgs/` changed after `extravagant_faraday`.
* **(b) An input changed in place at the same path and size: can slip.** Because every executed process is `cache 'lenient'`, a reference file replaced by one of equal size, or a file changed inside an index or snpEff database directory, is reused. This is a reference or input fault, not a code fault, but the result is the same silent reuse. v0.1.5 names the same paths in `lens_01/projects/lens_01/references/` as the reference-rerun overlay did, so nothing changes here unless a file was replaced after `extravagant_faraday`.
* **(c) A parameter the hash does not see: does not slip code.** A parameter the script references is hashed by its value. One that steers the wiring reaches the hash through the inputs it produces. Parameters used only in directives, in `when:`, or as `task.cpus` and `task.memory` inside the script are not hashed. None of these changes a process's code: `when:` decides whether a task runs at all, and the rest set resources and where outputs are published. The in-place script prints the parameter difference, so a reader can check this.
* **(d) A script that is unchanged while something it calls changed: does not occur in this run.** A process script can call a Groovy function defined at the top of a module file, and that function's body is not hashed. No executed process calls one. Every `def` at the start of a line in the assembly's module files is Python inside a script string (checked for `sliding_window` in mhcflurry, `to_std` in immuno, `open_text` in lenstools and `fail` in utilities), and so is part of `task.source`. A process cannot include anything. The only project `bin/` script is `clean_work_files.sh`, which is hashed when a script names it. This is a check to repeat for each release, not a guard for this one.
* **(e) Assembly files a repoint does not regenerate: a record gap, not a cache gap.** `main.nf` and `nextflow.config` are written at assembly. The parameters in `main.nf` would be rewritten by `raft update-parameters`. The container names in `nextflow.config` come from module `.config` files that do not change. Whether a v0.1.5 `raft setup` would write a byte-identical `nextflow.config` cannot be shown without running one (the named hole).

### 4. The smallest guard for each class that can slip

* **For (a): check every image before the resume, and stop on a mismatch.** `extravagant_faraday`'s `images_used.sha256` holds the SHA-256 of all 20 images in `lens_01/imgs/`. If `sha256sum -c` passes, no image changed and nothing needs forcing. If one fails, the image is not the one the cache was made with. Forcing only its processes would mix two images in one run, so the smallest sound response is to stop.
* **For (b): check every input before the resume, and force only the readers of a changed one.** `extravagant_faraday`'s `inputs.sha256.tsv` records each input's checksum. For an input that no longer matches, the processes that read it are forced to rerun with an overlay of one line per process, passed like the v0.1.4 overlays: `process { withName: 'snpeff_ann' { cache = false } }`. With `cache = false`, Nextflow skips the existing work directory, leaves it in place and makes a new one (`TaskProcessor.checkCachedOrLaunchTask`, lines 802 to 847). Every downstream task then reruns by path. A person running the resume names the process by its short name, or by its full name (`manifest_to_lens:...:snpeff_ann`) to force one call site only.
* **To see the hashes themselves:** `-dump-hashes json`, passed through `raft run -n`, writes each task's hash keys to `.nextflow.log`, including `task.source` and the container name. A reader can then confirm, for any task reported as cached, that its source matched.

### 5. What the in-place repoint script would do, step by step (described, not written)

One command, run by the user on the host from `lens_01`. It has two modes: a default mode that checks and repoints, and a `--report` mode that reads the run afterwards. It starts no Nextflow task.

1. **Refuses to start unless every check passes.** No Nextflow run is live in `lens_01` (no lock in `.nextflow/`). Each of the 95 clones is clean and at the commit `extravagant_faraday`'s `modules.tsv` names. The v0.1.5 release exists. `sha256sum -c` passes for `images_used.sha256`, and every row of `inputs.sha256.tsv` matches. A failed input row is printed with the processes that read it, and the script stops; the user then decides whether to add the `cache = false` overlay.
2. **Prints what differs between v0.1.4 and v0.1.5,** before changing anything. For each of the 95 clones it prints the module name, the assembly commit, the v0.1.5 commit, and whether they are the same. For each of the six that differ it prints the process-by-process table under "Which processes the repoint changes", with each process's section that changed and the result expected on resume. It also prints any module `.config` file that differs (expected: none) and the parameters `raft update-parameters` would change in `main.nf`.
3. **Records the state it is about to change,** in a new file in the run's `provenance/`: each clone's commit and `origin`, and `.raft.cfg`'s `nextflow_repos.nextflow_modules`. This is what an undo would read.
4. **Repoints the clones.** For all 95, `origin` is set to the matching directory in v0.1.5's `modules/`, so the module table names one release. For the six that change, it fetches from that `origin` and checks out the v0.1.5 commit, then verifies HEAD equals the commit in v0.1.5's module table. The 89 others keep their commit. `.raft.cfg` names v0.1.5's `modules/`.
5. **Writes the parameters** with `raft update-parameters` and v0.1.5's `lens.canine.config`, and prints the difference in `main.nf`.
6. **Leaves alone:** `work/`, `shared/`, `references/`, `inputs/`, `imgs/`, `logs/`, the copies `outputs.silly_kirch`, `outputs.extravagant_faraday` and `star_alignments.silly_kirch`, the assembled `nextflow.config`, and the v0.1.4 release.
7. **Prints the one launch command** without running it: `raft run` with the profile and `-c` files of v0.1.5's recipe, none of the three v0.1.4 overlays, without `-k`, and with `-dump-hashes json` passed through `-n`.
8. **`--report`, after the run, reads the new trace and the log.** It prints each process with its cached and completed counts. It flags the failure that matters, a process whose `script:` changed (the table under "Which processes the repoint changes") shown as `CACHED`, and also any process expected to stay cached that ran again. For any cached task it compares the `task.source` hash entry with the v0.1.5 script.

### What would change this answer

* **A different Nextflow version.** The hash keys are read for 26.04.6 and need reading again for another version.
* **A module change in a later release that calls a top-level Groovy function from a script, or changes a module `.config` file.** Classes (d) and (e) are measured for v0.1.5 only.
* **Running it.** This is read, not run. The `--report` mode on the real resume is what would show it.

## The in-place repoint script, with its three checks (2026-10-20)

A Meta-Agent item (Bob), before other work. The Meta-Agent ruled that moving an existing assembly to a new workflows release in place is a supported route (D-334), with a rebuild from nothing as the fallback, and commissioned the script described in part 5 of the section above. Nothing was cut, repointed, launched or deleted here, and no Nextflow task started. Toolchain reached: `raft` 1.5.2 (commit `f006cdb`), `nextflow` 26.04.6 build 12646 and Java 21.0.12.1, from the v0.1.4 release.

### Read this first

* **The script is `tools/repoint_assembly.py`, one command with two modes.** The repoint mode checks, repoints and prints the launch line; `--report` reads the resumed run. It takes the RAFT run directory, the project, the release, the capture and the parameter file as arguments, so it serves any project. No Hess path is written into it.
* **It stops on any of the three checks, and the assembly is then as it was.** Checks 1 and 2 and the fresh setup change nothing in the assembly. If the comparison with the fresh setup fails after the repoint, the script restores every clone's commit, branch, refs and origin, plus `.raft.cfg` and the files of `workflow/` and `.raft/`, from the record it wrote first.
* **Checks 1 and 2 passed on `lens_01` today, read-only:** all 20 images and all 144 input files match `extravagant_faraday`'s capture. So no process needs forcing today. The script hashes them again when the user runs it.
* **The fresh-setup check (check 3) could not be exercised on the real data,** because v0.1.5 is not cut. It is tested on stand-in releases, where it passes when the wiring is the same and stops and restores when a module adds a parameter.
* **It also stops on a module change the task hash cannot see:** a top-level Groovy function that a process script calls, or a file under `templates/`, `bin/`, `lib/` or `resources/`. v0.1.5 has none.

### What it does, in order

1. **Refuses to start** unless the run directory's `.raft.cfg` names a modules root other than the release's, and the release has `modules/` and its `raft` and no `INCOMPLETE`. The last run in the history must have ended and must be the run the capture describes. Every module clone must be clean and at the commit the capture's `modules.tsv` records.
2. **Check 1, images:** the SHA-256 of every image in `images_used.sha256`. On a mismatch it stops, because forcing only that image's processes would mix two images in one run.
3. **Check 2, inputs:** every row of `inputs.sha256.tsv` is checked: where its link resolves now, the file's SHA-256, and any file added to a directory input since the capture. For a changed input it finds the captured run's tasks that read it, from the links staged in their task directories or the path in their `.command.sh`. It writes `force_rerun.config` with one `withName: '<process>' { cache = false }` per process, and the launch line passes that file with `-c`. A missing input stops it.
4. **Module differences, printed:** for each clone, its commit now and the commit the release gives for the same ref. A branch of that name wins over the tag, as `git clone --branch` does. For each changed process it prints which section changed and what the cache does with it. It also prints which of the captured run's tasks are expected to rerun: a changed script, a forced input, a failure in the captured run, or an input made by a task that reruns.
5. **Check 3, first half:** a fresh `raft setup` in `<run dir>/repoint/<release>-<time>/fresh_setup/`, where no task runs. The prompts are answered with the defaults, the release's `modules/` and the assembly's own workflow-configs repository and subgroups. Then the assembly's own `raft run ... --setup-only` line from `.raft/auto.raft` is replayed, followed by `raft update-parameters` with the parameter file.
6. **The repoint:** the record of the state before (`clones_before.tsv`, `refs_before/`, `files_before/`) is written first. Every clone's `origin` is set to the same repository path under the release's `modules/`. A clone whose target differs fetches and checks the target out, then is verified at that commit. `.raft.cfg` is set to name the release's `modules/`, and the release's `raft update-parameters` writes `main.nf`; the changed lines are printed.
7. **Check 3, second half:** the assembly's `main.nf` and `nextflow.config` are compared with the fresh ones, reading the scratch path as the run directory. Any difference is printed, the assembly restored, and the script stops.
8. **The launch line, printed, not run:** one line. It sources the release's environment and runs `raft run` with the profile and `-c` files given, plus `force_rerun.config` if one was written. It has no `-k`, so RAFT empties `outputs/` and every cached task publishes again.
9. **`--report`, after the run:** reads the newest trace written after the repoint. It flags as `WRONG` any process whose script changed, or that was forced, which the trace shows as `CACHED`. It lists, without flagging, a process expected to stay cached that ran again. The last line is `N wrong`.

`--checks-only` runs steps 1 to 4 and changes nothing. It is the mode that ran here.

### What `--checks-only` printed for `lens_01` against a stand-in v0.1.5

The stand-in is in `scratch/repoint_standin_v015/` and is not kept in Git. It holds shared-object clones of v0.1.4's 95 module repositories, with `lens-v1.9.2` set in the seven canine repositories to the commits `dev_clone/clone_commits.tsv` names, which are the commits the cut will take. Paths in the capture were read through `--path-map`.

* **6 of 95 clones change:** immuno, lens, lenstools, samtools, seq_variation and star, each to a `lens-v1.9.2` branch. This is the same set as the hand reading above.
* **Script changed, so these rerun:** `lenstools_get_3prime_seq_bed`, `lenstools_make_variant_specific_tx_seqs`, `lenstools_get_self_peptide_read_count`, `lenstools_make_tx_table`, `lenstools_get_indel_peptide_read_count` and `add_agreto_metadata`. `extract_germline_counterparts` is new.
* **publishDir only, so these stay cached and publish again:** `star_map`, `samtools_sort_tagged`, `samtools_index_process` and `lenstools_annotate_pmhcs`.
* **23 of `extravagant_faraday`'s 194 tasks are expected to rerun from that run's own record.** The count includes the 8 that failed there. Of those, `bcftools_view` and `blastp` no longer run in v0.1.5.
  * **The real count will be higher.** The peptide steps, MHCflurry over the new peptides and the report stage did not exist as tasks in `extravagant_faraday`, so the work directories cannot predict them. This is the "about 35" of the hand estimate. `--report` lists such a task as ran again, not as a fault.
* **No change the task hash cannot see;** the only non-`.nf` files that change are READMEs and tests.

### Tested

* **`tests/test_repoint_assembly.py`, 16 passed,** under the image's Python 3.14 and the release's Python 3.9.25. It uses stand-in releases and an assembly made by a stand-in `raft`. Each test pins one behaviour:
  * `--checks-only` changes nothing;
  * a full repoint lands the changed module on its branch with every origin moved, and the comparison reads the scratch path as the run directory;
  * a changed image stops it before anything changes;
  * a changed input forces its reader and the reader's downstream tasks;
  * a file added to a directory input forces its reader;
  * a missing input stops it;
  * a fresh setup that differs stops it and restores the state exactly;
  * a changed function called by a script stops it;
  * a dirty clone, a capture of an earlier run and a run still in progress each stop it;
  * the report flags a changed script shown cached;
  * the Groovy reader keeps a Python `def`, braces and a trailing backslash inside a script string.
* **Two faults were found by running on the real clones and are now fixed and pinned by tests.** Module files held gzip data, which the text decode refused. A backslash at the end of a script line hid a newline from the line count.
* **Not yet run on the host (RAF-AM01).** The fresh setup and the repoint have run only against the stand-ins.

### The command, once v0.1.5 is cut

**Superseded on 2026-10-20** by "The v0.1.5 cut, the in-place repoint and the resume of `lens_01`, as one recipe" below, which carries the same repoint line with the prechecks, the launch and the after-run checks.

Cut and freeze v0.1.5 with parts 1 and 2 of "The cut and the reassembly" in "The first v0.1.5 run of `lens_01`". Skip part 3 and part 6, which are the fresh route. Then run the line below on a Longleaf login node, from any directory, inside the tmux session. It reads about 46 GB (about 20 minutes here) and clones the workflow-configs repository from gitlab.com for the fresh setup (7 to 24 minutes). It needs one core and a few GB. A correct result ends with the launch line, then `repointed: images, inputs and the fresh setup all checked; record ...`. `STOPPED: <why>` means the assembly is unchanged; send me the output.

```
tmux new -A -s repoint
python3 /proj/bgvincentlab/users/dbortone/raft_assistant_agent/tools/repoint_assembly.py /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01 --project lens_01 --release /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.5 --capture /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01/provenance/lens_01/extravagant_faraday-20261020T010850Z --params-config /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/lens.canine.config --profile longleaf --nf-config /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/lens.canine.ignore_errors.config --nf-config /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/lens.canine.bwa_index_resources.config --nf-config /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/raft_setup/longleaf.profile.config --nf-config /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lineage.config
```

* **Then the launch:** the printed line, typed alone at a compute node's prompt inside the driver allocation of section 3 of "The first v0.1.5 run of `lens_01`" (`srun ... --cpus-per-task=8 --mem=32g`). The FASTQ links and images are already in place in this run directory, so that section's `ln`, `update-mounts` and `cp -l` lines are not needed.
* **After Nextflow exits:** the capture and the hard-link copy as in that section, then this line, which ends `0 wrong` when no changed script was reused from the cache:

```
python3 /proj/bgvincentlab/users/dbortone/raft_assistant_agent/tools/repoint_assembly.py /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01 --project lens_01 --report
```

* **What would change this:** a Nextflow version other than 26.04.6, which changes which keys the task hash reads (`UNHASHED_DIRECTIVES` in the script). Also, a RAFT whose `setup` asks a different set of questions; the script then stops with `raft setup did not take its answers`.

## The v0.1.5 cut, the in-place repoint and the resume of `lens_01`, as one recipe (2026-10-20)

A Meta-Agent item (`project-manager-Hess_DH82_Neoantigen_2026`), before other work. The Meta-Agent chose the in-place route (D-334), so this recipe replaces the fresh `raft setup` route of "The first v0.1.5 run of `lens_01`": do not run that section's move of `lens_01`, its fresh `raft setup` lines or its launch block. Read in the development clone, in RAFT 1.5.2's source in the v0.1.4 release, and in `lens_01` through its read-only bind. Nothing was cut, repointed, launched or deleted. Toolchain reached here: `raft` 1.5.2 (commit `f006cdb`), `nextflow` 26.04.6 build 12646, Java 21.0.12.1 and Python 3.9.25, all from the v0.1.4 release; no `singularity` or `apptainer`.

### Read this first

* **Four blocks, in order, all the user's:** (1) cut and freeze v0.1.5 on a login node; (2) the repoint and the assembly check on the same login node; (3) the resume from a compute node; (4) the capture, the copy and four checks on that compute node.
* **The cut is unchanged.** All seven development-clone branches are at the commits `dev_clone/clone_commits.tsv` names, every working tree is clean (read today), and neither `create_dev_clone.sh` nor `clone_commits.tsv` has changed since the recipe of this morning.
* **Nothing in the recipe moves the clone alignments the phasing step (`A039`) declares**, `lens_01/star_alignments.silly_kirch/`. The repoint writes only the module clones, `.raft.cfg`, the files of `projects/lens_01/workflow/` and `.raft/`, and its own record under `lens_01/repoint/`. RAFT's launch without `-k` deletes only `projects/lens_01/outputs/` (RAFT 1.5.2 `workflow.py` line 2265). The store sits at the top of `lens_01/`, outside both.
* **The resume is RAFT's own `-resume`.** `raft run` adds `-resume` unless given `--no-resume` (`workflow.py` lines 715 and 716), and all four earlier `lens_01` launches show it in `history`. Nextflow then resumes the last session in `history`, `extravagant_faraday`'s.
* **Agretopicity is in v0.1.5,** as the user defined it: immuno `d1f066b` and `d9d7507`, wired by lens `0f20456`. Its 25 tests pass again today. It has never run end to end, so its first run is this resume (the last section).
* **The signs check now also reads the self-antigen read share** (about 0.95 expected), and it reads a resumed run as well as a fresh one.

### Block 1: cut and freeze v0.1.5

Run on a Longleaf login node, no Slurm job, from any directory. About 3 to 5 minutes for the cut (v0.1.4: 3 minutes); the freeze takes seconds. One core, a few GB; the network carries the 92 fork-point repositories from gitlab.com.

* **After the tmux line, the cut and its confirmations: nine lines together.** Right: the cut's last two lines are `dev clone: built release v0.1.5 in /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.5 with 99 repositories (7 from the development clone) and its environment; record in .../v0.1.5/README.md` and `dev clone: not frozen; freeze it with: chmod -R a-w ...`; `ls` prints `No such file or directory`; the seven `rev-parse` lines print, in order:
  * lens `0f2045689fd0ad519583a44f74e798e32af6bfe7`
  * mhcflurry `f83fcccdcd59abe4994d95903fcc3814e63e1382`
  * seq_variation `ce32575ac9ec70d5ffffc15c7b1dcd1ddd655437`
  * immuno `d9d7507a42fc3869370679f1a1cc2486883941c8`
  * lenstools `3c8b2a8475ea4bcc2ca685e954a65b60fc77e7c8`
  * star `286156aa9d1a7498368f660e537e3751b6c1e3be`
  * samtools `90208485fa96e044083d5f08109c507418e7be64`
* **The freeze, two lines together.** Right: `chmod` prints nothing; `find` prints `0`.
* **Stop on:** `dev clone: stopped; ... it holds INCOMPLETE`, any `die` line naming a repository (for example `commit ... is not on branch canine-lens-v1.9.2`), or any commit above that differs. Do not run the freeze; send me the output. The release directory is left as it is for reading.

```
tmux new -A -s v015
bash /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/dev_clone/create_dev_clone.sh --release v0.1.5 /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.5
ls /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.5/INCOMPLETE
git -C /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.5/modules/workflows/lens rev-parse refs/heads/lens-v1.9.2
git -C /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.5/modules/tools/mhcflurry rev-parse refs/heads/lens-v1.9.2
git -C /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.5/modules/subworkflows/seq_variation rev-parse refs/heads/lens-v1.9.2
git -C /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.5/modules/subworkflows/immuno rev-parse refs/heads/lens-v1.9.2
git -C /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.5/modules/tools/lenstools rev-parse refs/heads/lens-v1.9.2
git -C /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.5/modules/tools/star rev-parse refs/heads/lens-v1.9.2
git -C /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.5/modules/tools/samtools rev-parse refs/heads/lens-v1.9.2
# ---- end of the cut. Check its output, then the freeze: the next two lines together.
chmod -R a-w /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.5
find /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.5 ! -type l -perm -u+w | wc -l
```

### Block 2: the repoint of `lens_01` to v0.1.5, then the assembly check

Run on the same login node, inside the same tmux session, after the freeze printed `0`. No Slurm job and no Nextflow task. About 30 to 45 minutes: the repoint reads about 46 GB to check images and inputs (about 20 minutes here) and clones the workflow-configs repository from gitlab.com for its fresh setup in `lens_01/repoint/` (7 to 24 minutes). One core, a few GB. The assembly check takes seconds.

* **The repoint, typed alone.** Right, in this order:
  * the image check passes for all 20 images and the input check for all 144 inputs (both passed here today, read-only);
  * 6 of 95 clones change: immuno, lens, lenstools, samtools, seq_variation and star, each to its `lens-v1.9.2` branch;
  * the fresh-setup check finds the repointed `main.nf` and `nextflow.config` the same as the fresh setup's;
  * the second-last line is the launch line, which you type in block 3;
  * the last line is `repointed: images, inputs and the fresh setup all checked; record /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01/repoint/v0.1.5-<UTC time>`.
* **If an input changed since `extravagant_faraday`,** the input check names it and the processes that read it, and writes `force_rerun.config` into that record directory. That is not a stop: the launch line it prints already passes the file. Tell me which input it named.
* **If the last line is `STOPPED: <why>`:** launch nothing, and send me the whole output. The assembly is as it was: the image check, the input check and the fresh setup change nothing, and a stop after the repoint restores every clone, `.raft.cfg` and the `workflow/` and `.raft/` files from the record. If you also see `RESTORE FAILED` or `NOT RESTORED`, the assembly is not as it was; launch nothing and run nothing else in `lens_01`. `clones_before.tsv`, `refs_before/` and `files_before/` in the record hold the state before. Whether to fall back to the fresh route is the Meta-Agent's and yours to decide once the reason is read.
* **Then the assembly check, typed alone.** Right: last line `0 failure(s)`; every module's `origin` is under `.../v0.1.5/modules/`. Run here on today's assembly with the v0.1.4 `modules/`, it prints `2 failure(s)`: the snpEff database (`annot_tool_ref`) and the four-dog self-filter (`pep_ref`). Those are the two values the repoint's `raft update-parameters` writes. **Stop on** any other failure line, or on either of those two still failing after the repoint.

```
python3 /proj/bgvincentlab/users/dbortone/raft_assistant_agent/tools/repoint_assembly.py /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01 --project lens_01 --release /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.5 --capture /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01/provenance/lens_01/extravagant_faraday-20261020T010850Z --params-config /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/lens.canine.config --profile longleaf --nf-config /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/lens.canine.ignore_errors.config --nf-config /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/lens.canine.bwa_index_resources.config --nf-config /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/raft_setup/longleaf.profile.config --nf-config /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lineage.config
python3 /proj/bgvincentlab/users/dbortone/raft_assistant_agent/tools/check_assembled_project.py --project-dir /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01/projects/lens_01 --config /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/lens.canine.config --store-root /proj/bgvincentlab/references --raft-references /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01/references --modules-root /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.5/modules --allowed /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/raft_setup/allowed_values.tsv
```

### Block 3: the resume on v0.1.5

Run from a Longleaf login node after the assembly check printed `0 failure(s)`. The first line opens or re-enters a tmux session of its own; the driver then runs on a compute node.

* **The three login-node lines, together.** Right: `squeue` lists no `nf-` job; `srun` gives a prompt on a compute node.
* **At the compute node's prompt, the next nine lines together.** About 2 minutes (the placement check took 1 min 40 s here). Right:
  * `ls imgs | wc -l` prints `20`;
  * `ls star_alignments.silly_kirch | wc -l` prints `11` (the eight alignment files, `SHA256SUMS`, `SOURCES.tsv`, `README.md`), or `10` if the store's README command has not been run yet;
  * the placement check prints four `as recorded` lines and ends `0 failure(s)`, as it did here today on the bind;
  * `grep -c` prints `1`, the PN62 allele `DLA-88*34:01` in the sheet the run reads (read here today, the same file as the project's `samples.tsv`);
  * `singularity --version` prints an Apptainer version.
  * The FASTQ links in `inputs/fastqs/`, the FASTQ directory in `mounts.config` and the 20 images in `imgs/` are all in place from the v0.1.4 launches. The repoint keeps them, so there is no `ln`, `update-mounts` or `cp -l` line.
* **The launch, typed alone:** the line the repoint printed. With no changed input, it is exactly the last line of the block below. If the input check forced a process, the printed line also ends with `-c /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01/repoint/v0.1.5-<UTC time>/force_rerun.config` inside the quotes; type the printed line then. Its UTC time is the one hole in this block, since only the repoint knows it. The line carries every overlay a v0.1.5 run takes: `lens.canine.ignore_errors.config` (the viral and fusion arms), `lens.canine.bwa_index_resources.config`, the profile file and `lineage.config`. The `bcftools_view`, `blastp` and reference-rerun overlays of v0.1.4 are dropped, because their work is now in v0.1.5's code and `lens.canine.config`. It has no `-k`, so RAFT empties `projects/lens_01/outputs/` and every cached task publishes again.
* **About 20 to 45 minutes from the launch line,** estimated, not measured. About 150 tasks come from the cache, among them both genome indexes, `star_map` and the expression filters. About 35 run: the variant transcript step and everything after it, including the peptide steps, MHCflurry, the read counts, agretopicity and the report stage.
* **Stop on** (Ctrl+C, then send me the log or the task directory it names):
  * a box titled "No Nextflow profile was found";
  * `Execution is retried` on any task of the SNV or indel arm, the read counts, agretopicity, annotation or the report stage;
  * a peptide step that completes with an empty `*.mt_aa.fa` or `*.aa.fa`, or a `KeyError` in the indel peptide step;
  * `mhcflurry_predict` exiting 1 with `allele returned empty scores` or `allele removed by the dash filter`;
  * `the image's rna_utils.py holds N UTR-offset tests, not 2` from `lenstools_get_self_peptide_read_count`;
  * `Invalid cross-device link` with `Failed to publish file`;
  * `terminated for an unknown reason` for a job `squeue` still lists.

```
tmux new -A -s lens01
squeue -u $USER
srun --pty -p general -t 1-00:00:00 --cpus-per-task=8 --mem=32g --job-name=lens01_driver bash
# ---- end of the login-node lines. At the compute node's prompt, paste the next nine together.
export NXF_OPTS='-Xms1g -Xmx24g'
cd /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01
ls imgs | wc -l
ls star_alignments.silly_kirch | wc -l
source /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.5/env/venv/bin/activate
unset JAVA_HOME NXF_JAVA_HOME NXF_VER
python3 /proj/bgvincentlab/users/dbortone/raft_assistant_agent/tools/fastq_placement_check.py --sheet projects/lens_01/inputs/metadata/samples.tsv --dir projects/lens_01/inputs/fastqs --dir inputs/fastqs --mounts projects/lens_01/workflow/mounts.config --sha256 /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/clone_fastqs.sha256
grep -c 'DLA-88\*34:01' projects/lens_01/inputs/metadata/samples.tsv
singularity --version
# ---- then type the launch line the repoint printed, alone. With no changed input it is this one:
source /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.5/env/venv/bin/activate && unset JAVA_HOME NXF_JAVA_HOME NXF_VER && cd /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01 && raft run --project-id lens_01 --profile longleaf --nf-params='-c /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/lens.canine.ignore_errors.config -c /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/lens.canine.bwa_index_resources.config -c /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/raft_setup/longleaf.profile.config -c /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lineage.config'
```

### Block 4: after the run

Run at the same compute node's prompt, inside `lens01`, once Nextflow has exited. Paste the five lines together, then type `exit` to release the allocation. About 15 to 20 minutes, almost all of it the capture (about 160 GB to read); the four checks take seconds each.

* **Right:**
  * the capture prints `capture_run_provenance: wrote .../provenance/lens_01/<run>-<time>` and `run <run>, status OK; ...`;
  * `cp` prints nothing, and `lens_01/outputs.<run>/` appears beside `outputs.silly_kirch` and `outputs.extravagant_faraday`;
  * the signs check ends `0 wrong, 0 not yet` (its signs are listed in the next section);
  * the agretopicity check ends `0 finding(s)`;
  * the repoint's report ends `0 wrong`.
* **Stop on, and send me the output:** any `WRONG` line from the signs check or the report, or any finding from the agretopicity check. A report `WRONG` names a process whose script changed in v0.1.5 that the trace shows as `CACHED`: its outputs are v0.1.4 code's, and the run's outputs must not be handed to the project until that is read. A process the report lists as ran again, without `WRONG`, is expected for the steps that did not exist as tasks before.

```
bash /proj/bgvincentlab/users/dbortone/raft_assistant_agent/tools/capture_run_provenance.sh /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01 lens_01 --outputs
cp -rlL /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01/projects/lens_01/outputs /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01/outputs.$(tail -n 1 /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01/projects/lens_01/logs/.nextflow/history | cut -f3)
python3 /proj/bgvincentlab/users/dbortone/raft_assistant_agent/tools/lens01_v015_signs.py /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01
python3 /proj/bgvincentlab/users/dbortone/raft_assistant_agent/tools/agretopicity_check.py /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01/projects/lens_01/outputs/samples/Hess_DH82_Neoantigen_2026/9-15 /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01/projects/lens_01/outputs/samples/Hess_DH82_Neoantigen_2026/PN62
python3 /proj/bgvincentlab/users/dbortone/raft_assistant_agent/tools/repoint_assembly.py /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01 --project lens_01 --report
```

### What a correct resumed run looks like

`lens01_v015_signs.py` prints each of these as `right`, `WRONG` or `not yet`:

* **The run ended OK:** a new `history` line with `OK`; `.nextflow.log` ends `Execution complete -- Goodbye`, with no `Session aborted` and no `Execution is retried`.
* **Only four tasks failed, each ignored:** both `star_index_virus` and both `starfusion_mm`. No `bcftools_view` task and no `blastp` task exists, and the log says the tumour-variant merge is skipped for both clones.
* **The expression filters keep 86 SNV and 40 indel positions for 9-15, and 87 and 40 for PN62,** published again from the cache.
* **The variant transcript step builds 77 tumour/normal transcript-sequence pairs for 9-15's SNVs, 78 for PN62's, and 34 for each clone's indels.** These are pairs of transcript sequences in `all_var_tx_seqs/`, not peptides. The peptide steps (`lenstools_make_snv_peptides_context`, `lenstools_make_indel_peptides_context`) must then complete for both clones. How many peptides they make has not been predicted.
* **The self-antigen read count keeps 60 pairs of identifier `49d67e8617a90d0` (CABYR) in 9-15 and 122 in PN62,** among them the 7 that the 5′ UTR offset restores.
* **New today: the read share for those pairs.** This is the median of `proportion_rna_reads_covering_genomic_origin_with_peptide_cds`: the share of reads covering a peptide's origin that carry its coding sequence. The sign is right at 0.9 or more. With the offset, the recount on `extravagant_faraday`'s inputs gives 0.948 in both clones. `extravagant_faraday` published 0.321 (9-15) and 0.281 (PN62), each window 85 nt off.
* **Each MHCflurry table holds more identifiers than `silly_kirch`'s** 3 and 2, which were all self antigens, and the uncut pair table beside it is a regular file with as many rows.
* **The report stage ran:** `lenstools_make_lens_report` completes for both clones. No canine run has reached it before.
* **Each clone's `star_alignments/` holds its BAM, index, `SJ.out.tab` and `Log.final.out` as hard links,** the BAM the one in its cached `star_samtools_sort` task directory, so it is the same file as in `star_alignments.silly_kirch`.
* **The provenance capture exists** for the run.

### Time and cost

| block | where | wall time | cores, memory, nodes |
|---|---|---|---|
| 1, cut and freeze | login node, tmux `v015` | 3 to 5 min | 1 core, a few GB |
| 2, repoint and assembly check | login node, tmux `v015` | 30 to 45 min | 1 core, a few GB; reads about 46 GB |
| 3, prechecks and resume | compute node via `srun`, tmux `lens01` | 2 min, then 20 to 45 min, estimated | driver 8 cores and 32 GB on one node; tasks: peptide, MHCflurry, agretopicity and report steps, a node or two at most |
| 4, capture and checks | same compute node | 15 to 20 min | the driver's allocation, released by `exit` |

Disk: a few GB of new `work/`; the published outputs and their copy are hard links.

### Agretopicity in v0.1.5 (the question added at 20:58)

* **v0.1.5 carries it.** The cut takes immuno `d9d7507a42fc3869370679f1a1cc2486883941c8` and lens `0f2045689fd0ad519583a44f74e798e32af6bfe7`, the immuno and lens lines among the cut's confirmations.
  * **immuno `d1f066b` (2026-10-17), the user's definition.** `extract_germline_counterparts` takes each mutant peptide's counterpart from the SNV arm's germline window, at the same offset the peptide has in the mutant window: the register-matched counterpart. `add_agreto_metadata` writes `<tool>_agreto_proportion = counterpart_nM / (counterpart_nM + mutant_nM)`, with both affinities and a status. Nothing is filtered on it.
  * **immuno `d9d7507` (2026-10-19), the self-antigen convention the user chose.** A cancer-testis or self-antigen peptide is its own counterpart: 0.5, `SELF_PEPTIDE`. Indel and other rows hold 1 with `BY_CONVENTION_NO_COUNTERPART_<source>` (the user, 2026-10-19).
  * **lens `0f20456` (2026-10-17)** passes the SNV arm's peptide FASTAs to agretopicity in place of the BLAST database. That is why v0.1.5 has no `blastp` task.
* **Tested, on hand-worked inputs:** immuno's `tests/test_canine_agretopicity.py`, 25 passed again today at `d9d7507` (2 min 58 s, Nextflow 26.04.6 from the v0.1.4 release), and the clone's working tree is clean after it. The after-run cross-check's own tests, `tests/test_agretopicity_check.py`, 21 passed today, among them one that runs the clone's real processes.
* **Not tested:** the whole `calculate_agretopicity` workflow end to end. Its joins call scripts that exist only in the `subjoin` image, and no `lens_01` run has reached it: on v0.1.4 its `blastp` failed and was ignored. The resume is its first run, which is why block 4 runs the cross-check.
* **So the schedule entry is out of date,** not the code: the agretopicity code is in the development clone and in the cut.

### Tested here for this recipe

* `tools/lens01_v015_signs.py` gains the read-share sign. `tests/test_lens01_v015_signs.py`: 13 passed (12 before) under the image's Python 3.14 and the release's Python 3.9.25. The new stand-in test shows a share of 0.32 is `WRONG` and 0.95 right. Read-only on `extravagant_faraday`, the check now names its shares, 0.321 and 0.281, as `WRONG`.
* `tests/test_repoint_assembly.py`: 16 passed, unchanged.
* Read-only on `lens_01` today: the placement check `0 failure(s)` with four `as recorded`; the sheet the run reads names `DLA-88*34:01` for PN62; 20 images; the assembly check prints the two failures the repoint clears.
* **Not run on the host (RAF-AM01):** the cut, the repoint, the resume and the after-run checks. The repoint's fresh setup and its repoint step have run only against stand-in releases.

## The v0.1.5 repoint stopped at the fresh-setup check: what the two differences are, and the routes from here (2026-10-21)

A Meta-Agent item (`project-manager-Hess_DH82_Neoantigen_2026`), before other work. The user cut and froze v0.1.5 and ran block 2 of "The v0.1.5 cut, the in-place repoint and the resume of `lens_01`, as one recipe". The repoint stopped at the second half of check 3 and restored the assembly. Read here: the record `lens_01/repoint/v0.1.5-20261021T122159Z/` (its `about.tsv`, `fresh_diff.txt`, `main_nf_update.diff`, `files_before/` and `fresh_setup/`), RAFT 1.5.2's source in the v0.1.5 release, v0.1.5's `modules/`, `lens_01`'s history, traces, task directories and the `extravagant_faraday` capture, all through read-only binds. Nothing was repointed, launched or changed on the host. Toolchain reached here: `raft` 1.5.2 (commit `f006cdb`), `nextflow` 26.04.6 build 12646, Java 21.0.12.1 and Python 3.9.25, all from the v0.1.5 release; no `singularity` or `apptainer`.

### Read this first

* **Neither difference changes what the run computes.** Both are lines no task reads. Check 3 compared a launched assembly with a fresh setup that has never launched, and stopped on two things only a launch, or an earlier release, leaves behind.
* **The BLAST database line is a leftover of the v0.1.4 assembly.** v0.1.5's lens module no longer declares `params.lens$immuno$calculate_agretopicity$blastp_db_dir`, and `raft update-parameters` changes values but never deletes a line, so the repointed `main.nf` keeps it. No v0.1.5 module file reads it outside a comment.
* **The sample-multiplier switch has been true for every `lens_01` run, and stays true on either route.** RAFT turns it on when the project holds `sample_multipliers.csv`, which `raft run` makes from the FASTQ sizes. The fresh setup has no FASTQs, so it shows `false`. Every launch also passes RAFT's own `.raft.sample-multipliers.config` last, which sets it `true` again.
* **The repoint script now explains exactly these two kinds of line and still stops on any other.** `tools/repoint_assembly.py` has a new step in check 3 (`explain_fresh_diff`) and four new tests; 21 pass. On today's record it explains all three changed lines and leaves none unexplained.
* **The Meta-Agent's choice of the in-place route (D-334) survives.** The stop was the check being too strict, not a wiring difference between the two releases.
* **What the user runs next, if they take the in-place route:** block 2 again, unchanged, then blocks 3 and 4. The blocks are at the end of this section.

### 1. The agretopicity BLAST database line in `main.nf`

* **Where it comes from.** RAFT writes one `main.nf` line for each parameter the loaded modules declare. v0.1.4's lens module passes `params.lens$immuno$calculate_agretopicity$blastp_db_dir` to `calculate_agretopicity` (v0.1.4 `lens.nf` line 1201). `lens.canine.config` line 423 sets it to `${params.ref_dir}/NO_CANINE_BUILD/antigen.garnish`, and that is the value in the v0.1.4 assembly's `main.nf` line 230.
* **Why v0.1.5 has no such line.** lens `0f20456` passes the SNV arm's peptide FASTAs to `calculate_agretopicity` in place of the BLAST database. In v0.1.5's `lens.nf` the name is left only in a comment (line 1201: "is no longer read"). So the fresh setup's `main.nf` has no line for it.
* **Why the repointed `main.nf` keeps it.** RAFT 1.5.2's `update_parameters` (`project.py` line 1220) rewrites a line whose name is in the parameter file and whose value differs. It never adds a line and never removes one. The line stays as v0.1.4's setup wrote it.
* **Would a v0.1.5 run read it: no.** A Nextflow task reaches a parameter only through module code. A search of v0.1.5's `modules/`, all 263 `.nf` and `.config` files with comments removed and strings kept, finds the name nowhere. It cannot enter a task hash, a task script or a channel.
* **If it stays:** the run defines a parameter nothing reads. The provenance capture copies the assembled `main.nf`, so the record of the v0.1.5 run will carry this line, as `extravagant_faraday`'s does. It names a `NO_CANINE_BUILD` path that no task opens. Removing it would be a hand edit of a file RAFT wrote (the rule on built-in commands, D-187), and it gains nothing, so the line stays.

### 2. The sample-multiplier setting in `nextflow.config`

* **What it does.** It sets the resources a task asks for, nothing else. With the switch on, RAFT scales each task's CPUs, memory and time by a per-sample factor from `inputs/metadata/sample_multipliers.csv` (`params.raft_scale_cpu`, `raft_scale_mem` and `raft_scale_time` in the assembled `nextflow.config`). `lens_01`'s file holds 1.049975 for 9-15 and 1.121636 for PN62, from their FASTQ sizes.
* **This project's runs have all used `true`.** Evidence:
  * the file was made on 2026-10-17 at 23:01 host time, during the v0.1.4 launches, and the assembly's `nextflow.config` line 85 reads `true`;
  * every one of the seven `lens_01` launches in `history` passes `-c .../workflow/.raft.sample-multipliers.config` last, and that file's first line is `params.use_sample_multipliers = true`, with the two factors in its map; `extravagant_faraday`'s capture holds it as `config/8..raft.sample-multipliers.config`;
  * the tasks asked for the scaled resources: `star_map` 26 CPUs and 103,216 MB for 9-15 and 27 CPUs and 110,261 MB for PN62 (base 24 CPUs), and `fastp` 9 CPUs for 9-15 (base 8). These are read from each task's `.command.run`.
* **Where the switch is set.** RAFT 1.5.2's `prepare_sample_multiplier_config` (`workflow.py` line 1971) runs at the end of every `raft run`, `--setup-only` included. If `sample_multipliers.csv` is missing it makes one from the FASTQs in `inputs/fastqs/`, and once the file exists `set_use_sample_multipliers` writes `true` into `nextflow.config`. The fresh setup's `inputs/fastqs/` is empty, so it made no file and kept the `false` RAFT writes at setup.
* **Would the fresh route differ: no.** Its launch block links the four FASTQs before `raft run`, so that launch makes the same file from the same FASTQ sizes and writes `true`. Its tasks would then ask for the same CPUs as `lens_01`'s did.
* **Does it change any number the run produces: no, on the evidence, with one inference.** CPUs, memory and time are directives that Nextflow 26.04.6 leaves out of the task hash, and none of them is a parameter of any computation. A thread count does reach a few task scripts (`--runThreadN 26` for STAR, `--thread 9` for fastp). That a different thread count would give the same results is an inference I have not tested here. It does not apply on either route: in place, those tasks come from the cache, and the fresh route would ask for the same counts.

### 3. The routes, each with its cost

**(a) In place, with the two lines explained (D-334).**

* **What changes from today's run:** only the repoint script. Check 3 now sorts each differing line into explained or not explained. It accepts only the two kinds of line above, lists them, and writes them to `fresh_diff_explained.tsv` in the record. Any other difference stops and restores the assembly, as today.
  * **A dropped parameter is accepted only if** the line is in the repointed `main.nf` alone, and no `.nf` or `.config` file in the assembly's modules names the parameter outside a comment. A `//` inside a string (a URL in a script) does not hide a name after it.
  * **The switch is accepted only if** the assembly holds `sample_multipliers.csv` and reads `true`, and the fresh setup holds none and reads `false`.
* **Tested.** `tests/test_repoint_assembly.py` gains four tests: a dropped parameter that no module reads passes; one that a module still reads stops and restores; the switch with the CSV passes; the switch without the CSV stops and restores. `code_only` has a test of its own. 21 passed under the image's Python 3.14.4 and the release's Python 3.9.25. On today's record, `explain_fresh_diff` explains all three changed lines and leaves none unexplained. I rebuilt the repointed `main.nf` from `files_before/` and `main_nf_update.diff` for that comparison and compared it with `fresh_setup/`.
* **Wall time:** block 2 took 11 min 28 s on the host today (12:23:08 to 12:34:36 UTC: the image and input checks about 5 min, the fresh setup about 5 min). Then block 3's resume, about 20 to 45 minutes (estimated, not measured), and block 4's capture, 15 to 20 minutes.
* **The Nextflow cache:** kept. About 150 of `extravagant_faraday`'s tasks come from the cache. About 35 run, from the variant transcript step on.
* **The clone alignments (`star_alignments.silly_kirch`):** untouched. `star_map`, the sort and the index stay cached, so the v0.1.5 run publishes the same BAM files again, the same inodes the store already holds. The alignments the phasing step declares (`A039`) and the v0.1.5 run's own alignments are then the same files.
* **Disk:** a few GB of new `work/`.
* **What it gives up:** about 150 tasks in the v0.1.5 run's record were run by v0.1.4 launches, with code that did not change. "What the in-place route gives up" in "Why the v0.1.5 recipe rebuilds `lens_01` from a fresh `raft setup`" sets this out.

**(b) Fresh, from a new `raft setup`.** The recipe is "The first v0.1.5 run of `lens_01`" (section 2, parts 3 and 6 and the assembly check, then section 3), the route written before D-334.

* **It still stands after today's cut, unchanged.** Parts 1 and 2 (the cut and the freeze) are done. Part 3's first line moves `lens_01` aside, with today's `repoint/` record inside it, which does no harm. The repoint restored every clone and file, so the moved assembly is the v0.1.4 assembly as `extravagant_faraday` left it. Part 3 then moves the clone alignments back to `lens_01/star_alignments.silly_kirch/`, and section 3 links the 20 images from the moved directory with `cp -l`.
* **Wall time:** the fresh setup took about 5 minutes on the host today, so parts 3 and 6 take about 5 to 25 minutes (the earlier estimate was 7 to 24). The run is 1.5 to 3 hours, estimated, not measured, then 15 to 20 minutes of capture.
* **The Nextflow cache:** none reused. The new run directory has a new `work/`, so every task runs again (about 190): both genome indexes, both `star_map` tasks at 26 to 27 CPUs and 103 to 110 GB, and everything after them. `extravagant_faraday`'s cache stays in the moved directory.
* **Disk:** about 135 GB more `work/` and 39 GB more `shared/`.
* **The clone alignments:** the store keeps its path and its files, which are hard links into the moved directory's `work/`. The v0.1.5 run aligns again and publishes new BAM files, which are not the files the phasing step declares. Whether the phasing step should move to the new alignments would then be the analysis agent's and the user's question. It does not arise on route (a).
* **What it gives:** one release and one assembly from the FASTQs to the report, under RAFT's own commands only.

### 4. Recommendation

* **I recommend route (a): rerun block 2 with the updated script, then blocks 3 and 4.** The stop was the check, not the wiring. Neither line changes a task, and the updated check still stops on anything else. Route (a) keeps the cache and the alignments the phasing step declares, and takes about 1 to 1.5 hours to a captured run, against 2 to 4 for route (b).
* **What would change it:** a `not explained` line on the rerun, or the user wanting one run of one release from the FASTQs more than they want the cache. Either one points to route (b).

### The blocks for route (a)

Block 1 (the cut and the freeze) is done. The rest are the blocks of "The v0.1.5 cut, the in-place repoint and the resume of `lens_01`, as one recipe", unchanged; block 2's right output is updated below.

**Block 2, the repoint, then the assembly check.** Run on a Longleaf login node, no Slurm job, from any directory. About 12 minutes for the repoint (11 min 28 s today), seconds for the assembly check; one core, a few GB. The repoint writes a new record, `lens_01/repoint/v0.1.5-<UTC time>/`; today's record stays as it is.

* **Right, for the repoint, in this order:**
  * the image check passes for all 20 images and the input check for all 144 inputs, as it did today;
  * 6 of 95 clones change, the same six as today, and `raft update-parameters` changes the same two lines of `main.nf` (the bundle-2 snpEff database and the four-dog self-filter);
  * under `Check 3 of 3, second half`: `main.nf: differs only in 1 line(s) no task reads:`, naming `params.lens$immuno$calculate_agretopicity$blastp_db_dir`, and `nextflow.config: differs only in 2 line(s) no task reads:`, naming `params.use_sample_multipliers = true` and `= false`;
  * the second-last line is the launch line, and the last is `repointed: images, inputs and the fresh setup all checked; record .../lens_01/repoint/v0.1.5-<UTC time>`.
* **Right, for the assembly check:** last line `0 failure(s)`.
* **Stop on, launch nothing, and send me the whole output:** any `not explained` line, a last line `STOPPED: <why>`, `RESTORE FAILED` or `NOT RESTORED`, or any assembly-check failure. After a `STOPPED`, the assembly is as it was, as today.

```
tmux new -A -s v015
python3 /proj/bgvincentlab/users/dbortone/raft_assistant_agent/tools/repoint_assembly.py /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01 --project lens_01 --release /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.5 --capture /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01/provenance/lens_01/extravagant_faraday-20261020T010850Z --params-config /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/lens.canine.config --profile longleaf --nf-config /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/lens.canine.ignore_errors.config --nf-config /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/lens.canine.bwa_index_resources.config --nf-config /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/raft_setup/longleaf.profile.config --nf-config /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lineage.config
python3 /proj/bgvincentlab/users/dbortone/raft_assistant_agent/tools/check_assembled_project.py --project-dir /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01/projects/lens_01 --config /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/lens.canine.config --store-root /proj/bgvincentlab/references --raft-references /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01/references --modules-root /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.5/modules --allowed /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/raft_setup/allowed_values.tsv
```

Type the two lines one at a time: the assembly check only after the repoint's last line reads `repointed`.

**Block 3, the resume, and block 4, after the run:** exactly as written under "Block 3: the resume on v0.1.5" and "Block 4: after the run" in "The v0.1.5 cut, the in-place repoint and the resume of `lens_01`, as one recipe", with the same right output, stop signs, time and cost. Neither block depends on the two lines above. The launch line is still the one the repoint prints. Its record directory's UTC time is the one value only the repoint knows, so the line is not written out in advance.

### What would change this answer

* **A `not explained` line on the rerun.** That would be a third difference, which I have not seen, and it would need reading before any launch.
* **A later RAFT whose `update-parameters` deletes lines, or that writes the switch at setup.** Then the fresh setup and the repoint would agree, and the new step in check 3 would have nothing to explain.
* **Thread counts.** If the thread count were found to change a result, that would matter only for a run that reruns STAR, Salmon or fastp at a different count. Neither route does that here.

## What each Nextflow process of `lens_01` does: a reference page and its table (2026-10-21)

A Meta-Agent item (Bob), before other work: a reference a reader can open for every process name that scrolls past while `lens_01` runs. Nothing was run, launched or changed in `lens_01`; this is read from the v0.1.4 release, the `extravagant_faraday` run's trace, task directories and capture, the v0.1.5 repoint record and the v0.1.5 run's live trace.

* **Moved and cut to facts on 2026-10-21 (later the same day):** the page and its table are now `/project/workspace/pipeline/lens_01_processes.md` and `.tsv`, in the project, and hold only what the release and the assembly show; the sentences on what each step does, and the arm and stage columns, were removed, since those are the analysis agent's (RAF-B11, RAF-B12). See "The v0.1.6 change, the gene-name question and the recipe" below. The rest of this section describes the page as first written.
* **The page was `docs/lens_01_processes.md`, and its table `docs/lens_01_processes.tsv`.** One entry per process name the console shows, 66 in all, each saying what the step does, its tool and image, what it reads and writes, its arm and stage, whether it is an alias, how often and under what condition it runs, and what v0.1.5 changes.
* **The page's entries are written from the table** by `tools/render_process_reference.py`, so the two say the same thing; `tests/test_render_process_reference.py` checks that, and 8 tests pass under the image's Python 3.14.4 and the release's Python 3.9.25.
* **The page closes with the arms the run does not take** (a second Meta-Agent item of the same day): viral and fusion, which start and fail on markers under the error overlay, then the arms off by a parameter, by `lens.nf`'s species test, or for want of canine input, and the report path v0.1.4 never reaches.
* **Written against v0.1.4.** v0.1.5 was repointed into `lens_01` at 13:21 UTC today and its run was live when the page was written, so the v0.1.5 lines come from an unfinished run.
* **One count in "Can a changed module be reused from the cache" corrected.** Of the 66 names, 52 are defined under their own name, 3 in the lab's canine code and 11 are aliases, not 53 and 13: `samtools_faidx_fetch_somatic_folder` is an alias. The 3 canine processes declare no `cache` line and use Nextflow's default mode, which reuses less than lenient mode, so that section's conclusion stands.

## The v0.1.5 resume `fabulous_mercator` failed at gene-name annotation, past the peptide steps (2026-10-21)

A Meta-Agent item (`project-manager-Hess_DH82_Neoantigen_2026`), before other work: read the failed v0.1.5 resume and say what the user does next. Read here, read-only: `lens_01/projects/lens_01/logs/` (history, `.nextflow.log`, `trace-20261021-36219992.txt`), the task directories under `work/`, the published `outputs/`, the v0.1.5 release and the development clone. Nothing on the host was launched, repointed or changed. Toolchain reached here: `raft` 1.5.2 (commit `f006cdb`), `nextflow` 26.04.6 build 12646 with Java 21.0.12.1, and Python 3.9.25, all from the v0.1.5 release.

### Read this first

* **The run got further than any canine run before it.** Both clones built every predicted transcript pair, both peptide steps made non-empty peptide files, and MHCflurry and agretopicity ran on SNV and indel peptides.
* **It stopped at the first annotation step after agretopicity, `annotate_txs`, on both clones.** lenstools' `generic-annotation` raised `IndexError: list index out of range` (`metadata.py` line 3668) reading the transcript table `tx_info.tsv`.
* **The cause is the lab's own canine change to the transcript table** (lenstools `db35832`, 2026-10-20, in v0.1.5). It writes an empty gene name for a dog gene that has none, and that column is last. lenstools reads each line with `rstrip().split('\t')`, which drops the trailing empty field, so the row is one column short. 16,010 of the table's 55,335 transcripts have no name.
* **The kind of fault:** a fault in the pipeline itself, in the lab's canine code, not configuration, input or resources. It is canine-only: a GENCODE table names every gene.
* **No configuration can work around it.** The table is written by a process script, so the change is code, and a v0.1.6 release follows.
* **A second fault, which did not stop the run:** the agretopicity step's MHCflurry call publishes its table under the same name as the main MHCflurry call, and its link replaced the main table's in `outputs/`.

### 1. Which tasks failed, and why

| task | process | exit | status | cause or consequence |
|---|---|---|---|---|
| `85/76b421`, `16/bf498a`, `58/119952`, `45/6025bf` | `annotate_txs` (PN62) | 1 | FAILED, attempts 1 to 4 | the cause |
| `1b/847470`, `a4/74e9dd`, `dd/7e65a6` | `annotate_txs` (9-15) | 1 | FAILED, attempts 1 to 3 | the cause; attempt 4 (`2d/6e4e08`) ABORTED |
| `69/10a131`, `99/8d9876` | `star_index_virus` | 104 | FAILED, ignored | expected (the viral arm's marker reference) |
| `40/5a7452`, `05/21a7d9` | `starfusion_mm` | 2 | FAILED, ignored | expected (the fusion arm's marker CTAT library) |

* **The command and its error,** identical in all seven attempts: `python3 /opt/lenstools/lenstools.py generic-annotation -t <clone>.pmhcs.read_counts.agreto.tsv -d tx_info.tsv -a transcript_id -b transcript_id -c gene_name,gene_id -o <clone>.txs.tsv`, ending `IndexError: list index out of range` at `annot_data[annot_col][str(col)] = line[idx]`.
* **The table it reads** is `tx_info.tsv` from `lenstools_make_tx_table` (task `fc/b4c2ae`, completed): header `gene_id transcript_id gene_name`, every line three tab-separated fields, 16,010 with the third empty (for example `ENSCAFG00845015183	ENSCAFT00845027108	`).
* **Why it ends the run:** RAFT's generic strategy retries a failing task up to 3 times and then terminates. The PN62 task's fourth failure at 10:27:51 (run-directory time) aborted the session; the 9-15 attempt then running was aborted with it. `lens.canine.ignore_errors.config` covers only the viral and fusion processes, as intended.
* **Not memory:** the log has no `OutOfMemory` or heap error; the driver ran 10:03:30 to 10:27:57 in the 8-core, 32 GB allocation.
* **Reproduced here:** lenstools' own `generic_annotation` (from the clone's `metadata.py`, run unchanged on copies of the PN62 task's two inputs) raises the same `IndexError` at line 3668. With `NA` written for an unnamed gene it completes, keeps all 230 rows, and 4 of them get `NA` as gene name. Scratch: `scratch/fabulous_mercator/`.
* **Where the log is:** `lens_01/projects/lens_01/logs/.nextflow.log` (948,211 bytes), a hidden file beside the trace and in the same `logs/` as `.nextflow/history`. The v0.1.5 launch's earlier attempt, `gloomy_babbage`, is `.nextflow.log.1`; its trace `trace-20261021-35834277.txt` holds a header only.

### 2. The cache was reused

* **The trace's 236 rows:** 83 `CACHED`, 141 `COMPLETED`, 11 `FAILED`, 1 `ABORTED`.
* **Cached:** the FASTQ steps, `fastp`, `star_map`, the sort and index, Salmon, the self-antigen peptides, the sequence dictionaries and FASTA indexes. Both genome indexes and both `star_map` tasks did not run again.
* **More ran than the recipe estimated** (141 against about 35). The bundle-2 snpEff database changes `snpeff_ann`'s input, so the variant annotation, the SNV and indel filters, the expression filters and the file joins after them ran again. They gave the same expression-filter counts as `extravagant_faraday`: 86 and 40 for 9-15, 87 and 40 for PN62.
* **Four small cached tasks ran again:** `samtools_index_process` under the `samtools_index_procd` and `samtools_index_txome` aliases, one per clone. Nextflow logged `Unable to resume cached task`, with `Target path for directive publishDir cannot be null`, and ran them again in seconds. This message is new in v0.1.5 (none in `extravagant_faraday`'s log). It cost nothing here; I have not traced which v0.1.5 publish setting returns no path for those two aliases.

### 3. How far the run got, against the prediction

| step | 9-15 | PN62 | predicted |
|---|---|---|---|
| variant transcript pairs, SNV | 77 (73 transcripts) | 78 (73 transcripts) | 77, 78 |
| variant transcript pairs, indel | 34 (31 transcripts) | 34 (31 transcripts) | 34, 34 |
| SNV peptide step, `*.mt_aa.fa` | 65 records | 66 records | non-empty |
| indel peptide step, `*.aa.fa` | 16 records | 16 records | non-empty |
| peptides after the filter (`*.pepfilt.tsv`): SNV, indel, self | 52, 4, 81 | 109, 15, 151 | not predicted |
| main MHCflurry table: rows, identifiers | 9,402, 84 | 8,202, 84 | more than 3 and 2 |
| agretopicity table (`*.pmhcs.read_counts.agreto.tsv`) | 117 rows | 230 rows | not predicted |
| self-antigen read count, CABYR pairs, median read share | 60, 0.948 | 122, 0.948 | 60, 122, about 0.95 |
| report stage | not reached | not reached | completes |

* **So both questions this exercise exists to answer are yes:** the variant transcript step built the 77, 78 and 34 pairs, and both peptide steps produced non-empty peptide files. SNV and indel peptides then reached MHCflurry, the read counts and agretopicity.
* **The signs check, read through the bind:** `tools/lens01_v015_signs.py ... --run fabulous_mercator --map <host analyses path>=/project/raft` prints `right` for the four expression filters, the four transcript-pair counts, the four peptide steps, both self-antigen counts and read shares, both `star_alignments/` stores and the absence of `bcftools_view`, `blastp` and `Invalid cross-device link`. It prints `WRONG` for the run's status, the log end, the retries, the `annotate_txs` failures, the report stage, and the two uncut pair tables (section 5).
* **Published outputs are symbolic links** to the task directories, as in every RAFT run. Read through this container's bind they dangle, which is why the check needs `--map` here and not on the host.

### 4. A new kind of fault, caught by one of the seven stop signs

* **The fault itself was not predicted.** None of the seven stop signs names it: not a profile box, an empty peptide file, an indel `KeyError`, an MHCflurry allele error, the UTR-test count, a cross-device link, or a lost job.
* **One sign caught it:** "`Execution is retried` on any task of ... annotation", which the console showed from 10:26:31.
* **It belongs with the faults the canine code has had from reading an Ensembl GTF as if it were GENCODE** (the transcript ID parse fixed by lenstools `b0dad83`, the attribute reads fixed by `db35832`). This one was introduced by `db35832`'s own choice to write an unnamed gene's name empty, which the next step cannot read.

### 5. The agretopicity MHCflurry table replaced the main one in `outputs/`

* **What happened:** `peps_and_alleles_to_antigen_stats:mhcflurry_predict` (main, tasks `5e/a01a30` and `53/389288`, 10:14) and `calculate_agretopicity:peps_and_alleles_to_antigen_stats:mhcflurry_predict` (counterparts, `dc/6edf67` and `38/b2b078`, 10:23) both publish `<clone>.mhcflurry.version.csv` into `outputs/.../mhcflurry/`. The later one's link replaced the earlier one's.
* **What is lost:** nothing in `work/`. Both tables are in their task directories (9,403 and 163 lines for 9-15; 8,203 and 312 for PN62). But `outputs/` names the counterpart table as the clone's MHCflurry table, which is wrong for any reader of `outputs/` and for the provenance capture's output checksums.
* **Why it is new:** on v0.1.4, `blastp` failed and `calculate_agretopicity` never reached its MHCflurry call.
* **The kind of fault:** a fault in the pipeline (two calls of one process share a publish path). It changes no computed number.

### 6. What the user does next

Two code changes in the canine LENS copy, then a v0.1.6 release, then the same repoint and resume as v0.1.5. Nothing on the host can usefully run before the release exists. Ignoring `annotate_txs` failures would let the run end `OK` with no report, which gains nothing.

**The choices that are the user's:**

1. **What `tx_info.tsv` holds for a dog gene with no name.** (a) `NA`, the value `generic-annotation` already writes for a transcript it cannot find, so every later step already meets it. (b) The gene's own Ensembl ID, so a report row always carries a readable identifier, at the cost of a gene-name column that mixes names and IDs. Either way the change is a few lines of `lenstools_make_tx_table` (`lenstools.nf` lines 4289 to 4310 in the clone) and one test. I recommend (a), because it matches what the step already writes for a missing transcript and puts no ID where a name is expected.
2. **Whether the MHCflurry publish fault is fixed in the same release.** Fixing it means a distinct file name or directory for the agretopicity call's table: a publish setting, which is not in the task hash, so the cache is kept. Leaving it means `outputs/` and the capture name the wrong table until a later release. I recommend fixing it in v0.1.6, because the run's outputs reach the project through `outputs/` and its capture.

**The recipe, with its one hole.**

* **Step 1, the change, is mine once an inbox item commissions it** with the user's answers to the two choices (D-167: I implement what an item states and do not choose it). About one session of edit and test in the development clone; no compute.
* **The hole: the cut block cannot be written yet.** It names the commits step 1 makes, which do not exist.
* **Step 2, the user's: cut and freeze v0.1.6** with the same block as v0.1.5's ("Block 1: cut and freeze v0.1.5"), with the new commits. Login node, 3 to 5 minutes.
* **Step 3, the user's: repoint `lens_01` to v0.1.6 and run the assembly check.** This is block 2 of "The blocks for route (a)" with `--release .../versions/v0.1.6` and the modules root `.../v0.1.6/modules`. The `--capture` stays `extravagant_faraday`'s, the last capture made. About 12 minutes, one core. Right: the changed clones are the ones step 1 changed, and the check ends `0 failure(s)`.
* **Step 4, the user's: the resume.** "Block 3: the resume on v0.1.5", typing the launch line the repoint prints. The 8-core, 32 GB driver allocation as before.
  * **Expected:** everything up to agretopicity comes from the cache. `lenstools_make_tx_table` and `annotate_txs` run again, then gene-origin, expression and report annotation, ranking and the report (stages 34 and 35 of the process reference, with IGV evidence and the funnels after them). About 15 to 40 minutes, estimated, not measured: no canine run has reached these steps.
  * **Stop on** the seven signs of block 3, and also on any `IndexError` or `KeyError` in an annotation or report step. Those steps have never met a dog transcript, and the lab's canine code has had three faults of this kind.
* **Step 5, the user's: block 4, unchanged.** The capture with `--outputs`, the copy of `outputs/`, the signs check, the agretopicity check and the repoint report. 15 to 20 minutes. The signs check's MHCflurry sign then reads the main table, if choice 2 is to fix it.
* **Total after the release:** about 1 hour of the user's time on the host, most of it waiting.

### Checked here

* `tools/lens01_v015_signs.py` gains `--trace`, `--log` and `--outputs`. With `--run`, it read the newest trace, log and `outputs/`, which after today's launch are `fabulous_mercator`'s, so its live test of `extravagant_faraday` failed. It now prints a `note` line when `--run` names an earlier run without all three. `tests/test_lens01_v015_signs.py`: 14 passed (one new) under the image's Python and the release's Python 3.9.25. Its live test now reads `extravagant_faraday`'s own trace, its captured log and `outputs.extravagant_faraday`.
* **Not run on the host (RAF-AM01):** steps 2 to 5.

## The v0.1.6 change, the gene-name question and the recipe (2026-10-21)

A project-manager item (`project-manager-Hess_DH82_Neoantigen_2026`), before other work: write the two changes the user decided after "The v0.1.5 resume `fabulous_mercator` failed at gene-name annotation", answer why 16,010 dog transcripts are unnamed, and give the v0.1.6 recipe. Read here: the Ensembl 107 dog GTF in the lens bundle and its parent in the reference store, `lens_01` through its read-only bind (the `fabulous_mercator` trace, task directories and outputs, the v0.1.5 repoint record), RAFT 1.5.2 and Nextflow 26.04.6 from the v0.1.5 release. Written: two commits in the development clone and `clone_commits.tsv`. Nothing on the host was cut, repointed, launched or deleted, and the frozen v0.1.5 release was not touched. Toolchain reached here: `raft` 1.5.2 (commit `f006cdb`), `nextflow` 26.04.6 build 12646, Java 21.0.12.1 and Python 3.9.25, all from the v0.1.5 release; no `singularity` or `apptainer`.

### Read this first

* **The names are absent from the source annotation, so `NA` records a real absence.** The Ensembl 107 GTF carries no `gene_name` attribute on 16,010 of its 55,335 transcript lines, and the canine table code keeps every name the GTF does carry. The change was written as decided.
* **Two commits in the development clone, each tested:** lenstools `828d243` writes `NA` for an unnamed gene; mhcflurry `d290344` publishes the agretopicity counterparts' table into `mhcflurry/agretopicity_counterparts/`. `clone_commits.tsv` names both. Nothing else joins v0.1.6.
* **The resume keeps the cache across the second repoint.** The peptides, both MHCflurry calls, the read counts and agretopicity all come back `CACHED`. One task reruns because its code changed, `lenstools_make_tx_table`, then `annotate_txs` and every step after it, none of which has run before.
* **The recipe has one step the v0.1.5 one lacked: capture `fabulous_mercator` before the repoint.** The repoint script refuses a capture that is not of the project's last run, and the last capture made is `extravagant_faraday`'s.
* **The signs check gains one sign:** the counterparts' table in its own directory, apart from the main table.

### 1. Why 16,010 of the 55,335 dog transcripts are unnamed

Read from the annotation itself, not from the code's behaviour.

* **The source annotation has no symbol for them.** In `canis_lupus_familiaris/ROS_Cfam_1.0/lens_bundle/ensembl-116-107-1/Canis_lupus_familiaris.ROS_Cfam_1.0.107.gtf`, 55,335 lines are `transcript` features; 39,325 carry `gene_name` and 16,010 do not. The 16,010 belong to 13,027 genes, and none of those genes has `gene_name` on any line of the file, gene, transcript, exon or CDS. Of the GTF's 31,121 gene lines, 18,094 carry a name.
  * **The bundle's GTF is the Ensembl file unchanged:** it is byte-identical to the decompressed parent `annotation/ensembl-107/Canis_lupus_familiaris.ROS_Cfam_1.0.107.gtf.gz`, which the bundle's `BUILD.yaml` names with its SHA-256.
  * **What the unnamed lines carry:** `gene_id`, `gene_version`, `transcript_id`, `transcript_version`, `gene_source`, `gene_biotype`, `transcript_source`, `transcript_biotype`, and on 243 of them `projection_parent_transcript`. By gene biotype: 7,734 lncRNA, 6,226 protein-coding, 937 miRNA, 445 pseudogene, 402 snoRNA, and smaller classes.
* **The lab's canine code drops no name.** The `tx_info.tsv` that `fabulous_mercator`'s `lenstools_make_tx_table` wrote (task `fc/b4c2ae`) is, row for row, the GTF's own `(gene_id, transcript_id, gene_name)` triples, compared sorted: identical. Its 16,010 empty names are exactly the 16,010 transcripts the GTF leaves unnamed.
* **Where this is inference, not reading.** Why Ensembl assigned no symbol is Ensembl's annotation practice, which I have not read: Ensembl's GTF `gene_name` is the gene's display name, and a gene with no name in the GTF had none to give. The 243 `projection_parent_transcript` values all name human `ENST` transcripts. A symbol could be borrowed through them, but that would take another species' annotation (RAF-M05) and would be a different decision from the one the user made, so nothing here does it.

### 2. The two changes

* **lenstools `828d243`, `lenstools_make_tx_table`.** An unnamed gene's name is written `NA`, in `tx_info.tsv` and in `tx_info.versionless.tsv`, where the code wrote it empty (`db35832`). Named genes and GENCODE lines give the same text as before.
  * **Why both tables:** the process writes both, and an empty last field breaks any reader that strips a line before splitting it. The versionless table is read only by the splice arm's `lenstools_add_splice_gene_name`, which this run does not take.
  * **What the later steps meet:** `NA` is already what `generic-annotation` writes for a transcript it cannot find. No lenstools step groups rows by gene name, so the unnamed genes are not merged. A pandas reader takes the string `NA` as missing, as it took the empty field.
* **mhcflurry `d290344`, `mhcflurry_predict`.** The `publishDir` path gains `/agretopicity_counterparts` when `task.process` contains `calculate_agretopicity:`. The main call keeps its path. Only the publish setting changes, which is outside the task hash.
  * **Why chosen by process name:** the two calls are one process, imported once by immuno, so the call path is the only thing that tells them apart without changing an input, which would change the hash. The comment in the module says so.

### 3. Tested

* **lenstools:** `tests/test_canine_unnamed_gene_na.py`, 5 tests, the module at `3c8b2a8` (v0.1.5) as control.
  * On a toy GTF, every row of both tables keeps its fields, and only the unnamed gene's rows differ from v0.1.5's.
  * `lenstools_add_external_annotation`, the process `annotate_txs` aliases, run through Nextflow with the lenstools source in place of the image: a named gene gets its name, an unnamed one `NA`, a missing transcript `NA`. v0.1.5's table raises `IndexError: list index out of range`.
  * On the dog GTF the run read, `NA` is exactly the 16,010 unnamed transcripts, and the run's own table differs from the new one in those names only.
  * On `fabulous_mercator`'s own failed `annotate_txs` inputs (tasks `2d/6e4e08` and `45/6025bf`), annotation completes with all 117 rows (9-15) and 230 rows (PN62). With the run's own table, both raise the run's `IndexError`.
  * The earlier GTF-attribute tests now expect `NA` for the unnamed gene. The module suite: 43 passed (8 min 36 s and 7 min 15 s, Nextflow 26.04.6 from the v0.1.5 release).
* **mhcflurry:** `tests/test_canine_counterpart_publish.py`, 3 tests, the module at `f83fccc` (v0.1.5) as control, with lens's two call paths: both tables are published, each with its own rows, where v0.1.5 leaves one file; and a resume from a v0.1.5 run marks both tasks `CACHED` in its trace and publishes both. The module suite: 11 passed.
* **The repoint script on the two commits.** Its own module-difference step reports `lenstools_make_tx_table`: "rerun: script changed", and `mhcflurry_predict`: "cached, published again". The test files it reports as "not read by a task".
* **My tools:** `tests/test_lens01_v015_signs.py` 15 passed (one new) under the image's Python 3.14 and the release's Python 3.9.25. The cut, repoint, capture, agretopicity, assembly and placement checks' tests: 148 passed.
* **Not run on the host (RAF-AM01):** any of the blocks below.

### 4. Does the resume reuse the cache across a second repoint: yes

* **What the hash sees.** Nextflow 26.04.6 hashes a task's script text, its container name, its process name and its inputs; under `cache 'lenient'` an input file counts by path and size. The `publishDir` directive is not hashed. ("Can a changed module be reused from the cache", above.)
* **What v0.1.6 changes in that.** One script, `lenstools_make_tx_table`'s. No module `.config` file changes, so no container name changes. No process is renamed. The repoint checks out other commits in `workflow/modules/`; it does not touch `work/`.
* **The session.** Every `lens_01` launch shares the session `bc8339cc-fb37-4846-987b-22d2f540d694` in `history`, and `raft run` adds `-resume`, so the v0.1.6 launch reads the cache `fabulous_mercator` wrote. A failed run's completed tasks are in that cache like any others.
* **So these come back `CACHED`:** everything `fabulous_mercator` completed or took from the cache, 224 tasks, except `lenstools_make_tx_table`. That includes both peptide steps, both MHCflurry calls (the main one and the counterparts'), the read counts, agretopicity, the expression filters and both STAR alignments.
* **These run:**
  * `lenstools_make_tx_table`, 1 task: its script changed. It reads the 470 MB GTF, about a minute.
  * `annotate_txs`, 2 tasks: its table input is the new task's file at a new path.
  * Every step after `annotate_txs`, none of which has run on dog: gene origin, expression and report annotation, prioritisation, the report, IGV evidence, review and the funnels.
  * The four ignored failures again (`star_index_virus` twice, `starfusion_mm` twice): a failed task is never cached.
  * Probably the four `samtools_index_process` tasks under the `samtools_index_procd` and `samtools_index_txome` aliases, in seconds, as on v0.1.5 (`Unable to resume cached task`); I have not traced why.
* **One part is inference:** that the report-stage steps after `annotate_txs` complete on dog. They never have.

### 5. The recipe

Four blocks, all the user's, in order. Blocks 1 and 2 run on a Longleaf login node inside one tmux session; block 3 starts on a login node and runs from a compute node, and block 4 runs on that compute node. (This line first said five blocks; there were always the four below.)

The runnable part, the commands and what each prints when it worked, is also in the project at `/project/workspace/pipeline/lens_01_resume_v0.1.6.md` (RAF-B13, written 2026-10-21 at about 1 pm Eastern). This section keeps the reasoning, the stop signs and the costs. Every path is written out. One value only a block's own output knows, the repoint record's UTC time, is printed by the repoint inside the launch line it prints.

#### Block 1: cut and freeze v0.1.6

Login node, no Slurm job, from any directory. About 3 to 5 minutes for the cut (v0.1.5's took about that); the freeze takes seconds. One core, a few GB; the network carries the 92 fork-point repositories from gitlab.com.

* **After the tmux line, the cut and its confirmations: nine lines together.** Right: the cut's last two lines are `dev clone: built release v0.1.6 in /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.6 with 99 repositories (7 from the development clone) and its environment; record in .../v0.1.6/README.md` and `dev clone: not frozen; freeze it with: chmod -R a-w ...`; `ls` prints `No such file or directory`; the seven `rev-parse` lines print, in order:
  * lens `0f2045689fd0ad519583a44f74e798e32af6bfe7`
  * mhcflurry `d2903449cf70e33849e92b8c6ad7ac0fe60ed707` (new)
  * seq_variation `ce32575ac9ec70d5ffffc15c7b1dcd1ddd655437`
  * immuno `d9d7507a42fc3869370679f1a1cc2486883941c8`
  * lenstools `828d243c9751d031375436c6612fbbf9068a4243` (new)
  * star `286156aa9d1a7498368f660e537e3751b6c1e3be`
  * samtools `90208485fa96e044083d5f08109c507418e7be64`
* **The freeze, two lines together.** Right: `chmod` prints nothing; `find` prints `0`.
* **Stop on:** `dev clone: stopped; ... it holds INCOMPLETE`, any `die` line naming a repository, or any commit above that differs. Do not run the freeze; send me the output.

```
tmux new -A -s v016
bash /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/dev_clone/create_dev_clone.sh --release v0.1.6 /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.6
ls /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.6/INCOMPLETE
git -C /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.6/modules/workflows/lens rev-parse refs/heads/lens-v1.9.2
git -C /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.6/modules/tools/mhcflurry rev-parse refs/heads/lens-v1.9.2
git -C /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.6/modules/subworkflows/seq_variation rev-parse refs/heads/lens-v1.9.2
git -C /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.6/modules/subworkflows/immuno rev-parse refs/heads/lens-v1.9.2
git -C /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.6/modules/tools/lenstools rev-parse refs/heads/lens-v1.9.2
git -C /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.6/modules/tools/star rev-parse refs/heads/lens-v1.9.2
git -C /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.6/modules/tools/samtools rev-parse refs/heads/lens-v1.9.2
# ---- end of the cut. Check its output, then the freeze: the next two lines together.
chmod -R a-w /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.6
find /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.6 ! -type l -perm -u+w | wc -l
```

#### Block 2: capture `fabulous_mercator`, repoint `lens_01` to v0.1.6, check the assembly

Same login node and tmux session, after the freeze printed `0`. No Slurm job and no Nextflow task. Three lines, typed one at a time. One core, a few GB.

* **The capture, about 15 minutes** (it reads about 130 GB once). Without `--outputs`: the failed run's `outputs/` is emptied by the next launch and goes to no project. Right: `capture_run_provenance: wrote /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01/provenance/lens_01/fabulous_mercator-<UTC time>` and `run fabulous_mercator, status ERR; ...`. Stop on any `capture_run_provenance:` error line.
* **The repoint, about 12 minutes** (11 min 13 s for v0.1.5). Its `--capture` finds the capture just written, the only `fabulous_mercator-*` directory. Right, in this order:
  * `captured run fabulous_mercator (ERR); the last run in the history: yes`;
  * the image check and the input check pass, with nothing changed and nothing missing;
  * 2 of 95 clones change, lenstools and mhcflurry, each to its `lens-v1.9.2` branch; the module differences name `lenstools_make_tx_table` as rerun (script changed) and `mhcflurry_predict` as cached, published again;
  * under `Check 3 of 3, second half`, the same three explained lines as for v0.1.5 (the BLAST database parameter, and `params.use_sample_multipliers` true and false), and no `not explained` line;
  * the second-last line is the launch line, and the last `repointed: images, inputs and the fresh setup all checked; record /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01/repoint/v0.1.6-<UTC time>`.
* **The assembly check, seconds.** Right: last line `0 failure(s)`.
* **Stop on, launch nothing, and send me the whole output:** a last line `STOPPED: <why>`, `RESTORE FAILED` or `NOT RESTORED`, a `not explained` line, a third clone changing, or any assembly-check failure. After a `STOPPED` the assembly is as it was.

```
bash /proj/bgvincentlab/users/dbortone/raft_assistant_agent/tools/capture_run_provenance.sh /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01 lens_01
python3 /proj/bgvincentlab/users/dbortone/raft_assistant_agent/tools/repoint_assembly.py /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01 --project lens_01 --release /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.6 --capture "$(ls -d /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01/provenance/lens_01/fabulous_mercator-* | tail -n 1)" --params-config /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/lens.canine.config --profile longleaf --nf-config /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/lens.canine.ignore_errors.config --nf-config /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/lens.canine.bwa_index_resources.config --nf-config /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/raft_setup/longleaf.profile.config --nf-config /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lineage.config
python3 /proj/bgvincentlab/users/dbortone/raft_assistant_agent/tools/check_assembled_project.py --project-dir /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01/projects/lens_01 --config /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/lens.canine.config --store-root /proj/bgvincentlab/references --raft-references /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01/references --modules-root /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.6/modules --allowed /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/raft_setup/allowed_values.tsv
```

#### Block 3: the resume on v0.1.6

From a Longleaf login node after the assembly check printed `0 failure(s)`. The first line opens or re-enters a tmux session; the driver then runs on a compute node.

* **The three login-node lines, together.** Right: `squeue` lists no `nf-` job; `srun` gives a prompt on a compute node.
* **At the compute node's prompt, the next nine lines together.** About 2 minutes. Right: `ls imgs | wc -l` prints `20`; `ls star_alignments.silly_kirch | wc -l` prints `11` (or `10` before the store's README command); the placement check prints four `as recorded` lines and ends `0 failure(s)`; `grep -c` prints `1`; `singularity --version` prints an Apptainer version.
* **The launch, typed alone:** the line the repoint printed. With no changed input it is exactly the last line of the block below. If the input check forced a process, the printed line also passes `-c .../repoint/v0.1.6-<UTC time>/force_rerun.config`; type the printed line then.
* **About 15 to 40 minutes from the launch line,** estimated, not measured: no canine run has reached the steps after `annotate_txs`. The console shows the cached tasks first, then `lenstools_make_tx_table`, `annotate_txs` for both clones and the report stage.
* **Stop on** (Ctrl+C, then send me the log or the task directory it names):
  * a box titled "No Nextflow profile was found";
  * `Execution is retried` on any task other than the four ignored ones (`star_index_virus`, `starfusion_mm`);
  * `IndexError` or `KeyError` in any annotation or report step: those steps have never met a dog transcript;
  * `lenstools_make_tx_table` shown as `CACHED` (its script changed, so it must run);
  * a peptide step, MHCflurry or agretopicity task that runs again rather than coming from the cache: not a fault in itself, but tell me which;
  * `Invalid cross-device link` with `Failed to publish file`;
  * `terminated for an unknown reason` for a job `squeue` still lists.

```
tmux new -A -s lens01
squeue -u $USER
srun --pty -p general -t 1-00:00:00 --cpus-per-task=8 --mem=32g --job-name=lens01_driver bash
# ---- end of the login-node lines. At the compute node's prompt, paste the next nine together.
export NXF_OPTS='-Xms1g -Xmx24g'
cd /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01
ls imgs | wc -l
ls star_alignments.silly_kirch | wc -l
source /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.6/env/venv/bin/activate
unset JAVA_HOME NXF_JAVA_HOME NXF_VER
python3 /proj/bgvincentlab/users/dbortone/raft_assistant_agent/tools/fastq_placement_check.py --sheet projects/lens_01/inputs/metadata/samples.tsv --dir projects/lens_01/inputs/fastqs --dir inputs/fastqs --mounts projects/lens_01/workflow/mounts.config --sha256 /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/clone_fastqs.sha256
grep -c 'DLA-88\*34:01' projects/lens_01/inputs/metadata/samples.tsv
singularity --version
# ---- then type the launch line the repoint printed, alone. With no changed input it is this one:
source /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.6/env/venv/bin/activate && unset JAVA_HOME NXF_JAVA_HOME NXF_VER && cd /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01 && raft run --project-id lens_01 --profile longleaf --nf-params='-c /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/lens.canine.ignore_errors.config -c /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/lens.canine.bwa_index_resources.config -c /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/raft_setup/longleaf.profile.config -c /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lineage.config'
```

#### Block 4: after the run

At the same compute node's prompt, inside `lens01`, once Nextflow has exited. Paste the five lines together, then type `exit` to release the allocation. About 15 to 20 minutes, almost all of it the capture.

* **Right:**
  * the capture prints `wrote .../provenance/lens_01/<run>-<time>` and `run <run>, status OK; ...`;
  * `cp` prints nothing, and `lens_01/outputs.<run>/` appears beside the earlier copies;
  * the signs check ends `0 wrong, 0 not yet`. Its signs are those of "What a correct resumed run looks like" in the v0.1.5 recipe, with one more: `counterparts' MHCflurry table, <clone>` right for both clones, the table in `mhcflurry/agretopicity_counterparts/` (162 rows for 9-15 and 311 for PN62 in `fabulous_mercator`'s tasks). With the counterparts out of the way, the uncut pair table sign reads the main table: 9,402 rows for 9-15, 8,202 for PN62;
  * the agretopicity check ends `0 finding(s)`. It reads each clone's `*.base_report.tsv`, which no canine run has produced, so this is its first real input;
  * the repoint's report ends `0 wrong`.
* **Stop on, and send me the output:** any `WRONG` line from the signs check or the report, or any agretopicity finding. A report `WRONG` would name `lenstools_make_tx_table` shown as `CACHED`.

```
bash /proj/bgvincentlab/users/dbortone/raft_assistant_agent/tools/capture_run_provenance.sh /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01 lens_01 --outputs
cp -rlL /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01/projects/lens_01/outputs /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01/outputs.$(tail -n 1 /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01/projects/lens_01/logs/.nextflow/history | cut -f3)
python3 /proj/bgvincentlab/users/dbortone/raft_assistant_agent/tools/lens01_v015_signs.py /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01
python3 /proj/bgvincentlab/users/dbortone/raft_assistant_agent/tools/agretopicity_check.py /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01/projects/lens_01/outputs/samples/Hess_DH82_Neoantigen_2026/9-15 /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01/projects/lens_01/outputs/samples/Hess_DH82_Neoantigen_2026/PN62
python3 /proj/bgvincentlab/users/dbortone/raft_assistant_agent/tools/repoint_assembly.py /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01 --project lens_01 --report
```

#### Time and cost

| block | where | wall time | cores, memory, nodes |
|---|---|---|---|
| 1, cut and freeze | login node, tmux `v016` | 3 to 5 min | 1 core, a few GB |
| 2, capture, repoint, assembly check | login node, tmux `v016` | about 27 min (15 + 12) | 1 core, a few GB; reads about 130 GB, then about 46 GB |
| 3, prechecks and resume | compute node via `srun`, tmux `lens01` | 2 min, then 15 to 40 min, estimated | driver 8 cores and 32 GB on one node; tasks: the annotation and report steps, a node or two at most |
| 4, capture and checks | same compute node | 15 to 20 min | the driver's allocation, released by `exit` |

About 1 to 1.5 hours in all, most of it waiting. Disk: a few GB of new `work/` and the capture's copies of the logs; the published outputs and their copy are hard links.

### What would change this answer

* **A `not explained` line or a third changing clone in block 2.** Neither is expected; it would need reading before any launch.
* **A peptide, MHCflurry or agretopicity task rerunning in block 3.** That would mean something the hash sees changed beyond the one script, and the cache answer in part 4 would be wrong.
* **A report-stage step failing on dog data.** It would be a new fault of the kind this run has met four times: code written for a GENCODE or human annotation meeting an Ensembl dog one.

## The v0.1.6 recipe placed in the project, and how far the cut has got (2026-10-21)

A project-manager item (`project-manager-Hess_DH82_Neoantigen_2026`), before other work: apply RAF-B13 to the v0.1.6 recipe. Toolchain reached here: `raft` 1.5.2 (commit `f006cdb`), `nextflow` 26.04.6 build 12646, Java 21.0.12.1 and Python 3.9.25, all from the v0.1.5 release; no `singularity` or `apptainer`. Nothing was cut, frozen, captured, repointed or launched.

* **Written:** `/project/workspace/pipeline/lens_01_resume_v0.1.6.md`, the four blocks of "The v0.1.6 change, the gene-name question and the recipe", part 5, with the commands unchanged and what each prints when it worked. The stop signs, times and reasoning stay here.
* **The cut of block 1 has been run and is not yet frozen.** Read through the read-only bind of the releases folder: `versions/v0.1.6/` was made at 12:39 pm Eastern and last changed at 12:47 pm, it holds no `INCOMPLETE`, and the seven `rev-parse` lines give exactly the seven commits block 1 expects. The `find` of the freeze counts 27,430 writable entries, so the two freeze lines have not been run. No `fabulous_mercator-*` capture and no `repoint/v0.1.6-*` record exist yet.
  * **What I could not see:** the cut's own console output. The state matches what the cut prints when it worked; the user's output would confirm it.
  * **So the user's next step** is the freeze, the last two lines of block 1, then block 2.

## The v0.1.6 resume `loving_mandelbrot` completed: the report stage ran on dog for the first time (2026-10-21)

A project-manager item (`project-manager-Hess_DH82_Neoantigen_2026`), before other work: read the v0.1.6 resume from the run directory and say what the user does next. Read only, through the read-only bind of the run directory at `/project/raft/lens_01`. Nothing was captured, copied, repointed or launched.

### Read this first

* **The run ended OK.** `loving_mandelbrot`, the last line of `projects/lens_01/logs/.nextflow/history`: launched `2026-10-21 17:29:20` (5:29 pm Eastern), 12 min 20 s, status `OK`. The log ends `Execution complete -- Goodbye` at 5:41 pm Eastern.
  * **The history and the log are in Eastern time:** the log's last line says `17:41:40` and the file's modification time is 21:41 UTC.
  * **The driver allocation the queue snapshot showed at 7:54 pm** is the user's `srun` shell, still open two hours after Nextflow exited. Block 4 runs in it and then releases it.
* **It used release v0.1.6.** `.raft.cfg` names `versions/v0.1.6/modules`, and the assembled project's `lenstools`, `mhcflurry` and `lens` clones are at `828d243`, `d290344` and `0f20456`, the commits of the cut. The main script's hash in the history, `b38238410ee643307d0fc2fa08de4be3`, is the same as `fabulous_mercator`'s, as the repoint left `main.nf` unchanged.
* **The cache was kept: 223 `CACHED`, exactly as predicted.** 41 `COMPLETED` and 4 `FAILED` (the four ignored viral and fusion tasks), 268 tasks in `trace-20261021-62960558.txt`.
* **Every stage that had never run on dog completed for both clones.** The transcript table, gene-name annotation and all 17 report-stage tasks per clone, with no retry.
* **The next step is block 4 as it stands** in `/project/workspace/pipeline/lens_01_resume_v0.1.6.md`. Three of its five lines, the checks, already pass here.

### 1. Cached and run, against the repoint's 13

The repoint record (`repoint/v0.1.6-20261021T192445Z/about.tsv`) said `13 of 236 tasks` would run. 236 is the size of `fabulous_mercator`'s trace, so the 13 counted only tasks that run had reached: `lenstools_make_tx_table` (script changed), the 8 `annotate_txs` attempts and the 4 viral and fusion tasks, all `failed or aborted in fabulous_mercator`.

| what ran | tasks | in the 13 |
|---|---|---|
| `lenstools_make_tx_table` | 1 | yes |
| `annotate_txs`, one per clone | 2 | yes (8 attempts counted, 2 tasks run) |
| `star_index_virus`, `starfusion_mm`, failed and ignored | 4 | yes |
| `samtools_index_process` under `samtools_index_procd` and `samtools_index_txome`, one per clone each | 4 | no |
| the report stage, from `lenstools_annotate_origin` to `lenstools_summarize_lens_run_qc` | 34 | no: no earlier run reached it |

* **The four index tasks ran again for the reason `fabulous_mercator` showed** (section "The cache was reused" of the v0.1.5 read): the log's `Unable to resume cached task` with `Target path for directive publishDir cannot be null`, at 5:29 pm Eastern, for those two aliases only. Each run since v0.1.5 adds one such task per clone and alias; each took 1 to 3 minutes and changes no output.
* **`tools/repoint_assembly.py --report`, run here on the run directory, prints `0 wrong`.** It lists `samtools_index_process` and `file_combiner` as `ran again, expected cached`. The `file_combiner` it means is `origin_report_tpm_join_run`'s, which never ran before; the tool matched it by its module name to the cached joins.

### 2. What the stages that never ran on dog produced

| step | 9-15 | PN62 |
|---|---|---|
| `lenstools_make_tx_table` (`tx_info.tsv`), one task | 55,335 transcripts, 16,010 with gene name `NA`, none empty, every line 3 fields | same task |
| `annotate_txs` (`*.txs.tsv`) | 117 rows, 1 `NA` gene name | 230 rows, 4 `NA` gene names |
| `lenstools_annotate_origin`, `lenstools_annotate_tpms`, both `lenstools_prioritize_peptides` steps, `lenstools_add_recommended_priority_score`, `lenstools_remove_empty_columns`, `lenstools_add_candidate_ids`, `lenstools_make_lens_report`, `lenstools_publish_base_report` | 117 rows each | 230 rows each |
| `lenstools_make_lens_bed` | 23 regions | 32 regions |
| `lenstools_extract_hla_sidecar` (`*.hla_stats.tsv`) | header only | header only |
| review steps (evidence, flags, scores) | 117 rows of flags and scores | 230 rows of flags and scores |
| `lenstools_validate_lens_report` | 117 rows, 42 columns, validation table header only (no message) | 230 rows, 44 columns, header only |
| `lenstools_summarize_lens_run_qc` | 78 CTA/SELF, 39 SNV rows; 0 errors, 0 warnings | 147 CTA/SELF, 79 SNV, 4 INDEL rows; 0 errors, 0 warnings |

* **The 4 `NA` gene names in PN62 are the 4 the reproduction of `fabulous_mercator`'s failure predicted** (230 rows, 4 with `NA`).
* **The checks of block 4, run here through the bind:**
  * `tools/lens01_v015_signs.py /project/raft/lens_01 --map <host raft path>=/project/raft`: every sign `right` but `provenance capture`, `not yet` until block 4's capture; `0 wrong, 1 not yet`. Among the `right` signs: only the four expected failures, both counterparts' MHCflurry tables apart from the main ones (162 and 311 rows), both report stages, both `star_alignments/` stores.
  * `tools/agretopicity_check.py` on a scratch copy of the two clones' report and FASTA links, re-pointed at the bind (`scratch/agreto_loving_mandelbrot/`): 117 rows (39 `COMPUTED`, 78 `SELF_PEPTIDE`) and 230 rows (79 `COMPUTED`, 147 `SELF_PEPTIDE`, 4 `BY_CONVENTION_NO_COUNTERPART_INDEL`); `0 finding(s)`.
  * `tools/repoint_assembly.py ... --report`: `0 wrong` (part 1).

### 3. One fault found, which stops nothing: the QC summary looks for agretopicity under the stock column name

* **What it prints:** each `*.run_qc_summary.tsv` has `column_missingness mhcflurry_agretopicity MISSING_COLUMN` and the same for `mhcflurry_agretopicity_status`, at level `INFO`.
* **Why it is wrong:** the report holds the agretopicity values, under the canine step's names `mhcflurry_agreto_proportion` and `mhcflurry_agreto_status` (columns 31 and 32 of PN62's validated report). `lenstools_summarize_lens_run_qc` lists the stock names (`lenstools.nf` lines 2212 and 2213 in v0.1.6's `tools/lenstools`).
* **The kind of fault:** a fault in the pipeline, in a summary only; no computed number changes. The `b2m_mutations`, `tap1_mutations` and `tap2_mutations` lines beside it are columns of arms this run does not take.
* **Cost of a change, if the user wants one:** two column names in `lenstools.nf`, a further release, a repoint and a resume in which the two summary tasks run again (about 1 minute of tasks, about 30 minutes of the user's time in all). Not mine to decide; leaving it costs a misleading `INFO` line in a file a reader of the outputs may open.

### 4. What the user does next

Block 4 of `/project/workspace/pipeline/lens_01_resume_v0.1.6.md`, in the compute-node shell still open in tmux `lens01`, then `exit`. Its expected prints there now name `loving_mandelbrot` and the numbers above. 15 to 20 minutes, most of it the capture's checksums.

* **Stop on:** a capture status other than `OK`, a `WRONG` sign, any agretopicity finding, or any `wrong` from the repoint report. None is expected, since the three checks already pass here; the capture and the copy have not run anywhere.
* **If the `lens01` shell has gone**, block 4 runs the same from a fresh `srun` allocation of the same size in the same directory.

### What would change this answer

* **A capture that cannot hash an output.** The published outputs are links into `work/`; a link that dangles on the host would show there and not here.
* **The user wanting the QC summary fixed before the outputs reach the project.** That puts a release before block 4's copy, which is then of the next run's outputs.

## Block 4 after `loving_mandelbrot` completed: one capture, a full outputs copy, all three checks pass (2026-10-21)

A project-manager item (`project-manager-Hess_DH82_Neoantigen_2026`), before other work: confirm from the run directory's own files that block 4 of the v0.1.6 recipe did what it says, and rerun its three checks. Read only, through the read-only bind at `/project/raft/lens_01`. Nothing was captured, copied, repointed, launched or repaired. Toolchain reached here: `raft` 1.5.2 (commit `f006cdb`), `nextflow` 26.04.6 build 12646, Java 21.0.12.1 and Python 3.9.25, from the v0.1.6 release (and the same from v0.1.5); no `singularity` or `apptainer`. The user's console output of block 4 was not available; everything below is read from the files block 4 wrote.

### Read this first

* **Block 4 completed.** Its capture and its copy both exist and are whole, and the three checks print `0 wrong, 0 not yet`, `0 finding(s)` and `0 wrong`.
* **Nothing in the run directory stops the project recording the canine run's steps as done.** The QC summary's agretopicity line stands as reported on 2026-10-21 (section "One fault found, which stops nothing"), the user's decision.

### 1. The provenance capture: one record, status `OK`, 2,134 output files hashed

* **One record for this run:** `provenance/lens_01/loving_mandelbrot-20261022T000547Z/`. No other `loving_mandelbrot-*` exists, so there is nothing to reconcile.
* **When:** `captured_at 2026-10-22T00:05:47Z` (8:05 pm Eastern on 2026-10-21), on compute node `c151414`. The outputs were hashed by 8:09 pm, the lineage files by 8:18 pm, and the record's own manifest `SHA256SUMS`, the script's last step, was written at 8:18 pm Eastern.
* **What it records:** `run_name loving_mandelbrot`, `run_status OK`, `run_duration 12m 20s`, `script_revision b38238410ee643307d0fc2fa08de4be3`, `outputs_hashed yes`.
* **Counts, beside the `fabulous_mercator` capture of 2026-10-21:**

| | `fabulous_mercator` | `loving_mandelbrot` |
|---|---|---|
| modules | 95, all from v0.1.5 | 95, all from v0.1.6, none with uncommitted files |
| images the tasks name | 20 | 21 |
| `-c` files and assembled config copied | 7 | 7 |
| input files hashed | 144 | 144, every checksum the same |
| lineage files hashed | 7,453 | 7,952 |
| published output files hashed | 1,495 | 2,134 |
| configuration clones | `lens-human-fastqs`, `rftpkgs` | the same, unchanged |

* **The record is intact:** `sha256sum -c SHA256SUMS` in the record passes for every file.
* **What changed since the 2026-10-21 reading, and why:**
  * **The release:** every module path moved from `versions/v0.1.5` to `versions/v0.1.6`, as the repoint intended.
  * **A 21st image, `rhub-r-minimal-4.5.img`** (`rhub/r-minimal:4.5`, 25,518,080 bytes, SHA-256 `8dd7d466...105e7`), written to `imgs/` at 5:37 pm Eastern during the run. It is the report stage's, which had never run on dog. Like 19 of the other 20 it was pulled by tag, so the capture records the file's SHA-256 and its Apptainer cache entry but no registry digest: the same gap the capture has recorded since `silly_kirch` (section "The forms of image digest available on the host" of 2026-10-19: only MHCflurry's image was pulled by digest). It is a known gap and not a new one; closing it for any image would be a separate decision.
  * **More outputs and lineage files:** the report stage's outputs and records, which no earlier run produced.
* **What the capture reports as missing:** 23 lineage rows of 7,952, every one naming a `references/NO_CANINE_BUILD/` placeholder (the CTAT library 8, `virus.cds.fa` 5, `virus_masked_hg38.fa` 5, `antigen.garnish` 4, `hg38_exome.bed` 1). Four of them are `loving_mandelbrot`'s own, the four ignored viral and fusion tasks. Placeholders never existed, so nothing real is missing. No input, image or output row is `missing` or `unreadable`.

### 2. The outputs copy: `outputs.loving_mandelbrot/` matches the published outputs

* **It exists beside the earlier copies:** `outputs.silly_kirch/`, `outputs.extravagant_faraday/` and `outputs.loving_mandelbrot/` (made 8:18 pm Eastern), the last holding `lens`, `qc`, `reports` and `samples` like `projects/lens_01/outputs/`.
* **Every file the capture hashed is in the copy, and nothing else is.** For each of the 2,134 rows of the capture's `outputs.tsv`, the copied file is the same inode as the task-directory file the published link resolves to, with the recorded size. No file is absent and no file is extra. (`scratch/compare_outputs_copy.py`, a read-only comparison written for this item.)
* **The bytes are unchanged since the capture:** the 2,132 files under 100 MiB, re-hashed now, all match the capture's SHA-256. The two larger files (9.7 GiB together) are checked by inode and size only.

### 3. The three checks, rerun here

* **The signs check:** `python3 tools/lens01_v015_signs.py /project/raft/lens_01 --map /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft=/project/raft`. First line `run loving_mandelbrot, launched 2026-10-21 17:29:20, status OK`; every sign `right`, among them both self-antigen read shares (median 0.948 over 60 pairs for 9-15 and over 122 pairs for PN62), both counterparts' MHCflurry tables (162 and 311 rows) and now `provenance capture: .../loving_mandelbrot-20261022T000547Z`. Last line:

```
0 wrong, 0 not yet
```

* **The agretopicity check:** run on the copy's two clone directories, `outputs.loving_mandelbrot/samples/Hess_DH82_Neoantigen_2026/9-15` and `.../PN62`. The copy holds files where the published outputs hold links that dangle through this bind, so no scratch re-pointing was needed, and the check read the bytes the project will receive. 117 rows (`COMPUTED 39, SELF_PEPTIDE 78`) and 230 rows (`BY_CONVENTION_NO_COUNTERPART_INDEL 4, COMPUTED 79, SELF_PEPTIDE 147`). Last line:

```
0 finding(s)
```

* **The repoint's own report:** `python3 tools/repoint_assembly.py /project/raft/lens_01 --project lens_01 --report`. Its last two lines:

```
  3 process(es) ran again that were expected to stay cached; this costs time and is not a fault of the cache
0 wrong
```

### What would change this answer

* **The user's console output of block 4 showing an error** that left no mark in these files. The capture writes its manifest last, and the manifest is complete, so a capture error would have stopped it before that point.
* **A change to a published file after 8:18 pm Eastern on 2026-10-21.** The re-hash shows none in the 2,132 smaller files; the two large files are checked by size only.

## The canine commits prepared for LENS v1.9.4, as `canine-support` branches (2026-10-22)

A Meta-Agent item (Bob), before other work, after Steven, who merges LENS releases, asked for the Vincent lab's canine changes as branches and the user chose to send all of them (RAF-U15, D-349). Everything about the submission is in `docs/canine-support_branches_for_lens-v1.9.4.md`: the branches, the push and bundle commands, a description per branch, the tests and the upstream reading. Toolchain reached here: `raft` 1.5.2 (commit `f006cdb`), `nextflow` 26.04.6 build 12646, Java 21.0.12.1 and Python 3.9.25, from the v0.1.6 release; git 2.53.0; no `singularity` or `apptainer`. Nothing was pushed, cut, released, launched or changed in a project.

What changed in the development clone, which matters for every later release cut from it:

* **Each of the seven canine repositories has a second branch, `canine-support`,** at the commit `clone_commits.tsv` names for it. `canine-lens-v1.9.2` did not move and no commit was rewritten. Later the same day (a second Meta-Agent item, before the push), `canine-support` was rewritten in all seven with cleaned comments and commit messages and the author `Dante S Bortone <dbortone@email.unc.edu>`; the commits above stay as `canine-support-raw`, and `canine-lens-v1.9.2` still did not move. The pass, its proof and its test rerun are in `docs/canine-support_branches_for_lens-v1.9.4.md`, "The comment pass". `create_dev_clone.sh --release` reads only the branch `clone_commits.tsv` names, so the extra branch changes no release; `tests/test_create_dev_clone.py`, `test_a_second_branch_at_the_clone_commit_changes_no_release`, confirms it.
* **Each of the seven has a remote `upstream-read`** that fetches only `lens-v1.9.4-dev` and `lens-v1.9.3` from GitLab, without tags, with its push URL disabled. `lens-v1.9.4` itself did not exist on GitLab on 2026-10-22.
* **The host script that sends the branches is `tools/canine_support_submit.sh`,** with the commits it checks in `tools/canine_support_lens-v1.9.4.tsv` and its tests in `tests/test_canine_support_submit.py`. It has not run on the host.

## The run QC summary finds the canine agretopicity columns: lenstools `f985d58`, for the next release (2026-10-22)

A project-manager item (`project-manager-Hess_DH82_Neoantigen_2026`), before other work: make the run QC summary find the agretopicity columns the canine step writes, so that it rides whatever release comes next. The user decided on 2026-10-22: no release, repoint or resume today, no push, and no change to `loving_mandelbrot`. Toolchain reached here: `raft` 1.5.2 (commit `f006cdb`), `nextflow` 26.04.6 build 12646, Java 21.0.12.1 and Python 3.9.25, from the v0.1.6 release; pytest from the image's Python; no `singularity` or `apptainer`. Read the run directory through its read-only bind. Written: one commit in the development clone, `clone_commits.tsv`, and a fixture of one of my tests. Nothing was cut, repointed or launched, and nothing was pushed.

### Read this first

* **Committed: lenstools `f985d58`, on `canine-lens-v1.9.2`, after `828d243` (v0.1.6).** `lenstools_summarize_lens_run_qc` now looks for the canine column where the stock one is absent, and reports it under its own name. `clone_commits.tsv` names `f985d58` for lenstools, so the next cut takes it.
* **I matched both names and renamed neither.** Renaming the canine columns to the stock names would change the report, which the user ruled out, and the canine value is a different quantity from the stock ratio (section "Agretopicity for dog: what it takes"). The summary therefore names the column a reader will find in the report.
* **A report with the stock columns, or with neither, gives the same summary as v0.1.6, byte for byte.** A human run sees no difference.
* **Only the summary process changed.** No other process in the module changed, and no stage's output except the summary changed.
* **A release needs only this commit.** A resume of `lens_01` on that release would rerun the two summary tasks and nothing that reads them.
* **No other line of the summary misses a column because of a canine name.** The three `b2m_mutations`, `tap1_mutations` and `tap2_mutations` lines are a stock fault. They would read the same on a human run.

### 1. What the summary does now

* **Mapping, applied after the report's header is read:** `mhcflurry_agretopicity` to `mhcflurry_agreto_proportion`, `mhcflurry_agretopicity_status` to `mhcflurry_agreto_status`, and the same two for `netmhcpan` among the optional columns. A stock name is replaced only where the report lacks it and holds the canine name.
* **On `loving_mandelbrot`'s reports the two lines become** `column_missingness mhcflurry_agreto_proportion 0 INFO 0/117 rows missing-like` and the same for `mhcflurry_agreto_status` (9-15), and `0/230` for PN62. Every other line is unchanged.
* **`netmhcpan`:** the canine step writes `netmhcpan_agreto_*` when the pMHC table holds a NetMHCpan affinity. `lens_01` does not run NetMHCpan. The optional lines appear only for a column the report holds, as before.

### 2. Tested, and what each test pins

`tests/test_canine_qc_summary_agreto_columns.py` in the lenstools module, 6 passed. The control is the module at `828d243`, the commit v0.1.6 took. Nextflow 26.04.6 and Java from the v0.1.6 release, run locally without containers.

* **A canine report gets value and status lines under the canine names,** with the missing-like count (an `NA` proportion counts). v0.1.6 prints `MISSING_COLUMN` for both stock names on the same report.
* **A report with the stock columns, with neither, or with both gives v0.1.6's summary byte for byte.** Where both are present, the stock column is the one summarized.
* **Canine `netmhcpan` columns get their optional lines.** v0.1.6 prints none.
* **This process is the only change from v0.1.6,** and the module still differs from the fork point only by the processes `tests/canine_edits.py` lists, which now includes this one.
* **On `loving_mandelbrot`'s own inputs, the summary differs from the run's summary in exactly the two agretopicity lines.** This runs the process itself, through Nextflow, on the validated reports of tasks `2a/8d3d9d` (9-15) and `a5/b7711e` (PN62). The v0.1.6 process reproduces each run's own summary exactly.
* **Removing the change to the important columns fails four of the six.** I tried this, then restored the file and compared it with a saved copy.
* **The module suite: 49 passed** (the 43 of v0.1.6 and these 6), in 22 min 54 s.
* **Here:** `tests/test_take_self_utr_offset.py` had failed 2 of its tests since `80cfca1`. Its setup rewound the lenstools row only when the row named `3c8b2a8`, and the table has named `828d243` since then. The setup now rewinds the row whatever commit it names. With `test_canine_support_submit.py` and `test_create_dev_clone.py`, 69 passed.

### 3. What a release has to carry for this to reach a run

* **The cut:** lenstools at `f985d58`. Every other row of `clone_commits.tsv` stays as v0.1.6 cut it. The cut's own checks verify the commit is on `canine-lens-v1.9.2` and that the working tree is clean.
* **For `lens_01`:** a repoint to that release, then a resume.
  * **Reruns:** `lenstools_summarize_lens_run_qc`, 2 tasks, because its script changed. Nothing in `lens.nf` reads its output.
  * **Also reruns:** the four `samtools_index_process` tasks under the `samtools_index_procd` and `samtools_index_txome` aliases, as every run since v0.1.5 has.
  * **Comes back `CACHED`:** everything else. This is inference from the same hash rules as section "Does the resume reuse the cache across a second repoint: yes". The repoint script's own difference step would print it before the resume.
* **Cost:** about 1 minute of tasks, and about 30 minutes of the user's time with the cut and the repoint (section "One fault found, which stops nothing").
* **The upstream branches:** lenstools `canine-support` and `tools/canine_support_lens-v1.9.4.tsv` stop at the cleaned counterpart of `828d243`. Sending this change upstream would need it added there. The user parked the push.

### 4. Other stock names the summary looks for

* **Required columns (`candidate_id` through `priority_score_basis`):** all present in both canine reports, 0 rows missing.
* **`b2m_mutations`, `tap1_mutations`, `tap2_mutations`: a stock fault, not a canine one.** Stock `lens.nf` (line 1511) and the validation step (`lenstools.nf`, "APPM columns are no longer merged into the report TSV") publish them only in `*.appm_stats.tsv`. So the summary records them as `MISSING_COLUMN` on every LENS run. `loving_mandelbrot` also ran no `lenstools_assess_appm` task. Reported in the outbox; not changed.
* **Optional columns (`lohhla_*`, `netmhcpan_agretopicity*`):** reported only when present, so they cannot print a false `MISSING_COLUMN`.
* **Copy number:** keyed by file and run name (`ad-`, `nd-`), not species. Both clones say `no tumor+normal DNA pair in this run`, which is true.

### What would change this answer

* **A cut from a clone in which `canine-lens-v1.9.2` moved again.** The cut would then carry more than this commit. `git -C <clone>/modules/tools/lenstools log --oneline 828d243..canine-lens-v1.9.2` prints one line today.
* **A resume that reruns more than the summary and index tasks.** That would mean a hash input changed, which the module difference step would show before the launch.
