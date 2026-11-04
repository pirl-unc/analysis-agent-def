#!/usr/bin/env bash
# link_star_alignments.sh: keep the RNA alignments of lens_01's run silly_kirch as files, by hard
# link out of the run's work/ task directories, and verify each against the SHA-256 taken by the
# RAFT assistant on 2026-10-20. Run it on a Longleaf node, from any directory:
#
#   bash /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/star_alignments/link_star_alignments.sh /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01
#
# The argument is the RAFT root that holds projects/lens_01/. The files and the task directory
# each comes from are in star_alignments.silly_kirch.tsv beside this script, named from the trace
# trace-20261019-34200475.txt, not found by search. For each clone: the coordinate-sorted genome
# BAM that every later step reads (star_samtools_sort), its index (samtools_index_rna), STAR's
# splice junction table SJ.out.tab and its Log.final.out. It writes one directory,
# <root>/star_alignments.silly_kirch/, holding a hard link per file, SHA256SUMS, SOURCES.tsv
# (each link's source in work/ and its inode) and README.md, the store's origin record
# (artifact_contract.md, "A declared input that is a kept download carries that download's origin
# record"). It changes nothing in work/.
#
# A second argument names the store directory in place of <root>/star_alignments.silly_kirch, for
# a rebuild after the v0.1.5 reassembly has moved the run's root to lens_01.v0.1.4-assembly-20261017
# and the store back to lens_01/star_alignments.silly_kirch (docs/Hess_DH82_Neoantigen_2026.md).
#
#   --readme-only <root> [<store>]   write README.md into a store this script made, and nothing
#                                    else: it checks each file's inode against SOURCES.tsv and
#                                    SHA256SUMS against the table, reads no file's bytes, and
#                                    leaves the links, SHA256SUMS and SOURCES.tsv as they are.
#
# Run again, it keeps links that already name the same file and refuses any other file in the way.
# Reading the 10.4 GB takes about two minutes at 150 MB/s; --readme-only takes under a second.
#
# Written by the RAFT assistant on 2026-10-20 and tested in the agent image on a stand-in run
# (tests/test_link_star_alignments.py). The link mode ran on the host on 2026-10-20 (the store
# exists); --readme-only has not yet run there.
set -euo pipefail

die() { echo "link_star_alignments: $*" >&2; exit 2; }

README_ONLY=0
if [ "${1:-}" = --readme-only ]; then README_ONLY=1; shift; fi
[ $# -eq 1 ] || [ $# -eq 2 ] \
  || die "usage: link_star_alignments.sh [--readme-only] <raft root holding projects/lens_01> [<store directory>]"
ROOT="${1%/}"
HERE="$(cd "$(dirname "$0")" && pwd)"
TABLE="$HERE/star_alignments.silly_kirch.tsv"
WORK="$ROOT/projects/lens_01/work"
DEST="${2:-$ROOT/star_alignments.silly_kirch}"
DEST="${DEST%/}"

[ -f "$TABLE" ] || die "no table at $TABLE"

# The origin record. Every value below is read from silly_kirch's own records: the provenance
# capture provenance/lens_01/silly_kirch-20261020T002744Z/ (about.tsv, nextflow_versions.tsv,
# modules.tsv, images.tsv, records/trace-20261019-34200475.txt) and each task's .command.run.
write_readme() {
  local made
  made="$(date -u -r "$DEST/SOURCES.tsv" +%Y-%m-%dT%H:%M:%SZ)"
  cat > "$DEST/README.md.new" <<EOF
# star_alignments.silly_kirch: the RNA alignments of lens_01's run silly_kirch

The STAR alignments of the two Hess DH82 clones, 9-15 and PN62, as the LENS run \`silly_kirch\` of RAFT project \`lens_01\` wrote them. Eight files: for each clone, the coordinate-sorted genome BAM, its index, STAR's splice junction table (\`SJ.out.tab\`) and STAR's \`Log.final.out\`.

## The files are hard links into the run's own work directory

- Each file here is a second name (a hard link) for the file the Nextflow task wrote in the run's \`work/\`, not a copy. \`SOURCES.tsv\` gives each file's inode, which is the inode of its source, so this directory takes no extra disk.
- Deleting the run's \`work/\` leaves these files intact. A write into a work file (a later run in that run directory with \`--delete-intermediates\`) changes the file here too; \`SHA256SUMS\` would then fail.

## Where they came from

- **Source:** the RAFT run directory \`$ROOT\`, run \`silly_kirch\` of project \`lens_01\`, its \`projects/lens_01/work/\`. The task directory of each file is in \`SOURCES.tsv\`, relative to that RAFT root. The v0.1.5 reassembly of 2026-10-20 (\`docs/Hess_DH82_Neoantigen_2026.md\` in the RAFT assistant's repository, "The first v0.1.5 run of \`lens_01\`") moves the RAFT root of silly_kirch to \`/proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01.v0.1.4-assembly-20261017\` and puts this directory back at \`/proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01/star_alignments.silly_kirch\`, so the paths of the eight files do not change. After that move, the paths in \`SOURCES.tsv\` are under the \`lens_01.v0.1.4-assembly-20261017\` directory.
- **Run:** \`silly_kirch\`, started 2026-10-19 09:30:00 host time, status \`OK\`, 1h 4m 12s; Nextflow session \`bc8339cc-fb37-4846-987b-22d2f540d694\`, script revision \`238fd6769103fbf39c0dbaa66a6b8bb3\`. Trace: \`records/trace-20261019-34200475.txt\` of the capture below.
- **Run's provenance record:** \`provenance/lens_01/silly_kirch-20261020T002744Z/\` in the same RAFT root as the run (captured 2026-10-20T00:27:44Z by \`capture_run_provenance.sh\`).
- **Workflow release:** the lab's canine LENS workflows release \`v0.1.4\`, \`/proj/bgvincentlab/users/dbortone/agent_work/analysis_agent_def/shared_resources/workflows/versions/v0.1.4\`, LENS 1.9.2.
- **Toolchain:** RAFT v1.5.2 (commit \`f006cdb\`); Nextflow 26.04.6 on OpenJDK 21.0.12.1. Modules: \`star\` at \`a8eb61e2f566d27e3ef8ee6fa24fa07dc8076c1a\`, \`samtools\` at \`fffe73b19f902de381c03ebfec233cb29737adcc\`.
- **Images, by task:**

| task (trace name) | files here | image | image file SHA-256 |
|---|---|---|---|
| \`star_map\` | \`*.SJ.out.tab\`, \`*.Log.final.out\` | \`quay.io/biocontainers/star:2.7.10a--h9ee0642_0\` (STAR 2.7.10a) | \`b2b614865a85c28774f7d424cf7942b2985de937618e731ba1ae86dfb7ee42a0\` |
| \`star_samtools_sort\` | \`*.star_aligned.sorted.bam\` | \`quay.io/biocontainers/samtools:1.21--h96c455f_1\` (samtools 1.21) | \`8422c24babe8e25d3f7b62c73a38f9ec4c9b7abfc5565f5e6e5569cb7f78e18e\` |
| \`samtools_index_rna\` | \`*.star_aligned.sorted.bam.bai\` | the same samtools image | the same |

- **Not in the run's records:** the registry digest of either image (the capture's \`images.tsv\` holds \`-\` in its \`reference_digest\` column for both). The SHA-256 above is of the \`.img\` file the run used.
- **Store made:** $made (UTC), by this script; checksums taken by the RAFT assistant on 2026-10-20 from the run's own files.
- **Record written:** $(date -u +%Y-%m-%dT%H:%M:%SZ) (UTC), by this script.

## The command that makes this directory again

From any directory on a Longleaf node. It reads only the run's \`work/\`, so that must still exist; it keeps links that already name the same file and verifies every checksum (about two minutes). Before the v0.1.5 reassembly:

\`\`\`
bash /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/star_alignments/link_star_alignments.sh /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01
\`\`\`

After it:

\`\`\`
bash /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/star_alignments/link_star_alignments.sh /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01.v0.1.4-assembly-20261017 /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01/star_alignments.silly_kirch
\`\`\`

The script and the table it reads (\`star_alignments.silly_kirch.tsv\`, each file's task directory, size and SHA-256) are in the RAFT assistant's Git repository beside each other.

## The other two files

- **\`SHA256SUMS\`:** the SHA-256 of each of the eight files, in \`sha256sum -c\` form. Check with \`cd\` into this directory and \`sha256sum -c SHA256SUMS\`.
- **\`SOURCES.tsv\`:** one row per file: its name here, the clone, the Nextflow task that wrote it, its path in the run's work directory relative to the RAFT root, its inode, and its size in bytes.
EOF
  mv "$DEST/README.md.new" "$DEST/README.md"
}

if [ "$README_ONLY" = 1 ]; then
  [ -f "$DEST/SOURCES.tsv" ] && [ -f "$DEST/SHA256SUMS" ] || die "$DEST has no SOURCES.tsv and SHA256SUMS: not a store this script made"
  n=0
  while IFS=$'\t' read -r name clone task source inode size; do
    [ "$name" = name ] && continue
    [ -f "$DEST/$name" ] || die "$DEST/$name is missing"
    [ "$(stat -c %i "$DEST/$name")" = "$inode" ] || die "$DEST/$name is not inode $inode, the one SOURCES.tsv records"
    [ "$(stat -c %s "$DEST/$name")" = "$size" ] || die "$DEST/$name is not $size bytes, the size SOURCES.tsv records"
    n=$((n + 1))
  done < "$DEST/SOURCES.tsv"
  while IFS=$'\t' read -r clone task work_dir file name size sum; do
    [ "$clone" = clone ] && continue
    grep -qxF "$sum  $name" "$DEST/SHA256SUMS" || die "SHA256SUMS does not hold $sum for $name, as the table does"
  done < "$TABLE"
  write_readme
  echo "link_star_alignments: README.md written in $DEST; its $n files and SHA256SUMS left as they were"
  exit 0
fi

[ -d "$WORK" ] || die "no work directory at $WORK"

# Check every source before making anything, so a missing or changed file leaves no half folder.
n=0
while IFS=$'\t' read -r clone task work_dir file name size sum; do
  [ "$clone" = clone ] && continue
  src="$WORK/$work_dir/$file"
  [ -f "$src" ] && [ ! -L "$src" ] || die "$src is missing or is not a regular file ($clone $task)"
  have="$(stat -c %s "$src")"
  [ "$have" = "$size" ] || die "$src has $have bytes, not $size: not the file silly_kirch wrote"
  n=$((n + 1))
done < "$TABLE"

mkdir -p "$DEST"
: > "$DEST/SHA256SUMS.new"
printf 'name\tclone\ttask\tsource\tinode\tsize\n' > "$DEST/SOURCES.tsv.new"
while IFS=$'\t' read -r clone task work_dir file name size sum; do
  [ "$clone" = clone ] && continue
  src="$WORK/$work_dir/$file"
  dst="$DEST/$name"
  if [ -e "$dst" ]; then
    [ "$(stat -c %i "$dst")" = "$(stat -c %i "$src")" ] \
      || die "$dst exists and is not a hard link to $src; move it away and run again"
  else
    ln "$src" "$dst"
  fi
  printf '%s  %s\n' "$sum" "$name" >> "$DEST/SHA256SUMS.new"
  printf '%s\t%s\t%s\t%s\t%s\t%s\n' "$name" "$clone" "$task" "projects/lens_01/work/$work_dir/$file" \
    "$(stat -c %i "$dst")" "$size" >> "$DEST/SOURCES.tsv.new"
done < "$TABLE"
mv "$DEST/SHA256SUMS.new" "$DEST/SHA256SUMS"
mv "$DEST/SOURCES.tsv.new" "$DEST/SOURCES.tsv"
write_readme

(cd "$DEST" && sha256sum -c SHA256SUMS) || die "a checksum does not match; the files differ from what silly_kirch wrote"
echo "link_star_alignments: $n files in $DEST, hard links into silly_kirch's work/, SHA-256 verified, README.md written"
