"""Web-UI transport: reads admin pages and submits their forms for settings SOAP can't reach."""

import re
from html.parser import HTMLParser

import requests

from netgear_mcp.core.engine import RouterTransport
from netgear_mcp.core.model import CapabilitySpec, Mechanism
from netgear_mcp.ports.secrets import SecretStore

_ROW = re.compile(r'^\s*(?:var\s+)?([A-Za-z_]+Array\d+)\s*=\s*"([^"]*)"', re.M)
_TOKEN = re.compile(r"id=[0-9a-fA-F]+")
_ATTEMPTS = 3


class _FormState(HTMLParser):
    """Collect the current value of every named field in the page's forms."""

    def __init__(self):
        super().__init__()
        self.fields: dict[str, str | list[str]] = {}
        self.actions: list[str] = []
        self.unchecked: set[str] = set()
        self._select: str | None = None

    def _put(self, name, value):
        self.unchecked.discard(name)
        prev = self.fields.get(name)
        if prev is None:
            self.fields[name] = value
        elif isinstance(prev, list):
            prev.append(value)
        else:
            self.fields[name] = [prev, value]

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        name = a.get("name")
        if tag == "form" and a.get("action"):
            self.actions.append(a["action"])
        elif tag == "input" and name:
            kind = (a.get("type") or "text").lower()
            if kind in ("button", "submit", "reset"):
                return
            if kind in ("radio", "checkbox"):
                if "checked" in a:
                    self._put(name, a.get("value", "on"))
                elif kind == "checkbox":
                    if name not in self.fields:
                        self.unchecked.add(name)
                    self.fields.setdefault(name, "")
            else:
                self._put(name, a.get("value", ""))
        elif tag == "select" and name:
            self._select = name
            self.fields.setdefault(name, "")
        elif tag == "option" and self._select and "selected" in a:
            self.fields[self._select] = a.get("value", "")

    def handle_endtag(self, tag):
        if tag == "select":
            self._select = None


class WebUiTransport(RouterTransport):
    def __init__(self, host: str, secrets: SecretStore, session_factory=requests.Session):
        self._host = host
        self._secrets = secrets
        self._session_factory = session_factory
        self._session = None

    def _web(self):
        if self._session is None:
            session = self._session_factory()
            session.auth = ("admin", self._secrets.password())
            self._session = session
        return self._session

    def _get(self, page: str) -> str:
        """GET an admin page, handling Netgear's 401-then-retry XSRF cookie dance."""
        session = self._web()
        status = None
        for _ in range(_ATTEMPTS):
            r = session.get(f"http://{self._host}/{page}", timeout=15)
            status = r.status_code
            if status == 200 and "multi_login" not in r.url:
                return r.content.decode("utf-8", errors="replace")
        raise RuntimeError(f"Could not load {page} (HTTP {status}). Another admin session may be open.")

    def execute(self, spec: CapabilitySpec, args: dict) -> dict:
        if spec.mechanism is not Mechanism.WEB_UI:
            raise ValueError(f"WebUiTransport cannot run {spec.mechanism.value} capabilities")
        if not spec.page:
            raise ValueError(f"Capability {spec.id} has no web page")
        html = self._get(spec.page)
        form = _FormState()
        form.feed(html)
        if not args:
            return {
                "page": spec.page,
                "submits_to": [_TOKEN.sub("id=<session>", action) for action in form.actions],
                "fields": form.fields,
                "rows": dict(_ROW.findall(html)),
            }
        action = next((a for a in form.actions if _TOKEN.search(a)), None)
        if action is None:
            raise RuntimeError(f"No .cgi submit action found on {spec.page}")
        unknown = sorted(set(args) - set(form.fields))
        if unknown:
            raise ValueError(f"Unknown field(s) for {spec.page}: {', '.join(unknown)}")
        # Browsers omit unchecked checkboxes from a POST; do the same unless args sets one.
        body = {k: v for k, v in form.fields.items() if k not in form.unchecked}
        r = self._web().post(f"http://{self._host}/{action}", data={**body, **args}, timeout=15)
        if r.status_code != 200:
            raise RuntimeError(f"Router rejected the {spec.page} update (HTTP {r.status_code})")
        return {"page": spec.page, "submitted": sorted(args)}
