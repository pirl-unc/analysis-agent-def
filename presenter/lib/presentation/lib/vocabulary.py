"""The project's vocabulary rules, applied to every piece of text the decks render.

The project's workspace/CLAUDE.md fixes some reader-facing terms (BRU-G05, the user's decision of
2026-09-28: per-cell depth is "unique UMIs", never "UMI counts", "read counts" or a bare
"counts"), and the Presenter follows them on every slide, caption and note even where a claim,
a manifest or an audit record words it otherwise (PRE-M12). The slide text is written that way;
this module applies the same rules to text the builder quotes from manifests and audit records,
so a quoted source never reintroduces a retired term. Only the words change, never a number.

A bare "counts" meaning depth cannot be told apart from gene counts mechanically, so the slide
text avoids it by hand; this module handles the unambiguous forms.

Used by presentations/build/build_deck.py and presentations/build/lib/verification.py; tested by
presentations/build/tests/test_vocabulary.py.
"""
import re

TERMS = [
    # An optional "unique " is absorbed, so "unique UMI counts" becomes "unique UMIs", not
    # "unique unique UMIs" (the doubled phrase the 2026-10-02 deck review found).
    # "scFv UMIs" (or a manifest's "scfv UMIs") is left alone: it counts construct molecules, not
    # per-cell depth, and the claims name it so ("scFv UMIs per unique UMI", 2026-10-03).
    # "Unique" opening a sentence or a legend entry counts as "unique" (the 2026-10-03 rebuild found
    # "Unique unique UMIs" on F06's legend), and keeps its capital.
    (re.compile(r"(?<!scFv )(?<!scfv )\b(?:[Uu]nique )?UMI counts\b"),
     lambda m: "Unique UMIs" if m.group(0).startswith("Unique") else "unique UMIs"),
    (re.compile(r"(?<![Uu]nique )(?<!scFv )(?<!scfv )\bUMI count\b"), "unique UMI count"),
    (re.compile(r"(?<![Uu]nique )(?<!scFv )(?<!scfv )\bUMIs\b"), "unique UMIs"),
]


def vocab(text):
    """`text` with the project's retired terms replaced by its current ones."""
    for pattern, new in TERMS:
        text = pattern.sub(new, text)
    return text
