#!/usr/bin/env bash
#SBATCH --job-name=dh82_allele_check
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=01:00:00
#SBATCH --output=/proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/allele_checks/slurm-%j.out
# The allele check for Hess_DH82_Neoantigen_2026 as one batch job, so that a dropped
# connection cannot end it and Slurm's accounting says how it ended. Submitted by the user,
# from the setup directory:
#   sbatch projects/Hess_DH82_Neoantigen_2026/allele_check/allele_check.sbatch [VERSION]
#
# Step 1, pull_image.sh, builds the image's SIF, or verifies it and returns at once when an
# earlier job built it. Step 2, run_allele_check.sh, runs the check on that SIF. A retry
# therefore repeats only what did not finish.
#
# 16 GB holds both steps with room: mksquashfs is capped at 4 GB (allele_check.env), and the
# check's prediction is under 4 GB. Predictions, not measurements; sacct's MaxRSS for this
# job is the measurement.
set -euo pipefail

# Slurm runs a copy of this file, so it finds the scripts from the directory it was
# submitted from, not from its own path.
setup="${SLURM_SUBMIT_DIR:-$PWD}"
check="$setup/projects/Hess_DH82_Neoantigen_2026/allele_check"
[[ -f "$check/pull_image.sh" && -f "$check/run_allele_check.sh" ]] || {
  echo "allele check: submit from the setup directory; no $check/pull_image.sh" >&2
  exit 2
}
echo "allele check: job ${SLURM_JOB_ID:-none} on $(hostname), step 1: pull"
bash "$check/pull_image.sh" "$@"
echo "allele check: step 2: check"
bash "$check/run_allele_check.sh" "$@"
