from pathlib import Path

from netgear_mcp.core.model import Kind
from netgear_mcp.diagnose import diagnose, scrub, shape

PROFILES = Path(__file__).resolve().parents[1] / "netgear_mcp" / "profiles"

SECRET_VALUES = ["MyHomeWifi", "hunter2", "SN12345678", "02:00:00:AA:BB:01", "192.168.1.24", "Den TV"]


class FakeTransport:
    """Returns realistic-looking private data so the test can prove none of it leaks."""

    def __init__(self, fail: set[str] = frozenset()):
        self.calls = []
        self.fail = fail

    def execute(self, spec, args):
        self.calls.append(spec)
        if spec.id in self.fail:
            raise ConnectionError("timeout talking to 192.168.1.1 for 02:00:00:AA:BB:01")
        if spec.id == "info":
            return {"ModelName": "RAX99", "Firmwareversion": "V1.0.2.3", "SerialNumber": "SN12345678",
                    "DeviceName": "Den TV"}
        if spec.id == "list_devices":
            return [{"ip": "192.168.1.24", "mac": "02:00:00:AA:BB:01", "name": "Den TV"}]
        return {"NewSSID": "MyHomeWifi", "NewKeyPassphrase": "hunter2"}


def run(model, transport):
    return diagnose(PROFILES, model, lambda _m: transport, "0.1.0")


def test_diagnose_runs_only_reads_and_never_writes():
    t = FakeTransport()
    run("mr80", t)
    assert t.calls and all(spec.kind is Kind.READ for spec in t.calls)


def test_report_contains_no_router_values_except_model_and_firmware():
    report = run("mr80", FakeTransport())
    for value in SECRET_VALUES:
        assert value not in report
    assert "RAX99" in report and "V1.0.2.3" in report
    assert "1 item(s)" in report  # list_devices summarized as a count


def test_errors_are_scrubbed_and_reported_as_fail():
    report = run("mr80", FakeTransport(fail={"wan_info"}))
    assert "| `wan_info` | FAIL | ConnectionError: timeout talking to <ip> for <mac> |" in report
    assert "192.168.1.1" not in report


def test_unknown_or_unset_model_falls_back_to_base_reads():
    for model in ("rax99", None):
        t = FakeTransport()
        report = run(model, t)
        assert "generic base reads" in report
        assert {s.id for s in t.calls} >= {"info", "list_devices"}
    assert "Matching profile in catalog: no" in report


def test_all_reads_failing_prints_login_hint():
    from netgear_mcp.core.model import Kind as K
    from netgear_mcp.adapters.file_catalog import FileModelCatalog

    reads = {cid for cid, s in FileModelCatalog(PROFILES).load("mr80").capabilities.items() if s.kind is K.READ}
    report = run("mr80", FakeTransport(fail=reads))
    assert "Every read failed" in report


def test_scrub_and_shape_helpers():
    assert scrub("host 10.0.0.1 mac 020000AABB01") == "host <ip> mac <mac>"
    assert shape(None) == "no data (None)"
    assert shape({"result": [1, 2]}) == "2 item(s)"
    assert shape({"b": 1, "a": 2}) == "fields: a, b"
