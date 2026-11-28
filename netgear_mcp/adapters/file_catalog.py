"""YAML-file-backed model catalog with base-profile inheritance."""

from pathlib import Path

import yaml

from netgear_mcp.core.model import (
    CapabilitySpec,
    Kind,
    Mechanism,
    ModelProfile,
    Tier,
)
from netgear_mcp.ports.catalog import ModelCatalog


class UnknownModelError(Exception):
    def __init__(self, model_id: str) -> None:
        super().__init__(f"Unknown model: {model_id}")
        self.model_id = model_id


def _parse_capabilities(raw: dict) -> dict[str, CapabilitySpec]:
    return {
        cid: CapabilitySpec(
            id=cid,
            kind=Kind(body["kind"]),
            mechanism=Mechanism(body["mechanism"]),
            tier=Tier(body["tier"]),
            action=body.get("action"),
            service=body.get("service"),
            pynetgear_method=body.get("pynetgear_method"),
            page=body.get("page"),
            params=body.get("params") or {},
            sourced=body.get("sourced") or {},
            writes_table=body.get("writes_table"),
            notes=body.get("notes"),
            evidence=body.get("evidence"),
            title=body.get("title"),
            destructive=body.get("destructive"),
            idempotent=body.get("idempotent"),
        )
        for cid, body in (raw or {}).items()
    }


class FileModelCatalog(ModelCatalog):
    def __init__(self, profiles_dir: Path, base_name: str = "_netgear_base") -> None:
        self._dir = profiles_dir
        self._base_name = base_name

    def _read(self, name: str) -> dict:
        return yaml.safe_load((self._dir / f"{name}.yaml").read_text()) or {}

    def load(self, model_id: str) -> ModelProfile:
        if not (self._dir / f"{model_id}.yaml").is_file():
            raise UnknownModelError(model_id)
        base = self._read(self._base_name)
        model = self._read(model_id)
        caps = {
            **_parse_capabilities(base.get("capabilities")),
            **_parse_capabilities(model.get("capabilities")),
        }
        return ModelProfile(
            model=model.get("model", model_id),
            firmware_tested=list(model.get("firmware_tested") or []),
            transport_defaults={
                **(base.get("transport_defaults") or {}),
                **(model.get("transport_defaults") or {}),
            },
            capabilities=caps,
        )
