#!/usr/bin/env bash
# Write a read subset of the two clone RNA-seq FASTQ pairs of Hess_DH82_Neoantigen_2026, for a
# short lens_01 test run, under the names the LENS FASTQ lookup reads.
#
#   bash <setup>/projects/Hess_DH82_Neoantigen_2026/raft_setup/subset_reads.sh READ_PAIRS DEST_DIR
#
# For each File_Prefix of the sample sheet beside this directory (samples.tsv), it takes the first
# READ_PAIRS records of <prefix>_R1_001.fastq.gz and of <prefix>_R2_001.fastq.gz from SOURCE_DIR and
# writes DEST_DIR/<prefix>_1.fastq.gz and DEST_DIR/<prefix>_2.fastq.gz, the names utilities.nf
# (lens-v1.9.2) looks for in fq_dir. The first records of a NovaSeq file come from its first tiles;
# for RNA that is no bias by gene, but it is not a random sample.
# Refuses to start if any output exists; writes each to a .partial name first. Checks that each
# output holds 4 x READ_PAIRS lines and that the two files of a pair name the same reads in the
# same order. Writes DEST_DIR/SUBSET_RECORD.tsv: the sources, their sizes, the count, and the
# SHA-256 of every output. It changes nothing in SOURCE_DIR.
#
# Written and tested in the agent image (bash 5.3, uutils coreutils, gzip 1.14); runs on the host
# (GNU coreutils). It uses only forms the two treat alike: head -n, wc -l, sha256sum on file
# operands. It is shown to work on the host only by a host run (RAF-AM01).
set -euo pipefail

SOURCE_DIR="${SUBSET_SOURCE_DIR:-/proj/bgvincentlab/datasets/Hess_LINE1_2026/globus_downloads/rnaseq/NVS163A_Hess}"
here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
sheet="$here/../samples.tsv"

(( $# == 2 )) || { echo "subset reads: give READ_PAIRS and DEST_DIR" >&2; exit 2; }
pairs="$1"
dest="$2"
[[ "$pairs" =~ ^[1-9][0-9]*$ ]] || { echo "subset reads: READ_PAIRS must be a positive integer, not '$pairs'" >&2; exit 2; }
[[ -d "$dest" ]] || { echo "subset reads: no directory $dest" >&2; exit 2; }
[[ -f "$sheet" ]] || { echo "subset reads: no sample sheet $sheet" >&2; exit 2; }
lines=$(( pairs * 4 ))

col=$(head -n 1 "$sheet" | tr '\t' '\n' | grep -n -x 'File_Prefix' | cut -d: -f1)
[[ -n "$col" ]] || { echo "subset reads: no File_Prefix column in $sheet" >&2; exit 2; }
mapfile -t prefixes < <(tail -n +2 "$sheet" | cut -f "$col" | grep -v '^$')
(( ${#prefixes[@]} )) || { echo "subset reads: no rows in $sheet" >&2; exit 2; }

for prefix in "${prefixes[@]}"; do
  for r in 1 2; do
    [[ -f "$SOURCE_DIR/${prefix}_R${r}_001.fastq.gz" ]] || { echo "subset reads: no file $SOURCE_DIR/${prefix}_R${r}_001.fastq.gz" >&2; exit 2; }
    for out in "$dest/${prefix}_${r}.fastq.gz" "$dest/${prefix}_${r}.fastq.gz.partial"; do
      [[ ! -e "$out" ]] || { echo "subset reads: $out exists; move it aside first" >&2; exit 2; }
    done
  done
done
[[ ! -e "$dest/SUBSET_RECORD.tsv" ]] || { echo "subset reads: $dest/SUBSET_RECORD.tsv exists; move it aside first" >&2; exit 2; }

read_names() { zcat "$1" | awk 'NR % 4 == 1 { print $1 }'; }

for prefix in "${prefixes[@]}"; do
  for r in 1 2; do
    src="$SOURCE_DIR/${prefix}_R${r}_001.fastq.gz"
    out="$dest/${prefix}_${r}.fastq.gz"
    echo "subset reads: $src -> $out ($pairs records)"
    # head ends the pipe early, so zcat exits on SIGPIPE; the line count below is the check.
    set +o pipefail
    zcat "$src" | head -n "$lines" | gzip -1 > "$out.partial"
    set -o pipefail
    got=$(zcat "$out.partial" | wc -l | tr -d ' ')
    [[ "$got" == "$lines" ]] || { echo "subset reads: $out.partial has $got lines, not $lines; $src is shorter or unreadable" >&2; exit 1; }
    mv "$out.partial" "$out"
  done
  if ! cmp -s <(read_names "$dest/${prefix}_1.fastq.gz") <(read_names "$dest/${prefix}_2.fastq.gz"); then
    echo "subset reads: ${prefix}_1 and ${prefix}_2 do not name the same reads in the same order" >&2
    exit 1
  fi
done

{
  printf 'written_at\t%s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)"
  printf 'host\t%s\n' "$(hostname)"
  printf 'read_pairs\t%s\n' "$pairs"
  printf 'source_dir\t%s\n' "$SOURCE_DIR"
  for prefix in "${prefixes[@]}"; do
    for r in 1 2; do
      src="$SOURCE_DIR/${prefix}_R${r}_001.fastq.gz"
      printf 'source_bytes\t%s\t%s\n' "${prefix}_R${r}_001.fastq.gz" "$(wc -c < "$src" | tr -d ' ')"
    done
  done
  for prefix in "${prefixes[@]}"; do
    for r in 1 2; do
      printf 'sha256\t%s\n' "$(cd "$dest" && sha256sum "${prefix}_${r}.fastq.gz" | tr -s ' ' '\t')"
    done
  done
} > "$dest/SUBSET_RECORD.tsv"
echo "subset reads: done; ${#prefixes[@]} pair(s) of $pairs records in $dest; record $dest/SUBSET_RECORD.tsv"
