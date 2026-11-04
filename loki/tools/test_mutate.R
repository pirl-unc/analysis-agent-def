#!/usr/bin/env Rscript
# Self-test of lib/mutate.R on a synthetic SingleCellExperiment and a TSV.
# Ends with "N expectation(s) failed". Run it in the agent_r image.
suppressPackageStartupMessages({ library(SingleCellExperiment) })
source(file.path(dirname(normalizePath(sub("--file=", "", grep("--file=", commandArgs(), value = TRUE)))), "..", "lib", "mutate.R"))

failed <- 0
expect <- function(cond, what) { cat(if (isTRUE(cond)) "ok   " else "FAIL ", what, "\n", sep = ""); if (!isTRUE(cond)) failed <<- failed + 1 }

set.seed(7)
m <- matrix(rpois(200 * 50, 2), nrow = 200, dimnames = list(paste0("g", 1:200), paste0("c", 1:50)))
sce <- SingleCellExperiment(list(counts = m, logcounts = log1p(m)),
                            colData = DataFrame(condition = rep(c("A", "B"), each = 25), depth = colSums(m)))

s <- shuffle_column(sce, "condition", seed = 3)
expect(identical(table(s$condition), table(sce$condition)), "shuffle_column keeps the label proportions")
expect(any(s$condition != sce$condition), "shuffle_column moves labels")

w <- swap_labels(sce, "condition", "A", "B")
expect(all(w$condition[1:25] == "B") && all(w$condition[26:50] == "A"), "swap_labels exchanges the two labels")

d <- drop_columns(sce, fraction = 0.2, seed = 1)
expect(ncol(d) == 40, "drop_columns removes the fraction asked (10 of 50)")
d2 <- drop_columns(sce, ids = c("c1", "c2"))
expect(ncol(d2) == 48 && !any(c("c1", "c2") %in% colnames(d2)), "drop_columns removes the named cells")

sc <- scale_assay(sce, "logcounts", factor = 2, rows = c("g1", "g2"))
expect(all(assay(sc, "logcounts")["g1", ] == 2 * assay(sce, "logcounts")["g1", ]) &&
       all(assay(sc, "logcounts")["g3", ] == assay(sce, "logcounts")["g3", ]), "scale_assay scales only the named rows")

tmp <- tempfile(fileext = ".rds")
loki_write(sc, tmp)
expect(identical(assay(loki_read(tmp), "logcounts"), assay(sc, "logcounts")), "loki_write / loki_read round-trip")
old_time <- as.POSIXct("2026-01-02 03:04:05", tz = "UTC"); Sys.setFileTime(tmp, old_time)
loki_write(sc, tmp)
expect(abs(as.numeric(file.mtime(tmp)) - as.numeric(old_time)) < 2, "loki_write keeps the file's modification time")
loki_write(sc, tmp, keep_mtime = FALSE)
expect(as.numeric(file.mtime(tmp)) - as.numeric(old_time) > 60, "loki_write(keep_mtime = FALSE) lets the time move")

tsv <- tempfile(fileext = ".tsv")
write.table(data.frame(arm = c("A", "B"), pct = c(10.5, 20.5)), tsv, sep = "\t", quote = FALSE, row.names = FALSE)
perturb_table(tsv, function(d) { d$pct[d$arm == "B"] <- 25.5; d })
expect(read.delim(tsv)$pct[2] == 25.5, "perturb_table edits the table in place")

cat(failed, "expectation(s) failed\n")
quit(status = if (failed > 0) 1 else 0)
