# Helpers for the Transformation Fidelity Audit's verification scripts.
#
# tools/install_lib.py copies this directory into the project's audit subtree,
# <results>/lib/, with the commit it was copied at (audit_paths() below says
# where <results> is). A
# verification script sources the copy by a path grounded on its own location,
# so it reruns from the project alone (audit_contract.md, "Audit subtree layout"):
#
#   source(file.path(housekeeping::get_script_dir_path(sourced_file = FALSE),
#                    "..", "..", "lib", "audit_helpers.R"))
#   audit_subject("A20")
#
# The helpers read manifests, verify checksums, load data objects, check each
# declared step kind by the route the contract's table assigns to it
# (audit_step_* below), and record checks in the shape the contract's
# audit-result schema expects, with ids from the contract's catalog. They do not
# source anything from the project's own scripts/lib, so the audit stays
# independent of the analysis implementation. tools/test_audit_helpers.R
# exercises every audit_step_* function and the id rules.

suppressPackageStartupMessages({
    library(yaml)
    if (requireNamespace("Matrix", quietly = TRUE)) library(Matrix)
})

# The directory this file was sourced from, so audit_session() can tell an
# installed copy (with its INSTALL.yaml) from the repository's own lib/.
audit_lib_dir <- local({
    f <- NULL
    for (i in rev(seq_len(sys.nframe()))) {
        of <- get0("ofile", envir = sys.frame(i), inherits = FALSE)
        if (!is.null(of)) { f <- of; break }
    }
    if (is.null(f)) NA_character_ else dirname(normalizePath(f))
})

# Where the project keeps its analysis (`workspace`, which holds artifacts/ and
# figures/) and this auditor's results (`results`), as the pinned contract's
# tools/paths.py answers `paths.for_agent(project, "transforms")` (0.1.61+). A
# contract without that file has one layout, single-workspace: <project>/workspace
# and workspace/audit/transforms. A resolver that is there but whose answer
# cannot be read stops rather than fall back, because the fallback would name a
# folder the project does not keep. The contract is AUDIT_CONTRACT when set,
# else /contract; tools/project_paths.py is the same rule for the Python tools.
.audit_paths_cache <- new.env(parent = emptyenv())
audit_paths <- function(project = "/project", contract = Sys.getenv("AUDIT_CONTRACT", "/contract")) {
    if (!nzchar(contract)) contract <- "/contract"
    key <- paste(project, contract, sep = "\t")
    if (!is.null(hit <- .audit_paths_cache[[key]])) return(hit)
    tool <- file.path(contract, "tools", "paths.py")
    if (!file.exists(tool)) {
        ws <- file.path(project, "workspace")
        where <- list(project = project, results = file.path(ws, "audit", "transforms"),
                      review = NA_character_, shape = "single-workspace", workspace = ws)
    } else {
        keys <- c("project", "results", "review", "shape", "workspace")
        code <- paste0("import sys; sys.path.insert(0, sys.argv[1]); import paths; ",
                       "w = paths.for_agent(sys.argv[2], 'transforms'); ",
                       "[print(k + chr(9) + str(w[k])) for k in ", "('", paste(keys, collapse = "', '"), "')]")
        out <- suppressWarnings(system2("python3", c("-c", shQuote(code), shQuote(dirname(tool)), shQuote(project)),
                                        stdout = TRUE, stderr = TRUE))
        if (!is.null(attr(out, "status")))
            stop(tool, ": for_agent('", project, "', 'transforms') failed: ", paste(out, collapse = "\n"))
        parts <- strsplit(out, "\t", fixed = TRUE)
        where <- setNames(lapply(parts, function(x) if (length(x) > 1) x[2] else ""),
                          vapply(parts, `[`, character(1), 1))
        bad <- keys[!keys %in% names(where)]
        bad <- c(bad, Filter(function(k) k %in% names(where) && !startsWith(where[[k]], "/"),
                             c("project", "results", "review", "workspace")))
        if (length(bad)) stop(tool, ": no readable ", paste(bad, collapse = ", "), " in its answer: ", paste(out, collapse = "; "))
        where <- where[keys]
    }
    .audit_paths_cache[[key]] <- where
    where
}

# Directory of an artifact or figure by ID, e.g. "A07" -> .../artifacts/A07_singlets.
audit_subject_dir <- function(id, project = "/project") {
    kind <- if (grepl("^F", id)) "figures" else "artifacts"
    hits <- list.files(file.path(audit_paths(project)$workspace, kind),
                       pattern = paste0("^", id, "_"), full.names = TRUE)
    if (length(hits) != 1) {
        stop("expected one directory for ", id, " under ", kind, ", found ", length(hits))
    }
    hits
}

# An integer beyond R's integer range (a byte count over 2 GB) is read as a
# double rather than as NA.
audit_read_manifest <- function(subject_dir) {
    yaml::read_yaml(file.path(subject_dir, "manifest.yaml"),
                    handlers = list(int = function(x) {
                        v <- suppressWarnings(as.integer(x)); if (is.na(v)) as.numeric(x) else v
                    }))
}

# Resolve a manifest path: relative ones against the subject directory. An
# absolute /data/... path from before contract v0.1.14 is used as given when it
# exists, else looked up under data/ in the workspace that holds the subject
# (<workspace>/artifacts/<subject>), where the data are bound since then.
audit_resolve <- function(path, subject_dir) {
    if (!startsWith(path, "/"))
        return(normalizePath(file.path(subject_dir, path), mustWork = FALSE))
    if (!file.exists(path) && startsWith(path, "/data/")) {
        workspace <- dirname(dirname(normalizePath(subject_dir, mustWork = FALSE)))
        return(file.path(workspace, "data", substring(path, nchar("/data/") + 1)))
    }
    path
}

# SHA-256 through coreutils, so the audit does not depend on an R digest package.
# Kept for the process, keyed on the resolved path, size and mtime, so a
# multi-gigabyte input that Stage 1 and a step both verify is read once; a file
# that changes size or mtime is hashed again.
.audit_sha_cache <- new.env(parent = emptyenv())
audit_sha256 <- function(path) {
    info <- file.info(path)
    key <- paste(normalizePath(path, mustWork = FALSE), info$size, as.numeric(info$mtime), sep = "\t")
    if (!is.null(hit <- .audit_sha_cache[[key]])) return(hit)
    out <- system2("sha256sum", shQuote(path), stdout = TRUE)
    .audit_sha_cache[[key]] <- strsplit(out, " ")[[1]][1]
}

# Stop unless the file has the checksum the manifest records. Every load of a
# declared input or output goes through this, so a recompute never starts from a
# file the manifest does not describe.
audit_verify_file <- function(path, sha256) {
    observed <- audit_sha256(path)
    if (!identical(observed, sha256)) {
        stop(sprintf("checksum differs for %s\n  recorded %s\n  observed %s", path, sha256, observed))
    }
    invisible(path)
}

# Load a declared input by artifact ID from a manifest's inputs/sources list,
# after verifying its checksum. When one artifact contributes several files
# (a data object and a sidecar), `path` names the one wanted by its basename.
audit_load_input <- function(manifest, artifact_id, subject_dir, path = NULL) {
    entries <- c(manifest$inputs, manifest$sources)
    hit <- Filter(function(e) identical(e$artifact_id, artifact_id), entries)
    if (!is.null(path)) hit <- Filter(function(e) basename(e$path) == basename(path), hit)
    if (length(hit) != 1) stop("input ", artifact_id, if (is.null(path)) "" else paste0(" (", path, ")"), " not declared exactly once")
    path <- audit_resolve(hit[[1]]$path, subject_dir)
    audit_verify_file(path, hit[[1]]$sha256)
    readRDS(path)
}

# Load the artifact's own output after verifying its checksum.
audit_load_output <- function(manifest, subject_dir) {
    path <- audit_resolve(manifest$output$path, subject_dir)
    audit_verify_file(path, manifest$output$sha256)
    readRDS(path)
}

# The path of a declared input that is not an RDS object (a TSV, VCF, FASTA, BAM),
# after verifying its checksum. The entry is found by artifact ID and basename,
# or by basename alone when the input names no artifact (a file from data/ or a
# reference store). A declared input that does not resolve returns NA rather than
# stopping, so a check whose route needs it can be recorded NOT_RUN naming the
# path (CLAUDE.md, Stage 1); a differing checksum still stops.
audit_input_path <- function(manifest, subject_dir, path, artifact_id = NULL) {
    entries <- c(manifest[["inputs"]], manifest[["sources"]])
    hit <- Filter(function(e) basename(e$path) == basename(path) &&
                      (is.null(artifact_id) || identical(e$artifact_id, artifact_id)), entries)
    if (length(hit) != 1) stop("input ", path, " not declared exactly once")
    full <- audit_resolve(hit[[1]]$path, subject_dir)
    if (!file.exists(full)) return(NA_character_)
    audit_verify_file(full, hit[[1]]$sha256)
}

# The path of the artifact's own output (any format), after verifying its checksum.
audit_output_path <- function(manifest, subject_dir) {
    out <- if (!is.null(manifest[["output"]])) manifest[["output"]] else manifest[["outputs"]][[1]]
    audit_verify_file(audit_resolve(out$path, subject_dir), out$sha256)
}

# The subject's README as one string with every run of whitespace collapsed to a
# single space, so a sentence the `counts` check rebuilds from recomputed numbers
# matches whatever line wrapping the README uses.
audit_readme <- function(subject_dir) {
    gsub("[[:space:]]+", " ", paste(readLines(file.path(subject_dir, "README.md"), warn = FALSE), collapse = " "))
}

# A number as a README writes it, with thousands separators.
audit_fmt <- function(x) formatC(as.numeric(x), format = "f", digits = 0, big.mark = ",")

# One row per stated count: `sentences` is a named character vector, each a
# fragment rebuilt from the recomputed value; a fragment absent from `readme`
# (fixed-string match) means the README states something else there.
audit_stated <- function(readme, sentences) {
    data.frame(statement = names(sentences), rebuilt = unname(sentences),
               found = vapply(sentences, function(s) grepl(s, readme, fixed = TRUE), logical(1)),
               stringsAsFactors = FALSE, row.names = NULL)
}

# Compare a stated table (a characterization TSV) with the same table recomputed
# from the object, row by row on `key` and column by column. Numbers agree within
# `tol` absolute plus the rounding the stated value shows (a value stated to d
# decimals may differ by half a unit in its last place, so a table that rounds is
# not failed for rounding); anything else is compared as character. A key on one
# side only is a disagreement. Returns the number of compared cells, the number
# that differ, and a long table of every comparison for the evidence file.
audit_compare_table <- function(stated, recomputed, key, cols = setdiff(intersect(names(stated), names(recomputed)), key),
                                tol = 1e-9, signif = NULL) {
    # `signif`: named significant-digit counts for columns stored by signif() (p-values),
    # where a value agrees when the recomputation rounded to that many digits equals it
    k_s <- do.call(paste, c(lapply(key, function(k) as.character(stated[[k]])), sep = "|"))
    k_r <- do.call(paste, c(lapply(key, function(k) as.character(recomputed[[k]])), sep = "|"))
    keys <- union(k_s, k_r)
    # a column's stated precision is the most decimals any of its values shows: a
    # table written by write.table drops trailing zeros, so 4.0 reads as "4"
    col_dec <- vapply(cols, function(cc) {
        txt <- as.character(stated[[cc]]); txt <- txt[!is.na(txt) & grepl("^-?[0-9]*\\.[0-9]+$", txt)]
        if (length(txt)) max(nchar(sub(".*\\.", "", txt))) else 0L
    }, integer(1))
    rows <- list()
    for (kk in keys) {
        i <- match(kk, k_s); j <- match(kk, k_r)
        for (cc in cols) {
            a <- if (is.na(i)) NA else stated[[cc]][i]; b <- if (is.na(j)) NA else recomputed[[cc]][j]
            an <- suppressWarnings(as.numeric(as.character(a))); bn <- suppressWarnings(as.numeric(as.character(b)))
            ok <- if (is.na(i) || is.na(j)) FALSE else if (is.na(a) && is.na(b)) TRUE else if (!is.na(an) && !is.na(bn) && (is.infinite(an) || is.infinite(bn))) {
                identical(an, bn)
            } else if (!is.na(an) && !is.na(bn) && !is.null(signif) && cc %in% names(signif)) {
                abs(an - base::signif(bn, signif[[cc]])) <= 1e-12 * max(abs(an), 1e-300)
            } else if (!is.na(an) && !is.na(bn)) {
                dec <- col_dec[[cc]]
                abs(an - bn) <= tol + if (dec > 0) 0.5 * 10^-dec + 1e-12 else 0
            } else identical(as.character(a), as.character(b))
            rows[[length(rows) + 1]] <- data.frame(key = kk, column = cc, stated = as.character(a), recomputed = as.character(b),
                                                   agree = ok, stringsAsFactors = FALSE)
        }
    }
    tab <- do.call(rbind, rows)
    list(n = nrow(tab), bad = sum(!tab$agree), table = tab,
         keys_stated_only = setdiff(k_s, k_r), keys_recomputed_only = setdiff(k_r, k_s))
}

# A two-component Poisson mixture over cells, fitted by EM from the estimators an
# artifact declares, as an independent fit of a declared `model` step: cell i
# carries z_i in {0, 1} with P(z_i = 1) = pi; given z the genes are independent,
# count k_ig ~ Poisson(r_zg * depth_i). M-step: r0_g = sum (1 - gamma) k / sum
# (1 - gamma) depth, r1_g likewise with gamma, pi = mean(gamma); rates floored at
# `floor`. `start` is the starting gamma (a vector) or "rank": 0.05 + 0.90 (rank(s)
# - 0.5) / n with s the cell's total count over max(depth, 1), ties averaged.
# Stops when |ll - ll_old| < tol (|ll| + 1) or at maxit; then relabels so r1 > r0
# on the first gene. `identified` applies the declared criteria; `require_converged`
# says whether convergence is one of them. Returns the fit with the posterior.
audit_poisson_mixture <- function(K, depth, start = "rank", tol = 1e-9, maxit = 500L, floor = 1e-12,
                                  min_cells = 5, min_sep = 2, require_converged = TRUE) {
    K <- as.matrix(K); storage.mode(K) <- "double"; n <- nrow(K); D <- as.numeric(depth)
    gam <- if (identical(start, "rank")) 0.05 + 0.90 * (rank(rowSums(K) / pmax(D, 1), ties.method = "average") - 0.5) / n else as.numeric(start)
    pi_ <- mean(gam); ll_old <- -Inf; it <- 0L; conv <- FALSE
    lpois <- function(r) rowSums(vapply(seq_len(ncol(K)), function(j) dpois(K[, j], r[j] * D, log = TRUE), numeric(n)))
    repeat {
        it <- it + 1L
        w0 <- 1 - gam; w1 <- gam
        r0 <- pmax(colSums(w0 * K) / max(sum(w0 * D), .Machine$double.xmin), floor)
        r1 <- pmax(colSums(w1 * K) / max(sum(w1 * D), .Machine$double.xmin), floor)
        a0 <- log(max(1 - pi_, floor)) + lpois(r0); a1 <- log(max(pi_, floor)) + lpois(r1)
        mx <- pmax(a0, a1); lse <- mx + log(exp(a0 - mx) + exp(a1 - mx))
        gam <- exp(a1 - lse); pi_ <- mean(gam); ll <- sum(lse)
        if (is.finite(ll) && abs(ll - ll_old) < tol * (abs(ll) + 1)) { conv <- TRUE; break }
        if (it >= maxit) break
        ll_old <- ll
    }
    if (r1[1] < r0[1]) { tmp <- r0; r0 <- r1; r1 <- tmp; gam <- 1 - gam; pi_ <- 1 - pi_ }
    sep <- r1[1] / max(r0[1], floor)
    r_one <- colSums(K) / sum(D)
    ident <- (!require_converged || conv) && sum(gam) >= min_cells && sum(1 - gam) >= min_cells && is.finite(sep) && sep > min_sep
    list(pi = pi_, r0 = r0, r1 = r1, gamma = gam, loglik = ll, loglik_one = sum(lpois(r_one)), iterations = it,
         converged = conv, separation = sep, n = n, identified = ident)
}

# A two-component negative binomial mixture over cells, by EM, for a declared
# `model` step whose M-step fits each gene and component as a weighted negative
# binomial: for every size s on `grid`, the rate solves the weighted score
# equation sum_i w_i (k_i - r d_i) / (r d_i + s) = 0 (at s = Inf, r = sum(w k) /
# sum(w d)), and the size kept is the one with the largest weighted
# log-likelihood. `family` "two_size" chooses a size per gene and component,
# "shared_size" one size per gene over both components on their summed weighted
# log-likelihood, "poisson" fixes every size at Inf. Start, stop rule, floor,
# relabelling and identification as audit_poisson_mixture().
audit_nb_mixture <- function(K, depth, family = c("two_size", "shared_size", "poisson"), grid = c(0.05, 0.1, 0.25, 0.5, 1, 2, 4, 8, 16, 32, 64, 128, 256, Inf),
                             tol = 1e-9, maxit = 500L, floor = 1e-12, min_cells = 5, min_sep = 2) {
    family <- match.arg(family); if (family == "poisson") grid <- Inf
    K <- as.matrix(K); storage.mode(K) <- "double"; n <- nrow(K); J <- ncol(K); D <- as.numeric(depth)
    dens <- function(k, mu, sz) if (is.infinite(sz)) dpois(k, mu, log = TRUE) else dnbinom(k, size = sz, mu = mu, log = TRUE)
    rate_at <- function(k, w, sz) {
        if (is.infinite(sz)) return(max(sum(w * k) / max(sum(w * D), .Machine$double.xmin), floor))
        if (sum(w * k) <= 0) return(floor)
        f <- function(r) sum(w * (k - r * D) / (r * D + sz))
        hi <- max(k / D) * 10 + 1e-6; while (f(hi) > 0) hi <- hi * 10
        max(uniroot(f, c(floor / 10, hi), tol = 1e-14)$root, floor)
    }
    best_one <- function(k, w) { fits <- lapply(grid, function(sz) { r <- rate_at(k, w, sz); list(r = r, s = sz, ll = sum(w * dens(k, r * D, sz))) })
        fits[[which.max(vapply(fits, `[[`, numeric(1), "ll"))]] }
    gam <- 0.05 + 0.90 * (rank(rowSums(K) / pmax(D, 1), ties.method = "average") - 0.5) / n
    pi_ <- mean(gam); ll_old <- -Inf; it <- 0L; conv <- FALSE
    r0 <- r1 <- s0 <- s1 <- numeric(J)
    repeat {
        it <- it + 1L; w0 <- 1 - gam; w1 <- gam
        for (j in seq_len(J)) {
            if (family == "shared_size") {
                fits <- lapply(grid, function(sz) { a <- rate_at(K[, j], w0, sz); b <- rate_at(K[, j], w1, sz)
                    list(a = a, b = b, s = sz, ll = sum(w0 * dens(K[, j], a * D, sz)) + sum(w1 * dens(K[, j], b * D, sz))) })
                f <- fits[[which.max(vapply(fits, `[[`, numeric(1), "ll"))]]; r0[j] <- f$a; r1[j] <- f$b; s0[j] <- s1[j] <- f$s
            } else { f0 <- best_one(K[, j], w0); f1 <- best_one(K[, j], w1); r0[j] <- f0$r; s0[j] <- f0$s; r1[j] <- f1$r; s1[j] <- f1$s }
        }
        l0 <- rowSums(vapply(seq_len(J), function(j) dens(K[, j], r0[j] * D, s0[j]), numeric(n)))
        l1 <- rowSums(vapply(seq_len(J), function(j) dens(K[, j], r1[j] * D, s1[j]), numeric(n)))
        a0 <- log(max(1 - pi_, floor)) + l0; a1 <- log(max(pi_, floor)) + l1
        mx <- pmax(a0, a1); lse <- mx + log(exp(a0 - mx) + exp(a1 - mx))
        gam <- exp(a1 - lse); pi_ <- mean(gam); ll <- sum(lse)
        if (is.finite(ll) && abs(ll - ll_old) < tol * (abs(ll) + 1)) { conv <- TRUE; break }
        if (it >= maxit) break
        ll_old <- ll
    }
    if (r1[1] < r0[1]) { tmp <- r0; r0 <- r1; r1 <- tmp; tmp <- s0; s0 <- s1; s1 <- tmp; gam <- 1 - gam; pi_ <- 1 - pi_ }
    sep <- r1[1] / max(r0[1], floor)
    list(pi = pi_, r0 = r0, r1 = r1, size0 = s0, size1 = s1, gamma = gam, loglik = ll, iterations = it, converged = conv, separation = sep, n = n,
         identified = conv && sum(gam) >= min_cells && sum(1 - gam) >= min_cells && is.finite(sep) && sep > min_sep)
}

# Write a subject's result from its checks, with the session and subject blocks,
# into the subtree this helper copy is installed in, and print the checks.
audit_finish <- function(id, subject_dir, manifest, checks, limitations = character(),
                         subtree = normalizePath(file.path(audit_lib_dir, ".."))) {
    ses <- audit_session()
    audit_write_result(subtree, id, "transformation", ses$evaluator, ses$contract,
                       list(audit_subject_entry(id, subject_dir, manifest)), checks, limitations)
    audit_print_checks(id, checks)
    invisible(checks)
}

audit_read_tsv <- function(subject_dir, rel) {
    read.delim(file.path(subject_dir, rel), check.names = FALSE, stringsAsFactors = FALSE)
}

# A reproducible sample of row and column names for spot checks. The seed goes
# into the check's reproduction_steps.
audit_sample_names <- function(x, n = 50, seed = 9001) {
    set.seed(seed)
    list(rows = sample(rownames(x), min(n, nrow(x))),
         cols = sample(colnames(x), min(n, ncol(x))),
         seed = seed)
}

# The subject a script audits, set once at its top with audit_subject("A20") and
# read by every check built after, so no check hand-writes an id.
audit_subject <- local({
    id <- NULL
    function(new) {
        if (!missing(new)) {
            stopifnot(is.character(new), length(new) == 1, nzchar(new))
            id <<- new
            return(invisible(id))
        }
        id
    }
})

# The contract's catalog for transformation fidelity (audit_contract.md,
# "Catalogs"): one entry per question, `step` once per declared step. A check id
# is T-<subject>-<entry>, and a question the catalog lacks is not a check.
# `source` (contract v0.1.42) is Stage 4, once per chain.
audit_entries <- c("inputs", "step", "shape", "counts", "sample", "population", "summary", "code", "precision", "source")
audit_check_id <- function(entry, step = NULL, subject = audit_subject()) {
    if (is.null(subject)) stop("no subject set: call audit_subject(<ID>) before building a check")
    if (length(entry) != 1 || !entry %in% audit_entries)
        stop("'", entry, "' is not an entry of the transformation fidelity catalog (",
             paste(audit_entries, collapse = ", "), ")")
    if (entry == "step") {
        if (length(step) != 1 || is.na(step) || !is.numeric(step) || step != trunc(step) || step < 1)
            stop("entry 'step' needs the declared step's number, 1 for the first")
        entry <- sprintf("step-%d", as.integer(step))
    } else if (!is.null(step)) stop("only entry 'step' takes a step number")
    sprintf("T-%s-%s", subject, entry)
}

# Build one check in the audit-result shape from its catalog entry (and the step
# number for `step`). expected/observed are coerced to strings so numbers print
# exactly as compared. `method` says how the observation was reached (the
# contract's enum); a same_implementation check cannot be PASS. `cause` (contract
# v0.1.24) says why a check is not PASS: `defect` in the subject, a `declaration`
# the manifest or README lacks, agreement only within a wider tolerance
# (`precision`), or a claim the evidence cannot show (`unmeasurable`).
audit_methods <- c("invariant", "independent_recompute", "direct_calculation",
                   "inspection", "same_implementation", "source_implication")
audit_causes <- c("defect", "declaration", "precision", "unmeasurable")
# NOT_APPLICABLE (Meta-Agent ruling of 2026-10-16): the check has no instance on
# this subject to examine. It is never PASS, never a cause, and absent from every
# rollup; `observed` holds the reason. Build it with audit_not_applicable().
audit_check <- function(entry, status, description, expected, observed, method,
                        evidence = character(), reproduction_steps = character(), cause = NULL,
                        step = NULL) {
    stopifnot(status %in% c("PASS", "WARN", "FAIL", "NOT_RUN", "NOT_APPLICABLE"), method %in% audit_methods,
              is.null(cause) || cause %in% audit_causes)
    if (status == "NOT_APPLICABLE" && (length(observed) != 1 || !nzchar(observed)))
        stop("a NOT_APPLICABLE check states its reason in `observed`")
    if (method == "same_implementation" && status == "PASS") status <- "WARN"
    check <- list(check_id = audit_check_id(entry, step), status = status, method = method,
                  description = description,
                  expected = as.character(expected), observed = as.character(observed),
                  evidence = as.list(evidence), reproduction_steps = as.list(reproduction_steps))
    if (!is.null(cause) && !status %in% c("PASS", "NOT_APPLICABLE")) check$cause <- cause
    check
}

# A catalog entry that cannot fire on this subject: nothing to examine, so no
# status but NOT_APPLICABLE, with the reason (a display-only transform with no
# value in the plotted data; a README and characterization that state no count).
audit_not_applicable <- function(entry, description, reason, step = NULL, evidence = character()) {
    audit_check(entry, "NOT_APPLICABLE", description, "an instance to examine", reason,
                "inspection", evidence = evidence, step = step)
}

# The check statuses the pinned contract's result schema admits.
audit_schema_statuses <- function(schema = "/contract/schemas/audit-result.schema.yaml") {
    if (!file.exists(schema)) return(c("PASS", "WARN", "FAIL", "NOT_RUN"))
    s <- yaml::read_yaml(schema)
    unlist(s$properties$checks$items$properties$status$enum %||% c("PASS", "WARN", "FAIL", "NOT_RUN"))
}

# Under a contract whose schema does not admit NOT_APPLICABLE, a not-applicable
# check leaves `checks` (it is absent from the rollup either way) and is stated
# in `limitations` with its reason, so the result validates and the reader still
# sees what could not fire.
audit_settle_not_applicable <- function(checks, limitations = character(),
                                        statuses = audit_schema_statuses()) {
    if ("NOT_APPLICABLE" %in% statuses) return(list(checks = checks, limitations = limitations))
    na <- vapply(checks, function(ck) identical(ck$status, "NOT_APPLICABLE"), logical(1))
    lim <- vapply(checks[na], function(ck) sprintf("%s not applicable: %s", ck$check_id, ck$observed), character(1))
    list(checks = checks[!na], limitations = c(limitations, lim))
}

# PASS when expected equals observed, FAIL otherwise; convenience for counts.
audit_check_equal <- function(entry, description, expected, observed, method, ...) {
    audit_check(entry, if (identical(as.character(expected), as.character(observed))) "PASS" else "FAIL",
                description, expected, observed, method, ...)
}

# Stage 1 as one check: every declared input (an artifact's `inputs`, a figure's
# `sources`) and every declared output (`output` and each of `outputs`) exist and match
# the recorded SHA-256. `ok` says whether the script may go on to Stage 2; a
# missing file is NOT_RUN, a differing checksum FAIL, as the rule file says.
audit_stage1 <- function(manifest, subject_dir, evidence = "verification/recompute.R") {
    entries <- c(manifest[["inputs"]], manifest[["sources"]])
    # exact names: `$output` would partially match a figure's `outputs`
    outs <- c(if (!is.null(manifest[["output"]])) list(manifest[["output"]]), manifest[["outputs"]])
    lines <- character(); status <- "PASS"
    for (e in c(entries, outs)) {
        path <- audit_resolve(e$path, subject_dir)
        # a differing checksum stops the audit whatever else is missing, so FAIL is never overwritten
        if (!file.exists(path)) { lines <- c(lines, sprintf("%s missing", e$path)); if (status != "FAIL") status <- "NOT_RUN"; next }
        got <- audit_sha256(path)
        if (!identical(got, e$sha256)) {
            lines <- c(lines, sprintf("%s recorded %s observed %s", e$path, e$sha256, got)); status <- "FAIL"
        }
    }
    n_in <- length(entries); n_out <- length(outs)
    check <- audit_check("inputs", status,
        "every declared input and the output exist and match their recorded SHA-256",
        sprintf("%d input(s) and %d output(s) present with the recorded checksums", n_in, n_out),
        if (status == "PASS") sprintf("%d input(s) and %d output(s) match", n_in, n_out) else paste(lines, collapse = "; "),
        "direct_calculation", evidence = evidence,
        reproduction_steps = "sha256sum on each declared path, compared with the manifest",
        cause = if (status == "PASS") NULL else "defect")
    list(check = check, ok = status == "PASS")
}

# Print one line per check, for the job's stdout.log.
audit_print_checks <- function(id, checks) {
    cat(id, ":", audit_overall_status(checks), "\n")
    for (ck in checks) cat(sprintf("  %-20s %-7s %s\n", ck$check_id, ck$status, ck$observed))
}

# Resolve a declared step by what it is, not where it sits in
# `manifest$operation$steps`: its `kind`, and, when more than one step shares
# that kind, a `match` that narrows to exactly one, either a fixed string
# tested against the step's `description` (grepl(..., fixed = TRUE)) or a
# predicate function(step) -> logical. Position moves when a step is inserted
# or removed; identity does not.
#
# Returns list(step = <the declared step>, position = <its current 1-based
# index>), because the contract's `step-<n>` catalog entry is itself
# positional (audit_check(..., step = position) still needs a number) even
# though the step it names is found by identity.
audit_find_step <- function(manifest, kind, match = NULL) {
    # An artifact's steps are operation$steps; a figure's are its filters then its
    # transforms, the order the catalog numbers step-<n> by.
    steps <- manifest$operation$steps %||% c(manifest$filters, manifest$transforms)
    if (length(steps) == 0) stop("manifest has no operation$steps, filters or transforms to find a '", kind, "' step in")
    idx <- which(vapply(steps, function(s) identical(s$kind, kind), logical(1)))
    if (!is.null(match)) {
        keep <- if (is.function(match)) {
            vapply(steps[idx], function(s) isTRUE(match(s)), logical(1))
        } else {
            vapply(steps[idx], function(s) isTRUE(grepl(match, s$description, fixed = TRUE)), logical(1))
        }
        idx <- idx[keep]
    }
    if (length(idx) != 1)
        stop(sprintf("expected exactly one declared step of kind '%s'%s, found %d",
                      kind, if (is.null(match)) "" else sprintf(" matching %s", if (is.character(match)) shQuote(match) else "the predicate"),
                      length(idx)))
    list(step = steps[[idx]], position = idx)
}

## ---- one check per declared step kind ------------------------------------------
#
# These implement the routes in the contract's table "Declared steps and independent
# checks" (audit_contract.md). Each takes the declared axis and parameters and
# returns a check built with audit_check(); the caller adds evidence paths and the
# reproduction steps that name its seed and tolerance. None of them calls the
# package the manifest lists; they measure the output directly.
#
# `axis` is "rows" or "cols": the unit the step acts on or within. Map the
# manifest's wording to it: "per gene across cells" on a genes x cells matrix is
# "rows" (one unit per row, statistic across its columns); "per cell" is "cols".

audit_axis <- function(axis) match.arg(axis, c("rows", "cols"))

# Sums, means and sds along one axis of a dense or sparse matrix, with the sd
# convention the manifest declares ("sample" for n - 1, "population" for n).
audit_axis_sums <- function(x, axis) if (audit_axis(axis) == "rows") rowSums(x) else colSums(x)
audit_axis_means <- function(x, axis) if (audit_axis(axis) == "rows") rowMeans(x) else colMeans(x)
audit_axis_sds <- function(x, axis, sd = c("sample", "population")) {
    sd <- match.arg(sd)
    n <- if (audit_axis(axis) == "rows") ncol(x) else nrow(x)
    m <- audit_axis_means(x, axis)
    # one pass; rounding can leave a constant unit's sum of squares just below 0,
    # which would give NaN rather than sd 0
    ss <- pmax(audit_axis_sums(x * x, axis) - n * m * m, 0)
    sqrt(ss / (if (sd == "sample") n - 1 else n))
}

# Ranks along the axis for a reproducible sample of units, as a matrix one row per
# unit, so two objects can be compared unit by unit.
audit_axis_ranks <- function(x, axis, units) {
    sel <- if (audit_axis(axis) == "rows") as.matrix(x[units, , drop = FALSE]) else t(as.matrix(x[, units, drop = FALSE]))
    t(apply(sel, 1, rank, ties.method = "average"))
}

# standardize: along the axis, mean 0 and sd 1 within tolerance; ranks along the
# axis unchanged from the input on a sample of units.
audit_step_standardize <- function(step, output, axis, sd = "sample", input = NULL,
                                   tol = 1e-6, n_units = 50, seed = 9001) {
    m <- audit_axis_means(output, axis); s <- audit_axis_sds(output, axis, sd)
    bad_mean <- sum(abs(m) > tol, na.rm = TRUE); bad_sd <- sum(abs(s - 1) > tol, na.rm = TRUE)
    # a unit whose mean or sd is NaN/Inf (a zero-variance unit scaled to NaN) meets
    # neither invariant; na.rm would otherwise drop it from both counts unseen
    nonfinite <- sum(!is.finite(m) | !is.finite(s))
    observed <- sprintf("max |mean| %.3g, max |sd - 1| %.3g; %d units off in mean, %d in sd",
                        max(abs(m), na.rm = TRUE), max(abs(s - 1), na.rm = TRUE), bad_mean, bad_sd)
    if (nonfinite > 0) observed <- sprintf("%s; %d units with a non-finite mean or sd", observed, nonfinite)
    status <- if (bad_mean + bad_sd + nonfinite == 0) "PASS" else "FAIL"
    if (!is.null(input)) {
        set.seed(seed)
        names_along <- if (audit_axis(axis) == "rows") rownames(output) else colnames(output)
        units <- sample(names_along, min(n_units, length(names_along)))
        moved <- sum(rowSums(audit_axis_ranks(output, axis, units) != audit_axis_ranks(input, axis, units)) > 0)
        observed <- sprintf("%s; %d of %d sampled units change rank order", observed, moved, length(units))
        if (moved > 0) status <- "FAIL"
    }
    audit_check("step", status,
                sprintf("standardize step: mean 0 and sd 1 (%s) along %s, ranks preserved", sd, axis),
                sprintf("every unit |mean| <= %g and |sd - 1| <= %g; 0 units change rank order", tol, tol),
                observed, "invariant",
                reproduction_steps = sprintf("units sampled with seed %d, tolerance %g", seed, tol), step = step)
}

# log: invert it. base^output - pseudocount must equal the input on sampled entries.
audit_step_log <- function(step, input, output, base, pseudocount, tol = 1e-6,
                           n = 50, seed = 9001) {
    set.seed(seed)
    r <- sample(rownames(output), min(n, nrow(output))); c <- sample(colnames(output), min(n, ncol(output)))
    back <- base^as.matrix(output[r, c, drop = FALSE]) - pseudocount
    diff <- abs(back - as.matrix(input[r, c, drop = FALSE]))
    bad <- sum(diff > tol)
    audit_check("step", if (bad == 0) "PASS" else "FAIL",
                sprintf("log step: base %s, pseudocount %s, inverted on sampled entries", format(base), format(pseudocount)),
                sprintf("0 of %d entries differ from the input by more than %g", length(diff), tol),
                sprintf("%d of %d entries differ; max difference %.3g", bad, length(diff), max(diff)),
                "invariant",
                reproduction_steps = sprintf("%d rows and %d columns sampled with seed %d, tolerance %g", length(r), length(c), seed, tol), step = step)
}

# normalize: within each unit the output-to-input ratio is constant, and equals
# 1 / size_factor when size factors are declared (a count divided by its factor),
# or the unit totals equal `target` when a target is declared.
audit_step_normalize <- function(step, input, output, axis, size_factors = NULL,
                                 target = NULL, rel_tol = 1e-6, n_units = 50, seed = 9001) {
    axis <- audit_axis(axis)
    set.seed(seed)
    names_along <- if (axis == "rows") rownames(output) else colnames(output)
    units <- sample(names_along, min(n_units, length(names_along)))
    take <- function(x, u) as.numeric(if (axis == "rows") x[u, ] else x[, u])
    spread <- ratio <- numeric(length(units)); names(spread) <- names(ratio) <- units
    zero_moved <- 0
    for (u in units) {
        a <- take(input, u); b <- take(output, u); nz <- a != 0
        # a division leaves every zero at zero; a ratio taken over the nonzero
        # entries alone would not see a pseudocount or an offset added to them
        zero_moved <- zero_moved + sum(b[!nz] != 0)
        q <- b[nz] / a[nz]
        ratio[u] <- if (length(q)) median(q) else NA_real_
        spread[u] <- if (length(q) > 1) diff(range(q)) / abs(median(q)) else 0
    }
    empty <- sum(is.na(ratio))
    bad <- sum(spread > rel_tol) + (zero_moved > 0); observed <- sprintf("ratio spread within a unit: max %.3g, %d units above tolerance", max(spread), sum(spread > rel_tol))
    if (zero_moved > 0) observed <- sprintf("%s; %d entries zero in the input and nonzero in the output", observed, zero_moved)
    if (empty > 0) observed <- sprintf("%s; %d sampled units all zero in the input (no ratio)", observed, empty)
    if (!is.null(size_factors)) {
        off <- abs(ratio * size_factors[units] - 1)
        bad <- bad + sum(off > rel_tol, na.rm = TRUE)
        observed <- sprintf("%s; max |ratio * size_factor - 1| %.3g", observed, max(off, na.rm = TRUE))
    }
    if (!is.null(target)) {
        tot <- audit_axis_sums(output, axis)[units]
        off <- abs(tot / target - 1)
        bad <- bad + sum(off > rel_tol)
        observed <- sprintf("%s; unit totals: max |total / target - 1| %.3g", observed, max(off))
    }
    audit_check("step", if (bad == 0) "PASS" else "FAIL",
                sprintf("normalize step: constant output/input ratio within each %s unit%s%s", axis,
                        if (is.null(size_factors)) "" else ", equal to 1 / size factor",
                        if (is.null(target)) "" else sprintf(", totals equal %s", format(target))),
                sprintf("every sampled unit within relative tolerance %g", rel_tol), observed, "invariant",
                reproduction_steps = sprintf("%d units sampled with seed %d, relative tolerance %g", length(units), seed, rel_tol), step = step)
}

# filter: output identities are a subset of the input's, and equal the set the
# rule keeps when re-evaluated on the input (`keep`, a logical over input_ids).
audit_step_filter <- function(step, input_ids, output_ids, keep = NULL, what = "cells") {
    extra <- setdiff(output_ids, input_ids)
    observed <- sprintf("%d of %d %s kept; %d output %s not in the input", length(output_ids), length(input_ids), what, length(extra), what)
    status <- if (length(extra) == 0) "PASS" else "FAIL"
    # set comparisons ignore a repeated id, so a filter that duplicated a unit
    # (a join, a rbind) would otherwise pass
    dup <- sum(duplicated(output_ids))
    if (dup > 0) { observed <- sprintf("%s; %d repeated output %s", observed, dup, what); status <- "FAIL" }
    expected <- sprintf("every output %s is an input %s", what, what)
    if (!is.null(keep)) {
        stopifnot(length(keep) == length(input_ids))
        # NA drops the unit, as subset() and dplyr::filter() do; x[NA] would
        # instead yield an NA id and a spurious "absent" count
        n_na <- sum(is.na(keep)); keep <- keep %in% TRUE
        if (n_na > 0) observed <- sprintf("%s; the rule is NA for %d input %s, counted as dropped", observed, n_na, what)
        expect_ids <- input_ids[keep]
        missing <- setdiff(expect_ids, output_ids); surplus <- setdiff(output_ids, expect_ids)
        expected <- sprintf("%s; the rule keeps %d %s and the output holds exactly those", expected, length(expect_ids), what)
        observed <- sprintf("%s; rule re-evaluated on the input keeps %d; %d kept by the rule are absent, %d in the output fail the rule",
                            observed, length(expect_ids), length(missing), length(surplus))
        if (length(missing) + length(surplus) > 0) status <- "FAIL"
    }
    audit_check("step", status, sprintf("filter step on %s: subset of the input, and the re-evaluated rule", what),
                expected, observed, if (is.null(keep)) "invariant" else "independent_recompute", step = step)
}

# downsample: every kept unit meets the target, and every entry is at most its
# input entry. Units are matched by name, so a filter that preceded the thinning
# is checked separately by audit_step_filter.
audit_step_downsample <- function(step, input, output, axis, target, tol = 0) {
    axis <- audit_axis(axis)
    tot <- audit_axis_sums(output, axis)
    off_target <- sum(abs(tot - target) > tol)
    inp <- input[rownames(output), colnames(output)]
    over <- sum(output > inp)
    audit_check("step", if (off_target + over == 0) "PASS" else "FAIL",
                sprintf("downsample step: every %s unit totals %s and no entry exceeds its input", axis, format(target)),
                sprintf("0 units off target (tolerance %g), 0 entries above the input", tol),
                sprintf("%d of %d units off target; %d of %s entries above the input", off_target, length(tot), over, format(length(output))),
                "invariant", step = step)
}

# scale: output within the declared range, and ranks along the axis preserved.
audit_step_scale <- function(step, output, axis, range, input = NULL, tol = 1e-9,
                             n_units = 50, seed = 9001) {
    lo <- min(output); hi <- max(output)
    bad <- (lo < range[1] - tol) + (hi > range[2] + tol)
    observed <- sprintf("min %.4g, max %.4g", lo, hi)
    if (!is.null(input)) {
        set.seed(seed)
        names_along <- if (audit_axis(axis) == "rows") rownames(output) else colnames(output)
        units <- sample(names_along, min(n_units, length(names_along)))
        moved <- sum(rowSums(audit_axis_ranks(output, axis, units) != audit_axis_ranks(input, axis, units)) > 0)
        observed <- sprintf("%s; %d of %d sampled units change rank order", observed, moved, length(units))
        bad <- bad + moved
    }
    audit_check("step", if (bad == 0) "PASS" else "FAIL",
                sprintf("scale step: within [%s, %s] along %s, ranks preserved", format(range[1]), format(range[2]), axis),
                sprintf("all values within the range (tolerance %g); 0 units change rank order", tol), observed, "invariant",
                reproduction_steps = sprintf("units sampled with seed %d", seed), step = step)
}

# aggregate: recompute the statistic for sampled groups directly from the input.
# `groups` maps each input unit to its group; `statistic` is the declared function
# (sum, mean, ...) applied along the axis within a group; `output` has one unit
# per group named by the group.
audit_step_aggregate <- function(step, input, output, axis, groups, statistic = sum,
                                 rel_tol = 1e-6, n_groups = 50, seed = 9001) {
    axis <- audit_axis(axis)
    # the sample below checks values; the output must also hold every group once
    # and nothing else, which a sample of groups cannot show
    out_groups <- if (axis == "cols") colnames(output) else rownames(output)
    absent_g <- setdiff(unique(groups), out_groups); extra_g <- setdiff(out_groups, unique(groups))
    set_bad <- length(absent_g) + length(extra_g) + sum(duplicated(out_groups))
    set.seed(seed)
    ids <- intersect(sample(unique(groups), min(n_groups, length(unique(groups)))), out_groups)
    worst <- 0; bad <- 0
    for (g in ids) {
        members <- names(groups)[groups == g]
        got <- if (axis == "cols") apply(as.matrix(input[, members, drop = FALSE]), 1, statistic) else apply(as.matrix(input[members, , drop = FALSE]), 2, statistic)
        have <- as.numeric(if (axis == "cols") output[, g] else output[g, ])
        off <- abs(got - have) / pmax(abs(got), 1e-12)
        worst <- max(worst, max(off)); bad <- bad + any(off > rel_tol)
    }
    observed <- sprintf("%d of %d groups differ; max relative difference %.3g", bad, length(ids), worst)
    if (set_bad > 0) observed <- sprintf("%s; output groups: %d absent, %d not in the input, %d repeated",
                                         observed, length(absent_g), length(extra_g), sum(duplicated(out_groups)))
    audit_check("step", if (bad + set_bad == 0) "PASS" else "FAIL",
                sprintf("aggregate step: statistic recomputed from the input for %d groups", length(ids)),
                sprintf("every sampled group within relative tolerance %g", rel_tol),
                observed,
                "direct_calculation",
                reproduction_steps = sprintf("%d groups sampled with seed %d, relative tolerance %g", length(ids), seed, rel_tol), step = step)
}

# classify: re-apply the declared rule to the input for sampled units and compare
# the labels. `rule` takes the input scores of the sampled units and returns
# labels; `labels` are the artifact's labels named by unit.
audit_step_classify <- function(step, scores, labels, rule, n = 200, seed = 9001) {
    set.seed(seed)
    units <- sample(names(labels), min(n, length(labels)))
    got <- as.character(rule(scores[units])); have <- as.character(labels[units])
    # NA on one side only is a difference; `!=` would return NA and stop the check
    bad <- sum(xor(is.na(got), is.na(have)) | (!is.na(got) & !is.na(have) & got != have))
    audit_check("step", if (bad == 0) "PASS" else "FAIL",
                "classify step: declared rule re-applied to sampled units",
                sprintf("0 of %d labels differ", length(units)), sprintf("%d of %d labels differ", bad, length(units)),
                "independent_recompute", reproduction_steps = sprintf("%d units sampled with seed %d", length(units), seed), step = step)
}

# k nearest neighbours of each of `query_idx` (row indices into `x`) among every
# row of `x`, by Euclidean distance, base R only (no package the analysis uses).
# `x` is units x dimensions, dense (a PCA or embedding score matrix). Returns a
# list of length(query_idx) of integer row-index vectors, the query's own row
# excluded.
audit_knn <- function(x, query_idx, k) {
    x <- as.matrix(x)
    lapply(query_idx, function(i) {
        d <- rowSums(sweep(x, 2, x[i, ], "-")^2)
        d[i] <- Inf
        order(d)[seq_len(k)]
    })
}

# embed (contract v0.1.42): does the embedding preserve the input space's
# neighbourhoods? For a sample of units, the k nearest neighbours in
# `input_space` and in `embedding` (both units x dimensions, dense, rows named
# by unit) are compared; `overlap` is |intersection| / k, and the check is the
# median over the sample against the step's own declared `bound` (its
# `nondeterminism$bound`, read by the caller). Coordinates are not compared and
# the embedding method is never rerun (TRA-S208): this is the invariant the
# contract's `embed` row names, not equality with a rerun.
audit_step_embed <- function(step, input_space, embedding, k, bound, n = 500, seed = 9001) {
    units <- intersect(rownames(input_space), rownames(embedding))
    input_space <- input_space[units, , drop = FALSE]; embedding <- embedding[units, , drop = FALSE]
    set.seed(seed)
    idx <- sample(seq_along(units), min(n, length(units)))
    nn_in <- audit_knn(input_space, idx, k); nn_out <- audit_knn(embedding, idx, k)
    overlap <- mapply(function(a, b) length(intersect(a, b)) / k, nn_in, nn_out)
    med <- median(overlap)
    audit_check("step", if (med >= bound) "PASS" else "FAIL",
        sprintf("embed step: for a sample of units, the overlap between the k = %d nearest neighbours in the input space and in the embedding meets the declared bound", k),
        sprintf("median overlap >= %.3f (declared bound)", bound),
        sprintf("median %.3f, mean %.3f, 5th pct %.3f over %d sampled units", med, mean(overlap), quantile(overlap, 0.05, names = FALSE), length(idx)),
        "independent_recompute", step = step,
        reproduction_steps = sprintf("%d units sampled with seed %d; k = %d nearest neighbours by Euclidean distance in each space, base R; overlap = |intersection| / k, median taken over the sample.", length(idx), seed, k))
}

# cluster (contract v0.1.42): does a unit sit with its neighbours from the input
# space? For a sample of units, `labels` (named by unit) is compared with the
# plurality label among the unit's k nearest neighbours in `input_space` (units
# x dimensions, dense, rows named by unit). Labels themselves are not compared
# and the clustering method is never rerun (TRA-S208). When the step declares no
# numeric bound for this fraction, the check is `WARN`, `cause: declaration`
# (TRA-S206): a coherent partition of a k-nearest-neighbour graph is expected to
# put nearly every unit with its neighbourhood's majority, but the manifest
# states no threshold for how nearly.
audit_step_cluster <- function(step, input_space, labels, k, n = 500, seed = 9001, bound = NULL) {
    units <- intersect(rownames(input_space), names(labels))
    input_space <- input_space[units, , drop = FALSE]; labels <- labels[units]
    set.seed(seed)
    idx <- sample(seq_along(units), min(n, length(units)))
    nn <- audit_knn(input_space, idx, k)
    agrees <- vapply(seq_along(idx), function(j) {
        tab <- table(as.character(labels[nn[[j]]]))
        # a tie for the plurality counts as agreement when the unit's label is one
        # of the tied labels; taking the first after sort() picked one by name
        as.character(labels[idx[j]]) %in% names(tab)[tab == max(tab)]
    }, logical(1))
    frac <- mean(agrees)
    repro <- sprintf("%d units sampled with seed %d; k = %d nearest neighbours by Euclidean distance in the input space, base R; a unit agrees when its own label is the plurality label among its neighbours.", length(idx), seed, k)
    if (is.null(bound)) {
        audit_check("step", "WARN",
            sprintf("cluster step: for a sample of units, its label is the plurality label of its k = %d nearest neighbours in the input space", k),
            "no numeric bound declared for this fraction",
            sprintf("%.3f of %d sampled units agree with their neighbourhood's plurality label", frac, length(idx)),
            "invariant", step = step, cause = "declaration", reproduction_steps = repro)
    } else {
        audit_check("step", if (frac >= bound) "PASS" else "FAIL",
            sprintf("cluster step: for a sample of units, its label is the plurality label of its k = %d nearest neighbours in the input space, at the declared bound", k),
            sprintf("fraction agreeing >= %.3f (declared bound)", bound),
            sprintf("%.3f of %d sampled units agree with their neighbourhood's plurality label", frac, length(idx)),
            "independent_recompute", step = step, reproduction_steps = repro)
    }
}

# model, when the fitted quantity selects features: the contract's `model` row
# asks the analysis to store the fitted table as a characterization sidecar (per
# feature: the observed quantity, the fitted trend, the score that selects) and the
# verifier to check the observed quantity by direct calculation and the selection
# rule re-applied to the sidecar. Both parts go into the one `step-<n>` check the
# catalog gives the step, the direct calculation first, each with its own
# reproduction step; the check is PASS only when both hold. The trend itself is
# not refitted, which the caller states in `limitations`.
#
# `sidecar` is the table, `feature` its feature-id column, `input` the matrix the
# model was fitted to (features x units, rows named by feature). `observed` is a
# named list of functions, one per observed column, each computing that column
# per feature from an input matrix (default: the sample variance across units, as
# column `total`). With `block` (a factor over the units) each function is applied
# within every level and compared to the `paste0(column, "_", level)` columns, and
# the unblocked column to `combine` over the levels (default the unweighted mean,
# scran's equiweight). When `score` and `trend` are named, score = score_of - trend
# is required as an identity of the table (`score_of` defaults to the first
# observed column). `rule` takes the sidecar and returns the selected feature ids
# in selection order; `selected` is the list the artifact stores; `flag` an
# optional logical column that must mark the same set.
audit_step_model_selection <- function(step, sidecar, feature = "feature_id", input,
                                       observed = list(total = function(x) audit_axis_sds(x, "rows")^2),
                                       block = NULL, combine = rowMeans,
                                       score = NULL, trend = NULL, score_of = names(observed)[1],
                                       rule, selected, flag = NULL, tol = 1e-6) {
    stopifnot(is.list(observed), !is.null(names(observed)),
              feature %in% names(sidecar), is.function(rule))
    ids <- as.character(sidecar[[feature]])
    absent <- setdiff(ids, rownames(input))
    present <- intersect(ids, rownames(input))
    x <- input[present, , drop = FALSE]
    diffs <- c(); missing_cols <- character()
    compare <- function(column, got) {
        if (!column %in% names(sidecar)) { missing_cols <<- c(missing_cols, column); return(invisible()) }
        have <- as.numeric(sidecar[[column]])[match(present, ids)]
        d <- abs(got - have)
        # NA on either side is a disagreement, not a value to drop or a stop
        diffs[column] <<- if (length(d) && any(is.na(d))) Inf else max(d)
    }
    if (is.null(block)) {
        for (column in names(observed)) compare(column, as.numeric(observed[[column]](x)))
    } else {
        stopifnot(length(block) == ncol(input))
        lvl <- if (is.factor(block)) levels(block) else sort(unique(as.character(block)))
        for (column in names(observed)) {
            per <- sapply(lvl, function(l) as.numeric(observed[[column]](x[, as.character(block) == l, drop = FALSE])))
            for (l in lvl) compare(paste0(column, "_", l), per[, l])
            compare(column, as.numeric(combine(per)))
        }
    }
    if (!is.null(score) && !is.null(trend)) {
        if (all(c(score, trend, score_of) %in% names(sidecar))) {
            diffs[paste0(score, " = ", score_of, " - ", trend)] <-
                max(abs(as.numeric(sidecar[[score_of]]) - as.numeric(sidecar[[trend]]) - as.numeric(sidecar[[score]])))
        } else missing_cols <- c(missing_cols, setdiff(c(score, trend, score_of), names(sidecar)))
    }
    worst <- if (length(diffs)) max(diffs) else NA_real_
    ok <- length(absent) == 0 && length(missing_cols) == 0 && length(diffs) > 0 && worst < tol
    blocked <- if (is.null(block)) "" else sprintf(", within %d levels of the block and combined", length(unique(as.character(block))))
    direct_observed <- sprintf("%d of %d features absent from the input; %d column(s) missing%s; max |difference| %s",
                               length(absent), length(ids), length(missing_cols),
                               if (length(missing_cols)) paste0(" (", paste(missing_cols, collapse = ", "), ")") else "",
                               if (length(diffs)) paste(sprintf("%s %.3g", names(diffs), diffs), collapse = ", ") else "none computed")
    got <- as.character(rule(sidecar)); selected <- as.character(selected)
    common <- length(intersect(got, selected)); same_order <- identical(got, selected)
    flag_ok <- TRUE; flag_text <- ""
    if (!is.null(flag)) {
        flagged <- ids[as.logical(sidecar[[flag]]) %in% TRUE]
        flag_ok <- setequal(flagged, selected)
        flag_text <- sprintf("; %s marks %d, the same set: %s", flag, length(flagged), flag_ok)
    }
    boundary <- ""
    if (!is.null(score) && score %in% names(sidecar)) {
        sc <- as.numeric(sidecar[[score]]); inside <- ids %in% selected
        boundary <- sprintf("; %s: min among selected %.4g, max among unselected %.4g", score, min(sc[inside]), max(sc[!inside]))
    }
    selected_ok <- same_order && common == length(selected) && flag_ok
    audit_check("step", if (ok && selected_ok) "PASS" else "FAIL",
        sprintf("model step (selecting): observed quantity in the sidecar recomputed from the input for %d features%s; selection rule re-applied to the sidecar, %d features selected",
                length(ids), blocked, length(selected)),
        sprintf("every feature in the input; every observed column within absolute tolerance %g; %d of %d selected features reproduced in the same order%s",
                tol, length(selected), length(selected), if (is.null(flag)) "" else sprintf("; %s marks the same set", flag)),
        sprintf("%s; selection: %d of %d reproduced; rule returns %d; identical order: %s%s%s",
                direct_observed, common, length(selected), length(got), same_order, flag_text, boundary),
        "direct_calculation",
        reproduction_steps = c(sprintf("observed columns %s recomputed per feature from the input%s; absolute tolerance %g",
                                       paste(names(observed), collapse = ", "),
                                       if (is.null(block)) "" else " within each block level, combined over levels", tol),
                               "the declared rule applied to the sidecar table; compared with the stored list by identity and order"),
        step = step)
}

# A stochastic step's individual draws are not reproduced (CLAUDE.md, Stage 2: a doublet
# caller, batch correction, a UMAP, a seeded random sample). But every declared summary of
# the stored draws -- a percentile, a mean, a count, a range, in the manifest, README or
# characterization -- is a deterministic function of the stored table, not of the draws'
# provenance, so it is recomputed from the table and compared with the declared value
# (D-67); a row-count, positivity or pool-size invariant that genuinely depends on the
# draws stays a separate check beside this one.
#
# `draws` is the stored table, `column` its numeric column. `declared` is a named numeric
# vector, one entry per declared summary, named as the declaration gives it: a name ending
# in "%" defaults to `quantile(x, N/100, type = 7)`, "mean" to `mean(x)`, "n" to
# `length(x)`, "min"/"max" to `min(x)`/`max(x)`; another name needs its function given in
# `fn` (a named list). `precision` is the largest difference the declaration's own rounding
# allows -- one number reused for every summary, or a vector named like `declared` -- and
# also sets how many decimals `observed` prints each value to.
audit_recompute_summaries <- function(draws, column, declared, fn = list(), precision = 0.005) {
    stopifnot(!is.null(names(declared)), length(declared) > 0, all(nzchar(names(declared))))
    x <- as.numeric(draws[[column]])
    stat_fn <- function(name) {
        if (!is.null(fn[[name]])) return(fn[[name]])
        if (grepl("%$", name)) {
            p <- as.numeric(sub("%$", "", name)) / 100
            return(function(v) as.numeric(quantile(v, p, names = FALSE, type = 7)))
        }
        f <- switch(name, mean = mean, n = length, min = min, max = max, NULL)
        if (is.null(f)) stop("no function for declared summary '", name, "'; pass fn")
        f
    }
    tol <- precision
    if (length(tol) == 1) tol <- setNames(rep(tol, length(declared)), names(declared))
    tol <- tol[names(declared)]
    computed <- vapply(names(declared), function(n) stat_fn(n)(x), numeric(1))
    want <- as.numeric(declared)
    diff <- abs(computed - want)
    bad <- diff > tol
    digits <- function(t) max(0, round(-log10(t)))
    fmt <- function(v, t) sprintf(paste0("%.", digits(t), "f"), v)
    observed <- paste(sprintf("%s: recomputed %s, declared %s%s", names(declared),
                              mapply(fmt, computed, tol), mapply(fmt, want, tol),
                              ifelse(bad, " (beyond precision)", "")),
                      collapse = "; ")
    list(status = if (any(bad)) "FAIL" else "PASS",
         description = sprintf("declared summaries of the stored draws (%s) recomputed from the table", column),
         expected = sprintf("every declared summary within precision %s of the value recomputed from the stored draws",
                            paste(sprintf("%s +/- %g", names(tol), tol), collapse = ", ")),
         observed = observed, computed = computed, bad = sum(bad))
}

## ---- A declared storage precision -------------------------------------------------
#
# A step that says a column is "stored rounded to d decimals" (or to d significant
# digits, or "not rounded") makes a claim the stored table shows by itself: a value
# rounded to d decimals equals itself rounded again to d, and a column of many
# distinct values rounded to d (not to fewer) uses the d-th decimal somewhere.
# `specs` is a named list, one entry per stored column, named as the check reports
# it ("curves$pct_detected"), each list(x = <stored values>) with one of
# `decimals = d`, `signif = d` or `unrounded = TRUE`. Coarser rounding is judged
# only on a column with at least `min_distinct` distinct values, where a d-th digit
# of 0 in every value is not chance; "not rounded" fails when no value holds more
# than 7 significant digits among at least 3 distinct non-zero values. Returns
# list(ok, expected, observed, table) for the declaring step's own check to fold in
# with audit_with_precision().
audit_stored_precision <- function(specs, min_distinct = 10) {
    stopifnot(is.list(specs), length(specs) > 0, !is.null(names(specs)), all(nzchar(names(specs))))
    rows <- lapply(names(specs), function(nm) {
        s <- specs[[nm]]; x <- as.numeric(s$x); x <- x[is.finite(x)]
        n <- length(x); nd <- length(unique(x))
        if (!is.null(s$decimals)) {
            d <- s$decimals; tol <- 10^-(d + 9) + 1e-12 * abs(x)
            off <- sum(abs(x - round(x, d)) > tol)
            last <- sum(abs(x - round(x, d - 1)) > tol)
            coarse <- nd >= min_distinct && last == 0
            decl <- sprintf("%d decimal(s)", d)
            obs <- sprintf("%d of %d off %d decimal(s), %d use the %d-th", off, n, d, last, d)
        } else if (!is.null(s$signif)) {
            d <- s$signif; tol <- 10^-(d + 3) * abs(x) + 1e-300
            off <- sum(abs(x - signif(x, d)) > tol)
            last <- sum(abs(x - signif(x, d - 1)) > tol)
            coarse <- nd >= min_distinct && last == 0
            decl <- sprintf("%d significant digit(s)", d)
            obs <- sprintf("%d of %d off %d significant digit(s), %d use the %d-th", off, n, d, last, d)
        } else if (isTRUE(s$unrounded)) {
            nz <- x[x != 0]; finer <- sum(abs(nz - signif(nz, 7)) > 1e-12 * abs(nz))
            off <- 0; coarse <- length(unique(nz)) >= 3 && finer == 0
            decl <- "not rounded"
            obs <- sprintf("%d of %d non-zero values hold more than 7 significant digits", finer, length(nz))
        } else stop("spec '", nm, "' needs decimals, signif or unrounded = TRUE")
        data.frame(column = nm, declared = decl, values = n, distinct = nd, observed = obs,
                   ok = off == 0 && !coarse, stringsAsFactors = FALSE)
    })
    tab <- do.call(rbind, rows)
    list(ok = all(tab$ok), table = tab,
         expected = paste(sprintf("%s stored to %s", tab$column, tab$declared), collapse = "; "),
         observed = paste(sprintf("%s: %s%s", tab$column, tab$observed, ifelse(tab$ok, "", " (not as declared)")),
                          collapse = "; "))
}

# Fold a declared storage precision into the declaring step's own check: the
# precision becomes part of what the check expected and observed, and a column
# stored at another precision than declared turns a PASS into FAIL with cause
# `declaration` (the values the step computed are the ones checked above; what the
# step says about how they were stored is wrong).
audit_with_precision <- function(check, prec) {
    check$description <- paste0(check$description, "; the precision each stored column is declared at, tested on the stored values")
    check$expected <- paste0(check$expected, "; declared storage precision: ", prec$expected)
    check$observed <- paste0(check$observed, "; storage precision: ", prec$observed)
    check$reproduction_steps <- as.list(c(unlist(check$reproduction_steps),
        "Storage precision: a column declared to d decimals (or significant digits) must equal itself rounded to d, within 1e-(d+9) plus 1e-12 relative; with at least 10 distinct values it must also use the d-th digit somewhere; a column declared not rounded must hold more than 7 significant digits in some value."))
    if (!prec$ok && check$status == "PASS") { check$status <- "FAIL"; check$cause <- "declaration" }
    check
}

# The catalog's `precision` check (contract 0.1.57): every rounding or
# significant-figure precision at which an output column or a characterization
# table is stored is declared, by a step or by the README. An undeclared one is
# WARN with cause `declaration`; it had been filed under `code`, where nobody
# looking for a precision finding would search, so a reading lists a rounding here
# and not among the code check's operations. `roundings` is a list of
# list(target = "<file>$<column>", precision = "4 decimals", declared = TRUE/FALSE,
# lines = "a-b", where = <the step or README text that declares it, if any>), one
# per rounding the reading found, each citing its script lines like a code
# operation. No rounding at all is NOT_APPLICABLE. A stored column measured at
# another precision than declared is the declaring step's FAIL
# (audit_with_precision), not this check's.
audit_precision_check <- function(script, roundings, evidence = script, reproduction_steps = character(),
                                  check_script = "verification/stage3.R") {
    evidence <- unique(c(evidence, check_script))
    desc <- sprintf("every rounding or significant-figure precision at which %s stores an output column or a characterization table is declared by a step or the README", script)
    if (!length(roundings))
        return(audit_not_applicable("precision", desc, sprintf("the reading of %s found no rounding of a stored column", script), evidence = evidence))
    src <- if (length(script) == 1 && file.exists(script)) readLines(script, warn = FALSE) else NULL
    txt <- vapply(roundings, function(r) {
        stopifnot(is.character(r$target), length(r$target) == 1, is.character(r$precision), length(r$precision) == 1,
                  is.logical(r$declared), length(r$declared) == 1)
        l <- audit_code_lines(list(lines = r$lines, description = r$target))
        if (!is.null(src) && l[2] > length(src))
            stop(sprintf("rounding cites lines %d-%d, past the %d lines of %s: %s", l[1], l[2], length(src), script, r$target))
        at <- if (l[1] == l[2]) sprintf("line %d", l[1]) else sprintf("lines %d-%d", l[1], l[2])
        sprintf("%s stored to %s [%s; %s]", r$target, r$precision, at,
                if (r$declared) sprintf("declared: %s", r$where %||% "") else "declared by no step or README statement")
    }, character(1))
    undeclared <- !vapply(roundings, function(r) r$declared, logical(1))
    audit_check("precision", if (any(undeclared)) "WARN" else "PASS", desc,
        sprintf("%d rounding(s) found; every one declared", length(roundings)),
        paste(c(sprintf("%d of %d rounding(s) declared by no step or README statement", sum(undeclared), length(roundings)), txt), collapse = "; "),
        "inspection", evidence = evidence, reproduction_steps = reproduction_steps,
        cause = if (any(undeclared)) "declaration")
}

## ---- repertoire diversity --------------------------------------------------------
#
# The diversity measures of one clone-count vector, written from their definitions
# (no vegan, no binfotron), for the `score` check of a diversity step. Zero counts
# are dropped first. Shannon entropy -sum(p ln p); evenness H / ln(S), NA below two
# clonotypes; inverse Simpson 1 / sum(p^2); Chao1 bias-corrected, S + f1 (f1 - 1) /
# (2 (f2 + 1)); dXX 1 - k / S, k the fewest largest clonotypes whose summed count
# reaches the fraction XX of the total; `counts` the abundance:clonotypes histogram
# "1:67;2:16;3:1" in increasing abundance.
audit_diversity <- function(x, dxx = c(0.25, 0.5, 0.75)) {
    x <- as.numeric(x); x <- x[x > 0]
    n <- sum(x); S <- length(x); p <- x / n
    H <- if (S) -sum(p * log(p)) else NA_real_
    f1 <- sum(x == 1); f2 <- sum(x == 2)
    cs <- cumsum(sort(x, decreasing = TRUE))
    d <- vapply(dxx, function(f) 1 - which(cs >= f * n * (1 - 1e-12))[1] / S, numeric(1))
    names(d) <- sprintf("d%02d", round(100 * dxx))
    tb <- table(x)
    c(list(abundance = n, richness = S, shannon = H, evenness = if (S >= 2) H / log(S) else NA_real_,
           inv_simpson = 1 / sum(p^2), chao1 = S + f1 * (f1 - 1) / (2 * (f2 + 1)),
           counts = paste(sprintf("%s:%d", format(as.numeric(names(tb)), scientific = FALSE, trim = TRUE, drop0trailing = TRUE), as.integer(tb)), collapse = ";")),
      as.list(d))
}

# The Morisita-Horn overlap of two clone-count vectors over the union of their
# clonotypes, from its definition: 2 sum(x y) / ((dx + dy) X Y) with dx = sum(x^2) / X^2.
# `x` and `y` are named by clonotype; a name absent from one side counts 0 there.
audit_morisita_horn <- function(x, y) {
    k <- union(names(x), names(y))
    a <- as.numeric(x[k]); a[is.na(a)] <- 0
    b <- as.numeric(y[k]); b[is.na(b)] <- 0
    X <- sum(a); Y <- sum(b)
    2 * sum(a * b) / ((sum(a^2) / X^2 + sum(b^2) / Y^2) * X * Y)
}

# The lower median of values `x` carried by counts `w` (a histogram): the smallest x at
# which the cumulative count, in increasing x, reaches half the total. Never the mean
# of the two middle values, which R's median() takes for an even total.
audit_weighted_lower_median <- function(x, w) {
    o <- order(x); x <- as.numeric(x[o]); w <- as.numeric(w[o])
    if (!length(x) || sum(w) <= 0) return(NA_real_)
    x[which(cumsum(w) >= sum(w) / 2)[1]]
}

## ---- proteomes and peptide occurrence ------------------------------------------
#
# A proteome FASTA read whole, one row per protein: the header's first token as
# Protein_Id, its gene:, transcript: and gene_symbol: fields (empty where absent),
# and the sequence as a character vector.
audit_read_proteome <- function(path) {
    s <- Biostrings::readAAStringSet(path); h <- names(s)
    fld <- function(k) { v <- regmatches(h, regexpr(paste0("(^| )", k, ":[^ ]+"), h)); out <- rep("", length(h))
        out[grepl(paste0("(^| )", k, ":[^ ]+"), h)] <- sub(paste0("^ ?", k, ":"), "", v); out }
    data.frame(Protein_Id = sub(" .*", "", h), Gene_Id = fld("gene"), Transcript_Id = fld("transcript"),
               Gene_Symbol = fld("gene_symbol"), Sequence = as.character(s), stringsAsFactors = FALSE)
}

# Which proteins carry each peptide as an exact, case-sensitive substring. A route
# apart from joining the proteome into one string: every window of each peptide
# length is cut from every protein separately and matched against the peptide set,
# so no window can span two proteins. Returns a list, one integer vector of
# distinct protein indices (into `sequences`) per peptide, in peptide order.
audit_peptide_carriers <- function(peptides, sequences, chunk = 2000) {
    hits <- vector("list", length(peptides)); hits[] <- list(integer())
    w <- nchar(sequences)
    for (L in sort(unique(nchar(peptides)))) {
        want <- which(nchar(peptides) == L); tab <- peptides[want]
        for (s in split(seq_along(sequences), ceiling(seq_along(sequences) / chunk))) {
            s <- s[w[s] >= L]; if (!length(s)) next
            n <- w[s] - L + 1; prot <- rep(s, n)
            start <- sequence(n)
            m <- match(substring(rep(sequences[s], n), start, start + L - 1), tab)
            k <- !is.na(m); if (!any(k)) next
            pr <- split(prot[k], want[m[k]])
            for (nm in names(pr)) { i <- as.integer(nm); hits[[i]] <- unique(c(hits[[i]], pr[[nm]])) }
        }
    }
    hits
}

## ---- Stage 3, the code check ---------------------------------------------------
#
# Build the catalog's `code` check from a reading of the generating script (never
# from running it). `operations` is a list of list(description=, declared=,
# changes_output=), one entry per operation the reading found between loading the
# inputs and writing the output. An operation that changes no row, column, value or
# label of the declared output — a stored metadata table, a printed summary, a log
# line, a plot for the run report — is not a step of the transformation (CLAUDE.md,
# Stage 3, D-65): mark it changes_output = FALSE and it never lowers the status,
# whatever `declared` reads, because the manifest declares what changes the data,
# not everything the script does. `missing` names a declared step the reading found
# absent, or performed with other parameters than declared, which is FAIL even when
# every operation found is declared. The observed text lists every operation in the
# order given, each with its two flags, so a second reading of the same script is
# compared line by line and a disagreement shows which operation was read
# differently, not just a changed verdict. `cause` is the FAIL's cause: `defect` by
# default; `declaration` when every undeclared operation leaves the values right
# and only the manifest and README fail to say it (a stored table rounded to a
# precision no step states).
#
# Every operation cites its line range, the last one in the script included
# (Meta-Agent, 2026-10-20): `lines` ("44-47", "430", or c(44, 47)), or a range in
# parentheses in the description, the convention stage-3 readings used before;
# an operation with neither stops, because a step summarised without a line range
# is a step whose code was not read. A declared parameter that is an expression
# rather than a value carries `declared_expression` (as the manifest or README
# writes it) and `script_expression` (as the script writes it, at its cited
# lines). The two are compared verbatim, never normalised, since a normalised form
# is a second implementation to trust. When `script` is readable the quoted script
# expression must occur verbatim in the cited lines, or the call stops: a misquote
# would compare the declaration with a line nobody read.
#
# A difference means one of two things (Meta-Agent, 2026-10-21), reported apart so
# the first is not drowned by the second. A declaration written as code ("d$q <
# 0.05", "round(x, 3)") that differs from the script's is a step performed with
# other parameters than declared (TRA-S306): FAIL with `cause`. A declaration
# written in prose ("quantile type 7", "rounded to 3 decimals") cannot equal any
# script text, so its difference says the declaration should be rewritten as code,
# not that the step was run otherwise: WARN, cause `declaration`, unless something
# else fails the check. Whether the prose describes what the script does is the
# reading's judgement; a reading that finds it does not puts the step in
# `missing`. `declared_form` ("code" or "prose") says which a declaration is; left
# out, a declaration that parses as R is code and one that does not is prose.
audit_code_declared_form <- function(o) {
    f <- o$declared_form
    if (!is.null(f)) { stopifnot(f %in% c("code", "prose")); return(f) }
    if (inherits(tryCatch(parse(text = o$declared_expression), error = function(e) e), "error")) "prose" else "code"
}
audit_code_lines <- function(o) {
    l <- o$lines
    if (is.null(l)) {
        # the prose a reading writes at the head of an operation, "lines 44-47:" /
        # "line 231:" (tried first, since a later parenthesis may hold a number list
        # that is not a line range), or a parenthesised range "(44-47)"; the prose
        # form requires the word "line(s)" so a bare "(100)" count is not read as one
        m <- regmatches(o$description, regexpr("lines?\\s+\\d+(\\s*-\\s*\\d+)?", o$description, perl = TRUE))
        if (!length(m)) m <- regmatches(o$description, regexpr("\\(\\s*\\d+(\\s*-\\s*\\d+)?\\s*[;),]", o$description, perl = TRUE))
        if (!length(m)) stop("operation cites no line range (a step whose code was not read): ", o$description)
        l <- gsub("[^0-9-]", "", m)
    }
    if (is.character(l)) l <- as.integer(strsplit(gsub("\\s", "", l), "-", fixed = TRUE)[[1]])
    l <- as.integer(l); if (length(l) == 1) l <- c(l, l)
    if (length(l) != 2 || anyNA(l) || l[1] < 1 || l[2] < l[1])
        stop("operation's line range is not a range: ", o$description)
    l
}
audit_code_check <- function(script, operations, missing = character(), evidence = script,
                             reproduction_steps = character(),
                             check_script = "verification/stage3.R", cause = "defect") {
    stopifnot(cause %in% audit_causes)
    stopifnot(is.list(operations), length(operations) > 0)
    # The reading is itself evidence: cite the script that lists it, so the
    # subtree layout keeps it under verification/ with the result it produced.
    evidence <- unique(c(evidence, check_script))
    for (o in operations) stopifnot(is.character(o$description), length(o$description) == 1,
                                    is.logical(o$declared), is.logical(o$changes_output),
                                    is.null(o$display_only) ||
                                        (is.logical(o$display_only) && length(o$display_only) == 1))
    src <- if (length(script) == 1 && file.exists(script)) readLines(script, warn = FALSE) else NULL
    lines <- character(length(operations)); differing <- character()
    # A declaration in the project's own prose, against the script's expression, in the
    # three cases the reading can report. The user decided on 2026-10-30 that prose the
    # reading finds to be the same operation with the same parameters passes: a
    # declaration's job is to say what the code does, both forms stay in the record, and
    # one wording convention was turning into 48 warnings in one project that no
    # measurement disputed. The reading has to state that judgment, in
    # `declared_prose_same`, because only it has read both; saying nothing is still a
    # warning, so the judgment is made rather than assumed.
    prose_same <- character(); prose_differs <- character(); prose_unjudged <- character()
    for (i in seq_along(operations)) {
        o <- operations[[i]]; l <- audit_code_lines(o)
        at <- if (l[1] == l[2]) sprintf("line %d", l[1]) else sprintf("lines %d-%d", l[1], l[2])
        if (!is.null(src) && l[2] > length(src))
            stop(sprintf("operation cites %s, past the %d lines of %s: %s", at, length(src), script, o$description))
        expr <- ""
        if (!is.null(o$declared_expression) || !is.null(o$script_expression)) {
            if (is.null(o$declared_expression) || is.null(o$script_expression))
                stop("a declared expression is quoted beside the script's own, both or neither: ", o$description)
            stopifnot(is.character(o$declared_expression), length(o$declared_expression) == 1,
                      is.character(o$script_expression), length(o$script_expression) == 1)
            if (!is.null(src) && !grepl(o$script_expression, paste(src[l[1]:l[2]], collapse = "\n"), fixed = TRUE))
                stop(sprintf("the quoted script expression is not in %s of %s: %s", at, script, o$script_expression))
            same <- identical(o$declared_expression, o$script_expression)
            form <- audit_code_declared_form(o)
            judged <- o$declared_prose_same
            if (!is.null(judged))
                stopifnot(is.logical(judged), length(judged) == 1, !is.na(judged))
            prose_says <- if (same) "the same expression"
                else if (isTRUE(judged)) "prose, read as the same operation with the same parameters"
                else if (identical(judged, FALSE)) "prose that differs from the script in substance"
                else "prose, and the reading does not say whether it agrees with the script"
            expr <- sprintf("; declared %s `%s`, script's at %s `%s`: %s", if (form == "code") "expression" else "in prose",
                            o$declared_expression, at, o$script_expression,
                            if (same) "the same expression" else if (form == "code") "not the same expression"
                            else prose_says)
            entry <- sprintf("%s (%s: declared `%s`, script `%s`)", o$description, at, o$declared_expression, o$script_expression)
            if (!same && form == "code") differing <- c(differing, entry)
            if (!same && form == "prose") {
                if (isTRUE(judged)) prose_same <- c(prose_same, entry)
                else if (identical(judged, FALSE)) prose_differs <- c(prose_differs, entry)
                else prose_unjudged <- c(prose_unjudged, entry)
            }
        }
        lines[i] <- sprintf("%s [%s; declared %s, changes output %s%s]", o$description, at, o$declared, o$changes_output, expr)
    }
    missing <- c(missing, differing)
    undeclared_changing <- Filter(function(o) !o$declared && o$changes_output, operations)
    # An operation that is undeclared and changes nothing in the output is either one the
    # exempt kinds cover (a log line, a stored metadata table) or one that shapes what the
    # reader sees (an axis limit, a caption that prints counts), which is a warning. Only
    # the reading can tell them apart, so it says which by setting `display_only`.
    undeclared_display <- Filter(function(o) !o$declared && !o$changes_output && isTRUE(o$display_only), operations)
    status <- if (length(undeclared_changing) > 0 || length(missing) > 0) "FAIL"
        else if (length(prose_differs) > 0 || length(prose_unjudged) > 0 ||
                 length(undeclared_display) > 0) "WARN" else "PASS"
    cause <- switch(status, FAIL = cause, WARN = "declaration", PASS = NULL)
    observed <- paste(c(lines, if (length(missing))
        sprintf("declared step not found performed with its declared parameters: %s", missing),
        if (length(undeclared_display))
        sprintf("undeclared operation that shapes what the reader sees and changes no value: %s",
                vapply(undeclared_display, function(o) o$description, character(1))),
        if (length(prose_differs))
        sprintf("declaration in prose that differs from the script in substance: %s", prose_differs),
        if (length(prose_unjudged))
        sprintf("declaration in prose whose agreement with the script this reading does not state: %s", prose_unjudged),
        if (length(prose_same))
        sprintf("declaration in prose, read as the same operation with the same parameters (both forms kept above): %s", prose_same)),
        collapse = "; ")
    audit_check("code", status,
        sprintf("Stage 3: every operation in %s that changes a row, column, value or label of the output matches a declared step or README statement, with its declared parameters; each operation cites its lines, and each declared expression is quoted beside the script's own", script),
        sprintf("%d operation(s) read; every one that changes the output is declared; 0 declared steps missing or run with other parameters; 0 declared expressions differing from the script's; every declaration in prose read as the same operation with the same parameters, and said to be", length(operations)),
        observed, "inspection", evidence = evidence, cause = cause, reproduction_steps = reproduction_steps)
}

# The evaluator and contract blocks every result carries: this repository's
# commit, the skills version, and the version and commit of the contract bound at
# /contract. Read once per script, so no result hand-copies a commit.
# The commit a checkout sits on, read from .git rather than through the git
# program, which refuses a repository whose extensions it does not know.
audit_git_head <- function(dir) {
    head <- file.path(dir, ".git", "HEAD")
    if (!file.exists(head)) return(NA_character_)
    line <- readLines(head, warn = FALSE)[1]
    if (!grepl("^ref: ", line)) return(line)
    ref <- sub("^ref: ", "", line)
    loose <- file.path(dir, ".git", ref)
    if (file.exists(loose)) return(readLines(loose, warn = FALSE)[1])
    packed <- file.path(dir, ".git", "packed-refs")
    if (file.exists(packed)) {
        hit <- grep(paste0(" ", ref, "$"), readLines(packed, warn = FALSE), value = TRUE)
        if (length(hit) > 0) return(sub(" .*", "", hit[1]))
    }
    NA_character_
}

# The skills collection is no longer released (contract v0.1.34), so the result
# records the commit of the one checkout bound at /skills instead of a version.
# The evaluator commit is the one the helpers were copied at when they were
# sourced from an installed copy (its INSTALL.yaml, written by
# tools/install_lib.py), so a result names the code that produced it without the
# auditor's repository being bound; otherwise the HEAD of the repository whose
# lib/ this file was sourced from, wherever that repository is bound.
audit_session <- function(project = "/project", repo = if (is.na(lib)) "/workspace" else dirname(lib),
                          skills = "/skills", lib = audit_lib_dir, contract = "/contract") {
    install <- if (is.na(lib)) "" else file.path(lib, "INSTALL.yaml")
    if (file.exists(install)) {
        inst <- yaml::read_yaml(install)
        commit <- inst$commit; dirty <- isTRUE(inst$dirty)
    } else {
        commit <- system2("git", c("-C", shQuote(repo), "rev-parse", "HEAD"), stdout = TRUE)
        dirty <- length(system2("git", c("-C", shQuote(repo), "status", "--short"), stdout = TRUE)) > 0
    }
    list(evaluator = list(name = "transformation-fidelity-audit", commit = commit,
                          skills_commit = audit_git_head(skills)),
         contract = audit_contract_block(project, contract),
         workspace_dirty = dirty)
}

# The contract a result records: the release bound at /contract. No lock pins a
# contract, every project reading the newest release, so the version and commit are
# the bound release's own VERSION and RELEASE_COMMIT, which is the contract this
# audit interpreted. A lock that does name one, as a copy made for an adversarial
# run can, is the fallback.
audit_contract_block <- function(project = "/project", contract = "/contract") {
    read_one <- function(name) {
        path <- file.path(contract, name)
        if (file.exists(path)) trimws(readLines(path, warn = FALSE)[1]) else ""
    }
    version <- read_one("VERSION"); commit <- read_one("RELEASE_COMMIT")
    if (!nzchar(version)) {
        lock_file <- file.path(project, "contract.lock.yaml")
        named <- if (file.exists(lock_file)) yaml::read_yaml(lock_file)$contract else NULL
        version <- if (is.null(named$version)) "" else as.character(named$version)
        commit <- if (is.null(named$commit)) "" else as.character(named$commit)
    }
    if (nzchar(version) && !startsWith(version, "v")) version <- paste0("v", version)
    list(version = version, commit = commit)
}

# The identity components this audit reads, as the contract's
# tools/subject_identity.py --components computes them (audit_contract.md, "The
# audit view", 0.1.48+): `content` (inputs and outputs), `execution`
# (`generated_by`, with the generating script's checksum, which the `code` check
# reads), `declarations` (the steps, filters, transforms, population and
# characterization), and `narrative` (the README), because the `counts` check
# recomputes every count the README states and the `code` check matches operations
# against it (D-118). `reasons` is left out: an edit to a rationale does not change
# what this audit checked, so it leaves the result current. NULL when the bound
# contract has no such tool.
audit_identity_components <- function(subject_dir, project = "/project", contract = "/contract",
                                      components = c("content", "execution", "declarations", "narrative")) {
    lock <- yaml::read_yaml(file.path(project, "contract.lock.yaml"))
    for (dir in c(contract, lock$contract$path)) {
        tool <- file.path(dir, "tools", "subject_identity.py")
        if (length(tool) == 1 && file.exists(tool)) {
            out <- suppressWarnings(system2("python3", c(shQuote(tool), "--components", shQuote(subject_dir)),
                                            stdout = TRUE, stderr = FALSE))
            if (length(out) == 0 || !is.null(attr(out, "status"))) next
            parts <- strsplit(out, " ")
            got <- setNames(lapply(parts, `[`, 3), vapply(parts, `[`, character(1), 2))
            if (!all(components %in% names(got))) next
            return(got[components])
        }
    }
    NULL
}

# The subjects block: ID, path relative to the project, the output's checksum as
# the manifest records it (verified before any load, so it is the file's), and
# the identity components this audit read. An artifact records its output under
# `output`, a figure its first rendered file under `outputs`.
audit_subject_entry <- function(id, subject_dir, manifest, project = "/project") {
    sha <- manifest[["output"]]$sha256
    if (is.null(sha) && length(manifest[["outputs"]])) sha <- manifest[["outputs"]][[1]]$sha256
    entry <- list(id = id,
                  path = sub(paste0("^", project, "/"), "", normalizePath(subject_dir)),
                  sha256 = sha)
    ident <- audit_identity_components(subject_dir, project)
    # Without every component the result is invalid under 0.1.48 and STALE in the
    # view; stop before writing one rather than write it in an old shape.
    if (is.null(ident)) stop("no identity components for ", id, ": the contract's subject_identity.py did not give content, execution, declarations and narrative")
    entry$identity <- ident
    entry
}

# Write a data frame as evidence under verification/ and return the path the
# check cites, relative to the subject directory.
audit_write_evidence <- function(df, subtree, id, name) {
    dir <- file.path(subtree, id, "verification")
    dir.create(dir, recursive = TRUE, showWarnings = FALSE)
    write.table(df, file.path(dir, name), sep = "\t", quote = FALSE, row.names = FALSE)
    file.path("verification", name)
}

# The entries this audit must run on every subject it reports on: Stage 1, which
# says the declared inputs and the output are the files the manifest records, and
# Stage 3, the reading of the generating script. A result that holds neither has
# recomputed nothing the subject rests on (audit_contract.md, "A result's status
# from its checks"; the user's decision of 2026-10-30).
audit_must_run <- c("inputs", "code")

# The entry a check id names, for `T-<subject>-<entry>`: `inputs`, `code`,
# `step-3`. NA when the id is not of that shape, which leaves it out of the
# must-run test rather than guessing at it.
audit_check_entry <- function(check_id) {
    parts <- strsplit(as.character(check_id), "-", fixed = TRUE)[[1]]
    if (length(parts) < 3) return(NA_character_)
    paste(parts[-c(1, 2)], collapse = "-")
}

# Overall status from the checks: FAIL > WARN > NOT_RUN > PASS, with NOT_RUN
# reached two ways. A NOT_APPLICABLE check is absent: it neither passes nor fails
# anything. A check of `audit_must_run` that could not be run makes the result
# NOT_RUN however many others passed, because the audit did not do the work it
# exists to do; any other NOT_RUN is recorded with its cause and leaves the status
# to the rest, so one unmeasurable reading does not erase an audit that ran.
audit_overall_status <- function(checks, must_run = audit_must_run) {
    s <- vapply(checks, function(x) x$status, character(1))
    entries <- vapply(checks, function(x) audit_check_entry(x$check_id), character(1))
    blocked <- any(s == "NOT_RUN" & !is.na(entries) & entries %in% must_run)
    s <- s[s != "NOT_APPLICABLE"]
    if (any(s == "FAIL")) "FAIL" else if (any(s == "WARN")) "WARN"
    else if (length(s) == 0 || all(s == "NOT_RUN") || blocked) "NOT_RUN" else "PASS"
}

# The identity of one audit pass, which every subject of that pass shares. The
# default is the minute the result is written, so a second pass over the same
# subject on the same day supersedes the first result instead of replacing it;
# a pass whose subjects run as separate jobs sets AUDIT_RUN_ID so that they
# agree and a rerun of one subject within the pass overwrites its own interim
# state (audit_contract.md, "Audit subtree layout").
audit_run_id <- function() {
    id <- Sys.getenv("AUDIT_RUN_ID")
    if (nzchar(id)) id else format(Sys.time(), "%Y%m%dT%H%M")
}

# Write audit.yaml for a subject. A result of an earlier audit (another audit_id)
# is moved to superseded/; an interim state of this audit is overwritten
# (audit_contract.md, "Audit subtree layout"). `evaluator` and `contract` come
# from audit_session().
audit_write_result <- function(subtree, id, audit_type, evaluator, contract, subjects,
                               checks, limitations = character(),
                               evaluated_at = format(Sys.time(), "%Y-%m-%dT%H:%M:%S%z"),
                               run_id = audit_run_id()) {
    settled <- audit_settle_not_applicable(checks, limitations)
    checks <- settled$checks; limitations <- settled$limitations
    dir <- file.path(subtree, id)
    dir.create(file.path(dir, "verification"), recursive = TRUE, showWarnings = FALSE)
    current <- file.path(dir, "audit.yaml")
    audit_id <- sprintf("T-%s-%s", id, run_id)
    if (file.exists(current)) {
        old <- yaml::read_yaml(current)
        if (!identical(old$audit_id, audit_id)) {
            dir.create(file.path(dir, "superseded"), showWarnings = FALSE)
            stamp <- gsub("[^0-9A-Za-z]", "", old$evaluated_at %||% "undated")
            file.rename(current, file.path(dir, "superseded", paste0(stamp, ".yaml")))
        }
    }
    result <- list(
        audit_id = audit_id,
        audit_type = audit_type,
        evaluated_at = evaluated_at,
        evaluator = evaluator,
        contract = contract,
        subjects = subjects,
        status = audit_overall_status(checks),
        checks = checks,
        limitations = as.list(limitations))
    yaml::write_yaml(result, current)
    invisible(current)
}

# Write a result that carries forward, unrerun, every check of an earlier result
# `base` (its audit_id) but `code`, which stage3.R appends again from its reading
# of the script. For a result whose subject has not changed in anything it read
# but which lacks an identity component the contract now asks for (D-118): it
# stops, so that recompute.R must run, unless the output checksum and every
# component `base` recorded equal the subject's now. Each carried check cites
# `script` beside its own evidence and says in its reproduction steps where it
# came from; `note` opens the limitations. `drop` holds fixed prefixes of earlier
# limitations this result no longer stands behind (a statement about a script
# reading that the new reading replaces); they are not carried.
audit_carry_forward <- function(base, note, script = "verification/refresh_identity.R",
                                id = audit_subject(), project = "/project", drop = character()) {
    subtree <- normalizePath(file.path(audit_lib_dir, ".."))
    sd <- audit_subject_dir(id, project); m <- audit_read_manifest(sd); ses <- audit_session(project = project)
    cands <- c(file.path(subtree, id, "audit.yaml"),
               list.files(file.path(subtree, id, "superseded"), "\\.yaml$", full.names = TRUE))
    old <- NULL
    for (f in cands) { r <- yaml::read_yaml(f); if (identical(r$audit_id, base)) { old <- r; break } }
    if (is.null(old)) stop("result ", base, " not found under ", file.path(subtree, id))
    was <- old$subjects[[1]]
    entry <- audit_subject_entry(id, sd, m, project)
    if (is.null(was$identity) || length(was$identity) == 0) stop(base, " records no identity components; run recompute.R")
    moved <- c(output = !identical(entry$sha256, was$sha256),
               vapply(names(was$identity), function(k) !identical(entry$identity[[k]], was$identity[[k]]), logical(1)))
    if (any(moved)) stop("changed since ", base, ": ", paste(names(moved)[moved], collapse = ", "), "; run recompute.R")
    carried <- Filter(function(ck) !identical(ck$check_id, audit_check_id("code")), old$checks)
    carried <- lapply(carried, function(ck) {
        ck$evidence <- as.list(unique(c(unlist(ck$evidence), script)))
        ck$reproduction_steps <- as.list(c(unlist(ck$reproduction_steps),
            sprintf("Carried forward unrerun from %s (evaluated %s) by %s: the output checksum and the %s components it recorded are unchanged.",
                    base, old$evaluated_at, script, paste(names(was$identity), collapse = ", "))))
        ck
    })
    old_lim <- unlist(old$limitations)
    for (pfx in drop) old_lim <- old_lim[!startsWith(old_lim, pfx)]
    lim <- c(note, old_lim)
    audit_write_result(subtree, id, "transformation", ses$evaluator, ses$contract, list(entry), carried, lim)
    audit_print_checks(id, carried)
    invisible(carried)
}

# Append Stage 3 checks (the code reading) to a subject's current audit.yaml and
# recompute its status. The result stays one audit; nothing is superseded.
#
# A check whose id the result already holds replaces it in place, and a
# limitation already listed is not added again, so running stage3.R twice on one
# result leaves it as one run would (a repeated T-<ID>-code is a schema error).
# When AUDIT_RUN_ID is set, the result must belong to that run: if this pass's
# recompute.R failed before writing, the file is the previous pass's result, and
# appending to it would give an old audit a new reading under its old date.
audit_append_checks <- function(subtree, id, checks, limitations = character(),
                                run_id = Sys.getenv("AUDIT_RUN_ID")) {
    current <- file.path(subtree, id, "audit.yaml")
    result <- yaml::read_yaml(current)
    if (nzchar(run_id) && !identical(result$audit_id, sprintf("T-%s-%s", id, run_id)))
        stop(sprintf("%s holds %s, not this run's T-%s-%s; run recompute.R for this run first",
                     current, result$audit_id, id, run_id))
    # read_yaml turns a one-item sequence into a scalar; the schema wants arrays.
    relist <- function(ck) {
        for (f in c("evidence", "reproduction_steps")) ck[[f]] <- as.list(ck[[f]] %||% character())
        ck
    }
    kept <- lapply(result$checks, relist)
    settled <- audit_settle_not_applicable(checks, limitations)
    checks <- settled$checks; limitations <- settled$limitations
    for (ck in checks) {
        at <- which(vapply(kept, function(k) identical(k$check_id, ck$check_id), logical(1)))
        if (length(at)) kept[[at[1]]] <- ck else kept <- c(kept, list(ck))
    }
    result$checks <- kept
    old_lim <- as.list(result$limitations %||% character())
    new_lim <- Filter(function(l) !l %in% unlist(old_lim), as.list(unique(limitations)))
    result$limitations <- c(old_lim, new_lim)
    result$status <- audit_overall_status(result$checks)
    yaml::write_yaml(result, current)
    invisible(current)
}

`%||%` <- function(a, b) if (is.null(a)) b else a
