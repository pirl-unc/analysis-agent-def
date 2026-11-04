# Expected values for a figure, computed from its source artifact in base R.
#
# The Figure Fidelity audit asks whether the picture shows the data. These helpers
# give it the numbers to compare against: per-group summaries a violin or boxplot
# must match, extreme and sampled points a scatter must place correctly, and a
# reference threshold's value. They never source the analysis's own library.
#
# A verification script grounds its paths on its own location, so the same file
# runs by the agent, under Slurm, in the image, and in RStudio on the host:
#
#   script_dir <- housekeeping::get_script_dir_path(sourced_file = FALSE)
#   project    <- fig_project_root(script_dir)
#   source(file.path(script_dir, "..", "..", "lib", "figure_data.R"))
#
# The figures are read from the workspace the pinned contract names for the
# project (fig_workspace()): <project>/workspace where the project keeps one, the
# analysis's own output/ where every agent has a folder.

fig_project_root <- function(start) {
    d <- normalizePath(start, mustWork = TRUE)
    for (i in seq_len(12)) {
        if (file.exists(file.path(d, "contract.lock.yaml"))) return(d)
        d <- dirname(d)
    }
    stop("no contract.lock.yaml above ", start)
}

# The project's workspace, as the pinned contract's tools/paths.py answers it
# (for_agent(project, "figures")$workspace). A contract without that tool keeps one
# workspace/, its only layout. A resolver whose answer cannot be read stops: a
# fallback would read figures from a folder the project does not keep.
.fig_workspaces <- new.env()
fig_workspace <- function(project, contract = "/contract") {
    tool <- file.path(contract, "tools", "paths.py")
    if (!file.exists(tool)) return(file.path(project, "workspace"))
    project <- normalizePath(project, mustWork = TRUE)
    key <- paste(project, normalizePath(tool))
    if (!is.null(.fig_workspaces[[key]])) return(.fig_workspaces[[key]])
    code <- paste(
        "import os, sys",
        "sys.path.insert(0, sys.argv[1])",
        "import paths",
        "w = paths.for_agent(sys.argv[2], 'figures')",
        "w = w.get('workspace') if isinstance(w, dict) else None",
        "w = os.fspath(w) if isinstance(w, os.PathLike) else w",
        "if not isinstance(w, str) or not os.path.isabs(w): sys.exit('no absolute workspace in the answer')",
        "print(w)", sep = "\n")
    out <- suppressWarnings(system2("python3", c("-c", shQuote(code), shQuote(dirname(tool)), shQuote(project)),
                                    stdout = TRUE, stderr = TRUE))
    status <- attr(out, "status")
    if (!is.null(status) && status != 0 || length(out) == 0)
        stop("the contract's paths.for_agent(", project, ", 'figures') gave no workspace: ", paste(out, collapse = " "))
    .fig_workspaces[[key]] <- out[length(out)]
    out[length(out)]
}

fig_dir <- function(project, figure_id, workspace = fig_workspace(project)) {
    figs <- file.path(workspace, "figures")
    hits <- list.files(figs, pattern = paste0("^", figure_id, "_"), full.names = TRUE)
    if (length(hits) != 1) stop(length(hits), " figure directories for ", figure_id)
    hits
}

fig_manifest <- function(project, figure_id, workspace = fig_workspace(project)) {
    yaml::read_yaml(file.path(fig_dir(project, figure_id, workspace), "manifest.yaml"))
}

# SHA-256 of a file. tools::sha256sum() arrived in R 4.5; agent_r v0.1.1 runs
# R 4.4.1, so fall back to digest, then to the sha256sum command.
fig_sha256 <- function(path) {
    if (exists("sha256sum", envir = asNamespace("tools"), inherits = FALSE))
        return(unname(as.character(tools::sha256sum(path))))
    if (requireNamespace("digest", quietly = TRUE))
        return(digest::digest(path, algo = "sha256", file = TRUE))
    strsplit(system2("sha256sum", shQuote(path), stdout = TRUE), " ")[[1]][1]
}

# Read a source artifact named in the figure manifest; verifies its checksum first,
# because a comparison against the wrong input proves nothing. An artifact listed
# with several files (data.rds and a sidecar) is told apart by `path`, a pattern
# matched against the manifest's path. The file is read by its type, so a figure whose
# sources are tables needs no checksum test of its own in a subject script: .rds and
# .rda with readRDS, .tsv, .txt and .csv as a data frame of strings, which the caller
# converts, since a table read with the wrong column type is a comparison against the
# wrong input. `as_is = TRUE` returns the verified path instead, for a file this cannot
# read (an image, an archive).
fig_read_source <- function(project, manifest, artifact_id, path = NULL, workspace = fig_workspace(project),
                            as_is = FALSE) {
    src <- Filter(function(s) identical(s$artifact_id, artifact_id), manifest$sources)
    if (!is.null(path)) src <- Filter(function(s) grepl(path, s$path), src)
    if (length(src) != 1) stop(length(src), " sources with artifact_id ", artifact_id,
                               if (!is.null(path)) paste0(" and path matching ", path))
    path <- normalizePath(file.path(fig_dir(project, manifest$figure_id, workspace), src[[1]]$path), mustWork = TRUE)
    observed <- fig_sha256(path)
    if (!identical(observed, src[[1]]$sha256))
        stop("checksum of ", path, " is ", observed, ", manifest records ", src[[1]]$sha256)
    if (isTRUE(as_is)) return(path)
    ext <- tolower(sub(".*\\.", "", basename(path)))
    if (ext %in% c("tsv", "txt"))
        return(utils::read.delim(path, stringsAsFactors = FALSE, check.names = FALSE, colClasses = "character"))
    if (ext == "csv")
        return(utils::read.csv(path, stringsAsFactors = FALSE, check.names = FALSE, colClasses = "character"))
    if (!ext %in% c("rds", "rda"))
        stop("fig_read_source() reads .rds, .rda, .tsv, .txt and .csv; ", basename(path),
             " is none of those, so pass as_is = TRUE and read the verified path yourself")
    obj <- readRDS(path)
    # The first method call on an S4 object attaches its class's package and prints
    # the start-up banners of every dependency; attach it quietly now instead.
    pkg <- attr(class(obj), "package")
    if (isS4(obj) && !is.null(pkg) && !paste0("package:", pkg) %in% search())
        suppressPackageStartupMessages(library(pkg, character.only = TRUE))
    obj
}

# Per-group summary a violin, boxplot or histogram must agree with. `values` and
# `groups` are vectors of equal length; `log10 = TRUE` summarizes log10(values)
# too, for a log-scaled axis.
fig_group_stats <- function(values, groups, log10 = FALSE) {
    stopifnot(length(values) == length(groups))
    f <- function(v) c(n = length(v), min = min(v), q25 = unname(quantile(v, .25)),
                       median = median(v), q75 = unname(quantile(v, .75)), max = max(v),
                       mean = mean(v))
    parts <- split(values, groups)
    out <- data.frame(group = names(parts), t(vapply(parts, f, numeric(7))), row.names = NULL)
    if (log10) {
        lg <- data.frame(t(vapply(parts, function(v) f(log10(v))[-1], numeric(6))), row.names = NULL)
        names(lg) <- paste0("log10_", names(lg))
        out <- cbind(out, lg)
    }
    out
}

# Where a trimmed violin's area quantiles fall for `values`: the quantiles of the
# density ggplot2::geom_violin draws (stats::density with the declared bandwidth and
# kernel, evaluated from the minimum to the maximum, so the kernel's mass beyond the
# range is cut). A violin's width per row is this density, so the row where the
# fill's cumulative area reaches p is this quantile, not the sample's; the two differ
# by the smoothing, and the picture must match this one. `log10 = TRUE` estimates the
# density on log10(values) for a violin drawn on a log axis, and returns the
# quantiles on the original scale.
fig_violin_quantiles <- function(values, probs = c(.25, .5, .75), bw = "nrd0",
                                 kernel = "gaussian", adjust = 1, log10 = FALSE, n = 512) {
    x <- if (log10) log10(values) else values
    d <- stats::density(x, bw = bw, adjust = adjust, kernel = kernel, n = n,
                        from = min(x), to = max(x))
    area <- cumsum((d$y[-1] + d$y[-n]) / 2 * diff(d$x))
    area <- c(0, area) / area[length(area)]
    q <- vapply(probs, function(p) d$x[which(area >= p)[1]], numeric(1))
    out <- if (log10) 10^q else q
    names(out) <- paste0("violin_q", round(100 * probs))
    out
}

# The curve a trimmed violin draws for `values`: the same density as
# fig_violin_quantiles(), as a data frame of `x` (on the original scale) and
# `rel`, the density relative to its maximum, so a verifier can predict the
# violin's width on every row from its widest row and compare the outline with
# it at the picture's precision (figure_pixels.outline_deviation).
fig_violin_curve <- function(values, bw = "nrd0", kernel = "gaussian", adjust = 1, log10 = FALSE, n = 512) {
    x <- if (log10) log10(values) else values
    d <- stats::density(x, bw = bw, adjust = adjust, kernel = kernel, n = n, from = min(x), to = max(x))
    data.frame(x = if (log10) 10^d$x else d$x, rel = d$y / max(d$y))
}

# Extreme points of a scatter: the k points with the smallest and largest x and y,
# with their ids, optionally within groups (facets). These are the points a reader
# can find in the picture without labels.
fig_extremes <- function(df, x, y, id, group = NULL, k = 2) {
    pick <- function(d) {
        o <- list(min_x = order(d[[x]])[seq_len(k)], max_x = order(-d[[x]])[seq_len(k)],
                  min_y = order(d[[y]])[seq_len(k)], max_y = order(-d[[y]])[seq_len(k)])
        do.call(rbind, lapply(names(o), function(w)
            data.frame(which = w, id = d[[id]][o[[w]]], x = d[[x]][o[[w]]], y = d[[y]][o[[w]]])))
    }
    if (is.null(group)) return(pick(df))
    do.call(rbind, lapply(split(df, df[[group]]), function(d) cbind(group = d[[group]][1], pick(d))))
}

# A reproducible handful of points for a spot check.
fig_sample_points <- function(df, x, y, id, n = 5, seed = 20260917) {
    set.seed(seed)
    i <- sort(sample.int(nrow(df), min(n, nrow(df))))
    data.frame(id = df[[id]][i], x = df[[x]][i], y = df[[y]][i])
}

fig_write_tsv <- function(df, path) {
    dir.create(dirname(path), recursive = TRUE, showWarnings = FALSE)
    write.table(df, path, sep = "\t", quote = FALSE, row.names = FALSE)
    invisible(path)
}
