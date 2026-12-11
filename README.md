# guard

Protects your project from destructive AI-agent edits: instant file snapshots with SHA-256 manifests, diffs, single-file restore, plus a pre-commit hook that blocks mass file deletion.

## Commands

```bash
python guard_cli.py snap [root]                 # snapshot -> .guard/snapshots/<stamp>/
python guard_cli.py list [root]                 # list available snapshots
python guard_cli.py diff <root> <stamp>         # modified / deleted / added vs the working copy
python guard_cli.py restore <root> <stamp>                # restore the whole snapshot
python guard_cli.py restore <root> <stamp> path/to/file   # restore a single file
python guard_cli.py install-hook [root]         # install .git/hooks/pre-commit
```

### Choosing which files to copy

```bash
python guard_cli.py snap . --include '*.py' --include '*.md'
```

Without `--include` the snapshot copies every project file (skipping `.git`, `node_modules`, build folders and other hidden directories).

### Hashes

Every snapshot writes `.guard/manifests/<stamp>.json` with the SHA-256 of each copied file. `diff` compares those hashes against the working copy, so it reports exactly what changed — modified, deleted or new files.

## How the hook works

Before each commit the hook counts deleted files (`git diff --cached --diff-filter=D`) against the total number of tracked files. If more than 30% are being deleted, the commit is blocked. The only override is the explicit `GUARD_FORCE=1`.

That signature — a huge deletion in one commit — is exactly what a misbehaving AI agent produces, so the hook catches it before it reaches your history.

## Tests

```bash
python -m unittest discover -s tests -p "test_*.py" -v
```

## Limitations

Snapshots are stored locally in `.guard/` — add that folder to your `.gitignore`. guard does not replace git and does not protect against changes outside your working copy.

## Full version

The packaged release with docs and versioned updates is available on [Getly](https://www.getly.store/product/guard-destructive).

## License

MIT
