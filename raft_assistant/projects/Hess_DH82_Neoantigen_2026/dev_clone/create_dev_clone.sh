#!/usr/bin/env bash
# Creates the development clone of the lab's canine LENS (D-167, RAF-U11) and its record,
# in one action (download-provenance DLP-R07); or, with --release, cuts a workflows release
# with the runnable RAFT environment built inside it (the user, 2026-10-09).
#
# Run on the host, as one command, naming a directory that does not exist yet:
#   bash <setup>/projects/Hess_DH82_Neoantigen_2026/dev_clone/create_dev_clone.sh DIR
#   bash <setup>/projects/Hess_DH82_Neoantigen_2026/dev_clone/create_dev_clone.sh --release VERSION DIR
#
# The clone holds every repository the fork-point table pins, because a release must be
# one pinned tree. repositories.tsv (columns `repository`, `why`) is generated from the
# table, never edited:
#   bash create_dev_clone.sh --list > repositories.tsv
# prints one row per table row, in table order, with the row's role and how a run reaches
# the repository as its `why`. The script refuses to start unless repositories.tsv is
# exactly that output, so the list cannot drift from the table it was generated from.
#
# For each repository in repositories.tsv, it looks up the repository's row in the
# fork-point table that dev_clone.env pins, clones it from ${GITLAB_URL}/<repository>.git
# into DIR/<repository without ${GITLAB_GROUP}/>, and checks out the table's commit. Then
# it verifies what it got and writes DIR/README.md. It refuses to start while
# repositories.tsv names no repository, while it differs from the table, while a
# repository is outside the group, or while the table's SHA-256 is not the pinned one.
#
# The verification for each repository:
#   - HEAD is the table's commit;
#   - the table's ref, as a tag, resolves to that commit (a moved tag is refused);
#   - the working tree is clean.
# The remote branch of the same name is recorded, not required: a moved branch does not
# change what was checked out.
#
# The development clone is made in DIR.incomplete and renamed to DIR only when every
# repository has passed and README.md is written, so DIR never exists without its record.
# On a failure, DIR.incomplete is left in place for inspection, and the next run refuses
# to start until it is removed. The commands are run from inside DIR.incomplete with
# relative paths, so README.md records them exactly as run, and they work again from
# inside DIR.
#
# Release mode (--release VERSION DIR) clones and verifies the same repositories, then
# builds the environment that release.env pins into DIR/env:
#   - env/python/: the standalone CPython build, refused unless its archive's SHA-256 is
#     PYTHON_SHA256 and the interpreter reports PYTHON_VERSION. The venv is built on it, so
#     it borrows no interpreter from the host (the user, 2026-10-10);
#   - env/wheels/: the RAFT wheel, fetched from RAFT_WHEEL_URL and refused unless its
#     SHA-256 is the one the table's `raft` row records; beside it every distribution
#     `pip download` brings for it under release-constraints.txt, recorded with its SHA-256
#     as it arrived;
#   - env/venv/: a virtual environment env/python builds, with the wheel installed from
#     env/wheels and nothing from an index, refused unless its base interpreter is
#     env/python and it holds exactly the distributions release-constraints.txt names
#     (with RAFT, pip and setuptools);
#   - env/venv/bin/nextflow: the Nextflow dist build RAFT's wheel requires, refused unless
#     its SHA-256 is NEXTFLOW_SHA256. It replaces the 23.10.0 launcher that the `nextflow`
#     PyPI package (a requirement of RAFT's wheel) installs, which would download an
#     unverified runtime on first use;
#   - env/java/: the Temurin JRE, refused unless its archive's SHA-256 is JAVA_SHA256,
#     with env/venv/bin/java linking to it, so `source env/venv/bin/activate` puts raft,
#     nextflow and java first on PATH.
# A venv names its own absolute path in every script it installs, so a release cannot be
# built in DIR.incomplete and renamed. It is built in DIR, with DIR/INCOMPLETE present
# until README.md is written; on a failure DIR is left with that file in it, and the next
# run refuses to start until DIR is removed. VERSION must be DIR's last component. The
# script does not freeze the release: the user does, with `chmod -R a-w DIR`.
#
# Release mode takes the repositories that clone_commits.tsv names from the development
# clone at DEV_CLONE_DIR (dev_clone.env), each at the commit the file names by its full SHA,
# and every other repository from GitLab at the fork-point table's commit (the user,
# 2026-10-12). clone_commits.tsv has the columns `repository`, `commit`, `branch` and
# `why`; the branch is recorded for a reader and must contain the commit, but the SHA is
# what is checked out. The file must exist in release mode; with its header only, nothing
# comes from the clone. Before anything is created, release mode refuses a row whose commit
# is not a full SHA, a repository the file names twice or that the fork-point table does
# not name, and, in the clone, a commit that is missing, is not on the named branch or does
# not descend from the table's commit, and a working tree that is not clean. The record
# gives each repository's origin and commit, and states that the clone is part of the
# release's provenance and must be kept while the release is pinned. Each repository taken
# from the clone gets a branch named as its fork-point tag, at the clone commit, because
# RAFT clones a module at that name and git takes a branch before a tag (2026-10-17).
#
# Release mode also takes repositories the fork-point table does not name, when
# added_repositories.tsv beside the script names them (the Meta-Agent, 2026-10-27: fastqc
# and multiqc, which have no lens-v1.9.2 branch or tag). Its columns are `repository`,
# `upstream_branch`, `upstream_commit`, `release_branch` and `why`. Each such repository
# must also be named in clone_commits.tsv, because it comes from the development clone,
# where its changes were made; its upstream commit stands where the table's commit stands
# for the others. Before anything is created, release mode refuses a row whose repository
# the table already names or that is outside the group, whose upstream commit is not a full
# SHA, and, in the clone, an upstream commit that is not on the clone's remote-tracking
# branch origin/<upstream_branch> or that the clone commit does not descend from. Such a
# repository has no fork-point tag to verify; it gets a branch named release_branch at the
# clone commit, as a clone repository from the table does, so RAFT's module load takes it.
# The record names each one, its upstream branch and commit, and why. Without the file,
# nothing is added. Dev mode ignores it: the clone is made from the table.
#
# Written and tested in the agent image (bash 5.3, uutils coreutils 0.10.0, git 2.53);
# runs on the host (GNU coreutils). It relies on bash 4.4 or later ([[ ]], and empty
# arrays under set -u) and uses only forms the two coreutils treat alike: sha256sum takes a file
# operand and never --check, and its digest is the first space-separated field; cut -d,
# wc -l, date -u +FORMAT, uname -n, awk -F'\t' and mv of a directory within one parent.
# git is used through `clone --no-checkout`, `-C DIR`, `checkout --detach`, `rev-parse`,
# `status --porcelain`, `ls-files`, `show -s --format`, `cat-file -e` and
# `merge-base --is-ancestor`, `branch NAME COMMIT` and `clone --branch`, all present since
# git 1.8.5.
# Release mode also uses curl (--fail --silent --show-error --location --output), tar
# -xzf with --strip-components, ln -s, cp, wc -c, and the fetched python's venv and pip
# (download, install --no-index --find-links --constraint, check, freeze --all), all present
# in pip 21.
# tests/test_create_dev_clone.py puts a sha256sum that refuses every option first on
# PATH. It is shown to work on the host only by a host run.
set -euo pipefail

# The rest of the script is one brace group, so bash reads all of it before running any of
# it. Bash otherwise reads a script as it runs, and an edit to this file during a cut runs the
# new file's text from the old file's offset. The v0.1.2 cut began at 02:52:49Z on 2026-10-17,
# this file was rewritten at 02:55, and the cut stopped after its environment, with INCOMPLETE
# still in place.
{

here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
script="$here/$(basename "${BASH_SOURCE[0]}")"
# shellcheck source=dev_clone.env
source "$here/dev_clone.env"

die() { echo "dev clone: $*" >&2; exit 2; }

mode=dev version=
if [[ "${1:-}" == --release ]]; then
  (( $# == 3 )) || die "--release takes two arguments: the version and the directory to create"
  mode=release version=$2
  shift 2
fi
(( $# == 1 )) || die "one argument: the directory to create, as an absolute path, or --list"
[[ "$mode" == dev || "$1" != --list ]] || die "--list takes no --release"
command -v git >/dev/null || [[ "$1" == --list ]] || die "git is not on PATH"

# The fork point must be the one recorded before anything else happens.
table="$here/$FORK_POINT_TABLE"
[[ -f "$table" ]] || die "no fork-point table $table"
table_sha256=$(sha256sum "$table" | cut -d' ' -f1)
[[ "$table_sha256" == "$FORK_POINT_TABLE_SHA256" ]] ||
  die "$table has SHA-256 $table_sha256, not $FORK_POINT_TABLE_SHA256"

# repositories.tsv as it must be: every row of the table, in its order. The `why` is the
# row's role and how a run reaches the repository, as the table gives them.
generated_list() {
  printf 'repository\twhy\n'
  awk -F'\t' 'NR > 1 && $2 != "" { print $2 "\t" $1 ": " $7 }' "$table"
}
if [[ "$1" == --list ]]; then
  generated_list
  exit 0
fi

dest=$1
[[ "$dest" == /* ]] || die "'$dest' is not an absolute path"
dest=${dest%/}
[[ -n "$dest" && "$dest" != */.* && "$dest" != *//* ]] || die "'$1' is not a usable directory name"
parent=$(dirname "$dest")
[[ -d "$parent" ]] || die "no directory $parent; create it first"
[[ ! -e "$dest" ]] || die "$dest already exists; name a directory that does not"
if [[ "$mode" == dev ]]; then
  work="$dest.incomplete"
  [[ ! -e "$work" ]] || die "$work is left from a run that failed; inspect it, remove it, and run again"
else
  work="$dest"
fi

# Release mode: everything the environment needs is checked before anything is created.
if [[ "$mode" == release ]]; then
  [[ -f "$here/release.env" ]] || die "no release.env beside the script"
  # shellcheck source=release.env
  source "$here/release.env"
  [[ "$version" =~ ^v[0-9]+\.[0-9]+\.[0-9]+$ ]] || die "'$version' is not a release version such as v0.1.1"
  [[ "$(basename "$dest")" == "$version" ]] || die "$dest does not end in the version $version"
  # Every command below is recorded by joining its arguments with spaces, so a path that
  # holds a space or a shell metacharacter would be recorded wrongly.
  [[ "$dest" =~ ^/[A-Za-z0-9._/+-]+$ ]] || die "'$dest' holds a character other than letters, digits and ._/+-"
  [[ "$(uname -m)" == "$JAVA_ARCH" ]] || die "this host is $(uname -m); the pinned Java is for $JAVA_ARCH"
  [[ "$(uname -m)" == "$PYTHON_ARCH" ]] || die "this host is $(uname -m); the pinned Python is for $PYTHON_ARCH"
  for tool in curl tar; do
    command -v "$tool" >/dev/null || die "$tool is not on PATH"
  done
  # The venv's packages are pinned to these versions; the file is copied into the release.
  [[ -f "$here/release-constraints.txt" ]] || die "no release-constraints.txt beside the script"
  # Which repositories come from the development clone; read once the list is known, below.
  [[ -f "$here/clone_commits.tsv" ]] ||
    die "no clone_commits.tsv beside the script; a release that takes nothing from the clone has one with its header only"

  # The RAFT wheel is the one the table's `raft` row records, by version and SHA-256.
  raft_row=$(awk -F'\t' 'NR > 1 && $1 == "raft" { print $3 "\t" $7 }' "$table")
  [[ -n "$raft_row" && $(printf '%s\n' "$raft_row" | wc -l) -eq 1 ]] ||
    die "the fork-point table has no single row with role raft"
  IFS=$'\t' read -r raft_ref raft_how <<<"$raft_row"
  raft_version=${raft_ref#v}
  [[ "$raft_how" =~ SHA-256\ ([0-9a-f]{64}) ]] || die "the table's raft row records no wheel SHA-256"
  raft_wheel_sha256=${BASH_REMATCH[1]}
  raft_wheel=$(basename "$RAFT_WHEEL_URL")
  [[ "$raft_wheel" == "reproducible_analyses_framework_and_tools-$raft_version-py3-none-any.whl" ]] ||
    die "RAFT_WHEEL_URL names $raft_wheel, not the wheel of version $raft_version that the table records"
  java_archive=$(basename "$JAVA_URL")
  nextflow_file=$(basename "$NEXTFLOW_URL")
  # Saved under the asset's own name: GitHub's URL encodes its "+" as %2B.
  python_archive=$(basename "$PYTHON_URL")
  python_archive=${python_archive//%2B/+}
  for url in "$RAFT_WHEEL_URL" "$NEXTFLOW_URL" "$JAVA_URL" "$PYTHON_URL"; do
    [[ "$url" =~ ^[A-Za-z0-9._/:%+-]+$ ]] || die "the URL '$url' holds a character the record cannot quote"
  done
fi

# The repositories to clone, each with its row of the table.
repos=() whys=() refs=() commits=()
while IFS=$'\t' read -r repo why rest || [[ -n "$repo" ]]; do
  [[ -z "$repo" || "$repo" == repository || "$repo" == \#* ]] && continue
  [[ "$repo" =~ ^[A-Za-z0-9._-]+(/[A-Za-z0-9._-]+)*$ && "/$repo/" != */../* && "/$repo/" != */./* ]] ||
    die "repositories.tsv: '$repo' is not a repository path"
  [[ -n "$why" && -z "${rest:-}" ]] || die "repositories.tsv: '$repo' needs exactly one 'why' column"
  [[ "$repo" == "$GITLAB_GROUP"/?* ]] || die "repositories.tsv: '$repo' is not in the group $GITLAB_GROUP"
  for seen in "${repos[@]}"; do
    [[ "$seen" != "$repo" ]] || die "repositories.tsv names $repo twice"
  done
  rows=$(awk -F'\t' -v r="$repo" 'NR > 1 && $2 == r { print $3 "\t" $4 "\t" $5 }' "$table")
  [[ -n "$rows" ]] || die "$repo is not in the fork-point table"
  [[ $(printf '%s\n' "$rows" | wc -l) -eq 1 ]] || die "$repo has more than one row in the fork-point table"
  IFS=$'\t' read -r ref ref_kind commit <<<"$rows"
  [[ "$ref_kind" == *tag* ]] || die "$repo: the table's ref '$ref' is a '$ref_kind', not a tag, so it cannot be verified"
  [[ "$commit" =~ ^[0-9a-f]{40}$ ]] || die "$repo: the table's commit '$commit' is not a full commit hash"
  repos+=("$repo") whys+=("$why") refs+=("$ref") commits+=("$commit")
done <"$here/repositories.tsv"
# Release mode: repositories added beside the table, from added_repositories.tsv. They are
# appended to the table's, with their upstream commit in the table commit's place.
added=() added_branches=()
for i in "${!repos[@]}"; do added+=("") added_branches+=(""); done
if [[ "$mode" == release && -f "$here/added_repositories.tsv" ]]; then
  while IFS=$'\t' read -r repo up_branch up_commit rel_branch why rest || [[ -n "$repo" ]]; do
    [[ -z "$repo" || "$repo" == repository || "$repo" == \#* ]] && continue
    [[ -n "${up_branch:-}" && -n "${up_commit:-}" && -n "${rel_branch:-}" && -n "${why:-}" && -z "${rest:-}" ]] ||
      die "added_repositories.tsv: '$repo' needs exactly the columns upstream_branch, upstream_commit, release_branch and why"
    [[ "$repo" =~ ^[A-Za-z0-9._-]+(/[A-Za-z0-9._-]+)*$ && "/$repo/" != */../* && "/$repo/" != */./* ]] ||
      die "added_repositories.tsv: '$repo' is not a repository path"
    [[ "$repo" == "$GITLAB_GROUP"/?* ]] || die "added_repositories.tsv: '$repo' is not in the group $GITLAB_GROUP"
    for seen in "${repos[@]}"; do
      [[ "$seen" != "$repo" ]] ||
        die "added_repositories.tsv: $repo is already in the fork-point table or named twice; a repository has one origin"
    done
    [[ "$up_commit" =~ ^[0-9a-f]{40}$ ]] || die "added_repositories.tsv: $repo: '$up_commit' is not a full commit SHA"
    [[ "$up_branch" =~ ^[A-Za-z0-9._/-]+$ ]] || die "added_repositories.tsv: $repo: '$up_branch' is not a branch name the record can quote"
    [[ "$rel_branch" =~ ^[A-Za-z0-9._/-]+$ ]] || die "added_repositories.tsv: $repo: '$rel_branch' is not a branch name the record can quote"
    repos+=("$repo") whys+=("added beside the fork-point table: $why") refs+=("$rel_branch") commits+=("$up_commit")
    added+=(1) added_branches+=("$up_branch")
  done <"$here/added_repositories.tsv"
fi
(( ${#repos[@]} )) ||
  die "not configured yet: repositories.tsv names no repository (columns: repository, why)"
[[ "$(cat "$here/repositories.tsv")" == "$(generated_list)" ]] ||
  die "repositories.tsv is not the list the fork-point table gives; regenerate it with: bash $script --list > $here/repositories.tsv"

# Release mode: the repositories taken from the development clone, each with the commit it
# is checked out at (its SHA) and the clone branch that holds it. Empty for the rest, which
# come from GitLab at the table's commit. Everything is checked before anything is created.
clone_commits=() clone_branches=() clone_whys=() clone_tips=()
for i in "${!repos[@]}"; do
  clone_commits+=("") clone_branches+=("") clone_whys+=("") clone_tips+=("")
done
from_clone=0
if [[ "$mode" == release ]]; then
  while IFS=$'\t' read -r repo commit branch why rest || [[ -n "$repo" ]]; do
    [[ -z "$repo" || "$repo" == repository || "$repo" == \#* ]] && continue
    [[ -n "${commit:-}" && -n "${branch:-}" && -n "${why:-}" && -z "${rest:-}" ]] ||
      die "clone_commits.tsv: '$repo' needs exactly the columns commit, branch and why"
    [[ "$commit" =~ ^[0-9a-f]{40}$ ]] ||
      die "clone_commits.tsv: $repo: '$commit' is not a full commit SHA; a clone commit is named by its SHA, never by a branch alone"
    [[ "$branch" =~ ^[A-Za-z0-9._/-]+$ ]] || die "clone_commits.tsv: $repo: '$branch' is not a branch name the record can quote"
    found=
    for j in "${!repos[@]}"; do
      if [[ "${repos[$j]}" == "$repo" ]]; then found=$j; fi
    done
    [[ -n "$found" ]] || die "clone_commits.tsv: $repo is not in the fork-point table or added_repositories.tsv; a release holds only those repositories"
    [[ -z "${clone_commits[$found]}" ]] ||
      die "clone_commits.tsv names $repo twice; a repository has one origin and one commit"
    clone_commits[$found]=$commit clone_branches[$found]=$branch clone_whys[$found]=$why
    from_clone=$((from_clone + 1))
  done <"$here/clone_commits.tsv"
  for i in "${!repos[@]}"; do
    [[ -z "${added[$i]}" || -n "${clone_commits[$i]}" ]] ||
      die "added_repositories.tsv names ${repos[$i]}, and clone_commits.tsv does not; an added repository comes from the development clone"
  done

  if (( from_clone )); then
    [[ -n "${DEV_CLONE_DIR:-}" ]] || die "clone_commits.tsv names repositories, and dev_clone.env sets no DEV_CLONE_DIR"
    [[ "$DEV_CLONE_DIR" =~ ^/[A-Za-z0-9._/+-]+$ && "$DEV_CLONE_DIR" != */ ]] ||
      die "DEV_CLONE_DIR '$DEV_CLONE_DIR' is not an absolute path of letters, digits and ._/+- without a trailing /"
    [[ -d "$DEV_CLONE_DIR" ]] || die "no development clone at $DEV_CLONE_DIR"
  fi
  for i in "${!repos[@]}"; do
    commit=${clone_commits[$i]} branch=${clone_branches[$i]}
    [[ -n "$commit" ]] || continue
    src="$DEV_CLONE_DIR/${repos[$i]#"$GITLAB_GROUP"/}"
    [[ -e "$src/.git" ]] || die "${repos[$i]}: no repository at $src in the development clone"
    git -C "$src" cat-file -e "$commit^{commit}" 2>/dev/null ||
      die "${repos[$i]}: commit $commit is missing from the development clone at $src"
    tip=$(git -C "$src" rev-parse --verify --quiet "refs/heads/$branch^{commit}" || true)
    [[ -n "$tip" ]] || die "${repos[$i]}: the development clone at $src has no branch $branch"
    git -C "$src" merge-base --is-ancestor "$commit" "$tip" ||
      die "${repos[$i]}: commit $commit is not on branch $branch of $src, so a clone of it would not carry the commit"
    if [[ -n "${added[$i]}" ]]; then
      upstream=$(git -C "$src" rev-parse --verify --quiet "refs/remotes/origin/${added_branches[$i]}^{commit}" || true)
      [[ -n "$upstream" ]] ||
        die "${repos[$i]}: the development clone at $src has no remote-tracking branch origin/${added_branches[$i]}"
      git -C "$src" merge-base --is-ancestor "${commits[$i]}" "$upstream" ||
        die "${repos[$i]}: the upstream commit ${commits[$i]} is not on origin/${added_branches[$i]} in $src"
      git -C "$src" merge-base --is-ancestor "${commits[$i]}" "$commit" ||
        die "${repos[$i]}: commit $commit does not descend from the upstream commit ${commits[$i]}"
    else
      git -C "$src" merge-base --is-ancestor "${commits[$i]}" "$commit" ||
        die "${repos[$i]}: commit $commit does not descend from the fork-point table's commit ${commits[$i]}"
    fi
    dirty=$(git -C "$src" status --porcelain)
    [[ -z "$dirty" ]] ||
      die "${repos[$i]}: the working tree of $src is not clean; a release is not cut while a repository it takes holds uncommitted work"
    clone_tips[$i]=$tip
  done
fi

started=$(date -u +%Y-%m-%dT%H:%M:%SZ)
mkdir "$work"
if [[ "$mode" == dev ]]; then
  # On any failure from here on, by a refusal below or a command that fails under set -e.
  trap 'status=$?; (( status == 0 )) || echo "dev clone: stopped; $work is left for inspection" >&2' EXIT
else
  echo "Release $version is being built by create_dev_clone.sh, started $started. It is not finished while this file exists." >"$work/INCOMPLETE"
  trap 'status=$?; (( status == 0 )) || echo "dev clone: stopped; $work is incomplete (it holds INCOMPLETE); inspect it, remove it, and run again" >&2' EXIT
fi
cd "$work"

# Runs a command and keeps it, as run, for README.md. Every argument has been checked
# above to hold no space or shell metacharacter, so joining with spaces is exact.
commands=()
run() {
  commands+=("$*")
  "$@"
}

trees=() branches=() files=() dates=() heads=() urls=()
for i in "${!repos[@]}"; do
  # The table's commit is the fork point; a repository taken from the development clone is
  # checked out at its clone commit instead, which descends from it.
  ref=${refs[$i]} fork=${commits[$i]}
  # Placed at its path inside the group; every check below and the record use that path.
  repo=${repos[$i]#"$GITLAB_GROUP"/}
  if [[ -n "${clone_commits[$i]}" ]]; then
    url="file://$DEV_CLONE_DIR/$repo" commit=${clone_commits[$i]} wanted="clone_commits.tsv's"
  else
    url="$GITLAB_URL/${repos[$i]}.git" commit=$fork wanted="table's"
  fi
  if [[ "$repo" == */* ]]; then run mkdir -p "$(dirname "$repo")"; fi
  run git clone --quiet --no-checkout "$url" "$repo"
  run git -C "$repo" checkout --quiet --detach "$commit"

  head=$(git -C "$repo" rev-parse HEAD)
  [[ "$head" == "$commit" ]] || die "$repo: HEAD is $head, not the $wanted $commit; see $work"
  # A repository added beside the table has no fork-point tag; its upstream commit was
  # checked in the clone before anything was created.
  if [[ -z "${added[$i]}" ]]; then
    tag=$(git -C "$repo" rev-parse --verify --quiet "refs/tags/$ref^{commit}" || true)
    [[ -n "$tag" ]] || die "$repo: no tag $ref; see $work"
    [[ "$tag" == "$fork" ]] || die "$repo: tag $ref is at $tag, not the table's $fork; see $work"
  fi
  dirty=$(git -C "$repo" status --porcelain)
  [[ -z "$dirty" ]] || die "$repo: the working tree is not clean after checkout; see $work"
  heads+=("$commit") urls+=("$url")

  # RAFT loads each module from this release with `git clone --branch lens-v<version>`
  # (modules.py, _clone_module_with_retry), and git takes a branch of that name before the
  # tag. Left with the tag alone, a project assembled from this release would be at the
  # fork-point commit, not the clone commit. So a repository from the development clone gets
  # a branch named as the table's ref, at the clone commit, and a clone made as RAFT makes
  # it must land on that commit.
  if [[ -n "${clone_commits[$i]}" ]]; then
    run git -C "$repo" branch --quiet "$ref" "$commit"
    probe="$work/.raft_clone_probe"
    git clone --quiet --branch "$ref" "$work/$repo" "$probe" 2>/dev/null ||
      die "$repo: a clone at $ref, as RAFT makes one, failed; see $work"
    got=$(git -C "$probe" rev-parse HEAD)
    rm -rf "$probe"
    [[ "$got" == "$commit" ]] ||
      die "$repo: a clone at $ref, as RAFT makes one, is at $got, not the clone commit $commit; see $work"
  fi

  # A clone repository's branch is the one clone_commits.tsv names, as checked above.
  branch=$(git -C "$repo" rev-parse --verify --quiet "refs/remotes/origin/$ref^{commit}" || true)
  if [[ -n "${clone_commits[$i]}" && "${clone_tips[$i]}" == "$commit" ]]; then
    branches+=("clone branch ${clone_branches[$i]}, at the commit")
  elif [[ -n "${clone_commits[$i]}" ]]; then
    branches+=("clone branch ${clone_branches[$i]}, ahead of the commit, at ${clone_tips[$i]}")
  elif [[ -z "$branch" ]]; then
    branches+=("no branch $ref")
  elif [[ "$branch" == "$commit" ]]; then
    branches+=("at the table's commit")
  else
    branches+=("moved, now at $branch")
  fi
  trees+=("$(git -C "$repo" rev-parse "HEAD^{tree}")")
  files+=("$(git -C "$repo" ls-files | wc -l | tr -d ' ')")
  dates+=("$(git -C "$repo" show -s --format=%cI HEAD)")
done

sha256_of() { sha256sum "$1" | cut -d' ' -f1; }

# Fetches URL to FILE and refuses it unless its SHA-256 is the expected one.
fetch() {
  local url=$1 file=$2 expected=$3 got
  run curl --fail --silent --show-error --location --output "$file" "$url"
  got=$(sha256_of "$file")
  [[ "$got" == "$expected" ]] || die "$file from $url has SHA-256 $got, not $expected"
}

env_commands=()
if [[ "$mode" == release ]]; then
  clone_commands=("${commands[@]}")
  commands=()
  run mkdir env env/downloads env/wheels env/java env/python

  fetch "$PYTHON_URL" "env/downloads/$python_archive" "$PYTHON_SHA256"
  python_archive_bytes=$(wc -c <"env/downloads/$python_archive" | tr -d ' ')
  fetch "$RAFT_WHEEL_URL" "env/downloads/$raft_wheel" "$raft_wheel_sha256"
  fetch "$NEXTFLOW_URL" "env/downloads/$nextflow_file" "$NEXTFLOW_SHA256"
  fetch "$JAVA_URL" "env/downloads/$java_archive" "$JAVA_SHA256"
  run tar -xzf "env/downloads/$java_archive" -C env/java --strip-components=1
  run tar -xzf "env/downloads/$python_archive" -C env/python --strip-components=1

  # The release's own interpreter, which the venv is built on and every run uses.
  python=env/python/bin/python3
  [[ -x "$python" ]] || die "the archive $python_archive holds no bin/python3 at its top level"
  python_version=$("$python" -c 'import sys; print(sys.version.split()[0])') ||
    die "$python does not run on this host"
  [[ "$python_version" == "$PYTHON_VERSION" ]] ||
    die "$python reports Python $python_version, not $PYTHON_VERSION"
  "$python" -c 'import venv, ensurepip' 2>/dev/null ||
    die "$python cannot build a virtual environment (no venv or ensurepip module)"
  run "$python" -m venv env/venv
  # pyvenv.cfg names the interpreter the venv runs on; it must be the one above, wherever
  # the release's path leads through links.
  "$python" - env/venv/bin/python env/python <<'EOF' || die "env/venv is not built on env/python: its pyvenv.cfg says $(grep '^home' env/venv/pyvenv.cfg)"
import os, subprocess, sys
base = subprocess.run([sys.argv[1], "-c", "import sys; print(sys.base_prefix)"],
                      check=True, capture_output=True, text=True).stdout.strip()
sys.exit(os.path.realpath(base) != os.path.realpath(sys.argv[2]))
EOF
  venv_home=$(sed -n 's/^home = //p' env/venv/pyvenv.cfg)
  pip_version=$(env/venv/bin/python -m pip --version | cut -d' ' -f2)
  # The versions every distribution must have; kept in the release so the commands below
  # run again from inside it.
  cp "$here/release-constraints.txt" env/constraints.txt
  constraints_sha256=$(sha256_of env/constraints.txt)
  # Every distribution the wheel needs, kept beside it with its SHA-256, so the install
  # below reads nothing from an index. setuptools and wheel build the `nextflow` package,
  # which PyPI has only as source. The wheel is fetched outside env/wheels and copied in by
  # pip, because an older pip asks before overwriting a file already in its --dest.
  run env/venv/bin/python -m pip download --quiet --dest env/wheels --constraint env/constraints.txt "env/downloads/$raft_wheel" setuptools wheel
  [[ -f "env/wheels/$raft_wheel" && "$(sha256_of "env/wheels/$raft_wheel")" == "$raft_wheel_sha256" ]] ||
    die "pip download did not copy env/downloads/$raft_wheel into env/wheels unchanged"
  run rm "env/downloads/$raft_wheel"
  # By name, so pip records the version; env/wheels holds one file of that name, verified.
  run env/venv/bin/python -m pip install --quiet --no-index --find-links env/wheels --constraint env/constraints.txt "reproducible-analyses-framework-and-tools==$raft_version"
  run env/venv/bin/python -m pip check
  # The venv holds what the constraints name and nothing else, apart from RAFT and the
  # interpreter's pip and setuptools. Names are compared as pip normalises them.
  env/venv/bin/python -m pip freeze --all >env/pip-freeze.txt
  differs=$(env/venv/bin/python - env/constraints.txt env/pip-freeze.txt <<'EOF'
import re, sys
def pins(path, skip):
    out = set()
    for line in open(path):
        line = line.split("#", 1)[0].strip()
        if not line:
            continue
        name, version = line.split("==", 1)
        name = re.sub(r"[-_.]+", "-", name).lower()
        if name not in skip:
            out.add(f"{name}=={version}")
    return out
wanted = pins(sys.argv[1], set())
held = pins(sys.argv[2], {"pip", "setuptools", "reproducible-analyses-framework-and-tools"})
for line in sorted(wanted - held):
    print(f"named but not installed: {line}")
for line in sorted(held - wanted):
    print(f"installed but not named: {line}")
EOF
  )
  [[ -z "$differs" ]] || die "env/venv does not hold the distributions env/constraints.txt names: $(echo $differs)"
  installed=$(env/venv/bin/python -c 'from importlib.metadata import version; print(version("reproducible-analyses-framework-and-tools"))')
  [[ "$installed" == "$raft_version" ]] || die "the environment holds RAFT $installed, not $raft_version"
  [[ -x env/venv/bin/raft ]] || die "the wheel installed no env/venv/bin/raft"

  # The Nextflow version RAFT sets as NXF_VER, read from the installed file without
  # importing RAFT.
  raft_dir=$(env/venv/bin/python -c 'import importlib.util; print(importlib.util.find_spec("raft").submodule_search_locations[0])')
  nf_required=$(sed -n "s/^RAFT_REQUIRED_NEXTFLOW_VERSION = '\([^']*\)'.*/\1/p" "$raft_dir/utils.py")
  [[ "$nf_required" == "$NEXTFLOW_VERSION" ]] ||
    die "RAFT $raft_version requires Nextflow '$nf_required', and release.env pins $NEXTFLOW_VERSION"

  # The pip `nextflow` launcher is replaced by the verified build of the version RAFT runs.
  pip_launcher_sha256=none
  if [[ -e env/venv/bin/nextflow ]]; then
    pip_launcher_sha256=$(sha256_of env/venv/bin/nextflow)
    run rm env/venv/bin/nextflow
  fi
  run mv "env/downloads/$nextflow_file" env/venv/bin/nextflow
  run chmod 755 env/venv/bin/nextflow
  [[ "$(sha256_of env/venv/bin/nextflow)" == "$NEXTFLOW_SHA256" ]] || die "env/venv/bin/nextflow changed when it was moved"
  run ln -s ../../java/bin/java env/venv/bin/java

  java_said=$(env/venv/bin/java -version 2>&1) || die "env/venv/bin/java -version failed: $java_said"
  [[ "$java_said" == *"\"$JAVA_VERSION\""* ]] || die "env/venv/bin/java reports '$java_said', not version $JAVA_VERSION"

  wheel_names=() wheel_sums=()
  for f in env/wheels/*; do
    wheel_names+=("$(basename "$f")") wheel_sums+=("$(sha256_of "$f")")
  done
  env_commands=("${commands[@]}")
  commands=("${clone_commands[@]}")

  # What the release relies on and does not hold: the host's.
  host_tool() {
    if command -v "$1" >/dev/null; then
      # bzip2 --version waits on stdin, so it gets none.
      "$@" </dev/null 2>&1 | head -n 1 || true
    else
      echo "not on PATH where the release was built"
    fi
  }
  apptainer_found=$(host_tool apptainer --version)
  host_os=$( (. /etc/os-release 2>/dev/null && echo "${PRETTY_NAME:-unknown}") || echo unknown)
  host_glibc=$(host_tool ldd --version)
fi

finished=$(date -u +%Y-%m-%dT%H:%M:%SZ)
script_sha256=$(sha256sum "$script" | cut -d' ' -f1)
list_sha256=$(sha256sum "$here/repositories.tsv" | cut -d' ' -f1)

# The sections both records share.
where_it_came_from() {
  echo "- GitLab group: \`$GITLAB_URL/$GITLAB_GROUP\`; each repository is cloned from"
  echo "  \`$GITLAB_URL/<repository>.git\` into its path inside the group."
  echo "- Fork point: \`$(basename "$FORK_POINT_TABLE")\`, SHA-256 \`$table_sha256\`,"
  echo "  in the RAFT assistant's setup at \`projects/Hess_DH82_Neoantigen_2026/\`."
  echo "  Each repository is checked out at its row's commit."
}
repository_list() {
  for i in "${!repos[@]}"; do
    echo "- \`${repos[$i]}\`: ${whys[$i]}"
  done
}
what_arrived() {
  echo "Each repository's full history. Its contents are identified by the commit and tree"
  echo "hashes, which Git computes over every file; HEAD is detached at the commit."
  echo
  echo "| repository | tag | commit | commit date | tree | tracked files | branch of the tag's name, when cloned |"
  echo "| --- | --- | --- | --- | --- | --- | --- |"
  for i in "${!repos[@]}"; do
    echo "| \`${repos[$i]}\` | \`${refs[$i]}\`, verified at the commit | \`${commits[$i]}\` | ${dates[$i]} | \`${trees[$i]}\` | ${files[$i]} | ${branches[$i]} |"
  done
}

if [[ "$mode" == dev ]]; then
{
  echo "# Development clone of the lab's canine LENS"
  echo
  echo "Created by \`create_dev_clone.sh\` in the same action as the clones below. This is"
  echo "where the canine changes are authored (D-167, RAF-U11). It is not a release: a run"
  echo "binds only a pinned, read-only release cut from it by the user. Changes made here"
  echo "after creation are commits in each repository; this record describes what arrived."
  echo
  echo "## Where it came from"
  echo
  where_it_came_from
  echo
  echo "## Why it was needed"
  echo
  echo "The canine LENS requirements of Hess_DH82_Neoantigen_2026 (D-169 to D-174) are"
  echo "implemented here. It holds every repository the fork-point table pins, not only those"
  echo "a change touches, because a release must be one pinned tree that a run binds."
  echo "\`repositories.tsv\` (SHA-256 \`$list_sha256\`) was generated from the table and"
  echo "gives each repository's role and how a run reaches it:"
  echo
  repository_list
  echo
  echo "## When"
  echo
  echo "- Started $started, finished $finished (UTC), on \`$(uname -n)\` as \`$(id -un)\`."
  echo "- $(git --version)."
  echo "- Script: \`create_dev_clone.sh\`, SHA-256 \`$script_sha256\`."
  echo
  echo "## Commands, as run"
  echo
  echo "Run from inside this directory. They fetch the same commits again into an empty one."
  echo
  echo '```bash'
  printf '%s\n' "${commands[@]}"
  echo '```'
  echo
  echo "## What arrived"
  echo
  what_arrived
} >README.md

cd "$parent"
mv "$work" "$dest"
echo "dev clone: created $dest with ${#repos[@]} repositories at the fork point; record in $dest/README.md"
exit 0
fi

release_env_sha256=$(sha256sum "$here/release.env" | cut -d' ' -f1)
clone_table_sha256=$(sha256sum "$here/clone_commits.tsv" | cut -d' ' -f1)
added_rows=() added_table_sha256=
for i in "${!repos[@]}"; do
  [[ -n "${added[$i]}" ]] || continue
  added_rows+=("| \`${repos[$i]}\` | \`${added_branches[$i]}\`, \`${commits[$i]}\` | \`${refs[$i]}\`, at \`${clone_commits[$i]}\` | ${clone_whys[$i]} |")
done
if (( ${#added_rows[@]} )); then added_table_sha256=$(sha256sum "$here/added_repositories.tsv" | cut -d' ' -f1); fi
{
  echo "# Workflows release $version of the lab's canine LENS"
  echo
  echo "- **Version:** \`$version\`."
  echo "- **Cut:** $finished (UTC), on \`$(uname -n)\` as \`$(id -un)\`, by"
  echo "  \`create_dev_clone.sh --release $version $dest\`."
  echo "- **What it is:** a pinned workflows release (D-167, RAF-U11): every repository the"
  echo "  fork-point table pins, and the runnable RAFT environment in \`env/\`, built on this"
  echo "  host before the directory was frozen (RAF-U07, D-123). A repository that"
  echo "  \`clone_commits.tsv\` names is from the development clone at the commit it names; every"
  echo "  other repository is from GitLab at the table's commit."
  if (( from_clone )); then
    echo "- **Canine changes:** in $from_clone of ${#repos[@]} repositories, taken from the development clone"
    echo "  at \`$DEV_CLONE_DIR\`. That clone is part of this release's provenance; see"
    echo "  \"The development clone is part of this release's provenance\"."
  else
    echo "- **Canine changes:** none. Every repository is at its fork-point commit, unchanged."
  fi
  echo "- **Frozen:** not by the script. The user freezes it with \`chmod -R a-w $dest\`;"
  echo "  until then it is not a release a run may name."
  echo
  echo "## How a run uses it"
  echo
  echo "\`source $dest/env/venv/bin/activate\` puts \`raft\`, \`nextflow\` and \`java\` from"
  echo "this release first on PATH; \`raft\` runs on the release's own Python, in \`env/python/\`."
  echo "Nextflow takes \`NXF_JAVA_HOME\`, then \`JAVA_HOME\`, before"
  echo "PATH: with either set, Nextflow runs another Java than the one \`raft\` checks. With"
  echo "\`NXF_VER\` set to anything but $NEXTFLOW_VERSION, Nextflow downloads that version."
  echo "Leave all three unset."
  echo
  echo "## Where it came from"
  echo
  where_it_came_from
  echo "- Clone commits: \`clone_commits.tsv\`, SHA-256 \`$clone_table_sha256\`, beside the script;"
  if (( from_clone )); then
    echo "  it names $from_clone repositories, taken from the development clone at \`$DEV_CLONE_DIR\`."
  else
    echo "  it names no repository, so nothing was taken from the development clone."
  fi
  echo "- Environment pins: \`release.env\`, SHA-256 \`$release_env_sha256\`, beside the script."
  echo
  if (( from_clone )); then
    echo "## The development clone is part of this release's provenance"
    echo
    echo "- **These commits were authored in the lab's development clone** (D-167, RAF-U11) and"
    echo "  were never pushed to GitLab. The repositories below were cloned from"
    echo "  \`$DEV_CLONE_DIR\`, not from GitLab, so the clone is a source of this release as"
    echo "  GitLab is (the user, 2026-10-12)."
    echo "- **Keep the clone, with each commit below on a branch, for as long as this release is"
    echo "  pinned.** This release holds the commits, but the clone is where they were authored"
    echo "  and where the commands under \"Commands, as run\" fetch them from again. Without it, a"
    echo "  reader cannot cut this release again or compare it with its source."
    echo "- **Each commit is named by its SHA,** so the release builds the same tree when cut"
    echo "  again. The branch is recorded for a reader; it was checked to contain the commit."
    echo "- **Checked before anything was created:** each commit was present in the clone, on the"
    echo "  named branch, and descended from the fork-point table's commit; each repository's"
    echo "  working tree in the clone was clean."
    echo "- **Each of these repositories has a branch named as its fork-point tag, at the clone"
    echo "  commit.** RAFT loads a module with \`git clone --branch\` at that name, and git takes"
    echo "  a branch before a tag, so a project assembled from this release takes the clone"
    echo "  commit. The tag still names the fork-point commit. A clone at that name, made as RAFT"
    echo "  makes it, was checked to land on the clone commit."
    echo
    echo "| repository | commit, checked out | clone branch, when cut | built on the fork-point commit | why |"
    echo "| --- | --- | --- | --- | --- |"
    for i in "${!repos[@]}"; do
      [[ -n "${clone_commits[$i]}" ]] || continue
      if [[ -n "${added[$i]}" ]]; then built_on="\`${commits[$i]}\` (upstream \`${added_branches[$i]}\`; not in the fork-point table)"; else built_on="\`${commits[$i]}\` (\`${refs[$i]}\`)"; fi
      echo "| \`${repos[$i]}\` | \`${clone_commits[$i]}\` | ${branches[$i]} | $built_on | ${clone_whys[$i]} |"
    done
    echo
  fi
  if (( ${#added_rows[@]} )); then
    echo "## Repositories added beside the fork-point table"
    echo
    echo "These repositories are in no row of the fork-point table; \`added_repositories.tsv\`"
    echo "(SHA-256 \`$added_table_sha256\`), beside the script, names them. Each was checked, in the"
    echo "development clone before anything was created, to have its upstream commit on the clone's"
    echo "remote-tracking branch of that name, with the clone commit descending from it. It has no"
    echo "fork-point tag; its release branch is at the clone commit, so RAFT's module load takes it."
    echo
    echo "| repository | upstream branch and commit | release branch | why |"
    echo "| --- | --- | --- | --- |"
    printf '%s\n' "${added_rows[@]}"
    echo
  fi
  echo "## Repositories"
  echo
  echo "\`repositories.tsv\` (SHA-256 \`$list_sha256\`) was generated from the table and"
  echo "gives each repository's role and how a run reaches it:"
  echo
  repository_list
  echo
  echo "## The environment in \`env/\`"
  echo
  echo "Each file was fetched by URL and refused unless its SHA-256 was the expected one."
  echo
  echo "| component | version | where it is | fetched from | SHA-256, verified |"
  echo "| --- | --- | --- | --- | --- |"
  echo "| RAFT wheel (the fork-point table's \`raft\` row) | $raft_version | \`env/wheels/$raft_wheel\`, installed in \`env/venv\` | \`$RAFT_WHEEL_URL\` | \`$raft_wheel_sha256\` |"
  echo "| Nextflow, dist build (RAFT $raft_version's \`RAFT_REQUIRED_NEXTFLOW_VERSION\`) | $NEXTFLOW_VERSION | \`env/venv/bin/nextflow\` | \`$NEXTFLOW_URL\` | \`$NEXTFLOW_SHA256\` |"
  echo "| Java, Eclipse Temurin JRE, $JAVA_ARCH | $JAVA_VERSION | \`env/java/\`, linked from \`env/venv/bin/java\`; archive kept in \`env/downloads/\` | \`$JAVA_URL\` | \`$JAVA_SHA256\` (the archive) |"
  echo "| Python, CPython standalone build (python-build-standalone, \`install_only\`), $PYTHON_ARCH | $PYTHON_VERSION | \`env/python/\`, the base interpreter of \`env/venv\`; archive \`env/downloads/$python_archive\`, $python_archive_bytes bytes | \`$PYTHON_URL\` | \`$PYTHON_SHA256\` (the archive) |"
  echo
  echo "- **Python:** \`env/venv\` was built by \`env/python/bin/python3\`, which reported"
  echo "  Python $python_version, with pip $pip_version from its \`ensurepip\`. \`env/venv/pyvenv.cfg\` names"
  echo "  \`home = $venv_home\`, and the venv's \`sys.base_prefix\` was checked to be \`env/python\`."
  echo "  - **Why the release carries it:** a venv runs on the interpreter its \`home\` names. On"
  echo "    a host interpreter, the host and each container that binds the release could run"
  echo "    different Pythons, and a host upgrade would change what a pinned run executes with"
  echo "    nothing recording it. The user decided on 2026-10-10 that the release carries its"
  echo "    own Python 3.9, fetched by digest as Java is."
  echo "  - **Fetch it again** from inside this directory:"
  echo "    \`curl --fail --silent --show-error --location --output env/downloads/$python_archive $PYTHON_URL\`,"
  echo "    then compare \`sha256sum env/downloads/$python_archive\` with the SHA-256 above."
  echo "- **Distribution versions:** \`env/constraints.txt\` (SHA-256 \`$constraints_sha256\`), a"
  echo "  copy of \`release-constraints.txt\` beside the script, fixed the version of every"
  echo "  distribution in \`env/venv\` apart from RAFT, pip and setuptools. \`pip freeze --all\`"
  echo "  was checked to hold exactly those, with RAFT $raft_version, pip and setuptools."
  echo "- **\`java -version\`, from the release:**"
  echo
  echo '```text'
  printf '%s\n' "$java_said"
  echo '```'
  echo
  echo "- **The \`nextflow\` PyPI package** (a requirement of RAFT's wheel) is installed, but its"
  echo "  launcher script (SHA-256 \`$pip_launcher_sha256\`) was replaced by the dist build above."
  echo "- **\`pip check\`** found no broken requirement. \`env/pip-freeze.txt\` lists every"
  echo "  distribution installed, by \`pip freeze --all\`."
  echo
  echo "### Every distribution in \`env/wheels/\`"
  echo
  echo "The RAFT wheel's SHA-256 was fixed in advance. The others were resolved by \`pip"
  echo "download\` from PyPI at the time above, and are recorded as they arrived; \`env/venv\`"
  echo "was installed from these files alone (\`--no-index\`)."
  echo
  echo "| file | SHA-256 |"
  echo "| --- | --- |"
  for i in "${!wheel_names[@]}"; do
    echo "| \`${wheel_names[$i]}\` | \`${wheel_sums[$i]}\` |"
  done
  echo
  echo "## What the release does not hold: the host's"
  echo
  echo "| tool | the release expects | found where the release was built |"
  echo "| --- | --- | --- |"
  echo "| \`apptainer\` | $APPTAINER_EXPECTED; not installable, the host's | $apptainer_found |"
  echo "| \`wget\` | on PATH (RAFT's downloads) | $(host_tool wget --version) |"
  echo "| \`git\` | on PATH (RAFT's module loading) | $(git --version) |"
  for tool in tar gzip bzip2; do
    echo "| \`$tool\` | on PATH (RAFT's archive checks) | $(host_tool "$tool" --version) |"
  done
  echo "| C library | glibc, which the Temurin build, the Python build and the venv's binaries link against | $host_glibc |"
  echo
  echo "Operating system: $host_os; kernel \`$(uname -srm)\`."
  echo
  echo "## When"
  echo
  echo "- Started $started, finished $finished (UTC)."
  echo "- $(git --version); $(curl --version | head -n 1 || true)."
  echo "- Script: \`create_dev_clone.sh\`, SHA-256 \`$script_sha256\`."
  echo
  echo "## Commands, as run"
  echo
  echo "Run from inside this directory. The clone commands fetch the same commits again into"
  echo "an empty one:"
  echo
  echo '```bash'
  printf '%s\n' "${commands[@]}"
  echo '```'
  echo
  echo "The environment commands, after the clones; each fetched file's SHA-256 was then"
  echo "compared with the table above. They rebuild the same environment only in a directory"
  echo "at this same path, because a venv names its own path:"
  echo
  echo '```bash'
  printf '%s\n' "${env_commands[@]}"
  echo '```'
  echo
  echo "## What arrived"
  echo
  echo "Each repository's full history from its origin. Its contents are identified by the"
  echo "commit and tree hashes, which Git computes over every file; HEAD is detached at the"
  if (( ${#added_rows[@]} )); then
    echo "commit. Each repository's tag was verified to be at the fork-point table's commit, apart"
    echo "from those added beside the table, which have none."
  else
    echo "commit. Each repository's tag was verified to be at the fork-point table's commit."
  fi
  echo
  echo "| repository | origin | commit, checked out | fork point: tag and commit | commit date | tree | tracked files | branch, when cut |"
  echo "| --- | --- | --- | --- | --- | --- | --- | --- |"
  for i in "${!repos[@]}"; do
    if [[ -n "${clone_commits[$i]}" ]]; then origin="development clone, \`${urls[$i]}\`"; else origin="GitLab, \`${urls[$i]}\`"; fi
    if [[ -n "${added[$i]}" ]]; then fork_point="none: added beside the table, upstream \`${added_branches[$i]}\`, \`${commits[$i]}\`"; else fork_point="\`${refs[$i]}\`, \`${commits[$i]}\`"; fi
    echo "| \`${repos[$i]}\` | $origin | \`${heads[$i]}\` | $fork_point | ${dates[$i]} | \`${trees[$i]}\` | ${files[$i]} | ${branches[$i]} |"
  done
  echo
  echo "For a repository from GitLab, the branch is GitLab's branch of the tag's name; for one"
  echo "from the development clone, the clone branch \`clone_commits.tsv\` names."
} >README.md

rm INCOMPLETE
echo "dev clone: built release $version in $dest with ${#repos[@]} repositories ($from_clone from the development clone) and its environment; record in $dest/README.md"
echo "dev clone: not frozen; freeze it with: chmod -R a-w $dest"
exit 0
}
