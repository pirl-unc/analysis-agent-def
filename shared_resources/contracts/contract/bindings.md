# Logical Bindings and Access Modes

Host paths may differ. These are logical access expectations.

## The two project shapes

The tables below are the logical paths of a project with one workspace
(`project_layout.md`). A project with one folder per agent binds the same things at
different paths, by one pattern that holds for every agent of the project:

| Logical path | Access | Purpose |
|---|---:|---|
| `/project` | RO | the whole project around the agent: every other agent's `output/` is readable and none of it is this agent's to write |
| `/project/<agent>` | RW | this agent's own folder, and its working directory: its `output/`, its channels, its scratch |
| `/project/<agent>/rules` | RO | the project's rules for this agent, which the user and the meta agent write |
| `/general_rules`, `/agent_rules` | RO | the rules every agent follows, and the rules of this agent's type |
| `/agent_lib/lib`, `/agent_lib/tools` | RW | an evaluator's own helpers and tools, which no project pins; the analysis agent has none, because code that computes a result must be something a lock can name |
| `/project/contract.lock.yaml`, `/contract`, `/skills`, `/claude_home`, the dataset and the shared tool store | as in the tables below | unchanged by the shape |

So an audit agent writes its results in its own folder, `/project/<agent>/output/`,
rather than in a subtree of the analysis agent's workspace, and the review writes
`/project/science_context/output/`. Each destination is bound once, the narrower binds
after the wider ones, because a second mount at a destination that is already bound is
refused and the first one stands.

## Analysis agent

| Logical path | Access | Purpose |
|---|---:|---|
| `/workspace` | RW | canonical scripts, artifacts, figures, presentations, docs |
| the dataset directory, at its own host path | RO | source project data; the project's `workspace/data` symlink then resolves in the container as on the host, and scripts use `file.path(workspace, "data")`. Never bind at `/workspace/data`: once `/workspace` is bound that path is the symlink, Apptainer resolves a symlinked destination before mounting, and the mount is silently dropped |
| `/contract` | RO | project-pinned contract version folder |
| `/skills` | RO | the shared skills collection's one checkout, not pinned; `workspace/.claude/skills/<name>` links into it |
| the shared tool store, at its own host path | RO | the established tools a canonical script runs directly, each at `<tool>/versions/<version>/` as the lock's `tools` section names it (`versioning.md`). Bound at its host path, not a container path, so the one path in a script resolves in all four of its runs |
| `/contract.lock.yaml` | RO | a copy of the project's lock, taken by the run command at launch and bound as a single file, so the startup guard can check the contract and image versions. A bind of the project's own file goes stale (`ESTALE`) when the host replaces the file mid-session, as a repin does; a session works against the lock it started with |
| `/jobs`, `/jobs/spool/<agent>` | RO, RW | the job system and this agent's own request folder, when the agent submits batch work (the jobs repository's README) |
| `/claude_home` | RW | agent runtime/configuration state |

The analysis agent should not require write access to raw source data.

## Audit agents

Audit agents should see the analysis read-only and write only to their own audit subtree.

| Logical path | Access | Purpose |
|---|---:|---|
| `/project/contract.lock.yaml` | RO | a copy of the lock, taken by the run command at launch and bound as a file (see the analysis agent's row) |
| `/project/workspace` | RO | the project's workspace; the project root itself is never mounted, so `claude_home/` and `.git/` are not visible to an evaluator |
| the dataset directory, at its own host path | RO | source project data; `/project/workspace/data` is the project's symlink and resolves to it. Manifests declare inputs relative to the artifact (`../../data/...`) |
| `/contract` | RO | the version folder named in the project's lock |
| `/skills` | RO | the shared skills collection's one checkout, which the audit agent selects from |
| the shared tool store, at its own host path | RO | the established tools a canonical script runs directly, each at `<tool>/versions/<version>/` as the lock's `tools` section names it (`versioning.md`). Bound at its host path, not a container path, so the one path in a script resolves in all four of its runs |
| `/project/workspace/audit/<agent_subtree>` | RW | the agent's own results and verification evidence; `/project/<agent>/output` in a project with one folder per agent |
| other audit subtrees | RO when needed, otherwise not mounted | |
| `/workspace` | RW | the audit agent's own repository: instructions, helpers, skill links |
| `/jobs`, `/jobs/spool/<agent>` | RO, RW | the job system and the agent's own request folder, for the auditors that recompute in batch |
| `/claude_home` | RW | agent runtime state |

The reproducibility verifier alone gets a place to run the analysis, because the
production workspace is read-only to it and it must not rerun scripts around the
production artifacts (`reproducibility.md`, "Rerun environment"):

| Logical path | Access | Purpose |
|---|---:|---|
| `/rerun` | RW | a clone of the project repository, one per project, kept between sessions: the run command resets its tracked files to production's HEAD and removes untracked files, keeping the gitignored outputs of the clone's own earlier reruns so that only steps no longer current rerun; the scripts run here and write their artifacts and figures here |
| the dataset directory, at its own host path | RO | the clone's `workspace/data` symlink resolves to it as production's does |
| the shared tool store, at its own host path | RO | the clone's scripts run the same tool versions production's lock names; without it a rerun of a step that calls one cannot start |
| `/project/contract.lock.yaml`, `/project/workspace` | RO | production, for the comparison only |
| `/project/workspace/audit/reproducibility` | RW | the result, the clone's manifests, run logs, and the comparison table; `/project/reproducibility/output` in a project with one folder per agent |

Examples:

- reproducibility verifier runs the scripts in `/rerun` and writes `/project/workspace/audit/reproducibility`;
- transformation verifier writes `/project/workspace/audit/transforms` (artifacts and figure data);
- figure verifier writes `/project/workspace/audit/figures` (rendered figures);
- statistical verifier writes `/project/workspace/audit/statistics`.

## Scientific Context Review

The reviewer sees the figures read-only and writes only its own directory. It does not see the audit subtrees.

| Logical path | Access | Purpose |
|---|---:|---|
| `/project/contract.lock.yaml` | RO | a copy of the lock, taken at launch and bound as a file |
| `/project/workspace` | RO | the project's workspace; the project root itself is never mounted, so `claude_home/` and `.git/` are not visible to an evaluator |
| `/contract` | RO | the version folder named in the project's lock |
| `/skills` | RO | the shared skills collection's one checkout, which the reviewer selects from |
| `/project/workspace/scientific_context` | RW | the review report and its evidence; `/project/science_context/output` in a project with one folder per agent |
| the audit subtrees | not mounted | the review must not read the audits |
| `/workspace` | RW | the reviewer's own repository: instructions, helpers, skill links |
| `/claude_home` | RW | agent runtime state |

Literature access (network or a local reference store) is granted as the reviewer's own specification allows.

## Meta agent

The meta agent needs broad visibility because it evaluates the workflow as a whole.

Recommended:

| Logical area | Access |
|---|---:|
| project source data | RO |
| project workspace/scripts/artifacts/figures/presentations | RO |
| project audit outputs and the scientific context review | RO |
| the pinned contract and its canonical repository, and the skills collection | RW |
| current audit, Loki, Heimdall, and scientific-context agent definitions and skills | RO or RW as its specification allows |
| project configuration: `contract.lock.yaml`, README, agent operating rules, `workspace/.claude/skills/` links | RW |
| shared agent images (`agent_resources/images/`): definitions and built files | RW; no other agent mounts this directory |
| relevant environment/image specifications | RO |

The meta agent maintains the machinery around the science, not the science. It
may change what a project pins, mounts, and instructs its agents to do, but it
writes **no scientific outputs** (the workspace's `scripts/`, `artifacts/`, `figures/`
and the presentations), **no audit result** and **no review**, wherever the project's
shape keeps them. Findings and
recommendations that are not configuration changes go outside the project.

## Loki

Loki must never mutate the real project.

| Logical area | Access |
|---|---:|
| clean project | RO |
| source data | RO |
| pinned contract | RO |
| disposable mutation workspace | RW |
| private mutation manifest | RW; beside the copy, never inside it |

Auditors then bind the disposable mutated project using the same logical paths and permissions used for real projects.

## Heimdall

Heimdall receives:

- Loki's private mutation manifest: RO;
- audit outputs from the mutated project: RO;
- each auditor's `evaluation/` directory: RW, the only part of an auditor it binds, where it writes one evaluation record per scored run;
- its own repository, where the scorecard lives: RW.

## Principle

Evaluation agents may evolve independently of the project. They inspect the project's pinned contract and adapt to it. Their own Git commit is recorded in their output for traceability, but is not a project dependency.
