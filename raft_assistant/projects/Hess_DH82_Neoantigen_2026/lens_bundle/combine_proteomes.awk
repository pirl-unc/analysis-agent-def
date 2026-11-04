# Combines the rewritten proteomes of several store builds into the canine LENS bundle's
# self-filter proteome, the file only lenstools_filter_mutant_peptides reads (the user,
# 2026-10-12). Run by build_lens_bundle.sh on the output of rewrite_pep_headers.awk, one
# file per set, the ROS_Cfam_1.0 set first:
#
#   awk -f combine_proteomes.awk ROS.fa GSD.fa TASHA.fa > combined.fa 2> combine.log
#
# The filter removes a mutant peptide that occurs as an exact substring of any protein, so
# only the set of sequences decides what it removes. Duplicates are handled by this rule:
#   - every record of the first file is kept, so the ROS_Cfam_1.0 set is whole;
#   - a record of a later file is dropped when its sequence, residue for residue, is the
#     sequence of a record in an earlier file;
#   - within one file nothing is dropped, as the stock filter reads a single set.
# The combined file therefore holds exactly the sequences of the concatenation, with fewer
# records to scan. Sequence lines are written as they arrive.
#
# Refuses (exit 3) a header that an earlier record already used, because lenstools loads
# the FASTA into a dict keyed by the full header and would lose one protein silently; a
# file with no record; and sequence before the first header. Writes, per file, to standard
# error: set, file, records, kept, dropped.

function fail(msg) {
  print "combine_proteomes: " FILENAME " line " FNR ": " msg > "/dev/stderr"
  failed = 1
  exit 3
}

function flush(   i) {
  if (header == "")
    return
  read[set]++
  if ((seq in first_set) && first_set[seq] < set) {
    dropped[set]++
  } else {
    if (header in headers)
      fail("header used twice: " header)
    headers[header] = 1
    print header
    for (i = 1; i <= nlines; i++)
      print lines[i]
    kept[set]++
    if (!(seq in first_set))
      first_set[seq] = set
  }
  header = ""
}

FNR == 1 {
  flush()
  set++
  name[set] = FILENAME
}

/^>/ {
  flush()
  header = $0
  nlines = 0
  seq = ""
  next
}

{
  if (header == "")
    fail("sequence before the first header")
  lines[++nlines] = $0
  seq = seq $0
}

END {
  if (failed)
    exit 3
  flush()
  for (i = 1; i < ARGC; i++)
    if (ARGV[i] != "" && !seen_arg(ARGV[i]))
      fail_end("no record in " ARGV[i])
  for (s = 1; s <= set; s++) {
    if (read[s] == 0)
      fail_end("no record in " name[s])
    print "set\t" s "\t" name[s] "\t" read[s] + 0 "\t" kept[s] + 0 "\t" dropped[s] + 0 > "/dev/stderr"
  }
}

function seen_arg(f,   s) {
  for (s = 1; s <= set; s++)
    if (name[s] == f)
      return 1
  return 0
}

function fail_end(msg) {
  print "combine_proteomes: " msg > "/dev/stderr"
  exit 3
}
