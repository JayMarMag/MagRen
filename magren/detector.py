import json
import logging
import subprocess
from pathlib import Path
from typing import cast


class MagikaUnavailableError(RuntimeError):
    pass


def check_magika() -> None:
    try:
        subprocess.run(
            ["magika", "--version"],
            check=True,
            capture_output=True,
            text=True,
            timeout=10,
        )
    except (FileNotFoundError, subprocess.TimeoutExpired, subprocess.CalledProcessError) as exc:
        raise MagikaUnavailableError(
            "Magika CLI not found or unavailable. Install it with 'pip install magika'."
        ) from exc


def get_magika_label(file_path: Path, retries: int = 3, timeout: float = 30) -> str | None:
    if file_path.stat().st_size == 0:
        return "empty"

    for attempt in range(1, retries + 1):
        try:
            result = subprocess.run(
                ["magika", "--json", str(file_path)],
                capture_output=True,
                text=True,
                check=True,
                timeout=timeout,
            )
            data = json.loads(result.stdout.strip())
            label = _extract_label(data)
            return label.lower() if label else None
        except (json.JSONDecodeError, subprocess.TimeoutExpired, subprocess.CalledProcessError) as exc:
            logging.warning("Magika attempt %d failed for %s: %s", attempt, file_path, exc)
    return None


def _extract_label(data: object) -> str | None:
    if isinstance(data, list) and data:
        item = data[0]
        if isinstance(item, dict):
            return _label_from_item(item)
        return None
    if isinstance(data, dict):
        return _label_from_item(data)
    return None


def _label_from_item(item: dict) -> str | None:
    direct = item.get("label")
    if isinstance(direct, str):
        return direct
    try:
        return cast(str, item["result"]["value"]["output"]["label"])
    except (KeyError, TypeError):
        return None
