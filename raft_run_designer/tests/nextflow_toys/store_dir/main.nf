#!/usr/bin/env nextflow
// A toy of v0.1.4's dog genome index and its first reader, to show when a second run reuses the
// index. star_index carries the declarations of modules/star/star.nf at lens-v1.9.2: the same
// input, output, cache and storeDir lines. star_map stands in for the alignment: it reads the
// index and one reads file, and reports which index it read.
nextflow.enable.dsl=2

params.shared_dir = ''
params.genome = ''
params.reads = ''
params.star_index_parameters = ''

process star_index {
  tag "${fa}"
  cache 'lenient'
  storeDir({ "${params.shared_dir}/${fa}/star_index" })
  input:
  path fa
  val parstr
  output:
  tuple path(fa), path("index_files/*"), emit: idx_files
  script:
  """
  mkdir -p index_files
  { cat ${fa}; echo "parameters: ${parstr}"; } > index_files/SA
  echo built > index_files/genomeParameters.txt
  """
}

process star_map {
  input:
  path fq
  tuple path(fa), path(idx_files)
  output:
  path "aligned.txt"
  script:
  "cat SA > aligned.txt"
}

workflow {
  star_index(Channel.fromPath(params.genome), params.star_index_parameters)
  star_map(Channel.fromPath(params.reads), star_index.out.idx_files)
  star_map.out.view { it.text.trim() }
}
