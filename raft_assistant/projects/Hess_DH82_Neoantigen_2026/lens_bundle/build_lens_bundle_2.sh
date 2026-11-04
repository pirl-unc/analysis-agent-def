#!/usr/bin/env bash
# Builds the snpEff database of the canine LENS bundle lens_bundle/ensembl-116-107-2, whose
# transcript names carry no version (the user's option (a) of 2026-10-19), into a staging
# directory outside the store, checks it against lens_01 run silly_kirch's own files, and records
# how, in one action (download-provenance DLP-R07).
#
# Run on the host, as one command, naming the lab's reference root:
#   bash <setup>/projects/Hess_DH82_Neoantigen_2026/lens_bundle/build_lens_bundle_2.sh REFS
#
# It writes <setup>/.staging/${STAGING_NAME}, which must not exist yet. Nothing is written
# under REFS, and nothing in the run directory: the RAFT assistant verifies the staged files and
# copies them into the store in a later session, with BUILD.yaml (RAF-M08).
#
# Why: the database of ensembl-116-107-1 names transcripts ENSCAFT00845000212.1, because
# snpEff 5.4 appends the GTF's transcript_version to transcript_id, while Salmon names them
# ENSCAFT00845000212, from the gffread FASTA of the same GTF. lenstools filter-expressed-variants
# compares the two as strings, so silly_kirch kept no SNV and no indel.
#
# What it does:
#   - refuses to start unless the genome and the 107 annotation have the SHA-256 their
#     BUILD.yaml records, and the decompressed annotation is the GTF inside ensembl-116-107-1;
#   - pulls the snpEff image of ensembl-116-107-1 by digest and refuses one whose snpEff.jar
#     is not the pinned one;
#   - writes the GTF snpEff builds from: the annotation decompressed, with
#     ' transcript_version "N";' removed from every line, and refuses it unless it has the
#     parent's line count, no transcript_version left, the pinned count of changed lines and
#     the pinned SHA-256;
#   - builds the database exactly as ensembl-116-107-1's was built (snpEff build -gtf22
#     -noCheckCds -noCheckProtein, the 116 FASTA, the same snpEff.config line);
#   - the check: annotates each clone's supplied VCF from silly_kirch with the new database,
#     by the command snpeff.nf runs, then with snpeff_salmon_name_match.py requires that
#       every record's ANN equals silly_kirch's with the version removed from each transcript,
#       and nothing else changed;
#       every transcript named is a Name in the clone's quant.sf;
#       the expression filter would keep the pinned number of SNV and indel positions
#       (86 and 40 for 9-15, 87 and 40 for PN62).
# Only the snpEff database is staged. The GTF, the two proteomes and the two BEDs of
# ensembl-116-107-1 do not change, so the run keeps reading them from there.
#
# The work is done in <staging>.incomplete and renamed only when every step and every check
# has passed and README.md is written. On a failure the .incomplete directory is left for
# inspection, and the next run refuses to start until it is removed.
#
# Written in the agent image, which has no apptainer or snpEff: tests/test_build_lens_bundle_2.py
# runs it with a stand-in for apptainer and with a sha256sum that refuses every option. The real
# pull and the real snpEff are shown to work only by a host run. Host requirements: bash 4.4 or
# later, apptainer, gzip, GNU sed, python3 (3.6 or later), GNU coreutils, network access to quay.io.
set -euo pipefail

here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
script="$here/$(basename "${BASH_SOURCE[0]}")"
setup=$(cd "$here/../../.." && pwd)
# shellcheck source=lens_bundle_2.env
source "$here/lens_bundle_2.env"
matcher="$setup/tools/snpeff_salmon_name_match.py"

die() { echo "lens bundle 2: $*" >&2; exit 2; }

(( $# == 1 )) || die "one argument: the lab's reference root, as an absolute path"
refs=${1%/}
[[ "$refs" == /* ]] || die "'$1' is not an absolute path"
[[ "$refs" != *\'* ]] || die "'$1' holds a single quote"
command -v apptainer >/dev/null || die "apptainer is not on PATH"
for tool in gzip sed grep wc cut sha256sum find python3; do
  command -v "$tool" >/dev/null || die "$tool is not on PATH"
done
heap=${SNPEFF_XMX_GB:-16}
[[ "$heap" =~ ^[1-9][0-9]*$ ]] || die "SNPEFF_XMX_GB='$heap' is not a whole number of GB"
[[ -s "$matcher" ]] || die "no $matcher"

staging="$setup/.staging/$STAGING_NAME"
work="$staging.incomplete"
[[ "$staging" != *\'* ]] || die "$staging holds a single quote"
[[ -d "$setup/.staging" ]] || die "no directory $setup/.staging; create it first"
[[ ! -e "$staging" ]] || die "$staging already exists; it is the staged bundle of an earlier run"
[[ ! -e "$work" ]] || die "$work is left from a run that failed; inspect it, remove it, and run again"

sha() { sha256sum "$1" | cut -d' ' -f1; }

# The parents must be the builds the store records before anything else happens.
genome="$refs/$GENOME_FILE"
gtf="$refs/$GTF_FILE"
for pair in "$genome $GENOME_SHA256" "$gtf $GTF_SHA256"; do
  file=${pair% *} want=${pair##* }
  [[ -s "$file" ]] || die "no parent file $file"
  got=$(sha "$file")
  [[ "$got" == "$want" ]] || die "$file has SHA-256 $got, not $want as its BUILD.yaml records"
done
# And the run's files the check reads must be there.
clones=()
for clone in $CHECK_CLONES; do
  key=${clone//-/_}
  for kind in INPUT ANNOT SNVS INDELS QUANT KEPT_SNVS KEPT_INDELS; do
    var="CHECK_${key}_$kind"
    [[ -n "${!var:-}" ]] || die "lens_bundle_2.env sets no $var"
  done
  for kind in INPUT ANNOT SNVS INDELS QUANT; do
    var="CHECK_${key}_$kind"
    [[ -s "$CHECK_WORK/${!var}" ]] || die "no run file $CHECK_WORK/${!var} ($var)"
    [[ "$CHECK_WORK/${!var}" != *\'* ]] || die "$CHECK_WORK/${!var} holds a single quote"
  done
  clones+=("$clone")
done
(( ${#clones[@]} )) || die "lens_bundle_2.env names no clone in CHECK_CLONES"

started=$(date -u +%Y-%m-%dT%H:%M:%SZ)
mkdir "$work"
trap 'status=$?; (( status == 0 )) || echo "lens bundle 2: stopped; $work is left for inspection" >&2' EXIT
cd "$work"

# Runs a shell command line and keeps it, as run, for README.md. Every path in it has been
# checked above to hold no single quote, and each is single-quoted in the line.
commands=()
run() {
  commands+=("$1")
  eval "$1" || die "this command failed (exit $?): $1"
}
nonempty() {
  [[ -s "$1" ]] || die "$1 is empty or missing after: ${commands[-1]}"
}

g=$SNPEFF_GENOME
db="bundle/snpeff/$g"
exec_in() { echo "apptainer exec --containall --cleanenv --bind \"\$PWD\" --pwd \"\$PWD\" images/$1.sif"; }

run "mkdir images bundle logs tmp check"

run "apptainer pull --disable-cache images/snpeff.sif 'docker://${SNPEFF_IMAGE%:*}@$SNPEFF_DIGEST' > logs/pull_snpeff.log 2>&1"
nonempty images/snpeff.sif
run "$(exec_in snpeff) snpEff -version > logs/snpeff_version.txt 2>&1"
snpeff_version=$(head -n 1 logs/snpeff_version.txt)
run "$(exec_in snpeff) cat '$SNPEFF_JAR_IN_IMAGE' > tmp/snpEff.jar"
nonempty tmp/snpEff.jar
jar_sha256=$(sha tmp/snpEff.jar)
[[ "$jar_sha256" == "$SNPEFF_JAR_SHA256" ]] ||
  die "images/snpeff.sif holds snpEff.jar with SHA-256 '$jar_sha256', not $SNPEFF_JAR_SHA256"
run "$(exec_in snpeff) java -version > logs/java_version.txt 2>&1"
java_version=$(head -n 1 logs/java_version.txt)

# The GTF snpEff builds from, and its checks.
run "gzip -dc '$gtf' > tmp/parent.gtf"
nonempty tmp/parent.gtf
[[ "$(sha tmp/parent.gtf)" == "$GTF_UNCOMPRESSED_SHA256" ]] ||
  die "the decompressed annotation is not the GTF of ensembl-116-107-1 ($GTF_UNCOMPRESSED_SHA256)"
parent_lines=$(wc -l < tmp/parent.gtf | tr -d ' ')
versioned_lines=$(grep -c 'transcript_version "' tmp/parent.gtf || true)
[[ "$versioned_lines" == "$GTF_TRANSCRIPT_VERSION_LINES" ]] ||
  die "the annotation has $versioned_lines lines with transcript_version, not $GTF_TRANSCRIPT_VERSION_LINES"
run "mkdir -p '$db'"
run "sed 's/ transcript_version \"[0-9][0-9]*\";//' tmp/parent.gtf > '$db/genes.gtf'"
nonempty "$db/genes.gtf"
genes_lines=$(wc -l < "$db/genes.gtf" | tr -d ' ')
[[ "$genes_lines" == "$parent_lines" ]] || die "$db/genes.gtf has $genes_lines lines, the parent $parent_lines"
left=$(grep -c 'transcript_version' "$db/genes.gtf" || true)
[[ "$left" == 0 ]] || die "$db/genes.gtf still has transcript_version on $left lines"
genes_sha256=$(sha "$db/genes.gtf")
[[ "$genes_sha256" == "$GENES_GTF_SHA256" ]] ||
  die "$db/genes.gtf has SHA-256 $genes_sha256, not $GENES_GTF_SHA256 as the RAFT assistant's sed gave"

# The database, as ensembl-116-107-1's, with the config the run reads inside its directory.
run "printf '%s\\n' '$g.genome : $SNPEFF_ORGANISM' > '$db/snpEff.config'"
run "gzip -dc '$genome' > '$db/sequences.fa'"
nonempty "$db/sequences.fa"
run "$(exec_in snpeff) snpEff -Xmx${heap}g build -gtf22 -v '$g' -dataDir \"\$PWD/bundle/snpeff\" -noCheckCds -noCheckProtein -c '$db/snpEff.config' > logs/snpeff_build.log 2>&1"
nonempty "$db/snpEffectPredictor.bin"
run "rm -f '$db/genes.gtf' '$db/sequences.fa' tmp/parent.gtf tmp/snpEff.jar"
run "rmdir tmp"

# The check against silly_kirch. Each clone's supplied VCF is copied in and annotated by the
# command snpeff.nf runs (snpEff ann <genome> <vcf> -noShiftHgvs -c <db>/snpEff.config -dataDir
# <dir holding db>), from inside check/, so its statistics files stay there.
run "cp '$matcher' snpeff_salmon_name_match.py"
check_rows=()
for clone in "${clones[@]}"; do
  key=${clone//-/_}
  input="CHECK_${key}_INPUT" annot="CHECK_${key}_ANNOT" snvs="CHECK_${key}_SNVS"
  indels="CHECK_${key}_INDELS" quant="CHECK_${key}_QUANT"
  kept_snvs="CHECK_${key}_KEPT_SNVS" kept_indels="CHECK_${key}_KEPT_INDELS"
  run "mkdir 'check/$clone'"
  run "cp '$CHECK_WORK/${!input}' 'check/$clone/supplied_som_vars.vcf'"
  run "apptainer exec --containall --cleanenv --env '_JAVA_OPTIONS=-Xmx${heap}g' --bind \"\$PWD\" --pwd \"\$PWD/check/$clone\" images/snpeff.sif snpEff ann '$g' supplied_som_vars.vcf -noShiftHgvs -c \"\$PWD/$db/snpEff.config\" -dataDir \"\$PWD/bundle/snpeff\" > 'check/$clone/supplied_som_vars.annot.vcf' 2> 'logs/check_${clone}_snpeff_ann.log'"
  nonempty "check/$clone/supplied_som_vars.annot.vcf"
  run "python3 snpeff_salmon_name_match.py --label '$clone all' --records '$CHECK_WORK/${!annot}' --annotated 'check/$clone/supplied_som_vars.annot.vcf' --compare '$CHECK_WORK/${!annot}' --quant '$CHECK_WORK/${!quant}' > 'check/$clone/all.txt'"
  run "python3 snpeff_salmon_name_match.py --label '$clone snvs' --records '$CHECK_WORK/${!snvs}' --annotated 'check/$clone/supplied_som_vars.annot.vcf' --compare '$CHECK_WORK/${!snvs}' --quant '$CHECK_WORK/${!quant}' --expect-kept '${!kept_snvs}' > 'check/$clone/snvs.txt'"
  run "python3 snpeff_salmon_name_match.py --label '$clone indels' --records '$CHECK_WORK/${!indels}' --annotated 'check/$clone/supplied_som_vars.annot.vcf' --compare '$CHECK_WORK/${!indels}' --quant '$CHECK_WORK/${!quant}' --expect-kept '${!kept_indels}' > 'check/$clone/indels.txt'"
  for part in all snvs indels; do
    while IFS= read -r line; do check_rows+=("$line"); done < "check/$clone/$part.txt"
  done
done

# Every staged bundle file's SHA-256, relative to bundle/, in the form sha256sum writes.
files=()
while IFS= read -r f; do files+=("${f#./}"); done < <(cd bundle && find . -type f | LC_ALL=C sort)
(( ${#files[@]} )) || die "bundle/ holds no file"
(cd bundle && for f in "${files[@]}"; do sha256sum "$f"; done) > files.sha256
snpeff_sif_sha256=$(sha images/snpeff.sif)
finished=$(date -u +%Y-%m-%dT%H:%M:%SZ)
script_sha256=$(sha "$script")
env_sha256=$(sha "$here/lens_bundle_2.env")
matcher_sha256=$(sha snpeff_salmon_name_match.py)
build_summary=$(grep -iE 'genes|transcripts|protein coding|chromosomes' logs/snpeff_build.log | tail -n 12 || true)

{
  echo "# Staged snpEff database of the canine LENS bundle lens_bundle/ensembl-116-107-2"
  echo
  echo "Written by \`build_lens_bundle_2.sh\` in the same action as the files it describes. This is staging, not a build: the RAFT assistant verifies \`bundle/\`, copies it into \`canis_lupus_familiaris/ROS_Cfam_1.0/lens_bundle/ensembl-116-107-2/\` and writes its \`BUILD.yaml\` (RAF-M08)."
  echo
  echo "## Where it came from"
  echo
  echo "- Genome: \`$GENOME_FILE\`, SHA-256 \`$GENOME_SHA256\`, verified before use."
  echo "- Annotation: \`$GTF_FILE\`, SHA-256 \`$GTF_SHA256\`, verified before use; decompressed, SHA-256 \`$GTF_UNCOMPRESSED_SHA256\`, the GTF of ensembl-116-107-1."
  echo "- The GTF snpEff built from: the decompressed annotation with ' transcript_version \"N\";' removed from $versioned_lines of its $parent_lines lines; SHA-256 \`$genes_sha256\`, the pinned one; removed after the build."
  echo "- Reference root: \`$refs\`."
  echo
  echo "## Software"
  echo
  echo "| image | pulled by digest | .sif SHA-256 | reports |"
  echo "| --- | --- | --- | --- |"
  echo "| \`$SNPEFF_IMAGE\` | \`$SNPEFF_DIGEST\` | \`$snpeff_sif_sha256\` | $snpeff_version; $java_version |"
  echo
  echo "- snpEff.jar in the image: SHA-256 \`$jar_sha256\`, the pinned one. snpEff heap: ${heap} GB."
  echo "- The image is kept in \`images/\`; the pull log, version output and build log in \`logs/\`."
  echo
  echo "## When"
  echo
  echo "- Started $started, finished $finished (UTC), on \`$(uname -n)\` as \`$(id -un)\`."
  echo "- $(apptainer --version); $(sed --version 2>&1 | head -n 1); $(python3 --version 2>&1)."
  echo "- Script: \`build_lens_bundle_2.sh\`, SHA-256 \`$script_sha256\`; \`lens_bundle_2.env\`, SHA-256 \`$env_sha256\`; \`snpeff_salmon_name_match.py\`, SHA-256 \`$matcher_sha256\`, kept beside this record."
  echo
  echo "## Commands, as run"
  echo
  echo "Run from inside this directory. The parent paths and the run's files are absolute."
  echo
  echo '```bash'
  printf '%s\n' "${commands[@]}"
  echo '```'
  echo
  echo "## The build's summary lines"
  echo
  echo '```text'
  printf '%s\n' "$build_summary"
  echo '```'
  echo
  echo "## The check against lens_01 run silly_kirch"
  echo
  echo "Each clone's supplied VCF annotated with this database; its ANN compared with the run's own annotation (ensembl-116-107-1) with the version removed, and its transcript names with the clone's quant.sf; outputs in \`check/\`."
  echo
  echo '```text'
  printf '%s\n' "${check_rows[@]}"
  echo '```'
  echo
  echo "## What was staged"
  echo
  echo "In \`bundle/\`; each file's SHA-256 is in \`files.sha256\`, relative to \`bundle/\`. ${#files[@]} files."
  echo
  echo "| file | bytes |"
  echo "| --- | --- |"
  for f in "${files[@]}"; do
    echo "| \`$f\` | $(wc -c <"bundle/$f" | tr -d ' ') |"
  done
} >README.md

cd "$setup/.staging"
mv "$work" "$staging"
echo "lens bundle 2: staged $staging: ${#files[@]} files; the check passed for ${clones[*]}; record in $staging/README.md"
