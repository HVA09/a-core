from __future__ import annotations

from dataclasses import dataclass
from types import MappingProxyType
from typing import Iterable, Mapping

from .contracts import GatewayError


@dataclass(frozen=True)
class ModelEntry:
    model_id: str
    provider_id: str
    enabled: bool = True


class StaticModelCatalog:
    def __init__(self, entries: Iterable[ModelEntry]) -> None:
        indexed: dict[str, ModelEntry] = {}
        for entry in entries:
            if (
                not isinstance(entry, ModelEntry)
                or not isinstance(entry.model_id, str)
                or not entry.model_id.strip()
                or not isinstance(entry.provider_id, str)
                or not entry.provider_id.strip()
                or not isinstance(entry.enabled, bool)
            ):
                raise GatewayError("INVALID_REQUEST", "Model catalog entry is malformed")
            if entry.model_id in indexed:
                raise GatewayError("INVALID_REQUEST", "Model catalog contains a duplicate model ID")
            indexed[entry.model_id] = entry
        self._entries: Mapping[str, ModelEntry] = MappingProxyType(indexed)

    def resolve(self, model_id: str) -> ModelEntry | None:
        return self._entries.get(model_id)
