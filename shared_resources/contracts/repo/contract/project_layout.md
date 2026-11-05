# Project Layout Contract

## The two project shapes

A project has one of two shapes, and every statement below holds in both. The paths
inside the analysis agent's workspace are the same either way; what differs is where
that workspace sits and where the other agents write.

* **One workspace.** Everything is under `project/workspace/`, and each other agent
  writes a folder reserved for it inside that tree.
* **One folder per agent.** Every agent of the project has a folder of its own, named
  after it, and everything an agent produces is in its `output/`. The analysis agent's
  workspace is `project/analysis/output/`; the five audit agents' results are
  `project/<agent>/output/`, and so are the review's, the presenter's, the project
  manager's and the RAFT assistant's.

`tools/paths.py` resolves either shape from a project root or from a workspace path,
and every tool here reads it rather than naming a path. An agent's own code asks the
same question in one call, `paths.for_agent(project, subtree)`, which returns the shape,
the project, the workspace, that agent's results folder and the review's; the same
answer comes from `python3 paths.py <project> --agent <subtree> --yaml` for code that
runs the tool instead of importing it. So neither a tool nor an agent has to know which
shape it was given, and none of them builds a path of its own.
Below, **the workspace** means `project/workspace/` in the first shape and
`project/analysis/output/` in the second.

## Required project locations

The physical host layout may vary. A compliant project must expose:

```text
project/
├── meta_data/
│   └── contract.lock.yaml
└── <the workspace>/
    └── scripts/
```

The workspace and its `scripts/` must exist before analysis begins.

`meta_data/` holds the files the Meta-Agent writes and that pin the project:
`contract.lock.yaml` and `agent_registry.yaml`, and any file added later. The project's
repository tracks it like the rest of the project, so a change to the lock is a commit with
its own history and no `.bak` copy is kept. A project whose manager has not moved these
files keeps them at the project root, and the contract's tools accept either place.

## Reserved project locations

These paths have defined meanings but do not need to exist until first use:

```text
project/
├── raft/                         # one directory per workflow run, outside the workspace
└── <the workspace>/
    ├── artifacts/
    ├── figures/
    ├── claims/                   # claims.yaml: the claims the analysis makes
    ├── dispositions.yaml         # WARN findings the user has decided the project accepts
    ├── sources.yaml              # where declared inputs outside the workspace came from
    ├── docs/                     # the project documents, which are outputs of the analysis
    ├── scratch/                  # the writing agent's temporary material, ignored by Git
    ├── references/
    └── data -> <lab dataset directory>
```

Each other agent's folder is reserved too, and holds what that agent produces: the five
audit subtrees, the review, the presentations, the project manager's plan and its
charts, and the RAFT assistant's reference for a workflow run. In a project with one
workspace they are inside it, as `audit/<subtree>/`, `scientific_context/`,
`presentations/`, `schedule/` and `pipeline/`; in a project with one folder per agent
each is that agent's `output/`. `tools/paths.py` names every one of them for a given
project, and an agent's channels are `comms/` in its own folder.

A project is not invalid merely because a reserved location has not yet been
created.

### A folder inside the project has one owning agent

Everything a reader needs about an analysis is in the analysis, so an agent that
writes a document about a project writes it into the project rather than into its
own repository. Two such folders are reserved, each written by one agent and
read-only to every other:

- **the project manager's plan and the charts generated from it**: `workspace/schedule/`
  in a project with one workspace, `project_manager/output/` in a project with one
  folder per agent.
- **the RAFT assistant's reference for the workflow run a project's results come from**,
  which names each process the run executes and what it does: `workspace/pipeline/`, or
  `raft/output/`. What a step is for in a given analysis is the analysis agent's to
  write, in its own documents.

A folder here is written by one agent. Nothing else of the writing agent's goes
into the project, and the rest of the project stays read-only to it.

### `raft/`: one directory per workflow run

A project whose results come partly from a workflow run keeps that run's own
directory under `project/raft/<run>/`, one per run, never reused: the assembled
workflow project as the workflow tool built it, its `main.nf` and loaded modules,
its working directory and logs, its trace files, and the package the tool writes
for the record.

It sits beside `workspace/`, not inside it, for four reasons that each hold on
their own.

- The run is **source data**: its outputs reach the analysis as declared inputs
  under `workspace/artifacts/`, with recorded checksums, naming the run directory
  by path. No audit reruns a workflow.
- It is **written by the user's host run**, not by an analysis script, so it is
  not content the analysis agent may write.
- It is **gitignored**: a working directory is many times the size of its input
  reads, and a repository is not where it belongs.
- The Reproducibility Audit **clones the workspace**. A run directory inside it
  would be cloned with it, or need a special case.

A project pins the workflow release it ran in `contract.lock.yaml`; the run
directory records what that release did. Neither replaces the other: the lock
says which code, the directory says what happened. An agent that diagnoses a
failed run reads this directory, and reads it read-only.

Source data live outside the repository. `workspace/data` is a symlink to the
lab dataset directory, so a script on the host reaches the data at
`file.path(workspace, "data")`. A container binds the dataset directory
read-only at the same path, over the symlink, so the script sees the same path
inside (`bindings.md`). Manifests declare source inputs relative to the artifact
(`../../data/<file>`), like any other input.

## Inbox: start-up instructions from the meta agent

`comms/inbox/` in the folder an agent writes (the analysis agent's workspace or its
own folder in the project; the agent's own repository for an evaluator that has not
moved) holds
instructions from the meta agent that the agent has not finished, one Markdown
file each, with a small header (`title`, `from`, `date`, `priority`). A
`SessionStart` hook in the workspace's `.claude/settings.json` prints every
pending file into the agent's context when a session starts. The agent does
those marked `priority: before-other-work` before any other work; when one is
done, it appends an `## Outcome` section and moves the file to `comms/inbox/done/`.
Only the meta agent adds files; the agent never deletes one and keeps its own
notes elsewhere.

`comms/outbox/` beside it goes the other way, to the meta agent only. An agent that meets a problem
outside its remit (a contract rule that does not fit, a package missing from the
image, a skill gap, an interface that keeps failing) writes one Markdown file
there, with a header (`title`, `from`, `date`, `kind: contract | image | skills |
interface | other`), and carries on without waiting. The meta agent reads every
agent's `comms/outbox/` when it runs, because it mounts every setup, and moves a
resolved file to `comms/outbox/resolved/` with a `## Resolution` section. No agent
binds the meta agent's own directories. Agents do not message one another: every
handoff between agents is a typed artifact (manifests, audit results, the review,
the mutation manifest), and a message that seems needed is a missing field in one of
those. Audit findings and scientific questions do not go in the outbox; they have
their own places. An agent that has not been moved yet keeps the same four
directories under the older name, `meta_comms/`, and every tool reads whichever of the
two names an agent has. None of the four directories is repository content: they are
runtime state between two agents, and the `.gitignore` lists the channels folder, as it
lists `claude_home/`, `image/`, and `*.sif`. No agent
repository holds an image; every agent runs from the pinned `.sif` by its host
path (`versioning.md`).

An artifact's data object (`data.<format>`) and a figure's rendered image are
not repository content either: the project's `.gitignore` lists
`workspace/artifacts/*/data.*` and `workspace/figures/*/figure.*`, and Git tracks
each one's manifest, README and characterization tables, whose checksums identify
it. A tracked output would reach the Reproducibility Audit's clone as
production's own file and be compared with itself (`reproducibility.md`,
"Rerun environment").

## State and control documents

A project keeps two kinds of non-scientific document, and they are placed
differently.

Agent operating rules belong at the workspace root: one `CLAUDE.md` per agent,
kept concise, importing the `communication-style` skill from `.claude/skills/`. An agent's
own rule file imports the tiers above it and holds nothing else; binds are listed in the
agent's `README.md` and `bindings.md`, not repeated in `CLAUDE.md`. An agent reads its
rules before it knows anything about the project's documentation layout.

The project's own rules are one file, `PROJECT_RULES.md` at the project root, which every
agent of the project reads and only the user and the meta agent write. A rule that holds
for one agent sits under that agent's heading in it. There is no rules folder inside an
agent's own folder: nine copies of one file, each opening with the same paragraph about
which tier it is and who writes it, is nine places to keep a project's vocabulary in step.

Project state documents, typically `ANALYSIS.md`, `DECISIONS.md` and
`QUESTIONS.md`, may live either at the workspace root or
under `workspace/docs/`. Both locations are compliant. A project should keep all
of them in one location and record which it uses, because evaluators find these
files by convention rather than by searching for them.

```text
workspace/
├── CLAUDE.md                  # the agent's one rule file, workspace root
└── docs/                      # project state documents, when the project
    ├── ANALYSIS.md            # keeps them here rather than at the root
    ├── DECISIONS.md
    └── QUESTIONS.md
```

### What `QUESTIONS.md` and `DECISIONS.md` hold

`QUESTIONS.md` holds every unresolved item, and each entry carries exactly one state:

- **Open** — the question stands and nobody has been asked.
- **Asked** — it has been put to the user and no answer has come back.
- **Punted** — the user had no view, or declined to decide. The entry records the date,
  what the analysis does meanwhile, and what would bring the question back.

A decided item leaves `QUESTIONS.md` and becomes an entry in `DECISIONS.md`, which is
the fourth state and the only place a decision is recorded. An answer that merely ends
repeated asking is not a decision and does not move an entry.

Whether an entry blocks work is a field on it, not a state: a question of any state may
or may not block. There is no separate file for held questions.

A punted entry records what would bring the question back in a field, `revisit`, whose
value is nothing in particular, a date, or the name of a step on the project's schedule.
A question tabled on purpose is not a hole in the plan and raises no warning until its
trigger arrives; one tabled until something that is neither a step nor a date is a
defect, because nothing would ever bring it back.

### Where the two documents are written

Both are written as YAML, at `docs/QUESTIONS.yaml` and `docs/DECISIONS.yaml`. A question
is an id, a state, who it was asked of, what it blocks, when to revisit it and its note.
A decision is a date, a title and its labelled paragraphs in the order the entry writes
them, which is usually question, decision, rationale and consequence but is not fixed at
four.

`docs/QUESTIONS.md` and `docs/DECISIONS.md` stay, generated from the YAML and never
written by hand, because the projects cite them by path: one cites `DECISIONS.md` in
1,681 files. Regenerate them after every edit to the YAML. A project that still holds
only the Markdown is compliant, and converts when its own agent does it.

## `workspace/scripts/`

Contains canonical deterministic analysis scripts.

Requirements:

- explicit inputs and outputs;
- documented execution order;
- scripts sufficient to regenerate scientific outputs without an agent;
- workflow engines should call the canonical scripts or equivalent shared
  deterministic functions rather than maintain a hidden second implementation.

This directory is required.

## `workspace/artifacts/`

Contains scientifically meaningful derived data objects.

Each primary data object receives its own artifact directory according to
`artifact_contract.md`.

Create this directory when the first contract-compliant data artifact is written.

## `workspace/figures/`

Contains contract-compliant figure directories according to
`figure_contract.md`.

Create this directory when the first contract-compliant figure is written.

## `workspace/presentations/`

Contains PowerPoint and other presentation outputs produced from the analysis,
one directory per deck with its `deck.yaml` (audience, claims shown, figures
shown, the building script; `presentation_provenance.md`), and `build/`, the
scripts that build the decks and the agent review bundle with their tests. These
belong to the presentation, not the analysis: they read the analysis's outputs
and produce none of its artifacts, so they sit here, where the presenter writes,
rather than in `workspace/scripts/`.

Create this directory when the first presentation is written.

## `workspace/docs/`

Contains durable supporting analysis documentation, and the project state
documents when the project keeps them here rather than at the workspace root.

Examples:

- method notes;
- analysis walkthroughs;
- data dictionaries;
- design notes;
- supporting scientific explanations;
- project-specific technical documentation.

Create this directory when such documentation is first needed.

Temporary material does not go here, however short-lived the reason: a handoff
from one session to the next, a running note, a to-do list, a draft of a letter,
a draft of a file that belongs elsewhere once it is right. Each goes in the
writing agent's `scratch/`. A documents folder a reader opens must hold what
stays true, and a handoff from three weeks ago reads as current documentation to
anyone who did not write it.

A letter or a file that arrived from someone else is not temporary material and
is not scratch. It is an input: `artifact_contract.md`, "a file that arrived
rather than being fetched", records it in `workspace/sources.yaml`, and what it
changed belongs in the project's documents.

## `<agent>/scratch/`

Contains the temporary material of the agent whose folder it is, and nothing
another agent or an audit reads.

Examples:

- a handoff between that agent's sessions;
- a running note or a to-do list;
- a draft of a letter, until it is sent;
- a scratch computation kept while the work is in hand.

It sits beside `output/` in that agent's folder, never inside it, so nothing in
it is an output, an input or evidence. The project ignores it in Git, and anyone
may empty it at any time: nothing a claim, a manifest, a result or a document
depends on may live there. In a project that keeps one workspace, it is
`workspace/scratch/`.

Create this directory when the first such file is written.

## `workspace/references/`

Contains external reference material used by the analysis.

Examples:

- papers;
- protocols;
- externally supplied method documents;
- reference PDFs;
- local copies of technical documentation when appropriate.

Create this directory when the first local reference is stored.

## `workspace/claims/`

Reserved for `claims.yaml`, the analysis agent's declaration of every claim the
project makes, with a stable ID (`C001`), a precise statement, and the artifacts
and figures it cites as evidence (`claims_contract.md`,
`schemas/claims.schema.yaml`). Claims are the unit the Statistical Validation
Audit, the Scientific Context Review, and the audit view work on. Create the
directory when the analysis first states a claim.

## The audit subtrees

Reserved for project-specific outputs written by independent audit agents: the five
subtrees `rationale`, `reproducibility`, `transforms`, `statistics` and `figures`. They
are `workspace/audit/<subtree>/` in a project with one workspace and that agent's
`output/` in a project with one folder per agent, and either way they are inside the
project, so that every output of a project, scientific or evaluative, is in the one
project folder.

A subtree may be created on first use. Audit code itself does not live there. The
subtree layout is defined in `audit_contract.md`, and `tools/paths.py` says where each
one is for a given project.

## The Scientific Context Review's folder

Reserved for the Scientific Context Review's report and the evidence it cites:
`workspace/scientific_context/`, or `science_context/output/`. The review is not an
audit: it relates the figures' findings to the literature and has no verifiable truth
to check against, so it keeps its own report shape
(`schemas/scientific-context-review.schema.yaml`) rather than the audit-result
schema, and its folder is its own rather than one of the audit subtrees.

Create this folder on the first review. Review code itself does not live there.

## Migration

Existing projects may keep legacy output directories.

- Preserve the current working analysis.
- Create compliant artifacts for new work.
- Migrate old outputs when revised or when they become dependencies of important
  new results.
- Label legacy/unverified results clearly until migrated.
