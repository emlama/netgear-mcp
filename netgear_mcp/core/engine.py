"""Capability engine: dispatch, write-gating and secret redaction.

The engine owns the `applied` / `would_do` / refusal envelope. The transport
returns raw router output only.
"""

from typing import Protocol

from netgear_mcp.core.errors import UnknownCapabilityError, UnverifiedWriteError
from netgear_mcp.core.model import CapabilitySpec, Kind, ModelProfile, Tier
from netgear_mcp.core.redaction import redact


class RouterTransport(Protocol):
    """Port owned by the core; adapters switch on `spec.mechanism` internally."""

    def execute(self, spec: CapabilitySpec, args: dict) -> dict: ...


class CapabilityEngine:
    def __init__(self, profile: ModelProfile, transport: RouterTransport):
        self._profile = profile
        self._transport = transport

    def execute(
        self,
        capability_id: str,
        args: dict | None = None,
        confirm: bool = False,
        reveal_secrets: bool = False,
    ) -> dict:
        spec = self._profile.capabilities.get(capability_id)
        if spec is None:
            raise UnknownCapabilityError(capability_id)
        args = args or {}

        if spec.kind is Kind.READ:
            return redact(self._transport.execute(spec, args), reveal_secrets)

        # Writes: an unverified (firmware-mined) write must never execute.
        if spec.tier is not Tier.LIVE_CONFIRMED:
            raise UnverifiedWriteError(
                f"{capability_id!r} is an unverified (firmware-mined) write; refusing to execute"
            )

        description = spec.notes or f"{capability_id} with args {redact(args, reveal_secrets)}"
        if not confirm:
            return {
                "applied": False,
                "would_do": description,
                "note": "Call again with confirm=True to apply.",
            }

        result = self._transport.execute(spec, args)
        body = result if isinstance(result, dict) else {"result": result}
        return {**redact(body, reveal_secrets), "applied": True, "did": description}
