"""Tests for lib/presentation/lib/table.py: values are shown as the file holds them."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _paths import LIB, PRES  # noqa: E402
sys.path.insert(0, str(LIB / "lib"))
from table import table_rows  # noqa: E402

TSV = "gene\tfold\tok\tlo\thi\nIGHV3-23\t149.42\tTRUE\t0.0307\t0.2228\nCD8A\t10.69\tFALSE\tNA\t0.3655\n"


@pytest.fixture
def path(tmp_path):
    p = tmp_path / "summary.tsv"
    p.write_text(TSV)
    return p


def spec(rows, head="Group"):
    return {"key": "gene", "label_head": "Test", "groups": [{"head": head, "rows": rows}]}


def test_values_are_the_files_own(path):
    head, body = table_rows(path, spec([{"label": "Fold", "col": "fold"}]))
    assert head == ["Test", "IGHV3-23", "CD8A"]
    assert body == [("group", ["Group"]), ("row", ["Fold", "149.42", "10.69"])]


def test_booleans_and_missing_are_words(path):
    _, body = table_rows(path, spec([{"label": "Passes", "col": "ok"}], head=""))
    assert body == [("row", ["Passes", "yes", "no"])]


def test_range_keeps_precision(path):
    _, body = table_rows(path, spec([{"label": "Range", "cols": ["lo", "hi"]}], head=""))
    assert body == [("row", ["Range", "0.0307 to 0.2228", "n/a to 0.3655"])]


def test_unknown_column_stops(path):
    with pytest.raises(KeyError):
        table_rows(path, spec([{"label": "X", "col": "missing"}]))


def test_three_columns_is_not_a_range(path):
    with pytest.raises(ValueError):
        table_rows(path, spec([{"label": "X", "cols": ["lo", "hi", "fold"]}]))


def test_columns_choose_and_order(path):
    sp = spec([{"label": "Fold", "col": "fold"}])
    sp["columns"] = ["CD8A", "IGHV3-23"]
    head, body = table_rows(path, sp)
    assert head == ["Test", "CD8A", "IGHV3-23"]
    assert body[1] == ("row", ["Fold", "10.69", "149.42"])


def test_unknown_column_value_stops(path):
    sp = spec([{"label": "Fold", "col": "fold"}])
    sp["columns"] = ["CD8A", "CD28"]
    with pytest.raises(KeyError):
        table_rows(path, sp)


def test_column_labels_head_columns(path):
    sp = spec([{"label": "Fold", "col": "fold"}])
    sp["column_labels"] = {"CD8A": "CD8 alpha"}
    head, body = table_rows(path, sp)
    assert head == ["Test", "IGHV3-23", "CD8 alpha"]
    assert body[1] == ("row", ["Fold", "149.42", "10.69"])


def test_column_label_for_an_absent_column_stops(path):
    sp = spec([{"label": "Fold", "col": "fold"}])
    sp["column_labels"] = {"CD28": "CD28"}
    with pytest.raises(KeyError):
        table_rows(path, sp)
