# agent_analysis_r: the shared R package `agentanalysis`

Deterministic operations that analyses and audits perform without judgment,
written once here, tested, validated against independent references, and
recorded in provenance by version. The rules are the contract's
`shared_software.md`; the architecture is the Meta-Agent's
`agent_architecture_spec.md`, "Shared deterministic software". The Meta-Agent
stewards this folder: it decides what comes in (a determinization review
across projects), and writes or takes over the code.

This is a folder of the analysis domain's agent definitions, not a repository of its
own, and it cuts no versions (`MQ96`). A project that needs the package gets it
installed into the `agent_r` image, so the image's software layer is what pins it and
what a result's provenance records; the two sibling libraries for Python and shell
retired with the same decision.

Not a skill: a skill describes a procedure an agent follows; a function here
performs an operation without an agent. Not a place for a reimplementation:
when a CRAN or Bioconductor package already does the operation adequately, the
function here wraps it for contract compliance, provenance, safer defaults or
standardized I/O, and its validation record names the package as the reference.
Dependencies come from the pinned `agent_r` image; a new one is an image release
first.

## Intended location

```text
analysis_agent_def/shared_resources/agent_analysis_r/
├── .allow_agent_work
└── repo/                    # the source: DESCRIPTION, R/, tests/testthat/, validation/
```

The package reaches an analysis through the `agent_r` image: the image definition
installs it, and the image version a project pins in `contract.lock.yaml` is what pins
the package with it. A script loads it as it loads any other library the image carries,
`library(agentanalysis)`, with no path of its own to resolve.

## Layout of the checkout

- `R/`: one file per operation or small family; every exported function
  documented with roxygen.
- `tests/testthat/`: automated tests, run by `R CMD check` or
  `Rscript -e 'testthat::test_local()'` in the `agent_r` image.
- `validation/`: validation records (`README.md` there), one per check, tied to
  the source file's checksum. `python3 /contract/tools/validation_status.py .`
  says what is covered. Nothing is released while a source file is not
  `validated`.
- `VERSION` and `CHANGELOG.md`: the package version the image installs, which the image
  definition names, and what changed in it.

## What an artifact records

`agentanalysis_version()` returns `name`, `version` and `source_commit`, which
`write_artifact()` in the project's `lib/contract.R` puts into the manifest's
`software` block beside the functions called.

## Changelog

- **unreleased.** Seeded: the package skeleton, `agentanalysis_version()`, its
  test, the validation layout, the release script. No operation yet; the first
  candidates are named in the Meta-Agent's registry ("Shared deterministic
  software").
