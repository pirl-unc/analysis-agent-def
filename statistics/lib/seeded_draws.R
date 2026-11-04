# seeded_draws.R: reproduce an artifact's seeded random draws of a fixed depth with
# vegan::rrarefy, and summarise each draw with this audit's own measures.
#
#     Rscript seeded_draws.R <depth> <n_draws> <seed> <out.tsv> <counts_1.txt> [<counts_2.txt> ...]
#
# Each counts file holds one library's clonotype counts, one per line, and is named
# <library>.txt. The libraries are taken in the order given, under one set.seed() at the
# start: a library with fewer molecules than the depth is skipped and one with exactly the
# depth is summarised whole, neither drawing from the generator, and every other library
# draws `n_draws` rows at once (rrarefy over an n_draws-row matrix of its counts). That is
# the order an artifact that loops over its libraries once consumes the generator, so the
# draws, and the means, come out the same as the artifact's when it declares this rule.
# The measures are written from their formulas here, not taken from the artifact's
# packages: Shannon entropy (natural log), bias-corrected Chao1 as vegan's estimateR,
# iChao1 (Chiu et al. 2014) and sample coverage (Chao and Jost 2012). out.tsv holds per
# library the mean and SD across draws of each.
suppressMessages(library(vegan))

shannon <- function(v) { v <- v[v > 0]; p <- v / sum(v); -sum(p * log(p)) }
fk <- function(v) sapply(1:4, function(k) sum(v == k))
chao1 <- function(v) { v <- v[v > 0]; n <- sum(v); f <- fk(v); length(v) + (n - 1) / n * f[1] * (f[1] - 1) / (2 * (f[2] + 1)) }
ichao1 <- function(v) {
  v <- v[v > 0]; n <- sum(v); f <- fk(v); f4 <- max(f[4], 1)
  chao1(v) + (n - 3) / (4 * n) * f[3] / f4 * max(f[1] - (n - 3) / (2 * (n - 1)) * f[2] * f[3] / f4, 0)
}
coverage <- function(v) { v <- v[v > 0]; n <- sum(v); f <- fk(v); if (f[1] == 0) 1 else 1 - f[1] / n * ((n - 1) * f[1] / ((n - 1) * f[1] + 2 * f[2])) }
MEASURES <- list(shannon = shannon, chao1 = chao1, ichao1 = ichao1, coverage = coverage)

args <- commandArgs(trailingOnly = TRUE)
if (length(args) < 5) stop("usage: seeded_draws.R <depth> <n_draws> <seed> <out.tsv> <counts files...>")
depth <- as.numeric(args[1]); n_draws <- as.integer(args[2]); seed <- as.integer(args[3]); out <- args[4]
files <- args[-(1:4)]
set.seed(seed)
rows <- list()
for (f in files) {
  x <- scan(f, quiet = TRUE)
  lib <- sub("\\.txt$", "", basename(f))
  if (sum(x) < depth) next
  m <- if (sum(x) == depth) matrix(x, nrow = 1) else rrarefy(matrix(rep(x, n_draws), nrow = n_draws, byrow = TRUE), depth)
  r <- list(library = lib, draws = nrow(m))
  for (nm in names(MEASURES)) {
    v <- apply(m, 1, MEASURES[[nm]])
    r[[paste0(nm, "_mean")]] <- mean(v)
    r[[paste0(nm, "_sd")]] <- if (length(v) > 1) sd(v) else 0
  }
  rows[[lib]] <- as.data.frame(r)
}
write.table(do.call(rbind, rows), out, sep = "\t", quote = FALSE, row.names = FALSE)
