# Changelog

## Unreleased

- **Every number this library writes to YAML carries its digits.** `yaml::write_yaml`
  and `yaml::as.yaml` default to `precision = getOption("digits")`, which is 7, and a
  number between 1e-4 and 1 is then written in fixed notation with seven decimals, so its
  leading zeros eat the significant digits: a rate of 0.000361650 reached a manifest as
  0.0003616. Whatever of the contract helper is promoted here passes `precision = 15`,
  which keeps what a double holds without printing the binary tail. Found by the CAR
  project's analysis agent, 2026-10-13, and fixed in that project's own helper; the other
  two projects still have it.

## 0.2.0

- `fingerprint()`, `check_fingerprint()` and `fingerprint_message()`: the deterministic
  identity of the object a declared step produced, and the guard a writer calls with it,
  so an object no declared step explains stops the script that makes it rather than
  reaching an auditor. Ported unchanged from the Brudno project's `scripts/lib/contract.R`,
  where D-75 put it first; the seed, the sampling cap and the hashed structure are the
  same, so a fingerprint recorded there still compares equal (D-232).
- `tests/testthat/test-fingerprint.R`: sixteen cases, including the four the architecture
  review of 2026-10-15 named for this class of check (REV-02) — sign reversal, row
  permutation, a changed axis and a changed value.

## 0.1.0

- The package skeleton, `agentanalysis_version()`, the validation layout and the release
  script.
