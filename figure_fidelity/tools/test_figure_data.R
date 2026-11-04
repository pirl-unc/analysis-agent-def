#!/usr/bin/env Rscript
# Self-test of lib/figure_data.R on synthetic data. Needs R with yaml and
# housekeeping (both in agent_r); no project.
#
#     Rscript tools/test_figure_data.R
#
# Ends with "0 expectation(s) failed" when every helper returns what the data say.

script_dir <- housekeeping::get_script_dir_path(sourced_file = FALSE)
source(file.path(script_dir, "..", "lib", "figure_data.R"))

failures <- 0
expect <- function(ok, what, got = NULL, want = NULL) {
    detail <- if (!is.null(got)) sprintf(": got %s, want %s", paste(format(got), collapse = ","),
                                         paste(format(want), collapse = ",")) else ""
    cat(sprintf("%-4s %s%s\n", if (ok) "ok" else "FAIL", what, detail))
    if (!ok) failures <<- failures + 1
    invisible(ok)
}
expect_equal <- function(got, want, what, tol = 1e-9) {
    expect(length(got) == length(want) && all(abs(got - want) <= tol), what, got, want)
}

# fig_project_root: walks up to the directory holding contract.lock.yaml.
root <- file.path(tempdir(), "proj")
deep <- file.path(root, "workspace", "audit", "figures", "F00", "verification")
dir.create(deep, recursive = TRUE, showWarnings = FALSE)
invisible(file.create(file.path(root, "contract.lock.yaml")))
expect(identical(fig_project_root(deep), normalizePath(root)), "fig_project_root finds the lock five levels up")
expect(identical(fig_project_root(root), normalizePath(root)), "fig_project_root accepts the root itself")
no_lock <- tryCatch({ fig_project_root(tempdir()); FALSE }, error = function(e) TRUE)
expect(no_lock, "fig_project_root stops when no lock is above the start")

# fig_group_stats: known quartiles per group, and log10 columns on request.
values <- c(1, 2, 3, 4, 5, 10, 100, 1000)
groups <- c(rep("a", 5), rep("b", 3))
st <- fig_group_stats(values, groups)
expect(identical(st$group, c("a", "b")), "groups in sorted order", st$group, c("a", "b"))
expect_equal(st$n, c(5, 3), "n per group")
expect_equal(st[st$group == "a", c("min", "q25", "median", "q75", "max", "mean")],
             c(1, 2, 3, 4, 5, 3), "group a summary")
expect_equal(st[st$group == "b", c("min", "median", "max", "mean")], c(10, 100, 1000, 370), "group b summary")
expect(!any(grepl("^log10_", names(st))), "no log10 columns unless asked")
stl <- fig_group_stats(values, groups, log10 = TRUE)
expect_equal(stl[stl$group == "b", c("log10_min", "log10_median", "log10_max")], c(1, 2, 3), "log10 summary of group b")
expect_equal(stl[stl$group == "b", "log10_mean"], 2, "log10 mean is the mean of the logs, not the log of the mean")
bad <- tryCatch({ fig_group_stats(1:3, c("a", "b")); FALSE }, error = function(e) TRUE)
expect(bad, "fig_group_stats stops on unequal lengths")
fac <- fig_group_stats(values, factor(groups, levels = c("b", "a")))
expect(identical(fac$group, c("b", "a")), "a factor keeps its level order", fac$group, c("b", "a"))

# fig_violin_quantiles: a symmetric sample has its violin median at its centre, the
# quantiles are monotone, and a wide-tailed sample's density quartiles sit inside the
# sample's (the kernel smooths mass outward, the trim cuts it at the range).
sym <- c(-3, -1, -0.5, 0, 0.5, 1, 3)
vq <- fig_violin_quantiles(sym)
expect(abs(vq[["violin_q50"]]) < 0.02, "violin median of a symmetric sample is its centre", vq[["violin_q50"]], 0)
expect(vq[["violin_q25"]] < vq[["violin_q50"]] && vq[["violin_q50"]] < vq[["violin_q75"]], "violin quantiles are monotone")
lg <- fig_violin_quantiles(10^sym, log10 = TRUE)
expect_equal(log10(lg), vq, "log10 = TRUE estimates on the logs and returns the original scale", tol = 1e-9)
expect(identical(names(fig_violin_quantiles(sym, probs = c(.1, .9))), c("violin_q10", "violin_q90")), "quantile names follow probs")
cv <- fig_violin_curve(sym)
expect(nrow(cv) == 512 && max(cv$rel) == 1 && min(cv$x) == -3 && max(cv$x) == 3, "fig_violin_curve spans the range with rel at most 1")
expect(abs(cv$x[which.max(cv$rel)]) < 0.02, "fig_violin_curve peaks at the symmetric sample's centre", cv$x[which.max(cv$rel)], 0)

# fig_extremes: the k points with the smallest and largest x and y, per group.
df <- data.frame(id = paste0("p", 1:8), x = c(5, 1, 9, 3, 7, 2, 8, 4), y = c(50, 10, 90, 30, 70, 20, 80, 40),
                 f = rep(c("L", "R"), each = 4), stringsAsFactors = FALSE)
ex <- fig_extremes(df, "x", "y", "id", k = 1)
expect(identical(ex$which, c("min_x", "max_x", "min_y", "max_y")), "one row per extreme when k = 1")
expect(identical(ex$id, c("p2", "p3", "p2", "p3")), "extreme ids", ex$id, c("p2", "p3", "p2", "p3"))
expect_equal(ex$x, c(1, 9, 1, 9), "extreme x values")
ex2 <- fig_extremes(df, "x", "y", "id", k = 2)
expect_equal(nrow(ex2), 8, "k = 2 gives eight rows")
expect(identical(ex2$id[ex2$which == "max_y"], c("p3", "p7")), "two largest y in decreasing order")
exg <- fig_extremes(df, "x", "y", "id", group = "f", k = 1)
expect(identical(names(exg)[1], "group"), "grouped extremes carry a group column")
expect(identical(exg$id[exg$group == "R" & exg$which == "min_x"], "p6"), "min x within facet R is p6")
expect_equal(nrow(exg), 8, "two facets times four extremes")

# fig_sample_points: reproducible, sorted by row, never more rows than the data.
s1 <- fig_sample_points(df, "x", "y", "id", n = 3)
s2 <- fig_sample_points(df, "x", "y", "id", n = 3)
expect(identical(s1, s2), "the same seed gives the same sample")
expect_equal(nrow(s1), 3, "n rows when n < nrow")
expect(all(s1$id %in% df$id) && all(s1$x == df$x[match(s1$id, df$id)]), "sampled x values belong to their ids")
expect(!is.unsorted(match(s1$id, df$id)), "sample rows keep data order")
s3 <- fig_sample_points(df, "x", "y", "id", n = 20)
expect_equal(nrow(s3), 8, "n capped at nrow")

# fig_write_tsv: round trip.
p <- fig_write_tsv(st, file.path(deep, "stats.tsv"))
back <- read.delim(p, stringsAsFactors = FALSE)
expect(identical(names(back), names(st)) && nrow(back) == 2, "tsv round trip keeps columns and rows")
expect_equal(back$median, st$median, "tsv round trip keeps values")

# fig_sha256, fig_dir, fig_manifest, fig_read_source on a synthetic figure with a checksummed rds.
figdir <- file.path(root, "workspace", "figures", "F00_synthetic")
dir.create(figdir, recursive = TRUE, showWarnings = FALSE)
rds <- file.path(root, "workspace", "artifact.rds")
saveRDS(df, rds)
sha <- fig_sha256(rds)
expect(identical(sha, strsplit(system2("sha256sum", shQuote(rds), stdout = TRUE), " ")[[1]][1]), "fig_sha256 agrees with the sha256sum command")
yaml::write_yaml(list(figure_id = "F00", sources = list(list(artifact_id = "A00", path = "../../artifact.rds", sha256 = sha))),
                 file.path(figdir, "manifest.yaml"))
expect(identical(fig_dir(root, "F00"), figdir), "fig_dir resolves the ID prefix")
m <- fig_manifest(root, "F00")
expect(identical(m$figure_id, "F00"), "fig_manifest reads the manifest")
got <- fig_read_source(root, m, "A00")
expect(identical(got, df), "fig_read_source returns the artifact when the checksum matches")
saveRDS(rbind(df, df[1, ]), rds)
tampered <- tryCatch({ fig_read_source(root, m, "A00"); FALSE }, error = function(e) grepl("checksum", conditionMessage(e)))
expect(tampered, "fig_read_source refuses an artifact whose checksum changed")
missing <- tryCatch({ fig_read_source(root, m, "A99"); FALSE }, error = function(e) TRUE)
expect(missing, "fig_read_source stops on an unknown artifact_id")
# one artifact listed with two files: `path` tells them apart
side <- file.path(root, "workspace", "sidecar.rds")
saveRDS(list(a = 1), side)
saveRDS(df, rds)
yaml::write_yaml(list(figure_id = "F00", sources = list(list(artifact_id = "A00", path = "../../artifact.rds", sha256 = sha),
                                                        list(artifact_id = "A00", path = "../../sidecar.rds", sha256 = fig_sha256(side)))),
                 file.path(figdir, "manifest.yaml"))
m <- fig_manifest(root, "F00")
two <- tryCatch({ fig_read_source(root, m, "A00"); FALSE }, error = function(e) grepl("2 sources", conditionMessage(e)))
expect(two, "fig_read_source stops when an artifact has two files and no path is given")
expect(identical(fig_read_source(root, m, "A00", path = "sidecar")$a, 1), "fig_read_source picks the file whose path matches")

# A figure whose sources are tables: read by file type, with the same checksum test.
tsv <- file.path(root, "workspace", "table.tsv")
write.table(data.frame(group = c("a", "b"), n = c(3, 4)), tsv, sep = "\t", quote = FALSE, row.names = FALSE)
csv <- file.path(root, "workspace", "table.csv")
write.csv(data.frame(group = c("a", "b"), n = c(3, 4)), csv, quote = FALSE, row.names = FALSE)
png <- file.path(root, "workspace", "panel.png")
writeBin(as.raw(c(137, 80, 78, 71)), png)
yaml::write_yaml(list(figure_id = "F00", sources = list(
        list(artifact_id = "A01", path = "../../table.tsv", sha256 = fig_sha256(tsv)),
        list(artifact_id = "A02", path = "../../table.csv", sha256 = fig_sha256(csv)),
        list(artifact_id = "A03", path = "../../panel.png", sha256 = fig_sha256(png)))),
                 file.path(figdir, "manifest.yaml"))
m <- fig_manifest(root, "F00")
tab <- fig_read_source(root, m, "A01")
expect(identical(tab$group, c("a", "b")) && identical(tab$n, c("3", "4")),
       "fig_read_source reads a TSV source as character columns")
expect(identical(fig_read_source(root, m, "A02")$n, c("3", "4")), "fig_read_source reads a CSV source")
write.table(data.frame(group = "a", n = 9), tsv, sep = "\t", quote = FALSE, row.names = FALSE)
changed <- tryCatch({ fig_read_source(root, m, "A01"); FALSE }, error = function(e) grepl("checksum", conditionMessage(e)))
expect(changed, "fig_read_source refuses a TSV source whose checksum changed")
expect(identical(fig_read_source(root, m, "A03", as_is = TRUE), normalizePath(png)),
       "fig_read_source with as_is returns the verified path")
unreadable <- tryCatch({ fig_read_source(root, m, "A03"); FALSE }, error = function(e) grepl("as_is", conditionMessage(e)))
expect(unreadable, "fig_read_source stops on a file type it does not read, naming as_is")

cat(sprintf("\n%d expectation(s) failed\n", failures))
quit(status = if (failures > 0) 1 else 0)
