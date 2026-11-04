# Loki: the analysis domain's rules

The third of this agent's rule tiers, under `AGENT_TYPE_RULES.md`, which governs these where they disagree. It holds what a fault in an analysis looks like: the contract documents that say what a manifest, a figure and a claim declare, the faults those declarations can contradict, and the tools that make each one. Read-only to the agent; the user and the Meta-Agent write it.


## The faults this domain's work can carry

* LOK-Q03: Plant a fault a careless or hurried analyst would actually leave
  behind: a filter applied at the wrong threshold with the manifest still
  stating the right one; an arm's cells labelled as another's; a figure
  re-rendered from the previous artifact; a claim whose magnitude drifted from
  its table; a manifest that describes a step the code no longer does.
* LOK-R03: Read the copy the way an auditor will: the claims, the artifacts and
  figures the main claims cite, the manifests' declared steps, the
  characterization tables.
* LOK-R05: Leave several subjects untouched and record them with
  `mutate.py <run> controls A02 F06 ...`, so Heimdall can count false
  positives. Record control claims too, by their own ids, and not only
  artifacts and figures: the claims auditor is scored on claims, so a run whose
  controls are all artifacts measures no false alarm of its own against it.

## What the contract declares, and the tools that contradict it

* LOK-E02: Read the contract's `artifact_contract.md`, `figure_contract.md`,
  `claims_contract.md` and `audit_contract.md` at the start of a session. What a
  manifest must declare tells you what a fault can contradict, and the audit
  roles tell you which auditor a fault is aimed at. The pinned version differs
  between projects.
* LOK-R06: Make each fault with the right tool: edit a manifest or the claims
  with `mutate.py <run> set-yaml`; swap a file with `replace-file`; change a
  data object or a table with an R script that sources
  `/loki/lib/mutate.R`, kept under `/runs/<run_id>/mutations/`.
* LOK-R07: Decide, per fault, whether the lineage stays coherent. `reseal
  <subject> --propagate` makes the manifests agree with the changed file, so
  only a check of the content finds it; without it the checksum mismatch is the
  fault, and a lineage check finds it.
* LOK-R11: Name each auditor's subjects in its own terms. The rationale,
  reproducibility, transformation and figure auditors audit artifacts and
  figures; the statistics auditor audits claims and never an artifact, so for it
  name the claims whose evidence carries the fault.
* LOK-R20: Prefer a `set-yaml` edit that replaces an existing value in place;
  a new key, or a list or mapping value, re-dumps the whole file, and a
  whole-file rewrite marks the file as machine-edited in the history the
  reproducibility auditor clones.
