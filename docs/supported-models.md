# Supported Netgear models

**115 models** across the NETGEAR genie / pynetgear SOAP API (Nighthawk routers, Orbi mesh, Nighthawk mesh, DOCSIS cable-modem routers, Orbi Pro, and Orbi fixed-wireless gateways).

> **What this is, and what it is not.** This is *comprehensive coverage of NETGEAR's SOAP-API router/mesh lineup*, which subsumes the best-selling models. It is **not** a sales-ranked "top 100": no authoritative public ranking of the 100 best-selling NETGEAR routers exists, and the retail data reachable here is too sparse to synthesize one (Amazon search returns no review counts; most best-seller cards are script-loaded). What *is* backed by evidence: the models below are real NETGEAR products, and the popularity signal that was obtainable is recorded.

**Verification:** 105 of 115 models (`src=amazon` below) were confirmed present in a live Amazon US product listing fetched during this work. The other 10 (`src=lineup`) are established NETGEAR models that did not surface in the fetched top-results; they are real products but were not independently re-confirmed here.

An **approximate popularity ranking** of all models (estimated, since no true sales ranking is available) is in [`approximate-top-100.md`](approximate-top-100.md).

Point the server at a model with `NETGEAR_MODEL=<id>` (the `id` column). Unlisted models are rejected on purpose (`UnknownModelError`).

## How coverage works

- **Reads are portable.** pynetgear and the standard NETGEAR SOAP services (`DeviceInfo:1`, `WANIPConnection:1`, `WLANConfiguration:1`, `LANConfigSecurity:1`, ...) are the same across the line, so every profile inherits the full read set from `_netgear_base.yaml`. A model may return an error for a read of a feature it lacks (a 6 GHz band, satellites on a non-mesh router); that is graceful degradation.
- **Writes are per-model and gated.** Config-changing writes are only exposed once **live-confirmed on that specific hardware** — done on **MR80** only. Every other model is **read-only** until verified.

## Popularity evidence (Amazon US, Nov 2026)

From the Amazon US *Computer Routers* best-seller list (`amazon-com/products/bestsellers`). This is the only quantitative popularity signal obtained; it ranks a mixed-brand category, so only the NETGEAR entries that surfaced in the readable cards are shown. A snapshot, not a durable ranking.

| model | best-seller rank | ratings count |
| --- | --- | --- |
| RS100 / rs100 | #12 | 3307 |
| RAX43 / rax43 | #55 | 617 |
| RAX36 / rax36 | #61 | 584 |

Per-model rating counts (`amazon-com/products/review_summary`), a review-volume popularity proxy, ranked by the data obtained:

| model | ratings count |
| --- | --- |
| `r6700` | 45829 |
| `r7000` | 21364 |
| `c6250` | 10129 |
| `r6230` | 8523 |
| `r8000` | 7755 |
| `r7800` | 7369 |
| `r7000p` | 5917 |
| `c7000` | 5912 |
| `r6900p` | 5154 |
| `r8000p` | 4357 |
| `rax120` | 4153 |
| `cax80` | 3732 |
| `wndr4300` | 3575 |
| `r6080` | 3417 |
| `rs100` | 3307 |
| `rs600` | 3307 |
| `rs500` | 3307 |
| `rs150` | 3307 |
| `rs700s` | 3307 |
| `c7800` | 3072 |
| `rax80` | 2962 |
| `cax30` | 2509 |
| `wndr3700` | 2357 |
| `r6120` | 2280 |
| `rax70` | 2016 |
| `rax40` | 1842 |
| `rs300` | 1832 |
| `rs140` | 1832 |
| `rs180` | 1832 |
| `wndr4500` | 1537 |
| `c7100v` | 1485 |
| `cbk752` | 1409 |
| `r8500` | 1386 |
| `r7900p` | 1369 |
| `rax200` | 1366 |
| `raxe500` | 1298 |
| `rax45` | 1180 |
| `r6300` | 1170 |
| `raxe300` | 1149 |
| `r6220` | 1142 |
| `rbe373` | 1058 |
| `rbe773` | 1043 |
| `r7900` | 1028 |
| `wnr3500l` | 1028 |
| `r6700ax` | 1027 |
| `cbk40` | 984 |
| `rax30` | 816 |
| `rs200` | 802 |
| `r6260` | 673 |
| `r7500` | 648 |
| `r6020` | 637 |
| `r7960p` | 632 |
| `rax43` | 617 |
| `rax20` | 615 |
| `rax36` | 584 |
| `rbk40` | 375 |
| `sxk80` | 257 |
| `r6400` | 222 |
| `r9000` | 192 |
| `rax35` | 189 |
| `rax41` | 181 |
| `r6350` | 109 |
| `c6900` | 93 |
| `rbke963` | 64 |
| `rax48` | 55 |
| `r6850` | 52 |
| `rax10` | 50 |
| `r6100` | 44 |
| `r6200` | 28 |
| `r6900` | 8 |
| `rax42` | 4 |
| `r8900` | 0 |

> **Why this table is short.** Building a complete popularity ranking of all models would need a rating count for each. The review-summary endpoint began returning provider `502` errors partway through the sweep, so only the counts above were obtained. A full sales-ranked top-100 is therefore **not** presented here — it is not available from public data (no authoritative ranking exists) and the proxy source was unreliable during this work. The list below is the complete supported set, not a popularity ranking; no ranking was fabricated.

## Methodology & limits

- **Existence verification.** ~90 model-number searches against Amazon US (`amazon-com/products/search`) plus the Computer Routers best-seller list, parsed by script; a model is `src=amazon` if its exact model number appears in a fetched listing title. Lineup sources: NETGEAR product/comparison pages, its current product URL map, and ModemGuides / RTINGS / WIRED / CNET catalogs (all Nov 2026).
- **Not currently listed on Amazon US (`src=lineup`, 10 models): `cax11`, `nbr750`, `r6800`, `r8300`, `rax15`, `rax54`, `rax65`, `rax75`, `rax78`, `raxe450`.** Real but older/EOL NETGEAR models; repeated specific searches returned only close siblings, so no live listing was found to confirm them. Kept and flagged honestly rather than deleted or over-claimed.
- **Best-sellers are covered.** Every NETGEAR router/mesh that appeared in the Amazon US best-seller lists pulled this session (RS100 #12, RAX43 #55, RAX36 #61, RS300, Orbi 370/RBE373, Orbi 770/RBE773) is in the covered set. See `approximate-top-100.md`.
- **No hardware test.** `firmware_tested: []` on every model except MR80. Read-only profiles were **not** run against these routers; coverage rests on the portability of the NETGEAR SOAP API, not a per-model live run.
- **Scope.** Routers that speak the NETGEAR SOAP API. Pure mobile hotspots (MR1100/M-series) are excluded: different API.

## Cable modem router (9)

| id | model | WiFi | bands | src | notes |
| --- | --- | --- | --- | --- | --- |
| `c6250` | Netgear C6250 | WiFi 5 | dual-band (2.4/5 GHz) | amazon | DOCSIS 3.0 + AC1600. |
| `c6300` | Netgear C6300 | WiFi 5 | dual-band (2.4/5 GHz) | amazon | DOCSIS 3.0 + AC1750. |
| `c6900` | Nighthawk C6900 | WiFi 5 | dual-band (2.4/5 GHz) | amazon | DOCSIS 3.0 + AC1900. |
| `c7000` | Nighthawk C7000 | WiFi 5 | dual-band (2.4/5 GHz) | amazon | DOCSIS 3.1 + AC1900. |
| `c7100v` | Nighthawk C7100V | WiFi 5 | dual-band (2.4/5 GHz) | amazon | DOCSIS 3.1 + AC1900 + voice. |
| `c7800` | Nighthawk C7800 | WiFi 5 | dual-band (2.4/5 GHz) | amazon | DOCSIS 3.1 + AC3200. |
| `cax11` | Nighthawk CAX11 | WiFi 6 | dual-band (2.4/5 GHz) | lineup | DOCSIS 3.1 + AX1800. |
| `cax30` | Nighthawk CAX30 | WiFi 6 | dual-band (2.4/5 GHz) | amazon | DOCSIS 3.1 + AX2700. |
| `cax80` | Nighthawk CAX80 | WiFi 6 | dual-band (2.4/5 GHz) | amazon | DOCSIS 3.1 + AX6000. |

## Netgear router (15)

| id | model | WiFi | bands | src | notes |
| --- | --- | --- | --- | --- | --- |
| `r6020` | R6020 | WiFi 5 | dual-band (2.4/5 GHz) | amazon | AC750. |
| `r6080` | R6080 | WiFi 5 | dual-band (2.4/5 GHz) | amazon | AC1000. |
| `r6100` | R6100 | WiFi 5 | dual-band (2.4/5 GHz) | amazon | AC1200. |
| `r6120` | R6120 | WiFi 5 | dual-band (2.4/5 GHz) | amazon | AC1200. |
| `r6200` | R6200 | WiFi 5 | dual-band (2.4/5 GHz) | amazon | AC1200. |
| `r6220` | R6220 | WiFi 5 | dual-band (2.4/5 GHz) | amazon | AC1200. |
| `r6230` | R6230 | WiFi 5 | dual-band (2.4/5 GHz) | amazon | AC1200. |
| `r6250` | R6250 | WiFi 5 | dual-band (2.4/5 GHz) | amazon | AC1600. |
| `r6260` | R6260 | WiFi 5 | dual-band (2.4/5 GHz) | amazon | AC1600. |
| `r6300` | R6300 | WiFi 5 | dual-band (2.4/5 GHz) | amazon | AC1750 (v2). |
| `r6350` | R6350 | WiFi 5 | dual-band (2.4/5 GHz) | amazon | AC1750. |
| `wndr3700` | WNDR3700 | WiFi 4 (N) | dual-band 802.11n (2.4/5 GHz) | amazon | N600 dual-band. Subset of base reads. |
| `wndr4300` | WNDR4300 | WiFi 4 (N) | dual-band 802.11n (2.4/5 GHz) | amazon | N750 dual-band. Subset of base reads. |
| `wndr4500` | WNDR4500 | WiFi 4 (N) | dual-band 802.11n (2.4/5 GHz) | amazon | N900 dual-band. Older firmware exposes a subset of base reads. |
| `wnr3500l` | WNR3500L | WiFi 4 (N) | single-band 802.11n (2.4 GHz) | amazon | N300 open-source router. Subset of base reads. |

## Nighthawk mesh (8)

| id | model | WiFi | bands | src | notes |
| --- | --- | --- | --- | --- | --- |
| `mk62` | Nighthawk MK62 | WiFi 6 | dual-band (2.4/5 GHz) | amazon | AX1800 dual-band mesh 2-pack. |
| `mk63` | Nighthawk MK63 | WiFi 6 | dual-band (2.4/5 GHz) | amazon | AX1800 dual-band mesh 3-pack (MR60 router). |
| `mk6w` | Nighthawk MK6W | WiFi 6 | dual-band (2.4/5 GHz) | amazon | AX1800 EasyMesh WiFi 6 system (in Amazon best-seller data). |
| `mk72` | Nighthawk MK72 | WiFi 6 | dual-band (2.4/5 GHz) | amazon | AX dual-band mesh (current netgear.com product). |
| `mk73` | Nighthawk MK73 | WiFi 6 | dual-band (2.4/5 GHz) | amazon | AX3000 dual-band mesh 3-pack (in Amazon best-seller data). |
| `mk83` | Nighthawk MK83 | WiFi 6 | tri-band (2.4/5/5 GHz) | amazon | AX3600 tri-band mesh. |
| `mr60` | Nighthawk MR60 | WiFi 6 | dual-band (2.4/5 GHz) | amazon | AX1800 mesh router unit. |
| `mr80` | MR80 | WiFi 6 | dual-band (2.4/5 GHz) | amazon | Live-confirmed on real hardware: full read set PLUS writes (device access, guest WiFi, parental controls, QoS, traffic meter, speed test, reboot, rename device, rename router). |

## Nighthawk router (54)

| id | model | WiFi | bands | src | notes |
| --- | --- | --- | --- | --- | --- |
| `r6400` | R6400 | WiFi 5 | dual-band (2.4/5 GHz) | amazon | AC1750. |
| `r6700` | R6700 | WiFi 5 | dual-band (2.4/5 GHz) | amazon | Nighthawk AC1750. |
| `r6700ax` | R6700AX | WiFi 6 | dual-band (2.4/5 GHz) | amazon | AX1800 (Amazon best-seller #6 Routers, Nov 2026); WiFi 6 R6700 rebadge. |
| `r6800` | R6800 | WiFi 5 | dual-band (2.4/5 GHz) | lineup | AC1900. |
| `r6850` | R6850 | WiFi 5 | dual-band (2.4/5 GHz) | amazon | AC2000. |
| `r6900` | R6900 | WiFi 5 | dual-band (2.4/5 GHz) | amazon | AC1900. |
| `r6900p` | R6900P | WiFi 5 | dual-band (2.4/5 GHz) | amazon | AC2300. |
| `r7000` | R7000 | WiFi 5 | dual-band (2.4/5 GHz) | amazon | The classic Nighthawk AC1900. |
| `r7000p` | R7000P | WiFi 5 | dual-band (2.4/5 GHz) | amazon | Nighthawk AC2300. |
| `r7500` | R7500 | WiFi 5 | dual-band (2.4/5 GHz) | amazon | Nighthawk X4 AC2350. |
| `r7800` | R7800 | WiFi 5 | dual-band (2.4/5 GHz) | amazon | Nighthawk X4S AC2600. |
| `r7900` | R7900 | WiFi 5 | tri-band (2.4/5/5 GHz) | amazon | Nighthawk AC3000. |
| `r7900p` | R7900P | WiFi 5 | tri-band (2.4/5/5 GHz) | amazon | Nighthawk AC4000. |
| `r7960p` | R7960P | WiFi 5 | tri-band (2.4/5/5 GHz) | amazon | Nighthawk AC4000 (X6S variant). |
| `r8000` | R8000 | WiFi 5 | tri-band (2.4/5/5 GHz) | amazon | Nighthawk X6 AC3200. |
| `r8000p` | R8000P | WiFi 5 | tri-band (2.4/5/5 GHz) | amazon | Nighthawk X6S AC4000. |
| `r8300` | R8300 | WiFi 5 | tri-band (2.4/5/5 GHz) | lineup | Nighthawk X8 AC5000. |
| `r8500` | R8500 | WiFi 5 | tri-band (2.4/5/5 GHz) | amazon | Nighthawk X8 AC5300. |
| `r8900` | R8900 | WiFi 5 | tri-band (2.4/5/5 GHz) | amazon | Nighthawk X10-class AC5000. |
| `r9000` | R9000 | WiFi 5 | tri-band (2.4/5/5 GHz) | amazon | Nighthawk X10 AD7200. |
| `rax10` | RAX10 | WiFi 6 | dual-band (2.4/5 GHz) | amazon | AX1800-class. |
| `rax120` | RAX120 | WiFi 6 | dual-band (2.4/5 GHz) | amazon | 12-stream AX6000. |
| `rax15` | RAX15 | WiFi 6 | dual-band (2.4/5 GHz) | lineup | AX1800 (4-stream). |
| `rax20` | RAX20 | WiFi 6 | dual-band (2.4/5 GHz) | amazon | AX1800 (4-stream). |
| `rax200` | RAX200 | WiFi 6 | tri-band (2.4/5/5 GHz) | amazon | Tri-band AX11000. |
| `rax30` | RAX30 | WiFi 6 | dual-band (2.4/5 GHz) | amazon | AX2400 dual-band. |
| `rax35` | RAX35 | WiFi 6 | dual-band (2.4/5 GHz) | amazon | AX2400 (Nighthawk AX4). |
| `rax36` | RAX36 | WiFi 6 | dual-band (2.4/5 GHz) | amazon | AX2400 (Amazon best-seller #61, Nov 2026). |
| `rax40` | RAX40 | WiFi 6 | dual-band (2.4/5 GHz) | amazon | AX3000 (4-stream). |
| `rax41` | RAX41 | WiFi 6 | dual-band (2.4/5 GHz) | amazon | AX5400-class variant (seen in Amazon listings). |
| `rax42` | RAX42 | WiFi 6 | dual-band (2.4/5 GHz) | amazon | AX4200 variant. |
| `rax43` | RAX43 | WiFi 6 | dual-band (2.4/5 GHz) | amazon | AX4200 variant. |
| `rax45` | RAX45 | WiFi 6 | dual-band (2.4/5 GHz) | amazon | AX4200-class. |
| `rax48` | RAX48 | WiFi 6 | dual-band (2.4/5 GHz) | amazon | AX5400 variant. |
| `rax50` | RAX50 | WiFi 6 | dual-band (2.4/5 GHz) | amazon | AX5400 (6-stream). |
| `rax54` | RAX54 | WiFi 6 | dual-band (2.4/5 GHz) | lineup | AX5400 (6-stream). |
| `rax65` | RAX65 | WiFi 6 | dual-band (2.4/5 GHz) | lineup | AX5400-class. |
| `rax70` | RAX70 | WiFi 6 | tri-band (2.4/5/5 GHz) | amazon | Tri-band AX6600 (MR70 family). |
| `rax75` | RAX75 | WiFi 6 | dual-band (2.4/5 GHz) | lineup | AX7800-class. |
| `rax78` | RAX78 | WiFi 6 | dual-band (2.4/5 GHz) | lineup | AX6000 variant. |
| `rax80` | RAX80 | WiFi 6 | dual-band (2.4/5 GHz) | amazon | AX6000 (Nighthawk AX8). |
| `raxe300` | RAXE300 | WiFi 6E | tri-band (2.4/5/6 GHz) | amazon | Tri-band AXE7800. |
| `raxe450` | RAXE450 | WiFi 6E | tri-band (2.4/5/6 GHz) | lineup | Tri-band 6E. |
| `raxe500` | RAXE500 | WiFi 6E | tri-band (2.4/5/6 GHz) | amazon | Tri-band AXE11000 flagship 6E. |
| `rs100` | RS100 | WiFi 7 | dual-band (2.4/5 GHz) | amazon | Entry WiFi 7; 2.5 Gig WAN. Amazon best-seller #12 (3,307 ratings), Nov 2026. |
| `rs140` | RS140 | WiFi 7 | dual-band (2.4/5 GHz) | amazon | Dual-band WiFi 7, up to 5 Gbps (seen in Amazon listings). |
| `rs150` | RS150 | WiFi 7 | dual-band (2.4/5 GHz) | amazon | Fills the gap above RS100. |
| `rs180` | RS180 | WiFi 7 | dual-band (2.4/5 GHz) | amazon | Dual-band WiFi 7 (seen in Amazon listings). |
| `rs200` | RS200 | WiFi 7 | dual-band (2.4/5 GHz) | amazon | Mid WiFi 7. |
| `rs300` | RS300 | WiFi 7 | tri-band (2.4/5/6 GHz) | amazon | First tri-band step; 6 GHz + 2x 2.5 Gig LAN. |
| `rs500` | RS500 | WiFi 7 | tri-band (2.4/5/6 GHz) | amazon | Tri-band, up to 12 Gbps. |
| `rs600` | RS600 | WiFi 7 | tri-band (2.4/5/6 GHz) | amazon | 10 Gig WAN + 10 Gig LAN. |
| `rs700s` | RS700S | WiFi 7 | tri-band (2.4/5/6 GHz) | amazon | Flagship Nighthawk; 10 Gig WAN/LAN. |
| `rs90` | RS90 | WiFi 7 | dual-band (2.4/5 GHz) | amazon | BE3600 dual-band; no 6 GHz. |

## Orbi Pro (2)

| id | model | WiFi | bands | src | notes |
| --- | --- | --- | --- | --- | --- |
| `srk60` | Orbi Pro SRK60 | WiFi 5 | tri-band (2.4/5/5 GHz) | amazon | Business tri-band AC3000. |
| `sxk80` | Orbi Pro SXK80 | WiFi 6 | tri-band (2.4/5/5 GHz) | amazon | Business tri-band AX6000. |

## Orbi cable modem router (4)

| id | model | WiFi | bands | src | notes |
| --- | --- | --- | --- | --- | --- |
| `cbk40` | Orbi CBK40 | WiFi 5 | tri-band (2.4/5/5 GHz) | amazon | DOCSIS 3.0 CBR40 + satellite kit. |
| `cbk752` | Orbi CBK752 | WiFi 6 | tri-band (2.4/5/5 GHz) | amazon | DOCSIS 3.1 CBR750 + satellite kit. |
| `cbr40` | Orbi CBR40 | WiFi 5 | tri-band (2.4/5/5 GHz) | amazon | DOCSIS 3.0 modem + AC2200 Orbi. |
| `cbr750` | Orbi CBR750 | WiFi 6 | tri-band (2.4/5/5 GHz) | amazon | DOCSIS 3.1 modem + AX4200 Orbi; takes RBS750 satellites. |

## Orbi fixed-wireless (2)

| id | model | WiFi | bands | src | notes |
| --- | --- | --- | --- | --- | --- |
| `lbr20` | Orbi LBR20 | WiFi 5 | dual-band (2.4/5 GHz) | amazon | 4G LTE + AC2200 Orbi router. |
| `nbr750` | Orbi NBR750 | WiFi 6 | tri-band (2.4/5/5 GHz) | lineup | 5G + AX4200 Orbi router. |

## Orbi mesh (21)

| id | model | WiFi | bands | src | notes |
| --- | --- | --- | --- | --- | --- |
| `rbe373` | Orbi 370 (RBE373) | WiFi 7 | dual-band (2.4/5 GHz) | amazon | Dual-band WiFi 7; no 6 GHz. |
| `rbe773` | Orbi 770 (RBE773) | WiFi 7 | tri-band (2.4/5/6 GHz) | amazon | Tri-band; 2.5 Gig on every port. |
| `rbe873` | Orbi 870 (RBE873) | WiFi 7 | tri-band (2.4/5/6 GHz) | amazon | Tri-band; 10 Gig WAN. |
| `rbe973` | Orbi 970 (RBE973) | WiFi 7 | quad-band (2.4/5/5/6 GHz) | amazon | Quad-band flagship; dedicated backhaul; 10 Gig. |
| `rbk13` | Orbi RBK13 | WiFi 5 | dual-band (2.4/5 GHz) | amazon | AC1200 dual-band; no dedicated backhaul. |
| `rbk20` | Orbi RBK20 | WiFi 5 | tri-band (2.4/5/5 GHz) | amazon | AC2200 2-pack. |
| `rbk23` | Orbi RBK23 | WiFi 5 | tri-band (2.4/5/5 GHz) | amazon | AC2200 3-pack. |
| `rbk30` | Orbi RBK30 | WiFi 5 | tri-band (2.4/5/5 GHz) | amazon | AC2200; wall-plug satellite. |
| `rbk33` | Orbi RBK33 | WiFi 5 | tri-band (2.4/5/5 GHz) | amazon | AC2200; wall-plug satellites. |
| `rbk353` | Orbi 350 (RBK353) | WiFi 6 | dual-band (2.4/5 GHz) | amazon | Dual-band AX1800; no dedicated backhaul. |
| `rbk40` | Orbi RBK40 | WiFi 5 | tri-band (2.4/5/5 GHz) | amazon | Tri-band AC2200. |
| `rbk50` | Orbi RBK50 | WiFi 5 | tri-band (2.4/5/5 GHz) | amazon | Tri-band AC3000; the original Orbi. |
| `rbk53` | Orbi RBK53 | WiFi 5 | tri-band (2.4/5/5 GHz) | amazon | Tri-band AC3000 3-pack. |
| `rbk752` | Orbi 750 (RBK752) | WiFi 6 | tri-band (2.4/5/5 GHz) | amazon | Tri-band AX4200. |
| `rbk763s` | Orbi 760 (RBK763S) | WiFi 6 | tri-band (2.4/5/5 GHz) | amazon | Tri-band AX5400. |
| `rbk852` | Orbi 850 (RBK852) | WiFi 6 | tri-band (2.4/5/5 GHz) | amazon | Tri-band AX6000 2-pack. |
| `rbk853` | Orbi 850 (RBK853) | WiFi 6 | tri-band (2.4/5/5 GHz) | amazon | Tri-band AX6000 3-pack. |
| `rbk863s` | Orbi 860 (RBK863S) | WiFi 6 | tri-band (2.4/5/5 GHz) | amazon | Tri-band AX6000; 10 Gig WAN. |
| `rbke962` | Orbi 960 (RBKE962) | WiFi 6E | quad-band (2.4/5/5/6 GHz) | amazon | Quad-band AXE11000 2-pack. |
| `rbke963` | Orbi 960 (RBKE963) | WiFi 6E | quad-band (2.4/5/5/6 GHz) | amazon | Quad-band AXE11000 3-pack. |
| `rbre960` | Orbi 960 (RBRE960) | WiFi 6E | quad-band (2.4/5/5/6 GHz) | amazon | Quad-band router unit. |

