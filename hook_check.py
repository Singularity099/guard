#!/usr/bin/env python3
"""Called by the pre-commit hook. Reads counts from environment variables."""

import os
import sys

from guard import should_block_commit


def main():
    deleted = int(os.environ.get("GUARD_DELETED", "0"))
    total = int(os.environ.get("GUARD_TOTAL", "0"))
    force = os.environ.get("GUARD_FORCE") == "1"
    if should_block_commit(deleted, total, force):
        print(
            f"guard: commit blocked — {deleted} of {total} files deleted "
            "(GUARD_FORCE=1 to override)"
        )
        return 1
    print("guard: ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
