import argparse
import json
import logging
from pathlib import Path

from rich.console import Console
from rich.table import Table

from magren import __version__
from magren.detector import MagikaUnavailableError, check_magika
from magren.mapping import MappingConfigError, load_mapping
from magren.renamer import rename_files, undo_renames


def _setup_logging(folder: Path, log_path: str | None) -> None:
    path = Path(log_path) if log_path else folder / "magren.log"
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s",
        handlers=[logging.FileHandler(path, encoding="utf-8"), logging.StreamHandler()],
        force=True,
    )


def _print_results(console: Console, results: list[dict]) -> None:
    table = Table(title="File Renaming Summary")
    table.add_column("Original Filename", style="cyan")
    table.add_column("Old Extension", style="magenta", justify="right")
    table.add_column("New Extension", style="green", justify="right")
    table.add_column("Detected Type", style="yellow")
    table.add_column("Status")
    for result in results:
        table.add_row(
            result["original"],
            result["old_ext"],
            result["new_ext"],
            result["type"],
            result["status"],
        )
    console.print(table)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Rename files based on Magika content detection.")
    parser.add_argument("folder_path", nargs="?")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--recursive", action="store_true")
    parser.add_argument("--backup", action="store_true")
    parser.add_argument("--config", default=None)
    parser.add_argument("--strategy", choices=["skip", "overwrite", "suffix"], default="skip")
    parser.add_argument("--exclude", action="append", default=[], help="Filename glob to exclude; repeatable")
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument("--log", dest="log_path")
    parser.add_argument("--json", action="store_true", dest="json_output")
    parser.add_argument("--no-manifest", action="store_true")
    parser.add_argument("--undo", action="store_true")
    parser.add_argument("--yes", action="store_true", help="Skip the live-run confirmation prompt")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    console = Console()

    folder_value = args.folder_path
    if not folder_value:
        folder_value = input("Enter the folder path to process: ").strip()
    folder = Path(folder_value)

    if args.undo:
        try:
            results = undo_renames(folder)
        except (OSError, json.JSONDecodeError) as exc:
            console.print(f"[red]{exc}[/red]")
            return 1
        if args.json_output:
            console.print_json(json.dumps(results))
        else:
            console.print(f"Restored {sum(r['status'] == 'restored' for r in results)} files.")
        return 0

    if not folder.exists():
        console.print(f"[red]Folder {folder} does not exist.[/red]")
        return 1

    _setup_logging(folder, args.log_path)
    try:
        check_magika()
        mapping = load_mapping(args.config)
    except (MagikaUnavailableError, MappingConfigError) as exc:
        console.print(f"[red]{exc}[/red]")
        return 1

    if not args.dry_run and not args.yes:
        try:
            answer = input("Proceed with live renaming? [y/N]: ").strip().lower()
        except EOFError:
            answer = ""
        if answer not in {"y", "yes"}:
            console.print("[yellow]Cancelled.[/yellow]")
            return 0

    try:
        results = rename_files(
            folder,
            dry_run=args.dry_run,
            recursive=args.recursive,
            backup=args.backup,
            mapping=mapping,
            strategy=args.strategy,
            exclude=args.exclude,
            jobs=args.jobs,
            manifest=not args.no_manifest,
        )
    except (OSError, ValueError) as exc:
        console.print(f"[red]{exc}[/red]")
        return 1

    if args.json_output:
        console.print_json(json.dumps(results))
    else:
        _print_results(console, results)
        renamed = sum(r["status"] == "renamed" for r in results)
        would = sum(r["status"] == "would_rename" for r in results)
        issues = sum(r["status"] in {"skipped_conflict", "rename_failed", "rename_verify_failed"} for r in results)
        console.print(
            f"\n[bold]Summary: {renamed} renamed, {would} would rename, "
            f"{len(results) - renamed - would} other cases, {issues} rename issues.[/bold]"
        )
    return 1 if any(r["status"] in {"rename_failed", "rename_verify_failed"} for r in results) else 0
