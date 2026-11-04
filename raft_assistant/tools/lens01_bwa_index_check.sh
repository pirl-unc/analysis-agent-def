#!/usr/bin/env bash
# lens01_bwa_index_check.sh: a read-only look at the long index tasks (bwa-mem2 and STAR, dog
# genome) of the lens_01 runs of Hess_DH82_Neoantigen_2026 on v0.1.4, launched 2026-10-17. Run it
# on a Longleaf login node, from any directory:
#
#   bash /proj/bgvincentlab/users/dbortone/raft_assistant_agent/tools/lens01_bwa_index_check.sh
#
# It prints five things and changes nothing:
#   1. which squeue the shell runs, and its version;
#   2. the Slurm accounting record of every index job the run's Nextflow logs name as submitted:
#      state, exit code, elapsed time, memory requested and peak memory (MaxRSS, batch step);
#   3. the queue exactly as Nextflow polls it (squeue -o '%i %t' -t all -p general -u <you>),
#      which came back empty at 23:09 and 23:29 UTC while the run had jobs running;
#   4. your jobs as squeue lists them without the partition filter;
#   5. every index task directory: .exitcode or none, and the last line of its .command.log.
#
# Written by the RAFT assistant on 2026-10-17. Tested in the agent image with stand-ins for
# sacct and squeue (tests/test_lens01_bwa_index_check.py); not yet run on the host.
set -u

PROJ="${LENS01_PROJECT:-/proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01/projects/lens_01}"
ME="$(id -un)"

echo "== 1. squeue"
type -a squeue
squeue --version

# Every bwa_mem2_index and star_index submission in the current and the previous .nextflow.log.
JOBS="$(cat "$PROJ"/logs/.nextflow.log* 2>/dev/null \
    | awk '/\[SLURM\] submitted process/ && /(bwa_mem2_index|star_index) \(/ {
               for (i = 1; i < NF; i++) if ($i == "jobId:") { sub(/;$/, "", $(i+1)); print $(i+1) } }' \
    | sort -u | awk 'BEGIN { ORS = "" } { print (NR > 1 ? "," : "") $0 } END { print "\n" }')"

echo
echo "== 2. Accounting record (sacct) of the index jobs: $JOBS"
if [ -n "$JOBS" ]; then
    sacct -j "$JOBS" -o JobID%16,JobName%10,State%14,ExitCode,Start,End,Elapsed,ReqMem,MaxRSS,NodeList%14 \
        || echo "sacct failed (exit $?)"
else
    echo "no index submissions found in $PROJ/logs"
fi

echo
echo "== 3. The queue as Nextflow polls it"
squeue --noheader -o '%i %t' -t all -p general -u "$ME" || echo "squeue failed (exit $?)"
echo "(end of Nextflow's view; empty here while section 4 lists running jobs is the fault)"

echo
echo "== 4. Your jobs, without the partition filter"
squeue -u "$ME" -o '%.10i %.9P %.3t %.10M %.4C %.8m %.40j' || echo "squeue failed (exit $?)"

echo
echo "== 5. Index task directories"
for sh in "$PROJ"/work/*/*/.command.sh; do
    [ -f "$sh" ] || continue
    if grep -q -E 'bwa-mem2 index|genomeGenerate' "$sh"; then
        d="$(dirname "$sh")"
        if [ -f "$d/.exitcode" ]; then code="$(cat "$d/.exitcode")"; else code="none"; fi
        last="$(tail -n 1 "$d/.command.log" 2>/dev/null)"
        echo "${d#"$PROJ"/work/}  exitcode=$code  last log line: $last"
    fi
done
exit 0
