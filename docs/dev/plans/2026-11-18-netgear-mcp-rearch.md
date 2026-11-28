# netgear-mcp Reference Re-architecture Implementation Plan


**Goal:** Re-architect the single-model Nighthawk MR80 MCP server into a hexagonal, catalog-driven core (ports + adapters) with the MR80 as the one fully-worked, live-confirmed (Tier-1) model.

**Architecture:** A pure core (Capability, ModelProfile, CapabilityEngine) depends on three ports — `RouterTransport`, `SecretStore`, `ModelCatalog` — implemented by swappable adapters (SOAP, web-UI, Keychain/Env, file-based YAML catalog). The MCP server is the driving adapter: it resolves one router to one layered profile at startup and exposes only that profile's *enabled* capabilities. Reads are portable and shared via a Netgear-common base profile; writes are per-model, quirk-mapped, and gated by a verification tier so unverified (Tier-0) writes can never execute.

**Tech Stack:** Python ≥3.12, `mcp[cli]` ≥2.3.0 (`MCPServer`), `pynetgear` ≥0.10.10, `requests`, PyYAML; `pytest` for tests.

**Spec:** `docs/dev/specs/2026-11-18-netgear-router-mcp-design.md`

## Global Constraints

- Python ≥3.12; `mcp[cli]>=2.3.0` (import `from mcp.server.mcpserver import MCPServer`); `pynetgear>=0.10.10`; `requests>=2.34.2`; add `pyyaml>=6` for profile loading.
- Package name / project rename: `nighthawk-mcp` → `netgear-mcp`. New code lives under a `netgear_mcp/` package; `profiles/` holds YAML.
- Every **write** capability previews unless `confirm=True`; the preview names exactly what would change and does nothing else.
- **Tier-0 (firmware-mined, not live-confirmed) writes ship disabled** and are refused even with `confirm=True`. Only **Tier-1 (live-confirmed)** writes may execute.
- Secret-looking fields are redacted in all read output unless `reveal_secrets=True` is explicitly set.
- The admin password is never written to disk and never sent to any external service; it is fetched from a `SecretStore` on demand.
- Process the whole dataset — never sample, never `.limit()`, never truncate device/row lists.
- Reads are a shared base inherited by every model; a model profile adds or overrides, it does not re-list the base.

## Review Focus

1. **A Tier-0 write must never execute, even with `confirm=True`.** The central anti-goal (shipping a silent-no-op/unverified write under a "supported" label). Test owned by Task 3 (engine).
2. **`soap_raw` must omit `null` quirk params entirely, not send them as empty strings.** The `NewPortMappingAdd: null` dead-field trap — sending it empty could re-trigger the no-op behavior. Test owned by Task 5.
3. **Secret redaction must cover both raw-SOAP reads and web-UI reads** unless `reveal_secrets=True`; a Wi-Fi/admin password must not appear in default output. Test owned by Task 3 (redaction) and Task 6 (web UI).
4. **A malformed or wrong-case MAC for `rename_device` must be normalized or rejected, never silently sent wrong.** The `NewDeviceNameIconMac` quirk needs a strict 17-char-colon or 12-char-bare format. Test owned by Task 5.
5. **A second open admin session makes the web-UI login dance fail; it must surface a clear error, not hang or return garbage.** Test owned by Task 6.

---

### Task 1: Core data model (Capability, ModelProfile, enums)

**Files:**
- Create: `netgear_mcp/core/__init__.py`
- Create: `netgear_mcp/core/model.py`
- Test: `tests/core/test_model.py`

**Interfaces:**
- Consumes: nothing.
- Produces:
  - `class Kind(enum.Enum): READ; WRITE`
  - `class Mechanism(enum.Enum): PYNETGEAR_METHOD; SOAP_RAW; WEB_UI`
  - `class Tier(enum.IntEnum): FIRMWARE_MINED = 0; LIVE_CONFIRMED = 1`
  - `@dataclass(frozen=True) class CapabilitySpec` with fields: `id: str`, `kind: Kind`, `mechanism: Mechanism`, `tier: Tier`, `action: str | None = None`, `service: str | None = None`, `pynetgear_method: str | None = None`, `page: str | None = None`, `params: dict[str, str | None] = field(default_factory=dict)`, `writes_table: str | None = None`, `notes: str | None = None`, `evidence: str | None = None`.
  - `@dataclass(frozen=True) class ModelProfile` with fields: `model: str`, `firmware_tested: list[str]`, `transport_defaults: dict`, `capabilities: dict[str, CapabilitySpec]`; method `enabled_capabilities(self) -> dict[str, CapabilitySpec]` returning reads at any tier plus writes only at `Tier.LIVE_CONFIRMED`.

- [ ] **Step 1: Write the failing tests**

```python
def test_capabilityspec_defaults_empty_params():
    spec = CapabilitySpec(id="get_wifi", kind=Kind.READ, mechanism=Mechanism.SOAP_RAW, tier=Tier.LIVE_CONFIRMED)
    assert spec.params == {} and spec.action is None

def test_enabled_capabilities_includes_tier0_reads_excludes_tier0_writes():
    read0  = CapabilitySpec(id="r", kind=Kind.READ,  mechanism=Mechanism.SOAP_RAW, tier=Tier.FIRMWARE_MINED)
    write0 = CapabilitySpec(id="w0", kind=Kind.WRITE, mechanism=Mechanism.SOAP_RAW, tier=Tier.FIRMWARE_MINED)
    write1 = CapabilitySpec(id="w1", kind=Kind.WRITE, mechanism=Mechanism.SOAP_RAW, tier=Tier.LIVE_CONFIRMED)
    p = ModelProfile(model="X", firmware_tested=[], transport_defaults={}, capabilities={"r": read0, "w0": write0, "w1": write1})
    assert set(p.enabled_capabilities()) == {"r", "w1"}
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `pytest tests/core/test_model.py -v`
Expected: FAIL (ImportError / names not defined).

- [ ] **Step 3: Implement the enums and dataclasses in `netgear_mcp/core/model.py`** per the Interfaces block.

- [ ] **Step 4: Run tests to verify they pass**

Run: `pytest tests/core/test_model.py -v` → PASS.

- [ ] **Step 5: Commit**

```bash
git add netgear_mcp/core/ tests/core/test_model.py
git commit -m "feat(core): capability and model-profile data model"
```

---

### Task 2: Profile catalog + layering (base inherited, model overrides)

**Files:**
- Create: `netgear_mcp/ports/__init__.py`
- Create: `netgear_mcp/ports/catalog.py`
- Create: `netgear_mcp/adapters/__init__.py`
- Create: `netgear_mcp/adapters/file_catalog.py`
- Test: `tests/adapters/test_file_catalog.py`
- Test fixtures: `tests/fixtures/profiles/_netgear_base.yaml`, `tests/fixtures/profiles/demo.yaml`

**Interfaces:**
- Consumes: Task 1 (`CapabilitySpec`, `ModelProfile`, enums).
- Produces:
  - `class ModelCatalog(typing.Protocol)` with `def load(self, model_id: str) -> ModelProfile: ...`
  - `class FileModelCatalog(ModelCatalog)` constructed `FileModelCatalog(profiles_dir: Path, base_name: str = "_netgear_base")`; `load(model_id)` reads `<base>.yaml` then `<model_id>.yaml`, merging so a model capability id **replaces** the base capability of that id and new ids are **added**. `transport_defaults` shallow-merge, model wins. Raises `UnknownModelError(model_id)` when the model file is absent.

- [ ] **Step 1: Write failing tests** — base has `list_devices`(read) + `get_wifi`(read); `demo.yaml` adds `reboot`(write, tier 1) and overrides `get_wifi` with a different `action`.

```python
def test_model_inherits_base_capabilities():
    prof = FileModelCatalog(FIXTURES).load("demo")
    assert "list_devices" in prof.capabilities          # inherited
    assert prof.capabilities["reboot"].kind is Kind.WRITE  # added

def test_model_capability_overrides_base_same_id():
    prof = FileModelCatalog(FIXTURES).load("demo")
    assert prof.capabilities["get_wifi"].action == "Get5GInfo"   # overridden value from demo.yaml

def test_unknown_model_raises():
    with pytest.raises(UnknownModelError):
        FileModelCatalog(FIXTURES).load("nope")
```

- [ ] **Step 2: Run to verify fail** → `pytest tests/adapters/test_file_catalog.py -v`.

- [ ] **Step 3: Implement** `ModelCatalog` Protocol in `ports/catalog.py`, `FileModelCatalog` + `UnknownModelError` in `adapters/file_catalog.py`. Parse YAML into `CapabilitySpec` (map string enum names to `Kind`/`Mechanism`/`Tier`). Merge rule: `{**base_caps, **model_caps}` keyed by id.

- [ ] **Step 4: Run to verify pass.**

- [ ] **Step 5: Commit** `feat(catalog): file-backed layered model profiles`.

---

### Task 3: Capability engine (dispatch, write-gating, redaction)

**Files:**
- Create: `netgear_mcp/core/engine.py`
- Create: `netgear_mcp/core/redaction.py`
- Create: `netgear_mcp/core/errors.py`
- Test: `tests/core/test_engine.py`
- Test: `tests/core/test_redaction.py`

**Interfaces:**
- Consumes: Task 1 (`CapabilitySpec`, `ModelProfile`, enums).
- Produces:
  - `class RouterTransport(typing.Protocol)`: `def execute(self, spec: CapabilitySpec, args: dict) -> dict: ...` (one method; the adapter switches on `spec.mechanism` internally).
  - `class CapabilityError(Exception)`, `class UnknownCapabilityError(CapabilityError)`, `class UnverifiedWriteError(CapabilityError)`.
  - `def redact(value, reveal: bool) -> value` — recursively replaces dict values whose key matches `re.compile(r"key|passphrase|password|configfile|psk|secret|pwd|token", re.I)` with `"<redacted>"` unless `reveal`.
  - `class CapabilityEngine` constructed `CapabilityEngine(profile: ModelProfile, transport: RouterTransport)`; method `execute(self, capability_id: str, args: dict | None = None, confirm: bool = False, reveal_secrets: bool = False) -> dict`.
    - Unknown id → `UnknownCapabilityError`.
    - `Kind.READ` → call transport, apply `redact(result, reveal_secrets)`, return.
    - `Kind.WRITE` at `Tier.FIRMWARE_MINED` → `UnverifiedWriteError` (even if `confirm`).
    - `Kind.WRITE` at `Tier.LIVE_CONFIRMED`, `confirm=False` → `{"applied": False, "would_do": <notes or id+args>, "note": "Call again with confirm=True to apply."}`, no transport call.
    - `Kind.WRITE`, `Tier.LIVE_CONFIRMED`, `confirm=True` → call transport, return `{"applied": True, ...}`.

- [ ] **Step 1: Write failing tests** using a `FakeTransport` that records calls and returns a canned dict.

```python
def test_read_passes_through_and_redacts():
    eng = CapabilityEngine(profile_with_read, FakeTransport({"NewWPAPassphrase": "hunter2", "ssid": "net"}))
    out = eng.execute("get_wifi")
    assert out["NewWPAPassphrase"] == "<redacted>" and out["ssid"] == "net"

def test_write_without_confirm_previews_and_does_not_call_transport():
    t = FakeTransport({}); eng = CapabilityEngine(profile_tier1_write, t)
    out = eng.execute("reboot", confirm=False)
    assert out["applied"] is False and t.calls == []

def test_tier0_write_refused_even_with_confirm():
    t = FakeTransport({}); eng = CapabilityEngine(profile_tier0_write, t)
    with pytest.raises(UnverifiedWriteError):
        eng.execute("forward_port", args={...}, confirm=True)
    assert t.calls == []

def test_tier1_write_with_confirm_calls_transport():
    t = FakeTransport({"ok": True}); eng = CapabilityEngine(profile_tier1_write, t)
    out = eng.execute("reboot", confirm=True)
    assert out["applied"] is True and len(t.calls) == 1

def test_unknown_capability_raises():
    with pytest.raises(UnknownCapabilityError):
        CapabilityEngine(profile_with_read, FakeTransport({})).execute("nope")
```

- [ ] **Step 2: Run to verify fail.**
- [ ] **Step 3: Implement** `redaction.py`, `errors.py`, then `CapabilityEngine.execute` per Interfaces. Reveal-secrets reuses the Task-1 secret regex via `redaction.py` (single source).
- [ ] **Step 4: Run to verify pass.**
- [ ] **Step 5: Commit** `feat(core): capability engine with write-gating and redaction`.

---

### Task 4: SecretStore port + Keychain/Env adapters

**Files:**
- Create: `netgear_mcp/ports/secrets.py`
- Create: `netgear_mcp/adapters/keychain_secrets.py`
- Create: `netgear_mcp/adapters/env_secrets.py`
- Test: `tests/adapters/test_secrets.py`

**Interfaces:**
- Consumes: nothing.
- Produces:
  - `class SecretStore(typing.Protocol)`: `def password(self) -> str: ...`
  - `class EnvSecretStore(SecretStore)` constructed `EnvSecretStore(var: str)`; returns `os.environ[var]`, raising `MissingSecretError` if unset.
  - `class KeychainSecretStore(SecretStore)` constructed `KeychainSecretStore(service: str, account: str)`; shells `security find-generic-password -a <account> -s <service> -w`, raising `MissingSecretError` with the add-command hint on non-zero exit. Never logs the value.

- [ ] **Step 1: Write failing tests** — Env store reads a monkeypatched env var and raises when missing; Keychain store parses a monkeypatched `subprocess.run` (success → stripped stdout; returncode 1 → `MissingSecretError`).
- [ ] **Step 2: Run to verify fail.**
- [ ] **Step 3: Implement** both adapters + `MissingSecretError` (in `ports/secrets.py`).
- [ ] **Step 4: Run to verify pass.**
- [ ] **Step 5: Commit** `feat(secrets): swappable SecretStore (keychain, env)`.

---

### Task 5: SOAP transport adapter (pynetgear_method + soap_raw)

**Files:**
- Create: `netgear_mcp/adapters/soap_transport.py`
- Test: `tests/adapters/test_soap_transport.py`

**Interfaces:**
- Consumes: Task 1 (`CapabilitySpec`, `Mechanism`), Task 3 (`RouterTransport` shape), Task 4 (`SecretStore`).
- Produces: `class SoapTransport(RouterTransport)` constructed `SoapTransport(host: str, secrets: SecretStore, netgear_factory=Netgear)`; `execute(spec, args)` dispatches:
  - `Mechanism.PYNETGEAR_METHOD` → `getattr(self._client(), spec.pynetgear_method)(**mapped_args)`; wraps `None`/`False` returns as `RuntimeError`.
  - `Mechanism.SOAP_RAW` → build the envelope from `spec.service`, `spec.action`, and the resolved param map, then `client._make_request(...)`; parse the `<...Response>` body to a dict (reuse the existing XML→value logic, lifted into this module).
  - Helper `resolve_params(spec.params, args) -> dict[str, str]`: substitute `<placeholder>` tokens from `args`, **drop every key whose resolved value is `None`**, and keep literal string values as-is.
  - Helper `normalize_mac(mac: str, style: str) -> str`: `style="colon"` → uppercase `AA:BB:...` 17-char; `style="bare"` → 12 hex chars; raise `ValueError` on anything that is not 12 hex nibbles.

- [ ] **Step 1: Write failing tests** (no live router; fake Netgear client).

```python
def test_resolve_params_drops_null_dead_fields():
    params = {"NewEnabled": "1", "NewPortMappingAdd": None, "NewExternalPort": "<port>"}
    out = resolve_params(params, {"port": "8080"})
    assert out == {"NewEnabled": "1", "NewExternalPort": "8080"}   # dead field gone, not ""

def test_normalize_mac_colon_and_bare():
    assert normalize_mac("020000aabb01", "colon") == "02:00:00:AA:BB:01"
    assert normalize_mac("02:00:00:AA:BB:01", "bare") == "020000AABB01"

def test_normalize_mac_rejects_garbage():
    with pytest.raises(ValueError): normalize_mac("not-a-mac", "colon")

def test_pynetgear_method_dispatch_calls_named_method():
    t = SoapTransport("h", FakeSecrets(), netgear_factory=lambda **k: FakeClient())
    spec = CapabilitySpec(id="reboot", kind=Kind.WRITE, mechanism=Mechanism.PYNETGEAR_METHOD, tier=Tier.LIVE_CONFIRMED, pynetgear_method="reboot")
    assert t.execute(spec, {})["applied"] is True
```

- [ ] **Step 2: Run to verify fail.**
- [ ] **Step 3: Implement** `SoapTransport`, `resolve_params`, `normalize_mac`, and the lifted XML→value parser. Keep HTTP/login lazy (one cached client); construct `Netgear(password=secrets.password(), host=host, user="admin", port=443, ssl=True)`.
- [ ] **Step 4: Run to verify pass.**
- [ ] **Step 5: Commit** `feat(transport): SOAP adapter with raw-envelope quirk writer`.

---

### Task 6: Web-UI transport adapter (reads + .cgi writes)

**Files:**
- Create: `netgear_mcp/adapters/webui_transport.py`
- Test: `tests/adapters/test_webui_transport.py`
- Test fixtures: `tests/fixtures/pages/wifi.htm` (a saved admin page), `tests/fixtures/pages/multi_login.htm`

**Interfaces:**
- Consumes: Task 1, Task 3 (`RouterTransport`), Task 4 (`SecretStore`).
- Produces: `class WebUiTransport(RouterTransport)` constructed `WebUiTransport(host, secrets, session_factory=requests.Session)`; `execute(spec, args)` for `Mechanism.WEB_UI`:
  - read (`spec.page`, no `args`) → GET with the 401→retry XSRF dance (lift `_web_get`), parse with the lifted `_FormState`, return `{"page", "submits_to", "fields", "rows"}` (whole set, unsampled).
  - write (`args` present) → POST the form fields to `spec.page`'s `.cgi?id=<token>` action.
  - On 3 failed GET attempts / `multi_login` redirect → raise `RuntimeError("…Another admin session may be open.")`.

- [ ] **Step 1: Write failing tests** against fixtures (fake session returns fixture HTML):

```python
def test_read_page_extracts_fields_and_rows():
    out = WebUiTransport("h", FakeSecrets(), session_factory=lambda: FakeSession("wifi.htm")).execute(wifi_read_spec, {})
    assert "fields" in out and out["submits_to"]

def test_multi_login_redirect_raises_clear_error():
    s = lambda: FakeSession("multi_login.htm", redirect=True)
    with pytest.raises(RuntimeError, match="admin session"):
        WebUiTransport("h", FakeSecrets(), session_factory=s).execute(wifi_read_spec, {})
```

- [ ] **Step 2: Run to verify fail.**
- [ ] **Step 3: Implement** `WebUiTransport` lifting `_web_get` and `_FormState` from the old `server.py`. Redaction is applied by the engine, not here (engine wraps all reads).
- [ ] **Step 4: Run to verify pass.**
- [ ] **Step 5: Commit** `feat(transport): web-UI adapter for form-based settings`.

---

### Task 7: MR80 profile data (base + mr80 YAML)

**Files:**
- Create: `profiles/_netgear_base.yaml`
- Create: `profiles/mr80.yaml`
- Test: `tests/profiles/test_mr80_profile.py`

**Interfaces:**
- Consumes: Task 2 (`FileModelCatalog`), Task 1 (enums/tiers).
- Produces: a loadable `mr80` profile. Content:
  - `_netgear_base.yaml`: the portable reads currently in `server.py` as SOAP_RAW/PYNETGEAR_METHOD reads — `list_devices`, `router_status` parts, `wifi_info`, `system_log`, `port_forwarding_rules`, `traffic_meter_settings`, `supported_features`, `traffic_usage`, `speed_test_result`, `list_satellites`, `feature_status`. All `kind: read`.
  - `mr80.yaml`: `firmware_tested: ["1.1.8.20_3.1.112"]`; the **grandfathered** writes (`set_device_access`, `set_access_control`, `set_guest_wifi`, `set_parental_controls`, `set_qos`, `set_traffic_meter`, `run_speed_test`, `reboot`) as `mechanism: pynetgear_method`, **tier: 0 for now** (promoted to 1 only in Task 9 after live re-confirm); the **mined net-new** writes `forward_port` (`AddPortMapping`, `NewEnabled:"1"`, `NewPortMappingAdd: null`, `writes_table: upnp_dynamic`) and `rename_device` (`SetDeviceNameIconByMAC`, `NewDeviceNameIconMac` lowercase key) as `mechanism: soap_raw`, **tier: 0**, each with an `evidence:` pointer string.

- [ ] **Step 1: Write failing test.**

```python
def test_mr80_loads_with_base_reads_and_tier0_writes():
    prof = FileModelCatalog(Path("profiles")).load("mr80")
    assert prof.capabilities["list_devices"].kind is Kind.READ            # from base
    assert prof.capabilities["forward_port"].mechanism is Mechanism.SOAP_RAW
    assert prof.capabilities["forward_port"].tier is Tier.FIRMWARE_MINED   # disabled until Task 9/live
    assert prof.capabilities["forward_port"].params["NewPortMappingAdd"] is None
    # no write is enabled yet
    assert all(c.kind is Kind.READ for c in prof.enabled_capabilities().values())
```

- [ ] **Step 2: Run to verify fail.**
- [ ] **Step 3: Author** the two YAML files so the test passes. Reads inherited from base are not repeated in `mr80.yaml`.
- [ ] **Step 4: Run to verify pass.**
- [ ] **Step 5: Commit** `feat(profiles): MR80 profile over shared Netgear read base`.

---

### Task 8: MCP driving adapter (wire + expose enabled capabilities)

**Files:**
- Create: `netgear_mcp/server.py`
- Modify: `pyproject.toml` (rename to `netgear-mcp`, add `pyyaml`, set entry point)
- Delete: old root `server.py` (its logic now lives in adapters) — do in this task's commit
- Test: `tests/test_server_wiring.py`

**Interfaces:**
- Consumes: all prior tasks.
- Produces: a `build_server(profile, engine) -> MCPServer` factory and a `main()` that: reads `NETGEAR_HOST`/model from env, builds `SecretStore` (Keychain default), `SoapTransport`+`WebUiTransport` behind a `mechanism`-routing composite transport, loads the profile via `FileModelCatalog`, constructs `CapabilityEngine`, and registers tools.
  - Tool exposure: **attempt dynamic registration** of one tool per `profile.enabled_capabilities()` entry (read tools take `reveal_secrets`; write tools take `confirm`). **If `mcp` 2.x cannot register dynamically**, fall back to fixed dispatch tools `list_capabilities()`, `read_capability(id, args, reveal_secrets)`, `write_capability(id, args, confirm)` plus the existing named read tools. Builder picks based on library capability; record which in a one-line module comment.

- [ ] **Step 1: Write failing test** — `build_server` on the MR80 profile exposes every base read and **no Tier-0 write** as an enabled/callable write tool.

```python
def test_server_exposes_reads_but_no_tier0_writes():
    names = tool_names(build_server(mr80_profile, engine_with_fake_transport))
    assert "list_devices" in names
    assert "forward_port" not in names        # Tier-0, not enabled
```

- [ ] **Step 2: Run to verify fail.**
- [ ] **Step 3: Implement** `netgear_mcp/server.py` + the composite transport that routes `spec.mechanism` to SOAP vs web-UI. Update `pyproject.toml`. Probe `mcp` 2.x for dynamic registration; implement whichever path works.
- [ ] **Step 4: Run to verify pass**, plus `python -c "import netgear_mcp.server"` imports clean.
- [ ] **Step 5: Commit** `feat(server): MCP driving adapter over hexagonal core; retire single-file server`.

---

### Task 9: Live MR80 Tier-1 confirmation (hardware gate)

**Files:**
- Modify: `profiles/mr80.yaml` (promote confirmed writes to `tier: 1`)
- Create: `docs/dev/plans/mr80-validation-log.md` (evidence: what was run, what read back)

**Interfaces:**
- Consumes: Task 8 (a running server against the real MR80 at `192.168.1.1`).

> Not pure TDD — this is the hardware gate that converts Tier-0 → Tier-1. Each write is applied against the owner's live router, then read back to prove the setting changed, before promotion.

- [ ] **Step 1: Grandfathered writes** — for each of `set_qos`, `set_guest_wifi`, `set_access_control`, `set_device_access`, `set_parental_controls`, `set_traffic_meter`, `reboot`, `run_speed_test`: call with `confirm=True`, then read back the matching read capability (e.g. `feature_status`) to confirm the change. Record result in the validation log.
- [ ] **Step 2: Mined `forward_port`** — add a test rule via `soap_raw`, then read `port_forwarding_rules` **and** confirm the rule actually works (dynamic UPnP table), per the spec's known trap. Log outcome.
- [ ] **Step 3: Mined `rename_device`** — rename a known device (e.g. a smart TV), read `list_devices` back to confirm the new name. Log outcome.
- [ ] **Step 4: Promote** every write that read back correctly to `tier: 1` in `profiles/mr80.yaml`; leave any that failed at Tier-0 with a note. Re-run `tests/profiles/test_mr80_profile.py` (update the enabled-capabilities assertion to expect the now-enabled writes).
- [ ] **Step 5: Commit** `feat(profiles): promote live-confirmed MR80 writes to Tier 1`.

---

## Self-review notes

- **Spec coverage:** reads-portable/writes-model-specific → Tasks 3,5,7; verification tiers → Tasks 1,3,7,9; hexagonal core+ports+adapters → Tasks 1–6,8; three mechanisms → Task 5 (pynetgear_method, soap_raw) + Task 6 (web_ui); single-router/tool-exposure → Task 8; layered profiles → Tasks 2,7; secrets off disk → Task 4; grandfather + re-confirm → Tasks 7,9; evidence = pointer only → Task 7 (`evidence:` string, no blobs). Mining pipeline & other models — out of scope (follow-on), correctly absent.
- **Review Focus:** all five pinned to owning-task tests (Tier-0 refusal → T3; null-param drop → T5; redaction → T3/T6; MAC normalize → T5; multi-login error → T6).
