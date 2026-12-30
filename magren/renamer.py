import concurrent.futures
import fnmatch
import json
import logging
import shutil
import subprocess
from collections.abc import Iterable, Mapping
from datetime import datetime, timezone
from pathlib import Path
from typing import cast

from magren.detector import get_magika_label
from magren.mapping import get_extension, load_mapping

MANIFEST_NAME = ".magren-manifest.json"


def _files(folder: Path, recursive: bool, exclude: Iterable[str]) -> list[Path]:
    patterns = tuple(exclude)
    candidates = folder.rglob("*") if recursive else folder.iterdir()
    files = []
    for path in candidates:
        if not path.is_file() or path.is_symlink() or path.name.startswith("."):
            continue
        if any(fnmatch.fnmatch(path.name, pattern) for pattern in patterns):
            continue
        if path.name == MANIFEST_NAME:
            continue
        files.append(path)
    return files


def _unique_backup(path: Path) -> Path:
    candidate = path.with_suffix(path.suffix + ".bak")
    index = 1
    while candidate.exists():
        candidate = path.with_suffix(path.suffix + f".bak.{index}")
        index += 1
    return candidate


def _suffix_destination(path: Path, extension: str) -> Path:
    candidate = path.with_name(path.stem + extension)
    index = 1
    while candidate.exists():
        candidate = path.with_name(f"{path.stem}-{index}{extension}")
        index += 1
    return candidate


def _detect(file_path: Path, mapping: Mapping[str, str]) -> dict:
    label = get_magika_label(file_path)
    label = label or "detection_failed"
    intended = get_extension(label, mapping)
    current = file_path.suffix.lower() if file_path.suffix else ""
    return {
        "original": file_path.name,
        "old_path": str(file_path),
        "old_ext": current,
        "new_ext": intended,
        "type": label,
    }


def rename_files(
    folder_path: str | Path,
    dry_run: bool = False,
    recursive: bool = False,
    backup: bool = False,
    mapping: Mapping[str, str] | None = None,
    strategy: str = "skip",
    exclude: Iterable[str] = (),
    jobs: int = 4,
    manifest: bool = True,
) -> list[dict]:
    if strategy not in {"skip", "overwrite", "suffix"}:
        raise ValueError("strategy must be one of: skip, overwrite, suffix")
    if jobs < 1:
        raise ValueError("jobs must be at least 1")

    folder = Path(folder_path)
    if not folder.exists():
        raise FileNotFoundError(f"Folder does not exist: {folder}")
    if not folder.is_dir():
        raise NotADirectoryError(f"Not a directory: {folder}")

    mapping = load_mapping() if mapping is None else dict(mapping)
    files = _files(folder, recursive, exclude)
    results: list[dict] = []

    def detect(path: Path) -> dict:
        try:
            return _detect(path, mapping)
        except (OSError, subprocess.SubprocessError) as exc:
            logging.exception("Detection failed for %s", path)
            return {
                "original": path.name,
                "old_path": str(path),
                "old_ext": path.suffix.lower(),
                "new_ext": path.suffix.lower(),
                "type": f"detection_error: {exc}",
                "status": "detection_error",
                "renamed": False,
            }

    max_workers = min(jobs, len(files)) if files else 1
    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
        detections = list(executor.map(detect, files))

    reserved: set[Path] = set()
    operations = []

    for item in detections:
        old_path = Path(item["old_path"])
        old_ext = item["old_ext"]
        new_ext = item["new_ext"]
        item["status"] = "verified"
        item["renamed"] = False

        if item.get("status") == "detection_error":
            results.append(item)
            continue
        if not new_ext:
            item["status"] = "no_extension_mapping"
            results.append(item)
            continue
        if old_ext == new_ext:
            results.append(item)
            continue

        target = old_path.with_name(old_path.stem + new_ext)
        if target in reserved or (target.exists() and target != old_path):
            if strategy == "skip":
                item["status"] = "skipped_conflict"
                results.append(item)
                continue
            if strategy == "suffix":
                target = _suffix_destination(old_path, new_ext)
        reserved.add(target)
        item["proposed_path"] = str(target)

        if dry_run:
            item["status"] = "would_rename"
            results.append(item)
            continue

        backup_path = None
        backup_old = None
        backup_target = None
        if backup:
            if target.exists():
                backup_target = _unique_backup(target)
                try:
                    shutil.copy2(target, backup_target)
                except OSError as exc:
                    item["status"] = "rename_failed"
                    item["error"] = f"backup failed: {exc}"
                    results.append(item)
                    continue
            backup_old = _unique_backup(old_path)
            try:
                shutil.copy2(old_path, backup_old)
            except OSError as exc:
                item["status"] = "rename_failed"
                item["error"] = f"backup failed: {exc}"
                results.append(item)
                continue
            backup_path = backup_old

        original_size = old_path.stat().st_size
        try:
            if strategy == "overwrite" and target.exists() and target != old_path:
                target.unlink()
            old_path.rename(target)
            if not target.exists() or target.stat().st_size != original_size:
                raise OSError("renamed file verification failed")
            item["status"] = "renamed"
            item["renamed"] = True
            operations.append({
                "old": str(old_path),
                "new": str(target),
                "backup": str(backup_path) if backup_path else None,
                "backup_old": str(backup_old) if backup_old else None,
                "backup_target": str(backup_target) if backup_target else None,
            })
        except OSError as exc:
            logging.exception("Rename failed for %s", old_path)
            item["status"] = "rename_failed"
            item["error"] = str(exc)
        results.append(item)

    if manifest and not dry_run and operations:
        manifest_path = folder / MANIFEST_NAME
        previous: dict[str, list[dict]] = {"batches": []}
        if manifest_path.exists():
            try:
                existing = json.loads(manifest_path.read_text(encoding="utf-8"))
                if isinstance(existing, dict) and isinstance(existing.get("batches"), list):
                    previous = {"batches": cast(list[dict], existing["batches"])}
            except json.JSONDecodeError:
                previous = {"batches": []}
        record = {
            "created_at": datetime.now(timezone.utc).isoformat(),
            "operations": operations,
        }
        manifest_path.write_text(
            json.dumps({"batches": previous["batches"] + [record]}, indent=2),
            encoding="utf-8",
        )

    return results


def undo_renames(folder_path: str | Path) -> list[dict]:
    folder = Path(folder_path)
    manifest_path = folder / MANIFEST_NAME
    if not manifest_path.exists():
        raise FileNotFoundError(f"No manifest found: {manifest_path}")

    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    batches = data.get("batches", []) if isinstance(data, dict) else []
    results = []
    for batch in reversed(batches):
        for operation in reversed(batch.get("operations", [])):
            old = Path(operation["old"])
            new = Path(operation["new"])
            backup_old = Path(operation["backup_old"]) if operation.get("backup_old") else None
            backup_target = Path(operation["backup_target"]) if operation.get("backup_target") else None
            if not new.exists():
                results.append({"old": str(old), "new": str(new), "status": "not_found"})
                continue
            if old.exists() and not backup_target:
                results.append({"old": str(old), "new": str(new), "status": "old_path_conflict"})
                continue
            if backup_target and backup_target.exists():
                new.unlink()
                shutil.copy2(backup_target, new)
                backup_target.unlink()
            if backup_old and backup_old.exists():
                if new.exists() and not backup_target:
                    new.unlink()
                shutil.copy2(backup_old, old)
                backup_old.unlink()
                if old != new and new.exists() and not backup_target:
                    new.unlink()
            elif not backup_target:
                new.rename(old)
            results.append({"old": str(old), "new": str(new), "status": "restored"})
    manifest_path.unlink()
    return results
