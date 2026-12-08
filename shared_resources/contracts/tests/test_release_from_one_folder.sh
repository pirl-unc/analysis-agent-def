#!/usr/bin/env bash
# Exercise the folded-layout release of the analysis contract in a simulated repository.
#
# IN AN AGENT SESSION: bash tests/test_release_from_one_folder.sh
#
# It builds a repository that holds a contract working folder as one folder, releases
# twice, and checks what each release refuses and what it writes. The source is a small
# stand-in with the same shape as the contract's folder, so the real test suite is not
# what is being timed here; one case replaces it with a suite that fails, to check that a
# failing suite stops the release.
set -uo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
SCRIPT="$HERE/../tools/release.sh"     # the release this folder's own step runs
pass=0; fail=0
ok()   { printf 'ok    %s\n' "$1"; pass=$((pass+1)); }
bad()  { printf 'FAIL  %s\n' "$1"; fail=$((fail+1)); }
check() { if [[ "$2" == "$3" ]]; then ok "$1"; else bad "$1 (got '$2', wanted '$3')"; fi; }

TMP="$(mktemp -d)"
TOP="$TMP/analysis_agent_def"
CONTRACTS="$TOP/shared_resources/contracts"
SOURCE="$CONTRACTS/repo"
mkdir -p "$SOURCE/tools" "$SOURCE/contract" "$SOURCE/tests" "$CONTRACTS/versions"
cp "$SCRIPT" "$SOURCE/tools/release.sh"
printf '__pycache__/\n*.pyc\n.pytest_cache/\n' > "$SOURCE/.gitignore"
echo "0.1.68" > "$SOURCE/VERSION"
echo "the audit contract" > "$SOURCE/contract/audit_contract.md"
cat > "$SOURCE/CHANGELOG.md" <<'MD'
# Changelog

## Unreleased

- **Something held back** (`contract/audit_contract.md`).

## 0.1.68

- The first release from the folded layout (`contract/audit_contract.md`, `VERSION`).
MD
cat > "$SOURCE/tests/test_nothing.py" <<'PY'
def test_nothing():
    assert True
PY
git -C "$TOP" init -q
git -C "$TOP" add -A
git -C "$TOP" -c user.name=t -c user.email=t@t commit -q -m "the contract as one folder"

run() { bash "$SOURCE/tools/release.sh" "$@" > "$TMP/out.txt" 2>&1; echo $?; }

# 1. --check changes nothing.
rc="$(run --check)"
check "--check passes" "$rc" 0
check "and released nothing" "$(ls "$CONTRACTS/versions" | wc -l)" 0

# 2. The first release from the folder.
rc="$(run)"
check "the release succeeds" "$rc" 0
check "it exported the committed folder" "$(cat "$CONTRACTS/versions/v0.1.68/contract/audit_contract.md" 2>/dev/null)" "the audit contract"
check "RELEASE_COMMIT names the commit" "$(cat "$CONTRACTS/versions/v0.1.68/RELEASE_COMMIT" 2>/dev/null)" "$(git -C "$TOP" rev-parse HEAD)"
check "the tag names the resource and the version" "$(git -C "$TOP" tag --list)" contract-v0.1.68
grep -q "no previous release to compare with" "$TMP/out.txt" && ok "the first release skips the changed-file check" || bad "it did not say the check was skipped"

# 3. The same version is released once.
rc="$(run)"
check "releasing the same version refuses" "$rc" 1
grep -q "already tagged" "$TMP/out.txt" && ok "and says it is tagged" || bad "no message about the tag"

# 4. A changed file named nowhere in the entry refuses.
echo "0.1.69" > "$SOURCE/VERSION"
echo "a new rule" >> "$SOURCE/contract/audit_contract.md"
echo "a schema" > "$SOURCE/contract/project_layout.md"
python3 - "$SOURCE/CHANGELOG.md" <<'PY'
import sys
p = sys.argv[1]; s = open(p).read()
s = s.replace("## 0.1.68", "## 0.1.69\n\n- A rule added to the audit contract (`contract/audit_contract.md`).\n\n## 0.1.68", 1)
open(p, "w").write(s)
PY
git -C "$TOP" add -A
git -C "$TOP" -c user.name=t -c user.email=t@t commit -q -m "a rule and a layout file"
rc="$(run)"
check "a changed file named nowhere refuses" "$rc" 1
grep -q "project_layout.md" "$TMP/out.txt" && ok "and names the file left out of the entry" || bad "the refusal does not name the file"

# 5. Naming it releases, and the changed-file list came from the tag.
python3 - "$SOURCE/CHANGELOG.md" <<'PY'
import sys
p = sys.argv[1]; s = open(p).read()
s = s.replace("- A rule added to the audit contract (`contract/audit_contract.md`).",
              "- A rule added to the audit contract (`contract/audit_contract.md`), and where a project keeps its files (`contract/project_layout.md`).", 1)
open(p, "w").write(s)
PY
git -C "$TOP" add -A
git -C "$TOP" -c user.name=t -c user.email=t@t commit -q -m "name both files in the entry"
rc="$(run)"
check "naming every changed file releases" "$rc" 0
grep -q "every file changed since contract-v0.1.68 is named" "$TMP/out.txt" && ok "and the list came from the previous tag" || bad "the list did not come from the tag"

# 6. With the previous tag gone, the list comes from the released copy on disk.
git -C "$TOP" tag -d contract-v0.1.68 >/dev/null 2>&1
git -C "$TOP" tag -d contract-v0.1.69 >/dev/null 2>&1
echo "0.1.70" > "$SOURCE/VERSION"
echo "another rule" >> "$SOURCE/contract/audit_contract.md"
python3 - "$SOURCE/CHANGELOG.md" <<'PY'
import sys
p = sys.argv[1]; s = open(p).read()
s = s.replace("## 0.1.69", "## 0.1.70\n\n- Another rule in the audit contract (`contract/audit_contract.md`).\n\n## 0.1.69", 1)
open(p, "w").write(s)
PY
git -C "$TOP" add -A
git -C "$TOP" -c user.name=t -c user.email=t@t commit -q -m "another rule"
rc="$(run)"
check "with no tag to compare with, the release still runs" "$rc" 0
grep -q "the released copy on disk" "$TMP/out.txt" && ok "and says the list came from the released copy" || bad "no report about where the list came from"

# 7. An uncommitted change refuses, naming the file.
echo "0.1.71" > "$SOURCE/VERSION"
rc="$(run)"
check "an uncommitted change refuses" "$rc" 1
grep -q "VERSION" "$TMP/out.txt" && ok "and names it" || bad "the refusal does not name the file"

# 8. A failing test suite stops the release.
cat > "$SOURCE/tests/test_nothing.py" <<'PY'
def test_nothing():
    assert False
PY
python3 - "$SOURCE/CHANGELOG.md" <<'PY'
import sys
p = sys.argv[1]; s = open(p).read()
s = s.replace("## 0.1.70", "## 0.1.71\n\n- A check of the test gate (`tests/test_nothing.py`, `VERSION`).\n\n## 0.1.70", 1)
open(p, "w").write(s)
PY
git -C "$TOP" add -A
git -C "$TOP" -c user.name=t -c user.email=t@t commit -q -m "a failing suite"
rc="$(run)"
check "a failing suite stops the release" "$rc" 1
check "and the version it refused is not tagged" "$(git -C "$TOP" tag --list 'contract-v0.1.71')" ""
check "and no version folder was written" "$(test -e "$CONTRACTS/versions/v0.1.71" && echo yes || echo no)" no

# 6. The contract as its own folder, with no repo/ level: versions/ sits inside the
#    source, untracked, and a released copy on disk with no tag is compared against.
FLAT="$TMP/flat/analysis_agent_def"
FC="$FLAT/shared_resources/contracts"
mkdir -p "$FC/tools" "$FC/contract" "$FC/tests" "$FC/versions/v0.1.67/contract"
cp "$SCRIPT" "$FC/tools/release.sh"
printf '__pycache__/\n*.pyc\n.pytest_cache/\nversions/\n' > "$FC/.gitignore"
echo "0.1.68" > "$FC/VERSION"
echo "the audit contract" > "$FC/contract/audit_contract.md"
echo "the older audit contract" > "$FC/versions/v0.1.67/contract/audit_contract.md"
printf "def test_nothing():\n    assert True\n" > "$FC/tests/test_nothing.py"
printf '# Changelog\n\n## Unreleased\n\n## 0.1.68\n\n- A release with no repo/ level (`contract/audit_contract.md`, `tools/release.sh`, `tests/test_nothing.py`, `.gitignore`).\n' > "$FC/CHANGELOG.md"
git -C "$FLAT" init -q
git -C "$FLAT" add -A
git -C "$FLAT" -c user.name=t -c user.email=t@t commit -q -m "the contract with no repo/ level"
rc="$(bash "$FC/tools/release.sh" > "$TMP/out.txt" 2>&1; echo $?)"
check "a contract with versions/ inside its own folder releases" "$rc" 0
check "into that versions/ folder" "$(cat "$FC/versions/v0.1.68/contract/audit_contract.md" 2>/dev/null)" "the audit contract"
grep -q "every file changed since v0.1.67" "$TMP/out.txt" && ok "and compares against the copy on disk, leaving versions/ itself out" || bad "the changed-file check did not run against v0.1.67: $(tail -3 "$TMP/out.txt")"

echo
echo "$pass passed, $fail failed"
python3 -c "import shutil,sys; shutil.rmtree(sys.argv[1], ignore_errors=True)" "$TMP"
[[ "$fail" == 0 ]]
