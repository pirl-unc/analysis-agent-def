// A toy for what Nextflow 26.04.6's lineage records, published the way 217 of the 219
// publishDir lines in the v0.1.4 modules publish: with no mode, so as a symbolic link.
// tests/test_lineage_toy.py runs it.
process copy_in {
  publishDir "${params.out}"
  input: path x
  output: path 'a.txt'
  script: "cat $x > a.txt"
}
workflow { copy_in(Channel.fromPath(params.inp)) }
