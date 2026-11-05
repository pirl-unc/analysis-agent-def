#!/usr/bin/env Rscript
# Self-test of the per-kind step checks in lib/audit_helpers.R on synthetic data.
#
#   Rscript tools/test_audit_helpers.R   (from this repository, wherever it is bound)
#
# Each kind is checked once on data that satisfies the declared step (expect PASS)
# and once on data that violates it in the way the check must catch (expect FAIL):
# a z-score along the wrong axis, a log with the wrong base, a filter that kept a
# cell the rule drops, a selecting model's sidecar with the population variance or
# a selection by another column, and so on. Exit status is non-zero when any expectation
# fails. Run it after changing the helpers and before the first audit of a session
# in a new image.

source(file.path(dirname(sub("--file=", "", grep("--file=", commandArgs(), value = TRUE))), "..", "lib", "audit_helpers.R"))
audit_subject("A01")   # every check below is built as T-A01-<entry>

set.seed(1)
G <- 200; C <- 120
counts <- matrix(rpois(G * C, lambda = 3), G, C,
                 dimnames = list(paste0("g", seq_len(G)), paste0("c", seq_len(C))))
sf <- colSums(counts) / mean(colSums(counts)); names(sf) <- colnames(counts)
norm <- t(t(counts) / sf)
logc <- log2(norm + 1)
z_gene <- t(scale(t(logc)))                       # per gene across cells, sd with n - 1
z_wrong <- scale(logc)                            # per cell: the wrong axis
attributes(z_gene)[c("scaled:center", "scaled:scale")] <- NULL
attributes(z_wrong)[c("scaled:center", "scaled:scale")] <- NULL

failures <- 0
expect <- function(check, status) {
    ok <- identical(check$status, status)
    cat(sprintf("%-4s %-8s %s\n     observed: %s\n", if (ok) "ok" else "BAD", check$status, check$description, check$observed))
    if (!ok) failures <<- failures + 1
}
# a labelled boolean expectation, and whether an expression stops
check_id <- function(label, ok) { cat(if (ok) "ok   " else "FAIL ", label, "\n"); if (!ok) failures <<- failures + 1 }
fails <- function(expr) inherits(tryCatch(expr, error = function(e) e), "error")

## standardize
expect(audit_step_standardize(1, z_gene, axis = "rows", sd = "sample", input = logc), "PASS")
expect(audit_step_standardize(2, z_wrong, axis = "rows", sd = "sample"), "FAIL")
expect(audit_step_standardize(3, z_gene, axis = "rows", sd = "population"), "FAIL")

## log
expect(audit_step_log(4, norm, logc, base = 2, pseudocount = 1), "PASS")
expect(audit_step_log(5, norm, logc, base = exp(1), pseudocount = 1), "FAIL")

## normalize
expect(audit_step_normalize(6, counts, norm, axis = "cols", size_factors = sf), "PASS")
expect(audit_step_normalize(7, counts, norm, axis = "cols", size_factors = 1 / sf), "FAIL")
cpm <- t(t(counts) / colSums(counts)) * 1e4
expect(audit_step_normalize(8, counts, cpm, axis = "cols", target = 1e4), "PASS")
expect(audit_step_normalize(9, counts, cpm, axis = "cols", target = 1e6), "FAIL")

## filter
keep <- colSums(counts) >= 600
kept <- colnames(counts)[keep]
expect(audit_step_filter(10, colnames(counts), kept, keep), "PASS")
expect(audit_step_filter(11, colnames(counts), c(kept, "not_a_cell")), "FAIL")
expect(audit_step_filter(12, colnames(counts), c(kept, colnames(counts)[!keep][1]), keep), "FAIL")

## downsample
target <- 500
eligible <- counts[, colSums(counts) >= target]
# thin each eligible cell to exactly `target` counts by sampling reads
thin <- sapply(colnames(eligible), function(cell) {
    x <- eligible[, cell]; idx <- rep(seq_along(x), x); s <- sample(idx, target)
    tabulate(s, nbins = length(x))
})
dimnames(thin) <- dimnames(eligible)
expect(audit_step_downsample(13, counts, thin, axis = "cols", target = target), "PASS")
bad_thin <- thin; bad_thin[1, 1] <- bad_thin[1, 1] + 1
expect(audit_step_downsample(14, counts, bad_thin, axis = "cols", target = target), "FAIL")

## scale
mm <- t(apply(logc, 1, function(x) (x - min(x)) / (max(x) - min(x))))
expect(audit_step_scale(15, mm, axis = "rows", range = c(0, 1), input = logc), "PASS")
expect(audit_step_scale(16, mm * 2, axis = "rows", range = c(0, 1)), "FAIL")

## aggregate
groups <- setNames(rep(c("a", "b", "c"), length.out = C), colnames(counts))
pb <- sapply(unique(groups), function(g) rowSums(counts[, groups == g, drop = FALSE]))
expect(audit_step_aggregate(17, counts, pb, axis = "cols", groups = groups, statistic = sum), "PASS")
expect(audit_step_aggregate(18, counts, pb, axis = "cols", groups = groups, statistic = mean), "FAIL")

## classify
score <- setNames(rnorm(C), colnames(counts))
labels <- ifelse(score > 0.5, "high", "low"); names(labels) <- names(score)
expect(audit_step_classify(19, score, labels, function(s) ifelse(s > 0.5, "high", "low")), "PASS")
expect(audit_step_classify(20, score, labels, function(s) ifelse(s > 0, "high", "low")), "FAIL")

## embed and cluster (contract v0.1.42): two well-separated blobs in a 2-d input
## space; a faithful embedding (the same 2 dimensions plus tiny noise) keeps
## each point's neighbours, a shuffled one does not, and a coherent clustering
## agrees with its neighbourhood's plurality label.
set.seed(2)
n_blob <- 150; n_pts <- 2 * n_blob
blob <- rep(c("x", "y"), each = n_blob)
Xspace <- rbind(matrix(rnorm(n_blob * 2, mean = 0), n_blob, 2), matrix(rnorm(n_blob * 2, mean = 12), n_blob, 2))
rownames(Xspace) <- paste0("u", seq_len(n_pts))
faithful_embed <- Xspace + matrix(rnorm(n_pts * 2, sd = 0.01), n_pts, 2); rownames(faithful_embed) <- rownames(Xspace)
shuffled_embed <- faithful_embed[sample(n_pts), ]; rownames(shuffled_embed) <- rownames(Xspace)
expect(audit_step_embed(21, Xspace, faithful_embed, k = 10, bound = 0.5, n = 100, seed = 9001), "PASS")
expect(audit_step_embed(22, Xspace, shuffled_embed, k = 10, bound = 0.5, n = 100, seed = 9001), "FAIL")

cluster_labels <- setNames(blob, rownames(Xspace))
shuffled_labels <- setNames(sample(blob), rownames(Xspace))
expect(audit_step_cluster(23, Xspace, cluster_labels, k = 10, n = 100, seed = 9001, bound = 0.9), "PASS")
expect(audit_step_cluster(24, Xspace, shuffled_labels, k = 10, n = 100, seed = 9001, bound = 0.9), "FAIL")
no_bound <- audit_step_cluster(25, Xspace, cluster_labels, k = 10, n = 100, seed = 9001)
if (!identical(no_bound$status, "WARN") || !identical(no_bound$cause, "declaration")) {
    cat("BAD   audit_step_cluster with no bound should be WARN, cause declaration\n"); failures <- failures + 1
} else cat("ok    audit_step_cluster with no bound is WARN, cause declaration\n")

## model (selecting): a fitted table as sidecar, three blocks, top 20 by bio; one step check
## holding the direct calculation and the re-applied rule, FAIL when either part fails
blk <- factor(rep(c("x", "y", "z"), length.out = C))
per_var <- sapply(levels(blk), function(l) apply(logc[, blk == l], 1, var))
per_mean <- sapply(levels(blk), function(l) rowMeans(logc[, blk == l]))
gv <- data.frame(feature_id = rownames(logc), mean = rowMeans(per_mean), total = rowMeans(per_var))
gv$tech <- predict(loess(total ~ mean, data = gv))
gv$bio <- gv$total - gv$tech
for (l in levels(blk)) { gv[[paste0("mean_", l)]] <- per_mean[, l]; gv[[paste0("total_", l)]] <- per_var[, l] }
top <- gv$feature_id[order(-gv$bio)][1:20]
gv$is_hvg <- gv$feature_id %in% top
two_stats <- list(total = function(x) audit_axis_sds(x, "rows")^2, mean = function(x) audit_axis_means(x, "rows"))
top_rule <- function(t) t$feature_id[order(-t$bio)][1:20]
ms <- audit_step_model_selection(22, gv, input = logc, observed = two_stats, block = blk,
                                 score = "bio", trend = "tech", rule = top_rule, selected = top, flag = "is_hvg")
expect(ms, "PASS"); if (!identical(ms$check_id, "T-A01-step-22")) failures <- failures + 1
gv_pop <- gv; for (l in levels(blk)) gv_pop[[paste0("total_", l)]] <- per_var[, l] * (sum(blk == l) - 1) / sum(blk == l)
expect(audit_step_model_selection(24, gv_pop, input = logc, observed = two_stats, block = blk,
                                  rule = top_rule, selected = top), "FAIL")      # population variance stored
gv_bio <- gv; gv_bio$bio <- gv_bio$bio + 1e-3
expect(audit_step_model_selection(26, gv_bio, input = logc, observed = two_stats, block = blk,
                                  score = "bio", trend = "tech", rule = top_rule, selected = top), "FAIL")  # bio != total - tech
expect(audit_step_model_selection(28, gv, input = logc, observed = two_stats, block = blk,
                                  rule = top_rule, selected = gv$feature_id[order(-gv$total)][1:20]), "FAIL")  # selected by total, not bio
expect(audit_step_model_selection(30, gv, input = logc, observed = two_stats, block = blk,
                                  rule = top_rule, selected = rev(top)), "FAIL")  # same set, wrong order
gv_flag <- gv; gv_flag$is_hvg[1:2] <- !gv_flag$is_hvg[1:2]
expect(audit_step_model_selection(32, gv_flag, input = logc, observed = two_stats, block = blk,
                                  rule = top_rule, selected = top, flag = "is_hvg"), "FAIL")  # flag marks another set
gv_one <- data.frame(feature_id = rownames(logc), total = apply(logc, 1, var))
expect(audit_step_model_selection(34, gv_one, input = logc,
                                  rule = function(t) t$feature_id[order(-t$total)][1:20],
                                  selected = gv_one$feature_id[order(-gv_one$total)][1:20]), "PASS")  # no block, default statistic
expect(audit_step_model_selection(36, gv_one[-1, ], input = logc,
                                  rule = function(t) t$feature_id[order(-t$total)][1:20],
                                  selected = gv_one$feature_id[order(-gv_one$total)][1:20]), "PASS")
expect(audit_step_model_selection(38, gv_one, input = logc[-1, ],
                                  rule = function(t) t$feature_id[order(-t$total)][1:20],
                                  selected = gv_one$feature_id[order(-gv_one$total)][1:20]), "FAIL")  # a feature absent from the input

## 2026-09-25 self-review: edge cases where a check stopped on NA or passed what it should catch
## standardize: a zero-variance gene scaled to NaN was dropped by na.rm and the check passed
z_nan <- z_gene; z_nan[1, ] <- NaN
expect(audit_step_standardize(40, z_nan, axis = "rows", sd = "sample"), "FAIL")
## sds: a constant unit's one-pass sum of squares can round below 0 (-7.3e-12 for this value over
## 997 units; about 1 constant in 8 does), which gave NaN; its sd is now finite and near 0
const <- matrix(7.6988470274955034, 1, 997)
sd_const <- audit_axis_sds(const, "rows")
check_id("audit_axis_sds of a constant unit is finite and near 0, not NaN", is.finite(sd_const) && sd_const < 1e-6)
## normalize: a pseudocount added to the zeros kept the nonzero ratios constant and passed
norm_pc <- norm; norm_pc[counts == 0] <- 0.5
expect(audit_step_normalize(41, counts, norm_pc, axis = "cols", size_factors = sf), "FAIL")
## normalize: a cell with no counts at all stopped the check (median of nothing, NA in `if`)
counts_z <- counts; counts_z[, 1] <- 0; norm_z <- t(t(counts_z) / sf)
nz_check <- audit_step_normalize(42, counts_z, norm_z, axis = "cols", size_factors = sf, n_units = C)
expect(nz_check, "PASS")
check_id("normalize names a sampled unit that is all zero", grepl("1 sampled units all zero", nz_check$observed, fixed = TRUE))
## filter: a repeated output cell was invisible to setdiff
expect(audit_step_filter(43, colnames(counts), c(kept, kept[1]), keep), "FAIL")
## filter: an NA in the rule counts as dropped, as subset() does, and is named
keep_na <- keep; keep_na[which(!keep)[1]] <- NA
f_na <- audit_step_filter(44, colnames(counts), kept, keep_na)
expect(f_na, "PASS"); check_id("filter names the NA rule values", grepl("NA for 1 input", f_na$observed, fixed = TRUE))
## aggregate: an output missing a group, or holding one the input lacks, passed when the sample missed it
expect(audit_step_aggregate(45, counts, pb[, c("a", "b")], axis = "cols", groups = groups, statistic = sum), "FAIL")
expect(audit_step_aggregate(46, counts, cbind(pb, d = 0), axis = "cols", groups = groups, statistic = sum), "FAIL")
## classify: an NA label stopped the check with "missing value where TRUE/FALSE needed"
labels_na <- labels; labels_na[1] <- NA
expect(audit_step_classify(47, score, labels_na, function(s) ifelse(s > 0.5, "high", "low"), n = C), "FAIL")
## cluster: a tie for the plurality counted as disagreement when the unit's label sorted second
tie_space <- rbind(c(0, 0), c(1, 0), c(-1, 0), c(10, 0), c(11, 0)); rownames(tie_space) <- paste0("t", 1:5)
tie_labels <- setNames(c("b", "a", "b", "z", "z"), rownames(tie_space))
# t1 (b) has neighbours a and b, t3 (b) has b and a: both tie and agree; t2 (a) has b and b
tie <- audit_step_cluster(48, tie_space[1:3, ], tie_labels[1:3], k = 2, n = 3, seed = 1)
check_id("cluster counts a tied plurality as agreement (2 of 3 units)", grepl("^0.667 of 3", tie$observed))
## find_step: a predicate returning NA for one step neither matches nor indexes NA
check_id("audit_find_step treats a predicate's NA as no match",
         identical(audit_find_step(list(operation = list(steps = list(
             list(kind = "filter", description = "a"), list(kind = "filter", description = "b")))),
             "filter", match = function(s) if (s$description == "a") NA else TRUE)$position, 2L))
## model selection: an NA in the sidecar stopped the check instead of failing it
gv_na <- gv_one <- data.frame(feature_id = rownames(logc), total = apply(logc, 1, var)); gv_na$total[5] <- NA
expect(audit_step_model_selection(49, gv_na, input = logc,
                                  rule = function(t) t$feature_id[order(-t$total)][1:20],
                                  selected = gv_one$feature_id[order(-gv_one$total)][1:20]), "FAIL")

## audit_append_checks: a second stage3.R run replaces T-<ID>-code, not repeat it; the run guard
tree <- tempfile("append"); audit_subject("A01")
audit_write_result(tree, "A01", "transformation", list(name = "t", commit = "0"), list(version = "v0.1.42", commit = "0"),
                   list(list(id = "A01")), list(audit_check("inputs", "PASS", "d", 1, 1, "inspection")),
                   limitations = "one", run_id = "R1")
code_pass <- audit_check("code", "PASS", "d", 1, 1, "inspection")
code_warn <- audit_check("code", "WARN", "d", 1, 1, "inspection")
audit_append_checks(tree, "A01", list(code_pass), "Stage 3 reads the script.", run_id = "R1")
audit_append_checks(tree, "A01", list(code_warn), "Stage 3 reads the script.", run_id = "R1")
res <- yaml::read_yaml(file.path(tree, "A01", "audit.yaml"))
ids <- vapply(res$checks, function(k) k$check_id, character(1))
check_id("append twice: one T-A01-code, the second reading's, status recomputed",
         identical(ids, c("T-A01-inputs", "T-A01-code")) && identical(res$checks[[2]]$status, "WARN") && identical(res$status, "WARN"))
check_id("append twice: a limitation is listed once", sum(unlist(res$limitations) == "Stage 3 reads the script.") == 1)
check_id("append refuses a result from another run", fails(audit_append_checks(tree, "A01", list(code_pass), run_id = "R2")))

## code (Stage 3, D-65): a declared transformation, an undeclared operation that changes the
## output (FAIL, naming it), an undeclared operation that changes nothing in the output and is
## exempt (a stored metadata table — not a step of the transformation, so never undeclared, and
## dropping it from the operations list must not lower the status), and an undeclared operation
## that changes no value but shapes what the reader sees (WARN, cause declaration).
op_declared <- list(description = "counts extracted from the RNA/counts layer (step 1)", lines = "12-14", declared = TRUE, changes_output = TRUE)
op_undeclared_changing <- list(description = "an undeclared risk_score column written into colData", lines = "20", declared = FALSE, changes_output = TRUE)
op_undeclared_display <- list(description = "the export's gene_annotations table (58396 x 4) stored under metadata()", lines = "31-33", declared = FALSE, changes_output = FALSE)
op_undeclared_shown <- list(description = "the panel's y axis capped at 40 with no declared limit", lines = "31", declared = FALSE, changes_output = FALSE, display_only = TRUE)

code_bad <- audit_code_check("fixture.R", list(op_declared, op_undeclared_changing, op_undeclared_display))
expect(code_bad, "FAIL")
if (!identical(code_bad$cause, "defect")) { cat("BAD   audit_code_check's FAIL is not cause defect by default\n"); failures <- failures + 1 } else cat("ok    audit_code_check: a FAIL is cause defect by default\n")
code_decl <- audit_code_check("fixture.R", list(op_declared, op_undeclared_changing), cause = "declaration")
if (!identical(code_decl$status, "FAIL") || !identical(code_decl$cause, "declaration")) { cat("BAD   audit_code_check does not take cause = declaration\n"); failures <- failures + 1 } else cat("ok    audit_code_check: cause = declaration gives a FAIL with that cause\n")
if (!is.null(audit_code_check("fixture.R", list(op_declared), cause = "declaration")$cause)) { cat("BAD   audit_code_check sets a cause on a PASS\n"); failures <- failures + 1 }
if (!grepl("risk_score", code_bad$observed, fixed = TRUE)) { cat("BAD   audit_code_check does not name the undeclared operation that changes the output\n"); failures <- failures + 1 }

code_shown <- audit_code_check("fixture.R", list(op_declared, op_undeclared_shown))
if (!identical(code_shown$status, "WARN") || !identical(code_shown$cause, "declaration")) { cat("BAD   audit_code_check does not warn on an undeclared display-only operation\n"); failures <- failures + 1 } else cat("ok    audit_code_check: an undeclared display-only operation is a WARN, cause declaration\n")
if (!grepl("y axis capped at 40", code_shown$observed, fixed = TRUE)) { cat("BAD   audit_code_check does not name the undeclared display-only operation\n"); failures <- failures + 1 } else cat("ok    audit_code_check names the undeclared display-only operation\n")
check_id("audit_code_check: display_only has to be a single logical",
         fails(audit_code_check("fixture.R", list(modifyList(op_undeclared_shown, list(display_only = "yes"))))))

code_clean <- audit_code_check("fixture.R", list(op_declared, op_undeclared_display))
if (!identical(code_clean$evidence, list("fixture.R", "verification/stage3.R")) && !identical(unlist(code_clean$evidence), c("fixture.R", "verification/stage3.R"))) { cat("BAD   audit_code_check does not cite the analysis script and its own stage3.R\n"); failures <- failures + 1 } else cat("ok    audit_code_check cites the analysis script and verification/stage3.R\n")
expect(code_clean, "PASS")
if (!grepl("gene_annotations", code_clean$observed, fixed = TRUE)) { cat("BAD   audit_code_check drops an operation that changes nothing from its observed list\n"); failures <- failures + 1 }

## code (2026-10-20): every operation cites its line range, and a declared expression is
## quoted against the script's own line, verbatim. The fixture script drops one declared
## term from its classification line while its stored output is the one a recompute from
## the declared rule reproduces, so only the reading of the line can catch it.
fx_dir <- tempfile("code_fixture_"); dir.create(fx_dir); fx <- file.path(fx_dir, "classify.R")
writeLines(c("d <- readRDS('in.rds')",
             "d$call <- d$q < 0.05 & d$depth >= 1000",
             "saveRDS(d, 'out.rds')"), fx)
declared_rule <- "d$q < 0.05 & d$depth >= 1000 & d$lineage == 'T'"
stored <- data.frame(q = c(0.01, 0.2), depth = c(2000, 3000), lineage = c("T", "T"))
stored$call <- stored$q < 0.05 & stored$depth >= 1000          # what the script wrote
recompute <- with(stored, q < 0.05 & depth >= 1000 & lineage == "T")
check_id("fixture: a recompute from the declared rule agrees with the stored output", identical(recompute, stored$call))
op_class <- function(script_expr) list(description = "call: q below 0.05, depth at least 1000, T lineage (step 2)", lines = "2",
    declared = TRUE, changes_output = TRUE, declared_expression = declared_rule, script_expression = script_expr)
code_drop <- audit_code_check(fx, list(op_class("d$q < 0.05 & d$depth >= 1000")))
check_id("audit_code_check: a script expression that drops a declared term is FAIL, quoting both with the line",
         identical(code_drop$status, "FAIL") && grepl(declared_rule, code_drop$observed, fixed = TRUE) &&
         grepl("line 2", code_drop$observed, fixed = TRUE) && grepl("not the same expression", code_drop$observed, fixed = TRUE))
writeLines(c("d <- readRDS('in.rds')", paste0("d$call <- ", declared_rule), "saveRDS(d, 'out.rds')"), fx)
code_same <- audit_code_check(fx, list(op_class(declared_rule)))
check_id("audit_code_check: the declared expression found verbatim at its line is PASS and says so",
         identical(code_same$status, "PASS") && grepl("the same expression", code_same$observed, fixed = TRUE))
op_nospace <- op_class(declared_rule); op_nospace$declared_expression <- gsub(" ", "", declared_rule)
check_id("audit_code_check: the comparison is verbatim, not normalised (a spacing difference is not the same expression)",
         identical(audit_code_check(fx, list(op_nospace))$status, "FAIL"))
check_id("audit_code_check: a quoted script expression absent from its cited lines stops",
         fails(audit_code_check(fx, list(op_class("d$q < 0.01")))))
check_id("audit_code_check: an operation with no line range stops, including the last one",
         fails(audit_code_check(fx, list(op_declared, list(description = "saveRDS of the output", declared = TRUE, changes_output = FALSE)))))
check_id("audit_code_check: a range in the description, the stage-3 convention so far, counts as cited",
         identical(audit_code_check(fx, list(list(description = "saveRDS of the output (3)", declared = TRUE, changes_output = FALSE)))$status, "PASS"))
check_id("audit_code_check: a declared expression without the script's own quoted beside it stops",
         fails(audit_code_check(fx, list(op_class(NULL)))))
check_id("audit_code_check: the observed list gives each operation's lines",
         grepl("lines 12-14", code_clean$observed, fixed = TRUE) && grepl("line 3", audit_code_check(fx, list(list(description = "saveRDS of the output (3)", declared = TRUE, changes_output = FALSE)))$observed, fixed = TRUE))

## code (2026-10-21): a declared expression that is code and differs from the script's is
## a step run otherwise (FAIL, cause defect); one written in prose, which no script text
## can equal, is a declaration to rewrite (WARN, cause declaration), and the two are
## listed apart in the observed text so the first is never read as the second.
fq <- file.path(fx_dir, "summarise.R")
writeLines(c("d <- readRDS('in.rds')",
             "p90 <- quantile(d$depth, 0.9, type = 7)",
             "d$pct <- round(100 * d$n / sum(d$n), 1)",
             "saveRDS(d, 'out.rds')"), fq)
op_quantile <- list(description = "90th percentile of depth (step 3)", lines = "2", declared = TRUE, changes_output = TRUE,
                    declared_expression = "quantile type 7", script_expression = "type = 7")
op_round <- function(declared) list(description = "percent of n, rounded (step 4)", lines = "3", declared = TRUE, changes_output = TRUE,
                                    declared_expression = declared, script_expression = "round(100 * d$n / sum(d$n), 1)")
code_prose <- audit_code_check(fq, list(op_quantile))
check_id("audit_code_check: a prose declaration the reading says nothing about is WARN cause declaration, not FAIL",
         identical(code_prose$status, "WARN") && identical(code_prose$cause, "declaration") &&
         grepl("whose agreement with the script this reading does not state", code_prose$observed, fixed = TRUE) &&
         !grepl("not found performed with its declared parameters", code_prose$observed, fixed = TRUE))

## prose the reading judges (2026-10-30, the user's decision): a declaration in the
## project's own words passes when the reading finds it the same operation with the same
## parameters, and both forms stay in the record; it warns when the reading finds a
## difference in substance, and warns when the reading does not say, so the judgment is
## made rather than assumed. One wording convention was 48 warnings in one project that
## no measurement disputed, and every stated claim there read WARN because of it.
code_prose_same <- audit_code_check(fq, list(modifyList(op_quantile, list(declared_prose_same = TRUE))))
check_id("audit_code_check: prose the reading finds the same operation and parameters is PASS",
         identical(code_prose_same$status, "PASS") && is.null(code_prose_same$cause))
check_id("audit_code_check: and both forms stay in the record, with what the reading judged",
         grepl("read as the same operation with the same parameters", code_prose_same$observed, fixed = TRUE) &&
         grepl("declared in prose `quantile type 7`", code_prose_same$observed, fixed = TRUE) &&
         grepl("script's at line 2 `type = 7`", code_prose_same$observed, fixed = TRUE))
code_prose_differs <- audit_code_check(fq, list(modifyList(op_quantile, list(declared_prose_same = FALSE))))
check_id("audit_code_check: prose the reading finds different in substance is WARN cause declaration",
         identical(code_prose_differs$status, "WARN") && identical(code_prose_differs$cause, "declaration") &&
         grepl("differs from the script in substance", code_prose_differs$observed, fixed = TRUE))
check_id("audit_code_check: a judgment that is not one TRUE or FALSE stops",
         fails(audit_code_check(fq, list(modifyList(op_quantile, list(declared_prose_same = NA))))) &&
         fails(audit_code_check(fq, list(modifyList(op_quantile, list(declared_prose_same = c(TRUE, TRUE)))))))
check_id("audit_code_check: a judgment on prose never excuses an undeclared changing operation",
         identical(audit_code_check(fq, list(modifyList(op_quantile, list(declared_prose_same = TRUE)),
                                             list(description = "percent of n, rounded (3)", lines = "3",
                                                  declared = FALSE, changes_output = TRUE)))$status, "FAIL"))
code_wrong <- audit_code_check(fq, list(op_quantile, op_round("round(100 * d$n / sum(d$n), 2)")))
check_id("audit_code_check: a code declaration that differs from the script (precision 2 declared, 1 run) is FAIL cause defect beside a prose WARN",
         identical(code_wrong$status, "FAIL") && identical(code_wrong$cause, "defect") &&
         grepl("not found performed with its declared parameters: percent of n", code_wrong$observed, fixed = TRUE) &&
         grepl("whose agreement with the script this reading does not state: 90th percentile", code_wrong$observed, fixed = TRUE))
check_id("audit_code_check: declared_form = 'code' overrides the parse, so prose marked code that differs is FAIL",
         identical(audit_code_check(fq, list(modifyList(op_quantile, list(declared_form = "code"))))$status, "FAIL"))
check_id("audit_code_check: a prose declaration found verbatim in the script is PASS",
         identical(audit_code_check(fq, list(modifyList(op_quantile, list(declared_expression = "type = 7", declared_form = "prose"))))$status, "PASS"))


## audit_compare_table: catches a stated table value that differs from the recomputation
## beyond its own rounding, and a row present on one side only
st_t <- data.frame(g = c("a", "b"), n = c(3, 5), pct = c("33.3", "50.0"), stringsAsFactors = FALSE)
re_t <- data.frame(g = c("a", "b"), n = c(3, 5), pct = c(100/3, 50), stringsAsFactors = FALSE)
check_id("audit_compare_table: values equal within the stated rounding agree", audit_compare_table(st_t, re_t, "g")$bad == 0)
re_t2 <- re_t; re_t2$n[2] <- 6
check_id("audit_compare_table: a count that differs is counted", audit_compare_table(st_t, re_t2, "g")$bad == 1)
re_t3 <- re_t; re_t3$pct[1] <- 33.4
check_id("audit_compare_table: a value beyond half a unit of its last stated place is counted", audit_compare_table(st_t, re_t3, "g")$bad == 1)
st_t5 <- data.frame(g = c("a", "b"), pct = c("33.3", "4"), stringsAsFactors = FALSE)
check_id("audit_compare_table: a value whose trailing zero was dropped (4 for 4.0) takes its column's precision",
         audit_compare_table(st_t5, data.frame(g = c("a", "b"), pct = c(100/3, 3.95)), "g")$bad == 0)
check_id("audit_compare_table: equal infinities agree and an infinity against a number does not",
         audit_compare_table(data.frame(g = c("a", "b"), s = c(Inf, 2)), data.frame(g = c("a", "b"), s = c(Inf, 2)), "g")$bad == 0 &&
         audit_compare_table(data.frame(g = "a", s = Inf), data.frame(g = "a", s = 128), "g")$bad == 1)
check_id("audit_compare_table: a column stored to 3 significant digits agrees with its recomputation rounded so, and not with another value",
         audit_compare_table(data.frame(g = c("a", "b"), p = c(0.0082, 8.55e-20)), data.frame(g = c("a", "b"), p = c(0.00819722, 8.5512e-20)), "g", signif = c(p = 3))$bad == 0 &&
         audit_compare_table(data.frame(g = "a", p = 0.0083), data.frame(g = "a", p = 0.00819722), "g", signif = c(p = 3))$bad == 1)
re_t4 <- rbind(re_t, data.frame(g = "c", n = 1, pct = 1))
check_id("audit_compare_table: a group present on one side only is counted", audit_compare_table(st_t, re_t4, "g")$bad == 2)


## audit_poisson_mixture: catches a refit that does not recover a planted two-rate
## mixture, mislabels the components, or calls an unseparated set identified
set.seed(11); n_m <- 600; z_m <- rbinom(n_m, 1, 0.2); d_m <- round(runif(n_m, 2000, 20000))
k_m <- cbind(rpois(n_m, ifelse(z_m == 1, 5e-4, 2e-5) * d_m), rpois(n_m, ifelse(z_m == 1, 2e-4, 1e-5) * d_m))
fm <- audit_poisson_mixture(k_m, d_m)
check_id("audit_poisson_mixture: recovers a planted mixture's weight and its rates' order",
         abs(fm$pi - 0.2) < 0.05 && fm$r1[1] > fm$r0[1] && fm$converged && fm$identified && mean((fm$gamma > 0.5) == (z_m == 1)) > 0.95)
fn <- audit_poisson_mixture(cbind(rpois(n_m, 1e-4 * d_m)), d_m)
check_id("audit_poisson_mixture: a one-rate set is not identified (separation at most 2 or a component under 5 cells)", !fn$identified)


## audit_nb_mixture: catches a negative binomial refit whose Poisson family departs from
## the Poisson EM, or that does not find the overdispersion planted in one component
fp_nb <- audit_nb_mixture(k_m, d_m, family = "poisson")
check_id("audit_nb_mixture: the poisson family equals audit_poisson_mixture on the same data",
         abs(fp_nb$pi - fm$pi) < 1e-10 && max(abs(fp_nb$r0 - fm$r0)) < 1e-14 && fp_nb$iterations == fm$iterations)
set.seed(13); k_o <- cbind(ifelse(z_m == 1, rpois(n_m, 5e-3 * d_m), rnbinom(n_m, size = 1, mu = 2e-4 * d_m)),
                           ifelse(z_m == 1, rpois(n_m, 2e-3 * d_m), rnbinom(n_m, size = 1, mu = 1e-4 * d_m)))
fo <- audit_nb_mixture(k_o, d_m, family = "two_size", grid = c(0.5, 1, 2, 4, Inf))
check_id("audit_nb_mixture: a planted size-1 background under a Poisson carrying component is recovered (sizes 1 and Inf, pi and rates)",
         all(fo$size0 == 1) && all(is.infinite(fo$size1)) && abs(fo$pi - mean(z_m)) < 0.03 && abs(fo$r0[1] / 2e-4 - 1) < 0.15 && abs(fo$r1[1] / 5e-3 - 1) < 0.1)
fs <- audit_nb_mixture(k_o, d_m, family = "shared_size", grid = c(0.5, 1, 2, 4, Inf))
check_id("audit_nb_mixture: the shared-size family gives a gene one size over both components", all(fs$size0 == fs$size1))

## the method rule
expect(audit_check("sample", "PASS", "rerun of the same call", 1, 1, "same_implementation"), "WARN")
with_cause <- audit_check("step", "WARN", "declaration names no base", 2, 2, "invariant", cause = "declaration", step = 2)
expect(with_cause, "WARN"); if (!identical(with_cause$cause, "declaration")) failures <- failures + 1
if (!is.null(audit_check("counts", "PASS", "a passing check drops its cause", 1, 1, "invariant", cause = "defect")$cause)) failures <- failures + 1

## check ids come from the contract's catalog (0.1.40): T-<subject>-<entry>, step-<n> per declared step
check_id("inputs builds T-A01-inputs", identical(audit_check("inputs", "PASS", "", 1, 1, "inspection")$check_id, "T-A01-inputs"))
check_id("step 3 builds T-A01-step-3", identical(audit_check_id("step", 3), "T-A01-step-3"))
check_id("every catalog entry builds an id", all(vapply(setdiff(audit_entries, "step"), function(e) identical(audit_check_id(e), paste0("T-A01-", e)), logical(1))))
check_id("an entry outside the catalog is refused", fails(audit_check_id("lineage")))
check_id("a serial id is refused", fails(audit_check("T-A01-001", "PASS", "", 1, 1, "inspection")))
check_id("step without a number is refused", fails(audit_check_id("step")))
check_id("a step number on another entry is refused", fails(audit_check_id("shape", 2)))
check_id("step 0 is refused", fails(audit_check_id("step", 0)))
check_id("the subject can be given explicitly", identical(audit_check_id("code", subject = "F21"), "T-F21-code"))
check_id("the step functions take the step number", identical(audit_step_log(4, norm, logc, base = 2, pseudocount = 1)$check_id, "T-A01-step-4"))

## audit_find_step: resolve a declared step by kind/description, not list position
fake_manifest <- list(operation = list(steps = list(
    list(kind = "filter", description = "T cells of the five transduced arms"),
    list(kind = "extract", description = "the production per-cell scFv call"),
    list(kind = "filter", description = "Curve cells: depth >= 12000")
)))
found <- audit_find_step(fake_manifest, "extract")
check_id("audit_find_step finds an unambiguous kind", identical(found$step$kind, "extract") && identical(found$position, 2L))
found2 <- audit_find_step(fake_manifest, "filter", match = "Curve cells")
check_id("audit_find_step disambiguates same-kind steps by description", identical(found2$position, 3L))
check_id("audit_find_step refuses an ambiguous kind with no match", fails(audit_find_step(fake_manifest, "filter")))
check_id("audit_find_step refuses a kind absent from the manifest", fails(audit_find_step(fake_manifest, "aggregate")))
reordered <- fake_manifest
reordered$operation$steps <- rev(fake_manifest$operation$steps)
found3 <- audit_find_step(reordered, "filter", match = "Curve cells")
check_id("audit_find_step tracks a step across a reorder", identical(found3$position, 1L))
fig_manifest <- list(filters = list(list(kind = "filter", description = "drop Input")),
                     transforms = list(list(kind = "classify", description = "groups"),
                                       list(kind = "log", description = "display axis")))
found4 <- audit_find_step(fig_manifest, "log")
check_id("audit_find_step numbers a figure's steps as filters then transforms", identical(found4$position, 3L) && identical(found4$step$description, "display axis"))
check_id("audit_find_step refuses a figure with no filters or transforms", fails(audit_find_step(list(filters = list(), transforms = list()), "filter")))

tools_dir <- dirname(sub("--file=", "", grep("--file=", commandArgs(), value = TRUE)))

## D-67: a stochastic step's declared summaries are recomputed from the stored draws, not
## just verified by invariant. Fixture: the M05 mutation of A22 (Meta-Agent decision D-67,
## 2026-09-21, from Heimdall's scoring of the held-out run
## Brudno_InVivoCART_2026_2026-09-21_152247), kept at tools/fixtures/M05_152247/ so it
## outlives Loki's copy; data.rds there had sha256
## 94280955d996b2ba93ccab462521060779b3c81af1a1ce4b895a278e7a05c7c8. Loki's M05 stretched
## the 200 random_sets ratios by 1.6 around 1, so their 5th/50th/95th percentiles became
## 0.93/1.14/1.37 while characterization/random_set_quantiles.tsv and the README kept the
## declared 0.96/1.09/1.23. Red: at 74b493f lib/audit_helpers.R had no
## audit_recompute_summaries, confirmed below by sourcing that commit's copy and finding the
## name absent. Green: the helper added at this commit reports FAIL on the fixture and PASS
## once the stretch is undone (`1 + (ratio - 1) / 1.6`, which restores the source draws to
## floating-point precision).
fixture_dir <- file.path(tools_dir, "fixtures", "M05_152247")
rs_fixture <- read.delim(file.path(fixture_dir, "random_sets.tsv"), stringsAsFactors = FALSE)
declared_q <- setNames(c(0.957318136117207, 1.08956794825883, 1.23185727547799), c("5%", "50%", "95%"))

old_copy <- tempfile("old_audit_helpers", fileext = ".R")
red <- tryCatch({
    workspace_dir <- normalizePath(file.path(tools_dir, ".."))
    system2("git", c("-C", shQuote(workspace_dir), "show", "74b493f:lib/audit_helpers.R"),
           stdout = old_copy, stderr = FALSE)
    env_old <- new.env()
    source(old_copy, local = env_old)
    !exists("audit_recompute_summaries", envir = env_old, inherits = FALSE)
}, error = function(e) TRUE)
check_id("D-67 red: audit_recompute_summaries did not exist at 74b493f", red)

bad_check <- audit_recompute_summaries(rs_fixture, "ratio", declared_q)
expect(bad_check, "FAIL")
named <- all(vapply(c("0.93", "1.14", "1.37", "0.96", "1.09", "1.23"),
                    function(s) grepl(s, bad_check$observed, fixed = TRUE), logical(1)))
check_id("D-67 green: FAIL on the M05 fixture names both the recomputed (0.93/1.14/1.37) and declared (0.96/1.09/1.23) quantiles", named)

rs_restored <- rs_fixture
rs_restored$ratio <- 1 + (rs_restored$ratio - 1) / 1.6
good_check <- audit_recompute_summaries(rs_restored, "ratio", declared_q)
expect(good_check, "PASS")

## the validator accepts catalog ids under 0.1.40, keeps earlier results' serial ids, and rejects the rest.
## R's Renviron.site sets a PATH without the image's venv, whose python has the jsonschema the validator
## needs, so the test looks for a python that imports it.
python <- NA
for (py in c("/opt/agent/venv/bin/python3", Sys.which("python3"))) if (nzchar(py) && file.exists(py) &&
    system2(py, c("-c", shQuote("from jsonschema import Draft202012Validator")), stdout = FALSE, stderr = FALSE) == 0) { python <- py; break }
schema <- Filter(file.exists, c("/contract/schemas/audit-result.schema.yaml", Sys.glob("/managed/agent_resources/contracts/versions/v*/schemas/audit-result.schema.yaml")))
if (length(schema) && !is.na(python)) {
    validator <- file.path(tools_dir, "validate_result.py")
    result <- function(id, version, ids) list(audit_id = paste0("T-", id, "-x"), audit_type = "transformation", evaluated_at = "2026-09-20T00:00:00+0000",
        evaluator = list(name = "t", commit = "0"), contract = list(version = version, commit = "0"), subjects = list(list(id = id)),
        status = "PASS", checks = lapply(ids, function(i) list(check_id = i, status = "PASS", description = "d", method = "inspection")))
    run <- function(results) {
        tree <- tempfile("tree"); for (r in results) { d <- file.path(tree, r$subjects[[1]]$id); dir.create(d, recursive = TRUE); yaml::write_yaml(r, file.path(d, "audit.yaml")) }
        out <- suppressWarnings(system2(python, c(validator, "--results", tree, "--schema", schema[1]), stdout = TRUE, stderr = TRUE))
        list(status = attr(out, "status") %||% 0L, out = out)
    }
    good <- run(list(result("A01", "v0.1.40", c("T-A01-inputs", "T-A01-step-1", "T-A01-step-2", "T-A01-shape", "T-A01-code")),
                     result("A02", "v0.1.38", c("T-A02-001", "T-A02-002"))))
    check_id("validator: catalog ids and a pre-catalog result pass", good$status == 0)
    ## catches a validator catalog that lags the library's: a precision check (contract 0.1.57) rejected
    prec_ok <- run(list(result("A04", "v0.1.61", c("T-A04-inputs", "T-A04-code", "T-A04-precision"))))
    check_id("validator: the precision entry (0.1.57) is a catalog entry", prec_ok$status == 0)
    bad <- run(list(result("A03", "v0.1.40", c("T-A03-inputs", "T-A03-lineage"))))
    check_id("validator: an entry outside the catalog is rejected", bad$status == 1 && any(grepl("lineage", bad$out)))
    serial <- run(list(result("A04", "v0.1.40", c("T-A04-001"))))
    check_id("validator: a serial id under 0.1.40 is rejected", serial$status == 1)
    twice <- run(list(result("A05", "v0.1.40", c("T-A05-shape", "T-A05-shape"))))
    check_id("validator: a repeated entry is rejected", twice$status == 1 && any(grepl("repeated", twice$out)))
    other <- run(list(result("A06", "v0.1.40", c("T-A07-shape"))))
    check_id("validator: another subject's id is rejected", other$status == 1)
    no_code <- run(list(result("A07", "v0.1.42", c("T-A07-inputs", "T-A07-shape"))))
    check_id("validator: a result without its code check is rejected", no_code$status == 1 && any(grepl("T-A07-code: absent", no_code$out, fixed = TRUE)))
    lagging <- result("A08", "v0.1.42", c("T-A08-inputs", "T-A08-code")); lagging$checks[[2]]$status <- "FAIL"
    lag <- run(list(lagging))
    check_id("validator: a status its checks do not give is rejected", lag$status == 1 && any(grepl("is not the FAIL its checks give", lag$out, fixed = TRUE)))
} else cat("skip validator: no audit-result schema or no python with jsonschema's Draft202012Validator here\n")

## the installer copies lib/ into a project's subtree with its commit, and the copy reports that commit
installer <- file.path(tools_dir, "install_lib.py")
proj <- tempfile("proj"); dir.create(proj)
yaml::write_yaml(list(contract = list(version = "test", commit = "0", path = "/nowhere")), file.path(proj, "contract.lock.yaml"))
inst <- suppressWarnings(system2("python3", c(installer, proj, "--allow-dirty"), stdout = TRUE, stderr = TRUE))
copy <- file.path(proj, "workspace", "audit", "transforms", "lib")
rec <- if (file.exists(file.path(copy, "INSTALL.yaml"))) yaml::read_yaml(file.path(copy, "INSTALL.yaml")) else NULL
## The commit is Git's where this folder is a repository's, and "unknown" where the
## library is bound without one, which is how every auditor session and every job that
## binds lib/ and tools/ alone sees it. Asking for a sha in both cases failed this test
## wherever it ran the way the agents run it.
## A git that cannot answer leaves character(0), whose first element is NA, and
## nzchar(NA) is TRUE: read as "this folder is in a repository", the expectation below
## demanded a sha wherever lib/ and tools/ are bound without one, which is exactly where
## "unknown" is the right answer. Git's exit status decides it instead.
head_line <- suppressWarnings(system2("git", c("-C", dirname(tools_dir), "rev-parse", "HEAD"),
                                      stdout = TRUE, stderr = FALSE))
in_repo <- is.null(attr(head_line, "status")) && length(head_line) > 0 &&
    !is.na(head_line[1]) && nzchar(head_line[1])
want_commit <- if (isTRUE(in_repo)) "^[0-9a-f]{40}$" else "^(unknown|[0-9a-f]{40})$"
check_id("installer: lib/ copied with INSTALL.yaml naming a commit and each file's checksum",
         is.null(attr(inst, "status")) && !is.null(rec) && grepl(want_commit, rec$commit) && "audit_helpers.R" %in% names(rec$files) && file.exists(file.path(copy, "audit_helpers.R")))
again <- suppressWarnings(system2("python3", c(installer, proj, "--allow-dirty"), stdout = TRUE, stderr = TRUE))
check_id("installer: a second run leaves an unchanged copy alone", is.null(attr(again, "status")) && any(grepl("already at", again)))
## A copy of lib/ and tools/ with no repository above it, which is what an auditor's
## session binds: the launcher's AGENT_COMMIT is what the copy records, and "unknown"
## where even that is unset.
bare <- tempfile("bare"); dir.create(bare)
file.copy(file.path(dirname(tools_dir), c("lib", "tools")), bare, recursive = TRUE)
bare_installer <- file.path(bare, "tools", "install_lib.py")
## `env` runs the installer, because R's `system2(env = )` adds variables to the child's
## environment and removes none: the case for a session with no AGENT_COMMIT inherited
## the launcher's and recorded it, so that case went untested wherever the launcher sets
## the variable, which is every auditor session.
install_into <- function(set = character(0), unset = character(0)) {
    proj_n <- tempfile("proj"); dir.create(proj_n)
    yaml::write_yaml(list(contract = list(version = "test", commit = "0", path = "/nowhere")),
                     file.path(proj_n, "contract.lock.yaml"))
    args <- c(if (length(unset)) c(rbind("-u", unset)) else character(0), set,
              "python3", bare_installer, proj_n, "--allow-dirty")
    out <- suppressWarnings(system2("env", args, stdout = TRUE, stderr = TRUE))
    f <- file.path(proj_n, "workspace", "audit", "transforms", "lib", "INSTALL.yaml")
    list(status = attr(out, "status"), out = out,
         rec = if (file.exists(f)) yaml::read_yaml(f) else NULL)
}
fake <- paste(rep("a", 40), collapse = "")
given <- install_into(sprintf("AGENT_COMMIT=%s", fake))
check_id("installer: with no repository to ask, the launcher's AGENT_COMMIT is recorded",
         is.null(given$status) && !is.null(given$rec) && identical(given$rec$commit, fake))
none <- install_into(unset = c("AGENT_COMMIT", "AGENT_COMMIT_STATE"))
check_id("installer: with no repository and no AGENT_COMMIT, the copy records unknown",
         is.null(none$status) && !is.null(none$rec) && identical(none$rec$commit, "unknown"))

env <- new.env(); source(file.path(copy, "audit_helpers.R"), local = env)
check_id("the copy knows its own directory", identical(env$audit_lib_dir, normalizePath(copy)))
ses <- env$audit_session(project = proj, repo = "/nonexistent", skills = "/nonexistent")
check_id("audit_session from the copy records the installed commit without the repository", identical(ses$evaluator$commit, rec$commit))

## the workspace and results folder come from the pinned contract (tools/paths.py, 0.1.61+), else single-workspace
## (tools/test_project_paths.py checks the Python tools the same way)
mk_contract <- function(paths_py = NULL) {
    d <- tempfile("contract"); dir.create(file.path(d, "tools"), recursive = TRUE)
    if (!is.null(paths_py)) writeLines(paths_py, file.path(d, "tools", "paths.py"))
    d
}
c_old <- mk_contract()
c_new <- mk_contract(c("from pathlib import Path", "def for_agent(project, agent):",
                       "    p = Path(project)",
                       "    return {'project': str(p), 'results': str(p / 'transformation_fidelity' / 'output'),",
                       "            'review': str(p / 'science_context' / 'output'), 'shape': 'one-folder-per-agent',",
                       "            'workspace': str(p / 'analysis' / 'output')}"))
c_bad <- mk_contract(c("def for_agent(project, agent):", "    return {'shape': 'x'}"))
single <- tempfile("single"); dir.create(file.path(single, "workspace", "artifacts", "A01_x"), recursive = TRUE)
copyp <- tempfile("copy"); dir.create(file.path(copyp, "analysis", "output", "artifacts", "A01_x"), recursive = TRUE)
w_old <- audit_paths(single, contract = c_old); w_new <- audit_paths(copyp, contract = c_new)
check_id("audit_paths: no resolver gives single-workspace with workspace/audit/transforms",
         identical(w_old$shape, "single-workspace") && identical(w_old$workspace, file.path(single, "workspace")) &&
         identical(w_old$results, file.path(single, "workspace", "audit", "transforms")))
check_id("audit_paths: the resolver's one-folder-per-agent answer is taken as given",
         identical(w_new$shape, "one-folder-per-agent") && identical(w_new$workspace, file.path(copyp, "analysis", "output")) &&
         identical(w_new$results, file.path(copyp, "transformation_fidelity", "output")))
check_id("audit_paths: a resolver whose answer cannot be read stops rather than fall back",
         fails(audit_paths(single, contract = c_bad)))
old_env <- Sys.getenv("AUDIT_CONTRACT", NA)
Sys.setenv(AUDIT_CONTRACT = c_new)
check_id("audit_subject_dir: finds a subject under the resolved workspace (one folder per agent)",
         identical(normalizePath(audit_subject_dir("A01", copyp)), normalizePath(file.path(copyp, "analysis", "output", "artifacts", "A01_x"))))
Sys.setenv(AUDIT_CONTRACT = c_old)
check_id("audit_subject_dir: finds a subject under <project>/workspace without a resolver",
         identical(normalizePath(audit_subject_dir("A01", single)), normalizePath(file.path(single, "workspace", "artifacts", "A01_x"))))
if (is.na(old_env)) Sys.unsetenv("AUDIT_CONTRACT") else Sys.setenv(AUDIT_CONTRACT = old_env)
check_id("audit_resolve: a missing legacy /data/ path is looked up in data/ of the workspace that holds the subject",
         identical(audit_resolve("/data/nowhere_xyz/raw.h5", file.path(copyp, "analysis", "output", "artifacts", "A01_x")),
                   file.path(normalizePath(file.path(copyp, "analysis", "output")), "data", "nowhere_xyz/raw.h5")))

## the subject block records the identity components this audit reads (0.1.42+)
contracts <- Filter(file.exists, c(Sys.glob("/managed/agent_resources/contracts/versions/v*/tools/subject_identity.py"), "/contract/tools/subject_identity.py"))
if (length(contracts)) {
    tmp <- tempfile("proj"); sub <- file.path(tmp, "workspace", "artifacts", "A01_x"); dir.create(sub, recursive = TRUE)
    yaml::write_yaml(list(contract = list(version = "test", commit = "0", path = dirname(dirname(contracts[length(contracts)])))),
                     file.path(tmp, "contract.lock.yaml"))
    writeLines("artifact_id: A01\ncreated_at: 2026-09-01T00:00:00+0000\noutput:\n  path: data.rds\n  sha256: 'aaaa'\n", file.path(sub, "manifest.yaml"))
    writeLines("# A01", file.path(sub, "README.md"))
    m <- yaml::read_yaml(file.path(sub, "manifest.yaml"))
    e1 <- audit_subject_entry("A01", sub, m, project = tmp)
    writeLines("artifact_id: A01\ncreated_at: 2026-09-09T00:00:00+0000\noutput:\n  path: data.rds\n  sha256: 'aaaa'\n", file.path(sub, "manifest.yaml"))
    e2 <- audit_subject_entry("A01", sub, m, project = tmp)
    writeLines(c("# A01", "", "edited"), file.path(sub, "README.md"))
    e3 <- audit_subject_entry("A01", sub, m, project = tmp)
    ok <- identical(names(e1$identity), c("content", "execution", "declarations", "narrative")) &&
        identical(e1$identity, e2$identity) &&
        identical(e1$identity[c("content", "execution", "declarations")], e3$identity[c("content", "execution", "declarations")]) &&
        !identical(e1$identity$narrative, e3$identity$narrative)
    cat(if (ok) "ok   " else "FAIL ", "identity: content, execution, declarations and narrative; unchanged by a rewritten created_at, only narrative changed by a README edit\n")
    if (!ok) failures <- failures + 1
    # An edited generating script changes generated_by's checksum, and with it execution alone.
    writeLines("artifact_id: A01\ncreated_at: 2026-09-09T00:00:00+0000\ngenerated_by:\n  script: scripts/01.R\n  script_sha256: 'cccc'\noutput:\n  path: data.rds\n  sha256: 'aaaa'\n", file.path(sub, "manifest.yaml"))
    e4 <- audit_subject_entry("A01", sub, m, project = tmp)
    writeLines("artifact_id: A01\ncreated_at: 2026-09-09T00:00:00+0000\ngenerated_by:\n  script: scripts/01.R\n  script_sha256: 'dddd'\noutput:\n  path: data.rds\n  sha256: 'aaaa'\n", file.path(sub, "manifest.yaml"))
    e5 <- audit_subject_entry("A01", sub, m, project = tmp)
    oke <- !identical(e4$identity$execution, e5$identity$execution) &&
        identical(e4$identity[c("content", "declarations", "narrative")], e5$identity[c("content", "declarations", "narrative")])
    cat(if (oke) "ok   " else "FAIL ", "identity: an edited script checksum in generated_by changes execution and nothing else\n")
    if (!oke) failures <- failures + 1
    # A figure manifest lists its rendered files under outputs; the entry takes the first one's checksum.
    fsub <- file.path(tmp, "workspace", "figures", "F01_x"); dir.create(fsub, recursive = TRUE)
    writeLines("figure_id: F01\ncreated_at: 2026-09-01T00:00:00+0000\noutputs:\n- path: figure.png\n  sha256: 'bbbb'\n", file.path(fsub, "manifest.yaml"))
    writeLines("# F01", file.path(fsub, "README.md"))
    ef <- audit_subject_entry("F01", fsub, yaml::read_yaml(file.path(fsub, "manifest.yaml")), project = tmp)
    okf <- identical(ef$sha256, "bbbb") && !is.null(ef$identity$content)
    cat(if (okf) "ok   " else "FAIL ", "audit_subject_entry on a figure: sha256 from outputs[[1]], identity recorded\n")
    if (!okf) failures <- failures + 1
    # Stage 1 on a figure: the source and the first rendered output are checksummed; `outputs` must not be read as `output`.
    src <- file.path(fsub, "src.rds"); saveRDS(1, src); writeLines("x", file.path(fsub, "figure.png"))
    fman <- list(sources = list(list(path = "src.rds", sha256 = audit_sha256(src))), outputs = list(list(path = "figure.png", sha256 = audit_sha256(file.path(fsub, "figure.png")))))
    audit_subject("F01")
    st <- audit_stage1(fman, fsub)
    fman$outputs[[1]]$sha256 <- "0000"
    st2 <- audit_stage1(fman, fsub)
    fman$outputs[[1]]$path <- "missing.png"
    st3 <- audit_stage1(fman, fsub)
    oks <- st$ok && st$check$status == "PASS" && !st2$ok && st2$check$status == "FAIL" && st3$check$status == "NOT_RUN" && st$check$check_id == "T-F01-inputs"
    cat(if (oks) "ok   " else "FAIL ", "audit_stage1 on a figure: PASS with matching checksums, FAIL on a differing one, NOT_RUN on a missing file\n")
    if (!oks) failures <- failures + 1
    # A result carried forward: every check but code, unrerun, with all four components; refused once the README moved.
    csub <- file.path(proj, "workspace", "artifacts", "A01_x"); dir.create(csub, recursive = TRUE)
    writeLines("artifact_id: A01\noutput:\n  path: data.rds\n  sha256: 'aaaa'\n", file.path(csub, "manifest.yaml")); writeLines("# A01", file.path(csub, "README.md"))
    env$audit_subject("A01")
    old_entry <- env$audit_subject_entry("A01", csub, yaml::read_yaml(file.path(csub, "manifest.yaml")), project = proj)
    old_entry$identity <- old_entry$identity[c("content", "declarations", "narrative")]   # a result written before 0.1.48
    base_checks <- list(env$audit_check("inputs", "PASS", "d", "e", "o", "direct_calculation", evidence = "verification/recompute.R"),
                        env$audit_check("code", "PASS", "d", "e", "o", "inspection"))
    sub_tree <- file.path(proj, "workspace", "audit", "transforms")
    yaml::write_yaml(list(audit_id = "T-A01-base", audit_type = "transformation", evaluated_at = "2026-09-29T00:00:00+0000", subjects = list(old_entry),
                          status = "PASS", checks = base_checks, limitations = list("old limitation")), file.path(sub_tree, "A01", "audit.yaml") |> (\(p) { dir.create(dirname(p), recursive = TRUE); p })())
    Sys.setenv(AUDIT_RUN_ID = "carry")
    carried <- try(capture.output(env$audit_carry_forward("T-A01-base", "refreshed", project = proj)), silent = TRUE)
    new <- yaml::read_yaml(file.path(sub_tree, "A01", "audit.yaml"))
    okc <- !inherits(carried, "try-error") && identical(new$audit_id, "T-A01-carry") &&
        identical(vapply(new$checks, `[[`, "", "check_id"), "T-A01-inputs") &&
        identical(names(new$subjects[[1]]$identity), c("content", "execution", "declarations", "narrative")) &&
        "verification/refresh_identity.R" %in% unlist(new$checks[[1]]$evidence) &&
        identical(unlist(new$limitations), c("refreshed", "old limitation")) &&
        length(list.files(file.path(sub_tree, "A01", "superseded"), "\\.yaml$")) == 1
    yaml::write_yaml(list(audit_id = "T-A01-base2", audit_type = "transformation", evaluated_at = "2026-09-30T00:00:00+0000", subjects = list(old_entry),
                          status = "PASS", checks = base_checks, limitations = list("old limitation", "Pass X: stale note")), file.path(sub_tree, "A01", "audit.yaml"))
    Sys.setenv(AUDIT_RUN_ID = "carry2")
    invisible(capture.output(env$audit_carry_forward("T-A01-base2", "refreshed", project = proj, drop = "Pass X:")))
    okc <- okc && identical(unlist(yaml::read_yaml(file.path(sub_tree, "A01", "audit.yaml"))$limitations), c("refreshed", "old limitation"))
    writeLines("# A01 edited", file.path(csub, "README.md"))
    refused <- tryCatch({ capture.output(env$audit_carry_forward("T-A01-base", "refreshed", project = proj)); FALSE },
                        error = function(e) grepl("narrative", conditionMessage(e)))
    Sys.unsetenv("AUDIT_RUN_ID")
    okc <- okc && refused
    cat(if (okc) "ok   " else "FAIL ", "audit_carry_forward: every check but code carried with all four components, base superseded, a dropped limitation not carried; refused after a README edit\n")
    if (!okc) failures <- failures + 1
} else cat("skip identity: no contract worktree with tools/subject_identity.py here\n")

## declared storage precision
set.seed(3); xr <- runif(40, 0, 100)
p_ok <- audit_stored_precision(list(`t$a` = list(x = round(xr, 3), decimals = 3), `t$b` = list(x = signif(xr, 4), signif = 4),
                                    `t$c` = list(x = xr, unrounded = TRUE), `t$d` = list(x = c(0, 0, 0), decimals = 2)))
p_more <- audit_stored_precision(list(`t$a` = list(x = round(xr, 4), decimals = 3)))
p_less <- audit_stored_precision(list(`t$a` = list(x = round(xr, 2), decimals = 3)))
p_tiny <- audit_stored_precision(list(`t$r` = list(x = xr * 1e-7, decimals = 0)))
p_unr <- audit_stored_precision(list(`t$c` = list(x = round(xr, 3), unrounded = TRUE)))
base_ck <- audit_check("step", "PASS", "d", "e", "o", "direct_calculation", step = 1)
folded <- audit_with_precision(base_ck, p_more)
check_id("audit_stored_precision: PASS at the declared precision; FAIL when stored finer, coarser, or rounded where declared unrounded; folded FAIL carries cause declaration",
         p_ok$ok && !p_more$ok && !p_less$ok && !p_tiny$ok && !p_unr$ok && identical(folded$status, "FAIL") && identical(folded$cause, "declaration") &&
         identical(audit_with_precision(base_ck, p_ok)$status, "PASS"))

## the precision entry: an undeclared rounding is a WARN under `precision`, not a code FAIL
audit_subject("A01")
pr_none <- audit_precision_check("s.R", list())
pr_ok <- audit_precision_check("s.R", list(list(target = "t.tsv$x", precision = "3 decimals", declared = TRUE, lines = "10", where = "step 2")))
pr_bad <- audit_precision_check("s.R", list(list(target = "t.tsv$x", precision = "3 decimals", declared = TRUE, lines = "10", where = "step 2"),
                                            list(target = "t.tsv$y", precision = "4 decimals", declared = FALSE, lines = "12-13")))
check_id("audit_precision_check: catches a stored column rounded to a precision no step or README states (WARN declaration under T-<ID>-precision); none found is NOT_APPLICABLE; a rounding with no line range stops",
         identical(pr_none$status, "NOT_APPLICABLE") && identical(pr_ok$status, "PASS") && identical(pr_bad$status, "WARN") &&
         identical(pr_bad$cause, "declaration") && identical(pr_bad$check_id, "T-A01-precision") &&
         fails(audit_precision_check("s.R", list(list(target = "t.tsv$x", precision = "3 decimals", declared = FALSE)))))

## line-range parsing: a reading's "lines N-M:" prose head is a citation, a bare "(100)" count is not
check_id("audit_code_lines: reads a parenthesised range, a lines=field, and the prose 'lines N-M:' / 'line N:' head, but not a bare count",
         identical(audit_code_lines(list(description="x (44-47)")), c(44L,47L)) &&
         identical(audit_code_lines(list(lines="66-82", description="x")), c(66L,82L)) &&
         identical(audit_code_lines(list(description="lines 66-82: the sheet read")), c(66L,82L)) &&
         identical(audit_code_lines(list(description="line 231: readLines(n = 200)")), c(231L,231L)) &&
         fails(audit_code_lines(list(description="kept 100 of 443 rows"))))

## peptide occurrence: exact substrings within one protein, never across two
seqs_t <- c("MKTAYIAKQR", "QRSTVWYAAA", "mktayiakqr", "AAAMKTAYIAKAAA")
peps_t <- c("MKTAYIAK", "KQRQRSTV", "YIAKQR", "WYAAA", "TAYIAKAA")
car_t <- audit_peptide_carriers(peps_t, seqs_t, chunk = 2)
check_id("audit_peptide_carriers: catches a peptide matched across the join of two proteins or case-insensitively, and counts each carrier protein once",
         identical(car_t[[1]], c(1L, 4L)) && length(car_t[[2]]) == 0 && identical(car_t[[3]], 1L) && identical(car_t[[4]], 2L) && identical(car_t[[5]], 4L))
pf_t <- tempfile(fileext = ".fa")
writeLines(c(">P1.1 pep chromosome:x gene:G1.1 transcript:T1.1 gene_symbol:ABC", "MKTA", "YIAK", ">P2.1 pep gene:G2.1 transcript:T2.1", "QRST"), pf_t)
pr_t <- audit_read_proteome(pf_t)
check_id("audit_read_proteome: catches a header field misread (gene, transcript, symbol) or a wrapped sequence not joined",
         identical(pr_t$Protein_Id, c("P1.1", "P2.1")) && identical(pr_t$Gene_Id, c("G1.1", "G2.1")) && identical(pr_t$Transcript_Id, c("T1.1", "T2.1")) &&
         identical(pr_t$Gene_Symbol, c("ABC", "")) && identical(pr_t$Sequence, c("MKTAYIAK", "QRST")))

## file inputs: verified path, NA when absent, stop on a differing checksum
fdir <- tempfile("fin"); dir.create(fdir)
writeLines(c("a\tb", "1\t2"), file.path(fdir, "t.tsv")); writeLines("x", file.path(fdir, "out.txt"))
fm <- list(inputs = list(list(artifact_id = "A00", path = "t.tsv", sha256 = audit_sha256(file.path(fdir, "t.tsv"))),
                         list(path = "/no/such/ref.fa", sha256 = "0"),
                         list(path = "bad.tsv", sha256 = "0")),
           output = list(path = "out.txt", sha256 = audit_sha256(file.path(fdir, "out.txt"))))
writeLines("y", file.path(fdir, "bad.tsv"))
check_id("audit_input_path: verified path by artifact and basename; NA when the declared file is absent; stops on a differing checksum or an undeclared name; audit_output_path verifies the output",
         identical(audit_input_path(fm, fdir, "t.tsv", "A00"), normalizePath(file.path(fdir, "t.tsv"))) &&
         is.na(audit_input_path(fm, fdir, "ref.fa")) &&
         fails(audit_input_path(fm, fdir, "bad.tsv")) && fails(audit_input_path(fm, fdir, "t.tsv", "A99")) &&
         identical(audit_output_path(fm, fdir), normalizePath(file.path(fdir, "out.txt"))))

## README counts: whitespace collapsed, fragments matched as fixed strings
writeLines(c("# A00", "The table holds 1,234", "  rows (claim C001)."), file.path(fdir, "README.md"))
rd <- audit_readme(fdir)
st <- audit_stated(rd, c(rows = sprintf("holds %s rows", audit_fmt(1234)), cols = "holds 12 columns", rx = "1.234"))
check_id("audit_readme/audit_stated: a wrapped sentence matches once whitespace is collapsed; an absent one does not; a regex metacharacter is literal",
         identical(st$found, c(TRUE, FALSE, FALSE)) && identical(audit_fmt(26917580979), "26,917,580,979"))

## a byte count beyond the integer range is read as a number, not NA
writeLines(c("output:", "  size_bytes: 17372897280", "  rows: 48"), file.path(fdir, "manifest.yaml"))
bm <- audit_read_manifest(fdir)
check_id("audit_read_manifest: an integer over 2^31 is read as a double; a small one stays integer",
         identical(bm$output$size_bytes, 17372897280) && identical(bm$output$rows, 48L))

## Stage 1: a differing checksum is FAIL even when a later input is missing
writeLines("z", file.path(fdir, "changed.tsv"))
s1m <- list(inputs = list(list(path = "changed.tsv", sha256 = "0"), list(path = "/no/such/file", sha256 = "0")),
            output = list(path = "out.txt", sha256 = audit_sha256(file.path(fdir, "out.txt"))))
s1r <- audit_stage1(s1m, fdir)
s1m$inputs <- rev(s1m$inputs); s1q <- audit_stage1(s1m, fdir)
check_id("audit_stage1: FAIL when one input differs and another is missing, in either order; ok is FALSE",
         identical(s1r$check$status, "FAIL") && identical(s1q$check$status, "FAIL") && !s1r$ok && !s1q$ok)

## a manifest holding both fields: the second declared output is compared too
both <- file.path(fdir, "second_output.txt"); writeLines("second", both)
s2m <- list(inputs = list(), output = list(path = "second_output.txt", sha256 = audit_sha256(both)),
            outputs = list(list(path = "second_output.txt", sha256 = "0000")))
s2r <- audit_stage1(s2m, fdir)
s2m$outputs[[1]]$sha256 <- audit_sha256(both); s2p <- audit_stage1(s2m, fdir)
check_id("audit_stage1: reads `outputs` beside `output`: FAIL on the second's checksum, two outputs counted when both match",
         identical(s2r$check$status, "FAIL") && identical(s2p$check$status, "PASS") && grepl("2 output", s2p$check$observed))

## the checksum cache: a repeated call gives the same sum; a rewritten file is hashed again
cf1 <- file.path(fdir, "cache.txt"); writeLines("a", cf1); h1 <- audit_sha256(cf1); h1b <- audit_sha256(cf1)
writeLines("bb", cf1); h2 <- audit_sha256(cf1)
check_id("audit_sha256: cached per path, size and mtime; a rewritten file gets its new sum, not the cached one",
         identical(h1, h1b) && identical(h2, strsplit(system2("sha256sum", shQuote(cf1), stdout = TRUE), " ")[[1]][1]) && !identical(h1, h2))

## NOT_APPLICABLE: a check that cannot fire states its reason and is absent from the rollup
na_ck <- audit_not_applicable("step", "display-only log axis", "the plotted data hold no transformed column", step = 2)
pass_ck <- audit_check("shape", "PASS", "", 1, 1, "inspection")
check_id("audit_not_applicable: NOT_APPLICABLE with its reason and no cause; a check without a reason stops",
         identical(na_ck$status, "NOT_APPLICABLE") && is.null(na_ck$cause) && grepl("-step-2$", na_ck$check_id) &&
         fails(audit_check("counts", "NOT_APPLICABLE", "", 1, "", "inspection")))
check_id("audit_overall_status: NOT_APPLICABLE beside PASS is PASS, beside nothing NOT_RUN, never a WARN or FAIL",
         identical(audit_overall_status(list(pass_ck, na_ck)), "PASS") &&
         identical(audit_overall_status(list(na_ck)), "NOT_RUN") &&
         identical(audit_overall_status(list(audit_check("code", "WARN", "", 1, 2, "inspection"), na_ck)), "WARN"))

## The must-run entries (the user's decision of 2026-10-30, audit_contract.md, "A
## result's status from its checks"): Stage 1 and Stage 3 could not be run, so the
## result is NOT_RUN however many others passed; a NOT_RUN elsewhere leaves the status
## to the rest. Red first: each of the first two read PASS, which is the result the
## auditor reported on 2026-10-30 for the all-cells raw count object, a PASS over a
## recomputation nobody could do.
inputs_nr <- audit_check("inputs", "NOT_RUN", "", "", "the dataset is not bound here", "inspection", cause = "unmeasurable")
code_nr <- audit_check("code", "NOT_RUN", "", "", "Stage 1 did not pass", "inspection", cause = "unmeasurable")
sample_nr <- audit_check("sample", "NOT_RUN", "", "", "the object cannot be opened here", "inspection", cause = "unmeasurable")
code_pass <- audit_check("code", "PASS", "", 1, 1, "inspection")
check_id("audit_overall_status: a must-run entry that could not be run is NOT_RUN, not PASS",
         identical(audit_overall_status(list(inputs_nr, pass_ck)), "NOT_RUN") &&
         identical(audit_overall_status(list(code_nr, pass_ck)), "NOT_RUN") &&
         identical(audit_overall_status(list(sample_nr, pass_ck, code_pass)), "PASS") &&
         identical(audit_overall_status(list(inputs_nr, audit_check("shape", "FAIL", "", 1, 2, "inspection", cause = "defect"))), "FAIL") &&
         identical(audit_must_run, c("inputs", "code")) &&
         identical(audit_check_entry("T-A02-step-3"), "step-3") &&
         is.na(audit_check_entry("T-A02")))
st_old <- audit_settle_not_applicable(list(pass_ck, na_ck), "a limit", statuses = c("PASS", "WARN", "FAIL", "NOT_RUN"))
st_new <- audit_settle_not_applicable(list(pass_ck, na_ck), "a limit", statuses = c("PASS", "WARN", "FAIL", "NOT_RUN", "NOT_APPLICABLE"))
check_id("audit_settle_not_applicable: a schema without the status moves the check to limitations with its reason; one with it keeps the check",
         length(st_old$checks) == 1 && identical(st_old$limitations,
             c("a limit", paste(na_ck$check_id, "not applicable: the plotted data hold no transformed column"))) &&
         length(st_new$checks) == 2 && identical(st_new$limitations, "a limit"))

## repertoire diversity: hand-computed values on c(4, 2, 1, 1, 0)
## catches a log base other than e, Simpson without the inverse, Chao1 without the bias correction, a dXX that counts the smallest clonotypes
dv <- audit_diversity(c(4, 2, 1, 1, 0))
H_hand <- -(0.5 * log(0.5) + 0.25 * log(0.25) + 2 * 0.125 * log(0.125))
check_id("audit_diversity: Shannon (ln), evenness, inverse Simpson, bias-corrected Chao1, d50 and the count histogram by hand",
         dv$abundance == 8 && dv$richness == 4 && abs(dv$shannon - H_hand) < 1e-12 && abs(dv$evenness - H_hand / log(4)) < 1e-12 &&
         abs(dv$inv_simpson - 1 / 0.34375) < 1e-12 && dv$chao1 == 4.5 && dv$d50 == 0.75 && dv$d25 == 0.75 && dv$d75 == 0.5 &&
         identical(dv$counts, "1:2;2:1;4:1"))
d1 <- audit_diversity(7)
check_id("audit_diversity: one clonotype gives entropy 0, evenness NA, inverse Simpson 1, Chao1 1, dXX 0",
         d1$shannon == 0 && is.na(d1$evenness) && d1$inv_simpson == 1 && d1$chao1 == 1 && d1$d50 == 0)
## Morisita-Horn: identical repertoires 1, disjoint 0, a hand value; catches a sum over the intersection only
mh <- audit_morisita_horn(c(a = 2, b = 1), c(a = 1, c = 1))
check_id("audit_morisita_horn: 1 for the same proportions, 0 for disjoint sets, 2*2 / ((5/9 + 2/4) * 3 * 2) over the union",
         abs(audit_morisita_horn(c(a = 2, b = 4), c(b = 8, a = 4)) - 1) < 1e-12 && audit_morisita_horn(c(a = 1), c(b = 1)) == 0 &&
         abs(mh - 4 / ((5 / 9 + 2 / 4) * 6)) < 1e-12)
## weighted lower median: catches the averaging median of an even total and a histogram read unsorted
check_id("audit_weighted_lower_median: 2 for values 1..4 once each (median() gives 2.5), 3 for 3:2,1:1,5:1 unsorted, NA for no counts",
         audit_weighted_lower_median(1:4, rep(1, 4)) == 2 && audit_weighted_lower_median(c(3, 1, 5), c(2, 1, 1)) == 3 &&
         is.na(audit_weighted_lower_median(1:2, c(0, 0))))

cat(sprintf("\n%d expectation(s) failed\n", failures))
quit(status = if (failures) 1 else 0)
