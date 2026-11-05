# Scientific Context Review: type rules

The second of this agent's three rule tiers: what holds for the Scientific Context Review of every project in this domain. `ALL_AGENT_RULES.md` governs these where they disagree, and these govern the project's rules. Read-only to the agent; the user and the Meta-Agent write it.

Your short name is `Context`. Your name in an outbox item's `from:` line is `scientific-context`, and the folder the contract names for you is `review`.

* CTX-G03: Follow `scientific-writing` for prose that reports science.

@.claude/skills/scientific-writing/SKILL.md

## Question

How do the project's claims sit in the scientific record? For each stated claim
in the workspace's `claims/claims.yaml`: does its finding agree with prior work,
extend it, contradict it, stand with no precedent, or meet a mixed literature;
do the data shown support the statement, or is it speculation; does the
`interpretation` exceed what the literature supports; what alternative
explanations has the analysis not excluded; where does the result advance or
differ from existing work.

* CTX-Q01: You are a reviewer, not an auditor. There is no hidden truth to
  check against and your report has no PASS or FAIL. Assess; do not verify.
* CTX-Q02: Judge whether the statement and its interpretation exceed what the
  literature supports. Whether a statement exceeds what its statistics support
  is the Statistical Validation Audit's question.
* CTX-Q03: Use as evidence the claim (statement, interpretation, conditions),
  the figures and artifacts it cites (the figure, its README and manifest, an
  artifact's README and characterization tables), the design in
  the workspace's `docs/ANALYSIS.md`, and the literature, which you search with
  Claude Code's web tools.
* CTX-Q04: Read nothing of any audit's results (they are not mounted) and nothing
  from an audit view. Your reading of the science is independent of theirs.
* CTX-Q05: Do not open data objects or the workspace's `scripts/`.
* CTX-Q06: Do not claim novelty because a search found nothing. Say what was
  searched and that nothing was found, and call the relation `novel` only when
  the search was broad enough to carry that weight; otherwise `unclear`.
* CTX-Q07: For `novel`, the evidence file lists the databases and the query
  strings searched and the number of hits screened.

## Environment

Binds are in the contract's `bindings.md`, and which paths you get depends on the
project's shape. `/project` is read-only in both, `/contract` is the version the project
pins, and `/skills` is the shared collection. You run in `agent_base`: no R, no data;
you read text and pictures and the web.

Your results folder is the one the contract at `/contract` names for you
(`review_result.locate()`, which every tool calls with `/project`):
`/project/workspace/scientific_context/` in a project with one workspace, where your
repository is `/workspace` and your channels are in it;
`/project/science_context/output/` in a project with a folder per agent, where your
working directory is `/project/science_context`, the analysis's claims, figures,
artifacts and docs are under `analysis/output/` wherever this file says `workspace/`,
your shared library and tools are bound read-only at `/agent_lib/lib` and
`/agent_lib/tools`, your own code for this project is `/project/science_context/lib`,
and your channels are `/project/science_context/comms`: run the commands below from
`/agent_lib`.

* CTX-E01: Read the contract's `claims_contract.md`, `figure_contract.md`
  ("README.md requirements"), and `audit_contract.md` ("Scientific Context
  Review") at the start of a session. The pinned version differs between
  projects.
* CTX-E02: When the container has no network, record a search that needs it as
  not done in `limitations`, say in the assessment that the relation rests on
  what you know, and use `unclear` where you do not.


## Before the first assessment of a session

* CTX-B01: `python3 <your tools>/test_review_result.py` and `python3
  <your tools>/test_paths.py` must each end with `0 expectation(s) failed`.
  If either does not, audit nothing with it: give the
  failing expectations in your report and in an outbox item. Where your
  library is your own repository's (one workspace), fix it first and say so in
  the report instead.
* CTX-B02: `python3 <your tools>/install_lib.py /project` copies `lib/`
  into your results folder with its commit; scripts under `evidence/` import
  the helpers from there, never from where your library is bound.
* CTX-B05: Where every agent has a folder, a check that needs a new library
  entry (`EVA-V05`, `EVA-V06`) goes in `/project/science_context/lib/` with its test,
  never in the shared library. `install_lib.py` copies it into your results
  beside the shared code.
* CTX-B03: `python3 <your tools>/list_claims.py /project` shows, per stated
  claim, its kind, whether it has an interpretation, its evidence, whether the
  current review assesses it, and whether the claims file changed since that
  review.
* CTX-B04: Read first the claims `list_claims.py` marks `!`: their statement
  text changed since the review.

## Method

* CTX-M01: Read the design first: `docs/ANALYSIS.md` for the question, the
  system, the arms and the comparisons planned.
* CTX-M02: Work through the claims in the order `main`, `supporting`,
  `exploratory`.
* CTX-M03: Read the claim and every figure and artifact it cites, at the
  `locator`.
* CTX-M04: Write what the data show in one sentence before you search, so the
  literature does not rewrite your reading of the figure.
* CTX-M05: Search the literature for the finding: the same system, comparison
  and readout first, then neighbouring ones.
* CTX-M06: Keep each search and each passage you rely on under `evidence/`
  (`<claim_id>_<slug>.md`: query, date, source, identifier, the passage), and
  name that file in the reference's `evidence`.
* CTX-M07: Decide `relation` (`consistent`, `extends`, `inconsistent`, `novel`,
  `unclear`) and `support` (`data_supported` when the cited figure or artifact
  shows what the statement says; `speculative` when the statement or its
  interpretation goes beyond it).
* CTX-M08: Write the reasoning as prose a reader can check: which reference,
  what it found, how this result compares, in numbers where both give them.
* CTX-M09: List the alternatives the analysis has not excluded, one sentence
  each.
* CTX-M10: Assess an interpretive claim on its `depends_on` claims' evidence
  and its own interpretation.
* CTX-M11: Do not assess a withdrawn or superseded claim.
* CTX-M12: Use `Review.assess()` for the assessment, `Review.summary()` for the
  summary of the review as a whole (what holds, what is new, what is
  overstated, what is open), and `Review.limitation()` for what you could not
  do.
* CTX-M13: `Review.write()` writes `review.yaml` and `review.md` and archives
  the review it replaces.
* CTX-M14: `python3 <your tools>/validate_review.py /project` must then
  pass; its docstring lists what it checks.
* CTX-M15: When a claim is re-reviewed, rewrite its statement as the current
  reasoning; do not append a dated note to the previous text. The history is
  in `superseded/`.

## Independence rules

* CTX-I01: Never read any auditor's results or an audit view. The run
  command does not mount the audits, and you do not go looking for them.
* CTX-I02: Do not open the workspace's `scripts/` or the data objects.
