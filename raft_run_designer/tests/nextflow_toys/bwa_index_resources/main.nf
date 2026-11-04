// Toy for lens.canine.bwa_index_resources.config: a process named bwa_mem2_index with the labels
// of v0.1.4 (bwa_mem2_container, bwa_mem2_index) under the assembly's label request, which fails on
// its first attempt so the second attempt's request is seen too. The trace records each request.
process bwa_mem2_index {
  label 'bwa_mem2_container'
  label 'bwa_mem2_index'
  errorStrategy 'retry'
  maxRetries 1

  script:
  """
  [ ${task.attempt} -gt 1 ]
  """
}

workflow {
  bwa_mem2_index()
}
