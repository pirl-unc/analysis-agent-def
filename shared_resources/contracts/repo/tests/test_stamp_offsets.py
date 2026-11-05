"""The stale fallback compares instants, so a stamp's offset cannot hide a newer manifest.

A result that recorded neither an identity nor its components is stale when the
manifest was written after it was evaluated. The two stamps were compared as text,
which is right only while every one of them carries the same offset. An agent
container that keeps local time writes -0400.
"""
import pathlib
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "tools"))
import audit_view


def test_a_later_manifest_in_eastern_is_still_later():
    created, evaluated = "2026-11-01T09:00:00-0400", "2026-11-01T12:00:00+0000"
    assert created < evaluated, "the text comparison reads this pair the wrong way round"
    assert audit_view.written_after(created, evaluated), "13:00 UTC is after 12:00 UTC"


def test_an_earlier_manifest_in_eastern_stays_earlier():
    assert not audit_view.written_after("2026-11-01T07:00:00-0400",
                                        "2026-11-01T12:00:00+0000")


def test_a_stamp_with_no_offset_is_read_as_utc():
    assert audit_view.written_after("2026-11-01T13:00:00", "2026-11-01T12:00:00+0000")
    assert not audit_view.written_after("2026-11-01T11:00:00", "2026-11-01T12:00:00+0000")


def test_both_in_utc_as_every_stamp_is_today():
    assert audit_view.written_after("2026-10-29T01:02:16+0000", "2026-10-28T23:31:55+0000")
    assert not audit_view.written_after("2026-10-28T23:31:55+0000", "2026-10-29T01:02:16+0000")


def test_a_stamp_that_cannot_be_read_keeps_the_text_comparison():
    assert audit_view.written_after("not a date b", "not a date a")
    assert not audit_view.written_after("not a date a", "not a date b")


def test_a_missing_stamp_is_no_evidence_of_staleness():
    assert not audit_view.written_after("", "2026-10-28T23:31:55+0000")
