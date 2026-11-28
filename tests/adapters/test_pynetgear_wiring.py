"""Wiring for the grandfathered pynetgear writes: param maps + arg transforms.

resolve_pynetgear_args maps caller-facing argument names (mac, allow, enable)
onto each pynetgear method's exact kwargs, normalizing a MAC and mapping an
allow/block boolean, and refusing to silently drop a required write argument.
"""

import pytest

from netgear_mcp.adapters.soap_transport import SoapTransport, resolve_pynetgear_args
from netgear_mcp.core.model import CapabilitySpec, Kind, Mechanism, Tier


def test_mac_colon_transform_normalizes():
    out = resolve_pynetgear_args({"mac_addr": "<mac|mac_colon>"}, {"mac": "020000aabb01"})
    assert out == {"mac_addr": "02:00:00:AA:BB:01"}


def test_allow_block_transform_maps_boolean():
    assert resolve_pynetgear_args({"device_status": "<allow|allow_block>"}, {"allow": True}) == {
        "device_status": "Allow"
    }
    assert resolve_pynetgear_args({"device_status": "<allow|allow_block>"}, {"allow": False}) == {
        "device_status": "Block"
    }


def test_allow_block_accepts_boolish_strings():
    assert resolve_pynetgear_args({"d": "<allow|allow_block>"}, {"allow": "false"}) == {"d": "Block"}
    assert resolve_pynetgear_args({"d": "<allow|allow_block>"}, {"allow": "yes"}) == {"d": "Allow"}


def test_allow_block_empty_string_is_block_not_allow():
    # Ambiguous/empty input must fail safe toward Block, never Allow.
    assert resolve_pynetgear_args({"d": "<allow|allow_block>"}, {"allow": ""}) == {"d": "Block"}


def test_allow_block_rejects_nonsense_loudly():
    # A value that is neither truthy nor falsy must crash, not silently pick a side.
    with pytest.raises(ValueError, match="boolean"):
        resolve_pynetgear_args({"d": "<allow|allow_block>"}, {"allow": "maybe"})


def test_malformed_transform_name_raises_not_literal():
    with pytest.raises(ValueError, match="transform"):
        resolve_pynetgear_args({"x": "<a|BadName>"}, {"a": "v"})


def test_plain_placeholder_preserves_type():
    # value-style enable flows through unstringified; pynetgear coerces bool/str itself.
    assert resolve_pynetgear_args({"value": "<enable>"}, {"enable": True}) == {"value": True}
    assert resolve_pynetgear_args({"value": "<enable>"}, {"enable": "False"}) == {"value": "False"}


def test_missing_required_arg_raises_not_drops():
    with pytest.raises(ValueError, match="enable"):
        resolve_pynetgear_args({"value": "<enable>"}, {})
    with pytest.raises(ValueError, match="mac"):
        resolve_pynetgear_args({"mac_addr": "<mac|mac_colon>"}, {"mac": None})


def test_literal_param_passes_through():
    assert resolve_pynetgear_args({"mode": "Block"}, {}) == {"mode": "Block"}


def test_unknown_transform_raises():
    with pytest.raises(ValueError, match="transform"):
        resolve_pynetgear_args({"x": "<a|no_such>"}, {"a": "v"})


def test_empty_params_sends_no_kwargs():
    assert resolve_pynetgear_args({}, {"stray": 1}) == {}


# --- integration: the dispatch path applies the transforms before calling the method ---


class _RecordingClient:
    def __init__(self):
        self.login = True
        self.kw = None

    def login_try_port(self):
        return True

    def allow_block_device(self, **kwargs):
        self.kw = kwargs
        return True


def _transport(client):
    class _S:
        def password(self):
            return "pw"

    return SoapTransport("h", _S(), netgear_factory=lambda **kw: client)


def _spec():
    return CapabilitySpec(
        id="set_device_access",
        kind=Kind.WRITE,
        mechanism=Mechanism.PYNETGEAR_METHOD,
        tier=Tier.LIVE_CONFIRMED,
        pynetgear_method="allow_block_device",
        params={"mac_addr": "<mac|mac_colon>", "device_status": "<allow|allow_block>"},
    )


def test_dispatch_applies_param_map_and_transforms():
    client = _RecordingClient()
    out = _transport(client).execute(_spec(), {"mac": "02-00-00-aa-bb-01", "allow": False})
    assert client.kw == {"mac_addr": "02:00:00:AA:BB:01", "device_status": "Block"}
    assert out == {"ok": True}
