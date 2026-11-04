#!/usr/bin/env python3
"""Tests of lib/presentation/lib/slot_limits.py: what a slot holds is measured, not written down.

    python3 tests/presentation/test_slot_limits.py

Seven slots of a deck cannot flow onto another slide, and the builder neither shrinks nor
cuts text, so a slot's budget has to reach whoever writes the text. What these pin is that
the budget comes from the same estimate the builder lays out with, so it moves when the
column, the template or the floor size moves.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _paths import LIB  # noqa: E402
sys.path.insert(0, str(LIB / "lib"))
from layout import block_height_in  # noqa: E402
from slot_limits import characters_that_fit, filler, table  # noqa: E402


def test_the_budget_fits_and_one_more_character_does_not():
    n = characters_that_fit(12.1, 4.9, 10, 9, 1)
    assert block_height_in([(filler(n), False)], 12.1, 10, 9) <= 4.9
    assert block_height_in([(filler(n + 40), False)], 12.1, 10, 9) > 4.9


def test_a_wider_column_holds_more_and_a_taller_slot_holds_more():
    narrow = characters_that_fit(5.95, 5.0, 10, 6, 1)
    wide = characters_that_fit(12.1, 5.0, 10, 6, 1)
    assert wide > narrow
    assert characters_that_fit(12.1, 6.0, 10, 6, 1) > wide


def test_a_larger_floor_holds_less():
    # The floor is the smallest readable size; a template that raises it gives the writer less.
    assert characters_that_fit(12.1, 4.9, 12, 9, 1) < characters_that_fit(12.1, 4.9, 10, 9, 1)


def test_more_paragraphs_hold_less_because_each_is_spaced_from_the_last():
    assert characters_that_fit(12.1, 4.9, 10, 9, 5) < characters_that_fit(12.1, 4.9, 10, 9, 1)


def test_a_slot_with_no_room_holds_nothing():
    assert characters_that_fit(12.1, 0, 10, 9, 1) == 0
    assert characters_that_fit(0, 4.9, 10, 9, 1) == 0


def test_filler_is_whole_words_of_the_right_length():
    f = filler(50)
    assert len(f) <= 50 and " " in f and not f.endswith(" ")
    assert all(w for w in f.split())


def test_the_table_carries_what_it_measured():
    doc = table([("audit statement slide", 12.1, 4.9, 10, 9, 5),
                 ("figure 1 (F001) text page, legend column", 5.95, 5.9, 10, 6, 3)])
    rows = doc["slots"]
    assert [r["slot"] for r in rows] == ["audit statement slide",
                                         "figure 1 (F001) text page, legend column"]
    assert all(r["characters"] > 0 and r["floor_pt"] == 10 for r in rows)
    assert rows[0]["width_in"] == 12.1 and rows[0]["blocks"] == 5


if __name__ == "__main__":
    import traceback
    failed = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print(f"ok    {name}")
            except Exception:
                failed += 1
                print(f"FAIL  {name}")
                traceback.print_exc()
    print(f"\n{failed} test(s) failed")
    sys.exit(1 if failed else 0)
