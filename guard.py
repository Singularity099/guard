"""guard — local snapshots and a commit hook against destructive agent edits."""

import os
import shutil

SKIP_DIRS = {
    ".guard", ".git", "node_modules", "__pycache__",
    "dist", "build", ".venv", "venv",
}


def iter_project_files(root):
    for current, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS and not d.startswith(".")]
        for name in files:
            full = os.path.join(current, name)
            yield full, os.path.relpath(full, root)


def create_snapshot(root, stamp):
    target = os.path.join(root, ".guard", "snapshots", stamp)
    os.makedirs(target, exist_ok=True)
    for full, rel in iter_project_files(root):
        dest = os.path.join(target, rel)
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        shutil.copy2(full, dest)
    return target


def install_hook(root):
    hook_dir = os.path.join(root, ".git", "hooks")
    os.makedirs(hook_dir, exist_ok=True)
    checker = os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "hook_check.py"
    )
    script = (
        "#!/bin/sh\n"
        "DELETED=$(git diff --cached --diff-filter=D --name-only | wc -l)\n"
        "TOTAL=$(git ls-files | wc -l)\n"
        f'GUARD_DELETED="$DELETED" GUARD_TOTAL="$TOTAL" python "{checker}" || exit 1\n'
    )
    path = os.path.join(hook_dir, "pre-commit")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(script)
    os.chmod(path, 0o755)
    return path


def should_block_commit(deleted, total, force=False):
    if force or total <= 0:
        return False
    return deleted / total > 0.30


def restore_snapshot(root, stamp):
    source = os.path.join(root, ".guard", "snapshots", stamp)
    if not os.path.isdir(source):
        raise FileNotFoundError(source)
    for current, _dirs, files in os.walk(source):
        for name in files:
            full = os.path.join(current, name)
            rel = os.path.relpath(full, source)
            dest = os.path.join(root, rel)
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            shutil.copy2(full, dest)
