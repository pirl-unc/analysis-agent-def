#!/usr/bin/env bash
# The Dotti_B7H3CART_2026 production run: the seven TRB libraries through
# manifest_to_mixcr4_umi_clonotypes (MiXCR 4.7.0 with UMI correction, read exports, FastQC and
# MultiQC), as a RAFT project assembled from the frozen release v0.1.9 with RAFT's own commands.
# Written by the RAFT assistant on 2026-10-27 for the Meta-Agent's commission of that day ("The
# libraries reach the workflow through a manifest"); the user asked for the production run.
#
# Run on a Longleaf login node, inside tmux, as one command, from any directory:
#   bash /proj/bgvincentlab/users/dbortone/raft_assistant_agent/tools/dotti_mixcr4_trb_run.sh
#
# What it does, in order:
#   1. Preflight. The release is frozen (no writable file, no INCOMPLETE) and its four MiXCR-route
#      repositories are at the commits v0.1.9 was cut with. The 14 FASTQs match the SHA-256 the
#      Dotti project's delivered-file inventory (A001) records. The licence file and its directory
#      grant nothing to group or other (the key is never read or printed). The release environment
#      is sourced, the apptainer module loaded when `singularity` is not on PATH, and
#      `raft test-dependencies` must pass.
#   2. Assembly, only when ROOT holds no finished assembly: `raft setup` (its prompts answered:
#      the dataset's fastqs/ as RAFT's global FASTQ directory, the release's modules/ as the module
#      repository, RAF-U14), `raft init-project`, `raft load-module immuno -b lens-v1.9.2`,
#      `raft add-step manifest_to_mixcr4_umi_clonotypes`, `raft update-parameters` from
#      projects/Dotti_B7H3CART_2026/mixcr4_trb.dotti.config, `raft load-metadata` of the manifest
#      (copied), `raft update-mounts` for the dataset directory. Then it checks what RAFT wrote:
#      the call, every parameter line, each module's commit. A finished assembly leaves
#      ROOT/.assembled; a ROOT with .raft.cfg and no .assembled is a partial one, and the script
#      stops rather than build over it.
#   3. `raft run --profile longleaf` with projects/Dotti_B7H3CART_2026/longleaf.profile.config.
#      Nextflow's -resume is RAFT's default, so running this script again after a stop resumes.
#   4. tools/dotti_mixcr4_trb_check.py on the outputs, then tools/capture_run_provenance.sh
#      --outputs, which writes ROOT/provenance/mixcr4_trb_01/<run name>-<UTC time>/.
# Everything it prints is also written to LOG_ROOT/<UTC time>.log, where the RAFT assistant
# can read it. It stops at the first failure, with a line starting STOP: or RAFT's own error.
#
# DOTTI_RUN_TEST_* variables exist for this script's test in the RAFT assistant's image
# (tests/test_dotti_mixcr4_trb_run.py), which replaces Slurm and Apptainer with stand-ins.
# Leave them unset on the host.
set -euo pipefail

# Read whole before running, so an edit to this file during a run does not change the run.
{
RELEASE=${DOTTI_RUN_TEST_RELEASE:-/proj/bgvincentlab/users/dbortone/agent_work/analysis_agent_def/shared_resources/workflows/versions/v0.1.9}
ROOT=${DOTTI_RUN_TEST_ROOT:-/proj/bgvincentlab/users/dbortone/analyses/Dotti_B7H3CART_2026/raft/mixcr4_trb_01}
FASTQS=${DOTTI_RUN_TEST_FASTQS:-/proj/bgvincentlab/datasets/Dotti_B7H3CART_2026/fastqs}
LICENSE=${DOTTI_RUN_TEST_LICENSE:-/proj/bgvincentlab/users/dbortone/licenses/mixcr/mi.license}
LOG_ROOT=${DOTTI_RUN_TEST_LOG_ROOT:-/proj/bgvincentlab/users/dbortone/workflows_dev/run_logs/dotti_mixcr4_trb}
SETUP=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
D=$SETUP/projects/Dotti_B7H3CART_2026
PROFILE_CONFIG=${DOTTI_RUN_TEST_PROFILE:-$D/longleaf.profile.config}
PROJECT=mixcr4_trb_01
STEP=manifest_to_mixcr4_umi_clonotypes
MANIFEST=dotti_trb_libraries.tsv
# The commits v0.1.9 was cut with (clone_commits.tsv at 73192c4; fastqc and multiqc as v0.1.8).
EXPECTED_COMMITS="subworkflows/immuno 7f8056de1e03bff211cc822c082111d303f942ea
tools/mixcr bda46742259dfaf4c34a41079764b88bf5f701cf
tools/fastqc 834af72e085fb19e680d12864d5612020bb783ac
tools/multiqc b1930a3c44ef0f56e980b54e0b11a60953862f00"

STAMP=$(date -u +%Y%m%dT%H%M%SZ)
mkdir -p "$LOG_ROOT"
exec > >(tee -a "$LOG_ROOT/$STAMP.log") 2>&1
stop() { echo "STOP: $*"; exit 1; }
# Copies what a diagnosis needs into LOG_ROOT, which the RAFT assistant can read and the
# RAFT project is not: Nextflow's own log of the launch, and Slurm's record of each job the
# launch submitted (state, exit code, run time, memory), so nobody has to run sacct by hand.
diagnostics() {
    local logs=$ROOT/projects/$PROJECT/logs
    [ -f "$logs/.nextflow.log" ] && cp "$logs/.nextflow.log" "$LOG_ROOT/$STAMP.nextflow.log" \
        && echo "Nextflow's log copied to $LOG_ROOT/$STAMP.nextflow.log"
    if command -v sacct >/dev/null 2>&1; then
        sacct -u "$USER" -S "$STARTED" -P -o JobID,JobName,State,ExitCode,Elapsed,ReqMem,MaxRSS \
            > "$LOG_ROOT/$STAMP.sacct.tsv" 2>&1 || true
        echo "Slurm's records of this launch's jobs: $LOG_ROOT/$STAMP.sacct.tsv"
    fi
}
STARTED=$(date +%Y-%m-%dT%H:%M:%S)
# shellcheck disable=SC2086
raft() { command raft ${DOTTI_RUN_TEST_RAFT_GLOBAL:-} "$@"; }

echo "== preflight $STAMP"
[ -d "$RELEASE/modules" ] || stop "$RELEASE has no modules/"
[ ! -e "$RELEASE/INCOMPLETE" ] || stop "$RELEASE/INCOMPLETE exists: the cut did not finish"
[ -z "$(find "$RELEASE" ! -type l -perm -u+w -print -quit)" ] || stop "$RELEASE is not frozen: a file in it is writable"
echo "release $RELEASE: frozen"
while read -r repo want; do
    got=$(git -C "$RELEASE/modules/$repo" rev-parse HEAD)
    [ "$got" = "$want" ] || stop "$repo is at $got in the release, not $want"
    echo "$repo $got"
done <<< "$EXPECTED_COMMITS"

for path in "$D/$MANIFEST" "$D/mixcr4_trb.dotti.config" "$PROFILE_CONFIG" "$D/dotti_fastqs.sha256"; do
    [ -f "$path" ] || stop "$path does not exist"
    echo "$(basename "$path") SHA-256 $(sha256sum "$path" | cut -d' ' -f1)"
done
if [ -z "${DOTTI_RUN_TEST_SKIP_INPUT_SHA:-}" ]; then
    echo "checking the 14 FASTQs against the delivered-file inventory (about 5.1 GB)"
    (cd "$FASTQS" && sha256sum --quiet -c "$D/dotti_fastqs.sha256") || stop "a FASTQ in $FASTQS does not match $D/dotti_fastqs.sha256"
fi
echo "inputs: 14 FASTQs, SHA-256 as recorded"

LICENSE_DIR=$(dirname "$LICENSE")
for path in "$LICENSE" "$LICENSE_DIR"; do
    [ -e "$path" ] || stop "$path does not exist"
done
echo "licence file mode $(stat -c %a "$LICENSE"), directory mode $(stat -c %a "$LICENSE_DIR")"
# Only the group and other bits decide: setgid, which directories under /proj inherit, grants nothing.
(( (8#$(stat -c %a "$LICENSE") & 8#077) == 0 )) || stop "the licence file grants access to group or other"
(( (8#$(stat -c %a "$LICENSE_DIR") & 8#077) == 0 )) || stop "the licence directory grants access to group or other"
grep -q "\$license_file = '$LICENSE'\$" "$D/mixcr4_trb.dotti.config" || [ -n "${DOTTI_RUN_TEST_EXTRA_CONFIG:-}" ] \
    || stop "mixcr4_trb.dotti.config does not name the licence file $LICENSE"

unset NXF_VER JAVA_HOME NXF_JAVA_HOME
# shellcheck disable=SC1091
source "$RELEASE/env/venv/bin/activate"
# A script run with bash does not always inherit the module function, so Lmod's init is sourced.
if ! command -v singularity >/dev/null 2>&1; then
    set +u
    if ! type module >/dev/null 2>&1; then
        for init in /usr/share/lmod/lmod/init/bash /etc/profile.d/modules.sh; do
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
command -v singularity >/dev/null 2>&1 || stop "no singularity command, and no module provided one; run: module load apptainer/1.5.0"
echo "container runtime $(command -v singularity): $(singularity --version)"
echo "$(raft --version 2>&1 | tail -1); $(nextflow -version 2>&1 | grep -m1 -o 'version [0-9.]* build [0-9]*')"
[ -n "${DOTTI_RUN_TEST_RAFT_GLOBAL:-}" ] || raft test-dependencies < /dev/null || stop "raft test-dependencies failed; send this log"

mkdir -p "$ROOT"
cd "$ROOT"
if [ -e "$ROOT/.assembled" ]; then
    echo "== assembly: already done ($(cat "$ROOT/.assembled")); resuming"
elif [ -e "$ROOT/.raft.cfg" ]; then
    stop "$ROOT holds a partial assembly (.raft.cfg, no .assembled); move it aside: mv $ROOT $ROOT.partial-$STAMP"
else
    echo "== assembly in $ROOT"
    # raft setup's 13 prompts, in its order (raft/src/raft/utils.py, setup): projects, references,
    # fastqs, bams, vcfs, counts, imgs, metadata, shared, the work root, the module repository, the
    # workflow-configuration repository, the module subgroups. Empty keeps RAFT's default.
    printf '\n\n%s\n\n\n\n\n\n\n\n%s\n\n\n' "$FASTQS" "$RELEASE/modules" | raft setup
    python3 - "$ROOT/.raft.cfg" "$FASTQS" "$RELEASE/modules" <<'EOF' || stop "raft setup wrote an unexpected .raft.cfg"
import json, sys
cfg = json.load(open(sys.argv[1]))
assert cfg['filesystem']['fastqs'] == sys.argv[2], cfg['filesystem']['fastqs']
assert cfg['nextflow_repos']['nextflow_modules'] == sys.argv[3], cfg['nextflow_repos']['nextflow_modules']
print('.raft.cfg: fastqs', sys.argv[2] + ';', 'modules', sys.argv[3])
EOF
    raft init-project -p "$PROJECT"
    raft load-module -p "$PROJECT" -m immuno -b lens-v1.9.2
    raft add-step -p "$PROJECT" -m immuno -s "$STEP"
    raft update-parameters -c "$D/mixcr4_trb.dotti.config" -d "$PROJECT"
    if [ -n "${DOTTI_RUN_TEST_EXTRA_CONFIG:-}" ]; then
        raft update-parameters -c "$DOTTI_RUN_TEST_EXTRA_CONFIG" -d "$PROJECT"
    fi
    raft load-metadata -p "$PROJECT" -f "$D/$MANIFEST" -m copy
    raft update-mounts -p "$PROJECT" -d "$FASTQS"
    WF=$ROOT/projects/$PROJECT/workflow
    python3 - "$WF/main.nf" "$RELEASE/modules/subworkflows/immuno/immuno.nf" "$D/mixcr4_trb.dotti.config" \
        "${DOTTI_RUN_TEST_EXTRA_CONFIG:-}" "$STEP" <<'EOF' || stop "the assembled main.nf is not what RAFT should have written"
import sys
from raft.modules import extract_step_slice_from_nfscript, get_workflow_str
main_nf, immuno_nf, config, extra, step = sys.argv[1:]
text = open(main_nf).read()
call = get_workflow_str(extract_step_slice_from_nfscript(immuno_nf, step)).strip()
# add-step lays get_workflow_str's one-line call out over several lines, so whitespace is ignored.
assert ''.join(call.split()) in ''.join(text.split()), 'the call raft add-step writes is not in main.nf'
want = {}
for path in [config] + ([extra] if extra else []):
    for line in open(path):
        if line.startswith('params.'):
            name, value = line.rstrip('\n').split(' = ', 1)
            want[name] = value
lines = dict(l.split(' = ', 1) for l in text.splitlines() if l.startswith('params.immuno$') and ' = ' in l)
for name, value in want.items():
    assert lines.get(name) == value, f'{name}: main.nf has {lines.get(name)!r}, the parameter file {value!r}'
print(f'main.nf: the call raft add-step writes for {step}; {len(want)} parameters as set')
EOF
    while read -r repo want; do
        got=$(git -C "$WF/modules/${repo#*/}" rev-parse HEAD)
        [ "$got" = "$want" ] || stop "the project's ${repo#*/} is at $got, not $want"
        echo "project module ${repo#*/} $got"
    done <<< "$EXPECTED_COMMITS"
    grep -q "$(realpath "$FASTQS")" "$WF/mounts.config" || stop "mounts.config does not bind $FASTQS"
    echo "mounts.config binds $(realpath "$FASTQS")"
    echo "$STAMP $RELEASE" > "$ROOT/.assembled"
    echo "== assembly finished"
fi

LOGS=$ROOT/projects/$PROJECT/logs
HISTORY=$LOGS/.nextflow/history
BEFORE=$( [ -f "$HISTORY" ] && wc -l < "$HISTORY" || echo 0 )
echo "== run started $(date -u +%Y-%m-%dT%H:%M:%SZ)"
# raft run exits 0 even when Nextflow fails, so the launch's own line in Nextflow's history
# (run name in field 3, status in field 4: OK, ERR, or - for one that never ended) decides.
# shellcheck disable=SC2086
raft run -p "$PROJECT" --profile longleaf --nf-params="-c $PROFILE_CONFIG" ${DOTTI_RUN_TEST_RAFT_ARGS:-} \
    || stop "raft run ended with an error; send this log and $LOGS/.nextflow.log"
LAUNCH=$( [ -f "$HISTORY" ] && sed -n "$((BEFORE + 1))p" "$HISTORY" || true )
[ -n "$LAUNCH" ] || { diagnostics; stop "Nextflow recorded no run in $HISTORY; send this log and $LOGS/.nextflow.log"; }
RUN_NAME=$(cut -f3 <<< "$LAUNCH")
RUN_STATUS=$(cut -f4 <<< "$LAUNCH")
if [ "$RUN_STATUS" != OK ]; then
    diagnostics
    if grep -q "Unable to acquire lock" "$LOGS/.nextflow.log" 2>/dev/null; then
        stop "another launch of this project is still running and holds its lock; this one ($RUN_NAME) started nothing. Let the first finish in its own terminal: it runs the check and prints the last line itself"
    fi
    stop "Nextflow run $RUN_NAME ended with status $RUN_STATUS; send this log and $LOGS/.nextflow.log"
fi
echo "== run $RUN_NAME finished $(date -u +%Y-%m-%dT%H:%M:%SZ), status OK"

echo "== check"
CHECK=$(python3 "$SETUP/tools/dotti_mixcr4_trb_check.py" --outputs "$ROOT/projects/$PROJECT/outputs" \
    --manifest "$ROOT/projects/$PROJECT/inputs/metadata/$MANIFEST" 2>&1) \
    || CHECK="$CHECK"$'\n'"CHECK NOT MADE: an output it reads is missing or unreadable"
echo "$CHECK"
echo "== provenance"
PYTHON=$(command -v python3) bash "$SETUP/tools/capture_run_provenance.sh" "$ROOT" "$PROJECT" --outputs
if [[ "$CHECK" == *"production check: as expected" ]]; then
    echo "dotti production run finished: $ROOT/projects/$PROJECT"
else
    diagnostics
    stop "run $RUN_NAME completed but its outputs are not as expected (see == check above); send this log"
fi
exit 0
}
