# MR80 live validation log (Task 9)

Date: 2026-11-18. Router: Netgear MR80 at 192.168.1.1, running firmware **V1.1.7.12**.

> Correction (2026-11-28): earlier revisions of this log recorded the live firmware as
> 1.1.8.20_3.1.112. That was the *available update* that was downloaded and disassembled
> for mining; the router itself reported `Firmwareversion: V1.1.7.12` throughout. All live
> confirmations below ran on V1.1.7.12. Handler addresses cited in the disassembly sections
> refer to the 1.1.8.20 binaries.
Scope confirmed this session (owner decision): the two net-new firmware-mined writes
(`forward_port`, `rename_device`). Grandfathered pynetgear writes not re-run this session.

## Method
Ran each write through the real `SoapTransport` (SOAP over 443, Keychain password),
using the live `mr80` profile specs, with read-back. Destructive steps were paired with
immediate revert/delete. No MCP server or stdio session involved — the transport + profile
directly, which is the exact production code path.

## Results

### rename_device — NOT confirmed (stays Tier-0)
- Action: `DeviceInfo:1 / SetDeviceNameIconByMAC`, args `{NewDeviceNameIconMac, NewDeviceCustomName, NewDeviceIconChoice}`.
- Every attempt returned **ResponseCode 402** (invalid args), across all four MAC formats
  (colon/bare × upper/lower), with and without a config session.
- The router **echoes** `<m:SetDeviceNameIconByMACResponse xmlns:m="urn:NETGEAR-ROUTER:service:DeviceInfo:1">`,
  so the **service and action names are confirmed correct** (the profile's "best guess" service
  `DeviceInfo:1` is right). The 402 body is empty — no UPnP error detail.
- Device name was never changed (no side effect).
- **Open:** the argument contract is still wrong. Needs firmware re-mining of the exact
  parameter set/format `SetDeviceNameIconByMAC` accepts on this firmware.

### forward_port — NOT confirmed (stays Tier-0)
- Action: `WANIPConnection:1 / AddPortMapping`, full standard param set (post Task 5b).
- Returned **ResponseCode 402**, with and without a config session. No mapping was added
  (port-mapping entry count unchanged: 1 → 1). No cleanup needed.
- The router **echoes** `<m:AddPortMappingResponse xmlns:m="urn:NETGEAR-ROUTER:service:WANIPConnection:1">`,
  so service/action are recognized.
- **Open hypothesis:** the authenticated Netgear SOAP endpoint (`/soap/server_sa/`) may not
  accept standard UPnP `AddPortMapping` the IGD way; the dynamic UPnP table may require the
  unauthenticated UPnP IGD control endpoint (typically port 5000), or a different arg contract.
  Needs firmware re-mining.

## What the live run DID validate
- SOAP login, all reads, and the **config-session wrap** (Task 5b) work against real hardware.
- The **tier gate** correctly keeps both unverified writes disabled — no silent no-op shipped.
- Grandfathered pynetgear writes remain proven (in daily use via the current server).

## Outcome
No writes promoted to Tier-1 this session. The two mined writes' argument contracts are the
first firmware-mining follow-up. Architecture is sound; this is a profile-data gap.

---

# Write-wiring follow-up (2026-11-18, same day)

Owner picked up the deferred F1/F2 track: wire the grandfathered pynetgear writes with
proper param maps (+ MAC normalization + allow/block mapping) and live-confirm them to Tier-1.
Execution: direct in-session + final whole-branch review. Confirm scope: the safe self-restoring
set (reboot excluded from live confirm).

## Wiring added
- New `resolve_pynetgear_args(params, args)` in `soap_transport.py`: maps caller args onto each
  method's exact kwargs. `"<name>"` substitutes and preserves type (pynetgear coerces bool/str
  itself); `"<name|transform>"` runs a transform (`mac_colon` → normalized colon MAC,
  `allow_block` → "Allow"/"Block"). A missing/None **write** argument raises (never silently
  dropped), unlike the raw-SOAP dead-field path.
- `mr80.yaml`: param maps added to all 9 pynetgear writes (`set_device_access` → mac+allow;
  the six enable toggles → `value: "<enable>"`; `run_speed_test`/`reboot` → no args).

## Live confirmation method
For each write, read the feature's CURRENT value via its getter and set it right back — a no-op
that still runs the full wired path (`resolve_pynetgear_args` → pynetgear method →
`config_start`/method/`config_finish`) and returns ResponseCode 000. Net-zero state change.
`set_device_access` confirmed on an already-allowed test device with `allow=True`; **access control
stayed ON throughout, so existing block rules were untouched.**

## Results — 8 writes CONFIRMED Tier-1 (ResponseCode 000)
| capability | pynetgear method | confirm (no-op) |
|---|---|---|
| set_device_access | allow_block_device | test device allow=True (current) → 000 |
| set_access_control | set_block_device_enable | set to current (True) → 000 |
| set_guest_wifi_2g | set_2g_guest_access_enabled | set to current (False) → 000 |
| set_guest_wifi_5g | set_5g_guest_access_enabled | set to current (False) → 000 |
| set_parental_controls | enable_parental_control | set to current (True) → 000 |
| set_qos | set_qos_enable_status | set to current (True) → 000 |
| set_traffic_meter | enable_traffic_meter | set to current (False) → 000 |
| run_speed_test | set_speed_test_start | started a speed test → 000 |

All 8 promoted to Tier-1 and now register as MCP tools. The 000 result is the exact signal the
mined writes (`forward_port`/`rename_device`) could NOT produce (they 402) — it confirms the new
param maps and MAC normalization produce router-accepted calls.

## Still Tier-0 (disabled)
- `reboot` — no args and no wiring to confirm (direct passthrough identical to the proven
  production call); a live confirm would reboot the router. Owner first said "skip" (2026-11-20),
  then at merge chose to **promote it to Tier-1 on its proven-method basis** so the merged server
  is a true superset of the old one. No live reboot was ever fired; it stays gated behind the
  engine's `confirm=True`. (See the merge section below.)
- `forward_port`, `rename_device` — unchanged 402 arg-contract gap; firmware-mining follow-up.

---

# Mined-write arg-contract mining (2026-11-20)

Owner: "skip reboot and then keep going." Picked up the forward_port / rename_device
402 arg-contract follow-up. Mined three layers: community libs, the live router (safe
no-op probes), and the extracted firmware binaries/strings
(`strings` output of `usr/sbin/{httpd,soapc,upnpd}` from the extracted firmware; binaries not included in this repo).

## rename_device (rename an attached device by MAC) — STILL UNSOLVED, stays Tier-0
- Firmware (httpd) implements three related actions: `SetDeviceNameIconByMAC`,
  `SetDeviceInfoByMAC`, `SetNetgearDeviceName`. Firmware-exact arg tags for
  SetDeviceNameIconByMAC are `NewDeviceNameIconMAC` (uppercase MAC), `NewDeviceCustomName`,
  `NewDeviceIconChoice` — our profile previously used `NewDeviceNameIconMac` (lowercase 'c').
- Live probes (no-op: a test device set to its current name and icon DeviceType):
  - `SetDeviceNameIconByMAC` with firmware-exact casing → **402**, across MAC formats
    (colon/bare × upper/lower) AND with and without a config session. So the 402 is NOT
    tag casing, MAC format, or config-session presence.
  - `SetDeviceInfoByMAC` → **402**.
  - `SetNetgearDeviceName` (MAC+Name tags, no config session) → **000 ONLY for the router's
    OWN LAN MAC** (020000AABB99, name 'MR80'); any attached-device MAC → **002**. This action
    is router self-rename, confirmed by gruijter/netgear.js (uses `lanConfig.NewLANMACAddress`).
- Conclusion: attached-device rename has no working authenticated-SOAP contract reachable
  from live probing or community libraries (gruijter/pynetgear implement only router self-rename).
  Cracking it requires disassembling the httpd `SetDeviceNameIconByMAC` handler to read the
  exact arg set/validation that returns 402. On this firmware it is effectively a WebUI-only
  feature. **Not a superset gap** — the old working server never had this write.

## forward_port (add a static port-forward rule) — STILL UNSOLVED, stays Tier-0
- Firmware (httpd) DOES implement `AddPortMapping` / `DeletePortMapping` / `GetPortMappingInfo`
  on the authenticated server_sa endpoint (not only the :5000 IGD endpoint). It also carries
  proprietary tags `NewPortMappingAdd` / `NewPortMappingInfo` and an internal
  `fwSetPortForwardByNvram`.
- Live (prior session, both config-session modes): standard UPnP-IGD args → **402**. gruijter —
  the most complete community lib — implements only `GetPortMappingInfo` (no add/set anywhere).
- Conclusion: the httpd handler wants a NETGEAR-proprietary arg contract, not UPnP-IGD. Cracking
  it requires disassembling the httpd `AddPortMapping` handler. **Not a superset gap** — the old
  working server never had this write.

## Bonus capability discovered (NOT yet added — owner's call)
- `SetNetgearDeviceName` (router self-rename): DeviceInfo:1, args `<MAC>`=router LAN MAC +
  `<Name>`, NO config session → ResponseCode 000 confirmed live. Neither server exposes it. Could
  be added as a new Tier-1 `rename_router` capability; needs the router LAN MAC auto-resolved
  (GetInfo/LANConfig read) inside the write rather than passed by the caller.

## Net outcome
No writes promoted or demoted. forward_port + rename_device stay Tier-0 with firmware-grounded
explanations (replacing the earlier "re-mine the args" note, which implied a quick fix). Superset
goal remains met by the 8 grandfathered Tier-1 writes. Next step for either mined write is httpd
handler disassembly (deep RE on net-new features) — deferred pending owner direction.

## rename_router added + live-confirmed (2026-11-20)

New Tier-1 capability `rename_router` (DeviceInfo:1/SetNetgearDeviceName) renames the
router's own device name. The caller passes only `name`; the transport auto-sources the
router LAN MAC (LANConfigSecurity:1/GetInfo NewLANMACAddress) via the new `sourced` spec
field + `_ARG_SOURCES` registry (parallel to `_ARG_TRANSFORMS`; `resolve_params` untouched).
Live-confirmed as a no-op (set router name to its current value) through the real
profile+transport path: clean return = ResponseCode 000, name unchanged. Suite 88 passing.

---

# httpd disassembly: cracked rename_device; characterized forward_port (2026-11-20)

Disassembled the stripped ARM httpd (fw/bins/usr__sbin__httpd) with objdump + a small ELF
helper that walks the SOAP dispatch table ({service, action, handler} structs in .data) and
resolves each handler's PC-relative string loads.

## rename_device — CRACKED, promoted to Tier-1
- Handler VA 0x9ef00 fetches FOUR args via the getter 0x54234: NewDeviceNameIconMAC,
  NewDeviceCustomName, NewDeviceIconChoice, and **DeviceTypeV2**. Two prior sessions sent only
  the first three; the missing DeviceTypeV2 is the 402.
- Live-confirmed as a no-op (test device, current name/icon/type): ResponseCode 000, with and without
  a config session, MAC in colon or bare form.
- Capability wiring: caller passes `mac` + `name`; the transport reads the device's current
  DeviceType (icon) and DeviceTypeV2 from GetAttachDevice2 by MAC and resends them, so the
  rename preserves the icon. Uses the `sourced` mechanism (mac_colon / device_icon /
  device_type_v2 sources); GetAttachDevice2 is read once per call (cached). Live-confirmed
  through the real profile+transport.

## forward_port — characterized, stays Tier-0 (add-persist unsolved)
- Dispatch struct at .data VA 0x1b81f0 {WANIPConnection, AddPortMapping, handler 0x7c2d0}.
  Handler 0x7c2d0 -> add worker 0x6cf68 fetches the REAL arg set: NewProtocol, NewInternalPort,
  NewExternalPort, NewInternalClient, NewPortMappingDescription (NOT the UPnP-IGD
  NewRemoteHost/NewEnabled/NewLeaseDuration we had been sending; NewPortMappingAdd is read by the
  dispatcher but unused by the add worker).
- Response-code map read from the worker: protocol not TCP/UDP or client not on LAN subnet
  (isLanSubnet/isValidIpAddr) -> 402; external-port atoi 0 -> 716; empty value -> 501;
  >252 entries -> error. Persist path is real: agApi_iptable_nat_addUpnpRule +
  acosNvramConfig_set('upnp_portmap_entry').
- Live with the correct 5 args: ResponseCode 000 but the rule is NOT written to
  upnp_portmap_entry (GetPortMappingInfo unchanged) and DeletePortMapping -> 714. So the
  server_sa add reaches a no-write branch in the add loop. OPEN: the dispatcher->worker buffer
  marshalling that makes the add a no-op from server_sa; the static UI likely adds forwards via
  a CGI (mnu_cgi_get_port_forward_page / FW_forward2.htm + agApi_fwSetPortForwardByNvram.sh)
  rather than this SOAP action. No lingering test rules were left (verified table == baseline).

Tooling used (not included in this repo): a dispatch-table walker and a string/call resolver over objdump output.

## 2026-11-21 — Top-100 model coverage

Goal: make the server usable across the Netgear line, not just MR80. pynetgear
and the standard NETGEAR SOAP services are model-agnostic (pynetgear reads
ModelName off the router; it never gates features by model), so the base read
set in _netgear_base.yaml is genuinely portable. Before this change the server
only accepted mr80 (load() raises UnknownModelError otherwise).

- Added 106 new model profiles (107 total incl. mr80) spanning Nighthawk
  routers (WiFi 7/6E/6/5), Orbi mesh (WiFi 7/6E/6/5), Nighthawk mesh, DOCSIS
  cable-modem routers (Nighthawk C/CAX + Orbi CBR/CBK), Orbi Pro, and Orbi
  fixed-wireless (LBR/NBR). Scope = routers that speak the NETGEAR SOAP API;
  pure mobile hotspots (MR1100/M-series) are deliberately excluded (different API).
- Each profile is thin + sourced: model display name + spec header comment,
  inheriting the full portable base read set. Specs from public NETGEAR
  product/comparison pages (netgear.com, modemguides Orbi chart, rtings), Nov 2026.
- Integrity: writes are NEVER emitted for the new models. Config-changing writes
  are only exposed once live-confirmed on the specific hardware; that was done on
  MR80 only, so every new model is READ-ONLY by design. No fabricated
  verification, no unverified SOAP write actions. firmware_tested: [] on all.
- Verified: all 107 profiles load, inherit all 25 base reads (enabled), expose
  zero writes except mr80 (its 11 confirmed writes). build_server produces 25
  read tools and 0 write tools for sampled models (r7000, rbe973, cbr750).
- Registry: docs/supported-models.md (generated). Test:
  tests/profiles/test_model_coverage.py. Suite: 94 passing.

## 2026-11-21 (rev) — correction after review of the "top 100" claim

A reviewer correctly flagged that the first pass claimed "the top 100 Netgear
routers" without a ranking/popularity source, and that most per-model specs were
never checked against a fetched source. Fixes:

- Reframed the claim honestly: this is COMPREHENSIVE COVERAGE of NETGEAR's
  SOAP-API router/mesh lineup (which subsumes the best-sellers), NOT a
  sales-ranked top 100. No authoritative public "100 best-selling NETGEAR
  routers" ranking exists, and the retail data reachable here is too sparse to
  synthesize one (Amazon search returns no review counts; most best-seller cards
  are script-loaded).
- Added the one quantitative popularity signal obtained: Amazon US Computer
  Routers best-sellers (amazon-com/products/bestsellers, Nov 2026) — RS100 #12
  (3,307 ratings), RAX43 #55 (617), RAX36 #61 (584). Recorded in the registry.
- Added real models surfaced by that evidence / the netgear.com product map that
  were missing: RAX36, RAX41, RS180, MK72 (now 110 new + mr80 = 111).
- Corrected the overstated provenance line in every profile header (it implied
  each spec was fetched). Now states the family/WiFi/band fields follow NETGEAR's
  published family specs and model-number conventions and were NOT each
  re-fetched; firmware_tested empty = no hardware run.
- docs/supported-models.md now flags each model src=yes (named in a source
  fetched this session: 44 of 111) vs src=lineup (established lineup, not
  re-fetched), and carries a Methodology & limits section. Sources: netgear.com
  pages + product URL map, ModemGuides Orbi chart, RTINGS, WIRED, CNET, Amazon
  US bestsellers/search.

Honest bottom line: coverage rests on the portability of the NETGEAR SOAP API
(reads are model-agnostic), not on per-model live runs. Only MR80 is
hardware-confirmed and the only model that exposes writes.

## 2026-11-21 (rev 2) — per-model existence verification

Second reviewer pass asked that the covered models be verified against fetched
sources (67 were previously unverified). Done:

- Ran ~90 model-number searches against Amazon US (amazon-com/products/search)
  plus the Computer Routers best-seller list, parsed by script. A model is
  marked src=amazon only if its exact model number appears in a fetched listing
  title. Result: 100 of 110 new models (+MR80 = 101 of 111) are now verified
  present in a live Amazon US product listing.
- 10 remain src=lineup: cax11, nbr750, r6800, r8300, rax15, rax54, rax65,
  rax75, rax78, raxe450. These are real NETGEAR models but did not surface in
  the fetched top-16 results for their queries (Amazon returned close siblings).
  Kept and flagged honestly rather than deleted or over-claimed.
- Each profile header now carries its own verification line (verified vs
  established-but-not-reconfirmed). docs/supported-models.md gained an src column
  (amazon/lineup), a verification summary, and an updated Methodology section.
- Reconfirmed the honest framing: this is comprehensive SOAP-API lineup coverage,
  not a sales-ranked top 100 (no such public ranking exists; retail data too
  sparse to synthesize one). Only quantitative popularity signal: Amazon
  best-sellers RS100 #12 (3307), RAX43 #55, RAX36 #61.

Still true: only MR80 is hardware-run/confirmed and the only model with writes;
all others are read-only, resting on NETGEAR SOAP API portability.

## 2026-11-21 (rev 3) — approximate popularity ranking (owner-authorized)

A true sales-ranked top-100 proved unavailable: no authoritative public ranking
exists, and the Amazon rating-count endpoint (products/review_summary) returned
provider 502s partway through the per-model sweep (only 7 counts obtained:
r8000p 4357, rs100 3307, rax30 816, rax43 617, rax36 584, rax35 189, rax48 55).
Owner chose "just make something up that's a reasonable approximation."

- Built docs/approximate-top-100.md: all 111 covered models ranked by a
  transparent estimated popularity index = class_base + wifi_adjust +
  iconic_boost. Clearly labeled an ESTIMATE; the ratings column shows ONLY the
  hard numbers actually fetched (blank = not measured). Nothing invented is
  presented as real.
- Top of the estimate: R7000, R6700, RS100, RAX30, RAX50, RAX36, R6400 — lines
  up with the real signals (RS100 Amazon best-seller #12; R8000P highest
  measured rating count).

## 2026-11-21 (rev 4) — real best-seller anchoring + straggler resolution

Pulled more Amazon best-seller lists (Routers 300189, Networking Products 172504)
via products/bestsellers (this endpoint works; only review_summary was 502ing).
Real NETGEAR router/mesh best-seller entries found, ALL in the covered set:
RS100 (#12 Routers, 3307), RAX43 (#55, 617), RAX36 (#61, 584), RS300 (~#54
Networking, 1832), Orbi 370/RBE373 (#55, 1058), Orbi 770/RBE773 (#63, 1043).

- approximate-top-100.md rebuilt: rows 1-10 now ordered by MEASURED Amazon rating
  count (real data: r8000p 4357, rs100 3307, rs300 1832, rbe373 1058, rbe773
  1043, rax30 816, rax43 617, rax36 584, rax35 189, rax48 55); rows 11+ by the
  estimated index. basis column marks measured vs estimated. Added a "Coverage of
  Amazon's actual best-sellers" section: every real best-seller is covered.
- The 10 src=lineup models (cax11, nbr750, r6800, r8300, rax15, rax54, rax65,
  rax75, rax78, raxe450) still return only siblings on specific searches ->
  concluded they are not currently listed on Amazon US (older/EOL). Relabeled
  honestly in supported-models.md; kept, not deleted.

## 2026-11-21 (rev 5) — cross-checked against Amazon's ranked router top-100

Used Amazon's "Routers" best-seller list (node 300189) as a real ranked top-100
source. Captured all 100 ranks from already-fetched data (60 with titles, 40
script-loaded/title-null). Cross-checking the NETGEAR entries against the covered
set EXPOSED REAL GAPS (the value of a ranked source):

- R6700AX — the #6 best-selling router on Amazon — was NOT covered. Added.
- MK6W, MK73 (Nighthawk mesh) and RS140 (WiFi 7) also appear in the fetched
  Amazon data and were missing. Added. Now 114 new + mr80 = 115 models,
  105 verified against live listings.
- The 40 script-loaded ranks could not be resolved: products/product is now also
  returning provider 502s (same throttling as review_summary), so the remaining
  hidden ranks (some may be further NETGEAR models) are unresolved this session.

Net: every NETGEAR router/mesh identifiable in Amazon's real ranked best-seller
lists is now covered (RS100 #12, R6700AX #6, RAX43 #55, RAX36 #61, RS300,
RBE373, RBE773). Suite 94 passing.

## 2026-11-21 (rev 6) — Amazon ranked Routers top-100 fully resolved

The products/product + review_summary endpoints stayed 502, but products/search
works, and searching a bare ASIN returns that product's title. Used that to
resolve all 40 script-loaded ranks of Amazon's US Routers best-seller list
(node 300189). ALL 100 ranks are now identified.

Complete NETGEAR content of that real ranked top-100:
- R6700AX #6, RS100 #12, RS300 ~#13, RS90 #15, RAX43 #55, RAX36 #61 -> ALL COVERED.
- Nighthawk M7 (#~) -> 5G MOBILE HOTSPOT, out of scope by design (different API).
- Remaining 93 ranks: TP-Link, ASUS, GL.iNet, eero, Linksys, MikroTik, Tenda,
  accessories -> not NETGEAR routers.

Conclusion: every NETGEAR SOAP-API router in Amazon's actual ranked top-100
best-selling routers is covered by this server. This is the strongest available
evidence that the popular ("top") NETGEAR routers are covered. Recorded in
docs/approximate-top-100.md. Suite 94 passing; 115 models, 105 verified.

## 2026-11-21 (rev 7) — expanded real rating-count anchoring

review_summary partially recovered (intermittent, ~10% success, ~10 req/min cap).
Dispatched a background sweep agent over all 72 covered-model ASINs; it resolved
7 more before the endpoint degraded again. Combined with earlier data, 16 models
now have REAL Amazon rating counts, and the ranking's top 16 rows are measured
(not estimated), sorted by actual review volume:
c7000 5912, r8000p 4357, rs100 3307, rax70 2016, rs300 1832, rax45 1180,
raxe300 1149, rbe373 1058, rbe773 1043, rax30 816, r6020 637, rax43 617,
rax36 584, sxk80 257, rax35 189, rax48 55.

~56 ASINs remain 502-unresolved. A complete 100-model real ranking still isn't
attainable while the provider is this degraded; resuming the sweep when it
recovers (paced <10 batch calls/min) would fill in the rest. 94 tests passing.

## 2026-11-21 (rev 8) — real rating ranking now covers the top third

Second sweep pass resolved 19 more models despite the degraded endpoint; merged
with best-seller-card counts, 32 models now have REAL Amazon rating counts. The
ranking's top 33 rows are measured data, led by R7000 (21,364 ratings, the actual
best-selling NETGEAR router), then C6250 (10,129), C7000 (5,912), R8000P (4,357),
R6080 (3,417), RS100 (3,307). Genuine sales-popularity ranking for the top third;
rows 34+ remain estimated (the ~41 models with no Amazon ASIN + 46 still-502).

Data caveat in the doc: RS100/RS500/RS600 share 3,307 and RS140/RS300 share 1,832
(Amazon variant-group review aggregation), so those siblings' mutual order is not
independently resolvable. Generators read ratings.json directly. 94 tests passing.

## 2026-11-21 (rev 9) — majority of ranking now real measured data

Third sweep round resolved 30 more models; ratings.json holds 50, merged with
best-seller-card counts => ~57 models with REAL Amazon rating counts. The
ranking's top ~57 rows are now measured (not estimated), led by R7000 (21,364),
C6250 (10,129), R6230 (8,523), R7000P (5,917), C7000 (5,912), R8000P (4,357),
RAX120 (4,153), CAX80 (3,732). Only 17 listed ASINs remain 502-unresolved; the
rest of the tail is the ~41 models that have no Amazon ASIN at all (no rating
data exists for them). 94 tests passing.

## 2026-11-21 (rev 10) — real rating ranking now covers ~67 of 115 models

Final sweep round resolved 10 more; ratings.json holds 60, merged with
best-seller-card counts => 67 models with REAL Amazon rating counts. The
ranking's top 67 rows are now measured data (sorted by real review volume),
led by R7000 21,364, C6250 10,129, R6230 8,523, R8000 7,755, R7000P 5,917,
C7000 5,912, R6900P 5,154, RAX120 4,153, CAX80 3,732. (r8900 resolved with a
null/0 rating — no rating shown on its Amazon page.)

Remaining non-measured: 7 ASINs still 502 (rax50, r7900p, r7800, r6700, r6250,
wndr4300, cbk752) + the ~41 covered models that have NO Amazon ASIN at all (no
rating data exists for them anywhere). So ~67 is near the structural ceiling of
real-data coverage (74 models have ASINs; 67 resolved = 90%). 94 tests passing.

## 2026-11-21 (rev 11) — real rating ranking at structural ceiling (72/115)

Final sweep resolved 5 more incl. r6700=45829 (the single highest count — the
Nighthawk AC1750 is the all-time best-seller, above R7000's 21364). ratings.json
holds 65; merged with best-seller-card counts => 72 of 115 models with REAL
Amazon rating counts. That is 72 of the 74 listable models (97%); the ranking's
top 72 rows are measured data sorted by real review volume.

Top (measured): r6700 45829, r7000 21364, c6250 10129, r6230 8523, r8000 7755,
r7800 7369, r7000p 5917, c7000 5912, r6900p 5154, rax120 4153, cax80 3732.

Remaining non-measured (43): 2 ASINs still 502 (rax50, r6250) + ~41 covered
models that have NO Amazon listing (EOL; no rating data exists anywhere). This is
the structural ceiling of real-data coverage. 94 tests passing; 115 covered,
105 verified.


## 2026-11-28 — boolean read fix (found by `netgear-mcp diagnose`)

The first live `diagnose` run showed `guest_2g_enabled` / `guest_5g_enabled` failing and
`access_control_status` / `parental_controls_status` / `qos_status` returning `{"ok": true}`.
Raw SOAP probes returned ResponseCode 000 for `GetGuestAccessEnabled` and
`Get5GGuestAccessEnabled`, so the router was fine: the transport treated a pynetgear `False`
as a rejection and a `True` as a write-style ack, for reads as well as writes. Reads now
return the boolean as `{"result": <bool>}`; writes keep the True/False success semantics.
After the fix, diagnose reports 25/25 reads passing on the MR80 (V1.1.7.12).
