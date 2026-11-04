# Reassembling `lens_01` on a canine workflows release

Written 2026-10-17 by the RAFT assistant, first for `v0.1.2`, then for `v0.1.3`, and moved to
`v0.1.4` the same day: the `v0.1.2` cut did not finish, and `v0.1.3` cannot be assembled from
(see the state paragraphs below). A later release takes the same lines with its version in
every path.

**State on 2026-10-17, 13:50 UTC.** `v0.1.3` is cut, frozen and checked: no `INCOMPLETE`,
its `README.md` record present, the three canine repositories at their commits on branch
`lens-v1.9.2`, a clone of `mhcflurry` at that branch gives `f83fccc`, and the module's own
filter test passes (6 of 6) under the release's Nextflow. The user had started the commands
below: the old assembly was moved aside at 13:46 and the new `lens_01` held `.raft.cfg`
(naming `v0.1.3/modules`), `references/lab_store` and `references/dummy_file`, and no
`projects/lens_01/` yet. The CTA list's `cp` line named the project without its
`workspace/` component, a path that does not exist on the host; corrected below the same
day.

**Stopped on 2026-10-17, 13:57 UTC: v0.1.3 cannot be assembled.** With the CTA list
copied (it matches the project's artifact byte for byte), the `raft run ... --setup-only` line
loaded seven modules and then stopped with
`ERROR: Could not find module canine in any subgroups specified in RAFT config`.

* **The cause is a line in the canine lens commit, not in this recipe.** The supplied
  somatic VCF entry point (canine requirement 13, lens `f3bada5`) added
  `include { supplied_som_vars_to_vcfs } from './canine/supplied_som_vars.nf'` at `lens.nf`
  line 36. RAFT 1.5.2 reads the second `/`-part of every include path in a module's main
  file as a sibling module to clone (`recurs_load_modules`, `raft/src/raft/modules.py`
  line 298), so it asks for a module `canine`. None of the release's 95 modules has that
  name, and the 2026-10-12 assembly never met the line because its lens was stock `93cf1d7`.
* **It is the only such name.** `tools/raft_module_deps_check.py`, which applies RAFT's
  parse over a release, reaches all 95 modules from `lens` and fails on `canine` alone, in
  v0.1.3 and in the development clone.
* **What clears it is a one-line change to the canine lens, which needs a commission.** The
  include written as `'../lens/canine/supplied_som_vars.nf'` names the same file. RAFT reads
  it as `lens`, which is already loaded, and Nextflow 26.04.6 resolves it (both forms tested on
  a toy layout in scratch, 2026-10-17). That change is a new lens commit, so a new release
  (v0.1.4) and a fresh reassembly from its first line.
* **Nothing ran.** `projects/lens_01/.raft/.setup_incomplete` is present, and `work/`,
  `outputs/` and `logs/` are empty. The partial assembly names `v0.1.3/modules`, so a v0.1.4
  reassembly moves it aside first, as the first line below does for the 2026-10-12 one.

**Include path changed in the clone on 2026-10-17, as commissioned; v0.1.4 not yet cut.**
Lens commit `c8e92c6` on branch `canine-lens-v1.9.2` writes line 36 as
`'../lens/canine/supplied_som_vars.nf'`, and `dev_clone/clone_commits.tsv` names it.

* **Checked here:** `raft_module_deps_check.py` prints `0 failure(s)` on the clone (95 modules
  reached from `lens`) and still `1 failure(s)`, `canine` at `lens.nf:36`, on frozen v0.1.3.
  No other include path in v0.1.3 starts with `./`. The lens tests pass (8, one skipped for
  want of bcftools), among them a Nextflow run of line 36 from a module directory named `lens`.
* **What comes next is the user's:** cut and freeze v0.1.4 with the cut line under "Before
  you start", with v0.1.4 in place of v0.1.3. Then the reassembly below with v0.1.4 in
  every path, its first line moving the partial v0.1.3 assembly aside (the 2026-10-12 one
  is already aside).


**v0.1.4 is cut and frozen; checked here on 2026-10-17.** The user cut it from the
development clone between 15:20 and 15:23 UTC and froze it. I checked it read-only:

* **Finished:** no `INCOMPLETE`; its `README.md` record present; it records the SHA-256 of
  this repository's `clone_commits.tsv` (`3fec7e3c...`), the table that names lens `c8e92c6`.
* **Frozen:** no file or directory in it is writable. The 1201 entries `find -perm -u+w`
  lists are all symbolic links, which always show `rwx`.
* **Canine branches:** branch `lens-v1.9.2` and HEAD are lens `c8e92c6`, mhcflurry `f83fccc`
  and seq_variation `e0b9f49`. A clone of each made as RAFT makes one (`git clone --branch
  lens-v1.9.2`) lands on the same commit, and the lens clone's line 36 reads
  `'../lens/canine/supplied_som_vars.nf'`.
* **Dependencies:** `raft_module_deps_check.py` prints `95 module(s) reached from lens` and
  `0 failure(s)` on v0.1.4. On v0.1.3 it still prints `1 failure(s)`, `canine` at `lens.nf:36`.
* **Tests, from clones of v0.1.4 under its own Nextflow 26.04.6 and Java 21.0.12.1:**
  mhcflurry 8 passed; lens `test_supplied_som_vars.py` 8 passed, 1 skipped (no bcftools).
* **One upstream lens test fails, and it is not this change:**
  `test_lens_loaded_dependency_modules_exist` skips at stock `93cf1d7` and fails from
  `f3bada5` on, in any checkout that holds `lens/` without its 25 sibling modules. The test
  calls a tree "partially materialized" when any include resolves, and the canine include
  resolves inside the module itself. It tests a checkout layout, not what a run executes;
  outbox item `2026-10-17_upstream_lens_test_counts_the_canine_include_as_a_sibling.md`.
* **Not changed:** frozen v0.1.3, and the partial v0.1.3 assembly in `raft/lens_01`.

**`lens_01` is reassembled on v0.1.4 and checked; 2026-10-17.** The user ran the block below
(16:03 to 16:10 UTC by the file times): the setup line reported the project set up, and the
parameter write and the nine reference loads printed nothing. Checked read-only through
`/project/raft/lens_01`:

* **The assembly check prints `0 failure(s)`,** with 95 modules, each at its release
  repository's commit (lens `c8e92c6`, mhcflurry `f83fccc`, seq_variation `e0b9f49`).
* **The setup, filter and sheet-copy checks under "Check" print what they should:** no
  `.setup_incomplete`; `1` for the canine filter; `PN62` with `DLA-88*34:01` and `9-15` with
  `DLA-88*508:01`.
* **The partial v0.1.3 assembly is aside** as `lens_01.v0.1.3-partial-20261017`.
* **What the first run still needs** is in `docs/Hess_DH82_Neoantigen_2026.md`, section
  "`lens_01` on v0.1.4, checked".

**v0.1.5 is to be cut, and `lens_01` reassembled on it; written 2026-10-17, not yet run.** The user's agretopicity definition of that day is lens `0f20456` and immuno `d1f066b` in the development clone; the self-peptide convention of 2026-10-19 is immuno `d9d7507`, after it. `dev_clone/clone_commits.tsv` names lens `0f20456`, mhcflurry `f83fccc`, immuno `d9d7507`, seq_variation `ce32575` (the tumour-variant merge skipped without a tumour DNA run, 2026-10-20) and, as a fifth repository from the clone, the lenstools module `db35832` (the pair table before the 500 nM cut published by copy, `7d348b1`; the transcript-ID parse for unversioned dog IDs, `b0dad83`; GTF attributes read by key in the 3' tail, tx table and indel read-count steps, `db35832`; all 2026-10-20) and, as a sixth and seventh, the star module `286156a` and the samtools module `9020848` (each RNA run's sorted BAM, its index, `SJ.out.tab` and `Log.final.out` published to `<run>/star_alignments/` by hard link, 2026-10-20). On v0.1.5 the run is launched without `lens.canine.bcftools_view_ignore.v0_1_4.config` and without `lens.canine.blastp_ignore.v0_1_4.config`; `docs/Hess_DH82_Neoantigen_2026.md`, section "The tumour-variant merge guard, the uncut pair table and the STAR alignments of `silly_kirch`", says which overlays it keeps. Once lens bundle `ensembl-116-107-2` is in the store, `raft load-reference --file ROS_Cfam_1.0.107` finds two snpEff databases and refuses: name `ensembl-116-107-2`'s by its full path, as the `lens_01` rerun block of 2026-10-19 does. On v0.1.4 agretopicity fails at `blastp`. The cut, the freeze and the reassembly on v0.1.5, in the parts they are pasted, with what each prints when right, are in `docs/Hess_DH82_Neoantigen_2026.md`, section "The first v0.1.5 run of `lens_01`: the recipe, and the STAR index job that did not stage (2026-10-20)", with the launch after them; it replaces the blocks in "The v0.1.5 pre-cut list finished, and the two prefix faults described for the user" and "Agretopicity as the user defined it". The reassembly makes a new, empty run directory, so the launch block makes the four FASTQ links and runs `raft update-mounts --dir inputs/fastqs` before `raft run`; the earlier v0.1.5 block did not. The self-antigen read-count change joins v0.1.5 (the user, 2026-10-20, B44): `dev_clone/clone_commits.tsv` names the lenstools module at `3c8b2a8` (moved by `dev_clone/take_self_utr_offset.sh`), so the lenstools confirmation prints `3c8b2a8475ea4bcc2ca685e954a65b60fc77e7c8`, not the `db35832...` named above. From 2026-10-20 `lens.canine.config` names bundle `ensembl-116-107-2`'s snpEff database as `${params.ref_dir}/ensembl-116-107-2/ROS_Cfam_1.0.107` and the four-dog self-filter proteome, and the reassembly loads each by its store path, the database with `--sub-dir ensembl-116-107-2`; the three-dog file is no longer loaded. They are the lines below with v0.1.5 in every release path, the move naming the v0.1.4 assembly (`lens_01.v0.1.4-assembly-20261017`), and immuno, the lenstools module (`modules/tools/lenstools`), the star module (`modules/tools/star`) and the samtools module (`modules/tools/samtools`) as fourth to seventh canine repositories in the cut's confirmations; right, the seven `rev-parse` lines print lens `0f2045689fd0ad519583a44f74e798e32af6bfe7`, mhcflurry `f83fcccdcd59abe4994d95903fcc3814e63e1382`, seq_variation `ce32575ac9ec70d5ffffc15c7b1dcd1ddd655437`, immuno `d9d7507a42fc3869370679f1a1cc2486883941c8`, lenstools `db3583284f1ca9e8cf774b817aff522bd533f3f4`, star `286156aa9d1a7498368f660e537e3751b6c1e3be` and samtools `90208485fa96e044083d5f08109c507418e7be64`. Nothing has run from the v0.1.4 assembly: its `work/`, `logs/`, `outputs/` and `tmp/` were empty on 2026-10-17 at 20:00 UTC.

## Whose step it is

**The user's, on the host.** Two things put it there:

* the run directory `/proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft`
  is bound read-only in my container (D-191);
* an assembled project is what a run binds, and I write nothing a run binds (RAF-B03).

After it, I check the result read-only through `/project/raft/lens_01` (section "Check").

## Before you start

1. **v0.1.4 is cut and frozen.** Done by the user on 2026-10-17, 15:20 to 15:23 UTC. These are
   the lines, in the order they run. The cut is shown as it ran; do not run it again, since it
   stops with `.../v0.1.4 already exists; name a directory that does not`. The four confirmations can be run again at any time
   and print the same.

   ```
   bash /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/dev_clone/create_dev_clone.sh --release v0.1.4 /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.4
   ls /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.4/INCOMPLETE
   git -C /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.4/modules/workflows/lens rev-parse refs/heads/lens-v1.9.2
   git -C /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.4/modules/tools/mhcflurry rev-parse refs/heads/lens-v1.9.2
   git -C /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.4/modules/subworkflows/seq_variation rev-parse refs/heads/lens-v1.9.2
   chmod -R a-w /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.4
   find /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.4 ! -type l -perm -u+w | wc -l
   ```

   * The cut, right: its last two lines are `dev clone: built release v0.1.4 in ... (3 from
     the development clone) ...` and `dev clone: not frozen; freeze it with: ...`.
   * The `ls`, right: `No such file or directory`.
   * The three `rev-parse` lines, right: `c8e92c6481d8f34d92aef2f111df3da5416e8ce9`,
     `f83fcccdcd59abe4994d95903fcc3814e63e1382`, `e0b9f499990344876c51b085129e60ae4170be69`.
   * The `chmod` prints nothing. The `find` after it, right: `0`.
2. **No job is running from `lens_01`.** Nothing has run from it: on 2026-10-17 its
   `projects/lens_01/work/`, `outputs/` and `logs/` were empty.

## The commands, in one block

Run on a login node, no Slurm job, from any directory (the `cd` line sets it). The first line
moves the partial v0.1.3 assembly aside rather than deleting it.

**Do not paste the whole block at once.** `raft setup` reads its answers from the terminal,
and so does any `raft` line that finds a dependency missing. A line pasted after one of them
is taken as an answer and never runs. Paste it in three parts, as the `#` lines mark:

* **Part 1**, the first five lines, together.
* **`raft setup` alone.** Press Enter at every prompt except "Provide a repository for RAFT
  Nextflow modules". There, type this one answer (RAF-U14):
  `/proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.4/modules`
* **`raft test-dependencies` alone.** If it asks `Would you like RAFT to install them?
  [y/n]`, type `n`, stop, and send me its output. If it asks nothing, paste part 3.
* **Part 3**, the rest, together.

```
mv /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01 /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01.v0.1.3-partial-20261017
source /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.4/env/venv/bin/activate
unset JAVA_HOME NXF_JAVA_HOME NXF_VER
mkdir -p /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01
cd /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01
# ---- end of part 1. Type the next line alone and answer its prompts.
raft setup
# ---- type the next line alone.
raft test-dependencies
# ---- part 3: paste the rest together.
ln -s /proj/bgvincentlab/references references/lab_store
touch references/dummy_file
cp /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.4/lenstools/src/review_scoring_defaults.yaml references/review_scoring_defaults.yaml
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

* **These are the lines of "The assembly, complete" in `docs/Hess_DH82_Neoantigen_2026.md`,**
  with the release path changed and the move added. `--version 1.9.2` stays: it makes RAFT
  clone each module at `lens-v1.9.2`, which in v0.1.4 is the canine branch for the three
  canine repositories and the fork-point tag for the other 92.
* **`raft run ... --setup-only` asks nothing:** RAFT's prompt for a missing Nextflow profile
  is skipped under `--setup-only` (`run_ots`, `raft/ots.py`).
* **Not yet run past `--setup-only` on a canine-commit release.** v0.1.3 stopped there, at
  "Could not find module canine". The lines after it last ran on 2026-10-12, on v0.1.1.
* **Time:** the 2026-10-12 assembly took 24 minutes (15:49 to 16:13 ET), one failed line
  included. One core and a few GB of memory; the network carries the clone of
  `lens-human-fastqs` from gitlab.com. The 95 modules are cloned from the release on disk.

## What is rebuilt, and what is kept

* **Rebuilt, all of it:** `.raft.cfg` (now naming `v0.1.4/modules`), `.init.cfg`,
  `.init.wf`, `.nextflow.config`, and in `projects/lens_01/`: `main.nf`, `nextflow.config`,
  `mounts.config`, the 95 module clones, every `references/` link, the
  `lens-human-fastqs` clone and `.raft/auto.raft`.
* **Rebuilt: the sample sheet copy** `inputs/metadata/ots/samples.tsv`, which `main.nf` reads
  in place of the sheet in this repository. The new copy is the sheet as it stands, with
  clone PN62 at `DLA-88*34:01`.
* **Kept, unchanged:** the reference store, the releases, `samples.tsv`, `lens.canine.config`,
  and the allele check's directory `raft/allele_checks/`.
* **Kept as records, not runnable:** `lens_01.v0.1.1-assembly-20261012` and
  `lens_01.v0.1.3-partial-20261017`. Their files name `.../raft/lens_01/...` by absolute path,
  so after the move they point into the new assembly. Read them; do not run from them.

## What reassembly discards

* **No run, work directory, cache, log or output.** The partial v0.1.3 assembly's
  `projects/lens_01/work/`, `logs/` and `outputs/` are empty (read 2026-10-17).
* **The partial v0.1.3 assembly stops being the project's assembly,** and nothing in it is
  wanted: a `.raft.cfg` naming `v0.1.3/modules`, 41 of the 95 module clones (those RAFT
  cloned before the stop), the sheet copy, the CTA list copy, the
  reference links and the `lens-human-fastqs` clone, 416 MB in all. It still holds
  `.raft/.setup_incomplete`. It is moved, not deleted; removing it later is the user's choice.
* **Records that describe it:** the state paragraphs above for 13:50 and 13:57 UTC stay true
  of it.

## Check: that the project runs v0.1.4's modules

Each line can be run by the user on the host or by me through `/project/raft`. The first is
mine to run after you report the assembly done.

1. **The assembly check, its own line:**

   ```
   python3 /proj/bgvincentlab/users/dbortone/raft_assistant_agent/tools/check_assembled_project.py --project-dir /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01/projects/lens_01 --config /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/lens.canine.config --store-root /proj/bgvincentlab/references --raft-references /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01/references --modules-root /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.4/modules --allowed /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/raft_setup/allowed_values.tsv
   ```

   * Pass: the last line is `0 failure(s)`.
   * Run in my container, `--project-dir` is `/project/raft/lens_01/projects/lens_01`, and
     `--store-root` and `--raft-references` stay the host paths written above. The reference
     links name host paths, so the container roots (`/references`) give one false "outside
     the store" per link (nine on 2026-10-17).
   * The applied-values check (3) shows the canine values applied, among them
     `binding_affinity_threshold = 500`.
   * The unfinished-release check (9) refuses a release that holds `INCOMPLETE` or has no
     `README.md`.
   * The module-origin check (7) shows each module's origin is under `v0.1.4/modules`.
   * **The release-commit check (8) is the content:** each module's commit must equal the
     commit its release repository is checked out at.
2. **Setup finished:**
   `ls /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01/projects/lens_01/.raft/.setup_incomplete`
   prints `No such file or directory`. The 2026-10-12 assembly, which finished, has none.
3. **The three canine commits, by name** (one line each, each prints the SHA after it):
   * `git -C /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01/projects/lens_01/workflow/modules/lens rev-parse HEAD`: `c8e92c6481d8f34d92aef2f111df3da5416e8ce9`
   * `git -C /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01/projects/lens_01/workflow/modules/mhcflurry rev-parse HEAD`: `f83fcccdcd59abe4994d95903fcc3814e63e1382`
   * `git -C /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01/projects/lens_01/workflow/modules/seq_variation rev-parse HEAD`: `e0b9f499990344876c51b085129e60ae4170be69`
4. **The code `main.nf` includes is the canine filter:**
   `grep -c 'allele removed by the dash filter' /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01/projects/lens_01/workflow/modules/mhcflurry/mhcflurry.nf`
   prints `1`. The stock module prints `0`.
5. **The sheet copy the run reads:**
   `cut -f1,8 /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01/inputs/metadata/ots/samples.tsv`
   shows `PN62` with `DLA-88*34:01` and `9-15` with `DLA-88*508:01`.

## The failure to watch for

* **"Could not find module ... in any subgroups"** at `raft run --setup-only`: an include in a
  module's main file whose path RAFT reads as a module the release does not hold. v0.1.3
  stopped this way on `canine`. Before a release is assembled from, this prints
  `0 failure(s)`, and on v0.1.4 it did:
  `python3 /proj/bgvincentlab/users/dbortone/raft_assistant_agent/tools/raft_module_deps_check.py /proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.4/modules lens`
* **A module at the fork-point commit under a v0.1.4 path** (the release-commit check fails, or
  the canine-commit lines print a stock commit such as mhcflurry `d44024b`). Do not edit the
  assembled module; send me the output.
* **`load_files` "already exists within the project"** on a `load-reference` line: the old
  directory was not moved, or a line ran twice.
* **"Module ... was found, but it has no branch 'lens-v1.9.2'"**: a release repository with
  neither the branch nor the tag; the release is not the one this file describes.
* **The line after `raft setup` or `raft test-dependencies` never ran:** the block was pasted
  whole, and the line was taken as an answer. Start again from the `mv` line with the new
  `lens_01` moved aside under another name.
