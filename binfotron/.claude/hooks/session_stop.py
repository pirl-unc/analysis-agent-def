#!/usr/bin/env python3
# Installed by the Meta-Agent's tools/inbox.py --install; edit there, not here.
# Run by Claude Code directly, not through a shell: a heredoc would take the
# session id that arrives on this hook's stdin.
import glob
import json
import os
import re
import sys
import tempfile

# Claude Code gives this hook the session id on stdin, and stdin can be read
# once, so it is read here and both guards below use it.
try:
    _stdin = json.load(sys.stdin)
except Exception:
    _stdin = {}
SID = _stdin.get("session_id") or "nosession"
TRANSCRIPT = _stdin.get("transcript_path") or ""
SAFE = re.sub(r"[^A-Za-z0-9_-]", "", str(SID))
UNATTENDED = bool(os.environ.get("SLURM_JOB_ID"))


def block_once(name, text):
    """Hand the session `text` and give it one more turn. Once only: blocking
    twice is a loop no unattended session can leave."""
    mark = os.path.join(tempfile.gettempdir(), f".claude_{name}_{SAFE}")
    if os.path.exists(mark):
        return
    try:
        open(mark, "w").close()
    except OSError:
        pass
    print(text, file=sys.stderr)
    sys.exit(2)


def block_new_message(name, digest, text, limit=3):
    """Hand the session `text` once per message it sends, not once per session.

    This hook runs at the end of every turn, and in a conversation the reader
    reads every reply, not only the last one. Blocking the same message twice
    would be a loop, so the message that was blocked is remembered by its
    digest and let through on its second arrival; `limit` caps how many times
    one session can be stopped, so a session that cannot satisfy the check
    still finishes."""
    mark = os.path.join(tempfile.gettempdir(), f".claude_{name}_{SAFE}")
    seen = []
    try:
        seen = open(mark).read().split()
    except OSError:
        pass
    if digest in seen or len(seen) >= limit:
        return
    try:
        with open(mark, "a") as fh:
            fh.write(digest + "\n")
    except OSError:
        pass
    print(text, file=sys.stderr)
    sys.exit(2)


# The user's notes. They are written while this session is busy and are read
# the moment it would otherwise stop, which is the whole point: nothing
# forwards them and nothing waits for a restart (D-246).
# This agent's own folder, whatever path the run command bound it at: Claude Code's
# own name for the directory the session started in, then this script's own place
# under .claude/hooks/, then /workspace.
AGENT = os.environ.get("CLAUDE_PROJECT_DIR") or ""
if not AGENT:
    try:
        _here = os.path.dirname(os.path.abspath(__file__))
    except NameError:
        _here = ""
    AGENT = (os.path.dirname(os.path.dirname(_here))
             if _here.endswith(os.sep + ".claude" + os.sep + "hooks") else "/workspace")
COMMS = os.environ.get("AGENT_COMMS") or (
    AGENT + "/comms" if os.path.isdir(AGENT + "/comms") else AGENT + "/meta_comms")
# An inbox item that arrived after this session started. Nothing can prompt a running
# session from outside and there is no timer in one, so the moment it would stop is the
# last chance to do an item written while it worked: otherwise the item waits for a
# session that may be hours away, and today three items waited that way. Only items
# newer than this session are named, so one left pending on purpose at the start is not
# handed back, and each is named once.
INBOX = COMMS + "/inbox"


def _session_started():
    """When this session started, from Claude Code's own session files; 0 when unknown."""
    import glob as _glob
    _dir = os.environ.get("CLAUDE_SESSIONS_DIR") or "/claude_home/.claude/sessions"
    for f in _glob.glob(_dir + "/*.json"):
        try:
            d = json.load(open(f))
        except Exception:
            continue
        if d.get("sessionId") == SID:
            return (d.get("startedAt") or 0) / 1000
    return 0


# The machine this session is on. One inbox is shared between machines, the
# Meta-Agent's own, because it is tracked in a repository every machine clones, and an
# item for another machine must not hold this session open over work it cannot do.
_HERE = (os.environ.get("AGENT_MACHINE") or "").strip().lower()


def _machine_of(path):
    """The machine an item names, lowercased; empty where it names none."""
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            for _i, _line in enumerate(fh):
                if _i > 12:
                    break
                if _line.startswith("machine:"):
                    return _line.split(":", 1)[1].strip().lower()
    except OSError:
        pass
    return ""


_started = _session_started()
_fresh = []
if _started:
    import glob as _g
    for _item in sorted(_g.glob(INBOX + "/*.md")):
        _named = _machine_of(_item)
        if _HERE and _named and _named != _HERE:
            continue
        try:
            if os.path.getmtime(_item) > _started:
                _fresh.append(_item)
        except OSError:
            continue
if _fresh:
    _titles = []
    for _item in _fresh:
        _title = ""
        try:
            for _line in open(_item, encoding="utf-8", errors="replace"):
                if _line.startswith("title:"):
                    _title = _line.split(":", 1)[1].strip()
                    break
        except OSError:
            pass
        _titles.append(f"  {_item}: {_title}")
    import hashlib
    # Once per set of items, not once per session, for the same reason as the notes
    # above: an item written after the first stop is one nothing else will mention.
    _fresh_digest = hashlib.sha1(
        "\n".join(_fresh).encode("utf-8", "replace")).hexdigest()[:12]
    block_new_message("inbox_arrived", _fresh_digest,
               "AN INBOX ITEM ARRIVED WHILE YOU WERE WORKING, AND YOU HAVE NOT READ IT.\n\n"
               + "\n".join(_titles)
               + "\n\nNothing else will tell you: the session-start hook ran before it was "
                 "written, and a message sent into a running session is recorded nowhere "
                 "and lost if the session ends first. Read each one in "
                 "full now and do what it asks, before this session ends. When one is done, "
                 "append an \"## Outcome\" section and move the file to inbox/done/. If it "
                 "asks for work this session cannot finish, say so in your reply and leave "
                 "the file where it is.")

# Whether this agent can start again. Only an agent that ships tools/check_restart.py
# has the check (the Meta-Agent does): it runs the launcher's own view of the binds, the
# image and the guard, because a start that fails after a change this session made is
# found by the user at the next start and not by anyone before it. Once per session.
_RESTART = AGENT + "/tools/check_restart.py"
if os.path.exists(_RESTART):
    import subprocess
    try:
        _r = subprocess.run([sys.executable, "-I", _RESTART], capture_output=True,
                            text=True, timeout=60)
        _bad = _r.stdout.strip() if _r.returncode else ""
    except Exception as _exc:
        _bad = f"the restart check itself failed: {_exc}"
    if _bad:
        block_once("restart_check",
                   "THIS AGENT WOULD NOT START AGAIN. The restart check found:\n\n" + _bad
                   + "\n\nFix it before this session ends, or say in your reply what is "
                     "broken and what the user must do. It runs once; the next stop is "
                     "allowed.")

NOTES = COMMS + "/NOTES.md"
try:
    _notes = open(NOTES, encoding="utf-8", errors="replace").read()
except OSError:
    _notes = ""
if _notes.strip():
    import hashlib
    # Once per note, not once per session. A note written after this session's first
    # stop would otherwise never be handed over, and the session would end with it
    # unread. The digest is of the notes themselves, so an unchanged file is quiet
    # and each new note stops the session once; the cap keeps a session that cannot
    # deal with a note from being held by it.
    _note_digest = hashlib.sha1(
        _notes.strip().encode("utf-8", "replace")).hexdigest()[:12]
    block_new_message("notes_guard", _note_digest,
               "THE USER LEFT NOTES FOR YOU WHILE YOU WERE WORKING, in "
               + NOTES + ". They are not instructions with their decisions "
               "already made, the way an inbox item is: they are things the "
               "user thought of and wants you to deal with when you are free. "
               "Read them now.\n\n" + _notes.strip() + "\n\n"
               "For each one: do it if it falls inside what this session was "
               "already asked and allowed to do"
               + ((": this session is unattended, so it cannot stop to ask "
                   "the user anything; for anything else, write what you would "
                   "need into " + COMMS + "/outbox/ and say so"
                   if os.path.isdir(COMMS + "/outbox") else
                   ": this session is unattended, so it cannot stop to ask the "
                   "user anything; for anything else, say in your final message "
                   "what you would need, which is this agent's only channel back "
                   "(D-84)")
                  if UNATTENDED else
                  ": this session is interactive, so ask the user when "
                  "something is unclear")
               + ". Then move every note you have dealt with out of NOTES.md "
               "into " + COMMS + "/NOTES.done.md, under the date, with one line "
               "saying what you did about it. A note left in NOTES.md is one "
               "you have not dealt with, and the next session will see it "
               "again. Say in your reply what the notes were and what you did.",
               limit=8)

# The ids in the message this session is about to send. The reader of a report
# wrote: "i can't ever know what those numbers refer to and i'll never have time
# to look them up." The rule is the communication-style skill's COM-L06 to
# COM-L11, and a rule alone did not hold: the report that drew that sentence was
# written by a session that had the skill in front of it. So the message is read
# before the reader gets it, by the checker that ships with the skill, and a
# message that cannot be resolved is handed back once (D-262).
STYLE = os.environ.get(
    "COMMUNICATION_STYLE_SKILL",
    AGENT + "/.claude/skills/communication-style/SKILL.md")
CHECKER = os.path.join(os.path.dirname(STYLE), "check_identifiers.py")
if TRANSCRIPT and os.path.exists(CHECKER):
    import hashlib
    import time

    def last_message():
        """The newest message text in the transcript, or ''."""
        out = ""
        try:
            with open(TRANSCRIPT, encoding="utf-8", errors="replace") as fh:
                for line in fh:
                    try:
                        entry = json.loads(line)
                    except Exception:
                        continue
                    if entry.get("type") != "assistant":
                        continue
                    body = (entry.get("message") or {}).get("content")
                    if isinstance(body, str):
                        text = body
                    else:
                        text = "".join(
                            b.get("text", "") for b in (body or [])
                            if isinstance(b, dict) and b.get("type") == "text")
                    if text.strip():
                        out = text
        except OSError:
            return ""
        return out

    # The message this turn produced reaches the transcript around the time this
    # hook runs, not before it: on 2026-10-17 a reply with a bare id was passed
    # and the same fault was reported a turn later, against text the reader had
    # already read. So the hook waits for a message it has not seen, up to two
    # seconds, and records what it has seen so a clean message is not waited for
    # again.
    SEEN = os.path.join(tempfile.gettempdir(), f".claude_id_seen_{SAFE}")

    def seen_digests():
        try:
            return open(SEEN).read().split()
        except OSError:
            return []

    _msg = ""
    for _attempt in range(9):
        _msg = last_message()
        _digest = hashlib.sha256(_msg.encode("utf-8", "replace")).hexdigest()[:16]
        if _msg.strip() and _digest not in seen_digests():
            break
        time.sleep(0.25)
    if _msg.strip():
        try:
            with open(SEEN, "a") as fh:
                fh.write(hashlib.sha256(
                    _msg.encode("utf-8", "replace")).hexdigest()[:16] + "\n")
        except OSError:
            pass
        # Only the guidance for what was found. Printing all eight every time made
        # the retry read like a rulebook, and the reader pays for a resent reply
        # already (COM-L17).
        GUIDANCE = [
            ("an id with no words",
             "- An id: the reader does not have the document it comes from and "
             "will not open it. Name the thing in a few words, then put the id "
             "in parentheses after them if it is any use at all (COM-L06).\n"),
            ("number that points into a list",
             "- A position in a list, such as 'requirement 7': say what that "
             "item actually says, because a position cannot be searched for.\n"),
            ("a time the reader has to convert",
             "- A time: give it in US Eastern with am or pm. A timestamp quoted "
             "as a record writes it keeps that form, in backticks or a block.\n"),
            ("formulaic phrase",
             "- A formulaic phrase: delete it, and give the measurement, the "
             "mechanism or the consequence in its place.\n"),
            ("a British spelling",
             "- A British spelling: write the American form. An identifier, a "
             "value a tool writes or a title quoted from a paper keeps its own "
             "spelling and sits in backticks (COM-V15, COM-V16).\n"),
            ("with no block to paste",
             "- Something to run with no block: put the whole thing in one "
             "fenced block, filled in, ready to paste, with one line above it "
             "saying what it does and where it runs.\n"),
            ("no place named",
             "- A block with no place named: say where it runs in bold above "
             "it, as on a login node, in an interactive session, as a batch "
             "job, in an agent session, or on your Mac.\n"),
            ("allocation the reader has to hold",
             "- Work in an allocation the reader holds: write it as a script "
             "and give the one sbatch line that submits it.\n"),
            ("too long for the terminal",
             "- A line too long for the terminal: shorten it, by changing "
             "directory first or putting the long path in a variable above.\n"),
            ("continuation the paste will not survive",
             "- A trailing backslash: the paste does not survive it. Shorten "
             "the line instead.\n"),
            ("message going on after it",
             "- A block with the message going on after it: move the block to "
             "the end. The reader acts from the bottom of the reply.\n"),
        ]

        def guidance_for(found):
            out = [g for key, g in GUIDANCE if key in found]
            return "".join(out) if out else "".join(g for _, g in GUIDANCE)

        import subprocess
        try:
            r = subprocess.run([sys.executable, CHECKER, "-"], input=_msg,
                               capture_output=True, text=True, timeout=30)
        except Exception:
            r = None
        if r is not None and r.returncode == 1 and r.stdout.strip():
            block_new_message(
                       "id_guard",
                       hashlib.sha256(_msg.encode("utf-8", "replace")).hexdigest()[:16],
                       "THE MESSAGE YOU ARE ABOUT TO SEND HAS PLACES THE "
                       "READER CANNOT FOLLOW.\n\n" + r.stdout.strip()
                       + "\n\nSend the message again with each one rewritten, "
                       "and keep everything else it said.\n"
                       + guidance_for(r.stdout)
                       + "If a place it names is a quotation of the fault "
                       "itself, which a report of a repair has to show, it is "
                       "the content rather than a reference to it (COM-L09) "
                       "and the check cannot tell the two apart: send the same "
                       "message again and it passes.\n"
                       "Next time, run " + CHECKER + " on the draft before "
                       "sending (COM-L17): one tool call, against a whole "
                       "reply the reader otherwise reads twice.")

    # Which session of this agent is speaking. Several can be open at once, one
    # writing and the rest reading, and a reply that signs with the agent's
    # plain name leaves the reader unable to tell which one answered. The slot
    # name and the role are both set when the session starts, so this is a
    # check, not a guess. The role is what decides: the primary holds a named
    # slot too, and signs with the agent's short name alone (COM-R03), so a
    # guard that compared the name with "primary" stopped every reply the
    # primary sent.
    _slot = os.environ.get("CLONE_NAME", "")
    _role = os.environ.get("CLONE_ROLE", "")
    if _msg.strip() and _slot and _role and _role != "primary":
        _first = _msg.strip().splitlines()[0]
        if _slot not in _first:
            block_new_message(
                "clone_name_guard",
                hashlib.sha256(_msg.encode("utf-8", "replace")).hexdigest()[:16],
                "THIS SESSION IS " + _slot + ", AND THE MESSAGE DOES NOT SAY "
                "SO.\n\nSeveral sessions of this agent can be open at once, and "
                "the reader cannot tell which one answered unless the first "
                "line says it. Send the message again with " + _slot + " in the "
                "opening line, after the agent's short name and before the "
                "run of = characters that brings the line to 69, and keep "
                "everything else it said.")

# The decision records of the agent whose folder this is, where it keeps them as
# one file of mappings. Two machines clone that file and each takes the highest
# number in it plus one, so the same number can be written twice on one day and
# neither session can see the other's (META-D16). Nothing else reads this file,
# so a malformed record is found by whoever next needs it. Said, never refused:
# the fault is in the repository rather than in the message, and a reply held
# back over it would be the wrong thing handed to the reader.
_records = os.path.join(AGENT, "QUESTIONS.yaml")
_records_check = os.path.join(AGENT, "tools", "questions_check.py")
if os.path.exists(_records) and os.path.exists(_records_check):
    import subprocess
    try:
        _r = subprocess.run([sys.executable, _records_check, "--records", _records],
                            capture_output=True, text=True, timeout=30)
    except Exception:
        _r = None
    if _r is not None and _r.returncode == 1 and _r.stdout.strip():
        print("THIS AGENT'S DECISION RECORDS HAVE A FAULT IN THEM:\n\n"
              + _r.stdout.strip()
              + "\n\nAn id two records carry is what two machines produce when "
              "neither has pulled: the record already pushed keeps the number and "
              "the one arriving second is renumbered, keeping its text, before it "
              "is pushed (META-D16). Fix it in QUESTIONS.yaml and say in your "
              "reply what you changed.", file=sys.stderr)

# Every process this hook is part of: itself, its ancestors (Claude, the
# session wrapper) and its own children. Anything else still writing into the
# session's tasks/ directory is background work the session started and has
# not finished.
me = os.getpid()
chain = {me}          # this hook and the processes it hangs from
pid = me
while pid > 1:
    try:
        m = re.search(r"^PPid:\s+(\d+)", open(f"/proc/{pid}/status").read(), re.M)
    except OSError:
        break
    if not m:
        break
    pid = int(m.group(1))
    chain.add(pid)

parent_of = {}
for p in glob.glob("/proc/[0-9]*"):
    q = int(p.split("/")[-1])
    try:
        m = re.search(r"^PPid:\s+(\d+)", open(f"{p}/status").read(), re.M)
    except OSError:
        continue
    if m:
        parent_of[q] = int(m.group(1))


def descends_from_me(q):
    # Only this hook's own subtree. Walking up to a *shared* ancestor would
    # exclude every background task too, since Claude is the parent of both.
    seen = 0
    while q in parent_of and seen < 64:
        q = parent_of[q]
        seen += 1
        if q == me:
            return True
    return False


try:
    hz = os.sysconf("SC_CLK_TCK")
except Exception:
    hz = 100
try:
    uptime = float(open("/proc/uptime").read().split()[0])
except OSError:
    uptime = 0.0

live = []
for p in sorted(glob.glob("/proc/[0-9]*"), key=lambda s: int(s.split("/")[-1])):
    q = int(p.split("/")[-1])
    if q in chain or descends_from_me(q):
        continue
    out = None
    for fd in ("1", "2"):
        try:
            tgt = os.readlink(f"{p}/fd/{fd}")
        except OSError:
            continue
        if "/tasks/" in tgt and tgt.endswith(".output"):
            out = tgt
            break
    if out is None:
        continue
    try:
        cmd = open(f"{p}/cmdline", "rb").read().replace(b"\0", b" ").decode(
            "utf-8", "replace").strip()
    except OSError:
        continue
    # the shell wrapper and the command it runs are one task; keep the command
    if cmd.startswith("/bin/bash -c source") and "shell-snapshots" in cmd:
        continue
    try:
        fields = open(f"{p}/stat").read().rsplit(") ", 1)[1].split()
        mins = max(0.0, (uptime - float(fields[19]) / hz)) / 60
    except (OSError, IndexError, ValueError):
        mins = 0.0
    live.append((q, mins, cmd[:160], out))

if not live:
    sys.exit(0)

lines = [f"  pid {q}, running {m:.0f} min: {c}  [output: {o}]"
         for q, m, c, o in live]
body = ("BACKGROUND WORK IS STILL RUNNING AND THIS SESSION IS ABOUT TO END:\n"
        + "\n".join(lines) + "\n"
        "When the session ends its container ends, and every process above is "
        "killed mid-run. Nothing it has not already written to disk survives, "
        "and the job system will record this session as COMPLETED, so the loss "
        "is silent.\n"
        "Heavy or long work belongs in the job system, which outlives the "
        "session that submits it; an unattended session never gets another turn "
        "in which to receive a result, so it must not wait for one. Either "
        "submit the work there and end, or stop the processes above deliberately "
        "and say in your report what you did and why. Do not poll and do not "
        "wait for a notification.")

unattended = UNATTENDED
if unattended:
    # Block once: the session gets one more turn to put the work where it
    # belongs.
    block_once("stop_guard", body)

# Second time, or an interactive session where a person can see the tasks:
# let it end, and leave a record the Meta-Agent reads.
print(body, file=sys.stderr)
ws = AGENT
outbox = os.path.join(ws, os.path.basename(COMMS), "outbox")
if unattended and os.path.isdir(outbox):
    import datetime as dt
    day = dt.date.today().isoformat()
    path = f"{outbox}/{day}_session_ended_with_background_work_running.md"
    if not os.path.exists(path):
        try:
            with open(path, "w") as fh:
                fh.write(
                    f"---\ntitle: A session ended while background work was "
                    f"still running\nfrom: session-stop guard\ndate: {day}\n"
                    f"kind: tooling\n---\n\n"
                    "The `Stop` guard asked this session once to put the work "
                    "below in the job system or stop it, and the session ended "
                    "with it still running. Whatever it had not written to disk "
                    "is lost.\n\n"
                    + "\n".join(lines) + "\n")
        except OSError:
            pass
sys.exit(0)
