#!/usr/bin/env bash
# Derives the files of the canine LENS bundle lens_bundle/ensembl-116-107-1 (D-182, D-210)
# from the store's three ROS_Cfam_1.0 builds and two further dog proteomes (2026-10-12), into a staging directory outside the store, and
# records how, in one action (download-provenance DLP-R07).
#
# Run on the host, as one command, naming the lab's reference root:
#   bash <setup>/projects/Hess_DH82_Neoantigen_2026/lens_bundle/build_lens_bundle.sh REFS
#
# It writes <setup>/.staging/${STAGING_NAME}, which must not exist yet. Nothing is written
# under REFS: the RAFT assistant verifies the staged files and copies them into the store
# in a later session, with BUILD.yaml (RAF-M08).
#
# What it does, as the upstream mouse script lens-mouse-refs ca871aab derives its own
# (download_exome_bed, download_snpeff_reference):
#   - refuses to start unless the five parent files have the SHA-256 their BUILD.yaml records;
#   - pulls the bedtools and snpEff images by digest, and refuses an image that is empty,
#     whose bedtools is not 2.31.1, or whose snpEff.jar is not the pinned one;
#   - the uncompressed GTF: the 107 annotation, decompressed;
#   - the exome BED and its 50 bp flank: exons of lines carrying
#     transcript_biotype "protein_coding" (Ensembl's attribute; the mouse script's
#     GENCODE transcript_type selects nothing here), sorted, then `bedtools merge`;
#   - the snpEff database: `snpEff build -gtf22` from the 107 GTF and the 116 FASTA, with
#     the snpEff.config the run reads (-c ${ref}/snpEff.config) inside its directory;
#   - the readable proteome (D-210, not in the mouse script): pep.all 107 decompressed, its
#     headers rewritten by rewrite_pep_headers.awk, which says what goes in each field;
#   - the self-filter proteome (2026-10-12, not in the mouse script): pep.all 107, the
#     German Shepherd's and boxer Tasha's pep.all 116, each rewritten the same way with its
#     source in field [0], then combined by combine_proteomes.awk, which says how
#     duplicates are handled;
#   - refuses an empty output at every step, and records the two contig counts.
# Two departures from the mouse script, both recorded: sort runs under LC_ALL=C so the
# order does not depend on the host's locale, and the heap is SNPEFF_XMX_GB (default 16)
# rather than the mouse script's estimate, which is at most 16.
#
# The work is done in <staging>.incomplete and renamed only when every step has passed and
# README.md is written, so the staging directory never exists without its record. On a
# failure the .incomplete directory is left for inspection, and the next run refuses to
# start until it is removed. The commands run from inside it with relative paths and are
# recorded exactly as run, so they work again from inside the staging directory.
#
# Written in the agent image, which has no apptainer, bedtools or snpEff: tests/
# test_build_lens_bundle.py runs it with stand-ins for apptainer and the two tools, and
# with a sha256sum that refuses every option. The real pulls and the real tools are shown
# to work only by a host run. Host requirements: bash 4.4 or later, apptainer, gzip, awk,
# GNU coreutils, network access to quay.io.
set -euo pipefail

here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
script="$here/$(basename "${BASH_SOURCE[0]}")"
setup=$(cd "$here/../../.." && pwd)
# shellcheck source=lens_bundle.env
source "$here/lens_bundle.env"

die() { echo "lens bundle: $*" >&2; exit 2; }

(( $# == 1 )) || die "one argument: the lab's reference root, as an absolute path"
refs=${1%/}
[[ "$refs" == /* ]] || die "'$1' is not an absolute path"
[[ "$refs" != *\'* ]] || die "'$1' holds a single quote"
command -v apptainer >/dev/null || die "apptainer is not on PATH"
for tool in gzip awk grep sort uniq cut wc sha256sum find ln; do
  command -v "$tool" >/dev/null || die "$tool is not on PATH"
done
heap=${SNPEFF_XMX_GB:-16}
[[ "$heap" =~ ^[1-9][0-9]*$ ]] || die "SNPEFF_XMX_GB='$heap' is not a whole number of GB"

staging="$setup/.staging/$STAGING_NAME"
work="$staging.incomplete"
[[ "$staging" != *\'* ]] || die "$staging holds a single quote"
[[ "$here" != *\'* ]] || die "$here holds a single quote"
[[ -d "$setup/.staging" ]] || die "no directory $setup/.staging; create it first"
[[ ! -e "$staging" ]] || die "$staging already exists; it is the staged bundle of an earlier run"
[[ ! -e "$work" ]] || die "$work is left from a run that failed; inspect it, remove it, and run again"

# The parents must be the builds the store records before anything else happens.
genome="$refs/$GENOME_FILE"
gtf="$refs/$GTF_FILE"
proteome="$refs/$PROTEOME_FILE"
gsd_proteome="$refs/$GSD_PROTEOME_FILE"
tasha_proteome="$refs/$TASHA_PROTEOME_FILE"
[[ -s "$here/rewrite_pep_headers.awk" ]] || die "no $here/rewrite_pep_headers.awk"
[[ -s "$here/combine_proteomes.awk" ]] || die "no $here/combine_proteomes.awk"
for tag in "$ROS_TAG" "$GSD_TAG" "$TASHA_TAG"; do
  [[ "$tag" =~ ^[A-Za-z0-9._:-]+$ ]] || die "source tag '$tag' holds a character other than A-Z a-z 0-9 . _ : -"
done
for pair in "$genome $GENOME_SHA256" "$gtf $GTF_SHA256" "$proteome $PROTEOME_SHA256" \
            "$gsd_proteome $GSD_PROTEOME_SHA256" "$tasha_proteome $TASHA_PROTEOME_SHA256"; do
  file=${pair% *} want=${pair##* }
  [[ -s "$file" ]] || die "no parent file $file"
  got=$(sha256sum "$file" | cut -d' ' -f1)
  [[ "$got" == "$want" ]] || die "$file has SHA-256 $got, not $want as its BUILD.yaml records"
done

started=$(date -u +%Y-%m-%dT%H:%M:%SZ)
mkdir "$work"
trap 'status=$?; (( status == 0 )) || echo "lens bundle: stopped; $work is left for inspection" >&2' EXIT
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

run "mkdir images bundle logs tmp"

# The images, by digest. The tag is recorded beside the digest, never pulled.
run "apptainer pull --disable-cache images/bedtools.sif 'docker://${BEDTOOLS_IMAGE%:*}@$BEDTOOLS_DIGEST' > logs/pull_bedtools.log 2>&1"
nonempty images/bedtools.sif
run "apptainer pull --disable-cache images/snpeff.sif 'docker://${SNPEFF_IMAGE%:*}@$SNPEFF_DIGEST' > logs/pull_snpeff.log 2>&1"
nonempty images/snpeff.sif

run "$(exec_in bedtools) bedtools --version > logs/bedtools_version.txt"
bedtools_version=$(head -n 1 logs/bedtools_version.txt)
[[ "$bedtools_version" == "bedtools v2.31.1" ]] ||
  die "images/bedtools.sif reports '$bedtools_version', not bedtools v2.31.1"
run "$(exec_in snpeff) snpEff -version > logs/snpeff_version.txt 2>&1"
snpeff_version=$(head -n 1 logs/snpeff_version.txt)
run "$(exec_in snpeff) cat '$SNPEFF_JAR_IN_IMAGE' > tmp/snpEff.jar"
nonempty tmp/snpEff.jar
jar_sha256=$(sha256sum tmp/snpEff.jar | cut -d' ' -f1)
[[ "$jar_sha256" == "$SNPEFF_JAR_SHA256" ]] ||
  die "images/snpeff.sif holds snpEff.jar with SHA-256 '$jar_sha256', not $SNPEFF_JAR_SHA256"
run "$(exec_in snpeff) java -version > logs/java_version.txt 2>&1"
java_version=$(head -n 1 logs/java_version.txt)

# The uncompressed GTF.
run "gzip -dc '$gtf' > 'bundle/$BUNDLE_GTF'"
nonempty "bundle/$BUNDLE_GTF"

# The readable proteome (D-210). The awk program is copied in beside the record, so the
# command below runs again from inside the staging directory.
run "cp '$here/rewrite_pep_headers.awk' rewrite_pep_headers.awk"
run "gzip -dc '$proteome' | awk -f rewrite_pep_headers.awk > 'bundle/$BUNDLE_PROTEOME' 2> logs/pep_header_rewrite.log"
nonempty "bundle/$BUNDLE_PROTEOME"
pep_records=$(awk -F'\t' '$1 == "records" { print $2 }' logs/pep_header_rewrite.log)
pep_fallbacks=$(awk -F'\t' '$1 == "symbol_from_gene_id" { print $2 }' logs/pep_header_rewrite.log)
[[ "$pep_records" =~ ^[1-9][0-9]*$ ]] || die "logs/pep_header_rewrite.log gives no record count"

# The self-filter proteome: each set rewritten with its source tag, then combined, the
# ROS_Cfam_1.0 set first so that it is kept whole.
run "cp '$here/combine_proteomes.awk' combine_proteomes.awk"
run "gzip -dc '$proteome' | awk -v tag='$ROS_TAG' -f rewrite_pep_headers.awk > tmp/pep_ros.fa 2> logs/self_filter_rewrite_ros.log"
run "gzip -dc '$gsd_proteome' | awk -v tag='$GSD_TAG' -f rewrite_pep_headers.awk > tmp/pep_gsd.fa 2> logs/self_filter_rewrite_gsd.log"
run "gzip -dc '$tasha_proteome' | awk -v tag='$TASHA_TAG' -f rewrite_pep_headers.awk > tmp/pep_tasha.fa 2> logs/self_filter_rewrite_tasha.log"
run "awk -f combine_proteomes.awk tmp/pep_ros.fa tmp/pep_gsd.fa tmp/pep_tasha.fa > 'bundle/$SELF_FILTER_PROTEOME' 2> logs/self_filter_combine.log"
nonempty "bundle/$SELF_FILTER_PROTEOME"
# One row per set, from the two logs: label, records, symbol from the gene ID, kept, dropped.
self_filter_rows=()
i=0
for label in "$ROS_TAG" "$GSD_TAG" "$TASHA_TAG"; do
  i=$((i + 1))
  short=$(echo ros gsd tasha | cut -d' ' -f$i)
  n=$(awk -F'\t' '$1 == "records" { print $2 }' "logs/self_filter_rewrite_$short.log")
  fb=$(awk -F'\t' '$1 == "symbol_from_gene_id" { print $2 }' "logs/self_filter_rewrite_$short.log")
  row=$(awk -F'\t' -v s="$i" '$1 == "set" && $2 == s { print $4 "\t" $5 "\t" $6 }' logs/self_filter_combine.log)
  [[ "$row" =~ ^[0-9]+$'\t'[0-9]+$'\t'[0-9]+$ ]] || die "logs/self_filter_combine.log gives no counts for set $i"
  [[ "${row%%$'\t'*}" == "$n" ]] || die "set $i: the combine read ${row%%$'\t'*} records, the rewrite wrote $n"
  self_filter_rows+=("$label"$'\t'"$n"$'\t'"$fb"$'\t'"$row")
done
self_filter_records=$(grep -c '^>' "bundle/$SELF_FILTER_PROTEOME")

# The exome BED and its 50 bp flank.
run "grep 'transcript_biotype \"protein_coding\"' 'bundle/$BUNDLE_GTF' > tmp/sub_gtf"
nonempty tmp/sub_gtf
run "awk '(\$3==\"exon\") { printf(\"%s\\t%s\\t%s\\n\",\$1,int(\$4)-1,\$5); }' tmp/sub_gtf | LC_ALL=C sort -T tmp -k1,1 -k2,2n > tmp/exome_sorted.bed"
nonempty tmp/exome_sorted.bed
run "$(exec_in bedtools) bedtools merge -i tmp/exome_sorted.bed > 'bundle/$EXOME_BED'"
nonempty "bundle/$EXOME_BED"
run "awk '(\$3==\"exon\") { start=int(\$4)-51; if (start < 0) start=0; end=\$5+50; printf(\"%s\\t%s\\t%s\\n\",\$1,start,end); }' tmp/sub_gtf | LC_ALL=C sort -T tmp -k1,1 -k2,2n > tmp/exome.50bpflank.tmp.bed"
nonempty tmp/exome.50bpflank.tmp.bed
run "$(exec_in bedtools) bedtools merge -i tmp/exome.50bpflank.tmp.bed > 'bundle/$FLANK_BED'"
nonempty "bundle/$FLANK_BED"

# The snpEff database, with the config the run reads inside its directory. genes.gtf is a
# hard link to the bundle's GTF and sequences.fa a decompressed copy of the genome; both
# are removed once the database is built, as the mouse script removes its own.
run "mkdir -p '$db'"
run "printf '%s\\n' '$g.genome : $SNPEFF_ORGANISM' > '$db/snpEff.config'"
run "ln 'bundle/$BUNDLE_GTF' '$db/genes.gtf'"
run "gzip -dc '$genome' > '$db/sequences.fa'"
nonempty "$db/sequences.fa"
run "$(exec_in snpeff) snpEff -Xmx${heap}g build -gtf22 -v '$g' -dataDir \"\$PWD/bundle/snpeff\" -noCheckCds -noCheckProtein -c '$db/snpEff.config' > logs/snpeff_build.log 2>&1"
nonempty "$db/snpEffectPredictor.bin"
run "rm -f '$db/genes.gtf' '$db/sequences.fa' tmp/snpEff.jar tmp/sub_gtf tmp/exome_sorted.bed tmp/exome.50bpflank.tmp.bed tmp/pep_ros.fa tmp/pep_gsd.fa tmp/pep_tasha.fa"
run "rmdir tmp"

# The contig counts, each by the rule its module applies (docs, "The contig counts
# chrom_count would read"): the GTF rule for phasing, the BED rule for Mutect2 and VarScan2.
gtf_contigs=$(cut -f 1 "bundle/$BUNDLE_GTF" | grep -v '^#' | sort | uniq | wc -l | tr -d ' ')
bed_contigs=$(cut -f 1 "bundle/$EXOME_BED" | sort | uniq | wc -l | tr -d ' ')
flank_contigs=$(cut -f 1 "bundle/$FLANK_BED" | sort | uniq | wc -l | tr -d ' ')

# Every staged bundle file's SHA-256, relative to bundle/, in the form sha256sum writes.
files=()
while IFS= read -r f; do files+=("${f#./}"); done < <(cd bundle && find . -type f | LC_ALL=C sort)
(( ${#files[@]} )) || die "bundle/ holds no file"
(cd bundle && sha256sum "${files[@]}") > files.sha256
bedtools_sif_sha256=$(sha256sum images/bedtools.sif | cut -d' ' -f1)
snpeff_sif_sha256=$(sha256sum images/snpeff.sif | cut -d' ' -f1)
finished=$(date -u +%Y-%m-%dT%H:%M:%SZ)
script_sha256=$(sha256sum "$script" | cut -d' ' -f1)
env_sha256=$(sha256sum "$here/lens_bundle.env" | cut -d' ' -f1)
awk_sha256=$(sha256sum rewrite_pep_headers.awk | cut -d' ' -f1)
combine_sha256=$(sha256sum combine_proteomes.awk | cut -d' ' -f1)

{
  echo "# Staged files of the canine LENS bundle lens_bundle/ensembl-116-107-1"
  echo
  echo "Written by \`build_lens_bundle.sh\` in the same action as the files it describes. This"
  echo "is staging, not a build: the RAFT assistant verifies \`bundle/\`, copies it into"
  echo "\`canis_lupus_familiaris/ROS_Cfam_1.0/lens_bundle/ensembl-116-107-1/\` and writes its"
  echo "\`BUILD.yaml\` (D-182, RAF-M08)."
  echo
  echo "## Where it came from"
  echo
  echo "- Genome: \`$GENOME_FILE\`, SHA-256 \`$GENOME_SHA256\`, verified before use."
  echo "- Annotation: \`$GTF_FILE\`, SHA-256 \`$GTF_SHA256\`, verified before use."
  echo "- Proteome: \`$PROTEOME_FILE\`, SHA-256 \`$PROTEOME_SHA256\`, verified before use."
  echo "- German Shepherd proteome: \`$GSD_PROTEOME_FILE\`, SHA-256 \`$GSD_PROTEOME_SHA256\`, verified before use."
  echo "- Boxer Tasha proteome: \`$TASHA_PROTEOME_FILE\`, SHA-256 \`$TASHA_PROTEOME_SHA256\`, verified before use."
  echo "- Reference root: \`$refs\`."
  echo
  echo "## Software"
  echo
  echo "| image | pulled by digest | .sif SHA-256 | reports |"
  echo "| --- | --- | --- | --- |"
  echo "| \`$BEDTOOLS_IMAGE\` | \`$BEDTOOLS_DIGEST\` | \`$bedtools_sif_sha256\` | $bedtools_version |"
  echo "| \`$SNPEFF_IMAGE\` | \`$SNPEFF_DIGEST\` | \`$snpeff_sif_sha256\` | $snpeff_version; $java_version |"
  echo
  echo "- snpEff.jar in the image: SHA-256 \`$jar_sha256\`, the pinned one."
  echo "- snpEff heap: ${heap} GB. Sort ran under \`LC_ALL=C\`."
  echo "- Both images are kept in \`images/\`; the pull logs and version output in \`logs/\`."
  echo
  echo "## When"
  echo
  echo "- Started $started, finished $finished (UTC), on \`$(uname -n)\` as \`$(id -un)\`."
  echo "- $(apptainer --version)."
  echo "- Script: \`build_lens_bundle.sh\`, SHA-256 \`$script_sha256\`;"
  echo "  \`lens_bundle.env\`, SHA-256 \`$env_sha256\`;"
  echo "  \`rewrite_pep_headers.awk\`, SHA-256 \`$awk_sha256\`, and"
  echo "  \`combine_proteomes.awk\`, SHA-256 \`$combine_sha256\`, both kept beside this record;"
  echo "  $(awk --version 2>&1 | head -n 1 || true)."
  echo
  echo "## Commands, as run"
  echo
  echo "Run from inside this directory. The five parent paths, and the paths the awk programs"
  echo "were copied from, are absolute."
  echo
  echo '```bash'
  printf '%s\n' "${commands[@]}"
  echo '```'
  echo
  echo "## What was staged"
  echo
  echo "In \`bundle/\`; each file's SHA-256 is in \`files.sha256\`, relative to \`bundle/\`."
  echo
  echo "| file | bytes |"
  echo "| --- | --- |"
  for f in "${files[@]}"; do
    echo "| \`$f\` | $(wc -c <"bundle/$f" | tr -d ' ') |"
  done
  echo
  echo "## Contig counts"
  echo
  echo "- GTF, \`cut -f 1 | grep -v ^# | sort | uniq\`: $gtf_contigs."
  echo "- Exome BED, \`cut -f 1 | sort | uniq\`: $bed_contigs."
  echo "- 50 bp flank BED, the same rule: $flank_contigs."
  echo
  echo "## The proteome's headers"
  echo
  echo "\`$BUNDLE_PROTEOME\` is \`$(basename "$PROTEOME_FILE")\` decompressed, with each"
  echo "header rewritten into the eight '|'-separated fields of a GENCODE pc_translations header;"
  echo "sequence lines are unchanged. \`rewrite_pep_headers.awk\` gives the rule for each field."
  echo
  echo "- Records: $pep_records."
  echo "- Gene symbol taken from the Ensembl gene ID, because the header has no \`gene_symbol:\`:"
  echo "  $pep_fallbacks (D-210)."
  echo
  echo "## The self-filter proteome"
  echo
  echo "\`$SELF_FILTER_PROTEOME\` is read only by the mutant-peptide filter. Each set was"
  echo "rewritten by \`rewrite_pep_headers.awk\` with its source tag in field [0], then"
  echo "\`combine_proteomes.awk\` kept every record of the first set and dropped a record of a"
  echo "later set whose sequence an earlier set already holds. It holds exactly the sequences"
  echo "of the three sets. Records: $self_filter_records."
  echo
  echo "| set, tag in field [0] | records | symbol from gene ID | kept | dropped as a duplicate sequence |"
  echo "| --- | --- | --- | --- | --- |"
  for row in "${self_filter_rows[@]}"; do
    IFS=$'\t' read -r label n fb read_n kept dropped <<<"$row"
    echo "| \`$label\` | $n | $fb | $kept | $dropped |"
  done
} >README.md

cd "$setup/.staging"
mv "$work" "$staging"
echo "lens bundle: staged $staging: ${#files[@]} files, GTF $gtf_contigs contigs, exome BED $bed_contigs contigs; record in $staging/README.md"
