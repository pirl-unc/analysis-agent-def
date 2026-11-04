#!/usr/bin/env bash
# Step 1 of the allele check for Hess_DH82_Neoantigen_2026: build the version's pinned
# MHCflurry image into a SIF once, so that the check (run_allele_check.sh, step 2) never
# fetches or converts anything, and a retry of the check does not redo the pull.
#
# Run on the host, normally through allele_check.sbatch:
#   bash <setup>/projects/Hess_DH82_Neoantigen_2026/allele_check/pull_image.sh [VERSION]
# VERSION names a file in versions/, as for run_allele_check.sh (default lens-v1.9.2).
#
# Written and tested in the agent image; it uses only the forms of sha256sum and df that GNU
# coreutils and uutils treat alike (RAF-AM02). Not yet run on the host (RAF-AM01).
#
# Exits 0 at once if the SIF is already there and its SHA-256 matches its record. Otherwise
# refuses to start (exit 2, nothing built) unless apptainer is on PATH, the apptainer root
# in allele_check.env exists, and its cache, tmp and images directories have the free space
# allele_check.env asks for. Then builds, writing only under that root:
#   images/<repo>_<digest>.sif.partial                   while the build runs
#   images/<repo>_<digest>.sif                           when it has finished
#   images/<repo>_<digest>.pull_<UTC start>.record.tsv   this attempt: what ran, and how it ended
#   images/<repo>_<digest>.pull_<UTC start>.console.log  everything apptainer printed
#   images/<repo>_<digest>.sif.record.tsv                a copy of the record, written last
# The last file is what makes the SIF usable: run_allele_check.sh refuses a SIF without it.
# Each attempt's record ends with exit_status, ended_by and ended_at, also when the job is
# ended by SIGHUP, SIGINT or SIGTERM. Only SIGKILL (Slurm's memory kill) leaves no end; the
# record's slurm_job_id then names the job whose accounting says why.
set -euo pipefail

here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
# shellcheck source=allele_check.env
source "$here/allele_check.env"

version="${1:-lens-v1.9.2}"
(( $# <= 1 )) || { echo "allele check: at most one argument, the version" >&2; exit 2; }
version_env="$here/versions/$version.env"
[[ "$version" =~ ^[A-Za-z0-9._-]+$ && -f "$version_env" ]] || {
  echo "allele check: no version '$version'; choose one of: $(cd "$here/versions" && ls *.env | sed 's/\.env$//' | tr '\n' ' ')" >&2
  exit 2
}
# shellcheck source=versions/lens-v1.9.2.env
source "$version_env"
# shellcheck source=image_sif.sh
source "$here/image_sif.sh"
sif=$(image_sif "$MHCFLURRY_IMAGE")

# Already pulled: verify, and do nothing else.
if [[ -e "$sif" || -e "$sif.record.tsv" ]]; then
  [[ -f "$sif" && -f "$sif.record.tsv" ]] || {
    echo "allele check: only one of $sif and $sif.record.tsv exists; move it aside and pull again" >&2
    exit 2
  }
  want=$(awk -F'\t' '$1 == "sif_sha256" { print $2 }' "$sif.record.tsv")
  got=$(sha256sum "$sif" | cut -d' ' -f1)
  if [[ -z "$want" || "$got" != "$want" ]]; then
    echo "allele check: $sif has SHA-256 $got, not '${want}' as $sif.record.tsv says; move both aside and pull again" >&2
    exit 2
  fi
  echo "allele check: image already pulled, SHA-256 verified: $sif"
  exit 0
fi

command -v apptainer >/dev/null || { echo "allele check: apptainer is not on PATH" >&2; exit 2; }
[[ -d "$ALLELE_CHECK_APPTAINER_ROOT" ]] || {
  echo "allele check: no directory $ALLELE_CHECK_APPTAINER_ROOT" >&2
  exit 2
}
# Only the last level is created, as for the output root.
for dir in "$ALLELE_CHECK_APPTAINER_CACHEDIR" "$ALLELE_CHECK_APPTAINER_TMPDIR" "$ALLELE_CHECK_IMAGE_DIR"; do
  [[ -d "$dir" ]] || mkdir "$dir"
done

# Free space before anything is fetched. `df -P -k DIR` is the one form relied on; it does
# not see a per-user quota.
free_kb() { df -P -k "$1" | awk 'NR == 2 { print $4 }'; }
short=()
for pair in "cache:$ALLELE_CHECK_APPTAINER_CACHEDIR:$ALLELE_CHECK_MIN_FREE_GB_CACHE" \
            "tmp:$ALLELE_CHECK_APPTAINER_TMPDIR:$ALLELE_CHECK_MIN_FREE_GB_TMP" \
            "images:$ALLELE_CHECK_IMAGE_DIR:$ALLELE_CHECK_MIN_FREE_GB_IMAGES"; do
  IFS=: read -r name dir need_gb <<<"$pair"
  have_kb=$(free_kb "$dir")
  [[ "$have_kb" =~ ^[0-9]+$ ]] || { echo "allele check: cannot read free space of $dir" >&2; exit 2; }
  if (( have_kb < need_gb * 1024 * 1024 )); then
    short+=("$name ($dir): $(( have_kb / 1024 / 1024 )) GB free, $need_gb GB needed")
  fi
done
if (( ${#short[@]} )); then
  printf 'allele check: not enough free space to pull:\n' >&2
  printf '  %s\n' "${short[@]}" >&2
  exit 2
fi

started=$(date -u +%Y%m%dT%H%M%SZ)
attempt="${sif%.sif}.pull_$started"
record_file="$attempt.record.tsv"
console="$attempt.console.log"
partial="$sif.partial"

record() { printf '%s\t%s\n' "$1" "$2" >>"$record_file"; }
child=""
ended_by="exit"
on_signal() {
  ended_by="signal $1"
  [[ -z "$child" ]] || kill -TERM "$child" 2>/dev/null || true
  exit $(( 128 + $2 ))
}
on_exit() {
  local status=$?
  trap - EXIT HUP INT TERM
  record exit_status "$status"
  record ended_by "$ended_by"
  record ended_at "$(date -u +%Y%m%dT%H%M%SZ)"
}
printf 'key\tvalue\n' >"$record_file"
trap on_exit EXIT
trap 'on_signal HUP 1' HUP
trap 'on_signal INT 2' INT
trap 'on_signal TERM 15' TERM

procs="${SLURM_CPUS_PER_TASK:-$(nproc)}"
record started_at "$started"
record host "$(hostname -f 2>/dev/null || hostname)"
record user "$(id -un)"
record slurm_job_id "${SLURM_JOB_ID:-none}"
record slurm_cpus_per_task "${SLURM_CPUS_PER_TASK:-none}"
record slurm_mem_per_node_mb "${SLURM_MEM_PER_NODE:-none}"
memory_facts >>"$record_file"
record pull_image.sh_sha256 "$(sha256sum "$here/pull_image.sh" | cut -d' ' -f1)"
record version "$version"
record image "$MHCFLURRY_IMAGE"
record apptainer_version "$(apptainer --version)"
record apptainer_conf_mksquashfs "$(grep -h -E '^[[:space:]]*mksquashfs' /etc/apptainer/apptainer.conf 2>/dev/null | tr '\n' ';' || true)"
record APPTAINER_CACHEDIR "$ALLELE_CHECK_APPTAINER_CACHEDIR"
record APPTAINER_TMPDIR "$ALLELE_CHECK_APPTAINER_TMPDIR"
for dir in "$ALLELE_CHECK_APPTAINER_CACHEDIR" "$ALLELE_CHECK_APPTAINER_TMPDIR" "$ALLELE_CHECK_IMAGE_DIR"; do
  record free_kb_at_start "$dir $(free_kb "$dir")"
done

# Cap mksquashfs's memory where this apptainer can pass it the option.
squash_args=()
build_help=$(apptainer build --help 2>&1 || true)
if [[ "$build_help" == *--mksquashfs-args* ]]; then
  squash_args=(--mksquashfs-args "-mem $ALLELE_CHECK_SQUASHFS_MEM -processors $procs")
  record mksquashfs_args "-mem $ALLELE_CHECK_SQUASHFS_MEM -processors $procs"
else
  record mksquashfs_args "none: apptainer build has no --mksquashfs-args"
fi

record build_started_at "$(date -u +%Y%m%dT%H%M%SZ)"
APPTAINER_CACHEDIR="$ALLELE_CHECK_APPTAINER_CACHEDIR" APPTAINER_TMPDIR="$ALLELE_CHECK_APPTAINER_TMPDIR" \
  apptainer build --force "${squash_args[@]}" "$partial" "$MHCFLURRY_IMAGE" >"$console" 2>&1 &
child=$!
status=0
wait "$child" || status=$?
child=""
record build_ended_at "$(date -u +%Y%m%dT%H%M%SZ)"
record build_exit_status "$status"
if (( status != 0 )); then
  echo "allele check: apptainer build exited $status; see $console" >&2
  exit "$status"
fi

sif_sha256=$(sha256sum "$partial" | cut -d' ' -f1)
mv "$partial" "$sif"
record sif "$sif"
record sif_sha256 "$sif_sha256"
record sif_bytes "$(wc -c <"$sif")"
on_exit
trap - EXIT
cp "$record_file" "$sif.record.tsv"
echo "allele check: image pulled: $sif"
