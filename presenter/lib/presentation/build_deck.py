#!/usr/bin/env python3
"""Build the figure deck from the contract-tracked figures.

    python3 presentations/build/build_deck.py [deck] [--dry-run]

That command runs the project's thin script, which calls this library (the presenter's own
/workspace/lib/presentation/build_deck.py) as

    python3 /workspace/lib/presentation/build_deck.py --project ROOT [deck] [--dry-run] [--fit]

ROOT is the project root, the directory holding contract.lock.yaml and workspace/ (lib/project.py).
The library never works out the project from its own location.

--dry-run writes nothing under presentations/: it runs the deck's checks and prints how many
independent-verification lines each result slide would carry (and passes the flag on to the
review bundle's builder).

Reads   presentations/car_figures/slides.json   (the slide text, one entry per figure ID)
        presentations/car_figures/process.json  (the process table rows, one entry per artifact ID)
        figures/<ID>_*/manifest.yaml, figure.png (the pictures and their provenance)
        artifacts/*/manifest.yaml                (the processing chain behind each figure)
        audit/*/index.md, audit/*/<ID>/audit.yaml (audit status, checked against the current checksums)
Writes  presentations/car_figures/car_figures.pptx
        presentations/car_figures/car_figures.pdf (the same deck, exported through LibreOffice)
        presentations/car_figures/README.md      (which figure, checksum and audit status each slide carries)
        presentations/car_figures/deck.yaml      (the deck's audience, every claim it states, every figure it
                                                  shows, the slide-text file it is built from and this script;
                                                  contract/presentation_provenance.md, "Decks and audiences")
        presentations/car_figures/audit_view_snapshot.yaml (the audit_view.py --yaml output the slides'
                                                  audit statuses were read from, with the time it was taken;
                                                  deck.yaml names it under inputs with its checksum)

Claims. Each slide entry in slides.json lists under "claims" every claim its text states, and the
top-level "claims" list those the title and closing slides state; the builder refuses an entry
without the key, an ID claims.yaml lacks or a claim not `stated`, and requires a slide to list every
claim whose evidence names its figure, because the provenance slide names those by ID. deck.yaml's
claims are the union; its audience is `full`, the deck with everything (the collaborators deck
comes later from this builder with its own, shorter claims list). A deck may omit claims, never
state one claims.yaml lacks; where a claim it states cites, in claims.yaml's own prose, a claim
this deck omits, the deck's `reworded` list in decks.json names the omitted ID so the citation is
not left dangling (contract/presentation_provenance.md, "Decks and audiences"). A deck's `omitted`
block in decks.json maps a stated claim the user ruled out of the deck to the reason; deck.yaml
lists those IDs under `omitted`, in that order.

Guide. Every deck opens, after its title slide and before its first section, with a guide slide
(PRE-U10): how the slides are laid out, what the deck gives for transparency, what an artifact,
figure and claim ID denote and where to find more. Its text is slides.json's `guide`.

Order. A deck with a `story` in decks.json (the user's: title, sections, the question each asks
and the user's notes, PRE-U08) takes its title from it and is drawn section by section, each
opened by a divider slide; slides.json's `sections` places each slide in one section
(presentations/build/lib/story.py), and a slide no section places goes to a final "Additional
results" section. A section may also place a context entry by its `id`, drawn there as a text
slide; the other context entries follow the sections, as before.

Slide structure, the user's format of 2026-10-12, the same in both decks. Each figure is two pages,
with one kind of information in each block, so a reader goes straight to what they want:

    Text page      the question as the title, then two columns
      left         Legend. the figure's legend from its manifest.yaml, written by the agent that drew it
                   (D-207; presentations/build/lib/legend.py), shortened only by deletion (`legend_cut`);
                   under it, in the full deck, the analysis note, "Provenance →" and the
                   independent-check line
      right        Context.        why the question matters
                   A  B  C         each panel: bold letter, question, results, answer
                   Methods.        the method behind the panels, as bullets
                   What we found.  the answer to the question in the title, with its limitations
    Figure page    the same question at the top, and the figure; nothing else

There is no Results block: its sentences are in the panel entries, and one that belongs to no
single panel is in "What we found". In the full deck the figure page is followed by its
independent-check pages, its evidence tables, then a process slide: one table row per artifact
on the figure's processing chain (stage, what was done, why, standard or project choice and
why) and a last row for the figure's own operations. A step that several analyses share is
one compact row whose stage links to the step's own slide in the "Processing steps" section
(one slide per artifact: the gross steps, why, standard or not, which analyses use it, what
it reads, and every step its manifest declares); a step used by this analysis alone is
written out in full. The text comes from process.json, one entry per artifact written once;
the chain, the method status and the citations are read from the manifests, and the builder
refuses an entry whose approach disagrees with the manifest's method_status. The appendix slide carries the source artifacts and
checksums, the processing chain, the rationale, the method status, the figure-local
operations, the input characterization, the audit status and a link back to the result.
A slide entry's `audit_notes` (row label -> sentence) adds a note to an audit row of that
appendix slide, such as what a finding waits on; it never changes the status shown.
Where a slide entry gives evidence tables (`table`, one or a list), each follows the figure and its
verification slides on a slide of its own, read from its artifact's file at build time and
tagged with the artifact and the claims it is evidence for.

Independent verification. Each result slide says how many checks on its claims passed by
independent_recompute, direct_calculation or source_implication: those of each claim's statistics
audit, and those of the transformation audit of an artifact the claim cites that measured every
quantity of a bound the checked step declares in its manifest (contract 0.1.52 and 0.1.53, "Which
qualifying checks are on a claim", D-180, D-186; shown once per slide). It links to continuation slides right after it that show
every one in full, in the entry form of
presentation-citations PCI-V06 (the heading "Independently verified observation by checking:",
then Checked, Compared with and Audit; presentations/build/lib/verification.py). No entry is
shortened and no text is shrunk to fit: text that does not fit goes to another column or slide
(presentations/build/lib/layout.py), and slide text too long for its slide stops the build.
A same_implementation check is never shown. The README lists the same entries.

A collaborators deck shows none of these checks (D-136, PRE-U11, presentation-citations PCI-V11;
presentations/build/lib/audience.py): no count or link on a result slide, no continuation slides
and no README entries, and its guide slide takes the `collaborators` override of slides.json's
`guide`, which does not describe them. After saving, the builder reads every slide of such a deck
and stops if any text mentions the checks. Claim statuses, audit results and provenance stay; the
agent review bundle keeps every check.

Terminology: the slide text names each group by the rule that selects it, one label per rule
(scientific-presentation PRS-L01 to L03), and every word a slide shows passes through the project's
vocabulary (lib/vocabulary.py, PRE-M12).

Projects. The library builds for the project it is given and carries no project's wording: the design
caveat under each full-deck result, what the collaborators deck's audit slide says an audit does not
validate, and the review bundle's title and design are decks.json's `project` block
(lib/project.py project_text; README.md beside this file). A deck's slide text is its own folder's
slides.json, or the full deck's, or the folder its `text` names (lib/project.py slide_text_dir).

Figure pack. A deck whose audience is `figure_pack` is a set of figures for a reader outside the
project before its deck exists (PRE-M14). It states no claim and reads no audit, process table or
chain; its slides.json gives its opening page (`guide`) and, per figure, only `figure` and `edits`.
Each figure's text page and figure page are drawn by the same code as every deck, with the question,
answer, legend, context and caveats and methods read from the figure's README.md at build time
(lib/figure_readme.py). There is no title, closing, audit or transparency slide, and the build reads
every slide back for an ID or a status, as it does a collaborators deck. A pack entry may also name
the claim its figure supports (`claim`, with `claim_edits`): the text page then carries that claim's
statement, interpretation and conditions from claims.yaml, with its ID, status and overall audit status
from the audit view, which the build then reads and records (lib/pack_claim.py); the read-back allows
those claim IDs and statuses and no other.

Links. Every jump inside the deck (a blue stage row to its step slide, "Provenance →" to the
appendix slide, "← Result", "← Steps", the "used by" and "reads" lists) is a text hyperlink
on the run (a:rPr/a:hlinkClick with action ppaction://hlinksldjump), the form PowerPoint
itself writes for linked text; it activates with Ctrl+click in the editing view and with a
click in Slide Show. Every slide carries a unique name (p:cSld/@name): LibreOffice derives a
slide jump's target from the target slide's name, and without names it exports the jumps as
dead "#pageN" URIs and drops shape-level jumps altogether (checked on LibreOffice 7.3). After
saving, the builder reopens the .pptx and checks that every jump's relationship targets the
slide its text names, exports the PDF through LibreOffice (this LibreOffice ignores JSON
filter options on --convert-to, so the default Impress PDF export is used), then parses the
PDF with qpdf and checks that every jump is a /Link annotation with a GoTo destination on
the page of its target slide; a jump that fails either check stops the build.
"""
import atexit
import copy
import datetime
import hashlib
import json
import os
import re
import sys
import shutil
import subprocess
import tempfile
import zipfile
from collections import Counter
from pathlib import Path

from lxml import etree

import yaml
from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.opc.constants import RELATIONSHIP_TYPE as RT
from pptx.util import Emu, Inches, Pt

# The project comes from --project, never from this file's location: the library sits in the
# presenter's repository, not in the project it builds for (lib/project.py).
sys.path.insert(0, str(Path(__file__).resolve().parent / "lib"))
from project import audit_dir_of, take_project, lock_of, review_dir_of  # noqa: E402
WS, PRES, ROOT = take_project(sys.argv, "build_deck.py", presentations=True)
from project import slide_text_dir, process_dir, project_text  # noqa: E402
DECKS_DOC = json.loads((PRES / "decks.json").read_text())
# The two decks and the claims each may state (presentations/decks.json). With no argument
# this script builds every one of them, by re-invoking itself once per deck so that no state
# leaks between builds; with a deck id it builds that one. Building every deck this way also
# builds the agent review bundle, in the same pass, from the same state
# (contract/presentation_provenance.md, "The agent review bundle": a bundle built separately
# could go stale against a deck rebuilt after it, and the disagreement would read as a finding).
DECKS = DECKS_DOC["decks"]
# --dry-run builds nothing and writes nothing under presentations/: it runs the deck's checks and
# prints, per result slide, how many independent-verification lines the slide would carry.
DRY = "--dry-run" in sys.argv[1:]
# --fit writes nothing either: it lays out every text page a real build measures (the guide and
# design slides, the dividers, every figure's text page and tables, the context slides wherever they
# fall, the audit statement and a guide placed at the end), prints the size each column settles at
# and, for a column that does not fit at its ladder's floor, how many inches it is over, then stops,
# before the processing chain's flowed pages and the PDF. It is how slide text is measured before a
# build; a page it skipped would pass here and stop the real build (context slide 2, 2026-10-14;
# tests/test_fit_measures_every_page.py).
FIT_ONLY = "--fit" in sys.argv[1:]
FIT_OVER = []   # (where, inches over at the floor) of every column --fit found too long
_ARGS = [a for a in sys.argv[1:] if a not in ("--dry-run", "--fit")]
if not _ARGS:
    for _d in DECKS:
        subprocess.run([sys.executable, str(Path(__file__).resolve()), "--project", str(ROOT), _d["id"]]
                       + (["--dry-run"] if DRY else []) + (["--fit"] if FIT_ONLY else []), check=True)
    # The bundle reviews the project's decks; a project with only a figure pack has none to review.
    if not FIT_ONLY and any(d["audience"] != "figure_pack" for d in DECKS):
        subprocess.run([sys.executable, str(Path(__file__).resolve().parent / "build_review_bundle.py"),
                        "--project", str(ROOT)] + (["--dry-run"] if DRY else []), check=True)
    raise SystemExit(0)
if len(_ARGS) != 1 or _ARGS[0] not in {d["id"] for d in DECKS}:
    raise SystemExit(f"usage: build_deck.py [{'|'.join(d['id'] for d in DECKS)}] [--dry-run]  (no deck builds all)")
SPEC = next(d for d in DECKS if d["id"] == _ARGS[0])
# A figure pack states no claim and reads no audit, process table or chain (the module docstring).
PACK = SPEC["audience"] == "figure_pack"
# A pack whose entries name the claims their figures support reads claims.yaml and the audit view too.
PACK_CLAIMS = PACK and any(s_.get("claim") for s_ in json.loads(
    (slide_text_dir(PRES, DECKS, SPEC) / "slides.json").read_text())["slides"])
from verification import claim_lines, bound_lines, evidence_ids, short_names, HEADING as VER_HEADING, LABELS as VER_LABELS  # noqa: E402
from layout import lines_for, para_height_in, block_height_in, fit_pt, pack_columns  # noqa: E402  (presentations/build/lib/)
from vocabulary import vocab  # noqa: E402  (the project's reader-facing terms, PRE-M12)
from story import plan as plan_story, subsections, figure_order, deck_numbers, number_figures  # noqa: E402  (the deck's order, PRE-U08)
from audit_statement import statement as audit_statement  # noqa: E402  (the collaborators deck's audit slide, PRE-U17)
from slot_limits import table as slot_limit_table  # noqa: E402  (the characters each slot holds, MQ63)
from retire import moved_inputs, built_on, retire, clear_superseded  # noqa: E402  (a stopped build's out-of-date files)
from review_facts import facts as review_facts, fill_all as fill_review, check as check_review  # noqa: E402
from legend import legend as manifest_legend, letters as panel_letters  # noqa: E402  (D-207, D-208)
from panel_refs import methods as panel_methods  # noqa: E402  (a Methods bullet's panel letters, from the manifest)
from figure_readme import entry as readme_entry  # noqa: E402  (a figure pack's text pages)
from pack_claim import blocks as pack_claim_blocks  # noqa: E402  (a claim beside a figure pack's figure)
from audience import shows_checks, check_mentions, chain_traces, figure_count, MAX_FIGURE_SLIDES  # noqa: E402  (PRE-U11, PRE-U16, PRE-U17)
# The contract's own audit_view.py is the one place staleness is defined, by content identity,
# not only by output checksum (audit_contract.md, "Results and staleness"); read once here so
# the provenance slides' note matches it exactly instead of a narrower local check going stale
# itself. Path resolution follows scripts/validate_manifests.py: /contract in the container,
# the lock's contract.path on the host, where the lock sits beside the workspace.
_CONTRACT = Path("/contract")
_lock = yaml.safe_load(lock_of(ROOT).read_text())
# A lock pins no contract since the pinning change (MQ95 in meta/QUESTIONS.yaml), so the block it
# used to carry may be absent; a copy that still names one, as a copy made for an adversarial run
# can, is read by the release it names.
_named = _lock.get("contract") or {}
if not (_CONTRACT / "VERSION").exists() and _named.get("path"):
    _CONTRACT = Path(_named["path"])
# The version of the contract this build read, for the transparency slide: the bound release's own
# VERSION file, and the lock's version where a copy still pins one (PRE-M05). Each provenance slide
# keeps the version its figure was made under, from the figure's own manifest.
CONTRACT_VERSION = (((_CONTRACT / "VERSION").read_text().strip()
                     if (_CONTRACT / "VERSION").exists() else "")
                    or str(_named.get("version") or ""))
if not CONTRACT_VERSION:
    raise SystemExit(f"build_deck.py: no contract VERSION at {_CONTRACT} and none in "
                     f"{lock_of(ROOT)}; the transparency slide cannot name the version.")
# The transparency slide and the agent review bundle name the writing skills in force and the
# skills collection's commit, both read here rather than typed into slide text (0.1.42,
# presentation_provenance.md, "Transparency"): a hand-kept name goes stale silently, as
# WRITING_STYLE.md did for three days after it was replaced by these two skills.
WRITING_SKILLS = [s for s in _lock.get("skills", {}).get("selected", [])
                  if s in ("communication-style", "scientific-writing")]
if not WRITING_SKILLS:
    raise SystemExit("build_deck.py: contract.lock.yaml selects neither communication-style nor "
                     "scientific-writing; the transparency slide cannot name them.")
# The commit comes from the /skills checkout where it is bound. The collection is not
# versioned or pinned and the lock records no commit (D-39, versioning.md), so a build
# outside the agent container, where /skills is not a git checkout, says so instead.
SKILLS_COMMIT_UNAVAILABLE = "skills commit unavailable (built outside the agent container)"
try:
    SKILLS_COMMIT = subprocess.run(["git", "-C", "/skills", "rev-parse", "HEAD"],
                                   check=True, capture_output=True, text=True).stdout.strip()
except (subprocess.CalledProcessError, FileNotFoundError):
    SKILLS_COMMIT = ""
SKILLS_COMMIT = SKILLS_COMMIT or SKILLS_COMMIT_UNAVAILABLE
if PACK and not PACK_CLAIMS:
    _av = subprocess.CompletedProcess([], 0, stdout="")
else:
    _av = subprocess.run([sys.executable, str(_CONTRACT / "tools" / "audit_view.py"), str(WS), "--yaml"],
                         check=True, capture_output=True, text=True)
_av_doc = yaml.safe_load(_av.stdout) or {}
# The audit statuses the slides carry change whenever an audit does, so the snapshot read here
# is a declared input of the deck: written beside it with the time it was taken, and named with
# its checksum in deck.yaml, so a rebuild's slides are a function of the recorded inputs.
AV_TAKEN_AT = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
AV_SNAPSHOT_TEXT = (f"# audit_view.py --yaml output, taken {AV_TAKEN_AT} by presentations/build/build_deck.py;\n"
                    "# the audit statuses on this deck's slides are as of this time.\n" + _av.stdout)
AV_SUBJECTS = {r["subject"]: r["audits"] for r in _av_doc.get("subjects", [])}
AV_CLAIMS = {r["claim_id"]: r["audits"] for r in _av_doc.get("claims", [])}
AV_CLAIMS_OVERALL = {r["claim_id"]: r.get("overall") for r in _av_doc.get("claims", [])}
AV_KIND = {"transforms": "transformation", "figures": "figure", "rationale": "rationale",
           "reproducibility": "reproducibility", "statistics": "statistics"}
# The slide text and the process table live once, in the full deck's directory, and a subset deck is
# built from them, so a wording fix is made in one place; a deck with text of its own, such as a figure
# pack, reads its own folder (lib/project.py slide_text_dir).
SRC_DIR = slide_text_dir(PRES, DECKS, SPEC)
DECK_DIR = PRES / SPEC["dir"]
if not DRY:
    DECK_DIR.mkdir(parents=True, exist_ok=True)
OUT = DECK_DIR / f"{SPEC['dir']}.pptx"
PDF = DECK_DIR / f"{SPEC['dir']}.pdf"
# A figure pack is not a deck of the contract's ("Decks and audiences" names full and collaborators, and
# the claims validator reads every deck.yaml as one), so its record of what it was built from is pack.yaml.
DECK_YAML = DECK_DIR / ("pack.yaml" if PACK else "deck.yaml")
AUDIENCE = SPEC["audience"]
SHOW_CHECKS = shows_checks(AUDIENCE)
# Only the full deck carries the processing chain: process slides, the Processing steps section,
# provenance pages, artifact, figure and claim IDs, and an audit status beside each result. A
# collaborators deck carries none of it; one slide of its own states what the audits found
# (PRE-U17; contract 0.1.55, "Traceability and independent verification", D-193).
CHAIN = AUDIENCE == "full"
ALLOW = None if SPEC.get("claims") is None else set(SPEC["claims"])
# A deck may list the figures it shows (decks.json `figures`, the user's choice, PRE-U15): it then
# shows those and no other, whatever their claims. Without the list a deck shows every slide that
# states one of its claims.
FIG_ALLOW = None if SPEC.get("figures") is None else list(SPEC["figures"])
# The slide text is read once and recorded by the checksum of the bytes read, so a deck drawn from text
# that changed while it was built shows the difference in deck.yaml (the Meta-Agent, 2026-10-29).
_SLIDES_BYTES = (SRC_DIR / "slides.json").read_bytes()
SLIDES_SHA256 = hashlib.sha256(_SLIDES_BYTES).hexdigest()
S = json.loads(_SLIDES_BYTES.decode())
_CLAIMS_BYTES = b"" if PACK and not PACK_CLAIMS else (WS / "claims" / "claims.yaml").read_bytes()
CLAIMS_SHA256 = hashlib.sha256(_CLAIMS_BYTES).hexdigest()
CLAIMS = (yaml.safe_load(_CLAIMS_BYTES.decode()) or {}).get("claims", []) or []
# The process table is written once, beside the full deck's slide text (lib/project.py process_dir).
PROC_DIR = None if PACK else process_dir(PRES, DECKS, SPEC)
P = {} if PACK else {k: v for k, v in json.loads((PROC_DIR / "process.json").read_text()).items()
                     if not k.startswith("_")}


def for_audience(spec):
    """The slide text this deck shows. A deck with no claim list shows the file as written. A
    subset deck takes each slide's override for its audience where the slide gives one, drops
    from every claims list the IDs the deck does not state, and drops a slide left with none."""
    out = copy.deepcopy(spec)
    # Top-level text (title, guide, closing) may carry its audience's wording in `audiences`.
    top = (out.pop("audiences", None) or {}).get(AUDIENCE) or {}
    for k_, v_ in top.items():
        if k_ == "guide":
            out["guide"] = dict(out.get("guide") or {}, **v_)
        else:
            out[k_] = v_
    spec = out
    if ALLOW is not None and spec.get("subtitle") and SPEC.get("subtitle_suffix"):
        out["subtitle"] = f"{spec['subtitle']} -- {SPEC['subtitle_suffix']}"
    if ALLOW is not None:
        out["claims"] = [c for c in (spec.get("claims") or []) if c in ALLOW]
    ctx = []
    for c in out.get("context") or []:
        ov = (c.pop("audiences", None) or {}).get(AUDIENCE)
        if ov:
            c.update(ov)
        # A context entry may leave an audience out altogether: the collaborators deck carries
        # no literature or method context beyond its figures (PRE-U12, PRE-U15).
        if c.pop("omit", False):
            OMITTED_CTX.add(c.get("id") or c["q"])
            continue
        if ALLOW is not None:
            c["claims"] = [x for x in (c.get("claims") or []) if x in ALLOW]
        ctx.append(c)
    out["context"] = ctx
    if ALLOW is not None and out.get("intro"):
        out["intro"]["claims"] = [x for x in (out["intro"].get("claims") or []) if x in ALLOW]
    # The guide slide takes its audience's override where one is given: the collaborators deck's
    # guide does not describe the independent checks it leaves out (PRE-U11).
    if out.get("guide"):
        ov = (out["guide"].pop("audiences", None) or {}).get(AUDIENCE)
        if ov:
            out["guide"].update(ov)
    # A section's divider may carry its audience's wording too.
    for sec in out.get("sections") or []:
        ov = (sec.pop("audiences", None) or {}).get(AUDIENCE)
        if ov:
            sec.update(ov)
    kept = []
    for sl in out["slides"]:
        ov = (sl.pop("audiences", None) or {}).get(AUDIENCE)
        if FIG_ALLOW is not None and sl["figure"] not in FIG_ALLOW:
            continue
        if ALLOW is None:
            kept.append(sl)
            continue
        if ov:
            sl.update(ov)
        sl["claims"] = [c for c in (sl.get("claims") or []) if c in ALLOW]
        if sl["claims"] or FIG_ALLOW is not None:
            kept.append(sl)
    out["slides"] = kept
    if FIG_ALLOW is not None:
        missing = sorted(set(FIG_ALLOW) - {sl["figure"] for sl in kept})
        if missing:
            raise SystemExit(f"decks.json, deck {SPEC['id']}, 'figures': slides.json has no slide for {', '.join(missing)}")
    return out


OMITTED_CTX = set()   # context entries this deck leaves out (an entry's `omit`)


_ALL_FIGS = {s["figure"] for s in S["slides"]}
_ALL_CTX = {c["id"] for c in S.get("context") or [] if c.get("id")}
# Each slide's claims as slides.json lists them, before the audience filter (a table's `claims`
# is checked against these).
SPEC_CLAIMS = {s["figure"]: list(s.get("claims") or []) for s in S["slides"]}
S = for_audience(S)
# The context slides quote the Scientific Context Review. Its ID, date and number of assessments
# are filled in from review.yaml here ({review_id}, {review_date}, {review_n}), and a context
# entry's `review_check`, the ratings its prose names, is compared with the review, so a sentence
# the review no longer supports stops the build instead of going stale on the slide
# (presentations/build/lib/review_facts.py; presentation-citations PCI-S01).
_REVIEW_YAML = review_dir_of(ROOT) / "review.yaml"
_REVIEW = yaml.safe_load(_REVIEW_YAML.read_text()) if _REVIEW_YAML.exists() else {}
_rv_problems = []
for _c in S.get("context") or []:
    _rc = _c.pop("review_check", None)
    if _rc:
        _rv_problems += [f"context slide '{_c['q']}': {p_}" for p_ in check_review(_REVIEW, _rc)]
if _rv_problems:
    raise SystemExit("slides.json's context slides disagree with the context review "
                     f"({_REVIEW_YAML}):\n  " + "\n  ".join(_rv_problems))
S = fill_review(S, review_facts(_REVIEW))
if "{review_" in json.dumps(S):
    raise SystemExit(f"slides.json quotes the context review, but {_REVIEW_YAML} gives no value for a "
                     "{review_...} placeholder")
# The deck's order is the user's story (decks.json, PRE-U08): its sections in order, each opened
# by a divider slide, each slide where slides.json's `sections` places it
# (presentations/build/lib/story.py). The figures are numbered in that order, so every
# "analysis N", step and provenance number follows the story, not the order the figures were made.
STORY = SPEC.get("story")
try:
    PLAN = plan_story(STORY, S.get("sections"), list(dict.fromkeys(s["figure"] for s in S["slides"])), _ALL_FIGS,
                      {c["id"] for c in S.get("context") or [] if c.get("id")},
                      supplement=S.get("supplement"), all_ctx=_ALL_CTX)
except ValueError as e:
    raise SystemExit(f"the story in decks.json and slides.json's sections disagree: {e}")
# Each deck numbers its own figures, in the order it shows them, and labels a figure by that
# number and nothing else (PRE-U18). Beside each full-deck figure that the collaborators deck
# also shows, the full deck names that deck's number for it, so the two numbers can be matched
# in a conversation. The collaborators deck's order is computed here from its own entry in
# decks.json, exactly as its own build computes it.
try:
    NUMBERS = number_figures(figure_order(PLAN), S.get("figure_groups"))
except ValueError as e:
    raise SystemExit(f"slides.json's figure_groups: {e}")
OTHER_NUMBERS, OTHER_DECK = {}, None
if CHAIN:
    for _d in DECKS:
        if _d["id"] != SPEC["id"] and (_d.get("figures") or _d.get("story")):
            OTHER_NUMBERS = deck_numbers(_d, json.loads((slide_text_dir(PRES, DECKS, _d)
                                                           / "slides.json").read_text()), _ALL_FIGS, _ALL_CTX)
            OTHER_DECK = {"collaborators": "Collaborators deck"}.get(_d["audience"], _d["id"] + " deck")


def cross_ref(fid):
    """'Collaborators deck, figure 3' beside a full-deck figure that deck also shows, else ''."""
    return f"{OTHER_DECK}, figure {OTHER_NUMBERS[fid]}" if fid in OTHER_NUMBERS else ""


# Slide text may name another figure of the deck by `{fig:F10}`; it is written as that figure's
# number in this deck ("figure 12"), so a reference never names an ID or a stale position. A
# reference to a figure this deck does not show stops the build.
def _fill_fig_refs(o):
    if isinstance(o, str):
        def sub(m):
            if m.group(1) not in NUMBERS:
                raise SystemExit(f"slides.json names {{fig:{m.group(1)}}}, a figure the {SPEC['id']} deck does not show")
            return f"figure {NUMBERS[m.group(1)]}"
        return re.sub(r"\{fig:([A-Z]\d+[a-z]?)\}", sub, o)
    if isinstance(o, list):
        return [_fill_fig_refs(x) for x in o]
    if isinstance(o, dict):
        # A figure pack's `edits` keep their {fig:} references until the README text they edit is read
        # (lib/figure_readme.py), and the references are filled then.
        return {k: v if k == "edits" else _fill_fig_refs(v) for k, v in o.items()}
    return o


S = _fill_fig_refs(S)
for _sec in PLAN:
    _sec.update(_fill_fig_refs({"q": _sec["q"], "ctx": _sec.get("ctx", ""), "gap": _sec.get("gap", ""),
                                "answer": _sec.get("answer", "")}))
# A figure pack shows a figure once for each claim it supports, one slides.json entry per claim, in
# slides.json's order and under the figure's one number (PRE-U18); a deck keeps one entry per figure.
_by_fig = {}
for s in S["slides"]:
    _by_fig.setdefault(s["figure"], []).append(s)
S["slides"] = [s for sec in PLAN for kind, f in sec["items"] if kind == "fig"
               for s in (_by_fig[f] if PACK else _by_fig[f][-1:])]
_PLACED_CTX = {i for sec in PLAN for kind, i in sec["items"] if kind == "ctx"}
# What process.json may call an approach, given the manifest's method_status.
# The text of the link from a result page to the first page of its independent checks.
CHECKS_LINK = re.compile(r"\d+ independent checks? →$")

APPROACH_OK = {"standard": {"Standard"}, "nonstandard": {"Project choice"},
               "descriptive": {"Project choice", "Standard summary"}}

W, H = Inches(13.333), Inches(7.5)
INK = RGBColor(0x0B, 0x0B, 0x0B)
INK2 = RGBColor(0x52, 0x51, 0x4E)
INK3 = RGBColor(0x7A, 0x79, 0x75)
ACC = RGBColor(0x2A, 0x78, 0xD6)
SURF = RGBColor(0xFC, 0xFC, 0xFB)
OK = RGBColor(0x0C, 0xA3, 0x0C)
WARNC = RGBColor(0xC8, 0x8A, 0x00)
BAD = RGBColor(0xD0, 0x3B, 0x3B)

prs = Presentation()
prs.slide_width, prs.slide_height = W, H
blank = prs.slide_layouts[6]


# ----------------------------------------------------------------- helpers
def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


SLIDE_NAMES = set()


def new_slide(name):
    """A blank slide with the surface colour and a unique name (p:cSld/@name); the name is what
    LibreOffice resolves a slide jump against when it exports the PDF."""
    if name in SLIDE_NAMES:
        raise SystemExit(f"slide name used twice: {name!r}")
    SLIDE_NAMES.add(name)
    sl = prs.slides.add_slide(blank)
    sl.name = name
    f = sl.background.fill
    f.solid()
    f.fore_color.rgb = SURF
    return sl


def tb(sl, l, t, w, h):
    x = sl.shapes.add_textbox(l, t, w, h)
    tf = x.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    return x, tf


def run(p, text, size, bold=False, colour=INK2, italic=False):
    """A run of text on a slide, in the project's vocabulary (lib/vocabulary.py): every word a
    slide shows passes through here, including text quoted from manifests and audit records."""
    r = p.add_run()
    r.text = vocab(text)
    r.font.size, r.font.bold, r.font.italic, r.font.color.rgb = Pt(size), bold, italic, colour
    return r


def emit(p, v, pt):
    """Render a legend/results value (string or {pre, parts:[[letter,text]], post})."""
    if isinstance(v, str):
        run(p, v, pt, False, INK2)
        return
    if v.get("pre"):
        run(p, v["pre"] + " ", pt, False, INK2)
    for a, b in v.get("parts") or []:
        run(p, f"{a}: ", pt, True, INK)
        run(p, b + " ", pt, False, INK2)
    if v.get("post"):
        run(p, v["post"], pt, False, INK2)


def flat(v):
    """A legend/results value as one plain string, for measuring how tall it will render."""
    if isinstance(v, str):
        return v
    bits = [v.get("pre") or ""]
    for a, b in v.get("parts") or []:
        bits.append(f"{a}: {b}")
    bits.append(v.get("post") or "")
    return " ".join(x for x in bits if x)


def flat_text(text):
    return " ".join(str(text or "").split())


# Text is never cut short and never set smaller than a slide's ladder allows (presentation-
# citations PCI-V07, PCI-V08; PRE-M10). Measuring and packing live in presentations/build/lib/
# layout.py. A slide whose text does not fit at the smallest readable size stops the build with
# the slide named, so the slide text is shortened by its author instead of shrunk by the builder.
FITTED = []   # (slide, column, size): what each fitted column was set at, printed after the build
# (where, width, available height, floor size, spacing, blocks) of every slot measured, which
# slot_limits.py turns into the characters each one holds. A slot that cannot flow onto another
# slide stops the build when its text is too long, so whoever writes that text needs the budget
# before writing it, and the budget is this measurement rather than a number written down
# somewhere (the user's decision of 2026-11-02, MQ63).
SLOTS = []


def fitted(where, blocks, width_in, avail_in, ladder, space_pt):
    SLOTS.append((where, width_in, avail_in, ladder[-1], space_pt, len(blocks)))
    pt = fit_pt(blocks, width_in, avail_in, ladder, space_pt)
    if pt is None and FIT_ONLY:
        FIT_OVER.append((where, block_height_in(blocks, width_in, ladder[-1], space_pt) - avail_in))
        pt = ladder[-1]
    if pt is None:
        raise SystemExit(f"{where}: the text does not fit at {ladder[-1]}pt, the smallest readable size; "
                         "shorten the slide text in slides.json (the builder does not shrink or clip it)")
    FITTED.append((where, pt))
    return pt


def overflow(where, over_in, message):
    """A page whose text runs off it: --fit records it and carries on measuring; a build stops."""
    if FIT_ONLY:
        FIT_OVER.append((where, over_in))
    else:
        raise SystemExit(message)


def flow_pages(name_of, header, paras, top_in, bottom_in, col_x_in, col_w_in):
    """Lay paragraphs out in columns, left to right, and onto as many slides as they need, with
    no paragraph cut short and no size reduced. `paras` holds dicts with `runs` (each a dict of
    text, pt, and optionally bold, colour, italic and `then`, a function called with the run
    once made, which is how a run becomes a link), `space_before` in points and `keep` (move
    with the next paragraph). `name_of(k, n)` names page k of n and `header(slide, k, n)` draws
    its title. Returns the slides."""
    heights = []
    for i, pa in enumerate(paras):
        txt = "".join(r["text"] for r in pa["runs"])
        pt = max(r["pt"] for r in pa["runs"])
        heights.append(para_height_in(txt, col_w_in, pt, space_before_pt=pa.get("space_before", 0)))
    cols = pack_columns(heights, bottom_in - top_in, {i for i, pa in enumerate(paras) if pa.get("keep")})
    per = len(col_x_in)
    pages = [cols[k:k + per] for k in range(0, len(cols), per)] or [[]]
    slides = []
    for k, page in enumerate(pages, 1):
        sl = new_slide(name_of(k, len(pages)))
        header(sl, k, len(pages))
        for x, col in zip(col_x_in, page):
            _, f = tb(sl, Inches(x), Inches(top_in), Inches(col_w_in), Inches(bottom_in - top_in))
            for j, idx in enumerate(col):
                pa = paras[idx]
                p = f.paragraphs[0] if j == 0 else f.add_paragraph()
                if j and pa.get("space_before"):
                    p.space_before = Pt(pa["space_before"])
                for r in pa["runs"]:
                    rr = run(p, r["text"], r["pt"], r.get("bold", False), r.get("colour", INK2), r.get("italic", False))
                    if r.get("then"):
                        r["then"](rr)
        slides.append(sl)
    return slides


def para(*runs, space_before=0, keep=False):
    """A paragraph for flow_pages from (text, pt[, bold[, colour[, then]]]) tuples."""
    rs = []
    for r in runs:
        d = {"text": r[0], "pt": r[1]}
        if len(r) > 2:
            d["bold"] = r[2]
        if len(r) > 3 and r[3] is not None:
            d["colour"] = r[3]
        if len(r) > 4:
            d["then"] = r[4]
        rs.append(d)
    return {"runs": rs, "space_before": space_before, "keep": keep}


def find_dir(root, fid):
    hits = [d for d in root.iterdir() if d.is_dir() and (d.name == fid or d.name.startswith(fid + "_"))]
    if len(hits) != 1:
        raise SystemExit(f"expected one directory for {fid} under {root}, found {len(hits)}")
    return hits[0]


# A build that stops from here on leaves the last build on disk. Once that build is out of date, or
# this one has already written over part of it, its .pptx and .pdf are moved to superseded/ under
# names that say so, and README.md says the deck has no current build (presentations/build/lib/retire.py).
_BUILD_DONE = False
_WROTE_OUTPUT = False


def _retire_if_out_of_date():
    if _BUILD_DONE or DRY or FIT_ONLY or PACK:
        return

    def _manifest_sha(fid):
        try:
            return sha256(find_dir(WS / "figures", fid) / "manifest.yaml")
        except SystemExit:
            return None
    reasons = moved_inputs(DECK_DIR, CLAIMS_SHA256, _manifest_sha,
                           {r["claim_id"]: (r.get("overall"), r.get("audits")) for r in _av_doc.get("claims", [])})
    if _WROTE_OUTPUT:
        reasons.append("the build that stopped had already written over part of it")
    if reasons:
        for p in retire(DECK_DIR, SPEC["dir"], reasons, built_on(DECK_DIR)):
            print(f"retired {p}: the {SPEC['id']} deck has no current build ({'; '.join(reasons)})", file=sys.stderr)


atexit.register(_retire_if_out_of_date)


def load_manifest(d):
    return yaml.safe_load((d / "manifest.yaml").read_text())


ART = {} if PACK else {d.name.split("_")[0]: (d, load_manifest(d)) for d in (WS / "artifacts").iterdir()
                       if (d / "manifest.yaml").exists()}


def chain_for(fig_manifest):
    """Ordered ancestor list of artifact IDs, upstream first, ending at the figure's sources."""
    order, seen = [], set()

    def visit(aid):
        if aid in seen or aid not in ART:
            return
        seen.add(aid)
        _, m = ART[aid]
        for i in m.get("inputs", []):
            if i.get("artifact_id"):
                visit(i["artifact_id"])
        order.append(aid)

    for s in fig_manifest["sources"]:
        visit(s["artifact_id"])
    return order


def check_process_entries():
    """Every artifact has a process.json entry that agrees with its manifest."""
    problems = []
    for aid, (d, m) in ART.items():
        e = P.get(aid)
        if e is None:
            problems.append(f"{aid}: no entry in process.json")
            continue
        status = m["operation"].get("method_status", "")
        if e["approach"] not in APPROACH_OK.get(status, set()):
            problems.append(f"{aid}: approach '{e['approach']}' does not fit method_status '{status}'")
        if e["approach"] != "Standard" and not e.get("because"):
            problems.append(f"{aid}: approach '{e['approach']}' needs a 'because'")
        ids = {c.get("id") for c in m["operation"].get("citations", []) or []}
        for c in e.get("cite", []):
            if c not in ids:
                problems.append(f"{aid}: citation id '{c}' is not in the manifest")
        if ids and not e.get("cite"):
            problems.append(f"{aid}: the manifest cites {sorted(ids)} but the entry cites nothing")
    for aid in P:
        if aid not in ART:
            problems.append(f"{aid}: process.json entry for an artifact that does not exist")
    if problems:
        msg = "process.json disagrees with the manifests:\n  " + "\n  ".join(problems)
        if DRY:  # a dry run reports what would stop the build and goes on to count
            print("dry run: a build would stop here. " + msg)
            return
        raise SystemExit(msg)


if not PACK:
    check_process_entries()


def cite_label(aid, cid):
    """'lun2016' -> 'Lun 2016': the surname as the manifest's citation spells it, the year from the id."""
    for c in ART[aid][1]["operation"].get("citations", []) or []:
        if c.get("id") == cid:
            m = re.match(r"^[a-z]+(\d{4})$", cid)
            return f"{c['citation'].split()[0]} {m.group(1)}" if m else cid
    return cid




def audit_status(kind, sid, current_sha, evidence_id=None):
    """(status, note) from that audit's own index.md, the last recorded result for this subject.
    Where the audit's results are is the project's own shape (lib/project.py audit_dir_of).
    The note names when audit_view.py (AV_SUBJECTS/AV_CLAIMS above) shows the result as STALE:
    the subject or, for a claim's statistics audit, its cited evidence changed since the audit
    ran, by content identity, not only by output checksum. A stale result never shows as a bare
    status with no date and never as a bare STALE with no note of what it last found."""
    idx = audit_dir_of(WS, kind) / "index.md"
    if not idx.exists():
        return "not run", "no audit"
    row = None
    for line in idx.read_text().splitlines():
        m = re.match(r"\|\s*(\S+)\s*\|\s*(\S+)\s*\|\s*(\S+)\s*\|\s*(\S+)\s*\|", line)
        if m and m.group(1) == sid:
            row = m
    if row is None:
        return "not run", "not yet audited"
    status, when = row.group(2), row.group(3)[:10]
    av = (AV_CLAIMS.get(sid) if kind == "statistics" else AV_SUBJECTS.get(sid)) or {}
    if av.get(AV_KIND[kind]) == "STALE":
        return status, f"{when}; audited an earlier output, re-audit pending"
    if av.get(AV_KIND[kind]) == "ACCEPTED":
        return status, f"{when}; {accepted_note(kind, sid)}"
    return status, when


# The WARN findings the user has decided the project accepts (workspace/dispositions.yaml,
# contract 0.1.47). audit_view.py shows such a result as ACCEPTED; the provenance slide keeps the
# audit's own WARN and says which finding was accepted, by whom and why, in the record's words.
_DISP_YAML = WS / "dispositions.yaml"
DISPOSITIONS = ((yaml.safe_load(_DISP_YAML.read_text()) or {}).get("dispositions") or []) if _DISP_YAML.exists() else []


def accepted_note(kind, sid):
    hits = [d for d in DISPOSITIONS if d.get("audit") == kind and d.get("subject") == sid]
    if not hits:
        return "ACCEPTED in the audit view; no disposition found in dispositions.yaml"
    return "; ".join(f"{d.get('check_id')} accepted by {d.get('decided_by')} on {d.get('decided_at')} "
                     f"(dispositions.yaml): {flat_text(d.get('reason'))}" for d in hits)


def claims_citing(fid):
    """IDs of the claims whose evidence list names this figure."""
    return [c["claim_id"] for c in CLAIMS if any(e.get("id") == fid for e in c.get("evidence", []) or [])]


def deck_claims_citing(fid):
    """The same, restricted to the claims this deck states: a subset deck neither lists nor
    names on its provenance slide a claim it does not state."""
    return {c for c in claims_citing(fid) if ALLOW is None or c in ALLOW}


def status_colour(status):
    return {"PASS": OK, "WARN": WARNC, "ACCEPTED": WARNC, "FAIL": BAD}.get(status, INK3)


# ----------------------------------------------------------------- figures
# Each figure's legend is its manifest's, written by the agent that drew it and checked against the
# picture (D-207); slides.json may only delete from it, by `legend_cut`, and every figure this deck
# shortens is named in decks.json's `legends_shortened` with the reason and in deck.yaml
# (presentations/build/lib/legend.py). The panel entries of the text page follow the letters the
# manifest gives the figure's panels today (D-208), and so do the letters in its Methods bullets, which
# name a panel as {panel:<panel ID>} (presentations/build/lib/panel_refs.py).
FIGS, _legend_problems, SHORTENED, README_SHA, S_EDITS = [], [], [], {}, {}


def figure_png(d, m):
    """The figure's picture and the checksum its manifest declares for it: the PNG among the manifest's
    outputs (a project may name it figure.png or after the figure), else figure.png and the first output."""
    pngs = [o for o in m.get("outputs") or [] if str(o.get("path", "")).endswith(".png")]
    if pngs:
        return d / pngs[0]["path"], pngs[0]["sha256"]
    return d / "figure.png", m["outputs"][0]["sha256"]


for s in S["slides"]:
    d = find_dir(WS / "figures", s["figure"])
    m = load_manifest(d)
    png, declared = figure_png(d, m)
    cur = sha256(png)
    if cur.lower() != declared.lower():
        raise SystemExit(f"{s['figure']}: {png.name} does not match its manifest; rerun the chain first")
    if PACK:
        S_EDITS[s["figure"]] = s.get("edits") or {}
        # The text page is the figure's README, read now (lib/figure_readme.py); the entry gives only
        # the figure and the edits that take an ID out.
        _extra = sorted(set(s) - {"figure", "edits", "claim", "claim_edits"})
        if _extra:
            _legend_problems.append(f"{s['figure']}: a figure pack's entry gives only 'figure', 'edits', 'claim' and "
                                    f"'claim_edits', not {', '.join(_extra)}; its text is the README's and the claim's")
        try:
            s.update(_fill_fig_refs(readme_entry((d / "README.md").read_text(), s.pop("edits", None), s["figure"])))
        except ValueError as e:
            _legend_problems.append(str(e))
        # A README with no legend says so on the page, and its description is labelled as what it is; a
        # README in the contract's shape gives its "Limitations", labelled as such.
        if s.pop("has_legend", True) is False:
            s["legend_label"] = "No legend yet. The figure's README describes it: "
        if s.pop("contract_shape", False):
            s["limits_label"] = "Limitations (the figure's README). "
        _cid = s.pop("claim", None)
        _cedits = s.pop("claim_edits", None)
        if _cid:
            _c = next((c_ for c_ in CLAIMS if c_.get("claim_id") == _cid), None)
            if _c is None:
                _legend_problems.append(f"{s['figure']}: {_cid} is not in claims/claims.yaml")
            else:
                try:
                    s.update(pack_claim_blocks(_c, s["figure"], (AV_CLAIMS_OVERALL.get(_cid) or "no audit record"),
                                               _cedits))
                    s["claims"] = [_cid]
                except ValueError as e:
                    _legend_problems.append(str(e))
        README_SHA[s["figure"]] = sha256(d / "README.md")
        FIGS.append(dict(spec=s, dir=d, man=m, png=png, sha=cur))
        continue
    if "legend" in s:
        _legend_problems.append(f"{s['figure']}: slides.json gives a 'legend'; the legend is the manifest's")
    _cut = s.pop("legend_cut", None) or {}
    try:
        s["legend"] = manifest_legend(m, _cut)
    except ValueError as e:
        _legend_problems.append(str(e))
    if any(_cut.values()):
        SHORTENED.append(s["figure"])
    # A panel entry that is not a list is reported by check_entry() below, with the shape it needs.
    if all(isinstance(p_, list) and p_ for p_ in s.get("panels") or []) and \
            [p_[0] for p_ in s.get("panels") or []] != panel_letters(m):
        _legend_problems.append(f"{s['figure']}: the text page's panels {[p_[0] for p_ in s.get('panels') or []]} are not "
                                f"the figure's {panel_letters(m)}")
    s["methods"], _p = panel_methods(s.get("methods"), m)
    _legend_problems += _p
    FIGS.append(dict(spec=s, dir=d, man=m, png=png, sha=cur))
_declared_short = dict(SPEC.get("legends_shortened") or {})
_legend_problems += [f"{f_}: its legend is shortened for this deck, but decks.json's legends_shortened does not say why"
                     for f_ in SHORTENED if f_ not in _declared_short]
_legend_problems += [f"{f_}: decks.json's legends_shortened names it, but this deck shows its legend whole"
                     for f_ in _declared_short if f_ not in SHORTENED]
if _legend_problems:
    raise SystemExit(f"the {SPEC['id']} deck's legends disagree with the manifests:\n  " + "\n  ".join(_legend_problems))


def check_deck_claims():
    """Every claim the deck states is declared in slides.json and is a `stated` claim in claims.yaml;
    a slide lists every claim whose evidence names its figure. Returns the deck's claim list."""
    stated = {c["claim_id"] for c in CLAIMS if c.get("status") == "stated"}
    known = {c["claim_id"] for c in CLAIMS}
    problems, deck_claims = [], set()

    def take(where, ids):
        if ids is None:
            problems.append(f"{where}: no 'claims' list (an empty list says the slide states none)")
            return
        for cid in ids:
            if cid not in known:
                problems.append(f"{where}: {cid} is not in claims/claims.yaml")
            elif cid not in stated:
                problems.append(f"{where}: {cid} is not a stated claim")
        deck_claims.update(ids)

    take("title and closing slides", S.get("claims"))
    if S.get("intro"):
        take("design slide", S["intro"].get("claims"))
    for ci, c in enumerate(S.get("context") or [], 1):
        take(f"context slide {ci}", c.get("claims"))
    for s in S["slides"]:
        take(f"slide {s['figure']}", s.get("claims"))
        missing = sorted(deck_claims_citing(s["figure"]) - set(s.get("claims") or []))
        if missing:
            problems.append(f"slide {s['figure']}: its provenance slide names {', '.join(missing)}, "
                            f"which the entry's 'claims' does not list")
    if problems:
        raise SystemExit("slides.json disagrees with claims.yaml:\n  " + "\n  ".join(problems))
    return sorted(deck_claims)


DECK_CLAIMS = [] if PACK else check_deck_claims()
OMITTED = [] if PACK else sorted(c["claim_id"] for c in CLAIMS if c.get("status") == "stated"
                                 and c["claim_id"] not in DECK_CLAIMS)
# The stated claims the user ruled out of this deck, each with its reason, in decks.json's
# `omitted`; deck.yaml carries the IDs in that order so a stated claim no deck accounts for can
# be found from the built decks alone (D-128). An ID claims.yaml lacks, or one the deck states,
# would make the record false, so the build stops on either.
DECLARED_OMITTED = list(SPEC.get("omitted") or {})
_bad_omitted = ([f"{c} is not in claims/claims.yaml" for c in DECLARED_OMITTED if c not in {x["claim_id"] for x in CLAIMS}]
                + [f"{c} is stated by this deck" for c in DECLARED_OMITTED if c in DECK_CLAIMS])
# A deck whose figures the user chose lists every stated claim it leaves out, with the reason
# (PRE-U15): a claim missing from that record would be left out silently.
if FIG_ALLOW is not None:
    _bad_omitted += [f"{c} is stated in claims.yaml, left out of this deck, and given no reason"
                     for c in OMITTED if c not in DECLARED_OMITTED]
if _bad_omitted:
    raise SystemExit(f"decks.json, deck {SPEC['id']}, 'omitted': " + "; ".join(_bad_omitted))


SHORT_NAMES = short_names(PROC_DIR or SRC_DIR)
CLAIM_BY_ID = {c["claim_id"]: c for c in CLAIMS}


def slide_verification(fig):
    """The independent-verification lines of a result slide (contract/presentation_provenance.md,
    "Which qualifying checks are on a claim", 0.1.52): for each claim the slide states, one line per
    PASS check of its statistics audit whose method is independent_recompute, direct_calculation or
    source_implication; then one line per qualifying check of the transformation audit of an
    artifact those claims cite as evidence, where the step it checks declares a bound in the
    artifact's manifest and the check's observed reports a value for every quantity that bound names
    (0.1.53; presentations/build/lib/verification.py). A
    declared-bound check is shown once on a slide, naming every claim of the slide that cites its
    artifact. A claim whose statistics audit, or an artifact whose transformation audit,
    audit_view.py shows as STALE keeps its lines, marked as audits of an earlier output. A deck
    whose audience is not shown the checks (PRE-U11) gets none."""
    if not SHOW_CHECKS:
        return []
    out, cited = [], {}
    for cid in fig["spec"].get("claims") or []:
        stale = (AV_CLAIMS.get(cid) or {}).get("statistics") == "STALE"
        out += [dict(rec, claim_id=cid, kind="statistics") for rec in claim_lines(WS, cid, stale=stale)]
        for aid in evidence_ids(CLAIM_BY_ID.get(cid) or {}):
            cited.setdefault(aid, []).append(cid)
    for aid, cl in cited.items():
        stale = (AV_SUBJECTS.get(aid) or {}).get("transformation") == "STALE"
        out += [dict(rec, claim_id=cl[0]) for rec in bound_lines(WS, aid, cl, stale=stale, name=SHORT_NAMES.get(aid))]
    return out


if DRY and not SHOW_CHECKS:
    print(f"dry run, {SPEC['id']} deck: audience {AUDIENCE} is shown no independent checks (PRE-U11); nothing written.")
    raise SystemExit(0)
if DRY:
    _n = [(fig["spec"]["figure"], ", ".join(fig["spec"].get("claims") or []), len(slide_verification(fig)))
          for fig in FIGS]
    for _fid, _cl, _k in _n:
        print(f"  {SPEC['id']}: result slide {_fid} (claims {_cl or 'none'}): {_k} verification line(s)")
    print(f"dry run, {SPEC['id']} deck: {sum(k for *_, k in _n)} independent-verification lines on "
          f"{sum(1 for *_, k in _n if k)} of {len(_n)} result slides; nothing written.")
    raise SystemExit(0)

# ------------------------------------------------------------- title slide
# A figure pack opens with its opening page instead (its `guide`, below), as it always has.
# The footer says where the provenance is: the full deck's appendix, or, for a deck without the chain,
# the full deck a reader can ask for (PRE-U10b, PRE-U17). `title_note` in slides.json replaces it.
TITLE_NOTE = ("Internal working notes. Every figure is a contract-tracked output under workspace/figures/; the "
              "appendix carries each one's provenance and audit status." if CHAIN else
              "Every figure is a tracked output of the project's analysis. The full deck, which carries each "
              "figure's processing chain and provenance, can be asked for.")
TITLE_W, TITLE_TOP, TITLE_NOTE_TOP = 11.8, 1.2, 6.8
TITLE_SIZES = (32, 30, 28, 26, 24)  # the title steps down only where the slide cannot hold it at 32 pt


def title_layout(title, subtitle, found):
    """Each block of the title slide with its size, top and height in inches, placed one under the
    other from the title's measured height, so a long title pushes the lines below it down rather
    than being drawn over them. Raises SystemExit where even the smallest title runs into the footer."""
    for t_pt in TITLE_SIZES:
        out, y = [], TITLE_TOP
        for key, text, pt, bold, gap in (("title", title, t_pt, True, 0.2), ("subtitle", subtitle, 14, False, 0.4),
                                         ("found", "What we found.  " + found, 13, False, 0)):
            h = lines_for(text, TITLE_W, pt, bold=bold) * pt * 1.25 / 72
            out.append((key, pt, y, h))
            y += h + gap
        if y <= TITLE_NOTE_TOP - 0.15:
            return out
    raise SystemExit(f"title slide: the title, subtitle and 'What we found' end at {y:.2f} in with the title at "
                     f"{TITLE_SIZES[-1]} pt, past the footer at {TITLE_NOTE_TOP} in; shorten them")


if not PACK:
    sl = new_slide("Title")
    _title = STORY["title"] if STORY else S["title"]   # the user's title, verbatim
    _lay = {k: (pt, y, h) for k, pt, y, h in title_layout(_title, S["subtitle"], S["title_found"])}
    pt, y, h = _lay["title"]
    _, f = tb(sl, Inches(0.8), Inches(y), Inches(TITLE_W), Inches(h))
    run(f.paragraphs[0], _title, pt, True, INK)
    pt, y, h = _lay["subtitle"]
    _, f = tb(sl, Inches(0.8), Inches(y), Inches(TITLE_W), Inches(h))
    run(f.paragraphs[0], S["subtitle"], pt, False, INK2)
    pt, y, h = _lay["found"]
    _, f = tb(sl, Inches(0.8), Inches(y), Inches(TITLE_W), Inches(h))
    p = f.paragraphs[0]
    run(p, "What we found.  ", pt, True, ACC)
    run(p, S["title_found"], pt, False, INK2)
    FITTED.append(("title slide, " + "; ".join(f"{k} {pt} pt at {y:.2f} to {y + h:.2f} in"
                                               for k, (pt, y, h) in _lay.items()), _lay["title"][0]))
    _, f = tb(sl, Inches(0.8), Inches(TITLE_NOTE_TOP), Inches(TITLE_W), Inches(0.4))
    run(f.paragraphs[0], S.get("title_note") or TITLE_NOTE, 10, False, INK3)

# ------------------------------------------------------------- context slides
# One slide per entry of S["context"], rendered after the analyses and before the closing
# slide: the question, an italic context line, short question-and-answer blocks in the
# closing slide's shape, and a sources line. A context slide shows no figure, so it is not a
# FIGS entry and has no provenance or process slide; what it may state is governed the same
# way as every other slide, by the deck's claims list (check_deck_claims takes its "claims"
# key).
TITLE_PT, CTX_PT, HEAD_PT, BODY_PT = 23, 13, 13.5, 12.5


CTX_W = 12.1                       # the context slide's one text column
CTX_LADDER = [12.5, 12, 11.5, 11, 10.5, 10]
CTX_TITLE_PT, CTX_HEAD_PT, CTX_SRC_PT = 22, 12, 10
CTX_BOTTOM = 6.52                  # blocks end here; the sources line starts below it


def context_slide(i, c, name=None):
    """A text slide of question-and-answer blocks. `name` names a slide that is not one of the
    numbered context slides (the guide slide); `sources_label` replaces the sources line's label."""
    sl = new_slide(name or f"Context {i}")
    where = name.lower() + " slide" if name else f"context slide {i}"
    src_label = c.get("sources_label", "Sources.") + "  "
    # The title and the context line are sized from their own length, so a long one wraps
    # inside its box instead of over the blocks below it.
    t_lines = lines_for(c["q"], CTX_W, CTX_TITLE_PT, bold=True)
    t_h = t_lines * CTX_TITLE_PT * 1.3 / 72
    _, f = tb(sl, Inches(0.6), Inches(0.35), Inches(CTX_W), Inches(t_h))
    run(f.paragraphs[0], c["q"], CTX_TITLE_PT, True, INK)
    y = 0.35 + t_h + 0.22
    if c.get("ctx"):
        ctx_txt = "Context. " + c["ctx"]
        c_h = lines_for(ctx_txt, CTX_W, CTX_HEAD_PT) * CTX_HEAD_PT * 1.3 / 72
        _, f = tb(sl, Inches(0.6), Inches(y), Inches(CTX_W), Inches(c_h))
        p = f.paragraphs[0]
        run(p, "Context. ", CTX_HEAD_PT, True, INK3)
        run(p, c["ctx"], CTX_HEAD_PT, False, INK3, italic=True)
        y += c_h + 0.22
    # The question-and-answer blocks take whatever size lets every one of them fit above the
    # sources line; a slide with more blocks is set smaller rather than run off the page.
    blocks = [(q + "  " + ans, False) for q, ans in c["blocks"]]
    pt = fitted(where, blocks, CTX_W, CTX_BOTTOM - y, CTX_LADDER, 7)
    _, f = tb(sl, Inches(0.6), Inches(y), Inches(CTX_W), Inches(CTX_BOTTOM - y))
    first = True
    for q, ans in c["blocks"]:
        p = f.paragraphs[0] if first else f.add_paragraph()
        first = False
        p.space_after = Pt(7)
        run(p, q + "  ", pt, True, INK)
        run(p, ans, pt, False, INK2)
    if c.get("sources"):
        src_h = lines_for(src_label + c["sources"], CTX_W, CTX_SRC_PT) * CTX_SRC_PT * 1.3 / 72
        _, f = tb(sl, Inches(0.6), Inches(7.36 - src_h), Inches(CTX_W), Inches(src_h))
        p = f.paragraphs[0]
        run(p, src_label, CTX_SRC_PT, True, ACC)
        run(p, c["sources"], CTX_SRC_PT, False, INK3)


# The context slides are rendered after the analyses, not here: the reader meets the figures
# first and the literature placement afterwards (the user's instruction of 2026-09-24). The
# call sits just before the closing slide.

# ------------------------------------------------------------- figure slides
# Every figure of both decks is two pages in one layout, so a reader always finds the same kind of
# information in the same place (the user's format of 2026-10-12, reordered by the user's review
# and revision brief of 2026-10-14; feedback/decisions.md):
#
#   Text page    the question as the title, with the figure's number in this deck and, in the full
#                deck, the collaborators deck's number for it (PRE-U18); then two columns, and the
#                main finding across the bottom under both of them.
#                Left:  the figure legend alone, a journal legend that stands without any caption
#                       drawn in the picture. Under it, in the full deck only, the analysis note,
#                       the "Provenance →" link and the independent-check line with its links
#                       (presentation-citations PCI-R01, PCI-V07); a collaborators deck has none.
#                Right, in this order and no other (the user's layout of 2026-11-03): Context;
#                       Methods, as bullets; one entry per panel, reading bold letter, question,
#                       results, answer (what was observed); What could explain it and What would
#                       test it, where the slide has a hypothesis, kept apart from the observations;
#                       Limitations, which carry the main caveat with them; and last the main
#                       finding, the answer to the question in the title (PRE-U21, PRE-U27).
#   Figure page  the same question at the top and the figure, nothing else (PRE-U21): the reader
#                meets the answer and the caveat on the text page, before the picture.
#
# A slide entry (after its audience's override) gives `q`, `answer`, `panels` as
# [letter, question, results, answer], optional `explain` and `test`, `limits`, `caveat`, `methods`
# and `ctx` (a Methods bullet names a panel as `{panel:P016}`, never by a typed letter); its legend is
# the manifest's (above). There is no Results block: its sentences live in
# the panel entries. check_entry() refuses an entry that lacks a block or still carries `results`
# or `found`.
# The legend column takes about a third of the two columns and the narrative about two thirds
# (the user's layout of 2026-11-03): 4.1 in of the 11.83 in they share is 35%.
TXT_L, TXT_LW, TXT_GAP = 0.55, 4.1, 0.4          # the legend column is narrower: it holds one block
TXT_RX = TXT_L + TXT_LW + TXT_GAP
TXT_RW = 13.333 - 0.55 - TXT_RX
# Where both columns do not fit at the floor with the legend column at TXT_LW, the boundary moves left,
# one step at a time, until both do: a page with a short legend and a long right column (a collaborators
# deck has no note under its legend) gives the right column the room. The blocks stay where they are.
TXT_LW_STEPS = (4.1, 3.9, 3.7, 3.5, 3.4, 3.3)


def text_columns(lw):
    """(legend column width, right column x, right column width) for a legend column `lw` wide."""
    rx = TXT_L + lw + TXT_GAP
    return lw, rx, 13.333 - 0.55 - rx
TXT_BOTTOM = 7.25                  # the page's text ends here, as the other text pages do
# The answer to the question in the title is the figure's main finding, and it is the last block of
# the narrative column, under the limitations: the question is at the top of this page and of the
# figure page, the finding at the bottom of this one (PRE-U21, PRE-U27, the user's layout of
# 2026-11-03). It keeps its "Answer." label, so the page still reads as the question answered
# (PRE-U05). It was a band across the bottom of both columns until that layout.
BODY_LADDER = [12.5, 12, 11.5, 11, 10.5, 10]
TXT_SPACE = 6                      # points between the blocks of a column
TXT_SPACE_IN = 3                   # points between the entries inside a block (panels, method bullets)
NOTE_PT = 9                        # the full deck's analysis note and links, under the legend
BOLD_W = 0.0087 / 0.0077           # a bold run measured as this many regular characters per character


def _as_regular(text, bold):
    """`text` padded so that measuring it as regular text measures it as `bold` text would set."""
    return text + " " + "x" * int(len(text) * (BOLD_W - 1)) if bold else text


def check_entry(s):
    """The blocks a figure's text page needs, present and in the dissolved-Results form; the
    problems, if any, as strings."""
    fid, out = s["figure"], []
    if "results" in s:
        out.append(f"{fid}: 'results' is dissolved into the panel entries (letter, question, results, answer)")
    if "found" in s:
        out.append(f"{fid}: 'found' is split into 'answer' (first) and 'limits' (after the evidence), the user's "
                   "order of 2026-10-14")
    # A figure pack's page holds what the figure's README has (lib/figure_readme.py): the README gives no
    # panel entries, no reason the question was asked and no main caveat, and a figure may have no
    # method section, so those blocks are left out rather than written for it (PRE-M14).
    for k in (("q", "legend", "answer", "limits") if PACK else ("q", "ctx", "legend", "answer", "limits", "caveat")):
        if not s.get(k):
            out.append(f"{fid}: no '{k}'")
    if not all(isinstance(m_, str) and m_ for m_ in s.get("methods") or []) or (not PACK and not s.get("methods")):
        out.append(f"{fid}: no 'methods' bullets")
    for q_ in s.get("questions") or []:
        if not (isinstance(q_, list) and len(q_) == 3 and all(isinstance(x, str) and x for x in q_)):
            out.append(f"{fid}: a question entry is not [question, results, answer]: {q_!r}")
    for p_ in s.get("panels") or ([] if PACK else [None]):
        if not (isinstance(p_, list) and len(p_) == 4 and all(isinstance(x, str) for x in p_) and all(p_[1:])):
            out.append(f"{fid}: a panel entry is not [letter, question, results, answer]: {p_!r}")
    return out


_entry_problems = [p_ for s_ in S["slides"] for p_ in check_entry(s_)]
if _entry_problems:
    raise SystemExit(f"slides.json, as the {SPEC['id']} deck reads it, lacks blocks of the text page:\n  "
                     + "\n  ".join(_entry_problems))


def page_name(i, fid, kind, cid=None):
    """The full deck's pages are 'Analysis i text|figure F..' (its link checks read those names); a
    collaborators deck's are 'Figure i text F..' and 'Figure i F..', so its figures are counted by
    number (PRE-U16 counts figures, not pages). A figure pack's figure shown once per claim adds the
    claim, 'Figure i text F.. C..', so each of its pages has its own name."""
    if CHAIN:
        return f"Analysis {i} {kind} {fid}"
    name = f"Figure {i} text {fid}" if kind == "text" else f"Figure {i} {fid}"
    return f"{name} {cid}" if cid else name


def title_box(sl, i, q, fid, pt, top, width=12.2):
    """'Figure i.  question', and in the full deck the collaborators deck's number for a figure it
    also shows, at about half the size; returns the height the title takes."""
    xr = cross_ref(fid)
    # The cross-reference is set at about half the title's size, so it counts half its length.
    th = lines_for(f"Figure {i}. " + q + "  " + "x" * ((len(xr) + 1) // 2), width, pt, bold=True) * pt * 1.3 / 72
    _, f = tb(sl, Inches(0.55), Inches(top), Inches(width), Inches(th))
    p = f.paragraphs[0]
    run(p, f"Figure {i}.  ", pt, True, ACC)
    run(p, q, pt, True, INK)
    if xr:
        run(p, f"   {xr}", round(pt / 2), False, INK3)
    return th


def panel_runs(lab, q, res, ans):
    """A panel entry's runs, in the user's order: bold letter, question, results, answer."""
    return [(lab + "  ", True, ACC), (q + " ", True, INK), (res + " ", False, INK2), (ans, True, INK2)]


# The right column's labelled blocks between the panel entries and the limitations, in the user's
# order of 2026-10-14: what the panels are read to mean, the conditions it holds under, and what
# could explain it and what would test it, kept apart from what was observed.
AFTER_PANELS = [("reading", "Interpretation. "), ("conditions", "Conditions. "),
                ("explain", "What could explain it. "), ("test", "What would test it. ")]
# One labelled block carries the limitations and the main caveat together, which the user decided on
# 2026-11-03 ("main caveat is also a limitation"), and it is left out where a figure has neither.
# A figure pack labels its README's "Context and caveats" as the README does.
LIMITS_LABEL = "Context and caveats. " if PACK else "Limitations. "
LIMITS_KEYS = ("limits", "caveat")


def limits_label(s):
    return s.get("limits_label", LIMITS_LABEL)


def limits_text(s):
    """The limitations and the main caveat as one plain string, for measuring; '' for neither."""
    return " ".join(flat(s[k]) for k in LIMITS_KEYS if s.get(k))


def right_blocks(s):
    """The narrative column for measuring: (text, bold) blocks, one per paragraph, and the points of
    space after each. Entries inside a block are closer together than the blocks are. The main
    finding is the last block, as the user's layout of 2026-11-03 puts it."""
    out, space = [], []
    if s.get("ctx"):
        out += [(_as_regular("Context. ", True) + s["ctx"], False)]
        space += [TXT_SPACE]
    if s.get("methods"):
        out += [(_as_regular("Methods.", True), False)] + [("•  " + m_, False) for m_ in s["methods"]]
        space += [TXT_SPACE_IN] * len(s["methods"]) + [TXT_SPACE]
    qs = s.get("questions") or []
    out += [(" ".join(_as_regular(t, b) for t, b, _ in panel_runs(f"{k}.", *q_)), False) for k, q_ in enumerate(qs, 1)]
    space += [TXT_SPACE_IN] * (len(qs) - 1) + ([TXT_SPACE] if qs else [])
    panels = s.get("panels") or []
    out += [(" ".join(_as_regular(t, b) for t, b, _ in panel_runs(*p_)), False) for p_ in panels]
    space += ([TXT_SPACE_IN] * (len(panels) - 1) + [TXT_SPACE]) if panels else []
    for k_, lab in AFTER_PANELS:
        if s.get(k_):
            out.append((s.get(k_ + "_label", lab) + flat(s[k_]), False))
            space.append(TXT_SPACE)
    lim = limits_text(s)
    if lim:
        out.append((_as_regular(limits_label(s), True) + lim, False))
        space.append(TXT_SPACE)
    out.append((_as_regular(s.get("answer_label", "Answer. "), True) + flat(s["answer"]), False))
    space.append(0)
    return out, space


def _repeat_claim(s):
    """The claim a figure pack's entry shows, where the pack shows that figure more than once."""
    return (s.get("claims") or [None])[0] if PACK and len(_by_fig[s["figure"]]) > 1 else None


def text_slide(i, fig):
    """The text page. Returns the slide, the full deck's provenance link run (or None) and its
    independent-check link runs."""
    s = fig["spec"]
    fid = s["figure"]
    sl = new_slide(page_name(i, fid, "text", _repeat_claim(s)))
    th = title_box(sl, i, s["q"], fid, TITLE_PT, 0.38)
    top_in = 0.38 + th + 0.26
    # The main finding is the last block of the narrative column, so both columns run to the floor
    # the page shares and a longer finding leaves the rest of that column less room, within the
    # ladder the two columns share (PRE-U21, PRE-U27, PRE-M10).
    avail = TXT_BOTTOM - top_in

    # Under the legend, the full deck's analysis note and links (PCI-R01, PCI-V07): how many checks
    # on the slide's claims did not use the analysis's own code, each shown in full on the slides
    # after the figure page. A deck whose audience is shown no check carries none of this (PRE-U11),
    # and a collaborators deck no note or link into a chain it does not have (PRE-U17).
    ver = slide_verification(fig)
    fig["verification"] = ver
    fig["ver_pages"] = verification_pages(ver)
    note = []
    if CHAIN:
        note.append([(analysis_note(fig), False, INK3)])
        line = [("Provenance →", True, ACC)]
        # One link to the first page of the checks: they run consecutively after the figure, so it
        # reaches all of them, and a sentence with a link per page cost three Dotti columns their floor.
        if SHOW_CHECKS and ver:
            line.append((f"   {len(ver)} independent check{'s' if len(ver) != 1 else ''} →", True, ACC))
        note.append(line)
        if SHOW_CHECKS and not ver:
            note.append([("Independent verification: no claim on this slide has a passing check that did not use "
                          "the analysis's own code.", False, INK3)])
    def note_height(lw):
        return sum(lines_for(" ".join(_as_regular(t, b) for t, b, _ in pa), lw, NOTE_PT) * NOTE_PT * 1.2 / 72
                   + TXT_SPACE / 72 for pa in note) + (6 / 72 if note else 0)

    lblocks = [(s.get("legend_label", "Legend. ") + flat(s["legend"]), False)]
    rblocks, rspace = right_blocks(s)
    lw, rx, rw = next((text_columns(w) for w in TXT_LW_STEPS
                       if fit_pt(lblocks, w, avail - note_height(w), BODY_LADDER, TXT_SPACE) is not None
                       and fit_pt(rblocks, text_columns(w)[2], avail, BODY_LADDER, rspace) is not None),
                      text_columns(TXT_LW))
    note_h = note_height(lw)
    split = "" if lw == TXT_LW else f" (legend column {lw} in)"
    leg_pt = fitted(f"figure {i} ({fid}) text page, legend column{split}", lblocks, lw, avail - note_h, BODY_LADDER,
                    TXT_SPACE)
    body_pt = fitted(f"figure {i} ({fid}) text page, right column", rblocks, rw, avail, BODY_LADDER, rspace)

    _, f = tb(sl, Inches(TXT_L), Inches(top_in), Inches(lw), Inches(avail))
    p = f.paragraphs[0]
    p.space_after = Pt(TXT_SPACE)
    run(p, s.get("legend_label", "Legend. "), leg_pt, True, INK)
    emit(p, s["legend"], leg_pt)
    link, ver_links = None, []
    for k_, pa in enumerate(note):
        p = f.add_paragraph()
        p.space_after = Pt(TXT_SPACE)
        if k_ == 0:
            p.space_before = Pt(6)
        for t, b, c in pa:
            r = run(p, t, NOTE_PT, b, c)
            if t == "Provenance →":
                link = r
            elif CHECKS_LINK.search(t):
                ver_links.append(r)

    _, f = tb(sl, Inches(rx), Inches(top_in), Inches(rw), Inches(avail))
    # The first block of the column takes the text box's own paragraph, whichever block it is: the
    # context opens the column since the user's layout of 2026-11-03.
    _first = [True]

    def para():
        if _first[0]:
            _first[0] = False
            return f.paragraphs[0]
        return f.add_paragraph()
    if s.get("ctx"):
        p = para()
        p.space_after = Pt(TXT_SPACE)
        run(p, "Context. ", body_pt, True, INK3)
        run(p, s["ctx"], body_pt, False, INK3)
    if s.get("methods"):
        p = para()
        p.space_after = Pt(TXT_SPACE_IN)
        run(p, "Methods.", body_pt, True, INK)
        for k_, m_ in enumerate(s["methods"]):
            p = para()
            p.space_after = Pt(TXT_SPACE if k_ == len(s["methods"]) - 1 else TXT_SPACE_IN)
            run(p, "•  " + m_, body_pt, False, INK2)
    # A slide may split its question into parts answered separately (the user's three questions
    # on the stress evidence, 2026-10-14): numbered entries in the panel entries' form, before them.
    qs = s.get("questions") or []
    for k_, q_ in enumerate(qs, 1):
        p = para()
        p.space_after = Pt(TXT_SPACE if k_ == len(qs) else TXT_SPACE_IN)
        for t, b, c in panel_runs(f"{k_}.", *q_):
            if t.strip():
                run(p, t, body_pt, b, c)
    for k_, p_ in enumerate(s.get("panels") or []):
        p = para()
        p.space_after = Pt(TXT_SPACE if k_ == len(s["panels"]) - 1 else TXT_SPACE_IN)
        for t, b, c in panel_runs(*p_):
            if t.strip():
                run(p, t, body_pt, b, c)
    for k_, lab in AFTER_PANELS:
        if s.get(k_):
            p = para()
            p.space_after = Pt(TXT_SPACE)
            run(p, s.get(k_ + "_label", lab), body_pt, True, INK)
            emit(p, s[k_], body_pt)
    if limits_text(s):
        p = para()
        p.space_after = Pt(TXT_SPACE)
        run(p, limits_label(s), body_pt, True, INK)
        for k_ in [k for k in LIMITS_KEYS if s.get(k)]:
            emit(p, s[k_], body_pt)
            run(p, " ", body_pt, False, INK2)
    p = para()
    run(p, s.get("answer_label", "Answer. "), body_pt, True, ACC)
    emit(p, s["answer"], body_pt)
    # Where the page's columns ended up, as the title slide records its own: a fit run prints it,
    # so the narrative column's order can be checked without exporting the deck.
    FITTED.append((f"figure {i} ({fid}) text page, columns {top_in:.2f} to {top_in + avail:.2f} in, "
                   f"main finding last in the narrative column", body_pt))
    return sl, link, ver_links


# The design caveat every full-deck result carries under its legend is the project's wording
# (decks.json project.design_note), read once; a deck without the chain has no analysis note.
DESIGN_NOTE = project_text(DECKS_DOC, "design_note", f"the {SPEC['id']} deck") if CHAIN else ""


def analysis_note(fig):
    """The compact note under a result: population, unit, transform, as the provenance contract asks."""
    m = fig["man"]
    pop = m.get("population", {}).get("description", "")
    pop = re.split(r"(?<=[.;])\s", pop)[0].rstrip(";")
    # Each source by its short name, never its artifact ID (PRE-U13): the IDs are on the process
    # slide and the provenance page, beside these names.
    srcs = ", ".join(dict.fromkeys(_lower_name(SHORT_NAMES.get(s["artifact_id"]) or s["artifact_id"])
                                   for s in sorted(m["sources"], key=lambda x: x["artifact_id"])))
    return f"{pop}  •  from {srcs}  •  {DESIGN_NOTE}"


def _lower_name(name):
    """'Lineage check' -> 'lineage check'; 'QC filter', 'T compartment' and 'MiXCR 4.7.0 ...', whose
    first word carries a capital after its first letter, keep their capitals."""
    first = name.split(" ", 1)[0]
    return name[0].lower() + name[1:] if len(first) > 1 and first[1:].islower() else name


VER_PT = 10.5                      # the size of a verification entry; never reduced to fit
FIG_TITLE_PT = 18
FIG_BOTTOM = 7.38


def figure_page(i, fig):
    """The figure page: the question at the top and the figure as large as the page then allows,
    and nothing else (PRE-U21, the user's review of 2026-10-29). The answer, the main caveat and any
    short name or status are on the text page before it. Returns the slide."""
    s = fig["spec"]
    sl = new_slide(page_name(i, s["figure"], "figure", _repeat_claim(s)))
    th = title_box(sl, i, s["q"], s["figure"], FIG_TITLE_PT, 0.25, width=12.25)
    top = 0.25 + th + 0.12
    bottom = FIG_BOTTOM
    if bottom - top < 3.5:
        raise SystemExit(f"figure {i} ({s['figure']}) figure page: the question leaves "
                         f"{bottom - top:.2f} in for the figure; shorten it")
    iw, ih = Image.open(fig["png"]).size
    area_w, area_h = 12.85, bottom - top
    sc = min(area_w / iw, area_h / ih)
    fw, fh = iw * sc, ih * sc
    sl.shapes.add_picture(str(fig["png"]), Inches((13.333 - fw) / 2), Inches(top), Inches(fw), Inches(fh))
    FITTED.append((f"figure {i} ({s['figure']}) figure page, {fw:.1f} x {fh:.1f} in", FIG_TITLE_PT))
    return sl

VER_TOP, VER_BOTTOM, VER_COLS, VER_COL_W = 1.5, 7.2, (0.42, 6.82), 6.1


def verification_paras(ver):
    """Each entry as four paragraphs that move together: the heading and the three labelled lines."""
    out = []
    for rec in ver:
        heading, *rest = rec["entry"]
        out.append(para((heading, VER_PT, True, INK), space_before=12, keep=True))
        for n_, (lab, line) in enumerate(zip(VER_LABELS, rest)):
            out.append(para((lab, VER_PT, True, INK), (line[len(lab):], VER_PT), space_before=2, keep=n_ < 2))
    return out


def verification_pages(ver):
    """How the entries fall onto pages: a list of pages, each a list of columns of paragraph indices."""
    if not ver:
        return []
    paras = verification_paras(ver)
    hs = [para_height_in("".join(r["text"] for r in pa["runs"]), VER_COL_W, VER_PT, space_before_pt=pa["space_before"])
          for pa in paras]
    cols = pack_columns(hs, VER_BOTTOM - VER_TOP, {i for i, pa in enumerate(paras) if pa["keep"]})
    return [cols[k:k + len(VER_COLS)] for k in range(0, len(cols), len(VER_COLS))]


def verification_slides(i, fig):
    """The continuation slides of a result slide: every qualifying check of its claims, whole."""
    s, ver = fig["spec"], fig["verification"]
    fid = s["figure"]
    backs = []

    def header(sl, k, n):
        _, f = tb(sl, Inches(0.42), Inches(0.28), Inches(11.0), Inches(0.5))
        p = f.paragraphs[0]
        run(p, f"Figure {i}.  ", 16, True, ACC)
        run(p, "Independent checks of this result" + (f" (page {k} of {n})" if n > 1 else ""), 16, True, INK)
        _, f = tb(sl, Inches(0.42), Inches(0.78), Inches(12.4), Inches(0.45))
        run(f.paragraphs[0], f"{s['q']}  Each entry is an audit check that did not use the analysis's own code or "
            "intermediate objects: one in the statistics audit of a claim on the result slide, or one that measured a "
            "bound declared for a step of that claim's evidence. Its wording is the audit record's, in this deck's "
            "vocabulary.", 10, False, INK3, italic=True)
        _, f = tb(sl, Inches(11.6), Inches(0.3), Inches(1.4), Inches(0.4))
        p = f.paragraphs[0]
        p.alignment = 3
        backs.append(run(p, "← Result", 10, True, ACC))

    slides = flow_pages(lambda k, n: f"Analysis {i} verification {k} {fid}", header, verification_paras(ver),
                        VER_TOP, VER_BOTTOM, VER_COLS, VER_COL_W)
    if len(slides) != len(fig["ver_pages"]):
        raise SystemExit(f"{fid}: the verification entries fell on {len(slides)} slides, not the "
                         f"{len(fig['ver_pages'])} the result slide links to")
    return slides, backs


# ------------------------------------------------------------- table slides
# A slide entry may carry a `table`, or a list of them: its claims' evidence tables, each drawn
# on a slide of its own right after the figure. The values are read from the artifact's file at
# build time and shown as the file holds them (presentation-citations PCI-T02, PCI-T03);
# slides.json gives only the row labels, the columns they read and the grouping, so no number in
# the table is typed. The artifact must be evidence of a claim the slide states; the table slide
# is tagged with the artifact and those claims, and a deck that states none of them drops it. A
# table may carry `found`, its answer in the result slides' "What we found" form, set below it.
# Tested by tests/test_table.py.
from table import table_rows  # noqa: E402  (presentations/build/lib/table.py)

TABLE_LADDER = [11, 10.5, 10]
TABLE_TOP, TABLE_BOTTOM_IN = 1.45, 6.75


def slide_tables(s):
    """[(table spec, the claims of the slide it is evidence for)], in slides.json's order."""
    ts = s.get("table") or []
    out = []
    for t in ([ts] if isinstance(ts, dict) else ts):
        cl = [c["claim_id"] for c in CLAIMS if c["claim_id"] in (s.get("claims") or [])
              and t["artifact"] in {e.get("id") for e in c.get("evidence") or []}]
        # A table may name under `claims` the claims its slide states, when that is not every
        # claim its artifact is evidence for: F28's table of redrawn bands states C039, and C038,
        # which has no evidence of its own. One of them must still rest on the artifact.
        if t.get("claims"):
            stray = [c for c in t["claims"] if c not in (SPEC_CLAIMS.get(s["figure"]) or [])]
            if stray:
                raise SystemExit(f"{s['figure']}: the table names {', '.join(stray)}, which the slide does not state")
            cl = [c for c in t["claims"] if c in (s.get("claims") or [])] if set(cl) & set(t["claims"]) else []
        if not cl and ALLOW is None:
            raise SystemExit(f"{s['figure']}: the table's artifact {t['artifact']} is not evidence of a claim the slide states")
        if cl:
            out.append((t, sorted(cl, key=(s.get("claims") or []).index)))
    return out


def table_slide(i, fig, t, cl, k):
    s = fig["spec"]
    fid = s["figure"]
    aid = t["artifact"]
    if aid not in ART:
        raise SystemExit(f"{fid}: the table's artifact {aid} is not in workspace/artifacts")
    path = ART[aid][0] / t["file"]
    try:
        head, body = table_rows(path, t)
    except (KeyError, ValueError) as e:
        raise SystemExit(f"{fid}: table from {aid} {t['file']}: {e}")
    where = f"figure {i} ({fid}) table" + (f" {k}" if k > 1 else "")
    sl = new_slide(f"Analysis {i} table {fid}" + (f" {k}" if k > 1 else ""))
    tag = f"   {aid} · {', '.join(cl)}"
    _, f = tb(sl, Inches(0.55), Inches(0.35), Inches(12.2), Inches(0.5))
    p = f.paragraphs[0]
    run(p, f"Figure {i}.  ", 20, True, ACC)
    run(p, t["q"], 20, True, INK)
    run(p, tag, 11, False, INK3)
    ctx_h = lines_for(t["ctx"], 12.0, 11) * 11 * 1.2 / 72
    _, f = tb(sl, Inches(0.55), Inches(0.9), Inches(12.2), Inches(max(0.5, ctx_h)))
    run(f.paragraphs[0], t["ctx"], 11, False, INK3, italic=True)
    top_in = max(TABLE_TOP, 0.9 + ctx_h + 0.2)

    ncol = len(head)
    widths = [Inches(t.get("label_w", 5.2))] + [Inches((12.2 - t.get("label_w", 5.2)) / (ncol - 1))] * (ncol - 1)
    col_in = [w / Inches(1) - 0.10 for w in widths]

    def row_h(cells, pt, bold=False):
        return max(0.22, max(lines_for(c, col_in[j], pt, bold, min_cpl=1) for j, c in enumerate(cells)) * pt * 1.2 / 72 + 0.05)

    rows = [("head", head)] + body

    def group_h(text, pt):
        # A group heading is one cell merged across the table, so it wraps at the table's width.
        return max(0.22, lines_for(text, sum(col_in) + 0.10 * (ncol - 1), pt, True) * pt * 1.2 / 72 + 0.05)

    def table_h(q):
        return sum(group_h(c[0], q) if kk == "group" else row_h(c, q, kk != "row") for kk, c in rows)

    found = [("What we found. " + t["found"], False)] if t.get("found") else []
    found_min = block_height_in(found, 12.1, BODY_LADDER[-1], 9) + 0.2 if found else 0
    avail = TABLE_BOTTOM_IN - top_in - found_min
    pt = next((q for q in TABLE_LADDER if table_h(q) <= avail), None)
    if pt is None:
        overflow(f"figure {i} ({fid}) table {k}", table_h(TABLE_LADDER[-1]) - avail,
                 f"{fid}: the table does not fit at {TABLE_LADDER[-1]}pt; shorten its labels or its "
                 "'found' in slides.json")
        pt = TABLE_LADDER[-1]
    FITTED.append((where, pt))
    shape = sl.shapes.add_table(len(rows), ncol, Inches(0.55), Inches(top_in), sum(widths, Emu(0)),
                                Inches(0.22) * len(rows))
    tbl = shape.table
    for j, w in enumerate(widths):
        tbl.columns[j].width = w
    for r, (kind, cells) in enumerate(rows):
        tbl.rows[r].height = Inches(0.22)
        if kind == "group":
            tbl.cell(r, 0).merge(tbl.cell(r, ncol - 1))
        for j in range(ncol if kind != "group" else 1):
            c = tbl.cell(r, j)
            c.fill.solid()
            c.fill.fore_color.rgb = (RGBColor(0xE9, 0xE8, 0xE3) if kind in ("head", "group")
                                     else SURF if r % 2 else RGBColor(0xF4, 0xF3, 0xEF))
            bold = kind != "row" or j == 0
            cell_text(c, [cells[j]], pt, bold_first=bold)
            if j and kind != "group":
                c.text_frame.paragraphs[0].alignment = 2  # centre
    if found:
        f_top = top_in + table_h(pt) + 0.2
        f_avail = TABLE_BOTTOM_IN - f_top
        fpt = fitted(f"{where}, what we found", found, 12.1, f_avail, BODY_LADDER, 9)
        _, f = tb(sl, Inches(0.55), Inches(f_top), Inches(12.2), Inches(f_avail))
        p = f.paragraphs[0]
        run(p, "What we found. ", fpt, True, ACC)
        emit(p, t["found"], fpt)
    _, f = tb(sl, Inches(0.55), Inches(6.85), Inches(12.2), Inches(0.55))
    p = f.paragraphs[0]
    run(p, "Source.  ", 9.5, True, ACC)
    run(p, f"{aid} {t['file']}, every value as the file holds it" + (f". {t['note'].rstrip('.')}." if t.get("note") else "."),
        9.5, False, INK3)
    fig.setdefault("tables", []).append((t, cl, head, body))
    return sl


def first_sentence(text):
    """The first sentence (or clause up to a semicolon), whole: a summary that links to the full text."""
    text = flat_text(text)
    return re.split(r"(?<=[.;])\s", text)[0]


def cell_text(cell, paras, pt, bold_first=False, colour=INK2):
    tf = cell.text_frame
    tf.word_wrap = True
    cell.margin_left = cell.margin_right = Inches(0.05)
    cell.margin_top = cell.margin_bottom = Inches(0.02)
    first = True
    for j, t in enumerate(paras):
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        run(p, t, pt, bold_first and j == 0, INK if (bold_first and j == 0) else colour)


MADE = []  # (source slide part, link text, target slide name): every jump the builder made


def link_run_to_slide(r, slide):
    """A hyperlink on a text run that jumps to another slide of this deck."""
    rId = r.part.relate_to(slide.part, RT.SLIDE)
    hl = r._r.get_or_add_rPr().add_hlinkClick(rId)
    hl.set("action", "ppaction://hlinksldjump")
    MADE.append((r.part, r.text, slide.name))


# Which analyses (1-based) each artifact serves, in chain order of first appearance.
USED_BY = {}
for i_, fig_ in enumerate(FIGS, 1):
    for a_ in chain_for(fig_["man"]):
        USED_BY.setdefault(a_, []).append(i_)
STEP_ORDER = list(USED_BY)
STEP_NO = {a: k for k, a in enumerate(STEP_ORDER, 1)}
PENDING = []  # (run, artifact id): links from process slides to step slides, resolved once those exist


def figure_ops(m):
    ops = []
    for kind, lst in (("filter", m.get("filters", [])), ("transform", m.get("transforms", []))):
        for en in lst:
            ops.append(f"• [{en.get('kind', kind)}] {first_sentence(en['description'])}")
    return ops or ["• Plots the artifact's values unchanged."]


def approach_lines(a):
    e = P[a]
    cites = ", ".join(cite_label(a, c) for c in e.get("cite", []))
    out = [e["approach"] + (f" ({cites})" if cites else "")]
    if e.get("because"):
        out.append(e["because"])
    return out


def process_slide(i, fig):
    """One table row per artifact on the figure's chain, then the figure's own operations.
    A step several analyses share is one compact row linking to its step slide; a step this
    analysis alone uses is written out in full."""
    s, m = fig["spec"], fig["man"]
    fid = s["figure"]
    sl = new_slide(f"Analysis {i} process {fid}")
    _, f = tb(sl, Inches(0.42), Inches(0.22), Inches(11.4), Inches(0.5))
    p = f.paragraphs[0]
    run(p, f"Figure {i}.  ", 14, True, ACC)
    run(p, "How the data in this figure were processed", 14, True, INK)
    run(p, f"   {s['q']}", 10, False, INK3)

    chain = chain_for(m)
    rows = []
    for a in chain:
        e = P[a]
        shared = len(USED_BY[a]) > 1
        if shared:
            rows.append(dict(link=a, stage=[e["stage"], f"{a} · step {STEP_NO[a]} →"],
                             what=[e["summary"]], why=[first_sentence(e["why"])],
                             appr=[e["approach"]]))
        else:
            rows.append(dict(link=None, stage=[e["stage"], a], what=["• " + w for w in e["what"]],
                             why=[e["why"]], appr=approach_lines(a)))
    consequential = any(en.get("consequential") for en in (m.get("filters", []) + m.get("transforms", [])))
    rows.append(dict(link=None, stage=["Figure", f"Figure {i}"], what=figure_ops(m),
                     why=["Display only." if not consequential else "A figure-local step changes a value; see the manifest."],
                     appr=["Figure-local operations; every step is declared in the figure manifest and checked by the transformation audit."]))

    widths = [Inches(2.15), Inches(4.4), Inches(3.3), Inches(2.65)]
    left, top = Inches(0.42), Inches(0.7)
    # The renderer grows a row to fit its tallest cell, so the table's height is the sum of
    # those. Take the largest size at which the whole table ends above the footer; if none does,
    # set it at SPLIT_PT and continue the rows on as many slides as they need. No cell is cut.
    TABLE_BOTTOM, PT_LADDER, SPLIT_PT = 6.85, [10.5, 10, 9.5, 9], 9
    col_in = [w / Inches(1) - 0.10 for w in widths]   # less the left and right cell margins
    HEAD_ROW = dict(stage=["Stage"], what=["What was done"], why=["Why"], appr=["Standard approach? If not, why this way"])

    def row_height(rw, size):
        rl = max(sum(lines_for(t, col_in[j], size) for t in rw[k])
                 for j, k in enumerate(("stage", "what", "why", "appr")))
        return max(0.26, rl * size * 1.2 / 72 + 0.05)

    avail = TABLE_BOTTOM - top / Inches(1)
    pt = next((q for q in PT_LADDER if sum(row_height(rw, q) for rw in [HEAD_ROW] + rows) <= avail), None)
    if pt is None:
        pt = SPLIT_PT
        chunks = [[rows[k] for k in col] for col in
                  pack_columns([row_height(rw, pt) for rw in rows], avail - row_height(HEAD_ROW, pt))]
    else:
        chunks = [rows]
    FITTED.append((f"figure {i} ({fid}) process table" + (f" on {len(chunks)} slides" if len(chunks) > 1 else ""), pt))

    slides_, links_ = [], []
    for k_, chunk in enumerate(chunks, 1):
        if k_ == 1:
            sl_ = sl
        else:
            sl_ = new_slide(f"Analysis {i} process part{k_} {fid}")
            _, f = tb(sl_, Inches(0.42), Inches(0.22), Inches(11.4), Inches(0.5))
            p = f.paragraphs[0]
            run(p, f"Figure {i}.  ", 14, True, ACC)
            run(p, f"How the data in this figure were processed (continued, {k_} of {len(chunks)})", 14, True, INK)
        n = len(chunk)
        shape = sl_.shapes.add_table(n + 1, 4, left, top, sum(widths, Emu(0)), Inches(0.3) * (n + 1))
        tbl = shape.table
        for j, w in enumerate(widths):
            tbl.columns[j].width = w
        # Each row is set to the height measured above, not left for the renderer to grow: LibreOffice
        # does not grow a row for hyperlinked text, so a linked stage name's last line was cut off.
        for r, rw in enumerate([HEAD_ROW] + chunk):
            tbl.rows[r].height = Inches(row_height(rw, pt))
        for j, h in enumerate(HEAD_ROW[k] for k in ("stage", "what", "why", "appr")):
            c = tbl.cell(0, j)
            c.fill.solid()
            c.fill.fore_color.rgb = RGBColor(0xE9, 0xE8, 0xE3)
            cell_text(c, h, pt, bold_first=True)
        for r, row in enumerate(chunk, 1):
            for j, paras in enumerate((row["stage"], row["what"], row["why"], row["appr"])):
                c = tbl.cell(r, j)
                c.fill.solid()
                c.fill.fore_color.rgb = SURF if r % 2 else RGBColor(0xF4, 0xF3, 0xEF)
                if j == 0:
                    cell_text(c, paras, pt, bold_first=True, colour=ACC if row["link"] else INK3)
                    if row["link"]:
                        for para_ in c.text_frame.paragraphs:
                            for rr in para_.runs:
                                PENDING.append((rr, row["link"]))
                elif j == 3:
                    cell_text(c, paras, pt, bold_first=True)
                else:
                    cell_text(c, paras, pt)
        _, f = tb(sl_, Inches(0.42), Inches(6.95), Inches(10.9), Inches(0.45))
        run(f.paragraphs[0], "Each row is an artifact under workspace/artifacts/. A blue stage is shared with other analyses "
            "and links to its step slide; a step written out here is used by this analysis alone. Every step is declared "
            "in full in the artifact's manifest and README."
            + (" The table continues on the next slide." if k_ < len(chunks) else ""), 9, False, INK3)
        _, f = tb(sl_, Inches(11.5), Inches(6.98), Inches(1.5), Inches(0.35))
        p = f.paragraphs[0]
        p.alignment = 3
        links_.append(run(p, "Provenance →", 10, True, ACC))
        slides_.append(sl_)
    return sl, links_


# ------------------------------------------------------------ section dividers
# One slide before each section of the user's story: the section's label and question, a short
# line on what the section does, and what it holds, so a reader always knows which question the
# next slides answer. A section with nothing to show says so rather than disappearing: a
# question the declared claims and figures do not yet answer is marked as a gap, requested from
# the analysis agent (PRE-U09); one whose slides this deck's claim list omits says the full deck
# has them.
DIV_W = 11.9


def divider_slide(sec, numbers):
    sl = new_slide(f"Section {sec['id']}")
    items = []
    for kind, x in sec["items"]:
        if kind == "fig":
            # _by_fig holds every entry of a figure; a deck shows its last (above), and a pack's entries
            # for one figure share the README's question.
            items.append((f"Figure {numbers[x]}.  ", _by_fig[x][-1]["q"]))
        else:
            items.append(("", _CTX[x]["q"]))
    for sub in subsections(PLAN, sec["id"]):
        items.append((f"{sub['id']}.  ", sub["q"]))
    y = 1.35
    _, f = tb(sl, Inches(0.8), Inches(y), Inches(DIV_W), Inches(0.5))
    run(f.paragraphs[0], sec["label"], 18, True, ACC)
    y += 0.55
    q_h = lines_for(sec["q"], DIV_W, 32, bold=True) * 32 * 1.25 / 72
    _, f = tb(sl, Inches(0.8), Inches(y), Inches(DIV_W), Inches(q_h))
    run(f.paragraphs[0], sec["q"], 32, True, INK)
    y += q_h + 0.3
    # A signpost: the section's question answered in a line, from the figures that follow (the
    # user's revision brief of 2026-10-14, "Page 10 and other section dividers").
    if sec.get("answer"):
        a_h = lines_for("In short. " + sec["answer"], DIV_W, 16, bold=True) * 16 * 1.3 / 72
        _, f = tb(sl, Inches(0.8), Inches(y), Inches(DIV_W), Inches(a_h))
        run(f.paragraphs[0], "In short.  ", 16, True, ACC)
        run(f.paragraphs[0], sec["answer"], 16, True, INK)
        y += a_h + 0.3
    if sec.get("ctx"):
        c_h = lines_for(sec["ctx"], DIV_W, 15) * 15 * 1.3 / 72
        _, f = tb(sl, Inches(0.8), Inches(y), Inches(DIV_W), Inches(c_h))
        run(f.paragraphs[0], sec["ctx"], 15, False, INK3, italic=True)
        y += c_h + 0.3
    if items:
        # The list takes one column; one too long for the slide is split into two columns of
        # half the width (the supplement lists ten figures), never set smaller.
        h = 0.35 + sum(lines_for(a + b, DIV_W - 0.3, 14) * 14 * 1.3 / 72 + 0.08 for a, b in items)
        if y + h <= 7.2:
            cols = [(0.8, DIV_W, items)]
        else:
            half, cw_ = -(-len(items) // 2), DIV_W / 2 - 0.15
            cols = [(0.8, cw_, items[:half]), (0.8 + DIV_W / 2 + 0.15, cw_, items[half:])]
            h = 0.35 + max(sum(lines_for(a + b, cw_ - 0.3, 14) * 14 * 1.3 / 72 + 0.08 for a, b in c_)
                           for _, _, c_ in cols)
        for k_, (x_, w_, c_) in enumerate(cols):
            _, f = tb(sl, Inches(x_), Inches(y), Inches(w_), Inches(h))
            run(f.paragraphs[0], "In this section" if k_ == 0 else " ", 13, True, INK)
            for a, b in c_:
                p = f.add_paragraph()
                p.space_before = Pt(6)
                run(p, a, 14, True, ACC)
                run(p, b, 14, False, INK2)
        y += h
    elif sec.get("gap"):
        h = lines_for("Not yet answered.  " + sec["gap"], DIV_W, 14) * 14 * 1.3 / 72
        _, f = tb(sl, Inches(0.8), Inches(y), Inches(DIV_W), Inches(h))
        run(f.paragraphs[0], "Not yet answered.  ", 14, True, WARNC)
        run(f.paragraphs[0], sec["gap"], 14, False, INK2)
        y += h
    elif ALLOW is not None:
        _, f = tb(sl, Inches(0.8), Inches(y), Inches(DIV_W), Inches(0.5))
        run(f.paragraphs[0], "This deck shows no slide for this question: the results that answer it are in the "
            "full deck.", 14, False, INK3)
        y += 0.5
    else:
        raise SystemExit(f"section {sec['id']} shows nothing and names no gap; place a slide in it or give it "
                         "a 'gap' in slides.json's sections (PRE-U09)")
    if y > 7.2:
        overflow(f"section {sec['id']} divider", y - 7.2,
                 f"section {sec['id']}: the divider's text runs off the slide; shorten its q or ctx")
    return sl


_CTX = {c["id"]: c for c in S.get("context") or [] if c.get("id")}
_CTX_NO = {id(c): k for k, c in enumerate(S.get("context") or [], 1)}
FIG_BY_ID = {}
for fig in FIGS:
    FIG_BY_ID.setdefault(fig["spec"]["figure"], []).append(fig)
result_slides, links, process_slides, process_links = [], [], [], []
# ------------------------------------------------------------- guide slide
# Before the first section (PRE-U10): how the slides are laid out, what the deck gives the reader
# for transparency, what an artifact, figure and claim ID denote, and where to find more on each.
# Its text is slides.json's `guide`, in the context slides' question-and-answer form; it states no
# claim.
if not S.get("guide"):
    raise SystemExit("slides.json has no 'guide': every deck opens with a guide slide (PRE-U10)")
# The collaborators deck opens with the biological question and the design instead, and keeps its
# guide at the back (the user's revision brief of 2026-10-14: "Move the long 'how the deck works'
# page to backup"); slides.json's `guide_at_end` says so for that audience.
if not S.get("guide_at_end"):
    context_slide(0, S["guide"], name="Guide")
# The question and the design, before the first section: which arms, which contrast is the main
# one, and what the data measure (the user's revision brief of 2026-10-14, pages 1 to 3).
if S.get("intro"):
    context_slide(0, S["intro"], name="Design")
for sec in PLAN:
    if STORY:
        divider_slide(sec, NUMBERS)
    for kind, x in sec["items"]:
        if kind == "ctx":
            context_slide(_CTX_NO[id(_CTX[x])], _CTX[x])
            continue
        fig, i = FIG_BY_ID[x][-1], NUMBERS[x]
        # Every figure of both decks: its text page, then its figure page. A figure pack draws both
        # for each entry of a figure, one per claim; it has no chain, so it stops there.
        if PACK:
            for fig_ in FIG_BY_ID[x]:
                text_slide(i, fig_)
                figure_page(i, fig_)
            continue
        sl, link, ver_links = text_slide(i, fig)
        figure_page(i, fig)
        if not CHAIN:
            continue
        # The text page carries the result's links, so "← Result" leads back to it.
        result_slides.append(sl)
        links.append(link)
        if fig["verification"]:
            vslides, vbacks = verification_slides(i, fig)
            for r_, v_ in zip(ver_links, vslides):
                link_run_to_slide(r_, v_)
            for b_ in vbacks:
                link_run_to_slide(b_, sl)
        # The evidence table follows the figure and its verification pages, so the text page's
        # "shown in full on the slides after the figure" stays true.
        for k_, (t_, cl_) in enumerate(slide_tables(fig["spec"]), 1):
            table_slide(i, fig, t_, cl_, k_)
        psl, plinks = process_slide(i, fig)
        process_slides.append(psl)
        process_links.append(plinks)

# --------------------------------------------- scientific context, after the figures
# Context entries a section places are drawn inside it, above; the rest follow the sections.
for _i, _c in enumerate(S.get("context") or [], 1):
    if _c.get("id") not in _PLACED_CTX:
        context_slide(_i, _c)

# ------------------------------------------------------------- closing slide
# A figure pack has no closing slide: it draws no conclusion across its figures.
if not PACK:
    sl = new_slide("Closing")
    # The title and the context line are sized from their own length, as on the context slides, so a
    # two-line question does not run into the context line under it (2026-10-14, PRE-M10).
    _t_h = lines_for(S["closing_q"], 12.1, 24, bold=True) * 24 * 1.3 / 72
    _, f = tb(sl, Inches(0.6), Inches(0.35), Inches(12.1), Inches(_t_h))
    run(f.paragraphs[0], S["closing_q"], 24, True, INK)
    _y = 0.35 + _t_h + 0.22
    _c_h = lines_for("Context. " + S["closing_ctx"], 12.1, HEAD_PT) * HEAD_PT * 1.3 / 72
    _, f = tb(sl, Inches(0.6), Inches(_y), Inches(12.1), Inches(_c_h))
    p = f.paragraphs[0]
    run(p, "Context. ", HEAD_PT, True, INK3)
    run(p, S["closing_ctx"], HEAD_PT, False, INK3, italic=True)
    _y = max(1.95, _y + _c_h + 0.3)
    _, f = tb(sl, Inches(0.6), Inches(_y), Inches(12.1), Inches(6.5 - _y))
    first = True
    for q, a in S["closing"]:
        p = f.paragraphs[0] if first else f.add_paragraph()
        first = False
        p.space_after = Pt(8)
        run(p, q + "  ", 12.5, True, INK)
        run(p, a, 12.5, False, INK2)
    _, f = tb(sl, Inches(0.6), Inches(6.6), Inches(12.1), Inches(0.5))
    p = f.paragraphs[0]
    run(p, "Level of claim.  ", 13, True, ACC)
    run(p, S["closing_level"], 13, True, INK)

# ------------------------------------------------------ the audit statement
# A collaborators deck shows no status beside a result. One slide of its own says what the audits
# found for every result the deck states, read from the audit view snapshot this build records and
# from dispositions.yaml; the build stops rather than write it when a stated claim is neither PASS
# nor ACCEPTED (PRE-U17, contract 0.1.55; presentations/build/lib/audit_statement.py).
AUDIT_STATEMENT = []
if not CHAIN and not PACK:
    _fig_of = {}
    for fig_ in FIGS:
        for c_ in fig_["spec"].get("claims") or []:
            _fig_of.setdefault(c_, []).append(NUMBERS[fig_["spec"]["figure"]])
    try:
        AUDIT_STATEMENT = audit_statement(
            DECK_CLAIMS, {r["claim_id"]: r for r in _av_doc.get("claims", [])}, AV_SUBJECTS, DISPOSITIONS,
            S.get("claim_names") or {}, _fig_of, SHORT_NAMES)
    except ValueError as e:
        if not FIT_ONLY:
            raise SystemExit(f"the {SPEC['id']} deck cannot state that its results passed their audits: {e}")
        # --fit still measures the other pages; the real build will stop here.
        print(f"fit, {SPEC['id']} deck: the audit statement was not measured, because the build would stop "
              f"there: {e}")
# A deck's `audit_statement_slide: false` in decks.json leaves this one slide out (PRE-U31). The
# statement above is still worked out, so a failed audit or a claim the view does not hold still
# stops the build, and the companion document is still written.
AUDIT_SLIDE = SPEC.get("audit_statement_slide", True) is not False
if not CHAIN and AUDIT_STATEMENT and AUDIT_SLIDE:
    sl = new_slide("Audits")
    _, f = tb(sl, Inches(0.6), Inches(0.35), Inches(12.1), Inches(0.7))
    run(f.paragraphs[0], "Did the results in this deck pass their audits?", 24, True, INK)
    _ctx = ("Separate audit agents check each step from the source data to every figure, and every result the "
            "project states. This deck shows no audit status beside a result; this slide says what the audits "
            f"found, as the audit record stood when the deck was built ({AV_TAKEN_AT[:10]}). A passed audit "
            "validates the stated analysis: that each number follows from the data as declared. "
            + project_text(DECKS_DOC, "audit_scope_note", f"the {SPEC['id']} deck's audit slide"))
    c_h = lines_for("Context. " + _ctx, 12.1, HEAD_PT) * HEAD_PT * 1.3 / 72
    _, f = tb(sl, Inches(0.6), Inches(1.12), Inches(12.1), Inches(c_h))
    p = f.paragraphs[0]
    run(p, "Context. ", HEAD_PT, True, INK3)
    run(p, _ctx, HEAD_PT, False, INK3, italic=True)
    _top = 1.12 + c_h + 0.3
    _pt = fitted("audit statement slide", [(t_, False) for t_ in AUDIT_STATEMENT], 12.1, 7.2 - _top, CTX_LADDER, 9)
    _, f = tb(sl, Inches(0.6), Inches(_top), Inches(12.1), Inches(7.2 - _top))
    for k_, t_ in enumerate(AUDIT_STATEMENT):
        p = f.paragraphs[0] if k_ == 0 else f.add_paragraph()
        p.space_after = Pt(9)
        run(p, t_, _pt, k_ == 0, INK if k_ == 0 else INK2)

# --------------------------------------------------------- transparency slide
# A figure pack carries what its figures' READMEs say and nothing else, so no slide on how the
# project was produced (PRE-M14: an element the material has no source for is left out).
if not PACK:
    sl = new_slide("How produced")
    _, f = tb(sl, Inches(0.6), Inches(0.35), Inches(12.1), Inches(0.7))
    run(f.paragraphs[0], "How was this analysis produced?", 24, True, INK)
    _, f = tb(sl, Inches(0.6), Inches(1.2), Inches(12.1), Inches(5.6))
    paras = [
        ("AI agents performed the analysis.", f"An analysis agent (Claude, run as Claude Code inside a pinned Apptainer image) wrote and ran every script and wrote the claims and the figures; a separate Presenter agent writes the slides and maintains the build scripts that make the decks from those claims and figures. Both work under a human who set the questions, reviewed each figure and slide, and ruled on wording and level of claim. The analysis agent's rules are in the workspace (CLAUDE.md). The project follows contract {CONTRACT_VERSION}, the shared, versioned rules for every artifact, figure, claim, audit and deck, as recorded in contract.lock.yaml. The analysis agent's prose follows the declared, shared writing skills {' and '.join(WRITING_SKILLS)}, skills collection commit {SKILLS_COMMIT if SKILLS_COMMIT == SKILLS_COMMIT_UNAVAILABLE else SKILLS_COMMIT[:12]}."),
        ("Everything reproduces without the agent.", "Canonical R scripts under workspace/scripts/ regenerate every artifact and figure from the source counts in documented order (scripts/run_chain.sh); each output carries a manifest with the input and output checksums, the declared steps, the seed and the container identity, and a README a reader can follow without the code."),
        ("Independent audit agents check the outputs.", "A transformation-fidelity auditor recomputes each declared step from the inputs, and a figure-fidelity auditor reads each picture against its declared plotting input. Their status for each figure is on its provenance slide; a checksum that has changed since the last audit is marked as awaiting re-audit. A rationale auditor reads each artifact's stated reasons and citations, a reproducibility auditor reruns the chain in a clean clone and compares every output checksum, and a statistics auditor checks each claim's numbers against the artifact it cites; all five statuses are on each figure's provenance slide, and the findings are in workspace/audit/."
         if CHAIN else
         "A transformation-fidelity auditor recomputes each declared step from its inputs, a figure-fidelity auditor reads each picture against the data it plots, a rationale auditor reads each step's stated reasons and citations, a reproducibility auditor reruns the whole chain in a clean copy and compares every output, and a statistics auditor checks each stated result's numbers against the table they come from. The slide before this one says what they found for the results shown here; the full deck gives every figure's status per audit, and the findings are in the project repository."),
        ("Claims are declared once.", "Every finding the deck states is a claim in workspace/claims/claims.yaml, with the artifact that holds its numbers, so that the audits and the review work on the same list of claims the slides do."
         if CHAIN else
         "Every finding this deck states is one the project has declared, with the table that holds its numbers, so the audits, the review and the slides work on the same list of results."),
    ]
    first = True
    for h, t in paras:
        p = f.paragraphs[0] if first else f.add_paragraph()
        first = False
        p.space_after = Pt(10)
        run(p, h + "  ", 13, True, INK)
        run(p, t, 13, False, INK2)

if S.get("guide_at_end"):
    context_slide(0, S["guide"], name="Guide")

if FIT_ONLY:
    print(f"fit, {SPEC['id']} deck: " + "; ".join(f"{w} {pt}pt" for w, pt in FITTED if "figure page" not in w))
    for w, over in FIT_OVER:
        print(f"  DOES NOT FIT: {w}, {over:.2f} in over at the floor")
    print(f"fit, {SPEC['id']} deck: {len(FIT_OVER)} column(s) do not fit; nothing written.")
    raise SystemExit(0)

# What each slot of this deck holds, measured as this build measured it: the budget the agent
# that writes the text works to, since nothing downstream may shorten what it wrote (MQ63). It
# is written here, where every page has been laid out, so a build that stops later still leaves
# the budgets; a --fit run has exited above and writes nothing, as it says.
LIMITS = DECK_DIR / "slot_limits.yaml"
LIMITS.write_text(yaml.safe_dump(slot_limit_table(SLOTS), sort_keys=False, allow_unicode=True))
print(f"wrote {LIMITS}: what each slot of this deck holds, at the floor size")


# The processing chain and the provenance pages are the full deck's alone (PRE-U17).
if CHAIN:
    # ------------------------------------------------------------- step slides
    # One slide per artifact, in chain order. The process slides link here for every step that
    # more than one analysis shares, so a shared transformation is written once.
    sl = new_slide("Processing steps")
    _, f = tb(sl, Inches(0.6), Inches(0.45), Inches(12.1), Inches(1.0))
    run(f.paragraphs[0], "Processing steps", 26, True, INK)
    p = f.add_paragraph()
    run(p, "One slide per artifact of the chain: what was done, why, whether the approach is standard, which analyses use it, "
           "and every step its manifest declares. The process slide of each analysis links here for the steps it shares.", 13, False, INK2)
    steps_index = sl
    index_runs = []
    _idx = []
    for k, a in enumerate(STEP_ORDER, 1):
        _idx.append(para((f"Step {k}.  {P[a]['stage']}  ({a})", 11, True, ACC, lambda r, a=a: index_runs.append((r, a))),
                         (f"   {P[a]['summary']}   Used by figure{'s' if len(USED_BY[a]) > 1 else ''} {', '.join(str(x) for x in USED_BY[a])}.", 10, False, INK2),
                         space_before=5))
    # The index flows into two columns below the heading; the heading slide is the index's first page,
    # and an index longer than two columns continues on as many slides as it needs, never shrunk.
    _cols = pack_columns([para_height_in("".join(r["text"] for r in pa["runs"]), 6.0, 10.4, space_before_pt=5) for pa in _idx],
                         7.25 - 1.85)
    _pages = [_cols[k:k + 2] for k in range(0, len(_cols), 2)]
    for _k, _page in enumerate(_pages, 1):
        if _k > 1:
            sl = new_slide(f"Processing steps part{_k}")
            _, f = tb(sl, Inches(0.6), Inches(0.45), Inches(12.1), Inches(0.8))
            run(f.paragraphs[0], f"Processing steps (continued, {_k} of {len(_pages)})", 22, True, INK)
        for x, col in zip((0.6, 6.85), _page):
            _, f = tb(sl, Inches(x), Inches(1.85), Inches(6.0), Inches(7.25 - 1.85))
            for j, idx in enumerate(col):
                p = f.paragraphs[0] if j == 0 else f.add_paragraph()
                if j:
                    p.space_before = Pt(5)
                for r in _idx[idx]["runs"]:
                    rr = run(p, r["text"], r["pt"], r.get("bold", False), r.get("colour", INK2))
                    if r.get("then"):
                        r["then"](rr)

    def step_slide(k, a):
        """One artifact of the chain, on as many slides as its text needs: what was done, why,
        whether the approach is standard, which analyses use it, what it reads, and every step its
        manifest declares, each whole. Returns the first slide and every page's back link."""
        e, (d, m) = P[a], ART[a]
        backs = []

        def header(sl, j, n):
            _, f = tb(sl, Inches(0.5), Inches(0.28), Inches(11.0), Inches(0.75))
            p = f.paragraphs[0]
            run(p, f"Step {k}.  ", 16, True, ACC)
            run(p, f"{e['stage']}  ", 16, True, INK)
            run(p, f"{a}: {m['name']}" + (f"  (continued, {j} of {n})" if n > 1 and j > 1 else ""), 11, False, INK3)
            _, f = tb(sl, Inches(11.6), Inches(0.3), Inches(1.4), Inches(0.4))
            p = f.paragraphs[0]
            p.alignment = 3
            backs.append(run(p, "← Steps", 10, True, ACC))

        PT = 10
        ps = [para(("What was done.", PT, True, INK), keep=True)]
        ps += [para(("•  " + w, PT)) for w in e["what"]]
        ps.append(para(("Why.  ", PT, True, INK), (e["why"], PT), space_before=7))
        al = approach_lines(a)
        ps.append(para(("Standard approach?  ", PT, True, INK), (al[0] + ("  " if len(al) > 1 else ""), PT, True, INK2),
                       *([(al[1], PT)] if len(al) > 1 else []), space_before=7))
        used = [("Used by.  ", PT, True, INK)]
        for n_, i_ in enumerate(USED_BY[a]):
            used.append((f"figure {i_}" + (", " if n_ < len(USED_BY[a]) - 1 else ""), PT, False, ACC,
                         lambda r, i_=i_: link_run_to_slide(r, process_slides[i_ - 1])))
        ps.append(para(*used, space_before=7))
        inputs = [x["artifact_id"] for x in m.get("inputs", []) if x.get("artifact_id")]
        reads = [("Reads.  ", PT, True, INK)]
        if inputs:
            for n_, b in enumerate(inputs):
                reads.append((f"step {STEP_NO[b]} ({b})" + (", " if n_ < len(inputs) - 1 else ""), PT, False, ACC,
                              lambda r, b=b: PENDING.append((r, b))))
        else:
            reads.append(("the source data (workspace/data).", PT))
        ps.append(para(*reads, space_before=7))
        ps.append(para(("Record.  ", PT, True, INK),
                       (f"{d.name}/README.md and manifest.yaml; script {m['generated_by']['script'].split('/')[-1]}; "
                        f"output {m['output']['sha256'][:12]}.", PT - 1, False, INK3), space_before=7))
        steps = m["operation"].get("steps", []) or []
        ps.append(para((f"Every declared step ({len(steps)}, from the manifest).", PT, True, INK), space_before=10, keep=True))
        for st in steps:
            ps.append(para((f"[{st['kind']}] ", 9.5, True, INK3), (flat_text(st["description"]), 9.5), space_before=3))
        slides = flow_pages(lambda j, n: f"Step {k} {a}" if j == 1 else f"Step {k} part{j} {a}", header, ps,
                            1.1, 7.25, (0.5, 6.85), 6.0)
        return slides[0], backs


    step_slides = {}
    for k, a in enumerate(STEP_ORDER, 1):
        sl, backs = step_slide(k, a)
        step_slides[a] = sl
        for back in backs:
            link_run_to_slide(back, steps_index)
    for r, a in index_runs:
        link_run_to_slide(r, step_slides[a])
    for r, a in PENDING:
        link_run_to_slide(r, step_slides[a])

    # ----------------------------------------------------------- appendix slides
    sl = new_slide("Appendix")
    _, f = tb(sl, Inches(0.8), Inches(3.0), Inches(11.8), Inches(1.2))
    run(f.paragraphs[0], "Appendix: provenance of each figure", 28, True, INK)
    p = f.add_paragraph()
    run(p, "One page per figure, continued on a second slide where the text needs it: source artifacts and checksums, "
           "the processing chain, audit status, why, methods, figure-local operations, input characterization and "
           "reproduction. Each page links back to its result slide.", 13, False, INK2)


    AV_OVERALL = {r["claim_id"]: r.get("overall", "-") for r in _av_doc.get("claims", [])}
    AV_CLAIM_ROWS = {r["claim_id"]: r for r in _av_doc.get("claims", [])}


    def unaudited_note(cid):
        """What audit_view.py's overall status for a claim does not cover. Its roll-up takes the
        audits that have run, so a claim whose new evidence has no audit yet can read PASS on the
        strength of older evidence alone; the slide says which evidence and which audit have none
        (PRE-Q04, PRE-W04: both are shown, neither is chosen)."""
        row = AV_CLAIM_ROWS.get(cid) or {}
        if row.get("overall") in (None, "-", "not audited"):
            return ""
        bare = [e for e in row.get("evidence") or []
                if not any(v for v in (AV_SUBJECTS.get(e) or {}).values())]
        parts = []
        if bare:
            parts.append(f"no audit has run yet on {', '.join(bare)}")
        if not (AV_CLAIMS.get(cid) or {}).get("statistics"):
            parts.append("no statistics audit of the claim yet")
        return "; ".join(parts) + (", so this status rests on the other evidence alone" if parts else "")


    def provenance_slide(i, fig):
        """The figure's provenance page (presentation-citations PCI-R02), on as many slides as its
        text needs, every field whole: source, processing chain, audit status, why, methods,
        figure-specific operations, input characterization and reproduction. Returns the first
        slide, every page's back link and the audit rows."""
        s, m, d = fig["spec"], fig["man"], fig["dir"]
        fid = s["figure"]
        backs = []

        def header(sl, k, n):
            _, f = tb(sl, Inches(0.5), Inches(0.28), Inches(11.0), Inches(0.9))
            p = f.paragraphs[0]
            run(p, f"Provenance of figure {i}.  ", 16, True, ACC)
            run(p, f"{fid}: {m['name']}", 16, True, INK)
            if n > 1:
                run(p, f"   page {k} of {n}", 11, False, INK3)
            _, f = tb(sl, Inches(11.6), Inches(0.3), Inches(1.4), Inches(0.4))
            p = f.paragraphs[0]
            p.alignment = 3
            backs.append(run(p, "← Result", 10, True, ACC))

        PT = 10
        ps = []
        # The figure's labels matched to its record (PRE-U18): this deck's number, the collaborators
        # deck's where that deck shows it, the figure ID and the script file that drew it.
        xr = cross_ref(fid)
        ps.append(para(("Figure.  ", PT, True, INK),
                       (f"Figure {i} of this deck" + (f" ({xr})" if xr else "") + f" is {fid}, drawn by "
                        f"{m['generated_by']['script'].split('/')[-1]}.", PT)))
        srcs = [f"{src['artifact_id']} {Path(src['path']).name} ({src['sha256'][:12]})" for src in m["sources"]]
        ps.append(para(("Source.  ", PT, True, INK),
                       ("; ".join(srcs) + f". Figure {Path(fig['png']).name} ({fig['sha'][:12]}). "
                        + flat_text(m.get("population", {}).get("description", "")), PT), space_before=6))
        chain = chain_for(m)
        ps.append(para(("Processing chain.  ", PT, True, INK), ("source counts → " + " → ".join(chain) + f" → {fid}", PT),
                       space_before=6))
        ps.append(para(("   ".join(f"{a}: {flat_text(ART[a][1]['name'])}." for a in chain), PT - 0.5, False, INK3)))

        terminal = [a for a in chain if a in {s_["artifact_id"] for s_ in m["sources"]}]
        rows = []
        for a in terminal:
            st, note = audit_status("transforms", a, ART[a][1]["output"]["sha256"])
            rows.append((f"Transformation ({a})", st, note))
        st, note = audit_status("transforms", fid, fig["sha"])
        rows.append((f"Transformation ({fid} data)", st, note))
        st, note = audit_status("figures", fid, fig["sha"])
        rows.append((f"Figure ({fid})", st, note))
        for a in terminal:
            st, note = audit_status("rationale", a, ART[a][1]["output"]["sha256"])
            rows.append((f"Rationale ({a})", st, note))
        st, note = audit_status("rationale", fid, fig["sha"])
        rows.append((f"Rationale ({fid})", st, note))
        for a in terminal:
            st, note = audit_status("reproducibility", a, ART[a][1]["output"]["sha256"])
            rows.append((f"Reproducibility ({a})", st, note))
        st, note = audit_status("reproducibility", fid, fig["sha"])
        rows.append((f"Reproducibility ({fid})", st, note))
        cited = sorted(deck_claims_citing(fid))
        if not cited:
            rows.append(("Statistics", "no claim", "no claim this deck states cites this figure"))
        for cid in cited:
            st, note = audit_status("statistics", cid, fig["sha"], evidence_id=fid)
            rows.append((f"Statistics ({cid})", st, note))
        # Each claim the slide states, with the status audit_view.py rolls up over every audit of
        # its evidence (PRE-Q04: a claim shown with a WARN is shown with that status).
        for cid in s.get("claims") or []:
            rows.append((f"Claim {cid}, all audits of its evidence", AV_OVERALL.get(cid, "-"), unaudited_note(cid)))
        # A slide entry's `audit_notes` adds a sentence to a row, keyed by the row's label: what a
        # finding waits on, for example. The status stays as the audit gives it (PRE-Q04). A key that
        # names no row stops the build, so a note never silently falls off its page.
        notes = s.get("audit_notes") or {}
        stray = sorted(set(notes) - {lab for lab, _, _ in rows})
        if stray:
            raise SystemExit(f"slide {fid}: audit_notes names no audit row on its provenance page: {', '.join(stray)}")
        rows = [(lab, st, "; ".join(x for x in (note, flat_text(notes.get(lab))) if x)) for lab, st, note in rows]
        ps.append(para(("Audit status.", PT, True, INK), space_before=6, keep=True))
        for n_, (lab, st, note) in enumerate(rows):
            ps.append(para((f"{lab}: ", PT, False, INK2), (st, PT, True, status_colour(st)),
                           *([(f"  {note}", PT - 1, False, INK3)] if note else []), keep=n_ < len(rows) - 1))

        for a in terminal:
            ps.append(para((f"Why ({a}).  ", PT, True, INK), (flat_text(ART[a][1]["operation"].get("rationale", "")), PT),
                           space_before=6))
        for a in terminal:
            op = ART[a][1]["operation"]
            cit = "; ".join(flat_text(c.get("citation", "")) for c in op.get("citations", []) or [])
            ps.append(para((f"Methods ({a}).  ", PT, True, INK),
                           (f"method status {op.get('method_status', '')}" + (f"; {cit}" if cit else "") + ".", PT),
                           space_before=6))
        ops = [(e.get("kind", kind), flat_text(e["description"]))
               for kind, lst in (("filter", m.get("filters", [])), ("transform", m.get("transforms", []))) for e in lst]
        ps.append(para(("Figure-specific operations." + ("" if ops else "  "), PT, True, INK),
                       *([] if ops else [("No figure-local filter or transform; the figure plots the artifact's values "
                                          "unchanged.", PT)]), space_before=6, keep=bool(ops)))
        for k_, desc in ops:
            ps.append(para((f"[{k_}] ", PT, True, INK3), (desc, PT), space_before=2))
        ch = m.get("characterization", {}) or {}
        ps.append(para(("Input characterization.  ", PT, True, INK),
                       (", ".join(f"{fid}/{v}" for v in ch.values()) + "; upstream: " +
                        ", ".join(f"{a}/{v}" for a in terminal for v in (ART[a][1].get("characterization", {}) or {}).values()),
                        PT), space_before=6))
        ps.append(para(("Reproduction.  ", PT, True, INK),
                       (f"{m['generated_by'].get('invocation', '')}; image {(m['generated_by'].get('image') or {}).get('name', '?')} "
                        f"{(m['generated_by'].get('image') or {}).get('version', '')}; made under contract v{m['contract_version']}; "
                        f"full record in {d.name}/README.md.", PT), space_before=6))
        # A figure's name can wrap the title onto a second line; the columns then start lower.
        top_in = 0.95 if lines_for(f"Provenance of figure {i}.  {fid}: {m['name']}   page 1 of 2", 11.0, 16, bold=True) == 1 else 1.3
        slides = flow_pages(lambda k, n: f"Provenance {i} {fid}" if k == 1 else f"Provenance {i} part{k} {fid}", header, ps,
                            top_in, 7.25, (0.5, 6.9), 6.05)
        return slides[0], backs, rows


    prov_slides, audit_rows = [], {}
    for i, fig in enumerate(FIGS, 1):
        sl, backs, rows = provenance_slide(i, fig)
        prov_slides.append(sl)
        audit_rows[fig["spec"]["figure"]] = rows
        for back in backs:
            link_run_to_slide(back, result_slides[i - 1])
        link_run_to_slide(links[i - 1], sl)
        for plink in process_links[i - 1]:
            link_run_to_slide(plink, sl)

_WROTE_OUTPUT = True
prs.save(str(OUT))

# ------------------------------------------------------------- link checks
# The .pptx is reopened as a package and every slide jump is followed through the slide's
# .rels to the slide it lands on; that slide must be the one the link's text names. Then the
# PDF is exported and every jump must be a /Link annotation with a GoTo destination on the
# page of that slide. The checks read the saved files, not the builder's objects.
NS = {"a": "http://schemas.openxmlformats.org/drawingml/2006/main",
      "p": "http://schemas.openxmlformats.org/presentationml/2006/main",
      "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
      "rel": "http://schemas.openxmlformats.org/package/2006/relationships"}
JUMP = "ppaction://hlinksldjump"


def slide_order(z):
    """Slide part names in presentation order, from p:sldIdLst and presentation.xml.rels."""
    pres = etree.fromstring(z.read("ppt/presentation.xml"))
    rels = etree.fromstring(z.read("ppt/_rels/presentation.xml.rels"))
    target = {r.get("Id"): r.get("Target") for r in rels.findall("rel:Relationship", NS)}
    return ["ppt/" + target[e.get(f"{{{NS['r']}}}id")] for e in pres.findall("p:sldIdLst/p:sldId", NS)]


def names_target(text, source_name, target_name):
    """Does the target slide's name match what the link's text names? None, or the reason not."""
    tok = target_name.split()
    src = source_name.split()
    ids = re.findall(r"\bA\d{2}[a-z]?\b", text)
    if text.strip() == "Provenance →":
        return None if tok[0] == "Provenance" and src[-1] in tok else f"names the appendix slide of {src[-1]}"
    if text.strip() == "← Result":
        return None if tok[:3] == ["Analysis", src[1], "text"] and src[-1] in tok else f"names the text page of {src[-1]}"
    if CHECKS_LINK.search(text):
        ok = tok[:4] == ["Analysis", src[1], "verification", "1"] and tok[-1] == src[-1]
        return None if ok else f"names the first page of the independent checks of {src[-1]}"
    if text.strip() == "← Steps":
        return None if target_name == "Processing steps" else "names the Processing steps slide"
    m = re.search(r"\bfigure (\d+)\b", text)
    if m:
        return None if tok[:3] == ["Analysis", m.group(1), "process"] else f"names the process slide of figure {m.group(1)}"
    m = re.search(r"\b[Ss]tep (\d+)\b", text)
    if m:
        ok = tok[:2] == ["Step", m.group(1)] and all(a in tok for a in ids)
        return None if ok else f"names step {m.group(1)} {' '.join(ids)}"
    return f"link text {text!r} names no slide"


def check_pptx_links(path):
    """Every hlinksldjump resolves through its .rels to the slide its text names, and every
    jump the builder made is in the file. Returns [(source index, target index, text)]."""
    z = zipfile.ZipFile(path)
    order = slide_order(z)
    index = {n: i for i, n in enumerate(order, 1)}
    name_of = {n: etree.fromstring(z.read(n)).find("p:cSld", NS).get("name") or "" for n in order}
    if len(set(name_of.values())) != len(order) or "" in name_of.values():
        raise SystemExit("every slide needs a unique name for the PDF links to resolve")
    found, problems, raw = [], [], 0
    for n in order:
        x = etree.fromstring(z.read(n))
        rels = etree.fromstring(z.read(n.replace("slides/", "slides/_rels/") + ".rels"))
        rel = {r.get("Id"): r for r in rels.findall("rel:Relationship", NS)}
        seen = set()
        for hl in x.iter(f"{{{NS['a']}}}hlinkClick"):
            if hl.get("action") != JUMP:
                continue
            raw += 1
            rid = hl.get(f"{{{NS['r']}}}id")
            parent = hl.getparent()
            if parent.tag == f"{{{NS['a']}}}rPr":
                # the link's text is every run of this text body that shares the relationship,
                # so a table cell whose two paragraphs are one link reads "Raw counts A02 · step 1 →"
                body = parent.getparent().getparent().getparent()  # rPr < r < p < txBody
                key = (id(body), rid)
                if key in seen:
                    continue
                seen.add(key)
                text = " ".join(t.text or "" for r_ in body.iter(f"{{{NS['a']}}}r")
                                for t in r_.findall("a:t", NS)
                                if r_.find("a:rPr/a:hlinkClick", NS) is not None
                                and r_.find("a:rPr/a:hlinkClick", NS).get(f"{{{NS['r']}}}id") == rid)
                where = "run"
            else:  # p:cNvPr, a shape-level link
                sp = parent.getparent().getparent()
                text = " ".join(t.text or "" for t in sp.iter(f"{{{NS['a']}}}t"))
                where = "shape"
            r = rel.get(rid)
            if r is None or not r.get("Type", "").endswith("/slide"):
                problems.append(f"{name_of[n]}: {where} link {text!r} has no slide relationship {rid}")
                continue
            tgt = r.get("Target")
            if not re.fullmatch(r"slide\d+\.xml", tgt) or r.get("TargetMode") == "External":
                problems.append(f"{name_of[n]}: {where} link {text!r} targets {tgt!r}, not a slide file name relative to ppt/slides/")
                continue
            tn = "ppt/slides/" + tgt
            why = names_target(text, name_of[n], name_of[tn])
            if why:
                problems.append(f"{name_of[n]}: link {text!r} lands on {name_of[tn]!r} but {why}")
                continue
            found.append((index[n], index[tn], text))
    made = {(str(p_.partname), tgt_) for p_, _, tgt_ in MADE}
    got = {("/" + order[i - 1], name_of[order[j - 1]]) for i, j, _ in found}
    missing = sorted(made - got)
    if missing:
        problems.append(f"{len(missing)} jump(s) the builder made are not in the file: {missing[:3]}")
    if problems:
        raise SystemExit("link check on the .pptx failed:\n  " + "\n  ".join(problems))
    return found, raw


def export_pdf(pptx, pdf):
    """LibreOffice, headless, into a temporary directory and with its own profile directory, so
    a second LibreOffice elsewhere cannot make the conversion a silent no-op; then copied over."""
    with tempfile.TemporaryDirectory(prefix="deck_pdf_") as tmp:
        cmd = ["soffice", f"-env:UserInstallation=file://{tmp}/profile", "--headless",
               "--convert-to", "pdf", "--outdir", tmp, str(pptx)]
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=900)
        made = Path(tmp) / (pptx.stem + ".pdf")
        if res.returncode != 0 or not made.exists():
            raise SystemExit(f"PDF export failed ({res.returncode}):\n{res.stdout}\n{res.stderr}")
        shutil.copyfile(made, pdf)


def pdf_links(pdf):
    """[(page, kind, target page or None, raw target)] for every /Link annotation, via qpdf --json."""
    j = json.loads(subprocess.check_output(["qpdf", "--json", str(pdf)]))
    objs, pages = j["objects"], j["pages"]
    pageof = {pg["object"]: i for i, pg in enumerate(pages, 1)}

    def deref(v):
        return objs[v] if isinstance(v, str) and v in objs else v

    def dest_page(d):
        d = deref(d)
        if isinstance(d, str):  # a named destination
            dests = deref(deref(j["trailer"]["/Root"]).get("/Dests", {}))
            d = deref(dests.get(d, None)) if isinstance(dests, dict) else None
            if isinstance(d, dict):
                d = deref(d.get("/D"))
        return pageof.get(d[0]) if isinstance(d, list) and d else None

    out = []
    for i, pg in enumerate(pages, 1):
        for a in deref(deref(objs[pg["object"]]).get("/Annots", [])) or []:
            v = deref(a)
            if not isinstance(v, dict) or v.get("/Subtype") != "/Link":
                continue
            if "/Dest" in v:
                out.append((i, "Dest", dest_page(v["/Dest"]), v["/Dest"]))
            elif "/A" in v:
                act = deref(v["/A"])
                if act.get("/S") == "/GoTo":
                    out.append((i, "GoTo", dest_page(act.get("/D")), act.get("/D")))
                else:
                    out.append((i, act.get("/S", "?"), None, act.get("/URI")))
            else:
                out.append((i, "none", None, None))
    return out, len(pages)


def check_pdf_links(pdf, pptx_links, n_slides):
    """Every (source, target) slide pair of the .pptx is a GoTo link annotation on that page of
    the PDF, and no PDF link is anything else. Returns the PDF's link list."""
    L, n_pages = pdf_links(pdf)
    problems = []
    if n_pages != n_slides:
        problems.append(f"PDF has {n_pages} pages for {n_slides} slides")
    bad = [l for l in L if l[1] not in ("Dest", "GoTo") or l[2] is None]
    if bad:
        problems.append(f"{len(bad)} PDF link(s) are not GoTo destinations on a page: {bad[:3]}")
    pairs_pptx = {(i, j) for i, j, _ in pptx_links}
    pairs_pdf = {(i, j) for i, _, j, _ in L if j is not None}
    lost = sorted(pairs_pptx - pairs_pdf)
    if lost:
        problems.append(f"{len(lost)} slide jump(s) of the .pptx have no GoTo link on their page in the PDF: {lost[:5]}")
    extra = sorted(pairs_pdf - pairs_pptx)
    if extra:
        problems.append(f"{len(extra)} PDF link(s) jump where no .pptx link does: {extra[:5]}")
    if problems:
        raise SystemExit("link check on the PDF failed:\n  " + "\n  ".join(problems))
    return L


def link_kind(t):
    t = t.strip()
    if t in ("Provenance →", "← Result", "← Steps"):
        return t
    if CHECKS_LINK.search(t):
        return "independent checks"
    if t.startswith("figure"):
        return "used by"
    if t.startswith("step"):
        return "reads"
    return "step index" if t.startswith("Step") else "stage row"


# A deck whose audience is shown no independent check is read back slide by slide, so a mention
# that slide text, a guide override or a later change lets through stops the build (PRE-U11).
if not SHOW_CHECKS:
    _mentions = [f"slide {k} ({_s.name}): {t[:120]!r}" for k, _s in enumerate(Presentation(OUT).slides, 1)
                 for t in check_mentions([sh.text_frame.text for sh in _s.shapes if sh.has_text_frame])]
    if _mentions:
        raise SystemExit(f"the {SPEC['id']} deck shows no independent check (PRE-U11), but its slides mention "
                         "them:\n  " + "\n  ".join(_mentions))
# A collaborators deck carries no trace of the chain (PRE-U17, PRE-U16): its slides are read back,
# and an artifact, figure or claim ID in any text, an audit status anywhere but the audit slide,
# a process, step or provenance slide, or more than ten figure slides stops the build
# (presentations/build/lib/audience.py).
if not CHAIN:
    # A pack's figure shown with its claim names that claim and its audit status; nothing else may.
    _problems = chain_traces([(_s.name, [sh.text_frame.text for sh in _s.shapes if sh.has_text_frame])
                              for _s in Presentation(OUT).slides], audit_slide="Audits",
                             allow_ids={c_ for fig_ in FIGS for c_ in (fig_["spec"].get("claims") or [])} if PACK else (),
                             status_ok=PACK_CLAIMS)
    _nfig = figure_count([_s.name for _s in prs.slides])
    if _nfig > MAX_FIGURE_SLIDES:
        _problems.append(f"{_nfig} figures, more than the {MAX_FIGURE_SLIDES} PRE-U16 allows")
    if _problems:
        raise SystemExit(f"the {SPEC['id']} deck carries no chain, no ID and no status beside a result "
                         "(PRE-U17), but:\n  " + "\n  ".join(_problems))
pptx_links, n_hlink = check_pptx_links(OUT)
export_pdf(OUT, PDF)
pdf_link_list = check_pdf_links(PDF, pptx_links, len(prs.slides))
kinds = Counter(link_kind(t) for _, _, t in pptx_links)
LINK_SUMMARY = (f"{n_hlink} slide-jump hyperlinks in the .pptx, every one resolved through its .rels to the slide its "
                f"text names, making {len(pptx_links)} distinct jumps ({', '.join(f'{v} {k}' for k, v in sorted(kinds.items()))}); "
                f"{len(pdf_link_list)} link annotations in the PDF, all GoTo destinations, covering every jump.")
print(LINK_SUMMARY)

# -------------------------------------------------------------- deck.yaml
# The deck's declaration (contract/presentation_provenance.md, "Decks and audiences"): the
# audience, every claim it states, every figure it shows, the script that built it.
AV_SNAPSHOT = DECK_DIR / "audit_view_snapshot.yaml"
# A figure pack's records list each figure once, however many entries show it.
PACK_FIGS = [entries[0] for entries in FIG_BY_ID.values()]
REPEATED = [f for f, entries in FIG_BY_ID.items() if len(entries) > 1]
if PACK:
    # A figure pack reads no audit status, so it records no snapshot; its text is each figure's README,
    # recorded by checksum beside the manifest, so the pack is current while both are unchanged.
    _deck_yaml = {"audience": AUDIENCE,
                  "claims": [c_ for fig_ in FIGS for c_ in (fig_["spec"].get("claims") or [])],
                  "figures": [fig["spec"]["figure"] for fig in PACK_FIGS],
                  "slide_text": os.path.relpath(SRC_DIR / "slides.json", DECK_DIR),
                  "built_by": "presentations/build/build_deck.py",
                  "inputs": {"figures": [{"id": fig["spec"]["figure"],
                                          "sha256": sha256(fig["dir"] / "manifest.yaml"),
                                          "readme_sha256": README_SHA[fig["spec"]["figure"]]} for fig in PACK_FIGS],
                             "slide_text": {"path": os.path.relpath(SRC_DIR / "slides.json", DECK_DIR),
                                            "sha256": SLIDES_SHA256}}}
    if PACK_CLAIMS:
        # The claims and their audit statuses are inputs too, recorded as a deck records them.
        AV_SNAPSHOT.write_text(AV_SNAPSHOT_TEXT)
        _deck_yaml["inputs"]["audit_view_snapshot"] = {"path": AV_SNAPSHOT.name, "taken_at": AV_TAKEN_AT,
                                                       "sha256": hashlib.sha256(AV_SNAPSHOT.read_bytes()).hexdigest()}
        _deck_yaml["inputs"]["claims_file"] = {"path": os.path.relpath(WS / "claims" / "claims.yaml", DECK_DIR),
                                               "sha256": CLAIMS_SHA256}
    DECK_YAML.write_text("# Written by presentations/build/build_deck.py at each build; do not edit by hand.\n"
                         + yaml.safe_dump(_deck_yaml, sort_keys=False, default_flow_style=None))
else:
    AV_SNAPSHOT.write_text(AV_SNAPSHOT_TEXT)
    _deck_yaml = {"audience": AUDIENCE,
                  **({} if CHAIN or AUDIT_SLIDE else {"audit_statement_slide": False}),
                  "claims": DECK_CLAIMS,
                  "figures": [fig["spec"]["figure"] for fig in FIGS],
                  # The file the deck's text comes from, relative to the deck directory; a subset deck is
                  # built from the full deck's slides.json, so both name it (presentation_provenance.md).
                  "slide_text": os.path.relpath(SRC_DIR / "slides.json", DECK_DIR),
                  "built_by": "presentations/build/build_deck.py",
                  # What the build read, each by checksum (contract 0.1.54, "When a deck is current"): the
                  # deck is current while these and the statuses in the snapshot are unchanged. A figure's
                  # checksum is that of its own manifest.yaml (the Meta-Agent's reading, 2026-10-09).
                  "inputs": {"audit_view_snapshot": {
                      "path": AV_SNAPSHOT.name, "taken_at": AV_TAKEN_AT,
                      "sha256": hashlib.sha256(AV_SNAPSHOT.read_bytes()).hexdigest()},
                      "claims_file": {"path": os.path.relpath(WS / "claims" / "claims.yaml", DECK_DIR),
                                      "sha256": CLAIMS_SHA256},
                      "figures": [{"id": fig["spec"]["figure"],
                                   "sha256": sha256(fig["dir"] / "manifest.yaml")} for fig in FIGS],
                      "slide_text": {"path": os.path.relpath(SRC_DIR / "slides.json", DECK_DIR),
                                     "sha256": SLIDES_SHA256}}}
    if SPEC.get("reworded"):
        _deck_yaml["reworded"] = SPEC["reworded"]
    # Every figure whose manifest legend this deck shows shortened (decks.json `legends_shortened` says
    # why; slides.json's `legend_cut` holds what was deleted), recorded as a reworded slide is (D-207).
    if SHORTENED:
        _deck_yaml["legends_shortened"] = SHORTENED
    if DECLARED_OMITTED:
        _deck_yaml["omitted"] = DECLARED_OMITTED
    DECK_YAML.write_text(
        "# Written by presentations/build/build_deck.py at each build; do not edit by hand.\n"
        + yaml.safe_dump(_deck_yaml, sort_keys=False, default_flow_style=None))

if hashlib.sha256((SRC_DIR / "slides.json").read_bytes()).hexdigest() != SLIDES_SHA256:
    print(f"warning, {SPEC['id']} deck: slides.json changed while the deck was built; the deck and deck.yaml "
          f"record the text as first read ({SLIDES_SHA256[:12]}). Rebuild to draw the current text.")

# ----------------------------------------------------------------- README
if PACK:
    # A figure pack's README says what the pack is, where each page's words come from, and what the
    # slide format asks for that the figures' READMEs do not give (PRE-M14).
    _edited = [fig["spec"]["figure"] for fig in PACK_FIGS if any((S_EDITS.get(fig["spec"]["figure"]) or {}).values())]
    lines = [
        f"# {S['guide']['q']}",
        "",
        f"`{PDF.name}` is the file to send; `{OUT.name}` is the same pack. A Scientific Presenter session builds and",
        f"rebuilds both, by running `python3 presentations/build/build_deck.py {SPEC['id']}`, the project's thin script",
        "for the presenter's presentation library at `/workspace/lib/presentation/`, which exists only in a presenter",
        "session. To have the pack rebuilt, ask for a presenter session. The library is the code that builds every",
        "deck, and it builds this pack in the slide format of the decks: an opening page,",
        "then for each figure a text page (the question as the title; the legend on the left; on the right the",
        "answer, the context and caveats and the methods) and a figure page (the question and the figure, PRE-U21).",
        "",
        f"Audience `{AUDIENCE}` ({SPEC.get('audience_note', 'a set of figures for a reader outside the project')}).",
        "The opening page is `slides.json`'s `guide`. Every word of a figure's pages is read at build time from that",
        "figure's `README.md` under `figures/` (`lib/figure_readme.py` in the library): the question and answer, the",
        "legend, the context and caveats, and the figure-specific filters and transforms as the methods. Nothing is",
        "computed and no number is typed. `slides.json`'s `edits` take an artifact, figure or claim ID out of the",
        "README's words (an edit adds no number the README did not give there, and names a figure by its number in",
        "this pack), and the build reads every slide back and stops on any ID or",
        "audit status that is left. " + (f"Figures with edits: {', '.join(_edited)}." if _edited else "No figure needed an edit."),
        "",
    ] + ([
        "Each figure's text page also carries the claim `slides.json` names for it, read from `claims/claims.yaml` at",
        "build time (`lib/pack_claim.py`): its statement unchanged, its interpretation and its conditions, with its ID,",
        "its status in the claims file and its overall audit status from the audit view snapshot `pack.yaml` records.",
        "The claim's evidence must name the figure. Shown: "
        + ", ".join(f"{fig['spec']['figure']} with {', '.join(fig['spec']['claims'])}" for fig in FIGS
                    if fig["spec"].get("claims")) + "."
        + (f" A figure that supports more than one claim is shown once for each, under its one number: "
           f"{', '.join(REPEATED)}." if REPEATED else ""),
        "",
    ] if PACK_CLAIMS else []) + ([
        "Figures whose README gives no legend, so the legend column quotes the README's description of the figure",
        "under a label that says so: " + ", ".join(fig["spec"]["figure"] for fig in PACK_FIGS if fig["spec"].get("legend_label"))
        + ".",
        "",
    ] if any(fig["spec"].get("legend_label") for fig in FIGS) else []) + [
        "What the slide format has and this pack leaves out, because no README gives it: a panel-by-panel entry, the",
        "reason the question was asked, a main caveat, "
        + ("" if PACK_CLAIMS else "a stated claim beside a result, an audit status, ")
        + "and the processing chain and provenance pages. "
        + (f"Figures whose README has no figure-specific methods section, so their page has no Methods block: "
           f"{', '.join(fig['spec']['figure'] for fig in PACK_FIGS if not fig['spec'].get('methods'))}."
           if any(not fig["spec"].get("methods") for fig in FIGS) else ""),
        "",
        "`pack.yaml` records each figure's `manifest.yaml` and `README.md` by checksum; the pack is current while",
        "both are unchanged. It is not named `deck.yaml` because the contract's decks are `full` and `collaborators`",
        "and the claims validator reads every `deck.yaml` as one of them.",
        "",
        "Figures, in the pack's own numbering (PRE-U18):",
        "",
    ] + [f"- Figure {NUMBERS[fig['spec']['figure']]}: {fig['spec']['q']} (`{fig['spec']['figure']}`, picture "
         f"`{fig['png'].name}` `{fig['sha'][:12]}`)" for fig in PACK_FIGS] + [""]
elif not CHAIN:
    # The collaborators deck's README says what the deck is and what it leaves out; the chain, the
    # per-claim statuses and the checks are the full deck's (PRE-U17).
    lines = [
        "# Figure deck for collaborators",
        "",
        f"`{OUT.name}` is built by `python3 presentations/build/build_deck.py {SPEC['id']}` (with no argument the script",
        f"builds every deck and the agent review bundle) from the figures under `figures/` and the slide text in",
        f"`{os.path.relpath(SRC_DIR / 'slides.json', DECK_DIR)}`, which every deck shares; each figure slide takes the entry's",
        "`audiences.collaborators` wording. Each figure's checksum is verified against its manifest before the build.",
        "",
        f"`deck.yaml` declares the deck: audience `{AUDIENCE}` ({SPEC['audience_note']}), the {len(FIGS)} figures the",
        f"user chose for it (`decks.json` `figures`), and the {len(DECK_CLAIMS)} claims it states ({', '.join(DECK_CLAIMS)}).",
        f"The stated claims it leaves out are {', '.join(OMITTED)}; `decks.json`'s `omitted` gives the reason for each.",
        "",
        "It carries the figures, the method behind each panel and what was found, each figure on a text page (legend;",
        "answer, one entry per panel, limitations, main caveat, methods) and a figure page holding the question and the",
        "figure alone (PRE-U21), and none of",
        "the processing chain: no process slide, no Processing steps section, no provenance page, no artifact, figure",
        "or claim ID in its text and no audit status beside a result (PRE-U17, contract 0.1.55). "
        + ("One slide states what" if AUDIT_SLIDE else
           "`decks.json` sets `audit_statement_slide: false` for this deck, so no slide states what"),
        "the audits found, read at build time from `audit_view_snapshot.yaml` and `dispositions.yaml`; the build stops",
        "when a stated claim has failed an audit or has no row in the audit view. "
        + ("It reads, as built:" if AUDIT_SLIDE else "What the slide would have said, as built:"),
        "",
    ] + [f"> {t}" + ("  " if k < len(AUDIT_STATEMENT) - 1 else "") for k, t in enumerate(AUDIT_STATEMENT)] + [
        "",
        "The build reads every slide back and stops on an ID, a status outside that slide, a slide of the chain, more",
        f"than {MAX_FIGURE_SLIDES} figures, or any mention of the independent checks (PRE-U11, PRE-U16, PRE-U17).",
        f"Every status is as of {AV_TAKEN_AT}; `deck.yaml` records the snapshot, `claims.yaml` and each figure's",
        "`manifest.yaml` by checksum, and the deck is current while they are unchanged (contract 0.1.54).",
        "",
        "Figures, in the deck's own numbering (PRE-U18):",
        "",
    ] + [f"- Figure {NUMBERS[fig['spec']['figure']]}: {fig['spec']['q']} (`{fig['spec']['figure']}`; claims "
         f"{', '.join(fig['spec'].get('claims') or []) or 'none'})" for fig in FIGS] + [""]
else:
    lines = [
        "# Figure deck",
        "",
        f"`{OUT.name}` is built by `python3 presentations/build/build_deck.py {SPEC['id']}` (with no argument the script builds",
        f"both decks) from the contract-tracked figures under `figures/` and the slide text in",
        f"`{os.path.relpath(SRC_DIR / 'slides.json', DECK_DIR)}`, which every deck shares. Every slide's figure is read from its figure directory, whose",
        "manifest checksum is verified before the deck is built; the appendix slide of each figure carries its source",
        "artifacts, processing chain, rationale, method status, figure-local operations, characterization tables and",
        "audit status, as `contract/presentation_provenance.md` asks. Each figure is a text page (the question; on",
        "the left the legend, the analysis note and the links; on the right context, one entry per panel reading",
        "letter, question, results and answer, limitations, main caveat and methods) and then a figure page holding the",
        "question and the figure alone (PRE-U21). After the figure, its independent-check",
        "pages and tables, a process slide tables the artifacts on its processing chain (stage, what was done, why, standard",
        "or project choice and why), from `process.json`; a step shared by several analyses is a compact row that",
        "links to its own slide in the Processing steps section, so a shared transformation is written once. The",
        "builder checks each entry against its manifest.",
        "",
        f"`deck.yaml` declares the deck: audience `{AUDIENCE}` ({SPEC['audience_note']}), the {len(DECK_CLAIMS)} claims",
        f"it states ({', '.join(DECK_CLAIMS)}), the {len(FIGS)} figures it shows and the builder. Each slide's entry in",
        "`slides.json` lists the claims its text states, and the top-level list those of the title and closing slides;",
        "the builder refuses an ID `claims/claims.yaml` lacks or a claim not `stated`, and requires a slide to list every",
        "claim whose evidence names its figure, because the provenance slide names those by ID. "
        + (f"The stated claims the deck leaves out are {', '.join(OMITTED)}; their `stated_in` in `claims.yaml` says "
           "where they appear." if OMITTED else "The deck states every stated claim.")
        + (f" The user ruled {', '.join(DECLARED_OMITTED)} out of this deck; `decks.json`'s `omitted` gives the reason for "
           "each, and `deck.yaml` lists them under `omitted`." if DECLARED_OMITTED else ""),
        "",
    ] + ([f"A claim this deck states cites, in `claims.yaml`'s own prose, {', '.join(SPEC['reworded'])}, which this "
          "deck omits; this audience's own wording does not repeat that citation, so no ID a reader of this deck "
          "cannot look up is left dangling.", ""] if SPEC.get("reworded") else []) + ([f"The slides follow the user's story in `decks.json` (title \"{STORY['title']}\"), one divider slide before "
          "each section; `slides.json`'s `sections` places each slide in a section. Analysis numbers follow that order:", ""]
         + [f"- {sec['label']}: {sec['q']} Shows " + (", ".join(
             f"analysis {NUMBERS[x]} ({x})" if k == "fig" else f"context slide '{_CTX[x]['q']}'" for k, x in sec["items"])
             or ("see its subsections" if subsections(PLAN, sec["id"]) else "no slide in this deck")) for sec in PLAN]
         + [""] if STORY else []) + [
        "| slide | figure | claims stated | picture SHA-256 (prefix) | script | figure audit | transformation audit | rationale audit |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for i, fig in enumerate(FIGS, 1):
        fid = fig["spec"]["figure"]
        rows = audit_rows[fid]
        fa = next(r for r in rows if r[0].startswith("Figure ("))
        ta = [r for r in rows if r[0].startswith("Transformation (") and "data" not in r[0]]
        ra = [r for r in rows if r[0].startswith("Rationale (")]
        lines.append(f"| {i} | {fid} | {', '.join(fig['spec']['claims'])} | `{fig['sha'][:12]}` | "
                     f"`{fig['man']['generated_by']['script'].split('/')[-1]}` | "
                     f"{fa[1]}{' (' + fa[2] + ')' if fa[2] else ''} | " +
                     "; ".join(f"{r[0][16:-1]} {r[1]}{' (' + r[2] + ')' if r[2] else ''}" for r in ta) + " | " +
                     "; ".join(f"{r[0][11:-1]} {r[1]}{' (' + r[2] + ')' if r[2] else ''}" for r in ra) + " |")
    lines += ["",
              "Reproducibility audits of the artifacts and figures, and statistics audits of the claims that cite each figure,",
              f"are on the provenance slides; `python3 /contract/tools/audit_view.py {WS}` is the full table.",
              f"Every audit status in this deck is as of {AV_TAKEN_AT}: the build reads `audit_view.py --yaml` once and",
              "writes what it read to `audit_view_snapshot.yaml`, which `deck.yaml` names with that time and its checksum.",
              "`deck.yaml` also records the checksum of `claims.yaml` and of each drawn figure's `manifest.yaml`. The deck",
              "is current while those checksums and the snapshot's statuses are unchanged (contract 0.1.54); its build time is not the test.",
              ""]
    for i, fig in enumerate(FIGS, 1):
        for k_, (t, cl, head, body) in enumerate(fig.get("tables") or [], 1):
            lines += [f"## Evidence table {k_} of analysis {i} ({fig['spec']['figure']}; {t['artifact']}, {', '.join(cl)})", "",
                      f"Read at build time from `{t['artifact']}` `{t['file']}`, every value as the file holds it "
                      "(TRUE, FALSE and NA shown as yes, no and n/a).", "",
                      "| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
            lines += [f"| **{c[0]}** |" + " |" * (len(head) - 1) if k == "group" else "| " + " | ".join(c) + " |"
                      for k, c in body]
            lines.append("")
    lines += ["## Links and the PDF",
              "",
              f"`{PDF.name}` is written by the same build, through LibreOffice (`soffice --headless --convert-to pdf`),",
              "so the PDF is a built output and is never converted by hand. Every jump inside the deck (a blue stage row to",
              "its step slide, \"Provenance →\" to the appendix slide, \"← Result\", \"← Steps\", the \"used by\" and \"reads\"",
              "lists) is a text hyperlink. In PowerPoint's editing view a hyperlink activates only with Ctrl+click; in",
              "Slide Show and in the PDF a plain click follows it. The builder checks both files after writing them and",
              "stops if a jump does not land on the slide its text names. Last build: " + LINK_SUMMARY,
              "",
              "Rebuild after any figure changes: `python3 presentations/build/build_deck.py`.",
              ""]
    lines += ["## Independent verification", ""]
    if not SHOW_CHECKS:
        lines += [f"This deck shows no independent check: audience `{AUDIENCE}` is shown no verification entry, no count of",
                  "checks on a result slide and no description of them on the guide slide (the user's decision, D-136;",
                  "`contract/presentation_provenance.md`, \"Traceability and independent verification\"). The build reads",
                  "every slide back and stops if any mentions them. Claim statuses, audit results and provenance are on",
                  "the slides as in the full deck. The full deck and the agent review bundle carry every check."]
    else:
        lines += ["Each result slide says how many checks on its claims passed by `independent_recompute`,",
                  "`direct_calculation` or `source_implication`, and links to the slides right after it, which show each",
                  "one in full as an entry of four lines (\"Independently verified observation by checking:\", then",
                  "Checked, Compared with and Audit). A check is on a claim when it is in the claim's statistics audit",
                  "(`audit/statistics/<claim>/audit.yaml`), or when it is in the transformation audit of an artifact the",
                  "claim cites as evidence (`audit/transforms/<artifact>/audit.yaml`) and its own `observed` reports a measured",
                  "value for every quantity of the bound the checked step declares under `nondeterminism.bound` in that",
                  "artifact's manifest (contract 0.1.53,",
                  "\"Which qualifying checks are on a claim\"). Both are read at build time",
                  "(`presentations/build/lib/verification.py`). No entry is shortened; a `same_implementation` check is",
                  "never shown. The entries are these."]
        for i, fig in enumerate(FIGS, 1):
            ver = fig.get("verification") or []
            lines += ["", f"**Analysis {i}, {fig['spec']['figure']}** ({len(ver)} entr{'y' if len(ver) == 1 else 'ies'}"
                          f"{', on ' + str(len(fig.get('ver_pages') or [])) + ' continuation slide(s)' if ver else ''})"]
            if ver:
                for rec in ver:
                    lines += [""] + [f"> {ln}  " for ln in rec["entry"]]
            else:
                lines += ["", "- none: no claim this slide states has a qualifying check."]
(DECK_DIR / "README.md").write_text("\n".join(lines) + "\n")
clear_superseded(DECK_DIR)
_BUILD_DONE = True
print(f"wrote {OUT} ({len(prs.slides)} slides), {PDF}, {DECK_DIR / 'README.md'} and {LIMITS}")
print("text sizes of the fitted columns: " + "; ".join(f"{w} {pt}pt" for w, pt in FITTED))
