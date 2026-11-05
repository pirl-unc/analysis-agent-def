# Analysis Agent Contracts

Versioned interface between a project-specific analysis agent and independent evaluators.

This repository defines what a compliant analysis project must expose, not how the analysis is performed.

## Core principles

1. The project pins only the shared resources that can change its generated analysis outputs: this contract, the agent image and the shared software the scripts call. Skills and evaluators are not pinned.
2. Completed analyses must be reproducible without invoking an agent.
3. Scientifically meaningful derived data are first-class artifacts with provenance.
4. Important figures are first-class artifacts with provenance.
5. Audit agents evaluate production work rather than contribute to it.
6. SHA-256 is the default persistent artifact identity.
7. Important claims should be traceable to figures, artifacts, and audits.

## Required project-side locations

A compliant project must have:

```text
project/
├── meta_data/
│   └── contract.lock.yaml
└── workspace/
    └── scripts/
```

`workspace/` and `workspace/scripts/` must exist before analysis begins.

## Reserved locations

The following have defined meanings but do not need to exist until first use:

```text
project/
└── workspace/
    ├── artifacts/
    ├── figures/
    ├── claims/                   # claims.yaml: every claim, with a stable ID
    ├── presentations/
    ├── docs/
    ├── references/
    ├── audit/
    │   ├── rationale/
    │   ├── reproducibility/
    │   ├── transforms/
    │   ├── statistics/
    │   └── figures/
    ├── scientific_context/
    ├── meta_comms/               # inbox/ and outbox/, the channels with the meta agent
    └── data -> <lab dataset directory>
```

`meta_comms/inbox/` and `meta_comms/outbox/` are the two channels between an agent and the meta
agent; both are gitignored runtime state (`contract/project_layout.md`).

Agent operating rules, one `CLAUDE.md` per agent importing the `communication-style`
skill from `.claude/skills/`, belong at the workspace root. Project state documents such as
`ANALYSIS.md`, `DECISIONS.md` and `QUESTIONS.md`
may live either at the workspace root or under `workspace/docs/`. Both are
compliant, and a project should record which it uses.

`workspace/docs/` is for durable supporting analysis documentation, and for the
project state documents when the project keeps them there.
`workspace/references/` is for papers, protocols, external reference material,
and similar sources kept with the project.

Audit directories are created when the corresponding audit first runs, and
`workspace/scientific_context/` when the Scientific Context Review first runs.
The review is not an audit; see `contract/audit_contract.md`.

Legacy projects may retain older output directories during migration.

## Validation

```bash
python -m pip install -r requirements-dev.txt
python tools/validate_project.py /path/to/project
```

The validator checks the required paths and, where the project keeps one, its
`workspace/dispositions.yaml`. An unused reserved directory does not need to be
created in advance.

```bash
python tools/validate_project.py /path/to/project --digest figures F14c F-F14c-points-D
```

prints the digest of that check's question, which is what a disposition records.
