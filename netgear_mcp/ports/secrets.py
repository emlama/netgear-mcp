"""Port: where the router admin password comes from."""

from typing import Protocol


class MissingSecretError(Exception):
    """The configured secret source has no value. The message never includes a secret."""


class SecretStore(Protocol):
    def password(self) -> str: ...
