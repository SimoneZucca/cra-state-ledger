# Regulatory Scope and Assumptions

## Purpose
CRA State Ledger records information relevant to an incident and reporting-obligation workflow. It is an administrative record tool, not a legal opinion, conformity assessment, incident detector or automated regulatory decision system.

## Human decision boundary
The application never evaluates facts to decide whether a case is reportable. New cases start with not-assessed. A user must explicitly set reportable or not-reportable, identify who made the assessment and record a rationale. Only a case explicitly marked reportable receives calculated reporting deadlines.

A not-reportable decision remains in the ledger with its rationale and event history. Changing an assessment is possible through a subsequent human action and is recorded as a new event.

## Configured case types
- actively-exploited-vulnerability
- severe-incident

## Deadline policy implemented
The application implements only these project-specified calculations:
1. Early warning: 24 hours after aware_at.
2. 72-hour notification: 72 hours after aware_at.
3. Actively exploited vulnerability final report: 14 days after corrective_measure_available_at.
4. Severe incident final report: one calendar month after the timestamp at which the 72-hour notification was submitted.

The severe-incident final-report clock is anchored to the recorded notification submission timestamp, not the awareness timestamp. If no notification submission timestamp exists, the final-report deadline is not calculated. If corrective-measure availability is absent for an actively exploited vulnerability, that final-report deadline is not calculated.

A calendar month is calculated by advancing the month and clamping the day to the target month's last valid day. Durations of 24/72 hours and 14 days are elapsed-time durations. All datetimes must include a UTC offset or timezone.

## Important limitations
These project rules are implementation inputs, not a complete legal specification. The application does not determine product or economic-operator scope, severity, awareness attribution, reporting recipient, reporting channel, national process, exceptions, extensions, or whether a deadline has been legally suspended or otherwise affected. It does not submit a report.

Before relying on a record operationally, a responsible person must verify current legislation, applicable guidance, facts, triggering timestamps and reporting route. CLI status labels are workflow aids only and do not replace legal review.
