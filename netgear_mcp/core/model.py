"""Pure, I/O-free core data model: capability specs and per-model profiles."""

import enum
from dataclasses import dataclass, field


class Kind(enum.Enum):
    READ = "read"
    WRITE = "write"


class Mechanism(enum.Enum):
    PYNETGEAR_METHOD = "pynetgear_method"
    SOAP_RAW = "soap_raw"
    WEB_UI = "web_ui"


class Tier(enum.IntEnum):
    FIRMWARE_MINED = 0
    LIVE_CONFIRMED = 1


@dataclass(frozen=True)
class CapabilitySpec:
    id: str
    kind: Kind
    mechanism: Mechanism
    tier: Tier
    action: str | None = None
    service: str | None = None
    pynetgear_method: str | None = None
    page: str | None = None
    params: dict[str, str | None] = field(default_factory=dict)
    sourced: dict[str, str] = field(default_factory=dict)
    writes_table: str | None = None
    notes: str | None = None
    evidence: str | None = None
    # MCP tool presentation. Unset hints get safe defaults in the server:
    # writes are destructive + idempotent unless a profile says otherwise.
    title: str | None = None
    destructive: bool | None = None
    idempotent: bool | None = None


@dataclass(frozen=True)
class ModelProfile:
    model: str
    firmware_tested: list[str]
    transport_defaults: dict
    capabilities: dict[str, CapabilitySpec]

    def enabled_capabilities(self) -> dict[str, CapabilitySpec]:
        """Reads at any tier; writes only once live-confirmed.

        Unverified (Tier 0 / firmware-mined) writes are never exposed.
        """
        return {
            cid: spec
            for cid, spec in self.capabilities.items()
            if spec.kind is Kind.READ or spec.tier is Tier.LIVE_CONFIRMED
        }
