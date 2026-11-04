#!/usr/bin/env python3
"""Write every k-th read pair of a gzipped FASTQ pair, for a quick test on real reads.

    python3 subset_fastq_pair.py --r1 R1.fastq.gz --r2 R2.fastq.gz --every 10 --pairs 200000 \
        --out-dir DIR --name PREFIX

Takes pairs 1, 1+k, 1+2k, ... (counting from 1) across the whole file, so the subset spans
every tile of the run rather than the edge tiles that come first, and stops after
`--pairs` pairs or at the end of the file. Writes DIR/PREFIX_R1.fastq.gz and
DIR/PREFIX_R2.fastq.gz, compressed without a timestamp so the same input gives the same
bytes, and prints one line per output with its pair count and SHA-256. Checks that read 1
and read 2 of each pair carry the same read name (the header up to its first space) and
stops with exit status 2 if they differ or either file ends early. Writes nothing into the
input's directory. Python 3.9 and the standard library.
"""
import argparse
import gzip
import hashlib
import os
import sys


class InputError(Exception):
    """An input the subset cannot be made from."""


def records(handle, path):
    while True:
        head = handle.readline()
        if not head:
            return
        rest = [handle.readline() for _ in range(3)]
        if not rest[2] or not head.startswith(b"@") or not rest[1].startswith(b"+"):
            raise InputError(f"{path}: truncated or malformed record after {head[:60]!r}")
        yield head, rest


def read_name(head):
    return head[1:].split(None, 1)[0] if head[1:].strip() else b""


def sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as fo:
        for block in iter(lambda: fo.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def subset(r1, r2, every, pairs, out_dir, name):
    if every < 1 or pairs < 1:
        raise InputError("--every and --pairs must be at least 1")
    os.makedirs(out_dir, exist_ok=True)
    outs = [os.path.join(out_dir, f"{name}_R{i}.fastq.gz") for i in (1, 2)]
    kept = 0
    with gzip.open(r1, "rb") as in1, gzip.open(r2, "rb") as in2, \
            open(outs[0], "wb") as raw1, open(outs[1], "wb") as raw2, \
            gzip.GzipFile(fileobj=raw1, mode="wb", mtime=0, filename="") as out1, \
            gzip.GzipFile(fileobj=raw2, mode="wb", mtime=0, filename="") as out2:
        it2 = records(in2, r2)
        for index, (h1, s1) in enumerate(records(in1, r1)):
            try:
                h2, s2 = next(it2)
            except StopIteration:
                raise InputError(f"{r2} ends before {r1}, at pair {index + 1}")
            if read_name(h1) != read_name(h2):
                raise InputError(f"pair {index + 1}: read names differ: {h1.strip()!r} and {h2.strip()!r}")
            if index % every:
                continue
            out1.write(h1 + b"".join(s1))
            out2.write(h2 + b"".join(s2))
            kept += 1
            if kept == pairs:
                break
        else:
            if next(it2, None) is not None:
                raise InputError(f"{r1} ends before {r2}")
    return [(path, kept, sha256(path)) for path in outs]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--r1", required=True)
    parser.add_argument("--r2", required=True)
    parser.add_argument("--every", type=int, required=True)
    parser.add_argument("--pairs", type=int, required=True)
    parser.add_argument("--out-dir", required=True)
    parser.add_argument("--name", required=True)
    args = parser.parse_args(argv)
    try:
        results = subset(args.r1, args.r2, args.every, args.pairs, args.out_dir, args.name)
    except InputError as err:
        print(f"subset_fastq_pair: {err}", file=sys.stderr)
        return 2
    for path, kept, digest in results:
        print(f"{path}\t{kept} pairs\tsha256 {digest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
