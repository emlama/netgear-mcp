"""MCP driving adapter: wires the hexagonal core to SOAP and web-UI transports.

Tool registration path: DYNAMIC (mcp 2.x `MCPServer.add_tool` registers one tool per enabled capability).
"""

import os
import sys
from pathlib import Path

import urllib3
from mcp.server.mcpserver import MCPServer
from mcp.types import ToolAnnotations

from netgear_mcp.adapters.env_secrets import EnvSecretStore
from netgear_mcp.adapters.file_catalog import FileModelCatalog
from netgear_mcp.adapters.keychain_secrets import KeychainSecretStore
from netgear_mcp.adapters.soap_transport import SoapTransport
from netgear_mcp.adapters.webui_transport import WebUiTransport
from netgear_mcp.core.engine import CapabilityEngine, RouterTransport
from netgear_mcp.core.model import CapabilitySpec, Kind, Mechanism, ModelProfile
from netgear_mcp.ports.secrets import SecretStore

# The router uses a self-signed certificate; suppress the per-request warning noise on stderr.
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

PROFILES_DIR = Path(__file__).resolve().parent / "profiles"


def _plain(value):
    """Normalize pynetgear results (namedtuples etc.) to JSON-serializable values."""
    if isinstance(value, tuple) and hasattr(value, "_asdict"):
        return _plain(value._asdict())
    if isinstance(value, dict):
        return {k: _plain(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_plain(v) for v in value]
    return value


class CompositeTransport(RouterTransport):
    """Routes each capability to the adapter that speaks its mechanism."""

    def __init__(self, soap: RouterTransport, webui: RouterTransport):
        self._routes = {
            Mechanism.PYNETGEAR_METHOD: soap,
            Mechanism.SOAP_RAW: soap,
            Mechanism.WEB_UI: webui,
        }

    def execute(self, spec: CapabilitySpec, args: dict) -> dict:
        transport = self._routes.get(spec.mechanism)
        if transport is None:
            raise ValueError(f"No transport for mechanism {spec.mechanism!r} ({spec.id})")
        return _plain(transport.execute(spec, args))


def _read_tool(engine: CapabilityEngine, cid: str):
    def tool(args: dict | None = None, reveal_secrets: bool = False) -> dict:
        return engine.execute(cid, args, reveal_secrets=reveal_secrets)

    return tool


def _write_tool(engine: CapabilityEngine, cid: str):
    def tool(args: dict | None = None, confirm: bool = False) -> dict:
        return engine.execute(cid, args, confirm=confirm)

    return tool


def _title(spec: CapabilitySpec) -> str:
    if spec.title:
        return spec.title
    words = spec.id.replace("_", " ")
    return words[:1].upper() + words[1:]


def _annotations(spec: CapabilitySpec) -> ToolAnnotations:
    """MCP hints. Everything talks only to the local router, so never open-world."""
    if spec.kind is Kind.READ:
        return ToolAnnotations(
            title=_title(spec), read_only_hint=True, destructive_hint=False,
            idempotent_hint=True, open_world_hint=False,
        )
    return ToolAnnotations(
        title=_title(spec),
        read_only_hint=False,
        destructive_hint=True if spec.destructive is None else spec.destructive,
        idempotent_hint=True if spec.idempotent is None else spec.idempotent,
        open_world_hint=False,
    )


def _description(spec: CapabilitySpec) -> str:
    base = " ".join((spec.notes or _title(spec)).split())
    if spec.kind is Kind.READ:
        return base
    return f"{base} Call with confirm=false first to preview; it only changes the router with confirm=true."


def build_server(profile: ModelProfile, engine: CapabilityEngine) -> MCPServer:
    server = MCPServer(f"netgear-{profile.model}")
    for cid, spec in profile.enabled_capabilities().items():
        make = _read_tool if spec.kind is Kind.READ else _write_tool
        server.add_tool(
            make(engine, cid), name=cid, title=_title(spec),
            description=_description(spec), annotations=_annotations(spec),
        )
    return server


def _env(name: str, default: str) -> str:
    """Read NETGEAR_<name>, falling back to the legacy NIGHTHAWK_<name>, then default."""
    return os.environ.get(f"NETGEAR_{name}") or os.environ.get(f"NIGHTHAWK_{name}") or default


def _make_secret_store(model: str) -> SecretStore:
    kind = os.environ.get("NETGEAR_SECRET_STORE", "keychain").strip().lower()
    if kind == "env":
        return EnvSecretStore(var=os.environ.get("NETGEAR_PASSWORD_ENV", "NETGEAR_ROUTER_PASSWORD"))
    if kind == "keychain":
        user = _env("USER", "admin")
        service = _env("KEYCHAIN_SERVICE", f"netgear-{model}")
        return KeychainSecretStore(service, user)
    raise ValueError(f"Unknown NETGEAR_SECRET_STORE '{kind}'; expected 'keychain' or 'env'.")


def _make_transport(model: str) -> CompositeTransport:
    host = _env("HOST", "192.168.1.1")
    secrets = _make_secret_store(model)
    return CompositeTransport(SoapTransport(host, secrets), WebUiTransport(host, secrets))


def main() -> None:
    args = sys.argv[1:]
    if args[:1] == ["diagnose"]:
        from netgear_mcp import diagnose

        sys.exit(diagnose.main(_make_transport, PROFILES_DIR, os.environ.get("NETGEAR_MODEL")))
    if args:
        sys.exit("usage: netgear-mcp            run the MCP server (stdio)\n"
                 "       netgear-mcp diagnose   print a read-only compatibility report")

    model = os.environ.get("NETGEAR_MODEL", "mr80")
    profile = FileModelCatalog(PROFILES_DIR).load(model)
    build_server(profile, CapabilityEngine(profile, _make_transport(model))).run()


if __name__ == "__main__":
    main()
