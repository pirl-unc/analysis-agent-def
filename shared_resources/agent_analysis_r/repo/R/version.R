#' The package's release and commit, as recorded in provenance
#'
#' Reads VERSION and COMMIT beside the installed package (written by the release
#' step into the worktree's library), so that a manifest's `software` entry names
#' the exact implementation. Outside a release worktree, the commit is NA.
#' @return a list with `name`, `version` and `source_commit`
#' @export
agentanalysis_version <- function() {
  root <- system.file(package = "agentanalysis")
  commit <- file.path(root, "COMMIT")
  list(name = "agentanalysis",
       version = as.character(utils::packageVersion("agentanalysis")),
       source_commit = if (file.exists(commit)) trimws(readLines(commit, warn = FALSE)[1]) else NA_character_)
}
