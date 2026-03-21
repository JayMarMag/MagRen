"""MagRen - Batch-rename files based on content-type detection using Magika."""

__version__ = "1.0.0"

from magren.mapping import load_mapping
from magren.renamer import rename_files

__all__ = ["__version__", "load_mapping", "rename_files"]
