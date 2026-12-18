"""File Discovery — Source roots and existing Hero files only."""

from .source_discovery import SourceDiscovery, DiscoveredHero
from .path_resolver import PathResolver

__all__ = ["SourceDiscovery", "DiscoveredHero", "PathResolver"]
