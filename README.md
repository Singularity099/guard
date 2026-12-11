# guard

Protects your project from destructive AI-agent edits: instant file snapshots plus a pre-commit hook that blocks mass file deletion.

## Commands

```bash
python guard_cli.py snap                 # snapshot → .guard/snapshots/<timestamp>/
python guard_cli.py restore <timestamp>  # restore files from a snapshot
python guard_cli.py install-hook         # install .git/hooks/pre-commit
```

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
