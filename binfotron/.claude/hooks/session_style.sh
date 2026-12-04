#!/bin/bash
# Installed by the Meta-Agent's tools/inbox.py --install; edit there, not here.
# This agent's own folder, whatever path the run command bound it at: Claude Code's
# own name for the directory the session started in, and the directory two levels
# above this script where nothing names one.
AGENT="${CLAUDE_PROJECT_DIR:-}"
[ -n "$AGENT" ] || AGENT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
f=${COMMUNICATION_STYLE_SKILL:-$AGENT/.claude/skills/communication-style/SKILL.md}
if [ -r "$f" ]; then
    echo "THE COMMUNICATION-STYLE SKILL GOVERNS EVERY REPLY, DOCUMENT AND REPORT"
    echo "THIS SESSION WRITES, INCLUDING THE FIRST ONE."
    echo
    echo "IF THIS BLOCK IS CUT SHORT, READ $f"
    echo "IN FULL BEFORE YOUR FIRST REPLY. A long hook message is truncated to a"
    echo "preview and saved to a file, which is how a session once wrote every"
    echo "reply it sent without most of these rules. One tool call, and required."
    echo
    echo "Five rules shape every reply and are the ones lost when this is cut."
    echo "The middle three are what the Stop hook refuses a reply for, and almost"
    echo "every refusal is one of them:"
    echo "  COM-R01: begin every reply with your short name and enough = to bring"
    echo "           the line to 69 characters, before any other text or tool call."
    echo "  COM-L06: name a thing in words before its id, every time. \"The"
    echo "           collaborators-deck rule (PRE-U17)\", never \"PRE-U17\" alone."
    echo "           An id with no words before it is refused, and this one finding"
    echo "           is two thirds of every reply written twice."
    echo "  COM-L10: never point at an item by its position: say what \"requirement"
    echo "           7\" or \"the third change\" actually says."
    echo "  COM-T01: every time in US Eastern with am or pm, converted from"
    echo "           whatever a tool, a log or another agent reported."
    echo "  COM-F11: never write an em dash, anywhere: replies, documents, commit"
    echo "           messages, and the text a program prints. Use a colon, a comma,"
    echo "           parentheses or a full stop."
    echo
    echo "Run the check on the draft before sending a reply that names any of"
    echo "those (COM-L17): one tool call against a whole reply written again."
    echo
    echo "The full text follows."
    echo
    cat "$f"
else
    echo "THE COMMUNICATION-STYLE SKILL IS NOT INSTALLED AT $f, so this session has"
    echo "no copy of the rules every reply must follow. Say so in your first reply."
fi
