import asyncio
from collections import namedtuple
from pathlib import Path

import pytest

from netgear_mcp.adapters.file_catalog import FileModelCatalog
from netgear_mcp.core.engine import CapabilityEngine
from netgear_mcp.core.model import CapabilitySpec, Kind, Mechanism, Tier
from netgear_mcp.server import CompositeTransport, build_server

PROFILES = Path(__file__).resolve().parents[1] / "netgear_mcp" / "profiles"


class FakeTransport:
    def __init__(self):
        self.calls = []

    def execute(self, spec, args):
        self.calls.append((spec.id, args))
        return {"ok": True}


def tool_names(server) -> set[str]:
    return {t.name for t in asyncio.run(server.list_tools())}


@pytest.fixture
def mr80():
    return FileModelCatalog(PROFILES).load("mr80")


def test_server_exposes_reads_and_tier1_writes_but_not_tier0(mr80):
    names = tool_names(build_server(mr80, CapabilityEngine(mr80, FakeTransport())))
    base_reads = {cid for cid, s in mr80.capabilities.items() if s.kind is Kind.READ}
    assert base_reads and base_reads <= names
    assert "list_devices" in names
    assert "set_device_access" in names  # Tier-1 confirmed write, now enabled
    assert "rename_router" in names  # Tier-1 confirmed write (router self-rename)
    assert "rename_device" in names  # Tier-1 confirmed write (attached-device rename)
    assert "reboot" in names  # Tier-1 on proven-method basis (true superset of the old server)
    assert "forward_port" not in names  # Tier-0 mined (add-persist unsolved), not enabled
    assert names == set(mr80.enabled_capabilities())


def test_tool_delegates_to_engine(mr80):
    fake = FakeTransport()
    server = build_server(mr80, CapabilityEngine(mr80, fake))
    asyncio.run(server.call_tool("list_devices", {}))
    assert fake.calls == [("list_devices", {})]


def _spec(mechanism):
    return CapabilitySpec(id="x", kind=Kind.READ, mechanism=mechanism, tier=Tier.LIVE_CONFIRMED)


def test_composite_routes_by_mechanism_and_normalizes_namedtuples():
    Dev = namedtuple("Dev", "name ip")
    seen = []

    class Soap:
        def execute(self, spec, args):
            seen.append("soap")
            return {"result": [Dev("a", "1.1.1.1")]}

    class Web:
        def execute(self, spec, args):
            seen.append("web")
            return {"rows": []}

    t = CompositeTransport(soap=Soap(), webui=Web())
    assert t.execute(_spec(Mechanism.PYNETGEAR_METHOD), {}) == {
        "result": [{"name": "a", "ip": "1.1.1.1"}]
    }
    t.execute(_spec(Mechanism.SOAP_RAW), {})
    t.execute(_spec(Mechanism.WEB_UI), {})
    assert seen == ["soap", "soap", "web"]


def test_composite_rejects_unknown_mechanism():
    t = CompositeTransport(soap=FakeTransport(), webui=FakeTransport())
    with pytest.raises(ValueError, match="mechanism"):
        t.execute(_spec("bogus"), {})


def test_make_secret_store_defaults_to_keychain(monkeypatch):
    from netgear_mcp.adapters.keychain_secrets import KeychainSecretStore
    from netgear_mcp.server import _make_secret_store

    monkeypatch.delenv("NETGEAR_SECRET_STORE", raising=False)
    assert isinstance(_make_secret_store("mr80"), KeychainSecretStore)


def test_make_secret_store_env_uses_configured_var(monkeypatch):
    from netgear_mcp.adapters.env_secrets import EnvSecretStore
    from netgear_mcp.server import _make_secret_store

    monkeypatch.setenv("NETGEAR_SECRET_STORE", "env")
    monkeypatch.setenv("NETGEAR_PASSWORD_ENV", "MY_PW")
    monkeypatch.setenv("MY_PW", "s3cret")
    store = _make_secret_store("mr80")
    assert isinstance(store, EnvSecretStore)
    assert store.password() == "s3cret"


def test_make_secret_store_env_default_var(monkeypatch):
    from netgear_mcp.server import _make_secret_store

    monkeypatch.setenv("NETGEAR_SECRET_STORE", "env")
    monkeypatch.delenv("NETGEAR_PASSWORD_ENV", raising=False)
    monkeypatch.setenv("NETGEAR_ROUTER_PASSWORD", "pw")
    assert _make_secret_store("mr80").password() == "pw"


def test_make_secret_store_rejects_unknown(monkeypatch):
    from netgear_mcp.server import _make_secret_store

    monkeypatch.setenv("NETGEAR_SECRET_STORE", "bogus")
    with pytest.raises(ValueError):
        _make_secret_store("mr80")


def _clear_env(monkeypatch):
    for name in ("USER", "KEYCHAIN_SERVICE", "HOST"):
        monkeypatch.delenv(f"NETGEAR_{name}", raising=False)
        monkeypatch.delenv(f"NIGHTHAWK_{name}", raising=False)
    monkeypatch.delenv("NETGEAR_SECRET_STORE", raising=False)


def test_keychain_store_defaults_to_netgear_service(monkeypatch):
    from netgear_mcp.server import _make_secret_store

    _clear_env(monkeypatch)
    store = _make_secret_store("mr80")
    assert (store._service, store._account) == ("netgear-mr80", "admin")


def test_netgear_env_wins_over_legacy_nighthawk_env(monkeypatch):
    from netgear_mcp.server import _make_secret_store

    _clear_env(monkeypatch)
    monkeypatch.setenv("NIGHTHAWK_KEYCHAIN_SERVICE", "legacy-svc")
    monkeypatch.setenv("NIGHTHAWK_USER", "legacy-user")
    store = _make_secret_store("mr80")
    assert (store._service, store._account) == ("legacy-svc", "legacy-user")

    monkeypatch.setenv("NETGEAR_KEYCHAIN_SERVICE", "new-svc")
    monkeypatch.setenv("NETGEAR_USER", "new-user")
    store = _make_secret_store("mr80")
    assert (store._service, store._account) == ("new-svc", "new-user")


def test_unknown_secret_store_is_rejected(monkeypatch):
    from netgear_mcp.server import _make_secret_store

    _clear_env(monkeypatch)
    monkeypatch.setenv("NETGEAR_SECRET_STORE", "vault")
    with pytest.raises(ValueError, match="vault"):
        _make_secret_store("mr80")


def _tools(profile):
    return {t.name: t for t in asyncio.run(build_server(profile, CapabilityEngine(profile, FakeTransport())).list_tools())}


def test_every_tool_has_a_real_description_and_title(mr80):
    for name, tool in _tools(mr80).items():
        assert tool.description and not tool.description.endswith(" capability " + name), name
        assert "owner decision" not in tool.description and "Tier-1" not in tool.description, name
        assert tool.title, name


def test_read_and_write_annotations(mr80):
    tools = _tools(mr80)
    reads = tools["list_devices"].annotations
    assert reads.read_only_hint is True and reads.destructive_hint is False and reads.idempotent_hint is True
    assert reads.open_world_hint is False

    block = tools["set_device_access"].annotations
    assert block.read_only_hint is False and block.destructive_hint is True and block.idempotent_hint is True

    reboot = tools["reboot"].annotations
    assert reboot.destructive_hint is True and reboot.idempotent_hint is False

    speed = tools["run_speed_test"].annotations
    assert speed.destructive_hint is False and speed.idempotent_hint is False
    assert tools["rename_device"].annotations.destructive_hint is False
