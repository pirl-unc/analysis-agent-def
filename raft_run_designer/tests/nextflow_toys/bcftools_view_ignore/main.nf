#!/usr/bin/env nextflow
// A toy of the lens_01 run's supplied-VCF path on the v0.1.4 assembly, for
// lens.canine.bcftools_view_ignore.v0_1_4.config. Names, input shapes and the bcftools_view
// script are those of the assembly (seq_variation.nf germ_and_som_vars_to_tumor_vars,
// bcftools.nf bcftools_view, subjoin.nf join_run, lens.nf lines 404 to 507):
//   * each clone has one tumour RNA run (ar-), and its supplied VCF has one sample column, named
//     by the patient;
//   * the germline side is empty, because no run is a DNA normal (-nd-);
//   * bcftools_view takes the tumour run from the run name by `grep ^ad-`, under bash -ue;
//   * join_run is an inner join (combine) of somatic with germline, so tumor_vars is empty;
//   * the neoantigen arm reads the supplied tumour VCF directly, not tumor_vars.
// The real bcftools is not called: the script stops at the grep line before it.

params.dataset = 'Hess_DH82_Neoantigen_2026'

process supplied_som_vars_to_tumor_vcf {
  tag "${dataset}/${pat_name}/${run}"
  input:
  tuple val(pat_name), val(run), val(dataset)
  output:
  tuple val(pat_name), val(run), val(dataset), path("${dataset}-${pat_name}-${run}.supplied_som_vars.vcf"), emit: tumor_vcfs
  script:
  """
  printf '##fileformat=VCFv4.2\\n#CHROM\\tPOS\\tID\\tREF\\tALT\\tQUAL\\tFILTER\\tINFO\\tFORMAT\\t${pat_name}\\n1\\t100\\t.\\tA\\tG\\t.\\tPASS\\t.\\tGT\\t0/1\\n' > ${dataset}-${pat_name}-${run}.supplied_som_vars.vcf
  """
}

process bcftools_view {
  tag "${dataset}/${pat_name}/${run}"
  input:
  tuple val(pat_name), val(run), val(dataset), path(vcf)
  val suffix
  output:
  tuple val(pat_name), val(run), val(dataset), path('*vcf'), emit: viewed_vcfs
  script:
  """
  AVCF="${vcf}"
  tumor_run=`echo ${run} | sed 's/\\+/\\n/g' | grep ^ad-`
  bcftools view --samples ${dataset}-${pat_name}-\${tumor_run} ${vcf} > \${AVCF%.vcf.gz}.${suffix}.vcf
  """
}

process normalize_vcf_formats {
  tag "${pat_name}/${run}"
  input:
  tuple val(pat_name), val(run), val(dataset), path(som), path(germ)
  output:
  tuple val(pat_name), val(run), val(dataset), path('tumor.vcf'), emit: reformed_vcfs
  script:
  """
  cat ${som} > tumor.vcf
  """
}

process mhcflurry_predict {
  tag "${pat_name}/${run}"
  input:
  tuple val(pat_name), val(run), val(dataset), path(vcf)
  output:
  stdout
  script:
  """
  echo "PREDICTED ${run} from \$(grep -c -v '^#' ${vcf}) supplied record(s)"
  """
}

process selfs_reference_path {
  // The self-antigen arm: a gene with no tumour VCF takes the reference path (no_matches).
  tag "${pat_name}/${run}"
  input:
  tuple val(pat_name), val(run), val(dataset), val(has_vcf)
  output:
  stdout
  script:
  """
  echo "SELF ${run} vcf=${has_vcf}"
  """
}

workflow germ_and_som_vars_to_tumor_vars {
  take:
    germ_vars
    som_vars
  main:
    bcftools_view(som_vars, 'somatic_only')
    // join_run: pat_net.combine(base).combine(addition), an inner join.
    bcftools_view.out.viewed_vcfs
      .combine(germ_vars, by: [0, 2])
      .map{ [it[0], it[1], it[2], it[3], it[5]] }
      .set{ joined }
    normalize_vcf_formats(joined)
  emit:
    tumor_vars = normalize_vcf_formats.out.reformed_vcfs
}

workflow {
  Channel.of(['9-15', 'ar-9-15', params.dataset], ['PN62', 'ar-PN62', params.dataset])
    .set{ tumor_rna_runs }
  supplied_som_vars_to_tumor_vcf(tumor_rna_runs)
  // No -nd- run, so alns_to_germ_vars emits nothing.
  germ_vars = Channel.empty()
  germ_and_som_vars_to_tumor_vars(germ_vars, supplied_som_vars_to_tumor_vcf.out.tumor_vcfs)
  germ_and_som_vars_to_tumor_vars.out.tumor_vars
    .map{ [it[0], it[1], it[2], 'TUMOR_VARS'] }
    .subscribe{ println "TUMOR_VARS ${it[1]}" }
  // lens.nf 504 to 507: with supplied variants the arm reads their tumour VCF.
  mhcflurry_predict(supplied_som_vars_to_tumor_vcf.out.tumor_vcfs).view()
  // selfs_to_neos: match/no-match join of the expressed self genes with tumor_vars.
  tumor_rna_runs
    .join(germ_and_som_vars_to_tumor_vars.out.tumor_vars.map{ [it[0], it[1], true] }, by: [0, 1], remainder: true)
    .map{ [it[0], it[1], it[2], it[3] ? 'yes' : 'no'] }
    .set{ selfs }
  selfs_reference_path(selfs).view()
}
