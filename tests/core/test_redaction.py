from netgear_mcp.core.redaction import redact


def test_redacts_secret_keys_case_insensitively():
    out = redact({"NewWPAPassphrase": "x", "WiFiPSK": "y", "ssid": "net"}, reveal=False)
    assert out == {"NewWPAPassphrase": "<redacted>", "WiFiPSK": "<redacted>", "ssid": "net"}


def test_recurses_into_nested_dicts_and_lists():
    data = {"a": {"password": "p", "ok": 1}, "items": [{"token": "t", "n": 2}, "plain"]}
    assert redact(data, reveal=False) == {
        "a": {"password": "<redacted>", "ok": 1},
        "items": [{"token": "<redacted>", "n": 2}, "plain"],
    }


def test_reveal_returns_unchanged():
    data = {"password": "p", "n": {"secret": "s"}}
    assert redact(data, reveal=True) == data


def test_does_not_mutate_input():
    data = {"password": "p"}
    redact(data, reveal=False)
    assert data == {"password": "p"}
