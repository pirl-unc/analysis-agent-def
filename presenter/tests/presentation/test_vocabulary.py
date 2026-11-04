#!/usr/bin/env python3
"""Tests of lib/presentation/lib/vocabulary.py: the project's depth term is "unique UMIs" (BRU-G05).

    python3 tests/presentation/test_vocabulary.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _paths import LIB, PRES  # noqa: E402
sys.path.insert(0, str(LIB / "lib"))
from vocabulary import vocab  # noqa: E402


def test_umi_counts_become_unique_umis():
    assert vocab("cells with at least 3,000 UMI counts") == "cells with at least 3,000 unique UMIs"
    assert vocab("log10 UMI counts per cell") == "log10 unique UMIs per cell"


def test_bare_umis_gain_unique_once():
    assert vocab("thinned to 3,000 UMIs") == "thinned to 3,000 unique UMIs"
    assert vocab("3,000 unique UMIs") == "3,000 unique UMIs"
    assert vocab(vocab("12,000 UMI counts")) == "12,000 unique UMIs"


def test_unique_umi_counts_not_doubled():
    assert vocab("a library of 12,000 unique UMI counts per cell") == "a library of 12,000 unique UMIs per cell"
    assert vocab("each cell's unique UMI count") == "each cell's unique UMI count"
    assert "unique unique" not in vocab(vocab("unique UMI counts, UMI counts, unique UMI count, UMIs"))


def test_capitalised_unique_not_doubled():
    assert vocab("Unique UMIs per cell by arm") == "Unique UMIs per cell by arm"
    assert vocab("Unique UMI counts against genes detected") == "Unique UMIs against genes detected"
    assert vocab("Unique UMI count per cell") == "Unique UMI count per cell"


def test_scfv_molecule_counts_untouched():
    assert vocab("2.22e-5 scFv UMIs per unique UMI") == "2.22e-5 scFv UMIs per unique UMI"
    assert vocab("at least one scFv UMI") == "at least one scFv UMI"
    assert vocab("background scFv UMIs reach Input cells") == "background scFv UMIs reach Input cells"
    assert vocab("at least one of its scfv UMIs is drawn") == "at least one of its scfv UMIs is drawn"


def test_numbers_and_other_counts_untouched():
    assert vocab("pooled counts per 10,000 of CD8A; scFv count > 0") == "pooled counts per 10,000 of CD8A; scFv count > 0"
    assert vocab("1,469 UMI counts and 951 genes") == "1,469 unique UMIs and 951 genes"


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for t in tests:
        t()
    print(f"{len(tests)} tests passed")
