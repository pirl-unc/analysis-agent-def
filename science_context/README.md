# Scientific Context Review: its folder in the shared resources

Its type rules are here, in `rules/AGENT_TYPE_RULES.md`, and it is started on a project by the Meta-Agent's `tools/launch_agent.py`, from that project's `agent_registry.yaml`.

`lib/` and `tools/` are its shared code, read-only to the agent. The Meta-Agent writes them, taking what is useful from the code the agent writes in its own folder of each project (`<agent>/lib/`), which `tools/install_lib.py` copies into each result beside this code. They began as a copy of the live agent's code (its repository `auditing_agents/scientific_context` at `d767d7a`, clean); from that copy on, the two are separate. On 2026-10-29 the older repository's changes to its code up to `88ab82a` were brought over once, after the last older project was frozen (MQ26): files only the older side changed were copied, files both changed were merged keeping both sides' changes.

Its channels are in its folder of each project (`<agent>/comms/`), and its Claude home is the machine's (`system/homes/science_context`).
