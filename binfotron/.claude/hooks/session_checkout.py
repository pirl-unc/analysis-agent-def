#!/usr/bin/env python3
# Installed by the Meta-Agent's tools/inbox.py --install; edit there, not here.
# Run by Claude Code with one argument saying which event this is:
#   edit     before Write, Edit or NotebookEdit: refuse a path this session does not hold
#   before   before Bash: note the moment the command starts
#   after    after Bash: report what the command changed that no session holds
#   stop     at the end of a turn: name what this session still holds, once per set of paths
#   prompt   when the user sends a message: name what this session still holds
# It does nothing in an agent whose folder has no comms/checkouts/.
import hashlib
import json
import os
import pathlib
import re
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import checkouts        # noqa: E402  (inbox.py --install puts it beside this file)


def marker(sid):
    safe = re.sub(r"[^A-Za-z0-9_-]", "", str(sid or "nosession"))
    return pathlib.Path(tempfile.gettempdir()) / f".claude_checkout_{safe}"


def main():
    event = sys.argv[1] if len(sys.argv) > 1 else ""
    try:
        data = json.load(sys.stdin)
    except Exception:
        data = {}
    if not checkouts.enabled():
        return 0
    sid = data.get("session_id")

    if event == "edit":
        tool = data.get("tool_input") or {}
        path = tool.get("file_path") or tool.get("notebook_path")
        rel = checkouts.relative(path) if path else None
        why = checkouts.allowed(rel)
        if why:
            print(why, file=sys.stderr)
            return 2
        return 0

    if event == "before":
        marker(sid).touch()
        return 0

    if event == "after":
        m = marker(sid)
        if not m.exists():
            return 0
        bad = checkouts.unheld_writes(m)
        if bad:
            print("That command changed files no session has checked out: "
                  + ", ".join(bad[:12]) + (" ..." if len(bad) > 12 else "")
                  + ". Check them out now, or put them back if another session's work "
                    "was overwritten.", file=sys.stderr)
            return 2
        return 0

    mine = (checkouts.load_all().get(checkouts.holder()) or {}).get("holds", [])
    if not mine:
        return 0
    names = ", ".join(h["path"] for h in mine)
    text = (f"This session still holds: {names}. Other sessions cannot change them. Release "
            f"what is finished with: python3 {checkouts.tool_path()} release --all")
    if event == "prompt":
        print(text)
        return 0
    if event == "stop":
        digest = hashlib.sha1(names.encode()).hexdigest()[:12]
        seen = marker(sid).with_suffix(f".stop.{digest}")
        if seen.exists():
            return 0
        seen.touch()
        print(text, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
