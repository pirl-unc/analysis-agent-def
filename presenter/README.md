# Scientific Presenter: its folder in the shared resources

Its type rules are here, in `rules/AGENT_TYPE_RULES.md`, and it is started on a project by the Meta-Agent's `tools/launch_agent.py`, from that project's `agent_registry.yaml`.

`lib/presentation/`, `tools/` and `tests/` are its shared code, read-only to the agent. Each project's decks are built by thin scripts and a copy of the library in that project's `presenter/output/build/`, which the agent changes; the Meta-Agent takes into this folder what every project's decks need. They began as a copy of the live presenter's code (`presenter_agent` at `1e2ae9a`, clean); from that copy on, the two are separate. On 2026-10-29 the older repository's changes to its code up to `f012f78` were brought over once, after the last older project was frozen (MQ26): files only the older side changed were copied, files both changed were merged keeping both sides' changes.

Its channels are in its folder of each project (`presenter/comms/`), the user's feedback on that project's decks is in `presenter/feedback/`, and its Claude home is the machine's (`system/homes/presenter`).
