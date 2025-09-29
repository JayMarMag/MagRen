# MagRen - File Renamer using Magika

MagRen is a Python script that batch-renames files in a directory based on their content type, detected using the [Magika](https://github.com/google/magika) CLI tool. It identifies the correct file extension (e.g., renaming a mislabeled `.txt` to `.jpg` if it's an image) and applies changes safely with options for dry runs, backups, and recursion.

## Features
- **Content-Based Detection**: Uses Magika to analyze file contents and map to standard extensions.
- **Batch Processing**: Handles multiple files concurrently for efficiency.
- **Safety Options**:
  - `--dry-run`: Preview changes without applying them.
  - `--backup`: Create `.bak` copies before renaming.
  - `--recursive`: Process subdirectories.
- **Customizable**: Extension mappings can be overridden via `magren_config.json`.
- **Rich Output**: Beautiful progress bars, tables, and color-coded summaries using Rich.
- **Logging**: Detailed logs in `magren.log` for auditing.

## Installation
1. Ensure Python 3.8+ is installed.
2. Install dependencies:
   ```
   pip install -r requirements.txt
   ```
3. Install Magika CLI:
   ```
   pip install magika
   ```
   (Magika must be available in your PATH.)

## Usage
Run the script from the command line:

```
python MagRen.py /path/to/folder [options]
```

If no path is provided, you'll be prompted for one.

### Options
- `--dry-run`: Simulate renames (no changes made).
- `--recursive`: Include files in subdirectories.
- `--backup`: Create backup copies (`.bak`) before renaming.
- `--config PATH`: Path to custom config file (default: `magren_config.json`).

Example:
```
python MagRen.py ~/Downloads --dry-run --recursive
```

### Configuration
Create `magren_config.json` in the project root to override default label-to-extension mappings:
```json
{
  "jpeg": ".jpg",
  "unknown": ".vir"
}
```
The script falls back to built-in mappings if the file doesn't exist or is invalid.

### Output
- **Progress**: Real-time updates with a progress bar.
- **Summary Table**: Shows original/new extensions and detected types.
- **Issues Table**: Details any rename conflicts or failures.
- **Log File**: `magren.log` captures all actions and errors.

## Example Output
```
Processing 5 files in /path/to/folder (recursive: False, dry-run: False, backup: False)...

[green]Renamed: file1.txt (.txt → .jpg, type: jpeg)[/green]
[blue]Verified: file2.jpg (.jpg, type: jpeg)[/blue]
[yellow]Skipped (conflict): file3.txt (would rename to .txt → .pdf, type: pdf)[/yellow]

File Renaming Summary
┌────────────────────┬──────────────┬──────────────┬─────────────────┐
│ Original Filename  │ Old Ext      │ New Ext      │ Detected Type   │
├────────────────────┼──────────────┼──────────────┼─────────────────┤
│ file1.txt          │ .txt         │ .jpg         │ jpeg            │
│ file2.jpg          │ .jpg         │ .jpg         │ jpeg            │
│ ...                │ ...          │ ...          │ ...             │
└────────────────────┴──────────────┴──────────────┴─────────────────┘

Summary: 1 files renamed, 3 verified, 1 other cases, 0 rename issues (0.0% failure rate).
```

## Limitations
- Requires Magika CLI; detection may fail for very large files or unsupported types.
- Backups are simple copies (`.bak` suffix); no versioning.
- Hidden files (starting with `.`) are skipped.
- For very large directories, consider limiting recursion depth manually.

## Development
- **Run Tests**: (Add pytest if needed; currently untested.)
- **Contribute**: Fork and PR improvements to mappings or features.
- **License**: MIT (or specify your preference).

## Troubleshooting
- **Magika not found**: Ensure `magika --version` works in terminal.
- **Permission errors**: Run with admin rights or check file locks.
- **Detection failures**: Check `magren.log` for details; update Magika if needed.

For issues, check the log or open a GitHub issue.
