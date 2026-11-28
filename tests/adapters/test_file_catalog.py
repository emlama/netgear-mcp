from pathlib import Path

import pytest

from netgear_mcp.adapters.file_catalog import FileModelCatalog, UnknownModelError
from netgear_mcp.core.model import Kind

FIXTURES = Path(__file__).parent.parent / "fixtures" / "profiles"


def test_model_inherits_base_capabilities():
    prof = FileModelCatalog(FIXTURES).load("demo")
    assert "list_devices" in prof.capabilities  # inherited
    assert prof.capabilities["reboot"].kind is Kind.WRITE  # added


def test_model_capability_overrides_base_same_id():
    prof = FileModelCatalog(FIXTURES).load("demo")
    assert prof.capabilities["get_wifi"].action == "Get5GInfo"  # overridden


def test_transport_defaults_shallow_merge_model_wins():
    prof = FileModelCatalog(FIXTURES).load("demo")
    assert prof.transport_defaults == {"port": 80, "ssl": False}


def test_unknown_model_raises():
    with pytest.raises(UnknownModelError):
        FileModelCatalog(FIXTURES).load("nope")
