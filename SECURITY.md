# Security policy

netgear-mcp can change settings on a home router, so security reports matter.

## Reporting a vulnerability

Please report privately through [GitHub security advisories](https://github.com/emlama/netgear-mcp/security/advisories/new). Don't open a public issue.

Useful reports include, for example:

- a way to run a write without `confirm=true`, or to run a Tier-0 (unverified) write,
- secrets (passwords, Wi-Fi keys) that leak through tool output or the `diagnose` report despite redaction,
- prompt-injection paths that let router data or issue text make the server or the repo's automation do something it shouldn't.

This is a hobby project with no SLA, but security reports get looked at first.

## Scope notes

- The router connection uses the router's self-signed certificate without verification. That's a known, documented limitation, so run netgear-mcp only on a network you trust.
- The router password comes from the macOS Keychain or an environment variable you set. It is never written to disk by this project.
