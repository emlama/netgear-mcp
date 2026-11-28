from netgear_mcp.core.model import Kind, Mechanism, Tier, CapabilitySpec, ModelProfile


def test_capabilityspec_defaults_empty_params():
    spec = CapabilitySpec(id="get_wifi", kind=Kind.READ, mechanism=Mechanism.SOAP_RAW, tier=Tier.LIVE_CONFIRMED)
    assert spec.params == {} and spec.action is None


def test_enabled_capabilities_includes_tier0_reads_excludes_tier0_writes():
    read0  = CapabilitySpec(id="r", kind=Kind.READ,  mechanism=Mechanism.SOAP_RAW, tier=Tier.FIRMWARE_MINED)
    write0 = CapabilitySpec(id="w0", kind=Kind.WRITE, mechanism=Mechanism.SOAP_RAW, tier=Tier.FIRMWARE_MINED)
    write1 = CapabilitySpec(id="w1", kind=Kind.WRITE, mechanism=Mechanism.SOAP_RAW, tier=Tier.LIVE_CONFIRMED)
    p = ModelProfile(model="X", firmware_tested=[], transport_defaults={}, capabilities={"r": read0, "w0": write0, "w1": write1})
    assert set(p.enabled_capabilities()) == {"r", "w1"}
