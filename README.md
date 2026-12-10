# The analysis domain's agent definitions

The agents that do and check bioinformatic analysis: what each one is, the rules it
follows, and the code it runs. One repository, beside the general one (`meta/`), which
every machine clones and which defines the agent types every domain uses. A machine that
runs no analysis does not clone this.

Nothing here is a project. A project lives in `analyses/<project>/`, one repository each,
and holds one folder per agent of it; what an agent of a project reads from here is bound
read-only into its session, and the rows that do it are in that project's own
`meta_data/agent_registry.yaml`.

## How the work flows

One agent does the science. Five audits check it, each on its own question, by reading the
artifacts, figures and claims it leaves behind and never by talking to it. A review places
the claims in the literature, and a presenter builds the decks, carrying each claim no
further than its audit status allows. A manager decides what runs next.

![The analysis and its audits: the project manager commissions the analysis; the analysis agent prepares the run with the RAFT assistant, then analyzes what came back; five audits read the result in parallel; the Scientific Context Review and the Presenter report it; the Resource Audit tunes the settings it ran under](shared_resources/diagrams/analysis/ANALYSIS.png)

Each column is a stage, not a date; steps in one column can run at the same time. The
chart is drawn from `shared_resources/diagrams/analysis/schedule/SCHEDULE.yaml`, which
also holds, for every step, what it reads, what it changes and what it writes. The block
that redraws it is in `meta/README.md`, under "The charts".

## The agents

Each heading is one agent type. The question under it is the one the agent answers; the
lines after it say what the agent reads, what it writes, and what it is kept from. Every
agent of a project has a folder of its own there and writes nothing outside it.

### Project manager (`project_manager/`)

*What is next, what is it waiting on, and what did it produce?*

* Keeps one project's plan: the schedule, the chart drawn from it, the open questions
  and the settled decisions. It is the only writer of the schedule.
* Reconciles every row of the plan against what the project has actually produced, and
  starts the sessions the plan calls for through the job system.
* Commissions a step whose whole value is that it reads finished work, the audit round,
  the context review and the deck, when that work is in its final shape and not before.
* Does no science and no audit. The folder here holds this domain's layer of its rules,
  the list of audits that are stale, and the tools that dispatch an audit round and
  draw the review sheet.

### Analysis agent (`analysis/`)

*What goes in, under what configuration, what came back, and what may be claimed of it?*

* The one place the project's science is performed, before the workflow runs and after
  it. Every result comes from a canonical script that regenerates it, so the finished
  analysis reproduces without the agent.
* Before the workflow: reads the data as delivered, settles the samples and their
  groups, chooses the reference and writes the run's configuration.
* After the workflow: produces the artifacts, the figures, the manifest beside each one
  that records what it read and wrote, and the claims, each a numbered statement with
  the evidence it rests on.
* Audits nothing of its own. The folder here holds only its type rules: its code is each
  project's own, and the shared libraries under `shared_resources/` are what it calls.

### RAFT run designer (`raft_run_designer/`)

*Can the RAFT/LENS workflow be installed, configured and made to run for this project,
and when a run fails, why?*

* The worker inside one project that designs that project's RAFT/LENS run: the sample
  sheets, the run's configuration, the recipes for the project's readers, and the
  pipeline reference the analysis agent's page about the run is generated from.
* Reads a failed run back to its cause from the run's own working directory and logs.
* Develops none of the workflow code itself: that is the RAFT assistant's.

### RAFT assistant (`raft_assistant/`)

*What does the workflow do, and what did this run actually run?*

* The specialist for the RAFT and LENS workflows: their installation, their
  configuration, their documentation, their versions and their failure modes. The one
  agent allowed to answer from the workflow's own documentation; every other agent asks
  it.
* Maintains the Vincent lab's canine LENS copy in a development clone, and every
  importer and builder of the lab's reference store.
* Runs no job: the user starts the Nextflow driver on the host with the one short
  command this agent writes.
* Belongs to no project and works in its folder here, which is why that folder holds
  its sessions' leavings as well as its definition.

### The five audits

Each audit reads the finished result and writes one status per subject, with what was
checked, how, and what was found. None reads the analysis agent's conversation, none
reruns the analysis's own code as its verification, and none redoes a step whose inputs,
code and outputs have not changed. Their records are what the Communicator writes up and
what each claim's status in a deck comes from.

#### Rationale Audit (`rationale/`)

*Where did the analytical ideas come from, and do the stated reasons hold?*

* For each artifact and figure: is the reason for each analytical choice stated, does the
  method fit the question and the design, do the sample and group definitions match the
  design, is a standard method cited and does the citation describe the method used, and
  are deviations and assumptions declared.
* Re-reads every quotation at its source rather than as stored.

#### Reproducibility Audit (`reproducibility/`)

*Could someone else run this analysis from the code and the documented instructions and
get these outputs?*

* Follows the documented run instructions as written, in a disposable clone, in the
  pinned image, with none of the agent's session history. Each gap in the instructions is
  a finding.
* Compares the clone's outputs with production: checksum-equal, else content-equal with
  the reason, else not reproduced, one subject per artifact and figure.
* Checks that each manifest's record of what produced it matches the project's lock.

#### Transformation Fidelity Audit (`transformation_fidelity/`)

*Did the declared inputs become the stated values?*

* Three forms: did the declared inputs, steps and parameters produce this artifact and
  its characterization tables; did the cited sources, under the declared filters and
  transforms, produce the values a figure plots; and does the generating script do
  anything to the data that the manifest and README do not declare.
* Recomputes by its own route, written separately from the analysis, and checks a trend
  against the raw data rather than against the processed table.

#### Statistical Validation Audit (`statistics/`)

*Is each claim's statement supported by the evidence it cites and the statistic it
declares?*

* For every inferential claim and every descriptive claim with a number: is the
  experimental unit the one the design gives, is the test or model suited to the design
  and its assumptions checked, is the multiplicity strategy declared and applied, do the
  stated magnitude and uncertainty match the evidence artifact, is the effect read at its
  size rather than its p-value, and what could the design have detected.
* Recomputes from the artifact where it holds the inputs, with its own statistical code.

#### Figure Fidelity Audit (`figure_fidelity/`)

*Does the picture show its declared plotting input?*

* Measures the rendered image: axis labels, units, scale and range; legend and facet
  entries and their order; a sample of marks where the data put them; each
  distribution's range, median and quartiles against the source data; threshold lines at
  their declared value; and agreement between caption, README and image.
* Measures the rendered image itself, independently of the audit of the transformation
  behind it, and never runs the plotting script: a picture compared with itself proves
  nothing.

### Scientific Context Review (`science_context/`)

*How do the claims sit in the scientific record?*

* For each claim: does it agree with prior work, extend it, contradict it, stand with no
  precedent, or meet a mixed literature; do the data shown support the statement or is it
  speculation; does the interpretation exceed what the literature supports; and what
  alternative explanations has the analysis not excluded.
* A review, not an audit: there is no hidden truth to check against, so it carries no
  pass or fail, and the audits are hidden from it by an empty directory bound over them.
  It reads the analysis's own claims, and the manager runs it after the audit round only
  so that it reads claims whose numbers have settled.

### Communicator (`communicator/`)

*What did the audits find, in prose a reader can read?*

* Writes one text per audit result from the structured record the auditor wrote, with
  every check that did not pass written up, so that no finding reaches no reader.
* Reruns no check, judges no finding, changes no status and reads no data. A check that
  compares each text with its record in both directions refuses one that drops a number,
  an identifier, a path or a negation, or states one the record does not hold.

### Presenter (`presenter/`)

*What does the evidence support, for this audience?*

* Builds the decks, one per audience, from the claims, their figures, every audit's
  status on them and the context review. Carries each claim no further than its evidence
  and its audit status allow, and refuses to show a claim whose audits have not cleared.
* Uses the project's own figures and draws none of its own. The shared presentation
  library, its tools and its tests are here; each project's decks are built by thin
  scripts and a copy of that library in the project.

### Resource Audit

*Are the agents asking for what they use?*

* Compares what every batch job asked for against what it used, and writes the per-agent
  settings and the defaults the job system reads. It changes no script, artifact or
  result.
* Defined in `meta/agent_def/resource_audit/`, since it serves every domain; it is on
  the chart because the analysis's jobs are most of what it measures.

### Loki and Heimdall (`loki/`, `heimdall/`)

*Would the audits notice a fault in this analysis?*

* Loki copies a clean project, plants hidden, plausible faults across error classes and
  severities, leaves untouched subjects as controls, and records every change in a truth
  file no auditor can read. The audits then run on the copy as if it were the project.
* Heimdall scores the audits against Loki's truth: per fault class, what was caught, what
  was missed, what was flagged wrongly, and which auditor caught it. The Meta-Agent
  turns a repeatedly missed class into a test or an architectural change.
* The folders here hold this domain's layer of each: what a fault in an analysis looks
  like and the tools that make each one, in Loki's; the trust records and the list of what
  was found wrong in each auditor and what was done about it, in Heimdall's. The generic
  types are in `meta/agent_def/`.

### Gamer (`gamer/`)

*What should the user practice to understand this analysis and the biology behind it?*

* Turns a project's analysis steps and the biology they rest on into small web games
  the user plays: ordering, categorizing and multiple choice, each built from a question
  bank into one self-contained HTML file.
* Performs no science and reads no claim, artifact, figure or audit. Its own agent so
  that a drill never queues behind audit work.

### binfotron maintainer (`binfotron/`)

*Does each function of binfotron do what its documentation says, for the inputs the
projects give it, and does a change reach the analyses without moving a result that
already rests on it?*

* Maintains the lab's binfotron R package, which the analyses call for gene signature
  scores, repertoire diversity and the figures over them: its tests, written in the order
  the projects call the functions, and one immutable version per release in the shared
  tool store.
* Belongs to no project and works in its folder here.

## Layout

```text
analysis_agent_def/
├── shared_resources/
│   ├── contracts/                the Analysis Contract: its repository and its released
│   │                             versions, which every project's lock pins one of
│   ├── agent_analysis_r/  _py/  _sh/   deterministic, tested code the canonical scripts
│   │                             and the audits call, one library per language
│   ├── diagrams/                 the two charts of the architecture, each generated from
│   │                             its own schedule document; the PNG the README above shows
│   │                             is tracked, the HTML and PDF are not
│   └── DOMAIN_RULES.md           a layer of the unfinished rule split, not in force
├── analysis/                     only the analysis agent's type rules: its code is each
│                                 project's own, and the libraries it calls are the ones
│                                 under shared_resources/
├── presenter/                    the shared presentation library (build_deck.py and the
│                                 review bundle builder), deck_check.py and their tests;
│                                 a project builds its decks from a copy of that library
│                                 and thin scripts of its own
├── raft_run_designer/            its type rules and the checks a run is assembled with:
│                                 fastq placement, reference and annotation agreement,
│                                 workflow module dependencies, and the capture and
│                                 hashing of a run's provenance
├── science_context/              the review's type rules, the result record it writes
│                                 (lib/review_result.py) and the tools that list a
│                                 project's claims and install the library into it
├── statistics/  rationale/  reproducibility/      one folder per audit: its type rules,
├── transformation_fidelity/  figure_fidelity/     the verification code in its lib/ and
│                                 the tools that run that code against a project
├── gamer/                        the game builder: three HTML shells (ordering,
│                                 categorizing, multiple choice), the JS and style they
│                                 share, and build.py, which checks each question bank
│                                 and builds it into one self-contained HTML game, one
│                                 bank folder per project and one for general biology
├── project_manager/              the manager's third rule layer and its tools: the
│                                 stale-audit list, the dispatch of an audit round and
│                                 the review sheet
├── communicator/                 its third rule layer and faithful.py, the two-way
│                                 check that refuses a write-up that drops or invents a
│                                 number, an identifier, a path or a negation
├── loki/                         its third rule layer and mutate.R, the library that
│                                 plants each fault class in a copied project
├── heimdall/                     no rule layer and no code: the per-auditor trust
│                                 records and auditor_improvements.yaml, what was found
│                                 wrong in each auditor and what was done about it
├── raft_assistant/               a specialist that works in this folder: its rule file,
│                                 its notes and its tools are tracked, its sessions are
│                                 not. Its tools include every importer and builder of
│                                 the lab reference store, which that agent writes
└── binfotron/                    a second specialist that works here: the maintainer of
                                  the binfotron R package, with its tests and the record
                                  of which project calls each function
```

## A type folder

One folder per agent type, with the same parts wherever they apply:

* `rules/AGENT_TYPE_RULES.md`: what holds for every agent of that type in this domain, read-only to the agent. For a type `meta/agent_def/` also defines, this folder holds `rules/DOMAIN_TYPE_RULES.md` instead: the third layer, under the general rules and the generic type's.
* `lib/`: the code the agent imports, read-only to it.
* `tools/`: what it runs from a command line, with the self-tests that must pass before it works.
* `tests/`: the suite that holds the type's behavior, where it is separate from `tools/`.

The Meta-Agent writes all of it. An agent proposes a change through its project's manager,
and code an agent wrote for one project stays in that project until it is decided to hold
for every project of the domain.

## The charts

`shared_resources/diagrams/analysis/` draws the analysis and its audits;
`shared_resources/diagrams/adversarial_loop/` draws Loki, Heimdall and the Meta-Agent
around them. Each is generated from its own schedule document; the block that rewrites
both is in `meta/README.md`, under "The charts".
