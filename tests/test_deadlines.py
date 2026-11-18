from datetime import datetime, timedelta, timezone

from cra_state_ledger.deadlines import add_calendar_month, compute_deadlines
from cra_state_ledger.domain import CaseType, Reportability, make_case, make_product


def build_case(case_type: CaseType, reportability: Reportability):
    product = make_product("Test product")
    case = make_case(product.id, case_type, "Test incident", "",
                     datetime(2026, 1, 10, 12, tzinfo=timezone.utc))
    if reportability is not Reportability.NOT_ASSESSED:
        case.reportability = reportability
        case.assessed_at = datetime(2026, 1, 10, 12, tzinfo=timezone.utc)
        case.assessed_by = "Test reviewer"
        case.assessment_reason = "Test fixture decision"
    return case


def test_reportable_case_has_24h_and_72h_deadlines() -> None:
    case = build_case(CaseType.ACTIVELY_EXPLOITED_VULNERABILITY, Reportability.REPORTABLE)
    deadlines = compute_deadlines(case)
    assert [item.key for item in deadlines] == ["early-warning", "72h-notification"]
    assert deadlines[0].due_at == case.aware_at + timedelta(hours=24)
    assert deadlines[1].due_at == case.aware_at + timedelta(hours=72)


def test_non_reportable_case_has_no_deadlines() -> None:
    case = build_case(CaseType.SEVERE_INCIDENT, Reportability.NOT_REPORTABLE)
    case.reportability = Reportability.NOT_REPORTABLE
    assert compute_deadlines(case) == []


def test_not_assessed_case_has_no_deadlines() -> None:
    case = build_case(CaseType.SEVERE_INCIDENT, Reportability.NOT_ASSESSED)
    assert compute_deadlines(case) == []


def test_vulnerability_final_report_is_14_days_after_corrective_measure() -> None:
    case = build_case(CaseType.ACTIVELY_EXPLOITED_VULNERABILITY, Reportability.REPORTABLE)
    case.reportability = Reportability.REPORTABLE
    case.assessed_at = datetime.now(timezone.utc)
    case.assessed_by = "Tester"
    case.assessment_reason = "Test decision"
    anchor = datetime(2026, 2, 1, 9, tzinfo=timezone.utc)
    case.corrective_measure_available_at = anchor
    assert compute_deadlines(case)[-1].due_at == anchor + timedelta(days=14)


def test_severe_incident_final_report_uses_calendar_month_from_submission() -> None:
    case = build_case(CaseType.SEVERE_INCIDENT, Reportability.REPORTABLE)
    case.reportability = Reportability.REPORTABLE
    case.assessed_at = datetime.now(timezone.utc)
    case.assessed_by = "Tester"
    case.assessment_reason = "Test decision"
    submitted = datetime(2026, 1, 31, 10, tzinfo=timezone.utc)
    case.notification_submitted_at = submitted
    assert compute_deadlines(case)[-1].due_at == datetime(2026, 2, 28, 10, tzinfo=timezone.utc)


def test_calendar_month_handles_leap_year() -> None:
    value = datetime(2024, 1, 31, 8, 15, tzinfo=timezone.utc)
    assert add_calendar_month(value) == datetime(2024, 2, 29, 8, 15, tzinfo=timezone.utc)


def test_deadline_status_is_deterministic() -> None:
    case = build_case(CaseType.ACTIVELY_EXPLOITED_VULNERABILITY, Reportability.REPORTABLE)
    case.reportability = Reportability.REPORTABLE
    case.assessed_at = datetime.now(timezone.utc)
    case.assessed_by = "Tester"
    case.assessment_reason = "Test decision"
    deadline = compute_deadlines(case)[0]
    assert deadline.status_at(deadline.due_at - timedelta(hours=25)) == "open"
    assert deadline.status_at(deadline.due_at - timedelta(hours=1)) == "due-soon"
    assert deadline.status_at(deadline.due_at + timedelta(seconds=1)) == "overdue"


def test_submitted_deadline_reports_submitted_status() -> None:
    case = build_case(CaseType.ACTIVELY_EXPLOITED_VULNERABILITY, Reportability.REPORTABLE)
    case.early_warning_submitted_at = case.aware_at + timedelta(hours=2)
    assert compute_deadlines(case)[0].status_at(datetime.now(timezone.utc)) == "submitted"


def test_late_submission_is_marked_separately() -> None:
    case = build_case(CaseType.ACTIVELY_EXPLOITED_VULNERABILITY, Reportability.REPORTABLE)
    case.early_warning_submitted_at = case.aware_at + timedelta(hours=25)
    assert compute_deadlines(case)[0].status_at(datetime.now(timezone.utc)) == "submitted-late"
