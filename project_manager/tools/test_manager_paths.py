#!/usr/bin/env python3
"""Self-test for manager_paths.py: what a manager's session can read about its project.

Every tool beside this one resolves the project, the contract, each agent's inbox and
the job name through this module, so what it gets wrong they all get wrong. The cases
pin what a manager's binds decide: the three files the Meta-Agent writes are read
wherever the project keeps them, an agent the project does not declare has no job name
and no inbox, an item carries the front matter a manager's items carry, and a second
item of the same title on the same day does not overwrite the first.

    python3 /agent_lib/tools/test_manager_paths.py
"""
import pathlib
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import manager_paths as mp  # noqa: E402

FAILED = []


def expect(ok, what):
    print(("ok    " if ok else "FAIL  ") + what)
    if not ok:
        FAILED.append(what)


def main():
    # What the project's own files say, which is all a manager's session can read:
    # the three the Meta-Agent writes sit in meta_data/, and a project whose manager
    # has not moved one keeps it at the root.
    with tempfile.TemporaryDirectory() as d:
        proj = pathlib.Path(d)
        (proj / "meta_data").mkdir()
        (proj / "meta_data" / "agent_registry.yaml").write_text(
            "short: brudno\nagents:\n  - name: rationale\n    short: rationale\n"
            "  - name: figure_fidelity\n    short: figure\n")
        expect(mp.config("agent_registry.yaml", proj) == proj / "meta_data" / "agent_registry.yaml",
               "the moved file is read where the manager moved it")
        (proj / "PROJECT_RULES.md").write_text("")
        expect(mp.config("PROJECT_RULES.md", proj) == proj / "PROJECT_RULES.md",
               "and one not moved yet is read at the project root")
        expect(mp.job_name("figure_fidelity", proj) == "brudno-figure",
               f"the job name is the two short names joined: {mp.job_name('figure_fidelity', proj)}")
        expect(mp.job_name("statistics", proj) is None,
               "an agent the project does not declare has no job name, so nothing is submitted for it")
        expect(mp.inbox_dir("rationale", proj) == proj / "rationale" / "comms" / "inbox",
               "an item goes into the agent's own folder in the project")
        expect(mp.inbox_dir("statistics", proj) is None,
               "and an undeclared agent has no inbox to write into")
        expect(mp.write_item("rationale", "A title", "body", project=proj) is None,
               "no item is written where the agent's inbox folder does not exist, so "
               "nothing is reported as dispatched that was never delivered")
        (proj / "rationale" / "comms" / "inbox").mkdir(parents=True)
        item = mp.write_item("rationale", "Re-evaluate F17", "## The rows\n\n- F17\n",
                             project=proj)
        text = item.read_text()
        expect(item.parent == proj / "rationale" / "comms" / "inbox"
               and "title: Re-evaluate F17" in text and "from: project_manager" in text
               and "priority: before-other-work" in text and "date: " in text,
               f"the item carries the front matter a manager's items carry: {item.name}")
        second = mp.write_item("rationale", "Re-evaluate F17", "again", project=proj)
        expect(second != item and second.is_file(),
               "a second item of the same title on the same day does not overwrite the first")


    # The hold the user puts on a project's audit rounds is in the project's own
    # registry, which is what a manager's session can read.
    with tempfile.TemporaryDirectory() as d:
        proj = pathlib.Path(d)
        (proj / "meta_data").mkdir()
        (proj / "meta_data" / "agent_registry.yaml").write_text(
            "short: hess\naudits: when_final\nagents:\n  - name: rationale\n"
            "    short: rationale\n")
        expect(mp.audits_held(proj) is True,
               "the hold is read from the project's own registry")
        (proj / "meta_data" / "agent_registry.yaml").write_text("short: hess\n")
        expect(mp.audits_held(proj) is False,
               "a project whose registry says nothing about audits is not held")
        expect(mp.registry(pathlib.Path(d) / "nowhere") == {},
               "a project with no readable registry declares no agents, rather than failing")

    # Git state, which decides whether a round may be dispatched at all.
    with tempfile.TemporaryDirectory() as d:
        repo = pathlib.Path(d)
        run = lambda *a: __import__("subprocess").run(a, cwd=repo, capture_output=True)
        run("git", "init", "-q")
        run("git", "config", "user.email", "t@example.invalid")
        run("git", "config", "user.name", "t")
        (repo / "a.txt").write_text("one\n")
        run("git", "add", "a.txt")
        run("git", "commit", "-qm", "first")
        expect(mp.uncommitted(repo) == [], "a committed tree reports nothing uncommitted")
        (repo / "a.txt").write_text("two\n")
        got = mp.uncommitted(repo)
        expect(got and "a.txt" in got[0], f"a modified tracked file is reported, by name: {got}")
        expect(mp.uncommitted(pathlib.Path("/nowhere/at/all")) is None,
               "a path that is not a repository is unknown, not clean")

    # The contract carries where a project keeps each thing, and a contract folder
    # without that module is an error rather than a guess.
    with tempfile.TemporaryDirectory() as d:
        contract = pathlib.Path(d) / "contract"
        (contract / "tools").mkdir(parents=True)
        try:
            mp.where(pathlib.Path(d), contract)
            expect(False, "a contract with no tools/paths.py should stop the tool")
        except SystemExit as e:
            expect("paths.py is missing" in str(e),
                   "a contract with no tools/paths.py stops the tool and says so")

    print(f"\n{len(FAILED)} failure(s)" if FAILED else "\nall checks passed")
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main())
