from kb_pipeline.connectors.assist import AssistOrgConnector
from kb_pipeline.connectors.base import SourceConnector
from kb_pipeline.connectors.official_web import OfficialWebConnector
from kb_pipeline.connectors.scorecard import CollegeScorecardConnector
from kb_pipeline.connectors.yaml_overrides import YamlOverridesConnector


class ConnectorRegistry:
    def __init__(self) -> None:
        self._connectors: dict[str, SourceConnector] = {}

    def register(self, connector: SourceConnector) -> None:
        self._connectors[connector.connector_id] = connector

    def get(self, connector_id: str) -> SourceConnector:
        return self._connectors[connector_id]

    def all(self) -> list[SourceConnector]:
        return list(self._connectors.values())

    def ids(self) -> list[str]:
        return list(self._connectors)


def default_registry() -> ConnectorRegistry:
    registry = ConnectorRegistry()
    registry.register(YamlOverridesConnector())
    registry.register(CollegeScorecardConnector())
    registry.register(AssistOrgConnector())
    registry.register(OfficialWebConnector())
    return registry
