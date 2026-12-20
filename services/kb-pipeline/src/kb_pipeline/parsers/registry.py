"""Map a source id to a parser. Add a school-specific parser in this registry."""

from kb_pipeline.parsers.base import Parser
from kb_pipeline.parsers.default import DefaultParser

_DEFAULT = DefaultParser()
_CUSTOM: dict[str, Parser] = {}


def register_parser(source_id: str, parser: Parser) -> None:
    _CUSTOM[source_id] = parser


def parser_for(source_id: str) -> Parser:
    return _CUSTOM.get(source_id, _DEFAULT)
