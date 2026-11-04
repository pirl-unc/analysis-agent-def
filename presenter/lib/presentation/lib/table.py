"""An evidence table for a slide, read from an artifact's own tab-separated file.

A slide entry's `table` in slides.json names the artifact, the file inside it, the column
whose values head the table's columns (`key`), optionally which of those values to show and in
what order (`columns`; a value the file lacks stops the build), the words heading a column whose
value is a code (`column_labels`), and groups of rows, each row a label and the
column it reads (`col`) or two columns shown as a range (`cols`: [low, high]). Every value is
shown as the file holds it; only TRUE, FALSE and NA are put into words (yes, no, n/a). A
column the file lacks stops the build rather than leaving a cell blank.

Used by presentations/build/build_deck.py; tested by presentations/build/tests/test_table.py.
"""
import csv

WORDS = {"TRUE": "yes", "FALSE": "no", "NA": "n/a", "": "n/a"}


def cell(value):
    return WORDS.get(value, value)


def table_rows(path, spec):
    """(header cells, [(kind, cells)]) for the table `spec` describes over the file at `path`.
    kind is "group" for a group heading (one cell) and "row" for a row of values."""
    with open(path, newline="") as fh:
        data = list(csv.DictReader(fh, delimiter="\t"))
    if not data:
        raise ValueError("the file has no rows")
    key = spec["key"]
    for r in data:
        if key not in r:
            raise KeyError(f"no column {key!r}")
    if spec.get("columns"):
        by_key = {r[key]: r for r in data}
        missing = [k for k in spec["columns"] if k not in by_key]
        if missing:
            raise KeyError(f"no row with {key} = {', '.join(missing)}")
        data = [by_key[k] for k in spec["columns"]]
    # `column_labels` maps a key value to the words its column is headed with, where the file
    # holds a code (tnfa_nfkb) the reader should not have to decode; the values are untouched.
    labels = spec.get("column_labels") or {}
    stray = [k for k in labels if k not in {r[key] for r in data}]
    if stray:
        raise KeyError(f"column_labels names {', '.join(stray)}, which the table does not show")
    head = [spec.get("label_head", "")] + [labels.get(r[key], r[key]) for r in data]
    body = []
    for g in spec["groups"]:
        if g.get("head"):
            body.append(("group", [g["head"]]))
        for row in g["rows"]:
            cols = row["cols"] if "cols" in row else [row["col"]]
            for c in cols:
                if c not in data[0]:
                    raise KeyError(f"no column {c!r}")
            if len(cols) == 1:
                vals = [cell(r[cols[0]]) for r in data]
            elif len(cols) == 2:
                vals = [f"{cell(r[cols[0]])} to {cell(r[cols[1]])}" for r in data]
            else:
                raise ValueError(f"row {row['label']!r}: 'cols' holds a low and a high column, not {len(cols)}")
            body.append(("row", [row["label"]] + vals))
    return head, body
