# Shared Deterministic Software

Some of what an analysis or an audit does needs no judgment: reading and writing
an artifact, validating a manifest, normalizing a count matrix by a stated rule,
summarizing a table. Such an operation belongs in ordinary tested code that every
project calls, so that it is written once, tested once, validated once, and
recorded in provenance by version. This document says how a project pins that
code, how a script loads it, how an artifact records it, what a validation record
is, and what an auditor may and may not do with it. The architecture that owns
the code is the Meta-Agent's (`agent_architecture_spec.md`, "Shared deterministic
software"); this contract owns the interfaces.

Shared software is not a skill. A skill (`/skills`) describes a procedure or a
way of reasoning an agent follows; shared software performs an operation without
an agent. The two are versioned and pinned separately.

## Three repositories

| Repository | Language | Mounted at | Loaded how |
|---|---|---|---|
| `agent_resources/agent_analysis_r` | R package `agentanalysis` | `/software/r` | `library(agentanalysis, lib.loc = "/software/r/library")` |
| `agent_resources/agent_analysis_py` | Python package `agent_analysis` | `/software/py` | `/software/py/src` on `PYTHONPATH` |
| `agent_resources/agent_analysis_sh` | shell and orchestration utilities | `/software/sh` | `/software/sh/bin` on `PATH` |

Each has the contract's own layout (`versioning.md`): a `repo/` development
checkout and one version folder per release under `versions/vX.Y.Z/`. A
release of the R package is installed, by a job in the pinned `agent_r` image,
into `versions/vX.Y.Z/library/`, and leaves with the version folder; the other
two run from their version folder as they are. Dependencies come
from the image: a shared function may use only packages the pinned image holds,
and a new dependency is an image release first.

The four run styles (`reproducibility.md`) hold: a script that loads shared
software works unchanged in the agent's session, as a batch job, in the image
from a host shell, and in RStudio on the host. Inside a container the mount is
`/software/<name>`; on the host it is the `path` the lock records. The project's
`lib/contract.R` (or its Python equivalent) resolves which applies, the same way
it resolves the contract's own tools, so no script names a host path.

## The lock

`contract.lock.yaml` gains an optional `software` map, one entry per repository
the analysis calls (`contract-lock.schema.yaml`):

```yaml
software:
  agent_analysis_r:
    version: v0.1.0
    commit: 0123abcd
    path: /host/path/agent_resources/agent_analysis_r/versions/v0.1.0
```

It is pinned for the same reason the contract and the image are: a
change in it changes what the scripts produce. A project that calls no shared
software has no `software` entry. A release is removed only when no listed
project pins it, by the Meta-Agent's rule for every versioned resource.

## What an artifact records

An artifact or figure that a shared function helped produce lists it in the
manifest's `software` block, which already exists for packages, with the
repository's package name, the release, and the exact commit, and, when the
manifest can say so, the functions called:

```yaml
software:
  - name: agentanalysis
    version: v0.1.0
    source_commit: 0123abcd
    functions: [normalize_counts]
```

The Reproducibility Audit compares these entries with the lock, as it compares
`generated_by.image`.

## Validation records

A shared implementation carries evidence that it was checked against something
independent of it, so that later audits can rely on the check instead of
repeating it. The evidence is a validation record (`validation-record.schema.yaml`),
one YAML file per record under the repository's `validation/`, never edited: a
later check is a new record naming the one it supersedes.

A record ties the check to the implementation actually checked: the source
file's path and sha256, the release, and the commit. It names who checked it
(never the session that wrote the code), the method (an established package's
result on the same input, an independent reimplementation, synthetic data with a
known answer, or prior audited outputs), what was compared, and the numbers.

`tools/validation_status.py <repository>` reads the records and reports each
source file as `validated` (a PASS record whose checksum matches the file now),
`changed_since_validation`, `failing`, or `never_validated`. A release of a
shared software repository is made only when every source file is `validated`;
the check runs from the release procedure and from the Meta-Agent's state. A
change to a validated file, however small, returns it to `changed_since_validation`
until a new record covers the new checksum.

## Audit independence

An auditor never establishes that a step was done correctly by calling the same
shared implementation that did it; that shows determinism, not correctness
(`audit_contract.md`, method `same_implementation`). Two things it may do:

- check the step with independent code, as it does for any step; or
- when the artifact's `software` entry names an implementation whose exact
  version and checksum a PASS validation record covers, cite that record: the
  check's method is `validated_implementation`, its `validation_record` names the
  record, and the check confirms that the artifact's entry matches the record's
  version and commit and that the step's declared parameters are the ones the
  record's method covers. Such a check may PASS. It may not be the only check on
  a subject when the step's parameters differ from those validated.

Shared software may serve an auditor for what is not under audit: reading
artifacts, validating manifests, writing its result. The auditors' own helper
code stays their own, so that the verification path and the production path
share nothing that is being checked.

## Prefer what exists

Before a function is added to a shared repository, an established CRAN,
Bioconductor or PyPI package that already does the operation adequately is used
directly. A wrapper is added only for contract compliance, provenance capture,
safer defaults, standardized I/O or clearer errors, and the validation record of
a wrapper names the wrapped package as its reference.
