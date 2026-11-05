# Presentation Provenance Contract

Scientific presentations should make AI-assisted analysis transparent and make important results easy to trace.

## Decks and audiences

A project keeps its decks under `workspace/presentations/<deck>/`, each built by a
canonical script from the contract-tracked figures and a slide-text file, never
edited by hand. A deck declares in `deck.yaml` beside it:

```yaml
audience: full            # full: everything, for the analyst; collaborators: limited
claims: [C001, C002, C006]  # every claim the deck states, by ID
figures: [F06, F07]       # every figure it shows
slide_text: slides.json   # the file holding this deck's slide text
built_by: presentations/build/build_deck.py
```

`deck.yaml` also records, under `inputs`, what the build read, each by checksum: the
audit view snapshot it took, `claims.yaml`, and every figure it drew.

```yaml
inputs:
  audit_view_snapshot: {path: audit_view_snapshot.yaml, sha256: ..., taken_at: ...}
  claims_file: {path: ../../claims/claims.yaml, sha256: ...}
  figures: [{id: F12, sha256: ...}, {id: F16, sha256: ...}]
```

### When a deck is current

A deck is current while all three of those inputs are unchanged: the statuses in its
snapshot still match the audit view, `claims.yaml` still has the checksum it was built
from, and every figure it draws still has its recorded checksum. A reader is told the
deck is older than the result when one of them has moved, and not otherwise.

Build time is not the test. A re-audit that confirms every status a deck showed leaves
that deck saying exactly what the audit system says, and rebuilding it would change its
timestamp and nothing a reader sees. Comparing times instead rebuilt the CAR project's
full deck 34 times in nine days, most of them after re-evaluations that changed no
status, and a rebuild is not free: each one is a slide-text pass and a reader's copy
replaced (D-188). What must still be caught is the case that rule was written for — a
deck quietly older than the result (D-128) — and a changed status, claims file or figure
checksum catches it.

The two audiences differ in what they omit, never in what they say. A `collaborators`
deck also omits the independent-verification entries, the process slides, the
provenance pages and the audit status beside a result (below). A deck may
reword a claim for its reader, splitting, reordering or posing it as a question and
answer, provided the population, comparison, direction, magnitude, uncertainty,
conditions and the line between observation and interpretation are unchanged, the
claim ID stays with it, and a qualification that materially affects the answer
stays beside it. The copying rule of the agent review bundle (below) is unaffected. A deck may
leave claims out; it may not state a finding that `claims.yaml` does not declare,
and every number it quotes equals the current table of the artifact it comes from
or is marked as an earlier chain's. The rule is the same at both levels, and the
claims validator checks every deck: each listed claim exists and is `stated`, each
listed figure exists, and the slide text names no number that its cited table does
not hold (the quoted-number check; a deterministic tool, not an auditor).

`slide_text` names the file the deck's text comes from, relative to the deck
directory; two decks built for two audiences may name one file. The quoted-number
check reads it as JSON: an object carrying `claims` or `figure` scopes the strings
inside it, so each number is looked for in the claims that slide states, in the
tables, manifests and READMEs of the artifacts and figures those claims give as
evidence, in the figure the slide shows, and in the scientific context review. A
number found in none of them is a problem. The check compares numbers as written,
without thousands separators: a deck that rounds a table's value states a number the
table does not hold, which is the rule above. It matches a number, not the row it
came from, so it does not show that a number is attached to the right label. A deck
that declares no `slide_text` and has no `slides.json` beside it is not checked, and
the validator's summary line says how many decks that was, so an unchecked deck is
never mistaken for a clean one.

A claim a deck states may not cite a claim the same deck omits. The reader of a
limited deck cannot look up the ID, so either both claims are shown or the citing
claim's slide text carries a per-audience wording that does not name the absent
one.

## The agent review bundle

Beside the decks a project keeps `workspace/presentations/agent_review/`, built by
its own canonical script from the claims, the manifests, the decisions, the
questions, the audit statuses and the context review. It is what a reviewing agent
reads instead of a deck, and it states no finding of its own: every sentence in it
is copied from one of those sources, with where it came from recorded.

The bundle is built whenever the decks are, in the same pass and from the same
state. It is not an optional extra: a deck rebuilt without it leaves the reviewing
agent reading a bundle older than the slides, and the disagreement between them
would look like a finding.

The reviewing agent also receives the full deck. So the bundle omits nothing on
the grounds that a deck does not show it; its job is to add the numbers,
assumptions, limitations and unresolved disagreements behind what the reader
already sees.

## Traceability and independent verification

Every result a `full` deck states is traceable from the slide to its source
artifacts, its processing chain and its audit status. How a slide and its provenance
page lay that out is the Presenter's, in the `presentation-citations` skill, and
changes without a contract release.

A `collaborators` deck carries none of that trace: no process slide, no provenance
page, no artifact, figure or claim ID anywhere in its text, and no audit status beside
a result. It carries the few figures a manuscript's main body or supplement would
carry, with the method behind each panel, and it sends a reader who wants the chain to
the full deck and to the project repository. In place of the trace it carries one
statement, on a slide of its own, that every result it shows passed its audits, naming
each exception: a shown claim whose status is an accepted warning rather than a pass,
with what was accepted and by whom. That statement is read at build time from the same
audit view snapshot `deck.yaml` records, never typed into the slide text, and the build
stops rather than write it when a claim the deck states is neither PASS nor ACCEPTED,
because the deck would then assert something the audit system does not say. The full
deck and the agent review bundle are unchanged: the chain, the per-claim statuses and
the independent checks stay there (D-193).

A check that reached its observation without the analysis's own code or its own
intermediate objects is the strongest thing the audit system says about a result,
and it belongs where the result is, not only in the audit file. A result slide in a
`full` deck shows every such check on the claims it states, in full, and the agent
review bundle shows the same checks beside the claim in the audit record's own
wording, with its location recorded. The check identifier ties the two together.

A `collaborators` deck shows none of these checks: no verification entry, no count of
checks on a result slide, and no description of them on the deck's guide slide. That
was the user's decision (D-136). Its claim statuses and its provenance pages went with
them on 2026-10-10 (D-193, above), and the agent review bundle is unchanged.

Three methods qualify: `independent_recompute`, `direct_calculation`, and
`source_implication` (`audit_contract.md`), the last being the check that goes back
to the source data and asks whether it still implies what the artifact says.

`same_implementation` does not qualify and may never be shown this way: rerunning
the generating code shows that it is deterministic, not that the result is right,
and a reader cannot be expected to know the difference from the slide. A check that
failed or was incomplete is never shown as a verification.

### Which qualifying checks are on a claim

A qualifying check is on a claim in exactly two cases:

- it is a check in that claim's own statistics audit
  (`audit/statistics/<claim>/audit.yaml`); or
- it is a check in the transformation audit of an artifact the claim lists in its
  `evidence`, the step it checks declares a bound — the step's entry in the producing
  artifact's `manifest.yaml` carries `nondeterminism.bound` — and the check's own
  `observed` reports a measured value for every quantity that bound names.

No other check on an evidence artifact appears on a deck. The selection is read from
the manifests and the audit files at build time; a deck never selects by hand which
checks to show.

A declared bound is the one place a project says in advance how far a step's result
may move, and the check that measures it goes and finds out. A reader told that a
second seed reproduces the clustering to an adjusted Rand index of 0.928 against a
declared floor of 0.60 learns something no other check on that slide tells them. The
remaining transformation checks verify that the chain computes what it says, and
there are two orders of magnitude more of them: in the CAR project, 5 steps declare a
bound among 576 transformation checks. Those stay in the agent review bundle, where a
reader who wants the whole chain looks.

A verification entry for a declared-bound check names the bound, the value measured
against it, and the date of the audit that measured it.

A check that measured one of a bound's two quantities does not qualify, and neither does
one that met the declared quantity by some route other than measuring it. The entry would
otherwise tell a reader that something was verified which nobody measured, and the reader
cannot see the difference from the slide. The audit measures the bound, or the slide
carries no entry for it: A08's cluster step declares both a neighbour agreement and a
seed-to-seed index, and the audit of 2026-10-07 measured only the first; A20's aggregate
step declares equality between two runs, which no transformation audit performs. Neither
reaches a deck until it is measured.

A verification entry describes how a declared claim was checked. It states no
finding of its own, so it does not widen what the deck says beyond `claims.yaml`.

## Transparency

If AI agents materially performed the analysis, say so clearly and describe the agent
architecture as part of the methodology.

Say also what governed the prose. The wording of a report is not a by-product of the
analysis, it is the part of it the reader actually reads, and an agent writing under
declared, versioned writing rules is in a different position from one writing however
it likes. So the transparency slide, and the agent review bundle, name the writing
skills the analysis agent had in force — `communication-style` and
`scientific-writing` where those are the ones — and the commit of the skills
collection at the moment the deck was built.

Both facts are read at build time, the skills from the project lock's
`skills.selected` and the commit from the checkout the agent binds. Neither is typed
into the slide text: a name kept by hand goes stale silently, and this one already
did — decks named a `WRITING_STYLE.md` for three days after the file was replaced by
the two skills, pointing every reader at something that was not there.

The skills collection is not versioned or pinned (`versioning.md`), and naming the
commit does not pin it. It gives the reader a reference that can be looked up, which
is what a statement about how the prose was governed is worth.
