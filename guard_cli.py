#!/usr/bin/env python3
"""guard CLI: snapshots, diffs and hook installation."""

import argparse
import datetime
import os
import sys

from guard import (
    create_snapshot,
    diff_snapshot,
    install_hook,
    list_snapshots,
    restore_file,
    restore_snapshot,
)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Guard a project from destructive agent edits")
    sub = parser.add_subparsers(dest="command", required=True)

    snap = sub.add_parser("snap", help="create a snapshot")
    snap.add_argument("root", nargs="?", default=".")
    snap.add_argument("--include", action="append", metavar="GLOB",
                      help="only copy files matching this glob (repeatable), e.g. --include '*.py'")

    restore = sub.add_parser("restore", help="restore a snapshot (or a single file from it)")
    restore.add_argument("root")
    restore.add_argument("stamp")
    restore.add_argument("path", nargs="?",
                         help="relative path of a single file to restore (default: whole snapshot)")

    listing = sub.add_parser("list", help="list available snapshots")
    listing.add_argument("root", nargs="?", default=".")

    diff = sub.add_parser("diff", help="compare a snapshot with the working copy")
    diff.add_argument("root")
    diff.add_argument("stamp")

    hook = sub.add_parser("install-hook", help="install the pre-commit guard hook")
    hook.add_argument("root", nargs="?", default=".")

    args = parser.parse_args(argv)
    root = os.path.abspath(args.root)

    if args.command == "snap":
        stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
        create_snapshot(root, stamp, include=args.include)
        print(stamp)
    elif args.command == "restore":
        if args.path:
            restore_file(root, args.stamp, args.path)
            print(f"restored {args.path} from {args.stamp}")
        else:
            restore_snapshot(root, args.stamp)
            print(f"restored {args.stamp}")
    elif args.command == "list":
        stamps = list_snapshots(root)
        if not stamps:
            print("no snapshots")
        for stamp in stamps:
            print(stamp)
    elif args.command == "diff":
        changes = diff_snapshot(root, args.stamp)
        if not any(changes.values()):
            print("no changes")
        for kind in ("modified", "deleted", "added"):
            for rel in changes[kind]:
                print(f"{kind}: {rel}")
    elif args.command == "install-hook":
        install_hook(root)
        print("pre-commit hook installed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
