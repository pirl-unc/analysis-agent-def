# The canine-support branches for LENS v1.9.4 (2026-10-22)

Steven, who merges LENS releases, asked on 2026-10-22 for the Vincent lab's canine changes as branches, to merge into LENS v1.9.4 himself. The user chose to send all of them (RAF-U15, D-349). This document holds what is sent, the commands that send it, a description per branch for the user to send with it, the tests, and how each branch stands against upstream. Sending is the user's act: nothing here was pushed, opened or published (D-153).

## Sent on 2026-10-26

* **The user sent the seven branches to Steven on 2026-10-26,** at the commits the comment pass of 2026-10-22 left, the ones in the table below: lens `584fd24`, lenstools `a7f5bc6`, mhcflurry `495e754`, star `de80427`, samtools `fd29eb3`, seq_variation `b35aebf`, immuno `4b7dbf4`. This document did not send them; the date and the commits are the user's statement, relayed by the Meta-Agent on 2026-10-26.
* **Confirmed on 2026-10-26, read-only:** `git ls-remote` on each of the seven `gitlab.com/reproducible-analyses-framework-and-tools` repositories shows `refs/heads/canine-support` at exactly the full commit in the table, and the development clone's `canine-support` is at the same commit in every repository. So the branches are on GitLab at the sent commits, whichever form the user also used.
* **Not confirmed:** who pushed them and when (`ls-remote` shows neither), and whether the bundles were also sent. The seven bundles and `SHA256SUMS` exist in `/proj/bgvincentlab/users/dbortone/workflows_dev/canine-support_lens-v1.9.4_bundles`, written on 2026-10-22; that they exist does not say they went out. Whether a merge request was opened, and whether Steven has merged anything, was not checked.
* **From here, every `canine-support` is a pushed branch (RAF-U15):** a change Steven asks for is a new commit on top of `canine-support` in the development clone, never a rebase, amend or force-push, and the user sends it. Nothing is owed upstream until he asks.

## What is sent: seven branches, sixteen commits, no rebase

* **One branch per repository, `canine-support`, in the development clone at `/proj/bgvincentlab/users/dbortone/workflows_dev/repo`.** Each holds the commits of its `canine-lens-v1.9.2` branch (the commits release v0.1.6 took, `clone_commits.tsv`), rewritten on 2026-10-22 with cleaned comments and commit messages and a new author address; see "The comment pass" below. The commits as release v0.1.6 took them stay reachable as `canine-support-raw`, and `canine-lens-v1.9.2` did not move in any repository.
* **Every commit sits on the fork point `lens-v1.9.2`,** as the user decided: no rebase onto a later LENS.

| repository | `canine-support` at | fork point `lens-v1.9.2` | canine commits |
| --- | --- | --- | --- |
| `modules/workflows/lens` | `584fd24d5b865f5a4834557400f8dec0fc527f93` | `93cf1d76661f5d18720237e462ccc3b83d0b8517` | 3 |
| `modules/tools/lenstools` | `a7f5bc6680f2f5165943fa070d4f2acf0ab0f607` | `deba200cc0e6db8ddb437402be922a60046029f8` | 5 |
| `modules/tools/mhcflurry` | `495e75499f85d79b726a951e8be5d03fc24ce79b` | `d44024bbbbb489457e9f168e65a5ef9301310d60` | 2 |
| `modules/tools/star` | `de80427fa73138c359a7c8015d3a6ea36afd0455` | `a8eb61e2f566d27e3ef8ee6fa24fa07dc8076c1a` | 1 |
| `modules/tools/samtools` | `fd29eb34d5458c732991ff498ba36d0e3ab53fa3` | `fffe73b19f902de381c03ebfec233cb29737adcc` | 1 |
| `modules/subworkflows/seq_variation` | `b35aebf1e43bcd622922e9c95981a5796810d134` | `022aeae89caff308ecb918d2080cd65de6c42656` | 2 |
| `modules/subworkflows/immuno` | `4b7dbf4c349649896cb754e11cd427133f4f7693` | `7657759e9e47a6c335e9cf0d6c4d7446ae9817f4` | 2 |

What the maintainer will see in every commit:

* **Author and committer are `Dante S Bortone <dbortone@email.unc.edu>`,** with each commit's original author and committer dates, and every commit that carried a `Co-Authored-By: Claude` trailer still carries it (15 of 16; the first mhcflurry commit never had one).
* **Comments, docstrings, READMEs and commit messages cite none of the Vincent lab's records:** no decision numbers, run names, agent names, inbox items, lab release versions or lab documents. What is left that only makes sense inside the lab is in code, and is listed under "What a stranger still finds" below.

## The push and bundle commands

`tools/canine_support_submit.sh` does both forms. Before sending or writing anything it checks that every `canine-support` is at the commit `tools/canine_support_lens-v1.9.4.tsv` records, and that the commit descends from the tag `lens-v1.9.2`; if one is not, it sends nothing. It reads the development clone and changes nothing in it. Its tests are `tests/test_canine_support_submit.py` (5, all pass in the image, rerun after the comment pass). The bundle form was run here on the development clone after the comment pass, with the bundles written to scratch, and a fresh clone holding only each repository's `lens-v1.9.2` history (`git clone --no-local --single-branch --branch lens-v1.9.2`) fetched each branch from its bundle at the recorded commit, with none of the `canine-support-raw` commits in it. The push form has not run anywhere but against stand-in repositories. Neither form has run on the host.

### Form 1: push the seven branches to GitLab

Needs write access to the `reproducible-analyses-framework-and-tools` group and a GitLab credential for git over HTTPS (git asks for a user name and a personal access token if none is stored). It never forces. Run on a Longleaf login node, from any directory; it takes under a minute:

```bash
bash /proj/bgvincentlab/users/dbortone/raft_assistant_agent/tools/canine_support_submit.sh push
```

When it worked it prints, for each of the seven repositories, git's own lines and then the script's check of what GitLab now holds:

```text
checked: 7 repositories, each canine-support at its recorded commit
== reproducible-analyses-framework-and-tools/modules/workflows/lens
To https://gitlab.com/reproducible-analyses-framework-and-tools/modules/workflows/lens.git
 * [new branch]      canine-support -> canine-support
OK reproducible-analyses-framework-and-tools/modules/workflows/lens: canine-support is at 584fd24d5b865f5a4834557400f8dec0fc527f93 on GitLab
...
pushed: 7 of 7 repositories, branch canine-support
```

GitLab may add `remote:` lines offering a merge request; the script opens none. Without write access each push prints `remote: You are not allowed to push code to this project.` or a 403, the script reports `FAILED <repository>`, and ends with `7 of 7 repositories not pushed`: use form 2 instead. A rerun pushes only what is missing; a pushed branch prints `Everything up-to-date`.

What the script runs per repository, for the record (lens shown; the other six differ only in path):

```bash
git -C /proj/bgvincentlab/users/dbortone/workflows_dev/repo/modules/workflows/lens push https://gitlab.com/reproducible-analyses-framework-and-tools/modules/workflows/lens.git refs/heads/canine-support:refs/heads/canine-support
git ls-remote https://gitlab.com/reproducible-analyses-framework-and-tools/modules/workflows/lens.git refs/heads/canine-support
```

### Form 2: seven git bundles to send by e-mail

Writes a new directory beside the development clone; it must not exist yet. Run on a Longleaf login node, from any directory; it takes seconds:

```bash
bash /proj/bgvincentlab/users/dbortone/raft_assistant_agent/tools/canine_support_submit.sh bundle /proj/bgvincentlab/users/dbortone/workflows_dev/canine-support_lens-v1.9.4_bundles
```

When it worked it prints (this is the output of the run here, into scratch):

```text
checked: 7 repositories, each canine-support at its recorded commit
OK modules_workflows_lens.canine-support.bundle: canine-support at 584fd24d5b865f5a4834557400f8dec0fc527f93, needs lens-v1.9.2 (93cf1d76661f5d18720237e462ccc3b83d0b8517)
OK modules_tools_lenstools.canine-support.bundle: canine-support at a7f5bc6680f2f5165943fa070d4f2acf0ab0f607, needs lens-v1.9.2 (deba200cc0e6db8ddb437402be922a60046029f8)
OK modules_tools_mhcflurry.canine-support.bundle: canine-support at 495e75499f85d79b726a951e8be5d03fc24ce79b, needs lens-v1.9.2 (d44024bbbbb489457e9f168e65a5ef9301310d60)
OK modules_tools_star.canine-support.bundle: canine-support at de80427fa73138c359a7c8015d3a6ea36afd0455, needs lens-v1.9.2 (a8eb61e2f566d27e3ef8ee6fa24fa07dc8076c1a)
OK modules_tools_samtools.canine-support.bundle: canine-support at fd29eb34d5458c732991ff498ba36d0e3ab53fa3, needs lens-v1.9.2 (fffe73b19f902de381c03ebfec233cb29737adcc)
OK modules_subworkflows_seq_variation.canine-support.bundle: canine-support at b35aebf1e43bcd622922e9c95981a5796810d134, needs lens-v1.9.2 (022aeae89caff308ecb918d2080cd65de6c42656)
OK modules_subworkflows_immuno.canine-support.bundle: canine-support at 4b7dbf4c349649896cb754e11cd427133f4f7693, needs lens-v1.9.2 (7657759e9e47a6c335e9cf0d6c4d7446ae9817f4)
written: 7 bundles and SHA256SUMS in /proj/bgvincentlab/users/dbortone/workflows_dev/canine-support_lens-v1.9.4_bundles
```

The seven bundles total about 89 KB (5 to 32 KB each). Attach them and `SHA256SUMS`. Each holds only the canine commits and needs the repository's `lens-v1.9.2` commit, which every GitLab clone has. What the script runs per repository (lens shown):

```bash
git -C /proj/bgvincentlab/users/dbortone/workflows_dev/repo/modules/workflows/lens bundle create /proj/bgvincentlab/users/dbortone/workflows_dev/canine-support_lens-v1.9.4_bundles.incomplete/modules_workflows_lens.canine-support.bundle refs/tags/lens-v1.9.2..refs/heads/canine-support
git -C /proj/bgvincentlab/users/dbortone/workflows_dev/repo/modules/workflows/lens bundle verify --quiet /proj/bgvincentlab/users/dbortone/workflows_dev/canine-support_lens-v1.9.4_bundles.incomplete/modules_workflows_lens.canine-support.bundle
```

What Steven runs to take a bundle, in his clone of that repository (lens shown); it prints nothing and leaves a branch `canine-support` at `584fd24d5b865f5a4834557400f8dec0fc527f93`:

```bash
git fetch modules_workflows_lens.canine-support.bundle canine-support:canine-support
```

## Descriptions to send with each branch

Each says what the branch changes, what it is based on, which tests cover it, and which of its changes act on every LENS run and which act only on dog input. Where a branch needs another branch, it says so.

### lens: `canine-support` (3 commits on `lens-v1.9.2`)

Based on `lens-v1.9.2` (`93cf1d7`). Head `584fd24`.

**Changes that act on every run**

* **Agretopicity no longer uses BLAST** (`584fd24`). `calculate_agretopicity` takes the SNV arm's mutant and germline peptide FASTAs (`snvs_to_neos.out.som_var_c1_peptides` and `som_var_wt_fastas`) in place of `lens$immuno$calculate_agretopicity$blastp_db_dir`, which is no longer read. This is the workflow half of the agretopicity change in the immuno branch, and needs it: merge the two together.

**Changes that are opt-in, written for the dog runs**

* **A supplied somatic VCF entry point** (`54da223`). With `params.lens$neos$supplied_som_vars` naming a TSV (`Patient_Name`, `VCF`), `alns_to_som_vars` is not called. Each patient's VCF is checked against an input contract (`canine/supplied_vcf_check.py`, rules SV01 to SV12), keyed to the patient's tumour RNA run (`ar-`), prepared (`INFO/ANN` removed; one tumour sample, `GT 0/1`), annotated by the stock snpEff and SnpSift steps and passed to `snvs_to_neos` and `indels_to_neos` with a header-only germline VCF. Unset or empty, the stock path is unchanged. The lab uses it for dog clones with tumour RNA and a supplied VCF but no normal DNA; nothing in it is specific to dog. `canine/README.md` and the checker state each rule by its number, and every refusal names its rule. The checker's `--help` line still reads "Check a supplied VCF against the input contract of requirement 13's entry point", since argparse prints that docstring line and the pass changed nothing a program prints.
* **The include path of that entry point** (`093705e`). `lens.nf` includes it as `../lens/canine/supplied_som_vars.nf`, because RAFT 1.5.2 reads the second path part of every include as a module to clone and there is no module named `canine`. No change in behaviour. If the entry point moves into a module of its own upstream, this commit is not needed.

**Tests:** `tests/test_supplied_som_vars.py` (9: the preparation of a supplied VCF, each patient keyed to its tumour RNA run, refusal of a VCF off the genome and of a DNA pair, the include path read as RAFT reads it and resolved by Nextflow, and the stock variant-specific VCF step reading the prepared files). The stock `tests/test_lens.py` gives the same result as at the fork point.

### immuno: `canine-support` (2 commits on `lens-v1.9.2`)

Based on `lens-v1.9.2` (`7657759`). Head `4b7dbf4`.

**Changes that act on every run**

* **Agretopicity is redefined** (`169afc8`), as the Vincent lab decided on 2026-10-17. The counterpart of a mutant peptide is the germline peptide at the same offset of the SNV arm's germline window (`extract_germline_counterparts`), not the best `blastp` hit in a proteome; the `blastp` and `make_blastp_inp_file` calls are removed. `add_agreto_metadata` writes `agreto_counterpart_peptide` and, per predictor, `<tool>_agreto_mutant_aff_nm`, `<tool>_agreto_counterpart_aff_nm`, `<tool>_agreto_proportion` = counterpart_nM / (counterpart_nM + mutant_nM), and `<tool>_agreto_status`. Nothing is filtered on it. A row from any source but SNV takes 1 with `BY_CONVENTION_NO_COUNTERPART_<source>`; an SNV row whose counterpart or scores are missing is NA with its reason.
* **A self-antigen peptide is its own counterpart** (`4b7dbf4`), as the Vincent lab decided on 2026-10-19. A row whose `antigen_source` is `CTA/SELF`, `CTA`, `SELF` or `SELF-ANTIGEN` gets proportion 0.5 with status `SELF_PEPTIDE`, and no second prediction is made for it.

Nothing in this branch is specific to dog, but both commits change a scientific definition for every species, and that is Steven's to accept or not. The lens branch's `584fd24` supplies the FASTAs this branch reads: merge the two together.

**Tests:** `tests/test_canine_agretopicity.py` (25, Nextflow on hand-worked inputs; its commit records that 8 of them fail with the self-peptide branch disabled). Stock `tests/test_immuno.py`: 6 passed, 3 skipped (runtime tests, opt-in).

### mhcflurry: `canine-support` (2 commits on `lens-v1.9.2`)

Based on `lens-v1.9.2` (`d44024b`). Head `495e754`.

**Changes that act on every run**

* **The allele filter tests the allele column only, and fails rather than drops** (`24b3e93`). Stock `mhcflurry_predict` removed every input line containing a dash outside `HLA-` and `H2-`, which removed every dog `DLA-` row and exited 0 with a header-only table. The filter now reads field 3 only and accepts `HLA-`, `H2-` and `DLA-`. A row it still removes fails the task and names the allele, and so does an allele MHCflurry returns empty scores for under `--no-throw`. For a human or mouse run with well-formed alleles nothing changes; a run that used to lose rows silently now stops.
* **The agretopicity counterparts' table no longer overwrites the main one** (`495e754`). LENS calls `mhcflurry_predict` twice per run, once for the pMHC table and once under `calculate_agretopicity`. Both published `<dataset>-<patient>-<run>.mhcflurry.csv` into the same `mhcflurry/` directory, so one replaced the other in the outputs. The call under `calculate_agretopicity` now publishes into `mhcflurry/agretopicity_counterparts/`. Stock LENS also calls MHCflurry under `calculate_agretopicity`, so this applies with or without the immuno branch.

**For dog:** accepting `DLA-` is the part that exists for dog.

**Tests:** `tests/test_canine_dla_filter.py` and `tests/test_canine_counterpart_publish.py`, with a stand-in `mhcflurry-predict`; the module suite: 11 passed.

### seq_variation: `canine-support` (2 commits on `lens-v1.9.2`)

Based on `lens-v1.9.2` (`022aeae`). Head `b35aebf`.

**Changes that act only on dog input**

* **A canine species string in `make_phased_tumor_vars`** (`e98c994`). For `canis`, `canine` or `dog`, the per-patient groups of `whatshap_by_chr`'s per-contig VCFs are sized at run time from the lines of `chroms.list` (146 contigs for the ROS_Cfam_1.0 Ensembl 107 GTF) rather than a constant. Human and mouse keep 25 and 22; an unrecognised string still fails.

**Changes that act on every run, but change only runs without tumour DNA**

* **The tumour-variant merge only for variants that name a tumour DNA run** (`b35aebf`). `germ_and_som_vars_to_tumor_vars` sends to `bcftools_view` only somatic VCFs whose run names a tumour DNA run (`ad-`). Variants supplied through the lens branch's entry point are keyed to the tumour RNA run (`ar-`), where `bcftools_view` exits 1; they now skip the merge with a log line. A run with tumour DNA is unchanged. This matters only with the lens branch's supplied VCF entry point.

**Tests:** `tests/test_canine_chrom_count.py` and `tests/test_canine_tumor_variant_merge_guard.py` (16 together; its commit records the guard's control, the commit before it, failing at `bcftools_view`). Stock `tests/test_seq_variation.py`: 2 passed, 1 skipped (runtime test, opt-in).

### lenstools: `canine-support` (5 commits on `lens-v1.9.2`)

Based on `lens-v1.9.2` (`deba200`). Head `a7f5bc6`.

**Changes that act on every run**

* **The pair table before the binding-affinity cut is published** (`cf442fc`). `lenstools_annotate_pmhcs` already wrote `<dataset>-<patient>-<run>.annot.pmhcs.tsv`, every scored peptide-allele pair, before cutting it to `.annot.pmhcs.hi_aff.tsv`. That table is now published by copy to `<run>/mhcflurry/`. The script and the cut are unchanged.

**Changes that act on any run with an Ensembl-layout GTF (dog's among them); a GENCODE GTF gives the stock output byte for byte**

* **An unversioned transcript ID is read whole** (`92f13d7`). `lenstools_make_variant_specific_tx_seqs` took the transcript ID from the exon FASTA's name with `rev | cut -f 3,4 -d '.' | rev`, which is the whole ID only when it carries a version (`ENST00000123.4`). An Ensembl dog ID has none, so no variant transcript was built and the SNV and indel peptide steps never started.
* **GTF attributes are read by key** (`19be6b8`). Three processes took attributes by position: `lenstools_get_3prime_seq_bed` keyed every 3' tail by the gene version, `lenstools_make_tx_table` wrote rows with no transcript ID or gene name, and `lenstools_get_indel_peptide_read_count` passed a GTF in which the image's tool found no transcript, so the read window's upper bound was 0. An Ensembl GTF puts `gene_version` and `transcript_version` between the IDs.
* **An unnamed gene is written `NA`** (`a7f5bc6`). An Ensembl GTF leaves `gene_name` out for unnamed genes (16,010 of 55,335 dog transcripts). Written empty in the last column, the row came up one field short after `generic-annotation` stripped it, and annotation raised `IndexError`. `NA` is what `generic-annotation` itself writes for a transcript it cannot find.

**Changes that act only on dog input**

* **The 5' UTR offset for a dog transcript** (`651b1d5`). The image's `get-peptide-read-count` adds `UTR_BUFFER` only for IDs matching `ENST` or `ENSMUST`, in two lines of `src/rna_utils.py`, so an `ENSCAFT` window was read upstream of the peptide. `lenstools_get_self_peptide_read_count` runs a copy of the image's lenstools with `ENSCAFT` added to both lines, and stops if the copy does not hold exactly those two lines. The same change made in the lenstools source would make this commit unnecessary; at `lens-v1.9.4-dev` the two lines are still there unchanged (lines 1465 and 1530), so the patch still applies to an image built from it.

**Tests:** `tests/test_canine_uncut_pmhcs.py`, `test_canine_bare_transcript_ids.py`, `test_canine_ensembl_gtf_attributes.py`, `test_canine_self_read_count_utr_offset.py` and `test_canine_unnamed_gene_na.py` (30 together, Nextflow; each commit message records its control, the module at the commit before). Several of them also run the processes on a Vincent lab run's own inputs, and skip where that run directory is not mounted; they will skip for Steven. All 7 tests of `test_canine_bare_transcript_ids.py` skip unless bcftools 1.24 is at the Vincent lab's tool-store path, so for Steven the transcript-ID change arrives with none of its tests run. Stock `tests/test_lenstools.py`: 13 passed.

### star: `canine-support` (1 commit on `lens-v1.9.2`)

Based on `lens-v1.9.2` (`a8eb61e`). Head `de80427`.

**Changes that act on every run**

* **`star_map` publishes `SJ.out.tab` and `Log.final.out` to `<run>/star_alignments/`** (`de80427`), `SJ.out.tab` renamed `<dataset>-<patient>-<run>.SJ.out.tab`. Only the alignment subworkflow's `star_map` publishes there. Hard links, or copies when `params.clean_intermediates` is true, since cleaning empties the `work/` file and a hard link with it. Nothing else changes. Nothing here is specific to dog: the lab wanted the RNA alignment kept with the run. The samtools branch publishes the BAM and its index to the same folder.

**Tests:** `tests/test_canine_publish_star_alignments.py` (11, Nextflow with a STAR stand-in; its commit records the control: at the fork point the hard-link test fails). The stock `tests/test_star.py` needs Singularity.

### samtools: `canine-support` (1 commit on `lens-v1.9.2`)

Based on `lens-v1.9.2` (`fffe73b`). Head `fd29eb3`.

**Changes that act on every run**

* **The sorted RNA BAM and its index are published to `<run>/star_alignments/`** (`fd29eb3`): from `star_samtools_sort` in the alignment subworkflow, and from lens's `samtools_index_rna` only, since `samtools_index_procd` indexes the same BAM under the same name. Hard links, or copies when `params.clean_intermediates` is true. Copies double the BAM's disk use for a run that cleans intermediates. Nothing here is specific to dog; it goes with the star branch.

**Tests:** `tests/test_canine_publish_star_alignments.py` (8, Nextflow with a samtools stand-in; its commit records the control: at the fork point the hard-link tests fail). The stock `tests/test_samtools.py` needs Singularity.

## Tests run on 2026-10-22, in the agent image

Each branch was cloned from the development clone into `scratch/branch_tests_20261022/`, with the clone's other repositories linked beside it, so that tests and Nextflow wrote nothing into the clone. Nextflow 26.04.6 and Java 21.0.12.1 came from release v0.1.6; Python and pytest from the image; bcftools 1.24 from the lab's tool store. No Singularity or Apptainer is in the image.

| repository | canine tests | stock suite |
| --- | --- | --- |
| lens | 9 passed (the one that needs bcftools passes with bcftools 1.24 on PATH) | `test_lens.py`: 6 passed, 2 skipped (RAFT runtime tests, opt-in), the same as at the fork point |
| immuno | 25 passed | `test_immuno.py`: 6 passed, 3 skipped (runtime tests, opt-in) |
| mhcflurry | 2 files, 11 passed with the stock suite | included in the 11 |
| seq_variation | 16 passed | `test_seq_variation.py`: 2 passed, 1 skipped (runtime test, opt-in) |
| lenstools | 30 passed, none skipped (the lab run's inputs are mounted here) | `test_lenstools.py`: 13 passed |
| star | 11 passed | `test_star.py`: 2 failed, each on `singularity: command not found` |
| samtools | 8 passed | `test_samtools.py`: 7 failed, each on `singularity: command not found` |

* **Two failures in the first runs came from my test layout, not the code.** samtools' canine tests failed to compile when its sibling modules were missing (`combine_sample_files` is not defined), and passed with them linked. `test_lens.py`'s `test_lens_loaded_dependency_modules_exist` failed with the clone's `tools/`, `subworkflows/` and `workflows/` split, and passes in RAFT's flat layout, as it does at the fork point.
* **The branches were not tested merged into `lens-v1.9.4-dev`.** Steven asked to resolve that himself; the reading below is from git alone.
* **Every suite above was rerun on the rewritten branches after the comment pass, with the same result in every cell.** Each repository was cloned with `git clone --no-local --single-branch -b canine-support` from the rewritten branch into `scratch/clean_pass_20261022/tests_tree/`, so that none of the `canine-support-raw` commits was in it, as none will be in Steven's clone; the other modules were linked beside it. Totals: lens 15 passed and 2 skipped in RAFT's flat layout (the split layout fails `test_lens_loaded_dependency_modules_exist`, as before); immuno 31 passed, 3 skipped; mhcflurry 11 passed; seq_variation 18 passed, 1 skipped; lenstools 43 passed, run one file at a time; star 11 passed and `test_star.py` 2 failed (5 `singularity: command not found` lines, run from `tests/`, since it reads `ci_star.config` relative to its working directory); samtools 8 passed and `test_samtools.py` 7 failed (7 `singularity: command not found` lines).

## The comment pass of 2026-10-22: comments and commit messages only

A Meta-Agent item before the push asked for one pass over what Steven will see: the Vincent lab's decision numbers, run names, agent names, inbox items and lab documents out of the source comments and the commit messages, the lenstools UTR commit no longer calling itself a proposal, the node-named address replaced, the Claude trailers kept, and no behaviour change.

* **All sixteen commits were replayed onto the same fork point by a script, one by one, with exact-string replacements.** The scripts are `scratch/clean_pass_20261022/tools/`: `spec.py` holds every replacement (73, each used at least once) and every new commit message; `rewrite.py` replays a repository in a scratch clone, sets author and committer to `Dante S Bortone <dbortone@email.unc.edu>` with the original dates, and checks that each new message keeps the original's `Co-Authored-By` lines.
* **Five SHA constants in tests were remapped, the only change outside comments, so that behaviour stays the same.** Five canine tests name an earlier canine commit by SHA as their control and read it with `git show`: lenstools `test_canine_bare_transcript_ids.py` and `test_canine_ensembl_gtf_attributes.py` (`7d348b1`, now `cf442fc`), `test_canine_self_read_count_utr_offset.py` (`db35832`, now `19be6b8`), `test_canine_unnamed_gene_na.py` (`3c8b2a8`, now `651b1d5`), mhcflurry `test_canine_counterpart_publish.py` (`f83fccc`, now `24b3e93`) and seq_variation `test_canine_tumor_variant_merge_guard.py` (`e0b9f49`, now `e98c994`). Left at the old SHAs, those tests would fail with `git show` errors in any clone without `canine-support-raw`, which is every clone Steven makes. Short SHAs in comments and messages were remapped the same way.
* **Proof that nothing else changed: `comment_only.py`, run on every commit pair `canine-support-raw` against `canine-support` in the development clone, exits 0 in all seven repositories (67 file checks, 0 failures).** For a `.md` file it records documentation; for a `.py` file the ASTs with docstrings removed and remapped SHAs mapped back must be equal, and a docstring line the module reads at run time must be unchanged (`supplied_vcf_check.py` line 0, which argparse prints, and `supplied_som_vars_prepare.py` line 2, its usage line); for any other file the lines that are not comments must be equal, in order. File lists and modes match in every pair. Run on a commit with one changed code line in `star.nf` and one in a test, it fails on both files.
* **Two edited comments sit inside process scripts, so two tasks hash differently from the raw commits.** The bash comments in `lenstools_make_tx_table` (lenstools.nf) and `mhcflurry_predict` (mhcflurry.nf) are part of the script text Nextflow hashes, so a `-resume` across the two versions would rerun those two tasks; the commands they run are unchanged. No release uses `canine-support`.
* **`canine/supplied_vcf_check.py` on lens `canine-support` is no longer byte-equal to this repository's `tools/supplied_vcf_check.py`:** their docstrings differ. `tests/test_supplied_vcf_check.py` compares this repository's copy with the development clone's working tree, which is `canine-lens-v1.9.2`, so it still passes; a release cut from `canine-support` would need the two reconciled.
* **The old tips stay as `canine-support-raw` in each repository,** at the commits `canine-lens-v1.9.2` points to. `canine-lens-v1.9.2` did not move, and no working tree changed.

### What a stranger still finds: all of it in code, so the pass left it

* **Test names and skip messages name Vincent lab runs:** `test_on_extravagant_faraday_...`, `test_reproduces_silly_kirch_tables_from_its_own_inputs`, `test_annotation_on_fabulous_mercator_inputs_...`, `..._tasks_of_lens_01`, skip reasons such as `'the lens_01 run directory is not bound here'`, and constants `V015`, `LENS_01`, `RERUN_TASKS`, `RERUN_TRACE`.
* **Tests hard-code Vincent lab paths and Nextflow task directories:** `/proj/bgvincentlab/...` for bcftools 1.24, samtools 1.24, the run directory and references, `/project/raft/lens_01/...`, trace file names and task hash prefixes such as `e2/23a36d`. Those tests skip for Steven; the 7 tests of `test_canine_bare_transcript_ids.py` all skip, since even the toy cases require bcftools at the lab path.
* **Tests assume the development clone's layout:** `modules/tools`, `modules/subworkflows` and `modules/workflows` side by side, with the lenstools source at `modules/../lenstools`. In another layout some skip ("the lenstools source is not beside this clone") and `test_lens.py`'s dependency test fails as it does here.
* **Test data carry Vincent lab and collaborator names:** dataset `Hess`, variant IDs `DH82V0001`, clones `9-15` and `PN62`, a file `a007.vcf`. They read as names, and need no lab document to follow.
* **The `--help` line of `canine/supplied_vcf_check.py` says "requirement 13's entry point".**
* Changing any of these is a code change, which this pass was told not to make; a later commissioned change could rename the tests and make the lab paths optional.

## Against upstream: `lens-v1.9.4` does not exist yet; read against `lens-v1.9.4-dev`

* **No `lens-v1.9.4` tag or branch is on GitLab** in any of the seven repositories (`git ls-remote`, 2026-10-22). Each has a branch `lens-v1.9.4-dev`. In six of them it is at the same commit as `lens-v1.9.3`; in lens it is one commit past `lens-v1.9.3` (`5431149`, "Updating for lens-v1.9.4-dev"). The reading below is against `lens-v1.9.4-dev`, and has to be read again once `lens-v1.9.4` exists.
* **Each development clone repository has a remote `upstream-read`** that fetches only `lens-v1.9.4-dev` and `lens-v1.9.3`, without tags, and whose push URL is disabled. It was fetched once.
* **Every branch merges into `lens-v1.9.4-dev` without a conflict** (`git merge-tree --write-tree`, all seven exit 0; rerun on the rewritten branches with the `upstream-read` refs already fetched, not fetched again).
* **None of the sixteen commits is already upstream** (`git cherry`: every commit `+`, before and after the comment pass), and reading upstream's changes since `lens-v1.9.2` finds none that makes the same change in another form.

| repository | upstream since `lens-v1.9.2` | files both sides change | merges cleanly | already upstream |
| --- | --- | --- | --- | --- |
| lens | 10 commits: docs, changelog, ERV expression annotation (`annotate_erv_peps` now `lenstools_annotate_erv_expression`), CI config | `lens.nf` (different hunks) | yes | no |
| lenstools | 5 commits: ERV expression (`lenstools_annotate_erv_expression`, a reference FASTA to `lenstools_make_erv_peptides`), resource scaling, container `lenstools:1.9.3` | `lenstools.nf`, `README.md` (different processes) | yes | no |
| mhcflurry | 3 commits: resource scaling, CI `raft_retry_time` | none | yes | no |
| star | 2 commits: resource scaling, CI `raft_retry_time` | none | yes | no |
| samtools | 3 commits: resource scaling, CI `raft_retry_time` | none | yes | no |
| seq_variation | 3 commits: resource scaling, CI `raft_retry_time` | none | yes | no |
| immuno | 5 commits: resource scaling, CI `raft_retry_time`, container `lenstools:1.9.3` | `README.md` (container line) | yes | no |

* **The lenstools UTR offset patch still applies to an image built from upstream's source.** `src/rna_utils.py` is unchanged from `lens-v1.9.2` to `lens-v1.9.3`, and at `lens-v1.9.4-dev` still holds exactly two `re.match('ENST|ENSMUST', contig_id)` lines, without `ENSCAFT`.

## Cutting a release is unaffected by the extra branch name

* **`create_dev_clone.sh --release` reads only the branch `clone_commits.tsv` names** (`canine-lens-v1.9.2`), checks the commit by SHA and checks it out detached, so other branches are inert, wherever they point: `canine-support-raw` at the clone commit, and `canine-support` at the rewritten commits since the comment pass. The release's copy of each canine repository gains remote-tracking refs `origin/canine-support` and `origin/canine-support-raw`, which a clone of that copy, as RAFT makes it, does not receive.
* **Confirmed by test, not only by reading:** `tests/test_create_dev_clone.py`, `test_a_second_branch_at_the_clone_commit_changes_no_release`, cuts the same release from a stand-in clone before and after adding `canine-support`. The two cuts hold the same commit, tree, local branches and `lens-v1.9.2` branch and tag, and the same `README.md` apart from timestamps; a module cloned from each as RAFT clones one is at the canine commit with the same refs. The suite: 59 passed. That test covers a second branch at the clone commit, not one at other commits; the statement that `canine-support` at the rewritten commits is inert rests on reading `create_dev_clone.sh`, which names no branch but `canine-lens-v1.9.2`.
