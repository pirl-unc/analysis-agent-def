# The analysis domain's agent definitions

The agents that do and check bioinformatic analysis: what each one is, the rules it
follows, and the code it runs. One repository, beside the general one (`meta/`), which
every machine clones and which defines the agent types every domain uses. A machine that
runs no analysis does not clone this.

Nothing here is a project. A project lives in `analyses/<project>/`, one repository each,
and holds one folder per agent of it; what an agent of a project reads from here is bound
read-only into its session, and the rows that do it are in that project's own
`meta_data/agent_registry.yaml`.

## Layout

```text
analysis_agent_def/
├── shared_resources/
│   ├── contracts/                the Analysis Contract: its repository and its released
│   │                             versions, which every project's lock pins one of
│   ├── agent_analysis_r/  _py/  _sh/   the three deterministic libraries
│   ├── diagrams/                 the two charts of the architecture, each generated from
│   │                             its own schedule document; the HTML and PDF are not tracked
│   └── DOMAIN_RULES.md           a layer of the unfinished rule split, not in force
├── analysis/                     the agent that does the analysis
├── presenter/                    the decks and the documents beside them
├── raft_run_designer/            the LENS and RAFT run recipes
├── science_context/              the Scientific Context Review
├── statistics/  rationale/  reproducibility/            three of the five audits
├── transformation_fidelity/  figure_fidelity/           the other two
├── gamer/                        the drill agent's code
├── project_manager/              what this domain adds to the types meta defines: the
├── communicator/                 third rule layer of each, in rules/DOMAIN_TYPE_RULES.md,
├── loki/                         and the tools and records that are this domain's
├── heimdall/                     (Loki's R library; Heimdall's trust records)
├── raft_assistant/               a specialist that works in this folder: its rule file,
│                                 its notes and its tools are tracked, its sessions are not
└── tools/                        the tools this domain's work needs, which the Meta-Agent
                                  runs: the audit dispatch, the stale-audit list, the
                                  review list, the reference builders and the image repin
```

## A type folder

One folder per agent type, with the same parts wherever they apply:

* `rules/AGENT_TYPE_RULES.md`: what holds for every agent of that type in this domain, read-only to the agent. For a type `meta/agent_def/` also defines, this folder holds `rules/DOMAIN_TYPE_RULES.md` instead: the third layer, under the general rules and the generic type's.
* `lib/`: the code the agent imports, read-only to it.
* `tools/`: what it runs from a command line, with the self-tests that must pass before it works.
* `tests/`: the suite that holds the type's behaviour, where it is separate from `tools/`.

The Meta-Agent writes all of it. An agent proposes a change through its project's manager,
and code an agent wrote for one project stays in that project until it is decided to hold
for every project of the domain.

## The charts

`shared_resources/diagrams/analysis/` draws the analysis and its audits;
`shared_resources/diagrams/adversarial_loop/` draws Loki, Heimdall and the Meta-Agent
around them. Each is generated from its own schedule document; the block that rewrites
both is in `meta/README.md`, under "The charts".
