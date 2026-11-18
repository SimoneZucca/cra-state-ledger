"""Domain entities and validation for CRA State Ledger."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any
from uuid import uuid4


class LedgerError(ValueError):
    """Raised when a domain value or requested state transition is invalid."""


class CaseType(str, Enum):
    ACTIVELY_EXPLOITED_VULNERABILITY = "actively-exploited-vulnerability"
    SEVERE_INCIDENT = "severe-incident"


class Reportability(str, Enum):
    NOT_ASSESSED = "not-assessed"
    REPORTABLE = "reportable"
    NOT_REPORTABLE = "not-reportable"


class CaseStatus(str, Enum):
    OPEN = "open"
    RESOLVED = "resolved"


def utc_now() -> datetime:
    """Return the current time as an aware UTC datetime."""
    return datetime.now(timezone.utc)


def parse_datetime(value: str | datetime, field_name: str = "timestamp") -> datetime:
    """Parse an ISO-8601 timestamp and require an explicit timezone."""
    if isinstance(value, str):
        candidate = value.strip()
        if not candidate:
            raise LedgerError(f"{field_name} must not be empty.")
        try:
            parsed = datetime.fromisoformat(candidate.replace("Z", "+00:00"))
        except ValueError as exc:
            raise LedgerError(
                f"{field_name} must be a valid ISO-8601 timestamp."
            ) from exc
    elif isinstance(value, datetime):
        parsed = value
    else:
        raise LedgerError(f"{field_name} must be a timestamp.")
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise LedgerError(f"{field_name} must include a timezone or UTC offset.")
    return parsed


def _required_text(value: str, field_name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise LedgerError(f"{field_name} must not be empty.")
    return value.strip()


def _optional_text(value: str | None, field_name: str) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str):
        raise LedgerError(f"{field_name} must be text.")
    cleaned = value.strip()
    return cleaned or None


@dataclass(slots=True)
class Product:
    id: str
    name: str
    manufacturer: str | None = None
    version: str | None = None
    identifiers: list[str] = field(default_factory=list)
    created_at: datetime = field(default_factory=utc_now)
    updated_at: datetime = field(default_factory=utc_now)

    def __post_init__(self) -> None:
        self.id = _required_text(self.id, "product id")
        self.name = _required_text(self.name, "product name")
        self.manufacturer = _optional_text(self.manufacturer, "manufacturer")
        self.version = _optional_text(self.version, "version")
        if not isinstance(self.identifiers, list) or any(
            not isinstance(item, str) or not item.strip() for item in self.identifiers
        ):
            raise LedgerError("product identifiers must be a list of non-empty strings.")
        self.identifiers = [item.strip() for item in self.identifiers]
        self.created_at = parse_datetime(self.created_at, "product created_at")
        self.updated_at = parse_datetime(self.updated_at, "product updated_at")

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "manufacturer": self.manufacturer,
            "version": self.version,
            "identifiers": list(self.identifiers),
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
        }

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> Product:
        return cls(
            id=raw["id"],
            name=raw["name"],
            manufacturer=raw.get("manufacturer"),
            version=raw.get("version"),
            identifiers=raw.get("identifiers", []),
            created_at=parse_datetime(raw["created_at"], "product created_at"),
            updated_at=parse_datetime(raw["updated_at"], "product updated_at"),
        )


@dataclass(slots=True)
class EvidenceReference:
    id: str
    description: str
    reference: str
    added_at: datetime
    added_by: str | None = None

    def __post_init__(self) -> None:
        self.id = _required_text(self.id, "evidence id")
        self.description = _required_text(self.description, "evidence description")
        self.reference = _required_text(self.reference, "evidence reference")
        self.added_at = parse_datetime(self.added_at, "evidence added_at")
        self.added_by = _optional_text(self.added_by, "evidence added_by")

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "description": self.description,
            "reference": self.reference,
            "added_at": self.added_at.isoformat(),
            "added_by": self.added_by,
        }

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> EvidenceReference:
        return cls(
            id=raw["id"],
            description=raw["description"],
            reference=raw["reference"],
            added_at=parse_datetime(raw["added_at"], "evidence added_at"),
            added_by=raw.get("added_by"),
        )


@dataclass(slots=True)
class CaseEvent:
    id: str
    event_type: str
    occurred_at: datetime
    actor: str
    details: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        self.id = _required_text(self.id, "event id")
        self.event_type = _required_text(self.event_type, "event type")
        self.occurred_at = parse_datetime(self.occurred_at, "event occurred_at")
        self.actor = _required_text(self.actor, "event actor")
        if not isinstance(self.details, dict):
            raise LedgerError("event details must be a JSON object.")

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "event_type": self.event_type,
            "occurred_at": self.occurred_at.isoformat(),
            "actor": self.actor,
            "details": self.details,
        }

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> CaseEvent:
        return cls(
            id=raw["id"],
            event_type=raw["event_type"],
            occurred_at=parse_datetime(raw["occurred_at"], "event occurred_at"),
            actor=raw["actor"],
            details=raw.get("details", {}),
        )


@dataclass(slots=True)
class IncidentCase:
    id: str
    product_id: str
    case_type: CaseType
    title: str
    description: str
    detected_at: datetime
    aware_at: datetime
    reportability: Reportability = Reportability.NOT_ASSESSED
    assessed_at: datetime | None = None
    assessed_by: str | None = None
    assessment_reason: str | None = None
    corrective_measure_available_at: datetime | None = None
    early_warning_submitted_at: datetime | None = None
    notification_submitted_at: datetime | None = None
    final_report_submitted_at: datetime | None = None
    evidence_refs: list[EvidenceReference] = field(default_factory=list)
    status: CaseStatus = CaseStatus.OPEN
    resolved_at: datetime | None = None
    resolution_notes: str | None = None
    created_at: datetime = field(default_factory=utc_now)
    updated_at: datetime = field(default_factory=utc_now)
    events: list[CaseEvent] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.id = _required_text(self.id, "case id")
        self.product_id = _required_text(self.product_id, "product id")
        try:
            self.case_type = CaseType(self.case_type)
            self.reportability = Reportability(self.reportability)
            self.status = CaseStatus(self.status)
        except ValueError as exc:
            raise LedgerError(f"Unsupported case enum value: {exc}") from exc
        self.title = _required_text(self.title, "case title")
        if not isinstance(self.description, str):
            raise LedgerError("case description must be text.")
        self.description = self.description.strip()
        self.detected_at = parse_datetime(self.detected_at, "detected_at")
        self.aware_at = parse_datetime(self.aware_at, "aware_at")
        for name in (
            "assessed_at",
            "corrective_measure_available_at",
            "early_warning_submitted_at",
            "notification_submitted_at",
            "final_report_submitted_at",
            "resolved_at",
            "created_at",
            "updated_at",
        ):
            value = getattr(self, name)
            if value is not None:
                setattr(self, name, parse_datetime(value, name))
        self.assessed_by = _optional_text(self.assessed_by, "assessed_by")
        self.assessment_reason = _optional_text(self.assessment_reason, "assessment_reason")
        self.resolution_notes = _optional_text(self.resolution_notes, "resolution_notes")
        if not isinstance(self.evidence_refs, list) or any(
            not isinstance(item, EvidenceReference) for item in self.evidence_refs
        ):
            raise LedgerError("evidence_refs must contain EvidenceReference records.")
        if not isinstance(self.events, list) or any(
            not isinstance(item, CaseEvent) for item in self.events
        ):
            raise LedgerError("events must contain CaseEvent records.")
        if self.reportability is Reportability.NOT_ASSESSED:
            if any((self.assessed_at, self.assessed_by, self.assessment_reason)):
                raise LedgerError("An unassessed case cannot contain assessment metadata.")
        elif not all((self.assessed_at, self.assessed_by, self.assessment_reason)):
            raise LedgerError(
                "A human assessment requires assessed_at, assessed_by and a reason."
            )
        if self.status is CaseStatus.RESOLVED and not self.resolved_at:
            raise LedgerError("A resolved case must have resolved_at.")
        if self.status is CaseStatus.OPEN and self.resolved_at:
            raise LedgerError("An open case cannot have resolved_at.")

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "product_id": self.product_id,
            "case_type": self.case_type.value,
            "title": self.title,
            "description": self.description,
            "detected_at": self.detected_at.isoformat(),
            "aware_at": self.aware_at.isoformat(),
            "reportability": self.reportability.value,
            "assessed_at": self.assessed_at.isoformat() if self.assessed_at else None,
            "assessed_by": self.assessed_by,
            "assessment_reason": self.assessment_reason,
            "corrective_measure_available_at": (
                self.corrective_measure_available_at.isoformat()
                if self.corrective_measure_available_at else None
            ),
            "early_warning_submitted_at": (
                self.early_warning_submitted_at.isoformat()
                if self.early_warning_submitted_at else None
            ),
            "notification_submitted_at": (
                self.notification_submitted_at.isoformat()
                if self.notification_submitted_at else None
            ),
            "final_report_submitted_at": (
                self.final_report_submitted_at.isoformat()
                if self.final_report_submitted_at else None
            ),
            "evidence_refs": [item.to_dict() for item in self.evidence_refs],
            "status": self.status.value,
            "resolved_at": self.resolved_at.isoformat() if self.resolved_at else None,
            "resolution_notes": self.resolution_notes,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "events": [item.to_dict() for item in self.events],
        }

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> IncidentCase:
        optional_times = (
            "assessed_at", "corrective_measure_available_at",
            "early_warning_submitted_at", "notification_submitted_at",
            "final_report_submitted_at", "resolved_at",
        )
        times = {
            name: parse_datetime(raw[name], name) if raw.get(name) else None
            for name in optional_times
        }
        return cls(
            id=raw["id"],
            product_id=raw["product_id"],
            case_type=CaseType(raw["case_type"]),
            title=raw["title"],
            description=raw.get("description", ""),
            detected_at=parse_datetime(raw["detected_at"], "detected_at"),
            aware_at=parse_datetime(raw["aware_at"], "aware_at"),
            reportability=Reportability(raw.get("reportability", "not-assessed")),
            assessed_at=times["assessed_at"],
            assessed_by=raw.get("assessed_by"),
            assessment_reason=raw.get("assessment_reason"),
            corrective_measure_available_at=times["corrective_measure_available_at"],
            early_warning_submitted_at=times["early_warning_submitted_at"],
            notification_submitted_at=times["notification_submitted_at"],
            final_report_submitted_at=times["final_report_submitted_at"],
            evidence_refs=[EvidenceReference.from_dict(item) for item in raw.get("evidence_refs", [])],
            status=CaseStatus(raw.get("status", "open")),
            resolved_at=times["resolved_at"],
            resolution_notes=raw.get("resolution_notes"),
            created_at=parse_datetime(raw["created_at"], "created_at"),
            updated_at=parse_datetime(raw["updated_at"], "updated_at"),
            events=[CaseEvent.from_dict(item) for item in raw.get("events", [])],
        )


def new_id() -> str:
    """Generate a UUID4 identifier."""
    return str(uuid4())


def make_event(
    event_type: str,
    actor: str,
    details: dict[str, Any] | None = None,
    occurred_at: datetime | None = None,
) -> CaseEvent:
    return CaseEvent(
        id=new_id(), event_type=event_type, occurred_at=occurred_at or utc_now(),
        actor=actor, details=details or {},
    )


def make_product(
    name: str,
    manufacturer: str | None = None,
    version: str | None = None,
    identifiers: list[str] | None = None,
) -> Product:
    now = utc_now()
    return Product(
        id=new_id(), name=name, manufacturer=manufacturer, version=version,
        identifiers=identifiers or [], created_at=now, updated_at=now,
    )


def make_case(
    product_id: str,
    case_type: CaseType,
    title: str,
    description: str,
    aware_at: datetime,
    detected_at: datetime | None = None,
) -> IncidentCase:
    now = utc_now()
    case = IncidentCase(
        id=new_id(), product_id=product_id, case_type=case_type,
        title=title, description=description, detected_at=detected_at or now,
        aware_at=aware_at, created_at=now, updated_at=now,
    )
    case.events.append(make_event(
        "case-created", "system",
        {"product_id": product_id, "case_type": case_type.value,
         "reportability": Reportability.NOT_ASSESSED.value},
        now,
    ))
    return case
