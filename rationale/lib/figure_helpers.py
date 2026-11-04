"""Small helpers shared by the figure audit scripts: read a TSV's per-condition cell
counts, and compare a figure's characterization with its source artifact's."""
import csv
from pathlib import Path


def cells_by_condition(path, cond_col="condition", cells_col="cells"):
    with open(path) as f:
        return {r[cond_col]: int(r[cells_col]) for r in csv.DictReader(f, delimiter="\t")}


def compare_counts(fig_tsv, src_tsv, out_path, fig_cols=("condition", "cells"), src_cols=("condition", "cells")):
    """Write a table of figure vs source cells per condition; return (all_equal, fig_total, src_total)."""
    fig = cells_by_condition(fig_tsv, *fig_cols)
    src = cells_by_condition(src_tsv, *src_cols)
    lines = ["condition\tfigure cells\tsource cells\tequal"]
    for c in fig:
        lines.append(f"{c}\t{fig[c]}\t{src.get(c, '-')}\t{fig[c] == src.get(c)}")
    ft, st = sum(fig.values()), sum(src.get(c, 0) for c in fig)
    lines.append(f"total\t{ft}\t{st}\t{ft == st}")
    Path(out_path).write_text("\n".join(lines) + "\n")
    return all(fig[c] == src.get(c) for c in fig) and set(fig) == set(src), ft, st
