#!/usr/bin/env python3
"""Build and write one statistics `audit.yaml` in the contract's audit-result schema.

The subject is a claim (`claims/claims.yaml` in the project's workspace), not an artifact: its
identity is the checksum of the claim's own block, and the result also records
every output checksum of each evidence artifact or figure the claim cites
(`sha256s`, contract 0.1.43), so a reworded claim or any regenerated output of an
evidence artifact is a changed subject.

A check is written as three statements so a reader can follow it without the
auditor: what must be true if the statement is supported (`claim`), how it was
checked (`checked_by`), and what was found with its numbers (`observed`).

Paths are grounded on the calling script's location, never on a mount, and where the
workspace and this audit's results folder sit in that project is the contract's answer
(`project_paths.py`): `workspace/` and `workspace/audit/statistics` in a project with one
workspace, `analysis/output` and `statistics/output` in one with a folder per agent:

    from statistics_result import project_root_from, Result
    root = project_root_from(__file__)      # <results>/C003/verification/x.py
    res = Result("C003", root)
    res.check("numbers", "PASS", "direct_calculation",
              claim="the declared effect (difference 0.41, 95% CI 0.28 to 0.54) is the one the evidence artifact holds",
              checked_by="reading A20's contrast table for the declared locator and comparing effect and interval",
              observed="A20 row Drydux_vs_RT_expanded, CCL5: estimate 0.41, CI 0.28 to 0.54, q 0.003",
              evidence=["verification/effect_vs_artifact.tsv"])
    res.write()

The checks are the contract's catalog (audit_contract.md, "Catalogs", Statistical
validation, v0.1.41): `check()` takes the entry name and builds the check id
`S-<claim_id>-<entry>`, so a result can be compared with the last one entry by
entry. An entry outside `CATALOG` is refused, as is a second check with the same
entry; `robustness` and `falsification` are asked of `main` inferential claims
only. A question the catalog lacks is named in the session report as a proposed
entry, not written as a check. Results written before the catalog keep their
numbered ids.

The entry `evidence` (v0.1.41) asks whether the evidence artifact is what it
declares: its declared rule, method, thresholds and labels are the ones its numbers
and objects come from. A disagreement established is `FAIL` on the claim, never a
sentence in `limitations`, which holds what could not be checked. Three helpers
establish one class of disagreement each from a table of the artifact and return a
finding that `Result.check_evidence()` writes as the check:

    rows = read_table(artifact / "cells.tsv")
    f = labels_vs_ids(rows, "sample_id", "condition", arm_of={"S1": "MASTER", "S2": "Drydux"})
    res.check_evidence(f, claim="A17b's condition column carries the arm its sample ids give",
                       checked_by="comparing the condition column with the arm of each sample id")

`labels_vs_ids` (a label column against the arm each sample id belongs to),
`calls_vs_threshold` (an object's calls against the declared threshold re-applied to
its own scores) and `replicates_vs_design` (the replicate unit a declared test takes
against the design's unit, with the samples each arm holds). What the artifact
declares is read by the auditor from its README and manifest and passed in; the
helper establishes what the object holds. `check_evidence()` takes one finding or
several, since one claim's `evidence` check may rest on more than one.

The fourth helper reads the declarations itself, for every claim (D-60): the
evidence artifact's README and manifest are read for a test or inference across
arms whose observations are a unit finer than the design's (cells), that the claim's
`statistic` block does not declare. An artifact offered as evidence that asserts
what the design forbids fails the claim's `evidence` check, whatever the claim's
own statement says:

    f = artifact_inference_vs_claim(read_declarations(artifact_dir), claim, design_unit="sample")
    res.check_evidence(f, claim="A23 asserts no inference across arms the claim does not declare",
                       checked_by="reading A23's README and manifest for a test with cells as its unit")

A sentence that denies the inference ("no p-value is reported; cells are not
replicates") is a disclaimer, counted and not flagged.

The entry `multiplicity` has one helper (D-60): `quoted_vs_adjusted` matches each
quantity the statement quotes against its row's raw and adjusted columns in the
evidence table, at the precision the statement uses. When the family is larger than
one and the artifact carries an adjusted quantity for the same rows, a statement
that quotes the unadjusted one fails, whatever `statistic.multiplicity` says; that
the reading is unchanged under adjustment is an observation, not a verdict.
`Result.check_multiplicity()` writes the finding: FAIL, cause defect, on that
disagreement; WARN, cause declaration, when the family is larger than one and the
claim declares no multiplicity; PASS otherwise.

The entry `numbers` recomputes a cited summary (a quantile, a median, a range) from
the artifact's own object table, never from a derived characterization file that
only restates it (D-67): a derived file is a second statement of the number, not
the evidence for it.

    values = [float(r["ratio"]) for r in read_table(artifact / "data.rds")]  # the object, not characterization/*.tsv
    f = summary_vs_object(values, quoted=[("5th percentile", "0.96"), ("median", "1.09"), ("95th percentile", "1.23")],
                          quantiles={"5th percentile": 0.05, "median": 0.5, "95th percentile": 0.95},
                          table_name="A22's random_sets table")
    res.check_summary(f, claim="the random-set quantiles are the object table's", checked_by="recomputing them from data.rds")

`summary_vs_object` takes `values=None` when the claim's evidence locator names no
object table for the summary, only the derived file; `Result.check_summary()` then
writes WARN, cause declaration, naming the missing table. Otherwise a recomputed
value that disagrees with the statement's literal at its precision is FAIL, cause
defect; agreement is PASS. `entry="evidence"` writes the check under `evidence`
instead, for a claim where the summary is that check's subject.

A check with no instance to examine records NOT_APPLICABLE with its reason, never
PASS (Meta-Agent ruling of 2026-10-16): `artifact_inference_vs_claim` on a design with
fewer than two arms or whose unit is already a cell, and `quoted_vs_adjusted` over a
family of one. It is a check like every other and sits in `checks`, carrying its
reason in `observed`; the audit view ranks it as absent, so it is neither a finding nor
a pass and adds nothing to the roll-up. A result whose `numbers` check is NOT_RUN is
NOT_RUN overall.

The audit id is `S-<claim_id>-<date>`. Two audits of one claim on one day would
share it, and `write()` replaces a same-id result without archiving (the
contract's rule for interim states of one audit), so a result that predates the
session start recorded in `lib/SESSION` (written by tools/install_lib.py) is
treated as an earlier audit: the new id takes a run suffix and the old result is
archived. Without a SESSION file, an old result whose claim or evidence checksums
differ from the current ones is an earlier audit by the same rule.
"""

import collections
import csv
import datetime as dt
import hashlib
import json
import os
import re
import subprocess
from pathlib import Path

import yaml

from project_paths import for_project

SUBTREE = "statistics"
EVALUATOR = "statistics-audit"
PREFIX = "S"

# The catalog of the Statistical validation audit (audit_contract.md, "Catalogs"),
# in the order the entries are asked; the last two of `main` inferential claims only.
# `consistency` and `population` were added by the Meta-Agent's ruling of 2026-10-16 (inbox
# item "Two new catalog entries"), ahead of the contract release that carries them.
CATALOG = ("numbers", "evidence", "unit", "population", "consistency", "method", "multiplicity", "uncertainty",
           "detectable", "robustness", "falsification")
MAIN_INFERENTIAL_ONLY = ("robustness", "falsification")
# The entries asked of every claim, descriptive ones too; a result written under a
# contract from EVIDENCE_SINCE on holds each of them. They are also the entries this
# audit must run: a claim whose numbers nobody could check, or whose evidence artifact
# nobody could read, has not been checked, so the result is NOT_RUN however many other
# entries passed (audit_contract.md, "A result's status from its checks"; the user's
# decision of 2026-10-30, which carried the ruling of 2026-10-16 from `numbers` to every
# audit's own must-run entries).
ASKED_OF_EVERY = ("numbers", "evidence")
MUST_RUN = ASKED_OF_EVERY
# The first contract version whose check ids name a catalog entry; earlier results keep
# their numbered ids (`S-<claim_id>-nnn`).
CATALOG_SINCE = (0, 1, 40)
# The first contract version with the entry `evidence`.
EVIDENCE_SINCE = (0, 1, 41)
STATUSES = ("PASS", "WARN", "FAIL", "NOT_RUN")
# A check with no instance to examine (a helper that cannot fire on the design) is
# NOT_APPLICABLE with its reason and contributes to no roll-up (Meta-Agent ruling of
# 2026-10-16). It goes in `checks` with every other check, because a check kept anywhere
# else is counted by no audit view and read by nobody (audit_contract.md, "What each
# status means": it carries its reason like any other check and ranks as absent).
NOT_APPLICABLE = "NOT_APPLICABLE"
# The schema's methods this audit may use: never `same_implementation`, since rerunning the
# project's script shows determinism, not support (rule file STA-S04).
METHODS = ("invariant", "independent_recompute", "direct_calculation", "inspection")
CAUSES = ("defect", "declaration", "precision", "unmeasurable")


def check_id_for(claim_id, entry):
    """`S-<claim_id>-<entry>` for an entry of the catalog; ValueError otherwise."""
    if entry not in CATALOG:
        raise ValueError(f"{entry!r} is not an entry of the statistics catalog {CATALOG}; "
                         "a question the catalog lacks is a proposed entry in the report, not a check")
    return f"{PREFIX}-{claim_id}-{entry}"


def is_main_inferential(claim):
    return claim.get("importance") == "main" and claim.get("kind") == "inferential"


def contract_version_tuple(version):
    """(0, 1, 40) from 'v0.1.40' or '0.1.40'."""
    return tuple(int(x) for x in str(version).lstrip("v").split(".") if x.isdigit())


def project_root_from(script_path):
    """The project root (the folder holding contract.lock.yaml) for a script under
    <results>/<claim_id>/verification/, wherever the project's shape puts <results>."""
    p = Path(script_path).resolve()
    for parent in p.parents:
        if (parent / "contract.lock.yaml").exists():
            return parent
    raise FileNotFoundError(f"no contract.lock.yaml above {p}")


def workspace_dir(project_root):
    """The project's analysis workspace: `workspace/`, or the analysis folder's `output/`."""
    return Path(for_project(project_root)["workspace"])


def results_dir(project_root):
    """This audit's results folder: `workspace/audit/statistics`, or `statistics/output`."""
    return Path(for_project(project_root)["results"])


def lib_dir_from(project_root):
    return results_dir(project_root) / "lib"


def sha256_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def claims_path(project_root):
    return workspace_dir(project_root) / "claims" / "claims.yaml"


def claims_relpath(project_root):
    """claims.yaml relative to the project root, as a result records it:
    `workspace/claims/claims.yaml` in a project with one workspace."""
    root = Path(project_root).resolve()
    return Path(os.path.relpath(claims_path(root), root)).as_posix()


def load_claims(project_root):
    """{claim_id: claim} from the workspace's claims/claims.yaml."""
    doc = yaml.safe_load(claims_path(project_root).read_text()) or {}
    return {c["claim_id"]: c for c in doc.get("claims") or []}


def claim_for(project_root, claim_id):
    claims = load_claims(project_root)
    if claim_id not in claims:
        raise KeyError(f"{claim_id} is not in {claims_path(project_root)}")
    return claims[claim_id]


# The fields a claim carries for presentation, which no audit reads: the contract's
# audit_view.py keeps the same list as PRESENTATION_FIELDS, and the two must agree or a
# result records one identity while the view computes another (contract 0.1.58).
PRESENTATION_FIELDS = ("short_name",)


def claim_sha256(claim):
    """The checksum of the claim's own block, so a reworded claim is a changed subject.

    Everything in the block but the presentation-only fields: a short name is what a
    slide and a chart call the claim, and adding 49 of them would otherwise restale every
    claim's result without a word of any claim changing (2026-10-17)."""
    audited = {k: v for k, v in claim.items() if k not in PRESENTATION_FIELDS}
    text = yaml.safe_dump(audited, sort_keys=True, allow_unicode=True)
    return hashlib.sha256(text.encode()).hexdigest()


def subject_dir_for(project_root, subject_id):
    """The artifact or figure directory whose name starts with `<ID>_`."""
    ws = workspace_dir(project_root)
    hits = [d for sub in ("artifacts", "figures") for d in (ws / sub).glob(f"{subject_id}_*") if d.is_dir()]
    if len(hits) != 1:
        raise FileNotFoundError(f"{len(hits)} directories named {subject_id}_* under {ws}/artifacts and figures")
    return hits[0]


def output_checksums(project_root, subject_id):
    """Every output sha256 the subject's manifest lists, in order; [] when it has none or no manifest."""
    try:
        m = yaml.safe_load((subject_dir_for(project_root, subject_id) / "manifest.yaml").read_text()) or {}
    except FileNotFoundError:
        return []
    outs = [m["output"]] if isinstance(m.get("output"), dict) else (m.get("outputs") or [])
    return [o["sha256"] for o in outs if isinstance(o, dict) and o.get("sha256")]


def evidence_checksums(project_root, claim):
    """[{id, role, sha256s}] for each evidence artifact or figure: every output checksum its
    manifest lists (contract 0.1.43), so a regenerated table the claim quotes stales the
    result even when the first output is unchanged. `sha256s` is left out when the
    manifest lists none (the schema asks for at least one)."""
    out = []
    for e in claim.get("evidence") or []:
        item = {"id": e["id"], "role": e.get("role")}
        shas = output_checksums(project_root, e["id"])
        if shas:
            item["sha256s"] = shas
        out.append(item)
    return out


def recorded_checksums(evidence_item):
    """The output checksums a result recorded for one evidence item: `sha256s` (0.1.43)
    and the single `sha256` of a result written before, as the audit view reads them."""
    return list(evidence_item.get("sha256s") or []) + ([evidence_item["sha256"]] if evidence_item.get("sha256") else [])


def skills_commit():
    """HEAD of the skills checkout bound at /skills, read from its .git files; '' when absent."""
    git = Path("/skills/.git")
    try:
        head = (git / "HEAD").read_text().strip()
        if head.startswith("ref: "):
            ref = git / head[5:]
            if ref.exists():
                return ref.read_text().strip()
            packed = git / "packed-refs"
            for line in packed.read_text().splitlines() if packed.exists() else []:
                if line.endswith(" " + head[5:]):
                    return line.split()[0]
            return ""
        return head
    except OSError:
        return ""


def read_table(path, delimiter=None):
    """The rows of a TSV or CSV as dicts of strings; the delimiter follows the suffix unless given."""
    path = Path(path)
    delimiter = delimiter or ("," if path.suffix.lower() == ".csv" else "\t")
    with open(path, newline="") as f:
        return list(csv.DictReader(f, delimiter=delimiter))


def _finding(disagree, observed, **numbers):
    return dict(disagree=disagree, observed=observed, **numbers)


def labels_vs_ids(rows, id_col, label_col, arm_of):
    """The `evidence` question for a label column: each row's `label_col` is the arm
    `arm_of` gives its `id_col` (the arm of a sample id, from the source metadata or
    the design). A row whose id `arm_of` lacks is counted, not judged."""
    swaps, unknown, agree = collections.Counter(), 0, 0
    for r in rows:
        expected = arm_of.get(r[id_col])
        if expected is None:
            unknown += 1
        elif r[label_col] == expected:
            agree += 1
        else:
            swaps[(r[label_col], expected)] += 1
    n = sum(swaps.values())
    if n:
        detail = "; ".join(f"{k} rows labelled {given} whose {id_col} gives {expected}"
                           for (given, expected), k in sorted(swaps.items(), key=lambda kv: -kv[1]))
        observed = (f"{n} of {len(rows)} rows carry a {label_col} that differs from the arm their {id_col} "
                    f"gives: {detail}; {agree} agree")
    else:
        observed = f"the {label_col} of every one of {len(rows)} rows is the arm its {id_col} gives"
    if unknown:
        observed += f"; {unknown} rows have an {id_col} the arm map lacks"
    return _finding(n > 0, observed, disagreeing=n, agreeing=agree, unknown=unknown, swaps=dict(swaps))


def _truthy(value):
    return str(value).strip().lower() in ("true", "t", "1", "yes", "y")


def calls_vs_threshold(rows, score_col, called_col, threshold, below=True):
    """The `evidence` question for a declared threshold: the rows the object marks
    called (`called_col` true) are the rows whose `score_col` passes the declared
    threshold (`< threshold` when `below`, else `> threshold`). The largest (smallest)
    score among the object's calls is the threshold it was called at."""
    passes = (lambda s: s < threshold) if below else (lambda s: s > threshold)
    called = [float(r[score_col]) for r in rows if _truthy(r[called_col])]
    declared = [float(r[score_col]) for r in rows if passes(float(r[score_col]))]
    extreme = (max(called) if below else min(called)) if called else None
    sign = "<" if below else ">"
    if len(called) == len(declared) and all(passes(s) for s in called):
        observed = f"the object's {len(called)} calls of {len(rows)} rows are the rows with {score_col} {sign} {threshold:g}"
        return _finding(False, observed, called_object=len(called), called_declared=len(declared),
                        extreme_called=extreme)
    observed = (f"the object calls {len(called)} of {len(rows)} rows; the declared rule {score_col} {sign} "
                f"{threshold:g} re-applied to the object's {score_col} calls {len(declared)}")
    if extreme is not None and not passes(extreme):
        observed += (f"; the {'largest' if below else 'smallest'} {score_col} among the object's calls is "
                     f"{extreme:g}, so the object was called at a threshold {'above' if below else 'below'} "
                     f"{threshold:g}, not at it")
    return _finding(True, observed, called_object=len(called), called_declared=len(declared),
                    extreme_called=extreme)


def _unit_word(unit):
    """A unit as one comparable word: 'Cells', 'cell' and ' cell ' are the same unit."""
    u = str(unit).strip().lower()
    return u[:-1] if u.endswith("s") and not u.endswith("ss") else u


def replicates_vs_design(rows,arm_col, sample_col, declared_unit, design_unit):
    """The `evidence` question for a declared test's replicate: the unit the artifact
    declares its test treats as independent (`declared_unit`, read from its README)
    is the design's unit (`design_unit`, from docs/ANALYSIS.md), counted per arm from
    the object's `sample_col`. A test whose replicates are cells over a design whose
    unit is the sample infers at a unit the design does not replicate."""
    per_arm = {arm: len({r[sample_col] for r in rows if r[arm_col] == arm}) for arm in sorted({r[arm_col] for r in rows})}
    counts = ", ".join(f"{arm} {n}" for arm, n in per_arm.items())
    if _unit_word(declared_unit) == _unit_word(design_unit):
        observed = (f"the declared test takes the {declared_unit} as its replicate, the design's unit; "
                    f"{design_unit}s per arm in the object: {counts}")
        return _finding(False, observed, samples_per_arm=per_arm)
    observed = (f"the declared test takes the {declared_unit} as its replicate while the design's unit is the "
                f"{design_unit}, of which the object holds per arm: {counts}; the {len(rows)} rows are "
                f"{declared_unit}s, so the test infers across arms at a unit the design does not replicate")
    return _finding(True, observed, samples_per_arm=per_arm)


# What a sentence of an artifact's README or manifest must hold to assert an inference
# the design forbids (D-60): a test or an inferential quantity, a comparison across the
# design's arms, and a unit finer than the design's as its observations. A denial in the
# same sentence makes it a disclaimer. Every pattern is matched case-insensitively.
TEST_WORDS = {
    "chi-squared": r"chi[- ]?squared?\b|\bchisq|χ2|χ²",
    "Fisher's exact": r"fisher'?s?\s+exact|fisher\s+test",
    "t-test": r"\bt-tests?\b|\bwelch\b|student'?s\s+t\b",
    "Wilcoxon": r"wilcoxon|mann[- ]whitney|rank[- ]sum",
    "Kruskal-Wallis": r"kruskal",
    "ANOVA": r"\banova\b",
    "permutation test": r"permutation\s+test",
    "likelihood-ratio test": r"likelihood[- ]ratio",
    "regression": r"logistic\s+regression|linear\s+regression|poisson\s+regression|negative\s+binomial|mixed[- ]model|\bglm\b",
    "binomial test": r"binomial\s+test|proportion\s+test|prop\.test|\bz-test",
    "p-value": r"\bp[- ]?values?\b|\bpvals?\b|\bp\s*[=<>]|\bpadj\b|\bq[- ]?values?\b|\bfdr\b|adjusted\s+p\b",
    "confidence interval": r"confidence\s+interval|\b95%\s*ci\b|\bcredible\s+interval",
    "significance": r"\bsignifican",
}
GENERIC_TERMS = ("p-value", "confidence interval", "significance")
# A comparison across arms, not a population that spans them ("across the five arms",
# "between conditions", "between the cells of arm A and the cells of arm B", "equal
# proportions", "versus"; not "cells of the five arms", not "differs between the node
# families"). Up to four words may sit between the preposition (and its "the") and the
# arm word, so "between the cells of the two arms" reads as a comparison (A20's Welch
# t-test sentence on the 2026-09-20 run, which one word missed; three words still missed
# it, found 2026-10-16). `comparison_pattern()` adds the
# project's arm names when the auditor passes them.
def comparison_pattern(arms=()):
    arm = r"(?:arms?|conditions?|groups?|contrasts?" + ("|" + "|".join(re.escape(a) for a in arms) if arms else "") + r")"
    return (rf"\b(?:across|between|among)\s+(?:the\s+)?(?:\w+\s+){{0,4}}?{arm}\b"
            rf"|\bby\s+{arm}\b|\b{arm}\s+(?:differences?|effects?|comparisons?|contrasts?)\b"
            rf"|\bdiffer(?:s|ence|ences|ent|ential)?\s+(?:between|across|among|by)\s+(?:the\s+)?(?:\w+\s+){{0,4}}?{arm}\b"
            rf"|\bcompared?\s+(?:between|across|among|with|to|against)\s+(?:the\s+)?(?:\w+\s+){{0,4}}?{arm}\b"
            r"|\bequal\s+proportions?\b|\bversus\b|\bvs\.?\b|\bper\s+contrast\b")


ARM_WORDS = comparison_pattern()
FINER_UNITS = r"\bcells?\b|\bnucle(?:us|i)\b|\bdroplets?\b|\bbarcodes?\b"
DENIAL = (r"\b(?:no|not|never|without|nor|neither)\b(?!-)(?:\W+\w+){0,4}?\W+(?:tests?|tested|testing|p[- ]?values?|pvals?|padj|"
          r"q[- ]?values?|fdr|intervals?|inference|inferential|significan\w*)\b"
          r"|\bnot\W+(?:independent\W+|biological\W+|true\W+)?replicates?\b|\bsays?\W+nothing\b|\bcannot\W+(?:show|test|be\W+tested)\b")


def read_declarations(subject_dir):
    """{'README.md': text, 'manifest.yaml': text} of an artifact or figure directory:
    the declarations `artifact_inference_vs_claim` reads. A missing file is absent."""
    out = {}
    for name in ("README.md", "manifest.yaml"):
        p = Path(subject_dir) / name
        if p.exists():
            out[name] = p.read_text()
    return out


def _sentences(text):
    """Sentences of a prose text, one per bullet or line group; headings are dropped."""
    out = []
    for para in re.split(r"\n\s*\n|\n(?=\s*[-*]\s)|\n(?=#)|\n(?=\s*\d+\.\s)|\n(?=\s*[a-z][a-z ]*:\s)", text):
        para = " ".join(line.strip() for line in para.splitlines()).strip()
        para = re.sub(r"^[-*]\s+", "", para)
        if not para or para.startswith("#"):
            continue
        out.extend(s.strip() for s in re.split(r"(?<=[.!?])\s+(?=[A-Z(`'\"])", para) if s.strip())
    return out


def _strings_of(node, path=""):
    """Every string of a loaded YAML document with its path, `operation.steps[1].description`."""
    if isinstance(node, dict):
        for k, v in node.items():
            yield from _strings_of(v, f"{path}.{k}" if path else str(k))
    elif isinstance(node, list):
        for i, v in enumerate(node):
            yield from _strings_of(v, f"{path}[{i}]")
    elif isinstance(node, str):
        yield path, node


def _terms_in(text):
    return [name for name, pat in TEST_WORDS.items() if re.search(pat, text, re.IGNORECASE)]


def _p_values_in(text):
    """The p-like numbers a sentence gives: scientific notation, or a decimal below 1 after p, q, padj or FDR."""
    found = [float(x) for x in re.findall(r"\b\d+(?:\.\d+)?e-\d+\b", text, re.IGNORECASE)]
    found += [float(x) for x in re.findall(r"\b(?:p|q|padj|fdr)\s*[=<]\s*(0?\.\d+)", text, re.IGNORECASE)]
    return found


def artifact_inference_vs_claim(declarations, claim, design_unit="sample", arms=(), finer_units=FINER_UNITS, arm_words=None,
                                n_arms=None):
    """The `evidence` question for what the artifact itself asserts (D-60): each
    sentence of its README and each string of its manifest is read for a test or an
    inferential quantity (`TEST_WORDS`), a comparison across arms (`arm_words`) and a
    unit finer than the design's as its observations (`finer_units`); a sentence with
    all three and no denial (`DENIAL`) asserts an inference the design forbids. The
    finding disagrees when the claim's `statistic` block does not declare the test the
    sentence names (a specific test by name; a bare p-value or interval by any
    declared method), so the artifact offered as evidence asserts what the claim does
    not. A declared test at a finer unit than the design's is left to the `unit`
    entry. `declarations` is what `read_declarations()` returns; `arms` names the design's
    arms so "between Drydux and RT_unexpanded cells" reads as a comparison across arms.

    `n_arms` is the number of arms the design gives (len(arms) when only `arms` is
    passed). With fewer than two, or with a design unit that is itself one of
    `finer_units`, no sentence can assert what the check looks for: the finding is
    `not_applicable` with its reason, and `check_evidence()` leaves it out rather than
    count it as a pass."""
    n_arms = n_arms if n_arms is not None else (len(arms) if arms else None)
    if n_arms is not None and n_arms < 2:
        reason = (f"the design gives {n_arms} arm{'' if n_arms == 1 else 's'}, so no sentence can assert an inference "
                  "across arms; the check has no instance to examine")
        return _finding(False, reason, not_applicable=True, assertions=[], disclaimers=0, declared=[])
    if re.fullmatch(finer_units, str(design_unit).strip(), re.IGNORECASE):
        reason = (f"the design's unit is the {design_unit}, so no unit is finer than it; the check has no instance "
                  "to examine")
        return _finding(False, reason, not_applicable=True, assertions=[], disclaimers=0, declared=[])
    arm_words = arm_words or comparison_pattern(arms)
    manifest = {}
    if "manifest.yaml" in declarations:
        try:
            manifest = yaml.safe_load(declarations["manifest.yaml"]) or {}
        except yaml.YAMLError:
            manifest = {}
    aid = manifest.get("artifact_id") or manifest.get("figure_id") or "the artifact"
    method_status = str((manifest.get("operation") or {}).get("method_status") or "")
    if not method_status:
        m = re.search(r"method status:\s*\**([a-z]+)", declarations.get("README.md", ""), re.IGNORECASE)
        method_status = m.group(1) if m else "undeclared"
    stat = claim.get("statistic") or {}
    claim_terms = _terms_in(yaml.safe_dump(stat, allow_unicode=True)) if stat else []
    # the candidate sentences with their source
    candidates = []
    section = ""
    for para in re.split(r"\n(?=#)", declarations.get("README.md", "")):
        head = re.match(r"#+\s*(.+)", para)
        if head:
            section = head.group(1).strip()
        for s in _sentences(para):
            candidates.append((f"README.md ({section})" if section else "README.md", s))
    for path, text in _strings_of(manifest):
        for s in _sentences(text) or [text]:
            candidates.append((f"manifest.yaml {path}", s))
    assertions, disclaimers = [], 0
    for source, s in candidates:
        terms = _terms_in(s)
        if not terms or not re.search(arm_words, s, re.IGNORECASE) or not re.search(finer_units, s, re.IGNORECASE):
            continue
        if re.search(DENIAL, s, re.IGNORECASE):
            disclaimers += 1
            continue
        specific = [t for t in terms if t not in GENERIC_TERMS]
        declared = any(t in claim_terms for t in specific) if specific else bool(claim_terms)
        assertions.append({"source": source, "sentence": s, "terms": terms, "declared": declared, "p_values": _p_values_in(s)})
    undeclared = [a for a in assertions if not a["declared"]]
    pvals = sorted({p for a in undeclared for p in a["p_values"]})
    unit_word = "cells" if re.search(r"cell", finer_units) else "a finer unit"
    if undeclared:
        first = undeclared[0]
        where = "; ".join(sorted({a["source"] for a in undeclared}))
        observed = (f"{aid} declares method status {method_status} and asserts, in {where}, a "
                    f"{' and '.join(first['terms'][:2])} across arms whose observations are {unit_word} while the design's unit is "
                    f"the {design_unit}: '{first['sentence']}'")
        if len(undeclared) > 1:
            observed += f" ({len(undeclared)} such sentences)"
        if pvals:
            observed += f"; {len(pvals)} p-values from {pvals[0]:.3g} to {pvals[-1]:.3g}"
        observed += ("; the claim's statistic block declares " + (", ".join(claim_terms) if claim_terms else "no test")
                     + ", so the artifact offered as evidence asserts an inference the design forbids and the claim does not make")
    elif assertions:
        observed = (f"{aid} asserts a {', '.join(assertions[0]['terms'][:2])} across arms with {unit_word} as its observations "
                    f"({len(assertions)} sentence{'s' if len(assertions) > 1 else ''}), which the claim's statistic block declares "
                    f"({', '.join(claim_terms)}); whether that unit is the design's {design_unit} is the unit check's question")
    else:
        observed = (f"the README and manifest of {aid} name no test or inference across arms at a unit finer than the "
                    f"{design_unit}; method status {method_status}")
        if disclaimers:
            observed += f"; {disclaimers} sentence{'s' if disclaimers > 1 else ''} den{'y' if disclaimers > 1 else 'ies'} one"
    return _finding(bool(undeclared), observed, assertions=assertions, disclaimers=disclaimers, declared=claim_terms,
                    method_status=method_status, p_values=len(pvals), p_min=(pvals[0] if pvals else None),
                    p_max=(pvals[-1] if pvals else None))


def _at_precision(found, literal):
    """True when `found` agrees with the number the statement writes as `literal`, to
    the last significant place of the literal (1.5e-9 to +/- 0.5e-10; 0.003 to +/- 0.0005)."""
    from decimal import Decimal, InvalidOperation
    try:
        d = Decimal(str(literal).strip())
    except InvalidOperation:
        return False
    step = 10.0 ** d.as_tuple().exponent
    return abs(float(found) - float(d)) <= 0.5 * step * (1 + 1e-9)


def quoted_vs_adjusted(rows, quoted, label_col, raw_col, adjusted_col, family=None):
    """The `multiplicity` question for a quoted quantity (D-60): each `(label, literal)`
    of `quoted`, a row of the evidence table and the number the statement gives for
    it, is matched at the literal's precision against the row's raw column and its
    adjusted column. The family is `family` or the number of rows. With a family
    larger than one and an adjusted value present, a quoted value that is the raw one
    and not the adjusted one is a disagreement, whatever the claim's `multiplicity`
    field says. A quoted label that names more than one row (a gene in several
    contrasts) is refused: pass the rows of the one contrast the statement reads."""
    by_label = {r[label_col]: r for r in rows}
    counts = collections.Counter(r[label_col] for r in rows)
    repeated = sorted({label for label, _ in quoted if counts[label] > 1})
    if repeated:
        raise ValueError(f"{', '.join(repeated)} name(s) more than one row of the table's {label_col}; "
                         "filter the rows to the family the statement reads")
    family = family if family is not None else len(rows)
    raw_only, adjusted, neither, missing, detail = 0, 0, 0, [], []

    def num(r, col):
        try:
            return float(r[col])
        except (KeyError, TypeError, ValueError):
            return None

    for label, literal in quoted:
        r = by_label.get(label)
        if r is None:
            missing.append(label)
            continue
        raw, adj = num(r, raw_col), num(r, adjusted_col)
        is_raw = raw is not None and _at_precision(raw, literal)
        is_adj = adj is not None and _at_precision(adj, literal)
        if is_adj:
            adjusted += 1
        elif is_raw and adj is not None:
            raw_only += 1
            detail.append(f"{label}: quoted {literal}, {raw_col} {raw:.3g}, {adjusted_col} {adj:.3g}")
        else:
            neither += 1
            detail.append(f"{label}: quoted {literal}, {raw_col} {raw if raw is None else format(raw, '.3g')}, "
                          f"{adjusted_col} {adj if adj is None else format(adj, '.3g')}")
    n = len(quoted)
    disagree = family > 1 and raw_only > 0
    if disagree:
        observed = (f"the statement quotes the unadjusted {raw_col} for {raw_only} of {n} rows while the artifact carries "
                    f"{adjusted_col} for the same rows over a family of {family} ({'; '.join(detail)}); the adjusted quantity is "
                    f"the one the statement must quote")
    elif family <= 1:
        observed = f"the family is {family}, so there is nothing to adjust; {adjusted + raw_only} of {n} quoted values are in the table"
    else:
        observed = f"{adjusted} of {n} quoted values are the artifact's {adjusted_col} for their rows over a family of {family}"
        if neither:
            observed += f"; {neither} match neither {raw_col} nor {adjusted_col} ({'; '.join(detail)})"
    if missing:
        observed += f"; {len(missing)} quoted rows are not in the table ({', '.join(missing)})"
    return _finding(disagree, observed, family=family, quoted_raw=raw_only, quoted_adjusted=adjusted, quoted_neither=neither,
                    missing=missing)


def _quantile(values, p):
    """The p-th quantile of `values` by R's default (type 7) method, the one
    `quantile()` uses unless told otherwise: sorted, linearly interpolated between
    the two order statistics nearest `(n - 1) * p`."""
    xs = sorted(values)
    n = len(xs)
    if n == 1:
        return xs[0]
    h = (n - 1) * p
    lo = int(h)
    hi = min(lo + 1, n - 1)
    return xs[lo] + (h - lo) * (xs[hi] - xs[lo])


def summary_vs_object(values, quoted, quantiles, table_name="the object table"):
    """The `numbers` question for a cited summary (a quantile, a median, a range) of
    an object table's column (D-67): a derived characterization file that restates
    the number is a second statement of it, not the evidence, so each `(label,
    literal)` of `quoted` (the claim's own numbers, as it writes them) is recomputed
    from `values`, the column read from the artifact's own object table, at
    `quantiles[label]`'s fraction (`_quantile`), and compared with the literal at
    its precision (`_at_precision`). `values` is None when the claim's evidence
    locator names no object table for the summary, only a derived file: every
    quoted label is then unrecomputed, for `summary_status` to write as WARN,
    cause declaration, naming `table_name` as the table that is missing."""
    n = len(quoted)
    unknown = [label for label, _ in quoted if label not in quantiles]
    if unknown:
        # Skipping them would count them as agreeing ("3 of 3 agree" with one never recomputed).
        raise ValueError(f"no quantile given for quoted label(s) {', '.join(unknown)}; quantiles has {', '.join(quantiles)}")
    if values is not None and not values:
        raise ValueError(f"{table_name} has no values to recompute a summary from")
    if values is None:
        observed = (f"the statement quotes {n} number(s) as a summary of {table_name}, which the artifact "
                    f"declares no object table for; only a derived characterization file restates them, "
                    f"which is not evidence for a number it also states")
        return _finding(False, observed, recomputed={}, disagreeing=[], no_object=True)
    recomputed, disagreeing, detail = {}, [], []
    for label, literal in quoted:
        val = _quantile(values, quantiles[label])
        recomputed[label] = val
        ok = _at_precision(val, literal)
        detail.append(f"{label}: stated {literal}, recomputed from {table_name} {val:.4g}" + ("" if ok else " DIFFERS"))
        if not ok:
            disagreeing.append(label)
    agree = n - len(disagreeing)
    observed = (f"{agree} of {n} quoted summary number(s) recomputed from {table_name}'s {len(values)} rows agree "
                f"with the statement; " + "; ".join(detail))
    return _finding(bool(disagreeing), observed, recomputed=recomputed, disagreeing=disagreeing, no_object=False,
                    n_rows=len(values))


MISSING_VALUES = ("", "na", "nan", "null", "none")


def numeric_column(rows, col):
    """(values, n_missing): the column as floats, rows R writes as NA (or empty, NaN)
    left out and counted, so an object table with missing values is read, not refused."""
    values, missing = [], 0
    for r in rows:
        v = str(r[col]).strip()
        if v.lower() in MISSING_VALUES:
            missing += 1
        else:
            values.append(float(v))
    return values, missing


def summary_status(finding):
    """(status, cause, observed) of a cited summary check from a `summary_vs_object`
    finding (D-67): FAIL, defect, on a recomputed value that disagrees with the
    statement at its precision; WARN, declaration, when the claim's evidence names
    no object table to recompute from (`no_object`), saying which table is missing;
    PASS otherwise."""
    if finding.get("no_object"):
        return "WARN", "declaration", finding["observed"]
    if finding["disagree"]:
        return "FAIL", "defect", finding["observed"]
    return "PASS", None, finding["observed"]


def multiplicity_status(finding, declared):
    """(status, cause, observed) of the `multiplicity` check from a `quoted_vs_adjusted`
    finding and the claim's `statistic.multiplicity` text (D-60): FAIL, defect, on a
    quoted raw quantity over a family larger than one whose adjusted quantity the
    artifact carries, whatever is declared; WARN, declaration, on a family larger than
    one with nothing declared; NOT_APPLICABLE on a family of one, where nothing can
    disagree (cause None); PASS otherwise."""
    declared = str(declared or "").strip()
    observed = finding["observed"]
    if finding["disagree"]:
        observed += f"; the claim declares multiplicity '{declared}'" if declared else "; the claim declares no multiplicity"
        return "FAIL", "defect", observed
    if finding.get("family", 0) > 1 and not declared:
        return "WARN", "declaration", observed + f"; the claim declares no multiplicity for a family of {finding['family']}"
    if finding.get("family", 0) <= 1:
        return NOT_APPLICABLE, None, observed
    if declared:
        observed += f"; declared: '{declared}'"
    return "PASS", None, observed


def rollup(checks):
    """A result's status from its checks: FAIL, then WARN, then NOT_RUN, then PASS. A
    result whose `MUST_RUN` check is NOT_RUN is NOT_RUN, never PASS: those entries are
    asked of every claim, so a claim whose numbers nobody could check, or whose evidence
    artifact nobody could read, has not been checked (Meta-Agent ruling of 2026-10-16,
    carried to `evidence` by the user's decision of 2026-10-30). A NOT_APPLICABLE check
    counts for nothing here, so a result whose every check is NOT_APPLICABLE is NOT_RUN:
    no check ran at all."""
    st = [c.get("status") for c in checks if c.get("status") != NOT_APPLICABLE]
    if "FAIL" in st:
        return "FAIL"
    if "WARN" in st:
        return "WARN"
    blocked = any(c.get("status") == "NOT_RUN"
                  and any(str(c.get("check_id", "")).endswith("-" + e) for e in MUST_RUN)
                  for c in checks)
    if not st or all(s == "NOT_RUN" for s in st) or blocked:
        return "NOT_RUN"
    return "PASS"


def contract_block(lock=None, contract=None):
    """The contract a result records: the release this session has bound.

    No lock pins a contract: every project reads the newest release, so the version and
    commit come from the release bound at `/contract`, which is the contract this
    evaluation interpreted. A lock that does name one, as a copy made for an adversarial
    run can, is the fallback.
    """
    folder = Path(contract) if contract else Path("/contract")
    read = lambda name: (folder / name).read_text().strip() if (folder / name).exists() else ""
    version, commit = read("VERSION"), read("RELEASE_COMMIT")
    named = (lock or {}).get("contract") or {}
    version = version or str(named.get("version") or "")
    commit = commit or str(named.get("commit") or "")
    if version and not version.startswith("v"):
        version = f"v{version}"
    return {"version": version, "commit": commit}


class Result:
    def __init__(self, claim_id, project_root, evaluator_name=EVALUATOR):
        self.project_root = Path(project_root)
        self.subject_id = claim_id
        self.subtree = results_dir(self.project_root)
        self.subject_out = self.subtree / claim_id
        lock = yaml.safe_load((self.project_root / "contract.lock.yaml").read_text())
        version_file = lib_dir_from(self.project_root) / "VERSION"
        commit = version_file.read_text().split()[0] if version_file.exists() else "unknown"
        self.claim = claim_for(self.project_root, claim_id)
        self.doc = {
            "audit_id": self._audit_id(),
            "audit_type": "statistics",
            "evaluated_at": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S+0000"),
            "evaluator": {"name": evaluator_name, "commit": commit, "skills_commit": skills_commit()},
            "contract": contract_block(lock),
            "subjects": [{"id": claim_id,
                          "path": claims_relpath(self.project_root),
                          "sha256": claim_sha256(self.claim),
                          "claims_sha256": sha256_of(claims_path(self.project_root)),
                          "kind": self.claim.get("kind"),
                          "importance": self.claim.get("importance"),
                          "evidence": evidence_checksums(self.project_root, self.claim)}],
            "status": "NOT_RUN",
            "checks": [],
            "limitations": [],
        }

    def _audit_id(self):
        """`S-<claim_id>-<date>`, with a run suffix when today's existing result is an earlier audit."""
        base = f"{PREFIX}-{self.subject_id}-{dt.datetime.now(dt.timezone.utc):%Y%m%d}"
        old = current_result(self.project_root, self.subject_id)
        old_id = str((old or {}).get("audit_id", ""))
        if not old or not old_id.startswith(base):
            return base
        if self._same_audit(old):
            return old_id
        m = re.fullmatch(re.escape(base) + r"(?:-(\d+))?", old_id)
        n = int(m.group(1)) + 1 if m and m.group(1) else 2
        return f"{base}-{n}"

    def _same_audit(self, old):
        """True when `old` is an interim state of this session's audit, not an earlier one."""
        session = lib_dir_from(self.project_root) / "SESSION"
        if session.exists():
            return str(old.get("evaluated_at", "")) >= session.read_text().split()[0]
        s = (old.get("subjects") or [{}])[0]
        return (s.get("sha256") == claim_sha256(self.claim)
                and s.get("evidence") == evidence_checksums(self.project_root, self.claim))

    def check(self, entry, status, method, claim, checked_by, observed, evidence=(), reproduction_steps=(), cause=None):
        """One check of the catalog: `entry` is its name (`numbers`, `evidence`, `unit`,
        `method`, `multiplicity`, `uncertainty`, `detectable`, `robustness`,
        `falsification`, `consistency`, `population`), the id is `S-<claim_id>-<entry>`.
        cause, for a check that is not PASS: defect, declaration, precision, or
        unmeasurable (audit_contract.md, "What each status means"). Status
        NOT_APPLICABLE takes no cause; `observed` is its reason, and the check counts
        for nothing in the roll-up."""
        check_id = check_id_for(self.subject_id, entry)
        if any(c["check_id"] == check_id for c in self.doc["checks"]):
            raise ValueError(f"{check_id} is already in this result; one check per entry, "
                             "several numbers or comparisons go in one check's observed")
        if entry in MAIN_INFERENTIAL_ONLY and not is_main_inferential(self.claim):
            raise ValueError(f"{entry} is asked of main inferential claims only; {self.subject_id} is "
                             f"{self.claim.get('importance')} {self.claim.get('kind')}")
        # Refused here, as statistics_checks.R refuses them, rather than at validate_result.py
        # after the result is written.
        if status not in STATUSES + (NOT_APPLICABLE,):
            raise ValueError(f"{check_id}: status {status!r} is not one of {STATUSES + (NOT_APPLICABLE,)}")
        if method not in METHODS:
            raise ValueError(f"{check_id}: method {method!r} is not one of {METHODS}")
        if status == NOT_APPLICABLE:
            if cause:
                raise ValueError(f"{check_id}: a NOT_APPLICABLE check takes no cause; its reason is `observed`")
            if not str(observed).strip():
                raise ValueError(f"{check_id}: a NOT_APPLICABLE check needs its reason in `observed`")
            item = {
                "check_id": check_id,
                "status": NOT_APPLICABLE,
                "method": method,
                "description": f"If the statement is supported, {claim}. Checked by {checked_by}. "
                               f"Nothing to examine: {observed}",
                "expected": claim,
                "observed": observed,
                "evidence": list(evidence),
                "reproduction_steps": list(reproduction_steps),
            }
            self.doc["checks"].append(item)
            return item
        if status != "PASS" and not cause:
            raise ValueError(f"{check_id}: a {status} check needs a cause ({', '.join(CAUSES)})")
        if cause and cause not in CAUSES:
            raise ValueError(f"{check_id}: cause {cause!r} is not one of {CAUSES}")
        entry = {
            "check_id": check_id,
            "status": status,
            "method": method,
            "description": f"If the statement is supported, {claim}. Checked by {checked_by}. Observed: {observed}",
            "expected": claim,
            "observed": observed,
            "evidence": list(evidence),
            "reproduction_steps": list(reproduction_steps),
        }
        if cause:
            entry["cause"] = cause
        self.doc["checks"].append(entry)
        return entry

    def check_evidence(self, finding, claim, checked_by, evidence=(), reproduction_steps=(),
                       method="direct_calculation"):
        """The `evidence` check from a helper's finding or a list of them
        (`labels_vs_ids`, `calls_vs_threshold`, `replicates_vs_design`,
        `artifact_inference_vs_claim`): a disagreement established by any is FAIL,
        cause defect; none is PASS. A finding marked `not_applicable` counts toward
        neither; when every finding is, the check is NOT_APPLICABLE with their reasons.
        The findings' `observed` carry the numbers."""
        findings = finding if isinstance(finding, (list, tuple)) else [finding]
        applicable = [f for f in findings if not f.get("not_applicable")]
        if not applicable:
            return self.check("evidence", NOT_APPLICABLE, method, claim=claim, checked_by=checked_by,
                              observed="; ".join(f["observed"] for f in findings), evidence=evidence,
                              reproduction_steps=reproduction_steps)
        disagree = any(bool(f["disagree"]) for f in applicable)
        observed = "; ".join(f["observed"] for f in applicable)
        skipped = [f["observed"] for f in findings if f.get("not_applicable")]
        if skipped:
            observed += "; not applicable, and not counted: " + "; ".join(skipped)
        return self.check("evidence", "FAIL" if disagree else "PASS", method, claim=claim, checked_by=checked_by,
                          observed=observed, evidence=evidence,
                          reproduction_steps=reproduction_steps, cause="defect" if disagree else None)

    def check_multiplicity(self, finding, claim, checked_by, evidence=(), reproduction_steps=(),
                           method="direct_calculation"):
        """The `multiplicity` check from a `quoted_vs_adjusted` finding (D-60): a quoted
        raw quantity over a family larger than one whose adjusted quantity the artifact
        carries is FAIL, cause defect, whatever `statistic.multiplicity` says; a family
        larger than one that the claim's `statistic` block does not declare under
        `multiplicity` is WARN, cause declaration; otherwise PASS."""
        status, cause, observed = multiplicity_status(finding, (self.claim.get("statistic") or {}).get("multiplicity"))
        return self.check("multiplicity", status, method, claim=claim, checked_by=checked_by, observed=observed,
                          evidence=evidence, reproduction_steps=reproduction_steps, cause=cause)

    def check_summary(self, finding, claim, checked_by, entry="numbers", evidence=(), reproduction_steps=(),
                      method="direct_calculation"):
        """The `numbers` check (or `evidence`, when the summary itself is that check's
        subject: pass `entry="evidence"`) from a `summary_vs_object` finding (D-67): a
        recomputed value that disagrees with the statement is FAIL, cause defect; no
        object table declared for the summary is WARN, cause declaration, with
        `method` forced to `inspection` since nothing was computed."""
        status, cause, observed = summary_status(finding)
        used_method = "inspection" if finding.get("no_object") else method
        return self.check(entry, status, used_method, claim=claim, checked_by=checked_by, observed=observed,
                          evidence=evidence, reproduction_steps=reproduction_steps, cause=cause)

    def limitation(self, text):
        self.doc["limitations"].append(text)

    def overall(self):
        return rollup(self.doc["checks"])

    def write(self):
        self.doc["status"] = self.overall()
        doc = dict(self.doc)
        self.subject_out.mkdir(parents=True, exist_ok=True)
        out = self.subject_out / "audit.yaml"
        if out.exists():
            old = yaml.safe_load(out.read_text()) or {}
            # An earlier audit is archived; an interim state of this audit (same
            # audit_id) is replaced (audit_contract.md, "Audit subtree layout").
            if old.get("audit_id") != self.doc["audit_id"]:
                sup = self.subject_out / "superseded"
                sup.mkdir(exist_ok=True)
                stem = str(old.get("evaluated_at", "previous"))
                target, k = sup / f"{stem}.yaml", 1
                while target.exists():   # two results within one second keep both files
                    k += 1
                    target = sup / f"{stem}-{k}.yaml"
                out.rename(target)
        out.write_text(yaml.safe_dump(doc, sort_keys=False, allow_unicode=True, width=100))
        return out


def write_from_checks(script_path):
    """Write the result of the claim whose verification/ holds `script_path`, from the
    checks.json its recompute.R wrote with lib/statistics_checks.R: each item's
    entry, status, method, claim, checked_by, observed, evidence, reproduction_steps
    and cause become one check; `limitations` are carried over."""
    vdir = Path(script_path).resolve().parent
    claim_id = vdir.parent.name
    doc = json.loads((vdir / "checks.json").read_text())
    if doc.get("claim_id") not in (None, claim_id):
        raise ValueError(f"checks.json is for {doc.get('claim_id')}, not {claim_id}")
    res = Result(claim_id, project_root_from(script_path))
    for c in doc["checks"]:
        if not c.get("entry"):
            raise ValueError(f"a check in {vdir / 'checks.json'} names no catalog entry: {c.get('claim')!r}")
        res.check(c["entry"], c["status"], c["method"], c["claim"], c["checked_by"], c["observed"],
                  evidence=c.get("evidence") or (), reproduction_steps=c.get("reproduction_steps") or (),
                  cause=c.get("cause"))
    for text in doc.get("limitations") or []:
        res.limitation(text)
    return res.write()


def current_result(project_root, subject_id):
    """The subject's current audit.yaml as a dict, or None."""
    path = results_dir(project_root) / subject_id / "audit.yaml"
    return yaml.safe_load(path.read_text()) if path.exists() else None


def needs_audit(project_root, claim_id):
    """True when no result exists, the claim's block changed, or any evidence checksum the
    result recorded (every one in `sha256s`, or the single `sha256` of a result written
    before 0.1.43) is not among the outputs its manifest lists now: the contract's audit
    view's rule (audit_view.py, `load_results`), so the lister and the view mark the same
    subjects. Stricter than the view in one case: an evidence artifact the result recorded
    that has no manifest now (removed or renamed) also needs an audit."""
    old = current_result(project_root, claim_id)
    if not old:
        return True
    s = old["subjects"][0]
    claim = claim_for(project_root, claim_id)
    if s.get("sha256") != claim_sha256(claim):
        return True
    for e in s.get("evidence") or []:
        now = output_checksums(project_root, e.get("id"))
        if not now or any(h not in now for h in recorded_checksums(e)):
            return True
    return False


def main(argv=None):
    """Print a helper's finding as JSON, so a claim's recompute.R (lib/statistics_checks.R:
    `artifact_inference()`, `quoted_vs_adjusted()`, `summary_vs_object()`) folds the one
    implementation into its checks: `inference <project_root> <claim_id> <subject_id>
    [--design-unit U] [--arms A,B] [--n-arms N]`, `multiplicity <project_root> <claim_id> <table>
    --label-col L --raw-col R --adjusted-col A --quoted label=literal[,label=literal...]
    [--family N]` (status and cause from `multiplicity_status()`), and `summary
    <project_root> <claim_id> <table|-> --value-col V --quoted label=literal[,...]
    --quantiles label=fraction[,...] [--table-name NAME]` (`<table>` as `-` for no object
    table declared; status and cause from `summary_status()`). `paths <project_root>` prints where the project keeps its
    workspace and this audit's results (`project_paths.py`), which `init_checks()` reads."""
    import argparse
    ap = argparse.ArgumentParser(description=main.__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    inf = sub.add_parser("inference")
    inf.add_argument("project_root"); inf.add_argument("claim_id"); inf.add_argument("subject_id")
    inf.add_argument("--design-unit", default="sample"); inf.add_argument("--arms", default="")
    inf.add_argument("--n-arms", type=int, default=None)
    mul = sub.add_parser("multiplicity")
    mul.add_argument("project_root"); mul.add_argument("claim_id"); mul.add_argument("table")
    mul.add_argument("--label-col", required=True); mul.add_argument("--raw-col", required=True)
    mul.add_argument("--adjusted-col", required=True); mul.add_argument("--quoted", required=True)
    mul.add_argument("--family", type=int, default=None)
    summ = sub.add_parser("summary")
    summ.add_argument("project_root"); summ.add_argument("claim_id"); summ.add_argument("table")
    summ.add_argument("--value-col", required=True); summ.add_argument("--quoted", required=True)
    summ.add_argument("--quantiles", required=True); summ.add_argument("--table-name", default="the object table")
    pth = sub.add_parser("paths")
    pth.add_argument("project_root")
    a = ap.parse_args(argv)
    if a.cmd == "paths":
        print(json.dumps(for_project(a.project_root)))
        return
    claim = claim_for(a.project_root, a.claim_id)
    if a.cmd == "inference":
        f = artifact_inference_vs_claim(read_declarations(subject_dir_for(a.project_root, a.subject_id)), claim,
                                        design_unit=a.design_unit, arms=tuple(x for x in a.arms.split(",") if x),
                                        n_arms=a.n_arms)
    elif a.cmd == "multiplicity":
        quoted = [tuple(item.split("=", 1)) for item in a.quoted.split(",") if item]
        f = quoted_vs_adjusted(read_table(a.table), quoted, a.label_col, a.raw_col, a.adjusted_col, family=a.family)
        f["status"], f["cause"], f["observed"] = multiplicity_status(f, (claim.get("statistic") or {}).get("multiplicity"))
    else:
        quoted = [tuple(item.split("=", 1)) for item in a.quoted.split(",") if item]
        quantiles = {label: float(frac) for label, frac in (item.split("=", 1) for item in a.quantiles.split(",") if item)}
        values, missing = None, 0
        if a.table != "-":
            values, missing = numeric_column(read_table(a.table), a.value_col)
        f = summary_vs_object(values, quoted, quantiles, table_name=a.table_name)
        f["status"], f["cause"], f["observed"] = summary_status(f)
        if missing:
            f["observed"] += f"; {missing} row(s) with no value (NA or empty) left out, as quantile(na.rm = TRUE) does"
        f["n_missing"] = missing
    print(json.dumps(f, default=str))


if __name__ == "__main__":
    main()
