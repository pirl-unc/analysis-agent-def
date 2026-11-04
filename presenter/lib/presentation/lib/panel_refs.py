"""Panel letters in a figure's Methods bullets, written by the builder from the figure's manifest.

A Methods bullet that explains one panel names it. A letter typed into slides.json goes stale when
the figure's panels are reordered: on 2026-10-14 figure 2 (F12)'s Methods bullets still used the
letters from before the user's reordering, while the panel entries, which the builder checks against
the manifest, had moved. So a bullet names a panel by the constant ID the manifest gives it,
`{panel:P016}`, and the builder writes the letter the manifest gives that panel today. A bullet that
types a letter label of its own ("A:", "A, B:") stops the build, as does a reference to a panel the
figure does not have.

Used by presentations/build/build_deck.py; tested by presentations/build/tests/test_panel_refs.py.
"""
import re

REF = re.compile(r"\{panel:(P\d+)\}")
# A typed panel label: a capital letter, or several joined by ", ", " and " or a dash, then a colon,
# opening the bullet or a sentence or clause in it ("A: ...", "... thinned. C: ...", "A, B: ...").
BARE = re.compile(r"(?:^|(?<=[.;] ))([A-H](?:(?:, | and |–|-)[A-H])*):")


def bare_labels(text):
    """The panel letter labels typed into `text` rather than written from a {panel:} reference."""
    return [m.group(1) for m in BARE.finditer(str(text or ""))]


def fill(text, manifest):
    """`text` with each {panel:Pnnn} replaced by that panel's letter in the manifest; raises
    ValueError naming any panel ID the manifest does not have."""
    letters = {p["panel_id"]: p["letter"] for p in manifest.get("panels") or []}

    def sub(m):
        if m.group(1) not in letters:
            raise ValueError(f"{{panel:{m.group(1)}}} is not a panel of {manifest.get('figure_id', '?')} "
                             f"(its panels are {', '.join(sorted(letters))})")
        return letters[m.group(1)]
    return REF.sub(sub, str(text))


def methods(bullets, manifest):
    """The Methods bullets with their panel letters written from the manifest, and a list of problems:
    a typed letter label, or a reference to a panel the figure does not have."""
    out, problems = [], []
    fid = manifest.get("figure_id", "?")
    for b in bullets or []:
        typed = bare_labels(b)
        if typed:
            problems.append(f"{fid}: a Methods bullet types the panel label(s) {', '.join(typed)}; name each panel "
                            f"as {{panel:<panel ID>}} so its letter is read from the manifest: {b[:80]!r}")
        try:
            out.append(fill(b, manifest))
        except ValueError as e:
            problems.append(f"{fid}: {e}")
            out.append(b)
    return out, problems
