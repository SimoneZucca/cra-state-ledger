import json
from datetime import datetime, timezone

import pytest

from cra_state_ledger.domain import CaseType, make_case, make_product
from cra_state_ledger.store import LedgerStore, StoreError


def test_round_trip_product_and_case(tmp_path) -> None:
    path = tmp_path / "nested" / "ledger.json"
    store = LedgerStore(path)
    product = make_product("Gateway", "Acme", "1.2")
    store.add_product(product)
    case = make_case(product.id, CaseType.SEVERE_INCIDENT, "Incident", "Description",
                     datetime(2026, 11, 18, 10, tzinfo=timezone.utc))
    store.add_case(case)
    loaded = LedgerStore(path)
    assert loaded.get_product(product.id).name == "Gateway"
    assert loaded.get_case(case.id).title == "Incident"


def test_case_cannot_reference_unknown_product(tmp_path) -> None:
    store = LedgerStore(tmp_path / "ledger.json")
    case = make_case("missing-product", CaseType.SEVERE_INCIDENT, "Incident", "",
                     datetime.now(timezone.utc))
    with pytest.raises(StoreError, match="Unknown product"):
        store.add_case(case)


def test_corrupt_json_is_rejected(tmp_path) -> None:
    path = tmp_path / "ledger.json"
    path.write_text("{invalid", encoding="utf-8")
    with pytest.raises(StoreError, match="Cannot load"):
        LedgerStore(path)


def test_unknown_schema_version_is_rejected(tmp_path) -> None:
    path = tmp_path / "ledger.json"
    path.write_text(json.dumps({"schema_version": 99, "products": [], "cases": []}))
    with pytest.raises(StoreError, match="Unsupported store schema_version"):
        LedgerStore(path)


def test_case_reference_integrity_checked_on_load(tmp_path) -> None:
    path = tmp_path / "ledger.json"
    path.write_text(json.dumps({"schema_version": 1, "products": [],
                                "cases": [{"id": "c1", "product_id": "missing"}]}))
    with pytest.raises(StoreError):
        LedgerStore(path)


def test_write_leaves_no_temporary_file(tmp_path) -> None:
    path = tmp_path / "ledger.json"
    store = LedgerStore(path)
    store.add_product(make_product("Gateway"))
    assert path.exists()
    assert list(tmp_path.glob("*.tmp")) == []
