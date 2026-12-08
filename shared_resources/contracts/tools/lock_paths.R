# Where a project's pinned tool is, from its lock's name and version alone, by the
# rule tools/lock_paths.py states: AGENT_TOOLS where the run is inside a container that
# binds the tool store; otherwise the machine's system/config.yaml found above the
# project folder, whose root holds system/tools; otherwise the lock's own `path`, which
# a lock written before the rule still carries (versioning.md, "Project lock").
#
#     source(file.path(contract_dir, "tools", "lock_paths.R"))
#     bin <- file.path(lock_tool_dir(project_dir, "bcftools"), "bin", "bcftools")

lock_machine_root <- function(project_dir) {
  d <- normalizePath(project_dir, mustWork = TRUE)
  repeat {
    config <- file.path(d, "system", "config.yaml")
    if (file.exists(config)) {
      root <- yaml::read_yaml(config)$root
      return(if (is.null(root) || !nzchar(root)) d else sub("/+$", "", root))
    }
    parent <- dirname(d)
    if (identical(parent, d)) return(NULL)
    d <- parent
  }
}

lock_tool_dir <- function(project_dir, tool, lock = NULL) {
  if (is.null(lock)) lock <- yaml::read_yaml(file.path(project_dir, "contract.lock.yaml"))
  entry <- lock$tools[[tool]]
  if (is.null(entry) || is.null(entry$version)) stop("the lock pins no version of ", tool)
  store <- Sys.getenv("AGENT_TOOLS", unset = "")
  if (!nzchar(store)) {
    root <- lock_machine_root(project_dir)
    store <- if (is.null(root)) "" else file.path(root, "system", "tools")
  }
  dir <- file.path(store, tool, "versions", entry$version)
  if (nzchar(store) && dir.exists(dir)) return(dir)
  if (!is.null(entry$path) && basename(entry$path) == entry$version) return(entry$path)
  stop(tool, " ", entry$version, " is in no tool store this run can see")
}
