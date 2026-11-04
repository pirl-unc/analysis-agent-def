# Hess_DH82_Neoantigen_2026: the sample sheet and what it expects

`samples.tsv` is the RAFT manifest for the canine LENS run (SHA-256
`f4d114a20c549abc5e88ed199cb62aa1ffe7315344f6d67a9a9646f277442695`). Written
2026-10-06 by the RAFT assistant from the Hess project's `A013_clone_rnaseq_manifest`
(`clone_rnaseq_manifest.tsv`, SHA-256 `b5662a40…a8216922`). No run has read it.

## One patient per clone

Each clone is its own `Patient_Name`, because the two clones carry different alleles
(the Hess project's `ANALYSIS.md`).

| `Patient_Name` | `Run_Name` | `File_Prefix` | `Alleles` | Archive members |
| --- | --- | --- | --- | --- |
| `9-15` | `ar-9-15` | `9-15_S2_L001` | `DLA-88*508:01` | `NVS163A_Hess/9-15_S2_L001_R{1,2}_001.fastq.gz` |
| `PN62` | `ar-PN62` | `PN-62_S1_L001` | `DLA-88*034:01` | `NVS163A_Hess/PN-62_S1_L001_R{1,2}_001.fastq.gz` |

* **Two spellings of the second clone, kept apart on purpose.**
  * `Patient_Name` and `Run_Name` use the specification's spelling, `PN62`. The Hess
    project's candidate tables use it.
  * `File_Prefix` uses the archive's spelling, `PN-62`, because it has to match the
    FASTQ file names.
* **`Run_Name` takes the `ar-` prefix:** tumour (abnormal) RNA. There is no normal row:
  DH82 has no matched normal.
* **`File_Prefix` is the file name up to the read number.** It is common to both reads
  of a pair and to nothing else in the archive. How LENS turns a prefix into the R1 and
  R2 files is in module code the fork point does not let us read. That this prefix
  works is unverified. Read since (2026-10-17): it does; see "The four FASTQs, extracted and placed".
* **`Group` is `clone` on both rows.** It is there because `raft check-manifest` at
  `c200b75f` raises `UnboundLocalError` on any sheet without a `Group` column (run here
  on 2026-10-06 against RAFT's own function). The value has no hyphen because RAFT
  splits the column on `-`. With one sample per patient, the value pairs nothing.
* **`Alleles` holds the IPD-MHC names.** RAFT lists `Alleles` as an optional column. How
  the fork reads it in place of class I typing requires the fork (Q10). The spelling
  MHCflurry needs is what the allele check establishes.

## Where the sheet expects the FASTQ files

* **`${HESS_CLONE_FASTQ_DIR}` is the directory that directly holds the four
  `.fastq.gz` files** under their archive names, i.e. `<extraction root>/NVS163A_Hess`.
  * It becomes the run's FASTQ directory (`fq_dir`).
  * Its path must contain no spaces. RAFT puts it into a shell command unquoted.
* **Decided (user, 2026-10-07, D-145):**
  `HESS_CLONE_FASTQ_DIR=/proj/bgvincentlab/datasets/Hess_LINE1_2026/globus_downloads/rnaseq/NVS163A_Hess`.
  * The archive stays where it is and is extracted into the directory that holds it, so
    `NVS163A_Hess/` lands beside it.
  * The path has no space. Only the archive's own file name has spaces, and nothing reads
    the archive after extraction.
* **Extracted since; see "The four FASTQs, extracted and placed" below.** As first written: **not extracted yet (checked 2026-10-07).** `NVS163A_Hess/` does not exist. The archive
  is still the only clone RNA-seq file in the directory:
  `/proj/bgvincentlab/datasets/Hess_LINE1_2026/globus_downloads/rnaseq/9-15PN62 RNA-Seq raw data.tar`,
  SHA-256 `9c9f8878…44f57f55`. The user runs the extraction by hand.
* **After extraction, the four files' SHA-256 are recorded here by that path,** and they
  go into the run's provenance record. A member's name and size in the tar listing do not
  establish its content.

## Unverified until a workflows release exists

* Whether any LENS step splits `Patient_Name` on `-`. `9-15` has one. The human
  examples never do.
* Whether LENS accepts a patient with tumour RNA only, and no DNA, for the stages that
  remain.
* Whether `raft check-manifest` in the release behaves as it does at `c200b75f`.
  * Read 2026-10-07 at RAFT `v1.5.2` (`f006cdba`, the same code as PyPI 1.5.2): the
    `Group` fault is fixed there, but its `check-manifest` refuses this sheet's `Alleles`
    values. It accepts only six HLA-A/B/C alleles or two to three mouse H-2 alleles. See
    the project document, "The new upstream line, measured 2026-10-07".

## The WES files: one sample of the parental line, not in the sheet (read 2026-10-12)

The user gave the path on 2026-10-12. Read only, nothing copied or changed. `samples.tsv`
has no DNA row and gets none: the scope decision is the user's and is not made.

| Sample | Clone | `File_Prefix` it would take | Lane | Reads | Files |
| --- | --- | --- | --- | --- | --- |
| `VOR26040001_S5` | none named: the DH82 line | `VOR26040001_S5_L001` | `L001` only | 68,715,722 pairs, 2 × 101 | `VOR26040001_S5_L001_R{1,2}_001.fastq.gz` |

* **Where:** `/proj/bgvincentlab/datasets/Hess_DH82_Neoantigen_2026/wes/`, beside a
  `README.md` the user wrote (563 bytes, SHA-256 `03fd9faf…5bb84`). It says the files came
  from VetOmics through Globus on 2026-10-09.
* **The two files:**
  * R1: 3,935,253,106 bytes, SHA-256
    `1d76fcf4ea89c8ce91ca0cbe25bcc036567c6c95d4bfa7320e3cc0dd7c04e34e`.
  * R2: 4,006,712,337 bytes, SHA-256
    `c11513b491690214e218f5f63c74559ff3a57372206aba4ec044786ff234742b`.
* **One sample, one library, one lane.** Every read of both files, counted in full:
  * instrument `A00901` (a NovaSeq 6000 name), run 1472, flowcell `HFWM3DMX2`, lane 1;
  * one dual index, `GACTGACATA+ATGCGGCCAA`;
  * every read 101 bases; R1 and R2 have the same count.
* **This does not fit "two tumour clones".** Nothing names `9-15` or `PN62`.
  * The file name carries VetOmics' sample number, `VOR26040001`.
  * VetOmics' report (`20260925_docs/Canine CGP Analysis Report-VetOmics04262026.pdf`) is
    titled "on DH82 Histiocytic Sarcoma Cell Line".
  * The 2026-09-24 email says "We had WES repeated on DH82 by VetOmics".
  * So the reading the files support: one exome of the DH82 line, not of either clone.
    Whether VetOmics sequenced the parental line or one clone is not written anywhere I
    read; the Hess lab would know.
* **No normal.** No second sample, and nothing in the report or the email describes one.
* **No capture kit and no target BED** in the files, the `README.md`, the report or the
  spreadsheet (`DH82-Hess-total.xlsx`, both sheets; searched for kit, bait, capture,
  Agilent, Twist, IDT, SureSelect and exome).
  * Inference, not a kit: 443 small variants at a reported 6.1 mutations per Mb implies about
    73 Mb counted, which is exome-sized, not a small panel.
* **How it would reach a run, if the user chooses a DNA path:** read in place, the way the
  RNA FASTQs are, as an `ad-` row. Which patient that row belongs to is unanswered while the
  sample is not a clone.

## The four FASTQs, extracted and placed (2026-10-17)

* **Extracted in place,** in `/proj/bgvincentlab/datasets/Hess_LINE1_2026/globus_downloads/rnaseq/NVS163A_Hess/`, under their archive names. SHA-256 computed 2026-10-17 by the RAFT assistant from the read-only bind of that path, and kept in `clone_fastqs.sha256` beside this file:

  | File | Bytes | SHA-256 |
  | --- | --- | --- |
  | `9-15_S2_L001_R1_001.fastq.gz` | 4,152,141,766 | `f82829f4263c63ead21485a95bf3dee091b2c699121f9b45490fd25bbffd98d7` |
  | `9-15_S2_L001_R2_001.fastq.gz` | 4,247,661,853 | `bc173ec8dd914cda25f6c0f2be5959360b5228553852acbff5d17da7968f20a0` |
  | `PN-62_S1_L001_R1_001.fastq.gz` | 4,428,527,643 | `f82769e0b8184da84c4a9cce9f8e45601648be401499bb1d4702220f6da75a6d` |
  | `PN-62_S1_L001_R2_001.fastq.gz` | 4,544,559,062 | `53e34744084b63d0c2859c38c9222d6a7f65d30580d1af19a9b44a0110887c61` |

* **How LENS turns a prefix into the two files:** `prepare_fastqs` (`utilities.nf` at `lens-v1.9.2`) takes every file beginning with `File_Prefix`, reads `_R1_001` and `_R2_001` as read 1 and read 2, and links them as `Hess_DH82_Neoantigen_2026-<Patient_Name>-<Run_Name>_1.fastq.gz` and `_2` in the project's `inputs/fastqs/`. So the archive names work as they are.
* **Where they go for a run:** linked under the same names into the RAFT run directory's `inputs/fastqs/`, and bound into the containers by `raft update-mounts`. `HESS_CLONE_FASTQ_DIR` above is not a parameter any step reads; RAFT's own `fastqs` directory is.
* **The check before a run:** `tools/fastq_placement_check.py`, which applies the same rules to this sheet and names any mismatch. The recipe is in `docs/Hess_DH82_Neoantigen_2026.md`, "The first full run of `lens_01`".


## The supplied VCF and its patient table (2026-10-17)

* **Both clones read the Hess project's Picard lift of the candidate variants:** `picard_lifted.vcf` in the liftover comparison artifact (`A009`), the user's choice of 2026-10-17. 280 records on ROS_Cfam_1.0.
  * Host path: `/proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/workspace/artifacts/A009_picard_liftover_comparison/picard_lifted.vcf`.
  * SHA-256 `9140513a9b2395641e001c3d28453fa370325e5bd1a257e6b1fae2bb93d0a40d`, 174,154 bytes, kept in `supplied_vcf.sha256` beside this file.
* **The patient table is `supplied_som_vars.tsv` beside this file:** one row per `Patient_Name` of this sheet, `9-15` and `PN62`, both naming that path. `lens.canine.config` names the table as `params.lens$neos$supplied_som_vars`.
* **Read in place, as a Nextflow input,** not linked into the run directory. Why, the frozen copy recommended in its place, and the launch block: `docs/Hess_DH82_Neoantigen_2026.md`, "The supplied VCF is the Picard lift".
