# Dotti_B7H3CART_2026: the RAFT assistant's record

The project assembles seven bulk mouse TRB libraries (Takara SMART-Seq Mouse TCR with UMIs, 5' RACE, 2 x 301 MiSeq) with MiXCR 4.7.0 inside a cut workflows release, a route the user chose on 2026-10-26. This file keeps the RAFT assistant's reasoning and readings for that project. It holds no recipe: nothing here can be launched yet.

## What the cut releases' MiXCR module runs (2026-10-26)

Asked by the Meta-Agent's inbox item `2026-10-26_map_the_old_mixcr_export_fields_to_4_7_0_and_say_what_a_cut_.md`. Read only; nothing was cut, changed, launched or pushed.

### No cut release runs MiXCR 4.x

* **Every release, v0.1.0 to v0.1.6, carries the same MiXCR module, on MiXCR 3.0.13.** Under `/proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/`, each release's `modules/tools/mixcr/` is the GitLab repository `reproducible-analyses-framework-and-tools/modules/tools/mixcr` at `97cf3f8c9c0338ec61f02603229eb878032c5cb2` (tag `lens-v1.9.2`), and `mixcr.nf` has the same SHA-256 in all seven releases (prefix `ff2b848afe9677d7`).
    * `mixcr.config` sets `container = 'benjaminvincentlab/mixcr:3.0.13.1'` for the label `mixcr_container`, which all four processes carry.
    * The fork-point table (`projects/Hess_DH82_Neoantigen_2026/fork_point_lens-v1.9.2.tsv`, line 93) names the same commit. No release took this repository from the development clone.
* **Upstream has no 4.x module either.** The newest commit on any branch fetched into v0.1.6's copy, `b1cd794` (2026-09-15, on `stable`, `lens-v1.9.3`, `lens-v1.9.4-dev` and `lens-v2.0.0-dev`), changes only time scaling and keeps the 3.0.13.1 container. That fetch dates from the v0.1.6 cut, 2026-10-21.
* **An image tag for 4.7.0 exists, not inspected.** Docker Hub holds `benjaminvincentlab/mixcr:4.7.0.1`, pushed 2025-02-26, amd64 digest `sha256:f4d4e5f575dc5d66cf0bded6a42534da9e4836841e9d07c19bb829224958daa2`. Its MiXCR version and its licence handling were not checked, because the image was not pulled.

### What the module's processes do

* **`mixcr_align`** runs `mixcr align -f --threads ${task.cpus} ${parstr} ${fq1} ${fq2} <dataset>-<patient>-<run>.vdjca`.
* **`mixcr_assemble`** runs `mixcr assemble` (or `assembleContigs` when `if_config` is set) with `${parstr}`, writing `.clns`, or `.clna` when `parstr` holds `-a` or `--write-alignments`.
* **`mixcr_export`** runs `mixcr exportClones ${parstr} <in> <dataset>-<patient>-<run>.clones.txt`, and emits `*txt`.
* **`mixcr_shotgun`** runs `mixcr analyze shotgun` and `exportReads`, in MiXCR 3 syntax.
* **Free text reaches all three steps only through `procd_fqs_to_tcr_repertoire`.** That workflow in `modules/subworkflows/immuno/immuno.nf` (lines 684 to 745) takes a Groovy map string with the keys `mixcr_align`, `mixcr_assemble`, `mixcr_if_config`, `mixcr_export` and `mixcr_exports`, evaluates it with `Eval.me`, and passes each value as the step's `parstr`. The documented name `procd_fqs_to_mixcr_clonotypes` (line 670) passes an empty string for every key, so a run through that name cannot be given any parameter.
* **There is no `refineTagsAndSort` process.** The workflow goes from align straight to assemble.

### What the module accepts, against what the project needs

* **The preset: accepted as text, but not by MiXCR 3.0.13.** `-p takara-mouse-rna-tcr-umi-smarseq` can go in the align string; MiXCR 3.0.13 has no such preset and no `-p` option on `align`, so a run on the shipped container fails.
* **A custom tag pattern: the same.** `--tag-pattern` is a MiXCR 4 option. On a 4.7.0 container it would pass through the align string. Two hazards on the route:
    * The pattern holds single quotes, a backslash and spaces, and travels inside a Groovy map literal that `Eval.me` evaluates, then inside a bash script. Each layer needs its own escaping, so a typing error yields a different pattern without any error from Nextflow.
    * 4.7.0's `align` also takes `--tag-pattern-file <path>`, which removes the quoting layers, but the file then has to be on a path the task's container can read.
* **The only-productive filter: accepted.** `--export-productive-clones-only` in the export string works with MiXCR 4.7.0 `exportClones`.
* **An export field list: accepted.** Any fields can go in the export string. `exportClones` in 4.7.0 adds them after the preset's own default fields unless `--drop-default-fields` is given.
* **The UMI step: missing.** The preset's own pipeline is `align`, `refineTagsAndSort`, `assemble`, `exportClones`. Without `refineTagsAndSort` there is no UMI error correction and no sorting by molecule before assembly. Whether 4.7.0's `assemble` refuses an unrefined file or assembles it without UMI correction was not established here; either outcome means the module has to gain that step.
* **The output name: likely to change, glob still matches.** The preset splits export files by chain (`splitFilesBy: chain`), so 4.7.0 may write a chain-suffixed name in place of `.clones.txt`; `--dont-split-files` keeps one file. Untested.

### The old export fields in MiXCR 4.7.0

Source: MiXCR's own repository at tag `v4.7.0` (released 2024-08-07), files `regression/cli-help/exportClones.txt`, `regression/cli-help/align.txt`, `regression/cli-help/analyze.txt` and `regression/presets/analyze/takara-mouse-rna-tcr-umi-smarseq.yaml`. Those are the help texts and the resolved preset that MiXCR's test suite pins for that version. The site `mixcr.com` (formerly `docs.milaboratories.com`) states no version, so it was used only where the tag says nothing: on the licence.

| MiXCR 3 (old pipeline) | MiXCR 4.7.0 | note |
|---|---|---|
| `--species hs` | `--species mmu` | 4.7.0 accepts `hsa` or `mmu`; the preset already sets `mmu` |
| `--starting-material rna` | `--rna` | the preset already aligns V against `VTranscriptWithP`, which is what `--rna` sets |
| `--only-productive` | `--export-productive-clones-only` | on `exportClones` (or `analyze`); `--filter-out-of-frames` with `--filter-stops` is the explicit pair |
| `-chains` | `-chains` | unchanged |
| `-cloneId` | `-cloneId` | unchanged |
| `-count` | `-readCount` | `-count` is not in the 4.7.0 field list; `-readCount` is "Number of reads assigned to the clonotype" |
| (none) | `-uniqueTagCount Molecule` | "Unique tag count", here the UMI-deduplicated molecule count; the old pipeline had no UMI field |
| `-nFeature CDR3` | `-nFeature CDR3` | unchanged |
| `-qFeature CDR3` | `-qFeature CDR3` | unchanged |
| `-aaFeature CDR3` | `-aaFeature CDR3` | unchanged |
| `-vHit` `-dHit` `-jHit` | `-vHit` `-dHit` `-jHit` | unchanged |
| `-vHitsWithScore` `-dHitsWithScore` `-jHitsWithScore` | the same three | unchanged |

* **Read count per clonotype: `-readCount`. UMI-deduplicated molecule count: `-uniqueTagCount Molecule`.** The preset exports both by default, with `-readFraction` and `-uniqueTagFraction Molecule`.
* **The full export string, by the table:** `--drop-default-fields --export-productive-clones-only -chains -cloneId -readCount -uniqueTagCount Molecule -nFeature CDR3 -qFeature CDR3 -aaFeature CDR3 -vHit -dHit -jHit -vHitsWithScore -dHitsWithScore -jHitsWithScore`. Without `--drop-default-fields`, the score columns appear twice, once from the preset.
* **The preset as shipped in 4.7.0:** tag pattern `^N{5}(R1:*) \ ^(UMI:N{12})N{10}(R2:*)`, species `mmu`, and clonotypes assembled by `VDJRegion` (the full V-D-J region). MiXCR 3's default assembled by CDR3, so a clonotype is defined differently from the old pipeline. Which definition the analysis takes is the analysis agent's question, not this file's.

### The licence

* **MiXCR 3.0.13 needs no licence key at run time.**
* **MiXCR 4.7.0 needs one, and checks it over the network.** From `https://mixcr.com/mixcr/getting-started/milm/` (no version stated; the 4.7.0 help text has no licence command):
    * The key is supplied as the environment variable `MI_LICENSE` (the key's text), or `MI_LICENSE_FILE` (a path to the file), or a file `mi.license` (`.mi.license` in the home directory) in the home directory, beside `mixcr.jar`, or beside the executable. `mixcr activate-license` writes it interactively.
    * MiXCR "periodically" validates the key over the internet, at 75.2.96.100 and 99.83.215.63 (IPv4).
    * An academic key is free at `https://platforma.bio/getlicense`. The 4.7.0 `LICENSE` file limits use to academic research not funded from any external source; whether a grant-funded project qualifies is a question for MiLaboratories and the user, not something checked here.
* **What the user would obtain and place:** an academic key; a copy on a filesystem the compute nodes mount, readable by the user only; and a confirmation that the compute nodes can reach those two addresses. Nothing here shows whether the cluster's compute nodes have outbound internet access.
* **What the module would need:** the variable passed into the container, by `env.MI_LICENSE_FILE = '<path>'` in the run's Nextflow configuration and that path bound into the container, or `singularity.envWhitelist = 'MI_LICENSE'` with the key in the driver's environment. No release does either.

### The change a release would need

* **Where:** the development clone, `/proj/bgvincentlab/users/dbortone/workflows_dev/repo`, in two repositories:
    * `modules/tools/mixcr`: the container moved to a 4.7.0 image named by digest; a `mixcr_refine_tags_and_sort` process; the licence variable reaching the task.
    * `modules/subworkflows/immuno`: `vdjcas_to_mixcr_clonotypes` running the refine step between align and assemble, with a parameter key for it.
* **Who may make it:** the RAFT assistant, against an inbox item that commissions it (RAF-U11). The user then cuts the release, and the Meta-Agent pins it in the project's lock.
* **Cost:** about one session to write and test the two changes against the module's own tests, plus one release cut by the user. The first real test is one library on the host, at the module's defaults of 4 cores and 18 GB per task on the first attempt, with each task capped at 24 hours. MiXCR 4.7.0 itself was never run here, so the run time on 2 x 301 reads is not known.
* **To be decided before the change is written:** whether the 4.7.0 image is `benjaminvincentlab/mixcr:4.7.0.1` or another, and its digest, and how the licence reaches the task. Both belong in the commissioning item.

### Pinning in the project's lock

* **No existing release can be pinned for this route.** Each one runs MiXCR 3.0.13.
* **For the record, the newest release's three values:** version `v0.1.6`; fork-point table `projects/Hess_DH82_Neoantigen_2026/fork_point_lens-v1.9.2.tsv` (SHA-256 `3ce1009c7d805aa5e88c4b27ca9c4bb62d0a4ff6d19242a499d730705eeeca5a`), committed in the RAFT assistant's repository at `3647ff14af71013de6e8426880332c69d675ae71`; host path `/proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.6` (frozen, read-only).
* **A release carrying the 4.7.0 change would take a new version, cut from the same fork-point table** unless the commissioning item moves the table forward; its path follows the same pattern under `versions/`.

### Pipeline defect found on the way

* **`procd_fqs_to_mixcr_shotgun_clonotypes` passes its two values in the wrong order.** In `immuno.nf` (line 787 onward) it calls `mixcr_shotgun(fqs, <parameters>, <regex>)`. The process declares `(fqs, regex, parstr)`, so the parameters are read as the output glob and the glob is passed to MiXCR as parameters. This is not on the project's route (align, assemble, export).

## MiXCR 4.7.0 with UMI correction written in the development clone (2026-10-26)

Commissioned by the Meta-Agent's inbox item `2026-10-26_add_mixcr_4_7_0_with_umi_correction_and_a_licence_path_to_th.md` (Bob), before other work. Written: one commit each in two repositories of the development clone, the synthetic read pair, three tools with their tests, `clone_commits.tsv`, and the recipe `/project/workspace/pipeline/mixcr4_umi_test_and_cut_v0.1.7.md`. Nothing was cut, frozen, launched or pushed, and the licence file was never read: it is not bound here. Toolchain reached here: `raft` 1.5.2 (commit `f006cdb`), `nextflow` 26.04.6 build 12646 and Java 21.0.12.1, from the v0.1.6 release; no `singularity`, `apptainer` or MiXCR.

### Read this first

* **The module change is written and tested with stand-ins; MiXCR 4.7.0 itself has not run.** This image has no container runtime and no bind of the licence, so the end-to-end run on the synthetic pair is block 1 of the recipe, on the host. Whether the molecule count reflects the duplicates built in is that block's answer, not yet known.
* **Pinned: `benjaminvincentlab/mixcr@sha256:f4d4e5f575dc5d66cf0bded6a42534da9e4836841e9d07c19bb829224958daa2`.** The image is suitable: its jar is MiXCR 4.7.0 and carries the preset.
* **The MiXCR 3.0.13 route is untouched.** The four 3.0.13 processes keep every line and their image; the new processes sit beside them under their own label.
* **Next release: v0.1.7,** with 8 repositories from the development clone: the two new commits and the six already in v0.1.6, with lenstools at `f985d58` (the run QC summary change of 2026-10-22, not yet in any release).

### The image, read layer by layer

Read through Docker Hub's registry API on 2026-10-26; the manifest, the config and four small layers were fetched into `scratch/` and checked against their digests, not run.

* **Tag `4.7.0.1` resolves to one linux/amd64 manifest,** digest `sha256:f4d4e5f5...daa2`, the same digest the reading of earlier today recorded. Nine layers, 497 MB compressed.
* **The jar is MiXCR 4.7.0:** `mixcr-build.properties` says `version=4.7.0`, `revision=976ba14139`, `branch=develop`, `production=false`, built 2024-08-08. `production=false` and `develop` are how MiLaboratories' build labels this jar; whether the published 4.7.0 binary carries the same labels was not checked.
* **The preset is there:** `presets/protocols/takara.yaml` defines `takara-mouse-rna-tcr-umi-smarseq` (species `mmu`, tag pattern `^N{5}(R1:*) \ ^(UMI:N{12})N{10}(R2:*)`), inheriting the pipeline `align, refineTagsAndSort, assemble, exportClones` from `takara-human-rna-bcr-umi-smartseq`.
* **The gene library is in the jar:** `libraries/repseqio.v5.1.json` holds the mouse TRB genes. The image also downloads IMGT library `202214-2.sv8` into `/mixcr/libraries`, used only when a run names it.
* **The image's `mixcr` wrapper sets `-Dmi.license.file=/opt/mixcr/mi.license`,** a file the image does not hold. The jar's licence code also reads `MI_LICENSE` and `MI_LICENSE_FILE`; in which order it tries them is not visible in the obfuscated classes. The host test shows whether `MI_LICENSE_FILE` is honoured.
* **The wrapper sizes the Java heap from the node's free memory** when no `-Xmx` is given and the container is not Docker, so the module passes `-Xmx` at 85% of the task's memory.

### What changed, and why each choice

* **`modules/tools/mixcr` at `05457f7` (branch `canine-lens-v1.9.2`, from `97cf3f8`; for v0.1.7 now `c3349e3`, see the section on the unbound home):**
  * four processes, `mixcr4_align`, `mixcr4_refine_tags_and_sort`, `mixcr4_assemble`, `mixcr4_export_clones`, under the label `mixcr4_container`. Separate processes, not a version switch inside the old ones (as upstream's `mixcr_v4.7_dev` branch does), because the old processes then keep their text, so a release cut with this commit runs them exactly as before;
  * `mixcr.config`: the digest pin, and a resource label for the refine step equal to assemble's;
  * the licence: each process takes the file's host path, binds that file alone with `--bind <path>:<path>:ro` (`containerOptions`), exports `MI_LICENSE_FILE`, and stops before MiXCR when the path is empty, the file unreadable, or writable inside the task. The last check is what makes "read-only" verified rather than assumed;
  * the tag pattern goes to MiXCR single-quoted, so its backslash, spaces, braces and asterisks reach MiXCR as typed;
  * an export field list replaces the preset's defaults through `--drop-default-fields`, as found earlier today; without it the score columns appear twice;
  * the clonotype table and each step's text and JSON reports are published by copy to `<samps_out_dir>/<dataset>/<patient>/<run>/mixcr4/`, so they survive a cleaned work directory and can reach the project as declared inputs (RAF-I02);
  * `tests/data/takara_umi_pair/`: the synthetic pair, with a README.
* **`modules/subworkflows/immuno` at `f8ed52f` (from `d9d7507`; for v0.1.7 now `b22c3fa`, tests only):** the workflow `procd_fqs_to_mixcr4_umi_clonotypes`, taking processed FASTQ pairs; its parameters are read as `params.immuno$procd_fqs_to_mixcr4_umi_clonotypes$<name>`, as the shotgun workflow reads its own, so `raft add-step` writes each into `main.nf`.

### What else calls the MiXCR module, and whether its path still works

* **Callers in the development clone:** `immuno.nf` alone includes the four 3.0.13 processes. Its workflows `procd_fqs_to_tcr_repertoire`, `vdjcas_to_mixcr_clonotypes`, `clns_to_mixcr_clonotypes`, `procd_fqs_to_mixcr_clonotypes`, `raw_fqs_to_mixcr_clonotypes`, `manifest_to_clonotypes` and the three shotgun workflows call them.
  * `lens.nf` includes `procd_fqs_to_tcr_repertoire` but never calls it, and the LENS configurations set `tcr_rep_tool = ''`. No canine LENS run reaches MiXCR.
  * `binfotron-mixcr.nf` includes `procd_fqs_to_mixcr_shotgun_clonotypes`, and reads an output, `aligned_fqs`, that workflow does not emit; it fails at the fork point already.
* **The path still works, by test:** `procd_fqs_to_tcr_repertoire` with Singularity enabled pulls `docker://benjaminvincentlab/mixcr:3.0.13.1`, binds no licence, sets no `MI_LICENSE_FILE`, and runs the same three command lines as before. `git diff 97cf3f8` removes no line of `mixcr.nf`.
* **Which other projects of the lab call it** cannot be seen from here; a project pinned to v0.1.6 or earlier is unaffected until it repins.

### The synthetic pair

* **Built by `tools/make_takara_umi_pair.py`** from the jar's mouse library: 36 read pairs, 2 x 301, in the item's layout (read 2: UMI 12, `GTAC`, `GGG`, cDNA; read 1: 7 random bases, `TT`, the TRBC primer, cDNA).
* **Four clonotypes:** A (TRBV13-2, TRBJ2-7) 13 reads on 3 molecules plus one read whose UMI differs from the 5-read molecule at one position; B 8 reads, 2 molecules; C 7 reads, 1 molecule; D out of frame, 8 reads, 2 molecules.
* **Right result:** A, B and C with 3, 2 and 1 molecules and 13, 8 and 7 reads; D absent under the only-productive filter. A molecule count of 4 for A means the UMI error was not folded.
* **Caveat on clonotype A's error read:** `refineTagsAndSort`'s correction depends on read support and quality; with 5 reads against 1 at Q40, MiXCR's defaults should fold it, but this is expected, not shown.
* **The skip comparison is an observation only.** Block 1 runs twice: the preset's pattern (read 1 skip 5) and `^N{9}(R1:*) \ ^(UMI:N{12})N{10}(R2:*)` (skip 9, nothing else changed). With synthetic reads, any difference shows how MiXCR handles 4 non-template bases, not how a real library behaves.

### Tests run here

* `immuno/tests/test_mixcr4_umi_clonotypes.py`: 9 passed. Nextflow 26.04.6 with Singularity enabled and stand-ins for `singularity` and `mixcr`. With the licence bind made writable, its bind test fails.
* `immuno/tests/test_immuno.py` and `test_canine_agretopicity.py`: 31 passed, 3 skipped, as before. `mixcr/tests/test_mixcr.py`: 3 passed.
* `tests/test_make_takara_umi_pair.py` (11), `tests/test_mixcr4_umi_check.py` (5): passed under the image's Python and the release's Python 3.9.25. `tests/test_mixcr4_umi_host_test.py`: 5 passed after the preflight fix below, with stand-ins for `srun`, `singularity` and `mixcr` and the real release and clone. `tests/test_create_dev_clone.py`: 59 passed after the `clone_commits.tsv` change.
* **Observed from this session's compute node (`c0409`):** both MiLaboratories addresses answer on port 443.
* **Not run on the host (RAF-AM01):** both blocks of the recipe.

### The recipe and its costs

The commands and what each prints are in `/project/workspace/pipeline/mixcr4_umi_test_and_cut_v0.1.7.md`.

* **Block 1, the host test:** 20 to 40 minutes, estimated, on a login node: the image pull and conversion, then 8 Slurm tasks of 2 cores and 8 GB, each well under its 1-hour cap on 36 read pairs. Its output is also written to `/proj/bgvincentlab/users/dbortone/workflows_dev/test_runs/mixcr4_umi_host_test/<UTC time>.log`, which this agent can read.
* **Block 2, the cut and freeze:** 3 to 5 minutes. Run it only after block 1 says `UMI correction: folded` for both cases.
* **Stop on, in block 1:**
  * `STOP:` from the preflight: a licence or directory mode, or a dirty repository;
  * The preflight's licence checks test the group and other bits only, since 2026-10-26: a file or directory that grants group or other any access stops the run (`STOP: the licence file grants access to group or other`, or `directory`), and setgid, setuid and sticky bits are ignored. The first version compared the mode with the strings `600` and `700`, and stopped the user's first two runs (logs `20261026T212938Z.log` and `20261026T213429Z.log`) on the licence directory's mode `2700`, setgid inherited from `/proj`, which grants nothing to group or other. The modes line it prints is unchanged.
  * `licence file not readable inside the task` or `writable inside the task`: the read-only bind did not happen as written;
  * a MiXCR licence error in a task's `.command.err` (the path is in Nextflow's error message), with `reaches ... NO` above it: the compute nodes cannot reach the licence servers;
  * `UMI correction: NOT folded` or `other`, or a molecule count that differs from the design.
  In each case, send the log; do not cut.

### What the project's lock needs, once block 2 has run

* Version `v0.1.7`.
* Fork-point table: `projects/Hess_DH82_Neoantigen_2026/fork_point_lens-v1.9.2.tsv` (SHA-256 `3ce1009c...eca5a`), unchanged, committed in the RAFT assistant's repository at `3647ff14af71013de6e8426880332c69d675ae71`. The release's development-clone commits are in `clone_commits.tsv` beside the cut script, committed with this section.
* Host path `/proj/bgvincentlab/users/dbortone/agent_resources/workflows/versions/v0.1.7`.

## MiXCR 4.7.0 stopped on the unbound home; fixed in the development clone (2026-10-26)

Commissioned by the Meta-Agent's inbox item `2026-10-26_mixcr_4_7_0_crashes_creating_a_directory_under_the_unbound_h.md` (Bob), before other work. The user's host run `20261026T215238Z` passed the preflight, pulled the pinned image and started `mixcr4_align`, which stopped in MiLaboratories' licence code with `java.nio.file.FileSystemException: /nas: Read-only file system` (task `preset/work/e0/ee39487646c769862490e82445a13f`). Nothing was cut, launched or pushed, and the licence file was not read.

### Read this first

* **MiXCR 4.7.0 finds its home through the Java property `user.home`, and nothing else.** Java 17 (the image's Amazon Corretto 17) takes `user.home` from the passwd entry, not from `HOME`. Under `--no-home` that entry still names the user's home under `/nas`, which is not bound. Setting `HOME` alone would have passed a stand-in test and failed the next host run.
* **The fix: each of the four MiXCR 4 processes makes `.mixcr4_home` in its own work directory, exports `HOME` to it and passes `-Duser.home` to MiXCR.** The image's `mixcr` wrapper hands every `-D` option to Java. The directory belongs to one task, sits inside the run, and goes when the run's work directory is removed.
* **Commits move:** mixcr `05457f7` to `c3349e3`, immuno `f8ed52f` to `b22c3fa` (tests only). `clone_commits.tsv` and the recipe name the new commits. The licence bind, `MI_LICENSE_FILE` and the checks before MiXCR are unchanged; so are the 3.0.13 processes.
* **The host test loads its container runtime itself.** After sourcing the release environment, if `singularity` is not on PATH, it sources Lmod's init when `module` is not defined, runs `module load apptainer`, and stops before Nextflow with `STOP: no singularity command, and no module provided one; run: module load apptainer/1.5.0` if the command is still absent. It prints the runtime's path and version. The command the user runs is unchanged.

### How `user.home` was established

* **The image, read directly.** The `.img` file the run pulled (`imgs/benjaminvincentlab-mixcr@sha256-f4d4e5f5...daa2.img`) is a SIF with a gzip squashfs. With no container runtime here, a short squashfs reader (`scratch/sqfs_read.py`, a one-off inspection script, not a tested tool) extracted `/opt/mixcr/mixcr`, `/.singularity.d/env/*` and `/opt/mixcr/mixcr.jar` (SHA-256 `004fb12c4096bc5183955d870514af47b840b036a49e8634d9cda5e395ad7a08`).
* **The wrapper** passes any `-D*` or `-X*` argument to Java ahead of `-jar`; `JAVA_HOME` is `/usr/lib/jvm/java-17-amazon-corretto`.
* **The crashing class, `com.milaboratory.o.cG`,** names one property, `user.home`, and the strings `.mi` and `file-kv-safeguard` with `createDirectories`: it creates a directory under `<user.home>/.mi`. Its callers, `cJ` and `cJ$a`, are the licence classes, which also read `user.home` (a licence cache with lock files, and `.mi.license` there).
* **Every class in `com/milaboratory` and `io/repseq` whose constants name `user.home`:** `cG`, `cJ`, `cJ$a` (licence), `mixcr/cli/Main` (a `.mixcr` cache), `mixcr/cli/Util`, `mixcr/presets/Presets` and `mixcr/cli/CommandAlign$Cmd` (`.mixcr` preset and library search paths, read), `io/repseq/cli/Main`. No class names `HOME`, an `XDG_` variable or an `MI_` variable for a home directory; the `MI_` variables found are licence and logging switches (`MI_LICENSE_FILE`, `MI_LICENSE_DEBUG`, `MI_RESET_LICENSE_CACHE`, `MI_PROGRESS_PREFIX` and the like). `com/milaboratory/o/FU` reads the temporary directory from an environment variable or `java.io.tmpdir`, which Nextflow's task `TMPDIR`, or the container's `/tmp`, serves.
* **What this does not show:** the bytecode was read through constant pools, not run. That `-Duser.home` reaches the licence code is the reading above; the host run is the proof.

### Does anything else in the four processes assume a writable home

* **No, as far as the jar shows.** Every home path MiXCR 4.7.0 uses goes through `user.home`, which now names the task's directory: the licence's `.mi` and its cache, and the `.mixcr` cache, presets and libraries (the last two are search paths; the preset and the mouse library come from the jar). The wrapper writes nothing.
* **The MiXCR 3.0.13 processes were not examined for the same fault:** their image is not on disk here. They are unchanged, as the item asks.

### Tests run here

* `mixcr/tests/test_mixcr.py`: 4 passed, one new: all four MiXCR 4 command lines carry `-Duser.home` for `$PWD/.mixcr4_home`, and the 3.0.13 blocks name neither `user.home` nor `HOME`.
* `immuno/tests/test_mixcr4_umi_clonotypes.py`: 11 passed, two new. The stand-in `mixcr` now creates `<user.home>/.mi` first and takes `user.home` as Java 17 does: from `-Duser.home`, else from a read-only stand-in for the passwd home, never from `HOME`. Each step gets its own home inside its work directory and the passwd home stays empty; a copy of the module with the `-Duser.home` option removed (`HOME` alone) fails at align with `nas_home: Read-only file system`.
* `tests/test_mixcr4_umi_host_test.py`: 8 passed (with 5 subtests), three new: every one of the 8 MiXCR calls gets a distinct home under its task's `work/`; with `singularity` off PATH and a stand-in `module` supplied, the script loads `apptainer` and runs both cases through; with no runtime and no module system, as in this image, it stops with the `STOP:` line before Nextflow starts.
* `tests/test_create_dev_clone.py`: 59 passed after the `clone_commits.tsv` change.
* **Not run on the host:** block 1 of the recipe, the run that shows MiXCR starts.

## The host test folded nothing: MiXCR's rule, the Q40 test pair, and the rebuilt pair (2026-10-27)

Commissioned by the Meta-Agent's inbox item `2026-10-26_the_umi_correction_folded_nothing_on_the_synthetic_pair_and_.md` (Bob), before other work. The user's host run `20261026T232436Z` (started 7:24 pm Eastern on 2026-10-26) completed both cases. Its `refineTagsAndSort` report said `UMI directly corrected diversity: 0 (0%)`, and clonotype A had 4 molecules where 3 were built. Nothing was cut, launched or pushed, no module parameter changed, and the licence file was not read. The run directory was read through this session's binds.

### Read this first

* **The cause is the test pair, not the module.** MiXCR 4.7.0 folds a UMI into a neighbour one substitution away only when the neighbour's reads could be sequencing or background errors of it. For a one-read neighbour that needs parent reads x (error probability of the neighbour's base + 0.001) >= 0.0454. The first pair had every base at Q40 and the error read off a 5-read molecule: 5 x (0.0001 + 0.001) = 0.0055, about an eighth of the threshold. MiXCR did what its settings say.
* **The rule explains this run exactly:** the 9 UMIs and 36 records, 9 of 9 cores (every UMI base at Q40, above `minQuality` 12), and 0 corrected. The other 8 UMIs are 5 or more substitutions from each other, beyond the search depth, so nothing else could fold.
* **The rebuilt pair tests both sides of the rule.** Clonotype A's error base is now Q15, so the rule folds it: 5 x (0.0316 + 0.001) = 0.163. Clonotype B gains a Q40 error read off its 6-read molecule, which the rule keeps: 6 x 0.0011 = 0.0066. The mixcr commit moves from `c3349e3` to `a2880fd` (test data only).
* **`preset` and `skip9` gave the same numbers in every line,** refine report and table alike. This is an observation on a synthetic pair whose read 1 carries no tag, not the project's test.

### The rule, read from the jar

The corrector is the obfuscated class `com.milaboratory.o.gn` in `/opt/mixcr/mixcr.jar` of the pinned image. It was read with a short bytecode disassembler, `scratch/jdis.py` (a one-off inspection script, not a tested tool), because the image has no Java. The preset's settings: `correctionPower` 0.001, `backgroundSubstitutionRate` 0.001, `backgroundIndelRate` 1e-5, `minQuality` 12, at most 2 substitutions, 2 indels, 3 errors in total.

* **Cores.** A UMI whose lowest base quality is at least `minQuality` is a core. The report's "core diversity" counts them.
* **Order.** Cores are taken in ascending read count. Each one searches the UMIs already placed (smaller ones, and the UMIs below `minQuality`) for neighbours with no more reads than itself.
* **Search depth.** A core of c reads searches k substitutions only if c x 0.0641^k >= 0.0454. The rate 0.0641 is the background plus the error of a Q12 base. A core of 1 to 11 reads therefore searches one substitution, one indel and one error in total.
* **The fold test.** For each neighbour, lambda = c x the product over its differences of (error probability of the neighbour's mean quality at that base + background rate). It is folded if lambda >= 0.0454 and P(Poisson(lambda) <= the neighbour's reads) < 1 - `correctionPower`.
* **The threshold 0.0454** is the lambda at which P(Poisson(lambda) <= 1) = 0.999, found by MiXCR's own Brent solve.
* **What a fold needs:**

| one-read variant, error base at | parent reads needed |
|---|---|
| Q40 | 42 |
| Q30 | 23 |
| Q20 | 5 |

A two-read variant at Q40 needs a parent of 174 reads.

* **What this reading does not cover:** the preset's `postFilter`, an Otsu threshold on reads per molecule applied after correction. On this pair it removed nothing (clonotype A kept its one-read UMI). It was not read in the code.

### What it means for molecule counts on real data

These follow from the rule with the project's settings, not from a run on a real library.

* **Errors from sequencing are mostly folded.** They tend to sit on low-quality bases, and a one-read error at Q20 or below folds into a parent of 5 or more reads.
* **High-quality UMI errors off shallow molecules are not.** A one-read variant at Q30 or Q40 stays a separate molecule unless its parent has 23 or 42 reads. PCR errors in the UMI are of this kind, and so are sequencing errors that are called confidently.
* **So molecule counts are inflated by such errors, most for clonotypes whose molecules have few reads.** How much depends on the library's reads per molecule and its quality profile. A real library's refine report shows it: mean records per tag, and directly corrected diversity. Whether the Otsu post-filter removes these one-read UMIs on a real library was not established here.
* **The parameters that would change this, not changed.** A lower `correctionPower` lowers the threshold: at 0.0001, lambda >= 0.0142. A higher `backgroundSubstitutionRate` raises lambda for every base: at 0.01, a 5-read parent folds a one-read Q40 variant. Either change also folds more pairs of genuinely distinct molecules whose UMIs are one substitution apart. Which to use is the user's decision.

### What changed

* **`tools/make_takara_umi_pair.py`:** builds the pair with error reads on clonotypes A (UMI base 7 at Q15) and B (UMI base 7 at Q40), every other base Q40. `mixcr_folds` implements the rule above. It writes `expected_counts.tsv` with the columns `molecules`, `umis`, `error_read`, `error_parent_reads`, `error_quality` and `mixcr_molecules`, the last being what the rule predicts.
* **`tools/mixcr4_umi_check.py`:** compares the table with `mixcr_molecules`. For each clonotype with an error read it prints `folded`, `not folded` or `other`, the prediction, and `as predicted` or `NOT AS PREDICTED`.
* **The development clone, `modules/tools/mixcr` at `a2880fd8c69f53767fae0586b67b47c1d7b5edd1`** (branch `canine-lens-v1.9.2`, on top of `c3349e3`, not pushed): the three files of `tests/data/takara_umi_pair/` and its README. No module code changed.
* **`clone_commits.tsv` and the recipe** name `a2880fd`. The recipe's block 1 lists the new expected lines.

### Tests run here

* `tests/test_make_takara_umi_pair.py`: 17 passed, six of them new. They pin the rule's threshold, the host run's Q40 case, the Q20 and Q15 folds, the 42-read and 174-read depths, and that only clonotype A's error base is below Q40.
* `tests/test_mixcr4_umi_check.py`: 6 passed, one new and three rewritten for the new columns: an unfolded Q15 error and a folded Q40 error each print `NOT AS PREDICTED`.
* `tests/test_mixcr4_umi_host_test.py`: 8 passed against the real development clone at `a2880fd`, with stand-ins for `srun`, `singularity` and `mixcr`.
* `tests/test_create_dev_clone.py`: 59 passed after the `clone_commits.tsv` change.
* **Not run anywhere:** MiXCR on the rebuilt pair. Block 1 of the recipe is that run.

## The host test passed and v0.1.7 is frozen (2026-10-27)

* **The user's run `20261027T005547Z` (8:55 pm Eastern on 2026-10-26) completed both cases,** each `succeededCount=4; failedCount=0`, MiXCR `Version: 4.7.0`. Table header as before. readCount and molecule count: A 13 and 3, B 9 and 3, C 7 and 1, D absent. Clonotype A's quality-15 error UMI was folded and clonotype B's quality-40 one kept, both as the rule above predicts. `preset` and `skip9` again gave identical numbers. The recipe's expected `[SUCCESS] completed=4 failed=0 cached=0` line is not in the log; each `.nextflow.log` carries the same fact.
* **The user cut v0.1.7 (about 6:43 am Eastern on 2026-10-27) and froze it.** Checked here: no `INCOMPLETE`, 8 of 99 repositories from the development clone, mixcr `a2880fd`, immuno `b22c3fa`, lenstools `f985d58`, and no file or directory writable. The commissioning item is closed in `meta_comms/inbox/done/`, and the outbox item `2026-10-27_v0_1_7_cut_and_frozen_mixcr_4_7_0_with_umi_correction_ready_to_pin.md` gives the Meta-Agent the three lock values. The Dotti lock names no workflows release yet.

## The read 1 skip on real reads (2026-10-27)

Asked by the user: explain the skip and compare it on one library, on a subset of reads.

### Read this first

* **The real read 1 has 9 bases before the TRBC primer, as the commissioning item gave; the preset skips 5.** Measured on 200,000 read pairs of Xu_01: the primer starts at base 10 in 98.53% of reads, one base early or late in 0.26% each, not found in 0.94%; the two bases before it are `TT` in 98.9%. The length is fixed; only the content of the first 7 bases varies.
* **Read 2 matches the preset's UMI layout:** `GTACGGG` follows a 12-base UMI in 96.5%. The preset skips 10 bases after the UMI where the linker is 7 (`GTAC`, `GGG`), so it also drops the first 3 transcript bases of read 2, at the 5' end, in both cases.
* **Why the user never set a skip with MiXCR 3:** the old pipeline gave MiXCR whole reads and counted reads, with no tag pattern; non-template bases at a read's end were left unaligned. A tag pattern has to describe every read from its first base.
* **Expected effect of the preset's 5-base skip, inferred, not measured:** 4 non-template bases stay at the constant-region end of read 1, away from CDR3, where an aligner normally leaves them unaligned; slightly lower alignment scores and perhaps a few reads failing alignment. Why MiXCR's preset uses 5 was not checked.

### What was built

* **The input:** every 10th pair of Xu_01, 200,000 pairs, in `/proj/bgvincentlab/users/dbortone/workflows_dev/test_runs/mixcr4_skip_compare/input/`, with a README giving the source checksums (checked against `sources.yaml`), the subset's checksums, the command that makes it again, and the read layout above. Made by `tools/subset_fastq_pair.py`.
* **`tools/mixcr4_skip_compare.sh`:** the synthetic host test's steps, run from the frozen v0.1.7's modules and environment rather than the development clone, on the subset, with the input checksums checked first; tasks capped at 4 cores, 16 GB, 2 hours; the image cache of the synthetic test reused.
* **`tools/mixcr4_skip_compare.py`:** prints, per case, reads, tag pattern matches, aligned reads and the reasons for the rest, where MiXCR started read 1, UMI correction and table totals; then clonotypes (CDR3 nucleotides, best V, best J) shared and unshared, molecule-count differences, and the ten largest with both counts.
* **The recipe:** `/project/workspace/pipeline/mixcr4_skip_compare_Xu_01_subset_v0.1.7.md`.

### Tests run here

* `tests/test_subset_fastq_pair.py`: 6 passed, under the image's Python and the release's 3.9.25.
* `tests/test_mixcr4_skip_compare.py`: 6 passed, under both, on MiXCR 4.7.0's own reports from the synthetic host run (copied into `tests/data/mixcr4_skip_compare/`).
* `tests/test_mixcr4_skip_compare_host.py`: 5 passed, against the real frozen v0.1.7, with stand-ins for `singularity` and `mixcr` and the core cap lowered to this image's 2.
* **Not run on the host (RAF-AM01):** the recipe. Run time on real 2 x 301 reads is not known; MiXCR 4.7.0 has run here only on 37 synthetic pairs.

### The first comparison run stopped on a lost Slurm job (2026-10-27)

* **Run `20261027T114345Z` stopped in `preset`'s assemble step; `skip9` never ran.** Nextflow reported "terminated for an unknown reason" at 7:55:53 am Eastern. From about 7:51 am Slurm's queue listing was empty, and after its default 270 s wait for the exit file (`executor.exitReadTimeout`) Nextflow failed the task. The task was still running: `sacct` (run by the user) gives job 6876286 `COMPLETED`, 7:48:32 to 7:56:11 am, exit `0:0`, MaxRSS 11,222,572 KB; the work directory's `.exitcode` is `0`. A scheduler fault, not MiXCR, the module or the input.
* **Changed:** the script's Nextflow configuration sets `executor.exitReadTimeout = '30 min'`, and each task's time cap is 8 hours, an overshoot the user asked for (assemble took 7.5 minutes). The host script's tests pass (5) with both checked.
* **Read from `preset`'s three finished steps (not a skip result):** 200,000 reads, 56.81% aligned, 40.46% "no hits", 39.49% overlapped and not aligned; UMI diversity 86,332 in, 80,046 out, 772 directly corrected, 1.32 records per UMI; 34,901 clonotypes from 86,486 reads, 99.99% TRB. Times: align 1.31 min, refine 20 s, assemble 7.53 min.
* **The subset does not represent UMI correction.** Taking every 10th pair keeps about a tenth of each molecule's reads, and the fold rule depends on the parent's reads, so the full library will fold more. The subset answers the skip question for alignment and clonotype identity only.

### A third case: Trim Galore before MiXCR (2026-10-27)

* **No adapter trimming is in the MiXCR 4 route.** `procd_fqs_to_mixcr4_umi_clonotypes` starts at align and was given the raw subset; MiXCR's "trimmed" report lines are its quality trimming. The MiXCR 3 route has `raw_fqs_to_mixcr_clonotypes` (Trim Galore, then MiXCR); the MiXCR 4 workflow has no such version.
* **About 25% of the subset's reads contain the Illumina adapter** (`AGATCGGAAGAGC`), in read 1 and read 2 alike: starting within 50 bases in 1.2%, at 50 to 149 in 8.2%, 150 to 249 in 13.0%, 250 to 288 in 2.3%.
* **Trim Galore trims 3' ends only unless given `--clip_R1` or `--clip_R2`,** so it leaves read 2's UMI and read 1's skipped bases in place.
* **The script now runs `skip9_trimmed`:** the release's `trim_galore` process with `--paired` (adapter auto-detected, quality 20, length 20, no 5' clipping), then MiXCR as `skip9`. It prints Trim Galore's adapter and removal lines, and compares `skip9` with `skip9_trimmed` after `preset` with `skip9`. Test only; using trimming in a project run needs a raw-reads MiXCR 4 workflow, a module change that needs a commissioning item.
* **Tests:** `tests/test_mixcr4_skip_compare_host.py`, 6 passed, one new: Trim Galore runs once, in that case only, with `--paired` and no clipping, and MiXCR aligns its output with the 9-base pattern.
* **MiXCR's intermediate files are kept for the user's own MiXCR runs (asked 2026-10-27).** After each case the script copies the alignments (`.vdjca`), the UMI-corrected alignments (`.refined.vdjca`) and the clones (`.clns`) from the work directory into the case's `mixcr4/` folder beside the table. On the first run's preset case they were 28 MB, 22 MB and 6 MB. The module itself publishes only the table and reports; keeping these in a project run would be a module change, needing a commissioning item. Test: 7 passed, one new, which checks all three files are real copies (not links) in each case's folder.

### Read exports, FastQC and MultiQC in the comparison (2026-10-27)

* **Asked by the user: reads as FASTQ for MultiQC.** MultiQC has no MiXCR module (its `main` module list on GitHub, read 2026-10-27, has `fastqc`, `cutadapt`, `fastp`, `trimmomatic`, `umitools`), so the reads go through FastQC first.
* **MiXCR 4.7.0's routes, from its help texts at tag `v4.7.0`:** `exportReads input.vdjca R1 R2` ("Export original reads from vdjca file"; a `.vdjca` holds aligned reads only unless `align --write-all`); `align --not-aligned-R1/R2` and `--not-parsed-R1/R2`; `exportReadsForClones`, which needs `assemble --write-alignments`. Whether `exportReads` writes the UMI and skipped bases was not checked.
* **The script now, per case:** passes `--not-aligned-R1/R2 <case>.not_aligned_R*.fastq.gz` to align through the module's free-text `align_parameters`; runs `mixcr exportReads` on the kept `.vdjca` in a 2-core, 8 GB `srun` job in the module's pinned image, the licence bound read-only with `MI_LICENSE_FILE`; copies all four FASTQ files beside the table. **After the cases:** FastQC on the input subset and those 12 files (14), in the release's Trim Galore image, whose bioconda environment carries FastQC (expected, not checked); Trim Galore's trimming reports copied in; MultiQC 1.35 (`quay.io/biocontainers/multiqc@sha256:ceace1ca5329886d92600c225d34a523020c163b1599403e44c8d895d2dfb2a2`, digest read from quay.io's API) over `qc/`, pulled once into the image cache.
* **Modules in RAFT's GitLab group not in v0.1.7:** `fastqc`, `multiqc` (branches `versaraft`, `lens-v2.0.0-dev`, no `lens-v1.9.2`) and `umi-tools`. Trimmers in v0.1.7: `trim_galore` (0.6.10), `fastp` (0.24.0), `trimmomatic` (0.39); `bbmap` wraps alignment only.
* **Fixed on the way:** the loop that prints kept files ended in `[ -f ] && echo`, which returns failure when the last file is absent; it is an `if` now.
* **Tests:** `tests/test_mixcr4_skip_compare_host.py`, 8 passed, one new, with stand-ins for `srun`, `fastqc` and `multiqc`: every case gets its four FASTQ files and FastQC reports, three `exportReads` calls with the licence bound read-only, 14 FastQC reports, one MultiQC pull by digest and its report.

### The skip result, from run `20261027T122046Z` (2026-10-27)

* **That run (started 8:20 am Eastern) finished `preset` and `skip9` and stopped during `skip9_trimmed`'s align;** the user's next run, `20261027T125335Z`, started at 8:53 am. It predates the read exports, so it kept no `.vdjca` or FASTQ.
* **`tools/mixcr4_skip_compare.py` stopped on it:** MiXCR split the table by chain, `clones_TRB.tsv` and `clones_TRA.tsv` (2 TRA clonotypes), and the tool expected one table. It now reads every chain's table and gives the clonotypes per chain; 7 tests pass, one new, under both Pythons. Fixed before the running script reaches the comparison, which calls the tool by path at that point.
* **The 9-base skip changed almost nothing on these 200,000 pairs:**

| | preset (skip 5) | skip9 |
|---|---|---|
| aligned | 113,626 (56.81%) | 113,661 (56.83%) |
| no hits | 80,914 (40.46%) | 80,903 (40.45%) |
| UMIs in, out, directly corrected | 86,332, 80,046, 772 | 86,349, 80,066, 774 |
| clonotypes (CDR3 nucleotides, V, J) | 31,580 | 31,585 |
| molecules in table | 62,452 | 62,477 |

* Shared clonotypes 31,575; 5 only in `preset` (5 molecules), 10 only in `skip9` (13 molecules); 19 shared clonotypes differ in molecule count, by at most 2 (CASSSGVVEQYF, TRBV4, TRBJ2-7: 73 and 75). The ten largest clonotypes agree to within 1 molecule. Which skip the project uses is the user's and the analysis agent's to decide.

### Run `20261027T125335Z` stopped at the first read export (2026-10-27)

* **`preset` finished at 9:05:58 am Eastern; `mixcr exportReads` then stopped** with "VDJCA file doesn't contain original reads (perform align action with -g / --save-reads option)." A `.vdjca` holds the original reads only when align is told to keep them.
* **The option, read from the pinned jar (`scratch/mixcr470_jar/mixcr.jar`):** `--save-reads` is a hidden option of `align` (`CommandAlign$CmdBase` names it with `hidden`), absent from 4.7.0's help text; it sets the aligner's `saveOriginalReads`, `false` in `parameters/vdjcaligner_parameters.json`. It stores reads and changes no alignment.
* **Fixed:** the script passes `--save-reads` first in `align_parameters`. The stand-in `mixcr` now refuses `exportReads` on a `.vdjca` aligned without it, as MiXCR does; 8 tests pass, the export test checking the option in every case.

### Run `20261027T132600Z` finished all three cases, the exports, FastQC and MultiQC (2026-10-27)

* **Started 9:26 am Eastern, finished by 10:46 am.** Cases took 12, 11 and 14 minutes from start to finish, queue included. FastQC on 14 files, MultiQC report at `20261027T132600Z/qc/multiqc/multiqc_report.html`. Kept per case: `.vdjca` (61 to 62 MB with `--save-reads`), `.refined.vdjca` (49 to 50 MB), `.clns` (6.7 to 6.8 MB), aligned FASTQ (5.6 to 6.1 MB per read), not-aligned FASTQ (3.9 to 5.6 MB per read).
* **`preset` against `skip9`:** the same numbers as run `20261027T122046Z`, to the read.
* **Trim Galore:** adapter found in 54.3% of read 1s and 58.8% of read 2s (cutadapt's count, which includes a 1-base match at a read's end, so it exceeds the 25% found with 13 adapter bases); 1.0% and 1.3% of bases quality-trimmed; 1,204 pairs (0.60%) removed under 20 bases.
* **`skip9` against `skip9_trimmed`:**

| | skip9 | skip9_trimmed |
|---|---|---|
| read pairs into MiXCR | 200,000 | 198,796 |
| tag pattern matched | 200,000 | 198,324 (472 too short for the pattern after trimming, `NoBarcode`) |
| aligned | 113,661 (56.83%) | 113,992 (57.34%) |
| no hits | 80,903 (40.45%) | 79,022 (39.75%) |
| clonotypes | 31,585 | 31,542 |
| molecules in table | 62,477 | 62,401 |

* Shared clonotypes 31,521; 64 only in `skip9` (73 molecules), 21 only in `skip9_trimmed` (22 molecules); 43 shared clonotypes differ, the largest by 3 molecules (CASSQDRSSGNTLYF, TRBV5, TRBJ1-3: 7 and 4). The ten largest agree to within 1. Whether to trim is the user's and the analysis agent's decision.

### The user's choice: read 1 skip 9, no trimming (2026-10-27)

* **Decided by the user on 2026-10-27,** after run `20261027T132600Z`: the tag pattern `^N{9}(R1:*) \ ^(UMI:N{12})N{10}(R2:*)`, passed as the workflow's `tag_pattern` parameter, and no Trim Galore. Reason given in the RAFT assistant's recommendation: the 9-base skip matches the measured read layout; trimming gained about 0.5% aligned reads and would need a raw-reads MiXCR 4 workflow, a module change and a new release. Both are existing v0.1.7 parameters, so no module change follows from this choice.
* Sent to the Meta-Agent in the outbox item `2026-10-27_dotti_skip_and_trimming_compared_user_chose_skip_9_without_trimming.md`.
* **The user's choice on read QC (2026-10-27): inside the workflow,** so that its outputs are part of the run's provenance record. That is a module change, requested from the Meta-Agent in the outbox item `2026-10-27_dotti_request_commission_mixcr_4_read_exports_in_the_module.md`: publish the `.vdjca` (aligned with `--save-reads`) and the not-aligned reads, and add a `mixcr4_export_reads` process. FastQC and MultiQC go in as well, by the user's answer of the same day, behind a parameter that is off by default, as the exports are; the group's `fastqc` and `multiqc` modules then have to be in the release (from a branch outside the fork-point table), since Nextflow resolves includes at compile time. Nothing written until a commissioning item arrives.
* **Open at the end of the session (2026-10-27):** the user clarified that "optional" meant the aligned-FASTQ export, and that tools should be as atomic as possible. Proposed, not yet confirmed: an optional `--save-reads` and not-aligned switch on `mixcr4_align` (off by default) that publishes the `.vdjca`; a standalone `mixcr4_export_reads` process the MiXCR 4 workflow does not call; FastQC and MultiQC as separate project steps, not included by the MiXCR module. The outbox commission request still describes the earlier bundled version and is to be rewritten once the user confirms. How `raft add-step` chains atomic steps is untested: it writes a call's arguments from the step's `// require:` block (`raft/src/raft/modules.py`, `get_process_str`, `get_workflow_str`), so chaining depends on those blocks naming the upstream output. Today's tools, tests and document changes are not committed.

## MiXCR 4 read exports and read QC, written for v0.1.8 (2026-10-27)

Commissioned by the Meta-Agent's inbox item `2026-10-27_commissioned_publish_mixcr_4_s_alignments_export_the_aligned.md`, before other work, in the shape the user chose the same day: atomic processes, composed by the module workflow `procd_fqs_to_mixcr4_umi_clonotypes` behind two switches off by default. Nothing was cut, launched or pushed; the licence file was not read.

### Read this first

* **Written and tested with stand-ins; not yet run on the host.** The recipe is `/project/workspace/pipeline/mixcr4_read_qc_host_test_and_cut_v0.1.8.md`: block 1, the host test; block 2, the cut and freeze of v0.1.8.
* **v0.1.7's MiXCR 4 workflow could not be assembled by RAFT.** It listed ten items under `// require:` and took one input; `raft add-step` writes the call from the require block (`raft/src/raft/modules.py`, `get_workflow_str`), so a RAFT project would have called it with ten arguments and failed to compile. Every other subworkflow takes one input per require line. Fixed here; the production run needs v0.1.8, not v0.1.7.
* **Upstream `fastqc` broke every workflow of a module that includes it,** under Nextflow 26.04: its `publishDir` was a plain string naming the task's inputs, evaluated at include time ("No such variable: dataset"). Found by the tests, fixed with the closure form the release's other modules use.
* **A RAFT project's call still holds the placeholder `FQS`,** which `add-step` writes and nothing in RAFT fills for a custom project (RAFT replaces `MANIFEST` only in its off-the-shelf workflows). How the seven libraries reach the workflow in the production run is open; it is for the production commission.
* **Disk, estimated:** about 9.8 GB published for the seven libraries (the `.vdjca` with `--save-reads` and both read pairs, about 84 MB per 200,000 pairs, scaled by read counts taken as proportional to FASTQ size, 23.8 M pairs), and about 5.8 GB more of refined `.vdjca` in work directories until they are cleaned.

### What changed, in the development clone

* **`modules/tools/mixcr` at `bda46742259dfaf4c34a41079764b88bf5f701cf`:** `mixcr4_align` takes `export_reads`; when true it passes `--save-reads` and `--not-aligned-R1/R2`, emits the not-aligned pair (`not_aligned_fqs`, optional) and publishes the `.vdjca` and the pair by copy through a `saveAs` closure that publishes nothing when the switch is off (publishDir's `enabled` is evaluated before a task's inputs exist). New process `mixcr4_export_reads` (`exportReads` to `<prefix>.aligned_R1/R2.fastq.gz`, published; label `mixcr_export_reads`, 2 cores, 8 GB plus 4 GB a retry, 24 hours).
* **`modules/subworkflows/immuno` at `708c97e27b6c0fb616b820c30292f19f56c02abb`:** the workflow takes all fourteen require items as inputs; new inputs `export_reads`, `read_qc` (implies the exports), `fastqc_parameters`, `multiqc_parameters`; `fastqc` included twice (`fastqc_mixcr4_aligned`, `fastqc_mixcr4_not_aligned`), `multiqc` once (`multiqc_mixcr4`) over every run's FastQC zips; new emits `aligned_fqs`, `not_aligned_fqs`, `fastqc_zips`, `multiqc_report`.
* **`modules/tools/fastqc`, cloned from `versaraft` at `d78563122eaa33af36f159ab9a9efa60b044bc4e`, now `834af72e085fb19e680d12864d5612020bb783ac`:** FastQC 0.12.1 by digest (`quay.io/biocontainers/fastqc@sha256:e194048df39c3145d9b4e0a14f4da20b59d59250465b6f2a9cb698445fd45900`, read from quay.io; 0.13.0, of 2026-10-04, passed over as new), the lab's retry closures with a time limit, `// require:` spelled as RAFT reads it, `publishDir` as a closure.
* **`modules/tools/multiqc`, from `versaraft` at `a8dd763ba713ea479b3ae917c45e56041e8a5fdf`, now `b1930a3c44ef0f56e980b54e0b11a60953862f00`:** MultiQC 1.35 by digest (`sha256:ceace1ca5329886d92600c225d34a523020c163b1599403e44c8d895d2dfb2a2`), the retry closures, and its parameter's name (`multiqc_parameterss`).
* **Why `versaraft`:** neither repository has a `lens-v1.9.2` branch or tag; `versaraft` and `lens-v2.0.0-dev` are at the same commit, the newest on any branch except the unmerged `dev_nww`. Their clone and record are in the development clone's `README.md`, section "Added after creation".

### The cut script and the release tables

* **`create_dev_clone.sh` takes repositories beside the fork-point table** from `added_repositories.tsv` (`repository`, `upstream_branch`, `upstream_commit`, `release_branch`, `why`), each also named in `clone_commits.tsv`. Before anything is created it refuses one the table already names, one not in `clone_commits.tsv`, an upstream commit not on the clone's `origin/<upstream_branch>`, and a clone commit not descending from it. Such a repository gets the release branch (`lens-v1.9.2`) at its clone commit, as a table repository from the clone does, and the record has a section for them. Without the file, nothing changes.
* **`clone_commits.tsv` for v0.1.8:** mixcr and immuno at the commits above, fastqc and multiqc added; 10 repositories from the clone. `added_repositories.tsv` names fastqc and multiqc. The release holds 101 repositories; `.raft.cfg`'s modules directory then holds 97 modules (RAF-U14).

### Tests run here

* In the clone: `immuno/tests/test_mixcr4_umi_clonotypes.py`, 17 passed (six new), with real Nextflow 26.04.6 and stand-ins for `singularity`, `mixcr`, `fastqc` and `multiqc`; one of them compares the call with RAFT's own `get_workflow_str` from v0.1.7's environment. `test_immuno.py` and `test_canine_agretopicity.py` unchanged: 31 passed, 3 skipped. `mixcr/tests/test_mixcr.py`: 5 passed (one new).
* In this repository: `tests/test_create_dev_clone.py`, 67 passed (eight new); `tests/test_mixcr4_read_qc_check.py`, 6 passed under the image's Python and the release's 3.9.25; `tests/test_mixcr4_read_qc_host_test.py`, 6 passed, against the real clone and release.
* **Not run on the host (RAF-AM01):** either block of the recipe. Not tested: FastQC on an empty not-aligned file, which no real library is expected to give.

### The read QC host test passed (2026-10-27)

* **Run `20261027T163631Z` (12:36 to 12:52 pm Eastern) printed every line block 1 lists.** RAFT's `get_workflow_str` wrote the 14-argument call and it compiled and ran on Slurm.
* **`synthetic_off`:** the four MiXCR steps only; UMI correction as in v0.1.7 (directly corrected diversity 1; A folded, B kept, both as predicted; D absent); nothing published beyond the table and reports, no QC directory.
* **`subset_qc`:** eight processes; align report 200,000 reads, 113,661 aligned, the same as the skip comparison's `skip9`; exported aligned pair 113,661 records each and not-aligned pair 86,339 each, matching the report; `.vdjca` published; four FastQC reports and the MultiQC report; tables TRB 33,586 rows and TRA 2, as in the skip comparison. The FastQC and MultiQC images were pulled by digest.
* Next: block 2, the cut and freeze of v0.1.8, the user's.
* **v0.1.8 cut and frozen (2026-10-27),** by the user: 101 repositories, 10 from the clone, each changed module at its tested commit on `lens-v1.9.2`, nothing writable. Commission closed in `meta_comms/inbox/done/`; lock values sent in the outbox item `2026-10-27_v0_1_8_cut_and_frozen_with_mixcr_4_read_qc_ready_to_pin.md`.

## The manifest entry, and what still connects it (2026-10-27)

* **Commissioned** by the Meta-Agent's item `2026-10-27_the_libraries_reach_the_workflow_through_a_manifest_add_mani.md`: `manifest_to_mixcr4_umi_clonotypes`, written at immuno `d92cff1315a6a605880a3005fd280f5ff21429bd`. It takes parsed manifest rows through `manifest_to_raw_fqs` (`get_fastqs` on `params.fq_dir`, where `prepare_fastqs` writes `<File_Prefix>_1/_2.fastq.gz`) and passes the thirteen settings to `procd_fqs_to_mixcr4_umi_clonotypes`; no trimming. Tests: 21 passed (four new), 31 passed and 3 skipped in the other suites.
* **Found: RAFT connects steps only in a workflow-backed build.** `add-step` leaves `MANIFEST` in the parser's call and the entry's; RAFT 1.5.2 fills them (`ots.py`) from the manifest under `params.metadata_dir` and from the workflow configuration's `find_and_replace` table, as `lens.human.fastqs.json` does for `manifest_to_lens`. Raised with the Meta-Agent in the outbox item `2026-10-27_a_manifest_entry_does_not_wire_a_raft_project_without_a_workflow_config.md`. No host test and no cut until it is decided.
* **Resolved the same day:** the entry was reshaped to take the manifest's path as a parameter (immuno `7f8056de1e03bff211cc822c082111d303f942ea`), and v0.1.9 was cut and frozen with it. Outbox items `2026-10-27_manifest_entry_reshaped_no_workflow_config_needed_v0_1_9_next.md` and `2026-10-27_v0_1_9_cut_and_frozen_manifest_entry_ready_to_pin.md`.

## The production run on v0.1.9 (2026-10-27)

Asked by the user ("get the real raft run going"), with the settings the Meta-Agent's commission of 2026-10-27 lists for it. Nothing was launched; the recipe is `/project/workspace/pipeline/dotti_mixcr4_trb_production_run_v0.1.9.md`.

### What the run is

* **A RAFT project built only with RAFT's commands (RAF-U13):** `raft setup` (its 13 prompts answered by the script: the dataset's `fastqs/` as RAFT's global FASTQ directory, the release's `modules/` as the module repository, RAF-U14), `init-project`, `load-module immuno -b lens-v1.9.2`, `add-step manifest_to_mixcr4_umi_clonotypes`, `update-parameters`, `load-metadata` (manifest copied), `update-mounts` (the dataset directory), then `raft run --profile longleaf`.
* **Where on the host:** RAFT root `/proj/bgvincentlab/users/dbortone/analyses/Dotti_B7H3CART_2026/raft/mixcr4_trb_01`, project `mixcr4_trb_01`, beside the project's `workspace/`, as the Hess run sits beside its own. Chosen here; nothing in the project named a place.
* **Inputs, in `projects/Dotti_B7H3CART_2026/` of this repository:**
    * `dotti_trb_libraries.tsv`: one row per library, built from the dataset's file names. `check_manifest` allows one `ar` sample per patient, so each library is its own `Patient_Name`: `Xu_01` to `Xu_06`, and `Xu_03_Hyb` for the hybrid library (the hyphen in the file name replaced, since `-` separates the parts of every output name). `Run_Name` `ar-<library>`, `Dataset` `dotti`, `Sequencing_Method` `RNA`, `Normal` `FALSE`, `Group` the library.
    * `mixcr4_trb.dotti.config`: the ten parameters, each copied from the commission: preset `takara-mouse-rna-tcr-umi-smarseq`, the tag pattern `^N{9}(R1:*) \ ^(UMI:N{12})N{10}(R2:*)`, productive clones only, the first commission's export fields, the licence path, `read_qc` true; `molecule_filter` `RNA`, tab separator, `include_all_samples` `TRUE`. Unset items keep `add-step`'s `''`.
    * `longleaf.profile.config`: the Hess profile plus `executor.exitReadTimeout = '30 min'`.
    * `dotti_fastqs.sha256`: the 14 FASTQs' SHA-256 from the project's delivered-file inventory (`A001`); one checked here against the dataset (Xu_01 R1, match).
* **`tools/dotti_mixcr4_trb_run.sh`:** preflight (release frozen and at its commits, inputs' checksums, licence modes, `raft test-dependencies`), the assembly with checks of what RAFT wrote, the run, `tools/dotti_mixcr4_trb_check.py` per library, `tools/capture_run_provenance.sh --outputs`. A finished assembly leaves `.assembled`; a later invocation resumes the run instead of rebuilding, and a partial assembly stops it.

### Tested here

* **The assembly, by hand in a scratch root, against the real v0.1.9:** the module clones are at the release's commits (immuno `7f8056d`, mixcr `bda4674`, fastqc `834af72`, multiqc `b1930a3`); the parameters land in `main.nf` verbatim; `mounts.config` gains the dataset directory. `raft run` hands Nextflow `-profile longleaf,raft_scaling` and `--global_fq_dir` from `.raft.cfg`.
* **The whole project run by the real Nextflow with stand-ins** for `singularity`, MiXCR, FastQC and MultiQC, executor local: `[SUCCESS] completed=59 failed=0`. All seven libraries went through align, refineTagsAndSort, assemble, exportClones, exportReads and two FastQC, plus one MultiQC; MiXCR received the preset, the tag pattern with one backslash, `--save-reads`, `--export-productive-clones-only` and the field list; only the licence file was bound, read-only. Images pulled by digest: MiXCR, FastQC, MultiQC; the utilities image `spvensko/cloud-sdk-ps:495.0.0-psfix` by tag, so its digest comes only from the provenance capture.
* **Not run on the host (RAF-AM01).** MiXCR 4.7.0 has run on the host only on the synthetic pair and the 200,000-pair subset; run time and memory on full libraries are not measured (the subset's assemble took 7.5 minutes and 11 GB).

### Open

* **The Dotti lock still pins v0.1.8** (checked 2026-10-27, 3:10 pm Eastern). v0.1.8 has no manifest entry, so this run needs v0.1.9; the values for the repin went to the Meta-Agent at 2:39 pm Eastern.

### The first launch, and a second that misreported (2026-10-27)

* **Launch `determined_church`, started 3:40 pm Eastern, ran through RAFT** (`raft run` built the Nextflow command; `.raft.cfg`, `main.nf` checks and module commits as expected in its log `20261027T193737Z.log`). At 4:40 pm Eastern: 6 of 7 libraries aligned, 1 assembled, 1 clonotype table exported, 47 Slurm jobs, no error. Still running.
* **A second invocation at 4:19 pm Eastern (`20261027T201926Z.log`) started nothing:** Nextflow refused it, `Unable to acquire lock on session`, because the first holds it. `raft run` still exited 0, so the script went on: the check found 0 of 7 libraries, the provenance capture wrote a record of that empty launch (`provenance/mixcr4_trb_01/jolly_thompson-20261027T202051Z/`, status `-`, no outputs), and the last line said `dotti production run finished`. That line was false.
* **Fixed in the script:** it reads the status of its own launch from Nextflow's `logs/.nextflow/history`; anything but `OK` is a `STOP:` (the lock case named as such), before the check and the capture; and the last line is printed only when the check says `as expected`. Tests: 11 passed, two new (a Nextflow run that fails in assemble; a second launch while the first waits in MiXCR, which stops while the first finishes as expected).
* **The `jolly_thompson` provenance directory describes a launch that ran nothing.** Left in place; it is not the run's record.

### The first launch ended without Xu_03 (2026-10-27, 6:29 pm Eastern)

* **Six of seven libraries are published and pass the check;** Xu_03 is not, and MultiQC did not run (it waits for every library). Log `20261027T193737Z.log`.
* **Xu_03's align was terminated four times by something outside Nextflow** (work directories `6e/82e6b6`, `0a/a53b18`, `37/edd83b`, `b0/238ffb`), each time "terminated for an unknown reason", exit status `-`, with no MiXCR error; the last reached 79% of alignment. Every attempt ran with the same 18 GB (`-Xmx15667m`): RAFT raises memory on a retry only after an exit code it lists (137 to 140, 247), and a job that vanishes gives none.
* **Xu_03 is the largest library** (about 6.6 M pairs, against about 3 M for the others), so a memory kill by Slurm is the leading candidate. Not confirmed: `sacct` on those four jobs decides it (state `OUT_OF_MEMORY` and MaxRSS near 18 GB, or something else).
* **The provenance record of this launch is misnamed:** `capture_run_provenance.sh` takes the run named last in Nextflow's history, which is the empty second launch, so `jolly_thompson-20261027T222812Z` holds this launch's outputs under the other launch's name and status. The capture is to be rerun once the run is complete, naming the right run.
* **Not memory (2026-10-27, `sacct` run by the user):** all four Xu_03 align jobs (6935066, 6937498, 6941808, 6947127) are `COMPLETED`, exit `0:0`, 38 to 41 minutes, MaxRSS 4.2 to 7.9 GB of 18 GB. Nextflow failed each while Slurm was still running it.
* **Cause, inferred from the timing:** "terminated for an unknown reason" is Nextflow's verdict when a job has left Slurm's queue listing and no exit file appears within `executor.exitReadTimeout`. The 30 minutes was in force (checked with `nextflow config` on the profile). Xu_03's align, about 40 minutes, is the one task longer than that wait once its job leaves the listing; every other task wrote its exit file in time. Why Slurm's listing drops running jobs was not established; the run's `.nextflow.log` would show the queue status Nextflow read.
* **Changed:** `longleaf.profile.config` sets `exitReadTimeout = '24 h'`, checked to resolve under the release's Nextflow. Rerunning the script resumes: the six finished libraries are reused from Nextflow's cache, Xu_03 runs from align, then MultiQC, the check and a provenance capture that names the new launch.
* **All time limits raised (the user, same evening: the limits were too tight and cost big delays).** `longleaf.profile.config` now sets `exitReadTimeout = '96 h'`, the longest any task may run under its modules' retry caps, and `singularity.pullTimeout = '12 h'`. The modules' own task caps (4 to 24 h on the first attempt, up to 96 h) were already generous and are unchanged. Both values checked with `nextflow config` under the release's Nextflow.
* **Diagnosis without a round trip:** on any failed launch or failed check, the script now copies the launch's `.nextflow.log` and `sacct` for every job since it started into `/proj/bgvincentlab/users/dbortone/workflows_dev/run_logs/dotti_mixcr4_trb/` as `<UTC time>.nextflow.log` and `<UTC time>.sacct.tsv`, which this agent can read. Applies from the next launch; the relaunch of 7:09 pm Eastern (`20261027T230901Z`) runs the version before it. Tests: the failing-launch case and the checker's three, passed.

### The production run is complete (2026-10-27, 8:14 pm Eastern)

* **Launch `evil_ritchie` (log `20261027T230901Z.log`), started 7:09 pm Eastern, status OK.** It resumed the first launch: the six finished libraries came from Nextflow's cache, and Xu_03 ran from align to export, then MultiQC. With the exit-file wait at 96 h, Xu_03's align passed the 30-minute point that had failed it four times.
* **Check: 7 of 7 libraries published, `production check: as expected`.** Xu_03: 8,834,162 reads, 1,844,861 aligned, both exported pairs matching the align report, 5,573 TRB clonotypes. The other six as in the first launch. MultiQC report at `outputs/qc/multiqc/multiqc_report.html`.
* **Provenance:** `provenance/mixcr4_trb_01/evil_ritchie-20261028T001915Z/` under the RAFT root, status OK, 28 modules, 4 images, 14 inputs and 167 outputs hashed. This is the run's record. The two earlier capture directories (`jolly_thompson-*`) name the empty second launch and are not.
* **Not readable here:** the RAFT root is not bound into this container, so the tables' SHA-256 are in that record's `outputs.tsv` and were not read by this agent.
