from pathlib import Path

import pytest

from netgear_mcp.adapters.webui_transport import WebUiTransport
from netgear_mcp.core.model import CapabilitySpec, Kind, Mechanism, Tier

PAGES = Path(__file__).parent.parent / "fixtures" / "pages"


class FakeSecrets:
    def password(self) -> str:
        return "pw"


class FakeResp:
    def __init__(self, status_code, url, content=b""):
        self.status_code = status_code
        self.url = url
        self.content = content


class FakeSession:
    def __init__(self, fixture, redirect=False, unauthorized_first=0):
        self.html = (PAGES / fixture).read_bytes()
        self.redirect = redirect
        self.unauthorized_first = unauthorized_first
        self.auth = None
        self.gets = []
        self.posts = []

    def get(self, url, timeout=None):
        self.gets.append(url)
        if self.redirect:
            return FakeResp(200, "http://h/multi_login.htm", self.html)
        if len(self.gets) <= self.unauthorized_first:
            return FakeResp(401, url)
        return FakeResp(200, url, self.html)

    def post(self, url, data=None, timeout=None):
        self.posts.append((url, data))
        return FakeResp(200, url)


def _spec(kind=Kind.READ):
    return CapabilitySpec(
        id="wifi",
        kind=kind,
        mechanism=Mechanism.WEB_UI,
        tier=Tier.LIVE_CONFIRMED,
        page="WLG_wireless2.htm",
    )


def _transport(session):
    return WebUiTransport("h", FakeSecrets(), session_factory=lambda: session)


def test_read_page_extracts_fields_and_rows():
    session = FakeSession("wifi.htm")
    out = _transport(session).execute(_spec(), {})
    assert session.auth == ("admin", "pw")
    assert session.gets == ["http://h/WLG_wireless2.htm"]
    assert out["page"] == "WLG_wireless2.htm"
    assert out["submits_to"] == ["WLG_wireless2.htm?id=<session>"]
    assert out["fields"] == {
        "ssid": "HomeNet",
        "passphrase": "hunter2hunter2",
        "enable_wifi": "1",
        "hide_ssid": "",
        "channel": "6",
    }
    assert out["rows"] == {
        "deviceArray0": "192.168.1.10;laptop;AA:BB:CC:DD:EE:01",
        "deviceArray1": "192.168.1.11;phone;AA:BB:CC:DD:EE:02",
    }


def test_read_retries_after_401():
    session = FakeSession("wifi.htm", unauthorized_first=1)
    out = _transport(session).execute(_spec(), {})
    assert len(session.gets) == 2
    assert out["fields"]["ssid"] == "HomeNet"


def test_multi_login_redirect_raises_clear_error():
    session = FakeSession("multi_login.htm", redirect=True)
    with pytest.raises(RuntimeError, match="admin session"):
        _transport(session).execute(_spec(), {})
    assert len(session.gets) == 3


def test_repeated_401_raises_clear_error():
    session = FakeSession("wifi.htm", unauthorized_first=99)
    with pytest.raises(RuntimeError, match="admin session"):
        _transport(session).execute(_spec(), {})


def test_write_posts_merged_fields_to_cgi_action():
    session = FakeSession("wifi.htm")
    _transport(session).execute(_spec(Kind.WRITE), {"ssid": "NewNet", "channel": "11"})
    ((url, data),) = session.posts
    assert url == "http://h/WLG_wireless2.htm?id=ABC123def456"
    assert data["ssid"] == "NewNet"
    assert data["channel"] == "11"
    assert data["passphrase"] == "hunter2hunter2"


def test_write_omits_unchecked_checkbox_unless_set():
    session = FakeSession("wifi.htm")
    _transport(session).execute(_spec(Kind.WRITE), {"ssid": "NewNet"})
    assert "hide_ssid" not in session.posts[0][1]
    assert session.posts[0][1]["enable_wifi"] == "1"
    session = FakeSession("wifi.htm")
    _transport(session).execute(_spec(Kind.WRITE), {"hide_ssid": "1"})
    assert session.posts[0][1]["hide_ssid"] == "1"


def test_write_rejects_unknown_field():
    session = FakeSession("wifi.htm")
    with pytest.raises(ValueError, match="ssidd"):
        _transport(session).execute(_spec(Kind.WRITE), {"ssidd": "x"})
    assert session.posts == []
