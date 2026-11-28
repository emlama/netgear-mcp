"""Coverage guard for the top-100 Netgear model profiles.

Every shipped model profile must:
  - load through the catalog without error,
  - inherit the full portable base read set (reads are model-agnostic across the
    NETGEAR genie/pynetgear SOAP API), and have every base read enabled, and
  - expose ZERO writes, with the single exception of mr80 -- writes are only
    surfaced once live-confirmed on the specific hardware, and mr80 is the only
    model that has been. A new profile that smuggles in a write would be exposing
    an unverified config-changing action, so this test fails on it.
"""

from pathlib import Path

from netgear_mcp.adapters.file_catalog import FileModelCatalog
from netgear_mcp.core.model import Kind

PROFILES = Path(__file__).resolve().parents[2] / "netgear_mcp" / "profiles"

MODEL_IDS = sorted(
    p.stem for p in PROFILES.glob("*.yaml") if not p.stem.startswith("_")
)
# Only mr80 has been live-confirmed, so only mr80 may expose writes.
MODELS_WITH_WRITES = {"mr80"}


def _catalog() -> FileModelCatalog:
    return FileModelCatalog(PROFILES)


def _base_reads() -> set[str]:
    base = _catalog().load("rs100")  # any thin profile reveals the inherited base
    return {cid for cid, s in base.capabilities.items() if s.kind is Kind.READ}


def test_covers_at_least_top_100_models():
    # The goal was the top 100 Netgear routers; we ship more than that.
    assert len(MODEL_IDS) >= 100, f"only {len(MODEL_IDS)} model profiles"
    # Spot-check that representative models across families are present.
    for mid in ("mr80", "r7000", "rax50", "rs700s", "rbe973", "rbk50", "cax80", "cbr750"):
        assert mid in MODEL_IDS, mid


def test_every_model_loads_and_inherits_base_reads():
    cat = _catalog()
    base_reads = _base_reads()
    assert len(base_reads) >= 20  # the base profile is a substantial read set
    for mid in MODEL_IDS:
        prof = cat.load(mid)
        assert prof.model, mid
        enabled = set(prof.enabled_capabilities())
        assert base_reads <= enabled, f"{mid} missing base reads"


def test_only_mr80_exposes_writes():
    cat = _catalog()
    for mid in MODEL_IDS:
        prof = cat.load(mid)
        writes = {c for c, s in prof.capabilities.items() if s.kind is Kind.WRITE}
        if mid in MODELS_WITH_WRITES:
            assert writes, f"{mid} should carry its confirmed writes"
        else:
            assert not writes, f"{mid} must be read-only (unverified writes)"
