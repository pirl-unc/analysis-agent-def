#!/usr/bin/env nextflow
// Toy of the lens_01 assembly's main.nf for lens.canine.reference_rerun.v0_1_4.config: the two
// parameters are set here as the assembly's main.nf sets them (lines 81 and 226), and are read as
// lens.nf reads them, one `path` input each. star_map and salmon read neither and must stay cached
// when the overlay is added; snpeff_ann, what follows it, and filter_mutant_peptides must run again.
nextflow.enable.dsl=2

params.project_dir = ''
params.ref_dir = "${params.project_dir}/references"
params.lens$annotation$vcfs_to_annotd_snv_indel_filtd_vcfs$annot_tool_ref = "${params.ref_dir}/ROS_Cfam_1.0.107"
params.lens$lenstools$lenstools_filter_mutant_peptides$pep_ref = "${params.ref_dir}/three_dog.fa"

process star_map {
  cache 'lenient'
  input:
  path reads
  output:
  path 'aln.txt'
  script:
  "cat ${reads} > aln.txt"
}

process salmon {
  cache 'lenient'
  input:
  path aln
  output:
  path 'quant.txt'
  script:
  "cat ${aln} > quant.txt"
}

process snpeff_ann {
  cache 'lenient'
  input:
  path vcf
  path ref
  output:
  path 'annot.txt'
  script:
  "cat ${vcf} ${ref}/names.txt > annot.txt"
}

process filter_expressed_variants {
  cache 'lenient'
  input:
  path annot
  path quant
  output:
  path 'expfilt.txt'
  script:
  "cat ${annot} ${quant} > expfilt.txt"
}

process filter_mutant_peptides {
  cache 'lenient'
  publishDir "${params.project_dir}/outputs", mode: 'copy'
  input:
  path peps
  path pep_ref
  output:
  path 'filtered.txt'
  script:
  "cat ${peps} ${pep_ref} > filtered.txt"
}

workflow {
  star_map(Channel.fromPath("${params.project_dir}/reads.txt"))
  salmon(star_map.out)
  snpeff_ann(Channel.fromPath("${params.project_dir}/vcf.txt"),
             params.lens$annotation$vcfs_to_annotd_snv_indel_filtd_vcfs$annot_tool_ref)
  filter_expressed_variants(snpeff_ann.out, salmon.out)
  filter_mutant_peptides(filter_expressed_variants.out,
                         params.lens$lenstools$lenstools_filter_mutant_peptides$pep_ref)
}
