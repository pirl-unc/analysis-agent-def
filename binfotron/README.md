# binfotron maintainer

The agent that maintains and extends the binfotron R package: the lab's upper-level
bioinformatics functions, which the analyses call for gene signature scores, repertoire
diversity and the figures over them.

It belongs to no project. Its question, its boundaries and its interfaces are
`rules/AGENT_TYPE_RULES.md`; its binds are written out in the Meta-Agent's
`agent_registry.yaml` and printed by `launch_agent.py binfotron --print-binds`.

## What is where

```text
<domain definitions>/binfotron/
├── rules/AGENT_TYPE_RULES.md   its question, boundaries and interfaces
├── THIS_AGENTS_RULES.md        what this agent has decided for itself
├── package/                    its clone of the GitHub repository (untracked)
├── lib/                        code it reuses across its own work, with tests
├── docs/                       which functions are tested, and which project calls each
├── comms/                      its inbox and outbox (untracked)
└── scratch/                    temporary work (untracked)
```

## Where the package lives

* **Source:** the GitHub repository, which the user pushes and tags. This agent commits
  in its clone and never pushes.
* **Released:** one directory per version in the shared tool store, installed inside the
  image the projects pin, with a `BUILD.yaml` beside it.
* **Pinned:** each project's `contract.lock.yaml` names the version that project used,
  under `tools:`, as it names every other shared tool.

A release reaches an analysis at that project's next session, with no image rebuild,
because the package compiles nothing (`ARC-CS16`, `ARC-CS17`).
