# Project Analysis Agent: its folder in the shared resources

Its type rules are here, in `rules/AGENT_TYPE_RULES.md`, and nothing else is: the one launcher for every agent of every project is the Meta-Agent's `tools/launch_agent.py`, which reads the project's `agent_registry.yaml`, so this folder keeps no launcher and no bind test of its own (D-376 built one here and D-396 replaced it).

An analysis agent has no shared library: its code is the project's own, under `analysis/output/scripts/`, and what it shares with other projects is the three analysis libraries in `all/`, which a project pins when its scripts call them (`ARC-SW16`). Its channels are in its folder of each project (`analysis/comms/`), and its Claude home is the machine's (`system/homes/analysis_<project>`).
