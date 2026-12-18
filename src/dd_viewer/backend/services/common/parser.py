"""A03 coordinates I03; no direct filesystem, database or resource calls."""
from dd_viewer.backend.parser.formats import parse_entry


class ParserService:
    def parse(self, scope, entry):
        return parse_entry(scope, entry)
