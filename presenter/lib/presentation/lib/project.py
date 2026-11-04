"""The project a build presents, given on the command line and never derived from this library's location.

The library lives in the presenter's own repository (/workspace/lib/presentation/) and the project it
builds for is bound elsewhere (/project in a session), so a path worked out from __file__ names the
wrong tree. Each builder takes `--project ROOT`, the directory that holds `contract.lock.yaml` and
the analysis workspace; where that workspace is inside the project is the project's own shape and is
resolved through the contract (`workspace_of` below), so a project with one folder per agent and one
with a single workspace are both built from the same call. The project's thin build scripts pass the
root (the Meta-Agent's item of 2026-10-23, "Move the deck builder into your own library").
"""
from pathlib import Path


def workspace_of(root):
    """The folder the analysis agent writes in this project, whichever shape it has.

    The contract owns the rule that tells the two shapes apart, in its `tools/paths.py`,
    and a session binds the contract at `/contract`, so it is asked there. Where it
    cannot be read (a test run outside a session, or a project pinning a contract older
    than 0.1.60), a project holding `analysis/output` is read as one folder per agent
    and anything else as one workspace, which is the same rule and what every project
    had before the second shape existed.
    """
    root = Path(root)
    paths = Path("/contract/tools/paths.py")
    if paths.is_file():
        import importlib.util
        spec = importlib.util.spec_from_file_location("contract_paths", paths)
        if spec and spec.loader:
            module = importlib.util.module_from_spec(spec)
            try:
                spec.loader.exec_module(module)
                return Path(module.workspace(str(root)))
            except Exception:
                pass
    return root / "analysis" / "output" if (root / "analysis" / "output").is_dir() else root / "workspace"


def presentations_of(root):
    """The folder this project's decks live in, whichever shape the project has.

    In a project with one workspace it is `workspace/presentations/`. In a project with one
    folder per agent it is the presenter's own output folder, because that is the one agent
    that writes it; the contract owns that mapping (`tools/paths.py`, `owned_dir`) and a
    session binds the contract at `/contract`, so it is asked there. Where it cannot be read,
    the presenter's folder is used in the per-agent shape and `workspace/presentations` in the
    other, which is the same rule.

    Taking `workspace_of(root) / "presentations"` instead reads the analysis agent's output
    folder in the per-agent shape, where no deck of this project lives.
    """
    root = Path(root)
    paths = Path("/contract/tools/paths.py")
    if paths.is_file():
        import importlib.util
        spec = importlib.util.spec_from_file_location("contract_paths", paths)
        if spec and spec.loader:
            module = importlib.util.module_from_spec(spec)
            try:
                spec.loader.exec_module(module)
                return Path(module.owned_dir(str(root), "presentations"))
            except Exception:
                pass
    if (root / "analysis" / "output").is_dir():
        return root / "presenter" / "output"
    return workspace_of(root) / "presentations"


def lock_of(root):
    """The project's `contract.lock.yaml`: at its root, where a session binds it, or in the
    `meta_data/` folder a project that keeps its own configuration there has it. Taking it
    from the workspace's parent reads `<project>/analysis/` in a project with one folder per
    agent, where there is none.

    A file with no bytes in it is passed over: a launch that binds the lock a project keeps in
    `meta_data/` can leave an empty file at the root (the Dotti project, 2026-11-02), and read
    as the lock it gives a build no contract path at all.
    """
    root = Path(root)
    for cand in (root / "contract.lock.yaml", root / "meta_data" / "contract.lock.yaml"):
        if cand.is_file() and cand.stat().st_size:
            return cand
    raise SystemExit(f"{root}: no contract.lock.yaml, at its root or in meta_data/")


def review_dir_of(root):
    """Where this project's Scientific Context Review writes, whichever shape it has: the
    review agent's own output folder where every agent has one, `workspace/scientific_context/`
    in a project with one workspace. The contract owns the mapping (`tools/paths.py`,
    `review_dir`); read from the workspace instead, a per-agent project's review reads as a
    review that rated nothing, and a deck's context slides then disagree with it."""
    root = Path(root)
    paths = Path("/contract/tools/paths.py")
    if paths.is_file():
        import importlib.util
        spec = importlib.util.spec_from_file_location("contract_paths", paths)
        if spec and spec.loader:
            module = importlib.util.module_from_spec(spec)
            try:
                spec.loader.exec_module(module)
                return Path(module.review_dir(str(root)))
            except Exception:
                pass
    if (root / "analysis" / "output").is_dir():
        return root / "science_context" / "output"
    return workspace_of(root) / "scientific_context"


# The agent that writes each audit where every agent has a folder. The contract owns this
# mapping (`tools/paths.py`, SUBTREE_AGENT) and is asked for it first; this is the same rule,
# for a build whose session does not bind the contract.
AUDIT_AGENT = {"rationale": "rationale", "reproducibility": "reproducibility",
               "transforms": "transformation_fidelity", "statistics": "statistics",
               "figures": "figure_fidelity"}


def _contract(name, *args):
    """Call `name` in the contract's `tools/paths.py`, which a session binds at `/contract`, or
    return None where it cannot be read: a test run outside a session, or a project pinning a
    contract older than 0.1.60. Every helper here falls back to the same rule the contract
    states, so a build works either way."""
    paths = Path("/contract/tools/paths.py")
    if not paths.is_file():
        return None
    import importlib.util
    spec = importlib.util.spec_from_file_location("contract_paths", paths)
    if not (spec and spec.loader):
        return None
    module = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(module)
        return getattr(module, name)(*(str(a) for a in args))
    except Exception:
        return None


def audit_dir_of(ws, subtree):
    """Where one audit's results are, given the analysis agent's workspace and the contract's own
    name for that audit (`rationale`, `reproducibility`, `transforms`, `statistics`, `figures`).

    In a project with one workspace it is `workspace/audit/<subtree>/`. In a project with one
    folder per agent each audit is in the output folder of the agent that wrote it, and the
    contract owns that mapping (`tools/paths.py`, `audit_dir`). The folder is named whether or
    not it exists, so an audit that has not run reads as one with no result.

    Read from the workspace alone in the per-agent shape, every audit result is missing: a deck's
    provenance tables then say no audit has run, and its independent-verification lines, which are
    read from the statistics and transformation results, are silently empty.
    """
    ws = Path(ws)
    told = _contract("audit_dir", ws, subtree)
    if told is not None:
        return Path(told)
    if ws.name == "output" and ws.parent.name == "analysis":
        return ws.parent.parent / AUDIT_AGENT.get(subtree, subtree) / "output"
    return ws / "audit" / subtree


def audit_record_dirs_of(ws):
    """[(the contract's name for an audit, its directory)] for every audit of this project, in the
    order the contract names them. The same mapping as `audit_dir_of`, for a reader that walks
    every audit rather than asking for one."""
    told = _contract("audit_record_dirs", ws)
    if told:
        return [(name, Path(d)) for name, d in told]
    ws = Path(ws)
    if ws.name == "output" and ws.parent.name == "analysis":
        return [(s, ws.parent.parent / a / "output") for s, a in sorted(AUDIT_AGENT.items())]
    audit = Path(ws) / "audit"
    found = sorted(d for d in audit.glob("*") if d.is_dir()) if audit.is_dir() else []
    return [(d.name, d) for d in found]


def take_project(argv, script, presentations=False):
    """Remove `--project ROOT` from argv (in place) and return the project's workspace directory,
    or `(workspace, presentations folder, project root)` with `presentations=True`.

    The second is asked for by every builder, because `workspace / "presentations"` is the
    analysis agent's output folder in a project with one folder per agent and holds none of
    that project's decks (`presentations_of`).

    Stops when the flag is missing or the directory does not hold a project, so a build never runs
    against a tree it guessed."""
    if "--project" not in argv:
        raise SystemExit(f"{script}: give the project root as --project ROOT "
                         "(the directory holding contract.lock.yaml and workspace/)")
    i = argv.index("--project")
    if i + 1 >= len(argv):
        raise SystemExit(f"{script}: --project needs a path")
    root = Path(argv[i + 1]).resolve()
    del argv[i:i + 2]
    ws = workspace_of(root)
    if not (root / "contract.lock.yaml").is_file() or not ws.is_dir():
        raise SystemExit(f"{script}: {root} is not a project root: it must hold "
                         f"contract.lock.yaml and the analysis workspace ({ws.name} of "
                         f"{ws.parent.name})")
    return (ws, presentations_of(root), root) if presentations else ws


def slide_text_dir(pres, decks, spec):
    """The folder under `pres` (a project's presentations/) whose slides.json the deck `spec` is built from.

    In order: the folder the deck names as `text` in decks.json; the deck's own folder, when it holds a
    slides.json; the folder of the project's `full` deck, whose text a subset deck shares (a
    collaborators deck takes its per-audience overrides from it). Never the first deck listed merely
    for being first: a project whose first deck is a figure pack would build every deck from the
    pack's text. Stops when none of these holds a slides.json."""
    tried = []
    if spec.get("text"):
        tried.append(pres / spec["text"])
    else:
        tried.append(pres / spec["dir"])
        full = [d for d in decks if d.get("audience") == "full" and d is not spec]
        if full:
            tried.append(pres / full[0].get("text", full[0]["dir"]))
    for d in tried:
        if (d / "slides.json").is_file():
            return d
    raise SystemExit(f"deck {spec.get('id')!r}: no slides.json in " + " or ".join(str(d) for d in tried)
                     + "; give the deck a `text` folder in decks.json")


def process_dir(pres, decks, spec):
    """The folder under `pres` whose process.json the deck `spec` reads: its own slide-text folder
    when that holds one, else the project's `full` deck's slide-text folder. The process table is
    written once, beside the full deck's slides.json (DIF-P01 in the deck-input-files skill), so a
    collaborators deck with slide text of its own still reads the full deck's table for the short
    names on its audit slide. Stops when neither folder holds a process.json."""
    tried = [slide_text_dir(pres, decks, spec)]
    full = [d for d in decks if d.get("audience") == "full" and d is not spec]
    if full:
        tried.append(slide_text_dir(pres, decks, full[0]))
    for d in tried:
        if (d / "process.json").is_file():
            return d
    raise SystemExit(f"deck {spec.get('id')!r}: no process.json in " + " or ".join(str(d) for d in tried)
                     + "; write it beside the full deck's slides.json")


def project_text(doc, key, where):
    """A piece of wording that belongs to the project rather than to the library, from decks.json's
    `project` block: the design caveat under a result, what an audit does not validate, the bundle's
    title. The library carries no project's wording, so a missing key stops the build with its name."""
    v = (doc.get("project") or {}).get(key)
    if v is None:
        raise SystemExit(f"{where}: decks.json gives no project.{key}; the library does not supply a "
                         "project's wording (see lib/presentation/README.md, \"Project wording\")")
    return v
