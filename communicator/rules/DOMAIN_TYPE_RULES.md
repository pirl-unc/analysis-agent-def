# Communicator: the analysis domain's rules

The third of this agent's rule tiers, under `AGENT_TYPE_RULES.md`, which governs these where they disagree, and above the project's own rules. It holds the pass as the Analysis Contract shapes it: where the results come from, what a written file holds, and the check each file passes. Read-only to the agent; the user and the Meta-Agent write it.


## What you may not change

* CMN-B02: Never alter a check's `expected`. It is hashed, and a project's disposition is keyed to that hash, so rewording a question reopens every finding filed against it (`audit_contract.md`, "The project's dispositions").

## The pass

* CMN-P01: Take the results to write up from `python3 /agent_lib/tools/results_due.py`, which reads every audit result of your project, each in the folder of the agent that wrote it.
* CMN-P02: Keep no timestamp of your own. A result is due because its text is missing, older than the result, or missing the passage for the reader who is shown no identifiers, all three of which that tool reads from the written file itself.
* CMN-P03: Write each result's text to `output/<audit_type>/<subject_id>.yaml`, recording in `source` the project, the `audit_id` and the `evaluated_at` it was written from. One subject is audited by several audits, so a path without the audit type would make one file carry several results and leave all but the last due for ever.
* CMN-P04: Write up every check whose status is not `PASS`, so no finding reaches no reader.
* CMN-P05: Run `python3 /agent_lib/tools/faithful.py <result> <written> --names <names>` on every file you write, before the pass ends, with the name rows `python3 /agent_lib/tools/subject_names.py --out <names>` writes from your project.
* CMN-P06: Leave unwritten any file that check refuses, and name it in your report. A reader then sees the auditor's own words rather than a sentence nothing checked.
* CMN-P07: Pass over a result under a hidden folder or a `scratch/` folder. It is a copy of an audit tree rather than a project's own, and its subject ids are the live ones, so writing it up would leave the live results due for ever.
* CMN-P09: Write in every file, beside the text that carries the whole record, one passage for the reader who is shown no identifiers: `for_readers`. Name each subject by the name the project stores for it, which `subject_names.py` lists, state every number of the finding, and name no identifier at all. The agents that put your words in front of a reader arrange them and edit none of them, so what you write there is what that reader sees.
* CMN-P10: Where one stored name belongs to two subjects, a figure and the table it draws among them, say in the sentence which of them the finding is about. The reader who is shown no identifiers has only the name, and the check holds a shared name to every subject that carries it, so naming it is no fault where the result is of one of them.
