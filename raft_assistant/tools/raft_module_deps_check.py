#!/usr/bin/env python3
"""Check that every module RAFT would load for a workflow exists in a release's modules/.

`raft run` and `raft load-module` find a module's dependencies by reading each
`include` line of the module's own `<module>.nf` and taking the second `/`-separated
part of the path as the name of a sibling module to clone (`recurs_load_modules` in
RAFT 1.5.2's `src/raft/modules.py`). So `from '../samtools/samtools.nf'` asks for a
module `samtools`, and `from './canine/supplied_som_vars.nf'` asks for a module
`canine`. A name with no repository under any subgroup stops the assembly with
"Could not find module ... in any subgroups specified in RAFT config".

This applies the same parse, starting from the named modules and following every
dependency it finds, over a release's `modules/<subgroup>/<module>/` working trees:

    python3 tools/raft_module_deps_check.py MODULES_DIR lens

Prints how many modules were reached and each name RAFT would fail to find, with the
file and line that asks for it, and exits 1 if there is any. Reads the working trees
as they are checked out, so run it on a release whose repositories are at the branch
the project clones. Writes nothing and uses only the standard library.
"""
import argparse
import glob
import os
import re
import sys


def release_modules(modules_dir):
    """Return {module name: directory} for every modules/<subgroup>/<module>/ directory."""
    return {os.path.basename(p): p for p in sorted(glob.glob(os.path.join(modules_dir, "*", "*")))
            if os.path.isdir(p)}


def raft_dependency(line):
    """Return the module name RAFT 1.5.2 reads from an include line, or None if RAFT skips it.

    Mirrors modules.py: a line matching '^include.*nf.*' yields the second '/'-part of its
    last word, quotes removed; a name ending in 'nf' is skipped (RAFT's guard for tests/).
    A path with no '/' makes RAFT raise IndexError; that is returned as the whole word.
    """
    if not re.search("^include.*nf.*", line):
        return None
    word = line.split()[-1].replace("'", "")
    parts = word.split("/")
    dep = parts[1] if len(parts) > 1 else word
    return None if re.search(".nf$", dep) else dep


def walk(modules_dir, start):
    """Return (reached, missing): module names reached, and {missing name: [file:line, ...]}."""
    mods = release_modules(modules_dir)
    reached, missing, todo = [], {}, list(start)
    while todo:
        name = todo.pop(0)
        if name in reached or name in missing:
            continue
        if name not in mods:
            missing.setdefault(name, [])
            continue
        reached.append(name)
        for path in sorted(glob.glob(os.path.join(mods[name], "**", f"{name}.nf"), recursive=True)):
            with open(path, encoding="utf8") as fo:
                for n, line in enumerate(fo, 1):
                    dep = raft_dependency(line)
                    if dep is None:
                        continue
                    if dep not in mods:
                        missing.setdefault(dep, []).append(f"{os.path.relpath(path, modules_dir)}:{n}")
                    todo.append(dep)
    return reached, missing


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("modules_dir", help="a release's modules/ directory")
    ap.add_argument("module", nargs="+", help="the module(s) the workflow loads first, e.g. lens")
    args = ap.parse_args(argv)
    reached, missing = walk(args.modules_dir, args.module)
    print(f"{len(reached)} module(s) reached from {', '.join(args.module)} in {args.modules_dir}")
    for name, where in missing.items():
        print(f"not in the release: {name}, asked for at {', '.join(where) or 'the command line'}")
    print(f"{len(missing)} failure(s)")
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
