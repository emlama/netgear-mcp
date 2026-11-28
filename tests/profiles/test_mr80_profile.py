from pathlib import Path

from netgear_mcp.adapters.file_catalog import FileModelCatalog
from netgear_mcp.core.model import Kind, Mechanism, Tier

PROFILES = Path(__file__).resolve().parents[2] / "netgear_mcp" / "profiles"


# Grandfathered pynetgear writes, live-confirmed Tier-1 on 2026-11-18.
CONFIRMED_WRITES = {
    "set_device_access",
    "set_access_control",
    "set_guest_wifi_2g",
    "set_guest_wifi_5g",
    "set_parental_controls",
    "set_qos",
    "set_traffic_meter",
    "run_speed_test",
    # Router self-rename, live-confirmed Tier-1 on 2026-11-20 (SetNetgearDeviceName).
    "rename_router",
    # Attached-device rename, cracked + live-confirmed Tier-1 on 2026-11-20 (needed DeviceTypeV2).
    "rename_device",
    # Reboot: Tier-1 on proven-method basis 2026-11-20 (not fired; keeps merged server a superset).
    "reboot",
}
# Only forward_port stays disabled (server_sa add returns 000 but does not persist).
DISABLED_WRITES = {"forward_port"}


def test_mr80_loads_with_base_reads_and_mined_writes():
    prof = FileModelCatalog(PROFILES).load("mr80")
    assert prof.capabilities["list_devices"].kind is Kind.READ  # from base
    fp = prof.capabilities["forward_port"]
    assert fp.mechanism is Mechanism.SOAP_RAW
    assert fp.tier is Tier.FIRMWARE_MINED  # add-persist still unsolved
    # firmware-real arg set (no UPnP-IGD NewRemoteHost/NewEnabled/NewLeaseDuration)
    assert fp.params["NewExternalPort"] == "<external_port>"
    assert "NewRemoteHost" not in fp.params and "NewEnabled" not in fp.params


def test_confirmed_writes_are_tier1_and_enabled():
    prof = FileModelCatalog(PROFILES).load("mr80")
    enabled = prof.enabled_capabilities()
    for cid in CONFIRMED_WRITES:
        spec = prof.capabilities[cid]
        assert spec.kind is Kind.WRITE
        assert spec.tier is Tier.LIVE_CONFIRMED, cid
        assert cid in enabled, cid
    # set_device_access carries the MAC-normalizing + allow/block param map.
    sda = prof.capabilities["set_device_access"]
    assert sda.params == {"mac_addr": "<mac|mac_colon>", "device_status": "<allow|allow_block>"}
    # rename_router auto-sources the router's own LAN MAC; caller passes only name.
    rr = prof.capabilities["rename_router"]
    assert rr.mechanism is Mechanism.SOAP_RAW
    assert rr.action == "SetNetgearDeviceName"
    assert rr.sourced == {"mac": "router_lan_mac"}
    assert rr.params == {"MAC": "<mac>", "Name": "<name>"}
    # rename_device (attached device): caller passes mac+name; icon/type_v2 sourced from the device.
    rd = prof.capabilities["rename_device"]
    assert rd.action == "SetDeviceNameIconByMAC"
    assert rd.sourced == {"dev_mac": "mac_colon", "dev_icon": "device_icon",
                          "dev_type_v2": "device_type_v2"}
    assert rd.params == {
        "NewDeviceNameIconMAC": "<dev_mac>", "NewDeviceCustomName": "<name>",
        "NewDeviceIconChoice": "<dev_icon>", "DeviceTypeV2": "<dev_type_v2>",
    }


def test_unconfirmed_writes_stay_tier0_and_disabled():
    prof = FileModelCatalog(PROFILES).load("mr80")
    enabled = prof.enabled_capabilities()
    for cid in DISABLED_WRITES:
        assert prof.capabilities[cid].tier is Tier.FIRMWARE_MINED, cid
        assert cid not in enabled, cid
