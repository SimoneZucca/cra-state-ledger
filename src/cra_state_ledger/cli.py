"""Command-line interface for CRA State Ledger."""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import replace
from datetime import datetime
from pathlib import Path
from typing import Sequence

from .deadlines import compute_deadlines, missing_deadline_inputs
from .domain import (
    CaseStatus,
    CaseType,
    EvidenceReference,
    IncidentCase,
    LedgerError,
    Reportability,
    make_case,
    make_event,
    make_product,
    new_id,
    parse_datetime,
    utc_now,
)
from .store import LedgerStore, StoreError


def default_store_path() -> Path:
    return Path.home() / ".cra-state-ledger" / "ledger.json"


def _timestamp(value: str | None, label: str) -> datetime:
    return parse_datetime(value, label) if value else utc_now()


def _add_event(
    case: IncidentCase, event_type: str, actor: str,
    details: dict[str, object], occurred_at: datetime | None = None,
) -> None:
    timestamp = occurred_at or utc_now()
    case.events.append(make_event(event_type, actor, details, timestamp))
    case.updated_at = timestamp


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="cra-state-ledger",
        description="Local-first incident and reporting-obligation ledger.",
    )
    parser.add_argument("--store", type=Path, default=default_store_path(),
                        help=f"JSON store path (default: {default_store_path()})")
    commands = parser.add_subparsers(dest="command", required=True)

    product = commands.add_parser("product", help="Manage registered products.")
    product_commands = product.add_subparsers(dest="product_command", required=True)
    product_add = product_commands.add_parser("add", help="Register a product.")
    product_add.add_argument("--name", required=True)
    product_add.add_argument("--manufacturer")
    product_add.add_argument("--version")
    product_add.add_argument("--identifier", action="append", default=[])
    product_commands.add_parser("list", help="List products.")

    case = commands.add_parser("case", help="Manage incident cases.")
    case_commands = case.add_subparsers(dest="case_command", required=True)
    case_add = case_commands.add_parser("add", help="Create a not-assessed case.")
    case_add.add_argument("--product-id", required=True)
    case_add.add_argument("--type", choices=[v.value for v in CaseType], required=True)
    case_add.add_argument("--title", required=True)
    case_add.add_argument("--description", default="")
    case_add.add_argument("--aware-at", required=True)
    case_add.add_argument("--detected-at")
    case_commands.add_parser("list", help="List cases.")
    case_show = case_commands.add_parser("show", help="Show case and deadlines.")
    case_show.add_argument("case_id")

    assess = case_commands.add_parser("assess", help="Record a human reportability decision.")
    assess.add_argument("case_id")
    assess.add_argument("--value", choices=[v.value for v in Reportability], required=True)
    assess.add_argument("--by", required=True)
    assess.add_argument("--reason")

    submit = case_commands.add_parser("submit", help="Record obligation submission.")
    submit.add_argument("case_id")
    submit.add_argument("--obligation",
                        choices=["early-warning", "72h-notification", "final-report"],
                        required=True)
    submit.add_argument("--submitted-at")
    submit.add_argument("--by", default="operator")

    corrective = case_commands.add_parser("set-corrective-measure",
                                           help="Record corrective-measure availability.")
    corrective.add_argument("case_id")
    corrective.add_argument("--available-at", required=True)
    corrective.add_argument("--by", default="operator")

    evidence = case_commands.add_parser("evidence-add", help="Add an evidence locator.")
    evidence.add_argument("case_id")
    evidence.add_argument("--description", required=True)
    evidence.add_argument("--reference", required=True)
    evidence.add_argument("--added-by", default="operator")

    resolve = case_commands.add_parser("resolve", help="Resolve a case.")
    resolve.add_argument("case_id")
    resolve.add_argument("--notes", required=True)
    resolve.add_argument("--by", default="operator")
    history = case_commands.add_parser("history", help="Show event history.")
    history.add_argument("case_id")

    report = commands.add_parser("report", help="Show reporting deadlines and status.")
    report.add_argument("--at", help="Evaluation timestamp with UTC offset.")
    return parser


def _print_json(value: object) -> None:
    print(json.dumps(value, ensure_ascii=False, indent=2, default=str))


def _case_summary(case: IncidentCase) -> dict[str, object]:
    return {
        "id": case.id, "product_id": case.product_id,
        "type": case.case_type.value, "title": case.title,
        "reportability": case.reportability.value, "status": case.status.value,
        "aware_at": case.aware_at.isoformat(),
    }


def _deadline_view(case: IncidentCase, now: datetime) -> dict[str, object]:
    deadlines = [{
        "key": item.key, "label": item.label, "due_at": item.due_at.isoformat(),
        "basis": item.basis, "status": item.status_at(now),
        "submitted_at": item.submitted_at.isoformat() if item.submitted_at else None,
    } for item in compute_deadlines(case)]
    return {"deadlines": deadlines, "pending_inputs": missing_deadline_inputs(case)}


def _handle(args: argparse.Namespace) -> int:
    store = LedgerStore(args.store)

    if args.command == "product":
        if args.product_command == "add":
            product = make_product(args.name, args.manufacturer, args.version, args.identifier)
            store.add_product(product)
            print(f"Product created: {product.id}")
            return 0
        _print_json([item.to_dict() for item in store.list_products()])
        return 0

    if args.command == "case":
        if args.case_command == "add":
            case = make_case(
                product_id=args.product_id, case_type=CaseType(args.type),
                title=args.title, description=args.description,
                aware_at=parse_datetime(args.aware_at, "aware_at"),
                detected_at=parse_datetime(args.detected_at, "detected_at")
                if args.detected_at else None,
            )
            store.add_case(case)
            print(f"Case created: {case.id}")
            print("Reportability: not-assessed (human decision required)")
            return 0

        if args.case_command == "list":
            _print_json([_case_summary(item) for item in store.list_cases()])
            return 0

        case = store.get_case(args.case_id)
        if args.case_command == "show":
            _print_json({"case": case.to_dict(), **_deadline_view(case, utc_now())})
            return 0
        if args.case_command == "history":
            _print_json([item.to_dict() for item in case.events])
            return 0
        if args.case_command == "assess":
            value = Reportability(args.value)
            reason = args.reason.strip() if args.reason else None
            if value is not Reportability.NOT_ASSESSED and not reason:
                raise LedgerError("A reason is required for reportable/not-reportable decisions.")
            now = utc_now()
            updated = replace(
                case, reportability=value,
                assessed_at=now if value is not Reportability.NOT_ASSESSED else None,
                assessed_by=args.by if value is not Reportability.NOT_ASSESSED else None,
                assessment_reason=reason if value is not Reportability.NOT_ASSESSED else None,
            )
            updated.events = list(case.events)
            _add_event(updated, "reportability-assessed", args.by,
                       {"value": value.value, "reason": reason}, now)
            store.update_case(updated)
            print(f"Reportability recorded: {value.value} (by {args.by})")
            return 0
        if args.case_command == "submit":
            if case.reportability is not Reportability.REPORTABLE:
                raise LedgerError("Cannot record a reporting submission unless a human marked the case reportable.")
            submitted_at = _timestamp(args.submitted_at, "submitted_at")
            field_map = {
                "early-warning": "early_warning_submitted_at",
                "72h-notification": "notification_submitted_at",
                "final-report": "final_report_submitted_at",
            }
            field_name = field_map[args.obligation]
            if getattr(case, field_name) is not None:
                raise LedgerError(f"{args.obligation} is already recorded as submitted.")
            if (args.obligation == "final-report"
                    and case.case_type is CaseType.ACTIVELY_EXPLOITED_VULNERABILITY
                    and case.corrective_measure_available_at is None):
                raise LedgerError("Record corrective-measure availability before the final report.")
            if (args.obligation == "final-report"
                    and case.case_type is CaseType.SEVERE_INCIDENT
                    and case.notification_submitted_at is None):
                raise LedgerError("Record the 72h notification submission before the final report.")
            updated = replace(case)
            setattr(updated, field_name, submitted_at)
            updated.events = list(case.events)
            _add_event(updated, "obligation-submitted", args.by,
                       {"obligation": args.obligation,
                        "submitted_at": submitted_at.isoformat()})
            store.update_case(updated)
            print(f"Submission recorded: {args.obligation} at {submitted_at.isoformat()}")
            return 0
        if args.case_command == "set-corrective-measure":
            if case.case_type is not CaseType.ACTIVELY_EXPLOITED_VULNERABILITY:
                raise LedgerError("Corrective-measure availability applies only to actively-exploited-vulnerability cases.")
            if case.corrective_measure_available_at is not None:
                raise LedgerError("Corrective-measure availability is already recorded.")
            available_at = parse_datetime(args.available_at, "available_at")
            updated = replace(case, corrective_measure_available_at=available_at)
            updated.events = list(case.events)
            _add_event(updated, "corrective-measure-available", args.by,
                       {"available_at": available_at.isoformat()})
            store.update_case(updated)
            print(f"Corrective measure recorded at {available_at.isoformat()}")
            return 0
        if args.case_command == "evidence-add":
            item = EvidenceReference(
                id=new_id(), description=args.description, reference=args.reference,
                added_at=utc_now(), added_by=args.added_by,
            )
            updated = replace(case, evidence_refs=[*case.evidence_refs, item])
            updated.events = list(case.events)
            _add_event(updated, "evidence-reference-added", args.added_by,
                       {"evidence_id": item.id, "description": item.description,
                        "reference": item.reference}, item.added_at)
            store.update_case(updated)
            print(f"Evidence reference added: {item.id}")
            return 0
        if args.case_command == "resolve":
            if case.status is CaseStatus.RESOLVED:
                raise LedgerError("Case is already resolved.")
            now = utc_now()
            updated = replace(case, status=CaseStatus.RESOLVED,
                              resolved_at=now, resolution_notes=args.notes)
            updated.events = list(case.events)
            _add_event(updated, "case-resolved", args.by, {"notes": args.notes}, now)
            store.update_case(updated)
            print(f"Case resolved: {case.id}")
            return 0

    if args.command == "report":
        now = parse_datetime(args.at, "at") if args.at else utc_now()
        rows = []
        for case in store.list_cases():
            if case.reportability is Reportability.NOT_ASSESSED:
                rows.append({**_case_summary(case),
                             "reporting_status": "human-assessment-required",
                             "deadlines": [], "pending_inputs": []})
            else:
                rows.append({
                    **_case_summary(case),
                    "reporting_status": "not-reportable"
                    if case.reportability is Reportability.NOT_REPORTABLE else "reportable",
                    **_deadline_view(case, now),
                })
        _print_json({"evaluated_at": now.isoformat(), "store": str(args.store), "cases": rows})
        return 0
    raise LedgerError("Unsupported command.")


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return _handle(args)
    except (LedgerError, StoreError, OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
