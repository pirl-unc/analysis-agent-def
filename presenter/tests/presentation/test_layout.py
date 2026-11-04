#!/usr/bin/env python3
"""Tests of lib/presentation/lib/layout.py: text is measured and packed, never cut or shrunk.

    python3 tests/presentation/test_layout.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _paths import LIB, PRES  # noqa: E402
sys.path.insert(0, str(LIB / "lib"))
from layout import block_height_in, fit_pt, lines_for, pack_columns  # noqa: E402


def test_lines_for_wraps_at_words():
    # 6 in at 10pt is 75 characters a line.
    assert lines_for("word " * 10, 6.0, 10) == 1
    assert lines_for("word " * 30, 6.0, 10) == 2
    assert lines_for("x" * 200, 6.0, 10) == 3          # one long token breaks across lines


def test_narrow_cell_counts_its_wrap():
    # A 1.1 in cell at 11pt holds about 12 characters: the default floor of 18 would call this one line.
    assert lines_for("1.11188 to 1.13421", 1.1, 11) == 1
    assert lines_for("1.11188 to 1.13421", 1.1, 11, min_cpl=1) == 2


def test_fit_pt_never_goes_below_the_ladder():
    blocks = [("word " * 400, False)]
    assert fit_pt(blocks, 6.0, 1.0, [12, 11, 10], 6) is None
    assert fit_pt([("short", False)], 6.0, 1.0, [12, 11, 10], 6) == 12


def test_pack_columns_keeps_order_and_capacity():
    hs = [1.0, 2.0, 2.5, 0.5, 3.0]
    cols = pack_columns(hs, 3.5)
    assert [i for c in cols for i in c] == list(range(5))
    assert all(sum(hs[i] for i in c) <= 3.5 for c in cols), cols


def test_pack_columns_keeps_an_entry_together():
    # Four paragraphs of one entry (0-3) move together, so the entry is never split.
    hs = [0.2, 0.5, 0.5, 0.2, 0.2, 0.5, 0.5, 0.2]
    cols = pack_columns(hs, 2.0, keep_with_next={0, 1, 2, 4, 5, 6})
    assert cols == [[0, 1, 2, 3], [4, 5, 6, 7]], cols


def test_pack_columns_gives_an_oversized_item_its_own_column():
    cols = pack_columns([1.0, 5.0, 1.0], 3.0)
    assert cols == [[0], [1], [2]], cols


def test_block_height_takes_a_space_per_block():
    blocks = [("a", False), ("b", False), ("c", False)]
    assert abs(block_height_in(blocks, 5, 10, [6, 3, 0]) - block_height_in(blocks, 5, 10, 3)) < 1e-9
    assert block_height_in(blocks, 5, 10, [6, 6, 6]) == block_height_in(blocks, 5, 10, 6)


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for t in tests:
        t()
    print(f"{len(tests)} tests passed")
