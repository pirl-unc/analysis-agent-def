// The toy's star_index, included twice by main.nf, as v0.1.4 includes star.nf's star_index:
// once by its own name (the dog genome index, alignment.nf) and once as star_index_virus (viral.nf).
process star_index {
  input:
  path fa
  val parstr
  output:
  tuple path(fa), path("index_files/*"), emit: idx_files
  script:
  "mkdir index_files; cat ${fa} > index_files/idx"
}
