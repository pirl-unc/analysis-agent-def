# Shared by pull_image.sh and run_allele_check.sh: where the SIF for an image reference is
# kept. Sourced by bash after allele_check.env and the version's .env.
#
# One file per image digest, named by the repository and the full digest, so a SIF can only
# be found under the reference it was built from:
#   docker://spvensko/mhcflurry@sha256:958ab01e…  ->  <images>/mhcflurry_958ab01e….sif
image_sif() {
  local ref="$1" repo digest
  [[ "$ref" == docker://*@sha256:* ]] || {
    echo "allele check: image '$ref' is not pinned by digest (docker://NAME@sha256:DIGEST)" >&2
    return 2
  }
  repo="${ref%%@*}"
  digest="${ref##*@sha256:}"
  printf '%s/%s_%s.sif\n' "$ALLELE_CHECK_IMAGE_DIR" "${repo##*/}" "$digest"
}

# What bounds memory where this runs: the node's total and the nearest cgroup limit. Read
# from /proc and /sys only, so it is the same under GNU and uutils. "unknown" when absent.
memory_facts() {
  local total limit="unknown" dir
  total=$(awk '$1 == "MemTotal:" { print $2 " kB" }' /proc/meminfo 2>/dev/null || true)
  dir=$(awk -F: '$1 == "0" { print $3 }' /proc/self/cgroup 2>/dev/null || true)
  while [[ -n "$dir" ]]; do
    if [[ -r "/sys/fs/cgroup$dir/memory.max" ]]; then
      limit=$(<"/sys/fs/cgroup$dir/memory.max")
      [[ "$limit" == max ]] || { limit="$limit bytes ($dir)"; break; }
    fi
    [[ "$dir" == / ]] && break
    dir=$(dirname "$dir")
  done
  printf 'node_memory_total\t%s\ncgroup_memory_max\t%s\n' "${total:-unknown}" "$limit"
}
