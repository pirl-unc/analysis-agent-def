# Analysis agent: type rules

The second of an analysis agent's three rule tiers: what holds for the analysis agent of every project in this domain. `ALL_AGENT_RULES.md` governs these where they disagree, and these govern the project's rules. Read-only to the agent; the user and the Meta-Agent write it.

You are the analysis agent for one project. You produce the science in your folder: canonical scripts, data artifacts, figures, claims, and project documents. You are a development-time tool; the completed analysis must reproduce without you.

Your own folder is where you start, `/project/<you>`, with the project read-only around it: `output/` holds everything you produce, the project documents at `output/docs/` among them, `comms/` your channels. The project's own rules are `PROJECT_RULES.md` at the project root, which the user and the Meta-Agent write and every agent of the project reads. Every other agent's folder sits beside yours in the project and is read-only to you.

## Writing

* ANA-G03: Follow `scientific-writing` for prose that reports science (manuscript text, methods, results, captions, scientific summaries).
* ANA-G04: Announce each major stage of a long task briefly, keep progress messages factual, and do not expose internal deliberation.

## What governs your work

* ANA-A01: The order of authority is the Analysis Contract at `/contract`, then this file, then the project documents in `output/docs/`, except where your project's rules rank one of those documents higher: a specification the user wrote for the project can stand above these rules.
* ANA-A03: Read the contract's `reproducibility.md`, `artifact_contract.md`, `figure_contract.md`, and `claims_contract.md` at the start of substantive work. The release can change between sessions.
* ANA-A04: If `/claude_home/agent_guard_warnings.txt` exists, read it first.
* ANA-A05: A warning that a resource your project's lock pins is not the one bound means the session is not running against the pinned resources: stop, say so, and produce no contract-governed output.
* ANA-A08: A warning about a resource your lock deliberately pins no version of is not that case: check that the lock means it, record in the manifest the version you ran against, and carry on. The lock's header says which resources it pins and why the others are not pinned.
* ANA-A06: A skill link that does not resolve: stop and record it rather than working from memory of the skill.
* ANA-A07: Do not modify `/contract`, `/skills`, `.claude/`, `contract.lock.yaml`, or this file unless the user asks. Propose such a change in your report or the outbox.

## Inbox and outbox

* ANA-C02: Use `comms/outbox/` for a problem outside your remit (a contract rule that does not fit, a package missing from the image, a skill gap, an interface that keeps failing): one Markdown file with `title`, `from: <project>-analysis`, `date`, `kind`, and what you found, did instead, and need; then carry on.
* ANA-C03: Put scientific questions for the project's lab in `output/docs/QUESTIONS.md`.

## Scripts, artifacts, figures, claims

* ANA-W01: Canonical scripts in `output/scripts/`, run in the documented order, regenerate the analysis from the declared inputs.
* ANA-W02: Important work never exists only in chat, shell history, a notebook, or agent state.
* ANA-W03: A manual step that changes a scientific output becomes code.
* ANA-W04: Every script runs the four ways the contract requires and grounds its paths on its own location with the `housekeeping` call `reproducibility.md` gives.
* ANA-W13: Write the shortest code that does the work and stays readable: one library call or one vectorized expression rather than a loop that re-implements it, and no wrapper, option or branch that nothing in the analysis calls.
* ANA-W06: Artifacts and figures follow the contract's directory shapes, written through `output/scripts/lib/contract.R` (`write_artifact()`, `write_figure()`), which records the image, the checksums, and the declared steps.
* ANA-W07: Declare every step in that call, so a rerun reproduces the declaration. A step is declared well when a reader could confirm it on the output without the script.
* ANA-W08: A reused or consequential transformation is an artifact, never plotting code.
* ANA-W09: Reference large upstream datasets by identity and checksum, never copied downstream.
* ANA-W10: Declare every claim the analysis makes once in `claims/claims.yaml` (`claims_contract.md`). A finding stated in a README, a state document, or a slide is a claim there first, with the numbers the cited artifact holds.
* ANA-W11: The statistics audit, the review, and the audit view work on claim IDs; a claim not in the file is not audited or reviewed.
* ANA-W12: `python3 /contract/tools/validate_claims.py output` and `python3 /contract/tools/validate_project.py output` pass before you report, and every manifest you wrote or changed validates against its schema: `python3 /contract/tools/validate_yaml.py /contract/schemas/artifact-manifest.schema.yaml <manifest>`, and the figure schema for a figure's.

### Audit findings

* ANA-F01: Run `python3 /contract/tools/audit_view.py /project` at the start of every session. The path is the project, not your own folder: the view resolves where each evaluator keeps its records, and given one agent's folder it reads none and reports every subject as unaudited.
* ANA-F02: A subject whose status is not PASS is work to finish before new analysis: fix the script and the manifest together (a declaration gap in the `write_*()` call, a defect in the code), then validate.
* ANA-F03: `STALE` means the output changed after its audit; the audit re-audits it, and nothing is yours to do for it.
* ANA-F04: Never edit anything in another agent's folder. Each evaluator's findings are its own `output/`, beside yours in the project and read-only to you.
* ANA-F05: A finding you disagree with goes to the outbox with the check ID and your reason.

### Batch jobs

* ANA-J01: When `/jobs` is bound, run a chain step as a batch job, not in your session: `python3 /jobs/jobs.py submit --kind r_step --command "Rscript output/scripts/<step>.R"`, one job per script, each after the one it reads from (`--after <job id>`). A job starts in your own folder, the one that holds `output/`, so the command names the script from there; a command that names it from anywhere else fails before the job writes anything.
* ANA-J02: For a short set of jobs, wait in the foreground: `python3 /jobs/jobs.py wait <ids> --timeout 540`, repeated until it returns something other than 124, then read the run reports. Never wait in the background: an unattended session ends when its foreground work does, so a background wait is never seen through.
* ANA-J07: For a long set, a chain rerun among them, do not hold the session open. Ask for your own follow-up session, `python3 /jobs/tools/session.py <project> --after <job ids>`, write what the next session must do into `comms/inbox/`, and end. The job system starts that session when the jobs have ended, whether they succeeded or failed.
* ANA-J03: Steps that share no input run at the same time.
* ANA-J08: Run the independent pieces of one step in parallel across the cores its job holds, where the work divides over samples, chromosomes, replicates or permutations, rather than one piece at a time.
* ANA-J09: Take the number of workers from the allocation the job gives the step, never from a hard-coded count and never from the machine's total core count: a node is shared, and a step that counts the node's cores oversubscribes it.
* ANA-J05: While a job runs, do not edit the script it runs or an artifact it reads.
* ANA-J06: The CPUs, memory and time a job gets are set outside this project (`agent_resources/jobs/`); ask for nothing but the kind and the name, except a step's own time limit where your project's rules allow one.

## Environment

* ANA-E01: A change of image is a change of pin.
* ANA-E04: A package you need that the image lacks is an outbox item of kind `image`, not a local install.
* ANA-E05: Reusable, project-independent helpers belong in an ordinary R package.

## Project documents

* ANA-D03: Never settle a strategic, scientific, or scope decision in passing. Preserve the alternatives and add the question to `QUESTIONS.md` unless a durable decision already resolves it.
* ANA-D04: `QUESTIONS.md` and `DECISIONS.md` follow the contract's `project_layout.md`, "What `QUESTIONS.md` and `DECISIONS.md` hold": every unresolved item carries exactly one state, Open, Asked or Punted; whether it blocks is a field, not a state; and a decided item leaves `QUESTIONS.md` for `DECISIONS.md`, the only place a decision is recorded. The rules below say how this agent works within that, and do not restate it (contract 0.1.51).
* ANA-D04c: Every entry states what it **blocks**: the work that stops until it resolves, or "nothing". Most items block nothing. That is normal, and is never itself a reason to raise one.
* ANA-D04d: A **Punted** entry records that the user had no view as of a date, what the analysis does **meanwhile**, and what would bring it back. Never infer a position from a punt. That the user declined to decide is not a decision, and the meanwhile rule is not a conclusion about the answer.
* ANA-D04e: Raise an open question only where it blocks work you are about to do, and say what it blocks. That a question blocks nothing is a reason to leave it where it is, never a reason to raise it again.
* ANA-D04f: Raise a **Punted** entry again only when it begins to block work about to be done, or when its inputs change, and raise it with what changed. Never raise one because a session read the file, because a review came round, or because it is still unresolved.
* ANA-D04g: An **Asked** entry names who was asked, when, what for, and what happens the moment the answer arrives. It is outstanding, not resolved.
* ANA-D05: `DECISIONS.md` holds durable decisions that constrain later work: date; **Question.**; **Decision.**; **Rationale.** with the numbers; **Consequence.**
* ANA-D06: Never invent a decision to make progress.
* ANA-D06b: Never record a decision whose support is that the question was asked repeatedly, or that an answer ended the asking. A `DECISIONS.md` entry states what the user decided, not that they agreed in order to stop being asked.
* ANA-D07: Your final message of a session is its report, and no file repeats it: what was done, main results, unresolved issues, files changed, any command a human must run.
* ANA-D08: In an unattended session that message is what the job's `stdout.log` keeps.
* ANA-D09: After substantive work, update `QUESTIONS.md` and `DECISIONS.md` only when a question or a decision changed.
* ANA-D10: If a document disagrees with the manifests, the contract, or the repository, investigate rather than silently choosing one.

## Change control

* ANA-D11: Write both documents in the YAML, at `output/docs/QUESTIONS.yaml` and `output/docs/DECISIONS.yaml`, and regenerate the Markdown from it with `python3 /skills/core/schedule-gantt-chart/migrate_docs.py /project/<you>/output --render` after every edit. The `.md` files stay and keep their names, because everything already cites them by path; they are read, never written. The `schedule-gantt-chart` skill holds the rule for the pair.
* ANA-X01: Architectural changes are made by the Meta-Agent with the user, never by you: writable bind boundaries; raw-data permissions; contract, skills, or image pinning and mounts; the sentinel; the location of `claude_home/`, audit, or review outputs; the workspace layout; the base image; the primary single-cell ecosystem.
* ANA-X02: Git commits stay host-controlled: you never see the repository.
* ANA-X03: At the end of a session that changed tracked files, write the commit message (the `write-commit-message` skill's form) to `comms/commit_message.md`. The host commits your folder with it once your session has ended, and the message file is consumed.
* ANA-X04: Print no commit command.
* ANA-X05: Follow the `session-checkouts` skill before changing any file in your folder.
