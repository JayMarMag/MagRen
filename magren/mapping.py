import json
from collections.abc import Mapping
from pathlib import Path
from typing import cast


class MappingConfigError(ValueError):
    pass


def load_mapping(config_path: str | Path | None = None) -> dict[str, str]:
    package_mapping = Path(__file__).with_name("magren_mapping.json")
    with package_mapping.open("r", encoding="utf-8") as handle:
        mapping = cast(dict[str, str], json.load(handle))

    if config_path is None:
        config_path = Path("magren_config.json")
    path = Path(config_path)
    if not path.exists():
        return mapping

    try:
        with path.open("r", encoding="utf-8") as handle:
            overrides = cast(object, json.load(handle))
    except json.JSONDecodeError as exc:
        raise MappingConfigError(f"Invalid JSON in {path}: {exc}") from exc
    except OSError as exc:
        raise MappingConfigError(f"Could not read {path}: {exc}") from exc

    if not isinstance(overrides, dict):
        raise MappingConfigError("Mapping config must be a JSON object")
    validate_mapping(overrides)
    mapping.update({str(key).lower(): value for key, value in overrides.items()})
    return mapping


def validate_mapping(mapping: Mapping[str, str]) -> None:
    for label, extension in mapping.items():
        if not isinstance(label, str) or not label.strip():
            raise MappingConfigError("Mapping labels must be non-empty strings")
        if not isinstance(extension, str) or not extension.startswith("."):
            raise MappingConfigError(f"Extension for {label!r} must start with '.'")
        if "/" in extension or "\\" in extension or extension in {".", ".."}:
            raise MappingConfigError(f"Invalid extension for {label!r}: {extension!r}")


def get_extension(label: str, mapping: Mapping[str, str]) -> str:
    return mapping.get(label.lower(), "")
