#!/usr/bin/env bash
#SBATCH --job-name=star_index_cfam
#SBATCH --partition=general
#SBATCH --cpus-per-task=16
#SBATCH --mem=48g
#SBATCH --time=4:00:00
#SBATCH --output=/proj/bgvincentlab/users/dbortone/raft_assistant_agent/.staging/index-star-2.7.10a.slurm-%j.out
#
# Builds the STAR 2.7.10a genome index of ROS_Cfam_1.0 into a staging directory outside the
# store, for the build index/star-2.7.10a the user accepted on 2026-10-19 (the RAFT assistant's
# request of 2026-10-17, "A dog STAR genome index in the store ...").
#
# Submitted by the user on the host, from any directory:
#   sbatch /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/star_index/build_star_index.sbatch
#
# It writes <setup>/.staging/index-star-2.7.10a, which must not exist yet, and nothing under the
# reference root: the RAFT assistant verifies the staged files and copies them into the store in a
# later session, with BUILD.yaml (tools/import_star_index.py, RAF-M08).
#
# What it does:
#   - refuses to start unless the genome has the SHA-256 its build records and the STAR image is
#     the one every canine run maps with (the lens_01 run directory's copy, by SHA-256);
#   - runs, in that image, the command the LENS stage star_index runs (modules/tools/star/star.nf),
#     with no extra parameters, since the canine configuration gives star_index none:
#       STAR --runMode genomeGenerate --genomeDir index_files --genomeFastaFiles <genome> --runThreadN N
#     then removes index_files/Log.out, as the stage does;
#   - checks that STAR reports 2.7.10a, that every file a STAR index holds is there and not empty,
#     and that chrNameLength.txt names the genome's sequences with the lengths of its .fai;
#   - writes files.sha256 (relative to the staging directory), job.txt (the Slurm job and what it
#     used) and README.md (the commands as run).
#
# The work is done in <staging>.incomplete and renamed only when every check has passed and
# README.md is written. On a failure the .incomplete directory is left for inspection, and the
# next run refuses to start until it is removed.
#
# Slurm runs a copy of this file from its spool directory, so the paths below are written out
# rather than found from the script's own location. The STAR_INDEX_* variables exist for
# tests/test_build_star_index.py, which runs it in the agent image with stand-ins for apptainer and
# STAR; leave them unset on the host. Host requirements: bash 4.4 or later, apptainer, GNU
# coreutils, awk.
set -euo pipefail

SETUP=${STAR_INDEX_SETUP:-/proj/bgvincentlab/users/dbortone/raft_assistant_agent}
REFS=${STAR_INDEX_REFS:-/proj/bgvincentlab/references}
IMAGE_SRC=${STAR_INDEX_IMAGE:-/proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01/imgs/quay.io-biocontainers-star-2.7.10a--h9ee0642_0.img}
STAGING_NAME=index-star-2.7.10a
GENOME_REL=canis_lupus_familiaris/ROS_Cfam_1.0/index/rsamtools-2.22.0/Canis_lupus_familiaris.ROS_Cfam_1.0.dna.toplevel.fa
# What index/rsamtools-2.22.0/BUILD.yaml records, and what index/bwa-0.7.19 was built from.
GENOME_SHA256=${STAR_INDEX_GENOME_SHA256:-40add5042149ff612c6fbbb512227e82555fe8d50d58b98d5c09ccce696e114f}
# quay.io/biocontainers/star:2.7.10a--h9ee0642_0 as lens_01's imgs/ holds it, the file runs
# silly_kirch and extravagant_faraday mapped with (images.tsv of the extravagant_faraday capture).
IMAGE_NAME=quay.io/biocontainers/star:2.7.10a--h9ee0642_0
IMAGE_SHA256=${STAR_INDEX_IMAGE_SHA256:-b2b614865a85c28774f7d424cf7942b2985de937618e731ba1ae86dfb7ee42a0}
STAR_VERSION=2.7.10a
EXPECTED_FILES="Genome SA SAindex chrName.txt chrLength.txt chrStart.txt chrNameLength.txt genomeParameters.txt"
threads=${SLURM_CPUS_PER_TASK:-16}

die() { echo "star index: $*" >&2; exit 2; }

[[ "$threads" =~ ^[1-9][0-9]*$ ]] || die "SLURM_CPUS_PER_TASK='$threads' is not a whole number"
command -v apptainer >/dev/null || die "apptainer is not on PATH"
for tool in sha256sum awk cut cmp find sort wc cp ln mv rm date; do
  command -v "$tool" >/dev/null || die "$tool is not on PATH"
done

staging="$SETUP/.staging/$STAGING_NAME"
work="$staging.incomplete"
genome="$REFS/$GENOME_REL"
genome_name=${GENOME_REL##*/}
for p in "$staging" "$genome" "$IMAGE_SRC"; do
  [[ "$p" != *\'* ]] || die "$p holds a single quote"
done
[[ -d "$SETUP/.staging" ]] || die "no directory $SETUP/.staging; create it first"
[[ ! -e "$staging" ]] || die "$staging already exists; it is the staged index of an earlier run. Nothing was changed"
[[ ! -e "$work" ]] || die "$work is left from a run that failed; inspect it, remove it, and submit again"

sha() { sha256sum "$1" | cut -d' ' -f1; }

[[ -s "$genome" ]] || die "no genome $genome"
[[ -s "$genome.fai" ]] || die "no $genome.fai, which the sequence check reads"
[[ -s "$IMAGE_SRC" ]] || die "no STAR image $IMAGE_SRC"
got=$(sha "$genome")
[[ "$got" == "$GENOME_SHA256" ]] || die "$genome has SHA-256 $got, not $GENOME_SHA256 as its BUILD.yaml records"

started=$(date -u +%Y-%m-%dT%H:%M:%SZ)
start_s=$(date +%s)
mkdir "$work"
trap 'status=$?; (( status == 0 )) || echo "star index: stopped; $work is left for inspection" >&2' EXIT
cd "$work"

# Runs a shell command line and keeps it, as run, for README.md. Every path in it has been checked
# above to hold no single quote, and each is single-quoted in the line.
commands=()
run() {
  commands+=("$1")
  eval "$1" || die "this command failed (exit $?): $1"
}

run "mkdir images logs"
run "cp '$IMAGE_SRC' images/star.img"
image_sha256=$(sha images/star.img)
[[ "$image_sha256" == "$IMAGE_SHA256" ]] || die "$IMAGE_SRC has SHA-256 $image_sha256, not $IMAGE_SHA256"
in_image="apptainer exec --containall --cleanenv --bind '$REFS:$REFS:ro' --bind \"\$PWD\" --pwd \"\$PWD\" images/star.img"
run "$in_image STAR --version > logs/star_version.txt 2>&1"
star_reports=$(head -n 1 logs/star_version.txt | tr -d '[:space:]')
[[ "$star_reports" == "$STAR_VERSION" ]] || die "images/star.img reports STAR '$star_reports', not $STAR_VERSION"

# The genome reaches STAR as the stage gives it: a link in the working directory under its own
# file name, so genomeParameters.txt records the same --genomeFastaFiles as a run's index.
run "ln -s '$genome' '$genome_name'"
run "mkdir -p index_files"
timer=""
[[ -x /usr/bin/time ]] && timer="/usr/bin/time -v -o logs/time.txt "
run "${timer}$in_image STAR --runMode genomeGenerate --genomeDir index_files --genomeFastaFiles '$genome_name' --runThreadN $threads > logs/star_stdout.txt 2>&1"
run "rm -f index_files/Log.out"
run "mv Log.out logs/star_Log.out"
run "rm '$genome_name'"

for f in $EXPECTED_FILES; do
  [[ -s "index_files/$f" ]] || die "index_files/$f is missing or empty after STAR"
done
cut -f1,2 "$genome.fai" > logs/fai_name_length.txt
cmp -s logs/fai_name_length.txt index_files/chrNameLength.txt ||
  die "index_files/chrNameLength.txt does not hold the names and lengths of $genome.fai"
sequences=$(wc -l < index_files/chrNameLength.txt | tr -d ' ')
version_genome=$(awk '$1 == "versionGenome" {print $2}' index_files/genomeParameters.txt)

# Every staged index file's SHA-256, relative to this directory, in the form sha256sum writes.
files=()
while IFS= read -r f; do files+=("${f#./}"); done < <(find ./index_files -type f | LC_ALL=C sort)
for f in "${files[@]}"; do sha256sum "$f"; done > files.sha256
bytes=0
for f in "${files[@]}"; do bytes=$(( bytes + $(wc -c < "$f") )); done
finished=$(date -u +%Y-%m-%dT%H:%M:%SZ)
wall_s=$(( $(date +%s) - start_s ))
peak_rss_kb=$(awk -F': ' '/Maximum resident set size/ {print $2}' logs/time.txt 2>/dev/null || true)

{
  echo "slurm_job_id: ${SLURM_JOB_ID:-none}"
  echo "node: ${SLURMD_NODENAME:-$(uname -n)}"
  echo "cpus: $threads"
  echo "mem_per_node_mb: ${SLURM_MEM_PER_NODE:-unknown}"
  echo "user: $(id -un)"
  echo "started: $started"
  echo "finished: $finished"
  echo "wall_seconds: $wall_s"
  echo "peak_rss_kb: ${peak_rss_kb:-not measured (no /usr/bin/time)}"
  echo "apptainer: $(apptainer --version)"
} > job.txt

{
  echo "# Staged STAR $STAR_VERSION genome index of ROS_Cfam_1.0"
  echo
  echo "Written by \`build_star_index.sbatch\` in the same job as the files it describes. This is staging, not a build: the RAFT assistant verifies \`index_files/\`, copies it into \`canis_lupus_familiaris/ROS_Cfam_1.0/index/star-$STAR_VERSION/\` and writes its \`BUILD.yaml\` (RAF-M08)."
  echo
  echo "## Where it came from"
  echo
  echo "- Genome: \`$GENOME_REL\`, SHA-256 \`$GENOME_SHA256\`, verified before use. Reference root: \`$REFS\`."
  echo
  echo "## Software"
  echo
  echo "| image | copied from | SHA-256 | reports |"
  echo "| --- | --- | --- | --- |"
  echo "| \`$IMAGE_NAME\` | \`$IMAGE_SRC\` | \`$image_sha256\` | STAR $star_reports |"
  echo
  echo "## When and where"
  echo
  echo "- Started $started, finished $finished (UTC), $wall_s s; Slurm job ${SLURM_JOB_ID:-none} on \`${SLURMD_NODENAME:-$(uname -n)}\`, $threads CPUs; the rest is in \`job.txt\`."
  echo
  echo "## Commands, as run"
  echo
  echo "Run from inside this directory."
  echo
  echo '```bash'
  printf '%s\n' "${commands[@]}"
  echo '```'
  echo
  echo "## Checks"
  echo
  echo "- STAR reports $star_reports; genomeParameters.txt has versionGenome $version_genome."
  echo "- index_files/ holds $EXPECTED_FILES, none empty, and no Log.out."
  echo "- chrNameLength.txt equals columns 1 and 2 of the genome's .fai: $sequences sequences."
  echo
  echo "## What was staged"
  echo
  echo "In \`index_files/\`; each file's SHA-256 is in \`files.sha256\`, relative to this directory. ${#files[@]} files, $bytes bytes."
} > README.md

cd "$SETUP/.staging"
mv "$work" "$staging"
echo "star index: staged $staging: ${#files[@]} files, $bytes bytes; STAR $star_reports; $sequences sequences match the genome's .fai; record in $staging/README.md"
