"""SOAP transport: runs pynetgear methods and raw SOAP actions against the router."""

import re
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape

from pynetgear import Netgear

from netgear_mcp.core.engine import RouterTransport
from netgear_mcp.core.model import CapabilitySpec, Kind, Mechanism
from netgear_mcp.ports.secrets import SecretStore

_SOAP_BODY = "{http://schemas.xmlsoap.org/soap/envelope/}Body"
_PLACEHOLDER = re.compile(r"^<([A-Za-z_]\w*)>$")
# pynetgear param templates may carry a transform: "<name|transform>".
# The transform group is permissive (\w+) so a mistyped name is caught by the
# explicit unknown-transform check rather than degrading to a literal value.
_PY_PLACEHOLDER = re.compile(r"^<([A-Za-z_]\w*)(?:\|(\w+))?>$")
_HEX12 = re.compile(r"[0-9A-F]{12}")

_TRUEISH = {"true", "t", "yes", "y", "1", "on"}
_FALSEISH = {"false", "f", "no", "n", "0", "off", ""}


def resolve_params(params: dict[str, str | None], args: dict) -> dict[str, str]:
    """Substitute `<name>` placeholders from args.

    Keys whose value is None (declared dead fields) or whose placeholder resolves
    to None/missing are dropped entirely, never sent as empty strings.
    """
    out: dict[str, str] = {}
    for key, value in params.items():
        if value is None:
            continue
        match = _PLACEHOLDER.match(value)
        if match:
            value = args.get(match[1])
            if value is None:
                continue
        out[key] = str(value)
    return out


def normalize_mac(mac: str, style: str) -> str:
    """Return a MAC as 'AA:BB:CC:DD:EE:FF' (style 'colon') or 'AABBCCDDEEFF' ('bare')."""
    bare = re.sub(r"[:\-.]", "", str(mac).strip()).upper()
    if not _HEX12.fullmatch(bare):
        raise ValueError(f"not a valid MAC address (need 12 hex digits): {mac!r}")
    if style == "colon":
        return ":".join(bare[i : i + 2] for i in range(0, 12, 2))
    if style == "bare":
        return bare
    raise ValueError(f"unknown MAC style: {style!r}")


def _to_bool(value) -> bool:
    """Interpret a Python bool, int, or boolish string as a boolean."""
    if isinstance(value, bool):
        return value
    if isinstance(value, int):
        return bool(value)
    token = str(value).strip().lower()
    if token in _TRUEISH:
        return True
    if token in _FALSEISH:
        return False
    raise ValueError(f"cannot interpret {value!r} as a boolean")


# Transforms available to pynetgear param templates as "<name|transform>".
_ARG_TRANSFORMS = {
    "mac_colon": lambda v: normalize_mac(v, "colon"),
    "allow_block": lambda v: "Allow" if _to_bool(v) else "Block",
}

_LAN_MAC_RE = re.compile(r"<NewLANMACAddress>(.*?)</NewLANMACAddress>", re.S)


def _source_router_lan_mac(client, args, cache) -> str:
    """Read the router's own LAN MAC, for self-referential writes (e.g. rename_router)."""
    text = cache.get("lan_getinfo")
    if text is None:
        _, resp = client._make_request("LANConfigSecurity:1", "GetInfo", check=False)
        text = cache["lan_getinfo"] = getattr(resp, "text", "") or ""
    match = _LAN_MAC_RE.search(text)
    if not match or not match[1].strip():
        raise RuntimeError("could not read router LAN MAC for a sourced argument")
    return normalize_mac(match[1].strip(), "colon")


def _source_mac_colon(client, args, cache) -> str:
    """Normalize the caller's `mac` argument to colon form (raw-SOAP path has no transforms)."""
    if args.get("mac") is None:
        raise ValueError("mac: missing required argument")
    return normalize_mac(args["mac"], "colon")


def _attached_device_block(client, args, cache) -> str:
    """The <Device> record (raw XML) for the caller's `mac`, read once per call and cached."""
    mac = _source_mac_colon(client, args, cache)
    block = cache.get(("device", mac))
    if block is None:
        _, resp = client._make_request("DeviceInfo:1", "GetAttachDevice2", check=False)
        text = getattr(resp, "text", "") or ""
        for candidate in re.findall(r"<Device>(.*?)</Device>", text, re.S):
            m = re.search(r"<MAC>(.*?)</MAC>", candidate, re.S)
            if m and m[1].strip().upper() == mac:
                block = candidate
                break
        if block is None:
            raise RuntimeError(f"no attached device with MAC {mac}")
        cache[("device", mac)] = block
    return block


def _device_field(client, args, cache, tag: str) -> str:
    block = _attached_device_block(client, args, cache)
    m = re.search(rf"<{tag}>(.*?)</{tag}>", block, re.S)
    if not m:
        raise RuntimeError(f"attached device is missing field {tag!r}")
    return m[1].strip()


# Values resolved from the router at execution time, named by a spec's `sourced` map.
# A sourced arg is filled from the router (optionally keyed by a caller arg such as `mac`),
# never passed straight through, so a self-referential or preserve-current-field write needs
# no caller-supplied value. Each source is fn(client, args, cache); cache de-dups reads per call.
_ARG_SOURCES = {
    "router_lan_mac": _source_router_lan_mac,
    "mac_colon": _source_mac_colon,
    "device_icon": lambda c, a, cache: _device_field(c, a, cache, "DeviceType"),
    "device_type_v2": lambda c, a, cache: _device_field(c, a, cache, "DeviceTypeV2"),
}


def resolve_pynetgear_args(params: dict[str, str | None], args: dict) -> dict:
    """Map caller args onto a pynetgear method's kwargs.

    A ``"<name>"`` template substitutes ``args[name]`` and preserves its type
    (pynetgear coerces bool/str itself); ``"<name|transform>"`` runs the named
    transform first. Any other string is a literal kwarg value. Unlike the raw
    SOAP path, a referenced write argument that is missing or None is an error,
    never a silently dropped field.

    These are WRITE/required-arg semantics: every placeholder is mandatory. Only
    pynetgear WRITE capabilities currently declare params, so this is never a
    read path today. A future parameterized read that needs an OPTIONAL arg must
    not route through here (it would raise on omission); use ``resolve_params``'
    drop-on-missing behavior for that case instead.
    """
    out: dict = {}
    for key, template in params.items():
        if template is None:
            continue
        match = _PY_PLACEHOLDER.match(str(template))
        if not match:
            out[key] = template
            continue
        name, transform = match[1], match[2]
        if name not in args or args[name] is None:
            raise ValueError(f"{key}: missing required argument {name!r}")
        value = args[name]
        if transform:
            fn = _ARG_TRANSFORMS.get(transform)
            if fn is None:
                raise ValueError(f"{key}: unknown transform {transform!r}")
            value = fn(value)
        out[key] = value
    return out


def _xml_to_value(el: ET.Element):
    """Leaf -> text; element with children -> dict, repeated child tags -> list."""
    children = list(el)
    if not children:
        return (el.text or "").strip()
    out: dict = {}
    for child in children:
        value = _xml_to_value(child)
        if child.tag in out:
            if not isinstance(out[child.tag], list):
                out[child.tag] = [out[child.tag]]
            out[child.tag].append(value)
        else:
            out[child.tag] = value
    return out


class SoapTransport(RouterTransport):
    def __init__(self, host: str, secrets: SecretStore, netgear_factory=Netgear):
        self._host = host
        self._secrets = secrets
        self._factory = netgear_factory
        self._cached = None

    def _client(self):
        if self._cached is None:
            client = self._factory(
                password=self._secrets.password(), host=self._host, user="admin", port=443, ssl=True
            )
            if not client.login_try_port():
                raise RuntimeError("SOAP login to the router failed")
            self._cached = client
        return self._cached

    def _apply_sources(self, spec: CapabilitySpec, args: dict) -> dict:
        """Fill args named in spec.sourced from the router itself (a read before the write).

        A sourced value always overrides any caller-supplied arg of the same name, so a
        self-referential write cannot be aimed at the wrong target. No sourced map means
        no router read, so the common path is untouched.
        """
        if not spec.sourced:
            return args
        client = self._client()
        out = dict(args)
        cache: dict = {}
        for arg_name, source in spec.sourced.items():
            fn = _ARG_SOURCES.get(source)
            if fn is None:
                raise ValueError(f"{arg_name}: unknown arg source {source!r}")
            out[arg_name] = fn(client, args, cache)
        return out

    def execute(self, spec: CapabilitySpec, args: dict) -> dict:
        args = self._apply_sources(spec, args)
        match spec.mechanism:
            case Mechanism.PYNETGEAR_METHOD:
                return self._pynetgear(spec, args)
            case Mechanism.SOAP_RAW:
                return self._soap_raw(spec, args)
        raise ValueError(f"SoapTransport cannot execute mechanism {spec.mechanism}")

    def _pynetgear(self, spec: CapabilitySpec, args: dict) -> dict:
        kwargs = resolve_pynetgear_args(spec.params, args) if spec.params else dict(args)
        result = getattr(self._client(), spec.pynetgear_method)(**kwargs)
        if result is None:
            raise RuntimeError(f"Router rejected or did not answer: {spec.pynetgear_method}")
        if spec.kind is Kind.READ:
            # For a read, a boolean IS the answer (e.g. guest Wi-Fi off == False).
            return {"result": result}
        # pynetgear writes return True on success and False on rejection.
        if result is False:
            raise RuntimeError(f"Router rejected or did not answer: {spec.pynetgear_method}")
        return {"ok": True} if result is True else {"result": result}

    def _soap_raw(self, spec: CapabilitySpec, args: dict) -> dict:
        service, action = spec.service, spec.action
        params = {k: escape(v) for k, v in resolve_params(spec.params, args).items()}
        client = self._client()
        if spec.kind is Kind.WRITE:
            if not client.config_start():
                raise RuntimeError(f"could not start config session for {service} {action}")
            try:
                _, resp = client._make_request(service, action, params or None, check=False)
            finally:
                client.config_finish()
        else:
            _, resp = client._make_request(service, action, params or None, check=False)
        text = getattr(resp, "text", "") or ""
        code = re.search(r"<ResponseCode>(\d+)</ResponseCode>", text)
        if not code or int(code[1]) != 0:
            raise RuntimeError(
                f"{service} {action} failed (ResponseCode {code[1] if code else 'missing'})"
            )
        try:
            body = ET.fromstring(text).find(_SOAP_BODY)
            node = next(el for el in body if el.tag.endswith(action + "Response"))
        except (ET.ParseError, StopIteration, TypeError) as e:
            raise RuntimeError(f"Could not parse {service} {action} response: {e}") from e
        value = _xml_to_value(node)
        return value if isinstance(value, dict) else {"value": value}
