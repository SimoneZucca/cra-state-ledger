# Data Model

The store is a UTF-8 JSON document with schema version, product array and case array. IDs are UUID4 strings.

## Product
A product record includes a stable id, required name, optional manufacturer and version, optional serial/SKU/product identifiers, and timezone-aware creation/update timestamps.

## Incident case
A case references one registered product and contains case type, title, description, discovery and awareness timestamps, reportability and human assessment metadata, corrective-measure availability, obligation submission timestamps, evidence references, open/resolved state, resolution metadata and chronological event history.

## Event record
Events contain an ID, event type, timestamp, actor and JSON-object details. Events are appended when the application creates a case or changes its assessment, obligation state, corrective-measure availability, evidence references or resolution. Event history is an operational audit trail; it is not cryptographically signed or tamper-proof.

## Evidence reference
An evidence record contains a human description, path/URI/reference string, optional actor and timestamp. The string is not fetched, opened or validated. Referenced files are not stored with the ledger.

## Persistence
Top-level schema_version is 1. The application rejects unsupported versions, invalid JSON, duplicate IDs and cases that refer to missing products. Writes use a temporary file and atomic replacement in the same directory. This reduces partial-write risk but does not provide concurrent multi-process transaction guarantees.
