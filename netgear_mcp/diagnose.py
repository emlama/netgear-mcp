"""`netgear-mcp diagnose`: a read-only compatibility report users paste into an issue.

Runs every READ capability for the selected profile (never a write) and prints a
Markdown report of which reads work. The report contains NO router values except an
allowlist (model name, firmware version): results are summarized by shape (field
names / item counts), and error text is scrubbed of IP and MAC addresses.
"""

import re
import sys
from collections.abc import Callable
from pathlib import Path

from netgear_mcp.adapters.file_catalog import FileModelCatalog, UnknownModelError
from netgear_mcp.core.engine import CapabilityEngine, RouterTransport
from netgear_mcp.core.model import Kind, ModelProfile

BASE_PROFILE = "_netgear_base"
# The only router values allowed into the report. Everything else is shape-only.
SAFE_INFO_KEYS = ("ModelName", "Firmwareversion", "DeviceMode", "Description")

_IPV4 = re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")
_MAC = re.compile(r"(?i)\b(?:[0-9a-f]{2}[:-]){5}[0-9a-f]{2}\b|\b[0-9a-f]{12}\b")


def scrub(text: str) -> str:
    """Remove IP and MAC addresses from free text (e.g. exception messages)."""
    return _MAC.sub("<mac>", _IPV4.sub("<ip>", text))


def shape(value) -> str:
    """Describe a result without revealing any of its values."""
    if value is None:
        return "no data (None)"
    if isinstance(value, dict):
        inner = value.get("result") if set(value) == {"result"} else value
        if inner is not value:
            return shape(inner)
        return f"fields: {', '.join(sorted(map(str, value)))}" if value else "empty object"
    if isinstance(value, (list, tuple)):
        return f"{len(value)} item(s)"
    if isinstance(value, bool):
        return "boolean"
    return type(value).__name__


def _unwrap(value):
    if isinstance(value, dict) and set(value) == {"result"}:
        return value["result"]
    return value


def resolve_profile(catalog: FileModelCatalog, model: str | None) -> tuple[ModelProfile, str]:
    """Return (profile, note). Unknown or unset models fall back to the generic base reads."""
    if model:
        try:
            return catalog.load(model), f"profile `{model}`"
        except UnknownModelError:
            return catalog.load(BASE_PROFILE), f"no profile for `{model}`; used the generic base reads"
    return catalog.load(BASE_PROFILE), "no NETGEAR_MODEL set; used the generic base reads"


def run_reads(profile: ModelProfile, transport: RouterTransport) -> list[dict]:
    engine = CapabilityEngine(profile, transport)
    rows = []
    for cid, spec in sorted(profile.enabled_capabilities().items()):
        if spec.kind is not Kind.READ:  # diagnose never writes
            continue
        try:
            value = engine.execute(cid)
            ok = _unwrap(value) is not None
            rows.append({"id": cid, "ok": ok, "detail": shape(value), "value": value})
        except Exception as exc:  # report every failure, keep going
            rows.append({"id": cid, "ok": False, "detail": scrub(f"{type(exc).__name__}: {exc}")[:200]})
    return rows


def safe_info(rows: list[dict]) -> dict:
    info = next((r.get("value") for r in rows if r["id"] == "info" and r["ok"]), None)
    info = _unwrap(info)
    if not isinstance(info, dict):
        return {}
    return {k: str(info[k]) for k in SAFE_INFO_KEYS if info.get(k) not in (None, "")}


def render(rows: list[dict], note: str, info: dict, known_models: set[str], version: str) -> str:
    passed = sum(r["ok"] for r in rows)
    model_name = info.get("ModelName", "unknown")
    suggested = model_name.lower().replace(" ", "")
    lines = [
        "## netgear-mcp diagnose report",
        "",
        f"- netgear-mcp version: {version}",
        f"- Router model (reported): {model_name}",
        f"- Firmware (reported): {info.get('Firmwareversion', 'unknown')}",
    ]
    lines += [f"- {k}: {v}" for k, v in info.items() if k not in ("ModelName", "Firmwareversion")]
    lines += [
        f"- Profile: {note}",
        f"- Matching profile in catalog: {'yes (`' + suggested + '`)' if suggested in known_models else 'no'}",
        f"- Reads passing: {passed}/{len(rows)}",
        "",
        "| read | result | detail |",
        "|---|---|---|",
    ]
    lines += [f"| `{r['id']}` | {'pass' if r['ok'] else 'FAIL'} | {r['detail']} |" for r in rows]
    if rows and passed == 0:
        lines += ["", "_Every read failed. Check NETGEAR_HOST and the admin password, and log out of the router's web UI (it allows one admin session)._"]
    lines += ["", "_Values are omitted by design: only field names, counts, model and firmware are shown._"]
    return "\n".join(lines)


def diagnose(
    profiles_dir: Path,
    model: str | None,
    make_transport: Callable[[str], RouterTransport],
    version: str,
) -> str:
    catalog = FileModelCatalog(profiles_dir)
    profile, note = resolve_profile(catalog, model)
    rows = run_reads(profile, make_transport(model or "router"))
    known = {p.stem for p in profiles_dir.glob("*.yaml") if not p.stem.startswith("_")}
    return render(rows, note, safe_info(rows), known, version)


def main(make_transport: Callable[[str], RouterTransport], profiles_dir: Path, model: str | None) -> int:
    from importlib.metadata import PackageNotFoundError, version

    try:
        ver = version("netgear-mcp")
    except PackageNotFoundError:
        ver = "unknown"
    print(diagnose(profiles_dir, model, make_transport, ver))
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit("Run via: netgear-mcp diagnose")
