#!/usr/bin/env bash
# Puts the self-antigen read-count change (lenstools module 3c8b2a8, the 5' UTR offset for a dog
# transcript) into the v0.1.5 cut, for the user's "yes" on hold B44. Run on the host before the
# cut, as one command, from any directory:
#   bash /proj/bgvincentlab/users/dbortone/raft_assistant_agent/projects/Hess_DH82_Neoantigen_2026/dev_clone/take_self_utr_offset.sh
#
# What it does, in the development clone that dev_clone.env names and in clone_commits.tsv beside
# this file:
#   - refuses unless the lenstools module's working tree is clean, canine-lens-v1.9.2 is checked
#     out, and its tip is db35832 (the cut's lenstools commit before this decision) or already
#     3c8b2a8;
#   - fast-forwards canine-lens-v1.9.2 to 3c8b2a8, the one commit after db35832 on the side branch
#     canine-self-utr-offset-proposal (git merge --ff-only, so nothing but that commit is taken);
#   - names 3c8b2a8 in clone_commits.tsv's lenstools row, with the reason added to its `why`.
# A second run changes nothing and says so. Without this, the cut takes db35832, as for "no".
#
# The cut (create_dev_clone.sh --release) then takes 3c8b2a8, and its lenstools confirmation
# prints 3c8b2a8475ea4bcc2ca685e954a65b60fc77e7c8. TAKE_UTR_DEV_CLONE_DIR exists for
# tests/test_take_self_utr_offset.py; leave it unset on the host. Host requirements: bash, git,
# awk, mv.
set -euo pipefail

OLD=db3583284f1ca9e8cf774b817aff522bd533f3f4
NEW=3c8b2a8475ea4bcc2ca685e954a65b60fc77e7c8
BRANCH=canine-lens-v1.9.2
REPO=reproducible-analyses-framework-and-tools/modules/tools/lenstools
WHY="; get_peptide_read_count adds the 5' UTR offset for an ENSCAFT transcript too, in a patched copy of the image's rna_utils.py that the task makes and checks (the user, 2026-10-20, B44)"

die() { echo "take_self_utr_offset: $*" >&2; exit 2; }

here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
# shellcheck source=dev_clone.env
source "$here/dev_clone.env"
clone=${TAKE_UTR_DEV_CLONE_DIR:-$DEV_CLONE_DIR}
src="$clone/${REPO#reproducible-analyses-framework-and-tools/}"
table="$here/clone_commits.tsv"

[[ -d "$src/.git" ]] || die "no Git repository at $src"
[[ -f "$table" ]] || die "no $table"
[[ -z "$(git -C "$src" status --porcelain)" ]] || die "the working tree of $src is not clean; nothing was changed"
head=$(git -C "$src" symbolic-ref --quiet --short HEAD || true)
[[ "$head" == "$BRANCH" ]] || die "$src has '$head' checked out, not $BRANCH; nothing was changed"
git -C "$src" cat-file -e "$NEW^{commit}" 2>/dev/null || die "$src holds no commit $NEW"
tip=$(git -C "$src" rev-parse "refs/heads/$BRANCH")
row=$(awk -F'\t' -v r="$REPO" '$1 == r { print $2 }' "$table")
[[ -n "$row" ]] || die "$table has no row for $REPO"

if [[ "$tip" == "$NEW" && "$row" == "$NEW" ]]; then
  echo "take_self_utr_offset: already done; $BRANCH is at $NEW and clone_commits.tsv names it"
  exit 0
fi
[[ "$tip" == "$OLD" || "$tip" == "$NEW" ]] || die "$BRANCH is at $tip, not $OLD; the clone changed after 2026-10-20, so nothing was changed"
[[ "$row" == "$OLD" || "$row" == "$NEW" ]] || die "clone_commits.tsv names $row for lenstools, not $OLD; nothing was changed"

if [[ "$tip" == "$OLD" ]]; then
  git -C "$src" merge --quiet --ff-only "$NEW" || die "git merge --ff-only $NEW failed in $src"
fi
[[ "$(git -C "$src" rev-parse "refs/heads/$BRANCH")" == "$NEW" ]] || die "$BRANCH did not reach $NEW"

if [[ "$row" == "$OLD" ]]; then
  awk -F'\t' -v OFS='\t' -v r="$REPO" -v new="$NEW" -v why="$WHY" \
    '$1 == r { $2 = new; $4 = $4 why } { print }' "$table" > "$table.new"
  mv "$table.new" "$table"
fi
echo "take_self_utr_offset: $BRANCH of the lenstools module is at $NEW and clone_commits.tsv names it; the cut's lenstools confirmation prints $NEW"
