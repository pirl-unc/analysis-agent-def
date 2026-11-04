// Toy of the stages that stop a canine LENS run, with the same process names and input shapes
// as v0.1.4 (lens c8e92c6, alignment.nf, viral.nf, fusion.nf, starfusion.nf, immuno.nf, blast.nf).
// Not LENS code. The references that do not exist are NO_CANINE_BUILD/ markers, as in
// lens.canine.config. Run by tests/test_error_strategy_toy.py.
include { star_index } from './star.nf'
include { star_index as star_index_virus } from './star.nf'
process star_map_virus {
  input:
  tuple val(pat), val(run), path(fq)
  tuple path(fa), path(idx)
  output:
  tuple val(pat), val(run), path("${run}.viral.bam"), emit: alns
  script:
  "touch ${run}.viral.bam"
}
process starfusion_mm {
  input:
  tuple val(pat), val(run), path(fq)
  path ctat_ref
  val parstr
  output:
  tuple val(pat), val(run), path("${run}.fusion_predictions.tsv"), emit: full_fusions
  script:
  "ls ${ctat_ref}/ > /dev/null; touch ${run}.fusion_predictions.tsv"
}
process fusions_to_extracted_reads {
  input:
  tuple val(pat), val(run), path(fus)
  output:
  path "${run}.names"
  script:
  "touch ${run}.names"
}
process blastp {
  input:
  tuple val(pat), val(run), path(pmhcs)
  path db
  output:
  tuple val(pat), val(run), path("${run}.blastp.out"), emit: blastp_hits
  script:
  "ls ${db}/ > /dev/null; touch ${run}.blastp.out"
}
process report {
  input:
  tuple val(pat), val(run), path(hits)
  output:
  path "${run}.report.tsv"
  script:
  "touch ${run}.report.tsv"
}
process mhcflurry_predict {
  input:
  tuple val(pat), val(run), path(fq)
  output:
  tuple val(pat), val(run), path("${run}.mhcflurry.csv")
  script:
  "echo scored > ${run}.mhcflurry.csv"
}
workflow fusion_sub {
  take:
    tool
    fqs
  main:
    fusions = ''
    if (tool =~ /starfusion/) {
      starfusion_mm(fqs, "${projectDir}/NO_CANINE_BUILD/ctat", '')
      starfusion_mm.out.full_fusions.set{ fusions }
    }
  emit:
    fusions
}
workflow {
  fqs = Channel.of(['PN62', 'ar-1', file("${launchDir}/fq1")], ['9-15', 'ar-2', file("${launchDir}/fq2")])
  // the dog genome index: an existing file, or with --genome_ok false a marker
  genome = params.genome_ok.toString() == 'true' ? "${launchDir}/fq1" : "${projectDir}/NO_CANINE_BUILD/genome.fa"
  star_index(genome, '')
  star_index_virus("${projectDir}/NO_CANINE_BUILD/virus.cds.fa", '--genomeSAindexNbases 7')
  star_map_virus(fqs, star_index_virus.out.idx_files)
  fusion_sub(params.fusion_tool, fqs)
  fusions_to_extracted_reads(fusion_sub.out.fusions)
  // prediction waits on the genome index, as it waits on the alignments in LENS
  mhcflurry_predict(fqs.combine(star_index.out.idx_files).map{ it[0..2] })
  mhcflurry_predict.out.view{ "PREDICTED ${it[1]}" }
  // a match/no-match join, as groups_viruses_peps_join_run does
  mhcflurry_predict.out.join(star_map_virus.out.alns, by: [0, 1], remainder: true).view{ "JOINED ${it[0]} ${it[1]}" }
  // agretopicity: blastp per clone after its prediction, against the antigen.garnish marker
  blastp(mhcflurry_predict.out, "${projectDir}/NO_CANINE_BUILD/antigen.garnish")
  report(blastp.out.blastp_hits)
}
