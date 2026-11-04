#!/usr/bin/env python3
"""Tests of how the full deck's note under a legend writes a source's short name: a name opening a
sentence-case phrase is lowered to run on after "from", and a tool's or an acronym's own capitals are
kept, so "MiXCR 4.7.0 TRB clonotype tables" is never printed as "miXCR".

    python3 -m pytest tests/presentation/test_analysis_note_names.py
"""
import ast
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _paths import LIB  # noqa: E402


def _lower_name():
    """The builder's _lower_name, read from build_deck.py without running the builder."""
    tree = ast.parse((LIB / "build_deck.py").read_text())
    fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "_lower_name")
    ns = {}
    exec(compile(ast.Module(body=[fn], type_ignores=[]), "build_deck.py", "exec"), ns)
    return ns["_lower_name"]


def test_sentence_case_name_is_lowered():
    assert _lower_name()("Lineage check") == "lineage check"
    assert _lower_name()("Per-library TRB diversity") == "per-library TRB diversity"


def test_acronym_and_single_letter_keep_their_capitals():
    assert _lower_name()("QC filter") == "QC filter"
    assert _lower_name()("T compartment") == "T compartment"


def test_tool_name_with_inner_capitals_is_kept():
    assert _lower_name()("MiXCR 4.7.0 TRB clonotype tables per library") == \
        "MiXCR 4.7.0 TRB clonotype tables per library"


if __name__ == "__main__":
    import pytest
    sys.exit(pytest.main([__file__, "-q"]))
