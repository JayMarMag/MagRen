import os
import sys
import subprocess
import json
import concurrent.futures
import shutil
from pathlib import Path
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, BarColumn, TimeRemainingColumn, MofNCompleteColumn
from rich.table import Table
import argparse
import logging
from typing import Optional, Dict, Any

# Constants
MAX_WORKERS = 4

# Comprehensive mapping from Magika labels to common file extensions
def load_mapping(config_path: Optional[str] = None) -> Dict[str, str]:
    """Load extension mapping from config file or use defaults."""
    default_mapping = {
        '3gp': '.3gp',
        'ace': '.ace',
        'ai': '.ai',
        'aidl': '.aidl',
        'apk': '.apk',
        'applebplist': '.plist',
        'appleplist': '.plist',
        'asm': '.asm',
        'asp': '.asp',
        'autohotkey': '.ahk',
        'autoit': '.au3',
        'awk': '.awk',
        'batch': '.bat',
        'bazel': '.bazel',
        'bib': '.bib',
        'bmp': '.bmp',
        'bzip': '.bz2',
        'c': '.c',
        'cab': '.cab',
        'cat': '.cat',
        'chm': '.chm',
        'clojure': '.clj',
        'cmake': '.cmake',
        'cobol': '.cob',
        'coff': '.coff',
        'coffeescript': '.coffee',
        'cpp': '.cpp',
        'crt': '.crt',
        'crx': '.crx',
        'cs': '.cs',
        'csproj': '.csproj',
        'css': '.css',
        'csv': '.csv',
        'dart': '.dart',
        'deb': '.deb',
        'dex': '.dex',
        'dicom': '.dcm',
        'diff': '.diff',
        'dm': '.dm',
        'dmg': '.dmg',
        'doc': '.doc',
        'dockerfile': '.dockerfile',
        'docx': '.docx',
        'dsstore': '.dsstore',
        'dwg': '.dwg',
        'dxf': '.dxf',
        'elf': '.elf',
        'elixir': '.ex',
        'emf': '.emf',
        'eml': '.eml',
        'epub': '.epub',
        'erb': '.erb',
        'erlang': '.erl',
        'flac': '.flac',
        'flv': '.flv',
        'fortran': '.f',
        'gemfile': '.gemfile',
        'gemspec': '.gemspec',
        'gif': '.gif',
        'gitattributes': '.gitattributes',
        'gitmodules': '.gitmodules',
        'go': '.go',
        'gradle': '.gradle',
        'groovy': '.groovy',
        'gzip': '.gz',
        'h5': '.h5',
        'handlebars': '.hbs',
        'haskell': '.hs',
        'hcl': '.hcl',
        'hlp': '.hlp',
        'htaccess': '.htaccess',
        'html': '.html',
        'icns': '.icns',
        'ico': '.ico',
        'ics': '.ics',
        'ignorefile': '.gitignore',  # or .ignore
        'ini': '.ini',
        'internetshortcut': '.url',
        'ipynb': '.ipynb',
        'iso': '.iso',
        'jar': '.jar',
        'java': '.java',
        'javabytecode': '.class',
        'javascript': '.js',
        'jinja': '.jinja',
        'jp2': '.jp2',
        'jpeg': '.jpg',
        'json': '.json',
        'jsonl': '.jsonl',
        'julia': '.jl',
        'kotlin': '.kt',
        'latex': '.tex',
        'lha': '.lha',
        'lisp': '.lisp',
        'lnk': '.lnk',
        'lua': '.lua',
        'm3u': '.m3u',
        'm4': '.m4',
        'macho': '.macho',
        'makefile': '.makefile',
        'markdown': '.md',
        'matlab': '.m',
        'mht': '.mht',
        'midi': '.mid',
        'mkv': '.mkv',
        'mp3': '.mp3',
        'mp4': '.mp4',
        'mscompress': '.mscompress',
        'msi': '.msi',
        'mum': '.mum',
        'npy': '.npy',
        'npz': '.npz',
        'nupkg': '.nupkg',
        'objectivec': '.m',
        'ocaml': '.ml',
        'odp': '.odp',
        'ods': '.ods',
        'odt': '.odt',
        'ogg': '.ogg',
        'one': '.one',
        'onnx': '.onnx',
        'otf': '.otf',
        'outlook': '.msg',
        'parquet': '.parquet',
        'pascal': '.pas',
        'pcap': '.pcap',
        'pdb': '.pdb',
        'pdf': '.pdf',
        'pebin': '.exe',  # PE executable
        'pem': '.pem',
        'perl': '.pl',
        'php': '.php',
        'pickle': '.pkl',
        'png': '.png',
        'po': '.po',
        'postscript': '.ps',
        'powershell': '.ps1',
        'ppt': '.ppt',
        'pptx': '.pptx',
        'prolog': '.pl',
        'proteindb': '.pdb',  # or specific
        'proto': '.proto',
        'psd': '.psd',
        'python': '.py',
        'pythonbytecode': '.pyc',
        'pytorch': '.pt',
        'qt': '.mov',  # QuickTime
        'r': '.r',
        'rar': '.rar',
        'rdf': '.rdf',
        'rpm': '.rpm',
        'rst': '.rst',
        'rtf': '.rtf',
        'ruby': '.rb',
        'rust': '.rs',
        'scala': '.scala',
        'scss': '.scss',
        'sevenzip': '.7z',
        'sgml': '.sgml',
        'shell': '.sh',
        'smali': '.smali',
        'snap': '.snap',
        'solidity': '.sol',
        'sql': '.sql',
        'sqlite': '.sqlite',
        'squashfs': '.squashfs',
        'srt': '.srt',
        'stlbinary': '.stl',
        'stltext': '.stl',
        'sum': '.sum',
        'svg': '.svg',
        'swf': '.swf',
        'swift': '.swift',
        'tar': '.tar',
        'tcl': '.tcl',
        'textproto': '.textproto',
        'tga': '.tga',
        'thumbsdb': '.thumbsdb',
        'tiff': '.tiff',
        'toml': '.toml',
        'torrent': '.torrent',
        'tsv': '.tsv',
        'ttf': '.ttf',
        'twig': '.twig',
        'txt': '.txt',
        'typescript': '.ts',
        'vba': '.vba',
        'vcxproj': '.vcxproj',
        'verilog': '.v',
        'vhdl': '.vhd',
        'vtt': '.vtt',
        'vue': '.vue',
        'wasm': '.wasm',
        'wav': '.wav',
        'webm': '.webm',
        'webp': '.webp',
        'winregistry': '.reg',
        'wmf': '.wmf',
        'woff': '.woff',
        'woff2': '.woff2',
        'xar': '.xar',
        'xls': '.xls',
        'xlsb': '.xlsb',
        'xlsx': '.xlsx',
        'xml': '.xml',
        'xpi': '.xpi',
        'xz': '.xz',
        'yaml': '.yaml',
        'yara': '.yara',
        'zig': '.zig',
        'zip': '.zip',
        'zlibstream': '.zlib',
        # For unknown or empty, set to .vir
        'unknown': '.vir',
        'empty': '.vir',
    }
    if config_path and Path(config_path).exists():
        try:
            with open(config_path) as f:
                user_mapping = json.load(f)
                default_mapping.update(user_mapping)
        except (json.JSONDecodeError, IOError) as e:
            logging.warning(f"Failed to load config {config_path}: {e}")
    return default_mapping

def get_extension(label: str, mapping: Dict[str, str]) -> str:
    """Get file extension from Magika label using provided mapping."""
    return mapping.get(label.lower(), '')

def check_magika() -> None:
    """Check if Magika CLI is installed and accessible."""
    try:
        subprocess.run(['magika', '--version'], check=True, capture_output=True)
    except (subprocess.CalledProcessError, FileNotFoundError):
        raise RuntimeError("Magika CLI not found. Install via 'pip install magika' or equivalent.")

def get_magika_label(file_path: Path, retries: int = 3) -> Optional[str]:
    """Run magika CLI with --json and extract the label from JSON output.
    
    Args:
        file_path: Path to the file.
        retries: Number of retries for subprocess call.
    
    Returns:
        The detected label or None if failed.
    """
    if file_path.stat().st_size == 0:
        return 'empty'
    
    for attempt in range(retries):
        try:
            result = subprocess.run(['magika', '--json', str(file_path)], capture_output=True, text=True, check=True)
            output = result.stdout.strip()
            
            # Robust JSON parsing
            data = json.loads(output)
            if isinstance(data, list) and len(data) > 0:
                item = data[0]
                result_val = item.get('result', {}).get('value', {}).get('output', {})
                label = result_val.get('label', '').lower()
                return label if label else None
            else:
                return None
        except (json.JSONDecodeError, subprocess.CalledProcessError) as e:
            logging.warning(f"Magika attempt {attempt + 1} failed for {file_path}: {e}")
            if attempt == retries - 1:
                return None
    return None

def process_file(file_path: Path, dry_run: bool = False, backup: bool = False, mapping: Optional[Dict[str, str]] = None) -> Dict[str, Any]:
    """Process a single file: detect label, determine intended extension, attempt rename if needed.
    
    Args:
        file_path: Path to the file.
        dry_run: If True, simulate renaming without changes.
        backup: If True, create backup copy before renaming.
        mapping: Dict of label to extension; loads default if None.
    
    Returns:
        Dict with summary info including intended new_ext.
    """
    if mapping is None:
        mapping = load_mapping()
    
    # Resolve symlinks to avoid loops
    file_path = file_path.resolve(strict=False)
    
    original_name = file_path.name
    current_ext = file_path.suffix.lower() if file_path.suffix else ''
    intended_ext = current_ext  # Default to current if no change
    label = None
    status = 'error'
    renamed = False
    backup_path = None
    original_size = 0
    old_path = file_path  # Capture for revert
    
    try:
        original_size = file_path.stat().st_size
        backup_path = None
        backup_created = False
        if original_size == 0:
            label = 'empty'
        else:
            label = get_magika_label(file_path)
        
        if label:
            intended_ext = get_extension(label, mapping)
            if not intended_ext:
                intended_ext = current_ext  # No mapping, keep current
                status = 'no_extension_mapping'
            else:
                status = 'verified' if current_ext == intended_ext else 'needs_rename'
        else:
            label = 'detection_failed'
            status = 'detection_failed'
            intended_ext = current_ext
    except Exception as e:
        label = f'detection_error: {str(e)}'
        status = 'detection_error'
        intended_ext = current_ext
        logging.error(f"Detection error for {original_name}: {e}")
    
    # Attempt rename if needed
    if status == 'needs_rename':
        new_name = file_path.stem + intended_ext
        new_path = file_path.parent / new_name
        if new_path.exists():
            status = 'skipped_conflict'
        else:
            if dry_run:
                status = 'would_rename'
                logging.info(f"Would rename {original_name} to {new_name}")
            else:
                if backup:
                    backup_path = file_path.with_suffix(file_path.suffix + '.bak')
                    try:
                        shutil.copy2(file_path, backup_path)
                        backup_created = True
                        logging.info(f"Created backup {backup_path.name} for {original_name}")
                    except Exception as e:
                        logging.warning(f"Backup failed for {original_name}: {e}")
                        backup_created = False
                
                try:
                    file_path.rename(new_path)
                    # Verify rename
                    if (new_path.exists() and 
                        new_path.stat().st_size == original_size):
                        renamed = True
                        status = 'renamed'
                        logging.info(f"Renamed {original_name} to {new_name}")
                    else:
                        status = 'rename_verify_failed'
                        # Revert rename
                        try:
                            new_path.rename(old_path)
                            logging.info(f"Reverted rename for {original_name} due to verify failure")
                            if backup_created and backup_path is not None:
                                backup_path.unlink()
                                logging.info(f"Removed backup {backup_path.name} after revert")
                        except Exception as revert_e:
                            logging.error(f"Revert failed for {original_name}: {revert_e}")
                except Exception as e:
                    status = f'rename_failed: {str(e)}'
                    logging.error(f"Rename failed for {original_name}: {e}")
                    # No need to restore from backup since it was copy, original is still there? Wait, if rename failed, original is intact.
    
    return {
        'original': original_name,
        'old_ext': current_ext,
        'new_ext': intended_ext,
        'type': label,
        'status': status,
        'renamed': renamed
    }

def rename_files(folder_path: str, dry_run: bool = False, recursive: bool = False, backup: bool = False, mapping: Optional[Dict[str, str]] = None) -> None:
    """Rename files in the folder based on Magika detection using multithreading.
    
    Args:
        folder_path: Path to the folder.
        dry_run: Simulate without changes.
        recursive: Process subdirectories.
        backup: Create backups before renaming.
        mapping: Dict of label to extension; loads default if None.
    """
    if mapping is None:
        mapping = load_mapping()
    
    folder = Path(folder_path)
    if not folder.exists():
        console = Console()
        console.print(f"[red]Folder {folder_path} does not exist.[/red]")
        return

    if recursive:
        files = [f for f in folder.rglob("*") if f.is_file() and not f.name.startswith('.')]
    else:
        files = [f for f in folder.iterdir() if f.is_file() and not f.name.startswith('.')]  # Filter out hidden files
    
    if not files:
        console = Console()
        console.print("[yellow]No files found in the folder.[/yellow]")
        return

    console = Console()
    console.print(f"[blue]Processing {len(files)} files in {folder_path} (recursive: {recursive}, dry-run: {dry_run}, backup: {backup})...[/blue]")

    max_workers = min(MAX_WORKERS, len(files))
    results = []

    with Progress(
        SpinnerColumn(),
        BarColumn(),
        MofNCompleteColumn(),
        TimeRemainingColumn(),
        console=console,
        transient=True
    ) as progress:
        task = progress.add_task("Processing files...", total=len(files))
        
        with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
            future_to_file = {
                executor.submit(process_file, file_path, dry_run, backup, mapping): file_path
                for file_path in files
            }
            
            for future in concurrent.futures.as_completed(future_to_file):
                file_path = future_to_file[future]
                try:
                    res = future.result()
                    results.append(res)
                    
                    original = res['original']
                    old_ext = res['old_ext']
                    new_ext = res['new_ext']
                    typ = res['type']
                    status = res['status']
                    
                    if 'error' in status or 'failed' in status:
                        progress.console.print(f"[red]{status}: {original} (type: {typ})[/red]")
                    elif status == 'renamed':
                        progress.console.print(f"[green]Renamed: {original} ({old_ext} → {new_ext}, type: {typ})[/green]")
                    elif status == 'would_rename':
                        progress.console.print(f"[dim]Would rename: {original} ({old_ext} → {new_ext}, type: {typ})[/dim]")
                    elif status == 'skipped_conflict':
                        progress.console.print(f"[yellow]Skipped (conflict): {original} (would rename to {old_ext} → {new_ext}, type: {typ})[/yellow]")
                    elif status == 'no_extension_mapping':
                        progress.console.print(f"[yellow]No mapping: {original} (type: {typ}, keeping {old_ext})[/yellow]")
                    else:  # verified or detection_failed but keeping
                        progress.console.print(f"[blue]Verified: {original} ({old_ext}, type: {typ})[/blue]")
                except Exception as e:
                    error_status = f'thread_error: {str(e)}'
                    results.append({
                        'original': file_path.name,
                        'old_ext': '',
                        'new_ext': '',
                        'type': error_status,
                        'status': 'thread_error',
                        'renamed': False
                    })
                    progress.console.print(f"[red]Thread error: {file_path.name} - {error_status}[/red]")
                    logging.error(f"Thread error for {file_path.name}: {e}")
                
                progress.update(task, advance=1)

    # Summary table always shows intended new_ext
    console.print("\n[bold]File Renaming Summary[/bold]")
    table = Table()
    table.add_column("Original Filename", style="cyan")
    table.add_column("Old Extension", style="magenta", justify="right")
    table.add_column("New Extension", style="green", justify="right")
    table.add_column("Detected Type", style="yellow")
    for res in results:
        new_ext = res.get('new_ext', res.get('old_ext', ''))
        typ = res.get('type', 'unknown')
        table.add_row(res['original'], res['old_ext'], new_ext, typ)
    console.print(table)

    # Summary stats
    renamed_count = sum(1 for r in results if r.get('status') == 'renamed')
    verified_count = sum(1 for r in results if r.get('status') == 'verified')
    would_rename_count = sum(1 for r in results if r.get('status') == 'would_rename')
    total = len(results)
    other_count = total - renamed_count - verified_count - would_rename_count
    rename_issue_count = sum(1 for r in results if r.get('status') in ['rename_failed', 'skipped_conflict', 'rename_verify_failed'])
    failure_rate = (rename_issue_count / total * 100) if total > 0 else 0
    console.print(f"\n[bold green]Summary: {renamed_count} files renamed, {would_rename_count} would rename, {verified_count} verified, {other_count} other cases, {rename_issue_count} rename issues ({failure_rate:.1f}% failure rate).[/bold green]")

    # Separate table for rename errors/issues
    rename_issues = [r for r in results if r.get('status') in ['rename_failed', 'skipped_conflict', 'rename_verify_failed']]
    if rename_issues:
        console.print("\n[bold red]Rename Errors and Issues[/bold red]")
        error_table = Table()
        error_table.add_column("Original Filename", style="cyan")
        error_table.add_column("Old Extension", style="magenta", justify="right")
        error_table.add_column("Intended New Extension", style="green", justify="right")
        error_table.add_column("Detected Type", style="yellow")
        error_table.add_column("Issue", style="red")
        for res in rename_issues:
            typ = res.get('type', 'unknown')
            issue = res.get('status', 'unknown issue')
            error_table.add_row(res['original'], res['old_ext'], res['new_ext'], typ, issue)
        console.print(error_table)

    logging.info(f"Processed {total} files: {renamed_count} renamed, {verified_count} verified, {rename_issue_count} issues")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Rename files based on Magika detection.")
    parser.add_argument("folder_path", nargs="?", help="Path to folder (prompt if omitted)")
    parser.add_argument("--dry-run", action="store_true", help="Simulate renames without changes")
    parser.add_argument("--recursive", action="store_true", help="Process subdirectories")
    parser.add_argument("--backup", action="store_true", help="Create backups before renaming")
    parser.add_argument("--config", default="magren_config.json", help="Path to config file for extension mapping")
    args = parser.parse_args()
    
    # Setup logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler('magren.log'),
            logging.StreamHandler()
        ]
    )
    logger = logging.getLogger(__name__)
    
    try:
        check_magika()
        mapping = load_mapping(args.config)
        
        folder_path = args.folder_path
        if not folder_path:
            folder_path = input("Enter the folder path to process: ").strip()
        
        rename_files(folder_path, args.dry_run, args.recursive, args.backup, mapping)
    except RuntimeError as e:
        logger.error(f"Setup error: {e}")
        console = Console()
        console.print(f"[red]{e}[/red]")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        sys.exit(1)