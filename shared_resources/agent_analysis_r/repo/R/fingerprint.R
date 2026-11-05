# A deterministic identity for the object a declared step produced, and the guard a
# writer calls with it. Ported from the Brudno project's scripts/lib/contract.R, where
# it was proven first (D-75, D-232); the constants and the hashed structure are
# unchanged, so a fingerprint recorded by that implementation still compares equal here.

#' Seed for the sampled part of a fingerprint
#'
#' Fixed so that the same object fingerprints the same way in two sessions. Changing
#' it invalidates every fingerprint already recorded in a manifest.
#' @export
FINGERPRINT_SEED <- 20260922L

#' Largest number of rows or columns sampled from each dimension
#' @export
FINGERPRINT_MAX_DIM <- 200L

# Runs fn() under a fixed seed and restores the caller's RNG state, so a script's own
# randomness is not perturbed by fingerprinting.
.fp_with_seed <- function(seed, fn) {
  had <- exists(".Random.seed", envir = .GlobalEnv, inherits = FALSE)
  old <- if (had) get(".Random.seed", envir = .GlobalEnv) else NULL
  on.exit({
    if (had) assign(".Random.seed", old, envir = .GlobalEnv)
    else if (exists(".Random.seed", envir = .GlobalEnv, inherits = FALSE)) rm(".Random.seed", envir = .GlobalEnv)
  })
  set.seed(seed)
  fn()
}

# Up to max_n indices of 1:n, all of them when n <= max_n, otherwise a fixed-seed sample
# in increasing order.
.fp_sample_idx <- function(n, max_n = FINGERPRINT_MAX_DIM) {
  if (n <= max_n) return(seq_len(n))
  .fp_with_seed(FINGERPRINT_SEED, function() sort(sample.int(n, max_n)))
}

.fp_hash <- function(x) digest::digest(x, algo = "sha256")

#' A cheap, deterministic fingerprint of an object's identity
#'
#' Enough to notice a change in what the data are without hashing hundreds of megabytes
#' on every declared step. Three facts: the object's dimensions; a hash of its dimnames
#' (and, for a SingleCellExperiment, its assay, colData and rowData names); and a hash of
#' a deterministic sample of its values, up to [FINGERPRINT_MAX_DIM] rows and columns.
#'
#' Supported: a SingleCellExperiment, a dense or Matrix-package sparse matrix, a
#' data.frame or S4Vectors DataFrame, a plain list of such objects, and an atomic vector.
#'
#' @param object the object a declared step produced
#' @return a small list; compare two with `identical()`
#' @export
fingerprint <- function(object) {
  if (methods::is(object, "SingleCellExperiment")) {
    if (!requireNamespace("SummarizedExperiment", quietly = TRUE))
      stop("fingerprint(): a SingleCellExperiment needs the SummarizedExperiment package")
    dims <- dim(object)
    an <- SummarizedExperiment::assayNames(object)
    dn <- list(rownames = rownames(object), colnames = colnames(object), assayNames = an,
               colDataNames = colnames(SummarizedExperiment::colData(object)),
               rowDataNames = colnames(SummarizedExperiment::rowData(object)))
    ci <- .fp_sample_idx(dims[2])
    assay_samples <- stats::setNames(lapply(an, function(a) {
      m <- SummarizedExperiment::assay(object, a)
      ri <- .fp_sample_idx(nrow(m))
      as.matrix(m[ri, ci, drop = FALSE])
    }), an)
    cd <- as.data.frame(SummarizedExperiment::colData(object))
    list(class = "SingleCellExperiment", dims = as.integer(dims),
         dimnames_hash = .fp_hash(dn),
         values_hash = .fp_hash(list(assays = assay_samples, colData = cd)))
  } else if (methods::is(object, "Matrix") || is.matrix(object)) {
    dims <- dim(object)
    stopifnot(!is.null(dims))
    dn <- list(rownames = rownames(object), colnames = colnames(object))
    ri <- .fp_sample_idx(dims[1]); ci <- .fp_sample_idx(dims[2])
    list(class = "matrix", dims = as.integer(dims),
         dimnames_hash = .fp_hash(dn),
         values_hash = .fp_hash(as.matrix(object[ri, ci, drop = FALSE])))
  } else if (methods::is(object, "DataFrame") || is.data.frame(object)) {
    df <- as.data.frame(object)
    dims <- dim(df)
    dn <- list(rownames = rownames(df), colnames = colnames(df))
    ri <- .fp_sample_idx(dims[1]); ci <- .fp_sample_idx(dims[2])
    list(class = "data.frame", dims = as.integer(dims),
         dimnames_hash = .fp_hash(dn),
         values_hash = .fp_hash(df[ri, ci, drop = FALSE]))
  } else if (is.list(object)) {
    list(class = "list", dims = c(length = length(object)),
         dimnames_hash = .fp_hash(list(names = names(object))),
         values_hash = .fp_hash(lapply(object, fingerprint)))
  } else if (is.atomic(object) && is.null(dim(object))) {
    n <- length(object)
    idx <- .fp_sample_idx(n)
    list(class = paste0("vector:", typeof(object)), dims = c(length = as.integer(n)),
         dimnames_hash = .fp_hash(list(names = names(object))),
         values_hash = .fp_hash(unname(object[idx])))
  } else {
    stop("fingerprint(): unsupported object class: ", paste(class(object), collapse = ", "))
  }
}

.fp_dims_txt <- function(dims) paste(vapply(dims, function(d) format(d, big.mark = ","), ""), collapse = " x ")

#' The message a failing fingerprint check stops with
#'
#' Names the reference step and what differs: rows or columns added or missing when the
#' dimensions themselves differ, otherwise names or values. A reader can confirm the
#' difference without rereading the code.
#'
#' @param label what is being written, e.g. `"write_artifact(A011)"`
#' @param ref_label the step the object should match, e.g. `"step 4 (filter)"`
#' @param expected_fp the fingerprint recorded by that step
#' @param actual_fp the fingerprint of the object being written
#' @return a single string
#' @export
fingerprint_message <- function(label, ref_label, expected_fp, actual_fp) {
  bits <- character()
  if (!identical(expected_fp$dims, actual_fp$dims)) {
    ed <- expected_fp$dims; ad <- actual_fp$dims
    if (length(ed) >= 1 && length(ad) >= 1 && ed[1] != ad[1])
      bits <- c(bits, sprintf("%s rows %s; no step declares it.",
                              format(abs(ed[1] - ad[1]), big.mark = ","),
                              if (ad[1] < ed[1]) "are missing" else "were added"))
    if (length(ed) >= 2 && length(ad) >= 2 && ed[2] != ad[2])
      bits <- c(bits, sprintf("%s columns %s; no step declares it.",
                              format(abs(ed[2] - ad[2]), big.mark = ","),
                              if (ad[2] < ed[2]) "are missing" else "were added"))
  } else if (!identical(expected_fp$dimnames_hash, actual_fp$dimnames_hash)) {
    bits <- "dimensions match but the row/column names (or, for a SingleCellExperiment, the assay, colData or rowData names) differ; no step declares it."
  } else if (!identical(expected_fp$values_hash, actual_fp$values_hash)) {
    bits <- "dimensions and names match but the sampled values differ; no step declares it."
  }
  sprintf("%s: the object does not match the last declared step.\n  after %s: %s\n  object being written:    %s\n  %s",
          label, ref_label, .fp_dims_txt(expected_fp$dims), .fp_dims_txt(actual_fp$dims),
          paste(bits, collapse = " "))
}

#' Refuse an object that the last declared step does not explain
#'
#' The guard a writer calls before any file is written, so a mismatch writes nothing.
#' An undeclared operation then stops the script that makes it, in the analyst's own
#' run, before any auditor sees it.
#'
#' @param object the object about to be written
#' @param expected_fp the fingerprint the last declared step recorded; `NULL` checks nothing,
#'   so a manifest written before fingerprints existed still writes
#' @param label what is being written, e.g. `"write_artifact(A011)"`
#' @param ref_label the step the object should match, e.g. `"step 4 (filter)"`
#' @return invisibly `NULL`; stops with [fingerprint_message()] on a mismatch
#' @export
check_fingerprint <- function(object, expected_fp, label, ref_label) {
  if (is.null(expected_fp)) return(invisible(NULL))
  actual_fp <- fingerprint(object)
  if (!identical(actual_fp, expected_fp))
    stop(fingerprint_message(label, ref_label, expected_fp, actual_fp), call. = FALSE)
  invisible(NULL)
}
