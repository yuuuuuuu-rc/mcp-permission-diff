"""Permission drift reports for MCP/tool/skill bundles."""

from .diff import Change, compare_paths
from .extractor import CapabilitySet, extract_path

__all__ = ["CapabilitySet", "Change", "compare_paths", "extract_path"]

__version__ = "0.1.0"
