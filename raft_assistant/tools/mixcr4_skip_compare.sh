#!/usr/bin/env bash
# Runs procd_fqs_to_mixcr4_umi_clonotypes (MiXCR 4.7.0 with UMI correction) from the frozen
# workflows release v0.1.7 three times on one real Dotti library, 200,000 read pairs of
# Xu_01: with the Takara preset's read 1 skip of 5 bases, with a skip of 9, and with a skip
# of 9 after Trim Galore's 3' adapter and quality trimming; and compares the first with
# the second and the second with the third. A test for choosing the skip, not a project run: its outputs are not
# project source data. Written for the user's request of 2026-10-27.
#
# Run on a Longleaf login node, as one command, from any directory:
#   bash /proj/bgvincentlab/users/dbortone/raft_assistant_agent/tools/mixcr4_skip_compare.sh
#
# What it does, in order:
#   1. Preflight: the licence file and its directory grant nothing to group or other (the
#      key is never read or printed); the input pair's SHA-256 match the ones recorded when
#      the subset was made; the release's mixcr and immuno commits are printed. The
#      release environment is sourced and the apptainer module loaded when `singularity` is
#      not on PATH; the script stops here, before Nextflow, if it is still absent.
#   Everything it prints is also written to OUT_ROOT/<UTC time>.log, where the RAFT
#   assistant can read it.
#   2. Builds a run directory under OUT_ROOT/<UTC time>/ with links to every module of the
#      release, a main.nf that calls the workflow, and a nextflow.config: Slurm, partition
#      general, Apptainer with --no-home, each task capped at 4 cores, 16 GB and 8 hours (an overshoot: assemble took
#      8 minutes and 11 GB on this subset), Nextflow waiting 30 minutes for a finished
#      task's exit file,
#      and the image cache of the synthetic host test, which already holds the pinned image.
#   3. Runs the workflow three times with the release's Nextflow: `preset` keeps the
#      preset's tag pattern (read 1 skip 5); `skip9` passes ^N{9}(R1:*) \ ^(UMI:N{12})N{10}(R2:*),
#      which differs only in the read 1 skip; `skip9_trimmed` runs the release's
#      trim_galore process (--paired, no 5' clipping) first, then the same as skip9, and
#      prints Trim Galore's adapter and removal lines. Each case prints its start and end,
#      and copies MiXCR's alignments (.vdjca, .refined.vdjca) and clones (.clns) beside
#      its clonotype table, for further MiXCR runs; MiXCR's reads that failed alignment
#      (align --not-aligned-R1/R2) and the aligned reads as FASTQ (exportReads, on a
#      compute node) go there too. exportReads needs the original reads in the .vdjca,
#      which align stores only with --save-reads (hidden from 4.7.0's help; it sets the
#      aligner's saveOriginalReads, false by default; run 20261027T125335Z stopped without it).
#   4a. Runs FastQC on the input subset and on each case's aligned and not-aligned reads,
#      and MultiQC over those and Trim Galore's reports, into OUT/<UTC time>/qc/.
#   4. Prints two comparisons by tools/mixcr4_skip_compare.py, preset against skip9 and
#      skip9 against skip9_trimmed: for each case the reads,
#      the tag pattern matches, the reads aligned and why the rest were not, the UMI
#      correction, and the clonotype table's totals; then the clonotypes the two share,
#      those only one has, and the ten largest with both molecule counts.
# It stops at the first failure, with Nextflow's own error message.
#
# MIXCR4_TEST_* variables exist for this script's test in the RAFT assistant's image
# (tests/test_mixcr4_skip_compare_host.py), which replaces Slurm and Apptainer with
# stand-ins. Leave them unset on the host.
set -euo pipefail

RELEASE=${MIXCR4_TEST_RELEASE:-/proj/bgvincentlab/users/dbortone/agent_work/analysis_agent_def/shared_resources/workflows/versions/v0.1.7}
SETUP=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
LICENSE=${MIXCR4_TEST_LICENSE:-/proj/bgvincentlab/users/dbortone/licenses/mixcr/mi.license}
OUT_ROOT=${MIXCR4_TEST_OUT_ROOT:-/proj/bgvincentlab/users/dbortone/workflows_dev/test_runs/mixcr4_skip_compare}
INPUT=${MIXCR4_TEST_INPUT:-/proj/bgvincentlab/users/dbortone/workflows_dev/test_runs/mixcr4_skip_compare/input}
IMGS=${MIXCR4_TEST_IMGS:-/proj/bgvincentlab/users/dbortone/workflows_dev/test_runs/mixcr4_umi_host_test/imgs}
EXECUTOR=${MIXCR4_TEST_EXECUTOR:-slurm}
SRUN=${MIXCR4_TEST_SRUN:-srun}
CPUS=${MIXCR4_TEST_CPUS:-4}
NAME=Xu_01_every10_200k
R1_SHA256=${MIXCR4_TEST_R1_SHA256:-d1e1196a145fc0ac80c7919b97d3c4968f55d2f7e9cc935c6bb7eb09158fc0a1}
R2_SHA256=${MIXCR4_TEST_R2_SHA256:-70cadb196c025e5c2e3d0cf5c4ff0aefdb7a5dd27401be62a715f0b4735b341d}
SKIP9_PATTERN='^N{9}(R1:*) \\ ^(UMI:N{12})N{10}(R2:*)'
# 3' trimming only: adapter (auto-detected), quality 20, pairs with a read under 20 bases
# removed. No --clip_R1 or --clip_R2, which would move the UMI and the read 1 skip.
TRIM_PARAMETERS='--paired'
# Images for the steps run outside Nextflow: MiXCR's exportReads, in the module's pinned
# image (pulled by the first case); FastQC, in the release's Trim Galore image (pulled by
# skip9_trimmed), whose bioconda environment carries it; MultiQC, pinned by digest and
# pulled here when absent (quay.io, read 2026-10-27).
MIXCR_IMG=$IMGS/benjaminvincentlab-mixcr@sha256-f4d4e5f575dc5d66cf0bded6a42534da9e4836841e9d07c19bb829224958daa2.img
MULTIQC_URI=docker://quay.io/biocontainers/multiqc@sha256:ceace1ca5329886d92600c225d34a523020c163b1599403e44c8d895d2dfb2a2
MULTIQC_IMG=$IMGS/quay.io-biocontainers-multiqc-1.35--pyhdfd78af_2.img
FIELDS='-chains -cloneId -readCount -uniqueTagCount Molecule -nFeature CDR3 -qFeature CDR3 -aaFeature CDR3 -vHit -dHit -jHit -vHitsWithScore -dHitsWithScore -jHitsWithScore'

STAMP=$(date -u +%Y%m%dT%H%M%SZ)
mkdir -p "$OUT_ROOT"
exec > >(tee -a "$OUT_ROOT/$STAMP.log") 2>&1

echo "== preflight"
LICENSE_DIR=$(dirname "$LICENSE")
for path in "$LICENSE" "$LICENSE_DIR"; do
    [ -e "$path" ] || { echo "STOP: $path does not exist"; exit 1; }
done
echo "licence file mode $(stat -c %a "$LICENSE"), directory mode $(stat -c %a "$LICENSE_DIR")"
# Only the group and other bits decide: setgid, which directories under /proj inherit, and
# setuid or sticky bits grant no access.
(( (8#$(stat -c %a "$LICENSE") & 8#077) == 0 )) || { echo "STOP: the licence file grants access to group or other"; exit 1; }
(( (8#$(stat -c %a "$LICENSE_DIR") & 8#077) == 0 )) || { echo "STOP: the licence directory grants access to group or other"; exit 1; }
for pair in "R1 $R1_SHA256" "R2 $R2_SHA256"; do
    read -r mate expected <<< "$pair"
    file=$INPUT/${NAME}_$mate.fastq.gz
    [ -f "$file" ] || { echo "STOP: $file does not exist"; exit 1; }
    actual=$(sha256sum "$file" | cut -d' ' -f1)
    [ "$actual" = "$expected" ] || { echo "STOP: $file has SHA-256 $actual, not $expected"; exit 1; }
    echo "input $mate $file: SHA-256 as recorded"
done
for repo in tools/mixcr subworkflows/immuno; do
    echo "release $(basename "$RELEASE") $repo $(git -C "$RELEASE/modules/$repo" rev-parse HEAD)"
done

unset NXF_VER JAVA_HOME NXF_JAVA_HOME
# shellcheck disable=SC1091
source "$RELEASE/env/venv/bin/activate"
# The release environment has Nextflow but no container runtime. A script run with bash
# does not always inherit the module function, so Lmod's init is sourced when it is absent.
if ! command -v singularity >/dev/null 2>&1; then
    set +u
    if ! type module >/dev/null 2>&1; then
        for init in ${MIXCR4_TEST_MODULE_INIT:-} /usr/share/lmod/lmod/init/bash /etc/profile.d/modules.sh; do
            if [ -f "$init" ]; then
                # shellcheck disable=SC1090
                source "$init"
                break
            fi
        done
    fi
    if type module >/dev/null 2>&1; then
        echo "loading the apptainer module: singularity is not on PATH"
        module load apptainer || true
    fi
    set -u
fi
if ! command -v singularity >/dev/null 2>&1; then
    echo "STOP: no singularity command, and no module provided one; run: module load apptainer/1.5.0"
    exit 1
fi
echo "container runtime $(command -v singularity): $(singularity --version)"

OUT=$OUT_ROOT/$STAMP
mkdir -p "$OUT/modules"
for kind in tools subworkflows workflows; do
    for module in "$RELEASE/modules/$kind"/*/; do
        name=$(basename "$module")
        [ -e "$OUT/modules/$name" ] || ln -s "${module%/}" "$OUT/modules/$name"
    done
done

cat > "$OUT/main.nf" <<'EOF'
params.r1 = ''
params.r2 = ''
params.trim = false
params.trim_galore_parameters = ''
params.immuno$procd_fqs_to_mixcr4_umi_clonotypes$preset = ''
params.immuno$procd_fqs_to_mixcr4_umi_clonotypes$tag_pattern = ''
params.immuno$procd_fqs_to_mixcr4_umi_clonotypes$productive_only = ''
params.immuno$procd_fqs_to_mixcr4_umi_clonotypes$export_fields = ''
params.immuno$procd_fqs_to_mixcr4_umi_clonotypes$license_file = ''
params.immuno$procd_fqs_to_mixcr4_umi_clonotypes$align_parameters = ''
params.immuno$procd_fqs_to_mixcr4_umi_clonotypes$refine_parameters = ''
params.immuno$procd_fqs_to_mixcr4_umi_clonotypes$assemble_parameters = ''
params.immuno$procd_fqs_to_mixcr4_umi_clonotypes$export_parameters = ''
include { procd_fqs_to_mixcr4_umi_clonotypes } from './modules/immuno/immuno.nf'
include { trim_galore } from './modules/trim_galore/trim_galore.nf'
workflow {
  reads = Channel.of(tuple('Xu_01', 'ar-every10-200k', 'dotti', file(params.r1), file(params.r2)))
  if (params.trim) {
    trim_galore(reads, params.trim_galore_parameters)
    reads = trim_galore.out.procd_fqs
  }
  procd_fqs_to_mixcr4_umi_clonotypes(reads)
}
EOF

cat > "$OUT/nextflow.config" <<EOF
params.raft_sample_tag_from_inputs = { Closure resolver -> try { resolver.call() as String } catch (MissingPropertyException ignored) { null } }
params.raft_retry_cpu = { baseCpu, taskObj, String sampleTag = null -> $CPUS }
params.raft_retry_mem = { baseMem, taskObj, String sampleTag = null -> 16.GB }
params.raft_retry_time = { baseTime, taskObj -> 8.h }
params.clean_intermediates = false
includeConfig '$OUT/modules/mixcr/mixcr.config'
includeConfig '$OUT/modules/trim_galore/trim_galore.config'
process.executor = '$EXECUTOR'
process.queue = 'general'
// Slurm's queue listing dropped a running job for 4.5 minutes in run 20261027T114345Z, and
// Nextflow's default 270 s wait for the exit file then failed a task that completed.
executor.exitReadTimeout = '30 min'
singularity {
  enabled = true
  cacheDir = '$IMGS'
  autoMounts = true
  runOptions = '-B $OUT -B $RELEASE -B $INPUT --no-home'
  pullTimeout = '2h'
}
EOF

for case in preset skip9 skip9_trimmed; do
    pattern=''
    trim=false
    [ "$case" != preset ] && pattern=$SKIP9_PATTERN
    [ "$case" = skip9_trimmed ] && trim=true
    mkdir -p "$OUT/$case"
    cat > "$OUT/$case/params.json" <<EOF
{
  "r1": "$INPUT/${NAME}_R1.fastq.gz",
  "r2": "$INPUT/${NAME}_R2.fastq.gz",
  "samps_out_dir": "$OUT/$case/samps",
  "trim": $trim,
  "trim_galore_parameters": "$TRIM_PARAMETERS",
  "immuno\$procd_fqs_to_mixcr4_umi_clonotypes\$preset": "takara-mouse-rna-tcr-umi-smarseq",
  "immuno\$procd_fqs_to_mixcr4_umi_clonotypes\$tag_pattern": "$pattern",
  "immuno\$procd_fqs_to_mixcr4_umi_clonotypes\$productive_only": "true",
  "immuno\$procd_fqs_to_mixcr4_umi_clonotypes\$export_fields": "$FIELDS",
  "immuno\$procd_fqs_to_mixcr4_umi_clonotypes\$license_file": "$LICENSE",
  "immuno\$procd_fqs_to_mixcr4_umi_clonotypes\$align_parameters": "--save-reads --not-aligned-R1 $case.not_aligned_R1.fastq.gz --not-aligned-R2 $case.not_aligned_R2.fastq.gz"
}
EOF
    echo "== run $case: $OUT/$case, started $(date -u +%Y-%m-%dT%H:%M:%SZ)"
    (
        cd "$OUT/$case"
        NXF_HOME="$OUT/nxf_home" nextflow run "$OUT/main.nf" -c "$OUT/nextflow.config" \
            -params-file params.json -ansi-log false
    )
    echo "== run $case finished $(date -u +%Y-%m-%dT%H:%M:%SZ)"
    # The module publishes only the table and the reports. MiXCR's alignments (.vdjca, and
    # .refined.vdjca after UMI correction) and clones (.clns) are copied out of the work
    # directory beside them, so MiXCR can be run on them again without realigning.
    KEEP=$OUT/$case/samps/dotti/Xu_01/ar-every10-200k/mixcr4
    find "$OUT/$case/work" -type f \( -name '*.vdjca' -o -name '*.clns' -o -name "$case.not_aligned_R*.fastq.gz" \) \
        -exec cp -p {} "$KEEP/" \;
    # The aligned reads as FASTQ, from the alignments before UMI correction, on a compute
    # node in the module's image, with the licence bound read-only as the module binds it.
    mkdir -p "$KEEP/.mixcr4_home"
    $SRUN -p general -t 8:00:00 -c 2 --mem 8G \
        singularity exec --no-home -B "$OUT" -B "$LICENSE:$LICENSE:ro" --env "MI_LICENSE_FILE=$LICENSE" \
        "$MIXCR_IMG" mixcr exportReads -Xmx6g -Duser.home="$KEEP/.mixcr4_home" -f \
        "$KEEP/dotti-Xu_01-ar-every10-200k.vdjca" "$KEEP/$case.aligned_R1.fastq.gz" "$KEEP/$case.aligned_R2.fastq.gz"
    for kept in "$KEEP"/*.vdjca "$KEEP"/*.clns "$KEEP"/*.fastq.gz; do
        if [ -f "$kept" ]; then
            echo "kept for further MiXCR runs: $kept ($(du -h "$kept" | cut -f1))"
        fi
    done
    for mate in R1 R2; do
        for kind in aligned not_aligned; do
            [ -f "$KEEP/$case.${kind}_$mate.fastq.gz" ] || { echo "STOP: no $kind $mate reads in $KEEP"; exit 1; }
        done
    done
    if [ "$case" = skip9_trimmed ]; then
        echo "== Trim Galore reports"
        find "$OUT/$case/work" -name '*trimming_report.txt' | sort | while read -r report; do
            echo "$(basename "$report"):"
            grep -E "^(Total reads processed|Reads with adapters|Reads written|Total basepairs processed|Quality-trimmed|Total written)" "$report" | sed 's/^/  /' || true
        done
        find "$OUT/$case/work" -name '*trimming_report.txt' -exec grep -h "Number of sequence pairs removed" {} + | sed 's/^/  /' || true
    fi
done

# FastQC on the input subset and on each case's aligned and not-aligned reads, then one
# MultiQC report over those and Trim Galore's trimming reports.
QC=$OUT/qc
mkdir -p "$QC"
find "$OUT/skip9_trimmed/work" -name '*trimming_report.txt' -exec cp -p {} "$QC/" \;
TRIM_IMG=$(ls "$IMGS"/*trim-galore-0.6.10--hdfd78af_1.img 2>/dev/null | head -n 1 || true)
[ -n "$TRIM_IMG" ] || { echo "STOP: no Trim Galore image in $IMGS for FastQC"; exit 1; }
FASTQS=("$INPUT/${NAME}_R1.fastq.gz" "$INPUT/${NAME}_R2.fastq.gz")
for case in preset skip9 skip9_trimmed; do
    for kind in aligned not_aligned; do
        for mate in R1 R2; do
            FASTQS+=("$OUT/$case/samps/dotti/Xu_01/ar-every10-200k/mixcr4/$case.${kind}_$mate.fastq.gz")
        done
    done
done
echo "== FastQC on ${#FASTQS[@]} files, started $(date -u +%Y-%m-%dT%H:%M:%SZ)"
$SRUN -p general -t 8:00:00 -c 4 --mem 16G \
    singularity exec --no-home -B "$OUT" -B "$INPUT" "$TRIM_IMG" fastqc -t 4 -o "$QC" "${FASTQS[@]}"
echo "FastQC reports: $(ls "$QC"/*_fastqc.zip | wc -l)"
if [ ! -f "$MULTIQC_IMG" ]; then
    echo "pulling MultiQC 1.35 ($MULTIQC_URI)"
    singularity pull "$MULTIQC_IMG" "$MULTIQC_URI"
fi
echo "== MultiQC, started $(date -u +%Y-%m-%dT%H:%M:%SZ)"
$SRUN -p general -t 8:00:00 -c 1 --mem 8G \
    singularity exec --no-home -B "$OUT" "$MULTIQC_IMG" multiqc --force -o "$QC/multiqc" "$QC"
[ -f "$QC/multiqc/multiqc_report.html" ] || { echo "STOP: MultiQC wrote no report in $QC/multiqc"; exit 1; }
echo "MultiQC report: $QC/multiqc/multiqc_report.html"

for pair in "preset skip9" "skip9 skip9_trimmed"; do
    read -r a b <<< "$pair"
    echo "== comparison: $a against $b"
    "$RELEASE/env/venv/bin/python3" "$SETUP/tools/mixcr4_skip_compare.py" \
        --case "$a=$OUT/$a/samps/dotti/Xu_01/ar-every10-200k/mixcr4" \
        --case "$b=$OUT/$b/samps/dotti/Xu_01/ar-every10-200k/mixcr4"
done
echo "skip comparison finished: $OUT"
