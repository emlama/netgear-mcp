import subprocess
from types import SimpleNamespace

import pytest

from netgear_mcp.adapters.env_secrets import EnvSecretStore
from netgear_mcp.adapters.keychain_secrets import KeychainSecretStore
from netgear_mcp.ports.secrets import MissingSecretError


def test_env_store_returns_monkeypatched_var(monkeypatch):
    monkeypatch.setenv("NETGEAR_ADMIN_PASSWORD", "hunter2")
    assert EnvSecretStore("NETGEAR_ADMIN_PASSWORD").password() == "hunter2"


def test_env_store_raises_when_unset(monkeypatch):
    monkeypatch.delenv("NETGEAR_ADMIN_PASSWORD", raising=False)
    with pytest.raises(MissingSecretError):
        EnvSecretStore("NETGEAR_ADMIN_PASSWORD").password()


def test_keychain_store_returns_stripped_stdout(monkeypatch):
    calls = []

    def fake_run(argv, **kwargs):
        calls.append(argv)
        return SimpleNamespace(returncode=0, stdout="hunter2\n", stderr="")

    monkeypatch.setattr(subprocess, "run", fake_run)
    store = KeychainSecretStore(service="netgear-mcp", account="admin")
    assert store.password() == "hunter2"
    assert calls == [
        ["security", "find-generic-password", "-a", "admin", "-s", "netgear-mcp", "-w"]
    ]


def test_keychain_store_raises_with_hint_on_nonzero_exit(monkeypatch):
    def fake_run(argv, **kwargs):
        return SimpleNamespace(returncode=1, stdout="", stderr="not found")

    monkeypatch.setattr(subprocess, "run", fake_run)
    with pytest.raises(MissingSecretError) as exc:
        KeychainSecretStore(service="netgear-mcp", account="admin").password()
    msg = str(exc.value)
    assert "security add-generic-password -a admin -s netgear-mcp -w" in msg


def test_keychain_error_never_contains_secret_value(monkeypatch):
    def fake_run(argv, **kwargs):
        return SimpleNamespace(returncode=1, stdout="hunter2\n", stderr="")

    monkeypatch.setattr(subprocess, "run", fake_run)
    with pytest.raises(MissingSecretError) as exc:
        KeychainSecretStore(service="netgear-mcp", account="admin").password()
    assert "hunter2" not in str(exc.value)


def test_keychain_store_missing_security_binary_raises_missing_secret(monkeypatch):
    def fake_run(argv, **kwargs):
        raise FileNotFoundError("security")

    monkeypatch.setattr(subprocess, "run", fake_run)
    with pytest.raises(MissingSecretError) as exc:
        KeychainSecretStore(service="netgear-mcp", account="admin").password()
    assert "env secret store" in str(exc.value)
