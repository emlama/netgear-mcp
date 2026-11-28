# Contributing

Thanks for helping! netgear-mcp is experimental, and most of the useful work is **checking that it works on more router models**. You can help without writing any code.

## How issues get worked on

1. **You open an issue** from one of the templates: *Router compatibility report*, *Bug report*, or *Feature request*.
2. **Automated triage** (Claude) labels it within a few minutes and replies with the next step, usually asking for anything that's missing. The triage bot can only label and comment. It can't change code.
3. **A maintainer reviews it.** When it's actionable, they either fix it themselves or hand it to the fix agent by adding the `claude:fix` label.
4. **The fix agent** (Claude) opens a pull request linked to your issue. CI runs the full test suite.
5. **A maintainer reviews and merges.** Nothing merges without a human.
6. **If the fix needs your router** to confirm a write, the issue gets `needs-hardware` and someone will ask you to run a specific, safe test.

Labels you'll see:

| Label | Meaning |
|---|---|
| `needs-triage` | Not looked at yet |
| `needs-info` | Waiting on details from the reporter |
| `needs-hardware` | Needs someone with that router to run a test |
| `ready` | Actionable |
| `claude:fix` | Handed to the fix agent (maintainers only) |

## Reporting your router (the most useful contribution)

Run the read-only diagnostic and paste the output into a *Router compatibility report*:

```sh
NETGEAR_MODEL=<your-model> uvx --from git+https://github.com/emlama/netgear-mcp netgear-mcp diagnose
```

It never changes a setting. The report shows the model, the firmware, and which reads pass, by field name only. No values are included. Check it before pasting anyway.

## Confirming a write on your model

Writes are enabled per model only after a live test (see "Verification tiers" in the README). To confirm one safely:

1. Read the current value, e.g. ask Claude whether guest Wi-Fi is on.
2. Set it to **the same value** (a no-op), and include the router's response.
3. Read it back and check that nothing changed.
4. Post the write, your firmware version, and the results in your model's issue.

Don't test `reboot` unless you're fine with a 1–2 minute outage.

## Developing

```sh
uv sync --group dev
uv run pytest
```

- Read `CLAUDE.md`. Its rules apply to human contributors too, especially "no real MACs, SSIDs or serials in fixtures" and "no Tier-1 without live evidence".
- Model-specific behavior goes in `netgear_mcp/profiles/<model>.yaml`, not in code.
- Every behavior change needs a test. CI must pass.
