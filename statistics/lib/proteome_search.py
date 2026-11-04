#!/usr/bin/env python3
"""Exact occurrence of short peptides in protein FASTAs, for a verification script that
re-searches the windows an artifact reports as occurring (or not) in a proteome.

    from proteome_search import carriers
    hits = carriers(windows, {"ROS_107": path_a, "GSD_116": path_b})
    hits["ROS_107"]["KETRSVMY"]      # [(gene id without version, gene symbol or ""), ...]

A window occurs in a proteome when it is a case-sensitive substring of some protein's
sequence; it is then a key of that proteome's dict, its value one (gene, symbol) pair per
carrying protein (Ensembl headers: `gene:` and `gene_symbol:`). A window that occurs
nowhere is absent from the dict. Plain or gzip FASTA.
"""
import collections
import gzip


def read_fasta(path):
    """(header without '>', sequence) for each entry of a plain or gzip FASTA."""
    opener = gzip.open if str(path).endswith(".gz") else open
    head, seq = None, []
    with opener(path, "rt") as f:
        for line in f:
            line = line.rstrip("\n")
            if line.startswith(">"):
                if head is not None:
                    yield head, "".join(seq)
                head, seq = line[1:], []
            else:
                seq.append(line.strip())
    if head is not None:
        yield head, "".join(seq)


def header_gene(head):
    """(gene id without its version, gene symbol or "") from an Ensembl pep header."""
    kv = dict(x.split(":", 1) for x in head.split()[1:] if ":" in x)
    return kv.get("gene", "").split(".")[0], kv.get("gene_symbol", "")


def carriers(windows, fastas):
    """For each label of `fastas` (label -> path), a dict window -> [(gene, symbol)] of the
    proteins that hold the window as a substring. Every window must be non-empty."""
    windows = set(windows)
    if not windows or any(not w for w in windows):
        raise ValueError("carriers(): give at least one window, none empty")
    k = min(len(w) for w in windows)
    by_prefix = collections.defaultdict(list)
    for w in windows:
        by_prefix[w[:k]].append(w)
    out = {}
    for label, path in fastas.items():
        hits = collections.defaultdict(list)
        for head, seq in read_fasta(path):
            gene = header_gene(head)
            found = set()
            for i in range(len(seq) - k + 1):
                ws = by_prefix.get(seq[i:i + k])
                if ws:
                    found.update(w for w in ws if seq.startswith(w, i))
            for w in found:
                hits[w].append(gene)
        out[label] = dict(hits)
    return out
