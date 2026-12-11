"""guard — local snapshots and a commit hook against destructive agent edits."""

import datetime
import fnmatch
import hashlib
import json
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


def file_digest(path):
    digest = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def create_snapshot(root, stamp, include=None):
    target = os.path.join(root, ".guard", "snapshots", stamp)
    os.makedirs(target, exist_ok=True)
    hashes = {}
    for full, rel in iter_project_files(root):
        if include and not any(fnmatch.fnmatch(rel, pattern) for pattern in include):
            continue
        dest = os.path.join(target, rel)
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        shutil.copy2(full, dest)
        hashes[rel] = file_digest(full)
    manifest_dir = os.path.join(root, ".guard", "manifests")
    os.makedirs(manifest_dir, exist_ok=True)
    manifest = {
        "stamp": stamp,
        "created": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "files": hashes,
    }
    with open(os.path.join(manifest_dir, f"{stamp}.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, sort_keys=True)
    return target


def load_manifest(root, stamp):
    path = os.path.join(root, ".guard", "manifests", f"{stamp}.json")
    if not os.path.isfile(path):
        return None
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def list_snapshots(root):
    base = os.path.join(root, ".guard", "snapshots")
    if not os.path.isdir(base):
        return []
    return sorted(name for name in os.listdir(base)
                  if os.path.isdir(os.path.join(base, name)))


def diff_snapshot(root, stamp):
    manifest = load_manifest(root, stamp) or {"files": {}}
    known = manifest["files"]
    current = {rel: file_digest(full) for full, rel in iter_project_files(root)}
    return {
        "modified": sorted(rel for rel, digest in current.items()
                           if rel in known and known[rel] != digest),
        "deleted": sorted(rel for rel in known if rel not in current),
        "added": sorted(rel for rel in current if rel not in known),
    }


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


def restore_file(root, stamp, rel):
    source = os.path.join(root, ".guard", "snapshots", stamp, rel)
    if not os.path.isfile(source):
        raise FileNotFoundError(source)
    dest = os.path.join(root, rel)
    os.makedirs(os.path.dirname(dest) or root, exist_ok=True)
    shutil.copy2(source, dest)
    return dest
