# Contract Versioning

Projects pin the shared resources that can change what the analysis generates: this contract, the agent image the analysis runs in, the shared software the scripts call (`shared_software.md`), and the established tools in the shared tool store that the scripts run directly. The contract and the shared software are versioned Git resources with the layout below; the image is a built Apptainer file identified by name, version, and checksum; a tool is one immutable version directory in the store. All are recorded in the same project lock.

The shared skills collection is not pinned. A skill tells the analysis agent how to work; the scripts it writes are what reproduce the analysis. Every agent binds the collection's one checkout read-only at `/skills`, and the lock records only which skills the analysis agent has installed.

Audit, meta, Loki, and Heimdall implementations are evaluators and are not part of the project's analytical state.

## Recommended deployment

Keep the contract repository and its version folders together:

```text
agent_resources/
└── contracts/
    ├── repo/                       # normal development checkout
    │   └── .git/
    └── versions/
        ├── v0.1.0/                 # plain copy of tag v0.1.0
        ├── v0.2.0/
        └── ...
```

A release tags the commit and exports the tag into its folder, recording the commit
beside it. `tools/release.sh` does that, and refuses to tag a dirty tree, a version
already released, a changelog whose newest entry is not this version, a file changed
since the previous tag that the entry names nowhere, or a tree whose tests fail:

```bash
cd agent_resources/contracts
bash repo/tools/release.sh            # releases the version in repo/VERSION
bash repo/tools/release.sh --check    # every check, nothing changed
```

The version to release is decided before it runs: the script never edits `VERSION` or
`CHANGELOG.md`, and it touches no project lock.

Two projects can then simultaneously mount different contract versions.

A version folder is a copy, not a Git worktree. It needs no Git to read, it moves to
another cluster as ordinary files, and a Git of any version can open the repository.
Drift is checked by comparing the folder with its commit (`git --work-tree=<folder>
diff --name-only <commit>`), which is what the generated system state does.

Keep a version folder only while some project pins that version. When the last
project moves on, remove the folder; the release tag in `repo/` keeps the version
recoverable.

## Project lock

Each project stores `contract.lock.yaml`. Its `contract` section contains at minimum:

- semantic version/tag;
- exact Git commit.

Its `skills` section, present once the analysis agent uses shared skills, contains
only `selected`: the skill names installed for the analysis agent, each installed
as `workspace/.claude/skills/<name>` linking to the collection mounted read-only
at `/skills`. It names no version or commit, because the collection has none.

Its `tools` section, present once a canonical script runs an established tool
from the shared tool store (`agent_resources/tools`), has one entry per tool,
keyed by the tool's own lower-case name:

- `version`: the version directory the scripts call, for example `v2.27.5`.

A lock writes no host path for a tool. The store's location belongs to the machine and
moves with it, so a script finds the version directory with `tools/lock_paths.py` or
`tools/lock_paths.R`, which read it in this order: `AGENT_TOOLS`, which the launcher
and the job system set in every container that binds the store; the machine's
`system/config.yaml` found above the project folder, whose `root` holds
`system/tools`, for a run on the host; and the entry's own `path`, which a lock
written before this rule still carries. A script names no store path of its own.

Each tool in the store is its own versioned resource: `<tool>/repo/` holds its
build recipes and `<tool>/versions/<version>/` holds a built tree with a
`BUILD.yaml` recording the source, the checksum of every file an analysis
executes, the date, and the project and step that asked for it. A version
directory is immutable, so the lock names the directory and the checksums stay
in the one place that cannot drift from the files they describe.

The store is bound read-only at its own host path rather than at a container
path, because a canonical script must resolve one path in all four of its runs
and a container path exists in only two of them. Every agent that runs or
reruns a canonical script binds it, the Reproducibility Audit's clone included.

Adding a tool, or moving a project to a newer version of one, is a change in
what the scripts execute. It is not routine maintenance in the sense the image
paragraph below describes.

Its `image` section, present once the analysis runs in a shared agent image,
contains:

- `name`: the image, for example `agent_r`;
- `version`: the build the analysis runs in;
- `file` and `sha256`: the built `.sif` and its checksum;
- `software_sha256`: the checksum of the image's software record (below), once
  the image writes one.

An image has two layers. The software layer is what determines an R-derived
result: the R version, the Bioconductor release, and every package. The harness
layer is everything the agent runs under but the scripts never read: the agent
runtime, the startup guard, its hooks and settings. Only the software layer is
the reproducibility identity. An image records that layer at build in
`/etc/agent_software.yaml` (every interpreter and every installed package with
its version, in a fixed order), and the same text is kept beside the built
`.sif` as `<image>.software.yaml`, so the record can be read and checksummed
without opening the image. A rebuild that changes only the harness layer
produces an image with a new `sha256` and the same `software_sha256`.

Repinning a project to a new image is routine maintenance and by itself calls
for no rerun. Artifacts made under an earlier image stay reproducible while the
software record is the same; the reproducibility verifier compares software
records, not image checksums (`reproducibility.md`, "Image and software
record"). A rerun happens when the software record differs, or when the user
orders one.

Images follow the same `repo/` + `versions/` pattern in
`agent_resources/images/`, with the built `.sif` files inside the version's
folder; only the meta agent mounts the directory, and agents are launched from
the built file by its host path. An image records its own name and version in
`/etc/agent_image.yaml`, and the guard at startup warns when the lock pins a
different version of that image. Base images that evaluators run in (no R) are
not pinned.

A project whose results come partly from a workflow run pins the workflow
release that run executes, in the lock's `workflows` section: the release
version, the commit of the fork-point table of module repositories and tags it
was cut from, and the host path of the release. Two fields say where each commit
can be resolved: `repository` is the workflow repository the release was built
from, and `table_repository` is the repository that holds the fork-point table,
which is kept by the agent that cuts the releases and is not the same place. A
lock that names a `table_commit` and no `table_repository` leaves a reader unable
to resolve it. The release is the user's to cut
and the run is the user's to start, and a run binds the release at its own host
path, because the release records that path inside itself. Without the pin, the
modules a run executes are recorded only in the run's own provenance, and no
lock says which release the project's results came from.

`schemas/contract-lock.schema.yaml` defines the file; `examples/contract.lock.yaml`
shows a complete one. The exact commits and the checksum are authoritative.

## Compatibility

Evaluators should:

1. read the project's `contract.lock.yaml`;
2. load or inspect the corresponding contract;
3. adapt their expectations to that contract version;
4. record their own evaluator Git commit in their output.

## Contract changes

Use semantic versioning.

- PATCH: clarifications or backward-compatible schema changes.
- MINOR: backward-compatible additions.
- MAJOR: incompatible changes to required layout/schema/semantics.
