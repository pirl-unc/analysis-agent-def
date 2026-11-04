# gsea_independent.R: an independent implementation of pre-ranked GSEA (Subramanian et
# al. 2005, weighted Kolmogorov-Smirnov statistic with exponent 1, the fgsea default)
# for checking an fgsea result without calling fgsea. It gives, per set, the
# enrichment score ES, the leading edge, a normalised score NES and a permutation
# p-value from random gene sets of the same size drawn from the ranked genes, which is
# what fgsea's simple permutation does. fgsea's multilevel method reaches p-values
# below the permutation floor; this implementation cannot, so a stated p below the
# floor is checked as "below the floor here as well", not to its digits.
#
#     r <- gsea_independent(stats, sets, nperm = 20000, seed = 1)
#     # stats: named numeric vector (the ranking statistic); sets: named list of gene vectors
#     # r: data.frame(pathway, size, ES, NES, pval, exceedances, leading_edge)

gsea_es <- function(stats_sorted, set_pos, p = 1) {
  # stats_sorted: the ranking statistic sorted decreasing; set_pos: sorted positions of the set's genes
  N <- length(stats_sorted); n <- length(set_pos)
  w <- abs(stats_sorted[set_pos])^p; NR <- sum(w)
  hits <- cumsum(w) / NR
  misses_before <- (set_pos - seq_len(n)) / (N - n)
  at_hit <- hits - misses_before
  before_hit <- c(0, hits[-n]) - misses_before
  i_max <- which.max(at_hit); i_min <- which.min(before_hit)
  if (at_hit[i_max] > -before_hit[i_min]) list(ES = at_hit[i_max], edge = set_pos[seq_len(i_max)])
  else list(ES = before_hit[i_min], edge = rev(set_pos[i_min:n]))   # fgsea lists a negative edge from the bottom up
}

gsea_es_matrix <- function(stats_sorted, pos_matrix, p = 1) {
  # pos_matrix: one permutation per row, positions sorted within the row
  N <- length(stats_sorted); n <- ncol(pos_matrix)
  w <- matrix(abs(stats_sorted[pos_matrix])^p, nrow = nrow(pos_matrix))
  hits <- matrixStats::rowCumsums(w) / rowSums(w)
  misses_before <- (pos_matrix - matrix(seq_len(n), nrow(pos_matrix), n, byrow = TRUE)) / (N - n)
  at_hit <- hits - misses_before
  before_hit <- cbind(0, hits[, -n, drop = FALSE]) - misses_before
  mx <- matrixStats::rowMaxs(at_hit); mn <- matrixStats::rowMins(before_hit)
  ifelse(mx > -mn, mx, mn)
}

gsea_independent <- function(stats, sets, nperm = 20000, seed = 1, minSize = 10, maxSize = 500, p = 1) {
  set.seed(seed)
  stats <- sort(stats, decreasing = TRUE); genes <- names(stats); N <- length(stats)
  sets <- lapply(sets, function(g) intersect(unique(g), genes))
  sizes <- lengths(sets); sets <- sets[sizes >= minSize & sizes <= maxSize]
  null_by_size <- list()
  out <- lapply(names(sets), function(nm) {
    pos <- sort(match(sets[[nm]], genes)); n <- length(pos)
    obs <- gsea_es(stats, pos, p)
    key <- as.character(n)
    if (is.null(null_by_size[[key]])) {
      pm <- t(replicate(nperm, sort.int(sample.int(N, n))))
      null_by_size[[key]] <<- gsea_es_matrix(stats, pm, p)
    }
    nul <- null_by_size[[key]]
    same <- if (obs$ES >= 0) nul[nul >= 0] else nul[nul < 0]
    NES <- obs$ES / mean(abs(same))
    exceed <- if (obs$ES >= 0) sum(same >= obs$ES) else sum(same <= obs$ES)
    pval <- (exceed + 1) / (length(same) + 1)
    data.frame(pathway = nm, size = n, ES = obs$ES, NES = NES, pval = pval, exceedances = exceed,
               n_same_sign = length(same), leading_edge = paste(genes[obs$edge], collapse = ";"),
               stringsAsFactors = FALSE)
  })
  do.call(rbind, out)
}
