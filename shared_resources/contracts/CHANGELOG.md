# Changelog

## Unreleased

Items committed in `repo/` that ship at the next release. A change that must **not**
ship yet is not committed here at all: a release exports the tag's tree, so anything in
`repo/` goes out whether or not this section says so. That is how the identity change
below shipped in 0.1.53 unannounced (D-192).

- **The shared software section and two schemas name libraries that no longer exist** (`contract/shared_software.md`, `schemas/contract-lock.schema.yaml`, `schemas/validation-record.schema.yaml`). The fold retired `agent_analysis_py` and `agent_analysis_sh` and folded `agent_analysis_r` into the analysis domain's definitions, where it cuts no versions and reaches an analysis through the `agent_r` image, which the project's image pin pins with it (`MQ96`, `MQ95`). So the table's `agent_resources/` paths name a folder that is gone, the lock's `software` block names three repositories where nothing is pinned by release any more, and the validation record's `component` enum offers two retired names. What must change: the table states that a shared library is installed into the image and what a script loads, the lock schema drops the `software` block or states that it is empty while no library is released separately, and the enum keeps `agent_analysis_r` alone. No project's lock holds a `software` block, so nothing validates differently today; until it ships, a reader of the contract is told to pin something that cannot be pinned.

- **A disposition accepts a later, different shortfall under the same check** (`contract/audit_contract.md`,
  "The project's dispositions"). The digest is taken over the check's `expected` text, which states the
  question and not what was found, so a check that can find several shortfalls keeps the same digest when
  a new one appears: one project's figure words check carries both the caption numbers the user disposed
  of and a drawn title cut off at the image's edge that nobody has decided on, and the audit view shows
  the check as accepted. Either a disposition records the finding it accepted, in short form or as the
  observation, and lapses when the check's observation changes; or a check that can find several
  shortfalls is recorded once per shortfall. Until it ships, a disposition on such a check can cover a
  finding nobody read.

- **A claim's figure column takes checks on panels the claim does not cite** (`contract/audit_contract.md`,
  "The audit view"; `tools/audit_view.py`). A figure's status is whole-figure, so a failing check on one
  panel reads as FAIL for every claim citing the figure, including claims whose evidence locator names
  only other panels: in one project three claims read FAIL for a sentence drawn in a panel none of them
  cites. Either a claim's figure column uses the checks on the panels its locator names plus the
  figure-wide checks (`inputs`, `words`), or the view states that the column is the whole figure's.
  Until it ships, a reader cannot tell which claim the failing panel belongs to.

- **A tool that validates every manifest of a project against its schema** (`tools/`). The
  analysis agents' rules require a manifest validator before a report and name
  `output/scripts/validate_manifests.py`, which no project holds: the contract has the
  schemas and `tools/validate_yaml.py`, which takes one document and one schema, so each
  agent would loop over its own manifests or, as happened, run neither. One tool that
  sweeps a project's artifact and figure manifests against the two schemas and names
  every file that fails belongs beside those schemas, where every agent already binds it.
  Until it ships, the analysis rules name the two validators that exist and the per-manifest
  call (`ANA-W12`).

- **A deck that was sent has no record of having been sent.** `deck.yaml` says what a
  deck states and which inputs it was built from, and nothing says that this build went to
  this audience on this date, so a question asked a month later ("which numbers does the
  Dotti lab have?") is answered by guesswork. The built PDF and PPTX are untracked by
  design, which makes a checksum the only thing that pins what a reader received.
  `presentation_provenance.md` should ask for `sent.yaml` beside the deck: a list with one
  entry per sending, each naming the date, the audience and the recipient, the sender, the
  built files with their checksums, `deck.yaml`'s checksum, the claims stated and their
  audit status at that moment. The Dotti project writes the first one on the Meta-Agent's
  item of 2026-10-29, in that shape, so the page follows practice rather than inventing it
  (the user, 2026-10-29).

- **A figure's legend may name no artifact, figure, claim or decision id.** The legend
  lives in the manifest and is rendered unchanged by the figure's README, by a deck's
  text page and by the figure audit, and a deck may not print an id in its text, so an id
  written into a legend stops every collaborators deck that shows that figure: the Dotti
  overlap figure's panel A ended "compared with the hybrid in F005" and both decks
  refused to build. `figure_contract.md`'s "Panels and the legend" should say it where the
  legend is written, so the fault is caught by the agent writing it rather than by a deck
  build two sessions later (the presenter, 2026-10-29).

- **`deck.yaml` records no checksum for the slide text, so a deck can be a revision
  behind its own words with nothing showing it.** The currency test is the three inputs
  a reader's judgment rests on, which is right (D-188), and `slide_text` names the file
  without its checksum. On 2026-10-29 a project's analysis agent rewrote a collaborators
  deck's `slides.json` two minutes before the build finished, so the built deck carries
  the earlier text and no record says so. `presentation_provenance.md` should ask for the
  slide text's `sha256` beside the others and say that a deck whose slide text has moved
  is reported as older than its text, which is not the same as not current: no status,
  claim or figure has changed, and the fix is a rebuild rather than a re-audit. The
  presenter records the checksum from its next session, before the page asks for it.

- **`presentation_provenance.md` names no audience for a figure pack.** The page settles
  `full` and `collaborators`, and the claims validator reads every `deck.yaml` as one of the
  two, so a pack that recorded a `deck.yaml` failed it ("audience is 'figure_pack', not full
  or collaborators"). A pack now records `pack.yaml` instead and the validator passes, which
  works and is written down nowhere: the page should say that a figure pack is not a deck of
  this contract, states no claim, reads no audit, and records `pack.yaml`, so a pack is
  declared rather than tolerated. Held for the next release rather than cut alone, since no
  build and no validator waits on it (the presenter's item of 2026-10-23).

- **`step_current.py --all` checksums every declared input, so it takes longer than the
  reader will wait on a project whose inputs are a workflow run.** On the Hess DH82
  project it reads the LENS run's BAMs and indexes, 184 GB in all, and had not finished in
  five minutes when the Meta-Agent timed it on 2026-10-30; a manager that follows its own
  rule (`PM-S03`) to take step state from this tool therefore cannot, inside the session
  where it would report it. Comparing each input's size and modification time first, and
  checksumming only where those differ, would answer the same question in seconds for an
  unchanged run; the recorded checksum stays the test wherever the quick comparison says
  something moved. Held: no result's judgment waits on it, and a manager meanwhile submits
  the reading as a job (the Meta-Agent, from the Hess manager's step-state item of
  2026-10-30).

- **`step_current.py` does not apply the upstream-manifest currency rule 0.1.51 ships
  with.** The rule says a producer rerun that changes only `created_at`, `run_at` or the
  host leaves a consumer current; the tool compares the input's raw SHA-256, so any byte
  change makes it stale (the Reproducibility Audit's item of 2026-10-09, with a test under
  A12d's `verification/`). The audit recorded `P-A12d-lineage-A12` as PASS and stated the
  gap, so no claim's judgment waits on this. Two routes, for the user to choose at the next
  release: a declared input gains a recorded identity hash with the run metadata removed,
  the way `subject_identity.py` already hashes, which costs 12d a script change and one
  rerun; or the rule's second sentence is withdrawn and a metadata-only rerun of a producer
  makes its consumers stale, costing one unneeded rerun of a cheap step.

- **The audit catalogs are not machine-readable, so every auditor's library keeps its own
  copy of them.** What it cost, measured on 2026-10-27: the rationale catalog gained
  `precision`, `claim-evidence` and `method-status` in 0.1.58, and the first rationale
  audit run under a later version asked six of the nine entries, because its own rules
  name six. It wrote the gap into the result as a limitation rather than guessing, which
  is the right behaviour and no substitute for the entries reaching it. Every rationale
  result written under 0.1.58 or later is missing those three questions until its
  auditor's rules and library follow the catalog, and then those subjects need a
  re-audit to add them. `prose`, added in 0.1.51, was refused by the Reproducibility Audit's
  `lib/repro_result.py` until that session patched it, and the same entry list sat stale in
  its rule file (REP-M15, changed on 2026-10-09 to read the contract instead). A catalog
  file the libraries read, with a test that it and `audit_contract.md` agree, would make a
  new entry reach all five auditors at their next start.

- **An audit's identity does not cover the declarations it reads.** A claim's identity
  is now the fields an audit reads rather than the whole block (0.1.58, D-280), and the
  other half is still open: the statistics audit records only each evidence item's data
  checksum, so a changed declaration in a producer's manifest leaves its result standing.
  One warning stayed up on the CAR project after the declaration that caused it had been
  rewritten (that project's outbox, 2026-10-14). What is needed is a per-audit identity:
  each audit's result records the declaration fields that audit reads, so a change to one
  restales that audit and only that audit. It touches five auditors and their stored
  results, which is why it waits for a release of its own rather than riding this one.

- **A declared input produced by a workflow this project commissioned carries no
  declaration of that workflow's steps, so nothing upstream of it can be checked per
  step.** The Dotti B7-H3 CAR project's clonotype tables come from a MiXCR 4 run this
  project asked for, and its artifact declares the registration of the tables, which is
  all that happened between its own inputs and its output. The align, refine and assemble
  steps sit before those inputs, so the transformation verifier has no step rows for them
  and reaches the run only through the chain-level source implication. Today a project
  closes the gap by declaring a further artifact whose inputs are the read files and whose
  steps are the workflow's, with `kind: other` and an `expected_invariant` each, which
  needs nothing from this contract. What is missing here is the general route: an input
  attribution that carries the producing run's steps, its parameters and where its reports
  are, so the verifier checks them without the project building an artifact to hold them.
  The Hess DH82 project reached the same gap from the other side, with no attribution kind
  for a run it commissioned itself (that project's manager, 2026-10-22). It changes the
  input attribution schema, its validator and what every project's `sources.yaml` may say,
  so it waits for a release of its own.

- **A figure's README states why its question was asked** (`contract/figure_contract.md`,
  "Figure README"; `skills/presentation/deck-input-files/SKILL.md`). The README already
  documents the scientific question and the important limitations, and a deck's slide file
  retypes both along with why the question matters, so the deck and the figure can disagree
  about what a figure is for. The README gains that one line beside the question, and the
  deck reads the question, its context and the limitations from the figure the way it
  already reads the legend and a claim's sentence instead of carrying its own copy. A deck
  built before the change is unaffected: a slide entry that still carries the text wins
  until the project moves it (the user, 2026-11-01).

- **Each slide field a deck cannot reflow carries a character limit** (`contract/`, a table
  of field to characters; `skills/presentation/deck-input-files/SKILL.md`;
  `contract/figure_contract.md`). Body prose flows onto as many slides as it needs, and
  seven fixed slots cannot: a context slide's column, a figure's legend column, a figure's
  right column, the what-we-found block, the audit statement slide, a figure's table and a
  section divider. Text too long for one of those ends the build naming the slide, which is
  late: the agent that wrote the text has to be sent back for it. One table of fixed numbers,
  set from worst-case character width so that passing the limit means the deck builds, lets
  the writer stay inside the box in the first place. The numbers are measured from the
  layout once and held by a test, so a template change fails that test rather than making
  every number quietly wrong (the user, 2026-11-01).

- **A project's lock pins no contract** (`contract/versioning.md`; `schemas/contract-lock.schema.yaml`,
  where `contract` is a required section; `examples/contract.lock.yaml`; `contract/bindings.md`, which
  calls `/contract` the project-pinned version folder). Only what directly produces an output is
  pinned, and no script reads a computed value from the contract: a script takes the version label
  only, and the code that can change a result is each project's own `lib/contract.R`. Every project
  now reads the newest release, which is what its agents bind at `/contract`, and a manifest keeps
  stamping the version it was written under as a record of what was current. The lock keeps `image`,
  `tools`, `workflows` and the `skills` selection. The four projects' locks and the Meta-Agent's
  tools already work this way; until this ships, the schema and the prose describe a lock that no
  project has (the user, 2026-11-04, MQ95 in `meta/QUESTIONS.yaml`).

- **An input declared so that a folder is inventoried completely, rather than because a computation read it** (`schemas/artifact-manifest.schema.yaml`, which requires `path` and `sha256` on every `inputs` item and has nowhere to say which kind this is; `contract/audit_contract.md`, the transformation audit's input check). A project declared its correspondence archive among the 48 inputs of its input inventory, with the role `project_context` in its own table, and the archive was then consolidated: the declared checksum no longer matched, the transformation audit of that step stopped at its first stage, and the first step of the analysis reads FAIL although no number in the project depends on those bytes (the Hess manager, 2026-10-30). The failure is structural: any document a person maintains, declared inside an inventory, fails that step's transformation audit the next time anyone edits it. What must change: the manifest's `inputs` item can say that a file is project context rather than data, and the audit's input check records a mismatch on such an item without stopping the subject. Until it ships, a project re-records the checksum after every edit, which is a fix to be made again at every consolidation.

## 0.1.68

The first contract release since the repositories were folded: a lock names pinned tools and the image by version alone, the release step works where the contract has no `repo/` level, and the project layout changes committed since 0.1.67.

- **The release step reads `versions/` inside the contract's own folder** (`tools/release.sh`, `tests/test_release_from_one_folder.sh`), committed on 2026-12-08. Since the contract lost its `repo/` level the step looked for `versions/` one folder above it and refused every release; it now reads either layout and leaves `versions/` out of the comparison with the previous copy on disk.

- **A lock names a pinned tool and the image by version alone, and a resolver finds them** (`contract/versioning.md`, "Project lock"; `schemas/contract-lock.schema.yaml`; `tools/lock_paths.py`, `tools/lock_paths.R`, `tests/test_lock_paths.py`), committed on 2026-12-08 and shipping at the next release. A lock wrote each tool's and the image's host path, which a move of the machine's folders left stale in every project. The resolver reads `AGENT_TOOLS` (set by the launcher and job system 0.2.111 wherever the store is bound), then the machine's `system/config.yaml` above the project, then a lock's own older `path`. Scripts switch to it before any lock drops its paths (the user's decision of 2026-12-08, MQ174 in the Meta-Agent's records).

- **What the Reproducibility Audit's clone holds, and what `clean` covers** (`contract/reproducibility.md`, "The clone"; `contract/audit_contract.md`, "The audit's own setup"), committed on 2026-11-05 and shipping at the next release. The clone was said to hold every manifest, README and characterization table, and `clean` to ask whether the working tree was committed, while the clone resets tracked files and removes untracked ones: a manifest and a README are the rerun's own outputs, gitignored, and none of them comes from production, so the audit was told to carry files it cannot have and to answer for staleness that the comparison with the rerun already answers. The clone now holds what the repository tracks, which is what a rerun cannot reproduce, and `clean` covers tracked files alone and says so. The reproducibility auditor asked for the Meta-Agent's decision on it in its outbox item on the repository no longer holding what the clone contract says it holds, of 2026-11-04, and this is that decision.

- **The release step works on one folder of the repository that holds it**, installed on 2026-11-05 with the fold (`tools/release.sh`, `tests/test_release_from_one_folder.sh`, `.gitignore`). The fold of the nested repositories leaves the contract as a working folder in `analysis_agent_def` rather than a repository of its own (`MQ96`), and the script this replaces exported a whole tag of its own repository, so it would have released nothing from then on. It reads the one folder for every check, tags `contract-vX.Y.Z`, exports `git archive HEAD:<folder>`, takes the list of files changed since the previous release from the previous tag where the repository still has it and from a comparison against the newest released copy where it does not, compares the installed copy with a fresh export instead of a whole-repository diff, runs the test suite with no cache written, and finds the images folder in either domain's shared resources. 20 cases beside it pass.

- **A project's lock and registry live in its `meta_data/` folder** (`contract/project_layout.md`,
  "Required project locations"; `examples/project_tree.txt`; `README.md`; `tools/paths.py`;
  `tools/validate_project.py`). The Meta-Agent wrote files at each project's root, one bind each,
  and kept `.bak` copies of the lock beside them. The lock and the registry move into one folder
  that the project's repository tracks, so a change to the lock is a commit and not a copy. The
  layout page names the folder; `paths.py` takes a lock in it as marking the project root and
  `validate_project.py` takes it as the required lock. A project that has not moved the files is
  unchanged, since both tools accept either place. `PROJECT_RULES.md` stays at the root (the
  user, 2026-10-31). With it, `tools/validate_claims.py`'s usage names the project root by its `meta_data/` folder, `tests/test_paths.py` pins that a lock in `meta_data/` marks the project root, and `tests/test_examples.py` pins that `validate_project.py` finds the lock there and still reports it missing when it is in neither place.

- **No project keeps a `CURRENT.md`** (`contract/project_layout.md`, "Project state documents";
  `examples/project_tree.txt`; `README.md`). The state note each project kept, read at the start of a
  session and replaced after substantive work, is work on every session for a page nobody reads: the
  state a reader wants is in the manifests, the audit view and the session's own report, and the
  decisions are in `DECISIONS.md`. The layout page now lists `ANALYSIS.md`, `DECISIONS.md` and
  `QUESTIONS.md`, and the analysis agent's type rules no longer ask for the file (the user,
  2026-10-30).

- **Temporary material goes in the writing agent's `scratch/`, not in a documents folder**
  (`contract/project_layout.md`, "`workspace/docs/`" and "`<agent>/scratch/`"). One project's
  documents folder held two handoffs between sessions, three draft replies to a collaborator and a
  running communications note beside its state documents, which a reader opening that folder cannot
  tell from current documentation. The layout page now says what does not go there, and gives
  `scratch/` its own place beside `output/`: ignored by Git, read by nothing else, and free to empty,
  so nothing a claim, a manifest, a result or a document depends on may live in it. A letter that
  arrived stays an input recorded in `sources.yaml`, and a draft reply is scratch only until it is
  sent (the user, 2026-10-30).

- **A project's own rules are one file at its root, not one folder per agent**
  (`contract/project_layout.md`, "State and control documents"). In one project the nine
  per-agent rule files held 211 lines, of which six pairs were the same two rules copied six
  times over, and most of every file was the same paragraph naming which tier it is and who
  writes it, which the first tier every agent reads already states. `PROJECT_RULES.md` at the
  project root now holds them, with a heading per agent for what is one agent's, and no agent
  folder carries a `rules/` directory (the user, 2026-10-30).

- **A file the audit view cannot read is named rather than skipped** (`tools/audit_view.py`, `contract/audit_contract.md`, "The audit view"; `tests/test_audit_view_unreadable.py`), committed on 2026-11-09 and shipping at the next release. A result, a manifest or `claims.yaml` that would not parse was dropped in silence, and so was a result schema that could not be read, which left every result passing the check on the identity components it must record. A subject whose result will not parse then reads in the grid exactly like one no auditor has reached, and that is the reading that asks for nothing: the view is what a manager and the user read to know what is owed. Each such file is now recorded with what went wrong, printed last in the text output, carried under `unreadable` in `--yaml`, and the exit status is 2. An empty result file is not one of them: it is valid YAML that records no status, which is a result still being written. The same conflation was found and fixed in the Meta-Agent's generated state on the same day, where a readable result with no status was counted as unreadable. Four cases cover it and the suite's 125 pass.

- **A figure's rendered image is named for the figure, and every reader takes the name from the manifest** (`contract/figure_contract.md`, "Preferred structure"; `contract/audit_contract.md`, the Figure fidelity `inputs` entry; the figure auditor's `lib/figure_result.py` and `tools/test_figure_result.py` in the analysis domain's definitions), committed on 2026-11-11 and shipping at the next release. The user asked on 2026-10-23 that each figure's images carry a unique file name, because six figures downloaded into one folder each wrote `figure.png` over the last. One project renamed them to `<figure_id>_<short_name>.png` and the audit's `inputs` check then read a missing file for all six of its figures, which is a must-run entry, so no figure of it could be audited at all (the Hess analysis agent through that project's manager, 2026-10-23 and 2026-10-30). The structure shows the figure's own stem, the check reads the path the manifest's `outputs` records, and a project that still writes `figure.png` records that path and is read the same way.

- **A relative `location` in `sources.yaml` is resolved against the workspace** (`tools/declared_inputs.py`, `tests/test_declared_inputs.py`), committed on 2026-11-11 and shipping at the next release. A project reaches another project's store by the workspace's own name for it, a link in the workspace, never by a host path, so `location` is relative. One side of the comparison resolved it against the process working directory while the other resolved against the workspace it was given: run from anywhere but the workspace, the validator reported all 41 attributed inputs of one project as unattributed (the Hess analysis agent through its manager, 2026-10-21, confirmed still so at v0.1.66). An absolute `location` is unchanged.

## 0.1.67

- **A result whose must-run check could not be run is NOT_RUN, not PASS** (`contract/audit_contract.md`,
  "A result's status from its checks"; `tools/audit_view.py`; `tests/test_audit_view_closed.py`). Four of the
  five auditors' libraries returned `PASS` unless every check could not be run, so one check that passed
  carried a result whose others were never performed: the transformation verifier reported `PASS` on an
  artifact whose inputs it could not reach and recomputed nothing of it (2026-10-30). The contract now states
  how a result's status comes from its checks and names each audit's must-run entries: `inputs` and `code`
  for transformation, `runnable`, `reproduced` or `cited` for reproducibility, `reason`, `fit` and `claims`
  for rationale, `numbers` and `evidence` for statistics, and `inputs`, `axes`, `groups` and `words` for
  figures. Any other `NOT_RUN` is recorded with its cause and leaves the status to the rest, so a mark the
  picture cannot show does not read as a figure nobody audited, and the audit view no longer lets a closed
  finding lift a row whose must-run check was never run. No result is re-audited for this: a stored status
  stands until its own auditor writes that subject again (the user's decision of 2026-10-30, `MQ43`).

## 0.1.66

- **Three tools read a project with one folder per agent from its root**
  (`tools/step_current.py`, `tools/subject_identity.py`, `tools/validate_claims.py`,
  `tests/test_paths.py`). Each worked the workspace out for itself as `<path>/workspace`
  when that folder existed and as the path itself otherwise, so a project root in the
  newer shape was read as the workspace and held nothing. `step_current.py --all` then
  printed nothing and exited 0, which a project manager reads as every step current;
  `subject_identity.py --all` listed no subject; and `validate_claims.py` said there was
  no claims file and passed. Each now resolves its argument through `tools/paths.py`, as
  `audit_view.py` has since 0.1.62. The claims validator also reads decks from the
  presenter's `output/` in that shape, where they are, instead of from
  `presentations/` beside the claims, where none is. `step_current.py --all` and
  `subject_identity.py --all` on a workspace with no manifest now exit 1 and say where
  they looked, so an argument that points at the wrong folder cannot pass. Four cases
  pin it; all four fail on 0.1.65. A project of the older shape reads the same as before.
  The held item on the upstream-manifest currency rule is a different change to
  `step_current.py` and stays held.

## 0.1.65

- **The stale fallback compares instants, not text** (`tools/audit_view.py`,
  `tests/test_stamp_offsets.py`). A result that recorded neither an identity nor its
  components is stale when its subject's manifest was written after it was evaluated,
  and the two stamps were compared as strings. That is right only while every stamp
  carries the same offset, which has been true because every agent container keeps UTC.
  A container that keeps US Eastern writes `-0400`, and `09:00:00-0400` reads as earlier
  than `12:00:00+0000` by text although it is an hour later, so a result would read
  current over a manifest written after it. `written_after()` reads both as instants,
  takes a stamp with no offset as UTC, which is what every stamp written so far is, and
  keeps the text comparison where a stamp cannot be read at all, so nothing becomes less
  strict. Six cases pin it. No recorded result changes status: every stamp on disk today
  is `+0000`, and the comparison of two of those is unchanged.

## 0.1.64

- **A figure's panels and its legend have a stated shape** (`figure_contract.md`, "Panels
  and the legend"). The manifest's `panels` declares each panel's constant `panel_id`
  (`P001` upward, never renumbered when a panel moves) and the `letter` it is drawn with
  today; `legend` holds a `preamble` and one entry per panel under `panels`, keyed by
  `panel_id`, with those keys exactly the declared panel ids. A legend written as one
  string, or keyed by letter, is not a legend of this contract. The page states what was
  already decided and never written down: the legend is the one source of the figure's
  words, rendered by the figure's README and by a deck's text page and checked against the
  picture by the figure rendering audit, and a deck may shorten it only by deleting and
  only on the record. A deck build that reads a manifest written the old way stops, which
  is what sent a project's deck round back; no result's status changes, and no schema
  check is added, so a figure migrates when its script next writes its manifest.

## 0.1.63

- **A claim's short name is left out of the per-subject `claims` hash too.** 0.1.58
  left `short_name` out of a claim's own block checksum (`PRESENTATION_FIELDS`), which
  the statistics audit records, and `claims_contract.md` said from then on that a name
  leaves every result standing. `subject_identity.components()` still hashed each claim
  citing a subject whole, and that hash is the `claims` component every rationale
  result records. Storing the 49 short names in the Brudno copy staled 57 rationale
  results over subjects that had not changed, and they were re-audited on 2026-10-29
  (the Brudno analysis agent and manager, 2026-10-28). `PRESENTATION_FIELDS` moves
  into `subject_identity.py`, which hashes each claim through `audited_claim()`;
  `audit_view.py` imports both.
- **Results recorded in the whole-claim form stay current until the claims change.**
  Measured on 2026-10-29: 57 rationale results in the Brudno copy, 43 in Hess and 8 in
  Dotti recorded the whole form with a short name inside it, so the change above alone
  would stale 108 results at once. `components(..., legacy=True)` gives the older
  form, and the audit view takes a recorded `claims` hash as current when it equals
  either form, as it already does for the README's two `identity_sha256` forms. The
  limit: a result in the older form goes STALE if a claim's short name later changes,
  because it recorded the name itself; its next audit records the current form, which
  no name change touches. The rationale library asks the pinned contract's
  `subject_identity.py` for the components, so no auditor change is needed.
- `tests/test_claims_short_name.py` (new, seven cases): a name added, reworded or
  removed leaves a result in the current form; a reworded statement still stales it;
  the two forms differ only where a claim has a name; a result in the older form stays
  current, and goes stale on a reworded statement or a renamed claim. Against 0.1.62,
  six of the seven fail.
- `contract/audit_contract.md`, the `claims` row and the paragraph below the table, and
  `contract/claims_contract.md`, `short_name`, say the same.

## 0.1.62

- **`tools/audit_view.py`** resolves its argument through `tools/paths.py` instead of
  working the workspace out itself. Given a project root of a project with one folder
  per agent it printed `0 claim(s) ... 0 subject(s)` while 66 results sat in the
  evaluators' folders, which is how the first audit of the reshaped Brudno copy found
  it; given the workspace directly it was right, which is why 0.1.60's tests did not
  catch it. A project with one workspace reads exactly as before.
- **`tests/test_paths.py`** gains the case that would have caught it: the view run as a
  command on a project root of each shape, which is the form an agent uses. Against
  0.1.61 it reports no claims and no subjects in the per-agent shape and the right
  numbers in the other.

## 0.1.61

One call answers for one agent, because five auditors and the review each have to ask
the same question and a prober is not an interface.

- **`tools/paths.py`** gains `for_agent(project, subtree)`, which returns the shape, the
  project, the workspace, that agent's results folder and the review's, every path
  absolute; `subtree` is an audit subtree, or `review`, or None for a caller that writes
  nothing. The same answer comes from `python3 paths.py <project> --agent <subtree>
  --yaml` for code that runs the tool rather than importing it. Nothing else about the
  module changes, so 0.1.60's callers are unaffected.
- **`contract/project_layout.md`** and **`contract/audit_contract.md`** name that call as
  what an agent's own code makes, and the audit contract says what an auditor does
  against a pinned contract older than this version: fall back to that contract's own
  layout, `workspace/audit/<subtree>`.
- **`tests/test_paths.py`** gains two cases: the one-call answer in both shapes,
  including the review's folder and a caller that names no subtree, and the same answer
  read back from the command line as JSON.

Why it is a release of its own rather than held: the Rationale Audit's own reader,
written against 0.1.60 without being able to see it, could not resolve anything, and the
first audit of the reshaped copy stops without this.

## 0.1.60

A project may have either of two shapes, and every tool here reads both. Nothing in a
project of the older shape changes: the two shapes resolve to the same places for it,
and the audit view's output on the Brudno project is byte-identical before and after.

- **`contract/project_layout.md`** states the two shapes and what "the workspace" means
  in each: `project/workspace/` where a project keeps one, and
  `project/analysis/output/` where every agent has a folder of its own and everything it
  produces is in its `output/`. The reserved locations inside the workspace are
  unchanged; the audit subtrees, the review, the presentations, the manager's plan and
  the RAFT reference are each named in both shapes. Its channels section names `comms/`,
  with `meta_comms/` named as what an agent that has not moved still has, which is what
  every tool has read for weeks.
- **`tools/paths.py`** is new and is the one place that answers where a project keeps
  each thing: the shape, the project root, the workspace, each audit subtree, the
  review's folder and the three folders one agent owns. An audit agent's own code asks
  it rather than naming a path, so one auditor serves projects of both shapes.
- **`tools/audit_view.py`**, **`tools/dispositions.py`**, **`tools/validate_claims.py`**
  and **`tools/validate_project.py`** resolve through it. Two behaviours are worth
  naming: the dispositions reader takes a subtree's name from the resolver rather than
  from the folder above a subject, because in the new shape that folder is `output/` for
  every subtree; and the validator's required and reserved directories are computed from
  the shape, so it passes on a project of either kind and still names the root's checks
  as not run when it is given a workspace alone.
- **`contract/audit_contract.md`** names the five subtrees and says where they sit in
  each shape, and the subtree layout, the verification script's import of the installed
  `lib/`, and the statistics audit's one result per claim now name the subtree rather
  than a path under `workspace/`.
- **`contract/claims_contract.md`** names the statistics subtree the same way.
- **`contract/bindings.md`** gains the bind pattern of a project with one folder per
  agent, one table that holds for every agent of the project, and the rows that name an
  audit subtree or the review's folder say what each is in that shape. The meta agent's
  paragraph no longer names the old paths when it says what it never writes.
- **`contract/versioning.md`** and **`schemas/contract-lock.schema.yaml`** close the
  held item about the `workflows` pin: `repository` is the workflow repository the
  release was built from, `table_repository` is the repository that holds the fork-point
  table, and a lock that names a `table_commit` without it leaves a reader unable to
  resolve the commit.
- **`tools/release.sh`** reads the newest version entry rather than the newest heading,
  so the held-items section can sit at the top of the changelog where a reader looks
  first. It was below six released entries, which is not where anything held is found;
  its items are now under the one `## Unreleased` heading at the top.
- **`tests/test_paths.py`** is new: each shape resolves to its own places, a workspace
  resolves without its project root, the view finds a result in either, a disposition
  keys by the contract's subtree in either, a subtree the contract does not name is
  still read in the older shape, and the validator passes on a project of either shape.
  Against 0.1.59's tools the view finds nothing in a project with one folder per agent.

## 0.1.59

**Two folders other agents write, and a lock that can pin a workflow release.** Both were
held requests; both are now in the contract.

- **The project layout names the two folders other agents write, and says a folder has one owning agent.** Done, not held: `contract/project_layout.md` now reserves `workspace/schedule/`, written by the project manager, and `workspace/pipeline/`, written by the RAFT assistant, with the rule that everything a reader needs about an analysis is in the analysis and that nothing else of a writing agent's goes into the project (D-346, ARC-PI30). The manager has written its folder since 2026-10-16; the assistant's bind was added on 2026-10-21.

- **A lock can pin the workflow release a run executes.** Done, not held: `contract-lock.schema.yaml` gains a `workflows` section with the release version, the commit of the fork-point table it was cut from, and the host path, `contract/versioning.md` says what it is for and why the path is the release's own, `examples/contract.lock.yaml` shows one, and a test pins that the section is optional, that a pin with no version is refused and that a table commit must look like one. Raised on 2026-10-09 when the user asked for the release to be cut (D-190), and what the Hess project needs before its canine run can be reproducible.

Files this version changes: `contract/project_layout.md` (the two reserved folders and the
one-owner rule), `schemas/contract-lock.schema.yaml` (the `workflows` section),
`contract/versioning.md` (what that section is for and why the path is the release's own),
`examples/contract.lock.yaml` (a pinned release in the example),
`tests/test_examples.py` (the three cases that pin the new section) and `CHANGELOG.md`
(this entry).

## 0.1.58

**Four entries for the rationale catalog** (`contract/audit_contract.md`), asked for by
the rationale auditor with the cases that prompted each. `precision`: the roundings and the storage precision the steps
declare are what the stored tables hold, which had been judged inside `assumptions`.
`claim-evidence`: a claim that rests on the subject lists the subject in its evidence,
which had been judged inside `claims`, an entry that asks the opposite direction.
`method-status`: the declared descriptive, standard or nonstandard status is what the
steps do, after "standard" was written to mean "routine" for eleven subjects on one
project and `citations` warned on every one of them. And a summary subject, whose
purpose is to restate what other subjects found, is read under `claims` against the
subjects it summarises rather than against itself.

- **The validator says what it could not check when it is given a workspace.**
  `tools/validate_project.py` took a workspace as a project root and reported the lock
  and the layout as missing paths, so a session that mounts the workspace and not the
  root above it read a clean project as a failing one. It now names those checks as not
  run and checks what the workspace holds (the Hess analysis agent, 2026-10-20).

- **A declared input the project could not write a record beside is attributed in the
  reading workspace.** `workspace/sources.yaml` holds one entry per location read, with
  the location, its kind, where it came from, when it was read or arrived, and every
  file declared from it by SHA-256; a file the entry lists at the checksum its manifest
  declares is attributed, and one it does not list, or lists at another checksum, is
  refused as before (`artifact_contract.md`, `project_layout.md`,
  `schemas/sources.schema.yaml`, `tools/declared_inputs.py`, four expectations in
  `tests/test_declared_inputs.py` that each fail on the previous tool). Two kinds
  qualify and no others: another project's read-only output, where no session can write
  into a store it does not own, and a delivery or correspondence that arrived rather
  than being fetched, for which no command would fetch it again. 36 declared inputs
  under an earlier project's stores were refused in the Hess project across seven
  artifacts, and two more, an email thread and a reply, were refused for the second
  reason. A file the project downloaded itself still carries its origin record beside
  it; widening the accepted file names was tested and rejected, because `readme.txt`
  beside `README.md` clears 11 of the 36 and weakens the rule for every genuine
  download. Approved by the user, 2026-10-16 (D-239) and 2026-10-19.

- **A claim's audited identity leaves out the fields no audit reads.**
  `audit_view.py` names them in `PRESENTATION_FIELDS`, which holds `short_name` today,
  and `claim_block_sha256()` hashes everything else. Adding the 49 short names a deck
  and a chart need turned every claim's rationale and statistics column STALE, which is
  a round of five auditors over work that had not changed; the names were reverted and
  held in that project's outbox until this shipped (the CAR project's analysis agent,
  2026-10-17). A reworded statement still changes the identity, which a case in
  `tests/test_audit_view_superseded.py` pins beside it.
- `contract/claims_contract.md`: `short_name` says it is outside the audited identity.

Not released yet, and no longer waiting on the `Withdrawn` state for a question: that
was put to the user on 2026-10-16, is recorded undecided, and a question nobody has
answered does not hold work (META-M14, D-147). This release goes without it, and
`Withdrawn` joins whichever release follows the answer. What waits on this one: the four
rationale catalog entries above, and the 49 short names the CAR project is holding in its
outbox because adding them before the identity change would restale every claim (D-280).

## 0.1.57

**`short_name`, the few words a claim is called by.** The reader asked that nothing be
referred to by its id alone and that the words chosen for a thing be stored with it, so
that a reply, a legend, a slide, a chart's panel and an audit result all describe it the
same way. Artifacts and figures already carry a required `name`; a claim carried only a
statement, so everything that named one trimmed that statement differently. `short_name`
is optional in this release, three to sixty characters, and something that renders a
claim without one falls back to the trimmed statement and says so. Requiring it is for a
later release, once the projects have filled it in.

**`NOT_APPLICABLE`, a check status for a check with nothing to examine.** Four auditors
asked for it independently and all four were working around its absence: statistics kept
such checks in a top-level `not_applicable` list, transformation fidelity moved them into
`limitations` before writing, and figure fidelity kept its own key beside `checks`. The
status is now in both enums of `audit-result.schema.yaml` and in "What each status
means", which also says what separates it from `NOT_RUN`: `NOT_RUN` is the auditor
unable to look, `NOT_APPLICABLE` is the auditor having looked and found nothing of that
kind there. An auditor that cannot tell them apart records `NOT_RUN`, the weaker claim.
It ranks as absent in the audit view, which needed no change to do so, and
`tests/test_audit_view_not_applicable.py` pins that a not-applicable check moves no
roll-up and that a subject whose every check is one has nothing to audit rather than
having been audited.

**Two entries for the statistical catalog**, asked for by the statistics auditor:
`population` (the statement's population is the one the evidence sampled, and the claim
generalises no further) and `consistency` (the claim does not contradict another it
shares evidence with).

**Three entries for the figure-fidelity catalog**, asked for by the figure auditor after
reading its own catalog against 32 stored Brudno results: `values` (every number the
picture prints is the declared value, formatted as declared), `colours` (each mark's
colour is what the declared scale gives its value, and the key's ticks sit at the values
they label) and `links` (each band of a flow diagram joins the declared pair of nodes
with the thickness its count gives). Printed values and colour scales had been checked
under whatever entry was nearest, which is why a reader could not find them.

**A panel with no mark of an entry's kind is `NOT_APPLICABLE`, not `NOT_RUN`.** It is
the clearest case of the distinction: a panel with no points is not a panel whose points
could not be measured. A mark the picture draws but that cannot be measured, such as one
colour among translucent overplotted marks, stays `NOT_RUN` with `cause: unmeasurable`.

**`precision` in the transformation catalog**, asked for by the transformation auditor:
every rounding or significant-figure precision at which an output column or a
characterization table is stored is declared by a step or the README. Seven such
findings across two projects were filed under `code`, which asks about undeclared
operations, where nobody looking for a precision finding would search.

**Questions and decisions are written as YAML**, at `docs/QUESTIONS.yaml` and
`docs/DECISIONS.yaml`, with the Markdown kept as the generated view because one project
cites `DECISIONS.md` by path in 1,681 files. A project holding only the Markdown is
compliant and converts when its own agent does it.

**A punted question records `revisit`**: nothing in particular, a date, or the name of a
step on the schedule. The document already required an entry to record what would bring
the question back; this makes it a field a program can act on, so a question tabled on
purpose stops being reported as a hole in the plan, and one tabled until something that
is neither a step nor a date is reported as a defect.

**The audit view** (`tools/audit_view.py`, `audit_contract.md`, "The audit view"). The
two corrections below were written and committed while their changelog entry read
"Unreleased", which is the shape D-192 warns about: a release exports the tag's tree, so
they would have shipped either way. They are named here because they ship here.

**The audit view** (`tools/audit_view.py`, `audit_contract.md`, "The audit view").

- **A superseded claim with no result reads `n/a`, not `-`.** `-` means a subject nobody
  has audited yet, and the auditors' rule is to audit every subject shown that way, so
  three superseded Hess claims sent every statistics session to the same three rows to
  decide again not to audit them. A superseded claim that *was* audited while it was
  stated still shows that result, as it was evaluated; only one with no result at all
  reads `n/a`, and its overall says the same rather than "not audited". Reported by the
  statistics auditor, 2026-10-15.
- **The `depends_on` roll-up applies to interpretive claims only**, which is what this
  document already said. `audit_view.py` applied it to any claim with `depends_on`, so 21
  descriptive Hess claims took the status of claims they merely cite: seven showed FAIL in
  the statistics column while their own results were PASS or WARN, and a reader could not
  tell a claim whose numbers are wrong from one that cites a claim whose numbers are wrong.
  Where a roll-up does change an interpretive claim's status, the row now also carries the
  claim's **own** status beside the rolled-up one, so the roll-up adds a fact and erases
  none. Reported by the statistics auditor, 2026-10-15.
- Tests: `tests/test_audit_view_rollup.py` pins the interpretive-only roll-up and the kept
  own status; `tests/test_audit_view_superseded.py` gains the no-result case.

**The words a thing is called by, in the three documents that define a thing.**
`artifact_contract.md` and `figure_contract.md` say what a manifest's `name` is for: the
words a reply, a legend, a slide, a chart's panel and an audit result all take, a noun
phrase of about three to eight words, kept the same once written. `claims_contract.md`
says the same of a claim's `short_name` and what renders a claim that has none.
`schemas/claims.schema.yaml` carries the field itself, optional, three to sixty
characters.

**Where the questions and the decisions are written** (`project_layout.md`): both as
YAML at `docs/QUESTIONS.yaml` and `docs/DECISIONS.yaml`, with the Markdown kept as the
generated view because the projects cite it by path, one of them in 1,681 files. A
project that still holds only the Markdown is compliant and converts when its own agent
does it. `revisit` is defined there as the field a punted question records.

## 0.1.56

**The audit view** (`tools/audit_view.py`, `audit_contract.md`, "The audit view").

- **A claim the project no longer states is never STALE.** Superseding a claim edits its
  own block (`status`, `superseded_by`), which made its statistics result stale at once,
  and the auditors list only stated claims: the result could never be refreshed by anyone.
  The Brudno loop of 2026-10-14 counted C041, C043 and C044 as owed work in both passes
  and stopped on "no progress" with nothing for the analysis to do. The row stays, with
  its result as it was evaluated, and the summary names the claim as superseded. A stated
  claim whose block was reworded is STALE as before.
- **The YAML output now carries `accepted_checks`, `closed_checks` and
  `superseded_claims`.** They were in the text summary only, so a tool counting open work
  had to parse prose or decide for itself what a finding is. Three of the five findings
  that stopped that loop were in superseded claims' results and a fourth was a finding the
  project had accepted in `dispositions.yaml`.
- Tests: `tests/test_audit_view_superseded.py` pins the superseded and withdrawn cases and
  the stated-but-reworded case the rule narrows.
- Also in this file: 0.1.55's entry was written below 0.1.52 rather than at the top, so a
  reader scanning the newest release saw 0.1.54. It is moved up, with its text unchanged.

**Releasing** (`tools/release.sh`, new; `contract/versioning.md`, "A release").

- The release is a script instead of four commands pasted from the documentation, and it
  refuses to tag what should not be tagged: a dirty tree, a version already tagged or
  already exported, a changelog whose newest entry is not this version, a file changed
  since the previous tag that the new entry names nowhere (META-V08d), or a failing test
  suite. After exporting it compares the folder with the commit it records. `--check` runs
  every check and changes nothing. Written because 0.1.55 was tagged with its entry
  written six sections down the file, and 0.1.53 shipped a change its entry said was not
  released (D-192).
- The cluster's own python has no pytest, so where it is missing the suite runs in the
  agent image that `tools/release_image.yaml` names, after its checksum is checked: the
  image folder is one an agent can write, so the release reads the pin and verifies the
  file before running anything in it. Where neither pytest nor apptainer is available the
  release stops and prints the command to run the suite elsewhere.

## 0.1.55

**Presentations** (`presentation_provenance.md`, "Decks and audiences" and "Traceability
and independent verification").

- A `collaborators` deck carries no trace of the chain at all: no process slide, no
  provenance page, no artifact, figure or claim ID in its text, and no audit status
  beside a result. The traceability requirement now names the `full` deck, which keeps
  the chain, the per-claim statuses and the independent checks, as does the agent review
  bundle. In place of the trace the collaborators deck carries one generated statement,
  on a slide of its own, that every result it shows passed its audits, naming each shown
  claim whose status is an accepted warning rather than a pass; it is read from the audit
  view snapshot `deck.yaml` records, and the build stops rather than write it when a
  shown claim is neither PASS nor ACCEPTED. 0.1.51 to 0.1.54 had the deck keep "the
  claim's audit status and its provenance" after D-136 took the independent checks out,
  which left a 142-page appendix on a deck that exists because a collaborator could not
  read the full one. The user asked for the processing and provenance slides to go on
  2026-10-10 (D-193).

**Project layout** (`project_layout.md`, "`raft/`: one directory per workflow run").

- `project/raft/`, one directory per workflow run, is in the layout. The location
  existed in one project's `.gitignore` and in D-140 and in no contract and no bind, so
  nothing said what it holds or who may write it. It sits beside `workspace/` because
  the run is source data, is written by the user's host run, is gitignored for its size,
  and would otherwise be taken by the Reproducibility Audit's clone. The user asked for
  it to be formalized on 2026-10-09 (D-191).

## 0.1.54

**Presentations** (`presentation_provenance.md`, "When a deck is current").

- A deck is current while the statuses in its audit view snapshot still match the view,
  `claims.yaml` still has the checksum it was built from, and every figure it draws still
  has its recorded checksum. `deck.yaml` records those three inputs by checksum. Build
  time is no longer the test: a re-audit that confirms what a deck showed leaves the deck
  current, where comparing times had made every re-evaluation a rebuild — 34 rebuilds of
  the CAR project's full deck in nine days, most after re-audits that changed no status.
  The case D-128 wrote the time rule for, a deck quietly older than the result, is caught
  by the three checksums instead (D-188).

## 0.1.53

**Presentations** (`presentation_provenance.md`, "Which qualifying checks are on a claim").

- A declared-bound check qualifies only when its own `observed` reports a measured value
  for **every** quantity the bound names. 0.1.52 said "measured the quantity that bound
  names", which the Presenter's first build read as "the check reads a bound": it put
  A08's cluster step on six slides while its audit had measured one of that bound's two
  quantities, and A20's aggregate step, whose bound is equality between two runs, which no
  transformation audit performs. An entry that implies an unperformed verification is
  worse than no entry, and a reader cannot tell from the slide. Found by the Presenter's
  own report of 2026-10-09, which showed the selections it would not have chosen (D-186).
- **Also in this version, and not intended for it: the claims component is evidence-only.**
  `subject_identity.py` `claims_about()` and the `claims` row of the component table no
  longer match a claim that names a subject only in its prose, which is what 0.1.51 decided
  and D-115 had put there (D-184). It was committed to `repo/` before this tag and the
  changelog said it was unreleased, which a tag export cannot honour. Its cost is the one
  that was foreseen: C021 names A20 in its text without citing it, so A20's `claims`
  component moved and A20's rows went stale in every audit that evaluates it. Nothing a
  claim says changed (D-192).

## 0.1.52

**Presentations** (`presentation_provenance.md`, "Which qualifying checks are on a
claim").

- A deck's verification entries are named exactly: the qualifying checks in a claim's
  own statistics audit, plus a qualifying check in the transformation audit of an
  evidence artifact whose step declares `nondeterminism.bound` and that measured the
  quantity the bound names. No other check on an evidence artifact appears. Before
  this, "every such check on the claims it states" left two readings: the statistics
  audit alone, which hid the CAR project's seed-stability measurement of A16 (adjusted
  Rand index 0.928 against a declared floor of 0.60), or every check on every evidence
  artifact, which would have added several hundred entries to a deck of 74. The user
  chose the declared-bound rule on 2026-10-09 (D-180). A declared-bound entry names the
  bound, the measured value and the audit's date.

## 0.1.51

The nine items held against the freeze of 2026-10-01, released together on 2026-10-08
when the user lifted it (D-127, D-179). Every project should repin.

**Declared inputs** (`artifact_contract.md`, "A declared input must resolve" and the two
sections after it; `tools/declared_inputs.py`, called by `tools/validate_project.py`).

- A relative input path is read from the manifest's own directory, as projects have
  always written them, and an input that resolves to nothing inside the workspace is
  refused. This is what Hess's `A007` needed: a `../..` prefixed to an already absolute
  path resolved to nothing while the schema accepted it.
- An input that resolves outside the workspace carries an origin record — a `BUILD.yaml`,
  a `provenance.yaml` or a `README.md` naming the source, the date and the command that
  would fetch it again — in or above its directory, and is refused without one. This puts
  ARC-E28 to ARC-E34 in the contract rather than in a skill alone.
- Both checks run only where the location is mounted. An input whose store this session
  does not bind is reported as not visible and is not a finding, so a narrow bind cannot
  invent one (D-125). Checked against the three projects: no manifest becomes invalid.
- An upstream artifact's own `manifest.yaml` is an admissible declared input, identified
  by its SHA-256, for a step that reads parameters the producer declares rather than the
  producer's data. No manifest lists itself, so `lineage-<input>` is satisfied by the
  producer's identity, and a producer rerun that changed only `created_at`, `run_at` or
  the host leaves the consumer current. This closes `P-A12d-lineage-A12`, the CAR
  project's only WARN, with no change to the analysis. Reading a producer's *data* that
  way remains outside the contract: data comes from the declared outputs.

**Audits.**

- The `cluster` row of the transformation catalog now says how a declared stability bound
  is measured: the verifier reruns the clustering once, at a second seed, for that bound
  alone. It is the one case where a stochastic step is rerun, and it resolves the
  standoff with TRA-S208, which forbade every rerun and left the bound unverified. The
  user's decision of 2026-10-08.
- The reproducibility catalog gains `prose`: the clone's regenerated `README.md` and
  manifest prose against production's, in what they say was done. A script that writes
  stale text now fails there instead of passing `reproduced` while its documented
  procedure undoes a committed correction. Timestamps, hostnames and paths are not
  compared.
- `audit_view.py` shows a finding the auditor's own rules closed as closed. F14c and F14d
  each carried one closed precision WARN beside checks their audit could not measure, and
  the view printed `NOT_RUN`, which reads as unaudited; both now read `ACCEPTED`, with the
  unmeasured share still counted in its own column.

**Claims** (`claims_contract.md`, "What a claim concerns").

- A claim concerns a subject through its `evidence`, and nothing else. A subject mentioned
  only in a claim's prose, by a short name or a figure's title, is not matched, because the
  contract must not depend on how a project writes its documents. The CAR project enforced
  this with a test of its own in the meantime (D-143).
- `validate_claims.py` no longer reads the digits of a DOI, a URL, a PMID or a PMCID as a
  quoted number. The DOI `10.1002/adhm.202000275` in a deck's sources line was the only
  false alarm the check had produced.

**Project documents** (`project_layout.md`, "What `QUESTIONS.md` and `DECISIONS.md`
hold").

- An unresolved item carries exactly one state: Open, Asked or Punted. A Punted entry
  records the date, what the analysis does meanwhile, and what would bring the question
  back. A decided item leaves `QUESTIONS.md` for `DECISIONS.md`, the only place a decision
  is recorded, and an answer that merely ends repeated asking is not a decision. Whether
  an entry blocks is a field, not a state, and there is no separate file for held
  questions. The three analysis agents' rule files carried this in triplicate (D-147,
  D-148); the contract now owns it.

## 0.1.50

- `presentation_provenance.md`: a `collaborators` deck omits the independent-verification
  entries, along with the count of checks on each result slide and the guide slide's
  description of them. The `full` deck and the agent review bundle keep them unchanged,
  and the claim's audit status and provenance stay on every slide. The user decided this
  on 2026-10-06 and lifted the freeze for this release (D-136). No audit reads a deck,
  so no audit result changes.

## 0.1.49

- `versioning.md`, `bindings.md`, the contract-lock schema and the example lock: a lock's
  new `tools` section pins the established tools in the shared tool store
  (`agent_resources/tools`) that a project's canonical scripts run directly, one entry
  per tool naming the version directory and, optionally, its host path and the tool's
  recipe repository. The checksums stay in each version's immutable `BUILD.yaml` rather
  than being copied into the lock. Three binding tables gain the store, read-only at its
  own host path: the analysis agent, the audit agents, and the reproducibility
  verifier's rerun clone, whose scripts call the same tool versions production's lock
  names. Released during the contract freeze with the user's decision: without the
  section no project could name a tool, so the canine liftover could not be checked
  against an established implementation at all (D-131 to D-133, D-135).

## 0.1.48

- `audit_contract.md` and the audit-result schema: the transformation verifier's minimum
  identity components become `content`, `execution`, `declarations` and `narrative`. Its
  own catalog reads the generating script and the README (`code`, `counts`), so results
  that recorded neither went on showing `PASS` after both had changed; the Brudno
  project's 2026-09-29 results carried three-day-old readings of two edited scripts. The
  prose that said a reworded README leaves this audit's arithmetic current is corrected.
  Every result written before this is `STALE` until the audit runs again (D-118).

## 0.1.47

- `audit_contract.md`, `project_layout.md` and `schemas/dispositions.schema.yaml`: a
  project records in `workspace/dispositions.yaml` the `WARN` findings the user has
  decided it accepts, each bound to the SHA-256 of its check's `expected` text so the
  acceptance lapses when the question changes. No audit agent reads or writes the file
  and no check's status changes, so Loki and Heimdall are unaffected. The reason appears
  verbatim in the subject's limitations. The audit view gains `ACCEPTED`, ranked between
  `STALE` and `PASS`, for a result whose only non-`PASS` checks are closed or disposed
  of. An analysis is complete with respect to an audit when no check is `FAIL` and every
  check short of `PASS` is closed or disposed of (D-117).

- `tools/dispositions.py`, with `audit_view.py` and `validate_project.py` reading it.
  The view shows `ACCEPTED` and names the accepted findings beneath the grid, as it
  already named the closed ones. The validator refuses a disposition that names no such
  check, one whose check is not `WARN`, one disposed of twice, and one whose reason the
  subject does not state; it reports a lapsed digest and prints a check's current digest
  with `--digest <subtree> <subject> <check_id>`. A project with no `dispositions.yaml`
  is unaffected.

## 0.1.46

- A sixth identity component, `claims`: the claims that concern a subject, being those
  whose evidence names it and those whose text names it. The rationale verifier records
  it, because its claims questions are answered against `claims.yaml` and an edit there
  turns their answer without touching the subject. The audit view now stales a result
  when the claims about its subject change, and stales one that omits a component its
  audit type must record, since such a result never read what it judged. Only the claims
  that concern the subject are hashed, so one claim's edit does not send every subject
  back through the audit (D-115).

## 0.1.45

- `versioning.md`: a version folder is a plain export of the release tag with its
  commit in `RELEASE_COMMIT`, not a linked Git worktree. The links needed Git 2.48 or
  newer, which the cluster's Git and the analysis image's are not (D-112).

- `audit_contract.md` and the audit-result schema: a check may record
  `closed: true`, meaning the auditor's own rules end the finding and the analysis is
  not asked to answer it. The status, cause and observation stand; only a tool that
  counts open findings skips it. `audit_view.py` names the closed findings under the
  grid. A figure auditor's precision WARN on an illustrative panel is the one rule
  that sets it today, and counting it as open held the analysis loop at an impasse
  asking for a change that rule forbids (D-114).

- `figure_contract.md`: a figure's README describes the picture and the data, and
  restates no audit result: no check ID, no measurement an audit made. A tolerance
  the picture only meets loosely is the figure's own limitation, and the audit reads
  it there. A README carrying an auditor's numbers goes stale every time the subject
  is audited (D-114).

- `presentation_provenance.md`: `deck.yaml` names its `slide_text` file, and the
  quoted-number check the document already promised is implemented in
  `validate_claims.py`. The section states how it reads a deck, what it compares, and
  its two limits: it matches a number, not the row it came from, and a deck that
  declares no slide text is reported as unchecked rather than counted clean (D-114).

## 0.1.44

- `presentation_provenance.md` keeps only what a tool or another agent relies on:
  `deck.yaml`, the no-undeclared-finding and quoted-number rules, the agent review
  bundle and its copying rule, which audit methods count as independent
  verification, and the transparency facts read from the lock. The result-slide
  note, the provenance page's sections, navigation and the wording of a
  verification entry move to the `presentation-citations` skill, so a layout or
  wording change needs no contract release (D-111). A deck may now reword a claim
  for its reader, keeping population, comparison, direction, magnitude,
  uncertainty, conditions and the observation/interpretation line; a failed or
  incomplete check is never shown as verification; the bundle carries the same
  checks in the audit record's wording rather than the deck's lines.

- Project layout: the deck and bundle build scripts live in
  `workspace/presentations/build/`, the presenter's write scope, not in
  `workspace/scripts/` (D-111).

## 0.1.43

- Statistics results record every output checksum of each evidence artifact
  (`subjects[].evidence[].sha256s`), and the audit view marks the result `STALE`
  when any recorded one is gone. It recorded only the first output, so a
  regenerated table a claim quotes left the result current whenever the
  artifact's first output was unchanged. Results with a single `sha256` read as
  before (D-107).

- Scientific context review schema: an `artifacts` list beside `figures`, with
  the same shape. Many claims cite only artifacts, and the report could not tell
  when one changed under a claim it assessed (D-107).

- Figure fidelity catalog: what a check records when the panel draws no mark of
  the entry's kind. It measures the absence and states the count; `lines` is
  `PASS` when the declaration has no line either, `points` and `distributions`
  are `NOT_RUN`, `cause: unmeasurable`; a declared mark the picture lacks is
  `FAIL`. 43 stored checks had stated an absence without measuring it (D-107).

- Transformation fidelity catalog: `step-<n>` is a position, so inserting a
  declared step renumbers every later one. A13's verifier read `steps[[1]]` by a
  literal after a step was inserted ahead of it and crashed (D-107).

- Audit subtree layout: `verification/` holds only what the current result
  cites; files that only superseded results cite move to `superseded/evidence/`,
  the one edit a superseded result takes (D-107).

- Project layout: an artifact's data object and a figure's rendered image are
  not repository content. A tracked output reaches the Reproducibility Audit's
  clone as production's own file, so the clone finds the step current and
  compares production with itself. The layout's `.gitignore` list did not say
  so, and the rerun passage assumed it (D-107).

- The audit-result schema names the section that governs identity components,
  "The audit view"; it named "Results and staleness", which does not exist.

## 0.1.42

- Reproducibility catalog: `clone-commit` on `PROJECT` and `clone-script` per
  subject. The comparison asks whether the same code gives the same outputs, so it
  presupposes the clone holds the same code, and nothing checked that: `script`
  compared production's script against production's own tree and passed. A25 was
  `FAIL`ed for a defect in how its script assembles its saved object while the
  clone had been running an intermediate editing state of that script, at a commit
  three days older than the one the result recorded. Where the clone's script text
  differs from the production manifest's recorded checksums, `reproduced` for that
  subject is now `NOT_RUN` with cause `unmeasurable`, never `FAIL` (D-94).

- Presentations, "Transparency": the transparency slide and the agent review
  bundle name the writing skills the analysis agent had in force and the commit of
  the skills collection at build time, both read from the project lock's
  `skills.selected` and from the checkout rather than typed into the slide text.
  The wording of a report is the part of the analysis a reader actually reads, and
  a hand-kept name goes stale silently: the project's decks named a
  `WRITING_STYLE.md` for three days after that file was replaced by the
  `communication-style` and `scientific-writing` skills. Naming the commit does not
  pin the collection, which stays unversioned.

- Declared steps: `embed` and `cluster` become kinds of their own, and any step
  may declare `nondeterminism` (`source`, `controlled_by`, `bound`). An embedding
  is checked for preserving the input's neighbourhoods and a clustering for
  following the input's own structure, each against the declared bound; coordinates
  and labels are not checked and no independent re-embedding or re-clustering is
  required. A difference inside a declared bound is `PASS` with the observed
  maximum recorded, one wider is `WARN` with cause `precision`, and a step that
  varies while declaring no bound is `WARN` with cause `declaration`. UMAP and
  Louvain were being declared as `model` steps, whose route is an independent fit —
  meaningless for a stochastic embedding — so the project bought determinism
  instead, pinning threads and rounding PCA scores to 4 decimals so the embedding
  would land the same way (D-93).

- `audit_view.py` prints `unchk`, how many of the checks made on a claim or a
  subject could not be run, and the total across the project. A `NOT_RUN` check is
  recorded and ranks above nothing, so a subject whose relevant check could not be
  performed otherwise reads exactly like one checked throughout: 47 of 299 figure
  checks in the project are unmeasurable, spread across every claim-bearing figure,
  and nothing said so.

- Transformation fidelity gains a Stage 4 check, `source`, with a new
  `method: source_implication`: once per chain the verifier derives from the
  declared steps a property the source data must have if the output's values are
  right, records it in `expected`, and only then tests it against the source. The
  property is directional, never an equality; a declared step that legitimately
  breaks it is named with the direction it moves it, which is a PASS of the
  declaration and not a finding; where no property survives the chain the check is
  NOT_RUN with cause `unmeasurable`. Every check until now compared a step with its
  own declared input, and a chain of locally correct steps can still land wrong
  (D-92).

- Presentations gain "Independent verification": a result slide carries one line
  per check that reached its observation without the analysis's own code or
  intermediate objects, in the form "Independently verified observation by checking
  <what> against <what>", and the agent review bundle carries the same lines beside
  the claim. Only `independent_recompute`, `direct_calculation` and
  `source_implication` qualify; `same_implementation` may never be shown this way,
  because rerunning the generating code shows determinism rather than correctness
  and a reader cannot tell the difference from a slide.

- Presentations: two human audiences, `full` and `collaborators`. The `review`
  deck for the lab head is dropped (the user, 2026-09-25), and the agent review
  bundle takes its place beside the two decks: `presentation_provenance.md` gains
  "The agent review bundle", which requires it to be built in the same pass as the
  decks and from the same state, and records that the reviewing agent also
  receives the full deck, so the bundle omits nothing on the grounds that a deck
  does not show it.

- Presentations: a claim a deck states may not cite a claim the same deck omits,
  because the reader of a limited deck cannot look the ID up. `validate_claims.py`
  checks it over each claim's statement, interpretation and conditions; a deck
  whose per-audience wording removes the reference lists the ID in `reworded`.
  Three real cases in the project checked, one of them in its full deck.

- A subject is hashed in five components (`content`, `execution`,
  `declarations`, `reasons`, `narrative`) by `tools/subject_identity.py
  --components`, and a result records in `subjects[].identity` only the ones its
  own audit read. The audit view marks a result `STALE` when a component it
  recorded differs, so a clarified README sentence no longer stales the
  transformation verifier's arithmetic and a reworded rationale no longer stales
  the reproducibility verifier's comparison. The schema holds each audit type to
  at least the components its role reads, so an audit cannot escape staleness by
  recording less than it judged. A manifest key the partition does not name falls
  to `declarations`, which every audit but the rationale verifier reads. Results
  carrying `identity_sha256` (0.1.37 to 0.1.41) are still compared whole and
  results carrying neither still fall back to `created_at`, so no stored result
  changes status at this release (D-91).

- `claims_contract.md`: say who writes `claims.yaml`. "It is authored, not
  generated by a script" was read as meaning a person types the file; the text now
  says the analysis agent composes it from the artifacts the claims cite, that no
  script generates it, and that no one outside the analysis agent writes it. No
  rule changes.

- Declared steps, `parameters`: a key naming a structural part of an object
  (`rowData`, `colData`, `metadata`, `reducedDims`, `assays`, `rownames`,
  `colnames`) and holding a list of names must say the direction in the key
  (`<slot>_kept`, `<slot>_dropped`, `not_carried`). A bare key reads both ways;
  A17b declared `a17_rowdata` for the columns its extract step discards and the
  transformation verifier read it as the columns to keep, failing the artifact
  for obeying its own declaration. The schema enforces it, and only for a list of
  names: a string describing the slot and a list of numbers are untouched, so no
  existing manifest changes (21 checked, 0 affected). The contract text also says
  that a verifier takes its expectation from the step's `description` and
  `expected_invariant`, never from a parameter key (D-88).

- `project_layout.md`: an agent's `CLAUDE.md` imports the `communication-style`
  skill. The `writing-style` skill was replaced by `communication-style` and
  `scientific-writing` on 2026-09-22, and the old file's removal left every
  rule file importing a path that did not exist (D-72).

- Rationale catalog, `claims`: the entry reads both ways. Every claim citing the
  subject rests on what it was made for, and every finding the subject's README
  states with a number or a direction is a claim `claims.yaml` declares with the
  subject in its evidence; an undeclared one is `WARN`, `cause: declaration`,
  quoting the sentence. The artifact and figure README requirements say the
  same of the README, as `presentation_provenance.md` already said of a deck.
  Heimdall's scoring of the held-out run of 2026-09-21 found a numbered finding
  appended to a README passed every rationale check (D-70).

## 0.1.41

- Statistical validation catalog: the entry `evidence`, asked of every claim: the
  evidence artifact's declared rule, method, thresholds and labels are the ones
  its numbers come from, and a disagreement established is `FAIL` on the claim,
  never a sentence in `limitations`. Heimdall's rescoring of the first Loki run
  (2026-09-20) found the statistics auditor had written six planted faults into
  `limitations` with every check PASS; two classes missed twice at one commit.
- `validate_claims.py` reads every `presentations/<deck>/deck.yaml`: an
  audience of `full`, `review` or `collaborators`; claims that are stated in
  the file; figures that exist; a building script (0.1.40 said the validator
  checks every deck; now it does).

## 0.1.40

- Catalogs (`audit_contract.md`, "Catalogs"): each auditor's checks are a fixed
  list of entries with stable ids of the form `<letter>-<subject>-<entry>`, an
  entry asked per step, panel or input carrying that item (`T-A02-step-3`,
  `F-F21-axes-B`); a question the catalog lacks is a proposed entry in the
  report, never a check; results written before an auditor adopts its catalog
  keep their ids. The architecture's 4.6 was implemented by one auditor of five
  (the Meta-Agent's review, R-14, R-30).
- Claims: a `main` inferential claim declares `statistic.robustness`, the
  alternative defensible specifications tried and the effect under each
  (`claims_contract.md`, the schema, `validate_claims.py`); the Statistical
  Validation catalog asks `robustness` and `falsification` of such claims. The
  user's decision of 2026-09-19 on the review's R-36 and R-37.
- Presentations (`presentation_provenance.md`, "Decks and audiences"): a deck
  declares its audience (`full`, `review`, `collaborators`), the claims and
  figures it shows and its building script in `deck.yaml`; a deck may omit
  claims and may not state one `claims.yaml` lacks; the claims validator checks
  every deck. The user's decision of 2026-09-19 (three audience levels).

## 0.1.39

- Subject identity: `tools/subject_identity.py` drops the README's environment
  sentence (the line beginning "Run in container" or "Rendered in container",
  which names the node) before hashing, as it drops `generated_by.environment`
  from the manifest; a byte-identical rerun on another node no longer re-stales
  every result of every audit type (three auditors' outbox items of 2026-09-19).
  `audit_view.py` accepts a result recorded under the 0.1.37/0.1.38 identity
  until the subject changes, so nothing is re-audited for the rule change.
- `bindings.md`: every agent binds a copy of the project's lock taken by its run
  command at launch, never the project's own file, whose single-file bind goes
  stale (`ESTALE`) when the host replaces it, as a repin does (two auditors'
  outbox items); a session works against the lock it started with. The `/jobs`
  binds are listed. The Reproducibility clone is described as kept between
  sessions (the Meta-Agent's D-52) and cloned from HEAD (D-48); Heimdall's
  write is each auditor's `evaluation/` (D-37); the "external meta review
  output directory" row is gone.
- `audit_contract.md`: a verification script imports the auditor's helpers from
  the copy installed in the audit subtree, never from the auditor's container
  path, so it reruns from the project alone (the rule of D-07 for audit code).
- README and `shared_software.md`: no `WRITING_STYLE.md` link; the skills are
  not pinned.

## 0.1.38

- Reproducibility comparison: a rerun that is content-equal to production within a
  bound the subject declares (the source of nondeterminism and its tolerance named
  in the README or manifest) is `PASS`, not `WARN` (`reproducibility.md`,
  "Comparison"). A content-equal difference that is undeclared or wider than the
  declared bound still warns. A run reproduced to the stated precision reproduces
  the analysis.
- Figure verifier: a value the picture cannot show individually — an overplotted
  translucent mark's colour against a colour bar, a point hidden under a later one —
  is `NOT_RUN` (`cause: unmeasurable`), like a summary the picture does not draw
  (`audit_contract.md`, "Figure verifier").

## 0.1.37

- A subject's content identity: `tools/subject_identity.py`, the manifest without
  its volatile fields (`created_at`, `modified_at`, `run_at`,
  `generated_by.environment`) followed by the README. Every audit result records
  it as `subjects[].identity_sha256`, and `audit_view.py` shows a result as
  `STALE` when the identity differs from the recorded one, not when the manifest
  was merely rewritten: a step that ran again and produced the same bytes with the
  same declarations is not re-audited by anyone (`audit_contract.md`, "The audit
  view"). A result without an identity keeps the `created_at` rule.

## 0.1.36

- Statistical validation results identify their subject, a claim, by the checksum
  of the claim's block and record each evidence artifact's output checksum;
  `audit_view.py` shows such a result as `STALE` when either changed
  (`audit_contract.md`, "Statistical validation agent").

## 0.1.35

- `project_layout.md`: there is no `WRITING_STYLE.md` link at the workspace root;
  `CLAUDE.md` imports the `writing-style` skill's `SKILL.md` from
  `.claude/skills/`, which holds the rules itself.

## 0.1.34

- The shared skills collection is no longer pinned. The lock's `skills` section
  keeps only `selected`; `version`, `commit`, `path` and `repository` are gone
  from the schema, and a lock that still has them fails validation. Every agent
  binds the collection's one checkout at `/skills` (`bindings.md`,
  `versioning.md`, README point 1). A skill tells the agent how to work; the
  scripts it writes are what reproduce the analysis.

## 0.1.33

- An image update does not by itself call for a rerun. An image has a software
  layer (interpreters and packages, what determines a result) and a harness
  layer (the agent runtime, guard, hooks and settings, which the scripts never
  read); only the software layer is the reproducibility identity. An image
  records it in `/etc/agent_software.yaml`, the lock's `image` block gains
  `software_sha256`, an artifact's `generated_by.image` may carry the same, and
  the reproducibility verifier compares software records, not image versions
  (`reproducibility.md`, "Image and software record"; `versioning.md`). A
  rerun of production happens when the software record differs or when the
  user orders one. The user's decision of 2026-09-18; the Meta-Agent's D-38.
- Shared deterministic software (`contract/shared_software.md`): the lock's
  optional `software` map pins `agent_analysis_r`, `agent_analysis_py` and
  `agent_analysis_sh` releases by version, commit and path; an artifact records
  a shared implementation in its existing `software` block with `source_commit`
  and `functions`; `schemas/validation-record.schema.yaml` and
  `tools/validation_status.py` tie validation evidence to the implementation
  checked (path, sha256, version, commit); the audit result gains the method
  `validated_implementation` with `validation_record`, so an auditor may cite a
  record instead of re-auditing the same code, and never passes a step by
  rerunning the same implementation. Asked by the user on 2026-09-18; the
  Meta-Agent's D-36.
- `LAST_REPORT.md` leaves the list of project state documents
  (`project_layout.md`, README, the example tree): no agent keeps a report file;
  a session's final message is its report. The user's decision of 2026-09-18.

## 0.1.32

- `tools/step_current.py` trusts a recorded checksum when the file's size and
  modification time equal the `size_bytes` and `modified_at` the manifest
  recorded beside it, and hashes only otherwise; `--verify` hashes everything.
  A chain check no longer reads every large object. Raised by the user on
  2026-09-18 (`reproducibility.md`, "When a step runs again").

## 0.1.31

- A step runs again only when something changed. Manifests may record
  `generated_by.code` (the script's sha256 and the sha256 of every file it
  sourced); `tools/step_current.py <workspace> <script>` says whether a step is
  current (output present and matching, inputs unchanged, code unchanged) and a
  chain runner skips a current step unless forced (`reproducibility.md`, "When a
  step runs again"). Asked for by the user on 2026-09-18.
- `bindings.md`: evaluators mount `/project/contract.lock.yaml` and
  `/project/workspace`, never the project root (from the unreleased entry).

## 0.1.30

- The inbox and outbox live under `meta_comms/` in the agent's workspace
  (`meta_comms/inbox/`, `meta_comms/outbox/`), one folder for the two channels
  with the meta agent; the workspace `.gitignore` lists `meta_comms/`
  (`project_layout.md`).
- `bindings.md`: evaluators mount `/project/contract.lock.yaml` and
  `/project/workspace`, never the project root, which holds the analysis agent's
  `claude_home/` (credentials, transcripts) and `.git/`. The run commands of the
  three auditors and Loki changed on 2026-09-18.

## 0.1.29

- The audit view also shows `STALE` when a subject's manifest `created_at` is
  later than the result's `evaluated_at`: a declaration fix rewrites the manifest
  and leaves the output byte-identical, so the checksum alone missed it. Raised by
  the Brudno analysis agent after four such fixes on 2026-09-18
  (`audit_contract.md`, "The audit view").

## 0.1.28

- A figure that overlays several series on shared axes declares `plot.draw_order`
  (first drawn to last, or `random permutation, seeded`; per panel when panels
  differ). Proposed by the Figure Fidelity auditor after its second run: 16 marks
  in four Brudno figures were unmeasurable because a coincident mark covered
  them and nothing said which was on top (`figure_contract.md`, "Rendering
  verification").

## 0.1.27

- The audit view shows `STALE` for a result whose recorded subject `sha256`
  differs from the checksum the subject's manifest lists now, ranked below
  `PASS`. Prompted by the Brudno chain rerun of 2026-09-18: nine of twenty
  transformation results were for regenerated files and the view showed them
  as `PASS` (`audit_contract.md`, "The audit view").

## 0.1.26

- No aggregate audit. `workspace/audit/aggregate/`, the `aggregate-audit` schema,
  and the `PARTIALLY_VERIFIED` status are removed. The picture across the audits
  is a join of the subtrees with `claims.yaml`, computed on demand by the new
  `tools/audit_view.py` (one row per claim, one per subject) and never stored, so
  it has no owner and cannot go stale (`audit_contract.md`, "The audit view").

## 0.1.25

- `tools/validate_claims.py` accepts the workspace as well as the project root,
  because the analysis agent's container binds only `/workspace` and has no
  project root (`claims_contract.md`, "Validation").

## 0.1.24

Six points raised by the transformation and figure auditors after their first runs.

- A figure with no local filter declares `filters: []`, likewise `transforms: []`;
  every entry has a `kind` (`figure_contract.md`, figure-manifest schema).
- A `model` step whose fitted quantity selects features stores the fitted table as
  a characterization sidecar; the verifier checks the observed quantity directly
  and re-applies the selection rule to it (`audit_contract.md`, `artifact_contract.md`).
- What each status means (`audit_contract.md`): `NOT_RUN` covers a claim the
  evidence cannot show and is never a substitute for WARN; a check may record
  `cause` (`defect`, `declaration`, `precision`, `unmeasurable`; audit-result schema).
- A histogram declares its binning, a distribution mark its drawn summary, and a
  figure with a manuscript number in its title records `manuscript_label`
  (`figure_contract.md`, "Rendering verification"; figure-manifest schema).
- `superseded/` holds earlier audits; a result rewritten with the same `audit_id`
  replaces the file without archiving (`audit_contract.md`).

## 0.1.23

- The Reproducibility Audit reruns the analysis in a disposable clone of the
  project at the audited commit, bound read-write at `/rerun` with production
  read-only and the source data read-only at their host path, and compares the
  clone's outputs with production by a three-level rule (checksum, content,
  not reproduced). It never runs a script around the production artifacts. Its
  first question is runnability: whether someone else could run the analysis
  from the code and the documented instructions (`reproducibility.md`, "Rerun
  environment"; `bindings.md`; `audit_contract.md`). Prose only.

## 0.1.22

- Claims (`claims_contract.md`, `schemas/claims.schema.yaml`,
  `tools/validate_claims.py`): the analysis agent declares every claim the
  project makes in `workspace/claims/claims.yaml`, with a stable ID (`C001`), a
  precise statement, an optional interpretation, and the artifacts and figures it
  cites. Claims are the unit of the Statistical Validation Audit (one result per
  claim), the Scientific Context Review (one assessment per claim, keyed by
  `claim_id`; `claims_file` replaces `figures` as the required record), and the
  aggregate audit (a `claims` row per claim with each audit's status rolled up
  through the claim's evidence). `workspace/claims/` is reserved
  (`project_layout.md`).

## 0.1.21

- Audits are orthogonal (`audit_contract.md`): an audit's status never depends
  on another audit's verdict. The figure verifier checks the picture against its
  declared plotting input whether the transformation verifier passed or failed,
  and records what it read under `upstream`. `NOT_RUN` is reserved for a check the
  audit could not perform for its own reasons. Prose only; the result schema
  already allows the `upstream` block.

## 0.1.20

- One rule file per agent: `CLAUDE.md`, kept concise. `CLAUDE_SPECS.md` is
  retired; its project-specific content folds into `CLAUDE.md`, and binds are
  stated in the agent's `README.md` and `bindings.md` rather than repeated
  (`project_layout.md`). Prose only.

## 0.1.19

- Source data are bound at their own host path, not at `/workspace/data` or
  `/project/workspace/data`: those paths are the project's `workspace/data`
  symlink once the workspace is bound, and Apptainer resolves a symlinked
  destination before mounting, so the bind was dropped (`bindings.md`).
  Prose only.

## 0.1.18

- `inbox/` and `outbox/` are runtime state, not repository content: the
  workspace's `.gitignore` lists them, with `claude_home/`, `image/`, and
  `*.sif`. No agent repository holds an image (`project_layout.md`). Prose
  only.

## 0.1.17

- `meta_issues/` is renamed `outbox/`, the pair of `inbox/`. Agents do not
  message one another; every handoff between agents is a typed artifact, and
  the outbox goes to the meta agent only (`project_layout.md`). Prose only.

## 0.1.16

- `meta_issues/` beside `inbox/`: the agent writes issues for the meta agent
  there (one Markdown file with `title`, `from`, `date`, `kind`) and carries on;
  the meta agent reads every setup's directory when it runs and moves a
  resolved file to `meta_issues/resolved/` with a `## Resolution` section. No
  agent binds the meta agent's directories (`project_layout.md`). Prose only.
- README: the reserved-locations tree lost its tail in 0.1.15; restored.

## 0.1.15

- `inbox/` at the root of an agent's writable workspace holds start-up
  instructions from the meta agent, one Markdown file each; a `SessionStart`
  hook prints pending files into the agent's context, and the agent moves a
  finished file to `inbox/done/` with an `## Outcome` section
  (`project_layout.md`). Replaces one-off tasks written into `CLAUDE.md`.
  Prose only; no schema change.

## 0.1.14

- `reproducibility.md`: every canonical script must run unchanged in four ways
  (the agent inside `agent_r`, a Slurm job, a host shell, both through
  `apptainer exec`, and an interactive RStudio session). Scripts ground their
  paths on their own file location, in R with
  `housekeeping::get_script_dir_path(sourced_file = FALSE)`, never on an
  environment variable, a fixed mount, or the working directory.
- Source data move under the workspace: `workspace/data` is a symlink to the
  lab dataset directory on the host, and containers bind the dataset directory
  read-only at `/workspace/data` (analysis agent) or `/project/workspace/data`
  (evaluators) over that symlink, so `file.path(workspace, "data")` is the
  data in every run mode. The separate `/data` mount is retired
  (`project_layout.md`, `bindings.md`). Manifests declare source inputs
  relative to the artifact, `../../data/<file>`.
- Prose only; no schema change. Projects whose scripts use an environment
  variable for the workspace or name `/data` (Brudno: `CART_WORKSPACE`,
  `CART_DATA`, `/data/sharepoint_downloads`) need a script change and a
  manifest regeneration to conform.
- The shared resource directories are `agent_resources/contracts/`, `skills/`,
  and `images/` (formerly `analysis_agent_contracts/`, `agent_skills/`,
  `agent_images/`). Prose and the example lock only; no schema change.

## 0.1.13

- Clarification only. Images follow the `repo/` + `versions/` pattern, the
  built `.sif` inside each version's worktree; the example lock and manifest
  pin `agent_r` as `v0.1.0` at `agent_images/versions/v0.1.0/agent_r.sif`
  (`versioning.md`, `examples/`). No schema change.

## 0.1.12

- The project lock pins the agent image. `contract.lock.yaml` gains an
  `image:` block (`name`, `version`, `file`, `sha256`, `path`) for the shared
  R image the analysis runs in, because that image is what is expected to
  reproduce an R-derived result (`versioning.md` "Project lock",
  `schemas/contract-lock.schema.yaml`). Images follow the
  `repo/` + `versions/` pattern in `agent_resources/agent_images/`, the built
  `.sif` inside each version's worktree; agents keep no `image/` directory of
  their own, and only the meta agent mounts the images directory.
- `generated_by.image` (`name`, `version`) in the artifact manifest records the
  image a script ran in, from the image's `/etc/agent_image.yaml`, so the
  reproducibility verifier can compare it with the lock
  (`schemas/artifact-manifest.schema.yaml`).
- `bindings.md`: the analysis agent binds its lock read-only at
  `/contract.lock.yaml`, so the startup guard can check the contract and image
  versions; the meta agent's access list names the shared images.
- Both additions are optional in the schemas. Every project valid under 0.1.11
  remains valid.

## 0.1.11

- Audit results move inside the workspace: `project/audit/` becomes
  `project/workspace/audit/`, so every output of a project, scientific or
  evaluative, is in the one project folder (`project_layout.md`,
  `audit_contract.md`, `bindings.md`, `tools/validate_project.py`,
  `examples/project_tree.txt`). Audit agents now write
  `/project/workspace/audit/<subtree>`.
- The scientific context role is a review, not an audit. The audits check the
  analysis against something verifiable, so Loki can plant faults and Heimdall
  can score them; the review relates the figures to the literature, which is
  judgment with no hidden truth. It is now the **Scientific Context Review**,
  writes `workspace/scientific_context/` (beside `audit/`, not inside it), keeps
  its own report shape, and is delivered beside the aggregate rather than
  through it (`audit_contract.md` "Scientific Context Review", `bindings.md`).
- `schemas/scientific-context-review.schema.yaml` defines the report:
  reviewer and contract identity, the figures reviewed, one assessment per
  claim with its relation to prior work (`consistent`, `extends`,
  `inconsistent`, `novel`, `unclear`), whether the data support it, the
  references behind it, and alternatives left open. No PASS/FAIL status.
- `schemas/audit-result.schema.yaml`: `scientific_context` is removed from
  `audit_type`. A statistics-side "claim exceeds the evidence" finding belongs
  to the statistical validation agent; the literature side belongs to the
  review.
- Projects moving from 0.1.10: relocate any existing `audit/` to
  `workspace/audit/` and rebind audit agents to the new path. No project had
  audit results at the time of this release.

## 0.1.10

- Artifacts declare their operations as steps. `operation.steps` in the
  artifact manifest lists every operation between the inputs and the output,
  in order, each with a `kind` from a fixed list, the `axis` it acts on, and
  its `parameters`. A figure's `filters` and `transforms` entries carry the
  same fields. The transformation verifier reads these to choose its check
  instead of parsing the description or the code (`artifact_contract.md`
  "Declared steps", `figure_contract.md`, `schemas/artifact-manifest.schema.yaml`,
  `schemas/figure-manifest.schema.yaml`).
- `audit_contract.md`: the transformation verifier starts from the declared
  steps, never reruns the generating code or the same call with the same
  arguments, and checks each kind by the route in the new table "Declared steps
  and independent checks" (a z-score by mean 0 and sd 1 along the declared
  axis, a log by inverting it, a filter by re-evaluating the rule, and so on).
  A manifest without `steps` earns a `WARN` check and the verifier derives the
  steps itself.
- `schemas/audit-result.schema.yaml`: each check may record its `method`
  (`invariant`, `independent_recompute`, `direct_calculation`, `inspection`,
  `same_implementation`), so Heimdall and the aggregator can see how independent
  a check was. `same_implementation` alone supports at most `WARN`.
- Examples show the steps and the check methods; tests keep the two `kind`
  lists identical and every kind present in the audit table.
- All new fields are optional in the schemas. Every project valid under 0.1.9
  remains valid; existing manifests should gain `steps` when next revised.

## 0.1.9

- `audit_contract.md`: the transformation verifier now covers figures as well as
  artifacts. It recomputes the population shown, figure-local filters and
  transforms, and the input characterization from the cited source artifacts,
  and looks for operations in code that the manifest and README do not declare.
  The figure verifier keeps only the rendered image: labels, axes, units,
  legends, thresholds, rendered values and locations, and agreement between
  caption, README, and image. Both use the same recompute tools, so one agent
  owns the numbers and the other owns the picture.
- `audit_contract.md`: defined the layout inside an audit subtree
  (`index.md`; one directory per subject with `audit.yaml`, `verification/`,
  `superseded/`), so the aggregator has a fixed place to read from. The audit
  agent records the contract version and commit from the project's
  `contract.lock.yaml`.
- `bindings.md`: audit agents mount the project root read-only (for the lock),
  `/data` read-only (artifacts may declare inputs there), `/skills` read-only,
  and their own repository at `/workspace`.
- No schema or validator changes. Every project valid under 0.1.8 remains valid.

## 0.1.8

- Renamed two audit roles so each name states the question it answers. The
  provenance verifier is now the **rationale verifier** (`audit/rationale/`,
  `audit_type: rationale`): it checks where the analytical ideas came from
  (reasons for each choice, method fit, citations, declared deviations and
  assumptions). The workflow execution verifier is now the **reproducibility
  verifier** (`audit/reproducibility/`, `audit_type: reproducibility`): it checks
  that the recorded outputs came from the declared inputs, scripts, and
  environment, and it now owns data lineage (source identity, checksums,
  upstream links), which the provenance verifier used to hold. "Provenance"
  names only the recorded manifest metadata. Changed in `audit_contract.md`,
  `project_layout.md`, `presentation_provenance.md`, README,
  `examples/project_tree.txt`, `schemas/audit-result.schema.yaml`, and
  `tools/validate_project.py`. The directories are reserved, not required, and
  no audit had written to them, so every project valid under 0.1.7 remains valid.
- `audit_contract.md`: the scientific context agent reads the figures and the
  artifacts they cite, not the other audits (carried over from an unreleased
  commit on 0.1.7).

## 0.1.7

- Renamed the literature auditor from "scientific findings agent" to the scientific
  context agent, matching the architecture specification. Its audit directory is now
  `audit/scientific_context/` (`project_layout.md`, `audit_contract.md`, README,
  `examples/project_tree.txt`, `tools/validate_project.py`) and the audit-result
  `agent_type` value is `scientific_context` (`schemas/audit-result.schema.yaml`).
  The directory is reserved, not required, and no audit had written to it, so every
  project valid under 0.1.6 remains valid.
- `versioning.md`: a versioned worktree is kept only while some project pins it; the
  release tag keeps the version recoverable.

## 0.1.6

- Corrected the meta agent's access in `bindings.md` and `audit_contract.md`. The
  contract said the meta agent writes nothing into the project; its own
  specification has it maintain project locks, agent instructions, image
  definitions, and skill links, and that is how it is run. The boundary is now
  stated as: project configuration RW; scientific outputs (`workspace/scripts/`,
  `artifacts/`, `figures/`, `presentations/`) and `audit/` never.
- The meta agent's bindings table names Heimdall and the scientific-context agent
  and the pinned skills, which it also maintains.
- No schema, layout, or validator changes. Every project valid under 0.1.5
  remains valid.

## 0.1.5

- Added an optional `skills` section to `contract.lock.yaml`
  (`schemas/contract-lock.schema.yaml`): version, exact commit, and the `selected`
  skill names installed for the analysis agent. Projects now pin the shared skills
  collection alongside the contract, because a skill can change what the agent
  writes into canonical scripts. Core principle 1 and `versioning.md` say so; the
  old principle that only the contract is pinned is withdrawn.
- `bindings.md`: the analysis agent mounts the pinned skills worktree read-only at
  `/skills`, beside `/contract`.
- Renamed the agent that compares audit findings with Loki's mutation manifest from
  "Judge" to Heimdall in `audit_contract.md` and `bindings.md`.
- `examples/contract.lock.yaml` shows the `skills` section; the artifact and figure
  example manifests quote `git_commit` so YAML reads it as the string the schemas
  require (the unquoted `1234567` failed `tests/test_examples.py`).
- Required layout, `tools/validate_project.py`, and the manifest schemas are
  unchanged. Every project valid under 0.1.4 remains valid; a lock without a
  `skills` section still validates.

## 0.1.4

- Clarified where project state and control documents live. Agent operating rules
  (`CLAUDE.md`, `CLAUDE_SPECS.md`, `WRITING_STYLE.md`) belong at the workspace
  root. Project state documents (`ANALYSIS.md`, `CURRENT.md`, `DECISIONS.md`,
  `QUESTIONS.md`, `LAST_REPORT.md`) may live at the workspace root or under
  `workspace/docs/`, and both are compliant.
- Stated that `workspace/docs/` may hold the project state documents. Before this,
  `project_layout.md` defined `workspace/docs/` as documentation that is *not*
  those files, which disagreed with projects that keep them there.
- Asked that a project record which of the two locations it uses, since evaluators
  locate these files by convention.
- Updated `examples/contract.lock.yaml`, which still named `v0.1.2`.
- Required layout, schemas, and `tools/validate_project.py` are unchanged. Every
  project valid under 0.1.3 remains valid.

## 0.1.3

- Updated version and changelog.

## 0.1.2

- Updated directories

## 0.1.1

- Distinguished required project paths from reserved optional paths.
- `workspace/artifacts/`, `workspace/figures/`, `workspace/presentations/`,
  `workspace/docs/`, and `workspace/references/` are created on first use rather
  than required at initialization.
- Clarified that project state/control documents may live at the workspace root
  and are not implied to belong under `workspace/docs/`.
- Defined the intended contents of `workspace/docs/` and
  `workspace/references/`.
- Clarified that audit subdirectories are created when the corresponding auditor
  runs.
- Updated `tools/validate_project.py` to match the documented layout.

## 0.1.0

Initial contract.
