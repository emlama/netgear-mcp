"""Secret store that reads the admin password from an environment variable."""

import os

from netgear_mcp.ports.secrets import MissingSecretError, SecretStore


class EnvSecretStore(SecretStore):
    def __init__(self, var: str) -> None:
        self._var = var

    def password(self) -> str:
        try:
            return os.environ[self._var]
        except KeyError:
            raise MissingSecretError(
                f"Environment variable '{self._var}' is not set."
            ) from None
