"""Reject oversized Git blobs in the index, a commit range, or all local refs."""

import argparse
import os
import subprocess
import sys


def git(*args, data=None):
    return subprocess.run(
        ["git", *args],
        input=data,
        stdout=subprocess.PIPE,
        check=True,
        env={**os.environ, "GIT_NO_REPLACE_OBJECTS": "1"},
    ).stdout


def staged():
    records = git(
        "diff",
        "--cached",
        "--raw",
        "--no-abbrev",
        "--no-renames",
        "--diff-filter=AMT",
        "--no-relative",
        "-z",
    ).split(b"\0")[:-1]
    for header, name in zip(records[::2], records[1::2], strict=True):
        _, mode, _, oid, _ = header.split()
        if mode != b"160000":  # submodule
            yield oid, name


def commit(ref):
    return (
        git("rev-parse", "--verify", "--end-of-options", ref + "^{commit}")
        .strip()
        .decode()
    )


def history(base, head):
    if git("rev-parse", "--is-shallow-repository").strip() != b"false":
        raise ValueError("History check requires a full clone (fetch-depth: 0)")
    rev = "--all" if base is None else commit(base) + ".." + commit(head)
    # Git supplies one representative path for each distinct object.
    for row in git("rev-list", "--objects", rev).split(b"\n"):
        oid, _, path = row.partition(b" ")
        # rev-list truncates names at LF. Never use path presence as a blob test.
        if oid:
            yield oid, path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    scope = parser.add_mutually_exclusive_group(required=True)
    scope.add_argument("--staged", action="store_true")
    scope.add_argument(
        "--base", help="exclude objects already reachable from this commit"
    )
    scope.add_argument("--all", action="store_true", help="audit all local refs")
    parser.add_argument("--head", help="tip to check with --base (default HEAD)")
    parser.add_argument("--limit-mib", type=int, default=10)
    args = parser.parse_args()
    if args.limit_mib < 1 or (args.head and not args.base) or args.base == "":
        parser.error("use a positive size limit and supply --base with --head")
    paths = dict(staged() if args.staged else history(args.base, args.head or "HEAD"))
    info = git("cat-file", "--batch-check", data=b"".join(oid + b"\n" for oid in paths))
    checked = rejected = 0
    for row in info.splitlines():
        oid, kind, size = row.split()
        if kind == b"blob":
            checked += 1
            if int(size) > args.limit_mib * 1024**2:
                rejected += 1
                name = (
                    paths[oid].decode("utf-8", "backslashreplace") or "(see object ID)"
                )
                print(f"Oversize {oid.decode()} ({int(size)} bytes) {name!r}")
    print(f"{checked} distinct blobs checked, {rejected} over {args.limit_mib} MiB")
    return int(bool(rejected))


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, subprocess.CalledProcessError) as error:
        print(f"Cannot check Git objects: {error}", file=sys.stderr)
        sys.exit(2)
