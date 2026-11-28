# Design: Open-source Netgear Router MCP (catalog-driven, hexagonal)

Date: 2026-11-18
Status: Approved 2026-11-18 (scope: reference re-arch + MR80 Tier-1; mining pipeline = follow-on)

## Intent & why

Give Netgear router owners a way to read and change their router's
settings by talking to Claude, instead of fighting the stock web UI.
Today this exists as a working MCP server hard-wired to one model (the
Nighthawk MR80). The goal is to re-architect it so it supports a catalog
of Netgear models and can be **open-sourced for other Netgear owners**.

The project leans on an agent workforce: subagents + codex can fetch
every model's firmware from Netgear's site and methodically mine the
exact write parameters each model needs. So the catalog grows by agent
labor, not by one person hand-porting one router at a time.

## The central lesson this design is built on

One abstract capability does **not** map cleanly to one mechanism:

- **Reads are easy and portable.** Every Netgear SOAP router speaks the
  same `urn:NETGEAR-ROUTER:service:*` vocabulary. A read-only probe lit
  up all of the MR80's reads on the first try, against a router no one
  had modeled.
- **Writes are treacherous and model-specific.** On the MR80, firmware
  archaeology was required to learn that `AddPortMapping` ignores the
  `NewPortMappingAdd` field (it needs the standard `NewEnabled`) *and*
  writes the dynamic UPnP table, not the static Port-Forwarding UI table;
  and that `SetDeviceNameIconByMAC` only reads the lowercase
  `NewDeviceNameIconMac` with a strict MAC format. Both calls returned
  success while doing nothing useful until mined.

The architecture must therefore treat reads and writes differently, and
must store per-model write knowledge as first-class, verifiable data.

## Goals

1. Support many Netgear models behind one MCP server; adding a model is a
   bounded, repeatable unit of work an agent can produce.
2. Reads work across supported models with minimal per-model effort.
3. Writes are safe: they preview unless explicitly confirmed, and a write
   is never exposed as "supported" until it has been proven to actually
   change the setting on a real unit.
4. Portable enough to open-source: no macOS-only assumptions baked into
   the core (secret storage, transport, paths are all swappable).
5. Secrets (router admin password) never touch disk.

## Non-goals (for now)

- **Live discovery of unknown models** (probe-anything). Explicitly out:
  we chose the verified-catalog model. Reads may still be portable, but a
  model is only "supported" when it has a profile in the catalog.
- **Non-Netgear routers.** Design should not actively prevent a future
  vendor, but no other vendor is in scope now.
- **Remote / cloud control.** Local network (LAN) only.
- **A GUI.** The interface is MCP tools consumed by Claude.

## Anti-goals (these mean failure even if it "works")

- Shipping a write that silently no-ops (the `AddPortMapping` trap)
  under a "supported" label.
- The admin password ever written to disk or sent to any external service.
- A model flagged "supported" whose writes were never confirmed against
  real hardware.

## Constraints

- Language: Python. Build on the existing `server.py`, `pynetgear`
  (SOAP), and the web-UI fallback (401→XSRF retry, `.cgi?id=<token>`
  pages). MCP via `mcp` 2.x (`MCPServer`).
- Current secret storage is macOS Keychain; it must become one adapter
  behind a port so Linux/Windows contributors can use something else.
- Firmware mining uses REA / Ghidra / objdump as available. Tooling is
  imperfect (Ghidra's mac-arm decompiler was missing; objdump was the
  fallback). The design depends on the *output* (a param map), not on any
  one tool.
- Standing project rules: write tools preview unless `confirm=True`;
  secrets redacted unless `reveal_secrets` set; process the whole dataset,
  never sample.

## Approaches considered

- **A — Catalog-only (chosen).** A model works only once it is added and
  verified. Each model carries a hand/agent-verified capability profile.
  Downside is slow growth — nullified here because an agent workforce
  mines firmware in parallel. Strongest trust: the tool never does
  something surprising on a router it hasn't modeled.
- **B — Discovery engine (probe anything).** Point at any router, expose
  whatever answers. Fastest growth, but it would surface *unverified
  writes*, i.e. exactly the silent-no-op trap. Rejected: unsafe on the
  dangerous half.
- **C — Hybrid (portable reads + curated writes).** Reads discovered
  live; writes only for modeled models. Attractive, but it blurs the
  "supported" line and complicates trust/UX. Deferred: A's catalog can
  later adopt portable reads internally without changing its contract.

Chosen: **A**, because trust is the product here (people are changing
their own home network), and the agent workforce removes A's only real
cost.

## Verification tiers (the spine of "verified")

Because no single contributor owns every router, "verified" is tiered:

- **Tier 0 — firmware-mined.** An agent decompiled the firmware and
  recorded the exact mechanism, params, and quirks for a capability.
  Reads at Tier 0 may be enabled (idempotent, low risk). **Writes at
  Tier 0 ship disabled**, visible but flagged "unverified — not yet
  confirmed on hardware."
- **Tier 1 — live-confirmed.** Someone ran the write against a real unit
  and confirmed the setting actually changed (ideally read-back or UI
  check). Writes enabled.

The agent army produces Tier 0 at scale; promotion to Tier 1 is the human
(or lab-hardware) gate that stops silent-no-op writes from ever shipping
enabled. The MR80 is our first Tier 1 target.

## Hexagonal structure

### Core (domain) — no I/O, no vendor specifics

- **Capability**: an abstract, model-independent operation.
  `{id, kind: read|write, params schema, safety notes}`. Examples:
  `list_devices`, `get_wifi`, `forward_port`, `rename_device`,
  `set_guest_wifi`, `reboot`.
- **Model Profile**: binds a model's supported capabilities to concrete
  mechanisms + quirks + verification tier. This is the firmware-mined
  knowledge, stored as declarative data (see format below).
- **Capability engine**: given (model profile, capability, args), decides
  the mechanism, applies the quirk map, and asks a transport to execute.
  Enforces: writes preview unless confirmed; Tier-0 writes refused unless
  an explicit override is set.

### Ports (interfaces the core depends on)

- `RouterTransport` — execute a concrete operation.
  - `SoapTransport` adapter (wraps pynetgear / raw SOAP).
  - `WebUiTransport` adapter (the XSRF/`.cgi` form path).
- `SecretStore` — fetch the admin password.
  - `KeychainSecretStore` (current), `EnvSecretStore`, future
    file/1Password/libsecret.
- `ModelCatalog` — load profiles, resolve a router → profile (by
  model id / detection).

### Driving adapter

- The **MCP server** is the primary adapter. Each MCP tool maps to a
  capability call into the core. Tool list is derived from the resolved
  model's enabled capabilities, so an unsupported-model session exposes
  only what's safe.

## Model Profile format (the unit agents produce)

One declarative file per model (YAML proposed; builder may pick the
serialization). Sketch:

```yaml
model: MR80
firmware_tested: ["1.1.8.20_3.1.112"]
transport_defaults:
  soap: { host: 192.168.1.1, port: 443, ssl: true }
capabilities:
  list_devices:
    kind: read
    mechanism: soap
    action: GetAttachDevice
    tier: 1
  forward_port:
    kind: write
    mechanism: soap
    service: WANIPConnection
    action: AddPortMapping
    tier: 1
    params:                      # firmware-mined quirk map
      NewEnabled: "1"            # the real enable flag
      NewPortMappingAdd: null    # dead field — documented, not sent
    writes_table: upnp_dynamic   # NOT the static UI table
    notes: "Static Port-Forwarding UI table is a separate mechanism."
  rename_device:
    kind: write
    mechanism: soap
    action: SetDeviceNameIconByMAC
    tier: 1
    params:
      NewDeviceNameIconMac: "<mac>"   # lowercase 'c'; 17-char colon or 12-char bare
      NewDeviceCustomName: "<name<=64>"
      NewDeviceIconChoice: "<int 0-256>"
```

The profile carries, per capability: mechanism, action/page, the quirk
param map, which table/side-effect it hits, the verification tier, and a
pointer to the mining evidence. This is exactly what a firmware-mining
agent can emit, and what a reviewer needs to promote Tier 0 → Tier 1.

## Contribution workflow (how the catalog scales)

1. Agent fetches a model's firmware from Netgear.
2. Agent unpacks + mines write handlers (REA/objdump), emits a Tier-0
   profile + a validation plan (what to run, what to read back).
3. Reads can go live immediately at Tier 0.
4. An owner of that model (or a lab unit) runs the validation plan;
   confirmed writes are promoted to Tier 1 and enabled.
5. Profile + evidence are committed; the model appears as supported.

## Decisions made here (my calls, flag if wrong)

- Serialization: YAML for profiles (human-diffable, agent-writable).
- Reads at Tier 0 are enabled; writes at Tier 0 are disabled by default.
- Repo stays Python and builds on the existing server rather than a
  rewrite; the current single-file server becomes the MCP driving adapter
  over the new core.
- Open-source name: renaming `nighthawk-mcp` -> `netgear-mcp` (decided).
  Hosting location still open (GitHub org/owner).

## Left to the builder

- Final profile schema fields and validation.
- Model-detection mechanism (how a running router resolves to a profile).
- Test-harness shape for the validation plans.
- Whether truly weird capabilities need an escape hatch (small per-model
  Python) vs. pure declarative data.


## Builder-review resolutions (calls made after cold review)

A fresh engineer read this doc cold. Resolutions to the gaps they found:

1. **Scope of the first build (flagged to owner).** This unit delivers
   the **reference re-architecture**: the hex core + ports/adapters + the
   MCP driving adapter, with the **MR80 as the one fully-worked Tier-1
   profile**. The firmware-mining pipeline and the other models' profiles
   are a **separate follow-on track** the agent workforce runs against the
   finished core — not built here. (Owner may override the boundary.)

2. **MR80 hardware & grandfathering.** Hardware is available — it is the
   owner's own router, so MR80 Tier-1 confirmation is reachable in this
   work. The writes that already work today via `pynetgear` (QoS, guest
   Wi-Fi, access control, traffic meter, reboot) are **re-confirmed once**
   against the live router after being re-expressed as profile
   capabilities, then marked Tier 1. `forward_port` and `rename_device`
   are net-new writes (firmware-mined) and must be confirmed before they
   ship enabled.

3. **How a quirk param-map executes.** The transport port supports two
   write mechanisms, chosen per capability by a `mechanism` field:
   - `pynetgear_method` — wraps an existing typed `pynetgear` call (how
     the current working writes run; no reimplementation needed).
   - `soap_raw` — builds the SOAP envelope directly from the quirk param
     map (needed for mined writes like `AddPortMapping`/
     `SetDeviceNameIconByMAC` that pynetgear doesn't expose). Building
     this raw-SOAP writer is a core component of this unit.
   A third, `web_ui`, covers form-based settings via the existing XSRF/
   `.cgi` path.

4. **One router per process; tool exposure.** The server resolves a
   **single router at startup** (host from config) to one profile; no
   multi-router juggling. Preferred exposure: register only the resolved
   profile's enabled capabilities as tools. If `mcp` 2.x can't register
   tools dynamically, fall back to a small fixed set of dispatch tools
   (`list_capabilities`, `read_capability`, `write_capability`) plus the
   existing named reads. Builder picks based on what the library allows.

5. **Reads are a shared base, not copied per model.** Profiles are
   **layered**: a Netgear-common read base (the portable
   `urn:NETGEAR-ROUTER` reads) is inherited, and each model's profile adds
   or overrides. This is what makes "minimal per-model effort" true. The
   flat sample above is illustrative; the real schema has inheritance.

6. **Evidence provenance — no firmware or decompiled code in the repo
   (flagged to owner).** Committed "evidence" is a **reference + a
   reproduction recipe**: firmware version string, a hash/URL pointer to
   the Netgear-hosted firmware, and the steps/offsets to reproduce the
   finding — **never** firmware blobs or pasted decompiled listings. This
   keeps the public repo clear of Netgear's copyrighted material while
   staying auditable.
