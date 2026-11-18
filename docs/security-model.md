# Security Model

## Assets
The local JSON store may contain product identifiers, incident descriptions, human assessment rationales, submission timestamps, evidence locators and resolution notes. Treat the file and backups as confidential operational records.

## Trust boundaries
The application reads command-line arguments and one local JSON file. It does not make network requests, invoke shells, read evidence files, follow evidence links or deserialize executable objects. Evidence locators are inert strings.

## Controls
- Strict type and required-field validation on loaded records.
- Supported schema version and duplicate-ID checks.
- Timezone-aware datetime validation.
- Atomic replacement for store writes.
- No runtime third-party dependencies.
- No telemetry, cloud storage or external APIs.
- No automatic reportability decision or regulator submission.

## Residual risks
The ledger is plain JSON and is not encrypted or tamper-proof. A user or local process with write access can alter it. Atomic replacement does not prevent lost updates from multiple processes. Filesystem permissions, full-disk encryption, endpoint controls and secure backups remain the operator's responsibility.

## Recommended practice
Use a dedicated local directory with restrictive permissions, avoid shared folders, keep encrypted backups, minimize personal data and never treat event history as a forensic chain of custody.
