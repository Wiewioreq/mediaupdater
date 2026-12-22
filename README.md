# MediaUpdater — public demonstration

An independent Windows-friendly Python media deployment tool that demonstrates
checksum-based change detection, scheduled distribution and a desktop preview.
It uses synthetic files and local sample endpoints; the original operational
implementation remains in the private archive.

## Run

Python 3.11+; no third-party packages required.

```powershell
python media_deploy.py sample_config.json
python media_deploy.py sample_config.json --apply
python media_deploy.py sample_config.json --due-only
python gui.py
```

- Preview is the default; `--apply` copies changed files.
- Copying uses a temporary file, SHA-256 verification and atomic replacement.
- Existing unrelated destination files are not removed.
- A JSON report records planned, completed or failed transfers.
- Endpoints may specify a time in UTC. `--watch` checks every 15 seconds;
  pair it with `--apply` only after previewing a test configuration.

The sample configuration refers only to generated local output directories.
The GUI has Preview and Apply actions with a confirmation before copying.

## Tests

```powershell
python -m unittest discover -v
```

Tests cover preview, verified copy, idempotence, conflicting changes and
overlapping source/destination directories. No production endpoints,
credentials, internal network names or operational schedules are included.
Multi-host deployment, background services and live remote permissions
are outside the scope of this portable edition.
