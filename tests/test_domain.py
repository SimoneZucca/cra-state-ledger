from datetime import datetime, timezone

import pytest

from cra_state_ledger.domain import (
    CaseType,
    IncidentCase,
    LedgerError,
    Reportability,
    make_case,
    make_product,
    parse_datetime,
)


def test_parse_datetime_requires_offset() -> None:
    with pytest.raises(LedgerError, match="timezone"):
        parse_datetime("2026-11-18T10:00:00")


def test_parse_datetime_accepts_zulu() -> None:
    value = parse_datetime("2026-11-18T10:00:00Z")
    assert value.utcoffset().total_seconds() == 0


def test_product_trims_required_name() -> None:
    product = make_product("  Gateway  ")
    assert product.name == "Gateway"
    assert product.id


def test_case_defaults_to_not_assessed() -> None:
    product = make_product("Gateway")
    case = make_case(product.id, CaseType.SEVERE_INCIDENT, "Incident", "",
                     datetime(2026, 11, 18, 10, tzinfo=timezone.utc))
    assert case.reportability is Reportability.NOT_ASSESSED
    assert case.events[0].event_type == "case-created"


def test_invalid_case_type_is_rejected() -> None:
    product = make_product("Gateway")
    with pytest.raises(LedgerError, match="Unsupported"):
        make_case(product.id, "unsupported", "Incident", "",
                  datetime.now(timezone.utc))  # type: ignore[arg-type]


def test_unassessed_case_cannot_have_assessment_metadata() -> None:
    product = make_product("Gateway")
    with pytest.raises(LedgerError, match="unassessed"):
        IncidentCase(
            id="case-1", product_id=product.id, case_type=CaseType.SEVERE_INCIDENT,
            title="Incident", description="", detected_at=datetime.now(timezone.utc),
            aware_at=datetime.now(timezone.utc), assessed_by="Operator",
        )
