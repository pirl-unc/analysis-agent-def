#!/usr/bin/env bash
# Runs procd_fqs_to_mixcr4_umi_clonotypes (MiXCR 4.7.0 with UMI correction) from the
# development clone on the synthetic Takara SMART-Seq Mouse TCR (with UMIs) read pair,
# on Longleaf, with the licence in place, and compares the clonotype table with the
# molecules built into the pair. Written for the Meta-Agent's item of 2026-10-26.
#
# Run on a Longleaf login node, as one command, from any directory:
#   bash /proj/bgvincentlab/users/dbortone/raft_assistant_agent/tools/mixcr4_umi_host_test.sh
#
# What it does, in order:
#   1. Preflight: the licence file and its directory grant nothing to group or other, so
#      600 and 700 pass and so does a setgid 2700 (the key is never read or printed); the two development-clone repositories are clean, and their
#      commits are printed; a compute node is asked whether it reaches MiLaboratories'
#      licence servers on port 443 (printed, not required). The release environment is
#      sourced, and since it provides no container runtime, the apptainer module is loaded
#      when `singularity` is not already on PATH (on Longleaf the default, apptainer/1.5.0,
#      provides the command); the script stops here, before Nextflow, if it is still absent.
#   Everything it prints is also written to OUT_ROOT/<UTC time>.log, where the RAFT
#   assistant can read it.
#   2. Builds a run directory under OUT_ROOT/<UTC time>/ with the flat module layout RAFT
#      assembles (links to every module of the development clone), a main.nf that calls
#      the workflow, and a nextflow.config: Slurm, partition general, Apptainer through the
#      singularity scope with --no-home, as RAFT's assembly and the lab's longleaf profile
#      set them, and each task capped at 2 cores, 8 GB and 1 hour.
#   3. Runs the workflow twice with the release's Nextflow (v0.1.6, 26.04.6): `preset`
#      keeps the preset's tag pattern (read 1 skip 5); `skip9` replaces it with
#      ^N{9}(R1:*) \ ^(UMI:N{12})N{10}(R2:*), which differs only in the read 1 skip.
#   4. For each, prints MiXCR's version line, the refine report's UMI lines, and the
#      comparison by tools/mixcr4_umi_check.py: the table's header and first row, read and
#      molecule counts against the pair's design, and the verdict lines.
# It stops at the first failure, with Nextflow's own error message.
#
# MIXCR4_TEST_* variables exist for this script's test in the RAFT assistant's image
# (tests/test_mixcr4_umi_host_test.py), which replaces Slurm and Apptainer with stand-ins.
# Leave them unset on the host.
set -euo pipefail

RELEASE=/proj/bgvincentlab/users/dbortone/agent_work/analysis_agent_def/shared_resources/workflows/versions/v0.1.6
DEV=/proj/bgvincentlab/users/dbortone/workflows_dev/repo/modules
SETUP=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
LICENSE=${MIXCR4_TEST_LICENSE:-/proj/bgvincentlab/users/dbortone/licenses/mixcr/mi.license}
OUT_ROOT=${MIXCR4_TEST_OUT_ROOT:-/proj/bgvincentlab/users/dbortone/workflows_dev/test_runs/mixcr4_umi_host_test}
EXECUTOR=${MIXCR4_TEST_EXECUTOR:-slurm}
SRUN=${MIXCR4_TEST_SRUN:-srun}
DATA=$DEV/tools/mixcr/tests/data/takara_umi_pair
SKIP9_PATTERN='^N{9}(R1:*) \\ ^(UMI:N{12})N{10}(R2:*)'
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
for repo in tools/mixcr subworkflows/immuno; do
    if [ -n "$(git -C "$DEV/$repo" status --porcelain)" ]; then
        echo "STOP: $DEV/$repo has uncommitted changes"; exit 1
    fi
    echo "$repo $(git -C "$DEV/$repo" rev-parse HEAD) ($(git -C "$DEV/$repo" rev-parse --abbrev-ref HEAD))"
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
$SRUN -p general -t 5 -c 1 --mem 1G bash -c '
    echo "compute node $(hostname)"
    for ip in 75.2.96.100 99.83.215.63; do
        if timeout 10 bash -c "</dev/tcp/$ip/443" 2>/dev/null; then echo "reaches $ip:443 yes"; else echo "reaches $ip:443 NO"; fi
    done'

OUT=$OUT_ROOT/$STAMP
mkdir -p "$OUT/modules"
for kind in tools subworkflows workflows; do
    for module in "$DEV/$kind"/*/; do
        name=$(basename "$module")
        [ -e "$OUT/modules/$name" ] || ln -s "${module%/}" "$OUT/modules/$name"
    done
done

cat > "$OUT/main.nf" <<'EOF'
params.r1 = ''
params.r2 = ''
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
workflow {
  procd_fqs_to_mixcr4_umi_clonotypes(
    Channel.of(tuple('synthetic', 'ar-synthetic', 'takara_umi', file(params.r1), file(params.r2))))
}
EOF

cat > "$OUT/nextflow.config" <<EOF
params.raft_sample_tag_from_inputs = { Closure resolver -> try { resolver.call() as String } catch (MissingPropertyException ignored) { null } }
params.raft_retry_cpu = { baseCpu, taskObj, String sampleTag = null -> 2 }
params.raft_retry_mem = { baseMem, taskObj, String sampleTag = null -> 8.GB }
params.raft_retry_time = { baseTime, taskObj -> 1.h }
params.clean_intermediates = false
includeConfig '$OUT/modules/mixcr/mixcr.config'
process.executor = '$EXECUTOR'
process.queue = 'general'
singularity {
  enabled = true
  cacheDir = '$OUT_ROOT/imgs'
  autoMounts = true
  runOptions = '-B $OUT -B $DEV --no-home'
  pullTimeout = '2h'
}
EOF

for case in preset skip9; do
    pattern=''
    [ "$case" = skip9 ] && pattern=$SKIP9_PATTERN
    mkdir -p "$OUT/$case"
    cat > "$OUT/$case/params.json" <<EOF
{
  "r1": "$DATA/takara_umi_R1.fastq.gz",
  "r2": "$DATA/takara_umi_R2.fastq.gz",
  "samps_out_dir": "$OUT/$case/samps",
  "immuno\$procd_fqs_to_mixcr4_umi_clonotypes\$preset": "takara-mouse-rna-tcr-umi-smarseq",
  "immuno\$procd_fqs_to_mixcr4_umi_clonotypes\$tag_pattern": "$pattern",
  "immuno\$procd_fqs_to_mixcr4_umi_clonotypes\$productive_only": "true",
  "immuno\$procd_fqs_to_mixcr4_umi_clonotypes\$export_fields": "$FIELDS",
  "immuno\$procd_fqs_to_mixcr4_umi_clonotypes\$license_file": "$LICENSE"
}
EOF
    echo "== run $case: $OUT/$case"
    (
        cd "$OUT/$case"
        NXF_HOME="$OUT/nxf_home" nextflow run "$OUT/main.nf" -c "$OUT/nextflow.config" \
            -params-file params.json -ansi-log false
    )
    RESULT=$OUT/$case/samps/takara_umi/synthetic/ar-synthetic/mixcr4
    echo "== result $case: $RESULT"
    grep -m1 -i "version" "$RESULT/takara_umi-synthetic-ar-synthetic.align.report.txt" || echo "no version line in the align report"
    grep -i -E "umi|molecule|correct" "$RESULT/takara_umi-synthetic-ar-synthetic.refine.report.txt" | head -12 || true
    for table in "$RESULT"/*.clones*.tsv; do
        "$RELEASE/env/venv/bin/python3" "$SETUP/tools/mixcr4_umi_check.py" \
            --expected "$DATA/expected_counts.tsv" --table "$table" --label "$case"
    done
done
echo "host test finished: $OUT"
