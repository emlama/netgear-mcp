from pathlib import Path

import pytest

from netgear_mcp.adapters.file_catalog import FileModelCatalog
from netgear_mcp.adapters.soap_transport import SoapTransport, normalize_mac, resolve_params
from netgear_mcp.core.model import CapabilitySpec, Kind, Mechanism, Tier


class FakeSecrets:
    def password(self) -> str:
        return "pw"


class FakeResp:
    def __init__(self, text):
        self.text = text


def _envelope(action, inner, code="000"):
    return (
        '<soap:Envelope xmlns:soap="http://schemas.xmlsoap.org/soap/envelope/"><soap:Body>'
        f'<m:{action}Response xmlns:m="urn:x">{inner}<ResponseCode>{code}</ResponseCode>'
        f"</m:{action}Response></soap:Body></soap:Envelope>"
    )


class FakeClient:
    def __init__(self, login=True, response="", config_start_ok=True):
        self.login = login
        self.config_start_ok = config_start_ok
        self.response = response
        self.calls = []
        self.requests = []

    def login_try_port(self):
        return self.login

    def reboot(self):
        self.calls.append("reboot")
        return True

    def failing(self):
        return False

    def config_start(self):
        self.calls.append("config_start")
        return self.config_start_ok

    def config_finish(self):
        self.calls.append("config_finish")
        return True

    def _make_request(self, service, action, params=None, check=True):
        self.calls.append("_make_request")
        self.requests.append((service, action, params, check))
        return True, FakeResp(self.response)


def _transport(client, built=None):
    def factory(**kw):
        if built is not None:
            built.append(kw)
        return client

    return SoapTransport("h", FakeSecrets(), netgear_factory=factory)


def _raw(**kw):
    return CapabilitySpec(
        id="x", kind=Kind.WRITE, mechanism=Mechanism.SOAP_RAW, tier=Tier.LIVE_CONFIRMED,
        service="WANIPConnection", action="AddPortMapping", **kw,
    )


def _py(method):
    return CapabilitySpec(
        id=method, kind=Kind.WRITE, mechanism=Mechanism.PYNETGEAR_METHOD,
        tier=Tier.LIVE_CONFIRMED, pynetgear_method=method,
    )


def test_resolve_params_drops_null_dead_fields():
    params = {"NewEnabled": "1", "NewPortMappingAdd": None, "NewExternalPort": "<port>"}
    out = resolve_params(params, {"port": "8080"})
    assert out == {"NewEnabled": "1", "NewExternalPort": "8080"}
    assert "NewPortMappingAdd" not in out


def test_resolve_params_drops_missing_placeholder_and_stringifies():
    assert resolve_params({"A": "<a>", "B": "<b>"}, {"a": 5}) == {"A": "5"}


def test_normalize_mac_colon_and_bare():
    assert normalize_mac("020000aabb01", "colon") == "02:00:00:AA:BB:01"
    assert normalize_mac("02:00:00:AA:BB:01", "bare") == "020000AABB01"


@pytest.mark.parametrize("bad", ["not-a-mac", "02:00:00:AA:BB", "020000AABB0G", "", "020000AABB011"])
def test_normalize_mac_rejects_garbage(bad):
    with pytest.raises(ValueError):
        normalize_mac(bad, "colon")


def test_pynetgear_method_dispatch_calls_named_method():
    client = FakeClient()
    built = []
    t = _transport(client, built)
    out = t.execute(_py("reboot"), {})
    assert client.calls == ["reboot"]
    assert out == {"ok": True}
    assert "applied" not in out
    t.execute(_py("reboot"), {})
    assert len(built) == 1  # one cached client
    assert built[0] == {"password": "pw", "host": "h", "user": "admin", "port": 443, "ssl": True}


def test_pynetgear_false_return_is_error():
    with pytest.raises(RuntimeError):
        _transport(FakeClient()).execute(_py("failing"), {})


def _py_read(method):
    return CapabilitySpec(
        id=method, kind=Kind.READ, mechanism=Mechanism.PYNETGEAR_METHOD,
        tier=Tier.LIVE_CONFIRMED, pynetgear_method=method,
    )


@pytest.mark.parametrize("value", [True, False])
def test_pynetgear_boolean_read_returns_the_value(value):
    # A boolean read (e.g. guest Wi-Fi enabled) must report the state itself:
    # False is a real answer, not a rejection, and True is not a write-style {"ok": True}.
    class BoolClient(FakeClient):
        def get_flag(self):
            return value

    assert _transport(BoolClient()).execute(_py_read("get_flag"), {}) == {"result": value}


def test_pynetgear_read_none_is_error():
    class NoneClient(FakeClient):
        def get_flag(self):
            return None

    with pytest.raises(RuntimeError, match="did not answer"):
        _transport(NoneClient()).execute(_py_read("get_flag"), {})


def test_login_failure_raises():
    with pytest.raises(RuntimeError, match="login"):
        _transport(FakeClient(login=False)).execute(_py("reboot"), {})


def test_soap_raw_sends_resolved_params_without_dead_fields_and_parses():
    client = FakeClient(response=_envelope("AddPortMapping", "<NewX>ok</NewX>"))
    spec = _raw(params={"NewEnabled": "1", "NewPortMappingAdd": None, "NewExternalPort": "<port>"})
    out = _transport(client).execute(spec, {"port": "8&0"})
    service, action, params, check = client.requests[0]
    assert (service, action, check) == ("WANIPConnection", "AddPortMapping", False)
    assert params == {"NewEnabled": "1", "NewExternalPort": "8&amp;0"}
    assert out["NewX"] == "ok"
    assert out["ResponseCode"] == "000"


def test_soap_raw_nonzero_response_code_raises():
    client = FakeClient(response=_envelope("AddPortMapping", "", code="501"))
    with pytest.raises(RuntimeError, match="501"):
        _transport(client).execute(_raw(), {})


def test_soap_raw_missing_response_code_raises():
    with pytest.raises(RuntimeError, match="missing"):
        _transport(FakeClient(response="<x/>")).execute(_raw(), {})


def test_normalize_mac_trailing_newline_is_stripped_not_leaked():
    assert normalize_mac("020000AABB01\n", "bare") == "020000AABB01"


@pytest.mark.parametrize("bad", ["D4AB\nCDA30736", "020000AABB01\nx", "020000AABB01 \n1"])
def test_normalize_mac_rejects_embedded_newline(bad):
    with pytest.raises(ValueError):
        normalize_mac(bad, "bare")


def test_soap_raw_zero_padded_response_code_is_success():
    client = FakeClient(response=_envelope("AddPortMapping", "<NewX>ok</NewX>", code="0000"))
    assert _transport(client).execute(_raw(), {})["NewX"] == "ok"


def test_pynetgear_none_return_is_error():
    class NoneClient(FakeClient):
        def nothing(self):
            return None

    with pytest.raises(RuntimeError):
        _transport(NoneClient()).execute(_py("nothing"), {})


def _read_raw():
    return CapabilitySpec(
        id="r", kind=Kind.READ, mechanism=Mechanism.SOAP_RAW, tier=Tier.LIVE_CONFIRMED,
        service="DeviceInfo", action="GetInfo",
    )


def test_soap_raw_write_opens_and_closes_config_session():
    client = FakeClient(response=_envelope("AddPortMapping", "", code="501"))
    with pytest.raises(RuntimeError, match="501"):
        _transport(client).execute(_raw(), {})
    assert client.calls == ["config_start", "_make_request", "config_finish"]


def test_soap_raw_write_success_closes_config_session():
    client = FakeClient(response=_envelope("AddPortMapping", "<NewX>ok</NewX>"))
    _transport(client).execute(_raw(), {})
    assert client.calls == ["config_start", "_make_request", "config_finish"]


def test_soap_raw_read_does_not_open_config_session():
    client = FakeClient(response=_envelope("GetInfo", "<NewX>ok</NewX>"))
    _transport(client).execute(_read_raw(), {})
    assert client.calls == ["_make_request"]


def test_soap_raw_write_config_start_failure_raises():
    client = FakeClient(config_start_ok=False)
    with pytest.raises(RuntimeError, match="config session"):
        _transport(client).execute(_raw(), {})
    assert "_make_request" not in client.calls


def test_forward_port_params_resolve_full_set():
    profiles = Path(__file__).resolve().parents[2] / "netgear_mcp" / "profiles"
    spec = FileModelCatalog(profiles).load("mr80").capabilities["forward_port"]
    out = resolve_params(
        spec.params,
        {
            "external_port": "8080", "protocol": "TCP", "internal_port": "80",
            "internal_client": "192.168.1.10", "description": "web",
        },
    )
    # firmware-real arg set (httpd handler reads exactly these; no UPnP-IGD extras)
    assert out == {
        "NewProtocol": "TCP",
        "NewInternalPort": "80",
        "NewExternalPort": "8080",
        "NewInternalClient": "192.168.1.10",
        "NewPortMappingDescription": "web",
    }
    assert list(out) == list(spec.params)  # declared order kept
    assert "NewRemoteHost" not in out and "NewEnabled" not in out


# --- sourced args: a value read from the router itself (e.g. rename_router's LAN MAC) ---


class LanMacClient(FakeClient):
    """Returns a LAN-MAC body for LANConfigSecurity GetInfo; echoes any write action."""

    def _make_request(self, service, action, params=None, check=True):
        self.calls.append("_make_request")
        self.requests.append((service, action, params, check))
        if action == "GetInfo":
            return True, FakeResp("<NewLANMACAddress>020000AABB99</NewLANMACAddress>")
        return True, FakeResp(_envelope(action, "<ok>1</ok>"))


def _rename_router_spec(**kw):
    kw.setdefault("sourced", {"mac": "router_lan_mac"})
    kw.setdefault("params", {"MAC": "<mac>", "Name": "<name>"})
    return CapabilitySpec(
        id="rename_router", kind=Kind.WRITE, mechanism=Mechanism.SOAP_RAW,
        tier=Tier.LIVE_CONFIRMED, service="DeviceInfo:1", action="SetNetgearDeviceName", **kw,
    )


def test_sourced_lan_mac_injected_and_overrides_caller():
    client = LanMacClient()
    out = _transport(client).execute(_rename_router_spec(), {"name": "LivingRoom", "mac": "ignored"})
    write = next(r for r in client.requests if r[1] == "SetNetgearDeviceName")
    # the write carries the router's OWN (normalized) MAC, never the caller's value
    assert write[2] == {"MAC": "02:00:00:AA:BB:99", "Name": "LivingRoom"}
    assert out["ok"] == "1"


def test_sourced_arg_requires_no_caller_mac():
    client = LanMacClient()
    _transport(client).execute(_rename_router_spec(), {"name": "Den"})
    write = next(r for r in client.requests if r[1] == "SetNetgearDeviceName")
    assert write[2]["MAC"] == "02:00:00:AA:BB:99"


def test_unknown_arg_source_raises():
    spec = _rename_router_spec(sourced={"mac": "no_such_source"})
    with pytest.raises(ValueError, match="unknown arg source"):
        _transport(FakeClient()).execute(spec, {"name": "X"})


def test_missing_lan_mac_source_raises():
    # GetInfo yields no NewLANMACAddress -> the source cannot resolve.
    with pytest.raises(RuntimeError, match="LAN MAC"):
        _transport(FakeClient(response="<Other/>")).execute(_rename_router_spec(), {"name": "X"})


def test_no_sourced_map_does_no_router_read():
    client = FakeClient(response=_envelope("AddPortMapping", ""))
    _transport(client).execute(_raw(params={"NewEnabled": "1"}), {})
    assert all(action != "GetInfo" for _, action, _, _ in client.requests)


# --- device-keyed sources: rename_device reads the device's current icon/type by MAC ---

_DEVS = (
    "<NewAttachDevice><Device><IP>192.168.1.24</IP><Name>media-player</Name>"
    "<MAC>02:00:00:AA:BB:01</MAC><DeviceType>23</DeviceType>"
    "<DeviceTypeV2>5</DeviceTypeV2></Device></NewAttachDevice>"
)


class AttachClient(FakeClient):
    def _make_request(self, service, action, params=None, check=True):
        self.calls.append("_make_request")
        self.requests.append((service, action, params, check))
        if action == "GetAttachDevice2":
            return True, FakeResp(_DEVS)
        return True, FakeResp(_envelope(action, "<ok>1</ok>"))


def _rename_device_spec():
    return CapabilitySpec(
        id="rename_device", kind=Kind.WRITE, mechanism=Mechanism.SOAP_RAW,
        tier=Tier.LIVE_CONFIRMED, service="DeviceInfo:1", action="SetDeviceNameIconByMAC",
        sourced={"dev_mac": "mac_colon", "dev_icon": "device_icon", "dev_type_v2": "device_type_v2"},
        params={"NewDeviceNameIconMAC": "<dev_mac>", "NewDeviceCustomName": "<name>",
                "NewDeviceIconChoice": "<dev_icon>", "DeviceTypeV2": "<dev_type_v2>"},
    )


def test_rename_device_sources_mac_icon_and_type():
    client = AttachClient()
    _transport(client).execute(_rename_device_spec(), {"mac": "02-00-00-aa-bb-01", "name": "Den TV"})
    write = next(r for r in client.requests if r[1] == "SetDeviceNameIconByMAC")
    assert write[2] == {
        "NewDeviceNameIconMAC": "02:00:00:AA:BB:01", "NewDeviceCustomName": "Den TV",
        "NewDeviceIconChoice": "23", "DeviceTypeV2": "5",
    }
    # the device table is read once, not once per sourced field
    assert sum(1 for _, a, _, _ in client.requests if a == "GetAttachDevice2") == 1


def test_rename_device_unknown_mac_raises():
    with pytest.raises(RuntimeError, match="no attached device"):
        _transport(AttachClient()).execute(_rename_device_spec(), {"mac": "00:11:22:33:44:55", "name": "x"})


def test_mac_colon_source_requires_mac():
    with pytest.raises(ValueError, match="mac"):
        _transport(AttachClient()).execute(_rename_device_spec(), {"name": "x"})
