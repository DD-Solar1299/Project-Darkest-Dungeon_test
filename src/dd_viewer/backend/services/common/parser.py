"""A03 coordinates I03; no direct filesystem, database or resource calls."""
from dd_viewer.backend.parser.formats import parse_entry, PARSER_VERSION


class ParserService:
    @property
    def cache_version(self):
        return PARSER_VERSION

    def parse(self, scope, entry):
        return parse_entry(scope, entry)
