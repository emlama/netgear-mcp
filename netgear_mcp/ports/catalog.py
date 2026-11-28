"""Port: where model profiles come from."""

from typing import Protocol

from netgear_mcp.core.model import ModelProfile


class ModelCatalog(Protocol):
    def load(self, model_id: str) -> ModelProfile: ...
