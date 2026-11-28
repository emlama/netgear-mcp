"""Secret store backed by the macOS Keychain via the `security` CLI."""

import subprocess

from netgear_mcp.ports.secrets import MissingSecretError, SecretStore


class KeychainSecretStore(SecretStore):
    def __init__(self, service: str, account: str) -> None:
        self._service = service
        self._account = account

    def password(self) -> str:
        # stdout holds the secret; it is only ever returned, never logged or echoed.
        try:
            result = subprocess.run(
                ["security", "find-generic-password", "-a", self._account, "-s", self._service, "-w"],
                capture_output=True,
                text=True,
            )
        except FileNotFoundError:
            raise MissingSecretError(
                "macOS `security` command not found; use the env secret store "
                "(NETGEAR_SECRET_STORE=env) on this platform."
            ) from None
        if result.returncode != 0:
            raise MissingSecretError(
                f"No Keychain entry for service '{self._service}'. Add it with: "
                f"security add-generic-password -a {self._account} -s {self._service} -w"
            )
        return result.stdout.strip()
