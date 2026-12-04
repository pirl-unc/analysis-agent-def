#!/bin/bash
# Installed by the Meta-Agent's tools/inbox.py --install; edit there, not here.
# This agent's own folder, whatever path the run command bound it at: Claude Code's
# own name for the directory the session started in, and the directory two levels
# above this script where nothing names one. Every path below that belongs to this
# agent is derived from it, so one installer serves an agent bound at /workspace and
# an agent whose folder sits inside the project it works on.
AGENT="${CLAUDE_PROJECT_DIR:-}"
[ -n "$AGENT" ] || AGENT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
export AGENT
# 1. Another session of this agent, on the same project, that was active in the last
#    30 minutes: it holds the same binds and the same inbox, so two writers would
#    race. A session of the same agent type on another project shares this Claude
#    home and nothing else, so it is no collision: each session writes the project it
#    is bound to beside its session id, and a session whose project is recorded and
#    different is passed over. A session with no project recorded is still reported.
python3 - <<'PY'
import glob, json, os, re, time
# This hook's own session: its process is an ancestor of this one. The id Claude Code
# writes on stdin cannot be read here, because `python3 -` has already taken stdin to
# read this program, so the process tree is what identifies it.
ancestors, pid = set(), os.getpid()
while pid > 1:
    try:
        m = re.search(r"^PPid:\s+(\d+)", open(f"/proc/{pid}/status").read(), re.M)
    except OSError:
        break
    if not m:
        break
    pid = int(m.group(1)); ancestors.add(pid)
SESSIONS = os.environ.get("CLAUDE_SESSIONS_DIR") or "/claude_home/.claude/sessions"
MARKS = os.environ.get("AGENT_PROJECT_MARKS") or "/claude_home/.claude/agent_projects"


# The project this session is bound to, by the short name its registry gives it. An
# agent that works on no project has none, and neither has one whose project keeps no
# registry: the check then reports every recent session, as it did before any project
# was recorded.
def my_project():
    regs = [os.environ.get("AGENT_PROJECT_REGISTRY"),
            "/project/meta_data/agent_registry.yaml", "/project/agent_registry.yaml"]
    for reg in [r for r in regs if r]:
        try:
            m = re.search(r"^short:\s*(\S+)", open(reg).read(), re.M)
        except OSError:
            continue
        if m:
            return m.group(1)
    return ""


def project_of(session_id):
    try:
        return open(os.path.join(MARKS, session_id)).read().strip()
    except OSError:
        return ""


sessions = []
for f in glob.glob(SESSIONS + "/*.json"):
    try:
        sessions.append(json.load(open(f)))
    except Exception:
        continue
me = next((d.get("sessionId") for d in sessions if d.get("pid") in ancestors), None)
mine = my_project()
# A file of a few bytes per session, which is what lets the next session tell a
# collision from a session of the same type on another project. It is written under the
# session id where Claude Code has already written the session's own file, and under
# each ancestor process in any case, because at session start that file may not be
# there yet and the session's process is one of these.
if mine:
    try:
        os.makedirs(MARKS, exist_ok=True)
        for key in ([me] if me else []) + [f"pid-{p}" for p in sorted(ancestors)]:
            with open(os.path.join(MARKS, key), "w") as fh:
                fh.write(mine)
    except OSError:
        pass
now = time.time()
live = []
for d in sessions:
    if (me and d.get("sessionId") == me) or d.get("pid") in ancestors:
        continue
    theirs = project_of(d.get("sessionId") or "") or project_of(f"pid-{d.get('pid')}")
    if mine and theirs and theirs != mine:
        continue      # the same agent type on another project: another inbox, other binds
    age = (now - d.get("updatedAt", 0) / 1000) / 60
    if age < 30:
        started = time.strftime("%H:%M UTC", time.gmtime(d.get("startedAt", 0) / 1000))
        live.append(f"pid {d.get('pid')}, {d.get('status')}, active {age:.0f} min ago, started {started}"
                    + (f", project {theirs}" if theirs else ", project not recorded"))
if live:
    print("ANOTHER SESSION OF THIS AGENT MAY BE RUNNING: " + "; ".join(live)
          + ". It has the same binds and the same inbox. Do not write a result or take an "
          "inbox item until its file under " + SESSIONS + " has stopped "
          "updating for 30 minutes; verify its work instead, or stop and say so.")
PY
# 2. An item whose subjects the bound project does not have. A session request may
#    name the project it runs against, and the inbox is read by whichever session
#    starts next, so an item written for one project can be read by a session with
#    another bound: it happened twice on 2026-10-15, and both times the agent had to
#    work out from the subject ids that the item was not for the project in front of
#    it (D-236). Subjects that exist nowhere in the bound project are a fact the agent
#    should meet, not infer, so the hook states it.
python3 - <<'SUBJ'
import glob, os, re
have = set()
# The analysis agent's subjects as a reader of the project sees them: under
# workspace/ where the project keeps one, and under <agent>/output/ where it keeps one
# folder per agent.
for sub in ("artifacts", "figures"):
    for pattern in ("/project/workspace/" + sub + "/*",
                    "/project/*/output/" + sub + "/*"):
      for d in glob.glob(pattern):
        name = os.path.basename(d)
        have.add(name)
        m = re.match(r"([AF]\d{2,3})", name)
        if m:
            have.add(m.group(1))
if have:
    _a = os.environ.get("AGENT") or "/workspace"
    _c = os.environ.get("AGENT_COMMS") or (
        _a + "/comms" if os.path.isdir(_a + "/comms") else _a + "/meta_comms")
    for f in sorted(glob.glob(_c + "/inbox/*.md")):
        try:
            text = open(f, encoding="utf-8", errors="replace").read()
        except OSError:
            continue
        named = set(re.findall(r"\b([AF]\d{2,3})(?:_[a-z0-9_]+)?\b", text))
        if len(named) >= 3 and not (named & have):
            print("THE SUBJECTS THIS ITEM NAMES ARE NOT IN THE PROJECT BOUND AT "
                  "/project: " + os.path.basename(f) + " names "
                  + ", ".join(sorted(named)[:8])
                  + ", and this project has none of them. The item may have been "
                  "written for another project. Do not write a result or a baseline "
                  "for subjects that are not here: say so and leave the item pending.")
SUBJ
# 3. The user's notes. Written straight into the agent's own folder while it was
#    busy, read by the Stop hook the moment a session would end, and read here too
#    for a note left while nothing was running (D-246).
# Where this agent's channels are. An agent that serves one project keeps them in its
# own folder; an agent that serves the domain has one pair for every project it works
# on, bound where the run command says (AGENT_COMMS).
C="${AGENT_COMMS:-}"
if [ -z "$C" ]; then
    C="$AGENT/comms"; [ -d "$C" ] || C="$AGENT/meta_comms"
fi
if [ -s "$C/NOTES.md" ]; then
    echo "THE USER LEFT NOTES FOR YOU, in $C/NOTES.md. A note is"
    echo "not an inbox item: it is something the user thought of while you were busy,"
    echo "and its decisions are not made for you. Deal with each one where it falls"
    echo "inside what you were already asked and allowed to do; ask the user when you"
    if [ -d "$C/outbox" ]; then
        echo "can, and write what you would need to $C/outbox/ when you cannot."
    else
        echo "can, and say in your reply what you would need when you cannot: this"
        echo "agent has no outbox, because nothing is above it (D-84)."
    fi
    echo "Move every note you have dealt with into $C/NOTES.done.md under the"
    echo "date, with one line saying what you did. Whatever stays in NOTES.md is still"
    echo "open, and you will be shown it again when this session ends."
    echo
    cat "$C/NOTES.md"
    echo
fi
# 2a. The decisions this agent put to the user: the ones they have answered, which this
#     session acts on and closes, and the ones still open, which it does not ask again.
#     The tool prints nothing where the agent has no asks folder.
if [ -f "$AGENT/.claude/hooks/asks.py" ]; then
    python3 "$AGENT/.claude/hooks/asks.py" --mine || true
fi
# 3. Where this agent's reading of its own past sessions is kept: the digests and the
#    roll-up in the agent's folder, which its repository tracks, and the conversation
#    copies and the transcripts in its Claude home, which no repository holds
#    (session-digest SDG-W13). The agent's folder is looked in first, so an agent
#    whose digests have not moved out of its Claude home still finds them.
DIGESTS=""
WORDS=""
# Claude Code names a home's project folder after the directory the session started
# in, with every slash a dash, so that name is tried before any glob: a home can hold
# the folders of several directories, and the first glob match is not always this one.
SLUG="${AGENT//\//-}"
for d in "$AGENT"/digests \
         "$AGENT"/claude_home/.claude/projects/"$SLUG"/digests \
         /claude_home/.claude/projects/"$SLUG"/digests \
         "$AGENT"/claude_home/.claude/projects/*/digests \
         /claude_home/.claude/projects/*/digests; do
    if ls "$d"/*.md >/dev/null 2>&1; then DIGESTS="$d"; break; fi
done
for w in "$AGENT"/claude_home/.claude/projects/"$SLUG"/words \
         /claude_home/.claude/projects/"$SLUG"/words \
         "$AGENT"/claude_home/.claude/projects/*/words \
         /claude_home/.claude/projects/*/words; do
    if [ -d "$w" ]; then WORDS="$w"; break; fi
done
[ -n "$WORDS" ] || WORDS="$(dirname "${DIGESTS:-$AGENT/digests}")/words"
# 3a. The roll-up: the one page this agent keeps over every digest of every session
#     of it, rewritten at each sleep. It is printed in full rather than pointed at,
#     because the whole of it is about two thousand tokens and it is what a session
#     would otherwise learn by reading pages of its own past (D-319).
for r in "$AGENT"/rollup.md \
         "$AGENT"/claude_home/.claude/projects/"$SLUG"/rollup.md \
         /claude_home/.claude/projects/"$SLUG"/rollup.md \
         "$AGENT"/claude_home/.claude/projects/*/rollup.md \
         /claude_home/.claude/projects/*/rollup.md; do
    [ -s "$r" ] || continue
    echo "WHAT YOUR PAST SESSIONS HAVE SETTLED, AND WHAT KEEPS CATCHING THEM"
    echo "One page over every digest of every session of this agent, kept at $r."
    echo "Every point ends with the digest and the turn it came from, so the way back runs"
    echo "from a point here, to that digest, to the conversation of the same name. Read a"
    echo "point's source before acting against it, and leave what a skill or a rule file"
    echo "already states out of it when you rewrite it."
    echo
    head -c 12000 "$r"
    if [ "$(wc -c < "$r")" -gt 12000 ]; then
        echo
        echo "(cut here: the rest is in $r)"
    fi
    echo
    break
done
# 3a-ii. An agent with digests and no roll-up has the habit available and has never
#        been told it is its. The line is printed where every session looks, rather
#        than written into seventeen rule files, and it stops being printed the moment
#        the page exists (D-321).
if [ -n "$DIGESTS" ] && [ ! -s "$(dirname "$DIGESTS")/rollup.md" ]; then
    echo "YOU KEEP NO ROLL-UP YET, AND YOU HAVE $(ls "$DIGESTS"/*.md | wc -l) DIGEST(S) TO MAKE ONE FROM."
    echo "A roll-up is the one page your next session reads instead of your digests: what"
    echo "your work has settled, what keeps catching you, and what is open, each point"
    echo "labelled with the digest and turn it came from. The session-digest skill says how"
    echo "to write it and what to leave out of it; write it at $(dirname "$DIGESTS")/rollup.md"
    echo "when the user tells you to go to sleep, or when the digest pass asks you to."
    echo
fi
# 3b. Where a past session of this agent is read. Nothing loads a conversation
#     into a session (D-274), so the one thing printed here is the order to look
#     in, and only once there is something to find.
if [ -n "$DIGESTS" ]; then
    echo "TO CATCH UP ON A PAST SESSION OF YOURS, READ THE DIGESTS FIRST: $DIGESTS"
    echo "holds one page per session, named <date>_<session>.md. The conversation it"
    echo "was written from is in $WORDS"
    echo "under the same name, and the full transcript is the .jsonl beside it. Read in"
    echo "that order and stop at the first that answers you; the transcript is the"
    echo "record, not the thing to read."
    echo
fi
# 3c. The agent's own ordered work, where it keeps one. A session asked what comes
#     next answers from this page rather than working the answer out again from the
#     repositories, which takes minutes and comes out slightly different each time.
if [ -s "$AGENT/WORKLIST.md" ]; then
    echo "WHAT YOU DO NEXT, IN ORDER, kept at $AGENT/WORKLIST.md."
    echo "Answer \"what's next\" from this page, and rewrite the item you finish before the"
    echo "session ends; an item it does not hold is one the next session cannot find."
    echo
    cat "$AGENT/WORKLIST.md"
    echo
fi
# 3d. How far this clone is from the origin it last saw. No agent image carries ssh,
#     so no session can fetch or push: the exchange between the machines is the user's
#     in both directions, and a session that says nothing about it leaves a change to a
#     shared file sitting until the user thinks of the push. A repository whose branch
#     has no upstream, which is every project's, prints nothing.
if git -C "$AGENT" rev-parse --abbrev-ref '@{u}' >/dev/null 2>&1; then
    _counts="$(git -C "$AGENT" rev-list --left-right --count '@{u}...HEAD' 2>/dev/null)"
    _behind="$(printf '%s' "$_counts" | cut -f1)"
    _ahead="$(printf '%s' "$_counts" | cut -f2)"
    _gitdir="$(git -C "$AGENT" rev-parse --git-dir 2>/dev/null)"
    case "$_gitdir" in /*) ;; *) _gitdir="$AGENT/$_gitdir" ;; esac
    _fetched="unknown"
    if [ -f "$_gitdir/FETCH_HEAD" ]; then
        _fetched="$(date -r "$_gitdir/FETCH_HEAD" '+%-I:%M %p on %b %-d' 2>/dev/null \
                    | sed 's/AM/am/; s/PM/pm/' || echo unknown)"
    fi
    echo "THIS CLONE AND THE ORIGIN IT LAST SAW: ${_ahead:-0} commit(s) ahead, ${_behind:-0} behind, fetched $_fetched."
    if [ "${_ahead:-0}" != "0" ]; then
        echo "Nothing here can push: the image carries no ssh. Where you change a file another"
        echo "machine's clone also writes, say so in your reply and name the push, which is"
        echo "the user's to run."
        if [ -f "$AGENT/staged/push_repositories.sh" ]; then
            echo "On a login node: bash $AGENT/staged/push_repositories.sh"
        fi
    fi
    if [ "${_behind:-0}" != "0" ]; then
        echo "This clone is behind what it last saw of the origin: read what arrived before"
        echo "writing a shared file, and say in your reply that a pull is owed."
    fi
    echo
fi
# 4. Pending inbox items: an index of every item first, so a display that cuts the
#    output short still shows that each item exists and its priority; then each in full.
#
#    An item carrying a `machine:` line is for that machine alone. The Meta-Agent's
#    inbox is tracked in a repository every machine clones, so one queue reaches every
#    machine, and an item only one of them can do was printed in full to all of them:
#    two items for the cluster printed into every Mac session, which could do neither.
#    An item for another machine is listed with the machine it is for and not printed,
#    which is also what makes a name no machine answers to visible. An item that names
#    no machine is for any of them.
#
#    Where this machine has no name, which is AGENT_MACHINE unset, every item is printed
#    and the missing name is reported: an unnamed machine must not silently hide work.
d="$C/inbox"
ls "$d"/*.md >/dev/null 2>&1 || exit 0
HERE="$(printf '%s' "${AGENT_MACHINE:-}" | tr '[:upper:]' '[:lower:]')"
mine=()
elsewhere=()
for f in "$d"/*.md; do
    m=$(sed -n 's/^machine: *//p' "$f" | head -1 | tr -d '[:space:]' | tr '[:upper:]' '[:lower:]')
    if [ -z "$m" ] || [ -z "$HERE" ] || [ "$m" = "$HERE" ]; then
        mine+=("$f")
    else
        elsewhere+=("$f")
    fi
done
if [ "${#elsewhere[@]}" -gt 0 ]; then
    echo "${#elsewhere[@]} INBOX ITEM(S) ARE ADDRESSED TO ANOTHER MACHINE, and this machine is $HERE. They are named here so that none is invisible, and none is yours: leave each file where it is, do not take one, and do not append an outcome to one. Say so if one of them is work this machine could do after all."
    for f in "${elsewhere[@]}"; do
        m=$(sed -n 's/^machine: *//p' "$f" | head -1)
        t=$(sed -n 's/^title: *//p' "$f" | head -1)
        echo "  [for $m] $(basename "$f"): $t"
    done
    echo
fi
if [ -z "$HERE" ] && grep -q "^machine:" "$d"/*.md 2>/dev/null; then
    echo "THIS MACHINE HAS NO NAME, so every item below is printed whether or not it is for this machine, and an item for another machine is one you cannot do. The name reaches a session as AGENT_MACHINE, which the launcher sets from the machine: line of system/config.yaml. Say in your first reply that it did not."
    echo
fi
if [ "${#mine[@]}" -eq 0 ]; then
    exit 0
fi
echo "Meta-Agent inbox: ${#mine[@]} item(s) pending for this machine, listed here and then printed in full. Do those marked before-other-work first. If the text below is cut short, read each file in $d yourself. When one is done, append a \"## Outcome\" section to its file and move the file to $d/done/."
for f in "${mine[@]}"; do
    p=$(sed -n 's/^priority: *//p' "$f" | head -1)
    t=$(sed -n 's/^title: *//p' "$f" | head -1)
    echo "  [${p:-no priority}] $(basename "$f"): $t"
done
for f in "${mine[@]}"; do echo; echo "--- $f"; cat "$f"; done
