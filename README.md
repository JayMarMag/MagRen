# MagRen - File Renamer using Magika

MagRen is a Python package and command-line utility that batch-renames files based on content detected by the [Magika](https://github.com/google/magika) CLI.

## Features

- Detect file types from content and map Magika labels to standard extensions.
- Process folders concurrently with configurable worker counts.
- Preview changes with `--dry-run`.
- Process subdirectories with `--recursive`.
- Preserve originals with unique `.bak` backups.
- Handle destination conflicts with `skip`, `overwrite`, or `suffix`.
- Exclude filenames with repeatable glob patterns.
- Emit Rich terminal tables or structured JSON.
- Record live renames in `.magren-manifest.json` and restore them with `--undo`.
- Require confirmation for live runs unless `--yes` is supplied.

## Installation

Requires Python 3.10+.

```powershell
python -m pip install -e ".[dev]"
```

Magika must be available in `PATH`:

```powershell
magika --version
```

## Usage

```powershell
magren /path/to/folder --dry-run
magren /path/to/folder --recursive --backup --strategy suffix
magren /path/to/folder --strategy skip --exclude "*.tmp" --exclude "*.log"
magren /path/to/folder --json --yes
magren /path/to/folder --undo
```

The original script remains available as a compatibility entry point:

```powershell
python MagRen.py /path/to/folder --dry-run
```

### Options

- `--dry-run`: Preview changes without modifying files.
- `--recursive`: Include subdirectories.
- `--backup`: Copy originals before renaming.
- `--config PATH`: Merge a JSON mapping with the built-in mapping.
- `--strategy {skip,overwrite,suffix}`: Existing-destination behavior.
- `--exclude GLOB`: Skip matching filenames; repeatable.
- `--jobs INTEGER`: Detection worker count.
- `--json`: Emit structured JSON.
- `--no-manifest`: Do not create an undo manifest.
- `--undo`: Restore files recorded by the latest live manifest.
- `--yes`: Skip interactive live-run confirmation.
- `--log PATH`: Write logs to a custom location.
- `--version`: Show the package version.

## Configuration

Create `magren_config.json` to override mappings:

```json
{
  "jpeg": ".jpg",
  "unknown": ".vir"
}
```

Keys must be non-empty strings. Values must be extensions beginning with `.` and cannot contain path separators.

## Development

```powershell
pytest
ruff check .
mypy magren
```
