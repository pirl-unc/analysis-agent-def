#!/usr/bin/env bash
# The small-input allele check for Hess_DH82_Neoantigen_2026 (DH82-L07, DH82-L11).
#
# Run on the host as step 2 of allele_check.sbatch, after pull_image.sh (step 1), or alone:
#   bash <setup>/projects/Hess_DH82_Neoantigen_2026/allele_check/run_allele_check.sh [VERSION]
# VERSION names a file in versions/: lens-v1.9.2 (the default, the version the run will
# use) or fork-point (MHCflurry 2.0.6 as the 2026-10-06 fork point ran it).
#
# Written and tested in the agent image (bash 5.3, uutils coreutils); runs on the host
# (GNU coreutils). It uses only forms the two treat alike: sha256sum takes file operands
# and never --check, and tests/test_run_allele_check.py puts a sha256sum that refuses
# every option first on PATH. It is shown to work on the host only by a host run.
#
# Runs tools/mhcflurry_allele_check.py inside that version's pinned MHCflurry image against
# the 20200611 model directory, once per allele spelling in allele_check.env. Refuses to
# start unless the peptide file has the SHA-256 allele_check.env pins, and unless
# pull_image.sh has built the image's SIF and its SHA-256 still matches the pull's record:
# this script fetches and converts nothing (2026-10-17). Creates
# ${ALLELE_CHECK_OUT_ROOT} on first use, if its parent exists, then
# ${ALLELE_CHECK_OUT_ROOT}/<UTC start time>_<VERSION>/, and never writes anywhere else:
#   record.tsv           what ran, on what, with which checksums, and how it ended
#   image_pull_record.tsv  the record of the pull that built the SIF this check ran
#   models.sha256        every file of the model directory
#   result/              the tool's output: allele_representation.tsv, supported_alleles.txt,
#                        versions.tsv, predictions/<label>.{input.csv,csv,log}
#   console.log          everything the container printed
# The directory is made read-only when the check ends, also when it is ended by SIGHUP,
# SIGINT or SIGTERM, after record.tsv's exit_status, ended_by and ended_at are written. Only
# SIGKILL (Slurm's memory kill) leaves no end; slurm_job_id names the job to ask sacct about.
# It judges no score.
set -euo pipefail

here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
setup=$(cd "$here/../../.." && pwd)
tool="$setup/tools/mhcflurry_allele_check.py"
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

missing=()
for name in ALLELE_CHECK_PEPTIDES ALLELE_CHECK_PEPTIDES_SHA256 MHCFLURRY_MODELS_DIR ALLELE_CHECK_OUT_ROOT; do
  [[ -n "${!name}" ]] || missing+=("$name")
done
if (( ${#missing[@]} )); then
  echo "allele check: not configured yet; empty in allele_check.env: ${missing[*]}" >&2
  exit 2
fi
[[ -f "$ALLELE_CHECK_PEPTIDES" ]] || { echo "allele check: no file $ALLELE_CHECK_PEPTIDES" >&2; exit 2; }
[[ -d "$MHCFLURRY_MODELS_DIR" ]] || { echo "allele check: no directory $MHCFLURRY_MODELS_DIR" >&2; exit 2; }
[[ -d "$(dirname "$ALLELE_CHECK_OUT_ROOT")" ]] || { echo "allele check: no directory $(dirname "$ALLELE_CHECK_OUT_ROOT")" >&2; exit 2; }
command -v apptainer >/dev/null || { echo "allele check: apptainer is not on PATH" >&2; exit 2; }

# The peptide file must be the one the Hess project recorded.
peptides_sha256=$(sha256sum "$ALLELE_CHECK_PEPTIDES" | cut -d' ' -f1)
if [[ "$peptides_sha256" != "$ALLELE_CHECK_PEPTIDES_SHA256" ]]; then
  echo "allele check: $ALLELE_CHECK_PEPTIDES has SHA-256 $peptides_sha256, not $ALLELE_CHECK_PEPTIDES_SHA256" >&2
  exit 2
fi

# The model directory must be the 20200611 release before anything else happens. Each
# file is hashed and compared here, in the same way as the peptide file above, rather
# than through `sha256sum --check`: the pin block's first and last lines are empty, and
# the host's GNU sha256sum calls them improperly formatted, which `--strict` turns into a
# refusal of a correct directory. The agent image's sha256sum (uutils) ignores them, so
# the check passed where it was written and failed where it runs (2026-10-08). `sha256sum
# FILE` means the same thing in both.
checked=0
while read -r want file; do
  [[ -n "$want" ]] || continue
  if [[ ! -f "$MHCFLURRY_MODELS_DIR/$file" ]]; then
    echo "allele check: $MHCFLURRY_MODELS_DIR is not models_class1_presentation.20200611: no $file" >&2
    exit 2
  fi
  got=$(sha256sum "$MHCFLURRY_MODELS_DIR/$file" | cut -d' ' -f1)
  if [[ "$got" != "$want" ]]; then
    echo "allele check: $MHCFLURRY_MODELS_DIR is not models_class1_presentation.20200611: $file has SHA-256 $got, not $want" >&2
    exit 2
  fi
  checked=$(( checked + 1 ))
done <<<"$MHCFLURRY_MODEL_PINS"
if (( checked == 0 )); then
  echo "allele check: MHCFLURRY_MODEL_PINS names no file, so the model directory was never checked" >&2
  exit 2
fi

# The image must have been pulled, completely, by pull_image.sh.
[[ -f "$sif" && -f "$sif.record.tsv" ]] || {
  echo "allele check: no pulled image $sif; run pull_image.sh $version first (allele_check.sbatch does)" >&2
  exit 2
}
sif_sha256_want=$(awk -F'\t' '$1 == "sif_sha256" { print $2 }' "$sif.record.tsv")
sif_sha256=$(sha256sum "$sif" | cut -d' ' -f1)
if [[ -z "$sif_sha256_want" || "$sif_sha256" != "$sif_sha256_want" ]]; then
  echo "allele check: $sif has SHA-256 $sif_sha256, not '${sif_sha256_want}' as $sif.record.tsv says" >&2
  exit 2
fi

# Only the last level is created: a mistyped parent fails above rather than making a tree.
[[ -d "$ALLELE_CHECK_OUT_ROOT" ]] || mkdir "$ALLELE_CHECK_OUT_ROOT"

started=$(date -u +%Y%m%dT%H%M%SZ)
out="$ALLELE_CHECK_OUT_ROOT/${started}_$version"
mkdir "$out"   # fails if a check started in the same second

record() { printf '%s\t%s\n' "$1" "$2" >>"$out/record.tsv"; }
child=""
ended_by="exit"
on_signal() {
  ended_by="signal $1"
  [[ -z "$child" ]] || kill -TERM "$child" 2>/dev/null || true
  exit $(( 128 + $2 ))
}
# Every way out after this point writes the end of the record and makes the directory
# read-only; only SIGKILL cannot.
on_exit() {
  local status=$?
  trap - EXIT HUP INT TERM
  record exit_status "$status"
  record ended_by "$ended_by"
  record ended_at "$(date -u +%Y%m%dT%H%M%SZ)"
  chmod -R a-w "$out"
  echo "allele check: exit $status; kept in $out"
}
printf 'key\tvalue\n' >"$out/record.tsv"
trap on_exit EXIT
trap 'on_signal HUP 1' HUP
trap 'on_signal INT 2' INT
trap 'on_signal TERM 15' TERM
record started_at "$started"
record host "$(hostname -f 2>/dev/null || hostname)"
record user "$(id -un)"
record slurm_job_id "${SLURM_JOB_ID:-none}"
record slurm_cpus_per_task "${SLURM_CPUS_PER_TASK:-none}"
record slurm_mem_per_node_mb "${SLURM_MEM_PER_NODE:-none}"
memory_facts >>"$out/record.tsv"
record setup_dir "$setup"
record setup_commit "$(git -C "$setup" rev-parse HEAD 2>/dev/null || echo unknown)"
record setup_uncommitted_changes "$(git -C "$setup" status --porcelain 2>/dev/null | wc -l)"
record run_allele_check.sh_sha256 "$(sha256sum "$here/run_allele_check.sh" | cut -d' ' -f1)"
record allele_check.env_sha256 "$(sha256sum "$here/allele_check.env" | cut -d' ' -f1)"
record version "$version"
record version_env_sha256 "$(sha256sum "$version_env" | cut -d' ' -f1)"
record module "$ALLELE_CHECK_MODULE"
record mhcflurry_allele_check.py_sha256 "$(sha256sum "$tool" | cut -d' ' -f1)"
record apptainer_version "$(apptainer --version)"
record image "$MHCFLURRY_IMAGE"
record image_sif "$sif"
record image_sif_sha256 "$sif_sha256"
record image_sif_sha256_verified TRUE
cp "$sif.record.tsv" "$out/image_pull_record.tsv"
record peptides_path "$ALLELE_CHECK_PEPTIDES"
record peptides_sha256 "$peptides_sha256"
record peptides_sha256_verified TRUE
record peptides_count "$(wc -l <"$ALLELE_CHECK_PEPTIDES")"
record models_dir "$MHCFLURRY_MODELS_DIR"
record models_pins_verified TRUE
(cd "$MHCFLURRY_MODELS_DIR" && find . -type f -print0 | sort -z | xargs -0 sha256sum) >"$out/models.sha256"

allele_args=()
for pair in "${ALLELE_CHECK_ALLELES[@]}"; do
  allele_args+=(--allele "$pair")
  record allele "$pair"
done

record container_started_at "$(date -u +%Y%m%dT%H%M%SZ)"
status=0
apptainer exec --containall --cleanenv \
  --bind "$MHCFLURRY_MODELS_DIR:/models:ro" \
  --bind "$ALLELE_CHECK_PEPTIDES:/input/peptides.txt:ro" \
  --bind "$setup/tools:/check:ro" \
  --bind "$out:/out" \
  "$sif" \
  python3 /check/mhcflurry_allele_check.py --module "$ALLELE_CHECK_MODULE" \
    --models /models --peptides /input/peptides.txt --out /out/result "${allele_args[@]}" \
  >"$out/console.log" 2>&1 &
child=$!
wait "$child" || status=$?
child=""

record container_exit_status "$status"
# The image installs MHCflurry from a source checkout, so its tag does not prove the version.
found_version=$(awk -F'\t' '$1 == "mhcflurry" { print $2 }' "$out/result/versions.tsv" 2>/dev/null || true)
record mhcflurry_version_expected "$MHCFLURRY_VERSION_EXPECTED"
record mhcflurry_version_found "${found_version:-unknown}"
record mhcflurry_version_matches "$([[ "$found_version" == "$MHCFLURRY_VERSION_EXPECTED" ]] && echo TRUE || echo FALSE)"
exit "$status"
