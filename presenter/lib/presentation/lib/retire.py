"""Retire a deck's previous build when a build stops and leaves it out of date.

A build that stops (PRE-U17's audit statement, a text page that does not fit, a failed check) writes
nothing, so the last build stays on disk under the deck's own file names. While its recorded inputs
still hold, that build is current and stays (contract 0.1.54, "When a deck is current"). Once one has
moved, a reader who picks the file up by hand cannot tell it is old, so its .pptx and .pdf go into
`superseded/` under names that say so, and README.md opens by saying the deck has no current build.
The same happens to a .pptx or .pdf the stopped build had already written, which no check passed.
The next build that finishes writes the deck again and empties `superseded/`.
"""
import hashlib
from pathlib import Path

import yaml

BANNER_HEAD = "# NOT CURRENT: this deck has no current build"


def moved_inputs(deck_dir, claims_sha, manifest_sha, av_claims):
    """What has moved since the build on disk was made, read against its deck.yaml; [] while it is current.

    claims_sha is claims.yaml's checksum now; manifest_sha(fid) a figure's manifest.yaml checksum now;
    av_claims maps a claim ID to its (overall, audits) in the audit view now.
    """
    dy = Path(deck_dir) / "deck.yaml"
    if not dy.exists():
        return []
    d = yaml.safe_load(dy.read_text()) or {}
    inp = d.get("inputs") or {}
    moved = []
    if (inp.get("claims_file") or {}).get("sha256") != claims_sha:
        moved.append("claims.yaml has changed")
    for f in inp.get("figures") or []:
        if manifest_sha(f["id"]) != f.get("sha256"):
            moved.append(f"the manifest of {f['id']} has changed")
    snap_in = inp.get("audit_view_snapshot") or {}
    snap = Path(deck_dir) / (snap_in.get("path") or "audit_view_snapshot.yaml")
    if not snap.exists():
        moved.append("its audit view snapshot is missing")
        return moved
    if snap_in.get("sha256") and hashlib.sha256(snap.read_bytes()).hexdigest() != snap_in["sha256"]:
        moved.append("its audit view snapshot was overwritten")
        return moved
    old = {r["claim_id"]: (r.get("overall"), r.get("audits"))
           for r in (yaml.safe_load(snap.read_text()) or {}).get("claims", [])}
    changed = [c for c in d.get("claims") or [] if old.get(c) != av_claims.get(c)]
    if changed:
        moved.append("the audit status of " + ", ".join(changed) + " has changed")
    return moved


def built_on(deck_dir):
    """The date the build on disk was made, from its deck.yaml's snapshot time, or 'unknown'."""
    dy = Path(deck_dir) / "deck.yaml"
    if dy.exists():
        d = yaml.safe_load(dy.read_text()) or {}
        t = ((d.get("inputs") or {}).get("audit_view_snapshot") or {}).get("taken_at")
        if t:
            return str(t)[:10]
    return "unknown"


def retire(deck_dir, stem, reasons, built):
    """Move the deck's .pptx and .pdf into superseded/ as <stem>.SUPERSEDED-built-<built>.<ext> and
    head README.md with why; returns the paths moved to."""
    deck_dir = Path(deck_dir)
    sup = deck_dir / "superseded"
    moved = []
    for ext in ("pptx", "pdf"):
        p = deck_dir / f"{stem}.{ext}"
        if p.exists():
            sup.mkdir(exist_ok=True)
            dst = sup / f"{stem}.SUPERSEDED-built-{built}.{ext}"
            p.replace(dst)
            moved.append(dst)
    readme = deck_dir / "README.md"
    old = readme.read_text() if readme.exists() else ""
    if old.startswith(BANNER_HEAD):
        old = old.split("\n---\n", 1)[-1].lstrip("\n")
    readme.write_text(
        f"{BANNER_HEAD}\n\n"
        f"The last build of this deck, made on {built}, is out of date: {'; '.join(reasons)}. A build since then "
        f"stopped before writing a new one. The old files were moved to `superseded/` and renamed "
        f"`{stem}.SUPERSEDED-built-{built}.pptx` and `.pdf`, so that neither can be taken for the current deck. "
        f"The rest of this README describes that superseded build. The next build that finishes writes the deck "
        f"here again and empties `superseded/`.\n\n---\n\n" + old)
    return moved


def clear_superseded(deck_dir):
    """Remove superseded/ once a build has finished and written the current deck."""
    sup = Path(deck_dir) / "superseded"
    if sup.is_dir():
        for p in sup.iterdir():
            p.unlink()
        sup.rmdir()
