# netgear-mcp

An [MCP](https://modelcontextprotocol.io) server that lets Claude (or any MCP client) read and change settings on NETGEAR routers. You can check who's on the network, block a device, toggle guest Wi-Fi or run a speed test by asking, without going through the router's web UI.

> **Unofficial.** This project is not affiliated with, endorsed by, or supported by NETGEAR. "NETGEAR", "Nighthawk" and "Orbi" are trademarks of NETGEAR, Inc. Use at your own risk. Changing router settings can drop your connection.

## What it can do

The server loads one **model profile** at startup and exposes that profile's *enabled* capabilities as MCP tools.

**Reads (all 115 supported models):** attached devices, mesh satellites, router/system info, WAN/LAN info and link status, 2.4/5 GHz Wi-Fi settings, guest-network state, WPS, access-control / parental-controls / QoS status, traffic meter and usage, speed-test results, port-forwarding rules, NTP / time zone / uptime, remote management, and the system log.

**Writes (live-confirmed on the MR80 only):**

| Tool | What it does |
|---|---|
| `set_device_access` | Allow or block a device by MAC |
| `set_access_control` | Turn the block-list feature on/off |
| `set_parental_controls` | Turn parental controls on/off |
| `set_guest_wifi_2g` / `set_guest_wifi_5g` | Turn the guest networks on/off (restarts the radios, 30–60 s drop) |
| `set_qos` | Turn QoS on/off |
| `set_traffic_meter` | Turn the traffic meter on/off |
| `run_speed_test` | Start an internet speed test |
| `rename_device` | Rename an attached device (keeps its icon) |
| `rename_router` | Rename the router itself |
| `reboot` | Reboot the router (~1–2 min outage) |

Every write needs `confirm=true`, so a client can't change anything by accident. Reads redact secrets (Wi-Fi keys, etc.) unless you pass `reveal_secrets=true`.

See [docs/supported-models.md](docs/supported-models.md) for the full model list.

## Verification tiers

Capabilities come from pynetgear, community reverse-engineering, and disassembling NETGEAR firmware. Each one carries a tier:

- **Tier-0**: known but **not** confirmed against real hardware. Shipped **disabled** and never registered as a tool.
- **Tier-1**: confirmed live against a real router. **Enabled.**

Reads use the standard NETGEAR SOAP API, which works the same way across the lineup, so every model gets the read set. Writes are per-model and only turn on once someone confirms them on that model. Today that's the MR80 only. If you own another model, please help confirm writes for it (see [Contributing](#contributing)).

Known gap: `forward_port` (adding a port-forward rule) stays Tier-0. The SOAP call returns success but the firmware never persists the rule. Details are in [docs/dev/plans/mr80-validation-log.md](docs/dev/plans/mr80-validation-log.md).

## Install

Requires Python 3.12+ and [uv](https://docs.astral.sh/uv/).

**1. Store your router admin password.**

On macOS, use the Keychain (the default):

```sh
security add-generic-password -a admin -s netgear-mr80 -w   # prompts for the password
```

The service name is `netgear-<model>`. On Linux and Windows, use the env store instead (see Configuration).

**2. Register the server with your MCP client.** For Claude Code:

```sh
claude mcp add netgear -s user \
  -e NETGEAR_MODEL=mr80 \
  -- uvx --from git+https://github.com/emlama/netgear-mcp netgear-mcp
```

Or from a local checkout:

```sh
git clone https://github.com/emlama/netgear-mcp && cd netgear-mcp
uv sync
claude mcp add netgear -s user -e NETGEAR_MODEL=mr80 -- uv run --directory "$PWD" netgear-mcp
```

For Claude Desktop, add the equivalent `command`/`args`/`env` entry to `claude_desktop_config.json`.

## Configuration

| Variable | Default | Purpose |
|---|---|---|
| `NETGEAR_HOST` | `192.168.1.1` | Router address |
| `NETGEAR_MODEL` | `mr80` | Model profile to load (file name in `netgear_mcp/profiles/`) |
| `NETGEAR_SECRET_STORE` | `keychain` | `keychain` (macOS) or `env` |
| `NETGEAR_USER` | `admin` | Admin account name (keychain store) |
| `NETGEAR_KEYCHAIN_SERVICE` | `netgear-<model>` | Keychain service name (keychain store) |
| `NETGEAR_PASSWORD_ENV` | `NETGEAR_ROUTER_PASSWORD` | Name of the env var that holds the password (env store) |

The legacy `NIGHTHAWK_HOST`, `NIGHTHAWK_USER` and `NIGHTHAWK_KEYCHAIN_SERVICE` names still work as fallbacks.

Env-store example:

```sh
claude mcp add netgear -s user \
  -e NETGEAR_MODEL=r7000 -e NETGEAR_SECRET_STORE=env -e NETGEAR_ROUTER_PASSWORD='…' \
  -- uvx --from git+https://github.com/emlama/netgear-mcp netgear-mcp
```

## Notes and caveats

- The router allows **one admin session at a time**. Using the server can log out an open web-UI session, and the other way round.
- The router uses a self-signed certificate, so TLS verification is off for the router connection. Run this only on a network you trust.
- Toggling guest Wi-Fi restarts the radios.

## Architecture

The server follows a hexagonal (ports and adapters) design:

- **Core:** a capability engine that gates writes (tier + `confirm`) and redacts secrets.
- **Ports/adapters:** a SOAP transport (pynetgear methods plus a raw-envelope writer for firmware-specific actions), a web-UI transport, Keychain and env secret stores, and a YAML model catalog.
- **Profiles:** `_netgear_base.yaml` holds the portable reads. Each `<model>.yaml` inherits from it and adds that model's writes and quirks.
- **MCP server:** resolves one profile at startup and registers only its enabled capabilities.

The design spec is [docs/dev/specs/2026-11-18-netgear-router-mcp-design.md](docs/dev/specs/2026-11-18-netgear-router-mcp-design.md).

## Contributing

The most valuable contribution is **confirming writes on a model other than the MR80**:

1. Copy the MR80 write specs into your model's profile at `tier: 0`.
2. Run each write as a **no-op**: set a value to what it already is, then read it back to check it didn't change.
3. If the router accepts the call (ResponseCode `000`) and the state reads back correctly, promote the write to `tier: 1` and record the firmware version in `firmware_tested`.
4. Open a PR with your model, firmware version, and what you ran.

Development:

```sh
uv sync --group dev
uv run pytest
```

## License

[MIT](LICENSE)
