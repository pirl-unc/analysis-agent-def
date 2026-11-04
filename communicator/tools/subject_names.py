#!/usr/bin/env python3
"""The name each of a project's subjects is called by, for text a reader sees.

    subject_names.py [--root /project] [--out names.tsv]

One row per subject, `kind<TAB>id<TAB>name`, which is the shape `faithful.py --names`
and the writing skill's `check_identifiers.py --names` both read. The name is the
subject's own stored one, so every text that names the thing names it the same way:
an artifact's and a figure's `name` from its manifest, a claim's `short_name` from the
claims file. A subject with no stored name is listed on stderr and left out, because
inventing words for it would put a description in the record that nothing else uses.

A text written for a reader who sees no identifiers (`CMN-P09`) names its subjects from
this table, and the faithfulness check holds it to the table: a name it uses has to
belong to a subject the result names.
"""
import argparse
import pathlib
import sys

import yaml


def load(path: pathlib.Path):
    try:
        return yaml.safe_load(path.read_text(errors="replace")) or {}
    except (yaml.YAMLError, OSError):
        return None


def rows(root: pathlib.Path):
    """[(kind, id, name)] for every subject under the project root, and the ones with
    no stored name."""
    out, unnamed = [], []
    for kind, pattern, id_key, name_key in (
            ("artifact", "*/output/artifacts/*/manifest.yaml", "artifact_id", "name"),
            ("figure", "*/output/figures/*/manifest.yaml", "figure_id", "name"),
    ):
        for path in sorted(root.glob(pattern)):
            doc = load(path)
            if not isinstance(doc, dict) or not doc.get(id_key):
                continue
            name = str(doc.get(name_key) or "").strip()
            (out if name else unnamed).append((kind, str(doc[id_key]), name or str(path)))
    for path in sorted(root.glob("*/output/claims/claims.yaml")):
        doc = load(path)
        for claim in (doc or {}).get("claims") or []:
            cid = str((claim or {}).get("claim_id") or "")
            if not cid:
                continue
            name = str((claim or {}).get("short_name") or "").strip()
            (out if name else unnamed).append(("claim", cid, name or str(path)))
    return out, unnamed


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", type=pathlib.Path, default=pathlib.Path("/project"),
                    help="the project, /project by default")
    ap.add_argument("--out", type=pathlib.Path, help="write the rows here instead of stdout")
    a = ap.parse_args(argv)
    if not a.root.is_dir():
        sys.stderr.write(f"subject_names: no such folder: {a.root}\n")
        return 64
    named, unnamed = rows(a.root)
    lines = "".join(f"{kind}\t{sid}\t{name}\n" for kind, sid, name in sorted(named))
    if a.out:
        a.out.write_text(lines)
        print(f"{len(named)} subject(s) written to {a.out}")
    else:
        sys.stdout.write(lines)
    for kind, sid, where in unnamed:
        sys.stderr.write(f"subject_names: {kind} {sid} has no stored name ({where})\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
