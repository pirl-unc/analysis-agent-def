# Rscript review.R <ID> [nouncov]: print each operation of <ID>'s stage3.R reading with the code at its
# cited lines, then every code line no operation covers. Run from any directory; reads the audit subtree's lib.
source(file.path(dirname(normalizePath(sub("^--file=", "", grep("^--file=", commandArgs(FALSE), value = TRUE)))), "compact.R")); source("/project/workspace/audit/transforms/lib/audit_helpers.R")
args <- commandArgs(TRUE); id <- args[1]; showuncov <- length(args) < 2 || args[2] != "nouncov"
root <- "/project/workspace/audit/transforms"; f <- file.path(root, id, "verification", "stage3.R")
sd <- audit_subject_dir(id); m <- audit_read_manifest(sd)
sp <- audit_resolve(m$generated_by$script, sd)
# Evaluate the reading up to its code check: the subject set-up, any literals the operations use, the
# operations list and the later edits to it; skip sourcing, the checksum guard and setwd().
ex <- parse(f, keep.source = FALSE); env <- new.env(); env$id <- id; env$sd <- sd; env$m <- m
skip <- function(e) { t <- paste(deparse(e), collapse = " "); grepl("^(source|audit_subject|setwd|stopifnot)\\(|READ_SHA|^for \\(p in names|^if \\(!identical\\(audit_sha256", t) }
for (e in ex) { t <- paste(deparse(e), collapse = " "); if (grepl("^code <- audit_code_check", t)) break
  if (!skip(e)) tryCatch(eval(e, env), error = function(x) NULL) }
ops <- env$ops
cc <- compact(sp); n <- length(readLines(sp))
cat("SCRIPT", m$generated_by$script, n, "lines\n")
cov <- integer()
for (k in seq_along(ops)) { o <- ops[[k]]
  r <- tryCatch(audit_code_lines(o), error = function(x) NULL)
  cat(sprintf("\n[%d] %s%s decl=%s chg=%s\n", k, if (is.null(r)) "NORANGE " else sprintf("(%d-%d) ", r[1], r[2]), o$description, o$declared, o$changes_output))
  if (!is.null(r) && r[2] <= n) { cov <- c(cov, r[1]:r[2]); ln <- intersect(names(cc), as.character(r[1]:r[2]))
    sh <- head(ln, 6); for (l in sh) cat(sprintf("   %4s| %s\n", l, substr(cc[[l]], 1, 200)))
    if (length(ln) > 6) cat("   ... ", length(ln) - 6, " more code lines\n") }
}
if (showuncov) { un <- setdiff(names(cc), as.character(cov)); cat("\n--- code lines no operation covers (", length(un), ")\n")
  for (l in un) cat(sprintf("%4s| %s\n", l, substr(cc[[l]], 1, 220))) }
