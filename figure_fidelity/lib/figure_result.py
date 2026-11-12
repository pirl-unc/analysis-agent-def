#!/usr/bin/env python3
"""Build and write one figure-fidelity `audit.yaml` in the contract's audit-result schema.

Every check is written as three statements, in this order, so a reader can follow
it without the code: the consequence that must hold if the figure was drawn as
declared (`claim`), how it was checked (`checked_by`), and what was found with its
numbers (`observed`). `description` is assembled from the three; `expected` holds
the claim and `observed` the observation, so the schema fields stay searchable.

The checks are the contract's catalog entries (audit_contract.md, "Catalogs",
Figure fidelity) and no others: `inputs`; per panel, `axes`, `groups`, `points`,
`distributions`, `lines`; and `words`. `Result.check()` takes the entry and the
panel and builds the id `F-<ID>-<entry>[-<panel>]`; a one-panel figure names no
panel. A question the catalog lacks is not a check: it goes in the session's
report as a proposed entry. An entry that cannot fire on a panel (a table's
`axes`) is recorded by `Result.not_applicable()` as a check of status
NOT_APPLICABLE, with its reason, so it passes nothing and the audit view counts
it as absent.

The `words` check states what the title, subtitle and caption assert about the
plotted values and tests each assertion against the values the `points`,
`distributions` and `lines` checks measured (D-60): `assertions` is required for
`words`, a list of `{text, kind, values, ...}` tested by `test_assertion()`, or
`[]` when the words assert nothing testable. An assertion that does not hold
makes the check FAIL, cause defect, whatever status was passed: a title saying
"every ratio below 1" over a measured 1.0412 is a wrong picture of its words,
not a matter for the upstream verdict. The same check lists what the picture draws
(`elements`, required for `words`): every element with what was measured of it and
the statement that describes it, or "undescribed". An informative element (a
threshold or reference line, an annotation, a highlighted group) that no statement
describes is WARN, cause declaration, and decoration (gridlines, ticks, frames) is
not a finding (D-65); a later reading of the same picture is then compared on the
list, not on the verdict alone. `undeclared`, on any check, names an
operation the picture performs that the manifest does not declare (a filter
that draws 6,420 of a declared 8,971 genes); one that changes what is drawn is a
defect of the figure, FAIL, cause defect, not a WARN on the declaration.

Paths are grounded on the calling script's location, never on a mount, and the
folders inside the project are the ones the pinned contract names for it
(`figure_paths.resolve()`): the results folder and the workspace that holds the
figures differ between a project with one workspace and one with a folder per agent:

    from figure_result import project_root_from, Result
    root = project_root_from(__file__)      # <results>/F06/verification/x.py, under the project
    res = Result("F06", root)
    res.check("lines", "A", status="PASS", method="direct_calculation",
              claim="the red floor line sits at 1469 reads",
              checked_by="calibrating the y axis on the three labelled gridlines (log10, residual 0.0 px) and reading the row of the red dashed line",
              observed="row 452.0 reads as 1475 reads; 1469 is at row 452.3, 0.3 px away",
              evidence=["verification/panel_a_calibration.json"],
              reproduction_steps=["python3 verification/measure.py"])   # check_id F-F06-lines-A
    res.write()
"""

import datetime as dt
import hashlib
import re
import subprocess
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import figure_paths  # noqa: E402
from figure_paths import resolve  # noqa: E402


# The figure-fidelity catalog (audit_contract.md 0.1.40, "Catalogs"): entry -> whether
# it is asked per panel. `inputs` and `words` are asked once of the figure.
CATALOG = {
    "inputs": False,
    "axes": True,
    "groups": True,
    "points": True,
    "distributions": True,
    "lines": True,
    # The contract's catalog from 0.1.61: the numbers a picture prints, each mark's colour
    # against its declared scale, and the bands of a flow diagram ("Catalogs", Figure
    # fidelity). Every one is asked per panel.
    "values": True,
    "colours": True,
    "links": True,
    "words": False,
}
# The contract version that fixed the catalog; results written under an earlier one
# keep their ids (F-<ID>-001, ...).
CATALOG_SINCE = (0, 1, 40)
# Results evaluated from this time on carry the tested `assertions` of their words
# check (D-60); the validator asks for them from then.
WORDS_ASSERTIONS_SINCE = "2026-09-20T12:00:00+0000"
# Results evaluated from this time on carry the drawn `elements` of their words check,
# each with the statement that describes it or none (D-65); the validator asks for them
# from then, and refuses a PASS that leaves an informative element undescribed.
WORDS_ELEMENTS_SINCE = "2026-09-21T00:00:00+0000"
# The contract version that says a check on a panel without a mark of its entry's kind
# states what was measured, with its count ("Figure fidelity"); from it on every
# observation carries a number (FIG-M13, FIG-M21), which Result.check() refuses without.
OBSERVED_COUNT_SINCE = (0, 1, 43)


# The entries this audit must run on every figure it reports on: the file and source
# checksums, each panel's axes and legend, and the agreement of caption, README and
# rendered content. A result that could not run one of those has not audited the figure,
# whatever else passed, so it is NOT_RUN (audit_contract.md, "A result's status from its
# checks"; the user's decision of 2026-10-30). The mark entries are not here on purpose:
# a mark the picture draws but cannot be measured is recorded with `cause: unmeasurable`
# and leaves the status to the rest, so one unreadable colour does not read as a figure
# nobody audited.
MUST_RUN = ("inputs", "axes", "groups", "words")


# The entries that can fail to apply to a panel at all (Result.not_applicable()), with
# the question each one asks, in the contract's own words ("Catalogs", Figure fidelity):
# a check that examined nothing still says what it would have examined.
# `inputs` and `words` always have a file and words to examine, and a panel that draws no
# undeclared line passes `lines` rather than having nothing to examine, so those three never
# record NOT_APPLICABLE. The mark entries do: a panel with no mark of the entry's kind, and
# no declaration of one either, has nothing that could be placed rightly or wrongly
# ("Figure fidelity"; FIG-S09).
# The question is the contract's own words for that entry, so a check that examined nothing
# still says what it would have examined.
NOT_APPLICABLE_ENTRIES = {
    "axes": "the panel's axis labels, units, scale (linear or log) and range are as declared, "
            "and the calibration from the read ticks and the measured gridlines fits one axis",
    "groups": "legend entries, facet labels and their order are the declared ones",
    # A panel with no mark of the entry's kind, and no declaration of one either, has
    # nothing that could be placed rightly or wrongly, so the contract asks for
    # NOT_APPLICABLE rather than the weaker NOT_RUN, which says the auditor could not look
    # ("Figure fidelity"; FIG-S09). `lines` is not here, because a panel that draws no
    # undeclared line passes that entry, and `inputs` and `words` always have a file and
    # words to examine.
    "points": "the extreme points of the panel and any labelled ones sit where the data put "
              "them, within 3 px",
    "distributions": "each violin, box, density, histogram or bar has the range, median and "
                     "quartiles (or height) the data give, within the picture's precision",
    "values": "every number the picture prints, a table cell, a bar, tile or point label, a "
              "count in a strip or a key, is the declared value, formatted as declared",
    "colours": "each mark's colour is the colour the declared scale gives its value, and the "
               "colour key's ticks sit at the values they label",
    "links": "each band of a flow diagram joins the declared pair of nodes, with the thickness "
             "its declared count gives",
}
NOT_APPLICABLE = "NOT_APPLICABLE"


def check_id(figure_id, entry, panel=None):
    """`F-<ID>-<entry>[-<panel>]` for a catalog entry, or ValueError. The panel is
    the label the figure prints (A, B, C) or the facet's title, and is absent for a
    one-panel figure; `inputs` and `words` never carry one."""
    if entry not in CATALOG:
        raise ValueError(f"{entry!r} is not a figure-fidelity catalog entry; the entries are "
                         f"{', '.join(CATALOG)}. A question the catalog lacks is a proposed entry in the report")
    panel = "" if panel is None else str(panel).strip()
    if panel and not CATALOG[entry]:
        raise ValueError(f"{entry!r} is asked once of the figure, not per panel {panel!r}")
    return f"F-{figure_id}-{entry}" + (f"-{panel}" if panel else "")


def parse_check_id(figure_id, cid):
    """(entry, panel) of a catalog check id for `figure_id`, or None when the id is not
    of the form `F-<ID>-<entry>[-<panel>]` with a catalog entry. A panel may itself
    contain a hyphen (a facet titled "PD-1"), so the entry is read after the fixed
    prefix and the rest is the panel."""
    prefix = f"F-{figure_id}-"
    if not str(cid).startswith(prefix):
        return None
    rest = str(cid)[len(prefix):]
    entry, _, panel = rest.partition("-")
    if entry not in CATALOG or (panel and not CATALOG[entry]) or rest.endswith("-"):
        return None
    return entry, panel or None


# How a figure check reaches its observation (rule file FIG-S06), and why a check is
# not PASS (audit_contract.md, "What each status means"; FIG-S05).
METHODS = ("direct_calculation", "invariant", "inspection")
CAUSES = ("defect", "declaration", "precision", "unmeasurable")

ASSERTION_KINDS = ("all_below", "all_above", "all_at_most", "all_at_least",
                   "increasing", "decreasing", "within", "count")

# What a picture draws, split by whether the reader needs a statement for it (D-65).
# An informative element carries information that is not in the marks themselves: a
# threshold or reference line, an annotation, a highlighted or labelled group, a
# shaded region. Decoration orients the eye and says nothing the words must repeat.
INFORMATIVE_ELEMENT_KINDS = ("reference_line", "threshold_line", "annotation", "highlight",
                             "point_label", "shaded_region", "arrow", "significance_mark",
                             "inset", "excluded_region")
DECORATION_ELEMENT_KINDS = ("gridline", "tick", "panel_frame", "axis_line", "background",
                            "legend_frame", "minor_gridline")
ELEMENT_KINDS = INFORMATIVE_ELEMENT_KINDS + DECORATION_ELEMENT_KINDS


def describe_elements(elements):
    """The drawn elements of a figure, each with the statement that describes it (D-65).

    `elements` is a list of dicts: `element` (what is drawn), `kind` (one of
    ELEMENT_KINDS), `measured` (what was measured of it, with its numbers),
    `panel` (optional), and `described_by` (the statement of the README, caption
    or title that describes it) or nothing when no statement does. Returns the
    list of records, each with `informative` and `described`, in the order given.

    The list is the check's evidence in both directions: a later reading of the
    same picture is compared with it element by element, not on the verdict alone.
    """
    out = []
    for e in elements:
        kind = str(e.get("kind", ""))
        if kind not in ELEMENT_KINDS:
            raise ValueError(f"{kind!r} is not a drawn-element kind; the kinds are {', '.join(ELEMENT_KINDS)}")
        if not e.get("element"):
            raise ValueError(f"a drawn element names what is drawn (`element`); got {e!r}")
        informative = kind in INFORMATIVE_ELEMENT_KINDS
        measured = str(e.get("measured", "")).strip()
        if informative and not measured:
            raise ValueError(f"{e['element']!r} is informative, so the check records what it measured of it (`measured`)")
        described_by = e.get("described_by")
        record = {"element": str(e["element"]), "kind": kind, "informative": informative,
                  "measured": measured, "described": bool(described_by)}
        if e.get("panel") is not None:
            record["panel"] = str(e["panel"])
        record["described_by"] = str(described_by) if described_by else None
        out.append(record)
    return out


def _element_text(record):
    where = f" (Panel {record['panel']})" if record.get("panel") else ""
    measured = f" {record['measured']}" if record["measured"] else ""
    if not record["informative"]:
        return f"{record['element']}{where}{measured}: decoration, no statement needed"
    if record["described"]:
        return f"{record['element']}{where}{measured}: described by {record['described_by']}"
    return f"{record['element']}{where}{measured}: undescribed"


def _squash(text):
    return re.sub(r"\s+", " ", str(text or "")).strip()


def figure_legend(manifest, readme_text=""):
    """The figure's words as the manifest's `legend` block holds them (D-207).

    Since D-204 no figure draws a title, subtitle or caption: a panel header is its
    letter alone, and the text that was drawn lives in `legend`, keyed by the
    panel ID the manifest's `panels` list pairs with the letter (D-208). The
    legend is therefore the figure's caption, and its assertions about the plotted
    values are tested as a drawn caption's were (FIG-M15).

    Returns a dict: `preamble`; `by_letter` {letter: text}; `ids` {letter: panel
    ID}; `problems`, each a sentence naming a legend key that is no panel of the
    figure, a panel with no legend text, or a letter or ID listed twice; and
    `not_in_readme`, the legend texts the README does not render word for word
    (whitespace and the README's `**A.**` markers aside).
    """
    panels = manifest.get("panels") or []
    legend = manifest.get("legend") or {}
    texts = legend.get("panels") or {}
    ids, problems = {}, []
    for p in panels:
        letter, pid = str(p.get("letter")), str(p.get("panel_id"))
        if letter in ids:
            problems.append(f"letter {letter} is listed twice in `panels`")
        if pid in ids.values():
            problems.append(f"panel ID {pid} is listed twice in `panels`")
        ids[letter] = pid
    by_id = {v: k for k, v in ids.items()}
    by_letter = {}
    for pid, text in texts.items():
        if str(pid) not in by_id:
            problems.append(f"legend key {pid} names no panel of the figure (panels: {', '.join(f'{k} {v}' for k, v in ids.items())})")
        else:
            by_letter[by_id[str(pid)]] = _squash(text)
    for letter, pid in ids.items():
        if letter not in by_letter:
            problems.append(f"panel {letter} ({pid}) has no legend text")
    if not legend:
        problems.append("the manifest has no `legend` block")
    readme = _squash(readme_text).replace("**", "")
    preamble = _squash(legend.get("preamble"))
    not_in_readme = [t for t in ([preamble] if preamble else []) + list(by_letter.values()) if t not in readme]
    return {"preamble": preamble, "by_letter": by_letter, "ids": ids, "problems": problems,
            "not_in_readme": not_in_readme}


# A check id of any audit (`F-F06-axes-A`, `T-A02-step-3`, `P-A20-lineage-A17b`) or an
# audit id (`F-F06-20261006`, `T-A08-20261010-2`): what a figure README may not name
# (figure_contract.md, "Figure README"; FIG-M22).
AUDIT_REF_RE = re.compile(r"\b[RPTSF]-(?:[AFC]\d+[a-z]?|PROJECT)-(?:\d{8}(?:-\d+)?|[a-z]+(?:-[A-Za-z0-9]+)?)\b")


def readme_audit_citations(readme_text):
    """The README's sentences that name an audit check id or audit id, verbatim.

    A README that quotes an audit's measurement without naming the check is not
    found here; the auditor reads the README for that (FIG-M22)."""
    hits = []
    for sentence in re.split(r"(?<=[.!?])\s+|\n\s*\n", str(readme_text or "")):
        if AUDIT_REF_RE.search(sentence):
            hits.append(_squash(sentence))
    return hits


NUMBER_RE = re.compile(r"(?<![A-Za-z0-9_.\-−])[-−]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?%?")


def legend_numbers(text):
    """The numbers a legend text states, in order, as written (`1,469`, `0.05`, `95%`).
    A panel's letter and the digits inside an identifier (CD8A, P001, A17f,
    IGHV3-23, a bin label 3-4 after its first number) are not numbers. A words check accounts for each one: tested as an assertion, compared
    with a table, or named as not a statement about the plotted values."""
    return NUMBER_RE.findall(str(text or ""))


def number_value(token):
    """The value of a token legend_numbers() returned: `1,469` -> 1469.0, `95%` -> 95.0."""
    return float(token.replace(",", "").replace("%", "").replace("−", "-"))


def test_assertion(kind, values, threshold=None, labels=None, low=None, high=None, expected=None):
    """Whether measured `values` have the property words assert of them.

    `kind` is one of ASSERTION_KINDS: `all_below`, `all_above`, `all_at_most`,
    `all_at_least` compare every value with `threshold`; `increasing` and
    `decreasing` ask for a strictly monotone sequence in the order given;
    `within` asks for every value in [`low`, `high`]; `count` compares
    len(values) with `expected`. `labels` name the values, so the observation
    can say which one breaks the assertion. Returns {"holds": bool, "observed":
    str}; the observation carries the numbers either way, so a check quoting
    a title has a number in its observation.
    """
    if kind not in ASSERTION_KINDS:
        raise ValueError(f"{kind!r} is not an assertion kind; the kinds are {', '.join(ASSERTION_KINDS)}")
    if kind == "count":  # the items counted may be names, not numbers
        holds = len(values) == int(expected)
        return {"holds": holds, "observed": f"{len(values)} measured against the asserted {int(expected)}"}
    vals = [float(v) for v in values]
    labs = [str(l) for l in labels] if labels is not None else [str(i + 1) for i in range(len(vals))]
    if labels is not None and len(labs) != len(vals):
        raise ValueError(f"{len(labs)} labels for {len(vals)} values")

    def name(i):
        return f"{labs[i]} {vals[i]:g}"
    if not vals:
        return {"holds": False, "observed": "0 measured values; nothing supports the assertion"}
    if kind in ("all_below", "all_above", "all_at_most", "all_at_least"):
        t = float(threshold)
        test = {"all_below": lambda v: v < t, "all_above": lambda v: v > t,
                "all_at_most": lambda v: v <= t, "all_at_least": lambda v: v >= t}[kind]
        bad = [i for i, v in enumerate(vals) if not test(v)]
        word = kind.replace("all_", "").replace("_", " ")
        ext = max(vals) if kind in ("all_below", "all_at_most") else min(vals)
        if bad:
            return {"holds": False, "observed": f"{len(bad)} of {len(vals)} values not {word} {t:g}: " + ", ".join(name(i) for i in bad)}
        return {"holds": True, "observed": f"all {len(vals)} values {word} {t:g} (the nearest is {ext:g})"}
    if kind in ("increasing", "decreasing"):
        step = (lambda a, b: b > a) if kind == "increasing" else (lambda a, b: b < a)
        bad = [i for i in range(1, len(vals)) if not step(vals[i - 1], vals[i])]
        seq = ", ".join(name(i) for i in range(len(vals)))
        if bad:
            return {"holds": False, "observed": f"not {kind} at {len(bad)} of {len(vals) - 1} steps (" + "; ".join(f"{name(i - 1)} to {name(i)}" for i in bad) + f"); the sequence is {seq}"}
        return {"holds": True, "observed": f"{kind} over {len(vals)} values: {seq}"}
    lo, hi = float(low), float(high)
    bad = [i for i, v in enumerate(vals) if not lo <= v <= hi]
    if bad:
        return {"holds": False, "observed": f"{len(bad)} of {len(vals)} values outside [{lo:g}, {hi:g}]: " + ", ".join(name(i) for i in bad)}
    return {"holds": True, "observed": f"all {len(vals)} values within [{lo:g}, {hi:g}] (range {min(vals):g} to {max(vals):g})"}


def contract_version_tuple(version):
    """(0, 1, 40) from "v0.1.40" or "0.1.40"; () when nothing parses."""
    return tuple(int(x) for x in str(version or "").lstrip("v").split(".") if x.isdigit())


def project_root_from(script_path):
    """The project root for a script under <results>/<ID>/verification/: the nearest
    directory above it that holds contract.lock.yaml."""
    p = Path(script_path).resolve()
    for parent in p.parents:
        if (parent / "contract.lock.yaml").exists():
            return parent
    raise FileNotFoundError(f"no contract.lock.yaml above {p}")


def lib_dir_from(project_root):
    return resolve(project_root)["results"] / "lib"


def installed_commit(project_root):
    """The commit tools/install_lib.py recorded for the subtree's lib/, with
    `-dirty` appended (as `git describe --dirty` does) when lib/ had uncommitted
    changes at the copy: the recorded sha then names code other than the code
    that ran. "unknown" when no VERSION file is there."""
    version_file = lib_dir_from(project_root) / "VERSION"
    if not version_file.exists():
        return "unknown"
    words = version_file.read_text().split()
    if not words:
        return "unknown"
    return words[0] + ("-dirty" if len(words) > 1 and words[1] == "dirty" else "")


def _subject_identity_tools(project_root):
    lock = yaml.safe_load((Path(project_root) / "contract.lock.yaml").read_text()) or {}
    for tools in (Path(figure_paths.CONTRACT) / "tools", Path(str((lock.get("contract") or {}).get("path") or "")) / "tools"):
        tool = tools / "subject_identity.py"
        if tool.exists():
            return tool
    return None


def identity_sha256(subject_dir, project_root):
    """The subject's whole content identity (contract 0.1.37 to 0.1.41), superseded
    by `identity_components` below but kept as a fallback: None when the pinned
    contract has no `subject_identity.py`, and the view then falls back to the
    created_at rule."""
    tool = _subject_identity_tools(project_root)
    if tool is None:
        return None
    r = subprocess.run([sys.executable, str(tool), str(subject_dir)], capture_output=True, text=True)
    return r.stdout.split()[-1] if r.returncode == 0 and r.stdout.split() else None


# The components the figure verifier's role reads (audit_contract.md, "The audit
# view"): what the figure holds and rests on, what it declares, and its README.
# Not `execution`, so a rerun on another node or under another image does not
# stale a figure result the way it would a reproducibility one.
IDENTITY_COMPONENTS = ("content", "declarations", "narrative")


def identity_components(subject_dir, project_root):
    """{component: sha256} for the components IDENTITY_COMPONENTS names, from the
    contract's tools/subject_identity.py --components; None when that tool is
    missing or gives no output for this subject."""
    tool = _subject_identity_tools(project_root)
    if tool is None:
        return None
    r = subprocess.run([sys.executable, str(tool), str(subject_dir), "--components"],
                       capture_output=True, text=True)
    if r.returncode != 0:
        return None
    parts = {}
    for line in r.stdout.splitlines():
        bits = line.split()
        if len(bits) == 3:
            parts[bits[1]] = bits[2]
    if not all(c in parts for c in IDENTITY_COMPONENTS):
        return None
    return {c: parts[c] for c in IDENTITY_COMPONENTS}


def sha256_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _git(repo, *args):
    try:
        return subprocess.run(["git", "-C", str(repo), *args], capture_output=True,
                              text=True, check=True).stdout.strip()
    except Exception:
        return ""


def _head_from_files(repo):
    """HEAD's commit read from the checkout's files, for a Git that refuses the
    repository (agent_r's Git 2.34 predates the `relativeworktrees` extension the
    checkout declares). A detached HEAD holds the sha; a symbolic one names a ref,
    which is a loose file under .git/ or a line of packed-refs. "" when nothing reads."""
    try:
        git_dir = Path(repo) / ".git"
        if git_dir.is_file():  # a worktree: "gitdir: <path>"
            git_dir = Path(git_dir.read_text().split(":", 1)[1].strip())
        head = (git_dir / "HEAD").read_text().strip()
        if not head.startswith("ref:"):
            return head if len(head) == 40 else ""
        ref = head.split(":", 1)[1].strip()
        loose = git_dir / ref
        if loose.exists():
            return loose.read_text().strip()
        packed = git_dir / "packed-refs"
        if packed.exists():
            for line in packed.read_text().splitlines():
                parts = line.split()
                if len(parts) == 2 and parts[1] == ref:
                    return parts[0]
    except Exception:
        pass
    return ""


def skills_commit(path="/skills"):
    """The commit of the skills checkout at `path`: what `git rev-parse HEAD` prints,
    read from the checkout's files when Git cannot open it, or "" when neither works."""
    if not Path(path).exists():
        return ""
    return _git(path, "rev-parse", "HEAD") or _head_from_files(path)


def contract_block(lock=None, contract=None):
    """The contract a result records: the release this session has bound.

    No lock pins a contract: every project reads the newest release, so the version and
    commit come from the release bound at `/contract`, which is the contract this
    evaluation interpreted. A lock that does name one, as a copy made for an adversarial
    run can, is the fallback.
    """
    folder = Path(contract) if contract else figure_paths.CONTRACT
    read = lambda name: (folder / name).read_text().strip() if (folder / name).exists() else ""
    version, commit = read("VERSION"), read("RELEASE_COMMIT")
    named = (lock or {}).get("contract") or {}
    version = version or str(named.get("version") or "")
    commit = commit or str(named.get("commit") or "")
    if version and not version.startswith("v"):
        version = f"v{version}"
    return {"version": version, "commit": commit}


class Result:
    def __init__(self, figure_id, project_root, evaluator_name="figure-fidelity-audit"):
        self.project_root = Path(project_root).resolve()
        self.figure_id = figure_id
        where = resolve(self.project_root)
        self.subtree = where["results"]
        self.workspace = where["workspace"]
        self.subject_dir = self.subtree / figure_id
        lock = yaml.safe_load((self.project_root / "contract.lock.yaml").read_text())
        # The helpers were copied into the subtree with the commit they came from.
        commit = installed_commit(self.project_root)
        fig_dir = self._figure_dir()
        manifest = yaml.safe_load((fig_dir / "manifest.yaml").read_text())
        outputs = manifest.get("outputs") or []
        png = next((o for o in outputs if str(o.get("path", "")).endswith(".png")), outputs[0] if outputs else {})
        self.manifest = manifest
        self.figure_dir = fig_dir
        # The rendered image by the name the manifest records, not a fixed one. A project
        # whose figures each carry a unique file name, so that several downloaded into one
        # folder do not overwrite each other, has no figure.png at all, and the inputs
        # check then read a missing file for every figure (the user, 2026-10-23; the Hess
        # analysis agent through its manager, 2026-10-30). A manifest with no PNG output
        # keeps the old name, so a project that still writes it is unaffected.
        self.png_name = str(png.get("path") or "figure.png")
        identity = identity_components(fig_dir, self.project_root)
        subject = {"id": figure_id,
                   "path": str(fig_dir.relative_to(self.project_root)),
                   "sha256": png.get("sha256", "")}
        if identity:
            subject["identity"] = identity
        else:
            # No --components support in the bound contract's subject_identity.py:
            # fall back to the coarse whole-subject hash (contract 0.1.37-0.1.41).
            subject["identity_sha256"] = identity_sha256(fig_dir, self.project_root)
        self.doc = {
            "audit_id": self._audit_id(png.get("sha256", ""), manifest.get("created_at"), identity,
                                       contract_block(lock)["version"]),
            "audit_type": "figure",
            "evaluated_at": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S+0000"),
            # The skills collection is one unversioned checkout bound at /skills, so
            # the result records its commit; empty where Git cannot read it (on the
            # host, or in an image whose Git predates the checkout's format).
            "evaluator": {"name": evaluator_name, "commit": commit,
                          "skills_commit": skills_commit()},
            "contract": contract_block(lock),
            "subjects": [subject],
            "status": "NOT_RUN",
            "upstream": {"transformation": self._upstream("transforms")},
            "checks": [],
            "limitations": [],
        }

    def _audit_id(self, subject_sha256, created_at, identity=None, contract_version=None):
        """F-<ID>-<date>, or F-<ID>-<date>-2, -3, ... when a result of that id already
        judges the subject as it was before it changed, or judged it under another
        contract version. A rewrite with the same id replaces audit.yaml without
        archiving it (audit_contract.md, "Audit subtree layout"), which is right for
        an interim state of one audit and wrong for a second audit of the day after
        the figure was regenerated or the contract's rules changed: that result must
        be archived. The subject changed by the audit view's rule: one of the
        components this audit reads (`identity_components`, `content`/`declarations`/
        `narrative`) differs from the recorded one, or, for a result that recorded
        the coarser 0.1.37 `identity_sha256` or none, its own fallback rule. The
        contract changed when the old result's `contract.version` is not the lock's."""
        base = f"F-{self.figure_id}-{dt.datetime.now(dt.timezone.utc):%Y%m%d}"
        current = self.subject_dir / "audit.yaml"
        if not current.exists():
            return base
        old = yaml.safe_load(current.read_text()) or {}
        old_id = str(old.get("audit_id", ""))
        if not old_id.startswith(base):
            return base
        old_subject = (old.get("subjects") or [{}])[0]
        old_components = old_subject.get("identity")
        old_identity = old_subject.get("identity_sha256")
        if identity and old_components:
            same_declarations = all(identity.get(c) == old_components.get(c) for c in IDENTITY_COMPONENTS)
        elif identity and old_identity:
            # The old result recorded only the coarse whole-subject hash: this
            # audit cannot compare component to component, so it keeps the old
            # id only when nothing at all in the manifest or README moved.
            same_declarations = identity_sha256(self.figure_dir, self.project_root) == old_identity
        else:
            same_declarations = not (created_at and str(created_at) > str(old.get("evaluated_at", "")))
        old_contract = str((old.get("contract") or {}).get("version", ""))
        same_contract = contract_version is None or old_contract == str(contract_version)
        unchanged = old_subject.get("sha256", "") == subject_sha256 and same_declarations and same_contract
        if unchanged:
            return old_id
        suffix = old_id[len(base):]
        n = int(suffix[1:]) if suffix.startswith("-") and suffix[1:].isdigit() else 1
        return f"{base}-{n + 1}"

    def _upstream(self, subtree):
        """The current result another audit holds for this figure, recorded and never
        acted on: the figure is audited against its declared plotting input whatever
        the upstream status (audit_contract.md, "Audits are orthogonal")."""
        path = resolve(self.project_root, subtree)["results"] / self.figure_id / "audit.yaml"
        if not path.exists():
            return {"status": "NOT_RUN", "reason": f"no result at {path.relative_to(self.project_root)}"}
        doc = yaml.safe_load(path.read_text()) or {}
        return {"status": doc.get("status", "NOT_RUN"), "audit_id": doc.get("audit_id"),
                "evaluated_at": doc.get("evaluated_at")}

    def verify_png(self):
        """Compare the rendered image's checksum with the manifest's outputs entry.
        Returns (agree, observed, declared)."""
        declared = self.doc["subjects"][0]["sha256"]
        observed = sha256_of(self.figure_dir / self.png_name)
        return observed == declared, observed, declared

    def check_inputs(self, reproduction_steps=()):
        """The catalog's `inputs` check: the rendered image against the manifest's output
        checksum and every cited source against its recorded one. Records the
        check and returns True when all agree; on a mismatch the check is FAIL,
        cause defect, and the caller writes the result and stops (the audit of
        the figure ends there, audit_contract.md, Figure fidelity `inputs`)."""
        if (self.figure_dir / self.png_name).exists():
            ok_png, obs_png, dec_png = self.verify_png()
            parts = [f"{self.png_name} {obs_png[:12]} vs declared {dec_png[:12]} ({'same' if ok_png else 'DIFFERENT'})"]
        else:  # a missing picture is a mismatch, recorded as FAIL, not a crash
            ok_png = False
            parts = [f"{self.png_name} MISSING (declared {str(self.doc['subjects'][0]['sha256'])[:12]})"]
        ok = ok_png
        for s in self.manifest.get("sources") or []:
            path = (self.figure_dir / s["path"]).resolve()
            if not path.exists():
                ok = False
                parts.append(f"{s.get('artifact_id')} {s['path']} MISSING")
                continue
            obs = sha256_of(path)
            same = obs == s.get("sha256")
            ok = ok and same
            parts.append(f"{s.get('artifact_id')} {Path(s['path']).name} {obs[:12]} vs declared {str(s.get('sha256'))[:12]} ({'same' if same else 'DIFFERENT'})")
        n = len(self.manifest.get("sources") or [])
        self.check("inputs", status="PASS" if ok else "FAIL", method="direct_calculation",
                   claim=f"{self.png_name} has the manifest's output checksum and each of the {n} cited source file(s) its recorded checksum",
                   checked_by=f"SHA-256 of {self.png_name} and of every manifest `sources` path, against `outputs[].sha256` and `sources[].sha256`; the R helper fig_read_source() refuses a source on a mismatch",
                   observed=f"{sum(p.endswith('(same)') for p in parts)} of {n + 1} file(s) agree: " + "; ".join(parts),
                   cause=None if ok else "defect",
                   reproduction_steps=list(reproduction_steps))
        return ok

    def _figure_dir(self):
        figs = self.workspace / "figures"
        hits = sorted(d for d in figs.iterdir() if d.is_dir() and d.name.split("_")[0] == self.figure_id)
        if len(hits) != 1:
            raise FileNotFoundError(f"{len(hits)} figure directories for {self.figure_id} under {figs}")
        return hits[0]

    def check(self, entry, panel=None, *, status, method, claim, checked_by, observed, evidence=(),
              reproduction_steps=(), cause=None, assertions=None, elements=None, undeclared=None,
              closed=False):
        """One catalog check: `entry` is the catalog's name (`inputs`, `axes`, `groups`,
        `points`, `distributions`, `lines`, `words`) and `panel` the label the figure
        prints or the facet's title, None for a one-panel figure. The id is
        `F-<ID>-<entry>[-<panel>]`, and each is written once per result. cause, for
        a check that is not PASS: defect, declaration, precision, or unmeasurable
        (audit_contract.md, "What each status means").

        `assertions`, required for `words` and refused elsewhere: what the title,
        subtitle and caption assert about the plotted values, each a dict with
        `text` (the words quoted), `kind` and the arguments of `test_assertion()`
        (`values` the measured ones, with `labels`; `threshold`, `low`, `high` or
        `expected`), or `[]` when they assert nothing about the values. Each is
        tested here; one that does not hold makes the check FAIL, cause defect.

        `elements`, required for `words` and refused elsewhere: every element the
        picture draws, each a dict with `element`, `kind` (ELEMENT_KINDS), what was
        measured of it (`measured`), its `panel`, and `described_by`, the statement
        that describes it, or nothing when none does. An informative element no
        statement describes (a reference line, an annotation, a highlighted group)
        makes the check WARN, cause declaration; decoration does not (D-65).

        `undeclared`, on any check: operations the picture performs that the
        manifest does not declare, each a string with its numbers. Any entry makes
        the check FAIL, cause defect: an undeclared transform that changes what is
        drawn is a defect of the figure, not a shortfall of its declaration (D-60).

        `closed`: this finding is terminal under a rule of this audit's own, so the
        analysis is not asked to answer it (audit_contract.md, "What each status
        means"). FIG-S07 is the one rule that sets it: a precision WARN on an
        illustrative panel. The status, cause and observation stand.
        """
        cid = check_id(self.figure_id, entry, panel)
        if any(c["check_id"] == cid for c in self.doc["checks"]):
            raise ValueError(f"{cid} is already recorded; one check per entry and panel")
        if entry == "words" and assertions is None:
            raise ValueError("a words check states the assertions the title, subtitle and caption make about "
                             "the plotted values (`assertions`, tested against the measured values), or [] when they make none")
        if entry != "words" and assertions is not None:
            raise ValueError(f"`assertions` belongs to the words check, not {entry!r}")
        if entry == "words" and elements is None:
            raise ValueError("a words check lists the elements the picture draws (`elements`, each with what was "
                             "measured of it and the statement that describes it), so a later reading is compared "
                             "on the list and not on the verdict alone")
        if entry != "words" and elements is not None:
            raise ValueError(f"`elements` belongs to the words check, not {entry!r}")
        where = f"Panel {panel}: " if panel else ""
        description = f"{where}If the figure is drawn as declared, {claim}. Checked by {checked_by}. Observed: {observed}"
        tested = []
        for a in assertions or []:
            args = {k: v for k, v in a.items() if k not in ("text", "kind")}
            r = test_assertion(a["kind"], **args)
            tested.append({"text": a["text"], "kind": a["kind"], "holds": r["holds"], "observed": r["observed"]})
        failed = [t for t in tested if not t["holds"]]
        drawn = describe_elements(elements or [])
        undescribed = [e for e in drawn if e["informative"] and not e["described"]]
        undeclared = list(undeclared or [])
        if tested:
            description += " The words assert: " + " ".join(
                f"'{t['text']}' ({t['kind'].replace('_', ' ')} of the measured values): {'holds' if t['holds'] else 'does not hold'}, {t['observed']}."
                for t in tested)
            observed = observed + " Assertions: " + "; ".join(
                f"'{t['text']}' {'holds' if t['holds'] else 'does not hold'} ({t['observed']})" for t in tested)
        if drawn:
            listed = "; ".join(_element_text(e) for e in drawn)
            description += f" The picture draws: {listed}."
            observed = observed + f" Drawn elements: {listed}."
        if undescribed:
            description += (f" {len(undescribed)} of {sum(e['informative'] for e in drawn)} informative drawn elements carry"
                            " information no statement describes: " + "; ".join(
                                f"{e['element']}" + (f" (Panel {e['panel']})" if e.get("panel") else "") + f" {e['measured']}"
                                for e in undescribed)
                            + ". A drawn element the reader needs and the words leave out is WARN, cause declaration.")
        if undeclared:
            description += (" The picture performs an operation the manifest does not declare: " + "; ".join(undeclared)
                            + ". An undeclared transform that changes what is drawn is a defect of the figure, FAIL, cause defect.")
        if failed:
            description += (f" {len(failed)} of {len(tested)} assertions do not hold on the measured values; a picture that"
                            " contradicts its own words is wrong in the respect checked: FAIL, cause defect.")
        if undescribed and status != "FAIL":
            status, cause = "WARN", cause or "declaration"
        if failed or undeclared:
            status, cause = "FAIL", "defect"
        if method not in METHODS:
            raise ValueError(f"{cid}: method {method!r}; a figure check is one of {', '.join(METHODS)}")
        if status != "PASS" and cause not in CAUSES:
            raise ValueError(f"{cid}: a {status} check records its cause, one of {', '.join(CAUSES)}; got {cause!r}")
        if status == "PASS" and cause:
            raise ValueError(f"{cid}: a PASS check has no cause; got {cause!r}")
        if closed and not (status == "WARN" and cause == "precision"):
            # FIG-S07 is the only rule of this audit that closes a finding, and it
            # closes exactly one shape of finding. Anything else marked closed would
            # hide a finding the analysis is still owed.
            raise ValueError(f"{cid}: closed=True belongs to a precision WARN on an illustrative panel "
                             f"(FIG-S07); got status {status!r}, cause {cause!r}")
        if not any(ch.isdigit() for ch in str(observed)):
            # Refused (FIG-M13, FIG-M21): a check that states an absence states the
            # count it measured, e.g. 0 rows from reference_line_candidates() or 0
            # dot-shaped components from mark_census(). The scripts of the 11 stored
            # results that lacked one were rewritten on 2026-09-26 before this refusal.
            raise ValueError(f"{cid}: the observation has no number, so the check is not finished; a check that "
                             "a panel draws no such mark states what was measured, with its count "
                             "(reference_line_candidates() for lines, mark_census() for points and distributions)")
        record = {
            "check_id": cid,
            "status": status,
            "method": method,
            "description": description,
            "expected": claim,
            "observed": observed,
            "evidence": list(evidence),
            "reproduction_steps": list(reproduction_steps),
        }
        if cause:
            record["cause"] = cause
        if closed:
            record["closed"] = True
        if assertions is not None:
            record["assertions"] = tested
        if elements is not None:
            record["elements"] = drawn
        if undeclared:
            record["undeclared"] = undeclared
        self.doc["checks"].append(record)
        return record

    def legend_words(self):
        """What every `words` check states of the legend since D-207: the legend read
        by letter (figure_legend()), the README sentences naming an audit check id
        (FIG-M22), and one sentence for the observation with their counts. Returns
        a dict with `legend`, `citations`, `n_issues` (legend problems plus legend
        texts the README does not render; the citations are counted apart, since
        FIG-M22 makes them WARN, cause declaration, on their own) and `observed`."""
        readme = (self.figure_dir / "README.md").read_text()
        lg = figure_legend(self.manifest, readme)
        cites = readme_audit_citations(readme)
        n_texts = len(lg["by_letter"]) + bool(lg["preamble"])
        parts = [f"legend block: preamble and {len(lg['by_letter'])} of {len(lg['ids'])} panels' texts, keyed "
                 + ", ".join(f"{k} {v}" for k, v in lg["ids"].items())]
        parts.append(f"{len(lg['problems'])} legend problems" + (": " + "; ".join(lg["problems"]) if lg["problems"] else ""))
        parts.append(f"README renders {n_texts - len(lg['not_in_readme'])} of {n_texts} legend texts word for word"
                     + (" (missing: " + "; ".join(f"'{t}'" for t in lg["not_in_readme"]) + ")" if lg["not_in_readme"] else ""))
        parts.append(f"{len(cites)} README sentences name an audit check id or audit id"
                     + (": " + "; ".join(f"'{c}'" for c in cites) if cites else ""))
        return {"legend": lg, "citations": cites, "n_issues": len(lg["problems"]) + len(lg["not_in_readme"]),
                "observed": "; ".join(parts)}

    def not_applicable(self, entry, panel=None, *, reason):
        """Record that a catalog entry cannot fire on this panel: the panel has no
        instance of what the entry asks about, and no picture of it could have
        failed the check (Meta-Agent ruling of 2026-10-16). A table's `axes` is the
        case: it has no position axis to label, scale or calibrate (F31, F35).

        It is a check of status NOT_APPLICABLE, among `checks` with every other, and
        it contributes nothing to the result's status: the audit view ranks it as
        absent, neither a finding nor a pass (audit_contract.md, "What each status
        means"). An entry kept in a list of its own was read by no tool and reached
        no reader. Which entries qualify is NOT_APPLICABLE_ENTRIES: the axes and groups
        of a table, and each mark entry on a panel that draws no mark of its kind.
        Returns the record."""
        if entry not in NOT_APPLICABLE_ENTRIES:
            raise ValueError(f"{entry!r} always has something to examine: "
                             + ("a panel without that mark is still checked and states its count (FIG-S09)"
                                if entry in CATALOG else "it is not a catalog entry"))
        cid = check_id(self.figure_id, entry, panel)
        if any(c["check_id"] == cid for c in self.doc["checks"]):
            raise ValueError(f"{cid} is already recorded; one record per entry and panel")
        if not str(reason or "").strip():
            raise ValueError(f"{cid}: a not-applicable entry states why it cannot fire (`reason`)")
        reason = _squash(reason)
        where = f"Panel {panel}: " if panel else ""
        asks = NOT_APPLICABLE_ENTRIES[entry]
        record = {
            "check_id": cid,
            "status": NOT_APPLICABLE,
            "method": "inspection",
            "description": f"{where}If the figure is drawn as declared, {asks}. Nothing to examine: {reason}",
            "expected": asks,
            "observed": reason,
            "evidence": [],
            "reproduction_steps": [],
        }
        self.doc["checks"].append(record)
        return record

    def limitation(self, text):
        self.doc["limitations"].append(text)

    def overall(self):
        """The worst check status, with a `MUST_RUN` entry that could not be run making
        the result NOT_RUN however many others passed. A check with nothing to examine
        counts for nothing, so a figure whose every check is NOT_APPLICABLE is NOT_RUN
        rather than PASS."""
        checks = [c for c in self.doc["checks"] if c["status"] != NOT_APPLICABLE]
        st = [c["status"] for c in checks]
        if "FAIL" in st:
            return "FAIL"
        if "WARN" in st:
            return "WARN"
        blocked = any(c["status"] == "NOT_RUN"
                      and (parse_check_id(self.figure_id, c.get("check_id")) or ("", None))[0] in MUST_RUN
                      for c in checks)
        if not st or all(s == "NOT_RUN" for s in st) or blocked:
            return "NOT_RUN"
        return "PASS"

    def write(self):
        self.doc["status"] = self.overall()
        self.subject_dir.mkdir(parents=True, exist_ok=True)
        out = self.subject_dir / "audit.yaml"
        if out.exists():
            old = yaml.safe_load(out.read_text()) or {}
            # An earlier audit is archived; an interim state of this audit (same
            # audit_id) is replaced (audit_contract.md, "Audit subtree layout").
            if old.get("audit_id") != self.doc["audit_id"]:
                sup = self.subject_dir / "superseded"
                sup.mkdir(exist_ok=True)
                out.rename(sup / f"{old.get('evaluated_at', 'previous')}.yaml")
        out.write_text(yaml.safe_dump(self.doc, sort_keys=False, allow_unicode=True, width=100))
        return out
