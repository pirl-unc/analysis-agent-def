#!/usr/bin/env bash
# Release the analysis contract, whose working folder is one folder of the repository
# that holds it: check, tag, export, verify.
#
#     cd <shared_resources>/contracts
#     bash repo/tools/release.sh            # release the version in repo/VERSION
#     bash repo/tools/release.sh --check    # run every check, change nothing
#
# WHY THIS EXISTS. The procedure was four commands in contract/versioning.md, pasted by
# hand each time. Pasted commands skip the checks that are not in them: one version was
# tagged with its changelog entry written below an older one's, and another shipped a
# change its entry said was not released. The checks below are the ones those two
# releases needed.
#
# WHAT IT REFUSES TO DO. It does not tag when the working folder has uncommitted changes,
# when the version is already released, when the changelog's newest entry is not this
# version, when a file changed since the previous release is named nowhere in that entry
# (META-V08d), or when the test suite fails. It never edits VERSION or CHANGELOG.md: what
# to release is decided before it runs.
#
# WHAT IT DOES NOT TOUCH. No project lock, and no version folder other than the new one.
# A project reads the newest release, so a release reaches every project at its agents'
# next start; a held-out run reads the release its own copy's lock names, and removing an
# old version needs positive evidence that nothing pins it.
#
# WHAT CHANGED WITH THE FOLD. The working folder is tracked in the repository around it
# rather than being a repository of its own, so every check reads that one folder: the
# uncommitted check, the changed-file list, the tag (named for the resource and the
# version, since one repository now carries several resources' tags) and the export. The
# file-by-file comparison against the newest released copy is what the changed-file check
# falls back on where the previous release's commit is not in the repository any more.
set -euo pipefail

CHECK_ONLY=0
[ "${1:-}" = "--check" ] && CHECK_ONLY=1

HERE="$(cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")" && pwd)"   # .../<source>/tools
SOURCE="$(dirname "$HERE")"
# The released copies sit beside the source folder (<contracts>/repo next to
# <contracts>/versions) or, since the contract lost its repo/ level, inside it
# (<contracts>/versions, untracked). Either is read.
if [ -d "$SOURCE/versions" ]; then CONTRACTS="$SOURCE"; else CONTRACTS="$(dirname "$SOURCE")"; fi
VERSIONS="$CONTRACTS/versions"

fail() { echo "release: $1" >&2; exit 1; }

[ -d "$VERSIONS" ] || fail "no versions/ folder at $VERSIONS"
V="v$(tr -d ' \n' < "$SOURCE/VERSION")"
[ -n "$V" ] && [ "$V" != "v" ] || fail "$SOURCE/VERSION is empty"
TAG="contract-$V"
echo "== releasing $V"

# The repository that holds the working folder, and the folder's path inside it.
TOP="$(git -C "$SOURCE" rev-parse --show-toplevel 2>/dev/null || true)"
[ -n "$TOP" ] || fail "Git cannot read a repository at $SOURCE from here"
REL="${SOURCE#"$TOP"/}"
[ "$REL" != "$SOURCE" ] || fail "$SOURCE is the root of its repository, not a folder inside one"
echo "   repository: $TOP"
echo "   folder:     $REL"

# 1. The folder is the thing being released, so nothing in it may be uncommitted. What a
#    test run leaves behind is not a change: the suite runs here, and a release asked for
#    straight after a `--check` run refused on the cache folders pytest had written.
DIRTY="$(git -C "$TOP" status --porcelain --untracked-files=normal -- "$REL" \
    | grep -v -E '(^|/)(__pycache__|\.pytest_cache)/?$' || true)"
[ -z "$DIRTY" ] || fail "the working folder has uncommitted changes:
$DIRTY"
HEADC="$(git -C "$TOP" rev-parse HEAD)"

# 2. A version is released once. Re-releasing would silently change what a held-out run's
#    lock, or a reader, resolves to that version folder.
! git -C "$TOP" rev-parse -q --verify "refs/tags/$TAG" >/dev/null || fail "$TAG is already tagged"
[ ! -e "$VERSIONS/$V" ] || fail "$VERSIONS/$V already exists"

# 3. The changelog's newest entry is this version. A reader scanning the top of the file
#    must see what was released last.
# The newest version entry, skipping the `## Unreleased` section, which holds what is
# kept back for a later release and sits at the top where a reader looks first.
NEWEST="$(grep -m1 '^## [0-9]' "$SOURCE/CHANGELOG.md" | sed 's/^## *//')"
[ "v$NEWEST" = "$V" ] || fail "the changelog's newest entry is '$NEWEST', not ${V#v}"

# 4. Every file changed since the previous release is named in that entry (META-V08d).
#    CHANGELOG.md and VERSION are the release's own bookkeeping and are exempt.
#    Where the previous release's tag is in the repository, the list is Git's. Where it is
#    not, which is every release the histories before the fold would have named, the list
#    is the file-by-file difference against the newest released copy on disk.
PREVTAG="$(git -C "$TOP" describe --tags --abbrev=0 --match 'contract-v*' 2>/dev/null || true)"
PREVDIR="$(ls -d "$VERSIONS"/v* 2>/dev/null | sort -V | tail -1 || true)"
CHANGED=""; SINCE=""
if [ -n "$PREVTAG" ]; then
    CHANGED="$(git -C "$TOP" diff "$PREVTAG..HEAD" --name-only -- "$REL" | sed "s|^$REL/||")"
    SINCE="$PREVTAG"
elif [ -n "$PREVDIR" ]; then
    SINCE="$(basename "$PREVDIR") (the released copy on disk; its commit is not in $TOP)"
    # `diff` exits non-zero when it finds a difference, which under pipefail would end
    # the release where finding differences is the whole point.
    CHANGED="$( { diff -rq -x RELEASE_COMMIT -x __pycache__ -x versions -x .pytest_cache "$PREVDIR" "$SOURCE" 2>/dev/null || true; } \
        | sed -n -e "s|^Files $PREVDIR/\(.*\) and .* differ$|\1|p" \
                 -e "s|^Only in $SOURCE[/]*\(.*\): \(.*\)$|\1/\2|p" \
        | sed 's|^/||' \
        | while read -r f; do
              # A file Git does not track is never exported, so it is not a change.
              [ -e "$SOURCE/$f" ] && ! git -C "$TOP" ls-files --error-unmatch -- "$REL/$f" >/dev/null 2>&1 \
                  && continue
              echo "$f"
          done)"
fi
if [ -n "$SINCE" ]; then
    # Compiled python and test caches are never named in a changelog entry.
    CHANGED="$(grep -v -E '(^|/)(__pycache__|\.pytest_cache)/|\.pyc$' <<< "$CHANGED" || true)"
    ENTRY="$(awk '/^## [0-9]/{v++} v==1 && /^## /{n++} v==1 && n<2' "$SOURCE/CHANGELOG.md")"
    UNNAMED=""
    while read -r f; do
        [ -n "$f" ] || continue
        case "$f" in CHANGELOG.md|VERSION) continue;; esac
        # A file counts as named by its path or by its basename: an entry that says
        # `audit_contract.md` has named contract/audit_contract.md.
        if ! grep -qF "$f" <<< "$ENTRY" && ! grep -qF "$(basename "$f")" <<< "$ENTRY"; then
            UNNAMED="$UNNAMED  $f"$'\n'
        fi
    done <<< "$CHANGED"
    [ -z "$UNNAMED" ] || fail "changed since $SINCE but named nowhere in the ${V#v} entry:
$UNNAMED  Name each one's change in the entry, or do not tag (META-V08d)."
    echo "   every file changed since $SINCE is named in the entry"
else
    echo "   no previous release to compare with; the changed-file check is skipped"
fi

# 5. The tests pass in the folder being released. The cluster's own python has no pytest,
#    so where it is missing the suite runs in the agent image named beside this script,
#    whose checksum is checked first because the image folder is writable by an agent.
run_tests() {
    if python3 -c "import pytest" 2>/dev/null; then
        ( cd "$SOURCE" && python3 -m pytest tests/ -q -p no:cacheprovider )
        return
    fi
    local pin="$HERE/release_image.yaml"
    [ -f "$pin" ] || fail "this python has no pytest and $pin does not say which image to run them in"
    local field; field() { sed -n "s/^$1: *//p" "$pin" | tr -d ' \r'; }
    # The images folder is beside the contracts folder where both sit in one shared
    # resources folder, and in the general domain's shared resources where the tree keeps
    # the two domains apart. IMAGES names it outright.
    local images="${IMAGES:-}"
    if [ -z "$images" ]; then
        for cand in "$CONTRACTS/../images" "$CONTRACTS/../../../meta/agent_def/shared_resources/images"; do
            [ -d "$cand/versions" ] && { images="$cand"; break; }
        done
    fi
    [ -n "$images" ] || fail "this python has no pytest and no images folder was found;
  name it: IMAGES=<folder> bash $0"
    local image="$images/versions/$(field version)/$(field file)"
    [ -f "$image" ] || fail "this python has no pytest and no image at $image (named by $pin)"
    command -v apptainer >/dev/null 2>&1 || fail "this python has no pytest and apptainer is not on PATH;
  run the suite yourself and release from somewhere that has pytest:
      python3 -m pytest $SOURCE/tests -q -p no:cacheprovider"
    echo "   no pytest here; running the suite in $(field version)/$(field file)"
    local got; got="$(sha256sum "$image" | cut -d" " -f1)"
    [ "$got" = "$(field sha256)" ] || fail "the image $image has sha256 $got, not the $(field sha256) $pin names"
    apptainer exec --bind "$CONTRACTS" --bind "$images" "$image" bash -c "cd '$SOURCE' && python3 -m pytest tests/ -q -p no:cacheprovider"
}
if [ -d "$SOURCE/tests" ]; then
    run_tests || fail "the test suite fails; nothing was tagged"
fi

if [ "$CHECK_ONLY" = 1 ]; then
    echo "== --check: every check passed, nothing was changed"
    exit 0
fi

# 6. Tag, export the committed folder (a plain copy, not a worktree), record the commit.
SNAP="$(mktemp -d)"; trap 'rm -rf "$SNAP"' EXIT
mkdir -p "$SNAP/export"
git -C "$TOP" archive "HEAD:$REL" | tar -x -C "$SNAP/export"
git -C "$TOP" tag "$TAG" "$HEADC"
mkdir "$VERSIONS/$V"
cp -a "$SNAP/export/." "$VERSIONS/$V/"
echo "$HEADC" > "$VERSIONS/$V/RELEASE_COMMIT"

# 7. The released folder must match the commit it names, which is what the generated
#    system state checks for drift afterwards.
DRIFT="$(diff -rq -x RELEASE_COMMIT -x __pycache__ "$SNAP/export" "$VERSIONS/$V" || true)"
if [ -n "$DRIFT" ]; then
    git -C "$TOP" tag -d "$TAG" >/dev/null 2>&1 || true
    fail "the released folder differs from $HEADC:
$DRIFT"
fi

echo "== released $V at $HEADC"
echo "   folder:  $VERSIONS/$V"
echo "   next:    every project reads the newest release at its agents' next start, so"
echo "            nothing is moved by hand; regenerate the system state."
