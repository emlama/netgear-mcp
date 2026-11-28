import pytest

from netgear_mcp.core.engine import CapabilityEngine
from netgear_mcp.core.errors import UnknownCapabilityError, UnverifiedWriteError
from netgear_mcp.core.model import CapabilitySpec, Kind, Mechanism, ModelProfile, Tier


class FakeTransport:
    def __init__(self, result):
        self.result = result
        self.calls = []

    def execute(self, spec, args):
        self.calls.append((spec.id, args))
        return self.result


def _profile(*specs):
    return ModelProfile("X", [], {}, {s.id: s for s in specs})


READ = CapabilitySpec("get_wifi", Kind.READ, Mechanism.SOAP_RAW, Tier.LIVE_CONFIRMED)
REBOOT = CapabilitySpec(
    "reboot", Kind.WRITE, Mechanism.PYNETGEAR_METHOD, Tier.LIVE_CONFIRMED, notes="Reboot the router"
)
FWD = CapabilitySpec("forward_port", Kind.WRITE, Mechanism.SOAP_RAW, Tier.FIRMWARE_MINED)


def test_read_passes_through_and_redacts():
    eng = CapabilityEngine(_profile(READ), FakeTransport({"NewWPAPassphrase": "hunter2", "ssid": "net"}))
    out = eng.execute("get_wifi")
    assert out["NewWPAPassphrase"] == "<redacted>" and out["ssid"] == "net"


def test_read_reveal_secrets():
    eng = CapabilityEngine(_profile(READ), FakeTransport({"NewWPAPassphrase": "hunter2"}))
    assert eng.execute("get_wifi", reveal_secrets=True)["NewWPAPassphrase"] == "hunter2"


def test_write_without_confirm_previews_and_does_not_call_transport():
    t = FakeTransport({})
    out = CapabilityEngine(_profile(REBOOT), t).execute("reboot", confirm=False)
    assert out["applied"] is False and t.calls == []
    assert out["would_do"] == "Reboot the router"
    assert out["note"] == "Call again with confirm=True to apply."


def test_preview_describes_id_and_args_without_notes():
    spec = CapabilitySpec("set_x", Kind.WRITE, Mechanism.SOAP_RAW, Tier.LIVE_CONFIRMED)
    out = CapabilityEngine(_profile(spec), FakeTransport({})).execute("set_x", args={"a": 1})
    assert "set_x" in out["would_do"] and "a" in out["would_do"]


def test_tier0_write_refused_even_with_confirm():
    t = FakeTransport({})
    with pytest.raises(UnverifiedWriteError):
        CapabilityEngine(_profile(FWD), t).execute("forward_port", args={"port": 80}, confirm=True)
    assert t.calls == []


def test_tier1_write_with_confirm_calls_transport():
    t = FakeTransport({"ok": True})
    out = CapabilityEngine(_profile(REBOOT), t).execute("reboot", confirm=True)
    assert out["applied"] is True and out["ok"] is True and len(t.calls) == 1


def test_tier1_write_wraps_non_dict_result():
    t = FakeTransport(True)
    out = CapabilityEngine(_profile(REBOOT), t).execute("reboot", confirm=True)
    assert out["applied"] is True and out["result"] is True


def test_transport_cannot_override_envelope():
    t = FakeTransport({"applied": False, "did": "spoofed"})
    out = CapabilityEngine(_profile(REBOOT), t).execute("reboot", confirm=True)
    assert out["applied"] is True and out["did"] == "Reboot the router"


def test_secret_args_not_leaked_in_preview_or_result():
    spec = CapabilitySpec("set_x", Kind.WRITE, Mechanism.SOAP_RAW, Tier.LIVE_CONFIRMED)
    eng = CapabilityEngine(_profile(spec), FakeTransport({"ok": True}))
    args = {"password": "hunter2", "ssid": "net"}
    preview = eng.execute("set_x", args=args)
    done = eng.execute("set_x", args=args, confirm=True)
    assert "hunter2" not in preview["would_do"] and "hunter2" not in done["did"]
    revealed = eng.execute("set_x", args=args, reveal_secrets=True)
    assert "hunter2" in revealed["would_do"]


def test_tier0_write_refused_without_confirm_too():
    t = FakeTransport({})
    with pytest.raises(UnverifiedWriteError):
        CapabilityEngine(_profile(FWD), t).execute("forward_port")
    assert t.calls == []


def test_write_result_is_redacted():
    t = FakeTransport({"NewPassword": "s3cret"})
    out = CapabilityEngine(_profile(REBOOT), t).execute("reboot", confirm=True)
    assert out["NewPassword"] == "<redacted>"


def test_unknown_capability_raises():
    with pytest.raises(UnknownCapabilityError):
        CapabilityEngine(_profile(READ), FakeTransport({})).execute("nope")
