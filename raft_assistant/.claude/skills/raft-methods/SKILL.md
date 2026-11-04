---
name: raft-methods
description: "The RAFT assistant's own methods: better ways, found in practice, to do work it already does. Use when writing a script or command the user runs on the host, when stating a parameter value a canine run uses, when writing a path or link a host process reads, and when making temporary files."
---

# RAFT assistant methods

A rule here is how I do my work, not what my work is. My role, boundaries and the
standard my work is held to stay in `CLAUDE.md` and the Analysis Contract.

Each rule gives its evidence (failure, adversarial, precaution or requirement) and one
pointer to where its history lives.

## Rules

### Host scripts

* RAF-AM01: Call a script the user runs on the host ready only once it has passed on the
  host; until then, report it as not yet run there.
  Evidence: failure. Pointer: `tests/test_run_allele_check.py`,
  `test_accepts_pin_block_with_blank_lines_and_records_it_verified`.
* RAF-AM02: In a host script, use only the forms of a tool that the image's and the host's
  implementations treat alike, and test it with a stand-in that refuses the forms they
  treat differently.
  Evidence: failure. Pointer: `tests/test_run_allele_check.py`,
  `test_accepts_pin_block_with_blank_lines_and_records_it_verified`.

### Releases

* RAF-AM06: Offer a release for a cut only after a run has been assembled from the
  development clone with RAFT's own commands: `raft add-step` for the entry workflow a
  project will call, and the assembled `main.nf` compiling under the release's Nextflow
  with stand-ins. In the item that offers the cut, say that this was done and give the
  call `add-step` wrote.
  Evidence: requirement. Pointer: inbox item
  `2026-10-27_prove_a_run_can_be_assembled_before_a_release_is_offered_for.md`.
* RAF-AM07: Write a cut recipe as one pasteable block holding the cut and the freeze, with
  the check that the tree is read-only as its last line, and list beneath it what each
  part prints when it worked.
  Evidence: requirement. Pointer: inbox item
  `2026-10-27_prove_a_run_can_be_assembled_before_a_release_is_offered_for.md`.

### Paths

* RAF-AM03: Write every path a host process reads, in a command, a parameter file or a
  link, as its host path or as a path relative to its own directory, never as a path that
  exists only in my container.
  Evidence: failure. Pointer: outbox item
  `2026-10-12_faidict_1_links_name_the_container_path_and_dangle_on_the_host.md`.

### Parameter values

* RAF-AM04: State the value a canine run uses for a parameter by reading it in
  `lens.canine.config`, never from the upstream human configuration it was forked from.
  Evidence: failure. Pointer: outbox item
  `2026-10-14_the_cta_arm_needs_a_list_file_route_and_an_expression_threshold.md`.

### Temporary files

* RAF-AM05: Put a session's temporary files under `scratch/`, never under `/tmp`.
  Evidence: failure. Pointer: D-178.
