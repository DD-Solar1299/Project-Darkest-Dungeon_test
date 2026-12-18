"""Ensure Phase 1 entry points still raise until implemented."""

import pytest

from backend.discovery.source_discovery import SourceDiscovery
from backend.parser.darkest_parser import DarkestParser
from backend.services.hero_service import HeroService
from backend.services.workspace_service import WorkspaceService


def test_discovery_not_implemented():
    d = SourceDiscovery()
    with pytest.raises(NotImplementedError):
        d.discover_heroes()


def test_parser_not_implemented():
    p = DarkestParser()
    with pytest.raises(NotImplementedError):
        p.parse_info("")


def test_hero_service_not_implemented():
    s = HeroService()
    with pytest.raises(NotImplementedError):
        s.get_hero_list()


def test_workspace_import_not_implemented():
    w = WorkspaceService()
    with pytest.raises(NotImplementedError):
        w.import_files([], "/tmp/workspace")
