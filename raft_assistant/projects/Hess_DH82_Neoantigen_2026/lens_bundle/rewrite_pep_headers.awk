# Rewrites the headers of Ensembl's pep.all FASTA into the field order of a GENCODE
# pc_translations header, the only layout lenstools 5ee0b826 reads (D-210). Run by
# build_lens_bundle.sh on the decompressed file; sequence lines pass through unchanged.
#
# Ensembl, space-separated:
#   >PROTEIN.v pep LOCATION gene:GENE.v transcript:TRANSCRIPT.v ... [gene_symbol:SYMBOL] ...
# Written, '|'-separated, eight fields as GENCODE has them:
#   [0] PROTEIN.v      the header's first word, unchanged; with -v tag=TAG, TAG:PROTEIN.v
#   [1] TRANSCRIPT     transcript:, version removed
#   [2] GENE           gene:, version removed
#   [3] -              GENCODE's Havana gene; Ensembl pep.all has none
#   [4] -              GENCODE's Havana transcript; none
#   [5] -              GENCODE's transcript name; none
#   [6] SYMBOL         gene_symbol:, or GENE where the header has none (the user, D-210)
#   [7] LENGTH         residues in the record's sequence lines
# Why versions go from [1] and [2]: parse_fasta keys proteins by [1], and the SNV and indel
# code looks them up by the GTF's transcript_id, which Ensembl writes without a version.
# filter-peptides reads [1], [2] and [-2], which is [6].
#
# The tag names the source set inside the combined self-filter proteome, where three sets
# meet (for example ensembl-116:UU_Cfam_GSD_1.0:ENSCAFP...). Without -v tag, [0] is the
# first word as Ensembl wrote it, which is what the ROS_Cfam_1.0 file of D-210 holds.
#
# Refuses (exit 3) a header with no transcript: or gene:, a field holding '|', and an input
# with no record. Writes its counts to standard error.

function fail(msg) {
  print "rewrite_pep_headers: line " NR ": " msg > "/dev/stderr"
  failed = 1
  exit 3
}

function flush(   i) {
  if (header == "")
    return
  print header "|" residues
  for (i = 1; i <= nlines; i++)
    print lines[i]
  records++
}

/^>/ {
  flush()
  nlines = 0
  residues = 0
  protein = substr($1, 2)
  transcript = ""
  gene = ""
  symbol = ""
  for (i = 2; i <= NF; i++) {
    if (index($i, "transcript:") == 1)
      transcript = substr($i, 12)
    else if (index($i, "gene:") == 1)
      gene = substr($i, 6)
    else if (index($i, "gene_symbol:") == 1)
      symbol = substr($i, 13)
  }
  if (protein == "" || transcript == "" || gene == "")
    fail("no protein, transcript: or gene: field in: " $0)
  sub(/\.[0-9]+$/, "", transcript)
  sub(/\.[0-9]+$/, "", gene)
  if (symbol == "") {
    symbol = gene
    fallbacks++
  }
  if (tag != "")
    protein = tag ":" protein
  if (index(protein transcript gene symbol, "|"))
    fail("a field holds '|': " $0)
  header = ">" protein "|" transcript "|" gene "|-|-|-|" symbol
  next
}

{
  if (header == "")
    fail("sequence before the first header")
  lines[++nlines] = $0
  residues += length($0)
}

END {
  if (failed)
    exit 3
  flush()
  if (records == 0)
    fail("no record")
  print "records\t" records > "/dev/stderr"
  print "symbol_from_gene_id\t" fallbacks + 0 > "/dev/stderr"
}
