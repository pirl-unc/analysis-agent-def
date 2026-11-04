# statistics_checks.R: helpers for a claim's verification/recompute.R.
#
# A recompute.R script grounds its paths on its own location, never on a mount:
#
#     source(file.path(dirname(sub("^--file=", "", grep("^--file=", commandArgs(FALSE), value = TRUE))),
#                      "..", "..", "lib", "statistics_checks.R"))
#     init_checks()                      # sets HERE, PROJECT, ARTIFACTS, CLAIM_ID
#     ...
#     agree("ratio at native depth", stated = 1.77, found = r, digits = 2)
#     check("numbers", "PASS", "direct_calculation", claim = "...", checked_by = "...", observed = "...",
#           evidence = "verification/numbers.tsv")
#     write_checks()                     # verification/checks.json, read by write_result.py
#
# `agree()` compares a stated number with the value found in the evidence at the
# precision the statement uses (`digits` decimal places; `tol` for an absolute
# tolerance instead) and records the pair in a comparison table that
# `write_comparisons()` writes as a TSV the check can cite. A check names its
# catalog entry (audit_contract.md, "Catalogs", Statistical validation: numbers,
# evidence, unit, method, multiplicity, uncertainty, detectable, robustness,
# falsification; one check per entry) and is written as three statements (claim,
# checked_by, observed), the form `statistics_result.Result.check()` takes. The
# entry `evidence` asks whether the artifact is what it declares (its rule, method,
# thresholds and labels are the ones its numbers come from); a disagreement
# established is a FAIL check with cause "defect", never a limitation().
#
# Four helpers carry the decisions of D-60 and D-67. `agree_draw()` compares a stated
# number that came from one seeded random draw with the auditor's own draws: inside the
# tolerance the check states it agrees, and the draws' spread goes into the
# comparison row and the observation, not into the verdict. `artifact_inference()`
# reads the evidence artifact's own README and manifest for a test or inference
# across arms with cells as its unit that the claim does not declare, for every
# claim; a hit fails `evidence`. `quoted_vs_adjusted()` matches the quantities the
# statement quotes against the table's raw and adjusted columns and returns the
# status of `multiplicity`: a raw quantity quoted over a family larger than one
# whose adjusted quantity the artifact carries is FAIL, whatever the claim declares.
# `summary_vs_object()` recomputes a cited summary (a quantile, a median, a range)
# from the artifact's own object table, never from a derived characterization file
# that only restates it (D-67): a disagreement is FAIL; no object table declared for
# the summary is WARN, cause declaration. The last three run the Python
# implementation in this lib/ (statistics_result.py), so the one reading serves the R
# and the Python side.

CATALOG <- c("numbers", "evidence", "unit", "population", "consistency", "method", "multiplicity", "uncertainty",
             "detectable", "robustness", "falsification")
CAUSES <- c("defect", "declaration", "precision", "unmeasurable")
# The directory this file was sourced from: the `ofile` of the nearest source() frame, so it
# is found when a script sources it from inside a function too, not only at top level.
.LIB_DIR <- local({
  ofiles <- Filter(Negate(is.null), lapply(rev(sys.frames()), function(f) f$ofile))
  if (length(ofiles)) tryCatch(dirname(normalizePath(ofiles[[1]])), error = function(e) NA_character_) else NA_character_
})

script_path <- function() {
  f <- sub("^--file=", "", grep("^--file=", commandArgs(FALSE), value = TRUE))
  if (!length(f)) stop("statistics_checks.R: run the script with Rscript so its path is known")
  normalizePath(f[1])
}

project_root_from <- function(p) {
  while (!file.exists(file.path(p, "contract.lock.yaml"))) {
    q <- dirname(p)
    if (q == p) stop("no contract.lock.yaml above ", p)
    p <- q
  }
  p
}

init_checks <- function() {
  HERE <<- dirname(script_path())                    # <claim>/verification
  CLAIM_ID <<- basename(dirname(HERE))
  PROJECT <<- project_root_from(HERE)
  # Where the project keeps its workspace: the contract's answer (project_paths.py), so a
  # script runs the same in a project with one workspace and in one with a folder per agent.
  WORKSPACE <<- .python_helper(c("paths", shQuote(PROJECT)))$workspace
  ARTIFACTS <<- file.path(WORKSPACE, "artifacts")
  FIGURES <<- file.path(WORKSPACE, "figures")
  .checks <<- list()
  .limitations <<- character()
  .comparisons <<- data.frame()
  invisible(HERE)
}

artifact_dir <- function(id) {
  hits <- list.dirs(ARTIFACTS, recursive = FALSE)
  hits <- hits[startsWith(basename(hits), paste0(id, "_"))]
  if (length(hits) != 1) stop(length(hits), " artifact directories named ", id, "_*")
  hits[1]
}

read_tsv <- function(path) utils::read.delim(path, check.names = FALSE, stringsAsFactors = FALSE)

check <- function(entry, status, method, claim, checked_by, observed, evidence = character(),
                  cause = NULL, reproduction_steps = character()) {
  if (!(length(entry) == 1 && entry %in% CATALOG))
    stop("'", entry, "' is not an entry of the statistics catalog (", paste(CATALOG, collapse = ", "),
         "); a question the catalog lacks is a proposed entry in the report, not a check")
  if (entry %in% vapply(.checks, `[[`, "", "entry"))
    stop("a check for '", entry, "' is already recorded; one check per entry")
  # NOT_APPLICABLE: a check with no instance to examine; `observed` is its reason, it takes
  # no cause, and statistics_result.py writes it among the result's checks, where it counts
  # for nothing in the roll-up.
  stopifnot(status %in% c("PASS", "WARN", "FAIL", "NOT_RUN", "NOT_APPLICABLE"),
            method %in% c("invariant", "independent_recompute", "direct_calculation", "inspection"))
  if (status == "NOT_APPLICABLE" && !is.null(cause)) stop("a NOT_APPLICABLE check takes no cause")
  if (!(status %in% c("PASS", "NOT_APPLICABLE")) && is.null(cause)) stop("a non-PASS check needs a cause")
  if (!is.null(cause) && !(cause %in% CAUSES)) stop("cause '", cause, "' is not one of ", paste(CAUSES, collapse = ", "))
  item <- list(entry = entry, status = status, method = method, claim = claim, checked_by = checked_by,
               observed = observed, evidence = as.list(evidence),
               reproduction_steps = as.list(reproduction_steps))
  if (!is.null(cause)) item$cause <- cause
  .checks[[length(.checks) + 1]] <<- item
  cat(sprintf("[%s] %s: %s\n    %s\n", status, entry, claim, observed))
  invisible(item)
}

limitation <- function(text) .limitations <<- c(.limitations, text)

# TRUE when `found` rounds to `stated` at `digits` decimals (or lies within `tol`).
near <- function(stated, found, digits = NULL, tol = NULL) {
  if (is.null(digits) && is.null(tol)) stop("agree(): give the statement's precision, `digits` or `tol`")
  if (length(found) != 1 || length(stated) != 1) stop("agree(): one stated and one found number per call")
  if (is.na(found) || is.na(stated)) return(FALSE)
  if (!is.null(tol)) return(abs(found - stated) <= tol)
  abs(round(found, digits) - stated) < 1e-9 || abs(found - stated) <= 0.5 * 10^(-digits) + 1e-12
}

agree <- function(quantity, stated, found, digits = NULL, tol = NULL, source = "") {
  ok <- near(stated, found, digits, tol)
  .comparisons <<- rbind(.comparisons, data.frame(
    quantity = quantity, stated = stated, found = signif(found, 7),
    precision = if (!is.null(tol)) paste0("+/-", tol) else paste0(digits, " dp"),
    agrees = ok, source = source, stringsAsFactors = FALSE))
  cat(sprintf("  %-60s stated %-12s found %-14s %s\n", quantity, format(stated), format(signif(found, 7)),
              if (ok) "ok" else "DIFFERS"))
  invisible(ok)
}

# A stated number from one seeded random draw (a thinning, a permutation), against the
# mean of the auditor's own `draws` within `tol`: agreement inside the tolerance the
# check states is agreement however many standard deviations of the draws the
# artifact's value sits from their mean (D-60). The comparison row carries the sd and
# that distance; the returned vector (mean, sd, sd_away, agrees) is for `observed`.
agree_draw <- function(quantity, stated, draws, tol, source = "") {
  m <- mean(draws); s <- stats::sd(draws)
  away <- if (is.finite(s) && s > 0) abs(stated - m) / s else NA_real_
  label <- sprintf("%s (artifact draw against the mean of %d auditor draws, sd %.4g, %.1f sd away)",
                   quantity, length(draws), s, away)
  ok <- agree(label, stated, m, tol = tol, source = source)
  invisible(c(mean = m, sd = s, sd_away = away, agrees = as.numeric(ok)))
}

.python_helper <- function(args) {
  py <- file.path(.LIB_DIR, "statistics_result.py")
  if (is.na(.LIB_DIR) || !file.exists(py)) stop("statistics_result.py is not beside statistics_checks.R in ", .LIB_DIR)
  out <- system2("python3", c(shQuote(py), args), stdout = TRUE, stderr = "")
  if (!is.null(attr(out, "status")) && attr(out, "status") != 0) stop("statistics_result.py failed: ", paste(out, collapse = "\n"))
  jsonlite::fromJSON(paste(out, collapse = "\n"), simplifyVector = FALSE)
}

# The evidence artifact's own README and manifest, read for a test or inference across
# arms whose observations are cells (or `finer` units) that the claim's statistic block
# does not declare (D-60). Returns the finding: disagree, observed (the sentence, its
# p-values, the unit against the design's), assertions, disclaimers. A disagreement is
# a FAIL of `evidence`, cause "defect"; fold `observed` into that check. `n_arms` is the
# number of arms the design gives; with fewer than two, or a design unit that is a cell,
# the finding has `not_applicable` TRUE and the check is NOT_APPLICABLE, never PASS.
artifact_inference <- function(subject_id, design_unit = "sample", arms = character(), n_arms = NULL) {
  .python_helper(c("inference", shQuote(PROJECT), CLAIM_ID, subject_id, "--design-unit", design_unit,
                   if (length(arms)) c("--arms", paste(arms, collapse = ",")),
                   if (!is.null(n_arms)) c("--n-arms", n_arms)))
}

# The quantities the statement quotes (`quoted`, a named vector: row label = the literal as
# the statement writes it) against the table's raw and adjusted columns at the literal's
# precision (D-60). Returns status, cause and observed for `check("multiplicity", ...)`:
# FAIL/defect on a raw quantity quoted over a family larger than one whose adjusted
# quantity the artifact carries, whatever the claim declares; WARN/declaration on an
# undeclared family larger than one; NOT_APPLICABLE (cause NULL) on a family of one;
# PASS otherwise.
quoted_vs_adjusted <- function(table_path, quoted, label_col, raw_col, adjusted_col, family = NULL) {
  items <- paste(sprintf("%s=%s", names(quoted), unname(quoted)), collapse = ",")
  .python_helper(c("multiplicity", shQuote(PROJECT), CLAIM_ID, shQuote(table_path),
                   "--label-col", shQuote(label_col), "--raw-col", shQuote(raw_col),
                   "--adjusted-col", shQuote(adjusted_col), "--quoted", shQuote(items),
                   if (!is.null(family)) c("--family", family)))
}

# A cited summary (a quantile, a median, a range) of an object table's column against
# the claim's own quoted numbers (D-67): a derived characterization file that restates
# the number is not the evidence for it, so this recomputes from `table_path`'s
# `value_col`, never from such a file. `quoted` and `quantiles` are named vectors (label
# = the literal / the quantile fraction, e.g. c("5th percentile" = "0.96", "median" =
# "1.09")). `table_path` is NULL (or "-") when the claim's evidence names no object
# table for the summary, only a derived file: every quoted label is then unrecomputed,
# and the returned status is WARN, cause declaration. Returns status, cause and
# observed for `check("numbers", ...)` (or `check("evidence", ...)` when the summary is
# that check's subject).
summary_vs_object <- function(table_path, quoted, quantiles, value_col, table_name = "the object table") {
  items <- paste(sprintf("%s=%s", names(quoted), unname(quoted)), collapse = ",")
  qitems <- paste(sprintf("%s=%s", names(quantiles), unname(quantiles)), collapse = ",")
  .python_helper(c("summary", shQuote(PROJECT), CLAIM_ID, if (is.null(table_path)) "-" else shQuote(table_path),
                   "--value-col", shQuote(value_col), "--quoted", shQuote(items), "--quantiles", shQuote(qitems),
                   "--table-name", shQuote(table_name)))
}

comparisons <- function() .comparisons

write_table <- function(df, name) {
  path <- file.path(HERE, name)
  utils::write.table(df, path, sep = "\t", quote = FALSE, row.names = FALSE)
  file.path("verification", name)
}

write_comparisons <- function(name = "numbers_vs_evidence.tsv") write_table(.comparisons, name)

# A summary line of the comparison table for a check's `observed`.
comparison_summary <- function(rows = NULL) {
  d <- .comparisons
  if (!is.null(rows)) d <- d[rows, , drop = FALSE]
  bad <- d[!d$agrees, , drop = FALSE]
  s <- sprintf("%d of %d stated numbers found in the evidence at the statement's precision",
               sum(d$agrees), nrow(d))
  if (nrow(bad)) s <- paste0(s, "; differing: ",
                             paste(sprintf("%s stated %s, found %s", bad$quantity, bad$stated, bad$found), collapse = "; "))
  s
}

write_checks <- function() {
  doc <- list(claim_id = CLAIM_ID, checks = .checks, limitations = as.list(.limitations))
  path <- file.path(HERE, "checks.json")
  writeLines(jsonlite::toJSON(doc, auto_unbox = TRUE, pretty = TRUE, null = "null"), path)
  cat("wrote", path, "\n")
  invisible(path)
}
