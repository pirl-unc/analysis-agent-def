#!/usr/bin/env python3
"""Decisions an agent needs from the user, queued instead of interrupting the work.

The mirror of note.py. A note is the user's, left for an agent to deal with when
it is free; an ask is an agent's, left for the user to answer when they are free.
An agent that reaches a point it cannot settle writes one ask and carries on with
everything else that does not depend on the answer.

    asks.py                       sync the answers, rewrite the page, print the counts
    asks.py --ask --title T       write an ask, from the agent's own session
    asks.py --mine                this agent's open and answered asks
    asks.py --page                rewrite the user's one page
    asks.py --sync                read answers typed into the page back to the agents
    asks.py --answer ID "..."     answer one ask without opening the page
    asks.py --ok ID               acknowledge an ask the agent proceeded on
    asks.py --list                every agent, with how many asks are open

Each ask is one Markdown file with YAML front matter in the asking agent's own
folder, `comms/asks/<id>.md`, which that agent can write and nothing else needs
to. The user reads them collected into one page, `ASKS.md` at the top of the
Meta-Agent's folder, and answers by typing under an ask's `## Answer` heading.
`--sync` carries each typed answer back into the agent's own file, where the
agent's session-start hook finds it. Every rewrite of the page syncs first, so an
answer is never overwritten by a rewrite.

An ask's state is one of three words:

    open        waiting for the user
    answered    the user has answered; the agent has not yet acted
    proceeded   the agent went ahead on its own recommendation, by the criteria
                in the general agent rules, and the ask says what it did so the
                user can reverse it

The agent moves an ask into `comms/asks/closed/` when the work it belonged to is
finished. `--ok` does the same for an ask the user only had to see.

Two environment variables exist for the tests: ASKS_COMPONENTS overrides which
components.yaml names the agents, and ASKS_PAGE overrides where the page is
written.
"""
from __future__ import annotations

import argparse
import datetime as dt
import os
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

try:
    from comms import comms_dir
except ImportError:
    # The copy that runs inside another agent's container stands alone: it writes
    # and reads that agent's own asks and needs no other tool of the Meta-Agent's.
    def comms_dir(ws) -> pathlib.Path:
        ws = pathlib.Path(ws)
        for name in ("comms", "meta_comms"):
            if (ws / name).is_dir():
                return ws / name
        return ws / "comms"

HERE = pathlib.Path(__file__).resolve().parent
DEFAULT_PAGE = HERE.parent / "ASKS.md"
STATES = ("open", "answered", "proceeded")
PLACEHOLDER = "(type your answer here)"
NO_PROJECT = "Agents that belong to no project"

TEMPLATE = """---
id: {id}
from: {agent}
date: {date}
state: {state}
blocks: {blocks}
---

# {title}

## Context

{context}

## Decision needed

{decision}

{options}

## Recommendation

{recommendation}

## Answer

{answer}
"""


def page_path() -> pathlib.Path:
    return pathlib.Path(os.environ.get("ASKS_PAGE") or DEFAULT_PAGE)


def known_agents() -> dict:
    """Every agent whose folder this session can see, by the name it is known by.

    Read from note.py, which resolves them from components.yaml, so an agent added
    to the system is reachable without this tool changing. Only the commands that
    gather or answer asks across the agents need it; writing or reading one agent's
    own asks does not, so the copy inside another agent's container works without
    it.
    """
    try:
        import note
    except ImportError:
        sys.exit("this command runs where the Meta-Agent's tools are, beside "
                 "note.py, because it reads every agent's folder")
    override = os.environ.get("ASKS_COMPONENTS")
    if override:
        note.COMPONENTS = pathlib.Path(override)
    return note.agents()


def asks_dir(ws) -> pathlib.Path:
    return comms_dir(ws) / "asks"


def closed_dir(ws) -> pathlib.Path:
    return asks_dir(ws) / "closed"


def split_front_matter(text: str) -> tuple:
    """The front matter as a dict of strings, and the body after it."""
    if not text.startswith("---\n"):
        return {}, text
    end = text.find("\n---\n", 4)
    if end < 0:
        return {}, text
    head, body = text[4:end + 1], text[end + 5:]
    fields = {}
    for line in head.split("\n"):
        if ":" in line:
            key, value = line.split(":", 1)
            fields[key.strip()] = value.strip()
    return fields, body


def write_front_matter(fields: dict, body: str) -> str:
    order = ["id", "from", "date", "state", "blocks", "answered_on"]
    keys = [k for k in order if k in fields] + [k for k in fields if k not in order]
    head = "".join(f"{k}: {fields[k]}\n" for k in keys)
    return f"---\n{head}---\n{body}"


def section(body: str, name: str) -> str:
    """The text under a `## name` heading, to the next heading of any level."""
    m = re.search(r"^##+\s+%s\s*$" % re.escape(name), body, re.M)
    if not m:
        return ""
    rest = body[m.end():]
    nxt = re.search(r"^#+\s", rest, re.M)
    return (rest[:nxt.start()] if nxt else rest).strip()


def set_section(body: str, name: str, text: str) -> str:
    m = re.search(r"^(##+\s+%s\s*)$" % re.escape(name), body, re.M)
    if not m:
        return body.rstrip() + f"\n\n## {name}\n\n{text}\n"
    rest = body[m.end():]
    nxt = re.search(r"^#+\s", rest, re.M)
    tail = rest[nxt.start():] if nxt else ""
    return body[:m.end()] + f"\n\n{text}\n\n" + tail


class Ask:
    def __init__(self, path: pathlib.Path, agent: str):
        self.path = path
        self.agent = agent
        self.fields, self.body = split_front_matter(
            path.read_text(encoding="utf-8"))

    @property
    def id(self) -> str:
        return self.fields.get("id") or self.path.stem

    @property
    def state(self) -> str:
        return self.fields.get("state", "open")

    @property
    def title(self) -> str:
        m = re.search(r"^#\s+(.+)$", self.body, re.M)
        return m.group(1).strip() if m else self.path.stem

    @property
    def answer(self) -> str:
        text = section(self.body, "Answer")
        return "" if text == PLACEHOLDER else text

    def save(self) -> None:
        self.path.write_text(write_front_matter(self.fields, self.body),
                             encoding="utf-8")

    def record_answer(self, text: str) -> None:
        self.body = set_section(self.body, "Answer", text.strip())
        self.fields["state"] = "answered"
        self.fields["answered_on"] = dt.date.today().isoformat()
        self.save()


def with_slots(known: dict) -> dict:
    """Every agent's folder, and each reader slot's workspace beside it.

    A slot's workspace is where a session that is not the primary does its work, and it
    is no component, so an ask a clone writes would sit in that folder and reach no
    page. The slot is named with the agent, `meta (Bill)`, because the user needs to
    know which session is waiting and the answer belongs to the primary once that
    session has ended.
    """
    out = dict(known)
    for name, ws in sorted(known.items()):
        for slot in sorted(pathlib.Path(ws).glob("comms/clones/*/workspace")):
            out[f"{name} ({slot.parent.name})"] = str(slot)
    return out


def every_ask(known: dict, states=STATES) -> list:
    out = []
    for name, ws in sorted(with_slots(known).items()):
        folder = asks_dir(ws)
        if not folder.is_dir():
            continue
        for path in sorted(folder.glob("*.md")):
            try:
                ask = Ask(path, name)
            except OSError:
                continue
            if ask.state in states:
                out.append(ask)
    return out


def resolve_ask(token: str, asks: list) -> Ask:
    hits = [a for a in asks if a.id == token]
    if not hits:
        hits = [a for a in asks if a.id.startswith(token)]
    if not hits:
        sys.exit(f"no open ask has the id {token!r}. Open: "
                 + (", ".join(a.id for a in asks) or "none"))
    if len(hits) > 1:
        sys.exit(f"{token!r} matches several: "
                 + ", ".join(a.id for a in hits))
    return hits[0]


# --- writing one, from inside the asking agent's session ---------------------

def this_short_name(ws: pathlib.Path) -> str:
    """The short name the ask's id is built from, which the registry keeps unique.

    The hook that installs this tool passes it with --agent; the fallbacks are for
    a session run by hand. `workspace` is the Meta-Agent's own bind point and says
    nothing, so it maps to that agent's short name.
    """
    name = os.environ.get("AGENT_SHORT") or ws.name
    return "meta" if name == "workspace" else name


def this_agent() -> pathlib.Path:
    """The workspace of the agent whose session is running."""
    for name in ("AGENT_COMMS", "AGENT"):
        value = os.environ.get(name)
        if value:
            path = pathlib.Path(value)
            return path.parent if path.name in ("comms", "meta_comms") else path
    # Neither variable is set in a terminal session of an agent whose folder sits inside
    # a project: the launcher passes neither, and the broker passes AGENT_COMMS only
    # where the channels are bound at /agent_lib/comms. The fallback was /workspace,
    # which such a project does not bind at all, so writing an ask ended in
    # "Read-only file system: '/workspace/comms'" and the one route for a decision the
    # user must make was shut (the Binder Selection Model's manager, 2026-11-10). Take
    # the first folder above this file that holds its channels instead, which is how the
    # session-stop hook finds the same folder: the copy that runs inside another agent
    # sits at <agent>/.claude/hooks/asks.py and this one at <agent>/tools/asks.py.
    here = pathlib.Path(__file__).resolve()
    for folder in here.parents:
        if (folder / "comms").is_dir() or (folder / "meta_comms").is_dir():
            return folder
    return pathlib.Path("/workspace")


def next_id(ws: pathlib.Path, short: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", short.lower()).strip("-")[:24] or "agent"
    used = []
    for folder in (asks_dir(ws), closed_dir(ws)):
        if folder.is_dir():
            used += [p.stem for p in folder.glob("*.md")]
    taken = {int(m.group(1)) for m in
             (re.search(r"-(\d+)$", stem) for stem in used) if m}
    return f"{slug}-{max(taken, default=0) + 1}"


def write_ask(ws: pathlib.Path, short: str, title: str, blocks: str,
              context: str, decision: str, options: list,
              recommendation: str, state: str) -> pathlib.Path:
    folder = asks_dir(ws)
    folder.mkdir(parents=True, exist_ok=True)
    ident = next_id(ws, short)
    letters = "ABCDEFGH"
    rendered = "\n\n".join(
        f"## Option {letters[i]}: {opt.splitlines()[0]}\n\n"
        + "\n".join(opt.splitlines()[1:]).strip()
        for i, opt in enumerate(options))
    text = TEMPLATE.format(
        id=ident, agent=short, date=dt.date.today().isoformat(),
        state=state, blocks=blocks or "nothing: the work went on without it",
        title=title, context=context, decision=decision, options=rendered,
        recommendation=recommendation, answer=PLACEHOLDER)
    path = folder / f"{ident}.md"
    path.write_text(text, encoding="utf-8")
    return path


# --- the user's page ---------------------------------------------------------

HEADER = """# Decisions the agents need from you

One page over every agent's queue. Each ask names what is waiting on it, what the choice is, and what the agent recommends. Answer by typing under the `Answer` heading at the end of an ask, in as many words as you like, and the answer reaches that agent at its next start. Nothing here is holding an agent still: each one went on with every part of its work that does not depend on the answer.

An ask under *decided on the recommendation* was taken by the agent itself, under the criteria in the general agent rules. It is here so you can see it and reverse it by answering it; `asks.py --ok <id>` clears one you are content with.

This page is rewritten by `python3 tools/asks.py`, which reads your answers back out of it first, so an answer typed here is never lost to a rewrite. Each ask's own file is named under it.
"""

def group_of(agent: str) -> str:
    """The heading an ask sits under: its project, or the agents that have none.

    The agent's name is `<project>/<agent>` for an agent inside a project and the
    agent's own name otherwise, which is how components.yaml names them.
    """
    return agent.split("/")[0] if "/" in agent else NO_PROJECT


def in_order(asks: list) -> list:
    """Projects alphabetically, the agents with no project last, oldest ask first.

    Oldest first inside a group, because the ask that has waited longest is the one
    holding work up for the longest.
    """
    return sorted(asks, key=lambda a: (group_of(a.agent) == NO_PROJECT,
                                       group_of(a.agent).lower(),
                                       a.fields.get("date", ""), a.id))


def index(asks: list) -> str:
    """One line per ask: what it asks, who asked, what it is holding up."""
    lines = []
    for ask in asks:
        who = ask.agent.split("/")[-1]
        group = group_of(ask.agent)
        whose = f"from {who} of {group}" if group != NO_PROJECT else f"from {who}"
        blocks = (ask.fields.get("blocks") or "").strip()
        held = (f", holding up {blocks}"
                if blocks and ask.state == "open"
                and not blocks.startswith("nothing") else "")
        lines.append(f"* **{ask.title}** ({ask.id}), {whose}, "
                     f"asked {ask.fields.get('date', '')}{held}")
    return "\n".join(lines) + "\n"


def grouped(asks: list) -> list:
    """Each group's heading, then every ask under it in full."""
    out, seen = [], None
    for ask in in_order(asks):
        group = group_of(ask.agent)
        if group != seen:
            out.append(f"\n## {group}\n")
            seen = group
        out.append(one(ask))
    return out


def render(asks: list) -> str:
    open_asks = in_order([a for a in asks if a.state == "open"])
    proceeded = in_order([a for a in asks if a.state == "proceeded"])
    out = [HEADER]
    out.append(f"\n## Waiting on you: {len(open_asks)}\n")
    if not open_asks:
        out.append("\nNothing is waiting on you.\n")
    else:
        out.append(index(open_asks))
    if proceeded:
        out.append(f"\n## Decided on the recommendation: {len(proceeded)}\n")
        out.append(index(proceeded))
    if open_asks:
        out.append("\n# Waiting on you, in full\n")
        out += grouped(open_asks)
    if proceeded:
        out.append("\n# Decided on the recommendation, in full\n")
        out += grouped(proceeded)
    return "\n".join(out)


def one(ask: Ask) -> str:
    """One ask as the page shows it: its title, who is waiting, then its sections.

    The answer heading comes last and nothing follows it, so whatever the user
    types under it is the answer and no footer line is read as one.
    """
    body = ask.body.strip()
    body = re.sub(r"^#\s+(.+)$", r"### \1", body, count=1, flags=re.M)
    body = re.sub(r"^##\s+", "#### ", body, flags=re.M)
    title, _, rest = body.partition("\n")
    footer = (f"*{ask.agent}, {ask.fields.get('date', '')}. "
              f"Waiting on: {ask.fields.get('blocks', '')}. "
              f"Answer by typing under the last heading, or with "
              f"`asks.py --answer {ask.id}`. Its file: {ask.path}*")
    return "\n".join(["\n---\n", title, "", footer, "", rest.strip(), ""])


def page_answers(text: str) -> dict:
    """What the user typed under each ask's answer heading in the page."""
    out = {}
    for block in re.split(r"^---\s*$", text, flags=re.M):
        m = re.search(r"^###\s+(.+)$", block, re.M)
        if not m:
            continue
        ident = re.search(r"--answer ([A-Za-z0-9_.-]+)", block)
        answer = section(block, "Answer")
        if ident and answer and answer != PLACEHOLDER:
            out[ident.group(1)] = answer
    return out


def sync(known: dict) -> list:
    """Carry answers from the page into the agents' own files."""
    page = page_path()
    if not page.exists():
        return []
    typed = page_answers(page.read_text(encoding="utf-8"))
    moved = []
    if typed:
        for ask in every_ask(known, states=("open", "proceeded")):
            if ask.id in typed:
                ask.record_answer(typed[ask.id])
                moved.append(ask)
    return moved


def write_page(known: dict) -> tuple:
    moved = sync(known)
    asks = every_ask(known, states=("open", "proceeded"))
    page = page_path()
    page.parent.mkdir(parents=True, exist_ok=True)
    page.write_text(render(asks), encoding="utf-8")
    return moved, asks


# --- commands ----------------------------------------------------------------

def cmd_mine(ws: pathlib.Path) -> int:
    folder = asks_dir(ws)
    rows = sorted(folder.glob("*.md")) if folder.is_dir() else []
    if not rows:
        print("you have no asks open and none answered")
        return 0
    for path in rows:
        ask = Ask(path, ws.name)
        print(f"--- {ask.title} ({ask.id}), {ask.state}, {path}")
        if ask.state == "answered":
            print(f"the user answered on {ask.fields.get('answered_on', '')}: "
                  f"{ask.answer}")
        elif ask.state == "open":
            print(f"waiting on: {ask.fields.get('blocks', '')}")
    print("\nAct on every answered ask, then move its file into "
          f"{closed_dir(ws)} with what you did.")
    return 0


def cmd_list(known: dict) -> int:
    width = max((len(n) for n in known), default=10)
    for name in sorted(known):
        folder = asks_dir(known[name])
        counts = {s: 0 for s in STATES}
        if folder.is_dir():
            for path in folder.glob("*.md"):
                state = Ask(path, name).state
                counts[state] = counts.get(state, 0) + 1
        if any(counts.values()):
            print(f"{name:<{width}}  {counts['open']:>3} open  "
                  f"{counts['answered']:>3} answered  "
                  f"{counts['proceeded']:>3} decided on the recommendation")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ask", action="store_true", help="write one ask")
    ap.add_argument("--title", help="the ask's one-line question")
    ap.add_argument("--agent", help="the asking agent's short name, which the "
                                    "ask's id is built from")
    ap.add_argument("--blocks", default="", help="what waits on the answer")
    ap.add_argument("--context", default="", help="what the user needs to know")
    ap.add_argument("--decision", default="", help="the decision needed")
    ap.add_argument("--option", action="append", default=[],
                    help="one option: its first line is its name, the rest its "
                         "consequences; give the flag once per option")
    ap.add_argument("--recommendation", default="",
                    help="which option, and why")
    ap.add_argument("--proceeded", action="store_true",
                    help="the agent went ahead on its recommendation")
    ap.add_argument("--mine", action="store_true",
                    help="this agent's own asks")
    ap.add_argument("--page", action="store_true", help="rewrite the page")
    ap.add_argument("--sync", action="store_true",
                    help="read the page's answers back to the agents")
    ap.add_argument("--answer", nargs=2, metavar=("ID", "TEXT"),
                    help="answer one ask")
    ap.add_argument("--ok", metavar="ID",
                    help="acknowledge an ask the agent proceeded on")
    ap.add_argument("--list", action="store_true",
                    help="every agent and its counts")
    a = ap.parse_args(argv)

    if a.ask:
        if not a.title:
            sys.exit("--ask needs --title")
        ws = this_agent()
        path = write_ask(ws, a.agent or this_short_name(ws), a.title, a.blocks, a.context, a.decision,
                         a.option, a.recommendation,
                         "proceeded" if a.proceeded else "open")
        print(f"asked: {path}")
        print("The user sees it on their page; go on with everything that does "
              "not depend on the answer.")
        return 0
    if a.mine:
        return cmd_mine(this_agent())

    known = known_agents()
    if a.list:
        return cmd_list(known)
    if a.answer:
        ask = resolve_ask(a.answer[0], every_ask(known, states=("open",)))
        ask.record_answer(a.answer[1])
        print(f"answered {ask.title} ({ask.id}) for {ask.agent}: {ask.path}")
        write_page(known)
        return 0
    if a.ok:
        ask = resolve_ask(a.ok, every_ask(known, states=("proceeded",)))
        closed = ask.path.parent / "closed"
        closed.mkdir(parents=True, exist_ok=True)
        ask.path.rename(closed / ask.path.name)
        print(f"cleared {ask.title} ({ask.id})")
        write_page(known)
        return 0
    if a.sync:
        moved = sync(known)
        for ask in moved:
            print(f"answered: {ask.title} ({ask.id}), to {ask.agent}")
        if not moved:
            print("no new answers in the page")
        return 0

    moved, asks = write_page(known)
    for ask in moved:
        print(f"answer carried to {ask.agent}: {ask.title} ({ask.id})")
    waiting = [a for a in asks if a.state == "open"]
    print(f"{len(waiting)} waiting on you, "
          f"{len([a for a in asks if a.state == 'proceeded'])} decided on the "
          f"recommendation: {page_path()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
