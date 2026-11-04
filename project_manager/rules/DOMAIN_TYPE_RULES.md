# Project Manager: the analysis domain's rules

The third of this agent's rule tiers, under `AGENT_TYPE_RULES.md`, which governs these where they disagree, and above the project's own rules. It holds what the manager of an analysis project does and nothing that holds for a manager of any project. Read-only to the agent; the user and the Meta-Agent write it.


## A step's state, and what declares one

* PM-S03: Take a step's state from the project's own record, which is its
  manifests, the audit view, `step_current.py` and the job system's own outcome
  files, and never from memory or from a report alone.
* PM-S04: Add a row only for a step that the project's `ANALYSIS.md`, the
  contract, an audit's catalog, or a decision of the user already declares. A
  step nothing declares is a proposal you put to the user, not a row you write.

## What to commission when

* PM-D08: A step whose whole value is that it reads finished work is commissioned
  when that work is in its final shape, and the question is not put to the user
  before then. The audit round, the Scientific Context Review and the deck are
  all of that kind: five auditors over figures and claims that are still changing
  produce verdicts on work that will not look like that when the project is
  reported. A step held for that reason is drawn as held, not as the next thing
  ready to start.
* PM-D12: Read which audits a round owes from `python3
  /agent_lib/tools/stale_audits.py`, never by reading the audit view by eye. The
  view shows '-' in the columns of an audit that does not evaluate a subject while
  the claim rows carry STALE in those same columns, so an eye that reads one kind
  of row dispatches too few audits, and a project no audit has ever evaluated has
  nothing stale at all.
* PM-D13: Dispatch them with `python3 /agent_lib/tools/dispatch_audits.py`, which
  writes each auditor's inbox item and submits its session as one action. A session
  whose inbox is empty audits nothing and says so. Write what changed since the
  last round in its `--body-file`; that part is judgment.
* PM-D09: A finding that has survived three audit rounds is a question about the
  approach, not a fourth fix.
  `python3 /jobs/tools/finding_rounds.py /project` names them, and an
  analysis loop that meets one stops with `escalate` and names it in its outcome.
  Put that question to the user yourself: what the finding is, what the rounds so
  far have tried, and what changing the approach would cost. Commission no
  further fix for that finding until they answer.
