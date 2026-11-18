"""Deterministic deadline calculations and reporting-status helpers."""

from __future__ import annotations

import calendar
from dataclasses import dataclass
from datetime import datetime, timedelta

from .domain import CaseType, IncidentCase, Reportability


@dataclass(frozen=True, slots=True)
class Deadline:
    key: str
    label: str
    due_at: datetime
    basis: str
    submitted_at: datetime | None = None

    def status_at(self, now: datetime) -> str:
        if self.submitted_at is not None:
            return "submitted-late" if self.submitted_at > self.due_at else "submitted"
        if now > self.due_at:
            return "overdue"
        if self.due_at - now <= timedelta(hours=24):
            return "due-soon"
        return "open"


def add_calendar_month(value: datetime) -> datetime:
    """Advance one calendar month, clamping the day when necessary."""
    month_index = value.month
    year = value.year + month_index // 12
    month = month_index % 12 + 1
    day = min(value.day, calendar.monthrange(year, month)[1])
    return value.replace(year=year, month=month, day=day)


def compute_deadlines(case: IncidentCase) -> list[Deadline]:
    """Return only deadlines whose human reportability and anchor data exist."""
    if case.reportability is not Reportability.REPORTABLE:
        return []
    deadlines = [
        Deadline("early-warning", "Early Warning",
                 case.aware_at + timedelta(hours=24), "aware_at + 24 hours",
                 case.early_warning_submitted_at),
        Deadline("72h-notification", "72h Notification",
                 case.aware_at + timedelta(hours=72), "aware_at + 72 hours",
                 case.notification_submitted_at),
    ]
    if case.case_type is CaseType.ACTIVELY_EXPLOITED_VULNERABILITY:
        if case.corrective_measure_available_at is not None:
            deadlines.append(Deadline(
                "final-report", "Final Report",
                case.corrective_measure_available_at + timedelta(days=14),
                "corrective_measure_available_at + 14 days",
                case.final_report_submitted_at,
            ))
    elif case.case_type is CaseType.SEVERE_INCIDENT:
        if case.notification_submitted_at is not None:
            deadlines.append(Deadline(
                "final-report", "Final Report",
                add_calendar_month(case.notification_submitted_at),
                "72h_notification_submitted_at + 1 calendar month",
                case.final_report_submitted_at,
            ))
    return deadlines


def missing_deadline_inputs(case: IncidentCase) -> list[str]:
    if case.reportability is not Reportability.REPORTABLE:
        return []
    if (case.case_type is CaseType.ACTIVELY_EXPLOITED_VULNERABILITY
            and case.corrective_measure_available_at is None):
        return ["corrective_measure_available_at"]
    if (case.case_type is CaseType.SEVERE_INCIDENT
            and case.notification_submitted_at is None):
        return ["72h_notification_submitted_at"]
    return []
