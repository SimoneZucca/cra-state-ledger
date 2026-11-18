# CRA State Ledger

Local-first incident and reporting-obligation ledger for the EU Cyber Resilience Act.

Track product → incident → human reportability assessment → obligations → deadlines → evidence references → resolution. Single-user Python CLI, local JSON persistence, no network, cloud, AI, telemetry, regulator integration, web UI or vulnerability scanner.

## Features

- Product and incident registers.
- Case types: actively-exploited-vulnerability and severe-incident.
- Human-only reportability: not-assessed, reportable, not-reportable.
- Deterministic timezone-aware deadlines, including calendar-month arithmetic.
- Event history, evidence locators and resolution records.
- Atomic JSON writes and validation.
- Python 3.11+, standard library at runtime.

## Install

~~~bash
python -m pip install .
python -m pip install -e ".[dev]"  # optional development tools
~~~

Run without installation:

~~~bash
python -m cra_state_ledger --help
~~~

Default store: ~/.cra-state-ledger/ledger.json. Place --store PATH before the command to select another file.

## Quick start

~~~bash
cra-state-ledger product add --name "Example Router" --manufacturer "Example GmbH" --version "2.4.1"
cra-state-ledger product list
cra-state-ledger case add --product-id PRODUCT_ID --type actively-exploited-vulnerability --title "Remote code execution" --aware-at 2026-11-18T10:30:00+01:00
~~~

New cases always start as not-assessed. A person must make the determination:

~~~bash
cra-state-ledger case assess CASE_ID --value reportable --by "Incident owner" --reason "Human decision and factual basis."
cra-state-ledger case submit CASE_ID --obligation early-warning
cra-state-ledger case submit CASE_ID --obligation 72h-notification
~~~

For an actively exploited vulnerability, record corrective-measure availability before the final report:

~~~bash
cra-state-ledger case set-corrective-measure CASE_ID --available-at 2026-11-20T16:00:00+01:00
cra-state-ledger case submit CASE_ID --obligation final-report
~~~

For a severe incident, the final-report deadline is calculated from the actual 72-hour notification submission timestamp. Record that notification first.

~~~bash
cra-state-ledger case evidence-add CASE_ID --description "Incident timeline" --reference "evidence/INC-001/timeline.pdf" --added-by "Incident lead"
cra-state-ledger case show CASE_ID
cra-state-ledger case history CASE_ID
cra-state-ledger report
cra-state-ledger report --at 2026-11-21T12:00:00+01:00
~~~

Evidence references are inert locators. The application does not read, copy or upload their targets.

## Deadline rules implemented

Deadlines are generated only for cases explicitly marked reportable by a human.

| Obligation | Calculation |
|---|---|
| Early Warning | aware_at + 24 hours |
| 72h Notification | aware_at + 72 hours |
| Actively exploited vulnerability final report | corrective_measure_available_at + 14 days |
| Severe incident final report | 72h notification submission + 1 calendar month |

A calendar month is not 30 days. The date advances to the same day in the next month, clamped to that month's last valid day. Durations of 24/72 hours and 14 days are elapsed-time durations. All timestamps require an explicit timezone or UTC offset.

A final-report deadline is omitted until its required anchor exists. No missing timestamp is guessed. Use report --at for reproducible deadline status calculations.

## Data and limitations

The JSON store contains products and cases. Each case includes human assessment, obligation submission timestamps, evidence references, resolution fields and event history. Material mutations append an event with timestamp, actor and structured details.

Atomic replacement protects against partially written JSON files, but this is not a multi-user database or backup solution. The store is plain JSON and is not encrypted or tamper-proof.

This is an operational record-keeping aid, not a legal determination engine. It does not decide reportability, interpret scope or severity, detect incidents, transmit reports or contact authorities. The configured calculations implement only the project rules above, not every condition or procedure that may apply under the CRA. A responsible human must verify applicable law, facts, trigger timestamps and reporting process. See docs/regulatory-scope.md and docs/security-model.md.

## Development

~~~bash
python -m pytest
python -m ruff check .
~~~

MIT License.
