# RAFT Assistant Agent

Installs, configures and debugs RAFT/LENS workflows for the analysis agents. It
does not run them: the user starts the Nextflow driver on the host, so a run is not
confined to one node and no agent is granted direct access to the scheduler.

Its rules are in `CLAUDE.md`. The architecture is the Meta-Agent's
`docs/agent_architecture_spec.md`. The decisions behind this agent are in the
Meta-Agent's `docs/decisions.md`: RAFT and LENS are built fresh here and pinned per
project (D-109); this agent builds and debugs but runs no job (D-119); the user runs
the driver on the host as one short command (D-120); a run is source data, never
rerun by an audit (D-121); and this agent alone edits the canine LENS copy, in a
development clone (D-167).

## What it owns

- The RAFT and LENS installation, its configuration, and its documentation.
- A project's parameter files, and the one command the user runs.
- Its own tools and their tests.
- Changes to the Vincent lab's canine LENS copy and its canine Nextflow
  configuration, made only in the development clone and only as an inbox item
  commissions them, as the canine LENS rule in `CLAUDE.md` states (RAF-U11). The
  user cuts each release. The clone is bound read-write at its own host path
  (under "Binds").

## What it does not own

- The launcher the user invokes, and anything a run binds: the pinned read-only
  workflows release (RAF-B03).
- When a change in the development clone becomes a release a run names.
- Anything inside a project's `artifacts/`, `figures/`, `claims/` or `scripts/`.
- Which arms of a pipeline a project should run, and what its results mean.

## Layout

```text
<setup>/
├── CLAUDE.md              # the agent's rules
├── README.md              # this file
├── DSB_README.md          # the exact host paths and run command (gitignored)
├── .claude/
│   ├── settings.json      # the SessionStart hook; subagents denied
│   ├── hooks/             # installed by the Meta-Agent's tools/inbox.py --install
│   └── skills/            # symlinks into the shared collection at /skills, except
│                          #   raft-methods/, this agent's own methods, committed here
├── meta_comms/            # inbox from the Meta-Agent, outbox back (gitignored)
├── scratch/               # a session's temporary files, never /tmp (gitignored, D-178)
├── tools/                 # the agent's own tested code
└── tests/
```

## Binds

Inside the container:

| path | holds | mode |
|---|---|---|
| `/workspace` | this setup | read-write |
| `/project/workspace` | the project it is preparing a run for | read-only |
| `/project/workspace/pipeline` | the pipeline reference this agent writes for the project's readers | read-write |
| the dataset's own path | the project's raw data | read-only |
| each prior input's own path | data of an earlier project this one reuses | read-only |
| `/references` | the Vincent lab's reference root | read-write |
| `/skills` | the shared skills collection | read-only |
| `/jobs` | the job system | read-only |
| the workflows releases' own host path | the pinned RAFT/LENS releases, one `versions/<version>/` each (D-193) | read-only |
| the development clone's own host path | the canine LENS development clone (RAF-U11) | read-write |
| `/project/raft` | the project's RAFT run directories, which the user's assembly writes (D-191) | read-only |

A data location is bound at the same path inside the container as on the host, so a
parameter file this agent writes names the path the user's driver will use. The
exact host paths, and the interactive `apptainer` command with these same binds,
are in `DSB_README.md`, which is not committed.

`/references` is the one place outside this repository the agent writes, and only
where a build has been asked for (D-124). The startup guard refuses to write in it
unless the user has placed `.allow_agent_work` there, so the permission is granted
by a deliberate act and taken back by removing one file.

`/contract` (RO) is the contract the project's lock pins, and `/project/contract.lock.yaml`
(RO) is a copy of that lock, as the presenter has them.

## Image

The agent runs in the shared `agent_base` image. It has no RAFT toolchain of its
own: the install that matters is the one on the host, which runs the
workflow, and a second copy in this container would be an install the agent could
debug instead of the one that failed (D-123). Once a pinned `workflows` release
exists it is bound read-only at its host path, and `raft` and `nextflow` are
invoked from there. From v0.1.1, `nextflow` and `java` ran here but `raft` did not:
that release's venv used the host's `/usr/bin/python3` (3.9), and this image has
Python 3.14 at that path. A release cut since carries its own Python 3.9.25, and `raft`
1.5.2 runs here from its `env/venv` (2026-10-17, from the unfinished `v0.1.2`).

A dependency the agent needs and cannot reach is an outbox item, never a run-time
install.
