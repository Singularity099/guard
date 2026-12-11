#!/usr/bin/env python3
"""guard CLI: snapshots and hook installation."""

import argparse
import datetime
import os
import sys

from guard import create_snapshot, install_hook, restore_snapshot


def main(argv=None):
    parser = argparse.ArgumentParser(description="Guard a project from destructive agent edits")
    sub = parser.add_subparsers(dest="command", required=True)

    snap = sub.add_parser("snap", help="create a snapshot")
    snap.add_argument("root", nargs="?", default=".")

    restore = sub.add_parser("restore", help="restore a snapshot")
    restore.add_argument("root")
    restore.add_argument("stamp")

    hook = sub.add_parser("install-hook", help="install the pre-commit guard hook")
    hook.add_argument("root", nargs="?", default=".")

    args = parser.parse_args(argv)
    root = os.path.abspath(args.root)

    if args.command == "snap":
        stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
        create_snapshot(root, stamp)
        print(stamp)
    elif args.command == "restore":
        restore_snapshot(root, args.stamp)
        print(f"restored {args.stamp}")
    elif args.command == "install-hook":
        install_hook(root)
        print("pre-commit hook installed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
