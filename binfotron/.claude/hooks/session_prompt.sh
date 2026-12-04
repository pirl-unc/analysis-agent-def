#!/bin/bash
# Installed by the Meta-Agent's tools/inbox.py --install; edit there, not here.
# An item that lands while a session is already running is read by nobody: the
# session-start hook has run, a message sent into a running session is recorded nowhere, and there is no
# timer in a session. So the two moments a session can be told are the next prompt and
# the moment it would stop. This is the first.
AGENT="${CLAUDE_PROJECT_DIR:-}"
[ -n "$AGENT" ] || AGENT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
C="${AGENT_COMMS:-}"
if [ -z "$C" ]; then
    C="$AGENT/comms"; [ -d "$C" ] || C="$AGENT/meta_comms"
fi
# Claude Code sends this hook its JSON on stdin, and a heredoc below would replace
# stdin, so the JSON is read here and handed over as an argument.
INPUT="$(cat)"
python3 - "$C" "$INPUT" <<'INBOXPY'
import glob, hashlib, json, os, sys, tempfile
comms = sys.argv[1]
try:
    sid = (json.loads(sys.argv[2]) or {}).get("session_id") or "nosession"
except Exception:
    sid = "nosession"
safe = "".join(c for c in str(sid) if c.isalnum() or c in "-_")
seen_file = os.path.join(tempfile.gettempdir(), ".claude_inbox_named_" + safe)
try:
    seen = set(open(seen_file).read().split())
except OSError:
    seen = set()
# When this session began, so an item older than that is one the session-start hook
# already printed. Saying "arrived since this session started" of those was wrong, and
# an item the hook has already shown does not need the banner a new one needs.
started = 0.0
try:
    tp = (json.loads(sys.argv[2]) or {}).get("transcript_path") or ""
    started = os.path.getmtime(tp) if tp and os.path.exists(tp) else 0.0
    if started:
        with open(tp, encoding="utf-8", errors="replace") as fh:
            first = fh.readline()
        stamp = (json.loads(first) or {}).get("timestamp") if first.strip() else None
        if stamp:
            import datetime
            started = datetime.datetime.fromisoformat(
                stamp.replace("Z", "+00:00")).timestamp()
except Exception:
    started = 0.0
# The machine this session is on, and the machine an item is for. One inbox is shared
# between machines, the Meta-Agent's own, because it is tracked in a repository every
# machine clones; an item naming another machine is named once and is not this session's
# to take. An item naming no machine is for any of them.
HERE = (os.environ.get("AGENT_MACHINE") or "").strip().lower()


def machine_of(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            for i, line in enumerate(fh):
                if i > 12:
                    break
                if line.startswith("machine:"):
                    return line.split(":", 1)[1].strip().lower()
    except OSError:
        pass
    return ""


fresh, older, elsewhere = [], [], []
for path in sorted(glob.glob(os.path.join(comms, "inbox", "*.md"))):
    key = hashlib.sha256(path.encode()).hexdigest()[:12]
    if key in seen:
        continue
    seen.add(key)
    named = machine_of(path)
    if HERE and named and named != HERE:
        elsewhere.append(path)
        continue
    try:
        when = os.path.getmtime(path)
    except OSError:
        when = 0.0
    (fresh if not started or when >= started else older).append(path)
if elsewhere:
    print(f"{len(elsewhere)} inbox item(s) here are addressed to another machine and are "
          f"not yours to take: " + ", ".join(os.path.basename(p) for p in elsewhere))
if older:
    print(f"{len(older)} inbox item(s) are still pending from before this session; the "
          "session-start hook printed them in full:")
    for path in older:
        print("  " + path)
if fresh:
    print("AN INBOX ITEM HAS ARRIVED SINCE THIS SESSION STARTED. It is an instruction "
          "from the Meta-Agent, and nothing else will tell you about it:")
    for path in fresh:
        title = ""
        try:
            for line in open(path, encoding="utf-8", errors="replace"):
                if line.startswith("title:"):
                    title = line.split(":", 1)[1].strip()
                    break
        except OSError:
            pass
        print("  " + path + ": " + title)
    print("Read each one in full, do what it asks before other work if it says so, then "
          "append an \"## Outcome\" section and move the file to inbox/done/.")
    try:
        with open(seen_file, "w") as fh:
            fh.write("\n".join(sorted(seen)) + "\n")
    except OSError:
        pass
INBOXPY
