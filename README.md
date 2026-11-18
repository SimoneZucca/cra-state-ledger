# CRA State Ledger

**A local-first incident and reporting-obligation ledger for the EU Cyber Resilience Act.**

Record the path from product and incident through human reportability assessment, reporting obligations, deadlines, evidence references and resolution — with explicit timestamps and a reviewable event history.

[![CI](https://github.com/SimoneZucca/cra-state-ledger/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/SimoneZucca/cra-state-ledger/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Runtime dependencies](https://img.shields.io/badge/runtime%20dependencies-none-brightgreen.svg)](#architecture-overview)
[![Interface](https://img.shields.io/badge/interface-CLI%20only-informational.svg)](#installation)

> [!IMPORTANT]
> **CRA State Ledger does not determine reportability. A human must make and record that decision.** The software does not provide legal advice, submit reports or guarantee compliance. It is a local record-keeping tool, not a regulator-facing reporting system.

---

## Executive Summary

CRA State Ledger is a single-user command-line application for recording product-related cybersecurity incidents and tracking the reporting workflow associated with them.

It provides a structured local record for:

- products and the incidents associated with them;
- incident type, discovery time and awareness time;
- a human reportability decision, assessor and rationale;
- reporting-obligation submission timestamps;
- deadlines calculated from explicitly recorded trigger timestamps;
- evidence references and a chronological case-event history;
- resolution state and resolution notes.

The application is written for Python 3.11+ and persists data in a local JSON file. Its runtime uses the Python standard library. It has no cloud service, external API, telemetry, AI component, web interface, vulnerability scanner or regulator integration.

The project currently supports two case types:

- \`actively-exploited-vulnerability\`
- \`severe-incident\`

Its deadline engine implements the calculation rules documented below. It deliberately does not infer missing timestamps or make legal or reportability decisions.

## Problem Statement

Incident response creates a time-sensitive record-keeping problem. Relevant facts are often spread across product inventories, incident tickets, internal messages, evidence folders and reporting workflows.

That fragmentation makes it harder to answer basic operational questions:

- Which product is affected?
- When was the incident detected, and when did the organisation become aware?
- Who assessed whether the case is reportable, and why?
- Which reporting obligations apply under the organisation's assessment?
- What timestamp anchors each deadline?
- Was an obligation submitted, and when?
- Which evidence references support the record?
- What changed before the case was resolved?

A task tracker or general incident ticket can hold some of this information, but it may not preserve the explicit relationship between an awareness timestamp, a human decision, a reporting obligation and the deadline derived from its trigger.

## Why CRA State Ledger Exists

CRA State Ledger provides a focused ledger for this record chain:

**Product → Incident → Human Assessment → Reporting Obligations → Deadlines → Evidence → Resolution**

The goal is traceability, not automation of regulatory judgement.

Each case has a stable identifier and a structured record. Material changes append events containing an event type, timestamp, actor and structured details. Reporting deadlines are calculated from recorded data and can be reviewed again at a specific evaluation time.

The project favours a small, inspectable local tool over a networked compliance platform. The ledger remains under the operator's control and can be reviewed as ordinary JSON.

## Key Features

| Capability | Behaviour |
|---|---|
| Product register | Store product name, manufacturer, version and identifiers |
| Incident register | Associate each case with a registered product |
| Supported case types | Actively exploited vulnerability and severe incident |
| Human reportability | Record \`not-assessed\`, \`reportable\` or \`not-reportable\` |
| Assessment traceability | Store assessor, assessment timestamp and rationale |
| Deadline calculation | Calculate configured obligations from explicit timestamps |
| Submission records | Record when an obligation was submitted |
| Late submission status | Distinguish submitted on time from submitted after its deadline |
| Evidence references | Store descriptions and inert path/URI/reference strings |
| Event history | Append an event for case creation and material changes |
| Resolution | Record resolved state, timestamp and notes |
| Local persistence | Store data in a versioned JSON document |
| Atomic writes | Write a temporary file and replace the target file after flushing |

> [!NOTE]
> Evidence references are pointers only. CRA State Ledger does not open, inspect, copy, upload, hash or verify referenced evidence files.

## Core Concepts

### Product

A product is the subject associated with one or more incident records. A product stores a name and may include manufacturer, version and additional identifiers.

### Incident case

An incident case records what happened in relation to a product. It includes:

- a case type, title and description;
- \`detected_at\` and \`aware_at\` timestamps;
- the current reportability value and assessment metadata;
- corrective-measure availability, when applicable;
- submission timestamps for reporting obligations;
- evidence references;
- open/resolved status and resolution information;
- an event history.

### Human reportability assessment

Reportability is not inferred by the application. A new case starts as \`not-assessed\`.

A human operator may record one of the following values:

| Value | Meaning |
|---|---|
| \`not-assessed\` | No human decision has been recorded |
| \`reportable\` | A human has determined the case to be reportable |
| \`not-reportable\` | A human has determined the case not to be reportable |

For a \`reportable\` or \`not-reportable\` decision, the CLI requires an assessor and a non-empty reason. The application records the assessment time. A later assessment is a new event; the event history retains the previous recorded decision.

Only a case explicitly marked \`reportable\` receives calculated reporting deadlines.

### Reporting obligation

An obligation represents a reporting action tracked by the ledger:

- \`early-warning\`
- \`72h-notification\`
- \`final-report\`

The current implementation stores submission timestamps directly on the case. Deadline views are derived from case type, reportability and those timestamps; there is no separately persisted obligation table.

### Deadline

A deadline is a calculated due timestamp plus its basis and submission status. The calculation is deterministic for the same case data and evaluation instant.

### Evidence reference

An evidence reference stores a description, reference string, timestamp and optional actor. It does not contain the evidence itself.

### Case event

A case event records a material action or state change. Events are useful for operational traceability, but they are not cryptographically signed and do not constitute a tamper-proof audit log.

## Architecture Overview

CRA State Ledger is organised around a local CLI, domain model, deadline calculation module and JSON store.

~~~mermaid
flowchart LR
    P["Product"] --> I["Incident Case"]
    I --> A["Human Reportability<br/>Assessment"]
    A --> O["Reporting Obligations"]
    O --> D["Deterministic<br/>Deadline Views"]
    I --> E["Evidence References"]
    O --> E
    E --> R["Resolution"]
    D --> R

    CLI["CLI"] <--> DOMAIN["Domain Model"]
    DOMAIN <--> DEADLINES["Deadline Engine"]
    DOMAIN <--> STORE["JSON Store"]
    STORE --> FILE[("Local JSON File")]
~~~

### Runtime boundaries

- **CLI:** parses commands, validates required options and presents records.
- **Domain model:** defines products, cases, reportability values, evidence references and case events.
- **Deadline engine:** calculates due timestamps and evaluates obligation status.
- **JSON store:** validates the loaded ledger and persists changes through atomic file replacement.

There is no network layer or service process.

## Workflow Overview

The following diagram describes a typical operational progression. It is a workflow illustration, **not** a persisted multi-state state machine in the current implementation.

~~~mermaid
stateDiagram-v2
    [*] --> Detected
    Detected --> Triaged
    Triaged --> ImpactAssessed
    ImpactAssessed --> Reportable: Human decision
    ImpactAssessed --> NotReportable: Human decision
    NotReportable --> Closed
    Reportable --> Notified: Submission recorded
    Notified --> Remediated
    Remediated --> Closed
    Closed --> [*]
~~~

The CLI currently persists a simpler case status: \`open\` or \`resolved\`. The other labels above are conceptual workflow stages; they are not enforced transition values.

A typical case workflow is:

1. Register the affected product.
2. Create the incident case with its case type and awareness timestamp.
3. Have an authorised person assess reportability.
4. Record applicable reporting submissions and their actual timestamps.
5. Record the corrective-measure availability timestamp for an actively exploited vulnerability.
6. Add evidence references as supporting material is identified.
7. Review calculated deadlines and case history.
8. Resolve the case with closure notes.

## Data Model

The JSON store is a versioned document containing \`products\` and \`cases\`. A case contains embedded event and evidence-reference arrays.

~~~mermaid
classDiagram
    class Product {
        +string id
        +string name
        +string manufacturer
        +string version
        +string[] identifiers
        +datetime created_at
        +datetime updated_at
    }

    class CaseRecord {
        +string id
        +string product_id
        +CaseType case_type
        +string title
        +datetime detected_at
        +datetime aware_at
        +Reportability reportability
        +datetime assessed_at
        +string assessed_by
        +string assessment_reason
        +datetime corrective_measure_available_at
        +datetime early_warning_submitted_at
        +datetime notification_submitted_at
        +datetime final_report_submitted_at
        +CaseStatus status
        +datetime resolved_at
    }

    class CaseEvent {
        +string id
        +string event_type
        +datetime occurred_at
        +string actor
        +object details
    }

    class EvidenceReference {
        +string id
        +string description
        +string reference
        +datetime added_at
        +string added_by
    }

    class Obligation {
        <<derived view>>
        +string key
        +datetime due_at
        +string basis
        +datetime submitted_at
        +string status
    }

    Product "1" --> "0..*" CaseRecord : product_id
    CaseRecord "1" *-- "0..*" CaseEvent : events
    CaseRecord "1" *-- "0..*" EvidenceReference : evidence_refs
    CaseRecord ..> Obligation : derives
~~~

> [!NOTE]
> \`Obligation\` in the diagram is a derived view, not a separately persisted entity. The implementation computes deadline objects from fields stored on \`CaseRecord\`.

### Store format

The top-level JSON structure is:

~~~json
{
  "schema_version": 1,
  "products": [],
  "cases": []
}
~~~

The repository includes JSON Schema documents for a case and the top-level store:

- [schemas/case.schema.json](schemas/case.schema.json)
- [schemas/case-store.schema.json](schemas/case-store.schema.json)

## Deadline Calculation Flow

The deadline engine only calculates deadlines when reportability is explicitly \`reportable\`.

~~~mermaid
flowchart TD
    A["Record awareness timestamp<br/>aware_at"] --> B["Early Warning due<br/>aware_at + 24 hours"]
    A --> C["72h Notification due<br/>aware_at + 72 hours"]
    C --> D{"Case type"}
    D -->|Actively exploited vulnerability| E{"Corrective measure<br/>availability recorded?"}
    E -->|Yes| F["Final Report due<br/>availability + 14 days"]
    E -->|No| G["Final Report pending<br/>required timestamp"]
    D -->|Severe incident| H{"72h notification<br/>submission recorded?"}
    H -->|Yes| I["Final Report due<br/>submission + 1 calendar month"]
    H -->|No| J["Final Report pending<br/>notification submission"]
~~~

### Implemented deadline rules

| Obligation | Trigger | Due timestamp |
|---|---|---|
| Early Warning | \`aware_at\` | \`aware_at + 24 hours\` |
| 72h Notification | \`aware_at\` | \`aware_at + 72 hours\` |
| Vulnerability Final Report | \`corrective_measure_available_at\` | \`corrective_measure_available_at + 14 days\` |
| Severe Incident Final Report | \`notification_submitted_at\` | \`notification_submitted_at + 1 calendar month\` |

**Calendar-month handling:** one calendar month is not treated as 30 days. The implementation advances to the corresponding day in the next month and clamps the day to the last valid day when necessary. For example, 31 January advances to 28 February, or 29 February in a leap year.

All supplied timestamps must include a timezone or UTC offset. The CLI records the current UTC timestamp when a submission time is not supplied explicitly. Historical submissions can be entered with \`--submitted-at\`.

If a required final-report anchor has not been recorded, the final-report deadline is not calculated. The report view exposes the missing input instead of estimating a date.

### Deadline status values

| Status | Meaning |
|---|---|
| \`open\` | Not submitted; more than 24 hours remain |
| \`due-soon\` | Not submitted; due within 24 hours |
| \`overdue\` | Not submitted; due timestamp has passed |
| \`submitted\` | Submission recorded at or before the due timestamp |
| \`submitted-late\` | Submission recorded after the due timestamp |

The evaluation instant can be fixed with \`cra-state-ledger report --at TIMESTAMP\` to make status output reproducible.

## Installation

### Requirements

- Python 3.11 or newer
- Windows, macOS or Linux
- No runtime third-party Python dependencies

Clone the repository and install the package:

~~~bash
git clone https://github.com/SimoneZucca/cra-state-ledger.git
cd cra-state-ledger
python -m pip install .
~~~

Install development dependencies when contributing:

~~~bash
python -m pip install -e ".[dev]"
~~~

The optional development dependencies include pytest, Ruff and jsonschema.

Verify the command is available:

~~~bash
cra-state-ledger --help
~~~

You can also run the module directly:

~~~bash
python -m cra_state_ledger --help
~~~

## Quick Start

The default ledger path is:

~~~text
~/.cra-state-ledger/ledger.json
~~~

Use \`--store PATH\` before the command to select another JSON file.

### 1. Register a product

~~~bash
cra-state-ledger product add \
  --name "Example Router" \
  --manufacturer "Example GmbH" \
  --version "2.4.1"
~~~

The command prints the new product ID. Use that ID in the next command.

### 2. Create an incident case

~~~bash
cra-state-ledger case add \
  --product-id PRODUCT_ID \
  --type actively-exploited-vulnerability \
  --title "Unauthenticated remote code execution" \
  --description "Incident record opened after internal triage." \
  --aware-at 2026-11-18T10:30:00+01:00
~~~

The new case is created as \`not-assessed\`. The application does not make a reportability decision.

### 3. Record a human assessment

~~~bash
cra-state-ledger case assess CASE_ID \
  --value reportable \
  --by "Product Security Lead" \
  --reason "Human assessment based on the incident facts and applicable process."
~~~

A non-empty rationale is required for \`reportable\` and \`not-reportable\`.

### 4. Record reporting submissions

~~~bash
cra-state-ledger case submit CASE_ID --obligation early-warning
cra-state-ledger case submit CASE_ID --obligation 72h-notification
~~~

By default, each command records the current UTC timestamp. To enter a historical submission, provide \`--submitted-at\` with an ISO-8601 timestamp that includes an offset.

### 5. Record corrective-measure availability

For an actively exploited vulnerability:

~~~bash
cra-state-ledger case set-corrective-measure CASE_ID \
  --available-at 2026-11-20T16:00:00+01:00
~~~

### 6. Review the case and deadlines

~~~bash
cra-state-ledger case show CASE_ID
cra-state-ledger report
cra-state-ledger case history CASE_ID
~~~

## CLI Examples

### Select a separate store

~~~bash
cra-state-ledger --store ./data/ledger.json product list
~~~

### List products and cases

~~~bash
cra-state-ledger product list
cra-state-ledger case list
~~~

### Create a severe-incident case

~~~bash
cra-state-ledger case add \
  --product-id PRODUCT_ID \
  --type severe-incident \
  --title "Service outage affecting product security" \
  --aware-at 2026-11-18T09:00:00+01:00
~~~

### Record a not-reportable decision

~~~bash
cra-state-ledger case assess CASE_ID \
  --value not-reportable \
  --by "Incident Response Manager" \
  --reason "Document the human assessment and the evidence considered."
~~~

### Record a severe-incident final-report trigger

For a severe incident, record the 72h notification submission first. Its actual submission timestamp anchors the final-report deadline.

~~~bash
cra-state-ledger case submit CASE_ID \
  --obligation 72h-notification \
  --submitted-at 2026-11-21T08:45:00+01:00

cra-state-ledger case submit CASE_ID --obligation final-report
~~~

### Add an evidence reference

~~~bash
cra-state-ledger case evidence-add CASE_ID \
  --description "Internal incident timeline" \
  --reference "evidence/INC-2026-001/timeline.pdf" \
  --added-by "Incident lead"
~~~

The reference is stored as text. The target file remains wherever the operator maintains it.

### Resolve a case

~~~bash
cra-state-ledger case resolve CASE_ID \
  --notes "Mitigation completed and closure reviewed." \
  --by "Product Security Lead"
~~~

### Inspect event history

~~~bash
cra-state-ledger case history CASE_ID
~~~

### Generate a reproducible report

~~~bash
cra-state-ledger report --at 2026-11-21T12:00:00+01:00
~~~

### Command reference

| Command | Purpose |
|---|---|
| \`product add\` | Register a product |
| \`product list\` | List products |
| \`case add\` | Create a new case |
| \`case list\` | List incident cases |
| \`case show CASE_ID\` | Show a case and calculated deadlines |
| \`case assess CASE_ID\` | Record a human reportability decision |
| \`case submit CASE_ID\` | Record an obligation submission |
| \`case set-corrective-measure CASE_ID\` | Record corrective-measure availability |
| \`case evidence-add CASE_ID\` | Add an evidence reference |
| \`case history CASE_ID\` | Display case events |
| \`case resolve CASE_ID\` | Resolve a case |
| \`report\` | Generate deadline and workflow status output |

Run \`cra-state-ledger --help\`, \`cra-state-ledger product --help\` or \`cra-state-ledger case --help\` for command-specific options.

## Use Cases

### Product security teams

Maintain a local incident register associated with affected products. Preserve the awareness timestamp, assessment rationale, reporting activity and supporting evidence references in one structured record.

### Incident response teams

Record the sequence of material case actions and retain explicit submission timestamps for later review.

### Compliance teams and CRA practitioners

Use the ledger as an operational companion for tracking reporting-related dates after a human has assessed the case. Keep legal analysis and regulatory interpretation with the responsible people and processes.

### Auditors and reviewers

Inspect structured case data, the current human assessment and the event history. Evidence locators can point to independently maintained records.

### Open-source contributors

Extend a focused Python CLI and its JSON data model without a required hosted service or external runtime integration.

## Security Model

CRA State Ledger is designed to keep its data local, but local-first does not mean secure by default.

### Data handling

- The ledger is a plain UTF-8 JSON file.
- The application makes no network requests.
- The application does not transmit incident records or evidence references.
- Evidence locators are stored as strings and are not opened or validated.
- The application does not encrypt the JSON store.
- The application does not provide multi-user access controls.

### Persistence integrity

Writes are prepared in a temporary file in the destination directory, flushed and synchronised, then atomically moved over the target file. This reduces the risk of leaving a partially written JSON document after an interrupted write.

Atomic replacement is not equivalent to transactional database guarantees. It does not provide multi-process locking, lost-update prevention, tamper evidence or cryptographic integrity.

### Operational recommendations

- Restrict filesystem permissions on the ledger and its parent directory.
- Use full-disk encryption or an approved encrypted volume where appropriate.
- Keep protected backups and test restoration procedures.
- Avoid storing credentials, secrets or unnecessary personal data in case descriptions.
- Protect evidence files independently; this application does not secure them.
- Do not treat the event history as a forensic chain of custody.

> [!WARNING]
> **The JSON ledger is not tamper-proof and is not encrypted by the application.** A local user or process with write access can alter it. Use operating-system controls, encryption and independent backups appropriate to the sensitivity of the records.

## Regulatory Scope

CRA State Ledger is designed around a limited incident and reporting-obligation workflow for the EU Cyber Resilience Act. Its implementation supports the following case categories:

- \`actively-exploited-vulnerability\`
- \`severe-incident\`

The deadline engine implements the project-defined calculations:

- Early Warning: 24 hours after \`aware_at\`.
- 72h Notification: 72 hours after \`aware_at\`.
- Actively exploited vulnerability final report: 14 days after \`corrective_measure_available_at\`.
- Severe incident final report: one calendar month after \`notification_submitted_at\`.

These calculations do not amount to a complete legal rules engine. The software does not determine whether a product or operator is in scope, whether an incident meets a legal threshold, how awareness should be attributed, which authority or channel applies, or whether a legal exception or other procedural condition changes the outcome.

> [!CAUTION]
> **CRA State Ledger does not provide legal advice and does not guarantee CRA compliance.** The configured deadlines are operational calculations based on the project's stated assumptions. Verify current legal requirements, guidance, triggering facts and reporting procedures with the responsible legal and compliance professionals.

### Human responsibility

A person is responsible for:

1. deciding whether an incident is reportable;
2. recording the decision, assessor and rationale;
3. verifying the timestamps that trigger each deadline;
4. determining the applicable reporting recipient and procedure;
5. submitting any required report through the appropriate channel;
6. maintaining and protecting the underlying evidence.

The tool records those activities; it does not perform them.

## Project Limitations

The current implementation is intentionally narrow.

| Area | Current boundary |
|---|---|
| Users | Single user; no collaboration or role-based access |
| Interface | CLI only; no web UI |
| Persistence | Local JSON; no database service |
| Encryption | No application-level encryption |
| Integrity | Atomic writes, but no cryptographic tamper protection |
| Concurrency | No multi-process locking or concurrent-write guarantees |
| Reportability | Human decision only |
| Legal interpretation | Not provided |
| Reporting | No report transmission or regulator integration |
| Evidence | References only; no evidence ingestion or verification |
| Detection | No vulnerability scanner or incident detection |
| Connectivity | No cloud service, external API or telemetry |
| Automation | No AI or automated legal judgement |

## Roadmap Snapshot

The core ledger scope includes local persistence, product and incident records, human assessment, deadline calculations, evidence references, event history, CLI commands, JSON Schemas and CI configuration.

The repository roadmap identifies future reliability and usability work, including encrypted-at-rest storage, import/export validation, backup and restore support, stronger event-history integrity checks and additional report formats. These are planned items, not current capabilities.

See [ROADMAP.md](ROADMAP.md) for the maintained project roadmap.

## Repository Structure

~~~text
cra-state-ledger/
├── .github/
│   └── workflows/
│       └── ci.yml
├── docs/
│   ├── data-model.md
│   ├── regulatory-scope.md
│   ├── security-model.md
│   └── usage.md
├── schemas/
│   ├── case.schema.json
│   └── case-store.schema.json
├── src/
│   └── cra_state_ledger/
│       ├── __init__.py
│       ├── __main__.py
│       ├── cli.py
│       ├── deadlines.py
│       ├── domain.py
│       └── store.py
├── tests/
│   ├── test_cli.py
│   ├── test_deadlines.py
│   ├── test_domain.py
│   ├── test_schema.py
│   └── test_store.py
├── CHANGELOG.md
├── CONTRIBUTING.md
├── LICENSE
├── pyproject.toml
├── README.md
├── ROADMAP.md
└── SECURITY.md
~~~

## Why Local-First

Incident records can contain sensitive product, vulnerability, operational and organisational information. A local-first design gives the operator direct control over where the ledger is stored and how it is backed up.

It also keeps the deployment and runtime model straightforward:

- no hosted account or service is required;
- no cloud dependency is needed to create or inspect records;
- no telemetry is emitted by the application;
- the JSON store can be inspected with ordinary tools;
- the runtime has no third-party Python dependencies.

Local-first is a deployment and data-control choice, not a security guarantee. The operator remains responsible for permissions, encryption, backups, integrity and access to the machine.

## FAQ

### Does CRA State Ledger decide whether an incident is reportable?

No. A human must choose \`reportable\` or \`not-reportable\` and record the assessor and rationale. New cases start as \`not-assessed\`.

### Does it submit Early Warnings or notifications?

No. It records submission timestamps entered by the operator. Reports must be submitted through the appropriate external process by the responsible organisation.

### Does it guarantee compliance with the Cyber Resilience Act?

No. It is not legal advice, a complete legal rules engine or a compliance certification tool.

### Why are no deadlines shown for my case?

Deadlines are calculated only after a human has marked the case \`reportable\`. A final-report deadline also requires its relevant trigger: corrective-measure availability for actively exploited vulnerabilities, or the 72h notification submission timestamp for severe incidents.

### Why does the severe-incident final-report deadline use the notification submission timestamp?

That is the calculation configured for this project: one calendar month after the recorded 72h notification submission. The tool does not substitute the awareness timestamp or estimate a missing submission time.

### Is one calendar month the same as 30 days?

No. The implementation advances the calendar month and clamps the day to the last valid day in the target month.

### Is the JSON file encrypted?

No. The application stores plain JSON. Use operating-system permissions and disk or volume encryption where appropriate.

### Is the event history tamper-proof?

No. Events provide an operational history of recorded changes. They are not signed, hash-chained or protected against a local actor who can modify the store.

### Can multiple users work on the same ledger simultaneously?

The current application is designed for a single user. It does not provide multi-user coordination or multi-process locking.

### Does it store evidence files?

No. It stores evidence descriptions and reference strings only. Evidence remains in the location managed by the operator.

### Does it require an internet connection?

The application itself has no network dependency. Installing Python or development packages may require access to a package source unless those packages are already available locally.

### Where is the ledger stored?

By default, at \`~/.cra-state-ledger/ledger.json\`. Use the global \`--store PATH\` option before a command to select another location.

## Contributing

Contributions are welcome, especially improvements to validation, deterministic deadline handling, data integrity, documentation and test coverage.

Before opening a pull request:

1. Read [CONTRIBUTING.md](CONTRIBUTING.md).
2. Keep runtime dependencies limited to the Python standard library.
3. Add or update tests for behavioural changes.
4. Update the JSON Schemas and documentation when changing the data model.
5. Preserve the human decision boundary for reportability.
6. Keep the local-first, single-user and CLI-only scope intact.

Run the quality checks:

~~~bash
python -m ruff check .
python -m pytest
~~~

Do not include real incident data, confidential product identifiers or private evidence in issues, pull requests or test fixtures.

## License

CRA State Ledger is released under the [MIT License](LICENSE).

Copyright (c) 2026 SimoneZucca.
