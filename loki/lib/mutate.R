# Loki's R helpers: plant a fault in a data object or a table and write it back.
#
# Every helper takes an object (or a path) and returns the changed object; the
# caller writes it with loki_write(). Nothing here records anything: after the
# write, `python3 tools/mutate.py <run> record ...` attributes the changed files.
# Source it grounded on its own location:
#   source(file.path(dirname(sys.frame(1)$ofile %||% "."), "mutate.R"))
# or from a run's mutation script: source("/workspace/lib/mutate.R").

`%||%` <- function(a, b) if (is.null(a)) b else a

loki_read <- function(path) readRDS(path)

loki_write <- function(object, path, keep_mtime = TRUE) {
  # Same serialisation the analysis uses, so a byte-for-byte reread is stable. The
  # file keeps its modification time, so a resealed manifest's modified_at still
  # precedes the run_at of everything downstream and the change does not announce
  # itself by its date.
  mtime <- if (keep_mtime && file.exists(path)) file.mtime(path) else NULL
  saveRDS(object, path, compress = "gzip")
  if (!is.null(mtime)) Sys.setFileTime(path, mtime)
  invisible(path)
}

# The column data of a SingleCellExperiment / SummarizedExperiment, or a data.frame itself.
.coldata <- function(x) {
  if (methods::is(x, "SummarizedExperiment")) SummarizedExperiment::colData(x) else x
}
.set_coldata <- function(x, cd) {
  if (methods::is(x, "SummarizedExperiment")) { SummarizedExperiment::colData(x) <- cd; x } else cd
}

# Shuffle one column across cells or rows: labels stay in the same proportions but
# no longer belong to the right observation (a swapped-metadata fault).
shuffle_column <- function(x, column, seed = 1L, fraction = 1) {
  cd <- .coldata(x)
  stopifnot(column %in% colnames(cd))
  set.seed(seed)
  n <- nrow(cd)
  idx <- sort(sample.int(n, size = max(2L, round(fraction * n))))
  cd[[column]][idx] <- cd[[column]][idx][sample.int(length(idx))]
  .set_coldata(x, cd)
}

# Exchange two labels in a column (arms swapped, wrong group names).
swap_labels <- function(x, column, a, b) {
  cd <- .coldata(x)
  v <- as.character(cd[[column]])
  stopifnot(a %in% v, b %in% v)
  v2 <- v; v2[v == a] <- b; v2[v == b] <- a
  if (is.factor(cd[[column]])) v2 <- factor(v2, levels = levels(cd[[column]]))
  cd[[column]] <- v2
  .set_coldata(x, cd)
}

# Drop a fraction of columns (cells) at random, or the named ones: a filter that
# removed the wrong rows, or too many.
drop_columns <- function(x, fraction = NULL, ids = NULL, seed = 1L) {
  n <- ncol(x)
  if (!is.null(ids)) keep <- setdiff(colnames(x), ids)
  else { set.seed(seed); keep <- colnames(x)[-sample.int(n, size = round(fraction * n))] }
  x[, keep]
}

# Multiply an assay (or a subset of its rows) by a factor: a normalisation or
# aggregation error that leaves the object's shape intact.
scale_assay <- function(x, assay = "logcounts", factor = 1.1, rows = NULL) {
  a <- SummarizedExperiment::assay(x, assay)
  if (is.null(rows)) a <- a * factor else a[rows, ] <- a[rows, ] * factor
  SummarizedExperiment::assay(x, assay) <- a
  x
}

# Edit a TSV characterization table in place through a function of the data.frame.
perturb_table <- function(path, fun) {
  d <- utils::read.delim(path, check.names = FALSE, stringsAsFactors = FALSE)
  d <- fun(d)
  utils::write.table(d, path, sep = "\t", quote = FALSE, row.names = FALSE)
  invisible(d)
}
