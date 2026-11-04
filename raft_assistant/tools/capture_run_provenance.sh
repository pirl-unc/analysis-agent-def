#!/usr/bin/env bash
# capture_run_provenance.sh: keep, beside a RAFT run, what the run writes about itself and later
# throws away, and record what it never writes. Run it on a Longleaf login node, from any
# directory, during a run or after it:
#
#   bash /proj/bgvincentlab/users/dbortone/raft_assistant_agent/tools/capture_run_provenance.sh <raft root> <project id> [--outputs]
#
# <raft root> is the directory that holds projects/, imgs/ and inputs/ (for lens_01 of the Hess
# project: /proj/bgvincentlab/users/dbortone/analyses/Hess_DH82_Neoantigen_2026/raft/lens_01).
# It reads the project and changes nothing in it. It writes one new directory,
# <raft root>/provenance/<project id>/<run name>-<UTC time>/ (or under $PROVENANCE_ROOT), holding:
#
#   about.tsv               the run named last in logs/.nextflow/history, its status, the RAFT version
#   modules.tsv             each module clone in workflow/modules/: commit, origin, uncommitted files
#   nextflow_versions.tsv   from each .nextflow.log*: run name, Nextflow version, Java runtime
#   nextflow_logs/          copies of every logs/.nextflow.log* (a later `nextflow run` rotates them,
#                           keeping nine old copies)
#   records/                logs/.nextflow/ (history and task database), the trace, report,
#                           timeline and DAG files, logs/.lineage as lineage.tar, and .raft/
#   config/ config.sha256   each -c file the current log's command line names, and the assembled
#                           workflow/nextflow.config and main.nf, copied, with their SHA-256
#   workflow_configs.tsv    each git clone directly in the project (the off-the-shelf workflow
#                           configuration clone, lens-human-fastqs for lens_01): commit, origin,
#                           uncommitted files
#   images_used.sha256      SHA-256 of each image file a task wrapper (work/*/*/.command.run) names
#   images.tsv              for each of those images: size, SHA-256, the reference it was pulled from
#                           (read from the SIF), the registry digest where that reference carries one,
#                           and the Apptainer cache entry holding the same bytes, if a cache is found
#   images_cache_searched.txt  which cache directories were looked in
#   images_on_disk.tsv      every file in imgs/: size and modification time
#   inputs_links.tsv        each link in references/ and inputs/: where it resolves on this host
#   inputs.sha256.tsv       SHA-256 of every file those links reach, directories expanded
#   lineage_sha256.tsv      the SHA-256 now of every file a lineage record checksums, beside
#                           Nextflow's own checksum (path, size and time) and the workflow run
#   outputs.tsv             with --outputs only: each file under outputs/, links followed and linked
#                           directories expanded: link target, resolved path, size, SHA-256
#   SHA256SUMS              SHA-256 of every file above
#
# A SHA-256 of an image file identifies the bytes that ran. The registry digest is recorded only
# where the image or an Apptainer cache holds it; neither says which source commit the image was
# built from. The checksums read every input, output and lineage file once (about 130 GB for
# lens_01, mostly BAMs and FASTQs; about 15 minutes on a login node at 150 MB/s).
#
# provenance_hashes.py, beside this script, computes the checksums; it needs python3 3.6 or later,
# taken from the v0.1.4 release when that is readable ($PYTHON overrides).
#
# Written by the RAFT assistant on 2026-10-18, extended 2026-10-19. Tested in the agent image on a
# fake run (tests/test_capture_run_provenance.py) and on lens_01's silly_kirch with the capture
# written to scratch; the extended script has not yet run on the host.
set -euo pipefail

die() { echo "capture_run_provenance: $*" >&2; exit 2; }

[ $# -ge 2 ] || die "usage: capture_run_provenance.sh <raft root> <project id> [--outputs]"
ROOT="${1%/}"
PROJECT="$2"
HASH_OUTPUTS=0
[ "${3:-}" = "--outputs" ] && HASH_OUTPUTS=1

P="$ROOT/projects/$PROJECT"
L="$P/logs"
HIST="$L/.nextflow/history"
[ -f "$HIST" ] || die "no run history at $HIST"

LAST="$(tail -n 1 "$HIST")"
field() { printf '%s\n' "$LAST" | cut -f"$1"; }
RUN_NAME="$(field 3)"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
DEST="${PROVENANCE_ROOT:-$ROOT/provenance}/$PROJECT/$RUN_NAME-$STAMP"
mkdir -p "$(dirname "$DEST")"
mkdir "$DEST" || die "$DEST already exists"

sha() { if [ -r "$1" ]; then sha256sum < "$1" | cut -d' ' -f1; else echo unreadable; fi; }

# 1. The run.
{
    printf 'captured_at\t%s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)"
    printf 'host\t%s\n' "$(hostname)"
    printf 'raft_root\t%s\n' "$ROOT"
    printf 'project\t%s\n' "$PROJECT"
    printf 'run_started\t%s\n' "$(field 1)"
    printf 'run_name\t%s\n' "$RUN_NAME"
    printf 'run_status\t%s\n' "$(field 4)"
    printf 'run_duration\t%s\n' "$(field 2)"
    printf 'script_revision\t%s\n' "$(field 5)"
    printf 'session_id\t%s\n' "$(field 6)"
    printf 'raft_version\t%s\n' "$(cat "$P/.raft/raft_version" 2>/dev/null || echo unknown)"
    printf 'outputs_hashed\t%s\n' "$([ $HASH_OUTPUTS = 1 ] && echo yes || echo no)"
} > "$DEST/about.tsv"

# 2. Module commits.
printf 'module\tcommit\torigin\tuncommitted_files\n' > "$DEST/modules.tsv"
for d in "$P"/workflow/modules/*/; do
    [ -e "$d/.git" ] || continue
    m="$(basename "$d")"
    c="$(git -C "$d" rev-parse HEAD 2>/dev/null || echo unknown)"
    o="$(git -C "$d" remote get-url origin 2>/dev/null || echo none)"
    n="$(git --no-optional-locks -C "$d" status --porcelain 2>/dev/null | wc -l | tr -d ' ')"
    printf '%s\t%s\t%s\t%s\n' "$m" "$c" "$o" "$n" >> "$DEST/modules.tsv"
done

# 2b. Other git clones in the project: the workflow configuration clone among them.
printf 'clone\tcommit\torigin\tuncommitted_files\n' > "$DEST/workflow_configs.tsv"
for d in "$P"/*/; do
    [ -e "$d/.git" ] || continue
    c="$(git -C "$d" rev-parse --verify -q HEAD 2>/dev/null || echo none)"
    o="$(git -C "$d" remote get-url origin 2>/dev/null || echo none)"
    n="$(git --no-optional-locks -C "$d" status --porcelain 2>/dev/null | wc -l | tr -d ' ')"
    printf '%s\t%s\t%s\t%s\n' "$(basename "$d")" "$c" "$o" "$n" >> "$DEST/workflow_configs.tsv"
done

# 3. Nextflow and Java versions, and the logs that hold them.
mkdir "$DEST/nextflow_logs"
printf 'log\trun_name\tnextflow\tjava_runtime\n' > "$DEST/nextflow_versions.tsv"
for f in "$L"/.nextflow.log*; do
    [ -f "$f" ] || continue
    cp -p "$f" "$DEST/nextflow_logs/"
    rn="$(grep -m1 'nextflow.Session - Run name:' "$f" | sed 's/.*Run name: //' || true)"
    nv="$(grep -m1 'N E X T F L O W' "$f" | sed 's/.*version //' || true)"
    rt="$(grep -m1 '^ *Runtime: ' "$f" | sed 's/^ *Runtime: //' || true)"
    printf '%s\t%s\t%s\t%s\n' "$(basename "$f")" "${rn:--}" "${nv:--}" "${rt:--}" >> "$DEST/nextflow_versions.tsv"
done

# 4. The per-run and per-task records.
mkdir "$DEST/records"
cp -rp "$L/.nextflow" "$DEST/records/nextflow_dir"
for f in "$L"/trace-* "$L"/report-* "$L"/timeline-* "$L"/dag-*; do
    [ -f "$f" ] && cp -p "$f" "$DEST/records/"
done
if [ -d "$L/.lineage" ]; then
    tar -C "$L" -cf "$DEST/records/lineage.tar" .lineage
fi
[ -d "$P/.raft" ] && cp -rp "$P/.raft" "$DEST/records/raft"

# 5. The configuration the run was launched with.
mkdir "$DEST/config"
: > "$DEST/config.sha256"
CMDLINE="$(grep -m1 'nextflow.cli.Launcher - \$>' "$L/.nextflow.log" 2>/dev/null || true)"
i=0
prev=""
for tok in $CMDLINE; do
    if [ "$prev" = "-c" ]; then
        i=$((i + 1))
        if [ -r "$tok" ]; then cp -p "$tok" "$DEST/config/$i.$(basename "$tok")"; fi
        printf '%s  %s\n' "$(sha "$tok")" "$tok" >> "$DEST/config.sha256"
    fi
    prev="$tok"
done
for f in "$P/workflow/nextflow.config" "$P/workflow/main.nf"; do
    [ -f "$f" ] || continue
    cp -p "$f" "$DEST/config/assembled.$(basename "$f")"
    printf '%s  %s\n' "$(sha "$f")" "$f" >> "$DEST/config.sha256"
done

# 6. Images: the ones the run's tasks name (hashed in step 8), and every one on disk.
IMAGES_LIST="$DEST/.images_named"
: > "$IMAGES_LIST"
if [ -d "$P/work/" ]; then
    find "$P/work/" -mindepth 3 -maxdepth 3 -name .command.run -exec grep -ho '[^ "'"'"']*/imgs/[^ "'"'"']*' {} + 2>/dev/null \
        | sort -u > "$IMAGES_LIST" || true
fi
printf 'image\tbytes\tmodified\n' > "$DEST/images_on_disk.tsv"
for f in "$ROOT"/imgs/*; do
    [ -f "$f" ] && printf '%s\t%s\t%s\n' "$(basename "$f")" "$(stat -c %s "$f")" "$(stat -c %y "$f")" >> "$DEST/images_on_disk.tsv"
done

# 7. Where each input link resolves. The reference builds' BUILD.yaml hold their checksums.
printf 'link\tresolves_to\n' > "$DEST/inputs_links.tsv"
for d in "$P/references" "$P/inputs" "$ROOT/inputs"; do
    [ -d "$d" ] || continue
    find "$d" -type l | sort | while read -r l; do
        printf '%s\t%s\n' "$l" "$(readlink -f "$l" || readlink "$l")" >> "$DEST/inputs_links.tsv"
    done
done

# 8. Content checksums: images, inputs, lineage, and outputs on request.
PY="${PYTHON:-/proj/bgvincentlab/users/dbortone/agent_work/analysis_agent_def/shared_resources/workflows/versions/v0.1.4/env/python/bin/python3}"
[ -x "$PY" ] || PY=python3
HASH_ARGS=(--dest "$DEST" --project "$P" --images-list "$IMAGES_LIST"
           --cache-dir "${APPTAINER_CACHEDIR:-}" --cache-dir "${SINGULARITY_CACHEDIR:-}"
           --cache-dir "$ROOT/imgs" --cache-dir "$HOME/.apptainer/cache" --cache-dir "$HOME/.singularity/cache"
           --input-dir "$P/references" --input-dir "$P/inputs" --input-dir "$ROOT/inputs")
[ $HASH_OUTPUTS = 1 ] && HASH_ARGS+=(--outputs)
for m in ${PROVENANCE_PATH_MAP:-}; do HASH_ARGS+=(--path-map "$m"); done
"$PY" "$(dirname "${BASH_SOURCE[0]}")/provenance_hashes.py" "${HASH_ARGS[@]}" || die "provenance_hashes.py failed"
rm -f "$IMAGES_LIST"

# 9. A manifest of the capture itself.
(cd "$DEST" && find . -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS)

echo "capture_run_provenance: wrote $DEST"
echo "  run $RUN_NAME, status $(field 4); $(($(wc -l < "$DEST/modules.tsv") - 1)) modules;" \
     "$(wc -l < "$DEST/images_used.sha256") images used; $i -c files;" \
     "lineage $([ -f "$DEST/records/lineage.tar" ] && echo kept || echo absent);" \
     "$(($(wc -l < "$DEST/inputs.sha256.tsv") - 1)) input files, $(($(wc -l < "$DEST/lineage_sha256.tsv") - 1)) lineage files" \
     "and $([ -f "$DEST/outputs.tsv" ] && echo "$(($(wc -l < "$DEST/outputs.tsv") - 1))" || echo no) output files hashed;" \
     "$(cut -f1 "$DEST/workflow_configs.tsv" | tail -n +2 | tr '\n' ' ')clones"
