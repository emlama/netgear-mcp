# Approximate popularity ranking — Netgear models

> **This is an ESTIMATE, not measured sales.** A true sales-ranked top-100 is not available: no authoritative public ranking of the best-selling Netgear routers exists, and the Amazon rating-count endpoint (`products/review_summary`) returned provider `502` errors partway through the per-model sweep. At the user's request this is a *reasonable approximation*, scored by a transparent heuristic and anchored to the real signals that were obtained. The **ratings** column shows only hard numbers actually fetched; blank means not measured. No figures are invented or presented as real.

**Heuristic:** `estimated_index = class_base + wifi_adjust + iconic_boost` (clamped 1–100). Mass-market routers/mesh and current + iconic-legacy models score higher than premium flagships, business, fixed-wireless, and very old 802.11n models. Weights are editorial and live in `scripts`/this file's source. Ties broken by measured ratings.

## Coverage of Amazon's actual best-sellers (real evidence)

Every NETGEAR router/mesh that appeared in the Amazon US best-seller lists pulled this session is in the covered set — i.e. the models with real sales-rank evidence are all covered:

| model | best-seller rank | ratings |
| --- | --- | --- |
| `rs100` | #12 Routers | 3307 |
| `rs300` | #54 Networking | 1832 |
| `rbe373` | #55 Networking | 1058 |
| `rbe773` | #63 Networking | 1043 |
| `r6700ax` | #6 Routers | 1027 |
| `rax43` | #55 Routers | 617 |
| `rax36` | #61 Routers | 584 |

### Full resolution of Amazon's ranked Routers top-100

All 100 ranks of Amazon's US *Routers* best-seller list (node 300189) were resolved this session (60 from the list's own cards, 40 script-loaded ranks resolved by ASIN lookup). The **complete** set of NETGEAR entries in that real ranked top-100 is:

- **R6700AX (#6), RS100 (#12), RS300 (~#13), RS90 (#15), RAX43 (#55), RAX36 (#61)** — all **covered** by this server.
- **Nighthawk M7** — the only other NETGEAR entry; it is a 5G **mobile hotspot**, excluded from scope by design (mobile hotspots use a different API, not the genie/pynetgear SOAP API).

So **every NETGEAR SOAP-API router in Amazon's actual ranked top-100 best-selling routers is covered.** The remaining 93 ranks are other brands (TP-Link, ASUS, GL.iNet, eero, Linksys, MikroTik, Tenda, etc.) or accessories.

## Ranked list (all 115 models)

**Rows 1–72 are ordered by a MEASURED Amazon rating count (real data). The remaining rows are ordered by the estimated index (the approximation).** The `basis` column says which. Every model is covered by the server; see `supported-models.md` for per-model verification and specs.

> **Data caveat:** a few models share an identical measured count (RS100/RS500/RS600 = 3,307; RS140/RS300 = 1,832). Amazon aggregates reviews across a variant group, so these WiFi 7 siblings share a review pool and their individual counts are not independently distinguishable — treat their order among themselves as unresolved.

| # | model | id | class | WiFi | basis | ratings (measured) | est. index |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | R6700 | `r6700` | Nighthawk router | WiFi 5 | measured | 45,829 | 95 |
| 2 | R7000 | `r7000` | Nighthawk router | WiFi 5 | measured | 21,364 | 100 |
| 3 | Netgear C6250 | `c6250` | Cable modem router | WiFi 5 | measured | 10,129 | 65 |
| 4 | R6230 | `r6230` | Netgear router | WiFi 5 | measured | 8,523 | 81 |
| 5 | R8000 | `r8000` | Nighthawk router | WiFi 5 | measured | 7,755 | 75 |
| 6 | R7800 | `r7800` | Nighthawk router | WiFi 5 | measured | 7,369 | 77 |
| 7 | R7000P | `r7000p` | Nighthawk router | WiFi 5 | measured | 5,917 | 63 |
| 8 | Nighthawk C7000 | `c7000` | Cable modem router | WiFi 5 | measured | 5,912 | 77 |
| 9 | R6900P | `r6900p` | Nighthawk router | WiFi 5 | measured | 5,154 | 63 |
| 10 | R8000P | `r8000p` | Nighthawk router | WiFi 5 | measured | 4,357 | 83 |
| 11 | RAX120 | `rax120` | Nighthawk router | WiFi 6 | measured | 4,153 | 60 |
| 12 | Nighthawk CAX80 | `cax80` | Cable modem router | WiFi 6 | measured | 3,732 | 72 |
| 13 | WNDR4300 | `wndr4300` | Netgear router | WiFi 4 (N) | measured | 3,575 | 38 |
| 14 | R6080 | `r6080` | Netgear router | WiFi 5 | measured | 3,417 | 71 |
| 15 | RS100 | `rs100` | Nighthawk router | WiFi 7 | measured | 3,307 | 94 |
| 16 | RS150 | `rs150` | Nighthawk router | WiFi 7 | measured | 3,307 | 64 |
| 17 | RS500 | `rs500` | Nighthawk router | WiFi 7 | measured | 3,307 | 64 |
| 18 | RS600 | `rs600` | Nighthawk router | WiFi 7 | measured | 3,307 | 64 |
| 19 | RS700S | `rs700s` | Nighthawk router | WiFi 7 | measured | 3,307 | 72 |
| 20 | Nighthawk C7800 | `c7800` | Cable modem router | WiFi 5 | measured | 3,072 | 67 |
| 21 | RAX80 | `rax80` | Nighthawk router | WiFi 6 | measured | 2,962 | 68 |
| 22 | Nighthawk CAX30 | `cax30` | Cable modem router | WiFi 6 | measured | 2,509 | 72 |
| 23 | WNDR3700 | `wndr3700` | Netgear router | WiFi 4 (N) | measured | 2,357 | 38 |
| 24 | R6120 | `r6120` | Netgear router | WiFi 5 | measured | 2,280 | 75 |
| 25 | RAX70 | `rax70` | Nighthawk router | WiFi 6 | measured | 2,016 | 68 |
| 26 | RAX40 | `rax40` | Nighthawk router | WiFi 6 | measured | 1,842 | 84 |
| 27 | RS180 | `rs180` | Nighthawk router | WiFi 7 | measured | 1,832 | 64 |
| 28 | RS140 | `rs140` | Nighthawk router | WiFi 7 | measured | 1,832 | 72 |
| 29 | RS300 | `rs300` | Nighthawk router | WiFi 7 | measured | 1,832 | 78 |
| 30 | WNDR4500 | `wndr4500` | Netgear router | WiFi 4 (N) | measured | 1,537 | 36 |
| 31 | Nighthawk C7100V | `c7100v` | Cable modem router | WiFi 5 | measured | 1,485 | 57 |
| 32 | Orbi CBK752 | `cbk752` | Orbi cable modem router | WiFi 6 | measured | 1,409 | 54 |
| 33 | R8500 | `r8500` | Nighthawk router | WiFi 5 | measured | 1,386 | 63 |
| 34 | R7900P | `r7900p` | Nighthawk router | WiFi 5 | measured | 1,369 | 63 |
| 35 | RAX200 | `rax200` | Nighthawk router | WiFi 6 | measured | 1,366 | 58 |
| 36 | RAXE500 | `raxe500` | Nighthawk router | WiFi 6E | measured | 1,298 | 56 |
| 37 | RAX45 | `rax45` | Nighthawk router | WiFi 6 | measured | 1,180 | 68 |
| 38 | R6300 | `r6300` | Netgear router | WiFi 5 | measured | 1,170 | 61 |
| 39 | RAXE300 | `raxe300` | Nighthawk router | WiFi 6E | measured | 1,149 | 62 |
| 40 | R6220 | `r6220` | Netgear router | WiFi 5 | measured | 1,142 | 77 |
| 41 | Orbi 370 (RBE373) | `rbe373` | Orbi mesh | WiFi 7 | measured | 1,058 | 71 |
| 42 | Orbi 770 (RBE773) | `rbe773` | Orbi mesh | WiFi 7 | measured | 1,043 | 71 |
| 43 | R7900 | `r7900` | Nighthawk router | WiFi 5 | measured | 1,028 | 63 |
| 44 | WNR3500L | `wnr3500l` | Netgear router | WiFi 4 (N) | measured | 1,028 | 36 |
| 45 | R6700AX | `r6700ax` | Nighthawk router | WiFi 6 | measured | 1,027 | 100 |
| 46 | Orbi CBK40 | `cbk40` | Orbi cable modem router | WiFi 5 | measured | 984 | 49 |
| 47 | RAX30 | `rax30` | Nighthawk router | WiFi 6 | measured | 816 | 94 |
| 48 | RS200 | `rs200` | Nighthawk router | WiFi 7 | measured | 802 | 64 |
| 49 | R6260 | `r6260` | Netgear router | WiFi 5 | measured | 673 | 61 |
| 50 | R7500 | `r7500` | Nighthawk router | WiFi 5 | measured | 648 | 63 |
| 51 | R6020 | `r6020` | Netgear router | WiFi 5 | measured | 637 | 69 |
| 52 | R7960P | `r7960p` | Nighthawk router | WiFi 5 | measured | 632 | 63 |
| 53 | RAX43 | `rax43` | Nighthawk router | WiFi 6 | measured | 617 | 86 |
| 54 | RAX20 | `rax20` | Nighthawk router | WiFi 6 | measured | 615 | 88 |
| 55 | RAX36 | `rax36` | Nighthawk router | WiFi 6 | measured | 584 | 92 |
| 56 | Orbi RBK40 | `rbk40` | Orbi mesh | WiFi 5 | measured | 375 | 58 |
| 57 | Orbi Pro SXK80 | `sxk80` | Orbi Pro | WiFi 6 | measured | 257 | 28 |
| 58 | R6400 | `r6400` | Nighthawk router | WiFi 5 | measured | 222 | 91 |
| 59 | R9000 | `r9000` | Nighthawk router | WiFi 5 | measured | 192 | 57 |
| 60 | RAX35 | `rax35` | Nighthawk router | WiFi 6 | measured | 189 | 82 |
| 61 | RAX41 | `rax41` | Nighthawk router | WiFi 6 | measured | 181 | 78 |
| 62 | R6350 | `r6350` | Netgear router | WiFi 5 | measured | 109 | 61 |
| 63 | Nighthawk C6900 | `c6900` | Cable modem router | WiFi 5 | measured | 93 | 57 |
| 64 | Orbi 960 (RBKE963) | `rbke963` | Orbi mesh | WiFi 6E | measured | 64 | 51 |
| 65 | RAX48 | `rax48` | Nighthawk router | WiFi 6 | measured | 55 | 68 |
| 66 | R6850 | `r6850` | Nighthawk router | WiFi 5 | measured | 52 | 63 |
| 67 | RAX10 | `rax10` | Nighthawk router | WiFi 6 | measured | 50 | 76 |
| 68 | R6100 | `r6100` | Netgear router | WiFi 5 | measured | 44 | 61 |
| 69 | R6200 | `r6200` | Netgear router | WiFi 5 | measured | 28 | 61 |
| 70 | R6900 | `r6900` | Nighthawk router | WiFi 5 | measured | 8 | 77 |
| 71 | RAX42 | `rax42` | Nighthawk router | WiFi 6 | measured | 4 | 68 |
| 72 | R8900 | `r8900` | Nighthawk router | WiFi 5 | measured |  | 63 |
| 73 | RAX50 | `rax50` | Nighthawk router | WiFi 6 | estimated |  | 94 |
| 74 | RAX54 | `rax54` | Nighthawk router | WiFi 6 | unlisted-est |  | 82 |
| 75 | Nighthawk MK63 | `mk63` | Nighthawk mesh | WiFi 6 | estimated |  | 82 |
| 76 | Nighthawk MK62 | `mk62` | Nighthawk mesh | WiFi 6 | estimated |  | 82 |
| 77 | Orbi 750 (RBK752) | `rbk752` | Orbi mesh | WiFi 6 | estimated |  | 81 |
| 78 | RAX15 | `rax15` | Nighthawk router | WiFi 6 | unlisted-est |  | 80 |
| 79 | Orbi RBK50 | `rbk50` | Orbi mesh | WiFi 5 | estimated |  | 78 |
| 80 | Nighthawk MK6W | `mk6w` | Nighthawk mesh | WiFi 6 | estimated |  | 78 |
| 81 | Nighthawk MK73 | `mk73` | Nighthawk mesh | WiFi 6 | estimated |  | 78 |
| 82 | Nighthawk MK72 | `mk72` | Nighthawk mesh | WiFi 6 | estimated |  | 78 |
| 83 | Orbi 850 (RBK852) | `rbk852` | Orbi mesh | WiFi 6 | estimated |  | 75 |
| 84 | Orbi 760 (RBK763S) | `rbk763s` | Orbi mesh | WiFi 6 | estimated |  | 75 |
| 85 | RS90 | `rs90` | Nighthawk router | WiFi 7 | estimated |  | 74 |
| 86 | Nighthawk MK83 | `mk83` | Nighthawk mesh | WiFi 6 | estimated |  | 74 |
| 87 | Orbi 350 (RBK353) | `rbk353` | Orbi mesh | WiFi 6 | estimated |  | 71 |
| 88 | RAX78 | `rax78` | Nighthawk router | WiFi 6 | unlisted-est |  | 68 |
| 89 | RAX75 | `rax75` | Nighthawk router | WiFi 6 | unlisted-est |  | 68 |
| 90 | RAX65 | `rax65` | Nighthawk router | WiFi 6 | unlisted-est |  | 68 |
| 91 | Orbi RBK13 | `rbk13` | Orbi mesh | WiFi 5 | estimated |  | 68 |
| 92 | MR80 | `mr80` | Nighthawk mesh | WiFi 6 | estimated |  | 66 |
| 93 | Nighthawk MR60 | `mr60` | Nighthawk mesh | WiFi 6 | estimated |  | 66 |
| 94 | Netgear C6300 | `c6300` | Cable modem router | WiFi 5 | estimated |  | 65 |
| 95 | R8300 | `r8300` | Nighthawk router | WiFi 5 | unlisted-est |  | 63 |
| 96 | R6800 | `r6800` | Nighthawk router | WiFi 5 | unlisted-est |  | 63 |
| 97 | Orbi 860 (RBK863S) | `rbk863s` | Orbi mesh | WiFi 6 | estimated |  | 63 |
| 98 | Orbi 850 (RBK853) | `rbk853` | Orbi mesh | WiFi 6 | estimated |  | 63 |
| 99 | RAXE450 | `raxe450` | Nighthawk router | WiFi 6E | unlisted-est |  | 62 |
| 100 | Nighthawk CAX11 | `cax11` | Cable modem router | WiFi 6 | unlisted-est |  | 62 |
| 101 | R6250 | `r6250` | Netgear router | WiFi 5 | estimated |  | 61 |
| 102 | Orbi 870 (RBE873) | `rbe873` | Orbi mesh | WiFi 7 | estimated |  | 61 |
| 103 | Orbi RBK53 | `rbk53` | Orbi mesh | WiFi 5 | estimated |  | 58 |
| 104 | Orbi RBK33 | `rbk33` | Orbi mesh | WiFi 5 | estimated |  | 58 |
| 105 | Orbi RBK30 | `rbk30` | Orbi mesh | WiFi 5 | estimated |  | 58 |
| 106 | Orbi RBK23 | `rbk23` | Orbi mesh | WiFi 5 | estimated |  | 58 |
| 107 | Orbi RBK20 | `rbk20` | Orbi mesh | WiFi 5 | estimated |  | 58 |
| 108 | Orbi 960 (RBKE962) | `rbke962` | Orbi mesh | WiFi 6E | estimated |  | 57 |
| 109 | Orbi 960 (RBRE960) | `rbre960` | Orbi mesh | WiFi 6E | estimated |  | 57 |
| 110 | Orbi 970 (RBE973) | `rbe973` | Orbi mesh | WiFi 7 | estimated |  | 55 |
| 111 | Orbi CBR750 | `cbr750` | Orbi cable modem router | WiFi 6 | estimated |  | 54 |
| 112 | Orbi CBR40 | `cbr40` | Orbi cable modem router | WiFi 5 | estimated |  | 49 |
| 113 | Orbi NBR750 | `nbr750` | Orbi fixed-wireless | WiFi 6 | unlisted-est |  | 26 |
| 114 | Orbi Pro SRK60 | `srk60` | Orbi Pro | WiFi 5 | estimated |  | 23 |
| 115 | Orbi LBR20 | `lbr20` | Orbi fixed-wireless | WiFi 5 | estimated |  | 23 |

