#!/usr/bin/env Rscript
# Second stage of the contract's comparison for a data object (reproducibility.md,
# "Comparison"): two .rds files whose checksums differ, read in both and compared
# as content. Prints one YAML document to stdout and exits 0 whenever it produced a
# parseable result -- content_equal: false is content, the expected, informative
# outcome of a comparison, not a job failure -- and 2 when one file cannot be read.
# A caller decides reproduced/not from content_equal in the YAML, never from the
# exit code (the broker's --after cancellation must not fire on a genuine, expected
# difference; jobs.py is outside this subtree, so the fix is here).
#
#   Rscript lib/compare_rds.R <production.rds> <clone.rds> [--tolerance 1e-8]
#
# Content equality: same class; same dimensions and dimnames (or names and
# length); numeric values equal within the tolerance (absolute, after removing
# NA positions that match); everything else equal by identical(). For a
# SummarizedExperiment or SingleCellExperiment the assays, colData, rowData and
# reducedDims are compared one by one and the metadata as a list, its numeric leaves
# within the tolerance; a plain matrix's other attributes (a PCA's rotation and
# percent variance) the same way. The first difference found is named with where it
# is, so the result can quote it.
#
# largest_difference: {where, at, value} is the largest absolute difference among the
# finite numeric values compared, reported whether or not the content is equal, so a
# difference inside a declared bound can be described (REP-M23). The comparison stops at
# the first difference beyond the tolerance, so for unequal content it is the largest up
# to that point. value 0 with no where: no numeric value differed.
#
# The same code runs four ways as the contract requires: paths are arguments,
# nothing here names a mount.

args <- commandArgs(trailingOnly = TRUE)
tol <- 1e-8
if (length(args) >= 4 && args[3] == "--tolerance") tol <- as.numeric(args[4])
if (length(args) < 2) { cat("usage: compare_rds.R <production.rds> <clone.rds> [--tolerance x]\n"); quit(status = 2) }

read_or_die <- function(p) {
  x <- tryCatch(readRDS(p), error = function(e) { cat(sprintf("readable: false\nerror: %s\nfile: %s\n", conditionMessage(e), p)); quit(status = 2) })
  x
}

first_diff <- NULL
note <- function(where, what) { if (is.null(first_diff)) first_diff <<- list(where = where, what = what) }
largest <- list(where = NULL, at = NULL, value = 0)
seen <- function(where, at, value) { if (value > largest$value) largest <<- list(where = where, at = at, value = value) }

# Missing values (NA and NaN apart) and infinite values must sit at the same positions with the
# same value; only the finite values are compared within the tolerance. Inf - Inf is NaN, so an
# infinite value on both sides, taken into the subtraction, stopped the script with no YAML.
num_equal <- function(a, b, where) {
  if (length(a) != length(b)) { note(where, sprintf("length %d vs %d", length(a), length(b))); return(FALSE) }
  if (!identical(names(a), names(b))) { note(where, "names differ"); return(FALSE) }
  a <- as.numeric(a); b <- as.numeric(b)
  na_a <- is.na(a); na_b <- is.na(b)
  if (any(na_a != na_b) || any(is.nan(a) != is.nan(b))) { note(where, "NA positions differ"); return(FALSE) }
  inf <- !na_a & (is.infinite(a) | is.infinite(b))
  if (any(inf & a != b)) { i <- which(inf & a != b)[1]; note(where, sprintf("infinite value differs at element %d (%g vs %g)", i, a[i], b[i])); return(FALSE) }
  keep <- !na_a & !inf
  a <- a[keep]; b <- b[keep]
  d <- abs(a - b)
  if (length(d)) seen(where, sprintf("element %d", which(keep)[which.max(d)]), max(d))
  if (length(d) && max(d) > tol) {
    i <- which.max(d); note(where, sprintf("max abs difference %.3g at element %d (%.10g vs %.10g)", max(d), which(keep)[i], a[i], b[i]))
    return(FALSE)
  }
  TRUE
}

# Two sparse matrices of equal dimension, compared without densifying either: a count
# matrix of 57,000 features by 9,000 cells is 3.4 GiB dense, and a job holding several
# copies of two of them is killed at 24 GB. The difference of two sparse matrices is
# sparse, so its largest entry is found in the stored values alone.
sparse_equal <- function(a, b, where) {
  d <- a - b
  if (!inherits(d, "dsparseMatrix")) d <- methods::as(d, "dsparseMatrix")
  d <- methods::as(methods::as(d, "CsparseMatrix"), "generalMatrix")
  v <- d@x
  if (length(v) == 0) return(TRUE)
  # A stored NA or NaN in the difference comes from a missing or infinite value on either side;
  # those positions are compared value for value, and the finite differences within the tolerance.
  if (any(is.na(v))) {
    k <- which(is.na(v)); cols <- findInterval(k - 1, d@p, left.open = FALSE); rows <- d@i[k] + 1
    va <- as.numeric(a[cbind(rows, cols)]); vb <- as.numeric(b[cbind(rows, cols)])
    same <- (is.na(va) & is.na(vb) & is.nan(va) == is.nan(vb)) | (!is.na(va) & !is.na(vb) & va == vb)
    if (!all(same)) { j <- which(!same)[1]; note(where, sprintf("missing or infinite value differs at row %d, column %d (%g vs %g)", rows[j], cols[j], va[j], vb[j])); return(FALSE) }
    v <- v[!is.na(v)]
    if (length(v) == 0) return(TRUE)
  }
  m <- max(abs(v))
  k <- which(!is.na(d@x))[which.max(abs(v))]; col <- findInterval(k - 1, d@p, left.open = FALSE); row <- d@i[k] + 1
  seen(where, sprintf("row %d, column %d", row, col), m)
  if (m > tol) {
    note(where, sprintf("max abs difference %.3g at row %d, column %d (%.10g vs %.10g)", m, row, col, as.numeric(a[row, col]), as.numeric(b[row, col])))
    return(FALSE)
  }
  TRUE
}

extra_attrs <- function(x) {
  at <- attributes(x)
  at <- at[setdiff(names(at), c("dim", "dimnames", "names", "class"))]
  if (length(at) == 0) NULL else at[order(names(at))]
}

cmp <- function(a, b, where = "object") {
  if (!identical(class(a), class(b))) { note(where, sprintf("class %s vs %s", paste(class(a), collapse = "/"), paste(class(b), collapse = "/"))); return(FALSE) }
  if (is.numeric(a) || (inherits(a, "Matrix"))) {
    da <- dim(a); db <- dim(b)
    if (!identical(da, db)) { note(where, sprintf("dim %s vs %s", paste(da, collapse = "x"), paste(db, collapse = "x"))); return(FALSE) }
    if (!identical(dimnames(a), dimnames(b))) { note(where, "dimnames differ"); return(FALSE) }
    if (inherits(a, "sparseMatrix") && inherits(b, "sparseMatrix")) return(sparse_equal(a, b, where))
    if (inherits(a, "Matrix")) { a <- as.matrix(a); b <- as.matrix(b) }
    if (!num_equal(a, b, where)) return(FALSE)
    # A PCA matrix carries its rotation and percent variance as attributes; a plain
    # vector or matrix's other attributes are compared like a list, within the tolerance.
    return(cmp(extra_attrs(a), extra_attrs(b), paste0(where, " attributes")))
  }
  if (is.data.frame(a) || inherits(a, "DataFrame")) {
    if (!identical(dim(a), dim(b))) { note(where, sprintf("dim %s vs %s", paste(dim(a), collapse = "x"), paste(dim(b), collapse = "x"))); return(FALSE) }
    if (!identical(colnames(a), colnames(b))) { note(where, "column names differ"); return(FALSE) }
    if (!identical(rownames(a), rownames(b))) { note(where, "row names differ"); return(FALSE) }
    for (col in colnames(a)) if (!cmp(a[[col]], b[[col]], paste0(where, "$", col))) return(FALSE)
    return(TRUE)
  }
  if (is.list(a) && !is.object(a)) {
    if (length(a) != length(b) || !identical(names(a), names(b))) { note(where, "list length or names differ"); return(FALSE) }
    nm <- names(a)
    for (i in seq_along(a)) {
      sub <- if (is.null(nm) || !nzchar(nm[i])) paste0(where, "[[", i, "]]") else paste0(where, "$", nm[i])
      if (!cmp(a[[i]], b[[i]], sub)) return(FALSE)
    }
    return(TRUE)
  }
  if (inherits(a, "SummarizedExperiment")) {
    suppressPackageStartupMessages(library(SummarizedExperiment))
    if (!identical(dim(a), dim(b))) { note(where, sprintf("dim %s vs %s", paste(dim(a), collapse = "x"), paste(dim(b), collapse = "x"))); return(FALSE) }
    if (!identical(assayNames(a), assayNames(b))) { note(where, "assay names differ"); return(FALSE) }
    for (nm in assayNames(a)) if (!cmp(assay(a, nm), assay(b, nm), paste0(where, " assay ", nm))) return(FALSE)
    if (!cmp(colData(a), colData(b), paste0(where, " colData"))) return(FALSE)
    if (!cmp(rowData(a), rowData(b), paste0(where, " rowData"))) return(FALSE)
    if (inherits(a, "SingleCellExperiment")) {
      suppressPackageStartupMessages(library(SingleCellExperiment))
      if (!identical(reducedDimNames(a), reducedDimNames(b))) { note(where, "reducedDim names differ"); return(FALSE) }
      for (nm in reducedDimNames(a)) if (!cmp(reducedDim(a, nm), reducedDim(b, nm), paste0(where, " reducedDim ", nm))) return(FALSE)
    }
    # metadata() is a list; its leaves are compared like any list's, so a numeric leaf
    # that differs by less than the tolerance (a percent-variance vector that depends on
    # the node) counts as equal and the first leaf that does not is named.
    return(cmp(S4Vectors::metadata(a), S4Vectors::metadata(b), paste0(where, " metadata")))
  }
  if (identical(a, b)) return(TRUE)
  if (is.character(a) || is.logical(a) || is.factor(a)) {
    if (length(a) != length(b)) { note(where, sprintf("length %d vs %d", length(a), length(b))); return(FALSE) }
    i <- which(as.character(a) != as.character(b) | xor(is.na(a), is.na(b)))
    if (length(i) == 0) { note(where, if (!identical(names(a), names(b))) "names differ" else "attributes differ"); return(FALSE) }
    note(where, sprintf("%d of %d elements differ; first at %d (%s vs %s)", length(i), length(a), i[1], as.character(a)[i[1]], as.character(b)[i[1]]))
    return(FALSE)
  }
  note(where, "identical() is false")
  FALSE
}

a <- read_or_die(args[1]); b <- read_or_die(args[2])
ok <- cmp(a, b)
cat(sprintf("readable: true\ncontent_equal: %s\ntolerance: %g\nclass: %s\n", tolower(as.character(ok)), tol, paste(class(a), collapse = "/")))
if (!ok) cat(sprintf("first_difference:\n  where: %s\n  what: %s\n", first_diff$where, gsub("\n", " ", first_diff$what)))
if (is.null(largest$where)) cat("largest_difference:\n  where: null\n  at: null\n  value: 0\n") else
  cat(sprintf("largest_difference:\n  where: '%s'\n  at: %s\n  value: %.17g\n", gsub("'", "''", largest$where), largest$at, largest$value))
quit(status = 0)
