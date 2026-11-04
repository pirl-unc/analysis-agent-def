#!/usr/bin/env python3
"""provenance_hashes.py: the content checksums capture_run_provenance.sh records for a RAFT run.

capture_run_provenance.sh calls it once, with the capture directory it is writing. It reads the
project and changes nothing in it. It writes into that directory:

  images_used.sha256     SHA-256 of each image file a task wrapper names (sha256sum format)
  images.tsv             for each of those images: its size and SHA-256, the reference it was
                         pulled from (the `from:` line Apptainer writes into the SIF), the registry
                         digest when that reference carries one, and the name of each Apptainer
                         cache entry (oci-tmp) holding the same bytes. Apptainer names such an entry
                         from the image digest it resolved when it pulled; that has not been checked
                         here, where no Apptainer and no cache are reachable
  inputs.sha256.tsv      every file reached through a link in references/ and inputs/ (the
                         project's and the RAFT root's), directories expanded: link, file, resolved
                         path, size, SHA-256
  outputs.tsv            with --outputs: every file under outputs/, links followed and linked
                         directories expanded: path, kind, link target, resolved path, size, SHA-256
  lineage_sha256.tsv     every lineage entry that carries a checksum (FileOutput records, each
                         TaskRun's path inputs and each WorkflowRun's script files): record, kind,
                         workflow run, path, the file within it where the path is a directory,
                         Nextflow's checksum and size, the size now, the SHA-256 now

A file reached by several routes is read once. A path that cannot be read is recorded with
`unreadable` (or `missing`) in place of a checksum, never skipped.

--path-map HOST=LOCAL is for testing away from the host: where a recorded path starting HOST does
not exist, it is read at LOCAL instead, and every path written is given back in its HOST form.

Written by the RAFT assistant on 2026-10-19. Uses only the standard library of Python 3.6 or later.
"""
import argparse
import concurrent.futures
import hashlib
import json
import os
import re
import struct
import sys

CHUNK = 1 << 20
SIF_DEFFILE = 0x4001
SIF_PARTITION = 0x4004


class Paths:
    """Host paths in, local paths to read; local paths back out in host form."""

    def __init__(self, pairs):
        self.pairs = []
        for p in pairs or []:
            host, _, local = p.partition("=")
            if not host or not local:
                sys.exit("provenance_hashes: --path-map wants HOST=LOCAL, got %r" % p)
            self.pairs.append((host.rstrip("/"), local.rstrip("/")))

    def local(self, path):
        if os.path.lexists(path):
            return path
        for host, local in self.pairs:
            if path == host or path.startswith(host + "/"):
                return local + path[len(host):]
        return path

    def host(self, path):
        for host, local in self.pairs:
            if path == local or path.startswith(local + "/"):
                return host + path[len(local):]
        return path

    def resolve(self, path):
        """Follow links, mapping each absolute target, to a local path (which may not exist)."""
        path = self.local(path)
        for _ in range(40):
            real = os.path.realpath(path)
            if os.path.exists(real):
                return real
            mapped = self.local(real)
            if mapped == real:
                return real
            path = mapped
        return os.path.realpath(path)


class Hasher:
    def __init__(self, workers):
        self.done = {}
        self.workers = workers

    @staticmethod
    def _one(path):
        try:
            h = hashlib.sha256()
            with open(path, "rb") as f:
                for block in iter(lambda: f.read(CHUNK), b""):
                    h.update(block)
            return h.hexdigest()
        except FileNotFoundError:
            return "missing"
        except OSError:
            return "unreadable"

    def prefetch(self, paths):
        todo = sorted({p for p in paths if p not in self.done})
        if not todo:
            return
        with concurrent.futures.ThreadPoolExecutor(self.workers) as pool:
            for p, digest in zip(todo, pool.map(self._one, todo)):
                self.done[p] = digest

    def sha(self, path):
        if path not in self.done:
            self.done[path] = self._one(path)
        return self.done[path]


def size(path):
    try:
        return str(os.stat(path).st_size)
    except OSError:
        return "-"


def expand(local):
    """The files at a resolved local path: itself, or every file under it, links followed."""
    if not os.path.isdir(local):
        return [("", local)]
    out = []
    for d, dirs, files in os.walk(local, followlinks=True):
        dirs.sort()
        for name in sorted(files):
            full = os.path.join(d, name)
            out.append((os.path.relpath(full, local), os.path.realpath(full)))
    return out


def tsv(path, header, rows):
    with open(path, "w") as f:
        f.write("\t".join(header) + "\n")
        for r in rows:
            f.write("\t".join(str(x) for x in r) + "\n")


# Images ----------------------------------------------------------------------------------

def sif_reference(path):
    """The `from:` reference in a SIF's definition-file descriptor, or '-'."""
    try:
        with open(path, "rb") as f:
            head = f.read(128)
            if head[32:41] != b"SIF_MAGIC":
                return "-"
            dtotal, descoff = struct.unpack("<qq", head[88:104])
            f.seek(descoff)
            descs = [f.read(585) for _ in range(dtotal)]
            for d in descs:
                typ, used = struct.unpack("<iB", d[:5])
                if used and typ == SIF_DEFFILE:
                    off, length = struct.unpack("<qq", d[17:33])
                    f.seek(off)
                    m = re.search(rb"^from:\s*(\S+)", f.read(min(length, 65536)), re.M | re.I)
                    return m.group(1).decode() if m else "-"
    except (OSError, struct.error):
        return "unreadable"
    return "-"


def cache_entries(dirs):
    """Every file in an Apptainer or Singularity oci-tmp cache under the given directories."""
    seen, out = set(), []
    for d in (d for d in dirs if d):
        for sub in ("oci-tmp", "cache/oci-tmp"):
            top = os.path.join(d, sub)
            if not os.path.isdir(top):
                continue
            for name in sorted(os.listdir(top)):
                full = os.path.realpath(os.path.join(top, name))
                if os.path.isfile(full) and full not in seen:
                    seen.add(full)
                    out.append((name, full))
    return out


def images(args, paths, hasher):
    named = []
    if os.path.isfile(args.images_list):
        with open(args.images_list) as f:
            named = sorted({line.strip() for line in f if line.strip()})
    local = {img: paths.resolve(img) for img in named}
    hasher.prefetch(local.values())
    entries = cache_entries(args.cache_dir)
    rows = []
    with open(os.path.join(args.dest, "images_used.sha256"), "w") as f:
        for img in named:
            f.write("%s  %s\n" % (hasher.sha(local[img]), img))
    for img in named:
        loc = local[img]
        ref = sif_reference(loc)
        m = re.search(r"@(sha256:[0-9a-f]{64})", ref)
        nbytes = size(loc)
        same = [e for e in entries if size(e[1]) == nbytes]
        hasher.prefetch(p for _, p in same)
        hits = [name for name, p in same if hasher.sha(p) == hasher.sha(loc)]
        rows.append((img, nbytes, hasher.sha(loc), ref, m.group(1) if m else "-",
                     ",".join(hits) or "-"))
    tsv(os.path.join(args.dest, "images.tsv"),
        ["image", "bytes", "sha256", "pulled_from", "reference_digest", "apptainer_cache_entry"],
        rows)
    searched = [d for d in args.cache_dir if d]
    with open(os.path.join(args.dest, "images_cache_searched.txt"), "w") as f:
        f.write("Apptainer cache directories searched for oci-tmp entries (%d entries found):\n"
                % len(entries))
        for d in searched:
            f.write("%s\t%s\n" % (d, "present" if os.path.isdir(d) else "absent"))


# Inputs and outputs ----------------------------------------------------------------------

def links_under(dirs, paths):
    found = []
    for d in dirs:
        loc = paths.local(d)
        if not os.path.isdir(loc):
            continue
        for top, subdirs, files in os.walk(loc):
            subdirs.sort()
            for name in sorted(subdirs + files):
                full = os.path.join(top, name)
                if os.path.islink(full):
                    found.append(full)
    return sorted(set(found))


def inputs(args, paths, hasher):
    rows = []
    for link in links_under(args.input_dir, paths):
        target = paths.resolve(link)
        if not os.path.exists(target):
            rows.append((paths.host(link), "-", paths.host(target), "-", "missing"))
            continue
        files = expand(target)
        hasher.prefetch(p for _, p in files)
        for rel, p in files:
            rows.append((paths.host(link), rel or "-", paths.host(p), size(p), hasher.sha(p)))
    tsv(os.path.join(args.dest, "inputs.sha256.tsv"),
        ["link", "file_within", "resolved", "bytes", "sha256"], rows)


def outputs(args, paths, hasher):
    project = paths.local(args.project)
    top = os.path.join(project, "outputs")
    entries = []
    if os.path.isdir(top):
        for d, dirs, files in os.walk(top):
            dirs.sort()
            for name in sorted(files + [x for x in dirs if os.path.islink(os.path.join(d, x))]):
                entries.append(os.path.join(d, name))
    rows = []
    for e in sorted(set(entries)):
        rel = os.path.relpath(e, project)
        if os.path.islink(e):
            kind, target = "link", os.readlink(e)
        else:
            kind, target = "file", "-"
        resolved = paths.resolve(e)
        if not os.path.exists(resolved):
            rows.append((rel, kind, target, paths.host(resolved), "-", "missing"))
            continue
        files = expand(resolved)
        hasher.prefetch(p for _, p in files)
        for sub, p in files:
            rows.append((os.path.join(rel, sub) if sub else rel, kind if not sub else kind + "/dir",
                         target, paths.host(p), size(p), hasher.sha(p)))
    tsv(os.path.join(args.dest, "outputs.tsv"),
        ["path", "kind", "target", "resolved", "bytes", "sha256"], rows)


# Lineage ---------------------------------------------------------------------------------

def checksummed(node):
    """Every {path, checksum} entry in a lineage record, at any depth."""
    if isinstance(node, dict):
        if isinstance(node.get("path"), str) and isinstance(node.get("checksum"), dict):
            yield node
        for v in node.values():
            yield from checksummed(v)
    elif isinstance(node, list):
        for v in node:
            yield from checksummed(v)


def lineage(args, paths, hasher):
    project = paths.local(args.project)
    store = os.path.join(project, "logs", ".lineage")
    records, runs = [], {}
    if os.path.isdir(store):
        for d, dirs, files in os.walk(store):
            dirs.sort()
            if ".data.json" in files:
                full = os.path.join(d, ".data.json")
                try:
                    with open(full) as f:
                        rec = json.load(f)
                except (OSError, ValueError):
                    rec = {"kind": "unreadable", "spec": {}}
                lid = os.path.relpath(d, store)
                records.append((lid, rec))
                if rec.get("kind") == "WorkflowRun":
                    runs["lid://" + lid] = rec.get("spec", {}).get("name", "-")
    rows = []
    for lid, rec in records:
        spec = rec.get("spec") or {}
        run = spec.get("workflowRun") or ("lid://" + lid if rec.get("kind") == "WorkflowRun" else "-")
        for entry in checksummed(spec):
            p = entry["path"]
            if p.startswith("file://"):
                p = p[len("file://"):]
            if not os.path.isabs(p):
                p = os.path.join(args.project, p)
            p = paths.host(os.path.normpath(p))
            loc = paths.resolve(p)
            files = expand(loc) if os.path.exists(loc) else [("", loc)]
            hasher.prefetch(f for _, f in files)
            for sub, f in files:
                rows.append((lid, rec.get("kind", "-"), runs.get(run, run), p, sub or "-",
                             entry["checksum"].get("value", "-"), entry.get("size", "-"), size(f),
                             hasher.sha(f)))
    tsv(os.path.join(args.dest, "lineage_sha256.tsv"),
        ["record", "kind", "workflow_run", "path", "file_within", "nextflow_checksum",
         "recorded_bytes", "bytes", "sha256"], rows)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--dest", required=True, help="the capture directory being written")
    ap.add_argument("--project", required=True, help="<raft root>/projects/<project id>")
    ap.add_argument("--images-list", required=True, help="file naming one image path per line")
    ap.add_argument("--cache-dir", action="append", default=[], help="Apptainer cache to search")
    ap.add_argument("--input-dir", action="append", default=[], help="directory of input links")
    ap.add_argument("--outputs", action="store_true", help="also hash every file under outputs/")
    ap.add_argument("--path-map", action="append", default=[], metavar="HOST=LOCAL")
    ap.add_argument("--workers", type=int, default=4)
    args = ap.parse_args(argv)
    paths = Paths(args.path_map)
    hasher = Hasher(args.workers)
    images(args, paths, hasher)
    inputs(args, paths, hasher)
    if args.outputs:
        outputs(args, paths, hasher)
    lineage(args, paths, hasher)
    print("provenance_hashes: %d files read" % len(hasher.done))


if __name__ == "__main__":
    main()
