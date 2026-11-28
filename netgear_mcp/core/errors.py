"""Errors raised by the capability engine."""


class CapabilityError(Exception):
    """Base class for capability-engine failures."""


class UnknownCapabilityError(CapabilityError):
    """The requested capability id is not in the model profile."""


class UnverifiedWriteError(CapabilityError):
    """A write that is not live-confirmed was attempted."""
