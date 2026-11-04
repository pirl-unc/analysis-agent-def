#!/usr/bin/env bash
# canine_support_submit.sh: send the canine-support branch of each of the seven canine LENS
# repositories to the LENS maintainer, for LENS v1.9.4 (the user, 2026-10-22, RAF-U15, D-349).
# Run it on a Longleaf login node, from any directory, in one of two forms:
#
#   bash /proj/bgvincentlab/users/dbortone/raft_assistant_agent/tools/canine_support_submit.sh push
#   bash /proj/bgvincentlab/users/dbortone/raft_assistant_agent/tools/canine_support_submit.sh bundle <new directory>
#
# push    pushes refs/heads/canine-support of each repository in the development clone to
#         https://gitlab.com/reproducible-analyses-framework-and-tools/<repository>.git, as a
#         branch of the same name. It never forces: a canine-support branch already on GitLab at
#         another commit is refused there and reported. It needs write access to the group and a
#         GitLab credential for git over HTTPS. Running it again pushes nothing new.
# bundle  writes one git bundle per repository into <new directory>, which must not exist yet:
#         <repository path with / as _>.canine-support.bundle, holding the commits from the
#         fork-point tag lens-v1.9.2 to canine-support, plus SHA256SUMS. Each bundle is checked
#         with `git bundle verify` before the script finishes. Send the bundles by email.
#
# Before either form does anything, every repository's canine-support must be at the commit
# canine_support_lens-v1.9.4.tsv, beside this script, names; otherwise nothing is sent or written.
# It reads the development clone and changes nothing in it.
#
# Written by the RAFT assistant on 2026-10-22. Tested in the agent image against stand-in
# repositories (tests/test_canine_support_submit.py), and the bundle form on the development
# clone with the bundles written to scratch; neither form has run on the host.
set -euo pipefail

die() { echo "canine_support_submit: $*" >&2; exit 2; }

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TABLE="${CANINE_SUPPORT_TABLE:-$HERE/canine_support_lens-v1.9.4.tsv}"
DEV_CLONE_DIR="${DEV_CLONE_DIR:-/proj/bgvincentlab/users/dbortone/workflows_dev/repo}"
GITLAB_URL="${GITLAB_URL:-https://gitlab.com}"
GROUP="reproducible-analyses-framework-and-tools"
BRANCH="canine-support"
FORK_TAG="lens-v1.9.2"

MODE="${1:-}"
case "$MODE" in
  push) [ $# -eq 1 ] || die "usage: canine_support_submit.sh push" ;;
  bundle) [ $# -eq 2 ] || die "usage: canine_support_submit.sh bundle <new directory>"
          OUT="${2%/}"
          [ ! -e "$OUT" ] || die "$OUT already exists; name a new directory"
          [ -d "$(dirname "$OUT")" ] || die "the parent of $OUT does not exist" ;;
  *) die "usage: canine_support_submit.sh push | bundle <new directory>" ;;
esac
[ -r "$TABLE" ] || die "cannot read $TABLE"
command -v git >/dev/null || die "git is not on PATH"

# Check every row before sending anything.
repos=() commits=()
while IFS=$'\t' read -r repo commit; do
  [ "$repo" = repository ] && continue
  [ -n "$repo" ] || continue
  case "$repo" in "$GROUP"/*) ;; *) die "$repo is not in the group $GROUP" ;; esac
  src="$DEV_CLONE_DIR/${repo#"$GROUP"/}"
  [ -d "$src" ] || die "$repo: no repository at $src"
  tip=$(git -C "$src" rev-parse --verify --quiet "refs/heads/$BRANCH^{commit}" || true)
  [ -n "$tip" ] || die "$repo: $src has no branch $BRANCH"
  [ "$tip" = "$commit" ] || die "$repo: $BRANCH is at $tip, not at $commit as $(basename "$TABLE") names; nothing was sent"
  fork=$(git -C "$src" rev-parse --verify --quiet "refs/tags/$FORK_TAG^{commit}" || true)
  [ -n "$fork" ] || die "$repo: $src has no tag $FORK_TAG"
  git -C "$src" merge-base --is-ancestor "$fork" "$commit" || die "$repo: $commit does not descend from $FORK_TAG"
  repos+=("$repo") commits+=("$commit")
done < "$TABLE"
[ ${#repos[@]} -gt 0 ] || die "$TABLE names no repository"
echo "checked: ${#repos[@]} repositories, each $BRANCH at its recorded commit"

if [ "$MODE" = push ]; then
  failed=0
  for i in "${!repos[@]}"; do
    repo=${repos[$i]} commit=${commits[$i]}
    src="$DEV_CLONE_DIR/${repo#"$GROUP"/}"
    url="$GITLAB_URL/$repo.git"
    echo "== $repo"
    if git -C "$src" push "$url" "refs/heads/$BRANCH:refs/heads/$BRANCH"; then
      there=$(git ls-remote "$url" "refs/heads/$BRANCH" | cut -f1)
      if [ "$there" = "$commit" ]; then
        echo "OK $repo: $BRANCH is at $commit on GitLab"
      else
        echo "FAILED $repo: GitLab's $BRANCH is at '${there}', not $commit" >&2; failed=$((failed + 1))
      fi
    else
      echo "FAILED $repo: the push was refused (above)" >&2; failed=$((failed + 1))
    fi
  done
  [ "$failed" -eq 0 ] || die "$failed of ${#repos[@]} repositories not pushed; running this again retries them"
  echo "pushed: ${#repos[@]} of ${#repos[@]} repositories, branch $BRANCH"
  exit 0
fi

mkdir "$OUT.incomplete"
for i in "${!repos[@]}"; do
  repo=${repos[$i]} commit=${commits[$i]}
  src="$DEV_CLONE_DIR/${repo#"$GROUP"/}"
  name="$(echo "${repo#"$GROUP"/}" | tr / _).$BRANCH.bundle"
  git -C "$src" bundle create "$OUT.incomplete/$name" "refs/tags/$FORK_TAG..refs/heads/$BRANCH" 2>/dev/null
  git -C "$src" bundle verify --quiet "$OUT.incomplete/$name" 2>/dev/null || die "$name does not verify against $src"
  head=$(git bundle list-heads "$OUT.incomplete/$name" "refs/heads/$BRANCH" | cut -d' ' -f1)
  [ "$head" = "$commit" ] || die "$name holds $BRANCH at '$head', not $commit"
  echo "OK $name: $BRANCH at $commit, needs $FORK_TAG ($(git -C "$src" rev-parse "refs/tags/$FORK_TAG^{commit}"))"
done
(cd "$OUT.incomplete" && sha256sum -- *.bundle > SHA256SUMS)
mv "$OUT.incomplete" "$OUT"
echo "written: ${#repos[@]} bundles and SHA256SUMS in $OUT"
