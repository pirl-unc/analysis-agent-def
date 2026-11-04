#!/usr/bin/env python3
"""Check a RAFT project assembled for a canine run before the user runs it.

The route of record (D-187) builds the project from the human LENS configuration, then
applies the canine parameter file with `raft update-parameters`. That command rewrites a
`main.nf` line only when the name is already there, and drops every other line without an
error. So a human value the canine file does not replace stays in `main.nf`, and RAF-M05
forbids running on another species' resource. This check reads the assembled project and
refuses it when any of the following holds:

1. a `params.` line of the canine file that RAFT 1.5.2's parser skips (no " = ", or a "?");
2. a canine name that `main.nf` lacks, so update-parameters dropped it;
3. a canine value that `main.nf` does not hold, so it was not applied;
4. a `main.nf` value that names a human resource, unless the allowed-values file lists that
   exact name and value with who decided it;
5. a `${params.ref_dir}/<name>` that `main.nf` names and the project's `references/` does
   not hold, unless the name is under `NO_CANINE_BUILD/` (decision 4: meant to fail);
6. an entry of `references/` that is not a link into the lab store (or into RAFT's own
   `references` root, when `--raft-references` names it), or that resolves to a path with a
   `homo_sapiens/` component. A plain directory that `raft load-reference --sub-dir` made is
   not an entry: each entry inside it is checked instead (lens bundle `ensembl-116-107-2`'s
   snpEff database, 2026-10-20);
7. a module under `workflow/modules/` whose `origin` is not under the release's `modules/`
   directory, or the wrong number of modules;
8. a module whose commit is not the commit its release repository is checked out at. RAFT
   clones each module at the branch or tag `lens-v<version>`, not at the release's checkout,
   so an origin under the right release does not show that the code is that release's: a
   release whose canine repository carried the tag alone gave the fork-point commit
   (2026-10-17);
9. a release, the directory above `--modules-root`, that holds `INCOMPLETE` or has no
   `README.md`: `create_dev_clone.sh --release` writes the record last and removes the marker
   after it, so either means the cut did not finish (v0.1.2, 2026-10-17).

    python3 tools/check_assembled_project.py --project-dir P --config C --store-root S \\
        --modules-root M [--raft-references R] [--allowed A] [--expect-modules 95]

Prints every finding and one line per module with its commit, and exits 1 if any check
fails. Reads only; writes nothing. Uses only the standard library, and no `git` binary,
so it runs both in the agent image and on the host.

The parser rules in `raft_param_lines` copy RAFT 1.5.2 `src/raft/project.py`
(`_is_plain_param_assignment`, `extract_params_from_text`, and the `partition(' = ')` that
`update_parameters` applies to `main.nf`), tag `v1.5.2`, `f006cdba`.
"""
import argparse
import configparser
import os
import re
import sys

# Markers of the human resources and values named by lens-human-fastqs at lens-v1.9.2
# (08065535). A heuristic: check 5 and 6 cover a human file whose name carries none.
HUMAN_PATTERNS = [
    r"hg38", r"hg19", r"GRCh3[78]", r"[Hh]omo[ _]sapiens", r"Homo_sapiens", r"\bhuman\b",
    # `gencode_headers` names the canine bundle's proteomes, whose headers are rewritten to
    # the GENCODE layout lenstools reads (D-210); it names no human resource.
    r"[Gg]encode(?!_headers)|GENCODE", r"Hsap", r"seq2hla", r"optitype", r"lohhla", r"hla_fix",
    r"somalier\.sites", r"proteinatlas", r"snaf", r"netMHC", r"pyensembl",
    r"--ensembl-release", r"antigen\.garnish", r"CTAT", r"dbsnp", r"gnomad", r"exac",
    r"1000g",
]
HUMAN_RE = re.compile("|".join(HUMAN_PATTERNS))
REF_RE = re.compile(r"\$\{params\.ref_dir\}/([^\"'\\]+)")
NO_BUILD = "NO_CANINE_BUILD/"


def is_plain_param_assignment(line):
    """RAFT 1.5.2 `_is_plain_param_assignment`."""
    text = line.rstrip()
    return (text.startswith("params.") and " = " in text and "?" not in text
            and not re.search("project_identifier", text))


def raft_param_lines(text):
    """Return ({name: value} RAFT takes, [lines starting 'params.' that RAFT skips])."""
    params, skipped = {}, []
    lines = text.splitlines()
    idx = 0
    while idx < len(lines):
        line = lines[idx].rstrip()
        if not is_plain_param_assignment(line):
            if line.startswith("params."):
                skipped.append(line)
            idx += 1
            continue
        key, _, value = line.partition(" = ")
        if value.startswith("'''") or value.startswith('"""'):
            quote = value[:3]
            value_lines = [value]
            if value.count(quote) < 2:
                idx += 1
                while idx < len(lines):
                    value_lines.append(lines[idx].rstrip())
                    if quote in lines[idx]:
                        break
                    idx += 1
            value = "\n".join(value_lines)
        params[key] = value
        idx += 1
    return params, skipped


def main_nf_params(path):
    """Return {name: value} as update_parameters sees main.nf's lines."""
    params = {}
    with open(path, encoding="utf8") as fo:
        for line in fo:
            key, sep, value = line.rstrip().partition(" = ")
            if sep and key.startswith("params."):
                params[key] = value
    return params


def read_allowed(path):
    """Return {(name, value): decided_by} from a TSV: name, value, decided_by, reason."""
    allowed = {}
    if not path:
        return allowed
    with open(path, encoding="utf8") as fo:
        header = fo.readline().rstrip("\n").split("\t")
        if header[:4] != ["name", "value", "decided_by", "reason"]:
            sys.exit(f"{path}: header must be name, value, decided_by, reason")
        for n, line in enumerate(fo, start=2):
            if not line.strip() or line.startswith("#"):
                continue
            row = line.rstrip("\n").split("\t")
            if len(row) < 4 or not row[2].strip() or not row[3].strip():
                sys.exit(f"{path}:{n}: every row needs decided_by and a reason")
            allowed[(row[0], row[1])] = row[2]
    return allowed


def git_origin_and_head(repo):
    """Return (origin URL, HEAD commit) read from a clone's .git without git."""
    gitdir = os.path.join(repo, ".git")
    cfg = configparser.ConfigParser(strict=False)
    cfg.read(os.path.join(gitdir, "config"))
    origin = cfg.get('remote "origin"', "url", fallback="")
    if not os.path.isfile(os.path.join(gitdir, "HEAD")):
        return origin, ""
    with open(os.path.join(gitdir, "HEAD"), encoding="utf8") as fo:
        head = fo.read().strip()
    if head.startswith("ref: "):
        ref = head[5:]
        ref_path = os.path.join(gitdir, ref)
        if os.path.isfile(ref_path):
            with open(ref_path, encoding="utf8") as fo:
                return origin, fo.read().strip()
        packed = os.path.join(gitdir, "packed-refs")
        if os.path.isfile(packed):
            with open(packed, encoding="utf8") as fo:
                for line in fo:
                    parts = line.split()
                    if len(parts) == 2 and parts[1] == ref:
                        return origin, parts[0]
        return origin, ""
    return origin, head


def under(path, root):
    path, root = os.path.realpath(path), os.path.realpath(root)
    return path == root or path.startswith(root.rstrip(os.sep) + os.sep)


def check(project_dir, config, store_root, modules_root, allowed_path=None, expect_modules=95,
          raft_references=None):
    """Return (failures, module_rows)."""
    failures = []
    with open(config, encoding="utf8") as fo:
        canine, skipped = raft_param_lines(fo.read())
    main_nf = os.path.join(project_dir, "workflow", "main.nf")
    assembled = main_nf_params(main_nf)
    allowed = read_allowed(allowed_path)

    for line in skipped:
        failures.append(f"1 skipped by RAFT's parser: {line}")
    for name, value in canine.items():
        if name not in assembled:
            failures.append(f"2 dropped (main.nf has no such name): {name!r}")
        elif assembled[name] != value:
            failures.append(f"3 not applied: {name} = {assembled[name]} (canine file: {value})")

    for name, value in assembled.items():
        if NO_BUILD in value:
            continue
        if HUMAN_RE.search(value) and (name, value) not in allowed:
            failures.append(f"4 human value in main.nf: {name} = {value}")

    refs_dir = os.path.join(project_dir, "references")
    held = set(os.listdir(refs_dir)) if os.path.isdir(refs_dir) else set()
    missing = {}
    for name, value in assembled.items():
        for ref in REF_RE.findall(value):
            if ref.startswith(NO_BUILD):
                continue
            top = ref.split("/")[0]
            sub = os.path.join(refs_dir, top)
            # A sub-directory `raft load-reference --sub-dir` made holds the link the value names.
            if top not in held or (os.path.isdir(sub) and not os.path.islink(sub)
                                   and not os.path.lexists(os.path.join(refs_dir, ref))):
                missing.setdefault(ref, []).append(name)
    for ref, names in missing.items():
        failures.append(f"5 not in references/: {ref} (named by {len(names)} parameter(s), "
                        f"first {names[0]})")
    entries = []
    for entry in sorted(held):
        path = os.path.join(refs_dir, entry)
        if os.path.isdir(path) and not os.path.islink(path) and os.listdir(path):
            # `raft load-reference --sub-dir <dir>` makes a plain directory and links in it.
            entries += [f"{entry}/{e}" for e in sorted(os.listdir(path))]
        else:
            entries.append(entry)
    for entry in entries:
        path = os.path.join(refs_dir, entry)
        if not os.path.islink(path):
            failures.append(f"6 not a link into the store: references/{entry}")
        elif not (under(path, store_root) or (raft_references and under(path, raft_references))):
            failures.append(f"6 outside the store: references/{entry} -> {os.path.realpath(path)}")
        elif "/homo_sapiens/" in os.path.realpath(path) + "/":
            failures.append(f"6 a human build: references/{entry} -> {os.path.realpath(path)}")

    release_dir = os.path.dirname(modules_root.rstrip("/"))
    if os.path.lexists(os.path.join(release_dir, "INCOMPLETE")):
        failures.append(f"9 the release's cut did not finish: {release_dir} holds INCOMPLETE")
    if not os.path.isfile(os.path.join(release_dir, "README.md")):
        failures.append(f"9 the release has no record: {release_dir} has no README.md")

    mods_dir = os.path.join(project_dir, "workflow", "modules")
    modules = sorted(d for d in os.listdir(mods_dir)
                     if os.path.isdir(os.path.join(mods_dir, d))) if os.path.isdir(mods_dir) else []
    if len(modules) != expect_modules:
        failures.append(f"7 {len(modules)} modules under workflow/modules/, expected {expect_modules}")
    rows = []
    root = modules_root.rstrip("/")
    for mod in modules:
        origin, head = git_origin_and_head(os.path.join(mods_dir, mod))
        rows.append((mod, origin, head))
        if not (origin == root or origin.startswith(root + "/")):
            failures.append(f"7 not from the release: {mod} origin {origin or '(none)'}")
            continue
        _, released = git_origin_and_head(origin)
        if not released:
            failures.append(f"8 release repository has no readable commit: {mod} origin {origin}")
        elif head != released:
            failures.append(f"8 not the release's commit: {mod} at {head or '(none)'}, "
                            f"release {origin} at {released}")
    return failures, rows


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--project-dir", required=True, help="the RAFT project directory")
    ap.add_argument("--config", required=True, help="the canine parameter file")
    ap.add_argument("--store-root", required=True, help="the lab reference store")
    ap.add_argument("--modules-root", required=True, help="the release's modules/ directory")
    ap.add_argument("--raft-references", default=None,
                    help="RAFT's own references root, also accepted as a link target")
    ap.add_argument("--allowed", default=None, help="TSV of human values the user allowed")
    ap.add_argument("--expect-modules", type=int, default=95)
    args = ap.parse_args(argv)
    failures, rows = check(args.project_dir, args.config, args.store_root,
                           args.modules_root, args.allowed, args.expect_modules,
                           args.raft_references)
    print("module\torigin\tcommit")
    for row in rows:
        print("\t".join(row))
    for line in failures:
        print(f"FAIL {line}")
    print(f"{len(failures)} failure(s)")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
